"""
The personas on this host: the part of the kernel that turns a registry row into a running `Session` and back
(Phase 1 spec, Sections 6 and 11; fleet spec, Sections 3 to 6 and 9; kernel lifecycle spec, Section 3).

One `PersonaHost` answers the six things the control API hands the kernel (`api.KernelServices`):

    resolve_requests   a spawn body into the row fields of each child, from the role's template or the operator's manifest
    provision          after the reply: the working tree, the rendered manifest, the launch files, the session, the engine start;
                       a child that fails is a row with `spawn.status: failed` and its reason
    deliver            a message to a persona's session; a persona with none is woken from its rendered manifest and stored conversation
    begin_dismissal    the engine stopped (SIGTERM, then SIGKILL), the descriptors removed, the row closed
    begin_respin       the engine stopped, a new conversation started on the same id, working tree and manifest
    adopt              an engine that outlived a kernel restart taken over from the descriptors systemd handed back

Not here (named in the report): the vetting turn (phase 7); the memento handshake of a dismissal and a re-spin, the branch
probe, the tree removal, and the Lupin-side closing (voice released, tasks reassigned), which go through `lupin_compat.py`
(open decision 6b, phase 4); one WebSocket per persona.

Nothing from lupin is imported. Every outside effect (the working tree, the launch, the clock, the descriptor store) is a
constructor argument, so the tests run it on fakes.
"""

import asyncio
import contextlib
import os
import select
import shutil
import signal
import sys
import time
from dataclasses import fields, replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from uhw_kernel.admission import CapacityContext, QuotaContext
from uhw_kernel.capacity import CgroupReader, MemoryLines, build_oom_killed_record, get_memory_status, report_oom_kill
from uhw_kernel.control_api import KernelError
from uhw_kernel.engine_account import QuotaPolicy
from uhw_kernel.events import InboundMessage
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.lifecycle import build_descriptor_names
from uhw_kernel.launch import LaunchContext, build_launch, write_launch_files
from uhw_kernel.manifest import ( ManifestError, apply_overrides, fill_template, get_persona_directory, load_manifest, parse_manifest,
                                  validate_manifest, write_rendered_manifest )
from uhw_kernel.launch_outcome import STARTED
from uhw_kernel.session import LINE_LIMIT, Session, SessionCollaborators, SessionIdentity
from uhw_kernel.session_log import SessionLog
from uhw_kernel.worktree import STATUS_REFUSED, create_worktree

SPAWN_OVERRIDE_KEYS = ( "engine", "model", "project", "brief", "voice_preference", "seed_memento", "billing", "fallback_model" )
UNKNOWN_EXIT_CODE   = -1          # an adopted engine is no child of this process, so its exit status is never read
POLL_SECONDS        = 0.2
VERSION_SECONDS     = 10          # how long `<engine> --version` may take before the version is left unread
CGROUP_ROOT         = "/sys/fs/cgroup"
SAMPLED_STATES      = ( "idle", "busy", "awaiting_human" )   # a row whose engine runs: the sampler reads its scope


class AdoptedProcess:
    """An engine this kernel did not start, shaped like an asyncio subprocess for `Session.adopt`: `pid`, three streams, `returncode`, `wait()`."""

    def __init__( self, pid, stdin, stdout, stderr, poll_seconds=POLL_SECONDS ):
        self.pid          = pid
        self.stdin        = stdin
        self.stdout       = stdout
        self.stderr       = stderr
        self.returncode   = None
        self.poll_seconds = poll_seconds

    def is_running( self ):
        """Ensures: whether the process still exists (a zombie of another parent counts as gone only when it is reaped)."""
        try:
            os.kill( self.pid, 0 )
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    def close( self ):
        """Ensures: the three pipe ends this process took over are closed, each once (a stop calls it; garbage collection must not close a descriptor number another file now holds)."""
        for stream in ( self.stdout, self.stderr ): stream._transport.close()
        self.stdin.close()

    async def wait( self ):
        """Ensures: returns when the process is gone; its code is `UNKNOWN_EXIT_CODE`, which nothing in the session reads as a signal or a clean exit."""
        while self.returncode is None:
            if not self.is_running(): self.returncode = UNKNOWN_EXIT_CODE
            else: await asyncio.sleep( self.poll_seconds )
        return self.returncode


def read_available( descriptor, limit=65536 ):
    """Ensures: what the descriptor holds right now, without waiting (what the pipe collected while the kernel was away)."""
    held = b""
    while len( held ) < limit and select.select( [ descriptor ], [], [], 0 )[ 0 ]:
        chunk = os.read( descriptor, limit - len( held ) )
        if not chunk: break
        held += chunk
    return held


async def build_adopted_process( pid, descriptors, poll_seconds=POLL_SECONDS ):
    """
    Requires:
        - descriptors maps `in`, `out` and `err` to the three pipe ends systemd handed back (the engine's stdin, stdout and stderr)

    Ensures:
        - returns ( process, buffered ): an AdoptedProcess on the three ends and what the output pipe already held
    """
    loop     = asyncio.get_running_loop()
    buffered = read_available( descriptors[ "out" ] )
    stdout, stderr = asyncio.StreamReader( limit=LINE_LIMIT ), asyncio.StreamReader( limit=LINE_LIMIT )
    await loop.connect_read_pipe( lambda: asyncio.StreamReaderProtocol( stdout ), os.fdopen( descriptors[ "out" ], "rb", buffering=0 ) )
    await loop.connect_read_pipe( lambda: asyncio.StreamReaderProtocol( stderr ), os.fdopen( descriptors[ "err" ], "rb", buffering=0 ) )
    transport, protocol = await loop.connect_write_pipe( asyncio.streams.FlowControlMixin, os.fdopen( descriptors[ "in" ], "wb", buffering=0 ) )
    return AdoptedProcess( pid, asyncio.StreamWriter( transport, protocol, None, loop ), stdout, stderr, poll_seconds ), buffered


async def read_engine_version( engine, seconds=VERSION_SECONDS ):
    """
    Requires:
        - engine is the binary's name on the path (`agy`, `jetski`)

    Ensures:
        - returns the first line `<engine> --version` prints, stripped, when it exits 0 within `seconds`
        - returns None when the binary is missing, fails, prints nothing or does not answer in time; never raises
    """
    try:
        process = await asyncio.create_subprocess_exec( engine, "--version", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                                                        start_new_session=True )
    except OSError:
        return None
    try:
        output, _ = await asyncio.wait_for( process.communicate(), seconds )
    except asyncio.TimeoutError:
        with contextlib.suppress( ProcessLookupError ): os.killpg( process.pid, signal.SIGKILL )   # the binary and any child it left
        await process.communicate()                                     # drains and closes the pipes, so no transport outlives the call
        return None
    lines = output.decode( "utf-8", "replace" ).strip().splitlines()
    return lines[ 0 ].strip() if process.returncode == 0 and lines else None


def find_scope_path( persona_id, process_id, read=None ):
    """
    Requires:
        - process_id is the engine's pid; under `systemd-run --scope` the engine keeps that pid inside the scope
        - read( path ) -> text or None; None means the real file (any OSError is None)

    Ensures:
        - returns `/sys/fs/cgroup/<path>` from the process's `0::` line when that path ends in `lupin-persona-<persona_id>.scope`
        - otherwise None: no such process, no unified line, or a process outside the persona's scope (an uncapped start)
    """
    read = read or CgroupReader._read_file
    text = read( f"/proc/{process_id}/cgroup" )
    for line in ( text or "" ).splitlines():
        if line.startswith( "0::" ) and line.rstrip().endswith( f"/lupin-persona-{persona_id}.scope" ):
            return CGROUP_ROOT + line[ 3: ].rstrip()
    return None


class PersonaHost:
    """The personas of one kernel. `sessions` is the dictionary the control API reads; `registry` the kernel's."""

    def __init__( self, state, context, home, write_kernel_record, post_card, zone=None, clock=time, create_tree=create_worktree,
                  build_persona_launch=build_launch, find_main_checkout=None, manifest_directory=None, use_scope=None,
                  session_settings=None, kernel_version="0", tick_seconds=0.5, stop_term_seconds=10, stop_kill_seconds=5,
                  read_version=None, read_cgroup_file=None ):
        """
        Requires:
            - state is what `run_start_checks` returned; context the `ServiceContext`; home the kernel account's home
            - write_kernel_record( kind, data ) writes to the kernel's log; post_card( card ) hands a card to the notification client
            - zone is the application's ZoneInfo (`app timezone`) or None to read that setting when first needed
            - create_tree, build_persona_launch are `worktree.create_worktree` and `launch.build_launch` (a test passes stand-ins)
            - find_main_checkout( project ) -> Path; the default is the Lupin root, the one project of the first MVP
            - manifest_directory is where `<role>.yaml` templates live (`~/.lupin/manifests`)
            - read_version( engine ) -> awaitable text or None; None means `read_engine_version` (a test passes a stand-in)
            - read_cgroup_file( path ) -> text or None; None means the real files under /proc and /sys/fs/cgroup
        """
        self.state               = state
        self.context             = context
        self.home                = home
        self.registry            = context.registry
        self.sessions            = {}
        self.manifests           = {}
        self.pending             = {}
        self.write_kernel_record = write_kernel_record
        self.post_card           = post_card
        self.clock               = clock
        self.create_tree         = create_tree
        self.build_persona_launch = build_persona_launch
        self.find_main_checkout  = find_main_checkout if find_main_checkout is not None else ( lambda project: Path( state.root ) )
        self.manifest_directory  = manifest_directory if manifest_directory is not None else os.path.join( home, ".lupin", "manifests" )
        self.use_scope           = shutil.which( "systemd-run" ) is not None if use_scope is None else use_scope
        self.zone                = zone
        self.session_settings    = session_settings
        self.timing              = dict( tick_seconds=tick_seconds, stop_term_seconds=stop_term_seconds, stop_kill_seconds=stop_kill_seconds )
        self.kernel_directory    = os.path.dirname( context.socket_path )
        self.logs                = {}
        self.tasks               = set()
        self.wake_locks          = {}
        self.kernel_version      = kernel_version
        self.read_version        = read_engine_version if read_version is None else read_version
        self.read_cgroup_file    = read_cgroup_file
        self.readers             = {}          # persona_id -> CgroupReader of its current scope
        self.memory_lines        = {}          # persona_id -> MemoryLines (the Section 4 lines of the host capacity spec)
        self.sample_logged_at    = {}          # persona_id -> epoch seconds of its last `memory.sample`

    # ------------------------------------------------------------------ small helpers

    def get_zone( self ):
        """Ensures: the application's zone; raises KernelError `internal_error` when `app timezone` is not a setting in force (no code default)."""
        if self.zone is None:
            name = self.state.pairs.get( "app timezone" )
            if not name: raise KernelError( "internal_error", "The setting `app timezone` is not in force, so no persona can start." )
            self.zone = ZoneInfo( name )
        return self.zone

    def get_persona_directory( self, persona_id ):
        """Ensures: `<kernel directory>/personas/<persona_id>`."""
        return get_persona_directory( self.kernel_directory, persona_id )

    def write_persona_record( self, persona_id, kind, data ):
        """Ensures: the record goes to the persona's own log when it has one open, else to the kernel's with the id added."""
        log = self.logs.get( persona_id )
        if log is not None and not log.closed: log.append( kind, data )
        else: self.write_kernel_record( kind, { "persona_id": persona_id, **data } )

    def build_capacity( self, configuration, requests ):
        """Ensures: the context of admission's check 4 for the engine of the batch's requests (a batch asks for one engine)."""
        return CapacityContext( requests[ 0 ][ "engine" ], self.state.runtime.host_config, configuration.memory )

    def build_quota( self, configuration, requests ):
        """Ensures: the context of check 5 on the engine account the meter keeps, for the model of the batch's requests."""
        if self.state.monitor is None: return None
        settings = configuration.quota
        policy   = QuotaPolicy( spawn_floor=settings.spawn_floor, reserve=settings.reserve, reserved_roles=settings.reserved_roles,
                                reserve_mode=settings.reserve_mode, sample_max_age=self.state.account_settings.timings.meter_max_age_seconds )
        return QuotaContext( self.state.monitor.account, policy, requests[ 0 ][ "model" ], self.clock.time() )

    # ------------------------------------------------------------------ spawn

    def resolve_requests( self, body ):
        """
        Requires:
            - body is the API's SpawnBody

        Ensures:
            - returns one dictionary of row fields for each of `body.count` children, from the operator's manifest when the body
              carries one and else from `<manifest_directory>/<role>.yaml`, the overrides applied and the whole validated; the
              manifest itself is kept for `provision`, which is handed the same dictionary
        Raises:
            - KernelError `invalid_value` naming the manifest's faults, `malformed_request` for a role with no template
        """
        try:
            if body.manifest is not None:
                template = parse_manifest( yaml.safe_dump( body.manifest ) )
            else:
                path = os.path.join( self.manifest_directory, f"{body.role}.yaml" )
                if not os.path.isfile( path ): raise KernelError( "malformed_request", f"There is no manifest template for the role {body.role}.", role=body.role )
                template = load_manifest( path )
            manifest = apply_overrides( template, { key: value for key, value in body.overrides.items() if key in SPAWN_OVERRIDE_KEYS } )
            validate_manifest( manifest )
        except ManifestError as error:
            raise KernelError( "invalid_value", str( error ), field="manifest", value=body.role )
        project = manifest.project if manifest.project is not None else "default"
        requests = []
        for index in range( body.count ):
            request = dict( role=manifest.role, engine=manifest.engine, model=manifest.model, project=project,
                            sender_id=f"{manifest.engine}.cli@{project}.deepily.ai", workspace=manifest.workspace, name=manifest.role,
                            voice_persona=body.voice_persona, billing=manifest.billing, host=os.uname().nodename )
            self.pending[ id( request ) ] = manifest
            requests.append( request )
        return requests

    async def fail_provision( self, row, reason, detail=None ):
        """Ensures: the row is a failed spawn with its reason, closed; nothing else of the child remains running."""
        self.registry.update_row( row.persona_id, { "state": "closed", "closed_at": self.clock.time(), "closed_reason": f"spawn failed: {reason}",
                                                    "spawn": { "status": "failed", "reason": reason, **( { "detail": detail } if detail else {} ) } } )

    async def provision( self, row, request ):
        """
        Requires:
            - row is the `provisioning` row `admit_spawn` made; request is the dictionary `resolve_requests` returned for it

        Ensures:
            - the working tree is made (a refused tree fails the child), the manifest filled and written beside the persona's log, the
              launch files written, the session built and started; a started engine leaves the row `idle` with its `process_id` and
              conversation, a refused or silent one a failed spawn (the session writes it)
            - any other fault fails that child alone, with its reason on the row
        """
        manifest = self.pending.pop( id( request ) )
        try:
            tree = self.create_tree( self.find_main_checkout( row.project ), os.path.expanduser( self.state.values[ "kernel fleet worktree root" ] ), row.persona_id )
            self.write_persona_record( row.persona_id, "provision.worktree", { key: tree.get( key ) for key in ( "path", "status", "base_commit", "setup" ) } )
            if tree[ "status" ] == STATUS_REFUSED: return await self.fail_provision( row, "worktree_refused", tree.get( "reason" ) )
            self.registry.update_row( row.persona_id, { "workspace": tree[ "path" ] } )
            manifest = fill_template( replace( manifest, workspace=tree[ "path" ] ), row.persona_id, row.project, row.sender_id )
            write_rendered_manifest( self.get_persona_directory( row.persona_id ), manifest )
            row = self.registry.get_row( row.persona_id )
            self.manifests[ row.persona_id ] = manifest
            session = await self.build_session( row, manifest, is_new=True )
            if await session.start() == STARTED: self.registry.update_row( row.persona_id, { "state": session.state.value } )
            await self.record_process( row.persona_id, session )
        except Exception as error:                                      # any fault fails this child and no other, and never leaves it provisioning
            await self.stop_session( row, "spawn_failed" )
            await self.fail_provision( row, "engine_refused", f"{type( error ).__name__}: {error}" )

    # ------------------------------------------------------------------ sessions

    async def build_session( self, row, manifest, is_new, conversation_id=None ):
        """
        Ensures:
            - the persona's log is open, its ledger loaded, and a Session (not yet started) is in `sessions` for it
        """
        directory = self.get_persona_directory( row.persona_id )
        version   = await self.read_version( row.engine )                  # every spawn, re-spin and adoption: both binaries update themselves (adapter rule 2)
        if version and version != row.engine_version:
            self.registry.update_row( row.persona_id, { "engine_version": version } )
            row = replace( row, engine_version=version )
        identity  = { "kernel_version": self.kernel_version, "engine": row.engine,
                      "engine_version": row.engine_version or "", "model": row.model }
        log       = SessionLog( os.path.join( directory, "log" ), row.persona_id, self.state.runtime.log_settings, identity=identity )
        await log.start()
        self.logs[ row.persona_id ] = log
        self.registry.update_row( row.persona_id, { "log_dir": os.path.join( directory, "log" ) } )
        zone   = self.get_zone()
        ledger = Ledger( os.path.join( directory, "inbox.json" ), zone, self.clock )
        ledger.read_file()
        inbox  = Inbox( row.persona_id, ledger, lambda kind, data, turn_id=None: log.append( kind, data, turn_id ), zone, self.clock )
        memory = self.state.admission_reader.configuration.memory[ row.engine ]
        launch_context = LaunchContext( directory, self.context.socket_path, self.state.connection.url, sys.executable, memory, self.use_scope )
        collaborators = SessionCollaborators(
            log=log, clock=self.clock if hasattr( self.clock, "monotonic" ) else _Clock( self.clock ), inbox=inbox, zone=zone,
            build_launch=lambda conversation: self.build_launch_with_files( manifest, replace( self.registry.get_row( row.persona_id ), conversation_id=conversation ), launch_context ),
            write_block=self.write_block, post_card=self.post_card, write_record=self.write_kernel_record,
            write_row=lambda fields: self.registry.update_row( row.persona_id, fields ), post_alert=self.post_alert_of( row ),
            get_rider=( lambda: ( manifest.inbox or {} ).get( "rider" ) ) if manifest.inbox else None,
            request_respin=lambda persona_id, trigger: asyncio.ensure_future( self.begin_respin( self.registry.get_row( persona_id ), trigger ) ) )
        identity_of_session = SessionIdentity( persona_id=row.persona_id, name=row.name or row.role, manager_id=row.manager_id, engine=row.engine,
                                               model_requested=row.model, workspace=row.workspace, is_new=is_new, on_resume_mismatch=manifest.on_resume_mismatch,
                                               conversation_id=conversation_id, engine_version=row.engine_version )
        settings = self.session_settings if self.session_settings is not None else self.state.runtime.build_session_settings(
            *self.get_manifest_words( manifest ) )
        session  = Session( identity_of_session, settings, collaborators, turn_count=row.turn_count, **self.timing )
        self.sessions[ row.persona_id ] = session
        return session

    def build_launch_with_files( self, manifest, row, launch_context ):
        """Ensures: the launch of the persona, with its files (the agent definition, the layers, the prompt, the mandates, the hooks) written before the engine starts: AGY refuses an agent it cannot find."""
        launched = self.build_persona_launch( manifest, row, launch_context )
        write_launch_files( launched.files )
        return launched

    def get_manifest_words( self, manifest ):
        """Ensures: the four words `RuntimeSettings.build_session_settings` takes, from the manifest's rules (`default` takes the baseline's)."""
        rules = manifest.rules if isinstance( manifest.rules, dict ) else {}
        return ( rules.get( "held_turn_action", "advise" ), rules.get( "pressure_action", "respin" ), rules.get( "respin_ratio" ),
                 rules.get( "compaction_action", "none" ) )

    def post_alert_of( self, row ):
        """Ensures: a function of one sentence that hands the human an `alert` card naming the persona."""
        return lambda text: self.post_card( { "message": text, "priority": "high", "type": "alert", "persona_id": row.persona_id } )

    def write_block( self, manager_id, block, wakes ):
        """Ensures: a `kernel` block is queued in the manager's inbox from a task of its own (its session is woken first when `wakes`); a manager with no session and not woken waits for its next wake. A fault is written as `advice.undelivered` and goes no further."""
        manager = self.registry.rows.get( manager_id )
        if manager is None or manager.state == "closed": return
        if self.sessions.get( manager_id ) is None and not wakes: return
        message = InboundMessage( manager_id, f"kernel-{int( self.clock.time() * 1000 )}", "kernel", None, block, False, self.clock.time() )

        async def hand_over():
            try:
                await self.deliver( manager, message )
            except Exception as error:                                  # a block that cannot be delivered never reaches the caller
                self.write_kernel_record( "advice.undelivered", { "persona_id": manager_id, "channel": "block", "error": f"{type( error ).__name__}: {error}" } )
        task = asyncio.ensure_future( hand_over() )
        self.tasks.add( task )
        task.add_done_callback( self.tasks.discard )

    async def record_process( self, persona_id, session ):
        """Ensures: the row holds the engine's process and conversation, and its three pipe ends are parked with systemd (best effort: a stop in between leaves nothing parked)."""
        process = session.process
        if process is None or session.state.value == "closed": return
        changes = { "process_id": process.pid, "conversation_id": session.conversation_id }
        if self.use_scope:                                      # found once at start and stored on the row (host capacity spec, Section 3)
            scope = find_scope_path( persona_id, process.pid, self.read_cgroup_file )
            changes.update( cgroup_path=scope, capped=scope is not None )
            self.readers.pop( persona_id, None )                # a new engine is a new scope: its kill count starts afresh
            lines = self.memory_lines.get( persona_id )
            if lines is not None: lines.rearm()                 # a respawn re-arms both lines; the re-spin times stay for the window
        self.registry.update_row( persona_id, changes )
        self.park_descriptors( persona_id, process )

    # ------------------------------------------------------------------ the memory sampler

    async def run_memory_sampler( self, stop ):
        """
        Requires: stop is an asyncio.Event
        Ensures: one pass over every running row each `kernel host memory sample seconds`, until stop is set; a failed
                 pass goes to standard error with its class and text, and the next pass still runs
        """
        seconds = self.state.values[ "kernel host memory sample seconds" ]
        while not stop.is_set():
            try:
                await self.sample_memory()
            except Exception as error:                              # the task must outlive any one pass, as the meter's does
                print( f"memory sampler pass failed: {type( error ).__name__}: {error}", file=sys.stderr )
            with contextlib.suppress( asyncio.TimeoutError ):
                await asyncio.wait_for( stop.wait(), timeout=seconds )

    async def sample_memory( self ):
        """
        One pass of the sampler (host capacity spec, Section 3; row 198, ruling 3).

        Ensures:
            - each running row with a `cgroup_path` is read once: its `memory` field is refreshed with
              { current_bytes, anon_bytes, peak_bytes, cap_bytes, ratio, status, measured_at }
            - a scope that vanished mid-pass is skipped, never reported at zero
            - one `memory.sample` per persona per `kernel host memory log minutes`
            - the persona's memory lines are evaluated (`evaluate_memory_lines`)
            - a new `oom_kill` in the scope is told once through `report_oom_kill` (the record, the manager's block, Rick's card)
            - returns the persona ids read in this pass
        """
        host, read_ids = self.state.runtime.host_config, []
        log_seconds    = self.state.values[ "kernel host memory log minutes" ] * 60
        for persona_id in list( self.sessions ):
            row = self.registry.get_row( persona_id )
            if row is None or row.cgroup_path is None or row.state not in SAMPLED_STATES: continue
            reader = self.readers.get( persona_id )
            if reader is None or reader.path != row.cgroup_path:
                reader = self.readers[ persona_id ] = CgroupReader( row.cgroup_path, self.read_cgroup_file )
            sampled = reader.sample()
            if sampled is None: continue
            current, anon, peak, new_kills = sampled
            cap    = self.state.admission_reader.configuration.memory[ row.engine ].cap_bytes
            now    = self.clock.time()
            memory = { "current_bytes": current, "anon_bytes": anon, "peak_bytes": peak, "cap_bytes": cap, "ratio": round( current / cap, 4 ),
                       "status": get_memory_status( current, cap, True, host ), "measured_at": now }
            self.registry.update_row( persona_id, { "memory": memory } )
            read_ids.append( persona_id )
            self.evaluate_memory_lines( row, current, cap, now )
            if now - self.sample_logged_at.get( persona_id, float( "-inf" ) ) >= log_seconds:
                self.sample_logged_at[ persona_id ] = now
                self.write_persona_record( persona_id, "memory.sample", { key: memory[ key ] for key in ( "current_bytes", "anon_bytes", "peak_bytes", "cap_bytes", "ratio" ) }
                                           | { "capped": True, "source": "cgroup" } )
            if new_kills > 0:
                report_oom_kill( row, build_oom_killed_record( current, peak, cap, slice_bound=False ),
                                 hhmmss=datetime.fromtimestamp( now, self.get_zone() ).strftime( "%H:%M:%S" ),
                                 write_block=self.write_block, post_card=self.post_card,
                                 write_persona_record=self.write_persona_record, write_kernel_record=self.write_kernel_record )
        return read_ids

    def evaluate_memory_lines( self, row, current, cap, now ):
        """
        Requires:
            - cap is positive; now is epoch seconds

        Ensures (host capacity spec, Sections 4 and 8):
            - one `watch.memory { current_bytes, cap_bytes, ratio, line, action }` per upward crossing of each line
            - the third memory re-spin inside the window is `advise`, and its record carries `level: alert`
            - under action `respin`, the persona is re-spun with trigger `memory` from a task of its own, so the sampler is not held
            - the manager's line for a crossing is NOT sent: its words are not spelled (see the builder's report)
        """
        lines        = self.memory_lines.setdefault( row.persona_id, MemoryLines() )
        manifest     = self.manifests.get( row.persona_id )
        rules        = manifest.rules if manifest is not None and isinstance( manifest.rules, dict ) else {}
        preference   = rules.get( "memory_action", "respin" )
        line, action = lines.evaluate( current, cap, self.state.runtime.host_config, now, preference )
        if line is None: return
        data = { "current_bytes": current, "cap_bytes": cap, "ratio": round( current / cap, 4 ), "line": line, "action": action }
        if line == "respin" and action == "advise" and preference == "respin": data[ "level" ] = "alert"
        self.write_persona_record( row.persona_id, "watch.memory", data )
        if action == "respin":
            task = asyncio.ensure_future( self.begin_respin( row, "memory" ) )
            self.tasks.add( task )
            task.add_done_callback( self.tasks.discard )

    def park_descriptors( self, persona_id, process ):
        """Ensures: `FDSTORE=1` goes out for each of the persona's three names when the process has real pipes."""
        try:
            ends = [ process.stdin.get_extra_info( "pipe" ), process.stdout._transport.get_extra_info( "pipe" ), process.stderr._transport.get_extra_info( "pipe" ) ]
            for name, end in zip( build_descriptor_names( persona_id ), ends ): self.context.store.push( name, [ end.fileno() ] )
        except ( AttributeError, OSError, ValueError ):
            return

    def release_descriptors( self, persona_id ):
        """Ensures: `FDSTOREREMOVE=1` goes out for each of the persona's three names."""
        for name in build_descriptor_names( persona_id ): self.context.store.remove( name )

    # ------------------------------------------------------------------ deliver, wake

    async def wake_session( self, row ):
        """Ensures: a session for a persona with none, from its rendered manifest and stored conversation (`session.resumed` follows at the launch)."""
        manifest = self.manifests.get( row.persona_id )
        if manifest is None:
            manifest = load_manifest( os.path.join( self.get_persona_directory( row.persona_id ), "manifest.yaml" ), rendered=True )
            self.manifests[ row.persona_id ] = manifest
        return await self.build_session( row, manifest, is_new=False, conversation_id=row.conversation_id )

    async def deliver( self, row, message ):
        """
        Ensures:
            - the message is handed to the persona's session, which is woken first when it has none and the row is not closed
            - returns the queue's length after the hand-over (the queued position of the message when it waits)
        Raises:
            - KernelError `persona_closed` for a closed persona
        """
        if row.state == "closed": raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
        async with self.wake_locks.setdefault( row.persona_id, asyncio.Lock() ):          # one wake, one launch, for each persona at a time
            session = self.sessions.get( row.persona_id )
            if session is None: session = await self.wake_session( row )
            await session.deliver( message )
            await self.record_process( row.persona_id, session )
            return len( session.collab.inbox.queue )

    def can_fit_wake( self, row ):
        """Ensures: True when the persona already has a process, or one more of its engine fits the memory budget (host capacity spec, check 4)."""
        from uhw_kernel.capacity import count_fitting
        if row.process_id is not None: return True
        configuration = self.state.admission_reader.get_current()
        return count_fitting( row.engine, self.registry.list_rows(), self.state.runtime.host_config, configuration.memory ) >= 1

    # ------------------------------------------------------------------ dismiss, respin, adopt

    async def stop_session( self, row, by, drain_seconds=0 ):
        """Ensures: the persona's engine is stopped (a busy one given `drain_seconds`, then SIGTERM, then SIGKILL) and its descriptors removed; returns the stop's outcome or None when it had no session."""
        session = self.sessions.get( row.persona_id )
        self.release_descriptors( row.persona_id )
        if session is None: return None
        outcome = await session.stop( by=by, drain_seconds=drain_seconds )
        if isinstance( session.process, AdoptedProcess ): session.process.close()
        self.sessions.pop( row.persona_id, None )
        log = self.logs.pop( row.persona_id, None )
        if log is not None: await log.close()
        return outcome

    async def stop_for_kernel( self, row, drain_seconds ):
        """
        Ensures (kernel lifecycle spec, Section 4, step 4):
            - the persona's engine is stopped and its row keeps its life: its state (only a `busy` one is written back `idle`; `awaiting_human` and the rest stay as they were), `process_id: None`,
              `stopped_at`, `stopped_in_turn` (true when the turn was cut or killed), the conversation kept, so the next start plans it `resume_pending`
            - returns the stop's outcome (`drained`, `cut` or `killed`), or None when the persona had no session
        """
        persona_id = row.persona_id
        kept       = "idle" if row.state == "busy" else row.state                    # read before the stop: the session's own stop closes the row
        outcome    = await self.stop_session( row, "kernel_stop", drain_seconds )
        self.registry.update_row( persona_id, { "state": kept, "process_id": None, "stopped_at": self.clock.time(), "stopped_in_turn": outcome in ( "cut", "killed" ) } )
        return outcome

    async def begin_dismissal( self, row ):
        """
        Ensures (fleet spec, Section 9, steps 4 and 6 of the six; the others are named in the module's docstring):
            - the engine is stopped and the row is `closed` with `closed_at`, `closed_reason: dismissed`, no process and `dismiss.status: done`
        """
        try:
            outcome = await self.stop_session( row, "dismissal" )
            self.registry.update_row( row.persona_id, { "state": "closed", "closed_at": self.clock.time(), "closed_reason": "dismissed", "process_id": None,
                                                        "dismiss": { "status": "done", "stop": outcome } } )
        except Exception as error:                                      # a row never stays `dismissing`: the persona is alive and says why it is not gone
            self.registry.update_row( row.persona_id, { "state": "idle", "dismiss": { "status": "failed", "error": f"{type( error ).__name__}: {error}" } } )

    async def begin_respin( self, row, trigger ):
        """
        Ensures (fleet spec, Section 8; the memento handshake is named in the module's docstring):
            - `respin.requested { trigger }` is written, the engine stopped, the conversation cleared and a session started on the same id, tree and manifest; the row is `idle` again
        """
        self.write_persona_record( row.persona_id, "respin.requested", { "trigger": trigger } )
        try:
            await self.stop_session( row, "respin" )
            self.registry.update_row( row.persona_id, { "conversation_id": None, "process_id": None, "pressure": None, "state": "respinning" } )
            row     = self.registry.get_row( row.persona_id )
            session = await self.wake_session( row )
            await session.start()
            await self.record_process( row.persona_id, session )
            self.registry.update_row( row.persona_id, { "state": session.state.value } )
        except Exception as error:                                      # a row never stays `respinning`: it waits idle for its next message, which wakes it
            self.sessions.pop( row.persona_id, None )
            self.registry.update_row( row.persona_id, { "state": "idle", "process_id": None } )
            self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "respin_failed", "error": f"{type( error ).__name__}: {error}" } )

    async def adopt( self, row, descriptors ):
        """
        Requires:
            - descriptors maps `persona-<id>-in`, `-out` and `-err` to the pipe ends systemd handed back

        Ensures:
            - the engine is taken over by a new session (`session.reattached` follows) and True is returned; any fault leaves the row to resume lazily
              (`process_id: None`, `resume_reason: kernel_restart`) and returns False
        """
        names = build_descriptor_names( row.persona_id )
        try:
            if any( name not in descriptors for name in names ): raise KeyError( "a descriptor name is missing" )
            session = await self.wake_session( row )                                  # before the descriptors are wrapped: a fault here must not close them
            process, buffered = await build_adopted_process( row.process_id, dict( zip( ( "in", "out", "err" ), ( descriptors[ name ] for name in names ) ) ) )
            await session.adopt( process, row.state if row.state in ( "idle", "busy" ) else "idle", buffered )
            return True
        except ( KeyError, OSError, ValueError, ManifestError ) as error:
            self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "adopt_failed", "error": str( error ) } )
            self.registry.update_row( row.persona_id, { "process_id": None, "resume_reason": "kernel_restart" } )
            self.sessions.pop( row.persona_id, None )
            return False


class _Clock:
    """A wall clock that also has the monotonic one a session reads (`time` the module has both; a bare object with `time()` has only the first)."""

    def __init__( self, clock ): self.clock = clock
    def time( self ): return self.clock.time()
    def monotonic( self ): return time.monotonic()
