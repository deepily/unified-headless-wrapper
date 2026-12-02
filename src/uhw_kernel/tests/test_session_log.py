"""Log-1 (every writer path) and Log-4 (redaction and the size cap) of the log spec, Section 9, on the fakes."""
import asyncio
import hashlib
import json
import re
from datetime import datetime, timezone

import pytest

from uhw_kernel import session_log
from uhw_kernel.session_log import CATALOGUE, LogSettings, SessionLog, cap_data, is_durable_kind

SETTINGS     = LogSettings( segment_max_megabytes=1, frame_max_kilobytes=1024 )
IDENTITY     = { "kernel_version": "0.1", "engine": "agy", "engine_version": "1.5.20", "model": "fable-5.2-high" }
FLEET_KEY    = "ck_live_" + "a1B2_-" * 12
ENVELOPE_KEYS = [ "timestamp", "monotonic", "sequence", "persona_id", "turn_id", "kind", "data" ]


class FakeClock:
    def __init__( self, start="2026-12-01T12:00:00" ):
        self.now   = datetime.fromisoformat( start ).replace( tzinfo=timezone.utc ).timestamp()
        self.ticks = 0.0
    def time( self ):      return self.now
    def monotonic( self ): self.ticks += 0.001; return self.ticks
    def step( self, seconds ): self.now += seconds


def run( coroutine ):
    return asyncio.run( coroutine )


def read_records( directory ):
    records = []
    for path in sorted( directory.glob( "*.jsonl" ) ):
        for line in path.read_text( encoding="utf-8" ).split( "\n" )[ :-1 ]:
            record = json.loads( line )
            assert record[ "kind" ] in CATALOGUE, record[ "kind" ]          # Log-1: every kind written is in Section 4
            records.append( record )
    return records


def open_log( directory, clock=None, settings=SETTINGS ):
    return SessionLog( directory, "a1b2c3d4", settings, clock=clock if clock is not None else FakeClock(), identity=IDENTITY )


# ---------------------------------------------------------------- Log-1

def test_log_1_envelope_has_the_seven_fields_in_order_and_typed( tmp_path ):
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "session.state", { "from": "idle", "to": "busy", "reason": "envelope" }, turn_id=3 )
        await log.append( "engine.stderr", { "line": "hello" } )
        await log.close()
    run( go() )
    records = read_records( tmp_path )
    for record in records:
        assert list( record ) == ENVELOPE_KEYS
        assert re.fullmatch( r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z", record[ "timestamp" ] )
        assert isinstance( record[ "monotonic" ], float ) and isinstance( record[ "sequence" ], int )
        assert record[ "persona_id" ] == "a1b2c3d4" and isinstance( record[ "data" ], dict )
        assert record[ "kind" ] in CATALOGUE
    assert [ record[ "turn_id" ] for record in records ] == [ None, 3, None ]
    assert [ record[ "sequence" ] for record in records ] == [ 1, 2, 3 ]


def test_log_1_first_line_of_a_segment_is_log_segment_with_its_chain( tmp_path ):
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.close()
    run( go() )
    first = read_records( tmp_path )[ 0 ]
    assert first[ "kind" ] == "log.segment"
    assert first[ "data" ] == { "schema_version": 1, "kernel_version": "0.1", "engine": "agy", "engine_version": "1.5.20",
                                "model": "fable-5.2-high", "previous_segment": None, "first_sequence": 1, "reason": "start" }


def test_log_1_sequence_is_strictly_increasing_across_a_size_roll_a_day_roll_and_a_restart( tmp_path ):
    clock = FakeClock( "2026-12-01T23:59:00" )
    async def first_run():
        log = open_log( tmp_path, clock )
        await log.start()
        await log.append( "voice.result", { "text": "x" * ( 1024 * 1024 + 10 ) } )      # not capped; fills the segment
        await log.append( "session.state", { "from": "a", "to": "b", "reason": "r" } )  # rolls first: size
        clock.step( 120 )                                                                # into the next UTC day
        await log.append( "session.state", { "from": "b", "to": "c", "reason": "r" } )  # rolls first: day
        await log.close()
    async def second_run():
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


def test_log_1_segment_names_are_utc_and_sort_chronologically_even_within_one_second( tmp_path ):
    clock = FakeClock()
    async def go():
        for _ in range( 3 ):
            log = open_log( tmp_path, clock )
            await log.start()
            await log.close()
    run( go() )
    names = sorted( path.name for path in tmp_path.glob( "*.jsonl" ) )
    assert len( set( names ) ) == 3 and names[ 0 ].startswith( "2026.12.01-1200" )
    assert [ record[ "data" ][ "previous_segment" ] for record in read_records( tmp_path ) ] == [ None ] + names[ :-1 ]
    assert all( re.fullmatch( r"2026\.12\.01-\d{6}\.jsonl", name ) for name in names )


def test_log_1_a_line_cut_short_by_a_crash_does_not_stop_the_sequence( tmp_path ):
    async def first_run():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "session.state", { "from": "a", "to": "b", "reason": "r" } )
        await log.close()
    run( first_run() )
    segment = sorted( tmp_path.glob( "*.jsonl" ) )[ -1 ]
    with open( segment, "ab" ) as damaged: damaged.write( b'{"timestamp":"2026-12-01T12:00:00.000000Z","sequence":99,"ki' )
    async def second_run():
        log = open_log( tmp_path, FakeClock( "2026-12-01T12:05:00" ) )
        await log.start()
        await log.close()
    run( second_run() )
    assert read_records( tmp_path )[ -1 ][ "sequence" ] == 3 and read_records( tmp_path )[ -1 ][ "kind" ] == "log.segment"


def test_log_1_only_the_writer_creates_files_and_only_segments( tmp_path ):
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.stderr", { "line": "boom" } )
        await log.close()
    run( go() )
    assert [ path.suffix for path in tmp_path.iterdir() ] == [ ".jsonl" ]
    assert not ( tmp_path / "engine.stderr" ).exists()


def test_log_1_the_kernel_log_has_a_null_persona_id( tmp_path ):
    async def go():
        log = SessionLog( tmp_path, None, SETTINGS, clock=FakeClock() )
        await log.start()
        await log.append( "kernel.started", { "version": "0.1" } )
        await log.close()
    run( go() )
    assert [ record[ "persona_id" ] for record in read_records( tmp_path ) ] == [ None, None ]


def test_log_1_durable_kinds_are_the_ones_the_spec_marks():
    for kind in ( "log.segment", "log.swept", "session.spawned", "session.model_reported", "inbox.written", "gate.deny", "gate.ask" ):
        assert is_durable_kind( kind ), kind
    for kind in ( "engine.frame", "engine.stderr", "inbox.received", "gate.allow", "kernel.started", "voice.result", "log.truncated" ):
        assert not is_durable_kind( kind ), kind


def test_log_1_a_durable_append_syncs_and_a_plain_one_does_not( tmp_path, monkeypatch ):
    synced = []
    monkeypatch.setattr( session_log.os, "fsync", lambda descriptor: synced.append( descriptor ) )
    async def go():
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
    async def go():
        log = open_log( tmp_path )
        with pytest.raises( RuntimeError ): log.append( "session.state", {} )                 # before start
        await log.start()
        for kind in ( "Session.State", "state", "a.b.c.d", "session.state-x", "" ):
            with pytest.raises( ValueError ): log.append( kind, {} )
        await log.close()
        with pytest.raises( RuntimeError ): log.append( "session.state", {} )
    run( go() )


def test_log_1_records_keep_their_order_when_queued_together( tmp_path ):
    async def go():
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
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.stderr", { "line": f"token {FLEET_KEY} leaked" } )
        await log.append( "engine.frame", { "event_kind": "tool_done", "raw": { "step_update": { "text_delta": f"out: {FLEET_KEY}" } } } )
        await log.close()
    run( go() )
    raw = b"".join( path.read_bytes() for path in tmp_path.glob( "*.jsonl" ) ).decode()
    assert FLEET_KEY not in raw and FLEET_KEY[ :20 ] not in raw
    assert len( re.findall( r"<redacted:fleet_key:[0-9a-f]{8}>", raw ) ) == 2
    assert [ path for path in tmp_path.iterdir() if path.name != path.stem + ".jsonl" ] == []     # no engine.stderr file


def test_log_4_an_ini_password_on_its_own_line_is_redacted_inside_a_value( tmp_path ):
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.stderr", { "line": "[db]\npassword = hunter2\n" } )
        await log.close()
    run( go() )
    raw = b"".join( path.read_bytes() for path in tmp_path.glob( "*.jsonl" ) ).decode()
    assert "hunter2" not in raw and "<redacted:ini_password:" in raw


def test_log_4_a_three_mebibyte_tool_result_is_head_tail_original_bytes_and_sha256( tmp_path ):
    big = "H" * 1000 + "m" * ( 3 * 1024 * 1024 ) + "T" * 1000
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.frame", { "event_kind": "tool_done", "raw": { "step_update": { "text_delta": big } }, "bytes": len( big ) } )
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
    small = { "line": "short" }
    assert cap_data( small, 1024 ) is small
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "session.spawned", { "argv": [ "x" * ( 2 * 1024 * 1024 ) ] } )
        await log.close()
    run( go() )
    record = [ record for record in read_records( tmp_path ) if record[ "kind" ] == "session.spawned" ][ 0 ]
    assert "truncated" not in record[ "data" ] and len( record[ "data" ][ "argv" ][ 0 ] ) == 2 * 1024 * 1024


def test_the_catalogue_names_only_well_formed_kinds():
    assert all( session_log.KIND_SHAPE.match( kind ) for kind in CATALOGUE )


def test_log_1_a_line_cut_short_that_is_still_valid_json_is_not_counted( tmp_path ):
    async def first_run():
        log = open_log( tmp_path )
        await log.start()
        await log.close()
    run( first_run() )
    with open( sorted( tmp_path.glob( "*.jsonl" ) )[ -1 ], "ab" ) as damaged: damaged.write( b'{"sequence":99}' )   # no newline
    async def second_run():
        log = open_log( tmp_path, FakeClock( "2026-12-01T12:05:00" ) )
        await log.start()
        await log.close()
    run( second_run() )
    second = [ record for record in read_records_tolerant( tmp_path ) if record.get( "kind" ) == "log.segment" ][ -1 ]
    assert second[ "sequence" ] == 2 and second[ "data" ][ "first_sequence" ] == 2


def read_records_tolerant( directory ):
    records = []
    for path in sorted( directory.glob( "*.jsonl" ) ):
        for line in path.read_bytes().split( b"\n" ):
            if line.strip(): records.append( json.loads( line ) )
    return records


def test_log_1_a_new_segment_sorts_after_the_newest_even_when_the_clock_steps_back( tmp_path ):
    async def go( clock ):
        log = open_log( tmp_path, clock )
        await log.start()
        await log.close()
    run( go( FakeClock( "2026-12-01T12:00:00" ) ) )
    run( go( FakeClock( "2026-12-01T11:00:00" ) ) )                    # an hour earlier
    names = [ path.name for path in sorted( tmp_path.glob( "*.jsonl" ) ) ]
    assert len( names ) == 2 and names[ 1 ] > names[ 0 ] and names[ 1 ] != "2026.12.01-110000.jsonl"
    assert [ record[ "data" ][ "previous_segment" ] for record in read_records( tmp_path ) ] == [ None, names[ 0 ] ]


def test_log_1_the_catalogue_holds_every_kind_the_console_mapper_levels_and_the_spec_names():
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
    async def go():
        log = open_log( tmp_path )
        await log.start()
        await log.append( "engine.frame", { "raw": { FLEET_KEY: "value" } } )
        await log.close()
    run( go() )
    raw = b"".join( path.read_bytes() for path in tmp_path.glob( "*.jsonl" ) ).decode()
    assert FLEET_KEY not in raw and FLEET_KEY[ :20 ] not in raw and "<redacted:fleet_key:" in raw


def test_the_kinds_the_integration_review_found_missing_are_in_the_catalogue():
    for kind in ( "fleet.admitted", "fleet.refused", "engine.quota_exhausted", "engine.pool_reopened", "session.turn_deferred", "session.hibernated",
                  "watch.idle_advised", "inbox.suppressed", "inbox.broadcast_acked", "gate.grant", "gate.grant_refused", "persona.setting", "provision.worktree" ):
        assert kind in CATALOGUE, kind
