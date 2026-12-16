"""
The spawn, stop, start and crash steps of the lifecycle tests on the test VM.

Lifecycle-3 installs the kernel's unit, stops it and starts it. Lifecycle-4 kills a real engine in a turn. The tests of the stored conversation make the same moves, so the steps are kept here once.
"""
import contextlib
import json
import os
import secrets
import shutil
import signal
import subprocess
import time
import types
from pathlib import Path

import pytest

from uhw_kernel.tests.lupin_clone import describe_state_change, read_checkout_state
from uhw_kernel.tests.signed_in_client import SOCKET_VARIABLE, build_test_account_root, read_test_account, wait_for_health
from uhw_kernel.tests.start_support import LUPIN_CHECKOUT
from uhw_kernel.tests.test_inbound_testvm import get_log_directory
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, run_command
from uhw_kernel.tests.test_restart_testvm import ( ACCOUNT_HOME, RECORD_SECONDS, START_SECONDS, dismiss_personas, get_journal_mark,
                                                   install_unit, list_persona_scopes, read_journal_tail, run_home_probe,
                                                   wait_for_kernel, write_fresh_jobs )
from uhw_kernel.tests.test_stop_testvm import UNIT_FILE, UNIT_NAME, run_user_systemctl

STOP_SECONDS    = 240                     # past the unit's `TimeoutStopSec=230`
LONG_TURN       = "Write, in plain text and with no tool, a numbered list of two hundred short sentences about rivers, one per line."
WRITTEN_SECONDS = 120        # how long a sent message may take to be written to the engine
TURN_SECONDS    = 240
CRASH_SECONDS   = 60          # how long the kernel may take to record a crash after the kill
KILL_TRIES      = 3           # kills that find the turn ended are retried this many times


def read_row( persona_id ):
    """Ensures: the persona's row as `lupin persona list --json` gives it."""
    code, out, err = run_command( "persona", "list", "--json" )
    assert code == 0, err
    return next( row for row in json.loads( out )[ "rows" ] if row[ "persona_id" ] == persona_id )


def send( persona_id, text ):
    """Ensures: the send route's answer, `{ message_id, disposition, queued_position }`."""
    code, out, err = run_command( "persona", "send", persona_id, text, "--json" )
    assert code == 0, err
    return json.loads( out )


def read_after( row, start, kind ):
    """Ensures: the envelopes of the kind after the persona log's first `start` envelopes."""
    return [ envelope for envelope in read_envelopes( get_log_directory( row ) )[ start: ] if envelope[ "kind" ] == kind ]


def has_turn_ended( row, start ):
    """Ensures: True when a turn ended with a result after `start` (busy to idle, no exit)."""
    return any( envelope[ "data" ][ "from" ] == "busy" and envelope[ "data" ][ "to" ] == "idle" and envelope[ "data" ][ "reason" ] != "process exit"
                for envelope in read_after( row, start, "session.state" ) )


def wait_for( condition, seconds, what ):
    """
    Poll a condition once a second.

    Ensures:
        - returns once `condition()` is true

    Raises:
        - pytest.fail.Exception when it is not true within `seconds`
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition(): return
        time.sleep( 1 )
    pytest.fail( f"{what} within {seconds} seconds" )


def kill_in_turn( row ):
    """
    Make one kill in a turn and return its message's identifier and the crash's record.

    Ensures:
        - the long turn's envelope was written (`inbox.written`), the turn had not ended, and the engine's process group was killed with SIGKILL
        - `session.crashed { in_turn: true, signal: 9 }` follows; a kill that found the turn ended is retried, never counted

    Raises:
        - pytest.fail.Exception when no kill lands in a turn within `KILL_TRIES` tries
    """
    persona_id = row[ "persona_id" ]
    for _ in range( KILL_TRIES ):
        start      = len( read_envelopes( get_log_directory( row ) ) )
        message_id = send( persona_id, LONG_TURN )[ "message_id" ]
        wait_for( lambda: any( envelope[ "data" ][ "notification_id" ] == message_id for envelope in read_after( row, start, "inbox.written" ) ),
                  WRITTEN_SECONDS, "the long turn was not written" )
        process_id = read_row( persona_id )[ "process_id" ]
        if has_turn_ended( row, start ) or process_id is None: continue
        with contextlib.suppress( ProcessLookupError ): os.killpg( process_id, signal.SIGKILL )
        wait_for( lambda: read_after( row, start, "session.crashed" ) or has_turn_ended( row, start ), CRASH_SECONDS, "neither a crash nor a result followed the kill" )
        crashed = read_after( row, start, "session.crashed" )
        if not crashed: continue                                                   # the turn ended first: retried, not counted
        assert crashed[ 0 ][ "data" ][ "in_turn" ] is True and crashed[ 0 ][ "data" ][ "signal" ] == 9, crashed[ 0 ][ "data" ]
        return message_id, crashed[ 0 ][ "data" ]
    pytest.fail( f"no kill landed in a turn in {KILL_TRIES} tries" )


def stop_unit():
    """Ensures: the kernel's unit is stopped or the stop failed; returns the command's result."""
    return run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=STOP_SECONDS )


def start_unit():
    """Ensures: the unit is started and answers, else AssertionError with the journal's tail."""
    run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
    assert wait_for_kernel( START_SECONDS ), f"no kernel answers after the start: {read_journal_tail( get_journal_mark(), 30 )}"


@contextlib.contextmanager
def run_kernel_under_its_unit( tmp_path, record, record_file ):
    """
    Run the kernel's unit on the test account's copy, and take it all away afterwards.

    Requires:
        - no `lupin-kernel.service` installed or known to the user manager, no kernel answering on the socket, no persona scope
        - record is a dict the run's readings go into; the body puts each persona it spawns into `spawned`

    Ensures:
        - yields `kernel_log`, the home the engines run under, and the empty list `spawned`
        - in `finally`: the personas dismissed and their scopes stopped, the unit stopped, removed and reset, the user manager
          reloaded, a `jobs.json` this wrote removed; record is written to `record_file` under tmp_path and printed
        - after a body that did not raise: no scope and no open row is left, and lupin's checkout is as it was

    Raises:
        - AssertionError for a precondition, a failure of the harness, or a host left changed
    """
    email, _ = read_test_account()
    wait_for_health()
    assert not UNIT_FILE.exists(), f"{UNIT_FILE} is already installed: this test never installs over a unit"
    loaded = run_user_systemctl( "show", UNIT_NAME, "-p", "LoadState", "-p", "ActiveState", "--value", check=False ).stdout.split()
    assert loaded[ :2 ] in ( [ "not-found", "inactive" ], [] ), f"{UNIT_NAME} is known to the user manager: {loaded}"
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    assert not list_persona_scopes(), f"persona scopes are left from an earlier run: {list_persona_scopes()}; stop them before this test"

    work                                  = tmp_path / f"copy-{secrets.token_hex( 3 )}"      # a rerun clones into a folder of its own
    built                                 = build_test_account_root( work, email )
    environment                           = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment[ "LUPIN_ROOT" ]           = built[ "environment" ][ "LUPIN_ROOT" ]
    checkout_before                       = read_checkout_state( LUPIN_CHECKOUT )
    held_env, jobs_written, home, spawned = os.environ.get( SOCKET_VARIABLE ), None, None, []
    try:
        home             = run_home_probe( environment, record )
        record[ "home" ] = home or str( ACCOUNT_HOME )
        kernel_directory = Path( home or ACCOUNT_HOME ) / ".lupin" / "kernel"
        if home is None:
            if not ( kernel_directory / "jobs.json" ).exists(): jobs_written = write_fresh_jobs( kernel_directory )
        else:
            os.environ[ SOCKET_VARIABLE ] = str( kernel_directory / "kernel.sock" )
        install_unit( environment, home )
        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        assert wait_for_kernel( RECORD_SECONDS ), f"no kernel answers after the unit's start: {read_journal_tail( get_journal_mark(), 20 )}"
        yield types.SimpleNamespace( kernel_log=kernel_directory / "log", home=Path( home or ACCOUNT_HOME ), spawned=spawned )
    finally:
        if spawned and wait_for_kernel( 1 ): record.setdefault( "dismissal_in_cleanup", dismiss_personas( spawned ) )
        stop_unit()
        for persona_id in spawned: subprocess.run( [ "systemctl", "--user", "stop", f"lupin-persona-{persona_id}.scope" ], capture_output=True, timeout=60 )
        if UNIT_FILE.exists(): UNIT_FILE.unlink()
        run_user_systemctl( "daemon-reload", check=False )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        if jobs_written and os.path.exists( jobs_written ): os.unlink( jobs_written )
        if home: shutil.rmtree( home, ignore_errors=True )
        if held_env is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                os.environ[ SOCKET_VARIABLE ] = held_env
        record[ "scopes_left" ] = list_persona_scopes()
        ( tmp_path / record_file ).write_text( json.dumps( record, indent=2, default=str ), encoding="utf-8" )
        print( f"\nUnit run's record ({tmp_path / record_file}):\n" + json.dumps( record, indent=2, default=str ) )
    assert not UNIT_FILE.exists()
    assert not record[ "scopes_left" ], f"persona scopes left after the run: {record[ 'scopes_left' ]}"
    dismissal = record[ "dismissal" ] if "dismissal" in record else record.get( "dismissal_in_cleanup", {} )
    left_open = { key: state for key, state in dismissal.items() if state not in ( "closed", "unknown" ) }
    assert not left_open, f"rows not closed after the run, left for the next start to resume: {left_open}"
    change = describe_state_change( checkout_before, read_checkout_state( LUPIN_CHECKOUT ) )
    assert not change, f"the run changed {LUPIN_CHECKOUT}:\n{change}"
