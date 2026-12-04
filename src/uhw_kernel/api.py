"""The control API: the kernel's routes on a Unix socket (Phase 1 spec, Section 11; control API contract spec, Sections 3 to 14).

`control_api.py` holds the contract's reference module (the error body, the three kernel states, the contract number, the caller read
from the socket, and the pure rules behind interrupt, settings and send). This module wires the routes to the kernel's services: the
registry and its lock, the sessions, the writers of the two logs. One body shape for every refusal; a spawn, a dismissal and a re-spin
answer 202 once their checks and rows are done and run the rest after the reply; the caller is witnessed from its scope, never trusted
from its words. Nothing here imports lupin.
"""
import asyncio
import hashlib
import json
import time
import uuid
from dataclasses import asdict, dataclass, field, make_dataclass
from typing import Optional

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from uhw_kernel.control_api import ( API_MINIMUM, API_VERSION, KernelError, build_error_response, create_application, decide_interrupt,
                                     decide_send_disposition, require_operator, validate_patch )
from uhw_kernel.events import InboundMessage
from uhw_kernel.persona_name import NameRefused, get_name_of, kernel_accepts
from uhw_kernel.registry import AdmissionRefusal, PersonaRow

CHANNELS            = ( "operator", "console" )
CHANNEL_OF_MESSAGE  = { "operator": "cli", "console": "console" }      # `InboundMessage.channel` for a human's message
RESPIN_TRIGGERS     = ( "operator", "persona", "pressure", "memory", "upgrade" )
WAIT_LIMIT_SECONDS  = 60
KEY_LIMIT_LENGTH    = 128
OVERRIDE_KEYS       = ( "engine", "model", "project", "brief", "voice_preference", "seed_memento", "billing" )
BLOCKED_FOR_RESPIN  = ( "provisioning", "respinning", "dismissing" )


class SpawnBody( BaseModel ):
    """`POST /personas`: a role and how many, with overrides of the role's template (fleet spec, Section 3)."""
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


class RespinBody( BaseModel ):
    """`POST /personas/{id}/respin` (fleet spec, Section 3)."""
    model_config = ConfigDict( extra="forbid" )
    trigger : str           = "operator"
    engine  : Optional[str] = None
    model   : Optional[str] = None


@dataclass
class KernelServices:
    """
    What the application is handed (everything the routes need and nothing they build).

    state, version, process_id, started_at, host_can_scope: as `control_api.create_application` reads them
    registry:                 the `registry.Registry`
    sessions:                 persona id -> `session.Session`, for the personas that have one
    reader:                   the admission configuration reader (`get_current()`), and build_capacity, build_quota: functions of its configuration
    write_kernel_record:      `( kind, data )`, the kernel's log
    write_persona_record:     `( persona_id, kind, data )`, one persona's log
    resolve_requests:         `( body: SpawnBody ) -> [ dict ]`, the row fields of each child (the role's template, the overrides, validated);
                              raises KernelError for what it refuses
    provision:                async `( row, request )`, everything after the reply: worktree, voice, vetting, the engine start
    begin_dismissal, begin_respin: async `( row )` and `( row, trigger )`, run after the reply
    can_fit_wake:             `( row ) -> bool`, whether the host has room to wake one persona (host capacity, check 4)
    deliver:                  async `( row, message ) -> queued_position`, hands a message to the persona's session or wakes it
    describe_status:          `() -> dict` with the keys `kernel`, `start`, `host`, `sockets`, `jobs` (the kernel's own figures)
    read_settings:            `() -> dict`, lupin's settings in force, from which a row's computed `name` is made; None for none
    interrupt_hold_seconds:   `kernel interrupt hold seconds`
    idempotency_minutes:      `kernel idempotency minutes`
    clock:                    object with `time()`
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
    can_fit_wake           : object
    deliver                : object
    describe_status        : object
    interrupt_hold_seconds : int
    idempotency_minutes    : int
    build_capacity         : object = None
    build_quota            : object = None
    read_settings          : object = None
    clock                  : object = time
    idempotency            : dict   = field( default_factory=dict )
    tasks                  : set    = field( default_factory=set )


def build_actor( caller ):
    """Ensures: the `actor` every record a route writes carries."""
    return { "kind": caller.kind, "name": caller.name, "identity": caller.identity }


ROW_OF_RECORD = make_dataclass( "PersonaRow", [ ( "name", str | None, field( default=None ) ) ], bases=( PersonaRow, ) )
ROW_OF_RECORD.__doc__ = PersonaRow.__doc__
# the row as a route answers it (the contract's Section 10.3): the stored row and `name`, computed when read and never stored (row 199,
# ruling 2); it keeps the contract's schema name `PersonaRow`, so the committed contract file names the same object


UNMEASURED_PRESSURE = { "ratio": None, "status": "unknown", "measured_at": None }


def describe_row( row, session=None, settings=None ):
    """
    Ensures:
        - the row of record as a dictionary (the contract's Section 10.3 and its amendments), with `open_call` read from `session`
          (the row never holds one)
        - `name` is computed when the row is read, under `settings`, and never stored (row 199, ruling 2: `persona_name.get_name_of`)
        - a row never measured, or reset at a re-spin, has `pressure` `{ ratio: null, status: unknown, measured_at: null }`, never null
          (Pressure-6's phase 3 clause: "after the spawn the row's `pressure` is `{ ratio: null, status: unknown }`")
    """
    description = asdict( row )
    description[ "name" ]      = get_name_of( row, settings )
    description[ "open_call" ] = session.describe_open_call() if session is not None else None
    if description[ "pressure" ] is None: description[ "pressure" ] = dict( UNMEASURED_PRESSURE )
    return description


def describe_row_of( services, row ):
    """Ensures: `describe_row` for the persona's live session, if it has one."""
    settings = services.read_settings() if services.read_settings is not None else None
    return describe_row( row, services.sessions.get( row.persona_id ), settings )


def fail_invalid( field_name, value, message ):
    """Raises: KernelError `invalid_value` naming the field."""
    raise KernelError( "invalid_value", message, field=field_name, value=value )


def start_after_reply( services, coroutine ):
    """Ensures: the work that follows a 202 runs in the background and a failure of it is the row's, never the caller's."""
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
    Ensures: the first reply kept for ( key, route, body hash ) while it is fresh, else None; the same key with another body is 409 `state_conflict`
    Raises: KernelError `malformed_request` for a key over 128 characters, `state_conflict` for the same key with a different route or body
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
    """Ensures: every voice name the body sets is in key form (canonical persona name spec, ruling 7). Raises KernelError 422 `invalid_value`
    with `detail.rule: key_form` naming the field and the value, before anything changes."""
    names = []
    if body.voice_persona is not None: names.append( ( "voice_persona", body.voice_persona ) )
    names += [ ( "overrides.voice_preference", entry ) for entry in body.overrides.get( "voice_preference", [] ) if entry != "*" ]
    for field_name, value in names:
        try:
            kernel_accepts( value, field_name )
        except NameRefused as refusal:
            raise KernelError( "invalid_value", refusal.message, **refusal.detail )


def check_overrides( body ):
    """Raises: KernelError `unknown_field` for an override key outside OVERRIDE_KEYS, `invalid_value` for a count under 1."""
    for key in body.overrides:
        if key not in OVERRIDE_KEYS: raise KernelError( "unknown_field", f"'{key}' is not an override; the overrides are {', '.join( OVERRIDE_KEYS )}.", field=key )
    if body.count < 1: fail_invalid( "count", body.count, "A spawn asks for at least one persona." )


def build_application( services ):
    """
    Requires: services is a KernelServices
    Ensures: the FastAPI application: `control_api`'s shared checks (state, contract number, caller), its `/health` and `/whoami`, and the routes
             of the contract; every refusal is a KernelError in the one body, written to the kernel's log as `api.refused`
    """
    def record_refusal( request, error, caller ):
        actor = build_actor( caller ) if caller is not None else None
        if error.code == "api_version_unsupported":
            services.write_kernel_record( "api.version_refused", { "actor": actor, "client_api": error.detail.get( "client_api" ), "api_minimum": API_MINIMUM, "api_version": API_VERSION } )
        else:
            services.write_kernel_record( "api.refused", { "route": f"{request.method} {request.url.path}", "code": error.code, "actor": actor } )

    application = create_application( services, on_refusal=record_refusal )

    def refuse_and_record( request, error ):
        record_refusal( request, error, request.state.caller )
        return build_error_response( error )

    @application.exception_handler( KernelError )
    async def handle_refusal( request, error ): return refuse_and_record( request, error )

    @application.exception_handler( RequestValidationError )
    async def handle_validation( request, error ):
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
        return refuse_and_record( request, KernelError( "internal_error", "The kernel hit a fault; the request changed nothing it could undo.", fault=type( error ).__name__ ) )

    # ------------------------------------------------------------------ reads

    @application.get( "/status" )
    async def read_status( request: Request ):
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
                 "host": figures[ "host" ], "fleet": fleet, "sockets": figures[ "sockets" ], "jobs": figures[ "jobs" ] }

    @application.get( "/personas" )
    async def list_personas( manager_id: Optional[str] = None, subtree: bool = False ):
        return { "rows": [ describe_row_of( services, row ) for row in services.registry.list_rows( manager_id, subtree ) ] }

    @application.get( "/personas/{persona_id}", response_model=ROW_OF_RECORD )
    async def read_persona( persona_id: str, wait_for: Optional[str] = None, timeout: float = 30.0 ):
        row = find_row( services, persona_id )
        if wait_for is not None:
            if not 0 <= timeout <= WAIT_LIMIT_SECONDS: fail_invalid( "timeout", timeout, f"The timeout is 0 to {WAIT_LIMIT_SECONDS} seconds." )
            deadline = services.clock.time() + timeout
            while row.state != wait_for and services.clock.time() < deadline: await asyncio.sleep( 0.02 )
        return describe_row_of( services, row )

    # ------------------------------------------------------------------ spawn, dismiss, respin

    @application.post( "/personas", status_code=202 )
    async def spawn_personas( body: SpawnBody, request: Request ):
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
        require_operator( request.state.caller )
        if body.trigger not in RESPIN_TRIGGERS: fail_invalid( "trigger", body.trigger, f"A trigger is one of {', '.join( RESPIN_TRIGGERS )}." )
        async with services.registry.lock:
            row = find_row( services, persona_id )
            if row.state == "closed": raise KernelError( "persona_closed", f"Persona {persona_id} is closed.", closed_at=row.closed_at )
            if row.state in BLOCKED_FOR_RESPIN:
                raise KernelError( "respawn_blocked", f"Persona {persona_id} is {row.state} and cannot be re-spun now.", state=row.state )
            services.registry.update_row( persona_id, { "state": "respinning" } )
        start_after_reply( services, services.begin_respin( row, body.trigger ) )
        return describe_row_of( services, row )

    # ------------------------------------------------------------------ settings, send, interrupt

    @application.patch( "/personas/{persona_id}", response_model=ROW_OF_RECORD )
    async def patch_persona( persona_id: str, request: Request ):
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
        caller = request.state.caller
        require_operator( caller )
        row = find_row( services, persona_id )
        if body.channel not in CHANNELS: fail_invalid( "channel", body.channel, f"A channel is {' or '.join( CHANNELS )}." )
        disposition = decide_send_disposition( row, body.text, services.can_fit_wake( row ) )
        if row.hold is not None and row.hold.get( "by" ) == "operator":                  # the next human message lifts the operator's hold
            services.registry.update_row( persona_id, { "hold": None } )
        message_id = uuid.uuid4().hex
        message = InboundMessage( persona_id, message_id, "voice", CHANNEL_OF_MESSAGE[ body.channel ], body.text, body.urgent and row.state == "busy",
                                  services.clock.time(), raw={ "actor": build_actor( caller ), "disposition": disposition } )
        queued_position = await services.deliver( row, message )
        return { "message_id": message_id, "disposition": disposition, "queued_position": queued_position }

    @application.post( "/personas/{persona_id}/interrupt" )
    async def interrupt_persona( persona_id: str, request: Request, body: InterruptBody = InterruptBody(), wait: float = 0.0 ):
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

    return application


def collect_contract_items( document ):
    """
    Requires: document is an OpenAPI document as `application.openapi()` returns it
    Ensures: the set of what a caller can rely on, as text: each `METHOD path`, each response status of it, each property of each schema
             and each value of each enum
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
    """Ensures: the sorted items the committed contract file holds and the generated document no longer does (Contract-3: a removal
    fails the suite unless `API_VERSION` has risen)."""
    return sorted( collect_contract_items( committed ) - collect_contract_items( generated ) )
