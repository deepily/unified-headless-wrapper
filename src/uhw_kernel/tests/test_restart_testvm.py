"""
Lifecycle-2 on the test VM: a unit restart with one idle and one busy real engine.

Marked `testvm` and deselected by default. Run it alone through `bash -ic`, so the test account's variables load.
Port 8000 must be serving and `agy` signed in. The test VM runs one kernel per host, so no other test VM test runs meanwhile.

Open decision 11 was ruled a: this test is written and run before Section G changes the kernel.
Its first run is the probe of the descriptor store in the kernel's own shape (probes 1 and 2).
Probes 6, 9 and 10 run on the same unit. Every probe's answer is written to `lifecycle-2-probe.json` and printed.
A clause the kernel as built does not meet is a finding for Section G, and raises `ClauseFailed`.
A failure of the harness itself raises a plain AssertionError.
The unit as the installer renders it names its own search path (row 284), so the test adds no search path line.
The strict expected-failure mark that waited on that line is gone.

Open decision 4 was ruled a, with its fallback. The test installs `lupin-kernel.service` by its real name through the installer.
The installer runs with `LUPIN_ROOT` naming a local clone of lupin's checkout (open decision 12).
The test refuses to run when a unit, a kernel or a persona scope is already there, and removes the unit at the end.
Its first step is probe 6: the unit rendered with a home of the test's own.
When the kernel does not take that home, the unit is rendered for the account's own home.
The test then writes `~/.lupin/kernel/jobs.json` with fresh times when it is absent (Rick's (ii)), and removes it at the end.
The test's personas are dismissed at its end and named in its probe record.

Port 8000 is never restarted by this test, and nothing writes under lupin's checkout.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from uhw_kernel.capacity import OOMD_ACTIVE_COMMAND
from uhw_kernel.jobs import read_last_run, write_last_run
from uhw_kernel.kernel_clock import get_now, read_seconds
from uhw_kernel.tests.contract_7_status import check_status_after_restart
from uhw_kernel.tests.lupin_clone import describe_state_change, read_checkout_state
from uhw_kernel.tests.signed_in_client import SOCKET_VARIABLE, build_test_account_root, read_test_account, wait_for_health
from uhw_kernel.tests.start_support import LUPIN_CHECKOUT
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, run_command, spawn_the_chief_of_staff
from uhw_kernel.tests.test_outbound_testvm import read_result_text
from uhw_kernel.tests.test_stop_testvm import INSTALLER, LOG_ZONE, UNIT_FILE, UNIT_NAME, run_user_systemctl
from uhw_kernel.tests.project_paths import get_tests_root

pytestmark = pytest.mark.testvm

ACCOUNT_HOME     = Path( os.path.expanduser( "~" ) )
JOB_NAMES        = ( "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" )
START_SECONDS    = 240
RECORD_SECONDS   = 60
TURN_SECONDS     = 300
BUSY_SECONDS     = 120
SPAWN_SECONDS    = 90
CLOSE_SECONDS    = 120
SETTLE_SECONDS   = 12                    # past the unit's `RestartSec=5`, so that a start systemd would make has been made
BURST_STARTS     = 7                     # one more than `StartLimitBurst=5` allows, and one spare
LIMITS_IN_FORCE  = { "StartLimitIntervalUSec": "5min", "StartLimitBurst": "5" }   # both lines under `[Unit]`, where systemd 249 reads them (row 284, item 2)
PROBE_FILE       = "lifecycle-2-probe.json"
UNIT_PROPERTIES  = ( "ActiveState", "SubState", "Result", "ExecMainStatus", "ExecMainCode", "NRestarts", "MainPID" )

BUSY_PROMPT      = ( "Use no tool and write no document block. Reply in plain text only: write an essay of at least 1500 words on the "
                     "history of the printing press, in many plain paragraphs, and end with one spoken sentence saying the essay is done." )
PRESENT_PROMPT   = "Reply with one short spoken sentence saying you are here, and nothing else. Use no tool."


class ClauseFailed( AssertionError ):
    """A clause of Lifecycle-2 the kernel as built does not meet: a finding, not a harness fault."""


def get_present_seconds():
    """
    Return the present instant as epoch seconds, to compare with a log line's time.

    Ensures:
        - returns the kernel clock's present instant

    Raises:
        - nothing
    """
    return get_now( LOG_ZONE ).timestamp()


def find_records_since( log_directory, kind, since ):
    """
    Return the envelopes of `kind` in a log folder stamped at or after `since`, oldest first.

    Requires:
        - log_directory is a folder of `.jsonl` segments, or absent

    Ensures:
        - returns [] when the folder is absent
        - reads each line's time as the instant it names, whatever its offset

    Raises:
        - nothing
    """
    if not Path( log_directory ).is_dir(): return []
    return [ envelope for envelope in read_envelopes( log_directory )
             if envelope[ "kind" ] == kind and read_seconds( envelope[ "timestamp" ], LOG_ZONE ) >= since ]


def wait_for_records( log_directory, kind, since, seconds, count=1 ):
    """
    Poll a log folder until `count` envelopes of `kind` since `since` exist, or time runs out.

    Ensures:
        - returns the envelopes found, possibly fewer than count when the time ran out

    Raises:
        - nothing
    """
    deadline = time.monotonic() + seconds
    while True:
        found = find_records_since( log_directory, kind, since )
        if len( found ) >= count or time.monotonic() > deadline: return found
        time.sleep( 1 )


def read_unit_properties():
    """
    Read the unit's state as systemd holds it.

    Ensures:
        - returns { property: value } for every name of UNIT_PROPERTIES

    Raises:
        - nothing
    """
    run = run_user_systemctl( "show", UNIT_NAME, *( f"--property={name}" for name in UNIT_PROPERTIES ), check=False )
    return dict( line.split( "=", 1 ) for line in run.stdout.splitlines() if "=" in line )


def read_journal_tail( since_text, lines=40 ):
    """
    Return the unit's journal lines since a time systemd's `--since` understands.

    Ensures:
        - returns at most `lines` of the last lines, as one string; empty when journalctl cannot be read

    Raises:
        - nothing
    """
    run = subprocess.run( [ "journalctl", "--user", "-u", UNIT_NAME, "--since", since_text, "--no-pager", "-o", "short-iso" ],
                          capture_output=True, text=True, timeout=60 )
    return "\n".join( run.stdout.splitlines()[ -lines: ] )


def get_journal_mark():
    """Ensures: the present local time as `journalctl --since` reads it, one second early."""
    return time.strftime( "%Y-%m-%d %H:%M:%S", time.localtime( time.time() - 1 ) )


def list_persona_scopes():
    """
    List the persona scopes the user manager holds, active or not.

    Ensures:
        - returns the unit names `lupin-persona-<id>.scope` that `systemctl --user list-units` names

    Raises:
        - nothing
    """
    run = run_user_systemctl( "list-units", "--all", "--no-legend", "--plain", "lupin-persona-*.scope", check=False )
    return [ line.split()[ 0 ] for line in run.stdout.splitlines() if line.strip() ]


def render_unit_lines( text, home=None ):
    """
    Add the test's own home line to a rendered unit (probe 6).

    The search path is the unit's own line (row 284), never the test's.

    Requires:
        - text is the unit the installer rendered, holding one `[Service]` line

    Ensures:
        - returns text with `Environment=HOME=<home>` added after `[Service]` when home is given
        - returns text unchanged when it is not

    Raises:
        - nothing
    """
    if home is None: return text
    return text.replace( "[Service]\n", f"[Service]\nEnvironment=HOME={home}\n", 1 )


def install_unit( environment, home=None ):
    """
    Render and install the unit through the installer, with an optional home.

    Requires:
        - environment holds `LUPIN_ROOT` naming the test's clone

    Ensures:
        - the unit file is the installer's rendering, its search path line as rendered, with the home line `render_unit_lines` adds
        - the user manager is reloaded

    Raises:
        - AssertionError when the installer refuses
    """
    installed = subprocess.run( [ "bash", str( INSTALLER ), "Lupin: Testing", sys.executable ], capture_output=True, text=True, env=environment, timeout=60 )
    assert installed.returncode == 0, installed.stderr
    UNIT_FILE.write_text( render_unit_lines( UNIT_FILE.read_text( encoding="utf-8" ), home ), encoding="utf-8" )
    run_user_systemctl( "daemon-reload" )


def check_rendered_unit_finds_engine( kernel_log, clauses, record ):
    """
    Start the unit as the installer renders it and read whether the kernel finds its engine.

    Requires:
        - the unit is installed as the installer rendered it, and stopped

    Ensures:
        - one clause: the start writes no `engine.login { state: lapsed }`; record[ "rendered_unit" ] holds what was read
        - the unit is stopped and reset

    Raises:
        - nothing
    """
    since = get_present_seconds()
    try:
        run_user_systemctl( "start", UNIT_NAME, check=False, timeout=START_SECONDS )
        started = wait_for_records( kernel_log, "kernel.started", since, RECORD_SECONDS )
        logins  = [ envelope[ "data" ] for envelope in find_records_since( kernel_log, "engine.login", since ) ]
        record[ "rendered_unit" ] = { "started": bool( started ), "engine_login": logins,
                                      "manager_path": run_user_systemctl( "show-environment", check=False ).stdout.count( ".local/bin" ) > 0 }
        clauses.check( "the kernel under the unit as the installer renders it finds its engine (no engine.login lapsed)",
                       bool( started ) and not any( login.get( "state" ) == "lapsed" for login in logins ), record[ "rendered_unit" ] )
    finally:
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )


def read_rows( document ):
    """Ensures: { persona_id: row } of a `lupin persona list --json` document."""
    return { row[ "persona_id" ]: row for row in document[ "rows" ] }


def list_personas():
    """
    List the kernel's rows through the command line.

    Ensures:
        - returns { persona_id: row }, or {} when no kernel answers

    Raises:
        - nothing
    """
    code, out, _ = run_command( "persona", "list", "--json" )
    return read_rows( json.loads( out ) ) if code == 0 else {}


def read_registry_ids( home ):
    """
    Read the persona ids of a home's registry file.

    Ensures:
        - returns the set of persona ids in `<home>/.lupin/kernel/registry.json`; empty when the file is absent

    Raises:
        - nothing
    """
    path = Path( home ) / ".lupin" / "kernel" / "registry.json"
    if not path.is_file(): return set()
    document = json.loads( path.read_text( encoding="utf-8" ) )
    rows     = document[ "rows" ] if isinstance( document, dict ) and "rows" in document else document
    return { row[ "persona_id" ] for row in ( rows.values() if isinstance( rows, dict ) else rows ) }


def wait_for_kernel( seconds ):
    """
    Wait until `lupin kernel status` answers.

    Ensures:
        - returns True once it answers, False when the time runs out

    Raises:
        - nothing
    """
    deadline = time.monotonic() + seconds
    while run_command( "kernel", "status" )[ 0 ] != 0:
        if time.monotonic() > deadline: return False
        time.sleep( 1 )
    return True


def read_status():
    """Ensures: the `lupin kernel status --json` document, or None when no kernel answers."""
    code, out, _ = run_command( "kernel", "status", "--json" )
    return json.loads( out ) if code == 0 else None


def read_disabled_job_names():
    """
    Read the names of the jobs switched off, from `lupin kernel jobs --json`.

    `/status` does not carry `enabled`, so the names come from `GET /jobs`.

    Ensures:
        - returns a frozenset of the names whose `enabled` is false; an empty one when no kernel answers

    Raises:
        - nothing
    """
    code, out, _ = run_command( "kernel", "jobs", "--json" )
    if code != 0: return frozenset()
    return frozenset( job[ "name" ] for job in json.loads( out )[ "jobs" ] if not job[ "enabled" ] )


def dismiss_personas( persona_ids ):
    """
    Dismiss each persona through the kernel and wait for its row to close.

    Ensures:
        - returns { persona_id: final state } for each, `unknown` when the kernel no longer lists it

    Raises:
        - nothing
    """
    for persona_id in persona_ids: run_command( "persona", "stop", persona_id, "--json" )
    deadline = time.monotonic() + CLOSE_SECONDS
    while True:
        rows   = list_personas()
        states = { persona_id: rows[ persona_id ][ "state" ] if persona_id in rows else "unknown" for persona_id in persona_ids }
        if all( state in ( "closed", "unknown" ) for state in states.values() ) or time.monotonic() > deadline: return states
        time.sleep( 1 )


def write_fresh_jobs( kernel_directory ):
    """
    Write `jobs.json` with every job run now, so nothing is due at the kernel's start.

    Requires:
        - kernel_directory holds no `jobs.json`

    Ensures:
        - returns the file's path; the file names the five jobs at the present time in the log zone

    Raises:
        - OSError when the file cannot be written
    """
    path = str( Path( kernel_directory ) / "jobs.json" )
    now  = get_now( LOG_ZONE )
    write_last_run( path, { name: now for name in JOB_NAMES }, LOG_ZONE )
    assert set( read_last_run( path, LOG_ZONE ) ) == set( JOB_NAMES )
    return path


class Clauses:
    """Collect the clauses of a run, each held or not, into the probe record."""

    def __init__( self, record ):
        """
        Requires:
            - record is the probe record dict; its `clauses` list is filled here

        Ensures:
            - self.failed is empty and record[ "clauses" ] exists
        """
        self.record = record
        self.failed = []
        record.setdefault( "clauses", [] )

    def check( self, name, held, detail ):
        """
        Record one clause.

        Ensures:
            - appends { name, held, detail } to the record; a clause not held is kept for `raise_failed`

        Raises:
            - nothing
        """
        self.record[ "clauses" ].append( { "name": name, "held": bool( held ), "detail": detail } )
        if not held: self.failed.append( f"{name}: {detail}" )

    def raise_failed( self ):
        """
        Raises:
            - ClauseFailed naming every clause not held, when there is one
        """
        if self.failed: raise ClauseFailed( "Lifecycle-2 clauses not held by the kernel as built:\n" + "\n".join( self.failed ) )


def run_home_probe( environment, record ):
    """
    Probe 6: start the unit on a home of the test's own and spawn one persona there.

    Requires:
        - no unit is installed; environment holds the clone's `LUPIN_ROOT`

    Ensures:
        - returns the test's home when the kernel under the unit took it (its `kernel.started` in that home, the spawned row idle
          in that home's registry and absent from the account's); returns None otherwise, removing that home
        - the unit is stopped, reset and left installed for the next rendering; record[ "probe_6" ] holds what was seen, and
          record[ "probe_10_exit_78_from_home" ] the unit's state after a refusal, when the start refused

    Raises:
        - AssertionError when the installer refuses
    """
    home      = tempfile.mkdtemp( prefix="uhw-home-" )            # short: the socket path must stay under 107 bytes
    socket    = Path( home ) / ".lupin" / "kernel" / "kernel.sock"
    held_env  = os.environ.get( SOCKET_VARIABLE )
    seen      = { "home": home }
    persona   = None
    account_before = read_registry_ids( ACCOUNT_HOME )
    try:
        install_unit( environment, home )
        since, mark = get_present_seconds(), get_journal_mark()
        started_run = run_user_systemctl( "start", UNIT_NAME, check=False, timeout=START_SECONDS )
        seen[ "start_exit" ] = started_run.returncode
        time.sleep( SETTLE_SECONDS )
        seen[ "unit" ]    = read_unit_properties()
        seen[ "journal" ] = read_journal_tail( mark )
        seen[ "started_in_test_home" ]    = bool( find_records_since( Path( home ) / ".lupin" / "kernel" / "log", "kernel.started", since ) )
        seen[ "started_in_account_home" ] = bool( find_records_since( ACCOUNT_HOME / ".lupin" / "kernel" / "log", "kernel.started", since ) )
        if seen[ "unit" ].get( "ExecMainStatus" ) == "78":
            record[ "probe_10_exit_78_from_home" ] = { "unit": seen[ "unit" ], "restarted": seen[ "unit" ].get( "NRestarts" ) != "0" }
        if seen[ "started_in_test_home" ]:
            os.environ[ SOCKET_VARIABLE ] = str( socket )
            if wait_for_kernel( RECORD_SECONDS ):
                code, out, err = run_command( "persona", "spawn", str( get_tests_root() / "fixtures" / "chief-of-staff.yaml" ), "--wait", "60", "--json" )
                seen[ "spawn_exit" ] = code
                rows = json.loads( out )[ "rows" ] if code == 0 and out.strip() else []
                if rows:
                    persona = rows[ 0 ][ "persona_id" ]
                    seen[ "spawn_row" ] = { key: rows[ 0 ].get( key ) for key in ( "persona_id", "state", "spawn" ) }
                else:
                    seen[ "spawn_error" ] = err[ -1000: ]
                seen[ "row_in_test_registry" ]    = persona in read_registry_ids( home ) if persona else False
                seen[ "row_in_account_registry" ] = persona in ( read_registry_ids( ACCOUNT_HOME ) - account_before ) if persona else False
                if persona: seen[ "dismissal" ] = dismiss_personas( [ persona ] )
        took = bool( seen.get( "started_in_test_home" ) and seen.get( "row_in_test_registry" ) and not seen.get( "row_in_account_registry" )
                     and ( seen.get( "spawn_row" ) or {} ).get( "state" ) == "idle" )
        seen[ "home_held" ] = took
    finally:
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        if persona: subprocess.run( [ "systemctl", "--user", "stop", f"lupin-persona-{persona}.scope" ], capture_output=True, timeout=60 )
        if held_env is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                os.environ[ SOCKET_VARIABLE ] = held_env
        record[ "probe_6" ] = seen
    if seen[ "home_held" ]: return home
    shutil.rmtree( home, ignore_errors=True )
    return None


def run_refusal_probe( owner_file, record ):
    """
    Probe 10, first half: a kernel that exits 78 under the user manager is not started again.

    The owner file is moved aside, so that the start refuses (`read_owner_address`, exit 78), and put back.

    Requires:
        - the unit is installed and stopped; owner_file is the settings copy's owner file

    Ensures:
        - record[ "probe_10_exit_78" ] holds the unit's state after the refusal and whether systemd started it again
        - the owner file is back and the unit is reset

    Raises:
        - nothing
    """
    aside = Path( str( owner_file ) + ".aside" )
    os.replace( owner_file, aside )
    try:
        mark   = get_journal_mark()
        result = run_user_systemctl( "start", UNIT_NAME, check=False, timeout=START_SECONDS )
        time.sleep( SETTLE_SECONDS )
        unit   = read_unit_properties()
        record[ "probe_10_exit_78" ] = { "start_exit": result.returncode, "unit": unit, "restarted": unit.get( "NRestarts" ) != "0",
                                         "journal": read_journal_tail( mark, 12 ) }
    finally:
        os.replace( aside, owner_file )
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )


def run_burst_probe( record ):
    """
    Probe 10, second half: how many starts the unit allows before a start is refused.

    Requires:
        - the unit is installed, stopped and reset; no persona is live

    Ensures:
        - record[ "probe_10_limits_in_force" ] holds the window and the burst the user manager read from the unit
        - record[ "probe_10_burst" ] lists each start's exit, its last line of standard error and the unit's `Result`, and the
          number of the first refused start (None when none was refused)
        - the unit is stopped and reset

    Raises:
        - nothing
    """
    attempts, refused_at = [], None
    limits = run_user_systemctl( "show", UNIT_NAME, "-p", "StartLimitIntervalUSec", "-p", "StartLimitBurst", check=False ).stdout
    record[ "probe_10_limits_in_force" ] = dict( line.split( "=", 1 ) for line in limits.splitlines() if "=" in line )
    try:
        for number in range( 1, BURST_STARTS + 1 ):
            began  = time.monotonic()
            result = run_user_systemctl( "start", UNIT_NAME, check=False, timeout=START_SECONDS )
            unit   = read_unit_properties()
            attempts.append( { "start": number, "exit": result.returncode, "stderr": result.stderr.strip()[ -300: ], "result": unit.get( "Result" ),
                               "seconds": round( time.monotonic() - began, 1 ) } )
            run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
            if result.returncode != 0:
                refused_at = number
                break
    finally:
        record[ "probe_10_burst" ] = { "attempts": attempts, "first_refused_start": refused_at }
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )


def wait_until_busy( row, since ):
    """
    Wait until a persona is busy and its engine has written a frame since `since`.

    Ensures:
        - returns the number of `engine.frame` records since `since`, 0 when the time ran out

    Raises:
        - nothing
    """
    directory = Path( row[ "log_dir" ] )
    deadline  = time.monotonic() + BUSY_SECONDS
    while time.monotonic() < deadline:
        frames = find_records_since( directory, "engine.frame", since )
        if frames and list_personas().get( row[ "persona_id" ], {} ).get( "state" ) == "busy": return len( frames )
        time.sleep( 1 )
    return 0


def send_and_wait_for_post( row, text, since ):
    """
    Send a message to a persona and wait for the reply's `voice.posted`.

    Ensures:
        - returns the first `voice.posted` envelope since `since`, or None when none arrives within TURN_SECONDS

    Raises:
        - AssertionError when `lupin persona send` refuses
    """
    code, _, err = run_command( "persona", "send", row[ "persona_id" ], text, "--json" )
    assert code == 0, err
    posted = wait_for_records( Path( row[ "log_dir" ] ), "voice.posted", since, TURN_SECONDS )
    return posted[ 0 ] if posted else None


def judge_restart( kernel_log, idle, busy, before, restart_began, record, clauses ):
    """
    Judge the clauses of the restart and record probes 1 and 2.

    Requires:
        - the restart has been asked for at `restart_began`; idle and busy are the two rows; before maps each id to its process id

    Ensures:
        - each clause of the restart is checked into clauses; record[ "restart" ] holds the records read

    Raises:
        - nothing
    """
    seen     = {}
    started  = wait_for_records( kernel_log, "kernel.started", restart_began, START_SECONDS )
    stopping = find_records_since( kernel_log, "kernel.stopping", restart_began )
    seen[ "kernel_stopping" ] = [ envelope[ "data" ] for envelope in stopping ]
    seen[ "kernel_started" ]  = started[ -1 ][ "data" ] if started else None
    clauses.check( "the old kernel writes kernel.stopping { reason: restart, busy: 1 }",
                   any( data.get( "reason" ) == "restart" and data.get( "busy" ) == 1 for data in seen[ "kernel_stopping" ] ), seen[ "kernel_stopping" ] )
    data = seen[ "kernel_started" ] or {}
    clauses.check( "the new kernel.started carries reattached: 2", data.get( "reattached" ) == 2, { key: data.get( key ) for key in ( "reattached", "resume_pending" ) } )
    clauses.check( "the new kernel.started carries previous_run { reason: restart }", ( data.get( "previous_run" ) or {} ).get( "reason" ) == "restart", data.get( "previous_run" ) )

    for label, row in ( ( "idle", idle ), ( "busy", busy ) ):
        directory  = Path( row[ "log_dir" ] )
        reattached = wait_for_records( directory, "session.reattached", restart_began, RECORD_SECONDS )
        resumed    = find_records_since( directory, "session.resumed", restart_began )
        seen[ f"{label}_reattached" ] = [ envelope[ "data" ] for envelope in reattached ]
        clauses.check( f"the {label} persona writes session.reattached once", len( reattached ) == 1, seen[ f"{label}_reattached" ] )
        clauses.check( f"the {label} persona writes no session.resumed", not resumed, [ envelope[ "data" ] for envelope in resumed ] )

    after = { persona_id: row.get( "process_id" ) for persona_id, row in list_personas().items() if persona_id in before }
    seen[ "process_ids_before" ], seen[ "process_ids_after" ] = before, after
    clauses.check( "both engines are the same processes after the restart (probe 1)", after == before and all( before.values() ), { "before": before, "after": after } )

    posted = wait_for_records( Path( busy[ "log_dir" ] ), "voice.posted", restart_began, TURN_SECONDS )
    seen[ "busy_posted" ] = posted[ 0 ][ "data" ] if posted else None
    clauses.check( "the busy persona's result arrives and is posted after the restart (probe 2)",
                   bool( posted ) and posted[ 0 ][ "data" ].get( "http_status" ) is not None, seen[ "busy_posted" ] )
    if posted:
        turn = [ envelope for envelope in read_envelopes( Path( busy[ "log_dir" ] ) ) if envelope.get( "turn_id" ) == posted[ 0 ].get( "turn_id" ) ]
        try:
            text = read_result_text( turn )
            seen[ "busy_result_characters" ] = len( text )
            clauses.check( "the busy turn's result frame is whole (probe 2)", len( text ) > 0, f"{len( text )} characters" )
        except ( AssertionError, KeyError, IndexError ) as problem:
            clauses.check( "the busy turn's result frame is whole (probe 2)", False, repr( problem ) )
        frames = [ read_seconds( envelope[ "timestamp" ], LOG_ZONE ) for envelope in turn if envelope[ "kind" ] == "engine.frame" ]
        gaps   = [ later - earlier for earlier, later in zip( frames, frames[ 1: ] ) ]
        seen[ "busy_longest_gap_between_frames_seconds" ] = round( max( gaps ), 1 ) if gaps else None

    moment = get_now( LOG_ZONE )
    status = read_status()
    figure = ( status or {} ).get( "start", {} ).get( "reattached" )
    seen[ "status_start" ] = ( status or {} ).get( "start" )
    clauses.check( "lupin kernel status shows reattached: 2", figure == 2, seen[ "status_start" ] )
    judge_status_after_restart( status, read_oomd_answer(), moment, clauses, seen, read_disabled_job_names() )
    record[ "restart" ] = seen


def read_oomd_answer():
    """
    Read the host's answer to `systemctl is-active systemd-oomd`.

    It is the command the kernel reads at its start (`capacity.OOMD_ACTIVE_COMMAND`).

    Ensures:
        - returns the stripped answer, such as `active` or `inactive`; an empty string when the command prints nothing

    Raises:
        - nothing
    """
    run = subprocess.run( OOMD_ACTIVE_COMMAND, capture_output=True, text=True, timeout=30 )
    return run.stdout.strip()


def judge_status_after_restart( status, oomd_answer, moment, clauses, seen, disabled_names=frozenset() ):
    """
    Check Contract-7's second half on the `/status` read after the restart.

    The check is recorded as one clause.

    Requires:
        - status is the parsed `lupin kernel status --json` document, or None when no kernel answered
        - oomd_answer is `read_oomd_answer()`; moment is the aware time taken just before the document was read
        - disabled_names is `read_disabled_job_names()`: the jobs whose `next_run` the clause holds to null

    Ensures:
        - one clause, held when `check_status_after_restart` passes; seen[ "contract_7" ] holds the answer and the first part not held

    Raises:
        - nothing
    """
    try:
        check_status_after_restart( status, oomd_answer, moment, disabled_names=disabled_names )
        problem = None
    except ( AssertionError, KeyError, TypeError, ValueError ) as error:
        problem = f"{type( error ).__name__}: {error}"
    seen[ "contract_7" ] = { "oomd_answer": oomd_answer, "moment": moment.isoformat(), "disabled_jobs": sorted( disabled_names ), "problem": problem }
    clauses.check( "Contract-7: /status after the restart holds every Section 10.2 key and its figures", problem is None, seen[ "contract_7" ] )


def run_kill_probe( kernel_log, idle, before, record ):
    """
    Probe 9: kill the kernel with SIGKILL under the unit and read whether the pipes come back.

    Requires:
        - the unit is active with both personas live; before maps each id to its process id

    Ensures:
        - record[ "probe_9" ] holds the new `kernel.started`, the engines' process ids after, the unit's state, and whether the idle
          persona answers a message after it (its stdin pipe came back from the store)

    Raises:
        - nothing
    """
    seen   = {}
    since  = get_present_seconds()
    killed = run_user_systemctl( "kill", "--kill-who=main", "--signal=SIGKILL", UNIT_NAME, check=False )
    seen[ "kill_exit" ] = killed.returncode
    started = wait_for_records( kernel_log, "kernel.started", since, START_SECONDS )
    seen[ "kernel_started" ] = started[ -1 ][ "data" ] if started else None
    seen[ "unit" ] = read_unit_properties()
    if started and wait_for_kernel( RECORD_SECONDS ):
        seen[ "process_ids_after" ] = { persona_id: row.get( "process_id" ) for persona_id, row in list_personas().items() if persona_id in before }
        seen[ "idle_reattached" ]   = [ envelope[ "data" ] for envelope in find_records_since( Path( idle[ "log_dir" ] ), "session.reattached", since ) ]
        posted = send_and_wait_for_post( idle, PRESENT_PROMPT, since )
        seen[ "idle_answered_after_kill" ] = posted[ "data" ] if posted else None
    seen[ "pipes_survived" ] = bool( seen[ "kernel_started" ] and seen[ "kernel_started" ].get( "reattached" ) == 2 and seen.get( "process_ids_after" ) == before )
    record[ "probe_9" ] = seen


def test_lifecycle_2_a_restart_of_the_unit_takes_back_an_idle_and_a_busy_real_engine_and_posts_the_busy_result( tmp_path ):
    """
    Lifecycle-2 (kernel lifecycle spec, line 552), with probes 6, 9 and 10 on the same unit.

    Requires:
        - no `lupin-kernel.service` installed or known to the user manager, no kernel answering on the socket, no persona scope
        - the test account's variables set (through `bash -ic`), port 8000 serving, `agy` signed in

    Ensures:
        - probe 6 chooses the home: the test's own, or the account's under the fallback (with a fresh `jobs.json` when absent)
        - one idle and one busy persona on the real engine; `systemctl --user restart lupin-kernel` mid-turn; the restart's clauses checked
        - probe 9 (SIGKILL of the kernel) and probe 10 (exit 78; the limit on starts) on the same unit
        - in `finally`: the personas dismissed and their scopes stopped, the unit stopped, removed and reset, the user manager
          reloaded, a `jobs.json` the test wrote removed; lupin's checkout has the status and worktrees it had
        - every probe's answer in `lifecycle-2-probe.json` under tmp_path, printed

    Raises:
        - ClauseFailed naming every clause of the restart the kernel as built does not meet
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
        record[ "fallback" ] = home is None
        kernel_directory = Path( home or ACCOUNT_HOME ) / ".lupin" / "kernel"
        kernel_log       = kernel_directory / "log"
        if home is None:
            if not ( kernel_directory / "jobs.json" ).exists(): jobs_written = write_fresh_jobs( kernel_directory )
        else:
            os.environ[ SOCKET_VARIABLE ] = str( kernel_directory / "kernel.sock" )
        record[ "jobs_written" ] = jobs_written
        install_unit( environment, home )
        check_rendered_unit_finds_engine( kernel_log, clauses, record )      # row 284 item 1: the unit as rendered names its own search path

        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        assert wait_for_kernel( RECORD_SECONDS ), f"no kernel answers after the unit's start: {read_journal_tail( get_journal_mark(), 20 )}"
        idle = spawn_the_chief_of_staff( is_stand_in=False )
        spawned.append( idle[ "persona_id" ] )
        busy = spawn_the_chief_of_staff( is_stand_in=False )
        spawned.append( busy[ "persona_id" ] )
        record[ "personas" ] = { "idle": idle[ "persona_id" ], "busy": busy[ "persona_id" ] }
        assert idle[ "state" ] == "idle" and busy[ "state" ] == "idle", ( idle, busy )
        before = { persona_id: row.get( "process_id" ) for persona_id, row in list_personas().items() if persona_id in spawned }

        sent_at = get_present_seconds()
        code, _, err = run_command( "persona", "send", busy[ "persona_id" ], BUSY_PROMPT, "--json" )
        assert code == 0, err
        frames = wait_until_busy( busy, sent_at )
        assert frames, f"the busy persona wrote no frame within {BUSY_SECONDS} seconds of the send"
        record[ "frames_before_restart" ] = frames

        restart_began = get_present_seconds()
        began         = time.monotonic()
        restarted     = run_user_systemctl( "restart", UNIT_NAME, check=False, timeout=START_SECONDS + 240 )
        record[ "restart_command" ] = { "exit": restarted.returncode, "stderr": restarted.stderr.strip()[ -500: ], "seconds": round( time.monotonic() - began, 1 ) }
        assert wait_for_kernel( START_SECONDS ), f"no kernel answers after the restart: {read_journal_tail( get_journal_mark(), 30 )}"
        judge_restart( kernel_log, idle, busy, before, restart_began, record, clauses )

        run_kill_probe( kernel_log, idle, before, record )
        assert wait_for_kernel( START_SECONDS ), f"no kernel answers after the SIGKILL: {read_journal_tail( get_journal_mark(), 30 )}"
        record[ "dismissal" ] = dismiss_personas( spawned )
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        record[ "unit_before_reset" ] = read_unit_properties()
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        run_refusal_probe( built[ "owner_file" ], record )
        run_burst_probe( record )
    finally:
        if spawned and wait_for_kernel( 1 ): record.setdefault( "dismissal_in_cleanup", dismiss_personas( spawned ) )
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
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
        print( f"\nLifecycle-2 probe record ({tmp_path / PROBE_FILE}):\n" + json.dumps( record, indent=2, default=str ) )
    assert not UNIT_FILE.exists()
    assert not record[ "scopes_left" ], f"persona scopes left after the run: {record[ 'scopes_left' ]}"
    change = describe_state_change( checkout_before, read_checkout_state( LUPIN_CHECKOUT ) )
    assert not change, f"the run changed {LUPIN_CHECKOUT}:\n{change}"
    assert record.get( "probe_10_limits_in_force" ) == LIMITS_IN_FORCE, f"the unit's start limit in force: {record.get( 'probe_10_limits_in_force' )}"
    clauses.raise_failed()
