"""
Tests of the start's read of the lines a persona's shim kept and no call carried.

Covers the kept file and every claimed file, on real files in a temporary home. Covers a closed row's folder left alone, the file a shim keeps meanwhile, and the records in the kernel's log before the control API serves.
"""
import json
import os
import tempfile
import types

from uhw_kernel import __main__ as start
from uhw_kernel.kept_lines import RECORD_KIND, build_record, build_records, collect_kept_lines, collect_records_at_start, delete_files
from uhw_kernel.kernel_service import build_entry_points
from uhw_kernel.registry import Registry
from uhw_kernel.shim import jetski_family_hook as shim
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_documents_start import read_log, start_main
from uhw_kernel.tests.test_kernel_service import build_row

FIRST  = { "decision": "deny", "waited_ms": 5, "at": "2026-12-11T20:00:00-05:00" }
SECOND = { "decision": "allow", "waited_ms": 6, "at": None }


def make_folder( home, persona_id ):
    """
    Make a persona's state folder under a home.

    Ensures:
        - returns the folder, which exists and is empty
    """
    folder = os.path.join( home, shim.STATE_FOLDER, persona_id )
    os.makedirs( folder )
    return folder


def write_lines( folder, *lines, name=shim.KEPT_LINES_FILE ):
    """
    Append kept lines to a file of the folder.

    Ensures:
        - the file holds one JSON line for each line given
    """
    with open( os.path.join( folder, name ), "a", encoding="utf-8" ) as file:
        for line in lines: file.write( json.dumps( line, sort_keys=True ) + "\n" )


def build_rows( *states ):
    """
    Build rows for personas `aaaaaaaa`, `bbbbbbbb` and so on, one in each state given.

    Ensures:
        - returns a list of rows with those persona ids and states
    """
    return [ types.SimpleNamespace( persona_id=chr( 97 + number ) * 8, state=state ) for number, state in enumerate( states ) ]


def write_registry( home, rows ):
    """
    Write the registry the start's read loads.

    Ensures:
        - the home's registry holds one row for each of `rows`, with its persona id and state
    """
    kernel = os.path.join( home, ".lupin", "kernel" )
    os.makedirs( kernel, mode=0o700, exist_ok=True )
    registry = Registry( os.path.join( kernel, "registry.json" ) )
    for row in rows: registry.rows[ row.persona_id ] = build_row( row.persona_id, state=row.state )
    registry.flush()


def read_at_start( rows, home ):
    """
    Run the start's read and then its delete.

    Ensures:
        - returns ( count, records ) with the records as ( kind, data ) pairs, in the order read
    """
    write_registry( home, rows )
    records, entries = collect_records_at_start( home )
    delete_files( entries )
    return len( records ), records


def test_a_file_of_two_lines_gives_two_records_with_the_personas_id_and_no_file_is_left():
    """
    Verify the kept file's lines become records.

    Ensures:
        - two `gate.unreachable` records, each with `persona_id`, `decision`, `waited_ms` and `decided_at`, in file order
        - nothing is left in the folder

    Raises:
        - AssertionError when a record or a file differs
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" ); write_lines( folder, FIRST, SECOND )
    count, records = read_at_start( build_rows( "idle" ), home )
    assert count == 2 and os.listdir( folder ) == []
    assert records == [ ( "gate.unreachable", { "persona_id": "aaaaaaaa", "decision": "deny", "waited_ms": 5, "decided_at": "2026-12-11T20:00:00-05:00" } ),
                        ( "gate.unreachable", { "persona_id": "aaaaaaaa", "decision": "allow", "waited_ms": 6, "decided_at": None } ) ]
    assert RECORD_KIND == "gate.unreachable"


def test_no_file_and_no_folder_give_no_record():
    """
    Verify a quiet host.

    Ensures:
        - an existing empty folder and a missing folder both give no record

    Raises:
        - AssertionError when a record is written
    """
    home = tempfile.mkdtemp(); make_folder( home, "aaaaaaaa" )
    assert read_at_start( build_rows( "idle", "idle" ), home ) == ( 0, [] )


def test_every_claimed_file_is_read_whatever_process_left_it_and_none_is_left():
    """
    Verify the files a killed shim, or a shim still running, set aside.

    Ensures:
        - the claimed files and the kept file all give records, and the folder is empty afterwards
        - a start's own earlier claim, left by a crash, is read too and not written over

    Raises:
        - AssertionError when a line is lost or a file is left
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" )
    write_lines( folder, FIRST, name="gate-unreachable.jsonl.4242" )
    write_lines( folder, FIRST, name="gate-unreachable.jsonl.kernel" )          # a crash of the start itself, after its rename
    write_lines( folder, SECOND )
    count, records = read_at_start( build_rows( "busy" ), home )
    assert count == 3 and len( records ) == 3 and os.listdir( folder ) == []


def test_a_closed_rows_folder_is_not_read_and_gives_no_record():
    """
    Verify only rows that are not closed are read.

    Ensures:
        - the closed row's file is left where it is, and its persona has no record

    Raises:
        - AssertionError when it is read
    """
    home   = tempfile.mkdtemp()
    kept   = make_folder( home, "aaaaaaaa" ); write_lines( kept, FIRST )
    closed = make_folder( home, "bbbbbbbb" ); write_lines( closed, SECOND )
    count, records = read_at_start( build_rows( "idle", "closed" ), home )
    assert count == 1 and [ data[ "persona_id" ] for _, data in records ] == [ "aaaaaaaa" ] and os.listdir( closed ) == [ shim.KEPT_LINES_FILE ]


def test_a_line_a_shim_keeps_after_the_rename_stays_for_the_next_call():
    """
    Verify the window between the rename and the read.

    Requires:
        - a shim keeps a line while the start reads the claimed file

    Ensures:
        - the new line is in a fresh kept file, which the start does not delete, and has no record

    Raises:
        - AssertionError when the line is lost or read
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" ); write_lines( folder, FIRST )
    def read_then_keep( where, name ):
        """Ensures: the file's lines, after a shim keeps one more line."""
        lines = shim.read_kept_lines( where, name )
        shim.keep_line( where, SECOND )                         # the shim appends after the start's rename
        return lines
    entries = collect_kept_lines( build_rows( "idle" ), home, read_lines=read_then_keep )
    delete_files( entries )
    assert len( build_records( entries ) ) == 1 and os.listdir( folder ) == [ shim.KEPT_LINES_FILE ] and shim.read_kept_lines( folder ) == [ SECOND ]


def test_an_unreadable_line_gives_nothing_and_the_others_still_give_records():
    """
    Verify a damaged line is skipped.

    Ensures:
        - one record, for the readable line, and no file left

    Raises:
        - AssertionError when the count differs
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" )
    with open( os.path.join( folder, shim.KEPT_LINES_FILE ), "w", encoding="utf-8" ) as file: file.write( "{not json\n" + json.dumps( FIRST ) + "\n" )
    assert read_at_start( build_rows( "idle" ), home )[ 0 ] == 1 and os.listdir( folder ) == []


def test_the_start_writes_the_records_before_kernel_started_and_so_before_the_api_serves():
    """
    Verify the start's order through `main` with the real preparation.

    Ensures:
        - the kernel's log holds one `gate.unreachable` for the row's kept line, before `kernel.started`
        - the kept file is gone by the time the start has returned

    Raises:
        - AssertionError when the order or the record differs
    """
    work = tempfile.mkdtemp()
    with FakeLupin() as lupin:
        root   = build_start_root( work, lupin.url )
        kernel = os.path.join( root[ "home" ], ".lupin", "kernel" )
        os.makedirs( kernel, mode=0o700, exist_ok=True )
        registry = Registry( os.path.join( kernel, "registry.json" ) )
        registry.rows[ "kept0005" ] = build_row( "kept0005", state="idle" )
        registry.flush()
        folder = make_folder( root[ "home" ], "kept0005" ); write_lines( folder, FIRST )
        prepare, _ = build_entry_points( root[ "home" ] )
        code, _ = start_main( root, prepare=prepare )
    records = read_log( root[ "home" ] )
    kinds   = [ record[ "kind" ] for record in records ]
    found   = [ record[ "data" ] for record in records if record[ "kind" ] == "gate.unreachable" ]
    assert code == 0 and kinds.index( "gate.unreachable" ) < kinds.index( "kernel.started" ) and os.listdir( folder ) == []
    assert found == [ { "persona_id": "kept0005", "decision": "deny", "waited_ms": 5, "decided_at": "2026-12-11T20:00:00-05:00" } ]


def test_decided_at_is_a_string_or_none_whatever_the_line_carries():
    """
    Verify the time on the record is normalised as the gate's builder does.

    Ensures:
        - a blank text, a number, a list and a missing time give None; a non-blank text is carried as it came

    Raises:
        - AssertionError when any other value reaches the record
    """
    for at in ( "", "   ", 5, [ 1 ] ):
        assert build_record( "aaaaaaaa", { "decision": "deny", "waited_ms": 1, "at": at } )[ 1 ][ "decided_at" ] is None, at
    assert build_record( "aaaaaaaa", { "decision": "deny", "waited_ms": 1 } )[ 1 ][ "decided_at" ] is None
    assert build_record( "aaaaaaaa", { "decision": "deny", "waited_ms": 1, "at": "2026-12-11T20:00:00-05:00" } )[ 1 ][ "decided_at" ] == "2026-12-11T20:00:00-05:00"


def test_a_file_is_deleted_only_after_its_records_are_written():
    """
    Verify the read leaves the file until the delete, so a failed write gives a duplicate and not a loss.

    Requires:
        - the delete is never reached

    Ensures:
        - the claimed file, with both lines, is still in the folder

    Raises:
        - AssertionError when the file is gone
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" ); write_lines( folder, FIRST, SECOND )
    write_registry( home, build_rows( "idle" ) )
    records, _ = collect_records_at_start( home )
    leftover = os.listdir( folder )
    assert len( records ) == 2 and len( leftover ) == 1 and leftover[ 0 ].startswith( "gate-unreachable.jsonl.kernel" ) and len( shim.read_kept_lines( folder, leftover[ 0 ] ) ) == 2


def test_collecting_deletes_nothing_and_a_claim_of_the_starts_own_is_not_written_over():
    """
    Verify the read leaves every file, a crashed start's own claim included.

    Requires:
        - a claimed file of the start's own name from a crash, and a kept file

    Ensures:
        - both files' lines are collected and both files are still on disk, the kept one renamed to a name no file held

    Raises:
        - AssertionError when a line is lost or a file is gone
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" )
    write_lines( folder, FIRST, name="gate-unreachable.jsonl.kernel" ); write_lines( folder, SECOND )
    entries = collect_kept_lines( build_rows( "idle" ), home )
    assert sorted( line[ "waited_ms" ] for _, _, _, lines in entries for line in lines ) == [ 5, 6 ]
    assert len( os.listdir( folder ) ) == 2 and "gate-unreachable.jsonl.kernel" in os.listdir( folder )


def prepare_start( work, lupin ):
    """
    Build a root whose registry holds one idle row with one kept line.

    Requires:
        - lupin is a running FakeLupin

    Ensures:
        - returns ( root, the persona's state folder, the real `prepare` )

    Raises:
        - nothing
    """
    root   = build_start_root( work, lupin.url )
    kernel = os.path.join( root[ "home" ], ".lupin", "kernel" )
    os.makedirs( kernel, mode=0o700, exist_ok=True )
    registry = Registry( os.path.join( kernel, "registry.json" ) )
    registry.rows[ "kept0005" ] = build_row( "kept0005", state="idle" )
    registry.flush()
    folder = make_folder( root[ "home" ], "kept0005" ); write_lines( folder, FIRST )
    prepare, _ = build_entry_points( root[ "home" ] )
    return root, folder, prepare


def test_the_start_deletes_the_files_only_after_the_records_are_in_the_log( monkeypatch ):
    """
    Verify through `main` that the records are written before the files are deleted.

    Ensures:
        - when `write_started` runs, the file is still on disk, and the record is in the log once `main` returns
        - the file is gone after `main` returns

    Raises:
        - AssertionError when the file is deleted before the write
    """
    seen = []
    real = start.write_started
    async def watch_write( state, home, later_fields, preceding_records=() ):
        """
        Record what the folder holds when the log is written.

        Ensures:
            - delegates to the real `write_started`

        Raises:
            - whatever the real one raises
        """
        seen.append( sorted( os.listdir( folder ) ) )
        return await real( state, home, later_fields, preceding_records )
    monkeypatch.setattr( start, "write_started", watch_write )
    with FakeLupin() as lupin:
        root, folder, prepare = prepare_start( tempfile.mkdtemp(), lupin )
        code, _ = start_main( root, prepare=prepare )
    assert code == 0 and len( seen ) == 1 and len( seen[ 0 ] ) == 1 and seen[ 0 ][ 0 ].startswith( "gate-unreachable.jsonl." )
    assert os.listdir( folder ) == [] and "gate.unreachable" in [ record[ "kind" ] for record in read_log( root[ "home" ] ) ]


def test_a_failure_in_the_write_leaves_the_file_so_no_line_is_lost( monkeypatch ):
    """
    Verify a log that cannot be written leaves the lines on disk.

    Requires:
        - `write_started` raises

    Ensures:
        - the error reaches the caller, and the claimed file with its line is still in the folder

    Raises:
        - AssertionError when the file is gone
    """
    async def fail( state, home, later_fields, preceding_records=() ):
        """
        Fail as a full disk does.

        Ensures:
            - never returns

        Raises:
            - OSError always
        """
        raise OSError( "the log is full" )
    monkeypatch.setattr( start, "write_started", fail )
    with FakeLupin() as lupin:
        root, folder, prepare = prepare_start( tempfile.mkdtemp(), lupin )
        try: start_main( root, prepare=prepare )
        except OSError: pass
        else: raise AssertionError( "the write error was swallowed" )
    left = os.listdir( folder )
    assert len( left ) == 1 and len( shim.read_kept_lines( folder, left[ 0 ] ) ) == 1
