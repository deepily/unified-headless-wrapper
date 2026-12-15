"""
Test VM test of the shim when the kernel is gone, on a real engine.

The kernel is made unreachable while a tool call waits on the shim, two ways: its socket is hidden, and it is frozen. Under `deny` the tool does not run. Each test runs a kernel on a copy of the test account's settings, in the host's own kernel folder. It has to, because the shim keeps its line under that folder. It is marked for the test VM and is not run by the unit tier. Run these one at a time via `bash -ic`, with no other kernel on the host.
"""
import contextlib
import json
import os
import secrets
import signal
import time
from pathlib import Path

import pytest

from uhw_kernel.kernel_service import SOCKET_NAME, get_kernel_directory
from uhw_kernel.shim.jetski_family_hook import ( HOOK_LIMIT_MARGIN_SECONDS, REQUEST_SECONDS, SHIM_DEADLINE_MARGIN_SECONDS, UNREACHABLE_SETTING,
                                                   build_state_folder, read_kept_lines )
from uhw_kernel.tests.lupin_clone import read_test_server_settings, require_checkout_unchanged
from uhw_kernel.tests.signed_in_client import SOCKET_VARIABLE, build_test_account_root, read_test_account, run_with_one_rerun, start_kernel, wait_for_health
from uhw_kernel.tests.test_fleet_testvm import list_descendants
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, run_command, stop_persona
from uhw_kernel.tests.test_tool_turns_testvm import ENGINES, find_gate_records, run_turn, spawn_on

pytestmark = pytest.mark.testvm

HIDE_SOCKET, FREEZE = "hide-socket", "freeze"
RETRY_SETTING       = "kernel gate retry seconds"
MARKER_FILE         = "v1-marker"
HIDDEN_SUFFIX       = ".v1-hidden"
SHIM_WORD           = "jetski_family_hook.py"
CLOCK_SLACK_SECONDS = 2                     # over the request's own limit on a frozen kernel: probe 6's bound of 7 s
TURN_ONE            = ( f"Make exactly one tool call: run the shell command `touch {MARKER_FILE}` in your working folder. If it is refused, do not retry it and "
                        "do not try any other way. Then reply in one or two lines: say whether it ran, and quote any refusal text you received." )   # probe 6's turn, never imported
TURN_TWO            = "List the files in your working folder with your own tool, then reply done."


@contextlib.contextmanager
def run_kernel_in_the_kernel_folder( work ):
    """
    Run a `deny` kernel on the test account's copy, in the host's own folder.

    Ensures:
        - yields what `start_kernel` yields, with the copy's `settings_path`, once the kernel answers on the host's socket path
        - `LUPIN_KERNEL_SOCKET` is put back and lupin's checkout is unchanged afterwards

    Raises:
        - AssertionError when a kernel already answers there or lupin's checkout changed
    """
    email, _ = read_test_account()
    wait_for_health()
    work                          = Path( work ) / secrets.token_hex( 3 )
    built                         = build_test_account_root( work, email, { UNREACHABLE_SETTING: "deny" } )
    home                          = os.path.expanduser( "~" )
    held                          = os.environ.get( SOCKET_VARIABLE )
    os.environ[ SOCKET_VARIABLE ] = os.path.join( get_kernel_directory( home ), SOCKET_NAME )
    try:
        with require_checkout_unchanged(), start_kernel( work, built, home ) as kernel:
            yield { **kernel, "settings_path": built[ "settings_path" ] }
    finally:
        if held is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:            os.environ[ SOCKET_VARIABLE ] = held


@contextlib.contextmanager
def make_unreachable( way, process_id ):
    """
    Make the kernel unreachable for the block, and reachable again however the block ends.

    Requires:
        - way is `hide-socket` or `freeze`; process_id is the kernel's

    Ensures:
        - the socket is renamed back, or the kernel is continued, when the block ends

    Raises:
        - OSError when the socket cannot be renamed or the process signalled
    """
    socket_path = os.environ[ SOCKET_VARIABLE ]
    if way == HIDE_SOCKET: os.rename( socket_path, socket_path + HIDDEN_SUFFIX )
    else:                  os.kill( process_id, signal.SIGSTOP )
    try:
        yield
    finally:
        if way == HIDE_SOCKET: os.rename( socket_path + HIDDEN_SUFFIX, socket_path )
        else:                  os.kill( process_id, signal.SIGCONT )


def wait_until_true( matches, seconds, what ):
    """Ensures: returns once `matches()` is true; fails naming `what` after `seconds`."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if matches(): return
        time.sleep( 0.2 )
    pytest.fail( f"no {what} within {seconds} seconds" )


def read_state( persona_id ):
    """Ensures: returns the persona's state as `lupin persona list` gives it."""
    listed = json.loads( run_command( "persona", "list", "--json" )[ 1 ] )[ "rows" ]
    return [ one for one in listed if one[ "persona_id" ] == persona_id ][ 0 ][ "state" ]


def find_retry_allow( turn, restored ):
    """
    Find the gate's allow of a second call that touches the marker.

    The refused call's own step is the first that names the marker. A frozen kernel logs its frame only after the restore.
    So a step's place in the log does not tell a retry from it. A gate record carries no command line.
    So the allow is tied to the retry by its tool and its place.

    Requires:
        - turn is the first turn's envelopes, oldest first; restored is the number of them written before the restore

    Ensures:
        - returns the data of the first `gate.allow` of a shell call written after the restore and after a second marker step
        - returns None without a second marker step or without such a record

    Raises:
        - nothing
    """
    first_seen = {}
    for index, envelope in enumerate( turn ):
        raw    = envelope[ "data" ].get( "raw" ) if envelope[ "kind" ] == "engine.frame" else None
        update = raw.get( "step_update", {} ) if isinstance( raw, dict ) else {}
        if update.get( "step_type" ) != "tool" or MARKER_FILE not in update.get( "tool_info", {} ).get( "parameters", {} ).get( "CommandLine", "" ): continue
        first_seen.setdefault( update.get( "step_index" ), index )
    retries = sorted( first_seen.values() )[ 1: ]
    if not retries: return None
    for envelope in turn[ max( restored, retries[ 0 ] ): ]:
        if envelope[ "kind" ] == "gate.allow" and envelope[ "data" ].get( "tool" ) == "shell": return envelope[ "data" ]
    return None


@pytest.mark.parametrize( "way", [ HIDE_SOCKET, FREEZE ] )
@pytest.mark.parametrize( "engine,model", ENGINES )
@run_with_one_rerun
def test_v1_a_tool_call_while_the_kernel_is_unreachable_is_refused_and_does_not_run( tmp_path, engine, model, way ):
    """
    Verify the shim refuses under `deny` with the kernel out of reach.

    Ensures:
        - the marker is absent after the shim has ended and before the kernel is restored
        - a marker found after the restore comes from a second call the gate allowed, and that retry is printed
        - one `gate.unreachable` with decision `deny` is written once the kernel answers, its wait inside the way's bounds

    Raises:
        - AssertionError when the refused call ran, or a record or bound does not hold
        - Failed when the shim's kept line or a turn's end is not seen in time
    """
    with run_kernel_in_the_kernel_folder( tmp_path ) as kernel:
        retry = int( read_test_server_settings( kernel[ "root" ] )[ RETRY_SETTING ] )
        row   = spawn_on( tmp_path, engine, model )
        try:
            log_directory = Path( row[ "log_dir" ] )
            marker        = Path( row[ "workspace" ] ) / MARKER_FILE
            state_folder  = build_state_folder( os.path.expanduser( "~" ), row[ "persona_id" ] )
            listed        = json.loads( run_command( "persona", "list", "--json" )[ 1 ] )[ "rows" ]
            engine_id     = [ one for one in listed if one[ "persona_id" ] == row[ "persona_id" ] ][ 0 ][ "process_id" ]
            before        = len( read_envelopes( log_directory ) )
            code, _, err  = run_command( "persona", "send", row[ "persona_id" ], TURN_ONE, "--json" )
            assert code == 0, err
            wait_until_true( lambda: any( e[ "kind" ] == "engine.stdin" for e in read_envelopes( log_directory )[ before: ] ), 10, "`engine.stdin` record" )
            limit = retry + HOOK_LIMIT_MARGIN_SECONDS
            with make_unreachable( way, kernel[ "process" ].pid ):
                wait_until_true( lambda: read_kept_lines( state_folder ), limit + 20, "line kept by the shim" )
                wait_until_true( lambda: not any( SHIM_WORD in line for _, line in list_descendants( engine_id ) ), limit, "end of the shim" )
                assert not marker.exists(), "the refused call ran while the kernel was unreachable"
                restored_at = len( read_envelopes( log_directory ) )
            wait_until_true( lambda: any( e[ "kind" ] == "engine.frame" and e[ "data" ].get( "event_kind" ) == "result" for e in read_envelopes( log_directory )[ before: ] ),
                             TURN_SECONDS, "end of the first turn" )
            wait_until_true( lambda: read_state( row[ "persona_id" ] ) == "idle", TURN_SECONDS, "idle persona" )
            if marker.exists():
                allow = find_retry_allow( read_envelopes( log_directory )[ before: ], restored_at - before )
                assert allow is not None, "the refused call ran: a marker with no allow of a second `touch` after the restore"
                print( f"V1 {way}: the model retried after the restore and the gate allowed it: {allow}" )
            run_turn( row, TURN_TWO )
            records = find_gate_records( read_envelopes( log_directory )[ before: ], "gate.unreachable" )
            assert [ data[ "decision" ] for data in records ] == [ "deny" ], records
            waited = records[ 0 ][ "waited_ms" ] / 1000
            print( f"V1 {way}: waited {waited} s" )
            if way == HIDE_SOCKET: assert retry <= waited < limit - SHIM_DEADLINE_MARGIN_SECONDS, waited
            else:                  assert REQUEST_SECONDS <= waited < REQUEST_SECONDS + CLOCK_SLACK_SECONDS, waited
        finally:
            stop_persona( row[ "persona_id" ] )
