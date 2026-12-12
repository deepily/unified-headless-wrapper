"""
Acceptance tests for Kernel-6: the shim's fail-safe and its kept lines.

Written from the plan's acceptance cells alone, apart from the code they test. The shim always prints one verdict and exits 0. It switches its deadline off before it prints. Its last resort is always a refusal. It claims the kept file by rename, so two shims at once lose no line and send none twice. It makes the kept line's time itself, from the standard library. `run` is read as the plan's amendment gives it, with `arm_deadline` and `disarm_deadline`. The processes run as the engine runs the shim: by full path, with no `PYTHONPATH`.
"""
import ast
import inspect
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from uhw_kernel.kernel_clock import format_time, get_zone
from uhw_kernel.tests.test_shim_launch import StandInGate
from uhw_kernel.tests.test_shim_request_policy_acceptance import PAYLOAD, SHIM_FILE, UNREACHABLE_REASON, build_deny_text, load_shim, run_shim

ALLOW_TEXT = '{"decision": "allow", "allow_tool": true}'
KEPT       = "gate-unreachable.jsonl"
FOLDER     = Path( ".lupin" ) / "kernel" / "personas" / "ab12cd34"


def make_folder( tmp_path ):
    """
    Make the persona's state folder under a shim home and return it.

    Ensures:
        - returns the folder where the shim keeps its lines, created
    """
    folder = tmp_path / FOLDER
    folder.mkdir( parents=True, exist_ok=True )
    return folder


def read_kept( folder, name=KEPT ):
    """
    Read a kept file's lines as dictionaries.

    Ensures:
        - returns each line parsed, oldest first; an absent file gives an empty list
    """
    path = folder / name
    return [ json.loads( line ) for line in path.read_text( encoding="utf-8" ).splitlines() if line.strip() ] if path.exists() else []


def list_claimed( folder ):
    """Ensures: returns the names of the suffixed files beside the kept file."""
    return sorted( path.name for path in folder.iterdir() if path.name.startswith( KEPT + "." ) )


class Rig:
    """The shim's `run` with stand-ins for its socket, clock, time and deadline functions."""

    def __init__( self, tmp_path, decision="deny", retry="0", send=None, read_time=lambda: None, extra=None, payload=None ):
        """
        Set the rig up.

        Requires:
            - send( headers, body, seconds ) returns ( outcome, answer ); the default refuses the connection

        Ensures:
            - `self.log` fills with ( "arm", seconds ) and ( "disarm", ) in order; `self.sent` with each body
        """
        self.shim, self.log, self.sent, self.home, self.now = load_shim(), [], [], str( tmp_path ), 0.0
        self.environment = { "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": "agy", "LUPIN_KERNEL_SOCKET": "/x.sock", "LUPIN_GATE_RETRY_SECONDS": retry,
                             "LUPIN_GATE_UNREACHABLE": decision, **( extra or {} ) }
        self.send_answer, self.read_time, self.payload = send, read_time, json.dumps( PAYLOAD ) if payload is None else payload

    def read_clock( self ):
        """Return the rig's clock, which only a sleep turns."""
        return self.now

    def sleep( self, seconds ):
        """Let `seconds` pass on the rig's clock."""
        self.now += seconds

    def send( self, headers, body, seconds ):
        """Record the body and answer as the rig was told."""
        self.sent.append( body )
        return self.send_answer( headers, body, seconds ) if self.send_answer else ( "refused_connection", None )

    def go( self, **changes ):
        """
        Run the shim's body once.

        Ensures:
            - returns the text the shim would print; the arm and disarm calls are in `self.log`
        """
        arguments = dict( arm_deadline=lambda seconds: self.log.append( ( "arm", seconds ) ), disarm_deadline=lambda: self.log.append( ( "disarm", ) ) )
        arguments.update( changes )
        accepted  = inspect.signature( self.shim.run ).parameters
        arguments = { name: value for name, value in arguments.items() if name in accepted }       # a `run` without `disarm_deadline` is the fault, tested apart
        return self.shim.run( self.payload, self.environment, self.home, self.send, self.read_clock, self.sleep, self.read_time, **arguments )


def read_verdict_text( text ):
    """
    Check a printed text is one verdict and return it parsed.

    Ensures:
        - returns the object; a refusal has the same non-empty reason under `reason` and `deny_reason`

    Raises:
        - AssertionError when the text is not one verdict in the plan's form
    """
    verdict = json.loads( text )
    assert verdict[ "decision" ] in ( "allow", "deny" ) and verdict != {}
    if verdict[ "decision" ] == "deny": assert verdict[ "reason" ].strip() and verdict[ "reason" ] == verdict[ "deny_reason" ] and verdict[ "allow_tool" ] is False
    else:                               assert verdict[ "allow_tool" ] is True
    return verdict


# ---- the fail-safe

@pytest.mark.parametrize( "payload", [ "this is not json", "", "[1, 2", "null" ] )
@pytest.mark.parametrize( "decision", [ "allow", "deny" ] )
def test_a_broken_payload_prints_the_policys_verdict_with_a_reason_when_a_refusal( tmp_path, decision, payload ):
    """
    Verify a payload that is not a JSON object still prints one verdict.

    Ensures:
        - the policy had been read, so the verdict is the decision's: allow for `allow`, the shim's own refusal for `deny`

    Raises:
        - AssertionError when nothing or an empty object is printed
    """
    text = Rig( tmp_path, decision, payload=payload ).go()
    read_verdict_text( text )
    assert text == ( ALLOW_TEXT if decision == "allow" else build_deny_text( UNREACHABLE_REASON ) )


@pytest.mark.parametrize( "missing", [ "LUPIN_PERSONA_ID", "LUPIN_ENGINE", "LUPIN_KERNEL_SOCKET", "LUPIN_GATE_RETRY_SECONDS", "LUPIN_GATE_UNREACHABLE" ] )
def test_each_missing_variable_prints_a_verdict_with_a_reason( tmp_path, missing ):
    """
    Verify the shim prints one verdict whichever variable is missing.

    Ensures:
        - the text is one verdict, and a missing policy variable refuses

    Raises:
        - AssertionError when a variable's absence prints nothing or an empty object
    """
    rig = Rig( tmp_path, "allow" )
    del rig.environment[ missing ]
    verdict = read_verdict_text( rig.go() )
    if missing in ( "LUPIN_GATE_RETRY_SECONDS", "LUPIN_GATE_UNREACHABLE" ): assert verdict[ "decision" ] == "deny"


@pytest.mark.parametrize( "step", [ "send", "arm", "clock", "sleep", "time" ] )
@pytest.mark.parametrize( "decision", [ "allow", "deny" ] )
def test_an_exception_planted_in_each_step_prints_the_policys_verdict( tmp_path, decision, step ):
    """
    Verify a failure in any one step still ends in one verdict.

    Ensures:
        - once the policy is read, the printed verdict is the policy's, and it is one verdict whose refusal has a reason

    Raises:
        - AssertionError when the failure escapes or the verdict differs
    """
    def boom( *arguments ):
        """Raise the failure planted in this step."""
        raise RuntimeError( step )
    rig = Rig( tmp_path, decision, retry="3" )
    shim, changes = rig.shim, {}
    if step == "send":  rig.send_answer = boom
    if step == "arm":   changes[ "arm_deadline" ] = boom
    if step == "time":  rig.read_time = boom
    if step in ( "clock", "sleep" ):
        function = lambda *arguments: boom()
        arguments = dict( arm_deadline=lambda seconds: None, disarm_deadline=lambda: None )
        arguments = { name: value for name, value in arguments.items() if name in inspect.signature( shim.run ).parameters }
        text = shim.run( rig.payload, rig.environment, rig.home, rig.send, function if step == "clock" else rig.read_clock,
                         function if step == "sleep" else rig.sleep, rig.read_time, **arguments )
    else:
        text = rig.go( **changes )
    read_verdict_text( text )
    assert text == ( ALLOW_TEXT if decision == "allow" else build_deny_text( UNREACHABLE_REASON ) )


def test_the_last_resort_before_the_policy_is_read_is_a_refusal_on_a_host_set_to_allow( tmp_path ):
    """
    Verify a failure before the policy is read refuses, whatever the host is set to.

    Requires:
        - an environment whose lookup raises, so the policy cannot be read

    Ensures:
        - the printed verdict is a refusal with a non-empty reason, though the variables say `allow`

    Raises:
        - AssertionError when the verdict allows
    """
    class Hostile( dict ):
        """An environment that cannot be read."""
        def get( self, *arguments ):
            """Fail every lookup."""
            raise RuntimeError( "unreadable" )
        def __getitem__( self, key ):
            """Fail every lookup."""
            raise RuntimeError( "unreadable" )
    rig = Rig( tmp_path, "allow" )
    rig.environment = Hostile( rig.environment )
    assert read_verdict_text( rig.go() )[ "decision" ] == "deny"


def test_the_deadline_is_switched_off_on_every_path_and_last( tmp_path ):
    """
    Verify `disarm_deadline` is called on every path, after everything else.

    Ensures:
        - a gate answer, a dead socket, a broken payload, a planted exception and a missing variable each log a disarm as the last call

    Raises:
        - AssertionError when a path leaves the deadline armed
    """
    paths = { "answered"  : lambda tmp: Rig( tmp, send=lambda h, b, s: ( 200, { "allow": True } ) ),
              "dead"      : lambda tmp: Rig( tmp ),
              "payload"   : lambda tmp: Rig( tmp, payload="nope" ),
              "exception" : lambda tmp: Rig( tmp, send=lambda h, b, s: 1 / 0 ),
              "variable"  : lambda tmp: Rig( tmp, extra={ "LUPIN_PERSONA_ID": "" } ) }
    for name, build in paths.items():
        rig = build( tmp_path / name )
        ( tmp_path / name ).mkdir()
        rig.go()
        assert rig.log and rig.log[ -1 ] == ( "disarm", ), ( name, rig.log )


def test_a_deadline_that_falls_at_the_line_that_switches_it_off_changes_no_verdict( tmp_path ):
    """
    Verify an alarm firing inside `disarm_deadline` leaves the verdict as it was.

    Ensures:
        - with a gate answer and with a dead socket, the text is the same as without the alarm

    Raises:
        - AssertionError when the alarm changes or loses the verdict
    """
    for build in ( lambda tmp: Rig( tmp, "allow", send=lambda h, b, s: ( 200, { "allow": False, "reason": "No." } ) ), lambda tmp: Rig( tmp, "deny" ) ):
        ( tmp_path / "a" ).mkdir( exist_ok=True ); ( tmp_path / "b" ).mkdir( exist_ok=True )
        plain = build( tmp_path / "a" ).go()
        rig   = build( tmp_path / "b" )
        assert "disarm_deadline" in inspect.signature( rig.shim.run ).parameters
        def alarm():
            """Raise the deadline, as an alarm firing here would."""
            raise rig.shim.DeadlineReached()
        assert rig.go( disarm_deadline=alarm ) == plain


def run_main( tmp_path, environment, stdin, arguments=() ):
    """
    Run the shim's `main` in this process with real signals.

    Requires:
        - environment is the mapping the shim reads; stdin has a `read()`

    Ensures:
        - returns ( the exit code, the text written, the pending alarm at the moment of writing )
        - the process's alarm handler is restored afterwards
    """
    shim, seen, previous = load_shim(), {}, signal.getsignal( signal.SIGALRM )
    def write( text ):
        """Keep the text and the alarm pending as it is written."""
        seen[ "text" ], seen[ "alarm" ] = text, signal.getitimer( signal.ITIMER_REAL )
    try:    code = shim.main( list( arguments ), environment, stdin, write )
    finally:
        signal.setitimer( signal.ITIMER_REAL, 0 )
        signal.signal( signal.SIGALRM, previous )
    return code, seen[ "text" ], seen[ "alarm" ]


class Unreadable:
    """A standard input whose read fails."""
    def read( self ):
        """Fail the read."""
        raise OSError( "closed" )


class Text:
    """A standard input that holds text."""
    def __init__( self, text ):
        """Hold the text."""
        self.text = text
    def read( self ):
        """Return the text."""
        return self.text


def test_no_alarm_is_pending_when_main_prints_on_each_path( tmp_path ):
    """
    Verify the real timer is off at the moment `main` writes.

    Ensures:
        - with a gate that answers, a dead socket and a broken payload, `getitimer( ITIMER_REAL )` reads ( 0, 0 ) as the text is written

    Raises:
        - AssertionError when an alarm is pending
    """
    gate = StandInGate( { "allow": True } )
    try:
        base = { "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": "agy", "LUPIN_GATE_RETRY_SECONDS": "0", "LUPIN_GATE_UNREACHABLE": "deny" }
        for socket_path, stdin in ( ( gate.path, json.dumps( PAYLOAD ) ), ( str( tmp_path / "none.sock" ), json.dumps( PAYLOAD ) ), ( gate.path, "garbage" ) ):
            code, text, alarm = run_main( tmp_path, { **base, "LUPIN_KERNEL_SOCKET": socket_path, "HOME": str( tmp_path ) }, Text( stdin ) )
            assert code == 0 and alarm == ( 0.0, 0.0 ), ( socket_path, alarm )
            read_verdict_text( text )
    finally:
        gate.close()


def test_main_with_a_standard_input_that_cannot_be_read_prints_a_refusal_on_a_host_set_to_allow( tmp_path ):
    """
    Verify the outer fallback refuses whatever the host is set to.

    Ensures:
        - exit 0 and a refusal with a non-empty reason, though `LUPIN_GATE_UNREACHABLE` is `allow`

    Raises:
        - AssertionError when it allows or prints nothing
    """
    environment = { "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": "agy", "LUPIN_KERNEL_SOCKET": str( tmp_path / "none.sock" ),
                    "LUPIN_GATE_RETRY_SECONDS": "0", "LUPIN_GATE_UNREACHABLE": "allow", "HOME": str( tmp_path ) }
    code, text, _ = run_main( tmp_path, environment, Unreadable() )
    assert code == 0 and read_verdict_text( text )[ "decision" ] == "deny"


# ---- the kept lines

def test_one_line_is_kept_carried_once_and_emptied_on_a_200( tmp_path ):
    """
    Verify a kept line is sent with the next answered call, once, and the file is then gone.

    Ensures:
        - a dead socket keeps one line; the next answered call carries it; the call after carries none
        - nothing is left in the folder after the 200, claimed files included

    Raises:
        - AssertionError when the line is lost, repeated or left behind
    """
    folder = make_folder( tmp_path )
    run_shim( tmp_path, str( tmp_path / "none.sock" ) )
    assert len( read_kept( folder ) ) == 1
    gate = StandInGate( { "allow": True } )
    try:
        run_shim( tmp_path, gate.path )
        run_shim( tmp_path, gate.path )
        assert len( gate.requests[ 0 ][ 2 ][ "unreachable" ] ) == 1 and "unreachable" not in gate.requests[ 1 ][ 2 ]
        assert sorted( path.name for path in folder.iterdir() ) == []
    finally:
        gate.close()


def test_the_lines_are_kept_on_a_failure_and_no_claimed_file_is_left( tmp_path ):
    """
    Verify an answer that is not a verdict leaves the carried lines in the kept file.

    Ensures:
        - after a 200 that is no verdict, the first line and the new one are in the kept file and no suffixed file remains

    Raises:
        - AssertionError when a line is lost or a claimed file stays
    """
    folder = make_folder( tmp_path )
    run_shim( tmp_path, str( tmp_path / "none.sock" ) )
    gate = StandInGate( { "nothing": "useful" } )
    try:
        run_shim( tmp_path, gate.path )
    finally:
        gate.close()
    assert len( read_kept( folder ) ) == 2 and list_claimed( folder ) == []


def test_a_failure_after_the_claim_puts_the_claimed_lines_back( tmp_path ):
    """
    Verify a failure after the claim returns every claimed line to the kept file.

    Requires:
        - a kept file of two lines and a send that raises

    Ensures:
        - the two lines are in the kept file afterwards, in order, and no claimed file is left

    Raises:
        - AssertionError when a line is lost or a claimed file stays
    """
    folder = make_folder( tmp_path )
    ( folder / KEPT ).write_text( json.dumps( { "decision": "deny", "waited_ms": 1, "at": None } ) + "\n" + json.dumps( { "decision": "deny", "waited_ms": 2, "at": None } ) + "\n" )
    Rig( tmp_path, send=lambda h, b, s: 1 / 0 ).go()
    assert [ line[ "waited_ms" ] for line in read_kept( folder ) ][ :2 ] == [ 1, 2 ] and list_claimed( folder ) == []


def test_two_shims_at_once_lose_no_line_and_send_none_twice( tmp_path ):
    """
    Verify six kept lines reach the gate exactly once between two shims started together.

    Requires:
        - a gate that holds each request for a second, so the two overlap

    Ensures:
        - the lines carried by both requests together are the six, each once

    Raises:
        - AssertionError when a line is lost or sent twice
    """
    folder = make_folder( tmp_path )
    ( folder / KEPT ).write_text( "".join( json.dumps( { "decision": "deny", "waited_ms": number, "at": None } ) + "\n" for number in range( 6 ) ) )
    gate = StandInGate( { "allow": True } )
    gate.delay = 1.0
    try:
        threads = [ threading.Thread( target=run_shim, args=( tmp_path, gate.path ) ) for _ in range( 2 ) ]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        sent = [ line[ "waited_ms" ] for _, _, body in gate.requests for line in body.get( "unreachable", [] ) ]
        assert sorted( sent ) == list( range( 6 )), sent
        assert read_kept( folder ) == [] and list_claimed( folder ) == []
    finally:
        gate.close()


def test_a_line_kept_while_another_shims_request_is_in_flight_survives_its_200( tmp_path ):
    """
    Verify a line kept during another shim's request survives that request's 200.

    Requires:
        - shim A carrying one line to a slow gate while shim B, against a dead socket, keeps a new line

    Ensures:
        - A's request carried the first line, and after A's 200 the kept file holds B's line only, with no claimed file

    Raises:
        - AssertionError when B's line is lost
    """
    folder = make_folder( tmp_path )
    run_shim( tmp_path, str( tmp_path / "none.sock" ), extra={ "TEST_MARK": "first" } )
    first = read_kept( folder )
    gate  = StandInGate( { "allow": True } )
    gate.delay = 1.5
    try:
        a = threading.Thread( target=run_shim, args=( tmp_path, gate.path ) )
        a.start()
        deadline = time.monotonic() + 20
        while not gate.requests and time.monotonic() < deadline: time.sleep( 0.02 )
        assert gate.requests, "shim A never reached the gate"
        run_shim( tmp_path, str( tmp_path / "none.sock" ) )
        a.join()
        assert gate.requests[ 0 ][ 2 ][ "unreachable" ] == first
        assert len( read_kept( folder ) ) == 1 and list_claimed( folder ) == []
    finally:
        gate.close()


# ---- the time on a kept line, made inside the shim

def run_by_full_path( tmp_path, **environment ):
    """
    Run the shim as the engine does: by full path, from `.agents`, with no `PYTHONPATH`.

    Requires:
        - environment holds the extra variables, the zone among them

    Ensures:
        - returns the finished process; one line is kept in the persona's folder under `tmp_path`
    """
    workspace = tmp_path / "work" / ".agents"
    workspace.mkdir( parents=True, exist_ok=True )
    make_folder( tmp_path )
    variables = { "PATH": os.environ[ "PATH" ], "HOME": str( tmp_path ), "TZ": "UTC", "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": "agy",
                  "LUPIN_KERNEL_SOCKET": str( tmp_path / "none.sock" ), "LUPIN_GATE_RETRY_SECONDS": "0", "LUPIN_GATE_UNREACHABLE": "deny", **environment }
    return subprocess.run( [ sys.executable, str( SHIM_FILE ) ], input=json.dumps( PAYLOAD ).encode(), capture_output=True, cwd=workspace, env=variables, timeout=60 )


def test_the_kept_lines_time_is_local_with_its_offset_and_equals_the_kernels_clock_to_the_character( tmp_path ):
    """
    Verify the kept line's `at` is in `app timezone` on a host whose clock is UTC.

    Ensures:
        - the line's `at` lies between the kernel clock's reading before the run and its reading after, in the same form, with the zone's offset

    Raises:
        - AssertionError when the time is in another zone or another form
    """
    zone   = get_zone( { "app timezone": "America/New_York" } )
    before = format_time( time.time(), zone )
    done   = run_by_full_path( tmp_path, LUPIN_APP_TIMEZONE="America/New_York" )
    after  = format_time( time.time(), zone )
    assert done.returncode == 0, done.stderr
    kept   = read_kept( tmp_path / FOLDER )[ 0 ][ "at" ]
    assert before <= kept <= after, ( before, kept, after )
    assert kept[ -6: ] in ( "-05:00", "-04:00" )


@pytest.mark.parametrize( "zone", [ None, "", "   ", "Nowhere/At_All" ] )
def test_a_time_that_cannot_be_made_is_null_and_the_verdict_is_unchanged( tmp_path, zone ):
    """
    Verify an absent, blank or unknown zone gives `at: null` and the same refusal.

    Ensures:
        - the kept line's `at` is null and the printed text is the policy's refusal

    Raises:
        - AssertionError when a time is invented or the verdict changes
    """
    environment = {} if zone is None else { "LUPIN_APP_TIMEZONE": zone }
    done = run_by_full_path( tmp_path, **environment )
    assert done.stdout.decode().strip() == build_deny_text( UNREACHABLE_REASON )
    assert read_kept( tmp_path / FOLDER )[ 0 ][ "at" ] is None


def test_a_call_the_gate_answers_reads_no_time( tmp_path ):
    """
    Verify the time is read only when a line is kept.

    Ensures:
        - with a gate that answers, `read_time` is never called

    Raises:
        - AssertionError when the time is read
    """
    calls = []
    rig   = Rig( tmp_path, send=lambda h, b, s: ( 200, { "allow": True } ), read_time=lambda: calls.append( 1 ) )
    assert rig.go() == ALLOW_TEXT and calls == []


def test_the_shims_source_imports_nothing_of_the_kernel_and_changes_no_path():
    """
    Verify the shim file holds no import of the kernel and no write to the import path.

    Ensures:
        - no `import` or `from` names `uhw_kernel`, and no `sys.path` is touched

    Raises:
        - AssertionError when either is found
    """
    tree = ast.parse( SHIM_FILE.read_text( encoding="utf-8" ) )
    names = [ alias.name for node in ast.walk( tree ) if isinstance( node, ast.Import ) for alias in node.names ]
    names += [ node.module or "" for node in ast.walk( tree ) if isinstance( node, ast.ImportFrom ) ]
    assert not [ name for name in names if name.split( "." )[ 0 ] == "uhw_kernel" ], names
    paths = [ node for node in ast.walk( tree ) if isinstance( node, ast.Attribute ) and node.attr == "path" and isinstance( node.value, ast.Name ) and node.value.id == "sys" ]
    assert paths == []
