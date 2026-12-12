"""
Tests of the start's read of the lines a persona's shim kept and no call carried.

Covers the kept file and every claimed file, on real files in a temporary home. Covers a closed row's folder left alone, the file a shim keeps meanwhile, and the records in the kernel's log before the control API serves.
"""
import asyncio
import json
import os
import signal
import tempfile
import types

from uhw_kernel.kept_lines import RECORD_KIND, build_record, read_kept_lines_at_start
from uhw_kernel.kernel_service import prepare_service, serve_kernel
from uhw_kernel.lifecycle import build_descriptor_names
from uhw_kernel.registry import Registry
from uhw_kernel.shim import jetski_family_hook as shim
from uhw_kernel.tests.test_kernel_service import build_fields, build_row, build_state, build_store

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


def read_at_start( rows, home ):
    """
    Run the start's read with a recording writer.

    Ensures:
        - returns ( count, records ) with the records as ( kind, data ) pairs, in the order written
    """
    records = []
    count   = read_kept_lines_at_start( rows, home, lambda kind, data: records.append( ( kind, data ) ) )
    return count, records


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
    records = []
    count   = read_kept_lines_at_start( build_rows( "idle" ), home, lambda kind, data: records.append( data ), read_lines=read_then_keep )
    assert count == 1 and os.listdir( folder ) == [ shim.KEPT_LINES_FILE ] and shim.read_kept_lines( folder ) == [ SECOND ]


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


def test_the_serving_kernel_writes_the_records_to_its_log_before_it_serves_and_before_any_adopt():
    """
    Verify the start's order with `serve_kernel`.

    Ensures:
        - when the host is asked to adopt, the persona's kept file is already gone
        - the kernel's log holds one `gate.unreachable` for the row, with `persona_id`, after the start

    Raises:
        - AssertionError when the file is still there at adoption or the record is missing
    """
    home     = tempfile.mkdtemp()
    os.makedirs( os.path.join( home, ".lupin", "kernel" ) )
    registry = Registry( os.path.join( home, ".lupin", "kernel", "registry.json" ) )
    registry.rows = { "kept0005": build_row( "kept0005", process_id=os.getpid() ) }
    registry.flush()
    folder   = make_folder( os.path.join( home ), "kept0005" ); write_lines( folder, FIRST )
    store, _ = build_store( { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "3", "LISTEN_FDNAMES": ":".join( build_descriptor_names( "kept0005" ) ) } )
    context  = prepare_service( build_state(), home, store=store )
    seen     = []
    async def adopt( row, descriptors ):
        """Ensures: the folder's content at adoption is recorded."""
        seen.append( os.listdir( folder ) )
        return True
    async def wait_for_stop( stop ):
        """Ensures: returns once the stop is set."""
        await stop.wait()
    async def close_sockets():
        """Ensures: nothing; the stand-in holds no socket."""
    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={}, use_scope=False, read_settings=lambda: {}, adopt=adopt, stop_for_kernel=unused, write_persona_record=unused,
                                    resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused,
                                    deliver=unused, build_capacity=unused, build_quota=unused, run_memory_sampler=wait_for_stop, close_sockets=close_sockets,
                                    start_open_sockets=lambda: [], run_memento_verify=lambda now: { "due": [] }, count_sockets=lambda: { "connected": 0, "total": 0 } )
    async def scenario():
        """Ensures: the kernel served until ready, then restarted."""
        ready = asyncio.Event()
        task  = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=ready.set, host=host ) )
        await asyncio.wait_for( ready.wait(), 10 )
        os.kill( os.getpid(), signal.SIGUSR1 )
        assert await asyncio.wait_for( task, 10 ) == "restart"
    asyncio.run( scenario() )
    lines = [ json.loads( line ) for name in sorted( os.listdir( context.log_directory ) ) if name.endswith( ".jsonl" )
              for line in open( os.path.join( context.log_directory, name ), encoding="utf-8" ).read().splitlines() ]
    found = [ line[ "data" ] for line in lines if line[ "kind" ] == "gate.unreachable" ]
    assert seen == [ [] ] and found == [ { "persona_id": "kept0005", "decision": "deny", "waited_ms": 5, "decided_at": "2026-12-11T20:00:00-05:00" } ]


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
    Verify a failed write leaves the file, so a crash gives a duplicate and not a loss.

    Requires:
        - the record writer raises on the first line

    Ensures:
        - the error reaches the caller and the claimed file, with both lines, is still in the folder

    Raises:
        - AssertionError when the file is gone or the error is swallowed
    """
    home   = tempfile.mkdtemp()
    folder = make_folder( home, "aaaaaaaa" ); write_lines( folder, FIRST, SECOND )
    def fail( kind, data ):
        """Raises: OSError always."""
        raise OSError( "the log is full" )
    try: read_kept_lines_at_start( build_rows( "idle" ), home, fail )
    except OSError: pass
    else: raise AssertionError( "the write error was swallowed" )
    leftover = [ name for name in os.listdir( folder ) ]
    assert leftover == [ "gate-unreachable.jsonl.kernel" ] and len( shim.read_kept_lines( folder, leftover[ 0 ] ) ) == 2
