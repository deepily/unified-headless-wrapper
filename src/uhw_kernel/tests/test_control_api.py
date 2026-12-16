"""
Contract tests for the kernel control API.

Covers error shapes, kernel state refusals, API version checks, and upgrade plans.
Verifies caller identification from cgroups, interrupt holds, settings patches, and send dispositions.
Includes a live Unix domain socket test for peer identification and HTTP responses.
"""
import os, threading, time, tempfile
from dataclasses import dataclass
import httpx, pytest, uvicorn
from uhw_kernel.control_api import *

@dataclass
class Row:
    """
    Test fixture representing a persona row for control API tests.
    """
    persona_id    : str = "a1b2c3d4"
    state         : str = "idle"
    process_id    : int | None = 4242
    crash_looping : bool = False
    closed_at     : float | None = None
    open_call     : dict | None = None
    client_api    : int = 1

@dataclass
class Kernel:
    """
    Minimal kernel stub holding status fields for control API tests.
    """
    state : str = "ready"; host_can_scope : bool = True; version : str = "0.0.1"; process_id : int = 1; started_at : float = 0.0

OPERATOR, PERSONA = Caller( "operator", "cli", "declared", 1 ), Caller( "persona", "a1b2c3d4", "witnessed", 1 )

def test_contract_1_every_refusal_has_one_shape():
    """
    Verify that every catalogued error produces the expected HTTP status and retry header.

    Ensures:
        - Every code in the error catalogue builds a response with its declared status code.
        - Retryable codes set the retry-after header to 1, and non-retryable codes do not.
        - Constructing KernelError with an uncatalogued code raises AssertionError.

    Raises:
        - AssertionError when any response check fails or an unknown code is accepted.
    """
    for code, ( status, retryable ) in CATALOGUE.items():
        response = build_error_response( KernelError( code, "A sentence." ) )
        assert response.status_code == status and ( response.headers.get( "retry-after" ) == "1" ) == retryable
    with pytest.raises( AssertionError ): KernelError( "made_up", "x" )

def test_contract_2_states():
    """
    Verify state-based request refusals during starting and stopping lifecycle states.

    During starting, health checks pass and gate calls return kernel_starting.
    During stopping, gate calls, persona reads, holds and interrupts pass while persona creation and messaging return kernel_stopping.

    Ensures:
        - Each find_state_refusal assertion passes for the tested starting and stopping routes.

    Raises:
        - AssertionError when any state refusal result does not match the expected code or None.
    """
    assert find_state_refusal( "starting", "GET", "/health" ) is None
    assert find_state_refusal( "starting", "POST", "/gate" ).code == "kernel_starting"
    assert find_state_refusal( "stopping", "POST", "/gate" ) is None                           # a draining turn still calls tools
    assert find_state_refusal( "stopping", "GET", "/personas" ) is None
    assert find_state_refusal( "stopping", "POST", "/personas/a1b2c3d4/hold" ) is None
    assert find_state_refusal( "stopping", "POST", "/personas/a1b2c3d4/interrupt" ) is None             # an interrupt during the drain is served
    assert find_state_refusal( "stopping", "POST", "/personas" ).code == "kernel_stopping"
    assert find_state_refusal( "stopping", "POST", "/personas/a1b2c3d4/messages" ).code == "kernel_stopping"

def test_contract_3_version_range():
    """
    Verify client header parsing and API version range refusal logic.

    Ensures:
        - parse_client extracts client name, version, and API version, or defaults on None.
        - find_version_refusal returns None when the client API version is within range.
        - find_version_refusal returns an api_version_unsupported refusal with version details when below minimum.

    Raises:
        - AssertionError when client parsing or version refusal checks fail.
    """
    assert parse_client( "tool-server/0.3.1 api=1" ) == ( "tool-server", "0.3.1", 1 )
    assert parse_client( None ) == ( "unknown", "", None )
    assert find_version_refusal( 2, version=2, minimum=1 ) is None and find_version_refusal( 1, version=2, minimum=1 ) is None
    refusal = find_version_refusal( 1, version=3, minimum=2 )
    assert refusal.code == "api_version_unsupported" and refusal.detail == { "client_api": 1, "api_version": 3, "api_minimum": 2 }

def test_contract_4_upgrade_plan():
    """
    Verify build_upgrade_plan groups active rows by API version and excludes closed rows.

    Ensures:
        - Active rows are grouped into current, upgrade_pending, and respin_now by client API version.
        - Closed rows are omitted from the returned upgrade plan.

    Raises:
        - AssertionError when build_upgrade_plan returns unexpected groupings.
    """
    rows = [ Row( "aaaaaaaa", client_api=3 ), Row( "bbbbbbbb", client_api=2 ), Row( "cccccccc", client_api=1 ), Row( "dddddddd", state="closed", client_api=1 ) ]
    assert build_upgrade_plan( rows, version=3, minimum=2 ) == { "current": [ "aaaaaaaa" ], "upgrade_pending": [ "bbbbbbbb" ], "respin_now": [ "cccccccc" ] }

def test_contract_5_caller_is_read_not_asserted():
    """
    Verify caller identification reads cgroup scope and enforces operator access.

    Ensures:
        - A persona cgroup scope yields a witnessed persona caller.
        - An asserted persona ID is ignored on a scoping host for a shell session.
        - An asserted persona ID is accepted when host_can_scope is false.
        - Calling require_operator for a persona caller raises KernelError with code operator_only.

    Raises:
        - nothing
    """
    scope = "0::/user.slice/user-1001.slice/user@1001.service/lupin.slice/lupin-personas.slice/lupin-persona-a1b2c3d4.scope\n"
    shell = "0::/user.slice/user-1001.slice/session-28.scope\n"
    assert identify_caller( 7, "tool-server/1 api=1", read=lambda _: scope ) == Caller( "persona", "a1b2c3d4", "witnessed", 1 )
    assert identify_caller( 7, "cli/1 api=1", asserted_persona_id="a1b2c3d4", read=lambda _: shell ) == Caller( "operator", "cli", "declared", 1 )   # omission or assertion changes nothing
    assert identify_caller( 7, None, asserted_persona_id="a1b2c3d4", host_can_scope=False, read=lambda _: shell ).identity == "asserted"
    with pytest.raises( KernelError ) as refused: require_operator( PERSONA )
    assert refused.value.code == "operator_only"

def test_contract_6_interrupt_holds():
    """
    Verify interrupt decisions for busy and idle rows.

    Ensures:
        - Busy rows produce an interrupt signal, an interrupting reply with the open call, and an operator hold.
        - Idle rows produce no signal and set `interrupted` to False.

    Raises:
        - AssertionError when `decide_interrupt` returns unexpected signal, reply, or hold values.
    """
    busy = Row( state="busy", open_call={ "tool": "bash", "age_seconds": 41 } )
    signal, reply, hold = decide_interrupt( busy, 900, now=1000, open_call=busy.open_call )
    assert signal and reply == { "interrupted": True, "open_call": { "tool": "bash", "age_seconds": 41 }, "state": "interrupting" }
    assert hold == { "reason": "interrupted by the operator", "until": 1900, "by": "operator", "awaiting": "none", "covers": "all" }
    signal, reply, _ = decide_interrupt( Row(), 900, now=1000 )
    assert not signal and reply[ "interrupted" ] is False                                  # idempotent, not an error

def test_contract_9_settings_patch():
    """
    Verify settings and topic patch validation rules for operator and persona callers.

    Checks valid settings flattening, topic truncation to 64 characters, and error codes
    for unknown fields, invalid values, and unauthorized edits.

    Ensures:
        - Valid settings patches flatten to dotted key-value tuples.
        - Overlong topic values truncate to 64 characters.
        - Invalid or unauthorized patches raise KernelError with the expected code.

    Raises:
        - nothing
    """
    assert validate_patch( { "settings": { "inbox.grade_dms": False, "pressure.action": None } }, OPERATOR, "a1b2c3d4" ) == [ ( "settings.inbox.grade_dms", False ), ( "settings.pressure.action", None ) ]
    assert validate_patch( { "topic": "x" * 80 }, PERSONA, "a1b2c3d4" ) == [ ( "topic", "x" * 64 ) ]
    for body, caller, persona_id, code in [ ( { "state": "idle" }, OPERATOR, "a1b2c3d4", "unknown_field" ),
                                            ( { "settings": { "voice": 1 } }, OPERATOR, "a1b2c3d4", "unknown_field" ),
                                            ( { "settings": { "memory.action": "kill" } }, OPERATOR, "a1b2c3d4", "invalid_value" ),
                                            ( { "manager_id": "bbbbbbbb" }, PERSONA, "a1b2c3d4", "operator_only" ),
                                            ( { "topic": "t" }, PERSONA, "bbbbbbbb", "not_your_persona" ) ]:
        with pytest.raises( KernelError ) as refused: validate_patch( body, caller, persona_id )
        assert refused.value.code == code

def test_contract_10_send_dispositions():
    """
    Verify send disposition outcomes and error codes across persona states.

    Ensures:
        - Each persona state and capacity flag maps to its expected disposition string.
        - Closed personas and oversized messages raise KernelError with the expected code.

    Raises:
        - nothing
    """
    assert decide_send_disposition( Row(), "hi", fits=True ) == "running"
    assert decide_send_disposition( Row( state="busy" ), "hi", fits=True ) == "queued"
    assert decide_send_disposition( Row( process_id=None, state="hibernated" ), "hi", fits=True ) == "waking"
    assert decide_send_disposition( Row( process_id=None, state="hibernated" ), "hi", fits=False ) == "deferred_capacity"
    assert decide_send_disposition( Row( process_id=None, crash_looping=True ), "hi", fits=True ) == "held_crash_looping"
    for row, text, code in [ ( Row( state="closed" ), "hi", "persona_closed" ), ( Row(), "x" * ( MESSAGE_LIMIT_BYTES + 1 ), "message_too_large" ) ]:
        with pytest.raises( KernelError ) as refused: decide_send_disposition( row, text, fits=True )
        assert refused.value.code == code

def test_contract_live_socket_reports_the_calling_process():
    """
    Verify the control API over a live Unix domain socket.

    Starts a uvicorn server with `PeerProtocol` on a temporary socket and exercises `/whoami` and `/health` with an HTTP client.

    Ensures:
        - `/whoami` reports the declared caller identity and rejects unsupported API versions.
        - `/health` reports the ready state and API version range header.
        - `/whoami` returns HTTP 503 with a retryable error while the kernel is starting, and `/health` stays at 200.
        - The background server is signaled to exit before returning.

    Raises:
        - AssertionError when any HTTP response or payload check fails.
    """
    kernel, path = Kernel(), os.path.join( tempfile.mkdtemp(), "kernel.sock" )
    server = uvicorn.Server( uvicorn.Config( create_application( kernel ), uds=path, http=PeerProtocol, log_level="error" ) )
    thread = threading.Thread( target=server.run, daemon=True )
    thread.start()
    # The socket file appears at bind, before listen; `started` is set once the server accepts connections
    deadline = time.monotonic() + 10
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline: raise RuntimeError( f"The test kernel did not start listening at {path}." )
        time.sleep( 0.005 )
    client = httpx.Client( transport=httpx.HTTPTransport( uds=path ), base_url="http://kernel", headers={ "Lupin-Client": "cli/0.0.1 api=1" } )
    assert client.get( "/whoami" ).json() == { "kind": "operator", "name": "cli", "identity": "declared" }
    health = client.get( "/health" )
    assert health.json()[ "state" ] == "ready" and health.headers[ "lupin-kernel-api" ] == "1-1"
    assert client.get( "/whoami", headers={ "Lupin-Client": "console/9 api=7" } ).json()[ "error" ][ "code" ] == "api_version_unsupported"
    kernel.state = "starting"
    refused = client.get( "/whoami" )
    assert refused.status_code == 503 and refused.json()[ "error" ][ "retryable" ] is True and client.get( "/health" ).status_code == 200
    server.should_exit = True

def test_contract_5_a_caller_whose_process_cannot_be_read_is_refused_never_the_operator():
    """
    Verify caller identification when process cgroup data is readable, missing, or absent.

    Ensures:
        - Readable persona cgroup text identifies the caller as a persona.
        - Missing cgroup data from read or connection time raises KernelError with code caller_unidentified.
        - Connection-time cgroup text takes precedence when read returns None.
        - An in-process caller with no PID is identified as an operator.

    Raises:
        - nothing
    """
    scope = "0::/user.slice/lupin-persona-a1b2c3d4.scope\n"
    assert identify_caller( 7, None, read=lambda _: scope ).kind == "persona"
    with pytest.raises( KernelError ) as refused: identify_caller( 7, None, read=lambda _: None )                 # the process has exited
    assert refused.value.code == "caller_unidentified"
    with pytest.raises( KernelError ): identify_caller( 7, None, cgroup_text=None )                                # unreadable at connection time
    assert identify_caller( 7, None, cgroup_text=scope, read=lambda _: None ).kind == "persona"                    # the connection-time reading wins
    assert identify_caller( None, "cli/1 api=1" ).kind == "operator"                                               # no socket: an in-process caller

def test_contract_5_the_cgroup_read_at_connection_time_decides_even_after_the_caller_has_gone():
    """
    Verify cgroup-based caller identification on /whoami and /health endpoints.

    Ensures:
        - A peer with a persona scope receives kind "persona" from /whoami.
        - A peer without a cgroup receives 403 and caller_unidentified from /whoami.
        - A peer without a cgroup still receives 200 from /health.

    Raises:
        - AssertionError when any response check fails.
    """
    import asyncio
    kernel = Kernel()
    async def ask( address, path ):
        """
        Send an HTTP GET request to the kernel ASGI application from a client address.

        Requires:
            - address is a valid ASGI client address tuple.
            - path is a URL path string.

        Ensures:
            - returns the httpx.Response from the GET request.

        Raises:
            - nothing
        """
        transport = httpx.ASGITransport( app=create_application( kernel ), client=address )
        async with httpx.AsyncClient( transport=transport, base_url="http://kernel" ) as client: return await client.get( path )
    scope = "0::/user.slice/lupin-persona-a1b2c3d4.scope\n"
    persona, gone = asyncio.run( ask( PeerAddress( "1001", 7, scope ), "/whoami" ) ), asyncio.run( ask( PeerAddress( "1001", 7, None ), "/whoami" ) )
    health = asyncio.run( ask( PeerAddress( "1001", 7, None ), "/health" ) )
    assert persona.json()[ "kind" ] == "persona" and gone.status_code == 403 and gone.json()[ "error" ][ "code" ] == "caller_unidentified" and health.status_code == 200


def test_the_actor_a_record_carries_is_the_callers_kind_name_and_identity():
    """
    Verify build_actor reads exactly kind, name, and identity from the caller.

    Requires:
        - nothing

    Ensures:
        - build_actor returns a dict of those three fields and no other.

    Raises:
        - AssertionError when a field is missing, extra, or changed.
    """
    caller = Caller( "persona", "maria", "a1b2c3d4", 1 )
    assert build_actor( caller ) == { "kind": "persona", "name": "maria", "identity": "a1b2c3d4" }
