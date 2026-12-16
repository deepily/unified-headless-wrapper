"""
Tests for SessionLog writer paths, redaction, and size caps using test fakes.
"""
import asyncio
import hashlib
import json
import re
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import session_log
from uhw_kernel.kernel_clock import read_seconds
from uhw_kernel.kernel_service import read_previous_run
from uhw_kernel.log.segment_reader import read_records_newest_first
from uhw_kernel.session_log import CATALOGUE, LogSettings, SessionLog, cap_data, is_durable_kind

ZONE         = ZoneInfo( "America/New_York" )
SETTINGS     = LogSettings( segment_max_megabytes=1, frame_max_kilobytes=1024 )
IDENTITY     = { "kernel_version": "0.1", "engine": "agy", "engine_version": "1.5.20", "model": "fable-5.2-high" }
FLEET_KEY    = "ck_live_" + "a1B2_-" * 12
ENVELOPE_KEYS = [ "timestamp", "monotonic", "sequence", "persona_id", "turn_id", "kind", "data" ]


class FakeClock:
    """
    Deterministic test clock providing controllable wall time and monotonic ticks.

    Wall time starts at a local time in the test zone and advances only via step(). Each monotonic() call increments an internal counter by 0.001 seconds.
    """
    def __init__( self, start="2026-12-01T12:00:00" ):
        """
        Initialize the clock from an ISO timestamp read as local time in the test zone.

        Requires:
            - start is a valid ISO timestamp string with no offset.

        Ensures:
            - self.now holds the POSIX timestamp of start in the test zone.
            - self.ticks is set to 0.0.

        Raises:
            - ValueError when start is not a valid ISO timestamp string.
        """
        self.now   = read_seconds( start, ZONE )
        self.ticks = 0.0
    def time( self ):
        """
        Return the current value of self.now.

        Ensures:
            - returns the value currently stored in self.now

        Raises:
            - nothing
        """
        return self.now
    def monotonic( self ):
        """
        Advance self.ticks by 0.001 and return the updated value.

        Requires:
            - `self.ticks` is initialized to a numeric value.

        Ensures:
            - `self.ticks` increases by 0.001.
            - Returns the new `self.ticks` value.

        Raises:
            - nothing
        """
        self.ticks += 0.001; return self.ticks
    def step( self, seconds ):
        """
        Advance the clock by the given number of seconds.

        Ensures:
            - `self.now` is incremented by `seconds`.

        Raises:
            - nothing
        """
        self.now += seconds


def run( coroutine ):
    """
    Execute a coroutine on a fresh event loop and return its result.

    Requires:
        - `coroutine` is a coroutine object.
        - No asyncio event loop is running in the current thread.

    Ensures:
        - Returns the value produced by `coroutine`.

    Raises:
        - RuntimeError when an event loop is already running in the current thread.
        - Any exception raised by `coroutine`.
    """
    return asyncio.run( coroutine )


def read_records( directory ):
    """
    Read and validate all .jsonl records from a directory.

    Files are read in sorted filename order and split on trailing newlines.

    Requires:
        - `directory` is a `Path` pointing to a readable directory.

    Ensures:
        - Returns parsed record dicts ordered by filename and line order.
        - Every returned record has a `"kind"` value in the known catalogue.

    Raises:
        - `AssertionError` when a record `"kind"` is not in the known catalogue.
        - `json.JSONDecodeError` when a line is not valid JSON.
        - `KeyError` when a record lacks a `"kind"` field.
    """
    records = []
    for path in sorted( directory.glob( "*.jsonl" ) ):
        for line in path.read_text( encoding="utf-8" ).split( "\n" )[ :-1 ]:
            record = json.loads( line )
            assert record[ "kind" ] in CATALOGUE, record[ "kind" ]          # Log-1: every kind written is in Section 4
            records.append( record )
    return records


def open_log( directory, clock=None, settings=SETTINGS ):
    """
    Open a SessionLog in directory with test defaults.

    Uses a fixed test session ID and the module default identity. Instantiates a fresh FakeClock when clock is None.

    Requires:
        - directory is a valid path for SessionLog

    Ensures:
        - returns a SessionLog configured with the given directory, settings, clock, and test identity

    Raises:
        - nothing
    """
    return SessionLog( directory, "a1b2c3d4", settings, clock=clock if clock is not None else FakeClock(), identity=IDENTITY, zone=ZONE )


# ---------------------------------------------------------------- Log-1

def test_log_1_envelope_has_the_seven_fields_in_order_and_typed( tmp_path ):
    """
    Verify that session log envelopes contain all seven fields in order with valid types.

    Starts a log, appends two events with and without a turn ID, and inspects the written records.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Every record has keys matching the expected envelope keys in order.
        - Timestamps are local time in the zone with their offset, to the microsecond; monotonic is float, sequence is int, and data is dict.
        - Persona ID, turn IDs, and sequential numbering match the written events, and each event kind is in the catalogue.

    Raises:
        - AssertionError when any envelope field, type, or value check fails.
    """
    async def go():
        """
        Open a session log, append two sample events, and close it.

        Ensures:
            - Starts the session log opened in tmp_path.
            - Appends a session.state event for turn 3 and an engine.stderr event.
            - Closes the log before returning.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "session.state", { "from": "idle", "to": "busy", "reason": "envelope" }, turn_id=3 )
        await log.append( "engine.stderr", { "line": "hello" } )
        await log.close()
    run( go() )
    records = read_records( tmp_path )
    for record in records:
        assert list( record ) == ENVELOPE_KEYS
        assert re.fullmatch( r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}[+-]\d\d:\d\d", record[ "timestamp" ] )
        assert record[ "timestamp" ] == "2026-12-01T12:00:00.000000-05:00"                # local time in the zone, its offset kept
        assert isinstance( record[ "monotonic" ], float ) and isinstance( record[ "sequence" ], int )
        assert record[ "persona_id" ] == "a1b2c3d4" and isinstance( record[ "data" ], dict )
        assert record[ "kind" ] in CATALOGUE
    assert [ record[ "turn_id" ] for record in records ] == [ None, 3, None ]
    assert [ record[ "sequence" ] for record in records ] == [ 1, 2, 3 ]


def test_log_1_first_line_of_a_segment_is_log_segment_with_its_chain( tmp_path ):
    """
    Verify the first record of a new log segment is a log.segment header with chain fields.

    Requires:
        - tmp_path is a writable directory.

    Ensures:
        - Opening, starting, and closing a log writes a log.segment record first.
        - The record payload contains version, engine, model, null previous segment, first sequence 1, and start reason.

    Raises:
        - AssertionError when the first record kind or payload does not match the expected header.
    """
    async def go():
        """
        Open, start, and close a session log in the temporary directory.

        Ensures:
            - The session log is started and then closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.close()
    run( go() )
    first = read_records( tmp_path )[ 0 ]
    assert first[ "kind" ] == "log.segment"
    assert first[ "data" ] == { "schema_version": 1, "kernel_version": "0.1", "engine": "agy", "engine_version": "1.5.20",
                                "model": "fable-5.2-high", "previous_segment": None, "first_sequence": 1, "reason": "start" }


def test_log_1_sequence_is_strictly_increasing_across_a_size_roll_a_day_roll_and_a_restart( tmp_path ):
    """
    Verify sequence numbers and segment links across size rolls, day rolls, and restarts.

    Requires:
        - tmp_path is a writable empty directory provided by pytest.

    Ensures:
        - Record sequences form a contiguous range starting at 1 across all segments.
        - Segment headers record reasons start, size, day, and start in order.
        - Each segment links previous_segment to the prior JSONL file and sets first_sequence.

    Raises:
        - AssertionError when sequence numbering, roll reasons, or segment links fail.
    """
    clock = FakeClock( "2026-12-01T23:59:00" )
    async def first_run():
        """
        Write three events across size and day segment rolls, then close the log.

        Requires:
            - `tmp_path` and `clock` are bound in the enclosing test scope.

        Ensures:
            - Opens and starts the session log, then appends one `voice.result` and two `session.state` events.
            - Triggers a size-based segment roll and advances `clock` by 120 seconds into the next local day for a day-based roll.
            - Closes the session log before returning.

        Raises:
            - nothing
        """
        log = open_log( tmp_path, clock )
        await log.start()
        await log.append( "voice.result", { "text": "x" * ( 1024 * 1024 + 10 ) } )      # not capped; fills the segment
        await log.append( "session.state", { "from": "a", "to": "b", "reason": "r" } )  # rolls first: size
        clock.step( 120 )                                                                # into the next local day
        await log.append( "session.state", { "from": "b", "to": "c", "reason": "r" } )  # rolls first: day
        await log.close()
    async def second_run():
        """
        Open the session log, record a state transition event, and close the log.

        Ensures:
            - The session log is started, receives one `session.state` event, and is closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path, clock )
        await log.start()                                                                # reason start
        await log.append( "session.state", { "from": "c", "to": "d", "reason": "r" } )
        await log.close()
    run( first_run() )
    run( second_run() )
    records   = read_records( tmp_path )
    sequences = [ record[ "sequence" ] for record in records ]
    assert sequences == list( range( 1, len( records ) + 1 ) )
    segments = [ record for record in records if record[ "kind" ] == "log.segment" ]
    assert [ record[ "data" ][ "reason" ] for record in segments ] == [ "start", "size", "day", "start" ]
    names = [ path.name for path in sorted( tmp_path.glob( "*.jsonl" ) ) ]
    assert [ record[ "data" ][ "previous_segment" ] for record in segments ] == [ None ] + names[ :-1 ]
    assert [ record[ "data" ][ "first_sequence" ] for record in segments ] == [ record[ "sequence" ] for record in segments ]


def test_log_1_segment_names_are_local_and_sort_chronologically_even_within_one_second( tmp_path ):
    """
    Verify that log segments are named by the local clock and chain chronologically.

    Opens and closes three logs against a fake clock within the same second to confirm unique filenames and sequential previous_segment links.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Three distinct JSONL segment files are created, named by local time in the zone.
        - Each segment's previous_segment field links to the prior segment name.

    Raises:
        - AssertionError when segment names, uniqueness, or chaining links fail verification.
    """
    clock = FakeClock()
    async def go():
        """
        Open, start, and close a session log three times in sequence.

        Ensures:
            - Three session logs are opened, started, and closed with tmp_path and clock.

        Raises:
            - nothing
        """
        for _ in range( 3 ):
            log = open_log( tmp_path, clock )
            await log.start()
            await log.close()
    run( go() )
    names = sorted( path.name for path in tmp_path.glob( "*.jsonl" ) )
    assert len( set( names ) ) == 3 and names[ 0 ].startswith( "2026.12.01-1200" )
    assert [ record[ "data" ][ "previous_segment" ] for record in read_records( tmp_path ) ] == [ None ] + names[ :-1 ]
    assert all( re.fullmatch( r"2026\.12\.01-\d{6}\.jsonl", name ) for name in names )


def test_log_1_a_segment_rolls_at_the_local_day_not_the_utc_day( tmp_path ):
    """
    Verify that the day roll follows the local date, not UTC.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - crossing 00:00 UTC at 19:00 local writes no day roll
        - crossing local midnight writes one, and the new segment is named by the local date
        - every line's time is local with the winter offset

    Raises:
        - AssertionError when a roll, a name or an offset differs
    """
    clock = FakeClock( "2026-12-01T18:59:00" )                           # 23:59 UTC
    async def go():
        """
        Append across UTC midnight, then across local midnight, then close the log.

        Ensures:
            - the log is started, written three times, and closed

        Raises:
            - nothing
        """
        log = open_log( tmp_path, clock )
        await log.start()
        clock.step( 120 )                                                # 19:01 local, 00:01 UTC: same local day
        await log.append( "session.state", { "from": "a", "to": "b", "reason": "r" } )
        clock.step( 5 * 3600 )                                           # 00:01 local on 2026-12-02
        await log.append( "session.state", { "from": "b", "to": "c", "reason": "r" } )
        await log.close()
    run( go() )
    records = read_records( tmp_path )
    assert [ record[ "data" ][ "reason" ] for record in records if record[ "kind" ] == "log.segment" ] == [ "start", "day" ]
    assert [ path.name[ :10 ] for path in sorted( tmp_path.glob( "*.jsonl" ) ) ] == [ "2026.12.01", "2026.12.02" ]
    assert all( record[ "timestamp" ].endswith( "-05:00" ) for record in records )


def test_log_1_a_line_written_before_the_change_with_z_is_still_read_as_its_instant( tmp_path ):
    """
    Verify that an old segment with Z-stamped lines is read and continued.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - a log started after an old UTC segment continues its sequence
        - the old line's time and the new line's time compare as instants, not as text

    Raises:
        - AssertionError when the sequence or the instant comparison differs
    """
    old = tmp_path / "2026.12.01-170000.jsonl"
    old.write_text( json.dumps( { "timestamp": "2026-12-01T17:00:00.000000Z", "monotonic": 1.0, "sequence": 7, "persona_id": "a1b2c3d4",
                                  "turn_id": None, "kind": "session.state", "data": { "from": "a", "to": "b", "reason": "r" } } ) + "\n" )
    async def go():
        """
        Start a log over the old segment, append one line, and close it.

        Ensures:
            - the log is started, written once, and closed

        Raises:
            - nothing
        """
        log = open_log( tmp_path, FakeClock( "2026-12-01T12:30:00" ) )   # 17:30 UTC, after the old line
        await log.start()
        await log.append( "session.state", { "from": "b", "to": "c", "reason": "r" } )
        await log.close()
    run( go() )
    records = read_records( tmp_path )
    assert [ record[ "sequence" ] for record in records ] == [ 7, 8, 9 ]
    first, last = records[ 0 ][ "timestamp" ], records[ -1 ][ "timestamp" ]
    assert first > last                                                  # as text the old line sorts later
    assert read_seconds( first, ZONE ) < read_seconds( last, ZONE )      # as instants it is earlier


def test_log_1_a_local_segment_opened_over_an_old_utc_named_one_sorts_after_it( tmp_path ):
    """
    Verify a new segment sorts after an old UTC-named one that is ahead by name.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the old segment `2026.12.01-230000.jsonl` (23:00 UTC, 18:00 local) and a clock at 18:30 local give a new name that sorts after it
        - the sequence continues, the newest lines are read first, and the previous run is shown as local time

    Raises:
        - AssertionError when the name, the sequence or the reading order differs
    """
    old = tmp_path / "2026.12.01-230000.jsonl"
    old.write_text( "".join( json.dumps( { "timestamp": stamp, "monotonic": 1.0, "sequence": number, "persona_id": "a1b2c3d4", "turn_id": None, "kind": kind,
                                           "data": data }, separators=( ",", ":" ) ) + "\n" for number, ( stamp, kind, data ) in enumerate( [
        ( "2026-12-01T22:00:00.000000Z", "kernel.started", {} ),
        ( "2026-12-01T22:59:00.000000Z", "session.state", { "from": "a", "to": "b", "reason": "r" } ),
        ( "2026-12-01T23:00:00.000000Z", "kernel.stopping", { "reason": "stop" } ) ], 6 ) ) )
    async def go():
        """
        Start a log at 18:30 local over the old segment, append one line, and close it.

        Ensures:
            - the log is started, written once, and closed

        Raises:
            - nothing
        """
        log = open_log( tmp_path, FakeClock( "2026-12-01T18:30:00" ) )
        await log.start()
        await log.append( "session.state", { "from": "b", "to": "c", "reason": "r" } )
        await log.close()
    run( go() )
    names = sorted( path.name for path in tmp_path.glob( "*.jsonl" ) )
    assert len( names ) == 2 and names[ 0 ] == old.name and names[ 1 ] > old.name
    assert [ record[ "sequence" ] for record in read_records( tmp_path ) ] == [ 6, 7, 8, 9, 10 ]
    assert [ record[ "sequence" ] for record in read_records_newest_first( tmp_path ) ] == [ 10, 9, 8, 7, 6 ]
    assert read_previous_run( tmp_path, ZONE ) == { "stopped_at": "2026-12-01T18:00:00.000000-05:00", "reason": "stop" }


def test_log_1_the_autumn_day_has_25_hours_one_day_roll_and_two_distinct_1_30s( tmp_path ):
    """
    Verify the autumn day with a repeated hour: one roll, two ordered segments at 01:30.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the two 01:30 lines carry the offsets -04:00 and -05:00 and are an hour apart as instants
        - the second 01:30 segment gets the next free name, so the names are distinct and in order
        - the segment started in the repeated hour rolls once, at local midnight, and not before

    Raises:
        - AssertionError when an offset, a name or a roll differs
    """
    clock = FakeClock( "2026-11-01T00:59:00" )
    async def go():
        """
        Write across the repeated hour and the 25-hour day, restarting the log at each 01:30.

        Ensures:
            - three logs are started, written and (two of them) closed in order of time

        Raises:
            - nothing
        """
        first = open_log( tmp_path, clock )
        await first.start()
        await first.close()
        clock.now = read_seconds( "2026-11-01T01:30:00-04:00", ZONE )
        second = open_log( tmp_path, clock )
        await second.start()
        await second.append( "session.state", { "from": "a", "to": "b", "reason": "r" } )
        await second.close()
        clock.now = read_seconds( "2026-11-01T01:30:00-05:00", ZONE )
        third = open_log( tmp_path, clock )
        await third.start()
        await third.append( "session.state", { "from": "b", "to": "c", "reason": "r" } )
        clock.now = read_seconds( "2026-11-01T23:59:00-05:00", ZONE )     # 24 hours after midnight began, the day is not over
        await third.append( "session.state", { "from": "c", "to": "d", "reason": "r" } )
        clock.now = read_seconds( "2026-11-02T00:00:30-05:00", ZONE )
        await third.append( "session.state", { "from": "d", "to": "e", "reason": "r" } )
        await third.close()
    run( go() )
    records = read_records( tmp_path )
    states  = [ record for record in records if record[ "kind" ] == "session.state" ]
    assert [ record[ "timestamp" ] for record in states[ :2 ] ] == [ "2026-11-01T01:30:00.000000-04:00", "2026-11-01T01:30:00.000000-05:00" ]
    assert read_seconds( states[ 1 ][ "timestamp" ], ZONE ) - read_seconds( states[ 0 ][ "timestamp" ], ZONE ) == 3600
    names = sorted( path.name for path in tmp_path.glob( "*.jsonl" ) )
    assert names[ 1 : 3 ] == [ "2026.11.01-013000.jsonl", "2026.11.01-013001.jsonl" ] and names[ 3 ].startswith( "2026.11.02-0000" )
    assert [ record[ "data" ][ "reason" ] for record in records if record[ "kind" ] == "log.segment" ] == [ "start", "start", "start", "day" ]


def test_log_1_a_line_cut_short_by_a_crash_does_not_stop_the_sequence( tmp_path ):
    """
    Verify that a truncated trailing JSON line does not halt sequence numbering.

    Appends a partial JSON record to the latest segment, then restarts the log.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The final record after restart has kind log.segment and sequence 3.

    Raises:
        - AssertionError when the final record does not match the expected kind and sequence.
    """
    async def first_run():
        """
        Open a session log, append one state event, and close it.

        Requires:
            - tmp_path is a writable directory in the enclosing test scope.

        Ensures:
            - One session.state event is appended and the log is closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "session.state", { "from": "a", "to": "b", "reason": "r" } )
        await log.close()
    run( first_run() )
    segment = sorted( tmp_path.glob( "*.jsonl" ) )[ -1 ]
    with open( segment, "ab" ) as damaged: damaged.write( b'{"timestamp":"2026-12-01T12:00:00.000000Z","sequence":99,"ki' )
    async def second_run():
        """
        Open, start, and close a session log with a fixed clock.

        Ensures:
            - A session log is opened in `tmp_path`, started, and closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path, FakeClock( "2026-12-01T12:05:00" ) )
        await log.start()
        await log.close()
    run( second_run() )
    assert read_records( tmp_path )[ -1 ][ "sequence" ] == 3 and read_records( tmp_path )[ -1 ][ "kind" ] == "log.segment"


def test_log_1_only_the_writer_creates_files_and_only_segments( tmp_path ):
    """
    Verify that appending a log event creates only a .jsonl segment file.

    Requires:
        - tmp_path is an empty temporary directory.

    Ensures:
        - Only one .jsonl file exists in tmp_path after the log closes.
        - No file named engine.stderr exists in tmp_path.

    Raises:
        - AssertionError when extra files are created or engine.stderr exists as a file.
    """
    async def go():
        """
        Start a session log, append one engine.stderr entry, and close it.

        Ensures:
            - The log in tmp_path is started, receives one engine.stderr entry, and is closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.stderr", { "line": "boom" } )
        await log.close()
    run( go() )
    assert [ path.suffix for path in tmp_path.iterdir() ] == [ ".jsonl" ]
    assert not ( tmp_path / "engine.stderr" ).exists()


def test_log_1_the_kernel_log_has_a_null_persona_id( tmp_path ):
    """
    Verify that a kernel session log writes a null persona ID to every record.

    Opens a session log with no persona ID, appends one event, and closes it.

    Requires:
        - tmp_path is a writable directory.

    Ensures:
        - Both written records have persona_id set to None.

    Raises:
        - AssertionError when any record has a non-null persona_id.
    """
    async def go():
        """
        Start a session log, append one kernel.started event, and close it.

        Ensures:
            - A SessionLog in tmp_path is started, records one event, and is closed.

        Raises:
            - nothing
        """
        log = SessionLog( tmp_path, None, SETTINGS, clock=FakeClock(), zone=ZONE )
        await log.start()
        await log.append( "kernel.started", { "version": "0.1" } )
        await log.close()
    run( go() )
    assert [ record[ "persona_id" ] for record in read_records( tmp_path ) ] == [ None, None ]


def test_log_1_durable_kinds_are_the_ones_the_spec_marks():
    """
    Verify that is_durable_kind classifies durable and non-durable kinds as expected.

    Ensures:
        - Each durable kind returns True from is_durable_kind.
        - Each non-durable kind returns False from is_durable_kind.

    Raises:
        - AssertionError when any tested kind has an unexpected durability classification.
    """
    for kind in ( "log.segment", "log.swept", "session.spawned", "session.model_reported", "inbox.written", "gate.deny", "gate.ask" ):
        assert is_durable_kind( kind ), kind
    for kind in ( "engine.frame", "engine.stderr", "inbox.received", "gate.allow", "kernel.started", "voice.result", "log.truncated" ):
        assert not is_durable_kind( kind ), kind


def test_log_1_a_durable_append_syncs_and_a_plain_one_does_not( tmp_path, monkeypatch ):
    """
    Verify durable log appends call fsync while plain appends do not.

    Replaces session_log.os.fsync with a recorder and appends one engine.stderr event and one inbox.written event.

    Requires:
        - tmp_path is a writable temporary directory.
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - Asserts zero fsync calls for the plain append and one for the durable append.

    Raises:
        - AssertionError when the recorded fsync counts differ from zero and one.
    """
    synced = []
    monkeypatch.setattr( session_log.os, "fsync", lambda descriptor: synced.append( descriptor ) )
    async def go():
        """
        Append a plain and a durable event and return their sync counts.

        Ensures:
            - returns a tuple of sync-count deltas for engine.stderr and inbox.written.
            - closes the opened session log before returning.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        before = len( synced )
        await log.append( "engine.stderr", { "line": "x" } )
        plain  = len( synced ) - before
        await log.append( "inbox.written", { "id": "n1" } )
        durable = len( synced ) - before - plain
        await log.close()
        return plain, durable
    plain, durable = run( go() )
    assert plain == 0 and durable == 1


def test_log_1_a_kind_of_the_wrong_shape_or_a_closed_writer_is_refused( tmp_path ):
    """
    Verify that append rejects invalid kinds and writes outside the open lifecycle.

    Requires:
        - tmp_path is a writable directory provided by pytest.

    Ensures:
        - Appending before start raises RuntimeError.
        - Appending malformed kind strings raises ValueError.
        - Appending after close raises RuntimeError.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify append rejects lifecycle violations and invalid event kinds.

        Requires:
            - `tmp_path` is a writable directory from the enclosing test.

        Ensures:
            - Calling `append` before `start` or after `close` raises `RuntimeError`.
            - Calling `append` with malformed event kinds raises `ValueError`.
            - The log is closed before returning.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        with pytest.raises( RuntimeError ): log.append( "session.state", {} )                 # before start
        await log.start()
        for kind in ( "Session.State", "state", "a.b.c.d", "session.state-x", "" ):
            with pytest.raises( ValueError ): log.append( kind, {} )
        await log.close()
        with pytest.raises( RuntimeError ): log.append( "session.state", {} )
    run( go() )


def test_log_1_records_keep_their_order_when_queued_together( tmp_path ):
    """
    Verify that concurrently queued log records preserve their submission order.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Fifty engine.stderr records queued together are written in submission order.

    Raises:
        - AssertionError when the written records do not match the submission order.
    """
    async def go():
        """
        Start a session log, append 50 concurrent stderr entries, and close it.

        Ensures:
            - Opens a log in `tmp_path`, starts it, awaits 50 concurrent `"engine.stderr"` appends, and closes it.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        futures = [ log.append( "engine.stderr", { "line": str( number ) } ) for number in range( 50 ) ]
        await asyncio.gather( *futures )
        await log.close()
    run( go() )
    lines = [ record[ "data" ][ "line" ] for record in read_records( tmp_path ) if record[ "kind" ] == "engine.stderr" ]
    assert lines == [ str( number ) for number in range( 50 ) ]


# ---------------------------------------------------------------- Log-4

def test_log_4_a_fleet_key_on_stderr_and_in_a_tool_result_reaches_disk_only_redacted( tmp_path ):
    """
    Verify fleet keys in stderr and tool results are redacted before reaching disk.

    Requires:
        - tmp_path is an empty temporary directory.

    Ensures:
        - Raw fleet key text and its 20-character prefix are absent from all JSONL files.
        - Both occurrences appear as hashed fleet-key redaction placeholders on disk.
        - No non-JSONL files are created in tmp_path.

    Raises:
        - AssertionError when unredacted key material, missing redactions, or extra files appear.
    """
    async def go():
        """
        Write stderr and frame events containing the fleet key to a temporary session log.

        Ensures:
            - Opens, starts, appends both events, and closes the log under tmp_path.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.stderr", { "line": f"token {FLEET_KEY} leaked" } )
        await log.append( "engine.frame", { "event_kind": "tool_end", "raw": { "step_update": { "text_delta": f"out: {FLEET_KEY}" } } } )
        await log.close()
    run( go() )
    raw = b"".join( path.read_bytes() for path in tmp_path.glob( "*.jsonl" ) ).decode()
    assert FLEET_KEY not in raw and FLEET_KEY[ :20 ] not in raw
    assert len( re.findall( r"<redacted:fleet_key:[0-9a-f]{8}>", raw ) ) == 2
    assert [ path for path in tmp_path.iterdir() if path.name != path.stem + ".jsonl" ] == []     # no engine.stderr file


def test_log_4_an_ini_password_on_its_own_line_is_redacted_inside_a_value( tmp_path ):
    """
    Verify that an INI password on its own line inside a log value is redacted.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The written JSONL log omits the raw password and includes a redaction marker.

    Raises:
        - AssertionError when the password leaks or the redaction marker is missing.
    """
    async def go():
        """
        Start a session log, append a password-bearing stderr line, and close it.

        Ensures:
            - An engine.stderr entry with a password line is written to the log in tmp_path.
            - The session log is closed before returning.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.stderr", { "line": "[db]\npassword = hunter2\n" } )
        await log.close()
    run( go() )
    raw = b"".join( path.read_bytes() for path in tmp_path.glob( "*.jsonl" ) ).decode()
    assert "hunter2" not in raw and "<redacted:ini_password:" in raw


def test_log_4_a_three_mebibyte_tool_result_is_head_tail_original_bytes_and_sha256( tmp_path ):
    """
    Verify that a 3 MiB tool result is truncated with head, tail, and metadata.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The stored text preserves the first and last 1000 bytes around the truncation marker.
        - The truncated metadata records original byte length, SHA-256 digest, and field path.
        - The serialized frame data stays within the configured kilobyte limit.

    Raises:
        - AssertionError when truncation, metadata, or frame size checks fail.
    """
    big = "H" * 1000 + "m" * ( 3 * 1024 * 1024 ) + "T" * 1000
    async def go():
        """
        Start a session log, append one engine frame event, and close it.

        Ensures:
            - The log in `tmp_path` starts, records one `engine.frame` event containing `big`, and closes.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.frame", { "event_kind": "tool_end", "raw": { "step_update": { "text_delta": big } }, "bytes": len( big ) } )
        await log.close()
    run( go() )
    record = [ record for record in read_records( tmp_path ) if record[ "kind" ] == "engine.frame" ][ 0 ]
    data   = record[ "data" ]
    stored = data[ "raw" ][ "step_update" ][ "text_delta" ]
    assert stored.startswith( "H" * 1000 ) and stored.endswith( "T" * 1000 ) and session_log.TRUNCATION_MARKER in stored
    assert data[ "truncated" ] == { "original_bytes": len( big ), "sha256": hashlib.sha256( big.encode() ).hexdigest(),
                                    "field": [ "raw", "step_update", "text_delta" ] }
    assert len( json.dumps( data ).encode() ) <= SETTINGS.frame_max_kilobytes * 1024


def test_log_4_kernel_records_are_not_capped_and_small_engine_records_are_unchanged( tmp_path ):
    """
    Verify small payloads pass through uncapped and kernel records are not truncated.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - cap_data returns the original dict when the payload is within the size limit.
        - A 2 MiB session.spawned record is persisted without truncation.

    Raises:
        - AssertionError when a payload is unexpectedly modified or truncated.
    """
    small = { "line": "short" }
    assert cap_data( small, 1024 ) is small
    async def go():
        """
        Start a session log, append a two-megabyte event payload, and close the log.

        Ensures:
            - Opens and starts a session log in `tmp_path`.
            - Appends a `session.spawned` event with a two-megabyte `argv` entry.
            - Closes the session log.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "session.spawned", { "argv": [ "x" * ( 2 * 1024 * 1024 ) ] } )
        await log.close()
    run( go() )
    record = [ record for record in read_records( tmp_path ) if record[ "kind" ] == "session.spawned" ][ 0 ]
    assert "truncated" not in record[ "data" ] and len( record[ "data" ][ "argv" ][ 0 ] ) == 2 * 1024 * 1024


def test_the_catalogue_names_only_well_formed_kinds():
    """
    Verify every catalogue entry matches the session log kind pattern.

    Ensures:
        - Every kind in the catalogue matches `session_log.KIND_SHAPE`.

    Raises:
        - AssertionError when any catalogue entry fails to match the pattern.
    """
    assert all( session_log.KIND_SHAPE.match( kind ) for kind in CATALOGUE )


def test_the_kind_shape_refuses_a_digit_anywhere_in_a_record_s_name():
    """
    Verify a kind holds lowercase letters and underscores only, as the log spec's envelope has it.

    Ensures:
        - `engine.429` and `a.b.2` do not match `session_log.KIND_SHAPE`.

    Raises:
        - AssertionError when either matches.
    """
    for kind in ( "engine.429", "a.b.2" ):
        assert session_log.KIND_SHAPE.match( kind ) is None, kind


def test_log_1_a_line_cut_short_that_is_still_valid_json_is_not_counted( tmp_path ):
    """
    Verify that an unterminated valid JSON line is excluded from sequence counting.

    Appends a valid JSON object without a trailing newline to the latest segment file, then starts a new session.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The next log.segment record starts at sequence 2 and ignores the unterminated line.

    Raises:
        - AssertionError when the reopened session counts the unterminated JSON line.
    """
    async def first_run():
        """
        Open, start, and close a session log in the temporary directory.

        Ensures:
            - The session log in `tmp_path` is opened, started, and closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.close()
    run( first_run() )
    with open( sorted( tmp_path.glob( "*.jsonl" ) )[ -1 ], "ab" ) as damaged: damaged.write( b'{"sequence":99}' )   # no newline
    async def second_run():
        """
        Open, start, and close a session log using a fixed fake clock.

        Ensures:
            - Opens a session log in tmp_path with a fixed clock timestamp.
            - Starts and closes the opened session log.

        Raises:
            - nothing
        """
        log = open_log( tmp_path, FakeClock( "2026-12-01T12:05:00" ) )
        await log.start()
        await log.close()
    run( second_run() )
    second = [ record for record in read_records_tolerant( tmp_path ) if record.get( "kind" ) == "log.segment" ][ -1 ]
    assert second[ "sequence" ] == 2 and second[ "data" ][ "first_sequence" ] == 2


def read_records_tolerant( directory ):
    """
    Read and parse JSONL records from all files in a directory.

    Files matching `*.jsonl` are read in sorted path order. Raw bytes are split on newlines, and blank lines are skipped.

    Requires:
        - `directory` is a `Path` pointing to a readable directory.

    Ensures:
        - returns a list of parsed JSON values in sorted file and line order.

    Raises:
        - `json.JSONDecodeError` when a non-blank line is not valid JSON.
        - `OSError` when a matching file cannot be read.
    """
    records = []
    for path in sorted( directory.glob( "*.jsonl" ) ):
        for line in path.read_bytes().split( b"\n" ):
            if line.strip(): records.append( json.loads( line ) )
    return records


def test_log_1_a_new_segment_sorts_after_the_newest_even_when_the_clock_steps_back( tmp_path ):
    """
    Verify that a new segment sorts after the newest one when the clock steps back.

    Requires:
        - tmp_path is an empty temporary directory.

    Ensures:
        - Two segment files exist, with the second sorting after the first.
        - The second segment links to the first via previous_segment.

    Raises:
        - AssertionError when segment ordering or previous_segment linkage fails.
    """
    async def go( clock ):
        """
        Open, start, and close a session log using the given clock.

        Ensures:
            - The session log in tmp_path is opened with clock, started, and closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path, clock )
        await log.start()
        await log.close()
    run( go( FakeClock( "2026-12-01T12:00:00" ) ) )
    run( go( FakeClock( "2026-12-01T11:00:00" ) ) )                    # an hour earlier
    names = [ path.name for path in sorted( tmp_path.glob( "*.jsonl" ) ) ]
    assert len( names ) == 2 and names[ 1 ] > names[ 0 ] and names[ 1 ] != "2026.12.01-110000.jsonl"
    assert [ record[ "data" ][ "previous_segment" ] for record in read_records( tmp_path ) ] == [ None, names[ 0 ] ]


def test_log_1_the_catalogue_holds_every_kind_the_console_mapper_levels_and_the_spec_names():
    """
    Verify the catalogue contains every console mapper level and specification kind.

    Ensures:
        - Every key in the console mapper levels mapping is present in the catalogue.
        - Every listed specification event kind is present in the catalogue.

    Raises:
        - AssertionError when a console mapper level or specification kind is missing from the catalogue.
    """
    from uhw_kernel.log.mapper import LEVELS
    assert set( LEVELS ) <= CATALOGUE, sorted( set( LEVELS ) - CATALOGUE )
    spec_kinds = ( "log.segment", "log.truncated", "log.swept", "session.spawned", "session.state", "session.exited", "session.crashed",
                   "kernel.started", "kernel.stopping", "kernel.stopped", "job.started", "job.finished", "job.skipped",
                   "engine.stdin", "engine.frame", "engine.stderr", "inbox.received", "inbox.written", "voice.result", "voice.posted",
                   "gate.allow", "gate.deny", "gate.ask", "ask.opened", "memento.none", "respin.requested", "watch.held_turn",
                   "watch.compacted", "pressure.window_unknown", "vetting.capability", "registry.written", "advice.undelivered",
                   "turn_end.verdict", "turn_end.idle_card" )
    assert [ kind for kind in spec_kinds if kind not in CATALOGUE ] == []


def test_log_4_a_secret_used_as_a_dictionary_key_is_redacted_by_the_line_pass( tmp_path ):
    """
    Verify that a fleet key used as a dictionary key is redacted in the log output.

    Requires:
        - tmp_path is a writable directory.

    Ensures:
        - Neither the full fleet key nor its 20-character prefix appears in the written .jsonl files.
        - A fleet key redaction marker appears in the written .jsonl files.

    Raises:
        - AssertionError when the fleet key or its prefix leaks or the redaction marker is missing.
    """
    async def go():
        """
        Open a session log, append one engine frame event, and close the log.

        Ensures:
            - The log is started, given one `engine.frame` entry, and closed.

        Raises:
            - nothing
        """
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.frame", { "raw": { FLEET_KEY: "value" } } )
        await log.close()
    run( go() )
    raw = b"".join( path.read_bytes() for path in tmp_path.glob( "*.jsonl" ) ).decode()
    assert FLEET_KEY not in raw and FLEET_KEY[ :20 ] not in raw and "<redacted:fleet_key:" in raw


def test_the_kinds_the_integration_review_found_missing_are_in_the_catalogue():
    """
    Verify that all required session log event kinds are registered in the catalogue.

    Checks the thirteen event kinds across fleet, engine, session, watch, inbox,
    gate, persona, and provision namespaces.

    Ensures:
        - Each listed event kind is present in the catalogue.

    Raises:
        - AssertionError when any listed event kind is missing from the catalogue.
    """
    for kind in ( "fleet.admitted", "fleet.refused", "engine.quota_exhausted", "engine.pool_reopened", "session.turn_deferred", "session.hibernated",
                  "watch.idle_advised", "inbox.suppressed", "inbox.broadcast_acked", "gate.grant", "gate.grant_refused", "persona.setting", "provision.worktree" ):
        assert kind in CATALOGUE, kind


def write_sequences( path, sequences, tail=b"" ):
    """Ensures: writes one complete JSON line per sequence number to `path`, then `tail` raw."""
    path.write_bytes( b"".join( json.dumps( { "sequence": number, "text": "é" * 40 } ).encode( "utf-8" ) + b"\n" for number in sequences ) + tail )


def test_read_last_sequence_takes_the_last_line_of_the_newest_segment( tmp_path, monkeypatch ):
    """
    Verify that the writer reads the newest segment's last complete line, not the maximum.

    Requires:
        - `tmp_path` and `monkeypatch` are pytest fixtures.

    Ensures:
        - with a window far smaller than the file, the answer is still the last line's sequence;
        - a segment that begins with a higher number than it ends with proves the earlier lines were not read;
        - a half-written last line is ignored and the line before it answers.

    Raises:
        - nothing
    """
    monkeypatch.setattr( session_log, "TAIL_WINDOW_BYTES", 64 )
    segment = tmp_path / "a.jsonl"
    write_sequences( segment, [ 99, 3, 4, 5, 6 ] )
    assert session_log.read_last_sequence( [ segment ] ) == 6
    write_sequences( segment, [ 1, 2, 3 ], tail=b'{"sequence": 4, "te' )
    assert session_log.read_last_sequence( [ segment ] ) == 3


def test_read_last_sequence_falls_back_to_an_older_segment_when_the_newest_has_no_valid_line( tmp_path ):
    """
    Verify that an empty or garbled newest segment sends the search to the one before.

    Requires:
        - `tmp_path` is a pytest fixture.

    Ensures:
        - returns the older segment's last sequence, and 0 when no segment holds a line.

    Raises:
        - nothing
    """
    older, newest = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    write_sequences( older, [ 1, 2 ] )
    newest.write_bytes( b"not json\n" )
    assert session_log.read_last_sequence( [ older, newest ] ) == 2
    newest.write_bytes( b"" ); older.write_bytes( b"" )
    assert session_log.read_last_sequence( [ older, newest ] ) == 0


def test_read_last_sequence_is_right_for_every_window_size_including_exact_line_boundaries( tmp_path, monkeypatch ):
    """
    Verify the tail read gives the last line's sequence for every window size and tail.

    Requires:
        - `tmp_path` and `monkeypatch` are pytest fixtures.

    Ensures:
        - for each window of 1 to 400 bytes, with and without a half-written tail, the answer is the last complete line.

    Raises:
        - nothing
    """
    segment = tmp_path / "a.jsonl"
    for tail, expected in ( ( b"", 40 ), ( b'{"sequence": 41, "te', 40 ) ):
        write_sequences( segment, [ 60 - n for n in range( 0 ) ] + list( range( 1, 41 ) ), tail=tail )
        for window in range( 1, 401 ):
            monkeypatch.setattr( session_log, "TAIL_WINDOW_BYTES", window )
            assert session_log.read_last_sequence( [ segment ] ) == expected, ( window, tail )


def test_read_last_sequence_with_the_default_window_on_a_file_larger_than_it( tmp_path ):
    """
    Verify the default window on a file well over 64 KiB.

    Requires:
        - `tmp_path` is a pytest fixture.

    Ensures:
        - the last line's sequence is returned for a segment of about 200 KiB.

    Raises:
        - nothing
    """
    segment = tmp_path / "a.jsonl"
    write_sequences( segment, list( range( 1, 2001 ) ) )
    assert segment.stat().st_size > 3 * session_log.TAIL_WINDOW_BYTES
    assert session_log.read_last_sequence( [ segment ] ) == 2000


def record_tail_reads( monkeypatch ):
    """
    Make `read_last_sequence` report the size of each read it makes.

    Requires:
        - `monkeypatch` is the pytest fixture.

    Ensures:
        - returns a list that gains the byte count of every `read` the function makes on a segment, in order.

    Raises:
        - nothing
    """
    sizes = []

    class RecordingFile:
        """Ensures: wraps a binary file and notes the size asked of each `read`."""
        def __init__( self, path, mode ):
            """Ensures: opens `path` with `mode`."""
            self.file = open( path, mode )

        def __enter__( self ):
            """Ensures: returns this wrapper."""
            return self

        def __exit__( self, *error ):
            """Ensures: closes the file."""
            self.file.close()

        def seek( self, offset, whence=0 ):
            """Ensures: returns the file's own answer."""
            return self.file.seek( offset, whence )

        def read( self, count ):
            """Ensures: notes `count`, then returns what the file reads."""
            sizes.append( count )
            return self.file.read( count )

    monkeypatch.setattr( session_log, "open", RecordingFile, raising=False )
    return sizes


def write_window_probe( path ):
    """
    Write the 234-byte segment the window-reading tests share.

    Requires:
        - `path` is a writable file path.

    Ensures:
        - holds ten valid lines (sequence 1 to 10), then three lines that are not JSON, each 18 bytes with its newline.

    Raises:
        - nothing
    """
    path.write_bytes( b"".join( b'{"sequence": %3d}\n' % number for number in range( 1, 11 ) ) + ( b"x" * 17 + b"\n" ) * 3 )


def test_the_first_window_that_starts_inside_a_line_reads_exactly_that_window_and_keeps_the_next_line( tmp_path, monkeypatch ):
    """
    Verify the window is not widened and the line after the cut head is kept.

    Requires:
        - `tmp_path` and `monkeypatch` are pytest fixtures.

    Ensures:
        - a window of 84 bytes starts inside line 9; the one read of 84 bytes holds line 10, which is returned.

    Raises:
        - nothing
    """
    segment = tmp_path / "a.jsonl"
    write_window_probe( segment )
    sizes = record_tail_reads( monkeypatch )
    monkeypatch.setattr( session_log, "TAIL_WINDOW_BYTES", 84 )
    assert session_log.read_last_sequence( [ segment ] ) == 10
    assert sizes == [ 84 ]


def test_a_window_that_finds_nothing_doubles_each_time( tmp_path, monkeypatch ):
    """
    Verify the window doubles until it holds a valid line.

    Requires:
        - `tmp_path` and `monkeypatch` are pytest fixtures.

    Ensures:
        - from a window of 1 byte the reads are 1, 2, 4, 8, 16, 32, 64 and 128 bytes, and line 10 is returned.

    Raises:
        - nothing
    """
    segment = tmp_path / "a.jsonl"
    write_window_probe( segment )
    sizes = record_tail_reads( monkeypatch )
    monkeypatch.setattr( session_log, "TAIL_WINDOW_BYTES", 1 )
    assert session_log.read_last_sequence( [ segment ] ) == 10
    assert sizes == [ 1, 2, 4, 8, 16, 32, 64, 128 ]


def test_the_cut_head_of_a_window_is_never_read_even_when_it_parses( tmp_path, monkeypatch ):
    """
    Verify the first line of a window that starts mid-file is dropped, even if it parses.

    Requires:
        - `tmp_path` and `monkeypatch` are pytest fixtures.

    Ensures:
        - a damaged line `garbage{"sequence": 999}` is never read as 999, whatever the window size, so line 2 is returned.

    Raises:
        - nothing
    """
    segment = tmp_path / "a.jsonl"
    segment.write_bytes( b'{"sequence": 1}\n{"sequence": 2}\n' + b'garbage{"sequence": 999}\n' )
    for window in range( 1, segment.stat().st_size + 2 ):
        monkeypatch.setattr( session_log, "TAIL_WINDOW_BYTES", window )
        assert session_log.read_last_sequence( [ segment ] ) == 2, window


def test_a_last_line_that_parses_but_has_no_newline_is_never_read( tmp_path ):
    """
    Verify a final line with no newline is left out even when it is complete JSON.

    Requires:
        - `tmp_path` is a pytest fixture.

    Ensures:
        - after lines 1 and 2, a last line `{"sequence": 3}` with no newline gives 2.

    Raises:
        - nothing
    """
    segment = tmp_path / "a.jsonl"
    segment.write_bytes( b'{"sequence": 1}\n{"sequence": 2}\n{"sequence": 3}' )
    assert session_log.read_last_sequence( [ segment ] ) == 2


def test_the_newest_first_reader_skips_a_last_line_cut_inside_a_two_byte_character_and_a_complete_line_that_will_not_decode( tmp_path ):
    """
    Verify the newest-first reader skips a cut multi-byte last line and an undecodable line.

    Ensures:
        - a complete record, a complete line of invalid UTF-8, then a newline-less last line ending after the first byte of a two-byte character: only the complete record is read
        - an older segment is still read after the newer one

    Raises:
        - AssertionError when the records differ, or `UnicodeDecodeError` is raised
    """
    ( tmp_path / "a.jsonl" ).write_bytes( b'{"sequence": 1}\n' )
    cut = '{"sequence": 3, "text": "caf\u00e9"}'.encode( "utf-8" )[ :-3 ]            # ends on the first byte of the two-byte "\u00e9"
    assert cut[ -1 ] == 0xC3
    ( tmp_path / "b.jsonl" ).write_bytes( b'{"sequence": 2}\n' + b'\xff\xfe broken\n' + cut )
    assert [ record[ "sequence" ] for record in read_records_newest_first( tmp_path ) ] == [ 2, 1 ]
