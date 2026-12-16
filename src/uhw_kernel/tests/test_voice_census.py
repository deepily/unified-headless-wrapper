"""
Voice-5's half on the fakes, and the census helper for the real engine's half.

Each fake engine that detail 14 names runs a real session into a real log folder.
The session answers one turn, has one turn cut by an urgent message, and answers that message.
The census reads the folders back through `list_stop_run_logs`.
Unit tests hold the census to the seventeen fields, the count of results, and one record per engine.
Each fault names its run. No network, no `agy`, no test VM.
"""
import asyncio
import json
import sys
from pathlib import Path

import pytest

from uhw_kernel.events import SessionState
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.tests.test_session import ZONE, FixedClock, Harness, wait_until
from uhw_kernel.tests.voice_census import ( FAKE_ENGINES, REAL_ENGINES, VOICE_RESULT_FIELDS, StopRun, check_stop_runs, count_voice_census,
                                            find_field_faults, is_interrupted_frame, list_stop_run_logs, register_stop_run )
from uhw_kernel.tests.project_paths import get_tests_root

FAKES       = get_tests_root() / "fakes"
GOOD_RECORD = { name: None for name in VOICE_RESULT_FIELDS }
SUCCESS     = { "event": "result", "result": { "conversation_id": "c1", "status": "SUCCESS", "response": "Done." } }
INTERRUPTED = { "event": "result", "result": { "conversation_id": "c1", "status": "ERROR", "response": "", "error": "interrupted" } }
FAILED      = { "event": "result", "result": { "conversation_id": "c1", "status": "ERROR", "response": "", "error": "boom" } }


class TeeLog:
    """A log that writes to the real `SessionLog` and keeps each record in memory."""
    def __init__( self, memory, session_log ):
        """
        Hold the two logs.

        Requires:
            - memory is the harness's `FakeLog`; session_log is a started `SessionLog`.

        Ensures:
            - each later append goes to both.

        Raises:
            - nothing
        """
        self.memory      = memory
        self.session_log = session_log
    def append( self, kind, data, turn_id=None, durable=False ):
        """
        Append one record to both logs and return the real log's future.

        Ensures:
            - the record is in memory at once and queued for the segment.

        Raises:
            - AssertionError when kind is outside the catalogue.
        """
        self.memory.append( kind, data, turn_id, durable )
        return self.session_log.append( kind, data, turn_id, durable )


def write_segment( folder, records ):
    """
    Write one segment of envelopes holding the given ( kind, data ) records.

    Requires:
        - folder is a path; it is created if absent.

    Ensures:
        - one `*.jsonl` segment exists in folder with one envelope per record, in order.

    Raises:
        - OSError when the segment cannot be written.
    """
    folder.mkdir( parents=True, exist_ok=True )
    lines = [ json.dumps( { "sequence": index + 1, "kind": kind, "data": data } ) for index, ( kind, data ) in enumerate( records ) ]
    ( folder / "2026.12.07-120000.jsonl" ).write_text( "".join( line + "\n" for line in lines ) )


def build_frame( raw ):
    """Return the `engine.frame` record of a result frame, as the session writes it."""
    return ( "engine.frame", { "event_kind": "result", "raw": raw, "bytes": 1 } )


# ---------------------------------------------------------------- the census on planted segments

def test_the_seventeen_fields_are_the_specs_fields_in_order():
    """
    Verify the census's field list is the specs' seventeen, independent of the builder.

    Ensures:
        - seventeen distinct names, the voice-out spec's Section 8 order then `broadcast_only`.

    Raises:
        - AssertionError when the list differs.
    """
    assert VOICE_RESULT_FIELDS == ( "engine", "model", "persona_id", "format_rules_version", "inbox_rider", "spoken_lines", "spoken_sentences",
                                    "spoken_chars", "spoken_sha256", "abstract_chars", "document_mode", "document_path", "abstract_spilled", "needs_repair",
                                    "repair_reasons", "payload_bytes", "broadcast_only" )
    assert len( set( VOICE_RESULT_FIELDS ) ) == 17


def test_a_record_with_a_field_missing_or_added_is_named():
    """
    Verify a missing and an added field are each named, and the exact seventeen pass.

    Ensures:
        - the seventeen give no fault; one missing and one added are named.

    Raises:
        - AssertionError when a fault is missed or invented.
    """
    assert find_field_faults( GOOD_RECORD ) == ""
    short = { name: None for name in VOICE_RESULT_FIELDS if name != "payload_bytes" }
    assert find_field_faults( short ) == "missing ['payload_bytes'], added []"
    assert find_field_faults( { **GOOD_RECORD, "extra": 1 } ) == "missing [], added ['extra']"


def test_only_an_interrupted_result_frame_is_read_as_interrupted():
    """
    Verify the adapter's reading tells an interrupted result from a success and an error.

    Ensures:
        - interrupted is True only for the frame whose error is `interrupted`.

    Raises:
        - AssertionError when a frame is misread.
    """
    assert is_interrupted_frame( INTERRUPTED ) is True
    assert is_interrupted_frame( SUCCESS ) is False and is_interrupted_frame( FAILED ) is False


def test_the_census_counts_result_frames_interrupted_frames_and_records( tmp_path ):
    """
    Verify a census counts result frames, interrupted frames, and `voice.result` records.

    Ensures:
        - three result frames, one interrupted, two records; other frames and kinds are not counted.

    Raises:
        - AssertionError when a count is wrong.
    """
    write_segment( tmp_path, [ ( "log.segment", {} ), ( "engine.frame", { "event_kind": "text", "raw": {} } ), build_frame( SUCCESS ),
                               ( "voice.result", GOOD_RECORD ), build_frame( INTERRUPTED ), build_frame( FAILED ), ( "voice.result", GOOD_RECORD ),
                               ( "voice.posted", {} ) ] )
    census = count_voice_census( tmp_path )
    assert ( census.result_frames, census.interrupted_frames, len( census.voice_results ) ) == ( 3, 1, 2 )


def test_a_run_whose_records_match_its_results_less_interrupted_turns_passes( tmp_path ):
    """
    Verify a folder whose records match its results less interrupted turns passes.

    Ensures:
        - check_stop_runs returns an empty list for every fake engine covered.

    Raises:
        - AssertionError when a fault is reported.
    """
    for engine in FAKE_ENGINES:
        write_segment( tmp_path / engine, [ build_frame( SUCCESS ), ( "voice.result", GOOD_RECORD ), build_frame( INTERRUPTED ) ] )
    runs = [ StopRun( f"run-{engine}", engine, ( str( tmp_path / engine ), ) ) for engine in FAKE_ENGINES ]
    assert check_stop_runs( runs, FAKE_ENGINES ) == []


def test_a_missing_record_an_extra_field_and_an_absent_engine_each_fail_naming_the_run( tmp_path ):
    """
    Verify each of Voice-5's three faults is reported, and each names its run.

    Ensures:
        - a result frame with no record is a count fault naming its run.
        - a record with an added field is a field fault naming its run.
        - an engine with no record anywhere is a fault naming the engine.

    Raises:
        - AssertionError when a fault is missed.
    """
    write_segment( tmp_path / "a", [ build_frame( SUCCESS ), build_frame( SUCCESS ), ( "voice.result", GOOD_RECORD ) ] )
    write_segment( tmp_path / "b", [ build_frame( SUCCESS ), ( "voice.result", { **GOOD_RECORD, "extra": 1 } ) ] )
    runs   = [ StopRun( "run-a", "fake_engine", ( str( tmp_path / "a" ), ) ), StopRun( "run-b", "fake_engine", ( str( tmp_path / "b" ), ) ) ]
    faults = check_stop_runs( runs, FAKE_ENGINES )
    assert len( faults ) == 3
    assert faults[ 0 ].startswith( "run-a: " ) and "holds 1 voice.result for 2 result frames, 0 interrupted, 0 of a refused launch; expected 2" in faults[ 0 ]
    assert faults[ 1 ].startswith( "run-b: " ) and "added ['extra']" in faults[ 1 ]
    assert faults[ 2 ] == "no voice.result on the engine scripted_engine in any registered run"


def test_row_282_a_refused_launchs_result_frame_is_left_out_of_the_count( tmp_path ):
    """
    Verify a refused launch's result frame is counted apart and expects no record.

    The folder holds a refused launch, then a launch that opens and answers one turn and has one interrupted.

    Ensures:
        - three result frames: one of a refused launch, one interrupted, one answered with its record.
        - the refused frame is not read as interrupted, and check_stop_runs reports nothing.
        - a result frame before the folder's first `session.spawned` counts as opened: a swept folder may begin inside a launch.

    Raises:
        - AssertionError when a count is wrong or a fault is reported.
    """
    opening = ( "engine.frame", { "event_kind": "init", "raw": { "event": "init" }, "bytes": 1 } )
    write_segment( tmp_path / "a", [ ( "session.spawned", {} ), build_frame( FAILED ), ( "session.launch_refused", {} ),
                                     ( "session.spawned", {} ), opening, build_frame( SUCCESS ), ( "voice.result", GOOD_RECORD ),
                                     build_frame( INTERRUPTED ) ] )
    census = count_voice_census( tmp_path / "a" )
    assert ( census.result_frames, census.interrupted_frames, census.refused_frames, len( census.voice_results ) ) == ( 3, 1, 1, 1 )
    assert check_stop_runs( [ StopRun( "run-a", "fake_engine", ( str( tmp_path / "a" ), ) ) ], ( "fake_engine", ) ) == []
    write_segment( tmp_path / "b", [ build_frame( SUCCESS ), ( "voice.result", GOOD_RECORD ) ] )
    assert count_voice_census( tmp_path / "b" ).refused_frames == 0


def test_row_282_a_real_refused_launch_on_the_scripted_engine_writes_no_record_and_passes_the_census( tmp_path ):
    """
    Verify the census on a real log folder of a launch the scripted engine refuses.

    Ensures:
        - the launch is refused, and its log holds one result frame, read as a refused launch's, and no `voice.result`.
        - check_stop_runs over that folder reports nothing but the absent record of the engine as a whole.

    Raises:
        - AssertionError when the launch is not refused or the census faults.
    """
    async def go():
        """Ensures: the log folder of one refused launch, closed."""
        folder      = tmp_path / "log"
        harness     = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=True )
        session_log = SessionLog( folder, "a1b2c3d4", LogSettings( segment_max_megabytes=10, frame_max_kilobytes=64 ), clock=FixedClock(), zone=ZONE )
        await session_log.start()
        harness.session.collaborators.log = TeeLog( harness.log, session_log )
        assert await harness.session.start() == "refused"
        assert "session.launch_refused" in harness.log.kinds()
        await session_log.close()
        return folder

    folder = asyncio.run( go() )
    census = count_voice_census( folder )
    assert ( census.result_frames, census.interrupted_frames, census.refused_frames, len( census.voice_results ) ) == ( 1, 0, 1, 0 )
    assert check_stop_runs( [ StopRun( "refused", "scripted_engine", ( str( folder ), ) ) ], ( "scripted_engine", ) ) == [
        "no voice.result on the engine scripted_engine in any registered run" ]

def test_the_register_returns_each_run_in_order_and_refuses_an_engine_detail_14_does_not_name( tmp_path ):
    """
    Verify the register round-trips runs, starts empty, and refuses an unnamed engine.

    Ensures:
        - an absent register lists nothing; two registered runs come back in order with their folders.
        - an engine outside detail 14 is refused and not written.

    Raises:
        - AssertionError when the register misreads or accepts an unnamed engine.
    """
    register = tmp_path / "register.jsonl"
    assert list_stop_run_logs( register ) == []
    register_stop_run( register, "G1", "agy", [ tmp_path / "x", tmp_path / "y" ] )
    register_stop_run( register, "fakes", "scripted_engine", [ tmp_path / "z" ] )
    with pytest.raises( ValueError ): register_stop_run( register, "bad", "claude", [ tmp_path ] )
    assert list_stop_run_logs( register ) == [ StopRun( "G1", "agy", ( str( tmp_path / "x" ), str( tmp_path / "y" ) ) ),
                                              StopRun( "fakes", "scripted_engine", ( str( tmp_path / "z" ), ) ) ]
    assert REAL_ENGINES == ( "agy", )


# ---------------------------------------------------------------- Voice-5 on the fakes: real sessions, real log folders

def build_launch_line( engine ):
    """
    Return a launch-line builder for one fake engine of detail 14.

    Requires:
        - engine is one of `FAKE_ENGINES`.

    Ensures:
        - the builder returns the engine's command line, with `--conversation <id>` when an id is given.

    Raises:
        - nothing
    """
    head = [ sys.executable, str( FAKES / f"{engine}.py" ) ] + ( [ "jetski" ] if engine == "fake_engine" else [] )
    return lambda conversation_id: head + [ "--input-format", "stream-json" ] + ( [ "--conversation", conversation_id ] if conversation_id else [] )


async def run_fake_engine( tmp_path, engine ):
    """
    Run one session on a fake engine into a real log folder.

    The session answers one turn, has one cut by an urgent message, and answers that message.

    Requires:
        - tmp_path is a writable folder; engine is one of `FAKE_ENGINES`.

    Ensures:
        - returns the log folder, closed, holding three result frames of which one is interrupted.

    Raises:
        - AssertionError when the session does not reach a step in time.
    """
    folder      = tmp_path / engine / "log"
    ( tmp_path / engine ).mkdir()
    harness     = Harness( tmp_path / engine, environment={ "FAKE_STORE": str( tmp_path / engine / "store" ) } )
    session_log = SessionLog( folder, "a1b2c3d4", LogSettings( segment_max_megabytes=10, frame_max_kilobytes=64 ), clock=FixedClock(), zone=ZONE )
    await session_log.start()
    harness.build_launch_line  = build_launch_line( engine )
    harness.session.collaborators.log = TeeLog( harness.log, session_log )
    session = harness.session
    assert await session.start() == "started"
    await session.deliver( harness.message( "hello" ) )
    await wait_until( lambda: len( harness.log.of( "voice.result" ) ) == 1 and session.state == SessionState.idle )
    await session.deliver( harness.message( "count" if engine == "fake_engine" else "sleep:5" ) )
    await wait_until( lambda: session.state == SessionState.busy and any( data[ "event_kind" ] == "text" for data in harness.log.of( "engine.frame" ) )
                      if engine == "fake_engine" else session.state == SessionState.busy )
    await session.deliver( harness.message( "stop-it", urgent=True ) )
    await wait_until( lambda: len( harness.log.of( "voice.result" ) ) == 2 and session.state == SessionState.idle, seconds=15.0 )
    await session.stop()
    await session_log.close()
    return folder


def test_voice_5_on_the_fakes_every_engine_detail_14_names_has_a_record( tmp_path ):
    """
    Verify the fakes' half over both fake engines at once, as the stop reads its runs.

    Ensures:
        - each fake engine's folder holds three result frames, one interrupted, and two `voice.result` records.
        - with both runs registered, check_stop_runs over `FAKE_ENGINES` reports nothing.

    Raises:
        - AssertionError when an engine lacks a record or a run faults.
    """
    register = tmp_path / "register.jsonl"
    for engine in FAKE_ENGINES:
        folder = asyncio.run( run_fake_engine( tmp_path, engine ) )
        census = count_voice_census( folder )
        assert ( census.result_frames, census.interrupted_frames, len( census.voice_results ) ) == ( 3, 1, 2 ), engine
        register_stop_run( register, f"voice-5 on {engine}", engine, [ folder ] )
    assert check_stop_runs( list_stop_run_logs( register ), FAKE_ENGINES ) == []
