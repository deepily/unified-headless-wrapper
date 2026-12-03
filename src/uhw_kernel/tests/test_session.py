"""The session's state table, launch decision, interrupt and respawn, held-turn watch and pressure detector, on a scripted engine.

Launch-1, Pressure-1 to Pressure-3, Interrupt-1 and Interrupt-2 of the plan's phase 2, and the state table's own tests. No network.
Every record the session writes is checked against the session log's closed catalogue.
"""
import asyncio
import datetime
import json
import re
import sys
import time
from pathlib import Path

import pytest
from zoneinfo import ZoneInfo

from uhw_kernel import session as session_module
from uhw_kernel.context_window_lookup import build_table
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.events import InboundMessage, SessionState
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.launch import Launch
from uhw_kernel.session import ( DISPOSITION_DEFERRED, DISPOSITION_QUEUED, DISPOSITION_WRITTEN, PressureSettings, Session,
                                 SessionCollaborators, SessionIdentity, SessionSettings, compute_occupancy, select_pressure_lines )
from uhw_kernel.session_log import CATALOGUE

ENGINE = str( Path( __file__ ).parent / "fakes" / "scripted_engine.py" )
ZONE   = ZoneInfo( "America/New_York" )


class FixedClock:
    """The wall clock stands at 12:00:00 on 2026-12-01 in the application's zone; the monotonic clock is real."""
    def time( self ): return datetime.datetime( 2026, 12, 1, 12, 0, 0, tzinfo=ZONE ).timestamp()
    def monotonic( self ): return time.monotonic()

MODEL  = "fable-5.1-high"


class FakeLog:
    def __init__( self ): self.records = []
    def append( self, kind, data, turn_id=None, durable=False ):
        assert kind in CATALOGUE, kind
        self.records.append( ( kind, data ) )
        future = asyncio.get_running_loop().create_future(); future.set_result( None )
        return future
    def of( self, kind ): return [ data for name, data in self.records if name == kind ]
    def kinds( self ): return [ name for name, _ in self.records ]


class Harness:
    def __init__( self, tmp_path, environment=None, is_new=False, conversation_id=None, on_resume_mismatch="close", **overrides ):
        self.log, self.blocks, self.cards, self.kernel_records, self.rows, self.alerts = FakeLog(), [], [], [], [], []
        self.environment = dict( environment or {} )
        self.fail_card = False
        pressure = PressureSettings( context_windows=build_table(), class_boundary_tokens=500000, notice_ratio={ "1m": 0.40, "200k": 0.60 },
                                     respin_ratio={ "1m": 0.50, "200k": 0.75 }, compaction_drop_fraction=0.50, action=overrides.pop( "action", "respin" ),
                                     respin_ratio_override=None, compaction_action=overrides.pop( "compaction_action", "none" ) )
        settings = dict( held_turn_seconds=600, held_turn_action="advise", interrupt_exit_seconds=30, launch_opening_seconds=10,
                         stderr_lines_per_minute=600, pressure=pressure )
        settings.update( overrides )
        identity = SessionIdentity( persona_id="a1b2c3d4", name="Alpha", manager_id="m0000001", engine="agy", model_requested=MODEL, is_new=is_new,
                                    conversation_id=conversation_id, on_resume_mismatch=on_resume_mismatch, environment=self.environment )
        self.ledger = Ledger( str( tmp_path / "inbox.json" ), ZONE )
        self.inbox  = Inbox( "a1b2c3d4", self.ledger, lambda kind, data, turn_id=None: self.log.append( kind, data, turn_id ), ZONE, clock=FixedClock() )
        collaborators = SessionCollaborators( log=self.log, clock=FixedClock(), inbox=self.inbox, build_launch=self.build_launch, zone=ZONE,
                                              write_block=lambda manager_id, block, wakes: self.blocks.append( ( manager_id, block, wakes ) ),
                                              post_card=self.post_card, write_record=lambda name, fields: self.kernel_records.append( ( name, fields ) ),
                                              write_row=lambda fields: self.rows.append( fields ), post_alert=self.alerts.append,
)
        self.session = Session( identity, SessionSettings( **settings ), collaborators, tick_seconds=0.05, stop_term_seconds=0.3, stop_kill_seconds=0.3 )

    def build_launch_line( self, conversation_id ):
        return [ sys.executable, ENGINE, "--input-format", "stream-json" ] + ( [ "--conversation", conversation_id ] if conversation_id else [] )

    def build_launch( self, conversation_id ):
        line = self.build_launch_line( conversation_id )
        return Launch( line, line, {} )

    def post_card( self, card, **context ):
        if self.fail_card: raise RuntimeError( "400: type info refused" )
        self.cards.append( card )

    def message( self, text, urgent=False, kind="voice" ):
        return InboundMessage( "a1b2c3d4", f"n-{text}-{len( self.log.records )}", kind, "web" if kind == "voice" else None, text, urgent, FixedClock().time() )


def last_pressure( harness ):
    """The newest `pressure` the session wrote to the row (state changes write the row too)."""
    return [ fields[ "pressure" ] for fields in harness.rows if "pressure" in fields ][ -1 ]


def sent( harness, index ):
    """The text of the index-th envelope written to the engine's stdin."""
    return harness.log.of( "engine.stdin" )[ index ][ "raw" ][ "message" ][ "content" ]


def run( coroutine ):
    return asyncio.run( coroutine )


async def wait_until( condition, seconds=8.0 ):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition(): return
        await asyncio.sleep( 0.02 )
    raise AssertionError( "condition not met in time" )


async def finish( harness ):
    await harness.session.stop()


# ---------------------------------------------------------------- pure helpers

def test_occupancy_is_the_prompt_size_of_one_model_call():
    assert compute_occupancy( { "input_tokens": 1000, "output_tokens": 50, "cache_read_tokens": 250 } ) == 1250
    assert compute_occupancy( { "input_tokens": 1000 } ) == 1000


def test_the_pressure_lines_follow_the_ceiling_class_and_the_manifest():
    harness = Harness( Path( "." ) )
    settings = harness.session.settings.pressure
    assert select_pressure_lines( 256000, settings ) == ( 0.60, 0.75 )
    assert select_pressure_lines( 987000, settings ) == ( 0.40, 0.50 )
    assert select_pressure_lines( 500000, settings ) == ( 0.40, 0.50 )
    from dataclasses import replace
    assert select_pressure_lines( 256000, replace( settings, respin_ratio_override=0.9 ) ) == ( 0.60, 0.9 )


# ---------------------------------------------------------------- the state table

def test_state_table_idle_message_starts_a_turn_and_the_result_returns_to_idle( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        session = harness.session
        assert await session.start() == "started" and session.state == SessionState.idle
        assert await session.deliver( harness.message( "hello" ) ) == DISPOSITION_WRITTEN
        assert session.state == SessionState.busy and session.turn_id == 1
        await wait_until( lambda: session.state == SessionState.idle )
        assert len( harness.log.of( "engine.stdin" ) ) == 1 and re.fullmatch( r"\[voice \d\d:\d\d:\d\d\]\nhello", sent( harness, 0 ) )
        assert [ data[ "to" ] for data in harness.log.of( "session.state" ) ] == [ "busy", "idle" ]
        assert harness.rows[ 0 ] == { "spawn": { "status": "spawned" } }
        await finish( harness )
        assert session.state == SessionState.closed and harness.log.of( "session.stopped" )[ 0 ][ "by" ] == "cli"
    run( go() )


def test_state_table_messages_during_a_turn_queue_and_merge_into_one_envelope_at_the_result( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "sleep:0.6" ) )
        assert await session.deliver( harness.message( "second" ) ) == DISPOSITION_QUEUED
        assert await session.deliver( harness.message( "third" ) ) == DISPOSITION_QUEUED
        assert len( harness.inbox.queue ) == 2 and session.state == SessionState.busy             # a message that is not urgent never interrupts
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 )
        merged = sent( harness, 1 )
        assert merged.startswith( "[inbox: 2 messages" ) and merged.index( "\nsecond" ) < merged.index( "\nthird" ) and session.turn_id == 2
        await wait_until( lambda: session.state == SessionState.idle )
        assert "session.interrupt" not in harness.log.kinds() and "interrupting" not in [ data[ "to" ] for data in harness.log.of( "session.state" ) ]
        await finish( harness )
    run( go() )


def test_state_table_frames_are_logged_with_their_lifted_fields( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        frames = harness.log.of( "engine.frame" )
        assert [ frame[ "event_kind" ] for frame in frames ] == [ "init", "text", "result" ]
        text = [ frame for frame in frames if frame[ "event_kind" ] == "text" ][ 0 ]
        assert text[ "text_at" ] == [ "step_update", "text_delta" ] and text[ "bytes" ] > 0
        await finish( harness )
    run( go() )


def test_state_table_a_closed_session_writes_nothing( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=True )
        await harness.session.start()
        assert harness.session.state == SessionState.closed
        assert await harness.session.deliver( harness.message( "hello" ) ) == DISPOSITION_QUEUED
        assert len( harness.log.of( "session.spawned" ) ) == 1
    run( go() )


def test_capacity_3_the_engines_end_reads_the_kill_count_at_once_and_a_crash_after_a_told_kill_is_oom_killed( tmp_path ):
    """Row 206: the collaborator is called with the ended process before the crash is recorded, and `oom_killed` asks whether that launch's kill was told."""
    async def go():
        for told in ( True, False ):
            ( tmp_path / str( told ) ).mkdir()
            harness = Harness( tmp_path / str( told ), environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / f"crashed-{told}" ) } )
            session, ended, asked = harness.session, [], []
            session.collab.read_kills_at_engine_end = lambda process: ended.append( ( process, "session.crashed" in harness.log.kinds() ) )
            session.collab.is_kill_told             = lambda process: ( asked.append( process ), told )[ 1 ]
            await session.start()
            launched = session.process
            await session.deliver( harness.message( "crash" ) )
            await wait_until( lambda: session.process is None and session.state == SessionState.idle )
            assert ended == [ ( launched, False ) ] and asked == [ launched ]          # read before the crash is recorded, for that launch
            assert harness.log.of( "session.crashed" )[ 0 ][ "oom_killed" ] is told
    run( go() )


def test_state_table_the_engine_is_launched_for_the_first_message_when_none_runs_and_a_crash_leaves_the_row_idle( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) } )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "crash" ) )
        await wait_until( lambda: session.process is None and session.state == SessionState.idle )
        assert harness.log.of( "session.exited" )[ 0 ][ "code" ] == 3 and harness.log.of( "session.crashed" )[ 0 ][ "in_turn" ] is True
        assert len( harness.alerts ) == 1
        assert await session.deliver( harness.message( "hello" ) ) == DISPOSITION_WRITTEN       # lazy start
        assert len( harness.log.of( "session.spawned" ) ) == 2
        await wait_until( lambda: session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_state_table_a_snap_binary_is_refused_before_any_spawn( tmp_path, monkeypatch ):
    async def go():
        harness = Harness( tmp_path )
        monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/agy" )
        with pytest.raises( RuntimeError ): await harness.session.start()
        assert harness.log.of( "session.spawned" ) == []
        harness.session.monitor_task.cancel()
    run( go() )


def test_state_table_stop_closes_stdin_and_records_the_grace_used( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.stop( by="api" )
        stopped = harness.log.of( "session.stopped" )[ 0 ]
        assert stopped[ "by" ] == "api" and stopped[ "grace_seconds_used" ] < 5 and harness.session.state == SessionState.closed
    run( go() )


def test_state_table_stderr_is_capped_per_minute_and_the_excess_is_one_truncation_record( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_STDERR_LINES": "6" }, stderr_lines_per_minute=2 )
        await harness.session.start()
        await wait_until( lambda: len( harness.session.standard_error ) == 6 )
        await finish( harness )
        assert len( harness.log.of( "engine.stderr" ) ) == 2
        assert harness.log.of( "log.truncated" )[ 0 ][ "dropped" ] == 4 and harness.log.of( "log.truncated" )[ 0 ][ "stream" ] == "stderr"
    run( go() )


# ---------------------------------------------------------------- resume mismatch

def test_resume_mismatch_closes_by_default_and_alerts( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_INIT_ID": "bbbb" }, conversation_id="aaaa" )
        await harness.session.start()
        mismatch = harness.log.of( "session.resume_mismatch" )[ 0 ]
        assert mismatch == { "requested": "aaaa", "got": "bbbb", "action": "close" } and len( harness.alerts ) == 1
        assert harness.session.state == SessionState.closed and harness.session.conversation_id == "aaaa"
    run( go() )


def test_resume_mismatch_continues_only_when_the_manifest_says_so( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_INIT_ID": "bbbb" }, conversation_id="aaaa", on_resume_mismatch="continue" )
        await harness.session.start()
        assert harness.log.of( "session.resume_mismatch" )[ 0 ][ "action" ] == "continue" and len( harness.alerts ) == 1
        assert harness.session.state == SessionState.idle and harness.session.conversation_id == "bbbb"
        await finish( harness )
    run( go() )


def test_a_resumed_conversation_that_matches_is_not_a_mismatch( tmp_path ):
    async def go():
        harness = Harness( tmp_path, conversation_id="aaaa" )
        await harness.session.start()
        assert harness.log.of( "session.resume_mismatch" ) == [] and harness.session.conversation_id == "aaaa"
        assert "--conversation" in harness.log.of( "session.spawned" )[ 0 ][ "argv" ]
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- Launch-1

def test_launch_1_a_refused_launch_of_a_new_persona_closes_it_and_tells_its_manager( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=True )
        assert await harness.session.start() == "refused"
        refused = harness.log.of( "session.launch_refused" )
        assert len( refused ) == 1 and refused[ 0 ][ "error" ] == "model 'nope' is not available" and refused[ 0 ][ "exit_code" ] == 1
        assert refused[ 0 ][ "model_requested" ] == MODEL
        assert "session.crashed" not in harness.log.kinds() and "session.launch_silent" not in harness.log.kinds()
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ] == ( "[kernel 12:00:00 alert refused a1b2c3d4]\n"
                                                                            "Alpha did not start: its engine refused the launch. The engine said: \"model 'nope' is not available\"." )
        assert harness.blocks[ 0 ][ 0 ] == "m0000001" and harness.blocks[ 0 ][ 2 ] is True and harness.cards[ 0 ][ "type" ] == "alert"
        assert { "spawn": { "status": "failed", "reason": "engine_refused" } } in harness.rows
        assert harness.session.state == SessionState.closed
    run( go() )


def test_launch_1_a_refused_wake_is_deferred_the_next_message_does_not_launch_and_allow_launch_does( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=False )
        session = harness.session
        assert await session.start() == "refused"
        assert harness.log.of( "session.resume_deferred" ) == [ { "reason": "engine_refused" } ]
        assert harness.blocks[ 0 ][ 1 ].startswith( "[kernel 12:00:00 alert deferred a1b2c3d4]\nAlpha's wake is deferred: its engine refused the launch." )
        assert "session.crashed" not in harness.log.kinds() and session.state == SessionState.idle and session.launch_blocked == "refused"
        assert await session.deliver( harness.message( "kept" ) ) == DISPOSITION_DEFERRED
        assert len( harness.log.of( "session.spawned" ) ) == 1 and len( harness.inbox.queue ) == 1       # not launched again
        harness.environment[ "SCRIPT_MODE" ] = "normal"
        assert await session.allow_launch() is True
        assert len( harness.log.of( "session.spawned" ) ) == 2
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 1 and session.state == SessionState.idle )
        assert sent( harness, 0 ).endswith( "\nkept" ) and session.launch_blocked is None
        await finish( harness )
    run( go() )


def test_launch_1_allow_launch_with_nothing_to_lift_starts_no_engine_and_writes_no_record( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        before = list( harness.log.records )
        assert await harness.session.allow_launch() is False
        assert harness.log.records == before and len( harness.log.of( "session.spawned" ) ) == 1
        await finish( harness )
    run( go() )


def test_launch_1_a_silent_launch_is_ended_at_the_launch_clock_and_said_once( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "silent" }, is_new=True, launch_opening_seconds=1 )
        started = time.monotonic()
        assert await harness.session.start() == "silent"
        assert 0.9 <= time.monotonic() - started < 4
        assert harness.log.of( "session.launch_silent" ) == [ { "waited_seconds": 1, "model_requested": MODEL } ]
        assert "session.launch_refused" not in harness.log.kinds() and "session.crashed" not in harness.log.kinds()
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ].endswith( "Alpha did not start: its engine was not ready within 1 second." )
        assert harness.log.of( "engine.stderr" )[ 0 ][ "line" ].startswith( "warning:" )             # output that is not an opening frame
        assert harness.session.state == SessionState.closed
    run( go() )


def test_launch_1_a_refused_permission_word_is_a_refused_launch_decided_on_the_frame( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "strict" }, is_new=True )
        started = time.monotonic()
        assert await harness.session.start() == "refused"
        assert time.monotonic() - started < 5                                                           # not the launch clock
        refused = harness.log.of( "session.launch_refused" )[ 0 ]
        assert refused[ "error" ] == "the engine started in permission mode 'strict', not 'always-proceed'" and refused[ "exit_code" ] is None
        assert "session.launch_silent" not in harness.log.kinds() and "session.crashed" not in harness.log.kinds()
        assert harness.session.state == SessionState.closed
    run( go() )


def test_launch_1_the_permission_word_with_a_space_after_it_starts_the_persona( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_PERMISSION": "always-proceed " } )
        assert await harness.session.start() == "started"
        await finish( harness )
    run( go() )


def test_launch_1_a_quiet_turn_is_advised_once_in_a_sentence_that_states_its_age( tmp_path ):
    async def go():
        harness = Harness( tmp_path, held_turn_seconds=1 )
        await harness.session.start()
        await harness.session.deliver( harness.message( "quiet" ) )
        await wait_until( lambda: len( harness.log.of( "watch.held_turn" ) ) == 1, 6 )
        await asyncio.sleep( 1.3 )
        held = harness.log.of( "watch.held_turn" )
        assert len( held ) == 1 and held[ 0 ][ "call_id" ] is None and held[ 0 ][ "tool" ] is None and held[ 0 ][ "action" ] == "advise"
        assert len( harness.blocks ) == 1 and f"has had nothing from the engine for {held[ 0 ][ 'age_seconds' ]} second" in harness.blocks[ 0 ][ 1 ]
        assert harness.blocks[ 0 ][ 1 ].startswith( "[kernel 12:00:00 alert held a1b2c3d4]" ) and "session.interrupt" not in harness.log.kinds()
        await finish( harness )
    run( go() )


def test_launch_1_an_open_call_held_past_the_threshold_is_advised_once_and_not_interrupted_under_advise( tmp_path ):
    async def go():
        harness = Harness( tmp_path, held_turn_seconds=1 )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: len( harness.log.of( "watch.held_turn" ) ) == 1, 6 )
        await asyncio.sleep( 1.3 )
        held = harness.log.of( "watch.held_turn" )
        assert len( held ) == 1 and held[ 0 ][ "call_id" ] == "4" and held[ 0 ][ "tool" ] == "run_command"
        assert "call to run_command has been open for" in harness.blocks[ 0 ][ 1 ] and "It is not interrupted" in harness.blocks[ 0 ][ 1 ]
        assert harness.session.state == SessionState.busy
        await finish( harness )
    run( go() )


def test_launch_1_an_open_call_held_under_interrupt_is_interrupted_and_the_session_respawns( tmp_path ):
    async def go():
        harness = Harness( tmp_path, held_turn_seconds=1, held_turn_action="interrupt" )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 1, 8 )
        assert harness.log.of( "session.interrupt" )[ 0 ] == { "cause": "held_turn", "open_call_id": "4" }
        assert "It has been interrupted." in harness.blocks[ 0 ][ 1 ]
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_launch_1_a_first_turn_with_usage_and_no_model_name_writes_one_pressure_unmeasured_and_tells_no_one( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await harness.session.deliver( harness.message( "hello again" ) )
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 and harness.session.state == SessionState.idle )
        assert harness.log.of( "pressure.unmeasured" ) == [ { "turn_id": 1 } ] and harness.blocks == [] and harness.cards == []
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- Pressure-1 to Pressure-3

async def start_with_model( harness, model=MODEL ):
    await harness.session.start()
    await harness.session.report_model( model, "hook_payload" )


async def send_and_wait( harness, text ):
    count = len( harness.log.of( "engine.stdin" ) )
    await harness.session.deliver( harness.message( text ) )
    await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) >= count + 1 and harness.session.state == SessionState.idle )


def test_pressure_1_two_lines_on_a_256000_ceiling_and_the_respin_request( tmp_path ):
    async def go():
        harness = Harness( tmp_path, action="respin" )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:100000" )
        assert harness.log.of( "watch.pressure" ) == [] and last_pressure( harness )[ "status" ] == "ok"
        await send_and_wait( harness, "usage:160000:1000" )
        notice = harness.log.of( "watch.pressure" )
        assert len( notice ) == 1 and notice[ 0 ][ "line" ] == "notice" and notice[ 0 ][ "action" ] == "none" and notice[ 0 ][ "ceiling_tokens" ] == 256000
        assert notice[ 0 ][ "occupancy_tokens" ] == 161000 and notice[ 0 ][ "model" ] == MODEL and notice[ 0 ][ "source" ] == "step_update"
        assert last_pressure( harness )[ "status" ] == "notice" and harness.blocks == []
        await send_and_wait( harness, "usage:200000" )
        respin = harness.log.of( "watch.pressure" )[ 1 ]
        assert respin[ "line" ] == "respin" and respin[ "action" ] == "respin" and respin[ "ratio" ] == round( 200000 / 256000, 4 )
        assert last_pressure( harness )[ "status" ] == "over_budget"
        request = harness.log.of( "respin.requested" )
        assert len( request ) == 1 and request[ 0 ][ "trigger" ] == "pressure"
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ] == ( "[kernel 12:00:00 info pressure a1b2c3d4]\n"
                                                                            "Alpha is at 78% of its 256,000-token ceiling. It re-spins when its turn ends." )
        assert harness.blocks[ 0 ][ 2 ] is False and harness.cards == [ { "message": harness.blocks[ 0 ][ 1 ].split( "\n", 1 )[ 1 ], "priority": "low", "type": "info" } ]
        await send_and_wait( harness, "usage:210000" )
        assert len( harness.log.of( "watch.pressure" ) ) == 2                                     # one record for each upward crossing
        await finish( harness )
    run( go() )


def test_pressure_1_a_card_refused_with_a_400_keeps_the_block_and_writes_one_undelivered_record( tmp_path ):
    async def go():
        harness = Harness( tmp_path, action="respin" )
        harness.fail_card = True
        await start_with_model( harness )
        await send_and_wait( harness, "usage:200000" )
        assert len( harness.blocks ) == 1 and harness.cards == []
        assert [ name for name, _ in harness.kernel_records ] == [ "advice.undelivered" ]
        fields = harness.kernel_records[ 0 ][ 1 ]
        assert fields[ "channel" ] == "card" and fields[ "persona_id" ] == "a1b2c3d4" and fields[ "level" ] == "info" and fields[ "word" ] == "pressure"
        assert len( harness.log.of( "respin.requested" ) ) == 1
        await finish( harness )
    run( go() )


def test_pressure_2_advise_sends_one_alert_and_requests_no_respin( tmp_path ):
    async def go():
        harness = Harness( tmp_path, action="advise" )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:200000" )
        assert [ data[ "line" ] for data in harness.log.of( "watch.pressure" ) ] == [ "notice", "respin" ]
        assert harness.log.of( "watch.pressure" )[ 1 ][ "action" ] == "advise" and harness.log.of( "respin.requested" ) == []
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ].startswith( "[kernel 12:00:00 alert pressure a1b2c3d4]" ) and harness.blocks[ 0 ][ 2 ] is True
        assert "Nothing re-spins it: its settings say advise only." in harness.blocks[ 0 ][ 1 ] and harness.cards[ 0 ][ "priority" ] == "high"
        await finish( harness )
    run( go() )


def test_pressure_3_an_explicit_compaction_and_an_implicit_one_each_ask_for_a_memento_and_tell_the_manager( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:240000" )
        harness.blocks.clear(); harness.cards.clear()
        await send_and_wait( harness, "usage:45000" )                                                   # a drop of more than half, no respawn
        implicit = harness.log.of( "watch.compacted" )
        assert len( implicit ) == 1 and implicit[ 0 ] == { "before_tokens": 240000, "after_tokens": 45000, "explicit": False, "stall_seconds": None }
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ].startswith( "[kernel 12:00:00 info compacted a1b2c3d4]" )
        assert harness.blocks[ 0 ][ 1 ].endswith( "It has been asked to write its memento." )
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 3 and harness.session.state == SessionState.idle )   # the memento turn follows the result
        memento = sent( harness, 2 )
        assert memento == "[kernel 12:00:00 memento]\nYour engine compacted its context. At your next safe checkpoint, write your memento (memento_io.py write --slot io)."
        await send_and_wait( harness, "checkpoint" )
        explicit = harness.log.of( "watch.compacted" )
        assert len( explicit ) == 2 and explicit[ 1 ][ "explicit" ] is True and explicit[ 1 ][ "stall_seconds" ] == 2.5
        assert "session.respawn" not in harness.log.kinds()                                           # no respawn
        await finish( harness )
    run( go() )


def test_pressure_a_compaction_with_action_interrupt_interrupts_the_turn( tmp_path ):
    async def go():
        harness = Harness( tmp_path, compaction_action="interrupt" )
        await start_with_model( harness )
        await harness.session.deliver( harness.message( "checkpoint" ) )
        await wait_until( lambda: len( harness.log.of( "watch.compacted" ) ) == 1 )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 1 and harness.session.state == SessionState.idle )
        assert harness.log.of( "session.interrupt" ) == [ { "cause": "pressure_compaction", "open_call_id": None } ]
        await finish( harness )
    run( go() )


def test_pressure_a_model_with_no_row_is_unknown_and_nothing_follows_from_usage( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await start_with_model( harness, model="auto" )
        assert harness.log.of( "pressure.window_unknown" ) == [ { "engine": "agy", "model": "auto" } ]
        await send_and_wait( harness, "usage:2000000" )
        assert last_pressure( harness ) == { "ratio": None, "status": "unknown", "measured_at": last_pressure( harness )[ "measured_at" ] }
        assert harness.log.of( "watch.pressure" ) == [] and harness.blocks == []
        await harness.session.report_model( "auto", "hook_payload" )
        assert len( harness.log.of( "pressure.window_unknown" ) ) == 1
        await finish( harness )
    run( go() )


def test_pressure_before_the_first_report_nothing_is_read( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await send_and_wait( harness, "usage:200000" )
        assert last_pressure( harness )[ "status" ] == "unknown" and harness.log.of( "watch.pressure" ) == []
        await finish( harness )
    run( go() )


def test_the_model_report_comes_only_from_the_engines_own_source_and_a_later_name_is_recorded_once( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.report_model( "Claude Fable 5.1 (High)", "opening_frame" )              # the launch's echo is no report
        assert harness.log.of( "session.model_reported" ) == []
        await harness.session.report_model( "fable-5.1-high", "hook_payload" )
        await harness.session.report_model( "fable-5.2-high", "hook_payload" )
        await harness.session.report_model( "fable-5.2-high", "hook_payload" )
        assert harness.log.of( "session.model_reported" ) == [ { "model": "fable-5.1-high" } ]
        assert harness.log.of( "session.model_changed" ) == [ { "from": "fable-5.1-high", "to": "fable-5.2-high" } ]
        assert { "reported_model": "fable-5.1-high" } in harness.rows
        with pytest.raises( ValueError ): await harness.session.report_model( "x", "hook-payload" )
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- Interrupt-1 and Interrupt-2

def test_interrupt_1_an_engine_that_exits_after_the_signal_is_waited_for_and_the_urgent_message_is_answered_on_the_same_conversation( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_EXIT_DELAY": "0.4" } )
        session = harness.session
        await session.start()
        conversation = session.conversation_id
        await session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: session.has_open_call() )
        assert await session.deliver( harness.message( "stop-it", urgent=True ) ) == DISPOSITION_QUEUED
        assert session.state == SessionState.interrupting and [ message.text for message in harness.inbox.queue ] == [ "stop-it" ]
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 and session.state == SessionState.idle )
        exit_record = harness.log.of( "session.interrupt_exit" )
        assert len( exit_record ) == 1 and exit_record[ 0 ][ "forced" ] is False and 0.3 <= exit_record[ 0 ][ "seconds" ] < 5 and exit_record[ 0 ][ "open_call_id" ] == "4"
        assert harness.log.of( "session.interrupt" ) == [ { "cause": "urgent", "open_call_id": "4" } ]
        assert harness.log.of( "session.respawn" ) == [ { "conversation_id": conversation, "attempt": 1 } ]
        second = harness.log.of( "session.spawned" )[ 1 ][ "argv" ]
        assert second[ second.index( "--conversation" ) + 1 ] == conversation and session.conversation_id == conversation
        cut = sent( harness, 1 )
        assert cut.startswith( "[inbox: 2 messages" ) and "interrupted during the tool call `run_command` by the urgent message below." in cut and cut.endswith( "\nstop-it" )
        assert "session.crashed" not in harness.log.kinds() and "session.resume_mismatch" not in harness.log.kinds()
        await finish( harness )
    run( go() )


def test_interrupt_2_an_engine_that_ignores_the_signal_is_killed_at_the_limit_and_the_session_respawns( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_IGNORE_SIGINT": "1" }, interrupt_exit_seconds=1 )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: session.has_open_call() )
        harness.environment.pop( "SCRIPT_IGNORE_SIGINT" )                                          # the respawned engine behaves
        await session.deliver( harness.message( "next", urgent=True ) )
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 and session.state == SessionState.idle, 10 )
        record = harness.log.of( "session.interrupt_exit" )[ 0 ]
        assert record[ "forced" ] is True and 1.0 <= record[ "seconds" ] < 5
        assert "session.crashed" not in harness.log.kinds()
        await finish( harness )
    run( go() )


def test_interrupt_only_a_busy_session_is_interrupted( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.interrupt( "urgent" )
        assert harness.log.of( "session.interrupt" ) == [] and harness.session.state == SessionState.idle
        await finish( harness )
    run( go() )


def test_a_urgent_message_to_an_idle_session_is_a_plain_turn( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        assert await harness.session.deliver( harness.message( "now", urgent=True ) ) == DISPOSITION_WRITTEN
        assert "session.interrupt" not in harness.log.kinds()
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_pressure_the_memento_block_keeps_its_head_through_the_real_inbox_envelope( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:240000" )
        await send_and_wait( harness, "usage:45000" )
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 3 and harness.session.state == SessionState.idle )
        envelope = sent( harness, 2 )
        assert re.match( r"\[kernel \d\d:\d\d:\d\d memento\]\nYour engine compacted its context\.", envelope )
        await finish( harness )
    run( go() )


def test_pressure_a_ratio_exactly_on_a_line_crosses_it_and_a_drop_exactly_at_the_limit_is_no_compaction( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:153600" )                                                 # 0.60 of 256,000
        assert [ data[ "line" ] for data in harness.log.of( "watch.pressure" ) ] == [ "notice" ]
        await send_and_wait( harness, "usage:192000" )                                                 # 0.75
        assert [ data[ "line" ] for data in harness.log.of( "watch.pressure" ) ] == [ "notice", "respin" ]
        await send_and_wait( harness, "usage:96000" )                                                  # exactly half of 192,000: not a drop of more than half
        assert harness.log.of( "watch.compacted" ) == []
        await send_and_wait( harness, "usage:47999" )                                                  # below half of 96,000
        assert len( harness.log.of( "watch.compacted" ) ) == 1
        await finish( harness )
    run( go() )


def test_session_exited_carries_the_code_or_the_signal( tmp_path ):
    import os, signal as signal_module
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) } )
        await harness.session.start()
        await harness.session.deliver( harness.message( "crash" ) )
        await wait_until( lambda: len( harness.log.of( "session.exited" ) ) == 1 )
        assert harness.log.of( "session.exited" )[ 0 ] == { "code": 3, "signal": None, "expected": False }
        await wait_until( lambda: harness.session.process is None )
        await harness.session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        os.killpg( harness.session.process.pid, signal_module.SIGKILL )
        await wait_until( lambda: len( harness.log.of( "session.exited" ) ) == 2 )
        assert harness.log.of( "session.exited" )[ 1 ] == { "code": None, "signal": 9, "expected": False }
        assert len( harness.log.of( "session.crashed" ) ) == 1                                          # an idle process's death is no crash of a turn
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- the one queue, the receipt's order, the turn in flight, adoption, the stop

def test_the_inbox_is_the_one_queue_a_repeated_notification_is_dropped_and_an_urgent_one_goes_behind_earlier_urgent_ones( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "sleep:1.5" ) )
        plain = harness.message( "plain" )
        assert await session.deliver( plain ) == DISPOSITION_QUEUED
        assert await session.deliver( plain ) == "duplicate" and len( harness.log.of( "inbox.duplicate" ) ) == 1
        await session.deliver( harness.message( "first-urgent", urgent=True ) )              # interrupts; the inbox orders the queue
        await session.deliver( harness.message( "second-urgent", urgent=True ) )
        assert [ message.text for message in harness.inbox.queue ] == [ "first-urgent", "second-urgent", "plain" ]
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 and session.state != SessionState.respawning, 10 )
        assert session.turn_id == 2 and not hasattr( session, "queue" )
        await finish( harness )
    run( go() )


def test_a_turn_already_written_is_not_written_again_and_a_seen_id_stays_seen_across_a_new_inbox( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        message = harness.message( "hello" )
        await harness.session.deliver( message )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        assert harness.ledger.has_seen( message.notification_id )
        assert await harness.session.deliver( message, via="pull" ) == "duplicate" and len( harness.log.of( "engine.stdin" ) ) == 1
        await finish( harness )
    run( go() )


def test_the_receipt_waits_for_the_log_to_sync_every_inbox_written_record( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        events = []
        original = harness.log.append
        def slow_append( kind, data, turn_id=None, durable=False ):
            future = original( kind, data, turn_id, durable )
            if kind != "inbox.written": return future
            late = asyncio.get_running_loop().create_future()
            def finish_sync(): events.append( "synced" ); late.set_result( None )
            asyncio.get_running_loop().call_later( 0.3, finish_sync )
            return late
        harness.log.append = slow_append
        harness.session.collab.send_receipt = lambda messages: events.append( "receipt" )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: "receipt" in events )
        assert events == [ "synced", "receipt" ]
        await finish( harness )
    run( go() )


class BrokenPipe:
    def write( self, data ): raise BrokenPipeError
    async def drain( self ): pass
    def close( self ): pass


def test_a_failed_stdin_write_requeues_and_acknowledges_nothing( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        session = harness.session
        await session.start()
        real_stdin, session.process.stdin = session.process.stdin, BrokenPipe()
        message = harness.message( "hello" )
        assert await session.deliver( message ) == DISPOSITION_QUEUED
        assert harness.inbox.queue == [ message ] and not harness.ledger.has_seen( message.notification_id )
        assert harness.log.of( "inbox.written" ) == [] and session.state == SessionState.idle and session.turn_id == 0 and session.in_flight == []
        session.process.stdin = real_stdin
        await finish( harness )
    run( go() )


def test_a_crash_keeps_the_turns_messages_in_flight_and_opens_the_next_turn_with_the_crash_block_that_repeats_them( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) } )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "crash" ) )
        assert [ message.text for message in session.in_flight ] == [ "crash" ]
        await wait_until( lambda: session.process is None and session.state == SessionState.idle )
        assert session.in_flight == [] and len( harness.inbox.queue ) == 1
        block = harness.inbox.queue[ 0 ].text
        assert re.match( r"\[kernel \d\d:\d\d:\d\d crashed exit 3\]\nYour previous turn ended without a result at \d\d:\d\d\. The message it was answering is repeated below", block )
        assert block.endswith( "\n\n[voice " + re.search( r"\[voice (\d\d:\d\d:\d\d)\]", block ).group( 1 ) + "]\ncrash" )
        change = [ fields for fields in harness.rows if "crashed_at" in fields ][ 0 ]
        assert change[ "resume_reason" ] == "crash" and change[ "process_id" ] is None and change[ "interrupted_block" ][ "text" ].endswith( "\ncrash" )
        assert await session.deliver( harness.message( "hello" ) ) == DISPOSITION_WRITTEN
        opened = sent( harness, 1 )
        assert opened.startswith( "[inbox: 2 messages" ) and "crashed exit 3]" in opened and opened.endswith( "\nhello" )
        await wait_until( lambda: session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_a_message_that_is_in_flight_is_cleared_by_the_result( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "sleep:0.5" ) )
        assert [ message.text for message in session.in_flight ] == [ "sleep:0.5" ]
        await wait_until( lambda: session.state == SessionState.idle )
        assert session.in_flight == []
        await finish( harness )
    run( go() )


def test_adopt_takes_over_a_running_engine_after_cutting_the_buffer_through_its_first_newline( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        session = harness.session
        process = await asyncio.create_subprocess_exec( *harness.build_launch_line( None ), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.PIPE, start_new_session=True, limit=2 ** 24 )
        init = await process.stdout.readline()                                                    # the opening frame was read before the restart
        buffered = b"tail of a cut line\n" + b'{"event":"step_update","step_update":{"text_delta":"hi "}}\n' + b'{"event":"ste'
        await session.adopt( process, "idle", buffered )
        reattached = harness.log.of( "session.reattached" )
        assert reattached == [ { "discarded_bytes": len( b"tail of a cut line\n" ), "state": "idle" } ]
        assert [ frame[ "event_kind" ] for frame in harness.log.of( "engine.frame" ) ] == [ "text" ] and session.state == SessionState.idle
        assert "session.spawned" not in harness.log.kinds()
        assert await session.deliver( harness.message( "hello" ) ) == DISPOSITION_WRITTEN
        await wait_until( lambda: session.state == SessionState.idle and len( harness.log.of( "engine.frame" ) ) >= 3 )
        assert await session.stop() == "drained"
    run( go() )


def test_a_stop_writes_session_exited_as_expected_and_reports_drained_for_an_engine_that_ends_on_its_own( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        assert await harness.session.stop( by="cli" ) == "drained"
        assert harness.log.of( "session.exited" ) == [ { "code": 0, "signal": None, "expected": True } ]
        assert harness.log.kinds().index( "session.exited" ) < harness.log.kinds().index( "session.stopped" )
    run( go() )


def test_a_stop_reports_cut_for_a_busy_engine_that_does_not_finish_and_killed_when_it_ignores_the_signal( tmp_path ):
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_IGNORE_TERM": "1" } )
        await harness.session.start()
        await harness.session.deliver( harness.message( "quiet" ) )
        started = time.monotonic()
        assert await harness.session.stop( drain_seconds=0.4 ) == "killed"                       # cut first, then SIGTERM ignored: killed
        assert time.monotonic() - started >= 0.4 and harness.log.of( "session.exited" )[ 0 ][ "expected" ] is True
        assert harness.log.of( "session.exited" )[ 0 ][ "signal" ] == 9
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.deliver( harness.message( "sleep:0.3" ) )
        assert await harness.session.stop( drain_seconds=5 ) == "drained"                       # the result arrived inside the drain
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.deliver( harness.message( "quiet" ) )
        assert await harness.session.stop( drain_seconds=0.3 ) == "cut"                         # closing stdin ends this engine's loop only when it reads: SIGTERM does
    run( go() )


def test_the_snap_check_reads_the_engine_binary_not_the_scope_wrapper( tmp_path, monkeypatch ):
    async def go():
        harness = Harness( tmp_path )
        argv    = harness.build_launch_line( None )
        wrapper = tmp_path / "wrapper"
        wrapper.symlink_to( sys.executable )                                              # stands for `systemd-run`: the command's first word
        wrapped = [ str( wrapper ) ] + argv[ 1: ]
        monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/wrapper" if name == str( wrapper ) else "/usr/bin/python3" )
        harness.session.collab.build_launch = lambda conversation_id: Launch( argv, wrapped, {} )
        assert await harness.session.start() == "started"                                 # the wrapper resolves under /snap/ and is not asked about
        await finish( harness )
        other = Harness( tmp_path / "second" if ( tmp_path / "second" ).mkdir() is None else tmp_path )
        monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/agy" if name == "agy" else "/usr/bin/python3" )
        other.session.collab.build_launch = lambda conversation_id: Launch( [ "agy" ], wrapped, {} )
        with pytest.raises( RuntimeError, match="agy" ): await other.session.start()
        assert other.log.of( "session.spawned" ) == []
        other.session.monitor_task.cancel()
    run( go() )


def test_every_clock_the_session_writes_is_on_the_application_zone( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        assert harness.session.get_now().tzinfo == ZONE and harness.session.get_now().strftime( "%H:%M:%S" ) == "12:00:00"
        assert harness.session.get_clock_words() == "12:00:00"
        harness.session.monitor_task = None
    run( go() )
