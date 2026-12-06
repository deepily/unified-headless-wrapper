"""
The readings of the reconnect's test (Inbox-7's reconnect clause; Phase 1 spec, amendment of 2026-12-04, row 220), taken through the
copied `restart_guard.py`, which runs no command and reads no file.

This module runs the three readings the guard needs and hands them to it:

    the idle check     `python3 -m cosa.rest.venue_idle --port 8000`, a separate program run from lupin's deployed tree, read by its exit code
    the container      `docker inspect` of `lupin-rest-test`: its creation time and its start time
    the stamp          the one line of `<lupin root>/.deployed-ref`

Every command goes through `run( argv, environment, folder, timeout_seconds ) -> ( exit code or None, standard output )`, so that the rules are
tested on fakes. A reading that cannot be taken is `None`, and the guard holds the test back on a `None`. Port 7999 and its container are
never read and never touched. Nothing of lupin is imported. Only the test's own restart is issued by `restart_the_server`, and the caller
issues it at the first clear answer with nothing between.
"""
import datetime
import os
import subprocess
from pathlib import Path

from uhw_kernel import restart_guard as guard
from uhw_kernel.tests.start_support import LUPIN_CHECKOUT

COMMAND_SECONDS = guard.IDLE_CHECK_TIMEOUT_SECONDS


def run_command_for_text( argv, environment=None, folder=None, timeout_seconds=COMMAND_SECONDS ):
    """
    Ensures:
        - returns ( exit code, standard output ) of the command, with `environment` added to this process's and run in `folder`
        - returns ( None, "" ) when the command cannot be run or does not end within timeout_seconds
    """
    try:
        done = subprocess.run( argv, env={ **os.environ, **( environment or {} ) }, cwd=folder, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=timeout_seconds )
    except ( OSError, subprocess.TimeoutExpired ):
        return None, ""
    return done.returncode, done.stdout


def read_idle_exit_code( run, lupin_root=LUPIN_CHECKOUT ):
    """Ensures: lupin's idle check's exit code (0 idle, 1 busy, 2 unknown), or None when it could not be run."""
    argv, environment, folder = guard.build_idle_check_command( lupin_root )
    return run( argv, environment, folder, guard.IDLE_CHECK_TIMEOUT_SECONDS )[ 0 ]


def read_container( run, zone ):
    """Requires: zone is the application's ZoneInfo. Ensures: ( created, started ) as aware datetimes from `docker inspect`, or ( None, None ) when it fails or reads badly."""
    code, output = run( guard.build_container_reading_command(), None, None, COMMAND_SECONDS )
    if code != 0: return None, None
    try:
        return guard.parse_container_reading( output, zone )
    except ValueError:
        return None, None


def read_stamp( read_text, zone, lupin_root=LUPIN_CHECKOUT ):
    """Requires: zone is the application's ZoneInfo. Ensures: ( the stamp's line, its time ) or ( None, None ) when the file cannot be read or the line is not a stamp."""
    try:
        line = read_text( f"{lupin_root}/{guard.DEPLOY_STAMP_NAME}" ).strip().splitlines()[ 0 ]
        return line, guard.parse_stamp( line, zone )[ 1 ]
    except ( OSError, IndexError, ValueError ):
        return None, None


def take_reading( run, read_text, clock, zone, lupin_root=LUPIN_CHECKOUT ):
    """
    Requires:
        - clock() returns the moment as an aware datetime; zone is the application's ZoneInfo

    Ensures:
        - returns a dict: `idle_exit_code`, `created`, `started`, `stamp_line`, `stamped`, `now`; each is None when it could not be read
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
    Ensures:
        - returns `ask()` for `restart_guard.wait_until_clear`: it takes every reading afresh, appends it to `readings` (the last is the
          one taken with the guard's last asking) and returns the holds
    """
    def ask():
        reading = take_reading( run, read_text, clock, zone, lupin_root )
        readings.append( reading )
        return list_holds_of( reading )
    return ask


def to_reading( taken ):
    """Ensures: the `restart_guard.Reading` of a taken reading, for `judge_restart`."""
    return guard.Reading( created=taken[ "created" ], started=taken[ "started" ], stamp=taken[ "stamp_line" ] )


class Clearance:
    """The guard's proof that the test may restart the server now: made only by `grant_clearance`, used once by `restart_the_server`."""

    def __init__( self, reading, token ):
        if token is not _GRANTED: raise ValueError( "a clearance is made by grant_clearance, from the guard's rule" )
        self.reading = reading
        self.used    = False


_GRANTED = object()


def grant_clearance( reading ):
    """
    Requires:
        - reading is a taken reading (`take_reading`), the one taken with the guard's last asking

    Ensures:
        - returns a Clearance only when `outbound_rules.may_restart_test_server`, called directly on that reading's two inputs, says True
        - returns None otherwise: nothing may then be restarted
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


def get_utc_now():
    """Ensures: the moment as an aware datetime."""
    return datetime.datetime.now( datetime.timezone.utc )
