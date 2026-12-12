"""
Unit tests for the shim's request to the gate: `POST /gate` over the kernel's Unix socket.

Covers the body, the headers and the kept lines the request carries, each against a stand-in server on a socket in a temporary folder.
"""
import json
import os

from uhw_kernel.shim import jetski_family_hook as shim
from uhw_kernel.tests.shim_support import PERSONA, StandInServer, build_environment, find_kept_file, socket_folder      # noqa: F401 (a fixture)

ALLOW_ANSWER = ( 200, json.dumps( { "allow": True } ) )
PAYLOAD      = { "toolCall": { "id": "c1", "name": "run_command" }, "stepIdx": 4 }


def run_shim( environment, home, standard_input=None ):
    """
    Run the shim's body once against the real socket sender, with no wait and no deadline.

    Requires:
        - environment names a socket in `LUPIN_KERNEL_SOCKET`.

    Ensures:
        - Returns the text the shim would print.

    Raises:
        - nothing; whatever the shim's body raises is caught inside it
    """
    send = lambda headers, body, seconds: shim.send_over_socket( environment[ shim.SOCKET_VARIABLE ], headers, body, seconds )
    return shim.run( json.dumps( PAYLOAD ) if standard_input is None else standard_input, environment, str( home ), send,
                     lambda: 0.0, lambda seconds: None, lambda: "2026-12-11T20:00:00-05:00" )


def test_the_request_is_a_post_to_gate_with_persona_engine_and_payload( socket_folder, tmp_path ):
    """
    Verify the shim sends `POST /gate` with the persona, the engine and the payload.

    Ensures:
        - The stand-in server sees one request, a POST to `/gate`.
        - The body is exactly `persona_id`, `engine` and `payload`, with no `unreachable` key when nothing is kept.

    Raises:
        - AssertionError when the method, the path or the body differs.
    """
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ALLOW_ANSWER ] )
    try: run_shim( build_environment( server.server_address ), tmp_path )
    finally: server.stop()
    assert len( server.requests ) == 1
    request = server.requests[ 0 ]
    assert ( request[ "method" ], request[ "path" ] ) == ( "POST", "/gate" )
    assert request[ "body" ] == { "persona_id": PERSONA, "engine": "agy", "payload": PAYLOAD }


def test_the_body_carries_the_engine_the_launch_named( socket_folder, tmp_path ):
    """
    Verify the body's `engine` is the launch's `LUPIN_ENGINE`, not a fixed word.

    Ensures:
        - With `LUPIN_ENGINE` set to `jetski`, the body's `engine` is `jetski`.

    Raises:
        - AssertionError when the body names another engine.
    """
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ALLOW_ANSWER ] )
    try: run_shim( build_environment( server.server_address, **{ shim.ENGINE_VARIABLE: "jetski" } ), tmp_path )
    finally: server.stop()
    assert server.requests[ 0 ][ "body" ][ "engine" ] == "jetski"


def test_the_request_names_the_client_and_the_persona_in_headers( socket_folder, tmp_path ):
    """
    Verify the headers `Lupin-Client` and `Lupin-Persona-Id`.

    Ensures:
        - `Lupin-Client` is `shim/<build> api=<n>` from the launch's two variables.
        - `Lupin-Persona-Id` is the persona's name, as in the body.

    Raises:
        - AssertionError when either header differs.
    """
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ALLOW_ANSWER ] )
    try: run_shim( build_environment( server.server_address ), tmp_path )
    finally: server.stop()
    headers = server.requests[ 0 ][ "headers" ]
    assert headers[ "Lupin-Client" ] == "shim/0.9.1 api=1"
    assert headers[ "Lupin-Persona-Id" ] == PERSONA


def test_the_client_header_without_a_build_or_a_contract_number():
    """
    Verify the header's fallbacks.

    Ensures:
        - A missing build is `unknown`.
        - A missing or non-numeric contract number leaves the `api=` part out.

    Raises:
        - AssertionError when a fallback differs.
    """
    assert shim.build_client_header( {} ) == "shim/unknown"
    assert shim.build_client_header( { shim.BUILD_VARIABLE: "1.2", shim.CONTRACT_VARIABLE: "x" } ) == "shim/1.2"


def test_the_request_carries_what_the_file_of_kept_lines_holds( socket_folder, tmp_path ):
    """
    Verify that kept lines travel in the body's `unreachable` list.

    Requires:
        - tmp_path is the shim's home folder.

    Ensures:
        - Two lines kept in the persona's file arrive as `unreachable`, in file order.
        - A line that is not JSON is skipped.

    Raises:
        - AssertionError when the list differs.
    """
    first, second = { "at": "t1", "decision": "deny", "waited_ms": 5 }, { "at": "t2", "decision": "allow", "waited_ms": 9 }
    folder = os.path.dirname( find_kept_file( tmp_path ) )
    os.makedirs( folder )
    with open( find_kept_file( tmp_path ), "w", encoding="utf-8" ) as file:
        file.write( json.dumps( first ) + "\nnot json\n" + json.dumps( second ) + "\n" )
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ALLOW_ANSWER ] )
    try: run_shim( build_environment( server.server_address ), tmp_path )
    finally: server.stop()
    assert server.requests[ 0 ][ "body" ][ "unreachable" ] == [ first, second ]


def test_an_answered_call_empties_the_kept_file( socket_folder, tmp_path ):
    """
    Verify a 200 that carries a verdict removes the kept lines it handed over.

    Ensures:
        - The file exists before the call and is gone after it.

    Raises:
        - AssertionError when the file remains.
    """
    os.makedirs( os.path.dirname( find_kept_file( tmp_path ) ) )
    shim.keep_line( os.path.dirname( find_kept_file( tmp_path ) ), { "at": "t1", "decision": "deny", "waited_ms": 1 } )
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ALLOW_ANSWER ] )
    try: run_shim( build_environment( server.server_address ), tmp_path )
    finally: server.stop()
    assert not os.path.exists( find_kept_file( tmp_path ) )


def test_the_socket_sender_reports_a_status_and_the_parsed_answer( socket_folder ):
    """
    Verify `send_over_socket` over a real Unix socket.

    Ensures:
        - A 200 with a JSON body gives ( 200, the parsed body ).
        - A 503 gives ( 503, None ) when its body is not JSON.
        - No socket file gives the missing-socket word.

    Raises:
        - AssertionError when an outcome differs.
    """
    path   = os.path.join( socket_folder, "k.sock" )
    server = StandInServer( path, [ ( 200, '{"allow": false, "reason": "r"}' ), ( 503, "busy" ) ] )
    try:
        assert shim.send_over_socket( path, {}, {}, 5 ) == ( 200, { "allow": False, "reason": "r" } )
        assert shim.send_over_socket( path, {}, {}, 5 ) == ( 503, None )
    finally: server.stop()
    assert shim.send_over_socket( os.path.join( socket_folder, "none.sock" ), {}, {}, 1 ) == ( shim.MISSING_SOCKET, None )
