"""control_api.py — the control API contract (T09): one error body, the three kernel states,
the contract number, the caller read from the socket, and the pure rules behind send,
interrupt, settings and the upgrade plan. FastAPI on a Unix socket; no lupin imports.
"""
import socket, struct
from dataclasses import dataclass
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from uvicorn.protocols.http.h11_impl import H11Protocol

API_VERSION, API_MINIMUM = 1, 1          # the kernel answers every contract in [ minimum, version ]

# ---------------------------------------------------------------- 1. the error body

CATALOGUE = {   # code: ( http status, retryable )
    "malformed_request"       : ( 400, False ), "claim_refused"       : ( 403, False ),
    "operator_only"           : ( 403, False ), "not_your_persona"    : ( 403, False ),
    "caller_unidentified"     : ( 403, False ),
    "persona_not_found"       : ( 404, False ), "admission_refused"   : ( 409, False ),
    "persona_closed"          : ( 409, False ), "persona_has_reports" : ( 409, False ),
    "respawn_blocked"         : ( 409, False ), "state_conflict"      : ( 409, False ),
    "message_too_large"       : ( 413, False ), "unknown_field"       : ( 422, False ),
    "invalid_value"           : ( 422, False ), "api_version_unsupported": ( 426, False ),
    "internal_error"          : ( 500, False ), "kernel_starting"     : ( 503, True ),
    "kernel_stopping"         : ( 503, True ),
}

class KernelError( Exception ):
    """A refusal made before anything changed. `message` is one sentence a model can act on."""
    def __init__( self, code, message, **detail ):
        assert code in CATALOGUE, f"uncatalogued error code: {code}"
        self.code, self.message, self.detail = code, message, detail

def build_error_response( error ):
    status, retryable = CATALOGUE[ error.code ]
    body = { "error": { "code": error.code, "message": error.message, "retryable": retryable, "detail": error.detail } }
    return JSONResponse( body, status_code=status, headers={ "Retry-After": "1" } if retryable else {} )

# ---------------------------------------------------------------- 2. starting, ready, stopping

ANSWERS_WHILE_STOPPING = { ( "POST", "/gate" ), ( "POST", "hold" ), ( "DELETE", "hold" ) }

def find_state_refusal( state, method, path ):
    """None admits. `starting` admits /health alone; `stopping` admits reads, the gate and the hold."""
    if state == "ready" or path == "/health": return None
    if state == "starting":
        return KernelError( "kernel_starting", "The kernel is starting; try again in a few seconds." )
    last = path.rstrip( "/" ).rsplit( "/", 1 )[ -1 ]
    if method == "GET" or ( method, path ) in ANSWERS_WHILE_STOPPING or ( method, last ) in ANSWERS_WHILE_STOPPING: return None
    return KernelError( "kernel_stopping", "The kernel is stopping and is not changing the fleet; try again after it restarts." )

# ---------------------------------------------------------------- 3. the contract number

def parse_client( header ):
    """`Lupin-Client: tool-server/0.3.1 api=1` → ( "tool-server", "0.3.1", 1 ). A missing header is ( "unknown", "", None )."""
    if not header: return "unknown", "", None
    head, _, tail = header.partition( " " )
    name, _, build = head.partition( "/" )
    api = tail.strip().removeprefix( "api=" )
    return name, build, int( api ) if api.isdigit() else None

def find_version_refusal( client_api, version=API_VERSION, minimum=API_MINIMUM ):
    if client_api is None or minimum <= client_api <= version: return None
    return KernelError( "api_version_unsupported",
        f"This caller speaks contract {client_api}; the kernel speaks {minimum} to {version}. Re-spin the persona or update the client.",
        client_api=client_api, api_version=version, api_minimum=minimum )

# ---------------------------------------------------------------- 4. old callers after an upgrade

def build_upgrade_plan( rows, version=API_VERSION, minimum=API_MINIMUM ):
    """After a start: who runs as is, who is re-spun when next idle, who is re-spun now."""
    plan = { "current": [], "upgrade_pending": [], "respin_now": [] }
    for row in rows:
        if row.state == "closed": continue
        key = "current" if row.client_api == version else "upgrade_pending" if row.client_api >= minimum else "respin_now"
        plan[ key ].append( row.persona_id )
    return plan

# ---------------------------------------------------------------- 5. who is calling

UNREAD = object()   # the cgroup was not read at connection time (an in-process caller with no socket)

class PeerAddress( tuple ):
    """( user id, process id ) plus `cgroup_text`: the caller's /proc/<pid>/cgroup read when the connection was accepted, while the
    process was certain to be alive; None when it could not be read."""
    def __new__( cls, user_id, process_id, cgroup_text ):
        address = super().__new__( cls, ( user_id, process_id ) )
        address.cgroup_text = cgroup_text
        return address

class PeerProtocol( H11Protocol ):
    """Puts the calling process into scope[ "client" ] as a PeerAddress, read from the socket (SO_PEERCRED); its cgroup is read here, once,
    not per request, because a caller that sends and exits would otherwise be read as a process with no scope."""
    def connection_made( self, transport ):
        super().connection_made( transport )
        raw = transport.get_extra_info( "socket" ).getsockopt( socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize( "3i" ) )
        process_id, user_id, _ = struct.unpack( "3i", raw )
        self.client = PeerAddress( str( user_id ), process_id, read_cgroup( process_id ) )

def find_persona_of_cgroup( text ):
    """The persona whose scope a /proc/<pid>/cgroup line names, or None."""
    unit = ( text or "" ).strip().rsplit( "/", 1 )[ -1 ]
    return unit[ len( "lupin-persona-" ):-len( ".scope" ) ] if unit.startswith( "lupin-persona-" ) and unit.endswith( ".scope" ) else None

def read_cgroup( process_id ):
    try:
        with open( f"/proc/{process_id}/cgroup" ) as handle: return handle.read()
    except OSError:
        return None

@dataclass( frozen=True )
class Caller:
    kind       : str                 # persona | operator
    name       : str                 # the persona id, or the declared client name
    identity   : str                 # witnessed | asserted | declared
    client_api : int | None = None

def identify_caller( process_id, client_header, asserted_persona_id=None, host_can_scope=True, read=read_cgroup, cgroup_text=UNREAD ):
    """
    Requires: process_id is the peer's process id, or None for a caller with no socket (in-process); `cgroup_text` is the cgroup read at
              connection time when there is one, else `read( process_id )` is called
    Raises: KernelError `caller_unidentified` when a process id is given and its cgroup cannot be read: an unknown caller is never the operator
    """
    name, _, api = parse_client( client_header )
    witnessed = None
    if process_id:
        text = read( process_id ) if cgroup_text is UNREAD else cgroup_text
        if text is None: raise KernelError( "caller_unidentified", "The kernel could not tell which process is calling; connect again and keep the process running.", process_id=process_id )
        witnessed = find_persona_of_cgroup( text )
    if witnessed:                                   return Caller( "persona", witnessed, "witnessed", api )
    if asserted_persona_id and not host_can_scope:  return Caller( "persona", asserted_persona_id, "asserted", api )
    return Caller( "operator", name, "declared", api )

def require_operator( caller ):
    if caller.kind != "operator":
        raise KernelError( "operator_only", "This route is for the operator; a persona cannot call it.", persona_id=caller.name )

def require_self_or_operator( caller, persona_id ):
    if caller.kind == "persona" and caller.name != persona_id:
        raise KernelError( "not_your_persona", f"Persona {caller.name} cannot change persona {persona_id}.", persona_id=persona_id )

# ---------------------------------------------------------------- 6. interrupt

def decide_interrupt( row, hold_seconds, now, open_call=None ):
    """Returns ( signal, reply, hold ). A persona that is not busy is not an error. `open_call` is the session's live open call (the row holds none)."""
    if row.state == "closed":
        raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
    hold = { "reason": "interrupted by the operator", "until": now + hold_seconds, "by": "operator", "covers": "all" } if hold_seconds > 0 else None
    busy = row.state in ( "busy", "awaiting_human" )
    return busy, { "interrupted": busy, "open_call": open_call if busy else None, "state": "interrupting" if busy else row.state }, hold

# ---------------------------------------------------------------- 9. settings

SETTINGS = {   # key: admitted values ( None clears the override and the manifest's value returns )
    "inbox.rider"            : ( True, False ),        "inbox.dm_grades"       : ( True, False ),
    "turn_end.pokes"         : ( True, False ),        "pressure.action"       : ( "respin", "advise" ),
    "memory.action"          : ( "respin", "advise" ), "watch.held_turn_action": ( "advise", "interrupt" ),
}
PATCHABLE = ( "manager_id", "topic", "settings" )

def validate_patch( body, caller, persona_id ):
    """Returns the changes to apply, [ ( key, value ) ]. Refuses by name; a persona may set only its own topic."""
    for key in body:
        if key not in PATCHABLE: raise KernelError( "unknown_field", f"'{key}' cannot be changed; the fields are {', '.join( PATCHABLE )}.", field=key )
    if caller.kind == "persona":
        require_self_or_operator( caller, persona_id )
        if set( body ) - { "topic" }: raise KernelError( "operator_only", "A persona may change only its own topic.", persona_id=caller.name )
    changes = [ ( key, body[ key ] ) for key in ( "manager_id", "topic" ) if key in body ]
    if "topic" in body and body[ "topic" ] is not None: changes[ -1 ] = ( "topic", str( body[ "topic" ] )[ :64 ] )
    for key, value in ( body.get( "settings" ) or {} ).items():
        if key not in SETTINGS: raise KernelError( "unknown_field", f"'{key}' is not a setting; the settings are {', '.join( SETTINGS )}.", field=key )
        if value is not None and value not in SETTINGS[ key ]:
            raise KernelError( "invalid_value", f"'{key}' takes {' or '.join( map( str, SETTINGS[ key ] ) )}, or null to clear.", field=key, value=value )
        changes.append( ( f"settings.{key}", value ) )
    return changes

# ---------------------------------------------------------------- 10. send

MESSAGE_LIMIT_BYTES = 1024 * 1024

def decide_send_disposition( row, text, fits ):
    """Where a message goes. Taken unless the persona is closed; `fits` is the capacity check for one wake (D60)."""
    if len( text.encode() ) > MESSAGE_LIMIT_BYTES:
        raise KernelError( "message_too_large", "The message is over 1 MiB; put the content in a file and send its path.", limit_bytes=MESSAGE_LIMIT_BYTES )
    if row.state == "closed":
        raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed and takes no messages.", closed_at=row.closed_at )
    if row.crash_looping:    return "held_crash_looping"
    if row.process_id:       return "running" if row.state == "idle" else "queued"
    return "waking" if fits else "deferred_capacity"

# ---------------------------------------------------------------- the application

def create_application( kernel, on_refusal=None ):
    """`kernel` offers: state, host_can_scope, and the registry. Only /health and the shared checks are wired here.
    `on_refusal( request, error, caller )`, when given, is told of each refusal the shared checks make (the state and the contract number),
    which no exception handler sees, so that the caller of this function can write its record."""
    application = FastAPI()

    @application.exception_handler( KernelError )
    async def refuse( request, error ): return build_error_response( error )

    @application.middleware( "http" )
    async def shared_checks( request: Request, call_next ):
        client = request.scope.get( "client" )
        peer   = isinstance( client, PeerAddress )          # only the socket's own reading names a process; any other client is in-process
        try:
            caller = identify_caller( client[ 1 ] if peer else None, request.headers.get( "lupin-client" ), request.headers.get( "lupin-persona-id" ),
                                      kernel.host_can_scope, cgroup_text=client.cgroup_text if peer else UNREAD )
        except KernelError as refusal:
            if request.url.path != "/health":          # /health tells nothing a stranger may not know
                if on_refusal is not None: on_refusal( request, refusal, None )
                return build_error_response( refusal )
            caller = Caller( "operator", "unknown", "declared", None )
        refusal = find_state_refusal( kernel.state, request.method, request.url.path ) or find_version_refusal( caller.client_api )
        if refusal:
            if on_refusal is not None: on_refusal( request, refusal, caller )
            return build_error_response( refusal )
        request.state.caller = caller
        response = await call_next( request )
        response.headers[ "Lupin-Kernel-Api" ] = f"{API_MINIMUM}-{API_VERSION}"
        return response

    @application.get( "/health" )            # no registry lock
    async def health():
        return { "state": kernel.state, "api_version": API_VERSION, "api_minimum": API_MINIMUM,
                 "kernel_version": kernel.version, "process_id": kernel.process_id, "started_at": kernel.started_at }

    @application.get( "/whoami" )
    async def whoami( request: Request ):
        caller = request.state.caller
        return { "kind": caller.kind, "name": caller.name, "identity": caller.identity }

    return application
