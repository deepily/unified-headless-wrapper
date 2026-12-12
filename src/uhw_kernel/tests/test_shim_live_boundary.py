"""
Tests of the shim's live boundary: the file run as a subprocess, as the engine runs it.

Each case sends the payload on standard input with the environment set, against a real stand-in server on a Unix socket in a temporary folder. Each asserts the printed bytes and exit code 0.
"""
import json
import os
import socket
import subprocess
import sys
import time

import pytest

from uhw_kernel.shim import jetski_family_hook as shim
from uhw_kernel.tests.shim_support import StandInServer, build_environment, socket_folder      # noqa: F401 (a fixture)

SHIM_FILE   = shim.__file__
ALLOW_BYTES = b'{"decision": "allow", "allow_tool": true}\n'
UNREACHABLE = "kernel_unreachable: no tool may run while the kernel cannot be reached; end your turn and say so in your reply"
PAYLOAD     = json.dumps( { "toolCall": { "id": "c1", "name": "run_command" } } ).encode( "utf-8" )
REASON      = "database: a persona may not run commands against Lupin's database directly; use Lupin's API, or ask your manager"


def run_shim_file( environment, home, standard_input=PAYLOAD, **extra_environment ):
    """
    Run the shim's file as its own process with the given environment.

    Requires:
        - home is an existing folder; it becomes `HOME`, so nothing is kept in the real one.
        - extra_environment adds variables of the process's own, such as `PYTHONIOENCODING`.

    Ensures:
        - Returns the finished process, its output as bytes.

    Raises:
        - subprocess.TimeoutExpired when the shim runs past 60 seconds
    """
    return subprocess.run( [ sys.executable, SHIM_FILE ], input=standard_input, capture_output=True, timeout=60,
                           env={ **environment, **extra_environment, "HOME": str( home ) } )


def build_deny_bytes( reason ):
    """
    Give the bytes of a refusal with a reason.

    Ensures:
        - Returns the line the engine reads: both pairs of keys, a newline at the end.

    Raises:
        - nothing
    """
    return ( '{"decision": "deny", "reason": ' + json.dumps( reason, ensure_ascii=False ) + ', "allow_tool": false, "deny_reason": ' + json.dumps( reason, ensure_ascii=False ) + "}\n" ).encode( "utf-8" )


def test_a_200_allow_prints_the_allow_bytes( socket_folder, tmp_path ):
    """
    Verify a gate's allow, through the whole process.

    Ensures:
        - The server receives the payload, the shim prints the allow bytes and exits 0.

    Raises:
        - AssertionError when the bytes or the exit code differ.
    """
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ( 200, '{"allow": true}' ) ] )
    try: finished = run_shim_file( build_environment( server.server_address, retry_seconds="1" ), tmp_path )
    finally: server.stop()
    assert ( finished.returncode, finished.stdout ) == ( 0, ALLOW_BYTES )
    assert server.requests[ 0 ][ "body" ][ "payload" ] == json.loads( PAYLOAD )


def test_a_200_deny_prints_the_deny_bytes_with_both_pairs( socket_folder, tmp_path ):
    """
    Verify a gate's refusal, through the whole process.

    Ensures:
        - The shim prints the refusal with the gate's reason in both reason keys, and exits 0.

    Raises:
        - AssertionError when the bytes or the exit code differ.
    """
    server = StandInServer( os.path.join( socket_folder, "k.sock" ), [ ( 200, json.dumps( { "allow": False, "reason": REASON } ) ) ] )
    try: finished = run_shim_file( build_environment( server.server_address, retry_seconds="1", decision="allow" ), tmp_path )
    finally: server.stop()
    assert ( finished.returncode, finished.stdout ) == ( 0, build_deny_bytes( REASON ) )


def test_a_socket_file_with_no_listener_allows_after_the_window_under_allow( socket_folder, tmp_path ):
    """
    Verify a refused connection is retried for the window and then decided by `allow`.

    Ensures:
        - A socket file nobody listens on makes the shim wait the one second, print the allow bytes and exit 0.

    Raises:
        - AssertionError when the bytes, the exit code or the wait differ.
    """
    path     = os.path.join( socket_folder, "dead.sock" )
    listener = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
    listener.bind( path )
    listener.close()
    assert os.path.exists( path )
    started  = time.monotonic()
    finished = run_shim_file( build_environment( path, retry_seconds="1", decision="allow" ), tmp_path )
    assert ( finished.returncode, finished.stdout ) == ( 0, ALLOW_BYTES )
    assert time.monotonic() - started >= 1.0


def test_no_socket_file_under_deny_prints_the_shims_own_refusal( socket_folder, tmp_path ):
    """
    Verify a missing socket is decided by `deny`.

    Ensures:
        - The shim waits the one second, prints the refusal with the shim's own reason in both keys, and exits 0.

    Raises:
        - AssertionError when the bytes or the exit code differ.
    """
    started  = time.monotonic()
    finished = run_shim_file( build_environment( os.path.join( socket_folder, "none.sock" ), retry_seconds="1", decision="deny" ), tmp_path )
    assert ( finished.returncode, finished.stdout ) == ( 0, build_deny_bytes( UNREACHABLE ) )
    assert time.monotonic() - started >= 1.0


@pytest.mark.parametrize( "decision", [ "allow", "deny" ] )
def test_a_body_that_breaks_main_outside_the_handler_prints_the_outer_fallbacks_deny( socket_folder, tmp_path, decision ):
    """
    Verify the outer fallback.

    Requires:
        - Standard input holds bytes that are not UTF-8, and the interpreter reads it strictly, as a UTF-8 locale does. In the C locale it would read them with `surrogateescape`, and the handler, not `main`, would reject the payload.

    Ensures:
        - The shim prints its own refusal whatever the policy says, even under `allow`, and exits 0.

    Raises:
        - AssertionError when the bytes or the exit code differ.
    """
    finished = run_shim_file( build_environment( os.path.join( socket_folder, "none.sock" ), retry_seconds="1", decision=decision ), tmp_path, b"\xff\xfe\x80 not utf-8", PYTHONIOENCODING="utf-8:strict" )
    assert ( finished.returncode, finished.stdout ) == ( 0, build_deny_bytes( UNREACHABLE ) )


@pytest.mark.xfail( strict=True, reason="L2's outer fallback: in the C locale a body that is not UTF-8 is read with surrogateescape, so the handler and not `main` rejects it and `allow` allows; what the shim should print here is planning's open question" )
def test_a_body_that_is_not_utf8_in_the_c_locale_prints_the_outer_fallbacks_deny( socket_folder, tmp_path ):
    """
    Pin the open question: a non-UTF-8 body under `allow` in the C locale.

    Requires:
        - The process runs in the C locale, as an engine started with no locale variables does.

    Ensures:
        - The test states what the plan's wording reads as, a refusal; it fails today because the shim allows.

    Raises:
        - AssertionError when the shim prints anything but the outer fallback's refusal.
    """
    finished = run_shim_file( build_environment( os.path.join( socket_folder, "none.sock" ), retry_seconds="1", decision="allow" ), tmp_path, b"\xff\xfe\x80 not utf-8", LC_ALL="C" )
    assert ( finished.returncode, finished.stdout ) == ( 0, build_deny_bytes( UNREACHABLE ) )
