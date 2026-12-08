"""
Lifecycle-3 on the test VM: a plain stop of the unit with one busy real engine.

Then a start, and the persona's return on its next message.

Marked `testvm` and deselected by default. Run it alone through `bash -ic`, so the test account's variables load.
Port 8000 must be serving and `agy` signed in. The test VM runs one kernel per host, so no other test VM test runs meanwhile.

The harness is Lifecycle-2's (`test_restart_testvm.py`): the same installer, home probe, clauses and clean-up.
This run is the drained one: the busy turn is the real engine's long reply, which finishes inside the drain.
The clauses of the persona's return (the `restarted` block, `session.resumed`) are built: a clause the kernel misses raises `ClauseFailed`.
The clause that reads the two cards as Lupin stored them is not here: nothing yet reads a card back from port 8000.

The second run is the cut one (row 290, decision 3): the held turn of a stand-in engine is cut at the setting's 180 seconds.
For it alone the test adds a search path line to the rendered unit, after the installer's, with a folder of its own in front.
That folder's `agy` hands a persona's launch to the scripted engine and every other call to the real `agy`.
The drained run keeps the installer's search path line untouched, as row 284 ruled.

Port 8000 is never restarted by this test, and nothing writes under lupin's checkout.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from uhw_kernel.kernel_clock import get_now
from uhw_kernel.tests.lupin_clone import describe_state_change, read_checkout_state
from uhw_kernel.tests.signed_in_client import SOCKET_VARIABLE, build_test_account_root, read_test_account, wait_for_health
from uhw_kernel.tests.start_support import LUPIN_CHECKOUT
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, run_command, spawn_the_chief_of_staff
from uhw_kernel.tests.test_restart_testvm import ( ACCOUNT_HOME, BUSY_PROMPT, PRESENT_PROMPT, RECORD_SECONDS, START_SECONDS, TURN_SECONDS,
                                                   Clauses, dismiss_personas, find_records_since,
                                                   get_journal_mark, get_present_seconds, install_unit, list_persona_scopes,
                                                   read_journal_tail, read_unit_properties, run_home_probe, wait_for_kernel, wait_for_records,
                                                   wait_until_busy, write_fresh_jobs )
from uhw_kernel.tests.test_stop_testvm import LOG_ZONE, PACKAGE_FOLDER, UNIT_FILE, UNIT_NAME, run_user_systemctl

pytestmark = pytest.mark.testvm

STOP_SECONDS   = 240                     # past the unit's `TimeoutStopSec=230`
PROBE_FILE     = "lifecycle-3-record.json"
RESTARTED_HEAD = re.compile( r"^\[kernel \d\d:\d\d:\d\d restarted\]", re.MULTILINE )   # an envelope of two messages opens with its `[inbox:` count line
CUT_PROBE_FILE  = "lifecycle-3-cut-record.json"
CUT_PROMPT      = "hold-tool"            # the scripted engine opens a tool step and holds the turn
DRAIN_SECONDS   = 180                    # `kernel stop drain seconds` as the settings carry it
UNIT_STOP_LIMIT = 230                    # the unit's `TimeoutStopSec`
PATH_PREFIX     = "Environment=PATH="
SCRIPTED_ENGINE = PACKAGE_FOLDER / "tests" / "fakes" / "scripted_engine.py"


def judge_stop( kernel_log, busy, stop_began, record, clauses ):
    """
    Judge the clauses of the plain stop.

    Requires:
        - `systemctl --user stop` has returned; busy is the busy persona's row

    Ensures:
        - each clause of the stop is checked into clauses; record[ "stop" ] holds what was read

    Raises:
        - nothing
    """
    seen = {}
    seen[ "kernel_stopping" ] = [ envelope[ "data" ] for envelope in find_records_since( kernel_log, "kernel.stopping", stop_began ) ]
    seen[ "kernel_stopped" ]  = [ envelope[ "data" ] for envelope in find_records_since( kernel_log, "kernel.stopped", stop_began ) ]
    clauses.check( "the kernel writes kernel.stopping { reason: stop, busy: 1 }",
                   any( data.get( "reason" ) == "stop" and data.get( "busy" ) == 1 for data in seen[ "kernel_stopping" ] ), seen[ "kernel_stopping" ] )
    stopped = seen[ "kernel_stopped" ][ -1 ] if seen[ "kernel_stopped" ] else {}
    clauses.check( "the kernel writes kernel.stopped { drained: 1, cut: 0, killed: 0 }",
                   ( stopped.get( "drained" ), stopped.get( "cut" ), stopped.get( "killed" ) ) == ( 1, 0, 0 ), stopped )
    clauses.check( "kernel.stopped's duration_ms is the stop's own, inside the unit's 230 seconds",
                   isinstance( stopped.get( "duration_ms" ), int ) and stopped[ "duration_ms" ] < 230_000, stopped.get( "duration_ms" ) )
    results = [ envelope for envelope in find_records_since( Path( busy[ "log_dir" ] ), "engine.frame", stop_began )
                if envelope[ "data" ].get( "event_kind" ) == "result" ]
    seen[ "busy_results" ] = len( results )
    clauses.check( "the busy turn's result arrives inside the drain", len( results ) == 1, len( results ) )
    seen[ "unit" ] = read_unit_properties()
    clauses.check( "the unit's stop does not time out: Result=success", seen[ "unit" ].get( "Result" ) == "success", seen[ "unit" ] )
    row = read_stored_row( kernel_log.parent, busy[ "persona_id" ] )
    seen[ "row" ] = { key: row.get( key ) for key in ( "state", "process_id", "stopped_at", "stopped_in_turn", "conversation_id" ) }
    clauses.check( "the busy row is idle, with no process, a stop time and stopped_in_turn false",
                   row.get( "state" ) == "idle" and row.get( "process_id" ) is None and row.get( "stopped_at" ) is not None
                   and row.get( "stopped_in_turn" ) is False, seen[ "row" ] )
    record[ "stop" ] = seen


def read_stored_row( kernel_directory, persona_id ):
    """
    Read one row from `registry.json` as the stopped kernel left it.

    Ensures:
        - returns the row's fields, or {} when the file or the row is absent

    Raises:
        - nothing
    """
    path = Path( kernel_directory ) / "registry.json"
    if not path.exists(): return {}
    document = json.loads( path.read_text( encoding="utf-8" ) )
    rows     = document.get( "rows", document )
    if isinstance( rows, list ): rows = { row.get( "persona_id" ): row for row in rows }
    return rows.get( persona_id, {} )


def judge_return( kernel_log, busy, start_began, record, clauses ):
    """
    Judge the start after the plain stop and the persona's return on its next message.

    Ensures:
        - each clause is checked into clauses; record[ "return" ] holds what was read

    Raises:
        - nothing
    """
    seen    = {}
    started = wait_for_records( kernel_log, "kernel.started", start_began, START_SECONDS )
    data    = started[ -1 ][ "data" ] if started else {}
    seen[ "kernel_started" ] = { key: data.get( key ) for key in ( "previous_run", "resume_pending", "reattached" ) }
    clauses.check( "kernel.started carries previous_run { reason: stop }", ( data.get( "previous_run" ) or {} ).get( "reason" ) == "stop", data.get( "previous_run" ) )
    clauses.check( "kernel.started carries resume_pending: 1", data.get( "resume_pending" ) == 1, seen[ "kernel_started" ] )
    sent_at = get_present_seconds()
    code, _, err = run_command( "persona", "send", busy[ "persona_id" ], PRESENT_PROMPT, "--json" )
    seen[ "send" ] = { "exit": code, "stderr": err.strip()[ -300: ] }
    directory = Path( busy[ "log_dir" ] )
    posted    = wait_for_records( directory, "voice.posted", sent_at, TURN_SECONDS )
    resumed   = [ envelope[ "data" ] for envelope in find_records_since( directory, "session.resumed", sent_at ) ]
    seen[ "resumed" ], seen[ "posted" ] = resumed, bool( posted )
    clauses.check( "the persona writes session.resumed { reason: kernel_restart } (G3)",
                   any( entry.get( "reason" ) == "kernel_restart" for entry in resumed ), resumed )
    clauses.check( "the resumed persona keeps its conversation (G3)",
                   any( entry.get( "conversation_id" ) == record[ "stop" ][ "row" ][ "conversation_id" ] for entry in resumed ), resumed )
    stdin = [ envelope for envelope in read_envelopes( directory ) if envelope[ "kind" ] == "engine.stdin" and envelope[ "timestamp" ] >= started[ -1 ][ "timestamp" ] ] if started else []
    first = stdin[ 0 ][ "data" ][ "raw" ][ "message" ][ "content" ] if stdin else ""
    first = first if isinstance( first, str ) else json.dumps( first )
    seen[ "first_envelope_head" ] = first[ :200 ]
    clauses.check( "the first envelope after the start opens with the [kernel HH:MM:SS restarted] block (G3)", bool( RESTARTED_HEAD.search( first ) ) and first.find( "restarted]" ) < first.find( PRESENT_PROMPT ), first[ :200 ] )
    clauses.check( "the persona answers after the start", bool( posted ), seen[ "send" ] )
    record[ "return" ] = seen


def test_lifecycle_3_a_plain_stop_of_the_unit_drains_a_busy_real_engine_and_the_persona_returns_after_the_start( tmp_path ):
    """
    Lifecycle-3 (kernel lifecycle spec, line 553), its drained run.

    Requires:
        - no `lupin-kernel.service` installed or known to the user manager, no kernel answering on the socket, no persona scope
        - the test account's variables set (through `bash -ic`), port 8000 serving, `agy` signed in

    Ensures:
        - one busy persona on the real engine; `systemctl --user stop lupin-kernel` mid-turn; the stop's clauses checked
        - `systemctl --user start lupin-kernel` and a message; the start's and the return's clauses checked
        - in `finally`: the persona dismissed and its scope stopped, the unit stopped, removed and reset, the user manager reloaded,
          a `jobs.json` the test wrote removed; lupin's checkout has the status and worktrees it had
        - what was read is in `lifecycle-3-record.json` under tmp_path, printed

    Raises:
        - ClauseFailed naming every clause the kernel as built does not meet
        - AssertionError for a precondition or a failure of the harness
    """
    email, _ = read_test_account()
    wait_for_health()
    assert not UNIT_FILE.exists(), f"{UNIT_FILE} is already installed: this test never installs over a unit"
    loaded = run_user_systemctl( "show", UNIT_NAME, "-p", "LoadState", "-p", "ActiveState", "--value", check=False ).stdout.split()
    assert loaded[ :2 ] in ( [ "not-found", "inactive" ], [] ), f"{UNIT_NAME} is known to the user manager: {loaded}"
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    assert not list_persona_scopes(), f"persona scopes are left from an earlier run: {list_persona_scopes()}; stop them before this test"

    record      = { "began": get_now( LOG_ZONE ).isoformat() }
    clauses     = Clauses( record )
    built       = build_test_account_root( tmp_path / "copy", email )
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment[ "LUPIN_ROOT" ] = built[ "environment" ][ "LUPIN_ROOT" ]
    checkout_before = read_checkout_state( LUPIN_CHECKOUT )
    held_env, jobs_written, home, spawned = os.environ.get( SOCKET_VARIABLE ), None, None, []
    try:
        home = run_home_probe( environment, record )
        record[ "home" ] = home or str( ACCOUNT_HOME )
        kernel_directory = Path( home or ACCOUNT_HOME ) / ".lupin" / "kernel"
        kernel_log       = kernel_directory / "log"
        if home is None:
            if not ( kernel_directory / "jobs.json" ).exists(): jobs_written = write_fresh_jobs( kernel_directory )
        else:
            os.environ[ SOCKET_VARIABLE ] = str( kernel_directory / "kernel.sock" )
        install_unit( environment, home )
        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        assert wait_for_kernel( RECORD_SECONDS ), f"no kernel answers after the unit's start: {read_journal_tail( get_journal_mark(), 20 )}"
        busy = spawn_the_chief_of_staff()
        spawned.append( busy[ "persona_id" ] )
        record[ "persona" ] = busy[ "persona_id" ]

        sent_at = get_present_seconds()
        code, _, err = run_command( "persona", "send", busy[ "persona_id" ], BUSY_PROMPT, "--json" )
        assert code == 0, err
        assert wait_until_busy( busy, sent_at ), "the busy persona wrote no frame before the stop"

        stop_began = get_present_seconds()
        began      = time.monotonic()
        stopped    = run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=STOP_SECONDS )
        record[ "stop_command" ] = { "exit": stopped.returncode, "stderr": stopped.stderr.strip()[ -500: ], "seconds": round( time.monotonic() - began, 1 ) }
        judge_stop( kernel_log, busy, stop_began, record, clauses )

        start_began = get_present_seconds()
        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        assert wait_for_kernel( START_SECONDS ), f"no kernel answers after the start: {read_journal_tail( get_journal_mark(), 30 )}"
        judge_return( kernel_log, busy, start_began, record, clauses )
        record[ "dismissal" ] = dismiss_personas( spawned )
    finally:
        if spawned and wait_for_kernel( 1 ): record.setdefault( "dismissal_in_cleanup", dismiss_personas( spawned ) )
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=STOP_SECONDS )
        for persona_id in spawned: subprocess.run( [ "systemctl", "--user", "stop", f"lupin-persona-{persona_id}.scope" ], capture_output=True, timeout=60 )
        if UNIT_FILE.exists(): UNIT_FILE.unlink()
        run_user_systemctl( "daemon-reload", check=False )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        if jobs_written and os.path.exists( jobs_written ): os.unlink( jobs_written )
        if home: shutil.rmtree( home, ignore_errors=True )
        if held_env is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                os.environ[ SOCKET_VARIABLE ] = held_env
        record[ "scopes_left" ] = list_persona_scopes()
        ( tmp_path / PROBE_FILE ).write_text( json.dumps( record, indent=2, default=str ), encoding="utf-8" )
        print( f"\nLifecycle-3 record ({tmp_path / PROBE_FILE}):\n" + json.dumps( record, indent=2, default=str ) )
    assert not UNIT_FILE.exists()
    assert not record[ "scopes_left" ], f"persona scopes left after the run: {record[ 'scopes_left' ]}"
    dismissal = record[ "dismissal" ] if "dismissal" in record else record.get( "dismissal_in_cleanup", {} )
    left_open = { key: state for key, state in dismissal.items() if state not in ( "closed", "unknown" ) }
    assert not left_open, f"rows not closed after the run, left for the next start to resume: {left_open}"
    change = describe_state_change( checkout_before, read_checkout_state( LUPIN_CHECKOUT ) )
    assert not change, f"the run changed {LUPIN_CHECKOUT}:\n{change}"
    clauses.raise_failed()


def find_real_engine( unit_text ):
    """
    Find the real `agy` on the installer's search path line, `%h` read as the account's home.

    Requires:
        - unit_text is the unit the installer rendered, holding one `Environment=PATH=` line

    Ensures:
        - returns the full path of the first `agy` on that line

    Raises:
        - AssertionError when the line is missing or names no `agy`
    """
    lines = [ line for line in unit_text.splitlines() if line.startswith( PATH_PREFIX ) ]
    assert len( lines ) == 1, f"the rendered unit holds {len( lines )} search path lines"
    found = shutil.which( "agy", path=lines[ 0 ][ len( PATH_PREFIX ): ].replace( "%h", str( ACCOUNT_HOME ) ) )
    assert found, f"no agy on the installer's search path line: {lines[ 0 ]}"
    return found


def write_engine_wrapper( folder, real_engine ):
    """
    Write the cut run's `agy`, a short shell script that chooses the engine.

    A persona's launch goes to the scripted engine, every other call to the real `agy`.

    Requires:
        - folder exists; real_engine is the full path of the real `agy`

    Ensures:
        - folder holds one executable shell script named `agy`
        - a call carrying `--input-format stream-json` runs the scripted engine with `SCRIPT_IGNORE_SIGINT=1`
        - every other call runs the real `agy` with its arguments unchanged
        - returns the script's path

    Raises:
        - OSError when the script cannot be written
    """
    wrapper = Path( folder ) / "agy"
    wrapper.write_text( "#!/bin/sh\n"
                        "# Lifecycle-3's cut run: a persona's launch goes to the scripted engine, every other call to the real agy.\n"
                        "case \" $* \" in\n"
                        f"    *\" --input-format stream-json \"*) SCRIPT_IGNORE_SIGINT=1 exec \"{sys.executable}\" \"{SCRIPTED_ENGINE}\" \"$@\" ;;\n"
                        "esac\n"
                        f"exec \"{real_engine}\" \"$@\"\n", encoding="utf-8" )
    wrapper.chmod( 0o755 )
    return wrapper


def add_test_search_path( unit_text, folder ):
    """
    Add the cut run's search path line after the installer's.

    The line is the same path with the test's folder in front.

    systemd takes the later of two settings of one variable, and a scope inherits the caller's environment.

    Requires:
        - unit_text holds one `Environment=PATH=` line, the installer's

    Ensures:
        - returns unit_text with one line added after the installer's line, `Environment=PATH=<folder>:<the installer's path>`
        - the installer's line is unchanged

    Raises:
        - AssertionError when the installer's line is not there exactly once
    """
    lines = unit_text.splitlines( keepends=True )
    found = [ index for index, line in enumerate( lines ) if line.startswith( PATH_PREFIX ) ]
    assert len( found ) == 1, f"the rendered unit holds {len( found )} search path lines"
    installed = lines[ found[ 0 ] ].rstrip( "\n" )
    lines.insert( found[ 0 ] + 1, f"{PATH_PREFIX}{folder}:{installed[ len( PATH_PREFIX ): ]}\n" )
    return "".join( lines )


def judge_cut_stop( kernel_log, busy, spawned_at, stop_began, record, clauses ):
    """
    Judge the clauses of the cut run's stop.

    Requires:
        - `systemctl --user stop` has returned; busy is the held persona's row

    Ensures:
        - each clause of the cut stop is checked into clauses; record[ "stop" ] holds what was read

    Raises:
        - nothing
    """
    seen = {}
    seen[ "kernel_stopping" ] = [ envelope[ "data" ] for envelope in find_records_since( kernel_log, "kernel.stopping", stop_began ) ]
    seen[ "kernel_stopped" ]  = [ envelope[ "data" ] for envelope in find_records_since( kernel_log, "kernel.stopped", stop_began ) ]
    clauses.check( "the kernel writes kernel.stopping { reason: stop, busy: 1 }",
                   any( data.get( "reason" ) == "stop" and data.get( "busy" ) == 1 for data in seen[ "kernel_stopping" ] ), seen[ "kernel_stopping" ] )
    stopped = seen[ "kernel_stopped" ][ -1 ] if seen[ "kernel_stopped" ] else {}
    clauses.check( "the kernel writes kernel.stopped { drained: 0, cut: 1, killed: 0 }",
                   ( stopped.get( "drained" ), stopped.get( "cut" ), stopped.get( "killed" ) ) == ( 0, 1, 0 ), stopped )
    clauses.check( f"the held turn is cut at the setting's {DRAIN_SECONDS} seconds, inside the unit's {UNIT_STOP_LIMIT}",
                   isinstance( stopped.get( "duration_ms" ), int ) and DRAIN_SECONDS * 1000 <= stopped[ "duration_ms" ] < UNIT_STOP_LIMIT * 1000,
                   stopped.get( "duration_ms" ) )
    seen[ "unit" ] = read_unit_properties()
    clauses.check( "the unit's stop does not time out: Result=success", seen[ "unit" ].get( "Result" ) == "success", seen[ "unit" ] )
    directory = Path( busy[ "log_dir" ] )
    seen[ "model_reports" ] = [ envelope[ "data" ] for envelope in find_records_since( directory, "session.model_reported", spawned_at ) ]
    clauses.check( "the stand-in makes no model report", not seen[ "model_reports" ], seen[ "model_reports" ] )
    gate_kinds = sorted( { envelope[ "kind" ] for envelope in read_envelopes( directory ) if envelope[ "kind" ].startswith( "gate." ) } )
    seen[ "gate_calls" ] = [ kind for kind in gate_kinds for _ in find_records_since( directory, kind, spawned_at ) ]
    clauses.check( "the stand-in makes no tool-gate call", not seen[ "gate_calls" ], seen[ "gate_calls" ] )
    record[ "stop" ] = seen


def dismiss_after_the_stop( persona_ids ):
    """
    Start the unit again if no kernel answers, then dismiss each persona.

    No row is then left for the next start to resume. The start marks a stopped persona's row `resume_pending` and wakes it only on a message, so the engine is not launched again.

    Requires:
        - the unit is installed, or a kernel already answers on the socket

    Ensures:
        - returns { persona_id: final state } from `dismiss_personas`, or { "error": sentence } when no kernel answers after the start

    Raises:
        - nothing
    """
    if not wait_for_kernel( 1 ):
        started = run_user_systemctl( "start", UNIT_NAME, check=False, timeout=START_SECONDS )
        if started.returncode != 0 or not wait_for_kernel( START_SECONDS ):
            return { "error": f"no kernel answers after the start (exit {started.returncode}): {started.stderr.strip()[ -300: ]}" }
    return dismiss_personas( persona_ids )


def test_lifecycle_3_a_plain_stop_of_the_unit_cuts_a_held_turn_at_the_drain_setting( tmp_path ):
    """
    Lifecycle-3 (kernel lifecycle spec, line 553), its cut run (row 290, decision 3).

    Requires:
        - no `lupin-kernel.service` installed or known to the user manager, no kernel answering on the socket, no persona scope
        - the test account's variables set (through `bash -ic`), port 8000 serving, `agy` signed in

    Ensures:
        - the unit is the installer's, with one search path line added after its own: the test's folder first
        - one persona on the scripted engine holds a turn; `systemctl --user stop lupin-kernel`; the cut stop's clauses checked
        - then `systemctl --user start lupin-kernel` and the persona dismissed, so its row is closed and no later start resumes it
        - in `finally`: when the run stopped before that dismissal, the unit started again and the persona dismissed;
          then the clean-up of the drained run, and the test's folder removed with tmp_path
        - what was read is in `lifecycle-3-cut-record.json` under tmp_path, printed

    Raises:
        - ClauseFailed naming every clause the kernel as built does not meet
        - AssertionError for a precondition or a failure of the harness
    """
    email, _ = read_test_account()
    wait_for_health()
    assert SCRIPTED_ENGINE.exists(), f"no scripted engine at {SCRIPTED_ENGINE}"
    assert not UNIT_FILE.exists(), f"{UNIT_FILE} is already installed: this test never installs over a unit"
    loaded = run_user_systemctl( "show", UNIT_NAME, "-p", "LoadState", "-p", "ActiveState", "--value", check=False ).stdout.split()
    assert loaded[ :2 ] in ( [ "not-found", "inactive" ], [] ), f"{UNIT_NAME} is known to the user manager: {loaded}"
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    assert not list_persona_scopes(), f"persona scopes are left from an earlier run: {list_persona_scopes()}; stop them before this test"

    record      = { "began": get_now( LOG_ZONE ).isoformat(), "run": "cut" }
    clauses     = Clauses( record )
    built       = build_test_account_root( tmp_path / "copy", email )
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment[ "LUPIN_ROOT" ] = built[ "environment" ][ "LUPIN_ROOT" ]
    checkout_before = read_checkout_state( LUPIN_CHECKOUT )
    held_env, jobs_written, home, spawned = os.environ.get( SOCKET_VARIABLE ), None, None, []
    try:
        home = run_home_probe( environment, record )
        record[ "home" ] = home or str( ACCOUNT_HOME )
        kernel_directory = Path( home or ACCOUNT_HOME ) / ".lupin" / "kernel"
        kernel_log       = kernel_directory / "log"
        if home is None:
            if not ( kernel_directory / "jobs.json" ).exists(): jobs_written = write_fresh_jobs( kernel_directory )
        else:
            os.environ[ SOCKET_VARIABLE ] = str( kernel_directory / "kernel.sock" )
        install_unit( environment, home )
        folder = tmp_path / "engine-path"
        folder.mkdir()
        unit_text = UNIT_FILE.read_text( encoding="utf-8" )
        record[ "wrapper" ] = { "real_engine": find_real_engine( unit_text ), "folder": str( folder ) }
        write_engine_wrapper( folder, record[ "wrapper" ][ "real_engine" ] )
        UNIT_FILE.write_text( add_test_search_path( unit_text, folder ), encoding="utf-8" )
        run_user_systemctl( "daemon-reload" )
        record[ "wrapper" ][ "path_lines" ] = [ line for line in UNIT_FILE.read_text( encoding="utf-8" ).splitlines() if line.startswith( PATH_PREFIX ) ]
        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        assert wait_for_kernel( RECORD_SECONDS ), f"no kernel answers after the unit's start: {read_journal_tail( get_journal_mark(), 20 )}"
        spawned_at = get_present_seconds()
        busy = spawn_the_chief_of_staff()
        spawned.append( busy[ "persona_id" ] )
        record[ "persona" ] = busy[ "persona_id" ]

        sent_at = get_present_seconds()
        code, _, err = run_command( "persona", "send", busy[ "persona_id" ], CUT_PROMPT, "--json" )
        assert code == 0, err
        assert wait_until_busy( busy, sent_at ), "the held persona wrote no frame before the stop"

        stop_began = get_present_seconds()
        began      = time.monotonic()
        stopped    = run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=STOP_SECONDS )
        record[ "stop_command" ] = { "exit": stopped.returncode, "stderr": stopped.stderr.strip()[ -500: ], "seconds": round( time.monotonic() - began, 1 ) }
        judge_cut_stop( kernel_log, busy, spawned_at, stop_began, record, clauses )
        record[ "dismissal" ] = dismiss_after_the_stop( spawned )
    finally:
        if spawned and "dismissal" not in record:
            try:
                record[ "dismissal_in_cleanup" ] = dismiss_after_the_stop( spawned )
            except Exception as error:   # the clean-up goes on: the unit, scopes and folders are still removed
                record[ "dismissal_in_cleanup" ] = { "error": repr( error ) }
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=STOP_SECONDS )
        for persona_id in spawned: subprocess.run( [ "systemctl", "--user", "stop", f"lupin-persona-{persona_id}.scope" ], capture_output=True, timeout=60 )
        if UNIT_FILE.exists(): UNIT_FILE.unlink()
        run_user_systemctl( "daemon-reload", check=False )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        if jobs_written and os.path.exists( jobs_written ): os.unlink( jobs_written )
        if home: shutil.rmtree( home, ignore_errors=True )
        if held_env is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                os.environ[ SOCKET_VARIABLE ] = held_env
        record[ "scopes_left" ] = list_persona_scopes()
        ( tmp_path / CUT_PROBE_FILE ).write_text( json.dumps( record, indent=2, default=str ), encoding="utf-8" )
        print( f"\nLifecycle-3 cut record ({tmp_path / CUT_PROBE_FILE}):\n" + json.dumps( record, indent=2, default=str ) )
    assert not UNIT_FILE.exists()
    assert not record[ "scopes_left" ], f"persona scopes left after the run: {record[ 'scopes_left' ]}"
    change = describe_state_change( checkout_before, read_checkout_state( LUPIN_CHECKOUT ) )
    assert not change, f"the run changed {LUPIN_CHECKOUT}:\n{change}"
    clauses.raise_failed()
