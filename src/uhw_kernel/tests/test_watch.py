"""
Tests for the watch views, segment readers, socket lookup, and each line's clock.

Covers the conversation, work, and everything views (3, 6, and 8 rows; the `log.segment` row is `info` since row 197) across a two-segment fixture. Also exercises segment hops, partial lines, newest-first reading, and socket lookup.
"""

import inspect
import io
import json
import socketserver
import threading
import itertools
import time
import unittest

import pytest

from uhw_kernel import watch
from uhw_kernel.log.segment_reader import read_records_newest_first

STDERR_LINES = 14

EXPECTED_EVERYTHING = [
    "12:04:00 │ log.segment        reason=start",          # row 197: `log.segment` is `info`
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
    watch.watch( directory, view=view, follow=False, out=out )
    return out.getvalue().splitlines()


def test_the_three_views_of_one_fixture_print_3_6_and_8_rows( tmp_path ):
    """
    Verify that the three watch views emit 3, 6, and 8 rows for one fixture.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The conversation, work, and everything views return 3, 6, and 8 rows (Section 6.2 printed 7; row 197 levels `log.segment` at info, so it shows in `everything`).
        - The everything view matches the expected rows.

    Raises:
        - AssertionError when row counts or everything-view rows differ from expected.
    """
    write_fixture( tmp_path )
    conversation = run_view( tmp_path, "conversation" )
    work         = run_view( tmp_path, "work" )
    everything   = run_view( tmp_path, "everything" )
    assert ( len( conversation ), len( work ), len( everything ) ) == ( 3, 6, 8 )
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
    assert watch.render( block, True ).startswith( "\033[1;31m" )
    assert "\033" not in watch.render( block, False )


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
    assert [ record[ "kind" ] for record in read_records_newest_first( tmp_path ) ] == [ "b.two", "b.one", "a.two", "a.one" ]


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
    assert len( list( read_records_newest_first( tmp_path ) ) ) == 1
    assert list( read_records_newest_first( tmp_path / "nowhere" ) ) == []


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
    reader = read_records_newest_first( tmp_path )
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
    assert ledger.load( lambda: read_records_newest_first( tmp_path ) ) == { "from_log_lines": 4, "ids_found": 2 }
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
    assert [ record[ "data" ][ "notification_id" ] for record in read_records_newest_first( tmp_path ) ] == [ "later", "kept" ]


def test_a_row_shows_the_clock_its_line_carries_and_a_z_line_is_not_converted():
    """
    Verify that render shows each line's own clock and marks a `Z` line (row 268).

    A `Z` line is not converted.

    Ensures:
        - a line stamped 17:04:03Z shows 17:04:03Z, as written
        - a line written with an offset shows its own clock, whatever the offset
        - a summer `Z` line is shown as written too

    Raises:
        - AssertionError when a clock differs
    """
    block = { "ts": "2026-12-01T17:04:03.000000Z", "role": "kernel", "kind": "kernel", "name": "gate.deny", "text": "x", "level": "alert" }
    assert watch.render( block, False ).startswith( "17:04:03Z │ " )
    assert watch.render( { **block, "ts": "2026-12-01T12:04:03.250000-05:00" }, False ).startswith( "12:04:03 │ " )
    assert watch.render( { **block, "ts": "2026-12-01T09:04:03.250000-08:00" }, False ).startswith( "09:04:03 │ " )
    assert watch.render( { **block, "ts": "2026-07-01T16:04:03Z" }, False ).startswith( "16:04:03Z │ " )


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
    assert watch.render( block, False ).startswith( "12:04:xx " )
    assert watch.render( { **block, "ts": None }, False ).startswith( " │ gate.deny" )


def test_the_watch_reads_no_settings_and_names_no_settings_block():
    """
    Verify that the watch reads no settings and names no default block (row 268).

    Ensures:
        - `watch.read_zone`, `lupin_root.DEFAULT_BLOCK` and `lupin_root.DEFAULT_LAUNCH` do not exist
        - `watch.render` and `watch.watch` take no zone
        - the watch module names neither `LUPIN_ROOT` nor the launch variable

    Raises:
        - AssertionError when any of them is still there
    """
    from uhw_kernel import lupin_root
    assert not hasattr( watch, "read_zone" )
    assert not hasattr( lupin_root, "DEFAULT_BLOCK" ) and not hasattr( lupin_root, "DEFAULT_LAUNCH" )
    assert "zone" not in inspect.signature( watch.render ).parameters and "zone" not in inspect.signature( watch.watch ).parameters
    source = inspect.getsource( watch )
    assert "LUPIN_ROOT" not in source and "LUPIN_CONFIG_MGR_CLI_ARGS" not in source and "LAUNCH_VARIABLE" not in source


class TheClockOfALine( unittest.TestCase ):
    """The clock cut from a line's own `timestamp`."""

    def test_a_line_with_an_offset_gives_its_own_local_clock( self ):
        """
        Ensures:
            - a line with an offset shows the hour, minute and second it carries
        """
        self.assertEqual( watch.cut_clock( "2026-12-06T21:05:26.123456-05:00" ), "21:05:26" )

    def test_summer_time_and_winter_time_are_each_shown_as_written( self ):
        """
        Ensures:
            - the repeated hour of the autumn change shows as written under either offset
        """
        self.assertEqual( watch.cut_clock( "2026-11-01T01:30:00.000000-04:00" ), "01:30:00" )
        self.assertEqual( watch.cut_clock( "2026-11-01T01:30:00.000000-05:00" ), "01:30:00" )

    def test_a_line_with_no_fraction_is_read_too( self ):
        """
        Ensures:
            - a timestamp without fractional seconds is cut the same way
        """
        self.assertEqual( watch.cut_clock( "2026-12-06T21:05:26-05:00" ), "21:05:26" )

    def test_a_line_written_with_z_is_shown_as_written_and_marked( self ):
        """
        Ensures:
            - a `Z` line shows its clock unconverted, followed by `Z`
        """
        self.assertEqual( watch.cut_clock( "2026-12-05T23:00:00.000000Z" ), "23:00:00Z" )
        self.assertTrue( watch.cut_clock( "2026-12-05T23:00:00Z" ).endswith( watch.UTC_MARK ) )

    def test_a_line_from_another_zone_is_not_converted( self ):
        """
        Ensures:
            - a line written in another zone shows its own clock, not the watcher's
        """
        self.assertEqual( watch.cut_clock( "2026-12-06T18:05:26.000000-08:00" ), "18:05:26" )

    def test_what_is_no_time_never_raises( self ):
        """
        Ensures:
            - text that is no time gives its characters 11 to 19; no value raises
        """
        self.assertEqual( watch.cut_clock( "not a time at all, but long enough" ), "at all, " )
        for value in ( None, 7, "", "short" ): self.assertIsInstance( watch.cut_clock( value ), str )

    def test_no_clock_and_no_setting_is_read( self ):
        """
        Ensures:
            - `cut_clock`'s code uses no clock or zone and reads no environment or file
        """
        source = inspect.getsource( watch.cut_clock )
        for word in ( "import time", "datetime", "zoneinfo", "environ", "open(" ): self.assertNotIn( word, source.split( '"""', 2 )[ 2 ], word )


def test_following_a_half_written_line_with_a_multibyte_character_yields_it_whole( tmp_path ):
    """
    Verify that a line cut inside a multibyte character is read whole once finished.

    Requires:
        - `tmp_path` is a writable directory provided by pytest.

    Ensures:
        - the reader yields the record, with its "café │ …" text intact, and does not raise.

    Raises:
        - nothing
    """
    full    = make_record( "12:00:01", "voice.posted", { "line": "café │ …" } ).replace( "\\u00e9", "é" ).replace( "\\u2502", "│" ).replace( "\\u2026", "…" )
    encoded = full.encode( "utf-8" )
    cut     = encoded.index( "│".encode( "utf-8" ) ) + 1             # inside the three bytes of the box-drawing bar
    segment = tmp_path / "segment-000001.jsonl"
    segment.write_bytes( encoded[ :cut ] )
    taken   = []
    reader  = threading.Thread( target=lambda: taken.extend( itertools.islice( watch.read_records( tmp_path, poll_seconds=0.01, follow=True ), 1 ) ), daemon=True )
    reader.start(); time.sleep( 0.1 )                                 # the reader has seen the fragment and gone back to its start
    with segment.open( "ab" ) as handle: handle.write( encoded[ cut: ] )
    reader.join( timeout=5 )
    assert [ record[ "data" ][ "line" ] for record in taken ] == [ "café │ …" ]
