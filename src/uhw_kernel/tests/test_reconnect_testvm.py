"""
Verify persona socket reconnect on the test VM when port 8000 restarts.

Marked `testvm`, this test is deselected by default and runs one at a time. It restarts port 8000 through `restart_guard.py` after waiting for idle state and no active deploy. The run counts only when `judge_restart` confirms the restart was its own; otherwise it skips via `pytest.skip`. This test must not be wrapped in `run_with_one_rerun` because a rerun would issue a second server restart. It verifies `socket.dropped` and `socket.connected` with `down_seconds` in the persona log, and prints guard readings as JSON without credentials. The test account kernel signs in via the `lupin` section of `~/.lupin/config` and never touches port 7999.
"""
import json
import time
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import restart_guard as guard
from uhw_kernel.tests import restart_support as support
from uhw_kernel.tests.signed_in_client import test_account_kernel, wait_for_health   # noqa: F401 (the fixture)
from uhw_kernel.tests.test_kernel_testvm import read_records, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

ZONE              = ZoneInfo( "America/New_York" )
SOCKET_SECONDS    = 60       # a socket is accepted this long after the persona's start
RECONNECT_SECONDS = 180      # a socket is back this long after the restart command returns (row 211's probe reads the real bound)


def get_local_now():
    """Ensures: the present moment as an aware datetime in the application's zone."""
    return support.get_local_now( ZONE )


def wait_for( condition, seconds ):
    """Ensures: True once condition() holds, False after `seconds` seconds."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition(): return True
        time.sleep( 0.5 )
    return condition()


def find_records( log_directory, kind ):
    """Ensures: the data of every record of that kind in the persona's log, oldest first."""
    return [ data for name, data in read_records( log_directory ) if name == kind ]


def format_reading( taken ):
    """
    Convert a taken reading into a JSON-ready dictionary.

    Requires:
        - `taken` is a mapping containing no credential fields.

    Ensures:
        - Values with an `isoformat` method are formatted as ISO 8601 strings.
        - All other values are preserved unchanged.
        - No credential is among the returned fields.

    Raises:
        - nothing
    """
    return { name: ( value.isoformat() if hasattr( value, "isoformat" ) else value ) for name, value in taken.items() }


def test_inbox_7_the_socket_drops_when_port_8000_restarts_and_connects_again_with_its_down_seconds( test_account_kernel ):
    """
    Verify that a persona socket drops and reconnects after a server restart.

    Spawns a chief of staff persona and waits for a clear restart window. Restarts the port 8000 server, then checks the logged socket events and timing.

    Requires:
        - `test_account_kernel` fixture provides a running test environment.

    Ensures:
        - The persona logs connected, dropped, and reconnected socket events in order.
        - The second connection records attempt 2 and a positive `down_seconds` value.
        - The dropped event records a positive `held_seconds` value.
        - The spawned persona is stopped in the `finally` block.

    Raises:
        - `pytest.skip.Exception` when the restart guard denies clearance or does not count the restart.
        - `AssertionError` when the restart fails or socket events do not match expectations.
    """
    run      = support.run_command_for_text
    row      = spawn_the_chief_of_staff()
    log_dir  = row[ "log_dir" ]
    persona  = row[ "persona_id" ]
    readings = []
    try:
        assert wait_for( lambda: find_records( log_dir, "socket.connected" ), SOCKET_SECONDS ), "the persona's socket was never accepted"
        ask                      = support.build_asker( run, support.read_text_of, get_local_now, ZONE, readings )
        clear, holds, waited     = guard.wait_until_clear( ask, time.sleep )
        if not clear: pytest.skip( f"not run: no clear answer in {waited} seconds: " + "; ".join( holds ) )
        clearance                = support.grant_clearance( readings[ -1 ] )          # the rule itself, called on the last asking's own readings
        assert clearance is not None, "the rule of 2026-12-02 does not clear the restart"
        before                   = support.to_reading( readings[ -1 ] )
        commanded                = get_local_now()
        code                     = support.restart_the_server( run, clearance )                 # at the first clear answer, with nothing between
        assert code == 0, f"`docker restart` ended with {code}"
        after_restart            = support.take_reading( run, support.read_text_of, get_local_now, ZONE )
        wait_for_health()
        reconnected              = wait_for( lambda: len( find_records( log_dir, "socket.connected" ) ) >= 2, RECONNECT_SECONDS )
        at_end                   = support.take_reading( run, support.read_text_of, get_local_now, ZONE )
        counted, cause, started  = guard.judge_restart( before, support.to_reading( after_restart ), support.to_reading( at_end ), commanded )
        print( json.dumps( { "restart_guard": { "before": format_reading( readings[ -1 ] ), "after_restart": format_reading( after_restart ), "at_end": format_reading( at_end ),
                                                "commanded": commanded.isoformat(), "counted": counted, "cause": cause,
                                                "restart_started": started.isoformat() if started else None, "waited_seconds": waited } } ) )
        if not counted: pytest.skip( f"not run: {cause}" )
        assert reconnected, f"the socket did not connect again within {RECONNECT_SECONDS} seconds of the restart"
        kinds      = [ name for name, data in read_records( log_dir ) if name in ( "socket.connected", "socket.dropped" ) ]
        assert kinds[ :3 ] == [ "socket.connected", "socket.dropped", "socket.connected" ], kinds
        connected  = find_records( log_dir, "socket.connected" )
        assert connected[ 0 ][ "down_seconds" ] is None and connected[ 1 ][ "attempt" ] == 2
        assert isinstance( connected[ 1 ][ "down_seconds" ], ( int, float ) ) and connected[ 1 ][ "down_seconds" ] > 0
        assert find_records( log_dir, "socket.dropped" )[ 0 ][ "held_seconds" ] > 0
        print( json.dumps( { "reconnect": { "down_seconds": connected[ 1 ][ "down_seconds" ] } } ) )
    finally:
        stop_persona( persona )
