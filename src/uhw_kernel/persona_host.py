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
probe, the tree removal, and the Lupin-side closing (voice released, tasks reassigned), which is not built in phase 4: those two
calls leave with the dismissal's other pieces, for the stage that tests a dismissal (Phase 1 spec, amendment of 2026-12-02,
row 216, ruling 7); one WebSocket per persona.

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
import threading
import time
from dataclasses import dataclass, fields, replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from uhw_kernel.admission import CapacityContext, QuotaContext
from uhw_kernel.capacity import CgroupReader, MemoryLines, build_oom_killed_record, get_memory_status, report_oom_kill
from uhw_kernel import frame_delivery
from uhw_kernel.config.kernel_settings import SIGN_IN_SECTION
from uhw_kernel.control_api import KernelError
from uhw_kernel.credential_invariants import read_service_login
from uhw_kernel.engine_account import QuotaPolicy
from uhw_kernel.events import InboundMessage
from uhw_kernel.frame_delivery import build_receipt_sender
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.lifecycle import build_descriptor_names
from uhw_kernel.launch import LaunchContext, build_launch, write_launch_files
from uhw_kernel.manager_advice import ALERT
from uhw_kernel.manifest import ( ManifestError, apply_overrides, fill_template, find_role_mismatch, get_persona_directory, load_manifest, parse_manifest,
                                  validate_manifest, write_rendered_manifest )
from uhw_kernel.launch_outcome import STARTED
from uhw_kernel.memory_kill_watch import ( KillCount, find_kills_at_engine_end, open_kill_counter, read_counter, wait_for_counter_change,
                                           watch_kill_count )
from uhw_kernel.notifications import build_reply_poster
from uhw_kernel.persona_socket import PersonaSockets, SocketCollaborators
from uhw_kernel.registry import build_sender_id
from uhw_kernel.session import LINE_LIMIT, Session, SessionCollaborators, SessionIdentity
from uhw_kernel.session_log import SessionLog
from uhw_kernel.socket_admission import holds_socket
from uhw_kernel.socket_sign_in import SignInGate
from uhw_kernel.worktree import STATUS_REFUSED, create_worktree

SPAWN_OVERRIDE_KEYS = ( "engine", "model", "project", "brief", "voice_preference", "seed_memento", "billing", "fallback_model" )
UNKNOWN_EXIT_CODE   = -1          # an adopted engine is no child of this process, so its exit status is never read
POLL_SECONDS        = 0.2
VERSION_SECONDS     = 10          # how long `<engine> --version` may take before the version is left unread
CGROUP_ROOT         = "/sys/fs/cgroup"
SAMPLED_STATES      = ( "idle", "busy", "awaiting_human" )   # a row whose engine runs: the sampler reads its scope
WATCH_WAIT_MILLISECONDS = 500     # how long the kill watch waits on its file before it looks for a stop (row 206, point 2: the builder's)


@dataclass( frozen=True )
class KillCounterCalls:
    """The four file calls of the kill watch; the tests hand in stand-ins, the kernel the real ones of `memory_kill_watch`."""
    open_counter    : object        # ( scope_path ) -> descriptor, or None when the file cannot be opened
    wait_for_change : object        # ( descriptor, timeout_milliseconds ) -> True on a change, False at the timeout
    read_count      : object        # ( descriptor ) -> the `oom_kill` count, or None once the scope is gone
    close_counter   : object        # ( descriptor ) -> None


REAL_KILL_COUNTER_CALLS = KillCounterCalls( open_kill_counter, wait_for_counter_change, read_counter, os.close )


class LaunchKills:
    """
    The memory kills of one launch of one persona (host capacity spec, amendment of 2026-12-02, row 206): the one `KillCount`
    the three readers share (the watch, the engine's end, the sampler), the launch's last sample, and the stop of its watch.
    The watch runs on a thread of its own, so the count is taken under a lock: one rise is told once, whichever thread reads it.
    """

    def __init__( self, process ):
        """Requires: process is the engine process of this launch (its identity is the launch's)."""
        self.process     = process
        self.kill_count  = KillCount()
        self.lock        = threading.Lock()
        self.stopped     = threading.Event()
        self.watched     = False         # a watch has begun for this launch: one at most
        self.last_sample = None          # ( current_bytes, peak_bytes ) of the launch's last sample, None before the first

    def find_new_kills( self, count ):
        """Ensures: `KillCount.find_new_kills` under the launch's lock."""
        with self.lock: return self.kill_count.find_new_kills( count )

    def is_kill_told( self ):
        """Ensures: whether any kill of this launch has been told."""
        with self.lock: return self.kill_count.told > 0

    def stop( self ):
        """Ensures: the watch, if one runs, ends at its next timeout."""
        self.stopped.set()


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
                  read_version=None, read_cgroup_file=None, kill_counter_calls=REAL_KILL_COUNTER_CALLS, watch_wait_milliseconds=WATCH_WAIT_MILLISECONDS,
                  *, sender_timeout_seconds=None, socket_stand_ins=None ):
        """
        Requires:
            - state is what `run_start_checks` returned; context the `ServiceContext`; home the kernel account's home
            - write_kernel_record( kind, data ) writes to the kernel's log; post_card( card, *, persona_id, level, word ) hands a card to
              the card's post (`card_poster.CardPoster.post_card`)
            - zone is the application's ZoneInfo (`app timezone`) or None to read that setting when first needed
            - create_tree, build_persona_launch are `worktree.create_worktree` and `launch.build_launch` (a test passes stand-ins)
            - find_main_checkout( project ) -> Path; the default is the Lupin root, the one project of the first MVP
            - manifest_directory is where `<role>.yaml` templates live (`~/.lupin/manifests`)
            - read_version( engine ) -> awaitable text or None; None means `read_engine_version` (a test passes a stand-in)
            - read_cgroup_file( path ) -> text or None; None means the real files under /proc and /sys/fs/cgroup
            - kill_counter_calls is a KillCounterCalls: the kill watch's file calls (a test passes stand-ins)
            - sender_timeout_seconds is the shared sender's time limit, or None: then no session posts its replies (the
              setting is for planning to name, the plan's "Lupin's side", row 5); when set, state holds `connection.url`,
              `key` and `owner_address`, and a persona holds a socket (E1): the same condition, since a socket signs in and
              catches up through the sender
            - socket_stand_ins is a dict of the sockets' stand-ins for a test: `send`, `sleep`, `clock`, `connect`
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
        self.launch_kills        = {}          # persona_id -> LaunchKills of its current launch
        self.recorded_processes  = {}          # persona_id -> the engine process `record_process` last saw (a new one re-arms the memory lines)
        self.kill_counter_calls  = kill_counter_calls
        self.watch_wait_milliseconds = watch_wait_milliseconds
        self.memory_lines        = {}          # persona_id -> MemoryLines (the Section 4 lines of the host capacity spec)
        self.sample_logged_at    = {}          # persona_id -> epoch seconds of its last `memory.sample`
        self.sender_timeout_seconds = sender_timeout_seconds
        self.socket_stand_ins    = socket_stand_ins or {}
        self.sockets             = None        # the PersonaSockets, built when the first persona's socket starts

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

    def read_settings( self ):
        """Ensures: lupin's settings as the kernel holds them now, from which a persona's display name is computed (row 199, ruling 2)."""
        return self.state.pairs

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
            - KernelError `invalid_value` naming the manifest's faults, or with `rule: manifest_role` when a handed-over manifest's role is
              not the body's, before anything changes; `malformed_request` for a role with no template
        """
        try:
            if body.manifest is not None:
                template = parse_manifest( yaml.safe_dump( body.manifest ) )
                mismatch = find_role_mismatch( body.role, template.role )
                if mismatch is not None:
                    raise KernelError( "invalid_value", f"The body's role {body.role} is not the manifest's role {template.role}.", **mismatch )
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
                            workspace=manifest.workspace,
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
            if await session.start() == STARTED:
                self.registry.update_row( row.persona_id, { "state": session.state.value } )
                self.start_socket( row )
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
        row       = self.correct_sender( row )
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
            request_respin=lambda persona_id, trigger: asyncio.ensure_future( self.begin_respin( self.registry.get_row( persona_id ), trigger ) ),
            read_kills_at_engine_end=lambda process: self.read_kills_at_engine_end( row.persona_id, process ),
            is_kill_told=lambda process: self.is_kill_told( row.persona_id, process ),
            post_reply=self.build_post_reply( row ), send_receipt=self.build_receipt_sender() )
        identity_of_session = SessionIdentity( persona_id=row.persona_id, role=row.role, voice_persona=row.voice_persona, read_settings=self.read_settings, manager_id=row.manager_id, engine=row.engine,
                                               model_requested=row.model, workspace=row.workspace, is_new=is_new, on_resume_mismatch=manifest.on_resume_mismatch,
                                               conversation_id=conversation_id, engine_version=row.engine_version )
        settings = self.session_settings if self.session_settings is not None else self.state.runtime.build_session_settings(
            *self.get_manifest_words( manifest ) )
        session  = Session( identity_of_session, settings, collaborators, turn_count=row.turn_count, **self.timing )
        self.sessions[ row.persona_id ] = session
        return session

    def correct_sender( self, row ):
        """
        Requires: row is a registry row
        Ensures : the row whose `sender_id` is `build_sender_id`'s for its engine, project and identifier; a row written before
                  row 216's ruling 4 (`agy.cli@…`, no identifier) is rewritten in the registry first. Every spawn, wake, re-spin
                  and adoption builds its session through here, so a row is corrected at adoption at the latest
        """
        sender = build_sender_id( row.engine, row.project, row.persona_id )
        if row.sender_id == sender: return row
        self.registry.update_row( row.persona_id, { "sender_id": sender } )
        return replace( row, sender_id=sender )

    def build_post_reply( self, row ):
        """Ensures: the session's `post_reply` for the row (`notifications.build_reply_poster`), or None while the sender's time limit is unset."""
        if self.sender_timeout_seconds is None: return None
        return build_reply_poster( self.state.connection.url, self.state.key, self.state.owner_address, row.persona_id, row.sender_id,
                                   self.sender_timeout_seconds )

    def build_receipt_sender( self ):
        """Ensures: the session's `send_receipt` (`frame_delivery.build_receipt_sender`), or None while the sender's time limit is unset (the setting is required, so only a host built without it, as the unit tier builds one, holds None)."""
        if self.sender_timeout_seconds is None: return None
        return build_receipt_sender( self.state.connection.url, self.state.key, self.sender_timeout_seconds )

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
        """
        Ensures: a function of one sentence that hands the human an `alert` card: the card's three fields and no other (D4); the
                 sentence itself names the persona, so the card carries no `persona_id`, which `card_post.build_card_query` refuses;
                 the persona's id and the level `alert` travel beside the card, for its `advice.undelivered` (it has no word).
        """
        return lambda text: self.post_card( { "message": text, "priority": "high", "type": "alert" }, persona_id=row.persona_id, level=ALERT )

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
        """
        Ensures:
            - the row holds the engine's process and conversation, and its three pipe ends are parked with systemd (best effort:
              a stop in between leaves nothing parked)
            - when the row gains its `cgroup_path`, the launch's kill watch begins: one for each launch (row 206, point 1)
            - only a new engine process re-arms the memory lines and starts the sampler's reader (its peak) afresh; it is called
              after every delivery too, and a delivery to the same process keeps both
        """
        process = session.process
        if process is None or session.state.value == "closed": return
        changes = { "process_id": process.pid, "conversation_id": session.conversation_id }
        scope   = None
        is_new  = self.recorded_processes.get( persona_id ) is not process
        self.recorded_processes[ persona_id ] = process
        if self.use_scope:                                      # found once at start and stored on the row (host capacity spec, Section 3)
            scope = find_scope_path( persona_id, process.pid, self.read_cgroup_file )
            changes.update( cgroup_path=scope, capped=scope is not None )
            if is_new:
                self.readers.pop( persona_id, None )            # a new engine is a new scope: its peak starts afresh
                lines = self.memory_lines.get( persona_id )
                if lines is not None: lines.rearm()             # a respawn re-arms both lines; the re-spin times stay for the window
        self.registry.update_row( persona_id, changes )
        launch = self.get_launch_kills( persona_id, process )
        if scope is not None and not launch.watched: self.begin_kill_watch( persona_id, launch, scope )
        self.park_descriptors( persona_id, process )

    # ------------------------------------------------------------------ the memory kill (row 206): three readers, one count for each launch

    def get_launch_kills( self, persona_id, process ):
        """Ensures: the LaunchKills of that process, a new one (counting from zero) when the persona's last launch was another process, whose watch is then stopped."""
        launch = self.launch_kills.get( persona_id )
        if launch is not None and launch.process is process: return launch
        if launch is not None: launch.stop()
        launch = self.launch_kills[ persona_id ] = LaunchKills( process )
        return launch

    def begin_kill_watch( self, persona_id, launch, scope_path ):
        """
        Requires:
            - called on the event loop; scope_path is the row's `cgroup_path`

        Ensures:
            - the scope's `memory.events` is held open and watched on a thread of its own, so the loop is never held; a rise it reads
              is told on the loop through `tell_kill`
            - a file that cannot be opened is no fault and writes no record: the engine's end and the sampler still read (row 206, point 3)
        """
        launch.watched = True
        descriptor     = self.kill_counter_calls.open_counter( scope_path )
        if descriptor is None: return
        loop   = asyncio.get_running_loop()
        thread = threading.Thread( target=self.run_kill_watch, args=( persona_id, launch, descriptor, loop ), name=f"kill-watch-{persona_id}", daemon=True )
        thread.start()

    def run_kill_watch( self, persona_id, launch, descriptor, loop ):
        """
        The watch's thread.

        Ensures:
            - `watch_kill_count` runs until the file can no longer be read or the launch is stopped; the descriptor is then closed
            - each rise is handed to the loop, where it is told; a loop already closed ends the watch quietly
        """
        calls = self.kill_counter_calls
        def tell_kills( new_kills ): loop.call_soon_threadsafe( self.tell_kill, persona_id, launch )
        try:
            watch_kill_count( launch, lambda: calls.wait_for_change( descriptor, self.watch_wait_milliseconds ), lambda: calls.read_count( descriptor ),
                              tell_kills, launch.stopped.is_set )
        except RuntimeError:                                            # the loop closed under the watch: the kernel is going
            pass
        finally:
            with contextlib.suppress( OSError ): calls.close_counter( descriptor )

    def tell_kill( self, persona_id, launch ):
        """
        Ensures (row 206, point 4):
            - one kill told through `report_oom_kill` (the record, the manager's block, Rick's card), `killer: cgroup`, with
              `last_current_bytes` and `peak_bytes` of the launch's last sample, both None when no sample came before the kill
        """
        row = self.registry.get_row( persona_id )
        if row is None: return
        cap = self.state.admission_reader.configuration.memory[ row.engine ].cap_bytes
        current, peak = launch.last_sample if launch.last_sample is not None else ( None, None )
        report_oom_kill( row, build_oom_killed_record( current, peak, cap, slice_bound=False ),
                         hhmmss=datetime.fromtimestamp( self.clock.time(), self.get_zone() ).strftime( "%H:%M:%S" ),
                         write_block=self.write_block, post_card=self.post_card,
                         write_persona_record=self.write_persona_record, write_kernel_record=self.write_kernel_record, settings=self.read_settings() )

    def read_kills_at_engine_end( self, persona_id, process ):
        """
        The session's collaborator, called the instant its engine process has ended.

        Ensures:
            - the scope's `memory.events` is read once, by path, and a rise no other reader told is told now
            - a scope already gone tells nothing: the engine's end is recorded as the exit it was, and no kill is inferred
        """
        launch = self.launch_kills.get( persona_id )
        row    = self.registry.get_row( persona_id )
        if launch is None or launch.process is not process or row is None or row.cgroup_path is None: return
        if find_kills_at_engine_end( launch, self.read_cgroup_file or CgroupReader._read_file, row.cgroup_path ): self.tell_kill( persona_id, launch )

    def is_kill_told( self, persona_id, process ):
        """Ensures: whether a kill of that process's launch has been told (`session.crashed.oom_killed`, row 206, point 5)."""
        launch = self.launch_kills.get( persona_id )
        return launch is not None and launch.process is process and launch.is_kill_told()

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
            - the scope's `oom_kill` count is brought to the launch's KillCount: a rise no other reader told is told once,
              through `tell_kill`, with this pass's reading as the last sample (row 206)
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
            current, anon, peak, kill_count = sampled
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
            process = self.sessions[ persona_id ].process
            launch  = self.launch_kills.get( persona_id ) if process is None else self.get_launch_kills( persona_id, process )
            if launch is None: continue
            launch.last_sample = ( current, peak )
            if launch.find_new_kills( kill_count ): self.tell_kill( persona_id, launch )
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

    async def deliver( self, row, message, via="live" ):
        """
        Requires: via is `live`, or `pull` for a message the socket's catch-up fetched
        Ensures:
            - the message is handed to the persona's session, which is woken first when it has none and the row is not closed;
              a wake also runs the catch-up the persona's socket skipped at its connect for want of a session (row 239, ruling 4)
            - returns the queue's length after the hand-over (the queued position of the message when it waits)
        Raises:
            - KernelError `persona_closed` for a closed persona
        """
        if row.state == "closed": raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
        async with self.get_wake_lock( row.persona_id ):                                   # one wake, one launch, for each persona at a time
            row = self.registry.get_row( row.persona_id )                                  # read again under the lock: a dismissal may have closed it meanwhile
            if row.state == "closed": raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
            session = self.sessions.get( row.persona_id )
            woken   = session is None
            try:
                if woken: session = await self.wake_session( row )
                await session.deliver( message, via )
            finally:
                if woken: self.resume_catch_up( row.persona_id )                           # a catch-up skipped at connect, for want of a session
            await self.record_process( row.persona_id, session )
            return len( session.collab.inbox.queue )

    def get_wake_lock( self, persona_id ):
        """Ensures: the one lock under which the persona's session is woken, stopped or replaced (deliver, respin, dismissal)."""
        return self.wake_locks.setdefault( persona_id, asyncio.Lock() )

    def resume_catch_up( self, persona_id ):
        """Ensures: the catch-up the persona's socket skipped at its connect for want of a session is run, if one was skipped; True when one started."""
        return self.sockets is not None and self.sockets.resume_catch_up( persona_id )

    def can_fit_wake( self, row ):
        """Ensures: True when the persona already has a process, or one more of its engine fits the memory budget (host capacity spec, check 4)."""
        from uhw_kernel.capacity import count_fitting
        if row.process_id is not None: return True
        configuration = self.state.admission_reader.get_current()
        return count_fitting( row.engine, self.registry.list_rows(), self.state.runtime.host_config, configuration.memory ) >= 1

    # ------------------------------------------------------------------ the sockets (E1, E4)

    def get_sockets( self ):
        """
        Requires: `sender_timeout_seconds` is set, and state holds `connection.url`, `key` and `values` with the sign-in section
        Ensures : the one PersonaSockets of this host, built with the one SignInGate on first use
        """
        if self.sockets is None:
            section = self.state.values[ SIGN_IN_SECTION ]
            self.sockets = PersonaSockets( SocketCollaborators(
                url=self.state.connection.url, key=self.state.key, timeout_seconds=self.sender_timeout_seconds, section=section,
                read_credentials=lambda: read_service_login( self.home, section ), gate=SignInGate(),
                write_record=self.write_persona_record, post_card=self.post_card, get_inbox=self.get_inbox, deliver=self.deliver_frame,
                deliver_pulled=self.deliver_pulled,
                **self.socket_stand_ins ) )
        return self.sockets

    def get_inbox( self, persona_id ):
        """Ensures: the persona's Inbox as its session holds it now, or None when it has no session."""
        session = self.sessions.get( persona_id )
        return None if session is None else session.collab.inbox

    async def deliver_pulled( self, persona_id, message ):
        """Ensures: a message the catch-up fetched is delivered as a live one is (`deliver`, via `pull`); a closed or unknown persona raises."""
        await self.deliver( self.registry.get_row( persona_id ), message, "pull" )

    async def deliver_frame( self, persona_id, event_type, event_data ):
        """Ensures: the frame is handed to `frame_delivery.deliver_frame`, which Seat 2 owns; returns its word or None."""
        return await frame_delivery.deliver_frame( self, persona_id, event_type, event_data )

    def start_socket( self, row ):
        """
        Requires: called on the kernel's event loop, for a row that is not closed
        Ensures : the persona holds its socket (once); with no sender time limit named, or for a closed row, no socket is started
                  and False is returned
        """
        if self.sender_timeout_seconds is None or not holds_socket( row.state ): return False
        return self.get_sockets().start( row.persona_id, row.voice_persona )

    def start_open_sockets( self ):
        """
        Requires: called on the kernel's event loop as the kernel begins to serve, after the take-overs
        Ensures (row 239, ruling 4, and detail 5 of row 242):
            - every row that is not closed holds its socket, whether or not its take-over succeeded and with or without an engine
              (a hibernated row included); a message that arrives for one with no engine wakes it through `deliver`
            - returns the persona ids whose socket was started here (none already held, none with no sender time limit named)
        """
        return [ row.persona_id for row in self.registry.list_rows() if self.start_socket( row ) ]

    async def end_socket( self, persona_id ):
        """Ensures: the persona's socket, if it holds one, is closed (a dismissal); True when it held one."""
        return self.sockets is not None and await self.sockets.end( persona_id )

    async def close_sockets( self ):
        """Ensures: every socket is closed (the kernel's stop)."""
        if self.sockets is not None: await self.sockets.close()

    # ------------------------------------------------------------------ dismiss, respin, adopt

    async def stop_session( self, row, by, drain_seconds=0 ):
        """Ensures: the persona's engine is stopped (a busy one given `drain_seconds`, then SIGTERM, then SIGKILL) and its descriptors removed; returns the stop's outcome or None when it had no session."""
        session = self.sessions.get( row.persona_id )
        self.release_descriptors( row.persona_id )
        if session is None: return None
        outcome = await session.stop( by=by, drain_seconds=drain_seconds )
        launch  = self.launch_kills.get( row.persona_id )               # kept, not dropped: the engine's end may still read it
        if launch is not None: launch.stop()                            # the watch ends when the persona is stopped (row 206, point 1)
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
            async with self.get_wake_lock( row.persona_id ):                            # no message wakes the engine again while it is stopped and closed
                outcome = await self.stop_session( row, "dismissal" )
                self.registry.update_row( row.persona_id, { "state": "closed", "closed_at": self.clock.time(), "closed_reason": "dismissed", "process_id": None,
                                                            "dismiss": { "status": "done", "stop": outcome } } )
            await self.end_socket( row.persona_id )
        except Exception as error:                                      # a row never stays `dismissing`: the persona is alive and says why it is not gone
            self.registry.update_row( row.persona_id, { "state": "idle", "dismiss": { "status": "failed", "error": f"{type( error ).__name__}: {error}" } } )

    async def begin_respin( self, row, trigger ):
        """
        Ensures (fleet spec, Section 8; the memento handshake is named in the module's docstring):
            - `respin.requested { trigger }` is written, the engine stopped, the conversation cleared and a session started on the same id, tree and manifest; the row is `idle` again
        """
        self.write_persona_record( row.persona_id, "respin.requested", { "trigger": trigger } )
        try:
            async with self.get_wake_lock( row.persona_id ):                            # no message builds a second session while this one is replaced
                row = self.registry.get_row( row.persona_id )                           # read again under the lock: a dismissal queued ahead of it wins
                if row.state in ( "closed", "dismissing" ):
                    self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "respin_after_dismissal", "error": None } )
                    return
                await self.stop_session( row, "respin" )
                self.registry.update_row( row.persona_id, { "conversation_id": None, "process_id": None, "pressure": None, "state": "respinning" } )
                row     = self.registry.get_row( row.persona_id )
                session = await self.wake_session( row )
                self.resume_catch_up( row.persona_id )                                  # a sessionless persona respun: its skipped catch-up runs now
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
            self.start_socket( row )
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
