"""
Acceptance tests for the start's reading of the kept lines a persona's folder still holds.

Written from the plan's cells alone, apart from the code.
Each test plants a registry and persona folders, starts the live kernel through `__main__.main`, and reads the kernel's log.
The shim writes `gate-unreachable.jsonl` in the persona's folder.
The start renames it to `gate-unreachable.jsonl.reading`, reads it, writes one `gate.unreachable` to the kernel's log for each line, and deletes it.

Not tested here:
- The records written before the first `/gate` request is answered. That needs the order in which serving binds its socket and writes them, which the plan leaves to the build.
- The line a shim writes after the rename. That is the shim's side.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from uhw_kernel.registry import Registry
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_documents_start import read_log
from uhw_kernel.tests.test_kernel_service import build_row
from uhw_kernel.tests.test_kernel_states_live import KERNEL_LAUNCH, SOURCE_ROOT, STOP_SECONDS, wait_for_state

LIVE, CLOSED = "aaaa0001", "aaaa0002"
FILE, READING = "gate-unreachable.jsonl", "gate-unreachable.jsonl.reading"
TWO_LINES = [ { "decision": "deny", "waited_ms": 30000, "at": "2026-12-10T16:40:11-05:00" }, { "decision": "allow", "waited_ms": 1500, "at": None } ]


def plant_start( rows, files ):
    """
    Plant a registry and persona folders under a new home folder.

    Requires:
        - rows maps a persona id to the row's state.
        - files maps ( persona id, file name ) to the text the file holds.

    Ensures:
        - returns the home folder's path; each persona's folder holds its files.
    """
    home      = tempfile.mkdtemp()
    directory = Path( home ) / ".lupin" / "kernel"
    directory.mkdir( parents=True )
    planted = Registry( directory / "registry.json" )
    planted.rows = { persona_id: build_row( persona_id, state=state ) for persona_id, state in rows.items() }
    planted.flush()
    for ( persona_id, name ), text in files.items():
        folder = directory / "personas" / persona_id
        folder.mkdir( parents=True, exist_ok=True )
        ( folder / name ).write_text( text, encoding="utf-8" )
    return home


def build_text( lines ):
    """Return the text of a kept-lines file: one JSON object on each line."""
    return "".join( json.dumps( line ) + "\n" for line in lines )


def start_and_read( home ):
    """
    Start the live kernel on a planted home folder and return its `gate.unreachable` records.

    Requires:
        - home holds a planted `.lupin/kernel` folder, as `plant_start` makes it.

    Ensures:
        - the kernel starts through `__main__.main`, as the live harness does, serves until ready, and is stopped by a signal.
        - the planted persona folders are replaced by what the start left, so `list_folder` shows the files that remain.
        - returns the `data` of each `gate.unreachable` of the kernel's log, in order.
    """
    work = Path( tempfile.mkdtemp( prefix="m8-", dir="/tmp" ) )
    try:
        with FakeLupin() as lupin:
            root    = build_start_root( work, lupin.url )
            live    = Path( root[ "home" ] ) / ".lupin" / "kernel"
            planted = Path( home ) / ".lupin" / "kernel"
            live.mkdir( mode=0o700, parents=True, exist_ok=True )
            shutil.copytree( planted, live, dirs_exist_ok=True )
            environment = { key: value for key, value in os.environ.items() if not key.startswith( "LUPIN_" ) and key != "PYTHONPATH" }
            environment.update( root[ "environment" ], HOME=root[ "home" ], PYTHONPATH=SOURCE_ROOT )
            output  = work / "kernel-output.txt"
            sink    = output.open( "w" )
            released_start, released_drain = str( work / "start" ), str( work / "drain" )
            process = subprocess.Popen( [ sys.executable, "-c", KERNEL_LAUNCH, root[ "home" ], LIVE, released_start, released_drain ], env=environment,
                                        stdout=sink, stderr=subprocess.STDOUT )
            try:
                Path( released_start ).touch(); Path( released_drain ).touch()
                wait_for_state( str( live / "kernel.sock" ), "ready", process, output )
                process.send_signal( signal.SIGTERM )
                process.wait( timeout=STOP_SECONDS )
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait( timeout=STOP_SECONDS )
                sink.close()
            records = read_log( root[ "home" ] )
            shutil.rmtree( planted / "personas", ignore_errors=True )
            if ( live / "personas" ).exists(): shutil.copytree( live / "personas", planted / "personas" )
    finally:
        shutil.rmtree( work, ignore_errors=True )
    return [ record[ "data" ] for record in records if record[ "kind" ] == "gate.unreachable" ]


def list_folder( home, persona_id ):
    """Return the sorted names in a persona's folder, or an empty list when it has none."""
    folder = Path( home ) / ".lupin" / "kernel" / "personas" / persona_id
    return sorted( child.name for child in folder.iterdir() ) if folder.exists() else []


def test_m8_a_file_of_two_lines_gives_two_records_in_the_kernels_log_each_with_the_persona_and_no_file_is_left():
    """
    Verify two kept lines give two `gate.unreachable` records with `persona_id`.

    `decision`, `waited_ms` and `decided_at`, and no file remains.
    """
    home    = plant_start( { LIVE: "idle" }, { ( LIVE, FILE ): build_text( TWO_LINES ) } )
    records = start_and_read( home )
    assert records == [ { "persona_id": LIVE, "decision": "deny", "waited_ms": 30000, "decided_at": "2026-12-10T16:40:11-05:00" },
                        { "persona_id": LIVE, "decision": "allow", "waited_ms": 1500, "decided_at": None } ]
    assert FILE not in list_folder( home, LIVE ) and READING not in list_folder( home, LIVE )


def test_m8_no_file_gives_no_record():
    """Verify a start with no kept-lines file writes no `gate.unreachable`."""
    assert start_and_read( plant_start( { LIVE: "idle" }, {} ) ) == []


def test_m8_a_leftover_reading_file_gives_its_records_and_no_file_is_left():
    """Verify a `.reading` file a crash left is read at the next start, then deleted."""
    home    = plant_start( { LIVE: "idle" }, { ( LIVE, READING ): build_text( TWO_LINES[ :1 ] ) } )
    records = start_and_read( home )
    assert [ record[ "decision" ] for record in records ] == [ "deny" ] and records[ 0 ][ "persona_id" ] == LIVE
    assert READING not in list_folder( home, LIVE ) and FILE not in list_folder( home, LIVE )


def test_m8_a_leftover_reading_file_is_read_before_the_file_the_shim_wrote_after_it():
    """
    Verify a leftover `.reading`.

    A new file at one start give the leftover's records first, then the file's.
    """
    home    = plant_start( { LIVE: "idle" }, { ( LIVE, READING ): build_text( TWO_LINES[ :1 ] ), ( LIVE, FILE ): build_text( TWO_LINES[ 1: ] ) } )
    records = start_and_read( home )
    assert [ record[ "decision" ] for record in records ] == [ "deny", "allow" ]
    assert FILE not in list_folder( home, LIVE ) and READING not in list_folder( home, LIVE )


def test_m8_a_line_it_cannot_read_gives_nothing_and_the_others_are_kept():
    """
    Verify a torn line, a line that is not an object and a blank line give no record.

    And the good line does.
    """
    text    = "{ torn\n" + "[1, 2]\n" + "\n" + build_text( TWO_LINES[ :1 ] )
    records = start_and_read( plant_start( { LIVE: "idle" }, { ( LIVE, FILE ): text } ) )
    assert [ record[ "decision" ] for record in records ] == [ "deny" ]


def test_m8_a_closed_rows_file_is_not_read_and_gives_no_record():
    """
    Verify only rows that are not closed are read.

    A closed persona's file gives nothing and a live one's gives its lines.
    """
    home    = plant_start( { LIVE: "idle", CLOSED: "closed" }, { ( LIVE, FILE ): build_text( TWO_LINES[ :1 ] ), ( CLOSED, FILE ): build_text( TWO_LINES ) } )
    records = start_and_read( home )
    assert [ record[ "persona_id" ] for record in records ] == [ LIVE ]
    assert FILE in list_folder( home, CLOSED )


def test_m8_each_persona_gets_its_own_records_with_its_own_id():
    """Verify two live personas with one line each give two records carrying their own ids."""
    other   = "aaaa0003"
    home    = plant_start( { LIVE: "idle", other: "idle" }, { ( LIVE, FILE ): build_text( TWO_LINES[ :1 ] ), ( other, FILE ): build_text( TWO_LINES[ 1: ] ) } )
    records = start_and_read( home )
    assert sorted( ( record[ "persona_id" ], record[ "decision" ] ) for record in records ) == [ ( LIVE, "deny" ), ( other, "allow" ) ]
