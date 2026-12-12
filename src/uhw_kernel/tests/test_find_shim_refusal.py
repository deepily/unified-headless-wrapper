"""
Unit tests for `find_shim_refusal`, the launch's check of the shim's self-test.

Covers what the persona host's acceptance tests cannot see from outside. A hung self-test's process is gone after the refusal. The bound is read when the check runs.
"""
import asyncio
import os
import sys
import time

from uhw_kernel import persona_host
from uhw_kernel.persona_host import find_shim_refusal

HANGING_SHIM = "import os, time\nopen( os.environ[ 'K6_PID_FILE' ], 'w' ).write( str( os.getpid() ) )\ntime.sleep( 60 )\n"


def is_process_alive( process_id ):
    """
    Say whether a process still runs.

    Requires:
        - process_id is a whole number.

    Ensures:
        - Returns False once the process has ended and been reaped or is no longer in the process table.

    Raises:
        - nothing
    """
    try: os.kill( process_id, 0 )
    except ProcessLookupError: return False
    except PermissionError: return True
    return True


def test_a_hung_self_test_is_killed_when_the_launch_is_refused( tmp_path, monkeypatch ):
    """
    Verify the refusal for a timeout leaves no process behind.

    Ensures:
        - The cause names the timeout.
        - The process the shim file started is gone when the refusal returns.

    Raises:
        - AssertionError when the cause differs or the process still runs.
    """
    pid_file = tmp_path / "pid.txt"
    shim     = tmp_path / "hang.py"
    shim.write_text( HANGING_SHIM, encoding="utf-8" )
    monkeypatch.setenv( "K6_PID_FILE", str( pid_file ) )
    cause = asyncio.run( find_shim_refusal( sys.executable, shim, seconds=1 ) )
    assert "timed out" in cause
    process_id = int( pid_file.read_text() )
    for _ in range( 20 ):
        if not is_process_alive( process_id ): break
        time.sleep( 0.1 )
    assert not is_process_alive( process_id )


def test_the_bound_is_read_when_the_check_runs( tmp_path, monkeypatch ):
    """
    Verify a changed `SELF_TEST_SECONDS` governs the next check.

    Ensures:
        - With the bound set to 1, a shim that sleeps is refused in about a second, not after the original bound.

    Raises:
        - AssertionError when the check outlasts the new bound by a wide margin or does not name the timeout.
    """
    shim = tmp_path / "sleep.py"
    shim.write_text( "import time\ntime.sleep( 30 )\n", encoding="utf-8" )
    monkeypatch.setattr( persona_host, "SELF_TEST_SECONDS", 1 )
    started = time.monotonic()
    cause   = asyncio.run( find_shim_refusal( sys.executable, shim ) )
    assert "timed out" in cause and time.monotonic() - started < 10
