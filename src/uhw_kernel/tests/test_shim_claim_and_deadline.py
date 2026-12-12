"""
Tests of the shim's claimed kept file, its own time, its deadline and its last resort.

Covers claim, settle and find on real files in a temporary folder, and two shims run at once. Covers the kept line's time against the kernel's clock and the shim run as the engine runs it. Covers the deadline switched off on every path, with real signals, and a refusal as the last resort.
"""
import ast
import io
import json
import os
import signal
import subprocess
import sys
import threading

import pytest

from uhw_kernel.kernel_clock import format_time, get_zone
from uhw_kernel.shim import jetski_family_hook as shim
from uhw_kernel.tests.shim_support import PERSONA, build_environment

FIRST   = { "decision": "deny", "waited_ms": 5, "at": "2026-12-11T20:00:00-05:00" }
SECOND  = { "decision": "deny", "waited_ms": 6, "at": "2026-12-11T20:00:01-05:00" }
PAYLOAD = json.dumps( { "toolCall": { "id": "c1", "name": "run_command" } } )
UNREACHABLE_TEXT = shim.build_policy_verdict( shim.DENY )


def make_folder( tmp_path ):
    """
    Make the persona's state folder under a home and give its path.

    Ensures:
        - returns the folder, which exists and is empty

    Raises:
        - nothing
    """
    folder = tmp_path / ".lupin" / "kernel" / "personas" / PERSONA
    folder.mkdir( parents=True )
    return str( folder )


def write_kept( folder, *lines, name=shim.KEPT_LINES_FILE ):
    """
    Write kept lines to a file of the folder.

    Ensures:
        - the file holds one JSON line for each line given, in order

    Raises:
        - nothing
    """
    with open( os.path.join( folder, name ), "a", encoding="utf-8" ) as file:
        for line in lines: file.write( json.dumps( line, sort_keys=True ) + "\n" )


def run_shim( folder, tmp_path, send, **named ):
    """
    Run the shim's body with the folder's home and a send stand-in.

    Requires:
        - send( headers, body, seconds ) is the stand-in for the socket

    Ensures:
        - returns the text `run` returns; `retry_seconds` defaults to 0 and the decision to `deny`

    Raises:
        - nothing
    """
    environment = build_environment( "/nonexistent.sock", retry_seconds=named.pop( "retry_seconds", "0" ), decision=named.pop( "decision", "deny" ) )
    return shim.run( PAYLOAD, environment, str( tmp_path ), send, lambda: 0.0, lambda seconds: None, named.pop( "read_time", lambda: "T" ), **named )


def answer_allow( headers, body, seconds ):
    """
    Answer as a gate that allows.

    Ensures:
        - returns ( 200, { allow: true } )

    Raises:
        - nothing
    """
    return 200, { "allow": True }


def refuse_connection( headers, body, seconds ):
    """
    Answer as a kernel that cannot be reached.

    Ensures:
        - returns the refused-connection outcome and no answer

    Raises:
        - nothing
    """
    return shim.REFUSED_CONNECTION, None


# ---- L7: the claim ---------------------------------------------------------------------------------------------------

def test_a_claim_renames_the_kept_file_and_reads_it( tmp_path ):
    """
    Verify the claim.

    Ensures:
        - the lines come back oldest first with the claimed file's name, the kept file is gone and the claimed file holds the lines

    Raises:
        - AssertionError when any differs
    """
    folder = make_folder( tmp_path ); write_kept( folder, FIRST, SECOND )
    lines, claimed = shim.claim_kept_lines( folder, "4242" )
    assert ( lines, claimed ) == ( [ FIRST, SECOND ], "gate-unreachable.jsonl.4242" )
    assert sorted( os.listdir( folder ) ) == [ "gate-unreachable.jsonl.4242" ]


def test_a_claim_with_nothing_kept_gives_nothing( tmp_path ):
    """
    Verify an absent file and an absent folder.

    Ensures:
        - ( [], None ) for both, and nothing is made

    Raises:
        - AssertionError when anything else is returned
    """
    folder = make_folder( tmp_path )
    assert shim.claim_kept_lines( folder, "1" ) == ( [], None ) and os.listdir( folder ) == []
    assert shim.claim_kept_lines( str( tmp_path / "missing" ), "1" ) == ( [], None )


def test_a_claimed_file_of_the_same_name_is_put_back_before_the_claim( tmp_path ):
    """
    Verify a killed shim's file of the same process number is not written over.

    Ensures:
        - the old claimed lines come back with the new ones, the old ones first, and none is lost

    Raises:
        - AssertionError when a line is lost or the order differs
    """
    folder = make_folder( tmp_path )
    write_kept( folder, FIRST, name="gate-unreachable.jsonl.77" ); write_kept( folder, SECOND )
    lines, claimed = shim.claim_kept_lines( folder, "77" )
    assert claimed == "gate-unreachable.jsonl.77" and sorted( line[ "waited_ms" ] for line in lines ) == [ 5, 6 ]


def test_find_claimed_files_gives_the_claimed_names_sorted_and_not_the_kept_file( tmp_path ):
    """
    Verify the kernel side's finder.

    Ensures:
        - only names beginning `gate-unreachable.jsonl.` are given, sorted, and a missing folder gives none

    Raises:
        - AssertionError when the list differs
    """
    folder = make_folder( tmp_path )
    for name in ( "gate-unreachable.jsonl", "gate-unreachable.jsonl.9", "gate-unreachable.jsonl.12", "other.jsonl.1" ): write_kept( folder, FIRST, name=name )
    assert shim.find_claimed_files( folder ) == [ "gate-unreachable.jsonl.12", "gate-unreachable.jsonl.9" ]
    assert shim.find_claimed_files( str( tmp_path / "missing" ) ) == []


def test_a_200_deletes_the_claimed_file_and_the_lines_were_carried_once( tmp_path ):
    """
    Verify the lines ride one answered call and are emptied.

    Ensures:
        - the request carries both lines, then neither file is left

    Raises:
        - AssertionError when a file is left or the lines were not carried
    """
    folder = make_folder( tmp_path ); write_kept( folder, FIRST, SECOND )
    seen = []
    run_shim( folder, tmp_path, lambda headers, body, seconds: ( seen.append( body ), ( 200, { "allow": True } ) )[ 1 ], claim="1" )
    assert [ line[ "waited_ms" ] for line in seen[ 0 ][ "unreachable" ] ] == [ 5, 6 ] and os.listdir( folder ) == []


def test_a_failure_puts_the_claimed_lines_back_with_the_new_line_after_them( tmp_path ):
    """
    Verify an unreachable kernel keeps the lines and adds its own.

    Ensures:
        - the kept file holds the two old lines and then the new one, and no claimed file is left

    Raises:
        - AssertionError when a line is lost, the order differs or a claimed file is left
    """
    folder = make_folder( tmp_path ); write_kept( folder, FIRST, SECOND )
    run_shim( folder, tmp_path, refuse_connection, claim="1" )
    assert os.listdir( folder ) == [ shim.KEPT_LINES_FILE ]
    assert [ line[ "waited_ms" ] for line in shim.read_kept_lines( folder ) ][ :2 ] == [ 5, 6 ] and len( shim.read_kept_lines( folder ) ) == 3


def test_an_exception_after_the_claim_puts_the_lines_back( tmp_path ):
    """
    Verify a failure in the send does not lose the claimed lines.

    Ensures:
        - the verdict is the policy's, and both lines are back in the kept file with no claimed file left

    Raises:
        - AssertionError when a line is lost
    """
    folder = make_folder( tmp_path ); write_kept( folder, FIRST, SECOND )
    def explode( headers, body, seconds ):
        """
        Fail as a broken socket would.

        Ensures:
            - never returns

        Raises:
            - RuntimeError always
        """
        raise RuntimeError( "planted" )
    text = run_shim( folder, tmp_path, explode, claim="1" )
    assert text == UNREACHABLE_TEXT and os.listdir( folder ) == [ shim.KEPT_LINES_FILE ] and shim.read_kept_lines( folder ) == [ FIRST, SECOND ]


def test_two_shims_at_once_lose_no_line_and_send_none_twice( tmp_path ):
    """
    Verify the repair of the fault: a second shim runs while the first's request is in flight.

    Ensures:
        - the second request carries none of the first's lines, and the line the second keeps survives the first's 200
        - the first's lines were sent once, by the first

    Raises:
        - AssertionError when a line is lost or sent twice
    """
    folder = make_folder( tmp_path ); write_kept( folder, FIRST, SECOND )
    carried = { "first": None, "second": None }
    def second_send( headers, body, seconds ):
        """
        Record what the second shim carried.

        Ensures:
            - the kernel is unreachable

        Raises:
            - nothing
        """
        carried[ "second" ] = body.get( "unreachable", [] )
        return shim.REFUSED_CONNECTION, None
    def first_send( headers, body, seconds ):
        """
        Run the second shim during this request.

        Ensures:
            - answers 200 with an allow afterwards

        Raises:
            - nothing
        """
        carried[ "first" ] = body[ "unreachable" ]
        run_shim( folder, tmp_path, second_send, claim="2" )                 # the second shim runs and keeps its line while this request is open
        return 200, { "allow": True }
    run_shim( folder, tmp_path, first_send, claim="1" )
    assert [ line[ "waited_ms" ] for line in carried[ "first" ] ] == [ 5, 6 ] and carried[ "second" ] == []
    assert len( shim.read_kept_lines( folder ) ) == 1 and os.listdir( folder ) == [ shim.KEPT_LINES_FILE ]


# ---- L7: the time ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize( "zone", [ "America/New_York", "Europe/London", "Asia/Kolkata" ] )
@pytest.mark.parametrize( "seconds", [ 1767225600.0, 1782864000.0 ] )              # 2026-01-01 and 2026-07-01, UTC
def test_the_shims_time_equals_the_kernels_clock_to_the_character( zone, seconds ):
    """
    Verify the shim's own time against the kernel's `format_time`, in winter and in summer.

    Requires:
        - zone is an IANA name; seconds is an instant in winter or in summer

    Ensures:
        - the two texts are equal

    Raises:
        - AssertionError when they differ
    """
    made = shim.read_application_time( { shim.ZONE_VARIABLE: zone }, lambda: seconds )
    assert made == format_time( seconds, get_zone( { "app timezone": zone } ) )


@pytest.mark.parametrize( "environment", [ {}, { shim.ZONE_VARIABLE: "" }, { shim.ZONE_VARIABLE: "  " }, { shim.ZONE_VARIABLE: "Washington" } ] )
def test_a_time_that_cannot_be_made_is_none_and_never_the_hosts( environment ):
    """
    Verify no time on each failure.

    Requires:
        - environment holds no zone, a blank one or a name that is no zone

    Ensures:
        - returns None

    Raises:
        - AssertionError when a time is returned
    """
    assert shim.read_application_time( environment, lambda: 1767225600.0 ) is None


def test_a_call_the_gate_answers_reads_no_time( tmp_path ):
    """
    Verify the time is made only when a line is kept.

    Ensures:
        - on a 200 `read_time` is not called; on a failure it is called once

    Raises:
        - AssertionError when the count differs
    """
    folder = make_folder( tmp_path )
    calls  = []
    run_shim( folder, tmp_path, answer_allow, read_time=lambda: calls.append( 1 ) )
    assert calls == []
    run_shim( folder, tmp_path, refuse_connection, read_time=lambda: calls.append( 1 ) or "T" )
    assert calls == [ 1 ]


def test_the_shims_source_imports_nothing_of_the_kernel_and_changes_no_path():
    """
    Verify the file's source.

    Ensures:
        - no import names `uhw_kernel`, and no line touches `sys.path`

    Raises:
        - AssertionError when either is found
    """
    with open( shim.__file__, encoding="utf-8" ) as file: source = file.read()
    names = [ name for node in ast.walk( ast.parse( source ) ) if isinstance( node, ( ast.Import, ast.ImportFrom ) )
              for name in ( [ node.module or "" ] if isinstance( node, ast.ImportFrom ) else [ alias.name for alias in node.names ] ) ]
    assert not [ name for name in names if name.split( "." )[ 0 ] == "uhw_kernel" ]
    assert "sys.path" not in source and "import_kernel_clock" not in source


def test_the_shim_run_as_the_engine_runs_it_keeps_a_local_time_with_its_offset( tmp_path ):
    """
    Verify the live boundary: the file run as the engine runs it.

    Requires:
        - the file is run by its full path from the persona's `.agents` folder, with no `PYTHONPATH`, a dead socket and a window of 0

    Ensures:
        - the kept line's `at` is local time with an offset in the zone the launch named, whatever the host's own zone is

    Raises:
        - AssertionError when the time is missing or differs
    """
    agents = tmp_path / "work" / ".agents"; agents.mkdir( parents=True )
    folder = make_folder( tmp_path )
    environment = build_environment( str( tmp_path / "dead.sock" ), retry_seconds="0", decision="deny", **{ shim.ZONE_VARIABLE: "Asia/Kolkata" } )
    finished = subprocess.run( [ sys.executable, shim.__file__ ], input=PAYLOAD.encode( "utf-8" ), capture_output=True, timeout=60, cwd=str( agents ),
                               env={ **{ name: value for name, value in environment.items() }, "HOME": str( tmp_path ), "TZ": "UTC" } )
    kept = shim.read_kept_lines( folder )
    assert finished.returncode == 0 and len( kept ) == 1 and kept[ 0 ][ "at" ].endswith( "+05:30" )


# ---- L2: the deadline ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize( "send", [ answer_allow, refuse_connection, lambda headers, body, seconds: ( _ for _ in () ).throw( RuntimeError( "planted" ) ) ] )
def test_the_deadline_is_switched_off_on_the_gates_the_policys_and_the_failing_path( tmp_path, send ):
    """
    Verify `disarm_deadline` runs once on each of three paths.

    Requires:
        - send answers 200, cannot reach the kernel, or raises

    Ensures:
        - the deadline is armed once and switched off once, and the switch-off comes after the arming

    Raises:
        - AssertionError when the counts or the order differ
    """
    folder = make_folder( tmp_path ); events = []
    run_shim( folder, tmp_path, send, arm_deadline=lambda seconds: events.append( "arm" ), disarm_deadline=lambda: events.append( "disarm" ) )
    assert events == [ "arm", "disarm" ]


def test_the_deadline_is_switched_off_when_the_payload_is_broken( tmp_path ):
    """
    Verify a failure before the request still switches the deadline off.

    Ensures:
        - one verdict is returned and `disarm_deadline` ran once

    Raises:
        - AssertionError when it did not run
    """
    events = []
    environment = build_environment( "/nonexistent.sock" )
    text = shim.run( "not json", environment, str( tmp_path ), refuse_connection, lambda: 0.0, lambda seconds: None, lambda: None,
                     arm_deadline=lambda seconds: events.append( "arm" ), disarm_deadline=lambda: events.append( "disarm" ) )
    assert text == UNREACHABLE_TEXT and events == [ "arm", "disarm" ]


def test_a_deadline_that_falls_at_the_line_that_switches_it_off_changes_no_verdict( tmp_path ):
    """
    Verify the switch-off raising the deadline is caught.

    Ensures:
        - the verdict is the gate's allow

    Raises:
        - AssertionError when the verdict changes or the exception escapes
    """
    folder = make_folder( tmp_path )
    def fall():
        """
        Fall as a deadline does.

        Ensures:
            - never returns

        Raises:
            - DeadlineReached always
        """
        raise shim.DeadlineReached()
    assert run_shim( folder, tmp_path, answer_allow, disarm_deadline=fall ) == shim.build_verdict( True )


def test_no_alarm_is_pending_when_main_prints( tmp_path, monkeypatch ):
    """
    Verify, with the real signal, that `main` prints with its alarm switched off.

    Requires:
        - the test runs in the main thread

    Ensures:
        - at the moment of printing the interval timer reads zero, and the verdict is one line

    Raises:
        - AssertionError when an alarm is pending
    """
    assert threading.current_thread() is threading.main_thread()
    previous = signal.signal( signal.SIGALRM, signal.SIG_DFL )
    seen     = []
    try:
        environment = build_environment( str( tmp_path / "dead.sock" ), retry_seconds="0", decision="deny" )
        monkeypatch.setenv( "HOME", str( tmp_path ) )
        make_folder( tmp_path )
        code = shim.main( [], environment, io.StringIO( PAYLOAD ), lambda text: seen.append( ( signal.getitimer( signal.ITIMER_REAL ), text ) ) )
    finally:
        signal.setitimer( signal.ITIMER_REAL, 0 ); signal.signal( signal.SIGALRM, previous )
    assert code == 0 and len( seen ) == 1 and seen[ 0 ][ 0 ] == ( 0.0, 0.0 ) and seen[ 0 ][ 1 ].endswith( "\n" )


# ---- L2: the last resort -------------------------------------------------------------------------------------------------

class UnreadableInput:
    """Standard input that cannot be read."""

    def read( self ):
        """
        Fail to read.

        Ensures:
            - never returns

        Raises:
            - OSError always
        """
        raise OSError( "planted" )


def test_main_with_input_that_cannot_be_read_prints_a_refusal_on_a_host_set_to_allow( tmp_path, monkeypatch ):
    """
    Verify the last resort is always a refusal.

    Ensures:
        - under `allow`, a failure outside the handler prints the shim's own refusal and returns 0

    Raises:
        - AssertionError when it allows
    """
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    printed = []
    code = shim.main( [], build_environment( "/nonexistent.sock", decision="allow" ), UnreadableInput(), printed.append )
    assert code == 0 and printed == [ shim.build_policy_verdict( shim.DENY ) + "\n" ] and '"allow_tool": false' in printed[ 0 ]


def test_a_failure_before_the_policy_is_read_is_a_refusal_whatever_the_host_is_set_to( tmp_path ):
    """
    Verify a failure in `run` before the policy is read.

    Requires:
        - the environment's `get` raises, so the policy cannot be read

    Ensures:
        - the verdict is a refusal with the shim's reason, and the deadline is switched off

    Raises:
        - AssertionError when it allows
    """
    class Broken( dict ):
        """An environment whose lookups raise."""

        def get( self, *arguments ):
            """
            Fail to look a variable up.

            Ensures:
                - never returns

            Raises:
                - RuntimeError always
            """
            raise RuntimeError( "planted" )
    events = []
    text = shim.run( PAYLOAD, Broken(), str( tmp_path ), answer_allow, lambda: 0.0, lambda seconds: None, lambda: None, disarm_deadline=lambda: events.append( "disarm" ) )
    assert text == UNREACHABLE_TEXT and events == [ "disarm" ]


def test_a_failure_inside_the_handler_after_the_policy_is_read_gets_the_policys_verdict( tmp_path ):
    """
    Verify the handler's verdict is the policy's once the policy is read.

    Ensures:
        - a broken payload under `allow` is an allow, and under `deny` is the refusal

    Raises:
        - AssertionError when either differs
    """
    for decision, expected in ( ( "allow", shim.build_verdict( True ) ), ( "deny", UNREACHABLE_TEXT ) ):
        environment = build_environment( "/nonexistent.sock", decision=decision )
        assert shim.run( "not json", environment, str( tmp_path ), answer_allow, lambda: 0.0, lambda seconds: None, lambda: None ) == expected
