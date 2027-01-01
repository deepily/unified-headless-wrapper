"""
Wire the kernel's control API routes on a Unix socket to kernel services.

`control_api.py` defines the error body, kernel states, contract version, socket caller, and
pure rules for interrupt, settings, and send. This module connects those routes to the registry,
sessions, and log writers. Every refusal shares one error body shape. Spawn, dismissal, and
re-spin reply with 202 after checks and row updates, then run remaining work in the background.
Caller identity comes from the socket scope. Nothing here imports lupin.
"""
import asyncio
import hashlib
import json
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field, make_dataclass
from typing import Optional

from fastapi import BackgroundTasks, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from uhw_kernel.context_window_lookup import NO_USAGE, WINDOW_UNKNOWN, build_unknown_pressure
from uhw_kernel.control_api import ( API_MINIMUM, API_VERSION, KernelError, build_actor, build_error_response, create_application, decide_interrupt, read_covers, require_persona_itself, require_no_operator_hold, require_release_caller,
                                     decide_send_disposition, require_gate_caller, require_operator, validate_patch )
from uhw_kernel.events import InboundMessage
from uhw_kernel.gate import build_record, build_reply, build_unreachable_record, decide, is_subagent_call, mint_call_id
from uhw_kernel.gate_reader import ACTS
from uhw_kernel.gate_rules import build_call_table, build_gate_call
from uhw_kernel.job_table import DryRunRefused, JobAlreadyRunning, JobUnknown
from uhw_kernel.manifest import OVERRIDE_KEYS
from uhw_kernel.persona_name import NameRefused, get_name_of, kernel_accepts
from uhw_kernel.registry import AdmissionRefusal, PersonaRow
from uhw_kernel.turn_end import build_stored_hold, declare_hold, evaluate_owed

CHANNELS            = ( "operator", "console" )
CHANNEL_OF_MESSAGE  = { "operator": "cli", "console": "console" }      # `InboundMessage.channel` for a human's message
RESPIN_TRIGGERS     = ( "operator", "persona", "pressure", "memory", "upgrade" )
WAIT_LIMIT_SECONDS  = 60
KEY_LIMIT_LENGTH    = 128
BLOCKED_FOR_RESPIN  = ( "provisioning", "quota_blocked", "login_held", "respinning", "dismissing" )


class SpawnBody( BaseModel ):
    """
    Request body for `POST /personas` specifying a role, count, and template overrides.
    """
    model_config = ConfigDict( extra="forbid" )
    role                : str
    count               : int            = 1
    overrides           : dict           = {}
    manifest            : Optional[dict] = None        # the Phase 1 form: a whole manifest template, accepted from the operator
    voice_persona       : Optional[str]  = None
    persona_id          : Optional[str]  = None
    tool_call_sha256    : Optional[str]  = None


class MessageBody( BaseModel ):
    """`POST /personas/{id}/messages` (contract Section 13)."""
    model_config = ConfigDict( extra="forbid" )
    text    : str
    urgent  : bool = False
    channel : str  = "operator"


class InterruptBody( BaseModel ):
    """`POST /personas/{id}/interrupt` (contract Section 9)."""
    model_config = ConfigDict( extra="forbid" )
    reason       : str           = ""
    hold_seconds : Optional[int] = None


class HoldBody( BaseModel ):
    """`POST /personas/{id}/hold`: the hold verb's arguments."""
    model_config = ConfigDict( extra="forbid" )
    reason      : str         = ""
    ttl_seconds : float       = 900
    awaiting    : str         = "none"
    covers      : list        = []

class JobRunBody( BaseModel ):
    """`POST /jobs/{name}/run`: `dry_run` for `log.sweep` alone (row 277)."""
    model_config = ConfigDict( extra="forbid" )
    dry_run : bool = False


class VetBody( BaseModel ):
    """`POST /engines/{binary}/vet`: the forced run's optional model."""
    model_config = ConfigDict( extra="forbid" )
    model : Optional[str] = None


class GateBody( BaseModel ):
    """`POST /gate`: the persona, the engine and the hook's payload as the engine gave it."""
    model_config = ConfigDict( extra="forbid" )
    persona_id : str
    engine     : str
    payload    : dict
    unreachable: Optional[list] = None       # the lines the shim kept while the kernel could not be reached; the items stay untyped, since one bad line must not refuse the call


class RespinBody( BaseModel ):
    """`POST /personas/{id}/respin` (fleet spec, Section 3)."""
    model_config = ConfigDict( extra="forbid" )
    trigger : str           = "operator"
    engine  : Optional[str] = None
    model   : Optional[str] = None
    now     : bool          = False        # true cuts a running turn; false waits for the turn's end (ruling 10)


@dataclass
class KernelServices:
    """
    Bundle of kernel state, registries, and callbacks handed to the application.

    - Fields state, version, process_id, started_at, and host_can_scope hold values read by control_api.create_application.
    - Field registry holds the registry.Registry instance; sessions maps persona IDs to active session.Session instances.
    - Field reader provides admission configuration via get_current(); build_capacity and build_quota derive functions from it.
    - Callable write_kernel_record(kind, data) appends to the kernel log.
    - Callable write_persona_record(persona_id, kind, data) appends to one persona log.
    - Callable resolve_requests(body: SpawnBody) -> [dict] returns validated child row fields and raises KernelError on refusal.
    - Async callable provision(row, request) handles post-reply worktree, voice, vetting, and engine start.
    - Async callables begin_dismissal(row) and begin_respin(row, trigger, wait_for_turn_end=False) run after the reply; `--now` adds `now=True`.
    - Callable end_respin_wait(persona_id) -> bool ends a re-spin's wait for a memento, True when one waited; None ends none.
    - Callable has_room_to_wake(row) -> bool checks whether the host has room to wake one persona (was `can_fit_wake`).
    - Async callable deliver(row, message) -> queued_position delivers a message or wakes the persona.
    - Callable describe_status() -> dict returns kernel figures with keys kernel, start, host, sockets, jobs and engine_account.
    - Callable read_settings() -> dict returns active lupin settings for computed row names, or None.
    - Fields interrupt_hold_seconds and idempotency_minutes set the hold duration and idempotency window.
    - Field jobs holds the kernel's `job_table.JobTable`, or None where no table is connected (the job routes then refuse).
    - Field clock provides a time() method.
    - Field every_safeguard_required is true on a host class that requires every safeguard.
    - Field gate_rules holds the gate's `gate.Rule` objects, in any order; the gate reads them refusing first.
    - Field gate_reading is the `gate_reading.GateReading` under `observe` or `acts`, and None under `strings`.
    - Async callable read_owed_rows( persona_key ) -> rows or None reads the owed set a hold covers by default; None reads nothing.
    - Field hold_maximum_seconds is `kernel turn end hold max seconds`, the cap on a declared hold.
    - Callable advise_undelivered( row, error ) tells the manager of a message that failed after the reply; None tells no one.
    - Callable list_engines() -> list of dicts describes the vetted-versions file entry by entry; None means no host is connected (the engine routes then refuse).
    - Callable force_vetting( binary, model ) claims a forced trial of the installed version and starts it as a task; it may raise KernelError. None as `list_engines`.
    - Callable is_vetting() -> bool says whether the engine update policy is `vet`; a message to a persona that must wake is then delivered after the reply, since its launch may wait for a trial. None means it is not.
    - Field settle_gate, when set, is an async callable `settle_gate( row, call, decision, engine_version )` the route awaits before it replies; it carries the rules' side effects.
    """
    state                  : str
    version                : str
    process_id             : int
    started_at             : str
    host_can_scope         : bool
    registry               : object
    sessions               : dict
    reader                 : object
    write_kernel_record    : object
    write_persona_record   : object
    resolve_requests       : object
    provision              : object
    begin_dismissal        : object
    begin_respin           : object
    has_room_to_wake       : object
    deliver                : object
    describe_status        : object
    interrupt_hold_seconds : int
    idempotency_minutes    : int
    build_capacity         : object = None
    build_quota            : object = None
    read_settings          : object = None
    jobs                   : object = None
    clock                  : object = time
    idempotency            : dict   = field( default_factory=dict )
    tasks                  : set    = field( default_factory=set )
    every_safeguard_required : bool = False
    gate_rules             : object = ()
    settle_gate            : object = None
    read_owed_rows         : object = None
    hold_maximum_seconds   : int | None = None
    gate_reading           : object = None
    is_vetting             : object = None
    end_respin_wait        : object = None
    advise_undelivered     : object = None
    list_engines           : object = None
    force_vetting          : object = None


ROW_OF_RECORD = make_dataclass( "PersonaRow", [ ( "name", str | None, field( default=None ) ) ], bases=( PersonaRow, ) )
ROW_OF_RECORD.__doc__ = PersonaRow.__doc__
# the row as a route answers it (the contract's Section 10.3): the stored row and `name`, computed when read and never stored (row 199,
# ruling 2); it keeps the contract's schema name `PersonaRow`, so the committed contract file names the same object


UNMEASURED_MEMORY = { "current_bytes": None, "anon_bytes": None, "peak_bytes": None, "cap_bytes": None, "ratio": None, "measured_at": None }


def describe_row( row, session=None, settings=None ):
    """
    Return a dictionary describing the row with computed fields.

    Ensures:
        - returns the row as a dictionary with `open_call` read from `session`, or None if `session` is None.
        - `name` is computed on read via `get_name_of` under `settings` and is never stored on the row.
        - a missing `pressure` goes out `unknown` with reason `no_usage`; a stored one that predates `reason` is given one.
        - a missing `memory` goes out with every figure null and `status` `unknown`, or `uncapped` when the row is not capped.
        - the stored row is not changed.

    Raises:
        - nothing
    """
    description                = asdict( row )
    description[ "name" ]      = get_name_of( row, settings )
    description[ "open_call" ] = session.describe_open_call() if session is not None else None
    pressure                   = description[ "pressure" ]
    if pressure is None:
        description[ "pressure" ] = build_unknown_pressure( NO_USAGE )
    elif "reason" not in pressure:                      # stored by an earlier build, which wrote `unknown` only for a model with no window
        pressure[ "reason" ] = WINDOW_UNKNOWN if pressure[ "status" ] == "unknown" else None
    if description[ "memory" ] is None:
        description[ "memory" ] = dict( UNMEASURED_MEMORY, status="uncapped" if row.capped is False else "unknown" )
    return description


def describe_row_of( services, row ):
    """Ensures: `describe_row` for the persona's live session, if it has one."""
    settings = services.read_settings() if services.read_settings is not None else None
    return describe_row( row, services.sessions.get( row.persona_id ), settings )


def fail_invalid( field_name, value, message ):
    """Raises: KernelError `invalid_value` naming the field."""
    raise KernelError( "invalid_value", message, field=field_name, value=value )


def read_tool_payload( payload ):
    """
    Read the fields of a hook payload that the gate uses.

    Requires:
        - payload is the dict the engine gave the hook.

    Ensures:
        - Returns a dict of `engine_tool`, `engine_arguments`, `engine_call_id`, `step`, `conversation_id`, `root_conversation_id`, `parent_conversation_id` and `model_name`.
        - `model_name` is the payload's `modelName` when it is a non-blank string, else None.
        - A missing or malformed `toolCall` gives an empty engine tool and empty arguments, which the gate then refuses as an unknown tool.
        - An identifier that is not present is None.

    Raises:
        - nothing
    """
    tool_call = payload.get( "toolCall" )
    tool_call = tool_call if isinstance( tool_call, dict ) else {}
    name, arguments = tool_call.get( "name" ), tool_call.get( "args" )
    model           = payload.get( "modelName" )
    return { "engine_tool": name if isinstance( name, str ) else "", "engine_arguments": arguments if isinstance( arguments, dict ) else {},
             "engine_call_id": tool_call.get( "id" ), "step": payload.get( "stepIdx" ), "conversation_id": payload.get( "conversationId" ),
             "root_conversation_id": payload.get( "rootConversationId" ), "parent_conversation_id": payload.get( "parentConversationId" ),
             "model_name": model if isinstance( model, str ) and model.strip() else None }


async def write_call_record( services, persona_id, kind, fields, durable ):
    """
    Write the one record of a gate call, and wait for the disk when it is a refusal or an ask.

    Requires:
        - `services.write_persona_record` returns the future of the log's write, or None.

    Ensures:
        - The record is queued under the persona's log before this returns.
        - When `durable` is true, this returns only after the write future resolves, which for `gate.deny` and `gate.ask` means after the sync.
        - When `durable` is false, this does not wait on the write, so an allow's reply is never held by the disk.

    Raises:
        - whatever the write future raises, only when `durable` is true.
    """
    future = services.write_persona_record( persona_id, kind, fields )
    if durable and future is not None: await future


def find_job_table( services ):
    """
    Return the kernel's job table.

    Ensures:
        - returns `services.jobs`

    Raises:
        - KernelError `state_conflict` when no job table is connected
    """
    if services.jobs is None: raise KernelError( "state_conflict", "This kernel has no job table connected." )
    return services.jobs


def find_engine_callable( callable_or_none ):
    """
    Return the engine callable a route needs, or refuse when no host is connected.

    Raises:
        - KernelError `state_conflict` when the kernel has no host for the engine routes
    """
    if callable_or_none is None: raise KernelError( "state_conflict", "No engine record is connected." )
    return callable_or_none


def refuse_unknown_engine( services, binary ):
    """
    Refuse an engine name the host does not know; the command line makes it a usage refusal.

    Raises:
        - KernelError `invalid_value` on `binary`, listing the host's engines
    """
    fail_invalid( "binary", binary, f"'{binary}' is not an engine of this host; its engines are: {', '.join( sorted( services.reader.engines ) )}." )


def refuse_unknown_job( services, name ):
    """
    Refuse a job name the table does not hold; the command line makes it a usage refusal.

    Raises:
        - KernelError `invalid_value` on `name`, listing the table's jobs
    """
    names = [ job[ "name" ] for job in services.jobs.describe_jobs() ]
    fail_invalid( "name", name, f"'{name}' is not a job; the jobs are {', '.join( names )}." )


async def deliver_after_reply( services, row, message ):
    """
    Deliver a message after the route answered `waking`, and tell a failure.

    Requires:
        - the route answered at once, because the wake may wait for a vetting trial of up to 160 seconds

    Ensures:
        - The message is delivered once, through `services.deliver`.
        - A delivery that raises writes one `advice.undelivered` kernel record, channel `message`, naming the persona, the message and the error, one deferral line to the manager, and one line on standard error.
        - A kernel stop that cancels the delivery is not a failure and writes nothing.

    Raises:
        - asyncio.CancelledError when the kernel stops
    """
    try:
        await services.deliver( row, message )
    except asyncio.CancelledError:
        raise
    except Exception as error:
        services.write_kernel_record( "advice.undelivered", { "persona_id": row.persona_id, "channel": "message", "message_id": message.message_id, "error": f"{type( error ).__name__}: {error}" } )
        if services.advise_undelivered is not None: services.advise_undelivered( row, error )
        print( f"uhw-kernel: a message to persona {row.persona_id} was not delivered after the reply: {type( error ).__name__}", file=sys.stderr )


def start_after_reply( services, coroutine ):
    """
    Schedule a coroutine to run in the background after a 202 reply.

    Ensures:
        - The task is tracked in `services.tasks` until it finishes.
        - Task failures do not propagate to the caller.
        - Returns the scheduled task.

    Raises:
        - nothing
    """
    task = asyncio.ensure_future( coroutine )
    services.tasks.add( task )
    task.add_done_callback( services.tasks.discard )
    return task


def find_row( services, persona_id ):
    """Raises: KernelError `persona_not_found`. Ensures: the row."""
    try:
        return services.registry.get_row( persona_id )
    except KeyError:
        raise KernelError( "persona_not_found", f"No persona has the id {persona_id}.", persona_id=persona_id )


def find_idempotent_reply( services, key, route, body ):
    """
    Return the cached reply for a fresh idempotency key, or None if absent.

    Evicts expired entries from the idempotency store before looking up the key.

    Ensures:
        - Returns None when `key` is None or no fresh entry exists for `key`.
        - Returns the stored reply pair when `key` matches the route and body hash.

    Raises:
        - KernelError (`malformed_request`) when `key` exceeds 128 characters.
        - KernelError (`state_conflict`) when `key` was used with a different route or body.
    """
    if key is None: return None
    if len( key ) > KEY_LIMIT_LENGTH: raise KernelError( "malformed_request", f"An Idempotency-Key is at most {KEY_LIMIT_LENGTH} characters.", limit=KEY_LIMIT_LENGTH )
    now = services.clock.time()
    for stale in [ held for held, ( _, _, _, until ) in services.idempotency.items() if until <= now ]: del services.idempotency[ stale ]
    digest = hashlib.sha256( json.dumps( [ route, body ], sort_keys=True, default=str ).encode() ).hexdigest()
    held = services.idempotency.get( key )
    if held is None: return None
    if held[ 0 ] != digest: raise KernelError( "state_conflict", "That Idempotency-Key was used with a different request.", key=key )
    return held[ 1 ], held[ 2 ]


def keep_idempotent_reply( services, key, route, body, status, reply ):
    """Ensures: the reply is kept for `kernel idempotency minutes` under the key."""
    if key is None: return
    digest = hashlib.sha256( json.dumps( [ route, body ], sort_keys=True, default=str ).encode() ).hexdigest()
    services.idempotency[ key ] = ( digest, status, reply, services.clock.time() + services.idempotency_minutes * 60 )


def check_voice_names( body ):
    """
    Validate that every voice name set on the request body is in canonical key form.

    Checks `voice_persona` and non-wildcard `overrides.voice_preference` entries before any state changes.

    Ensures:
        - Every checked voice name is accepted in key form by the kernel.

    Raises:
        - KernelError (422 `invalid_value`) with `detail.rule: key_form` naming the field and value when a name is refused.
    """
    names = []
    if body.voice_persona is not None: names.append( ( "voice_persona", body.voice_persona ) )
    names += [ ( "overrides.voice_preference", entry ) for entry in body.overrides.get( "voice_preference", [] ) if entry != "*" ]
    for field_name, value in names:
        try:
            kernel_accepts( value, field_name )
        except NameRefused as refusal:
            raise KernelError( "invalid_value", refusal.message, **refusal.detail )


def check_overrides( body ):
    """
    Validate override keys and count on a spawn request body.

    Raises:
        - KernelError with `unknown_field` when an override key is not in `OVERRIDE_KEYS`.
        - KernelError with `invalid_value` when `body.count` is less than 1.
    """
    for key in body.overrides:
        if key not in OVERRIDE_KEYS: raise KernelError( "unknown_field", f"'{key}' is not an override; the overrides are {', '.join( OVERRIDE_KEYS )}.", field=key )
    if body.count < 1: fail_invalid( "count", body.count, "A spawn asks for at least one persona." )


def build_application( services ):
    """
    Build the kernel FastAPI application with contract routes and error handlers.

    Requires:
        - `services` is a `KernelServices` instance.

    Ensures:
        - Returns a FastAPI application with `control_api` shared checks (state, contract number, caller), `/health`, and `/whoami`.
        - Registers all kernel contract routes.
        - Formats every refusal as a `KernelError` response body.
        - Logs refusals to the kernel log as `api.refused`, or `api.version_refused` for unsupported API versions.

    Raises:
        - nothing
    """
    def record_refusal( request, error, caller ):
        """
        Write a kernel record for a refused API request.

        Requires:
            - `request` provides `method` and `url.path`.
            - `error` provides `code` and a mapping `detail`.

        Ensures:
            - Writes an `api.version_refused` kernel record with actor and API version fields when `error.code` is `api_version_unsupported`.
            - Writes an `api.refused` kernel record with route, error code, and actor for all other refusals.

        Raises:
            - nothing
        """
        actor = build_actor( caller ) if caller is not None else None
        if error.code == "api_version_unsupported":
            services.write_kernel_record( "api.version_refused", { "actor": actor, "client_api": error.detail.get( "client_api" ), "api_minimum": API_MINIMUM, "api_version": API_VERSION } )
        else:
            services.write_kernel_record( "api.refused", { "route": f"{request.method} {request.url.path}", "code": error.code, "actor": actor } )

    application = create_application( services, on_refusal=record_refusal )

    def refuse_and_record( request, error ):
        """
        Record a refusal for the request caller and return an error response.

        Requires:
            - request.state.caller is set.

        Ensures:
            - The refusal is recorded via record_refusal.
            - Returns the response produced by build_error_response.

        Raises:
            - nothing
        """
        record_refusal( request, error, request.state.caller )
        return build_error_response( error )

    @application.exception_handler( KernelError )
    async def handle_refusal( request, error ):
        """
        Answer a refused request with its error response and record the refusal.

        Requires:
            - error is the KernelError the route raised

        Ensures:
            - returns what refuse_and_record returns for the request and error

        Raises:
            - nothing
        """
        return refuse_and_record( request, error )

    @application.exception_handler( RequestValidationError )
    async def handle_validation( request, error ):
        """
        Convert a request validation error into a recorded refusal response.

        Inspects only the first validation error and strips body segments from its location. Maps extra_forbidden to unknown_field, json_invalid, missing, or an empty location to malformed_request, and other types to invalid_value.

        Requires:
            - error.errors() is non-empty and its first item contains loc, type, and msg keys.

        Ensures:
            - Returns the refusal response produced by refuse_and_record for the mapped KernelError.

        Raises:
            - nothing
        """
        first = error.errors()[ 0 ]
        where = ".".join( str( part ) for part in first[ "loc" ] if part != "body" )
        if first[ "type" ] == "extra_forbidden":
            refused = KernelError( "unknown_field", f"'{where}' is not a field of this request.", field=where )
        elif first[ "type" ] in ( "json_invalid", "missing" ) or not where:
            refused = KernelError( "malformed_request", f"The request body is malformed: {first[ 'msg' ]}.", field=where or None )
        else:
            refused = KernelError( "invalid_value", f"'{where}' is not a valid value: {first[ 'msg' ]}.", field=where )
        return refuse_and_record( request, refused )

    @application.exception_handler( Exception )
    async def handle_fault( request, error ):
        """
        Convert an unhandled exception into a recorded internal error response.

        Ensures:
            - Returns the result of `refuse_and_record` with a `KernelError` coded `internal_error`.
            - Includes the exception class name as the `fault` field on the error.

        Raises:
            - nothing
        """
        return refuse_and_record( request, KernelError( "internal_error", "The kernel hit a fault; the request changed nothing it could undo.", fault=type( error ).__name__ ) )

    # ------------------------------------------------------------------ reads

    @application.get( "/status" )
    async def read_status( request: Request ):
        """
        Return the current status snapshot of the kernel.

        Requires:
            - request.state.caller is an authorized operator.

        Ensures:
            - Returns a dictionary with kernel, start, host, fleet, sockets, jobs and engine_account sections.
            - The kernel section includes the service state, API version, and minimum API version.
            - The fleet section includes state counts, running count, size_cap, and skeleton_crew.

        Raises:
            - nothing directly; require_operator rejects callers without operator privileges.
        """
        require_operator( request.state.caller )
        figures = services.describe_status()
        by_state = {}
        for row in services.registry.list_rows():
            by_state[ row.state ] = by_state.get( row.state, 0 ) + 1
        live, _ = services.registry.count_census()
        fleet = { "by_state": by_state, "running": live }
        configuration = services.reader.get_current()
        fleet.update( { "size_cap": configuration.settings.size_cap, "skeleton_crew": configuration.settings.skeleton_crew } )
        return { "kernel": { **figures[ "kernel" ], "state": services.state, "api_version": API_VERSION, "api_minimum": API_MINIMUM }, "start": figures[ "start" ],
                 "host": figures[ "host" ], "fleet": fleet, "sockets": figures[ "sockets" ], "jobs": figures[ "jobs" ],
                 "engine_account": figures[ "engine_account" ] }

    @application.get( "/personas" )
    async def list_personas( manager_id: Optional[str] = None, subtree: bool = False ):
        """
        Return described persona rows from the registry.

        Ensures:
            - returns a dict with key "rows" containing described rows from the registry for manager_id and subtree

        Raises:
            - nothing
        """
        return { "rows": [ describe_row_of( services, row ) for row in services.registry.list_rows( manager_id, subtree ) ] }

    @application.get( "/personas/{persona_id}", response_model=ROW_OF_RECORD )
    async def read_persona( persona_id: str, wait_for: Optional[str] = None, timeout: float = 30.0 ):
        """
        Return the persona record, optionally waiting for a target state.

        When wait_for is set, polls the row state every 0.02 seconds until it matches or timeout expires.

        Requires:
            - timeout is between 0 and the wait limit when wait_for is set.

        Ensures:
            - Returns the described record for persona_id once the state matches or timeout expires.

        Raises:
            - Error via find_row when persona_id is not found.
            - Error via fail_invalid when wait_for is set and timeout is out of range.
        """
        row = find_row( services, persona_id )
        if wait_for is not None:
            if not 0 <= timeout <= WAIT_LIMIT_SECONDS: fail_invalid( "timeout", timeout, f"The timeout is 0 to {WAIT_LIMIT_SECONDS} seconds." )
            deadline = services.clock.time() + timeout
            while row.state != wait_for and services.clock.time() < deadline: await asyncio.sleep( 0.02 )
        return describe_row_of( services, row )

    # ------------------------------------------------------------------ spawn, dismiss, respin

    @application.post( "/personas", status_code=202 )
    async def spawn_personas( body: SpawnBody, request: Request ):
        """
        Admit persona spawn requests and schedule provisioning after the 202 reply.

        Requires:
            - `request.state.caller` is set and its `kind` is not `"persona"`.
            - `body` passes override and voice-name validation.

        Ensures:
            - Returns a cached `JSONResponse` if the `idempotency-key` header matches a prior `POST /personas` request.
            - Admits the resolved requests through `services.registry.admit_spawn`.
            - Schedules `services.provision` for each admitted row to run after the reply.
            - Stores the 202 reply for idempotency and returns a dict with the described rows.

        Raises:
            - `KernelError` when the caller is a persona (`claim_refused`) or admission fails (`admission_refused`).
        """
        caller = request.state.caller
        if caller.kind == "persona": raise KernelError( "claim_refused", "A persona spawns only with a claim for an approved call.", cause="no_open_approval" )
        replay = find_idempotent_reply( services, request.headers.get( "idempotency-key" ), "POST /personas", body.model_dump() )
        if replay is not None: return JSONResponse( replay[ 1 ], status_code=replay[ 0 ] )
        check_overrides( body )
        check_voice_names( body )
        requests = services.resolve_requests( body )
        try:
            rows = await services.registry.admit_spawn( requests, services.reader, caller.name, services.write_kernel_record,
                                                        services.build_capacity, services.build_quota )
        except AdmissionRefusal as refusal:
            raise KernelError( "admission_refused", refusal.message, **refusal.detail )
        for row, one in zip( rows, requests ): start_after_reply( services, services.provision( row, one ) )
        reply = { "rows": [ describe_row_of( services, row ) for row in rows ] }
        keep_idempotent_reply( services, request.headers.get( "idempotency-key" ), "POST /personas", body.model_dump(), 202, reply )
        return reply

    @application.delete( "/personas/{persona_id}", status_code=202 )
    async def dismiss_persona( persona_id: str, request: Request ):
        """
        Request asynchronous dismissal of a persona.

        Requires:
            - `request.state.caller` is an operator.
            - `persona_id` refers to an existing, non-closed persona with no non-closed reports.

        Ensures:
            - Updates the registry row state to `dismissing` with dismiss status `requested`.
            - Schedules `services.begin_dismissal` to run after the reply is sent.
            - Returns the described persona row.

        Raises:
            - `KernelError` with code `persona_closed` when the persona is already closed.
            - `KernelError` with code `persona_has_reports` when the persona has non-closed reports.
        """
        require_operator( request.state.caller )
        async with services.registry.lock:
            row = find_row( services, persona_id )
            if row.state == "closed": raise KernelError( "persona_closed", f"Persona {persona_id} is already closed.", closed_at=row.closed_at )
            reports = [ other.persona_id for other in services.registry.list_rows( persona_id ) if other.state != "closed" ]
            if reports: raise KernelError( "persona_has_reports", f"Persona {persona_id} has live reports: {', '.join( reports )}.", reports=reports )
            services.registry.update_row( persona_id, { "state": "dismissing", "dismiss": { "status": "requested" } } )
        start_after_reply( services, services.begin_dismissal( row ) )
        return describe_row_of( services, row )

    @application.post( "/personas/{persona_id}/respin", status_code=202 )
    async def respin_persona( persona_id: str, body: RespinBody, request: Request ):
        """
        Accept a persona respin request and schedule the respin after the reply.

        Requires:
            - The caller is an operator.
            - `body.trigger` is a member of `RESPIN_TRIGGERS`.
            - The persona exists and is neither closed nor in `BLOCKED_FOR_RESPIN`, unless `body.now` ends its wait for a memento.

        Ensures:
            - An idle persona, or any persona when `body.now` is true, is set to `"respinning"` under the registry lock and
              `services.begin_respin` runs after the reply; a running turn is cut by it (`lupin persona respin --now`).
            - `body.model` is handed to `begin_respin`; the route writes nothing of it.
            - An `engine` is refused by name, as is a `model` that is no name, and a `model` sent to end a wait under way.
            - A busy persona with `body.now` false is left as it is: `services.begin_respin` runs with `wait_for_turn_end=True` and re-spins it when its turn ends, with no limit on the wait.
            - Returns the described persona row; a waiting re-spin adds `waiting: true`.

        Raises:
            - KernelError when the persona is closed or in `BLOCKED_FOR_RESPIN`.
        """
        require_operator( request.state.caller )
        if body.engine is not None: fail_invalid( "engine", body.engine, "A re-spin keeps the persona's engine; `engine` is not taken." )
        if body.model is not None and ( not body.model.strip() or not body.model.isprintable() or body.model.startswith( "-" ) ):
            fail_invalid( "model", body.model, "A model is a name: not blank, on one line, and not opening with a dash." )
        if body.trigger not in RESPIN_TRIGGERS: fail_invalid( "trigger", body.trigger, f"A trigger is one of {', '.join( RESPIN_TRIGGERS )}." )
        async with services.registry.lock:
            row = find_row( services, persona_id )
            if row.state == "closed": raise KernelError( "persona_closed", f"Persona {persona_id} is closed.", closed_at=row.closed_at )
            if row.state == "respinning" and body.now and body.model is not None:       # not ruled: a re-spin under way takes no new model
                raise KernelError( "state_conflict", "A re-spin is already under way and keeps its model; send the model with a re-spin after it." )
            if row.state == "respinning" and body.now and services.end_respin_wait is not None and services.end_respin_wait( persona_id ):
                return describe_row_of( services, row )          # the re-spin already running goes on without its wait
            if row.state in BLOCKED_FOR_RESPIN:
                raise KernelError( "respawn_blocked", f"Persona {persona_id} is {row.state} and cannot be re-spun now.", state=row.state )
            waiting = row.state == "busy" and not body.now
            if not waiting: services.registry.update_row( persona_id, { "state": "respinning" } )
        start_after_reply( services, services.begin_respin( row, body.trigger, wait_for_turn_end=waiting, **( { "now": True } if body.now else {} ),
                                                           **( { "model": body.model } if body.model is not None else {} ) ) )
        described = describe_row_of( services, row )
        return { **described, "waiting": True } if waiting else described

    # ------------------------------------------------------------------ settings, send, interrupt

    @application.patch( "/personas/{persona_id}", response_model=ROW_OF_RECORD )
    async def patch_persona( persona_id: str, request: Request ):
        """
        Apply validated field updates to a persona and return its updated record.

        Updates run under the registry lock. Manager changes reject closed personas, self-assignment, cycles in the reporting tree, and clearing the manager for non-chief-of-staff roles.

        Requires:
            - `request.state.caller` is set and the request body is a JSON object.
            - `persona_id` identifies an existing persona.

        Ensures:
            - Updates `manager_id`, `topic`, or `settings` in the registry, deleting settings set to `None`.
            - Writes a `fleet.reassigned` kernel record for manager changes.
            - Writes a `persona.setting` persona record for topic and setting changes.
            - Returns the updated persona row representation.

        Raises:
            - KernelError when the request body is not valid JSON or not a JSON object.
        """
        caller = request.state.caller
        try:
            body = await request.json()
        except ValueError:
            raise KernelError( "malformed_request", "The request body is not JSON." )
        if not isinstance( body, dict ): raise KernelError( "malformed_request", "The request body is an object of fields to change." )
        row = find_row( services, persona_id )
        changes = validate_patch( body, caller, persona_id )
        actor   = build_actor( caller )
        async with services.registry.lock:
            for key, value in changes:
                if key == "manager_id":
                    if value is None:
                        if row.role != "chief_of_staff": fail_invalid( "manager_id", value, "Only the chief of staff has no manager." )
                    else:
                        try:
                            manager = services.registry.get_row( value )
                        except KeyError:
                            manager = None
                        if manager is None or manager.state == "closed" or value == persona_id:
                            fail_invalid( "manager_id", value, "A manager is another live persona's id." )
                        if value in [ member.persona_id for member in services.registry.list_rows( persona_id, True ) ]:
                            fail_invalid( "manager_id", value, "A manager cannot be one of the persona's own reports, direct or indirect." )
                    services.write_kernel_record( "fleet.reassigned", { "persona_id": persona_id, "from": row.manager_id, "to": value, "actor": actor } )
                    services.registry.update_row( persona_id, { "manager_id": value } )
                    continue
                before = row.topic if key == "topic" else row.settings.get( key[ len( "settings." ): ] )
                if key == "topic":
                    services.registry.update_row( persona_id, { "topic": value } )
                else:
                    name     = key[ len( "settings." ): ]
                    settings = { **row.settings }
                    if value is None: settings.pop( name, None )
                    else:             settings[ name ] = value
                    services.registry.update_row( persona_id, { "settings": settings } )
                services.write_persona_record( persona_id, "persona.setting", { "key": key, "from": before, "to": value, "actor": actor } )
        return describe_row_of( services, row )

    @application.post( "/personas/{persona_id}/messages" )
    async def send_message( persona_id: str, body: MessageBody, request: Request ):
        """
        Deliver an operator message to a persona and return its delivery metadata.

        Delivery lifts any active operator hold on the persona (`PersonaHost.deliver`). Marks the message urgent only when requested and the persona is busy.

        Requires:
            - `request.state.caller` is an operator.
            - `persona_id` identifies an existing persona row.
            - `body.channel` is a member of `CHANNELS`.

        Ensures:
            - The message is delivered through `services.deliver`.
            - Returns a dictionary with `message_id`, `disposition`, and `queued_position`.
            - `disposition` is `held_crash_looping`, `deferred_quota`, `deferred_login`, `deferred_launch`, `running`, `queued`, `waking` or `deferred_capacity`.

        Raises:
            - An error via `require_operator` when the caller is not an operator.
            - An error via `find_row` when `persona_id` is not found.
            - An error via `fail_invalid` when `body.channel` is not in `CHANNELS`.
        """
        caller = request.state.caller
        require_operator( caller )
        row = find_row( services, persona_id )
        if body.channel not in CHANNELS: fail_invalid( "channel", body.channel, f"A channel is {' or '.join( CHANNELS )}." )
        held        = services.sessions.get( persona_id )                              # what is kept on the session; no launch is built here (detail 396)
        disposition = decide_send_disposition( row, body.text, services.has_room_to_wake( row ), held is not None and held.is_launch_deferred() )
        message_id = uuid.uuid4().hex
        message = InboundMessage( persona_id, message_id, "voice", CHANNEL_OF_MESSAGE[ body.channel ], body.text, body.urgent and row.state == "busy",
                                  services.clock.time(), raw={ "actor": build_actor( caller ), "disposition": disposition } )
        if disposition == "waking" and services.is_vetting is not None and services.is_vetting():
            session = services.sessions.get( persona_id )
            start_after_reply( services, deliver_after_reply( services, row, message ) )
            return { "message_id": message_id, "disposition": disposition, "queued_position": 1 if session is None else len( session.collaborators.inbox.queue ) + 1 }
        queued_position = await services.deliver( row, message )
        return { "message_id": message_id, "disposition": disposition, "queued_position": queued_position }

    @application.post( "/personas/{persona_id}/interrupt" )
    async def interrupt_persona( persona_id: str, request: Request, body: InterruptBody = InterruptBody(), wait: float = 0.0 ):
        """
        Interrupt a busy persona and optionally wait for it to settle.

        When the persona is busy, this endpoint interrupts its active session and records any hold on the registry row. It then polls until the wait expires or the persona leaves the busy and interrupting states.

        Requires:
            - `request.state.caller` has operator privileges.
            - `wait` is between 0 and `WAIT_LIMIT_SECONDS` inclusive.
            - `body.hold_seconds`, when provided, is 0 or greater.
            - `persona_id` exists in the registry.

        Ensures:
            - Returns the interrupt decision reply.
            - Interrupts the active session and updates the registry hold when the persona is busy.

        Raises:
            - An authorization error when the caller is not an operator.
            - A validation error when `wait` or `hold_seconds` is out of range.
            - A not-found error when `persona_id` is absent from the registry.
        """
        caller = request.state.caller
        require_operator( caller )
        if not 0 <= wait <= WAIT_LIMIT_SECONDS: fail_invalid( "wait", wait, f"The wait is 0 to {WAIT_LIMIT_SECONDS} seconds." )
        hold_seconds = services.interrupt_hold_seconds if body.hold_seconds is None else body.hold_seconds
        if hold_seconds < 0: fail_invalid( "hold_seconds", hold_seconds, "A hold is 0 seconds or more." )
        row = find_row( services, persona_id )
        session = services.sessions.get( persona_id )
        busy, reply, hold = decide_interrupt( row, hold_seconds, services.clock.time(), session.describe_open_call() if session is not None else None )
        if busy:
            if session is not None: await session.interrupt( "operator", actor=build_actor( caller ), hold_seconds=hold_seconds, reason=body.reason )
            if hold is not None: services.registry.update_row( persona_id, { "hold": hold } )
            deadline = services.clock.time() + wait
            while services.clock.time() < deadline and row.state in ( "busy", "interrupting" ): await asyncio.sleep( 0.02 )
        return reply

    @application.post( "/personas/{persona_id}/hold" )
    async def declare_persona_hold( persona_id: str, request: Request, body: HoldBody ):
        """
        Declare a persona's own hold.

        The hold covers the owed set as it stands now unless the request names what it covers. When the task store cannot be
        read and nothing is named, the hold covers nothing, so every owed row pokes through.

        Requires:
            - `request.state.caller` is the persona the path names.

        Ensures:
            - The row's `hold` is stored in the one form, `until` stamped from the kernel's clock and capped, and returned.
            - One `turn_end.hold` is written.

        Raises:
            - KernelError `operator_only` while the operator's hold stands; the row's `hold` is unchanged.
            - KernelError `persona_not_found`, `not_your_persona`, `persona_closed`, or `invalid_value` for a blank reason,
              a lifetime that is not positive or a `covers` that is not a list of pairs.
        """
        caller = request.state.caller
        row    = find_row( services, persona_id )
        require_persona_itself( caller, persona_id )
        if row.state == "closed": raise KernelError( "persona_closed", f"Persona {persona_id} is closed.", closed_at=row.closed_at )
        covers    = read_covers( body.covers )
        task_rows = None
        if not covers and services.read_owed_rows is not None: task_rows = await services.read_owed_rows( row.voice_persona )
        now     = services.clock.time()
        owed    = evaluate_owed( task_rows or [], [], [], None, now, 0 )          # the other three signals are Phase 2's
        try:
            hold = declare_hold( body.reason, body.ttl_seconds, now, owed, services.hold_maximum_seconds, covers=covers, awaiting=body.awaiting )
        except ValueError as problem:
            field_name, value = ( "reason", body.reason ) if "reason" in str( problem ) else ( "ttl_seconds", body.ttl_seconds )
            fail_invalid( field_name, value, str( problem ) )
        stored = build_stored_hold( hold, "persona" )
        # Read the row again: the operator may have interrupted while the owed rows were read.
        require_no_operator_hold( find_row( services, persona_id ).hold, persona_id, services.clock.time() )
        services.registry.update_row( persona_id, { "hold": stored } )
        services.write_persona_record( persona_id, "turn_end.hold", dict( stored ) )
        return stored

    @application.delete( "/personas/{persona_id}/hold" )
    async def release_persona_hold( persona_id: str, request: Request ):
        """
        Lift a persona's hold.

        Requires:
            - `request.state.caller` passes `require_release_caller`.

        Ensures:
            - The row's `hold` is None, and one `turn_end.release` is written when there was a hold.
            - Returns None.

        Raises:
            - KernelError `persona_not_found`, `not_your_persona`, `operator_only` or `persona_closed`.
        """
        caller = request.state.caller
        row    = find_row( services, persona_id )
        require_release_caller( caller, persona_id, row.hold )
        if row.state == "closed": raise KernelError( "persona_closed", f"Persona {persona_id} is closed.", closed_at=row.closed_at )
        if row.hold is None: return None
        services.registry.update_row( persona_id, { "hold": None } )
        services.write_persona_record( persona_id, "turn_end.release", { "by": "operator" if caller.kind == "operator" else "persona" } )
        return None

    @application.post( "/gate" )
    async def judge_tool_call( body: GateBody, request: Request, background: BackgroundTasks ):
        """
        Judge one tool call a persona's hook asks about, and answer at once.

        The route is exempt from the contract check, and answers while the kernel is stopping. It never waits on a person. It writes one record of the call; a refusal's record is synced before the reply.

        Requires:
            - `request.state.caller` was set by the shared checks.

        Ensures:
            - The caller is the persona the body names, or the request is refused before any row is read.
            - The payload's `modelName`, when it names one, is reported to the persona's live session before the call is judged; a row with no live session reports none and is still judged.
            - Each readable line of `body.unreachable` is written as one `gate.unreachable` before the call is judged; a line that cannot be read is skipped and the call is still answered.
            - Returns `{ allow, reason, rule, mode }`, and `ticket` when there is one.
            - Writes `gate.allow`, `gate.would_deny`, `gate.deny` or `gate.ask` to the persona's log, with the engine's identifiers and how the caller is known.
            - Awaits `services.settle_gate` after the decision and before the reply, when it is set.
            - Under `observe` and `acts` the witness is started after the reply is sent; it decides nothing.

        Raises:
            - KernelError `not_your_persona` from `require_gate_caller`.
            - KernelError `persona_not_found` when no row names the persona.
        """
        caller = request.state.caller
        require_gate_caller( caller, body.persona_id, services.every_safeguard_required )
        row    = find_row( services, body.persona_id )
        for kept_line in body.unreachable or []:                       # after the caller and the row are known, before the call is judged
            fields = build_unreachable_record( kept_line )
            if fields is not None: services.write_persona_record( row.persona_id, "gate.unreachable", fields )
        read   = read_tool_payload( body.payload )
        session = services.sessions.get( row.persona_id )
        if session is not None and read[ "model_name" ]: await session.report_model( read[ "model_name" ], "hook_payload" )      # before the call is judged; none for a row with no live session
        reading = services.gate_reading
        by_acts = reading is not None and reading.decides == ACTS
        call    = build_gate_call( body.engine, read[ "engine_tool" ], read[ "engine_arguments" ], row.workspace,
                                   is_subagent_call( read[ "conversation_id" ], read[ "root_conversation_id" ], read[ "parent_conversation_id" ] ), with_acts=not by_acts )
        matches = []
        if by_acts: call, matches = await reading.judge_call( call, row )      # before `decide`, once for the call
        if reading is not None: matches = [ *matches, *await reading.judge_file_call( call, row ) ]      # a write or an edit, under `observe` and `acts`
        decision = decide( build_call_table( services.gate_rules, call, matches ), call, row )
        if services.settle_gate is not None:
            await services.settle_gate( row, call, decision, session.identity.engine_version if session is not None else row.engine_version )
        call_id = mint_call_id()
        kind, fields, durable = build_record( decision, call_id, row.role, call.tool, call.engine_tool, call.arguments, caller.identity,
                                              step=read[ "step" ], conversation_id=read[ "conversation_id" ], engine_call_id=read[ "engine_call_id" ],
                                              root_conversation_id=read[ "root_conversation_id" ], parent_conversation_id=read[ "parent_conversation_id" ] )
        await write_call_record( services, row.persona_id, kind, fields, durable )
        if reading is not None: background.add_task( reading.start_witness, call, row, decision, call_id, fields[ "args_sha256" ] )      # after the reply
        return build_reply( decision )

    @application.get( "/jobs" )
    async def list_jobs( request: Request ):
        """
        Return the job table (kernel lifecycle spec, Section 8).

        Requires:
            - the caller is an operator

        Ensures:
            - returns `{ jobs: [ … ] }`, one entry per job as `JobTable.describe_jobs` gives it

        Raises:
            - KernelError `operator_only` for a persona; `state_conflict` when no table is connected
        """
        require_operator( request.state.caller )
        return { "jobs": find_job_table( services ).describe_jobs() }

    @application.post( "/jobs/{name}/run", status_code=202 )
    async def run_job( name: str, request: Request, body: JobRunBody = JobRunBody() ):
        """
        Force one run of a job now, or list what `log.sweep` would delete (rows 277 and 278).

        Requires:
            - the caller is an operator

        Ensures:
            - `dry_run` (for `log.sweep` alone) answers 200 `{ dry_run: true, would_delete: [ … ] }`, each entry in `log.swept`'s
              fields, whether or not the job is running, and writes no `job.*` and no `log.swept`
            - otherwise the run is claimed under the registry lock and answered 202 with the job's entry, `running` true; the run
              writes `job.started { name, forced: true }` and later `job.finished`

        Raises:
            - KernelError `operator_only` for a persona
            - KernelError `invalid_value` (field `name`) for a job the table does not hold; (field `dry_run`) for a job with no dry run
            - KernelError `state_conflict`, `<name> is already running`, for a job already running, with nothing written
        """
        require_operator( request.state.caller )
        table = find_job_table( services )
        if body.dry_run:
            try:
                would_delete = await table.preview_run( name )
            except JobUnknown:
                refuse_unknown_job( services, name )
            except DryRunRefused:
                fail_invalid( "dry_run", True, f"Only log.sweep takes a dry run; {name} does not." )
            return JSONResponse( { "dry_run": True, "would_delete": would_delete }, status_code=200 )
        async with services.registry.lock:
            try:
                table.start_forced_run( name )
            except JobUnknown:
                refuse_unknown_job( services, name )
            except JobAlreadyRunning:
                raise KernelError( "state_conflict", f"{name} is already running" )              # the spec's words, which the command prints after `lupin: `
        return next( job for job in table.describe_jobs() if job[ "name" ] == name )

    @application.get( "/engines" )
    async def list_vetted_engines( request: Request ):
        """
        Return the vetted-versions file entry by entry.

        A run in progress shows as `running`, as the vetting spec's Section 14 has it.

        Requires:
            - the caller is an operator

        Ensures:
            - returns `{ engines: [ … ] }`, one entry for each version of each engine as `PersonaHost.describe_engines` gives it; an entry with no verdict says `verdict: none`

        Raises:
            - KernelError `operator_only` for a persona; `state_conflict` when no host is connected or the file cannot be read
        """
        require_operator( request.state.caller )
        return { "engines": find_engine_callable( services.list_engines )() }

    @application.post( "/engines/{binary}/vet", status_code=202 )
    async def vet_engine( binary: str, request: Request, body: VetBody = VetBody() ):
        """
        Force one trial of the installed version of an engine, bypassing the cache.

        The vetting spec's Sections 6 and 14 give the rules.

        Requires:
            - the caller is an operator

        Ensures:
            - the run is claimed under the registry lock and answered 202 at once; a run asked for while another of the engine runs waits on its lock (no 409)
            - the verdict replaces the stored one; the answer is read with `GET /engines`

        Raises:
            - KernelError `operator_only` for a persona
            - KernelError `invalid_value` (field `binary`) for an engine the host does not know; (field `model`) when no model is given and the operator's manifest is missing
        """
        require_operator( request.state.caller )
        force_vetting = find_engine_callable( services.force_vetting )
        if binary not in services.reader.engines: refuse_unknown_engine( services, binary )
        async with services.registry.lock:
            force_vetting( binary, body.model )
        return { "engine": binary, "started": True }

    return application


def collect_contract_items( document ):
    """
    Collect the public API contract items from an OpenAPI document.

    Requires:
        - document is an OpenAPI dict as returned by application.openapi().

    Ensures:
        - returns a set of text items representing what callers can rely on.
        - includes each HTTP method and path, its response statuses, and its parameters.
        - includes each schema property and each enum value.

    Raises:
        - nothing
    """
    items = set()
    for path, operations in document.get( "paths", {} ).items():
        for method, operation in operations.items():
            items.add( f"{method.upper()} {path}" )
            for status in operation.get( "responses", {} ): items.add( f"{method.upper()} {path} -> {status}" )
            for parameter in operation.get( "parameters", [] ): items.add( f"{method.upper()} {path} ? {parameter[ 'name' ]}" )
    for name, schema in document.get( "components", {} ).get( "schemas", {} ).items():
        for prop, detail in schema.get( "properties", {} ).items():
            items.add( f"{name}.{prop}" )
            for value in detail.get( "enum", [] ): items.add( f"{name}.{prop} = {value}" )
        for value in schema.get( "enum", [] ): items.add( f"{name} = {value}" )
    return items


def find_removed_contract_items( committed, generated ):
    """
    Return sorted contract items present in committed but missing from generated.

    A removal fails the suite unless `API_VERSION` has risen.

    Ensures:
        - returns a sorted list of items in committed that are absent from generated

    Raises:
        - nothing
    """
    return sorted( collect_contract_items( committed ) - collect_contract_items( generated ) )
