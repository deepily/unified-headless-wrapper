"""
The kernel's serving half (kernel lifecycle spec, Section 5, steps 3 and 5 to 9; Section 3, the reattach plan).

`prepare_service` runs before `kernel.started` is written and gathers what that record's later fields hold: the registry loaded
(a schema newer than the kernel's is a refusal), the one-kernel-per-host check on the socket (a live kernel is a refusal, a dead
file is removed), the descriptor store read, and the reattach plan applied. `serve_kernel` runs after it: the control API on the
socket (mode 0600), `READY=1`, the watchdog task, the meter task, and the two stops (SIGTERM, and SIGUSR1 for a restart).

Engines are started, delivered to, dismissed, re-spun and adopted by `persona_host.PersonaHost`; serving adopts each row the plan marks
`reattach` once the socket is up. Not here (later rows): one WebSocket per persona to Lupin, the job table.

Nothing from lupin is imported. The standard library, uvicorn and this package only.
"""

import asyncio
import contextlib
import json
import os
import signal
import socket
import time
from dataclasses import dataclass, field
from pathlib import Path

import uvicorn

from uhw_kernel.api import KernelServices, build_application
from uhw_kernel.config.kernel_settings import POST_TIMEOUT
from uhw_kernel.control_api import KernelError, PeerProtocol
from uhw_kernel.engine_account_host import run_meter_loop
from uhw_kernel.kernel_clock import format_time, get_zone
from uhw_kernel.lifecycle import DescriptorStore, build_descriptor_names, plan_reattach
from uhw_kernel.persona_host import PersonaHost
from uhw_kernel.registry import Registry, RegistryError
from uhw_kernel.session_log import SessionLog

SOCKET_NAME        = "kernel.sock"
REGISTRY_NAME      = "registry.json"
KERNEL_DIRECTORY   = ".lupin/kernel"
PROBE_SECONDS      = 2.0
READY_NOTIFICATION = "READY=1\n"


class ServiceRefused( Exception ):
    """A refusal of the serving steps: one sentence for standard error, exit 78 and no retry."""


@dataclass
class ServiceContext:
    """What `prepare_service` hands `serve_kernel`: the registry, the socket path and the figures of `kernel.started`."""
    registry       : object
    socket_path    : str
    log_directory  : str
    store          : object
    later_fields   : dict
    plan           : dict = field( default_factory=dict )
    started_at     : str  = ""


def get_kernel_directory( home ):
    """Ensures: the kernel's own folder, `<home>/.lupin/kernel`, as text."""
    return str( Path( home ) / KERNEL_DIRECTORY )


def probe_kernel( path, timeout=PROBE_SECONDS ):
    """
    Requires:
        - path is the socket file of a kernel
    Ensures:
        - returns the process id a live kernel on the socket answers `GET /health` with (0 when it answers without one)
        - returns None when nothing answers: the file is a dead one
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


def claim_socket( path, probe=probe_kernel ):
    """
    One kernel per host (Section 5, step 2).

    Ensures:
        - an absent file is nothing to do; a file nothing answers on is removed
    Raises:
        - ServiceRefused naming the other kernel's process when one answers
    """
    if not os.path.exists( path ): return
    other = probe( path )
    if other is None:
        os.unlink( path )
        return
    raise ServiceRefused( f"another kernel is already serving {path}" + ( f" (process {other})" if other else "" ) )


def read_previous_run( log_directory ):
    """
    Ensures:
        - returns { stopped_at, reason } from the newest `kernel.stopping` record in the kernel's log, or None when the log holds none
          (a first start, or a stop that left no record)
    """
    for segment in sorted( Path( log_directory ).glob( "*.jsonl" ), reverse=True ):
        found = None
        for line in segment.read_text( encoding="utf-8", errors="replace" ).splitlines():
            if '"kind":"kernel.stopping"' not in line: continue
            try:    envelope = json.loads( line )
            except ValueError: continue
            found = { "stopped_at": envelope[ "timestamp" ], "reason": envelope[ "data" ].get( "reason" ) }
        if found is not None: return found
    return None


def is_process_alive( process_id ):
    """Ensures: whether a process with that id exists."""
    try:
        os.kill( process_id, 0 )
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def apply_start_plan( registry, store, alive=is_process_alive ):
    """
    Section 5, step 6: the reattach plan applied.

    Requires:
        - registry is loaded; store is a DescriptorStore

    Ensures:
        - every non-closed row the plan marks `resume_pending` that had a process is set `process_id: None`, `resume_reason: kernel_restart`;
          stray descriptors are closed; a row marked `reattach` is left as it is for `serve_kernel` to adopt (a failed adoption makes it
          `resume_pending` there)
        - returns { reattach: { id: { name: descriptor } }, resume_pending: [ ids ], crash_looping: [ ids ] }
    """
    inherited       = store.read_inherited()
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
    return { "reattach": reattach, "resume_pending": pending,
             "crash_looping": [ row.persona_id for row in registry.list_rows() if row.crash_looping ] }


def prepare_service( state, home, store=None, probe=probe_kernel, alive=is_process_alive ):
    """
    Section 5, steps 3, 5 (the claim) and 6.

    Requires:
        - state is what `run_start_checks` returned; home is the kernel account's home
    Ensures:
        - returns the ServiceContext; its `later_fields` are `previous_run`, `reattached`, `resume_pending`, `crash_looping` and
          `schema_migrated_from`, the counts being what the plan found
    Raises:
        - ServiceRefused for a registry the kernel cannot read or migrate, a live kernel on the socket, or a missing or unknown
          `app timezone` (checked first, before anything on disk is touched)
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
    registry      = Registry( os.path.join( directory, REGISTRY_NAME ) )
    try:
        registry.load()
    except RegistryError as error:
        raise ServiceRefused( str( error ) )
    claim_socket( socket_path, probe )
    plan = apply_start_plan( registry, store, alive )
    registry.flush()
    later = { "previous_run": read_previous_run( log_directory ), "reattached": len( plan[ "reattach" ] ),
              "resume_pending": len( plan[ "resume_pending" ] ), "crash_looping": plan[ "crash_looping" ],
              "schema_migrated_from": registry.migrated_from }
    return ServiceContext( registry, socket_path, log_directory, store, later, plan, format_time( time.time(), zone ) )


def build_services( state, fields, context, write_kernel_record, host, state_name="starting" ):
    """
    Ensures:
        - returns the KernelServices the control API is built from, its engine work done by `host` (a `PersonaHost`)
    """
    figures = lambda: { "kernel": { "version": fields[ "version" ], "process_id": os.getpid(), "started_at": context.started_at,
                                    "settings_sha256": state.settings_sha256, "settings_changed_since_start": False,
                                    "invariants": fields[ "invariants" ], "previous_run": fields[ "previous_run" ] },
                        "start": { key: fields[ key ] for key in ( "reattached", "resume_pending", "crash_looping", "schema_migrated_from" ) } | { "upgrade_pending": [] },
                        "host": { "class": state.values[ "kernel host class" ], "persona_account_privileged": state.account_privileged, "can_scope": host.use_scope,
                                  "slice_bound": fields[ "slice_bound" ], "oomd": None, "memory": { "total_bytes": state.runtime.host_config.total_bytes } },
                        "sockets": { "connected": 0, "total": 0 }, "jobs": [] }
    return KernelServices(
        state=state_name, version=fields[ "version" ], process_id=os.getpid(), started_at=context.started_at, host_can_scope=host.use_scope,
        registry=context.registry, sessions=host.sessions, reader=state.admission_reader,
        write_kernel_record=write_kernel_record, write_persona_record=host.write_persona_record,
        resolve_requests=host.resolve_requests, provision=host.provision, begin_dismissal=host.begin_dismissal,
        begin_respin=host.begin_respin, can_fit_wake=host.can_fit_wake, deliver=host.deliver, describe_status=figures,
        interrupt_hold_seconds=int( state.values[ "kernel interrupt hold seconds" ] ), idempotency_minutes=int( state.values[ "kernel idempotency minutes" ] ),
        build_capacity=host.build_capacity, build_quota=host.build_quota, read_settings=host.read_settings )


async def ping_watchdog( store, stop ):
    """Ensures: `WATCHDOG=1` goes to systemd at half the watchdog interval until stop is set; nothing when the unit sets no watchdog."""
    microseconds = int( os.environ.get( "WATCHDOG_USEC", "0" ) or 0 )
    if microseconds <= 0: return
    while not stop.is_set():
        store.sender( "WATCHDOG=1\n", [] )
        with contextlib.suppress( asyncio.TimeoutError ): await asyncio.wait_for( stop.wait(), timeout=microseconds / 2_000_000 )


async def serve_kernel( state, fields, context, home, notify_ready=None, host=None, *, sender_timeout_seconds=None ):
    """
    Section 5, steps 5, 9 and the stops of Section 4.

    Requires:
        - state, fields and context are those of the start; `notify_ready`, when given, replaces the `READY=1` datagram (a test); `host` is
          the PersonaHost, built here from the start's own figures when not given (a test passes one on fakes)
        - `state.card_poster` is the kernel's one card writer (`card_poster.CardPoster`); sender_timeout_seconds is the shared sender's
          time limit for the cards and the replies, None while planning has not named its setting (the plan's "Lupin's side", row 5)
    Ensures:
        - as the serve step begins, the cards queued before it (`state.pending_cards`) are posted once and every later card goes
          straight to the post (row 216, ruling 12); with sender_timeout_seconds None nothing posts and the cards stay queued
        - the posts under way are awaited before the kernel's log is closed, and each card still queued then writes one
          `advice.undelivered`
        - the API is on the socket at mode 0600 and the state is `ready` before `READY=1` is sent
        - an API server that ends on its own writes `kernel.stopping { reason: crashed }`, flushes the registry, removes the socket and raises
          its error (or a RuntimeError), so the process exits 1 and the unit restarts it
        - SIGTERM writes `kernel.stopping { reason: stop }` and `kernel.stopped`, SIGUSR1 `kernel.stopping { reason: restart }`; both
          flush the registry, remove the socket file and return; the engines are not touched
    """
    log = SessionLog( context.log_directory, None, state.runtime.log_settings )
    await log.start()
    write      = lambda kind, data: log.append( kind, data )
    state.card_poster.begin_serving( write, sender_timeout_seconds )
    host       = PersonaHost( state, context, home, write, state.card_poster.post_card, kernel_version=fields[ "version" ],
                             sender_timeout_seconds=sender_timeout_seconds ) if host is None else host
    services   = build_services( state, fields, context, write, host )
    server     = uvicorn.Server( uvicorn.Config( build_application( services ), uds=context.socket_path, http=PeerProtocol, log_level="warning" ) )
    server.capture_signals = contextlib.nullcontext          # the kernel's own two stops, below, are the only signal handlers
    stop       = asyncio.Event()
    reasons    = []
    loop       = asyncio.get_running_loop()
    began      = time.monotonic()
    for number, reason in ( ( signal.SIGTERM, "stop" ), ( signal.SIGINT, "stop" ), ( signal.SIGUSR1, "restart" ) ):
        loop.add_signal_handler( number, lambda reason=reason: ( reasons.append( reason ), stop.set() ) )
    task = asyncio.create_task( server.serve() )
    while not server.started and not task.done(): await asyncio.sleep( 0.02 )
    if task.done(): task.result()
    os.chmod( context.socket_path, 0o600 )
    for persona_id, descriptors in context.plan[ "reattach" ].items():
        await host.adopt( context.registry.get_row( persona_id ), descriptors )
    host.start_open_sockets()                                   # every row not closed holds a socket, adopted or not (row 239, ruling 4)
    services.state = "ready"
    ( notify_ready or ( lambda: context.store.sender( READY_NOTIFICATION, [] ) ) )()
    helpers = [ asyncio.create_task( ping_watchdog( context.store, stop ) ), asyncio.create_task( host.run_memory_sampler( stop ) ) ]
    if state.monitor is not None:
        helpers.append( asyncio.create_task( run_meter_loop( state.monitor, lambda: state.admission_reader.configuration.overage, home, write, stop ) ) )
    stopper = asyncio.create_task( stop.wait() )
    await asyncio.wait( { task, stopper }, return_when=asyncio.FIRST_COMPLETED )
    crashed = task.done()                                       # the API ended on its own: a kernel with no socket must not look healthy
    if crashed: reasons.append( "crashed" )
    stopper.cancel()
    stop.set()
    services.state = "stopping"
    reason         = reasons[ 0 ]
    live           = [ row for row in context.registry.list_rows() if row.process_id is not None ]
    write( "kernel.stopping", { "reason": reason, "running": len( live ), "busy": len( [ row for row in live if row.state == "busy" ] ) } )
    server.should_exit = True
    failure = None
    try:
        await task
    except Exception as error:
        failure = error
    for helper in helpers: await helper
    await host.close_sockets()
    await state.card_poster.wait_for_posts()
    state.card_poster.abandon_pending( write )               # a card still queued (no time limit named) leaves one record, never nothing
    context.registry.flush()
    with contextlib.suppress( FileNotFoundError ): os.unlink( context.socket_path )
    if reason == "stop":
        outcomes = [ await host.stop_for_kernel( context.registry.get_row( persona_id ), state.runtime.stop_drain_seconds ) for persona_id in list( host.sessions ) ]
        write( "kernel.stopped", { "drained": outcomes.count( "drained" ), "cut": outcomes.count( "cut" ), "killed": outcomes.count( "killed" ),
                                   "duration_ms": int( ( time.monotonic() - began ) * 1000 ) } )
    await log.close()
    if crashed: raise failure if failure is not None else RuntimeError( "the control API server ended on its own" )
    return reason


def build_entry_points( home ):
    """
    Ensures:
        - returns ( prepare, serve ) for `main`: prepare( state, home ) -> the later fields of `kernel.started`; serve( state, fields )
          runs the kernel until a stop, every post bounded by `kernel lupin post timeout seconds` (row 222), which the start read
          with the other kernel settings (`kernel_settings.read_kernel_settings`). A ServiceRefused from prepare is `main`'s exit 78.
    """
    held = {}

    def prepare( state, home_directory ):
        held[ "context" ] = prepare_service( state, home_directory )
        return held[ "context" ].later_fields

    def serve( state, fields ):
        asyncio.run( serve_kernel( state, fields, held[ "context" ], home, sender_timeout_seconds=state.values[ POST_TIMEOUT ] ) )

    return prepare, serve
