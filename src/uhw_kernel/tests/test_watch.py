"""
Tests for the watch views, log segment readers, and kernel socket lookup.

Covers the conversation, work, and everything views (3, 6, and 7 rows) across a two-segment fixture. Also exercises segment hops, partial lines, newest-first reading, and socket lookup.
"""

import io
import json
import socketserver
import threading
import itertools
import time
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import watch
from uhw_kernel.control_api import KernelError
from uhw_kernel.tests.start_support import build_start_root

ZONE         = ZoneInfo( "America/New_York" )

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
    """Ensures: returns a log envelope line stamped with local time `clock`."""
    return json.dumps( { "timestamp": f"2026-12-01T{clock}.000000-05:00", "kind": kind, "data": data } ) + "\n"


def write_fixture( directory ):
    """
    Write the two-segment JSONL fixture with varied raw record shapes.

    Requires:
        - `directory` is an existing writable `Path`.

    Ensures:
        - `segment-000001.jsonl` and `segment-000002.jsonl` are written in `directory`.
        - Records cover log, stdin, frame, gate, stderr, and pressure events with varied raw payload shapes.

    Raises:
        - nothing
    """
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
    watch.watch( directory, ZONE, view=view, follow=False, out=out )
    return out.getvalue().splitlines()


def test_the_three_views_of_one_fixture_print_3_6_and_7_rows( tmp_path ):
    """
    Verify that the three watch views emit 3, 6, and 7 rows for one fixture.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The conversation, work, and everything views return 3, 6, and 7 rows.
        - The everything view matches the expected rows.

    Raises:
        - AssertionError when row counts or everything-view rows differ from expected.
    """
    write_fixture( tmp_path )
    conversation = run_view( tmp_path, "conversation" )
    work         = run_view( tmp_path, "work" )
    everything   = run_view( tmp_path, "everything" )
    assert ( len( conversation ), len( work ), len( everything ) ) == ( 3, 6, 7 )
    assert everything == EXPECTED_EVERYTHING


def test_the_alert_is_in_all_three_views( tmp_path ):
    """
    Verify that the gate.deny alert appears in all three watch views.

    Requires:
        - tmp_path is a writable directory.

    Ensures:
        - Each of the conversation, work, and everything views contains a gate.deny row.

    Raises:
        - AssertionError when any view omits the gate.deny alert.
    """
    write_fixture( tmp_path )
    for view in ( "conversation", "work", "everything" ):
        assert any( "gate.deny" in row for row in run_view( tmp_path, view ) ), view


def test_fourteen_stderr_lines_are_one_row_in_everything_only( tmp_path ):
    """
    Verify stderr lines appear as one row in the everything view and not in work.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The everything view contains exactly one row with a collapsed stderr marker.
        - The work view contains no stderr rows.

    Raises:
        - AssertionError when the rendered views do not match the expected stderr counts.
    """
    write_fixture( tmp_path )
    assert sum( "stderr ×" in row for row in run_view( tmp_path, "everything" ) ) == 1
    assert not any( "stderr" in row for row in run_view( tmp_path, "work" ) )


def test_nothing_is_lost_or_repeated_across_the_segment_boundary( tmp_path ):
    """
    Verify the everything view has no duplicates and stays contiguous across segments.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - All returned rows from the everything view are unique.
        - The fourth expected item immediately follows the third expected item in the output.

    Raises:
        - AssertionError when duplicate rows appear or the boundary items are not adjacent.
    """
    write_fixture( tmp_path )
    rows = run_view( tmp_path, "everything" )
    assert len( rows ) == len( set( rows ) )
    assert rows.index( EXPECTED_EVERYTHING[ 2 ] ) + 1 == rows.index( EXPECTED_EVERYTHING[ 3 ] )


def test_a_partial_last_line_is_left_for_the_writer( tmp_path ):
    """
    Verify that read_records ignores an incomplete trailing line in a segment file.

    Requires:
        - tmp_path is a writable directory provided by pytest.

    Ensures:
        - Only the complete record is yielded when a segment ends with a partial line.

    Raises:
        - nothing
    """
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
    """
    Verify that following reads across two existing segment files in order.

    Requires:
        - `tmp_path` is a writable directory provided by pytest.

    Ensures:
        - `take_following` yields records from `segment-000001.jsonl` then `segment-000002.jsonl`.

    Raises:
        - AssertionError when the yielded workspace sequence does not match `["one", "two"]`.
    """
    ( tmp_path / "segment-000001.jsonl" ).write_text( make_record( "12:00:01", "session.spawned", { "workspace": "one" } ) )
    ( tmp_path / "segment-000002.jsonl" ).write_text( make_record( "12:00:02", "session.spawned", { "workspace": "two" } ) )
    taken = take_following( tmp_path, 2 )
    assert [ record[ "data" ][ "workspace" ] for record in taken ] == [ "one", "two" ]


def test_following_drops_a_partial_last_line_when_a_newer_segment_exists( tmp_path ):
    """
    Verify following drops a truncated trailing line when a newer segment exists.

    Requires:
        - tmp_path is an empty temporary directory.

    Ensures:
        - Two complete records from consecutive segments are yielded while the partial line is skipped.

    Raises:
        - AssertionError when the yielded workspace sequence does not match the expected order.
    """
    line = make_record( "12:00:01", "session.spawned", { "workspace": "one" } )
    ( tmp_path / "segment-000001.jsonl" ).write_text( line + line[ :20 ] )
    ( tmp_path / "segment-000002.jsonl" ).write_text( make_record( "12:00:02", "session.spawned", { "workspace": "two" } ) )
    taken = take_following( tmp_path, 2 )
    assert [ record[ "data" ][ "workspace" ] for record in taken ] == [ "one", "two" ]


def test_following_waits_for_a_writer_to_finish_a_partial_line( tmp_path ):
    """
    Verify that following mode waits for a partial JSONL line to be completed.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - `watch.read_records` yields the parsed record once the remaining bytes are appended.

    Raises:
        - `AssertionError` when the yielded record does not match the expected workspace.
    """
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
    """
    Verify read_records yields no records for an empty directory when not following.

    Requires:
        - tmp_path is an empty directory.

    Ensures:
        - watch.read_records yields an empty sequence when follow is False.

    Raises:
        - AssertionError when watch.read_records yields any record.
    """
    assert list( watch.read_records( tmp_path, follow=False ) ) == []


def test_colour_marks_a_kernel_row_by_level():
    """
    Verify that watch.render colours a kernel alert row only when colour is enabled.

    Ensures:
        - An alert kernel block starts with the bold red ANSI escape sequence when colour is enabled.
        - The rendered output contains no ANSI escape sequences when colour is disabled.

    Raises:
        - AssertionError when either rendered output check fails.
    """
    block = { "ts": "2026-12-01T12:04:03.000000Z", "role": "kernel", "kind": "kernel", "name": "gate.deny", "text": "x", "level": "alert" }
    assert watch.render( block, True, ZONE ).startswith( "\033[1;31m" )
    assert "\033" not in watch.render( block, False, ZONE )


def test_the_log_directory_comes_from_the_kernel_socket( tmp_path ):
    """
    Verify watch.get_log_directory resolves the log directory from a Unix domain socket.

    Starts a local Unix stream server that responds to HTTP requests with a JSON payload containing the expected log directory path.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - watch.get_log_directory returns the log directory reported by the mock kernel socket.
        - The temporary Unix stream server is shut down and closed after the assertion.

    Raises:
        - AssertionError when the returned path does not match the mock server response.
    """
    log_directory = tmp_path / "log"
    socket_path   = str( tmp_path / "k.sock" )

    class Handler( socketserver.StreamRequestHandler ):
        """
        Serve a minimal HTTP 200 JSON response containing the log directory and request path.

        Reads the request line and drains headers before writing an HTTP/1.0 200 response.
        The JSON body contains `log_dir` and the requested `path`.
        """
        def handle( self ):
            """
            Respond to an HTTP request with JSON containing the log directory and request path.

            Requires:
                - `self.rfile` yields an HTTP request line with at least two whitespace-separated tokens.
                - `self.wfile` is writable.

            Ensures:
                - Drains header lines from `self.rfile` until a blank line or EOF.
                - Writes an HTTP/1.0 200 OK response with a JSON body containing `log_dir` and `path`.

            Raises:
                - IndexError when the request line has fewer than two whitespace-separated tokens.
                - UnicodeDecodeError when the request line is not valid UTF-8.
            """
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
    """
    Verify read_records_newest_first yields newest segments and trailing lines first.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Two timestamped JSONL segments are written and read back in newest-first order.

    Raises:
        - AssertionError when the returned record kinds do not match the expected reverse order.
    """
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [ ( "01:00:00", "a.one", {} ), ( "01:00:01", "a.two", {} ) ] )
    write_segment( tmp_path, "2026.12.01-120000.jsonl", [ ( "12:00:00", "b.one", {} ), ( "12:00:01", "b.two", {} ) ] )
    assert [ record[ "kind" ] for record in watch.read_records_newest_first( tmp_path ) ] == [ "b.two", "b.one", "a.two", "a.one" ]


def test_the_newest_first_reader_leaves_a_partial_last_line_and_a_missing_folder_is_empty( tmp_path ):
    """
    Verify newest-first reading skips a partial last line and handles a missing folder.

    Requires:
        - tmp_path is a writable directory path.

    Ensures:
        - Complete records are yielded while a trailing truncated JSON line is ignored.
        - Reading from a nonexistent directory yields an empty sequence.

    Raises:
        - AssertionError when a truncated line is yielded or a missing folder is non-empty.
    """
    line = make_record( "12:00:01", "session.spawned", {} )
    ( tmp_path / "2026.12.01-120000.jsonl" ).write_text( line + line[ :20 ] )
    assert len( list( watch.read_records_newest_first( tmp_path ) ) ) == 1
    assert list( watch.read_records_newest_first( tmp_path / "nowhere" ) ) == []


def test_the_newest_first_reader_reads_a_segment_only_when_the_one_after_it_is_used_up( tmp_path ):
    """
    Verify that the newest-first reader defers reading older segments until needed.

    Rewrites the older segment after consuming the newer one and checks that the reader sees the updated record.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The reader yields the updated record from the older segment.

    Raises:
        - AssertionError when the reader prefetches the older segment or yields an unexpected record.
    """
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [ ( "01:00:00", "a.one", {} ) ] )
    write_segment( tmp_path, "2026.12.01-120000.jsonl", [ ( "12:00:00", "b.one", {} ) ] )
    reader = watch.read_records_newest_first( tmp_path )
    assert next( reader )[ "kind" ] == "b.one"
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [ ( "01:00:00", "a.changed", {} ) ] )     # rewritten after the first record was taken
    assert next( reader )[ "kind" ] == "a.changed"                                                 # so it was not read before it was needed


def test_a_ledger_rebuilt_from_a_real_directory_takes_the_newest_ids_and_cursors( tmp_path ):
    """
    Verify rebuilding a ledger from segment files loads all IDs and the newest cursor.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - All acknowledged notification IDs across both segments are restored in order.
        - The DM cursor matches the newest received record timestamp.

    Raises:
        - nothing
    """
    from uhw_kernel.inbox import Ledger
    from zoneinfo import ZoneInfo
    write_segment( tmp_path, "2026.12.01-000000.jsonl", [
        ( "01:00:00", "inbox.received", { "kind": "dm" } ), ( "01:00:01", "inbox.written", { "notification_id": "old" } ) ] )
    write_segment( tmp_path, "2026.12.01-120000.jsonl", [
        ( "12:00:00", "inbox.received", { "kind": "dm" } ), ( "12:00:01", "inbox.written", { "notification_id": "new" } ) ] )
    ledger = Ledger( str( tmp_path / "inbox.json" ), ZoneInfo( "America/New_York" ) )
    assert ledger.load( lambda: watch.read_records_newest_first( tmp_path ) ) == { "from_log_lines": 4, "ids_found": 2 }
    assert ledger.acknowledged == [ "old", "new" ]
    assert ledger.dm_cursor == "2026-12-01T12:00:00.000000-05:00"


def test_the_newest_first_reader_skips_a_complete_line_that_does_not_parse_or_is_no_object( tmp_path ):
    """
    Verify read_records_newest_first skips invalid JSON, non-object JSON, and blank lines.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Valid JSON object records are returned in newest-first order.
        - Malformed lines, JSON arrays, and empty lines are ignored.

    Raises:
        - AssertionError when the returned notification IDs do not match the expected order.
    """
    good = make_record( "12:00:00", "inbox.written", { "notification_id": "kept" } )
    ( tmp_path / "2026.12.01-120000.jsonl" ).write_text( good + "not json at all\n" + "[1, 2]\n" + "\n" + make_record( "12:00:02", "inbox.written", { "notification_id": "later" } ) )
    assert [ record[ "data" ][ "notification_id" ] for record in watch.read_records_newest_first( tmp_path ) ] == [ "later", "kept" ]


def test_a_line_written_before_the_change_with_z_shows_the_local_hour():
    """
    Verify that render shows a `Z` line at the local hour and a local line as written.

    Ensures:
        - a line stamped 17:04:03Z shows 12:04:03 in the winter zone
        - the same instant written with its offset shows the same clock
        - a summer instant shows the summer offset's hour

    Raises:
        - AssertionError when a clock differs
    """
    block = { "ts": "2026-12-01T17:04:03.000000Z", "role": "kernel", "kind": "kernel", "name": "gate.deny", "text": "x", "level": "alert" }
    assert watch.render( block, False, ZONE ).startswith( "12:04:03 " )
    assert watch.render( { **block, "ts": "2026-12-01T12:04:03.250000-05:00" }, False, ZONE ).startswith( "12:04:03 " )
    assert watch.render( { **block, "ts": "2026-07-01T16:04:03Z" }, False, ZONE ).startswith( "12:04:03 " )


def test_a_line_with_a_bad_timestamp_prints_the_text_cut_and_the_view_goes_on():
    """
    Verify that render does not end the watch for a ts that is no time.

    Ensures:
        - a ts of `2026-12-01T12:04:xx` shows the characters 11 to 19 of the text
        - a ts that is not a text shows an empty clock, and no error is raised

    Raises:
        - AssertionError when a row differs
    """
    block = { "ts": "2026-12-01T12:04:xx.000000", "role": "kernel", "kind": "kernel", "name": "gate.deny", "text": "x", "level": "alert" }
    assert watch.render( block, False, ZONE ).startswith( "12:04:xx " )
    assert watch.render( { **block, "ts": None }, False, ZONE ).startswith( " │ gate.deny" )


def test_the_zone_is_read_from_the_settings_and_the_banner_goes_to_standard_error( tmp_path, capsys ):
    """
    Verify watch.read_zone on the start-test settings fixture.

    Requires:
        - tmp_path is a writable temporary directory.
        - capsys captures standard output and standard error.

    Ensures:
        - returns the zone of `app timezone`
        - standard output stays empty, so a piped watch holds the log view alone

    Raises:
        - AssertionError when the zone differs or anything reaches standard output
    """
    root = build_start_root( tmp_path, "http://127.0.0.1:1", edits={ "app timezone": "America/New_York" } )
    zone = watch.read_zone( root[ "environment" ], reset_singleton=True )
    assert zone == ZONE
    assert capsys.readouterr().out == ""


def test_an_unset_launch_variable_is_read_as_the_installed_units_value( tmp_path ):
    """
    Verify watch.read_zone uses the unit's launch value when the variable is unset.

    Ensures:
        - with the variable removed, the zone of `app timezone` is returned, as with it set
        - the default equals the unit template's value with the installer's block filled in

    Raises:
        - AssertionError when the zone differs or the default and the unit disagree
    """
    from pathlib import Path
    from uhw_kernel.lupin_root import DEFAULT_LAUNCH, LAUNCH_VARIABLE
    root        = build_start_root( tmp_path, "http://127.0.0.1:1", edits={ "app timezone": "America/New_York" } )
    environment = { key: value for key, value in root[ "environment" ].items() if key != LAUNCH_VARIABLE }
    assert watch.read_zone( environment, reset_singleton=True ) == ZONE
    unit = ( Path( watch.__file__ ).parent / "lupin-kernel.service" ).read_text( encoding="utf-8" )
    assert f'Environment="{LAUNCH_VARIABLE}={DEFAULT_LAUNCH.replace( "Lupin:+Testing", "__SETTINGS_BLOCK__" )}"' in unit


def test_a_missing_or_unknown_zone_is_refused_not_guessed( tmp_path ):
    """
    Verify watch.read_zone refuses a missing `app timezone` and an unknown zone name.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - each case raises KernelError `internal_error` naming the setting

    Raises:
        - AssertionError when a case does not raise
    """
    for edit in ( None, "Washington" ):
        root = build_start_root( tmp_path / str( edit ), "http://127.0.0.1:1", edits={ "app timezone": edit } )
        with pytest.raises( KernelError ) as refused: watch.read_zone( root[ "environment" ], reset_singleton=True )
        assert "app timezone" in str( refused.value.message )
