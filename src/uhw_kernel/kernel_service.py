"""
The kernel's serving half (kernel lifecycle spec, Section 5, steps 3 and 5 to 9; Section 3, the reattach plan).

`prepare_service` runs before `kernel.started` is written and gathers what that record's later fields hold: the registry loaded
(a schema newer than the kernel's is a refusal), the one-kernel-per-host check on the socket (a live kernel is a refusal, a dead
file is removed), the descriptor store read, and the reattach plan applied. `serve_kernel` runs after it: the control API on the
socket (mode 0600), `READY=1`, the watchdog task, the meter task, and the two stops (SIGTERM, and SIGUSR1 for a restart).

Not here (later rows): starting an engine, adopting a surviving one into a `Session`, one WebSocket per persona to Lupin, the job
table. A row the plan marks `reattach` is adopted only through the `adopt` the caller passes; with none, it is handled as
`resume_pending`, which is exact for a kernel that has never started an engine.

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
from datetime import datetime
from pathlib import Path

import uvicorn

from uhw_kernel.api import KernelServices, build_application
from uhw_kernel.control_api import KernelError, PeerProtocol
from uhw_kernel.engine_account_host import run_meter_loop
from uhw_kernel.lifecycle import DescriptorStore, plan_reattach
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


async def apply_start_plan( registry, store, alive=is_process_alive, adopt=None ):
    """
    Section 5, step 6: the reattach plan applied.

    Requires:
        - registry is loaded; store is a DescriptorStore; adopt, when given, is async `( row, descriptors ) -> bool` (True: the
          session took the engine over)
    Ensures:
        - a row the plan marks `reattach` and `adopt` took keeps its process; every other non-closed row that had a process is
          set `process_id: None`, `resume_reason: kernel_restart`; stray descriptors are closed
        - returns { reattached: [ ids ], resume_pending: [ ids ], crash_looping: [ ids ] }
    """
    inherited       = store.read_inherited()
    plan, stray     = plan_reattach( registry.list_rows(), inherited, alive )
    reattached, pending = [], []
    for persona_id, decision in plan.items():
        row   = registry.get_row( persona_id )
        taken = False
        if decision == "reattach" and adopt is not None:
            taken = await adopt( row, { name: inherited[ name ] for name in inherited if name.startswith( f"persona-{persona_id}-" ) } )
        if taken:
            reattached.append( persona_id )
            continue
        pending.append( persona_id )
        if row.process_id is not None: registry.update_row( persona_id, { "process_id": None, "resume_reason": "kernel_restart" } )
    for descriptor in stray:
        with contextlib.suppress( OSError ): os.close( descriptor )
    return { "reattached": reattached, "resume_pending": pending,
             "crash_looping": [ row.persona_id for row in registry.list_rows() if row.crash_looping ] }


def prepare_service( state, home, store=None, probe=probe_kernel, alive=is_process_alive, adopt=None ):
    """
    Section 5, steps 3, 5 (the claim) and 6.

    Requires:
        - state is what `run_start_checks` returned; home is the kernel account's home
    Ensures:
        - returns the ServiceContext; its `later_fields` are `previous_run`, `reattached`, `resume_pending`, `crash_looping` and
          `schema_migrated_from`, the counts being what the plan found
    Raises:
        - ServiceRefused for a registry the kernel cannot read or migrate, or a live kernel on the socket
    """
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
    plan = asyncio.run( apply_start_plan( registry, store, alive, adopt ) )
    registry.flush()
    later = { "previous_run": read_previous_run( log_directory ), "reattached": len( plan[ "reattached" ] ),
              "resume_pending": len( plan[ "resume_pending" ] ), "crash_looping": plan[ "crash_looping" ],
              "schema_migrated_from": registry.migrated_from }
    return ServiceContext( registry, socket_path, log_directory, store, later, plan, datetime.now().astimezone().isoformat( timespec="seconds" ) )


def build_services( state, fields, context, write_kernel_record, state_name="starting" ):
    """
    Ensures:
        - returns the KernelServices the control API is built from. Starting, dismissing and re-spinning an engine, and handing a
          message to a session, are later rows: until they exist a spawn is refused with `internal_error` naming that, and the
          rest of the surface (reads, status, patches) works on the registry
    """
    def refuse_engine_work( *_ ):
        raise KernelError( "internal_error", "Starting an engine is not built into this kernel yet." )

    async def refuse_engine_work_after_reply( *_ ): refuse_engine_work()

    async def deliver( row, message ):
        raise KernelError( "internal_error", "Delivering to an engine is not built into this kernel yet." )

    figures = lambda: { "kernel": { "version": fields[ "version" ], "process_id": os.getpid(), "started_at": context.started_at,
                                    "settings_sha256": state.settings_sha256, "settings_changed_since_start": False,
                                    "invariants": fields[ "invariants" ], "previous_run": fields[ "previous_run" ] },
                        "start": { key: fields[ key ] for key in ( "reattached", "resume_pending", "crash_looping", "schema_migrated_from" ) } | { "upgrade_pending": [] },
                        "host": { "class": state.values[ "kernel host class" ], "persona_account_privileged": state.account_privileged, "can_scope": False,
                                  "slice_bound": fields[ "slice_bound" ], "oomd": None, "memory": { "total_bytes": state.runtime.host_config.total_bytes } },
                        "sockets": { "connected": 0, "total": 0 }, "jobs": [] }
    return KernelServices(
        state=state_name, version=fields[ "version" ], process_id=os.getpid(), started_at=context.started_at, host_can_scope=False,
        registry=context.registry, sessions={}, reader=state.admission_reader,
        write_kernel_record=write_kernel_record, write_persona_record=lambda persona_id, kind, data: write_kernel_record( kind, { "persona_id": persona_id, **data } ),
        resolve_requests=refuse_engine_work, provision=refuse_engine_work_after_reply, begin_dismissal=refuse_engine_work_after_reply,
        begin_respin=refuse_engine_work_after_reply, can_fit_wake=lambda row: False, deliver=deliver, describe_status=figures,
        interrupt_hold_seconds=900, idempotency_minutes=10 )


async def ping_watchdog( store, stop ):
    """Ensures: `WATCHDOG=1` goes to systemd at half the watchdog interval until stop is set; nothing when the unit sets no watchdog."""
    microseconds = int( os.environ.get( "WATCHDOG_USEC", "0" ) or 0 )
    if microseconds <= 0: return
    while not stop.is_set():
        store.sender( "WATCHDOG=1\n", [] )
        with contextlib.suppress( asyncio.TimeoutError ): await asyncio.wait_for( stop.wait(), timeout=microseconds / 2_000_000 )


async def serve_kernel( state, fields, context, home, notify_ready=None ):
    """
    Section 5, steps 5, 9 and the stops of Section 4.

    Requires:
        - state, fields and context are those of the start; `notify_ready`, when given, replaces the `READY=1` datagram (a test)
    Ensures:
        - the API is on the socket at mode 0600 and the state is `ready` before `READY=1` is sent
        - an API server that ends on its own writes `kernel.stopping { reason: crashed }`, flushes the registry, removes the socket and raises
          its error (or a RuntimeError), so the process exits 1 and the unit restarts it
        - SIGTERM writes `kernel.stopping { reason: stop }` and `kernel.stopped`, SIGUSR1 `kernel.stopping { reason: restart }`; both
          flush the registry, remove the socket file and return; the engines are not touched
    """
    log = SessionLog( context.log_directory, None, state.runtime.log_settings )
    await log.start()
    write      = lambda kind, data: log.append( kind, data )
    services   = build_services( state, fields, context, write )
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
    services.state = "ready"
    ( notify_ready or ( lambda: context.store.sender( READY_NOTIFICATION, [] ) ) )()
    helpers = [ asyncio.create_task( ping_watchdog( context.store, stop ) ) ]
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
    context.registry.flush()
    with contextlib.suppress( FileNotFoundError ): os.unlink( context.socket_path )
    if reason == "stop": write( "kernel.stopped", { "drained": 0, "cut": 0, "killed": 0, "duration_ms": int( ( time.monotonic() - began ) * 1000 ) } )
    await log.close()
    if crashed: raise failure if failure is not None else RuntimeError( "the control API server ended on its own" )
    return reason


def build_entry_points( home ):
    """
    Ensures:
        - returns ( prepare, serve ) for `main`: prepare( state, home ) -> the later fields of `kernel.started`; serve( state, fields )
          runs the kernel until a stop. A ServiceRefused from prepare is `main`'s exit 78.
    """
    held = {}

    def prepare( state, home_directory ):
        held[ "context" ] = prepare_service( state, home_directory )
        return held[ "context" ].later_fields

    def serve( state, fields ):
        asyncio.run( serve_kernel( state, fields, held[ "context" ], home ) )

    return prepare, serve
