"""
Acceptance tests for Kernel-6: what the shim sends, what it prints, and how it retries.

Written from the plan's acceptance cells alone, apart from the code they test. The request and the printed bytes are read from a subprocess of the shim file against a stand-in kernel on a Unix socket. The retry window is read from the shim's `run` with a clock the test turns, as the plan's cell for the retry says. The unreachable decision is the shim's own, from its two launch variables.
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uhw_kernel.tests.test_shim_launch import ENGINE_PAYLOADS, StandInGate
from uhw_kernel.tests.project_paths import get_package_root

SHIM_FILE          = get_package_root() / "shim" / "jetski_family_hook.py"
UNREACHABLE_REASON = "kernel_unreachable: no tool may run while the kernel cannot be reached; end your turn and say so in your reply"
NO_REASON_GIVEN    = "refused by the kernel's tool gate, which gave no reason; ask your manager"
ALLOW_TEXT         = '{"decision": "allow", "allow_tool": true}'
REFUSED, MISSING   = "refused_connection", "missing_socket"
PAYLOAD            = ENGINE_PAYLOADS[ "agy" ]


def load_shim():
    """
    Load the shim file as a module, by its path.

    Ensures:
        - returns the module the file defines, with nothing of the kernel imported by it

    Raises:
        - FileNotFoundError when the shim file does not exist
    """
    spec   = importlib.util.spec_from_file_location( "shim_under_test", SHIM_FILE )
    module = importlib.util.module_from_spec( spec )
    spec.loader.exec_module( module )
    return module


def build_deny_text( reason ):
    """
    Return the refusal as the plan prints it, both pairs of keys in one object.

    Ensures:
        - returns `{ "decision": "deny", "reason": R, "allow_tool": false, "deny_reason": R }` as one line of JSON text
    """
    return json.dumps( { "decision": "deny", "reason": reason, "allow_tool": False, "deny_reason": reason } )


def run_shim( tmp_path, socket_path, retry="0", decision="deny", payload=None, extra=None ):
    """
    Run the shim file as the engine does: a subprocess, with the launch's variables.

    Requires:
        - tmp_path is a writable Path, used as the shim's home folder

    Ensures:
        - returns the finished process, its output as bytes
    """
    environment = { "PATH": os.environ[ "PATH" ], "HOME": str( tmp_path ), "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": "agy",
                    "LUPIN_KERNEL_SOCKET": socket_path, "LUPIN_GATE_RETRY_SECONDS": retry, "LUPIN_GATE_UNREACHABLE": decision,
                    "LUPIN_CLIENT_BUILD": "0.0.1-test", "LUPIN_CLIENT_API": "1", **( extra or {} ) }
    return subprocess.run( [ sys.executable, str( SHIM_FILE ) ], input=json.dumps( PAYLOAD if payload is None else payload ).encode(),
                           capture_output=True, env=environment, timeout=60 )


# ---- the request

def test_the_request_is_post_gate_with_the_persona_the_engine_and_the_payload_and_both_headers( tmp_path ):
    """
    Verify the shim sends `POST /gate` over the socket with the body and the two headers.

    Ensures:
        - the body is `{ persona_id, engine, payload }` and carries no `unreachable` key when nothing was kept
        - `Lupin-Client` is `shim/<build> api=<n>` from the two launch variables and `Lupin-Persona-Id` names the persona

    Raises:
        - AssertionError when a part of the request differs
    """
    gate = StandInGate( { "allow": True } )
    try:
        done = run_shim( tmp_path, gate.path )
        assert done.returncode == 0, done.stderr
        line, headers, body = gate.requests[ 0 ]
        assert line.startswith( "POST /gate " ), line
        assert set( body ) == { "persona_id", "engine", "payload" }
        assert body == { "persona_id": "ab12cd34", "engine": "agy", "payload": PAYLOAD }
        assert headers[ "lupin-client" ] == "shim/0.0.1-test api=1"
        assert headers[ "lupin-persona-id" ] == "ab12cd34"
    finally:
        gate.close()


def test_a_kept_unreachable_line_travels_with_the_next_answered_call( tmp_path ):
    """
    Verify the kept unreachable lines are sent with the next call the gate answers.

    Ensures:
        - a run against a socket that does not exist keeps one line and prints the policy's refusal
        - the next run, against a stand-in that answers, sends a body whose `unreachable` holds that one line with its decision

    Raises:
        - AssertionError when the line is not kept or not sent
    """
    ( tmp_path / ".lupin" / "kernel" / "personas" / "ab12cd34" ).mkdir( parents=True )       # the persona's state folder exists: the kernel made it at the spawn
    first = run_shim( tmp_path, str( tmp_path / "no-such.sock" ) )
    assert first.returncode == 0 and json.loads( first.stdout )[ "decision" ] == "deny"
    gate = StandInGate( { "allow": True } )
    try:
        second = run_shim( tmp_path, gate.path )
        assert second.returncode == 0 and json.loads( second.stdout )[ "decision" ] == "allow"
        sent = gate.requests[ 0 ][ 2 ].get( "unreachable" )
        assert isinstance( sent, list ) and len( sent ) == 1, sent
        assert sent[ 0 ][ "decision" ] == "deny" and "waited_ms" in sent[ 0 ]
    finally:
        gate.close()


# ---- what is printed

def test_an_allow_is_printed_with_both_pairs_of_keys_byte_for_byte( tmp_path ):
    """
    Verify an allow from the gate prints the one object with `decision` and `allow_tool`.

    Ensures:
        - the output is exactly `{"decision": "allow", "allow_tool": true}` and a newline, and the exit code is 0

    Raises:
        - AssertionError when a byte differs
    """
    gate = StandInGate( { "allow": True } )
    try:
        done = run_shim( tmp_path, gate.path )
        assert ( done.returncode, done.stdout ) == ( 0, ( ALLOW_TEXT + "\n" ).encode() )
    finally:
        gate.close()


def test_a_refusal_is_printed_with_both_pairs_of_keys_at_the_top_level_byte_for_byte( tmp_path ):
    """
    Verify a refusal from the gate prints the reason under `reason` and under `deny_reason`.

    Ensures:
        - the output is the object `decision`, `reason`, `allow_tool`, `deny_reason`, in that order, and a newline

    Raises:
        - AssertionError when a byte differs
    """
    gate = StandInGate( { "allow": False, "reason": "no_subagents: this role may not start in-process subagents; ask your manager for another persona" } )
    try:
        done = run_shim( tmp_path, gate.path )
        expected = build_deny_text( "no_subagents: this role may not start in-process subagents; ask your manager for another persona" ) + "\n"
        assert ( done.returncode, done.stdout ) == ( 0, expected.encode() )
    finally:
        gate.close()


@pytest.mark.parametrize( "answer", [ { "allow": False }, { "allow": False, "reason": "" }, { "allow": False, "reason": "   " } ] )
def test_a_refusal_that_gives_no_reason_is_printed_with_the_shims_own_reason_never_empty( tmp_path, answer ):
    """
    Verify a refusal without a reason prints the shim's own sentence under both keys.

    Ensures:
        - the printed `reason` and `deny_reason` are the plan's sentence for a gate that gave none

    Raises:
        - AssertionError when either is empty or differs
    """
    gate = StandInGate( answer )
    try:
        done = run_shim( tmp_path, gate.path )
        assert done.stdout == ( build_deny_text( NO_REASON_GIVEN ) + "\n" ).encode()
    finally:
        gate.close()


@pytest.mark.parametrize( "decision,expected", [ ( "allow", ALLOW_TEXT ), ( "deny", build_deny_text( UNREACHABLE_REASON ) ) ] )
def test_a_kernel_that_cannot_be_reached_prints_the_decision_in_the_same_form( tmp_path, decision, expected ):
    """
    Verify the unreachable policy's verdict is printed in the two-pair form.

    Ensures:
        - with no socket file and no wait, `allow` prints the allow object and `deny` prints the refusal naming `kernel_unreachable`

    Raises:
        - AssertionError when a byte differs
    """
    done = run_shim( tmp_path, str( tmp_path / "no-such.sock" ), decision=decision )
    assert ( done.returncode, done.stdout ) == ( 0, ( expected + "\n" ).encode() )


# ---- the retry window and the policy, with a clock the test turns

class Rig:
    """The shim's `run` with a stand-in send, a clock the test turns and a sleep that turns it."""

    def __init__( self, tmp_path, retry, decision, script, cost=0.0 ):
        """
        Set the rig up.

        Requires:
            - script is the list of ( outcome, answer ) that successive attempts return; the last repeats
            - cost is the seconds each attempt takes on the clock

        Ensures:
            - `self.attempts` fills with ( started, seconds given ) for each attempt and `self.sleeps` with each wait
        """
        self.shim, self.now, self.attempts, self.sleeps = load_shim(), 0.0, [], []
        self.script, self.cost, self.retry = list( script ), cost, retry
        self.environment = { "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": "agy", "LUPIN_KERNEL_SOCKET": "/x.sock",
                             "LUPIN_GATE_RETRY_SECONDS": str( retry ), "LUPIN_GATE_UNREACHABLE": decision }
        self.home = str( tmp_path )

    def send( self, headers, body, seconds ):
        """Answer one attempt from the script and let the cost pass."""
        self.attempts.append( ( self.now, seconds ) )
        self.now += self.cost
        return self.script.pop( 0 ) if len( self.script ) > 1 else self.script[ 0 ]

    def sleep( self, seconds ):
        """Record a wait and let it pass."""
        self.sleeps.append( seconds )
        self.now += seconds

    def go( self ):
        """Run the shim's body once and return the text it would print."""
        return self.shim.run( json.dumps( PAYLOAD ), self.environment, self.home, self.send, lambda: self.now, self.sleep, lambda: None )


@pytest.mark.parametrize( "retry", [ 0, 30 ] )
@pytest.mark.parametrize( "decision,expected", [ ( "allow", ALLOW_TEXT ), ( "deny", build_deny_text( UNREACHABLE_REASON ) ) ] )
def test_a_dead_kernel_is_tried_each_second_for_the_window_and_then_the_decision_is_printed( tmp_path, retry, decision, expected ):
    """
    Verify the window and the decision for `allow` and `deny`, at 0 and at 30 seconds.

    Ensures:
        - at 0 seconds one attempt is made and the decision is printed at once, with no wait
        - at 30 seconds with instant refusals there are 30 attempts, one a second, and the decision comes at second 30

    Raises:
        - AssertionError when the attempts, the waits or the text differ
    """
    rig  = Rig( tmp_path, retry, decision, [ ( REFUSED, None ) ] )
    text = rig.go()
    assert text == expected
    if retry == 0: assert len( rig.attempts ) == 1 and rig.sleeps == []
    else:
        assert [ started for started, _ in rig.attempts ] == [ float( second ) for second in range( 30 ) ]
        assert sum( rig.sleeps ) == 30


@pytest.mark.parametrize( "outcomes", [ [ ( REFUSED, None ), ( MISSING, None ), ( 200, { "allow": True } ) ],
                                        [ ( 503, None ), ( 503, None ), ( 200, { "allow": True } ) ] ] )
def test_a_kernel_that_comes_back_inside_the_window_is_asked_again_and_its_answer_is_printed( tmp_path, outcomes ):
    """
    Verify a refused connection, a missing socket and a 503 are tried again.

    Ensures:
        - the third attempt's 200 allow is printed, though the unreachable decision is `deny`, after two one-second waits

    Raises:
        - AssertionError when the shim stops early or prints the policy's refusal
    """
    rig = Rig( tmp_path, 30, "deny", outcomes )
    assert rig.go() == ALLOW_TEXT
    assert len( rig.attempts ) == 3 and rig.sleeps == [ 1, 1 ]


@pytest.mark.parametrize( "outcome", [ 400, 401, 403, 404, 422, 426, 500, 502, "failed", "not_json" ] )
def test_any_other_answer_decides_at_once_with_no_retry( tmp_path, outcome ):
    """
    Verify any other answer is the policy's, with no wait.

    Ensures:
        - one attempt, no wait, and the decision's text, at a 30 second window

    Raises:
        - AssertionError when the shim retries or prints another text
    """
    rig = Rig( tmp_path, 30, "deny", [ ( outcome, None ) ] )
    assert rig.go() == build_deny_text( UNREACHABLE_REASON )
    assert len( rig.attempts ) == 1 and rig.sleeps == []


@pytest.mark.parametrize( "answer", [ {}, { "allow": "yes" }, { "reason": "x" }, [], "text" ] )
def test_a_200_that_is_no_verdict_decides_at_once_with_no_retry( tmp_path, answer ):
    """
    Verify a 200 with no boolean `allow` is the kernel unreachable, with no wait.

    Ensures:
        - one attempt, no wait, and the decision under `allow` is printed

    Raises:
        - AssertionError when the shim retries or prints a refusal
    """
    rig = Rig( tmp_path, 30, "allow", [ ( 200, answer ) ] )
    assert rig.go() == ALLOW_TEXT
    assert len( rig.attempts ) == 1 and rig.sleeps == []


def test_no_attempt_starts_after_the_window_and_none_is_given_longer_than_what_is_left( tmp_path ):
    """
    Verify the window's end with attempts that each take 2.5 seconds.

    Requires:
        - a 10 second window, every attempt refused

    Ensures:
        - every attempt starts before the window closes
        - each attempt after the first is given no more seconds than the window has left
        - the whole run takes no longer than the window

    Raises:
        - AssertionError when an attempt starts late or is given too long
    """
    rig = Rig( tmp_path, 10, "deny", [ ( REFUSED, None ) ], cost=2.5 )
    assert rig.go() == build_deny_text( UNREACHABLE_REASON )
    assert all( started < 10 for started, _ in rig.attempts ), rig.attempts
    assert all( seconds <= 10 - started + 1e-9 for started, seconds in rig.attempts[ 1: ] ), rig.attempts
    assert rig.now <= 10 + 1e-9
