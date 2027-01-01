"""
Control API contract, error responses, caller identification, and pure kernel rules.

Defines the shared error body, the three kernel states, and API contract version checks.
Reads caller identity from the Unix socket and implements pure rules for send, interrupt,
settings, and upgrade plans. Serves FastAPI over a Unix socket with no lupin imports.
"""
import socket, struct
from dataclasses import dataclass
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from uvicorn.protocols.http.h11_impl import H11Protocol

API_VERSION, API_MINIMUM = 1, 1          # the kernel answers every contract in [ minimum, version ]

# ---------------------------------------------------------------- 1. the error body

from uhw_kernel.file_reading import read_text_file

# the error words and `KernelError` live in `kernel_errors` (standard library only); re-exported here
from uhw_kernel.kernel_errors import CATALOGUE, KernelError
from uhw_kernel.turn_end import COVERS_ALL, Hold, build_stored_hold, is_hold_live, read_hold

def build_error_response( error ):
    """
    Build a JSON error response from a structured error object.

    Requires:
        - error provides code, message, and detail attributes.
        - error.code is present in the error catalogue.

    Ensures:
        - Returns a JSONResponse with the catalogue status code and error payload.
        - Sets the Retry-After header to "1" when the catalogue entry is retryable.

    Raises:
        - KeyError when error.code is not in the error catalogue.
    """
    status, retryable = CATALOGUE[ error.code ]
    body = { "error": { "code": error.code, "message": error.message, "retryable": retryable, "detail": error.detail } }
    return JSONResponse( body, status_code=status, headers={ "Retry-After": "1" } if retryable else {} )

# ---------------------------------------------------------------- 2. starting, ready, stopping

EXEMPT_FROM_CONTRACT   = { ( "POST", "/gate" ) }     # a caller of any contract number reaches the gate, which refuses by the persona's row (N4)
ANSWERS_WHILE_STOPPING = { ( "POST", "/gate" ), ( "POST", "hold" ), ( "DELETE", "hold" ), ( "POST", "interrupt" ) }

def find_state_refusal( state, method, path ):
    """
    Return a refusal error when the kernel state blocks the request, or None.

    `starting` admits `/health` alone. `stopping` admits GET reads, the gate, the hold and the interrupt.

    Ensures:
        - returns None when `state` is `ready` or `path` is `/health`
        - returns a `kernel_starting` KernelError when `state` is `starting` and `path` is not `/health`
        - returns None when `state` is `stopping` and the request is GET or in `ANSWERS_WHILE_STOPPING`
        - returns a `kernel_stopping` KernelError for all other requests

    Raises:
        - nothing
    """
    if state == "ready" or path == "/health": return None
    if state == "starting":
        return KernelError( "kernel_starting", "The kernel is starting; try again in a few seconds." )
    last = path.rstrip( "/" ).rsplit( "/", 1 )[ -1 ]
    if method == "GET" or ( method, path ) in ANSWERS_WHILE_STOPPING or ( method, last ) in ANSWERS_WHILE_STOPPING: return None
    return KernelError( "kernel_stopping", "The kernel is stopping and is not changing the fleet; try again after it restarts." )

# ---------------------------------------------------------------- 3. the contract number

def parse_client( header ):
    """
    Parse a Lupin-Client header value into client name, build, and API version.

    For example, "tool-server/0.3.1 api=1" parses to ("tool-server", "0.3.1", 1).

    Requires:
        - header is a string or None.

    Ensures:
        - Returns ("unknown", "", None) when header is empty or None.
        - Returns (name, build, api_version) with api_version as an int or None.

    Raises:
        - nothing
    """
    if not header: return "unknown", "", None
    head, _, tail = header.partition( " " )
    name, _, build = head.partition( "/" )
    api = tail.strip().removeprefix( "api=" )
    return name, build, int( api ) if api.isdigit() else None

def find_version_refusal( client_api, version=API_VERSION, minimum=API_MINIMUM ):
    """
    Return a KernelError when client_api falls outside the supported version range.

    Ensures:
        - Returns None when client_api is None or between minimum and version inclusive.
        - Returns a KernelError with code api_version_unsupported otherwise.
        - Attaches client_api, api_version, and api_minimum to the returned error.

    Raises:
        - nothing
    """
    if client_api is None or minimum <= client_api <= version: return None
    return KernelError( "api_version_unsupported",
        f"This caller speaks contract {client_api}; the kernel speaks {minimum} to {version}. Re-spin the persona or update the client.",
        client_api=client_api, api_version=version, api_minimum=minimum )

# ---------------------------------------------------------------- 4. old callers after an upgrade

def build_upgrade_plan( rows, version=API_VERSION, minimum=API_MINIMUM ):
    """
    After a start: who runs as is, who is re-spun when next idle, who is re-spun now.

    Ensures:
        - A row that holds no contract number counts as below the minimum and is re-spun now.
    """
    plan = { "current": [], "upgrade_pending": [], "respin_now": [] }
    for row in rows:
        if row.state == "closed": continue
        key = "current" if row.client_api == version else "respin_now" if row.client_api is None or row.client_api < minimum else "upgrade_pending"
        plan[ key ].append( row.persona_id )
    return plan

# ---------------------------------------------------------------- 5. who is calling

UNREAD = object()   # the cgroup was not read at connection time (an in-process caller with no socket)

class PeerAddress( tuple ):
    """
    Peer identity tuple of (user_id, process_id) with a cgroup_text attribute.

    cgroup_text holds the caller's /proc/<pid>/cgroup read when the connection was accepted, while the process was certain to be alive. It is None when /proc/<pid>/cgroup could not be read.
    """
    def __new__( cls, user_id, process_id, cgroup_text ):
        """
        Create an instance from the user and process IDs and attach cgroup_text.

        Ensures:
            - Returns a new instance initialized with (user_id, process_id).
            - Sets the cgroup_text attribute on the returned instance.

        Raises:
            - nothing
        """
        address = super().__new__( cls, ( user_id, process_id ) )
        address.cgroup_text = cgroup_text
        return address

class PeerProtocol( H11Protocol ):
    """
    Populate scope["client"] with the calling process as a PeerAddress.

    Peer credentials are read from the socket via SO_PEERCRED on connection. The cgroup is read once when the connection opens. A caller that sends and exits would otherwise appear as a process with no scope.
    """
    def connection_made( self, transport ):
        """
        Record the peer identity when a client connects.

        Reads the peer user ID, process ID, and cgroup from the underlying Unix socket.

        Requires:
            - transport provides a connected Unix socket via `get_extra_info("socket")`.

        Ensures:
            - `self.client` holds a `PeerAddress` populated with the peer user ID, process ID, and cgroup.

        Raises:
            - OSError when reading socket peer credentials or the peer cgroup fails.
        """
        super().connection_made( transport )
        raw = transport.get_extra_info( "socket" ).getsockopt( socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize( "3i" ) )
        process_id, user_id, _ = struct.unpack( "3i", raw )
        self.client = PeerAddress( str( user_id ), process_id, read_cgroup( process_id ) )

def find_persona_of_cgroup( text ):
    """The persona whose scope a /proc/<pid>/cgroup line names, or None."""
    unit = ( text or "" ).strip().rsplit( "/", 1 )[ -1 ]
    return unit[ len( "lupin-persona-" ):-len( ".scope" ) ] if unit.startswith( "lupin-persona-" ) and unit.endswith( ".scope" ) else None

def read_cgroup( process_id ):
    """
    Return the cgroup file contents for a process, or None on read failure.

    Ensures:
        - Returns the text of /proc/<process_id>/cgroup when the file is readable.
        - Returns None if opening or reading the file raises OSError.

    Raises:
        - nothing
    """
    return read_text_file( f"/proc/{process_id}/cgroup" )

@dataclass( frozen=True )
class Caller:
    """
    Immutable identity record for a control API caller.

    The kind field is "persona" or "operator".
    The name field holds the persona ID or the declared client name.
    The identity field is "witnessed", "asserted", or "declared".
    """
    kind       : str                 # persona | operator
    name       : str                 # the persona id, or the declared client name
    identity   : str                 # witnessed | asserted | declared
    client_api : int | None = None

def identify_caller( process_id, client_header, asserted_persona_id=None, host_can_scope=True, read=read_cgroup, cgroup_text=UNREAD ):
    """
    Identify the calling persona or operator from process and client metadata.

    Requires:
        - `process_id` is the peer process ID, or `None` for an in-process caller.
        - `cgroup_text` is the cgroup read at connection time, or `UNREAD` to call `read(process_id)`.

    Ensures:
        - Returns a witnessed persona `Caller` when the process cgroup matches a persona.
        - Returns an asserted persona `Caller` when `asserted_persona_id` is given and `host_can_scope` is false.
        - Returns a declared operator `Caller` otherwise.

    Raises:
        - `KernelError` (`caller_unidentified`) when `process_id` is given and its cgroup cannot be read. An unknown caller is never treated as the operator.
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

def build_actor( caller ):
    """
    Build the `actor` every record a route writes carries, and the body `/whoami` answers.

    Requires:
        - caller provides `kind`, `name`, and `identity` attributes

    Ensures:
        - returns a dict with keys `kind`, `name`, and `identity` read from caller
    """
    return { "kind": caller.kind, "name": caller.name, "identity": caller.identity }


def require_operator( caller ):
    """
    Verify that the caller is an operator.

    Requires:
        - caller provides kind and name attributes.

    Ensures:
        - Returns None when caller.kind is "operator".

    Raises:
        - KernelError with code "operator_only" when caller.kind is not "operator".
    """
    if caller.kind != "operator":
        raise KernelError( "operator_only", "This route is for the operator; a persona cannot call it.", persona_id=caller.name )

def require_self_or_operator( caller, persona_id ):
    """
    Rejects persona callers that attempt to act on a different persona.

    Ensures:
        - Returns without error when caller is not a persona or matches persona_id.

    Raises:
        - KernelError with code "not_your_persona" when caller.kind is "persona" and caller.name differs from persona_id.
    """
    if caller.kind == "persona" and caller.name != persona_id:
        raise KernelError( "not_your_persona", f"Persona {caller.name} cannot change persona {persona_id}.", persona_id=persona_id )

def require_gate_caller( caller, persona_id, every_safeguard_required ):
    """
    Refuse a gate request whose caller is not the persona the body names.

    The gate mirrors `require_self_or_operator` and does not call it, because that function lets the operator through and its sentence speaks of changing a persona.

    Requires:
        - caller provides `kind`, `name` and `identity` attributes, as `identify_caller` gives them.

    Ensures:
        - Returns None when the caller is a persona whose name is `persona_id`, witnessed or asserted.
        - An asserted caller is believed, except where every safeguard is required.

    Raises:
        - KernelError `not_your_persona` for a caller that is no persona, whichever host it is on: the operator has no hook.
        - KernelError `not_your_persona` for a persona that names another persona.
        - KernelError `not_your_persona` for an asserted persona where every safeguard is required.
    """
    if caller.kind != "persona":
        raise KernelError( "not_your_persona", "The tool gate answers a persona's own hook, and this caller is no persona.", persona_id=persona_id )
    if caller.name != persona_id:
        raise KernelError( "not_your_persona", f"Persona {caller.name} cannot ask the tool gate about a call of persona {persona_id}.", persona_id=persona_id )
    if caller.identity == "asserted" and every_safeguard_required:
        raise KernelError( "not_your_persona", "This host requires every safeguard, so the kernel does not take a caller's word for which persona it is.", persona_id=persona_id )

# ---------------------------------------------------------------- 6. interrupt

def decide_interrupt( row, hold_seconds, now, open_call=None ):
    """
    Compute the interrupt signal, reply payload, and optional hold for a persona.

    A persona that is not busy is not an error. `open_call` is the session's live open call, since the row holds none.

    Ensures:
        - Returns `(signal, reply, hold)` where `signal` is true when `row.state` is `busy` or `awaiting_human`.
        - `reply` includes `open_call` and state `interrupting` when `signal` is true, otherwise `None` and `row.state`.
        - `hold` is an operator hold dict when `hold_seconds > 0`, otherwise `None`.

    Raises:
        - KernelError when `row.state` is `closed`.
    """
    if row.state == "closed":
        raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
    hold = None
    if hold_seconds > 0:
        hold = build_stored_hold( Hold( reason="interrupted by the operator", until=now + hold_seconds, covers=COVERS_ALL ), "operator" )
    busy = row.state in ( "busy", "awaiting_human" )
    return busy, { "interrupted": busy, "open_call": open_call if busy else None, "state": "interrupting" if busy else row.state }, hold

# ---------------------------------------------------------------- 7. the hold routes

def require_persona_itself( caller, persona_id ):
    """
    Admit the persona itself and no one else, the caller the hold's declaration takes.

    Ensures:
        - returns None when the caller is the persona the path names

    Raises:
        - KernelError `not_your_persona` for another persona and for the operator
    """
    if caller.kind != "persona" or caller.name != persona_id:
        raise KernelError( "not_your_persona", f"Only persona {persona_id} declares its own hold.", persona_id=persona_id )

def require_release_caller( caller, persona_id, hold ):
    """
    Admit a caller that may lift a persona's hold.

    The one place this is decided: the persona lifts its own hold, never the operator's, and the operator lifts either.

    Requires:
        - hold is the row's `hold` object, or None

    Ensures:
        - returns None for the operator, and for the persona itself when the hold is not the operator's

    Raises:
        - KernelError `not_your_persona` for another persona
        - KernelError `operator_only` for the persona when the hold is the operator's
    """
    if caller.kind == "operator": return
    if caller.name != persona_id:
        raise KernelError( "not_your_persona", f"Persona {caller.name} cannot release the hold of persona {persona_id}.", persona_id=persona_id )
    if hold is not None and hold.get( "by" ) == "operator":
        raise KernelError( "operator_only", "The operator's hold is lifted by the operator or by a person's message, not by the persona.", persona_id=persona_id )

def require_no_operator_hold( hold, persona_id, now ):
    """
    Refuse a persona's declaration while the operator's hold stands.

    Requires:
        - hold is the row's `hold` object, or None; now is the kernel clock

    Ensures:
        - returns None when the row has no operator's hold, or its lifetime has passed

    Raises:
        - KernelError `operator_only`, naming the operator's hold, while that hold stands
    """
    if hold is None or hold.get( "by" ) != "operator" or not is_hold_live( read_hold( hold ), now ): return
    raise KernelError( "operator_only", f"The operator's hold stands ({hold[ 'reason' ]}), so persona {persona_id} cannot declare a hold over it.", persona_id=persona_id )

def read_covers( covers ):
    """
    Read the `covers` of a hold request.

    Ensures:
        - returns a list of `( kind, id )` pairs, empty when the request names none

    Raises:
        - KernelError `invalid_value` when an item is not a pair of a coverable kind (`task` or `report`) and a non-blank id
    """
    pairs = []
    for item in covers:
        if not ( isinstance( item, ( list, tuple ) ) and len( item ) == 2 and item[ 0 ] in ( "task", "report" ) and isinstance( item[ 1 ], str ) and item[ 1 ] ):
            raise KernelError( "invalid_value", "`covers` is a list of [kind, id] pairs, the kind task or report.", field="covers", value=item )
        pairs.append( ( item[ 0 ], item[ 1 ] ) )
    return pairs

# ---------------------------------------------------------------- 9. settings

SETTINGS = {   # key: admitted values ( None clears the override and the manifest's value returns )
    "inbox.rider"            : ( True, False ),        "inbox.grade_dms"       : ( True, False ),
    "turn_end.pokes"         : ( True, False ),        "pressure.action"       : ( "respin", "advise" ),
    "memory.action"          : ( "respin", "advise" ), "watch.held_turn_action": ( "advise", "interrupt" ),
}
PATCHABLE = ( "manager_id", "topic", "settings" )

def validate_patch( body, caller, persona_id ):
    """
    Validate a persona patch body and return the changes to apply.

    Refuses unknown fields and settings by name. A persona caller may only set its own topic.

    Ensures:
        - Returns a list of (key, value) pairs for manager_id, topic, and settings keys.
        - Truncates a non-None topic string to 64 characters.

    Raises:
        - KernelError when body contains an unpatchable field.
        - KernelError when a persona caller targets another persona or changes fields other than topic.
        - KernelError when a setting name is unknown or its value is invalid.
    """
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

def decide_send_disposition( row, text, fits, launch_deferred=False ):
    """
    Decide where an incoming message goes for a persona.

    Messages are accepted unless the persona is closed. The `fits` flag is the capacity check for one wake.
    `launch_deferred` says the persona is held and this message will not try its launch again.

    Ensures:
        - Returns `"held_crash_looping"` when the persona is crash-looping.
        - Returns `"deferred_quota"` or `"deferred_login"` for a persona held on its allowance or its engine's sign-in.
        - Returns `"deferred_launch"` when `launch_deferred` is true and no word above applies.
        - Returns `"running"` for an idle process or `"queued"` for a busy one.
        - Returns `"waking"` when `fits` is true, or `"deferred_capacity"` otherwise.

    Raises:
        - KernelError when the encoded message exceeds `MESSAGE_LIMIT_BYTES`.
        - KernelError when the persona state is closed.
    """
    if len( text.encode() ) > MESSAGE_LIMIT_BYTES:
        raise KernelError( "message_too_large", "The message is over 1 MiB; put the content in a file and send its path.", limit_bytes=MESSAGE_LIMIT_BYTES )
    if row.state == "closed":
        raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed and takes no messages.", closed_at=row.closed_at )
    if row.crash_looping:    return "held_crash_looping"
    if row.state == "quota_blocked": return "deferred_quota"
    if row.state == "login_held":    return "deferred_login"
    if launch_deferred:      return "deferred_launch"
    if row.process_id:       return "running" if row.state == "idle" else "queued"
    return "waking" if fits else "deferred_capacity"

# ---------------------------------------------------------------- the application

def create_application( kernel, on_refusal=None ):
    """
    Build the FastAPI control application with shared checks, /health, and /whoami.

    The shared middleware handles caller identification, state checks, and API version checks.
    When given, `on_refusal` receives each middleware refusal because the exception handler does not see them.

    Requires:
        - `kernel` provides `state`, `host_can_scope`, `version`, `process_id`, `started_at`, and the registry.
        - `on_refusal`, when given, accepts `(request, error, caller)`.

    Ensures:
        - Returns a `FastAPI` application with `KernelError` handling, shared checks, `/health`, and `/whoami`.
        - Calls `on_refusal` for each refusal produced by the shared checks.

    Raises:
        - nothing
    """
    application = FastAPI()

    @application.exception_handler( KernelError )
    async def refuse( request, error ):
        """
        Answer a refused control request with the error response for its KernelError.

        Requires:
            - error is the KernelError the route raised

        Ensures:
            - returns build_error_response( error )

        Raises:
            - nothing
        """
        return build_error_response( error )

    @application.middleware( "http" )
    async def shared_checks( request: Request, call_next ):
        """
        Authenticate the caller and enforce state and API version checks on HTTP requests.

        Requests to `/health` proceed with an unknown operator caller when identification fails. Refused requests trigger `on_refusal` when configured and return an error response.

        Requires:
            - `request` is an incoming HTTP request.
            - `call_next` is an awaitable that dispatches the request and returns a response.

        Ensures:
            - Accepted requests have `request.state.caller` set before `call_next` runs.
            - Accepted responses include the `Lupin-Kernel-Api` version range header.
            - Refused requests return an error response without calling `call_next`.

        Raises:
            - nothing
        """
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
        exempt  = ( request.method, request.url.path ) in EXEMPT_FROM_CONTRACT
        refusal = find_state_refusal( kernel.state, request.method, request.url.path ) or ( None if exempt else find_version_refusal( caller.client_api ) )
        if refusal:
            if on_refusal is not None: on_refusal( request, refusal, caller )
            return build_error_response( refusal )
        request.state.caller = caller
        response = await call_next( request )
        response.headers[ "Lupin-Kernel-Api" ] = f"{API_MINIMUM}-{API_VERSION}"
        return response

    @application.get( "/health" )            # no registry lock
    async def health():
        """
        Return kernel health status and API version metadata.

        Reads kernel attributes directly without acquiring the registry lock.

        Ensures:
            - returns a dict with state, api_version, api_minimum, kernel_version, process_id, and started_at

        Raises:
            - nothing
        """
        return { "state": kernel.state, "api_version": API_VERSION, "api_minimum": API_MINIMUM,
                 "kernel_version": kernel.version, "process_id": kernel.process_id, "started_at": kernel.started_at }

    @application.get( "/whoami" )
    async def whoami( request: Request ):
        """
        Return the caller's kind, name, and identity from the request state.

        Requires:
            - `request.state.caller` is set and provides `kind`, `name`, and `identity` attributes.

        Ensures:
            - Returns a dictionary containing `kind`, `name`, and `identity` from `request.state.caller`.

        Raises:
            - nothing
        """
        return build_actor( request.state.caller )

    return application
