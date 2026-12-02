"""
Console-3: the console spec's Section 6.2 fixture in each view (3, 6 and 7 rows), plus the reader's
segment hop, partial line and socket lookup.
"""

import io
import json
import socketserver
import threading
import itertools
import time

from uhw_kernel import watch

STDERR_LINES = 14

EXPECTED_EVERYTHING = [
    "12:04:01 you: [voice 12:04] push it",
    "12:04:02 ▸ shell git push origin main",
    "12:04:03 │ gate.deny          rule=branch_lock tool=shell call_id=c1",
    "12:04:04 ◂ shell denied",
    "         │ stderr × 14",
    "12:04:06 │ watch.pressure     line=notice ratio=0.61",
    "12:04:08 said: Nothing is pushed yet.",
]


def make_record( clock, kind, data ):
    """Ensures: returns a log envelope line."""
    return json.dumps( { "timestamp": f"2026-12-01T{clock}.000000Z", "kind": kind, "data": data } ) + "\n"


def write_fixture( directory ):
    """Ensures: writes the two segments of the console spec's Section 6.2 fixture, raw objects of different shapes."""
    first  = [
        make_record( "12:04:00", "log.segment", { "reason": "start" } ),
        make_record( "12:04:01", "engine.stdin", { "raw": { "message": { "content": "[voice 12:04] push it" } }, "text_at": [ "message", "content" ] } ),
        make_record( "12:04:02", "engine.frame", { "event_kind": "tool_start", "call_id": "c1", "tool": "shell",
                                                   "raw": { "step_update": { "tool_info": { "command": "git push origin main" } } },
                                                   "text_at": [ "step_update", "tool_info", "command" ] } ),
        make_record( "12:04:03", "gate.deny", { "rule": "branch_lock", "tool": "shell", "call_id": "c1" } ),
    ]
    second = [
        make_record( "12:04:04", "engine.frame", { "event_kind": "tool_end", "call_id": "c1", "raw": { "output": "denied" }, "text_at": [ "output" ] } ),
    ]
    second += [ make_record( "12:04:05", "engine.stderr", { "line": f"warning {number}" } ) for number in range( STDERR_LINES ) ]
    second += [
        make_record( "12:04:06", "watch.pressure", { "line": "notice", "ratio": 0.61 } ),
        make_record( "12:04:08", "engine.frame", { "event_kind": "result", "raw": [ { "text": "Nothing is pushed yet." } ], "text_at": [ 0, "text" ] } ),
    ]
    ( directory / "segment-000001.jsonl" ).write_text( "".join( first ) )
    ( directory / "segment-000002.jsonl" ).write_text( "".join( second ) )


def run_view( directory, view ):
    """Ensures: returns the printed rows of one view."""
    out = io.StringIO()
    watch.watch( directory, view=view, follow=False, out=out )
    return out.getvalue().splitlines()


def test_the_three_views_of_one_fixture_print_3_6_and_7_rows( tmp_path ):
    write_fixture( tmp_path )
    conversation = run_view( tmp_path, "conversation" )
    work         = run_view( tmp_path, "work" )
    everything   = run_view( tmp_path, "everything" )
    assert ( len( conversation ), len( work ), len( everything ) ) == ( 3, 6, 7 )
    assert everything == EXPECTED_EVERYTHING


def test_the_alert_is_in_all_three_views( tmp_path ):
    write_fixture( tmp_path )
    for view in ( "conversation", "work", "everything" ):
        assert any( "gate.deny" in row for row in run_view( tmp_path, view ) ), view


def test_fourteen_stderr_lines_are_one_row_in_everything_only( tmp_path ):
    write_fixture( tmp_path )
    assert sum( "stderr ×" in row for row in run_view( tmp_path, "everything" ) ) == 1
    assert not any( "stderr" in row for row in run_view( tmp_path, "work" ) )


def test_nothing_is_lost_or_repeated_across_the_segment_boundary( tmp_path ):
    write_fixture( tmp_path )
    rows = run_view( tmp_path, "everything" )
    assert len( rows ) == len( set( rows ) )
    assert rows.index( EXPECTED_EVERYTHING[ 2 ] ) + 1 == rows.index( EXPECTED_EVERYTHING[ 3 ] )


def test_a_partial_last_line_is_left_for_the_writer( tmp_path ):
    line = make_record( "12:00:01", "session.spawned", { "workspace": "w" } )
    ( tmp_path / "segment-000001.jsonl" ).write_text( line + line[ :20 ] )
    assert len( list( watch.read_records( tmp_path, follow=False ) ) ) == 1


def take_following( directory, count ):
    """
    Requires:
        - the directory holds at least count complete records

    Ensures:
        - returns the first count records of read_records with follow True, or fewer if the reader stalls for 5 seconds
    """
    taken = []
    reader = threading.Thread( target=lambda: taken.extend( itertools.islice( watch.read_records( directory, poll_seconds=0.01, follow=True ), count ) ), daemon=True )
    reader.start(); reader.join( timeout=5 )
    return taken


def test_following_hops_to_a_newer_segment_already_on_disk( tmp_path ):
    ( tmp_path / "segment-000001.jsonl" ).write_text( make_record( "12:00:01", "session.spawned", { "workspace": "one" } ) )
    ( tmp_path / "segment-000002.jsonl" ).write_text( make_record( "12:00:02", "session.spawned", { "workspace": "two" } ) )
    taken = take_following( tmp_path, 2 )
    assert [ record[ "data" ][ "workspace" ] for record in taken ] == [ "one", "two" ]


def test_following_drops_a_partial_last_line_when_a_newer_segment_exists( tmp_path ):
    line = make_record( "12:00:01", "session.spawned", { "workspace": "one" } )
    ( tmp_path / "segment-000001.jsonl" ).write_text( line + line[ :20 ] )
    ( tmp_path / "segment-000002.jsonl" ).write_text( make_record( "12:00:02", "session.spawned", { "workspace": "two" } ) )
    taken = take_following( tmp_path, 2 )
    assert [ record[ "data" ][ "workspace" ] for record in taken ] == [ "one", "two" ]


def test_following_waits_for_a_writer_to_finish_a_partial_line( tmp_path ):
    line = make_record( "12:00:01", "session.spawned", { "workspace": "one" } )
    path = tmp_path / "segment-000001.jsonl"
    path.write_text( line[ :20 ] )
    taken  = []
    reader = threading.Thread( target=lambda: taken.extend( itertools.islice( watch.read_records( tmp_path, poll_seconds=0.01, follow=True ), 1 ) ), daemon=True )
    reader.start(); time.sleep( 0.1 )
    with path.open( "a" ) as handle: handle.write( line[ 20: ] )
    reader.join( timeout=3 )
    assert [ record[ "data" ][ "workspace" ] for record in taken ] == [ "one" ]


def test_an_empty_directory_ends_when_not_following( tmp_path ):
    assert list( watch.read_records( tmp_path, follow=False ) ) == []


def test_colour_marks_a_kernel_row_by_level():
    block = { "ts": "2026-12-01T12:04:03.000000Z", "role": "kernel", "kind": "kernel", "name": "gate.deny", "text": "x", "level": "alert" }
    assert watch.render( block, True ).startswith( "\033[1;31m" )
    assert "\033" not in watch.render( block, False )


def test_the_log_directory_comes_from_the_kernel_socket( tmp_path ):
    log_directory = tmp_path / "log"
    socket_path   = str( tmp_path / "k.sock" )

    class Handler( socketserver.StreamRequestHandler ):
        def handle( self ):
            request_line = self.rfile.readline().decode()
            while self.rfile.readline() not in ( b"\r\n", b"" ): pass
            body = json.dumps( { "log_dir": str( log_directory ), "path": request_line.split()[ 1 ] } ).encode()
            self.wfile.write( b"HTTP/1.0 200 OK\r\nContent-Length: " + str( len( body ) ).encode() + b"\r\n\r\n" + body )

    server = socketserver.UnixStreamServer( socket_path, Handler )
    thread = threading.Thread( target=server.serve_forever, daemon=True )
    thread.start()
    try:
        assert watch.get_log_directory( "a1b2c3d4", socket_path ) == log_directory
    finally:
        server.shutdown(); server.server_close()


def write_segment( directory, name, records ):
    """Ensures: the segment file holds one complete line for each ( clock, kind, data )."""
    ( directory / name ).write_text( "".join( make_record( clock, kind, data ) for clock, kind, data in records ) )


def test_the_newest_first_reader_gives_the_newest_segment_first_and_each_segment_last_line_first( tmp_path ):
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [ ( "01:00:00", "a.one", {} ), ( "01:00:01", "a.two", {} ) ] )
    write_segment( tmp_path, "2026.12.01-120000.jsonl", [ ( "12:00:00", "b.one", {} ), ( "12:00:01", "b.two", {} ) ] )
    assert [ record[ "kind" ] for record in watch.read_records_newest_first( tmp_path ) ] == [ "b.two", "b.one", "a.two", "a.one" ]


def test_the_newest_first_reader_leaves_a_partial_last_line_and_a_missing_folder_is_empty( tmp_path ):
    line = make_record( "12:00:01", "session.spawned", {} )
    ( tmp_path / "2026.12.01-120000.jsonl" ).write_text( line + line[ :20 ] )
    assert len( list( watch.read_records_newest_first( tmp_path ) ) ) == 1
    assert list( watch.read_records_newest_first( tmp_path / "nowhere" ) ) == []


def test_the_newest_first_reader_reads_a_segment_only_when_the_one_after_it_is_used_up( tmp_path ):
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [ ( "01:00:00", "a.one", {} ) ] )
    write_segment( tmp_path, "2026.12.01-120000.jsonl", [ ( "12:00:00", "b.one", {} ) ] )
    reader = watch.read_records_newest_first( tmp_path )
    assert next( reader )[ "kind" ] == "b.one"
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [ ( "01:00:00", "a.changed", {} ) ] )     # rewritten after the first record was taken
    assert next( reader )[ "kind" ] == "a.changed"                                                 # so it was not read before it was needed


def test_a_ledger_rebuilt_from_a_real_directory_takes_the_newest_ids_and_cursors( tmp_path ):
    from uhw_kernel.inbox import Ledger
    from zoneinfo import ZoneInfo
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [
        ( "01:00:00", "inbox.received", { "kind": "dm" } ), ( "01:00:01", "inbox.written", { "notification_id": "old" } ) ] )
    write_segment( tmp_path, "2026.12.01-120000.jsonl", [
        ( "12:00:00", "inbox.received", { "kind": "dm" } ), ( "12:00:01", "inbox.written", { "notification_id": "new" } ) ] )
    ledger = Ledger( str( tmp_path / "inbox.json" ), ZoneInfo( "America/New_York" ) )
    assert ledger.load( lambda: watch.read_records_newest_first( tmp_path ) ) == { "from_log_lines": 4, "ids_found": 2 }
    assert ledger.acknowledged == [ "old", "new" ]
    assert ledger.dm_cursor == "2026-12-01T12:00:00.000000Z"


def test_the_newest_first_reader_skips_a_complete_line_that_does_not_parse_or_is_no_object( tmp_path ):
    good = make_record( "12:00:00", "inbox.written", { "notification_id": "kept" } )
    ( tmp_path / "2026.12.01-120000.jsonl" ).write_text( good + "not json at all\n" + "[1, 2]\n" + "\n" + make_record( "12:00:02", "inbox.written", { "notification_id": "later" } ) )
    assert [ record[ "data" ][ "notification_id" ] for record in watch.read_records_newest_first( tmp_path ) ] == [ "later", "kept" ]
