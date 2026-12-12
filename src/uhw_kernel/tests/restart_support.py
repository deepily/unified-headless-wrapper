"""
Take live readings for `restart_guard` and issue guarded test-server restarts.

This module supplies the three readings that `restart_guard` needs without importing
from lupin. It checks idle status via `python3 -m cosa.rest.venue_idle --port 8000` in
lupin's tree. It inspects `lupin-rest-test` for creation and start times. It reads the
first line of `<lupin root>/.deployed-ref` for the deploy stamp. All commands run
through a `run` callback so tests can use fakes. Unreadable values become `None`,
causing the guard to hold the restart. Port 7999 and its container are never read or
touched. `restart_the_server` restarts only `lupin-rest-test` once clearance is
granted.
"""
import contextlib
import os
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

from uhw_kernel import restart_guard as guard
from uhw_kernel.kernel_clock import get_now
from uhw_kernel.tests.start_support import LUPIN_CHECKOUT

COMMAND_SECONDS = guard.IDLE_CHECK_TIMEOUT_SECONDS


def run_command_for_text( argv, environment=None, folder=None, timeout_seconds=COMMAND_SECONDS ):
    """
    Run a command and return its exit code and standard output.

    Ensures:
        - returns (exit code, standard output) with environment merged into this process environment in folder
        - returns (None, "") when the command cannot run or exceeds timeout_seconds

    Raises:
        - nothing
    """
    try:
        done = subprocess.run( argv, env={ **os.environ, **( environment or {} ) }, cwd=folder, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=timeout_seconds )
    except ( OSError, subprocess.TimeoutExpired ):
        return None, ""
    return done.returncode, done.stdout


def read_idle_exit_code( run, lupin_root=LUPIN_CHECKOUT ):
    """
    Run the Lupin idle check and return its exit code.

    Ensures:
        - returns 0 when idle, 1 when busy, 2 when unknown, or None if it could not be run

    Raises:
        - nothing
    """
    argv, environment, folder = guard.build_idle_check_command( lupin_root )
    return run( argv, environment, folder, guard.IDLE_CHECK_TIMEOUT_SECONDS )[ 0 ]


def read_container( run, zone ):
    """
    Read container creation and start times from docker inspect.

    Requires:
        - zone is the application's ZoneInfo.

    Ensures:
        - Returns (created, started) as aware datetimes, or (None, None) on command failure or bad output.

    Raises:
        - nothing
    """
    code, output = run( guard.build_container_reading_command(), None, None, COMMAND_SECONDS )
    if code != 0: return None, None
    try:
        return guard.parse_container_reading( output, zone )
    except ValueError:
        return None, None


def read_stamp( read_text, zone, lupin_root=LUPIN_CHECKOUT ):
    """
    Read and parse the deploy stamp file from the checkout root.

    Requires:
        - zone is the application's ZoneInfo.

    Ensures:
        - Returns (line, time) for the stamp's first line.
        - Returns (None, None) when the file cannot be read or the line is not a stamp.

    Raises:
        - nothing
    """
    try:
        line = read_text( f"{lupin_root}/{guard.DEPLOY_STAMP_NAME}" ).strip().splitlines()[ 0 ]
        return line, guard.parse_stamp( line, zone )[ 1 ]
    except ( OSError, IndexError, ValueError ):
        return None, None


def take_reading( run, read_text, clock, zone, lupin_root=LUPIN_CHECKOUT ):
    """
    Collect container, stamp, idle exit code, and current time into a single reading.

    Requires:
        - clock() returns the current moment as an aware datetime.
        - zone is the application's ZoneInfo.

    Ensures:
        - returns a dict with keys `idle_exit_code`, `created`, `started`, `stamp_line`, `stamped`, and `now`.
        - any unreadable value is None.

    Raises:
        - nothing
    """
    created, started = read_container( run, zone )
    line, stamped    = read_stamp( read_text, zone, lupin_root )
    return { "idle_exit_code": read_idle_exit_code( run, lupin_root ), "created": created, "started": started, "stamp_line": line,
             "stamped": stamped, "now": clock() }


def list_holds_of( reading ):
    """Ensures: the guard's holds for one reading; empty when the test may restart."""
    return guard.list_holds( reading[ "idle_exit_code" ], reading[ "stamped" ], reading[ "started" ], reading[ "now" ] )


def build_asker( run, read_text, clock, zone, readings, lupin_root=LUPIN_CHECKOUT ):
    """
    Build an `ask` callback for `restart_guard.wait_until_clear`.

    Ensures:
        - returns a zero-argument callable that takes a fresh reading on each call
        - appends each reading to `readings`, leaving the final guard check last
        - returns the holds of each reading from `ask()`

    Raises:
        - nothing
    """
    def ask():
        """
        Take a reading, record it, and return its holds.

        Ensures:
            - Appends the new reading from `take_reading` to `readings`.
            - Returns the holds extracted by `list_holds_of`.

        Raises:
            - nothing
        """
        reading = take_reading( run, read_text, clock, zone, lupin_root )
        readings.append( reading )
        return list_holds_of( reading )
    return ask


def to_reading( taken ):
    """Ensures: the `restart_guard.Reading` of a taken reading, for `judge_restart`."""
    return guard.Reading( created=taken[ "created" ], started=taken[ "started" ], stamp=taken[ "stamp_line" ] )


class Clearance:
    """
    The guard's proof that the test may restart the server now.

    Created only by `grant_clearance` and used once by `restart_the_server`.
    """

    def __init__( self, reading, token ):
        """
        Initialize an unused clearance bound to a reading.

        Requires:
            - token is the module-private _GRANTED sentinel.

        Ensures:
            - self.reading holds reading.
            - self.used is False.

        Raises:
            - ValueError when token is not _GRANTED.
        """
        if token is not _GRANTED: raise ValueError( "a clearance is made by grant_clearance, from the guard's rule" )
        self.reading = reading
        self.used    = False


_GRANTED = object()


def grant_clearance( reading ):
    """
    Return a Clearance when the test server may restart, or None otherwise.

    Requires:
        - reading is a reading from `take_reading`, taken with the guard's last asking

    Ensures:
        - returns a Clearance only when `guard.may_restart_test_server` returns True for the reading's two inputs
        - returns None otherwise, meaning nothing may be restarted

    Raises:
        - nothing
    """
    allowed = guard.may_restart_test_server( guard.get_jobs_of_others_in_flight( reading[ "idle_exit_code" ] ),
                                             guard.is_deploy_under_way( reading[ "stamped" ], reading[ "started" ], reading[ "now" ] ) )
    return Clearance( reading, _GRANTED ) if allowed else None


def restart_the_server( run, clearance ):
    """
    Requires:
        - clearance is what `grant_clearance` returned, not yet used

    Ensures:
        - `docker restart lupin-rest-test` is issued, once; returns its exit code (None when it could not be run)

    Raises:
        - ValueError, before anything is run, for no clearance, a clearance not made by the guard, or one already used
    """
    if not isinstance( clearance, Clearance ) or clearance.used: raise ValueError( "the server is restarted only with the guard's clearance, once" )
    clearance.used = True
    return run( guard.build_restart_command(), None, None, 120 )[ 0 ]


def read_text_of( path ):
    """Ensures: the text of the file."""
    return Path( path ).read_text( encoding="utf-8" )


def get_local_now( zone ):
    """
    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns the present moment as an aware datetime in zone, built by the kernel's clock module
    """
    return get_now( zone )


def find_restart_between( before, after ):
    """
    Say whether the test server restarted between two readings.

    Requires:
        - before and after are readings from `take_reading`

    Ensures:
        - returns None when either container start time is unreadable or the two are equal
        - otherwise returns the sentence a test reports itself not run with, naming both readings

    Raises:
        - nothing
    """
    if before[ "started" ] is None or after[ "started" ] is None or before[ "started" ] == after[ "started" ]: return None
    return f"not run: port 8000 restarted mid-turn, readings {before[ 'started' ].isoformat()} then {after[ 'started' ].isoformat()}"


def skip_if_restarted( before, after ):
    """
    Report a test that found the server restarted as not run, never as passed.

    Ensures:
        - calls `pytest.skip` with `find_restart_between`'s sentence when the server restarted; does nothing otherwise

    Raises:
        - pytest.skip.Exception when the readings differ
    """
    import pytest
    reason = find_restart_between( before, after )
    if reason is not None: pytest.skip( reason )


@contextlib.contextmanager
def require_server_unrestarted( take=None ):
    """
    Run a block that reads the test server; a restart meanwhile reports it not run.

    Requires:
        - take() returns a reading as `take_reading` does; None takes the live readings in the application's zone

    Ensures:
        - reads on entry and again when the block ends, whether it ended well or with an exception
        - skips the test with the not-run sentence when the two container start times differ, so a failure a restart caused is not reported as the test's own
        - lets an exception of the block propagate when the server did not restart

    Raises:
        - pytest.skip.Exception when the server restarted
    """
    if take is None:
        from uhw_kernel.tests.lupin_clone import read_test_server_settings
        zone = ZoneInfo( read_test_server_settings()[ "app timezone" ] )
        take = lambda: take_reading( run_command_for_text, read_text_of, lambda: get_local_now( zone ), zone )
    before = take()
    try:
        yield
    finally:
        skip_if_restarted( before, take() )
