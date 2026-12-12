"""
Unit tests for the shim's retry window and the unreachable policy, on a turned clock.

Covers allow and deny at 0 and at 30 seconds. Covers a kernel that answers inside the window, and a 503 then a 200. Covers each other status, and a 200 that is no verdict.
"""
import json
import os

import pytest

from uhw_kernel.shim import jetski_family_hook as shim

GATE_ALLOW = ( 200, { "allow": True } )
UNREACHABLE_REASON = "kernel_unreachable: no tool may run while the kernel cannot be reached; end your turn and say so in your reply"
ALLOW_TEXT = '{"decision": "allow", "allow_tool": true}'
DENY_TEXT  = ( '{"decision": "deny", "reason": "' + UNREACHABLE_REASON + '", "allow_tool": false, "deny_reason": "' + UNREACHABLE_REASON + '"}' )
EXPECTED   = { shim.ALLOW: ALLOW_TEXT, shim.DENY: DENY_TEXT }


class TurnedClock:
    """
    A clock the test turns, and the attempts made against it.

    Ensures:
        - `attempts` holds one ( clock seconds, seconds given ) pair for each attempt, in order.
        - `sleep` and the time an attempt takes both move the clock; nothing really waits.

    Raises:
        - nothing
    """

    def __init__( self, outcomes, attempt_takes=0.0 ):
        """
        Set the outcomes the attempts will report, in order; the last repeats.

        Requires:
            - outcomes is a non-empty list of ( outcome, answer ) pairs.
            - attempt_takes is the clock time each attempt uses, in seconds.

        Ensures:
            - The clock reads 0.0 and no attempt is recorded.

        Raises:
            - nothing
        """
        self.now           = 0.0
        self.outcomes      = list( outcomes )
        self.attempt_takes = attempt_takes
        self.attempts      = []

    def read_clock( self ):
        """
        Give the turned time.

        Ensures:
            - Returns the clock's seconds, as the last `sleep` or attempt left them.

        Raises:
            - nothing
        """
        return self.now

    def sleep( self, seconds ):
        """
        Turn the clock forward by the seconds asked.

        Requires:
            - seconds is a number.

        Ensures:
            - The clock reads `seconds` later.

        Raises:
            - nothing
        """
        self.now += seconds

    def attempt( self, seconds ):
        """
        Record one attempt, turn the clock by what it takes, and report the next outcome.

        Requires:
            - seconds is the time the attempt may take.

        Ensures:
            - `attempts` gains ( clock seconds, seconds ).
            - Returns the next outcome pair, or the last one again when none is left.

        Raises:
            - nothing
        """
        self.attempts.append( ( self.now, seconds ) )
        self.now += self.attempt_takes
        return self.outcomes.pop( 0 ) if len( self.outcomes ) > 1 else self.outcomes[ 0 ]

    def await_answer( self, retry_seconds, decision ):
        """
        Run `await_answer` against this clock and return its result.

        Requires:
            - retry_seconds is the window in whole seconds; decision is "allow" or "deny".

        Ensures:
            - Returns what `shim.await_answer` returns.

        Raises:
            - nothing
        """
        return shim.await_answer( self.attempt, retry_seconds, decision, self.read_clock, self.sleep )


@pytest.mark.parametrize( "decision", [ shim.ALLOW, shim.DENY ] )
@pytest.mark.parametrize( "outcome", [ shim.REFUSED_CONNECTION, shim.MISSING_SOCKET, 503 ] )
def test_at_zero_seconds_the_policy_decides_after_one_attempt( outcome, decision ):
    """
    Verify a window of 0 seconds decides at once.

    Ensures:
        - One attempt is made and no time passes, whichever retry outcome it reports.
        - The policy's decision comes back with a wait of 0 milliseconds.

    Raises:
        - AssertionError when more than one attempt is made or the decision differs.
    """
    clock = TurnedClock( [ ( outcome, None ) ] )
    assert clock.await_answer( 0, decision ) == ( "policy", decision, 0 )
    assert clock.attempts == [ ( 0.0, shim.REQUEST_SECONDS ) ]


@pytest.mark.parametrize( "decision", [ shim.ALLOW, shim.DENY ] )
@pytest.mark.parametrize( "outcome", [ shim.REFUSED_CONNECTION, shim.MISSING_SOCKET, 503 ] )
def test_at_thirty_seconds_the_window_is_waited_out_and_then_the_policy_decides( outcome, decision ):
    """
    Verify a window of 30 seconds with instant refusals.

    Ensures:
        - Thirty attempts are made, at 0 to 29 seconds, one a second.
        - The policy's decision comes back at 30 seconds, as 30000 milliseconds.
        - No attempt is given longer than what is left of the window, and none starts after it.

    Raises:
        - AssertionError when the attempts, the wait or the decision differ.
    """
    clock = TurnedClock( [ ( outcome, None ) ] )
    assert clock.await_answer( 30, decision ) == ( "policy", decision, 30000 )
    assert [ started for started, _ in clock.attempts ] == [ float( second ) for second in range( 30 ) ]
    assert all( given <= 30 - started for started, given in clock.attempts[ 1: ] )
    assert all( started < 30 for started, _ in clock.attempts )


def test_a_kernel_that_answers_inside_the_window_gives_its_answer():
    """
    Verify an answered attempt ends the wait.

    Ensures:
        - Two refusals then a 200 make three attempts, at 0, 1 and 2 seconds.
        - The result names the gate as its source and carries the answer, with no wait figure.

    Raises:
        - AssertionError when the result or the attempts differ.
    """
    clock = TurnedClock( [ ( shim.REFUSED_CONNECTION, None ), ( shim.MISSING_SOCKET, None ), GATE_ALLOW ] )
    assert clock.await_answer( 30, shim.DENY ) == ( "gate", { "allow": True }, None )
    assert [ started for started, _ in clock.attempts ] == [ 0.0, 1.0, 2.0 ]


def test_a_503_and_then_a_200_is_the_gates_answer():
    """
    Verify a 503 enters the window and a later 200 ends it.

    Ensures:
        - The result is the gate's answer after two attempts.

    Raises:
        - AssertionError when the result differs.
    """
    clock = TurnedClock( [ ( 503, None ), GATE_ALLOW ] )
    assert clock.await_answer( 30, shim.DENY ) == ( "gate", { "allow": True }, None )
    assert len( clock.attempts ) == 2


@pytest.mark.parametrize( "outcome", [ 400, 401, 403, 404, 426, 500, 502, "failed", "not_json", "not_a_verdict" ] )
@pytest.mark.parametrize( "decision", [ shim.ALLOW, shim.DENY ] )
def test_any_other_answer_decides_at_once_without_waiting( outcome, decision ):
    """
    Verify an answer that is no verdict and no retry kind ends the wait on the first attempt.

    Ensures:
        - One attempt is made inside a window of 30 seconds and the clock has not moved.
        - The policy's decision comes back with 0 milliseconds waited.

    Raises:
        - AssertionError when more than one attempt is made or time passes.
    """
    clock = TurnedClock( [ ( outcome, None ) ] )
    assert clock.await_answer( 30, decision ) == ( "policy", decision, 0 )
    assert len( clock.attempts ) == 1 and clock.now == 0.0


def test_the_first_attempt_has_the_full_request_time_and_later_ones_no_more_than_is_left():
    """
    Verify the seconds given to each attempt.

    Ensures:
        - The first attempt gets the request seconds, even inside a window shorter than that.
        - A slow attempt that uses its whole time ends the window, so no attempt starts after it.

    Raises:
        - AssertionError when the seconds or the count differ.
    """
    clock = TurnedClock( [ ( shim.REFUSED_CONNECTION, None ) ], attempt_takes=shim.REQUEST_SECONDS )
    assert clock.await_answer( 3, shim.DENY ) == ( "policy", shim.DENY, 5000 )
    assert clock.attempts == [ ( 0.0, shim.REQUEST_SECONDS ) ]
    clock = TurnedClock( [ ( shim.REFUSED_CONNECTION, None ) ], attempt_takes=1.5 )
    clock.await_answer( 8, shim.DENY )
    assert clock.attempts[ 0 ][ 1 ] == shim.REQUEST_SECONDS
    assert all( given <= 8 - started + 1e-9 for started, given in clock.attempts[ 1: ] ) and all( started < 8 for started, _ in clock.attempts )


@pytest.mark.parametrize( "decision", [ shim.ALLOW, shim.DENY ] )
def test_a_200_that_carries_no_verdict_is_the_kernel_unreachable_with_no_wait( decision, tmp_path ):
    """
    Verify `run` treats a 200 without a boolean `allow` as unreachable.

    Requires:
        - tmp_path is the shim's home folder.

    Ensures:
        - One request is sent for each answer, no time passes, and the printed text is the policy's verdict.
        - The policy's decision is kept as a line for the next answered call, so the answer was not taken as the gate's.

    Raises:
        - AssertionError when more than one request is sent, the text differs or no line is kept.
    """
    sent, environment = [], { shim.PERSONA_VARIABLE: "p1", shim.ENGINE_VARIABLE: "agy", shim.RETRY_SECONDS_VARIABLE: "30", shim.DECISION_VARIABLE: decision }
    os.makedirs( shim.find_state_folder( environment, str( tmp_path ) ) )
    for answer in ( {}, { "allow": "yes" }, [ 1 ], None ):
        sent.append( answer )
        send    = lambda headers, body, seconds: ( 200, answer )
        printed = shim.run( "{}", environment, str( tmp_path ), send, lambda: 0.0, lambda seconds: pytest.fail( "waited" ), lambda: None )
        assert printed == EXPECTED[ decision ]
    kept = shim.read_kept_lines( shim.find_state_folder( environment, str( tmp_path ) ) )
    assert [ line[ "decision" ] for line in kept ] == [ decision ] * 4


@pytest.mark.parametrize( "retry, decision, expected_text", [
    ( "0",  "deny",  DENY_TEXT ),
    ( "30", "deny",  DENY_TEXT ),
    ( "0",  "allow", ALLOW_TEXT ),
    ( "30", "allow", ALLOW_TEXT ) ] )
def test_run_prints_the_policys_verdict_once_the_window_has_closed_on_a_dead_socket( retry, decision, expected_text ):
    """
    Verify `run` end to end on a clock the test turns.

    Ensures:
        - A refused connection for the whole window prints the policy's verdict, allow or deny.
        - The refusal's reason is the shim's own text, not empty.

    Raises:
        - AssertionError when the printed text differs.
    """
    clock       = TurnedClock( [ ( shim.REFUSED_CONNECTION, None ) ] )
    environment = { shim.PERSONA_VARIABLE: "p1", shim.ENGINE_VARIABLE: "agy", shim.RETRY_SECONDS_VARIABLE: retry, shim.DECISION_VARIABLE: decision }
    send        = lambda headers, body, seconds: clock.attempt( seconds )
    printed     = shim.run( "{}", environment, "/nonexistent-home", send, clock.read_clock, clock.sleep, lambda: None )
    assert printed == expected_text
    if decision == shim.DENY: assert json.loads( printed )[ "reason" ] == shim.UNREACHABLE_REASON
    assert len( clock.attempts ) == max( int( retry ), 1 )


@pytest.mark.parametrize( "environment", [ {}, { shim.RETRY_SECONDS_VARIABLE: "30" }, { shim.DECISION_VARIABLE: "allow" },
                                           { shim.RETRY_SECONDS_VARIABLE: "-1", shim.DECISION_VARIABLE: "allow" },
                                           { shim.RETRY_SECONDS_VARIABLE: "x", shim.DECISION_VARIABLE: "allow" },
                                           { shim.RETRY_SECONDS_VARIABLE: "30", shim.DECISION_VARIABLE: "maybe" } ] )
def test_a_missing_or_unreadable_policy_variable_refuses_after_no_wait( environment ):
    """
    Verify read_policy's fail-closed reading.

    Ensures:
        - Either variable missing or unreadable gives ( 0, "deny" ).

    Raises:
        - AssertionError when the reading differs.
    """
    assert shim.read_policy( environment ) == ( 0, shim.DENY )
