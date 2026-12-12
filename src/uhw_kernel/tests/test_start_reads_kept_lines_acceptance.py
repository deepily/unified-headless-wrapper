"""
Acceptance tests for Kernel-6: the start and the route read the shim's kept lines.

Written from the plan's acceptance cells alone, apart from the code they test under planning's latest rulings. The start is the live harness's kernel, because the reading is done as the kernel begins to serve. At each start, before the control API serves, the kernel reads the kept file and every set-aside file of each row that is not closed. It writes one `gate.unreachable` to the kernel's log for each line, with the persona, and leaves no file. A duplicate is accepted and a lost line is not. The route writes the same record for the lines a call carries, with `decided_at` from the line's `at`.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_documents_start import read_log
from uhw_kernel.tests.test_gate_model_report_acceptance import build_body, persona_client, read_all_records, spawn_and_gate
from uhw_kernel.tests.test_kernel_states_live import KERNEL_LAUNCH, SOURCE_ROOT, STOP_SECONDS, wait_for_state
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.tests.test_persona_host_shim_launch import set_settings

KEPT   = "gate-unreachable.jsonl"
FIRST  = "aaaa0001"
SECOND = "bbbb0002"


@pytest.fixture
def work():
    """
    Give a test a short folder under /tmp, short enough for a socket path.

    Ensures:
        - yields a new empty folder as a Path and removes it afterwards

    Raises:
        - nothing
    """
    folder = Path( tempfile.mkdtemp( prefix="m8-", dir="/tmp" ) )
    yield folder
    shutil.rmtree( folder, ignore_errors=True )


def build_line( decision, waited_ms, at=None ):
    """Ensures: returns one kept line as the shim writes it."""
    return json.dumps( { "at": at, "decision": decision, "waited_ms": waited_ms }, sort_keys=True ) + "\n"


def start_with_files( work, files, closed=() ):
    """
    Start a live kernel on a root with two rows and planted files, then stop it.

    Requires:
        - files maps ( persona id, file name ) to the text it holds
        - closed lists the persona ids whose row is closed

    Ensures:
        - runs the kernel the live harness starts, to `ready`, stops it with a signal, and waits for it to end
        - returns ( the kernel's exit code, the kernel's log records, the kernel directory )

    Raises:
        - nothing
    """
    with FakeLupin() as lupin:
        root   = build_start_root( work, lupin.url )
        home   = root[ "home" ]
        kernel = Path( home ) / ".lupin" / "kernel"
        kernel.mkdir( mode=0o700, parents=True, exist_ok=True )
        registry = Registry( str( kernel / "registry.json" ) )
        for persona_id in ( FIRST, SECOND ):
            registry.rows[ persona_id ] = PersonaRow( persona_id, "worker", "agy", "fable-5.1-high", "uhw", f"agy.cli@uhw.deepily.ai#{persona_id}", "/w",
                                                      state="closed" if persona_id in closed else "idle" )
        registry.flush()
        for ( persona_id, name ), text in files.items():
            folder = kernel / "personas" / persona_id
            folder.mkdir( parents=True, exist_ok=True )
            ( folder / name ).write_text( text, encoding="utf-8" )
        environment = { key: value for key, value in os.environ.items() if not key.startswith( "LUPIN_" ) and key != "PYTHONPATH" }
        environment.update( root[ "environment" ], HOME=home, PYTHONPATH=SOURCE_ROOT )
        output  = work / "kernel-output.txt"
        sink    = output.open( "w" )
        released_start, released_drain = str( work / "start" ), str( work / "drain" )
        process = subprocess.Popen( [ sys.executable, "-c", KERNEL_LAUNCH, home, FIRST, released_start, released_drain ], env=environment, stdout=sink, stderr=subprocess.STDOUT )
        try:
            Path( released_start ).touch(); Path( released_drain ).touch()
            wait_for_state( str( kernel / "kernel.sock" ), "ready", process, output )
            process.send_signal( signal.SIGTERM )
            code = process.wait( timeout=STOP_SECONDS )
        finally:
            if process.poll() is None:
                process.kill()
                process.wait( timeout=STOP_SECONDS )
            sink.close()
        return code, read_log( home ), kernel


def read_unreachable( records ):
    """Ensures: returns the `gate.unreachable` records of a log, oldest first."""
    return [ record for record in records if record[ "kind" ] == "gate.unreachable" ]


def list_leftovers( kernel, persona_id ):
    """Ensures: returns the names in the persona's folder that carry the kept file's name."""
    folder = kernel / "personas" / persona_id
    return sorted( path.name for path in folder.iterdir() if path.name.startswith( KEPT ) ) if folder.exists() else []


def test_a_kept_file_of_two_lines_gives_two_records_in_the_kernels_log_with_the_persona_and_no_file_left( work ):
    """
    Verify the start reads the kept file.

    Ensures:
        - the start succeeds; two `gate.unreachable` records in the kernel's log, each carrying `persona_id`, `decision` and `waited_ms` in its data, as the kernel log holds a persona's record
        - no file of that name is left

    Raises:
        - AssertionError when a record is missing or the file stays
    """
    code, records, kernel = start_with_files( work, { ( FIRST, KEPT ): build_line( "deny", 11 ) + build_line( "allow", 22 ) } )
    found = read_unreachable( records )
    assert code == 0 and len( found ) == 2, [ record[ "kind" ] for record in records ]
    assert all( record[ "data" ][ "persona_id" ] == FIRST for record in found )
    assert sorted( record[ "data" ][ "waited_ms" ] for record in found ) == [ 11, 22 ] and { record[ "data" ][ "decision" ] for record in found } == { "deny", "allow" }
    assert list_leftovers( kernel, FIRST ) == []


def test_no_file_gives_no_record( work ):
    """
    Verify a start with nothing kept writes no `gate.unreachable`.

    Raises:
        - AssertionError when a record is written
    """
    code, records, _ = start_with_files( work, {} )
    assert code == 0 and read_unreachable( records ) == []


@pytest.mark.parametrize( "name", [ KEPT + ".reading", KEPT + ".4242", KEPT + ".1" ] )
def test_a_leftover_reading_file_or_a_claimed_file_is_read_and_removed( work, name ):
    """
    Verify the start reads the set-aside files a crash left.

    Ensures:
        - the one line in it gives one record with the persona, and no file of the kept name is left

    Raises:
        - AssertionError when the line is lost or the file stays
    """
    code, records, kernel = start_with_files( work, { ( FIRST, name ): build_line( "deny", 33 ) } )
    found = read_unreachable( records )
    assert code == 0 and len( found ) == 1 and found[ 0 ][ "data" ][ "persona_id" ] == FIRST and found[ 0 ][ "data" ][ "waited_ms" ] == 33
    assert list_leftovers( kernel, FIRST ) == []


def test_the_kept_file_and_every_claimed_file_are_all_read_and_a_duplicate_is_accepted( work ):
    """
    Verify a lost line is not accepted and a repeated one is.

    Ensures:
        - the kept file with 1 line, a claimed file with 2 lines (one of them the kept line again) and a `.reading` file with 1 line give 4 records
        - nothing is asked of whether a claimed file's process is alive, and no file is left

    Raises:
        - AssertionError when a line is lost or a file stays
    """
    files = { ( FIRST, KEPT ): build_line( "deny", 1 ), ( FIRST, KEPT + ".31337" ): build_line( "deny", 1 ) + build_line( "deny", 2 ), ( FIRST, KEPT + ".reading" ): build_line( "allow", 3 ) }
    code, records, kernel = start_with_files( work, files )
    assert code == 0 and sorted( record[ "data" ][ "waited_ms" ] for record in read_unreachable( records ) ) == [ 1, 1, 2, 3 ]
    assert list_leftovers( kernel, FIRST ) == []


def test_a_closed_rows_file_is_not_read_and_gives_no_record( work ):
    """
    Verify only rows that are not closed are read.

    Ensures:
        - with one row closed and one idle, only the idle row's line is recorded, and the closed row's file is as it was

    Raises:
        - AssertionError when the closed row's file is read or removed
    """
    files = { ( FIRST, KEPT ): build_line( "deny", 5 ), ( SECOND, KEPT ): build_line( "deny", 6 ) }
    code, records, kernel = start_with_files( work, files, closed=( SECOND, ) )
    found = read_unreachable( records )
    assert code == 0 and [ record[ "data" ][ "persona_id" ] for record in found ] == [ FIRST ]
    assert list_leftovers( kernel, SECOND ) == [ KEPT ]


def test_a_line_that_cannot_be_read_gives_nothing_and_the_rest_are_recorded( work ):
    """
    Verify an unreadable line is dropped and its neighbours are kept.

    Ensures:
        - a file of a good line, a broken line and another good line gives two records

    Raises:
        - AssertionError when the start fails or a good line is lost
    """
    code, records, _ = start_with_files( work, { ( FIRST, KEPT ): build_line( "deny", 7 ) + "{ not json\n" + build_line( "deny", 8 ) } )
    assert code == 0 and sorted( record[ "data" ][ "waited_ms" ] for record in read_unreachable( records ) ) == [ 7, 8 ]


# ---- the route's record of the lines a call carries

@pytest.mark.parametrize( "at", [ "2026-12-11T10:00:00-05:00", None ] )
def test_the_gate_writes_decided_at_from_the_lines_time_null_included( tmp_path, at ):
    """
    Verify a carried line gives `gate.unreachable { decision, waited_ms, decided_at }`.

    Ensures:
        - one record in the persona's log whose `decided_at` is the line's `at`, and is null when the line's `at` is null

    Raises:
        - AssertionError when the record is absent or `decided_at` differs
    """
    async def go():
        """Spawn, carry one line, read the log."""
        kit = Kit( tmp_path )
        set_settings( kit )
        persona_id, _ = await spawn_and_gate( kit, [ "" ] )
        body = build_body( persona_id, "" )
        body[ "unreachable" ] = [ { "decision": "deny", "waited_ms": 12, "at": at } ]
        async with persona_client( kit, persona_id ) as caller:
            assert ( await caller.post( "/gate", json=body ) ).status_code == 200
        found = [ data for kind, data in read_all_records( kit, persona_id ) if kind == "gate.unreachable" ]
        assert len( found ) == 1 and found[ 0 ][ "decision" ] == "deny" and found[ 0 ][ "waited_ms" ] == 12 and found[ 0 ][ "decided_at" ] == at, found
        await kit.stop_all()
    run( go() )
