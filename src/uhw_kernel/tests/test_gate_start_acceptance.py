"""
Acceptance tests for the start's reading of the kept lines a persona's folder still holds.

Written from the plan's cells alone, apart from the code.
Each test plants a registry and persona folders, runs a start on the stand-in host of `test_kernel_service`, and reads the kernel's log.
The shim writes `gate-unreachable.jsonl` in the persona's folder.
The start renames it to `gate-unreachable.jsonl.reading`, reads it, writes one `gate.unreachable` to the kernel's log for each line, and deletes it.

Not tested here:
- The records written before the first `/gate` request is answered. That needs the order in which serving binds its socket and writes them, which the plan leaves to the build.
- The line a shim writes after the rename. That is the shim's side.
"""
import asyncio
import json
import tempfile
from pathlib import Path

from uhw_kernel.kernel_service import prepare_service
from uhw_kernel.registry import Registry
from uhw_kernel.tests.test_kernel_service import build_row, build_state, build_store, read_kernel_log, run_until_stopped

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
    Run one start on the stand-in host and return the kernel's `gate.unreachable` records.

    Ensures:
        - the kernel served until ready and was stopped; the records are the `data` of each `gate.unreachable` in the log, in order.
    """
    store, _ = build_store()
    context  = prepare_service( build_state(), home, store=store )
    asyncio.run( run_until_stopped( context, home ) )
    return [ record[ "data" ] for record in read_kernel_log( context ) if record[ "kind" ] == "gate.unreachable" ]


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
    assert list_folder( home, LIVE ) == []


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
