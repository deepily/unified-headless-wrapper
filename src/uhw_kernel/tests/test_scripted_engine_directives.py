"""
Tests of the scripted engine's busy-text and error directives and its exit code.

The directives are `busy-text`, `quota-error` and `bare-429`; the settings are `SCRIPT_EXIT_CODE` and `SCRIPT_EXIT_AFTER_ERROR`. The engine is run as a process of its own, as a session runs it.
"""
import json
import os
import signal
import subprocess
import sys
import time

import pytest

from uhw_kernel.engine_account import classify_error
from uhw_kernel.tests.project_paths import get_tests_root

ENGINE = get_tests_root() / "fakes" / "scripted_engine.py"


def start_engine( **environment ):
    """
    Start the engine and read its opening frame.

    Ensures:
        - returns the process, with its pipes open and the `init` frame consumed
    """
    variables = { "PATH": os.environ[ "PATH" ], "SCRIPT_STDERR_LINES": "0", **environment }
    engine    = subprocess.Popen( [ sys.executable, str( ENGINE ) ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=variables )
    assert read_frame( engine )[ "event" ] == "init"
    return engine


def send_message( engine, text ):
    """
    Send one user message.

    Requires:
        - engine's stdin is open
    """
    engine.stdin.write( json.dumps( { "message": { "content": text } } ) + "\n" ); engine.stdin.flush()


def read_frame( engine ):
    """
    Read one frame.

    Raises:
        - json.JSONDecodeError when the engine has closed its output or wrote a broken line
    """
    return json.loads( engine.stdout.readline() )


def test_busy_text_keeps_writing_past_the_counts_end_until_sigint():
    """
    Verify the busy turn: a frame every 0.03 s, no result, ended only from outside.

    Ensures:
        - 60 text frames arrive, over at least 59 gaps of 0.03 s, with no result among them
        - after `SIGINT` the last frame is the `interrupted` error result

    Raises:
        - AssertionError when the turn ends by itself or writes faster
    """
    engine = start_engine()
    try:
        send_message( engine, "please busy-text now" )
        frames = [ read_frame( engine ) ]
        began  = time.monotonic()
        frames.extend( read_frame( engine ) for _ in range( 59 ) )
        assert time.monotonic() - began >= 1.5                      # fake_engine.py's "count" ends after about 1.2 s
        assert all( frame[ "event" ] == "step_update" and frame[ "step_update" ][ "text_delta" ] for frame in frames )
        engine.send_signal( signal.SIGINT )
        rest = [ json.loads( line ) for line in engine.stdout ]
        assert ( rest[ -1 ][ "result" ][ "status" ], rest[ -1 ][ "result" ][ "error" ] ) == ( "ERROR", "interrupted" )
        assert engine.wait( timeout=30 ) == 0
    finally:
        engine.kill()


@pytest.mark.parametrize( "setting, expected", [ ( {}, 0 ), ( { "SCRIPT_EXIT_CODE": "1" }, 1 ) ] )
def test_the_exit_code_after_sigint( setting, expected ):
    """
    Verify `SCRIPT_EXIT_CODE`, unset and set.

    Ensures:
        - the engine exits with 0 when unset and with the given code when set

    Raises:
        - AssertionError when the code differs
    """
    engine = start_engine( **setting )
    try:
        send_message( engine, "busy-text" )
        read_frame( engine )
        engine.send_signal( signal.SIGINT )
        engine.stdout.read()
        assert engine.wait( timeout=30 ) == expected
    finally:
        engine.kill()


@pytest.mark.parametrize( "directive, classified", [ ( "quota-error", ( "quota_exhausted", 535768 ) ), ( "bare-429", ( "refused_429", None ) ) ] )
def test_an_error_directive_writes_a_result_the_classifier_reads_and_stays_open( directive, classified ):
    """
    Verify the two error results.

    Ensures:
        - one result with status `ERROR` whose `error` text the classifier reads as that kind
        - the engine answers the next message

    Raises:
        - AssertionError when the kind differs or the engine has ended
    """
    engine = start_engine()
    try:
        send_message( engine, directive )
        frame = read_frame( engine )
        assert ( frame[ "event" ], frame[ "result" ][ "status" ] ) == ( "result", "ERROR" )
        assert classify_error( frame[ "result" ][ "error" ] ) == classified
        send_message( engine, "hello" )
        assert read_frame( engine )[ "event" ] == "step_update" and read_frame( engine )[ "result" ][ "status" ] == "SUCCESS"
        engine.stdin.close()
        assert engine.wait( timeout=30 ) == 0
    finally:
        engine.kill()


@pytest.mark.parametrize( "directive", [ "quota-error", "bare-429" ] )
def test_an_engine_set_to_exit_after_an_error_leaves_by_itself( directive ):
    """
    Verify `SCRIPT_EXIT_AFTER_ERROR`.

    The error result is the last frame and the process ends inside the kernel's 2-second wait.

    Ensures:
        - with stdin still open, one `ERROR` result is followed by no further frame and exit code 2 within 2 seconds

    Raises:
        - AssertionError when the engine stays, writes more, or exits with another code
    """
    engine = start_engine( SCRIPT_EXIT_AFTER_ERROR="0.28" )
    try:
        send_message( engine, directive )
        assert read_frame( engine )[ "result" ][ "status" ] == "ERROR"
        began = time.monotonic()
        assert engine.wait( timeout=30 ) == 2
        assert time.monotonic() - began < 2
        assert engine.stdout.read() == ""
    finally:
        engine.kill()
