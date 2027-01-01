"""
Prepare and run the kernel's serving lifecycle and control API.

`prepare_service` runs before `kernel.started` is written. It loads the registry, claims the socket, reads the descriptor store, and applies the reattach plan. A newer registry schema or a live kernel on the socket causes a refusal; a dead socket file is removed. `serve_kernel` runs next, serving the control API on the mode 0600 socket and emitting `READY=1`. It runs the watchdog and meter tasks and handles SIGTERM and SIGUSR1 for restarts.

`persona_host.PersonaHost` manages engines, and serving adopts each `reattach` row once the socket is up. This module imports nothing from lupin, using only the standard library, uvicorn, and this package.
"""

import asyncio
import contextlib
import fcntl
import json
import os
import signal
import socket
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import uvicorn

from uhw_kernel.api import KernelServices, build_application
from uhw_kernel.card_post import silence_card
from uhw_kernel.config.kernel_settings import POST_TIMEOUT, requires_every_safeguard
from uhw_kernel.control_api import API_MINIMUM, KernelError, PeerProtocol
from uhw_kernel.gate_reader import CAP_SETTING, READER_SETTING, STRINGS, choose_readers
from uhw_kernel.gate_reading import GateReading
from uhw_kernel.gate_rules import build_rules
from uhw_kernel.gate_settlement import build_settle_gate
from uhw_kernel.vetting import find_vetted_engines_path
from uhw_kernel.lupin_connection import load_lupin_connection
from uhw_kernel.engine_account_host import run_meter_loop
from uhw_kernel.archive_sweep import build_archive_sweep_action, get_archive_directory
from uhw_kernel.job_table import build_job_table
from uhw_kernel.kernel_clock import format_precise_time, format_time, get_now, get_zone, read_seconds
from uhw_kernel.manager_advice import INFO, build_count, build_human_card
from uhw_kernel.lifecycle import ( PASSAGE_STATES, SETTLED_KIND, STOPPED_WORD, DescriptorStore, build_descriptor_names, find_names_to_release, is_engine_living, plan_reattach,
                                   get_stop_card_wait_seconds, settle_row_in_passage )
from uhw_kernel.persona_host import PersonaHost, is_process_alive
from uhw_kernel.registry import Registry, RegistryError
from uhw_kernel.scope_ending import RECORD_KIND as SCOPE_ENDED_KIND, end_scopes_at_start, run_scope_command
from uhw_kernel.session_log import SessionLog

SOCKET_NAME        = "kernel.sock"
LOCK_SUFFIX        = ".lock"                                      # the lock file sits beside the socket and is never removed: the lock lives on the open file, not the name
REGISTRY_NAME      = "registry.json"
STOP_RESULT_NAME   = "stop-result"                                # the unit's `ExecStopPost=` writes `SERVICE_RESULT` here, beside the registry
BOOT_ID_PATH       = "/proc/sys/kernel/random/boot_id"
START_REASONS      = ( "restart", "stop", "crash", "watchdog", "boot" )
KERNEL_DIRECTORY   = ".lupin/kernel"
PROBE_SECONDS      = 2.0
BIND_GRACE_SECONDS = 1.0                                          # a socket file younger than this may belong to a kernel between bind and listen
RETRY_SECONDS      = 0.1
READY_NOTIFICATION = "READY=1\n"
CLOCK_SHAPE        = "%H:%M:%S"                                   # the time on the start's card, in the application's zone, as a kernel block carries it (rows 291 and 282)
LATER_MEMORY_FIELDS = ( "budget_bytes", "committed_bytes", "slice_current_bytes", "psi_some_avg60", "under_pressure" )   # Phase 2, with the capacity check: null until then (S2-K1)


class ServiceRefused( Exception ):
    """A refusal of the serving steps: one sentence for standard error, exit 78 and no retry."""


@dataclass
class ServiceContext:
    """
    Context handed from `prepare_service` to `serve_kernel`.

    Holds the registry, socket path, and figures of `kernel.started`.
    """
    registry       : object
    socket_path    : str
    log_directory  : str
    store          : object
    later_fields   : dict
    plan           : dict = field( default_factory=dict )
    started_at     : str  = ""
    lock_descriptor: Optional[ int ] = None                          # the socket lock, held from before the registry is read to the end of `serve_kernel`


def get_kernel_directory( home ):
    """Ensures: the kernel's own folder, `<home>/.lupin/kernel`, as text."""
    return str( Path( home ) / KERNEL_DIRECTORY )


def probe_kernel( path, timeout=PROBE_SECONDS ):
    """
    Probe a kernel Unix socket with `GET /health` and return its process ID.

    Requires:
        - path is the socket file of a kernel

    Ensures:
        - returns the process ID from the live kernel response, or 0 if absent or invalid
        - returns None when the socket does not answer

    Raises:
        - nothing
    """
    try:
        with socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ) as connection:
            connection.settimeout( timeout )
            connection.connect( path )
            connection.sendall( b"GET /health HTTP/1.0\r\nHost: kernel\r\n\r\n" )
            received = b""
            while chunk := connection.recv( 4096 ): received += chunk
    except OSError:
        return None
    try:
        return int( json.loads( received.split( b"\r\n\r\n", 1 )[ 1 ] ).get( "process_id" ) or 0 )
    except ( IndexError, ValueError, TypeError ):
        return 0


def claim_socket( path, probe=probe_kernel, grace_seconds=BIND_GRACE_SECONDS, wait=time.sleep ):
    """
    Ensure only one kernel claims the socket path, removing any stale socket file.

    A refused probe cannot tell a dead file from a kernel that has bound the socket and not yet begun to listen. A file younger than
    `grace_seconds` is probed again every `RETRY_SECONDS`. It is removed only when no probe answers and the grace has passed. The total wait never
    exceeds `grace_seconds`, even for a file dated ahead of the clock. An older file is stale at once, so a restart is not delayed.

    Requires:
        - grace_seconds is not negative; wait is a function taking seconds

    Ensures:
        - an absent path is left untouched
        - a stale socket file with no answering kernel, and older than the grace, is removed at once
        - a fresh socket file is removed only after probes across the remaining grace all found no kernel
        - the total time waited is at most grace_seconds, whatever the file's timestamp

    Raises:
        - ServiceRefused when another kernel answers on the path, naming its process if known
    """
    if not os.path.exists( path ): return
    other  = probe( path )
    waited = 0.0
    while other is None:
        try:
            remaining = min( grace_seconds - ( time.time() - os.stat( path ).st_mtime ), grace_seconds - waited )   # a file dated ahead of the clock cannot extend the wait
        except FileNotFoundError:
            return
        if remaining <= 0:
            with contextlib.suppress( FileNotFoundError ): os.unlink( path )
            return
        pause = min( RETRY_SECONDS, remaining )
        wait( pause )
        waited += pause
        other  = probe( path )
    raise ServiceRefused( f"another kernel is already serving {path}" + ( f" (process {other})" if other else "" ) )


def take_socket_lock( path, probe=probe_kernel ):
    """
    Take the exclusive lock on the kernel directory, held until the kernel has written.

    Between the claim and the bind, and again between the bind and the listen, `claim_socket` finds no live socket. Asyncio's Unix-server bind
    deletes any file at the path. A second kernel starting in that window would delete the first one's live socket.
    The lock is an `flock` on `<path>.lock`. The operating system releases it when the process dies.

    Requires:
        - the directory of path exists

    Ensures:
        - returns the open file descriptor holding the lock; it is not inherited by child processes
        - the lock file is created with mode 0600 and is never removed

    Raises:
        - ServiceRefused when another kernel holds the lock, naming its process if it answers on the path
    """
    descriptor = os.open( path + LOCK_SUFFIX, os.O_CREAT | os.O_RDWR, 0o600 )
    try:
        fcntl.flock( descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB )
    except BlockingIOError:
        os.close( descriptor )
        other = probe( path )
        raise ServiceRefused( f"another kernel is already serving {path}" + ( f" (process {other})" if other else "" ) ) from None
    except BaseException:
        os.close( descriptor )
        raise
    return descriptor


def release_socket_lock( context ):
    """
    Release the socket lock a `ServiceContext` holds.

    Ensures:
        - the lock is released and `context.lock_descriptor` is None; calling it again does nothing

    Raises:
        - nothing
    """
    if context.lock_descriptor is None: return
    with contextlib.suppress( OSError ): os.close( context.lock_descriptor )
    context.lock_descriptor = None


def find_previous_run_records( log_directory ):
    """
    Find the previous run's own `kernel.started` and `kernel.stopping` lines in the log.

    The previous run is the one that wrote the log's newest `kernel.started`. A `kernel.stopping` is that run's only when written after
    that line. An older one is another run's and is not read (row 278, sentence 1).

    Requires:
        - log_directory is the kernel's log folder; segment names sort in the order they were written

    Ensures:
        - returns None when the log holds no `kernel.started` (a first start)
        - otherwise returns { "started": the envelope of the newest `kernel.started`, "stopping": the envelope of the newest
          `kernel.stopping` written after it, or None when the run left none }
        - a line that is not JSON, or has no `data` object, is skipped

    Raises:
        - nothing
    """
    stopping_after = None                                         # the newest stopping line in the segments newer than the one being read
    for segment in sorted( Path( log_directory ).glob( "*.jsonl" ), reverse=True ):
        started, stopping = None, None
        for line in segment.read_text( encoding="utf-8", errors="replace" ).splitlines():
            is_started  = '"kind":"kernel.started"' in line
            is_stopping = '"kind":"kernel.stopping"' in line
            if not is_started and not is_stopping: continue
            try:
                envelope = json.loads( line )
            except ValueError:
                continue
            if not isinstance( envelope, dict ) or not isinstance( envelope.get( "data" ), dict ): continue
            if is_started:
                started, stopping = envelope, None
            else:
                stopping = envelope
        if started is not None:
            return { "started": started, "stopping": stopping_after if stopping_after is not None else stopping }
        if stopping_after is None: stopping_after = stopping
    return None


def read_previous_run( log_directory, zone ):
    """
    Return the previous run's own `kernel.stopping`, for `kernel.started`'s `previous_run`.

    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns a dict with `stopped_at` and `reason` from the newest `kernel.stopping` written after the previous run's `kernel.started`
        - `stopped_at` is local time in zone to the microsecond, also for a line an older kernel wrote with `Z`
        - returns None on a first start, and when the previous run left no `kernel.stopping` of its own (an older run's is not read)

    Raises:
        - nothing
    """
    records = find_previous_run_records( log_directory )
    if records is None or records[ "stopping" ] is None: return None
    stopping = records[ "stopping" ]
    return { "stopped_at": format_precise_time( read_seconds( stopping[ "timestamp" ], zone ), zone ), "reason": stopping[ "data" ].get( "reason" ) }


def read_previous_start( log_directory ):
    """
    Return what the start's reason needs of the previous run, from that run's own records.

    Requires:
        - log_directory is the kernel's log folder; segment names sort in the order they were written

    Ensures:
        - returns None when the log holds no `kernel.started` (a first start)
        - otherwise returns { "stopping_reason": "stop" or "restart" from the run's own `kernel.stopping`, or None when it left none or
          wrote any other reason (`crashed` included: no clean stop, row 278, sentence 2),
          "boot_id": the `boot_id` its `kernel.started` carried, or None when it carried none }

    Raises:
        - nothing
    """
    records = find_previous_run_records( log_directory )
    if records is None: return None
    reason = None if records[ "stopping" ] is None else records[ "stopping" ][ "data" ].get( "reason" )
    return { "stopping_reason": reason if reason in ( "stop", "restart" ) else None, "boot_id": records[ "started" ][ "data" ].get( "boot_id" ) }


def read_boot_id( path=BOOT_ID_PATH ):
    """
    Read the host's boot identifier.

    Ensures:
        - returns the host's boot identifier, stripped, for `kernel.started`'s `boot_id`
        - returns None when the file cannot be read

    Raises:
        - nothing
    """
    try:
        return Path( path ).read_text( encoding="utf-8" ).strip() or None
    except ( OSError, UnicodeDecodeError ):
        return None


def read_stop_result( directory ):
    """
    Read and remove the word the unit wrote after its last stop.

    Requires:
        - directory is the kernel's folder, the one that holds `registry.json`

    Ensures:
        - returns the first line of `stop-result`, stripped (`SERVICE_RESULT`: `success`, `watchdog`, `signal`, ...)
        - returns None when the file is absent or unreadable
        - the file is removed whenever it exists, read or not

    Raises:
        - nothing
    """
    path = Path( directory ) / STOP_RESULT_NAME
    try:
        word = path.read_text( encoding="utf-8" ).splitlines()[ 0 ].strip()
    except ( OSError, UnicodeDecodeError, IndexError ):
        word = None
    with contextlib.suppress( OSError ): path.unlink()
    return word


def decide_start_reason( previous_run, current_boot_id, stop_result ):
    """
    Name why the kernel is starting, for the card of a start that is not the first.

    Copied from `kernel_7_review_rulings.py`, the reference module of the kernel lifecycle spec's amendment for row 277
    (`src/rnd/v0.0.1/specs/2026.11.10-t08-kernel-lifecycle-spec.md`).

    Requires:
        - previous_run is None on a first start, else what `read_previous_start` returns: `stopping_reason`
          ("stop", "restart" or None when the run left no `kernel.stopping`) and `boot_id` (None when the run's `kernel.started` carried none)
        - stop_result is the word the unit wrote after its last stop, or None

    Ensures:
        - returns None on a first start; otherwise one of START_REASONS
        - a changed boot identifier wins over every other fact; a previous run with no `boot_id` is never `boot`

    Raises:
        - nothing
    """
    if previous_run is None:
        return None
    previous_boot_id = previous_run[ "boot_id" ]
    if previous_boot_id is not None and previous_boot_id != current_boot_id:
        return "boot"
    stopping_reason = previous_run[ "stopping_reason" ]
    if stopping_reason in ( "restart", "stop" ):
        return stopping_reason
    if stop_result == "watchdog":
        return "watchdog"
    return "crash"


def count_personas( count ):
    """
    Name a count of personas, agreeing with one.

    Requires:
        - count is a whole number, 0 or more

    Ensures:
        - returns "<count> persona" for 1 and "<count> personas" for every other count, nought included

    Raises:
        - nothing
    """
    return build_count( count, "persona" )


def build_stop_card( drained, cut, killed ):
    """
    Build the human's card of a plain stop, posted once the drain has ended.

    Requires:
        - drained, cut and killed are the counts `kernel.stopped` carries; each persona stopped is in exactly one

    Ensures:
        - returns the card in the kernel lifecycle spec's words, at priority `low`, silenced (`suppress_ding` True, row 302):
          "Kernel stopping: <n> personas drained, <m> cut." when killed is 0, and
          "Kernel stopping: <n> personas drained, <m> cut, <k> killed." when it is not (rows 291 and 282)
        - the noun is "persona" when drained is 1

    Raises:
        - nothing
    """
    clause = f", {killed} killed" if killed != 0 else ""
    return silence_card( build_human_card( INFO, f"Kernel stopping: {count_personas( drained )} drained, {cut} cut{clause}." ) )


def build_start_card( now, zone, reason, reattached, resume_pending, crash_looping ):
    """
    Build the human's card of a start that is not the first.

    Requires:
        - now is epoch seconds; zone is the application's zone
        - reason is the start's `start_reason`, one of `restart`, `stop`, `crash`, `watchdog` and `boot`
        - reattached, resume_pending and crash_looping are counts of rows once the take-overs have run

    Ensures:
        - returns the card in the spec's words ("Kernel restarted at <HH:MM:SS> (<reason>): <n> personas reattached,
          <m> resume on their next message, <k> crash-looping."), at priority `low`, silenced (`suppress_ding` True, row 302)
        - the time is the hour, minute and second in the application's zone, with no date and no offset (rows 291 and 282)
        - the noun is "persona" when reattached is 1; the middle clause reads "1 resumes on its next message" when
          resume_pending is 1

    Raises:
        - nothing
    """
    resumed = "1 resumes on its next message" if resume_pending == 1 else f"{resume_pending} resume on their next message"
    return silence_card( build_human_card( INFO, f"Kernel restarted at {get_now( zone, now ).strftime( CLOCK_SHAPE )} ({reason}): "
                                                 f"{count_personas( reattached )} reattached, {resumed}, {crash_looping} crash-looping." ) )


def kill_engine( process_id ):
    """
    End a living engine a start settles, at once and with no drain (decision 28, detail 2).

    A boxed engine needs nothing more. Its process is bubblewrap, whose exit ends the whole box.
    The one-process fallback means the box is gone, or `end_scopes_not_taken_back` covers it.
    See how a boxed engine is stopped, Sections 2 and 5; the second half is inferred, unmeasured.

    Requires:
        - process_id names an engine `is_engine_living` judged living: its process exists and its three pipes were handed back

    Ensures:
        - SIGKILL goes to the engine's process group (the engine is started in a session of its own), else to the process alone
        - a process already gone, or not the kernel's to signal, is ignored

    Raises:
        - nothing
    """
    try:
        os.killpg( process_id, signal.SIGKILL )
    except ( ProcessLookupError, PermissionError ):
        with contextlib.suppress( ProcessLookupError, PermissionError ): os.kill( process_id, signal.SIGKILL )


def settle_rows_in_passage( registry, inherited, now, alive=is_process_alive, kill=kill_engine ):
    """
    Settle every row a killed kernel left `provisioning`, `dismissing` or `respinning`.

    Decision 28, as the kernel lifecycle spec's Section 5 places it: after the descriptor store is read, before the reattach plan.

    Requires:
        - registry is loaded; inherited is { name: descriptor } as the descriptor store handed it back; now is epoch seconds

    Ensures:
        - each such row is updated with `settle_row_in_passage`'s fields; a living engine it names (by `is_engine_living`, the reattach
          plan's own test) is killed first and the record and `dismiss.stop` read `killed`; a process number alone is never killed
        - returns one `registry.row_settled` payload for each settled row, `persona_id` first, in the registry's order
        - rows in no state of passage are untouched

    Raises:
        - nothing
    """
    settled = []
    for row in registry.list_rows( include_trials=True ):
        if row.state not in PASSAGE_STATES and not ( row.trial and row.state != "closed" ): continue      # a trial row found open is settled as a row in passage
        handed  = all( name in inherited for name in build_descriptor_names( row.persona_id ) )
        living  = is_engine_living( row.process_id, row.process_id is not None and alive( row.process_id ), handed )
        if living: kill( row.process_id )
        fields, record = settle_row_in_passage( row.state, row.conversation_id, now, STOPPED_WORD if living else None, row.trial )
        registry.update_row( row.persona_id, fields )
        settled.append( { "persona_id": row.persona_id, **record } )
    return settled


def end_scopes_not_taken_back( registry, plan, makes_scopes, run ):
    """
    End the memory scope of every row this start does not take back (row 264).

    Called after the reattach plan is applied and before any engine is adopted or woken.

    Requires:
        - plan is what `apply_start_plan` returned; run( argv, seconds ) is `scope_ending.run_scope_command` or a stand-in

    Ensures:
        - the rows are the settled ones and those the plan marked `resume_pending`, in the registry's order
        - a settled row's `state_found` is its state before the settling; any other row's is its state now
        - returns one `session.scope_ended` payload for each scope found and ended; on a host that makes no scopes, runs nothing

    Raises:
        - nothing
    """
    rows   = registry.list_rows( include_trials=True )
    before = { record[ "persona_id" ]: record[ "found" ] for record in plan[ "settled" ] }
    states = { row.persona_id: before.get( row.persona_id, row.state ) for row in rows }
    return end_scopes_at_start( [ row.persona_id for row in rows ], list( before ), plan[ "resume_pending" ], states, makes_scopes, run )


def apply_start_plan( registry, store, alive=is_process_alive, kill=kill_engine, now=None ):
    """
    Read the descriptor store, settle the rows in passage, then apply the reattach plan.

    The plan runs on the rows as settled, so it reattaches none of them.

    Requires:
        - registry is loaded and store is a DescriptorStore.
        - now is epoch seconds for the settled rows' `closed_at`, or None for the host's time now.

    Ensures:
        - Rows found `provisioning`, `dismissing` or `respinning` are settled first (`settle_rows_in_passage`), so none is reattached.
        - Rows marked `resume_pending` with a process get `process_id: None` and `resume_reason: kernel_restart`.
        - Stray descriptors are closed, a settled row's among them, and each is removed from the store by its name
          (`find_names_to_release`): one `FDSTOREREMOVE=1` for each name the start closes.
        - Rows marked `reattach` stay unchanged for `serve_kernel` to adopt; failed adoption marks them `resume_pending` there.
        - Returns { reattach: { id: { name: descriptor } }, resume_pending: [ ids ], crash_looping: [ ids ], settled: [ payloads ] }.

    Raises:
        - nothing
    """
    inherited       = store.read_inherited()
    settled         = settle_rows_in_passage( registry, inherited, time.time() if now is None else now, alive, kill )
    plan, stray     = plan_reattach( registry.list_rows(), inherited, alive )
    reattach, pending = {}, []
    for persona_id, decision in plan.items():
        if decision == "reattach":
            reattach[ persona_id ] = { name: inherited[ name ] for name in build_descriptor_names( persona_id ) }
            continue
        pending.append( persona_id )
        if registry.get_row( persona_id ).process_id is not None: registry.update_row( persona_id, { "process_id": None, "resume_reason": "kernel_restart" } )
    for descriptor in stray:
        with contextlib.suppress( OSError ): os.close( descriptor )
    for name in find_names_to_release( inherited, [ name for names in reattach.values() for name in names ] ): store.remove( name )   # closed and removed by name (row 284, question 4)
    return { "reattach": reattach, "resume_pending": pending,
             "crash_looping": [ row.persona_id for row in registry.list_rows() if row.crash_looping ], "settled": settled }


def prepare_service( state, home, store=None, probe=probe_kernel, alive=is_process_alive, boot_id_path=BOOT_ID_PATH ):
    """
    Load the registry, claim the socket, and apply the start plan.

    Requires:
        - state is the result of run_start_checks.
        - home is the kernel account's home directory.
        - boot_id_path is the host's boot identifier file (a test passes its own).

    Ensures:
        - Returns a ServiceContext with the loaded registry, socket path, and start plan.
        - the context holds the socket lock, taken before the registry is read, until `serve_kernel` has flushed it and closed the log; a refused start holds none.
        - later_fields holds previous_run, reattached, resume_pending, crash_looping, schema_migrated_from, boot_id and start_reason.
        - start_reason is `decide_start_reason` of the previous run in the log, this boot identifier and the unit's `stop-result`, which is
          read and removed after the socket is claimed, so that a refused start leaves it in place.
        - Counts in later_fields reflect what the start plan found.

    Raises:
        - ServiceRefused when app timezone is missing or unknown, checked before touching disk.
        - ServiceRefused when the registry cannot be read or migrated.
        - ServiceRefused when a live kernel already holds the socket, or holds its lock, taken before the registry is read and held until its registry is flushed and its log closed.
    """
    try:
        zone = get_zone( state.pairs )
    except KernelError as error:
        raise ServiceRefused( error.message ) from error
    directory     = get_kernel_directory( home )
    socket_path   = os.path.join( directory, SOCKET_NAME )
    log_directory = os.path.join( directory, "log" )
    store         = DescriptorStore() if store is None else store
    os.makedirs( directory, mode=0o700, exist_ok=True )              # the socket is unreachable to others whatever mode its own file has while it is bound
    os.chmod( directory, 0o700 )
    registry        = Registry( os.path.join( directory, REGISTRY_NAME ) )
    lock_descriptor = take_socket_lock( socket_path, probe )         # before the registry is read, and held until `serve_kernel` has flushed it: one kernel at a time owns the directory
    try:
        try:
            registry.load()
        except RegistryError as error:
            raise ServiceRefused( str( error ) )
        claim_socket( socket_path, probe )
        stop_result = read_stop_result( directory )                  # read and removed only once no refusal can follow
        boot_id     = read_boot_id( boot_id_path )
        plan = apply_start_plan( registry, store, alive )
        registry.flush()
    except BaseException:
        os.close( lock_descriptor )
        raise
    later = { "previous_run": read_previous_run( log_directory, zone ), "reattached": len( plan[ "reattach" ] ),
              "resume_pending": len( plan[ "resume_pending" ] ), "crash_looping": plan[ "crash_looping" ],
              "schema_migrated_from": registry.migrated_from, "boot_id": boot_id,
              "start_reason": decide_start_reason( read_previous_start( log_directory ), boot_id, stop_result ) }
    return ServiceContext( registry, socket_path, log_directory, store, later, plan, format_time( time.time(), zone ), lock_descriptor )


def build_services( state, fields, context, write_kernel_record, host, state_name="starting", jobs=None, gate_rules=(), settle_gate=None, gate_reading=None ):
    """
    Build the KernelServices backing the control API.

    Ensures:
        - returns a KernelServices whose engine operations delegate to `host` (a `PersonaHost`)
        - `jobs`, the kernel's `JobTable` when given, backs `GET /jobs`, `POST /jobs/{name}/run` and `/status`'s `jobs`
        - `gate_rules`, `settle_gate` and `gate_reading` are what `build_gate_wiring` gives; with the defaults the gate allows every call
        - `/status`'s `host.memory` names the five fields beyond `total_bytes` as null until the capacity check is built
        - `/status`'s `engine_account` is the monitor's `build_status`, None where no engine account is monitored
        - `/status`'s `host.oomd` is `fields[ "oomd" ]`, read once at the start; its `sockets` is `host.count_sockets()` at each read

    Raises:
        - nothing
    """
    figures = lambda: { "kernel": { "version": fields[ "version" ], "process_id": os.getpid(), "started_at": context.started_at,
                                    "settings_sha256": state.settings_sha256, "settings_changed_since_start": False,
                                    "invariants": fields[ "invariants" ], "previous_run": fields[ "previous_run" ] },
                        "start": { key: fields[ key ] for key in ( "reattached", "resume_pending", "crash_looping", "schema_migrated_from" ) } | { "upgrade_pending": [] },
                        "host": { "class": state.values[ "kernel host class" ], "persona_account_privileged": state.account_privileged, "can_scope": host.use_scope,
                                  "slice_bound": fields[ "slice_bound" ], "oomd": fields[ "oomd" ], "memory": { "total_bytes": state.runtime.host_config.total_bytes } | dict.fromkeys( LATER_MEMORY_FIELDS ) },
                        "sockets": host.count_sockets(), "jobs": [] if jobs is None else jobs.describe_status_jobs(),
                        "engine_account": None if state.monitor is None else state.monitor.build_status( state.admission_reader.configuration.overage ) }
    return KernelServices(
        state=state_name, version=fields[ "version" ], process_id=os.getpid(), started_at=context.started_at, host_can_scope=host.use_scope,
        registry=context.registry, sessions=host.sessions, reader=state.admission_reader,
        write_kernel_record=write_kernel_record, write_persona_record=host.write_persona_record,
        resolve_requests=host.resolve_requests, provision=host.provision, begin_dismissal=host.begin_dismissal,
        begin_respin=host.begin_respin, end_respin_wait=lambda persona_id: host.end_handshake( persona_id, "now" ), has_room_to_wake=host.has_room_to_wake, deliver=host.deliver, describe_status=figures,
        interrupt_hold_seconds=int( state.values[ "kernel interrupt hold seconds" ] ), idempotency_minutes=int( state.values[ "kernel idempotency minutes" ] ),
        build_capacity=host.build_capacity, build_quota=host.build_quota, read_settings=host.read_settings, jobs=jobs,
        every_safeguard_required=requires_every_safeguard( state.values[ "kernel host class" ] ), gate_rules=gate_rules, settle_gate=settle_gate,
        read_owed_rows=host.find_owed_reader(), hold_maximum_seconds=int( state.values[ "kernel turn end hold max seconds" ] ), gate_reading=gate_reading, is_vetting=host.is_vetting, advise_undelivered=host.advise_undelivered,
        list_engines=host.describe_engines, force_vetting=host.start_forced_vetting )


def build_gate_wiring( state, context, home, write_kernel_record, host, post_card ):
    """
    Build the tool gate's rules and the function that makes their effects.

    Requires:
        - state.pairs holds `kernel lupin url` and `kernel lupin key file`; state.values the reader's setting and the cap.
        - state.trust_gate offers `read_acts`, `match_acts` and `match_file_call` unless the setting is `strings`.
        - context.socket_path is the kernel's own socket; post_card is `CardPoster.post_card`.

    Ensures:
        - Returns ( rules, settle_gate, gate_reading ) from `gate_rules.build_rules` and `gate_settlement.build_settle_gate`.
        - The rules are the deciding reader's table. `gate_reading` is None under `strings`, else a `GateReading` holding the
          witness's table.
        - There is no ticket store yet, so an ask rule refuses plainly.

    Raises:
        - ConfigurationError when the Lupin address or key file is not valid.
    """
    connection      = load_lupin_connection( state.pairs )
    setting         = state.values[ READER_SETTING ]
    decides, beside = choose_readers( setting )
    build_table     = lambda reader: build_rules( home, connection.key_file, connection.url, context.socket_path, API_MINIMUM, None, reader )
    settle_gate     = build_settle_gate( find_vetted_engines_path( home ), write_kernel_record, post_card, host.begin_respin )
    reading         = None
    if setting != STRINGS:
        reading = GateReading( setting, state.trust_gate, state.values[ CAP_SETTING ], home, connection.key_file, host.find_main_checkout_of,
                               write_kernel_record, post_card, build_table( beside ), host.write_persona_record )
    return build_table( decides ), settle_gate, reading


def build_kernel_job_actions( home, values, host ):
    """
    Build the two job actions made outside the job table: memento verify and archive sweep.

    Requires:
        - host is the kernel's `PersonaHost`; values is what `read_kernel_settings` returned

    Ensures:
        - `memento.verify` is `host.run_memento_verify`, which hands its loop work back to the loop itself
        - `archive.sweep` sweeps `<home>/.lupin/archive` by `kernel archive retention days`

    Raises:
        - KeyError when `kernel archive retention days` is missing from values
    """
    return { "memento.verify": host.run_memento_verify,
             "archive.sweep" : build_archive_sweep_action( get_archive_directory( home ), values[ "kernel archive retention days" ] ) }


async def ping_watchdog( store, stop ):
    """
    Send watchdog keepalives to systemd until stop is set.

    Ensures:
        - Sends `WATCHDOG=1` via `store.sender` at half the `WATCHDOG_USEC` interval until `stop` is set.
        - Returns immediately without sending when `WATCHDOG_USEC` is unset or non-positive.

    Raises:
        - ValueError when `WATCHDOG_USEC` is not an integer.
    """
    microseconds = int( os.environ.get( "WATCHDOG_USEC", "0" ) or 0 )
    if microseconds <= 0: return
    while not stop.is_set():
        store.sender( "WATCHDOG=1\n", [] )
        with contextlib.suppress( asyncio.TimeoutError ): await asyncio.wait_for( stop.wait(), timeout=microseconds / 2_000_000 )


def count_running_engines( registry ):
    """
    Count the engines the kernel is running, for the stop's record.

    Requires:
        - registry is loaded

    Ensures:
        - Returns ( how many rows name a process, how many of those are busy ).
        - A running vetting trial is counted, since its engine uses memory like any other; the fleet's caps never count it.

    Raises:
        - nothing
    """
    live = [ row for row in registry.list_rows( include_trials=True ) if row.process_id is not None ]
    return len( live ), len( [ row for row in live if row.state == "busy" ] )


async def stop_every_session( host, registry, runtime, began ):
    """
    Stop every live session at once: the plain stop's one sequencer.

    Requires:
        - host is the persona host; registry its registry; runtime the RuntimeSettings
        - began is the stop's beginning, one `time.monotonic()` reading

    Ensures:
        - each session is stopped through `host.stop_for_kernel` with `kernel stop drain seconds` less the time since `began`
          (never below nought) and `kernel stop grace seconds`, all together, so two busy engines end inside one bound and not two
        - returns the outcomes (`drained`, `cut`, `killed` or None) in the order of `host.sessions`

    Raises:
        - whatever a stop raises; `Session.stop` raises nothing
    """
    left = max( 0.0, runtime.stop_drain_seconds - ( time.monotonic() - began ) )
    return list( await asyncio.gather( *[ host.stop_for_kernel( registry.get_row( persona_id ), left, runtime.stop_grace_seconds )
                                          for persona_id in list( host.sessions ) ] ) )


async def serve_kernel( state, fields, context, home, notify_ready=None, host=None, *, sender_timeout_seconds=None, run_scope_command=run_scope_command ):
    """
    Serve the kernel control API until a stop signal or server failure.

    Requires:
        - `state`, `fields`, and `context` hold the initialized kernel startup state.
        - `notify_ready`, when given, replaces the default `READY=1` datagram notification.
        - `host`, when given, replaces the `PersonaHost` built from startup state.
        - `state.card_poster` is the kernel's `CardPoster` instance.
        - `sender_timeout_seconds` is the shared sender timeout, or `None` to defer posting.

    Ensures:
        - When `sender_timeout_seconds` is set, queued cards post once and later cards post immediately.
        - When `sender_timeout_seconds` is `None`, no cards post and queued cards stay queued.
        - The API socket has mode `0600` and state `ready` before `READY=1` is sent.
        - The job table is built from the five jobs and `jobs.json`; its task ticks it once after `READY=1` (the catch-up) and every
          30 seconds after, each action in a worker thread; it ends at the stop, and every forced run ends before the log closes.
        - In-flight card posts finish before the log closes.
        - Each card still queued at shutdown logs one `advice.undelivered` entry.
        - One `registry.row_settled` is logged for each row the start's preparation settled, once the kernel's log is open.
        - Before the control API serves and before any engine is adopted, `end_scopes_not_taken_back` runs, off the loop, with
          `run_scope_command`; one `session.scope_ended` is logged for each scope it ended (row 264).
        - `SIGTERM` and `SIGINT` log `kernel.stopping` (`stop`), drain every session at once, and log `kernel.stopped`.
        - Through the drain the API answers as `stopping`; the personas' Lupin sockets close at its beginning.
        - The server ends, and its socket file is removed, after the last engine; the registry is flushed, then the cards are waited for.
        - `SIGUSR1` logs `kernel.stopping` (`restart`) without touching running engines.
        - When the control API server exits on its own, it logs `kernel.stopping` (`crashed`).
        - Every shutdown path flushes the registry and removes the socket file, then releases the socket lock after the registry flush and the log's close.
        - Returns `"stop"` or `"restart"` after a signal-driven shutdown.

    Raises:
        - `Exception` when the control API server exits on its own with an error.
        - `RuntimeError` when the control API server exits on its own without an error.
    """
    log = SessionLog( context.log_directory, None, state.runtime.log_settings, zone=get_zone( state.pairs ) )
    await log.start()
    write      = lambda kind, data: log.append( kind, data )
    for record in context.plan[ "settled" ]: write( SETTLED_KIND, record )               # carried from the start's preparation to the log, once it is open
    state.card_poster.begin_serving( write, sender_timeout_seconds )
    if host is None:
        host           = PersonaHost( state, context, home, write, state.card_poster.post_card, kernel_version=fields[ "version" ],
                                      sender_timeout_seconds=sender_timeout_seconds, turn_end_settings=state.runtime.turn_end )
        host.run_trial = host.trials.run                              # the kernel's own trial; a host a test hands in keeps its own
    for record in await asyncio.to_thread( end_scopes_not_taken_back, context.registry, context.plan, host.use_scope, run_scope_command ):
        write( SCOPE_ENDED_KIND, record )                   # after the plan, before the API serves: no adopt and no wake can come first
    loop       = asyncio.get_running_loop()
    jobs       = build_job_table( get_kernel_directory( home ), context.log_directory, state.values, get_zone( state.pairs ), context.registry, write, loop,
                                 actions=build_kernel_job_actions( home, state.values, host ) )
    rules, settle_gate, reading = build_gate_wiring( state, context, home, write, host, state.card_poster.post_card )
    services   = build_services( state, fields, context, write, host, jobs=jobs, gate_rules=rules, settle_gate=settle_gate, gate_reading=reading )
    server     = uvicorn.Server( uvicorn.Config( build_application( services ), uds=context.socket_path, http=PeerProtocol, log_level="warning" ) )
    server.capture_signals = contextlib.nullcontext          # the kernel's own two stops, below, are the only signal handlers
    stop       = asyncio.Event()
    reasons    = []
    for number, reason in ( ( signal.SIGTERM, "stop" ), ( signal.SIGINT, "stop" ), ( signal.SIGUSR1, "restart" ) ):
        loop.add_signal_handler( number, lambda reason=reason: ( reasons.append( reason ), stop.set() ) )
    task = asyncio.create_task( server.serve() )
    while not server.started and not task.done(): await asyncio.sleep( 0.02 )
    if task.done(): task.result()
    os.chmod( context.socket_path, 0o600 )
    lost  = host.find_lost_messages()                          # before a take-over's own advice can reach an inbox
    taken = [ await host.adopt( context.registry.get_row( persona_id ), descriptors ) for persona_id, descriptors in context.plan[ "reattach" ].items() ]
    if fields[ "start_reason" ] is not None:                   # every start but the first tells the human why, once its take-overs are known (G7)
        looping = [ row for row in context.registry.list_rows() if row.state != "closed" and row.crash_looping ]
        state.card_poster.post_card( build_start_card( time.time(), get_zone( state.pairs ), fields[ "start_reason" ], taken.count( True ),
                                                       len( context.plan[ "resume_pending" ] ) + len( taken ) - taken.count( True ), len( looping ) ),
                                     level=INFO, word="started" )
    host.start_open_sockets()                                   # every row not closed holds a socket, adopted or not (row 239, ruling 4)
    host.report_lost_messages( lost )
    host.queue_held_first_turns()                              # a first turn held back by the stop is queued again (detail 493)
    services.state = "ready"
    ( notify_ready or ( lambda: context.store.sender( READY_NOTIFICATION, [] ) ) )()
    helpers = [ asyncio.create_task( ping_watchdog( context.store, stop ) ), asyncio.create_task( host.run_memory_sampler( stop ) ),
                asyncio.create_task( host.run_turn_end_pass( stop ) ),
                asyncio.create_task( jobs.run_ticks( stop ) ) ]             # its first tick is the start's catch-up, step 10, after `READY=1`
    if state.monitor is not None:
        helpers.append( asyncio.create_task( run_meter_loop( state.monitor, lambda: state.admission_reader.configuration.overage, home, write, stop ) ) )
    stopper = asyncio.create_task( stop.wait() )
    await asyncio.wait( { task, stopper }, return_when=asyncio.FIRST_COMPLETED )
    began   = time.monotonic()                                  # the stop's beginning: every drain's bound and `duration_ms` count from here (G2)
    crashed = task.done()                                       # the API ended on its own: a kernel with no socket must not look healthy
    if crashed: reasons.append( "crashed" )
    stopper.cancel()
    stop.set()
    services.state = "stopping"                                 # the API answers as `stopping` until the last engine has ended (G5)
    reason         = reasons[ 0 ]
    running, busy  = count_running_engines( context.registry )
    write( "kernel.stopping", { "reason": reason, "running": running, "busy": busy } )
    await host.close_sockets()                                  # the stop's first act: a frame now waits in Lupin and starts no session
    await host.cancel_setups()                                  # a setup command is killed, not waited for, and lets go of its persona's lock
    host.cancel_handshakes()                                    # no re-spin waits out its memento through a stop
    await host.cancel_trials()                                  # a running trial or probe stores nothing and frees its engine's lock before the sessions stop
    for helper in helpers: await helper
    await jobs.wait_for_forced_runs()                           # a forced run's `job.finished` is written before the log closes
    if reason == "stop":
        outcomes = await stop_every_session( host, context.registry, state.runtime, began )
        write( "kernel.stopped", { "drained": outcomes.count( "drained" ), "cut": outcomes.count( "cut" ), "killed": outcomes.count( "killed" ),
                                   "duration_ms": int( ( time.monotonic() - began ) * 1000 ) } )
        state.card_poster.post_card( build_stop_card( outcomes.count( "drained" ), outcomes.count( "cut" ), outcomes.count( "killed" ) ), level=INFO, word="stopping" )   # one card, after the drain (G7)
    server.should_exit = True                                   # the server ends after the last engine, not before (G5)
    failure = None
    try:
        await task
    except Exception as error:
        failure = error
    with contextlib.suppress( FileNotFoundError ): os.unlink( context.socket_path )
    context.registry.flush()                                    # flushed before the cards are waited for (row 277, ruling 2)
    await state.card_poster.wait_for_posts( get_stop_card_wait_seconds( time.monotonic() - began ) )
    state.card_poster.abandon_pending( write )                  # a card still queued or still under way leaves one record, never nothing
    await log.close()
    release_socket_lock( context )                              # last: the socket, the registry and the log are all this kernel's until now
    if crashed: raise failure if failure is not None else RuntimeError( "the control API server ended on its own" )
    return reason


def build_entry_points( home ):
    """
    Build the prepare and serve entry points for the kernel service.

    Ensures:
        - returns a `(prepare, serve)` pair for `main`.
        - `prepare(state, home_directory)` prepares the service and returns the later fields of `kernel.started`.
        - `serve(state, fields)` runs the kernel until it stops.
        - each post is bounded by `kernel lupin post timeout seconds`, read via `kernel_settings.read_kernel_settings`.
        - a `ServiceRefused` from `prepare` maps to exit code 78 in `main`.

    Raises:
        - nothing
    """
    held = {}

    def prepare( state, home_directory ):
        """
        Prepare the service context, store it in held, and return its later fields.

        Ensures:
            - `held["context"]` holds the context returned by `prepare_service`.
            - Returns the `later_fields` attribute of the stored context.

        Raises:
            - nothing
        """
        held[ "context" ] = prepare_service( state, home_directory )
        return held[ "context" ].later_fields

    def serve( state, fields ):
        """
        Run the kernel service on a new asyncio event loop.

        Requires:
            - `held` contains a `"context"` entry.
            - `state.values` contains the configured post timeout.

        Ensures:
            - `serve_kernel` executes to completion with the held context, home, and sender timeout.

        Raises:
            - `KeyError` when `held` lacks `"context"` or `state.values` lacks the timeout.
            - Any exception propagated from `serve_kernel` or `asyncio.run`.
        """
        asyncio.run( serve_kernel( state, fields, held[ "context" ], home, sender_timeout_seconds=state.values[ POST_TIMEOUT ] ) )

    return prepare, serve
