"""
Tests for the session state table and lifecycle against a scripted engine.

Covers launch decisions, interrupts, respawns, held-turn watches, and pressure detection. Runs offline with no network access. Every record the session writes is checked against the session log's closed catalogue.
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
from uhw_kernel.manifest import read_persona_setting
from uhw_kernel.launch import Launch
from uhw_kernel.manager_advice import build_crash_advice
from uhw_kernel.session import ( DISPOSITION_DEFERRED, DISPOSITION_QUEUED, DISPOSITION_WRITTEN, PressureSettings, Session,
                                 SessionCollaborators, SessionIdentity, SessionSettings, compute_occupancy, select_pressure_lines )
from uhw_kernel.session_log import CATALOGUE
from uhw_kernel.tests.project_paths import get_tests_root

ENGINE = str( get_tests_root() / "fakes" / "scripted_engine.py" )
ZONE   = ZoneInfo( "America/New_York" )


class FixedClock:
    """
    Test clock with a fixed wall-clock time and a real monotonic clock.

    The wall clock stays at noon in the application's time zone. The monotonic clock delegates to the system clock.
    """
    def time( self ):
        """
        Return a fixed Unix timestamp in seconds.

        Ensures:
            - returns a constant float timestamp for noon on December 1, 2026.

        Raises:
            - nothing
        """
        return datetime.datetime( 2026, 12, 1, 12, 0, 0, tzinfo=ZONE ).timestamp()
    def monotonic( self ):
        """
        Return the current monotonic clock value in seconds.

        Ensures:
            - returns a float from time.monotonic()

        Raises:
            - nothing
        """
        return time.monotonic()

MODEL  = "fable-5.1-high"


class FakeLog:
    """
    In-memory test double for an async log.

    Records appended (kind, data) pairs in a list and validates each kind against the catalogue. Returns a resolved future from append and provides helpers to inspect recorded entries.
    """
    def __init__( self ):
        """
        Initialize the instance with an empty records list.

        Ensures:
            - `self.records` is initialized to an empty list.

        Raises:
            - nothing
        """
        self.records = []
    def append( self, kind, data, turn_id=None, durable=False ):
        """
        Append a `(kind, data)` record and return a resolved future.

        Ignores `turn_id` and `durable`.

        Requires:
            - `kind` is a member of `CATALOGUE`.
            - An asyncio event loop is running.

        Ensures:
            - Appends `(kind, data)` to `self.records`.
            - Returns a future whose result is `None`.

        Raises:
            - AssertionError when `kind` is not in `CATALOGUE`.
            - RuntimeError when no asyncio event loop is running.
        """
        assert kind in CATALOGUE, kind
        self.records.append( ( kind, data ) )
        future = asyncio.get_running_loop().create_future(); future.set_result( None )
        return future
    def of( self, kind ):
        """
        Return recorded payloads whose name matches kind.

        Ensures:
            - Returns a list of data items from self.records with name equal to kind.
            - Preserves the order of entries in self.records.

        Raises:
            - nothing
        """
        return [ data for name, data in self.records if name == kind ]
    def kinds( self ):
        """
        Return the list of record names in order.

        Ensures:
            - Returns a list containing the first element of each tuple in `self.records`.

        Raises:
            - nothing
        """
        return [ name for name, _ in self.records ]


class Harness:
    """
    Test harness that wires a Session with in-memory collaborators and recording fakes.

    Captures log entries, blocks, cards, kernel records, rows, and alerts in lists for assertions. Uses a fixed clock, a temporary inbox ledger, and a fake engine launch command. Setting `fail_card` to True makes `post_card` raise a RuntimeError.
    """
    def __init__( self, tmp_path, environment=None, is_new=False, conversation_id=None, on_resume_mismatch="close", **overrides ):
        """
        Build a test session wired to fake collaborators and in-memory capture lists.

        Overrides for action and compaction_action apply to PressureSettings; remaining overrides pass to SessionSettings.

        Requires:
            - tmp_path is a writable directory path for the inbox ledger file.

        Ensures:
            - self.session is configured with FixedClock, a file-backed Inbox, and recording callbacks.
            - self.log, self.blocks, self.cards, self.kernel_records, self.rows, and self.alerts start empty.

        Raises:
            - nothing
        """
        self.log, self.blocks, self.cards, self.kernel_records, self.rows, self.alerts = FakeLog(), [], [], [], [], []
        self.environment = dict( environment or {} )
        self.fail_card = False
        self.respin_requests = []
        self.engine_versions = []                      # the versions the next launches read, oldest first; empty reads none
        pressure = PressureSettings( context_windows=build_table(), class_boundary_tokens=500000, notice_ratio={ "1m": 0.40, "200k": 0.60 },
                                     respin_ratio={ "1m": 0.50, "200k": 0.75 }, compaction_drop_fraction=0.50, action=overrides.pop( "action", "respin" ),
                                     respin_ratio_override=None, compaction_action=overrides.pop( "compaction_action", "none" ) )
        settings = dict( held_turn_seconds=600, held_turn_action="advise", interrupt_exit_seconds=30, launch_opening_seconds=10,
                         stderr_lines_per_minute=600, pressure=pressure )
        settings.update( overrides )
        identity = SessionIdentity( persona_id="a1b2c3d4", role="Alpha", manager_id="m0000001", engine="agy", model_requested=MODEL, is_new=is_new,
                                    conversation_id=conversation_id, on_resume_mismatch=on_resume_mismatch, environment=self.environment )
        self.ledger = Ledger( str( tmp_path / "inbox.json" ), ZONE )
        self.inbox  = Inbox( "a1b2c3d4", self.ledger, lambda kind, data, turn_id=None: self.log.append( kind, data, turn_id ), ZONE, clock=FixedClock() )
        collaborators = SessionCollaborators( log=self.log, clock=FixedClock(), inbox=self.inbox, build_launch=self.build_launch, zone=ZONE,
                                              write_block=lambda manager_id, block, wakes: self.blocks.append( ( manager_id, block, wakes ) ),
                                              post_card=self.post_card, write_record=lambda name, fields: self.kernel_records.append( ( name, fields ) ),
                                              write_row=lambda fields: self.rows.append( fields ), post_alert=self.alerts.append,
                                              request_respin=lambda persona_id, trigger: self.respin_requests.append( ( persona_id, trigger ) ),
                                              read_engine_version=self.read_engine_version )
        self.session = Session( identity, SessionSettings( **settings ), collaborators, tick_seconds=0.05, stop_term_seconds=0.3, stop_kill_seconds=0.3 )

    async def read_engine_version( self ):
        """Ensures: returns the next version of `engine_versions`, or None when none is left."""
        return self.engine_versions.pop( 0 ) if self.engine_versions else None

    def build_launch_line( self, conversation_id ):
        """
        Build the command-line argument list for launching the test engine.

        Ensures:
            - Returns a list starting with the Python executable, the engine path, and stream-json input flags.
            - Appends the conversation flag and identifier when conversation_id is truthy.

        Raises:
            - nothing
        """
        return [ sys.executable, ENGINE, "--input-format", "stream-json" ] + ( [ "--conversation", conversation_id ] if conversation_id else [] )

    def build_launch( self, conversation_id ):
        """
        Build a Launch for the conversation using its launch line.

        Ensures:
            - Returns a Launch with the result of build_launch_line as both leading arguments and an empty dict.

        Raises:
            - nothing
        """
        line = self.build_launch_line( conversation_id )
        return Launch( line, line, {} )

    def post_card( self, card, **context ):
        """
        Record a card in `self.cards` or raise a simulated RuntimeError.

        Extra keyword arguments in `context` are ignored.

        Ensures:
            - `card` is appended to `self.cards` when `self.fail_card` is falsy.

        Raises:
            - RuntimeError when `self.fail_card` is truthy.
        """
        if self.fail_card: raise RuntimeError( "400: type info refused" )
        self.cards.append( card )

    def message( self, text, urgent=False, kind="voice" ):
        """
        Build a test InboundMessage with deterministic values and timestamp.

        Ensures:
            - Returns an InboundMessage with a fixed identifier and a message ID from text and log length.
            - Passes "web" when kind is "voice", and None otherwise.
            - Stamps the message with FixedClock().time().

        Raises:
            - nothing
        """
        return InboundMessage( "a1b2c3d4", f"n-{text}-{len( self.log.records )}", kind, "web" if kind == "voice" else None, text, urgent, FixedClock().time() )


def last_pressure( harness ):
    """The newest `pressure` the session wrote to the row (state changes write the row too)."""
    return [ fields[ "pressure" ] for fields in harness.rows if "pressure" in fields ][ -1 ]


def sent( harness, index ):
    """The text of the index-th envelope written to the engine's stdin."""
    return harness.log.of( "engine.stdin" )[ index ][ "raw" ][ "message" ][ "content" ]


def run( coroutine ):
    """
    Run a coroutine to completion in a new event loop.

    Requires:
        - coroutine is a coroutine object.

    Ensures:
        - returns the result produced by coroutine.

    Raises:
        - RuntimeError when called from an already running event loop.
        - any exception raised by coroutine.
    """
    return asyncio.run( coroutine )


async def wait_until( condition, seconds=8.0 ):
    """
    Poll a condition until it returns true or the timeout expires.

    Checks `condition` every 20 milliseconds using the monotonic clock.

    Requires:
        - `condition` is a zero-argument callable.
        - `seconds` is a non-negative number of seconds.

    Ensures:
        - Returns once `condition()` evaluates to true before the deadline.

    Raises:
        - AssertionError when `condition()` does not become true within `seconds`.
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition(): return
        await asyncio.sleep( 0.02 )
    raise AssertionError( "condition not met in time" )


async def finish( harness ):
    """
    Stop the session managed by the test harness.

    Requires:
        - harness provides a session attribute with an asynchronous stop method.

    Ensures:
        - The harness session is stopped.

    Raises:
        - nothing
    """
    await harness.session.stop()


# ---------------------------------------------------------------- pure helpers

def test_occupancy_is_the_prompt_size_of_one_model_call():
    """
    Verify compute_occupancy sums input and cache read tokens while excluding output tokens.

    Ensures:
        - compute_occupancy returns 1250 for 1000 input, 50 output, and 250 cache read tokens.
        - compute_occupancy returns 1000 when only 1000 input tokens are provided.

    Raises:
        - AssertionError when compute_occupancy returns an unexpected token count.
    """
    assert compute_occupancy( { "input_tokens": 1000, "output_tokens": 50, "cache_read_tokens": 250 } ) == 1250
    assert compute_occupancy( { "input_tokens": 1000 } ) == 1000


def test_the_pressure_lines_follow_the_ceiling_class_and_the_manifest():
    """
    Verify select_pressure_lines returns expected ratios for ceiling classes and overrides.

    Ensures:
        - select_pressure_lines returns (0.60, 0.75) for 256000 and (0.40, 0.50) for 500000 and 987000.
        - respin_ratio_override replaces the second returned ratio without changing the first.

    Raises:
        - AssertionError when any expected pressure-line tuple does not match.
    """
    harness = Harness( Path( "." ) )
    settings = harness.session.settings.pressure
    assert select_pressure_lines( 256000, settings ) == ( 0.60, 0.75 )
    assert select_pressure_lines( 987000, settings ) == ( 0.40, 0.50 )
    assert select_pressure_lines( 500000, settings ) == ( 0.40, 0.50 )
    from dataclasses import replace
    assert select_pressure_lines( 256000, replace( settings, respin_ratio_override=0.9 ) ) == ( 0.60, 0.9 )


# ---------------------------------------------------------------- the state table

def test_state_table_idle_message_starts_a_turn_and_the_result_returns_to_idle( tmp_path ):
    """
    Verify an idle session starts a turn on message delivery and returns to idle.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Delivers a voice message to an idle session and verifies the busy-to-idle transition.
        - Verifies stdin formatting, the initial spawn row, and clean shutdown by the CLI.

    Raises:
        - AssertionError when any session state, log entry, or harness row check fails.
    """
    async def go():
        """
        Verify a full session lifecycle from start through message delivery to close.

        Ensures:
            - session starts idle, handles one message turn, logs expected events, and closes

        Raises:
            - AssertionError when any session state, log, or output check fails
        """
        harness = Harness( tmp_path )
        session = harness.session
        assert await session.start() == "started" and session.state == SessionState.idle
        assert await session.deliver( harness.message( "hello" ) ) == DISPOSITION_WRITTEN
        assert session.state == SessionState.busy and session.turn_id == 1
        await wait_until( lambda: session.state == SessionState.idle )
        assert len( harness.log.of( "engine.stdin" ) ) == 1 and re.fullmatch( r"\[voice \d\d:\d\d:\d\d\]\nhello", sent( harness, 0 ) )
        assert [ data[ "to" ] for data in harness.log.of( "session.state" ) ] == [ "busy", "idle" ]
        assert harness.rows[ :2 ] == [ { "boxed": False }, { "spawn": { "status": "spawned" } } ]
        await finish( harness )
        assert session.state == SessionState.closed and harness.log.of( "session.stopped" )[ 0 ][ "by" ] == "cli"
    run( go() )


def test_state_table_messages_during_a_turn_queue_and_merge_into_one_envelope_at_the_result( tmp_path ):
    """
    Verify non-urgent messages during a busy turn queue and merge into one envelope.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Two non-urgent messages delivered during a busy turn are queued and never trigger an interrupt.
        - Both queued messages merge in arrival order into one inbox envelope for turn 2.
        - The session returns to idle with no session.interrupt event or interrupting state transition.

    Raises:
        - AssertionError when any queuing, merging, or state assertion fails.
    """
    async def go():
        """
        Verify non-urgent messages queue while busy and merge in order without interrupting.

        Requires:
            - `tmp_path` is a writable directory from the enclosing test scope.

        Ensures:
            - Both follow-up messages return the queued disposition while the session is busy.
            - The queued messages flush together in arrival order on the second turn.
            - The session returns to idle with no interrupt events logged and finishes cleanly.

        Raises:
            - AssertionError when any queuing, ordering, state, or interrupt check fails.
        """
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
    """
    Verify that engine frame logs record event kinds and lifted text fields.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Logged engine.frame records contain init, text, and result event kinds in order.
        - The text frame includes the text_at path and a positive byte count.

    Raises:
        - AssertionError when logged frames or lifted fields do not match expectations.
    """
    async def go():
        """
        Verify that delivering a message logs init, text, and result engine frames.

        Ensures:
            - The session starts, processes a "hello" message, returns to idle, and finishes cleanly.
            - The logged `engine.frame` events match `["init", "text", "result"]` in order.
            - The `text` frame records `text_at` as `["step_update", "text_delta"]` with positive `bytes`.

        Raises:
            - AssertionError when the logged `engine.frame` sequence or `text` frame fields do not match.
        """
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
    """
    Verify that a closed session queues delivered messages without respawning.

    Starts a new session in refuse mode so it closes on startup, then delivers a message.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The session state is closed after startup.
        - Delivering a message returns the queued disposition.
        - The `session.spawned` log event is recorded once.

    Raises:
        - AssertionError when any state, disposition, or log count check fails.
    """
    async def go():
        """
        Verify that a refused session closes and queues subsequent messages.

        Ensures:
            - The session transitions to closed after starting in refuse mode.
            - Delivering a message to the closed session returns the queued disposition.
            - The session log records exactly one session.spawned event.

        Raises:
            - AssertionError when any session state, delivery disposition, or log count check fails.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=True )
        await harness.session.start()
        assert harness.session.state == SessionState.closed
        assert await harness.session.deliver( harness.message( "hello" ) ) == DISPOSITION_QUEUED
        assert len( harness.log.of( "session.spawned" ) ) == 1
    run( go() )


def test_capacity_3_the_engines_end_reads_the_kill_count_at_once_and_a_crash_after_a_told_kill_is_oom_killed( tmp_path ):
    """
    Verify engine end reads kills before recording a crash and sets oom_killed.

    Checks both told and untold kills for the crashed launch.

    Ensures:
        - `read_kills_at_engine_end` receives the ended process before `session.crashed` is logged.
        - `is_kill_told` receives the ended process and its result sets `oom_killed`.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify crash handling reads kill status before logging and records it accurately.

        Runs a crashing session twice, with `is_kill_told` returning True and then False.

        Ensures:
            - `read_kills_at_engine_end` runs for the launched process before `session.crashed` is logged.
            - `is_kill_told` is queried for the launched process.
            - The logged `session.crashed` event sets `oom_killed` to the value returned by `is_kill_told`.

        Raises:
            - AssertionError when the hook call order, process identity, or `oom_killed` value does not match.
        """
        for told in ( True, False ):
            ( tmp_path / str( told ) ).mkdir()
            harness = Harness( tmp_path / str( told ), environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / f"crashed-{told}" ) } )
            session, ended, asked = harness.session, [], []
            session.collaborators.read_kills_at_engine_end = lambda process: ended.append( ( process, "session.crashed" in harness.log.kinds() ) )
            session.collaborators.is_kill_told             = lambda process: ( asked.append( process ), told )[ 1 ]
            await session.start()
            launched = session.process
            await session.deliver( harness.message( "crash" ) )
            await wait_until( lambda: session.process is None and session.state == SessionState.idle )
            assert ended == [ ( launched, False ) ] and asked == [ launched ]          # read before the crash is recorded, for that launch
            assert harness.log.of( "session.crashed" )[ 0 ][ "oom_killed" ] is told
            crash_lines = [ block for _, block, _ in harness.blocks if " alert crashed " in block ]
            assert len( crash_lines ) == ( 0 if told else 1 ) and harness.alerts == []           # one event, one line: a told kill sends no `crashed`
            assert len( [ card for card in harness.cards if card[ "message" ] == build_crash_advice( "Alpha" ).body ] ) == ( 0 if told else 1 )
    run( go() )


def test_state_table_the_engine_is_launched_for_the_first_message_when_none_runs_and_a_crash_leaves_the_row_idle( tmp_path ):
    """
    Verify that a crashed engine leaves the session idle and respawns on the next message.

    Delivers a crashing message, checks the exit log and alert, then delivers a normal message to confirm lazy respawn.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The session returns to idle after the engine crashes with exit code 3.
        - One `alert crashed` block and card, no old alert, and two spawn events are recorded across the crash and recovery.

    Raises:
        - AssertionError when any session state, log, alert, or delivery check fails.
    """
    async def go():
        """
        Verify session crash recovery and lazy restart on the next message.

        Ensures:
            - The session logs exit code 3 and an in-turn crash, and sends one `alert crashed` block and card, no old alert.
            - Delivering a follow-up message respawns the session and writes the message.

        Raises:
            - AssertionError when any crash or respawn assertion fails.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) } )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "crash" ) )
        await wait_until( lambda: session.process is None and session.state == SessionState.idle )
        assert harness.log.of( "session.exited" )[ 0 ][ "code" ] == 3 and harness.log.of( "session.crashed" )[ 0 ][ "in_turn" ] is True
        assert harness.alerts == []                                                             # the old card sentence is withdrawn (row 167)
        assert harness.blocks == [ ( "m0000001", "[kernel 12:00:00 alert crashed a1b2c3d4]\n" + build_crash_advice( "Alpha" ).body, True ) ]
        assert harness.cards == [ { "message": build_crash_advice( "Alpha" ).body, "priority": "high", "type": "alert" } ]
        assert await session.deliver( harness.message( "hello" ) ) == DISPOSITION_WRITTEN       # lazy start
        assert len( harness.log.of( "session.spawned" ) ) == 2
        await wait_until( lambda: session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_state_table_a_snap_binary_is_refused_before_any_spawn( tmp_path, monkeypatch ):
    """
    Verify that starting a session refuses a snap binary before spawning.

    Ensures:
        - `harness.session.start()` raises `RuntimeError` when `adapter.shutil.which` returns `/snap/bin/agy`.
        - No `session.spawned` event is logged.
        - The session monitor task is cancelled before returning.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that session.start raises RuntimeError when shutil.which returns /snap/bin/agy.

        Ensures:
            - `adapter.shutil.which` is monkeypatched to return `"/snap/bin/agy"`.
            - `harness.session.start()` raises `RuntimeError`.
            - No `session.spawned` event is recorded in the harness log.
            - `harness.session.monitor_task` is cancelled before returning.

        Raises:
            - AssertionError when `harness.session.start()` does not raise `RuntimeError` or a `session.spawned` event is logged.
        """
        harness = Harness( tmp_path )
        monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/agy" )
        with pytest.raises( RuntimeError ): await harness.session.start()
        assert harness.log.of( "session.spawned" ) == []
        harness.session.monitor_task.cancel()
    run( go() )


def test_state_table_stop_closes_stdin_and_records_the_grace_used( tmp_path ):
    """
    Verify stopping a session logs the caller, records grace time, and closes the session.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Starts and stops a session with `by="api"` inside `Harness`.
        - Confirms the `session.stopped` event records `by` as `"api"` and `grace_seconds_used` under 5.
        - Confirms the session reaches `SessionState.closed`.

    Raises:
        - AssertionError when the stopped event fields or final session state do not match.
    """
    async def go():
        """
        Start and stop a harness session via the API and verify the closed state.

        Requires:
            - `tmp_path` is available in the enclosing test scope.

        Ensures:
            - The `session.stopped` log records `by` as `"api"` and `grace_seconds_used` under 5.
            - The session transitions to `SessionState.closed`.

        Raises:
            - `AssertionError` when the logged stop event or final session state does not match.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.stop( by="api" )
        stopped = harness.log.of( "session.stopped" )[ 0 ]
        assert stopped[ "by" ] == "api" and stopped[ "grace_seconds_used" ] < 5 and harness.session.state == SessionState.closed
    run( go() )


def test_state_table_stderr_is_capped_per_minute_and_the_excess_is_one_truncation_record( tmp_path ):
    """
    Verify that stderr logging caps per-minute lines and records excess as one truncation.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Only two engine.stderr entries are logged when six lines are emitted under a cap of two.
        - A log.truncated entry records four dropped lines for the stderr stream.

    Raises:
        - AssertionError when the logged stderr count or truncation record does not match.
    """
    async def go():
        """
        Verify that stderr logging rate-limits output and records dropped lines.

        Ensures:
            - The session starts, receives six stderr lines, and finishes cleanly.
            - Two engine.stderr entries and a log.truncated entry dropping four stderr lines are asserted.

        Raises:
            - AssertionError when the logged stderr count or truncation event differs from expected.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_STDERR_LINES": "6" }, stderr_lines_per_minute=2 )
        await harness.session.start()
        await wait_until( lambda: len( harness.session.standard_error ) == 6 )
        await finish( harness )
        assert len( harness.log.of( "engine.stderr" ) ) == 2
        assert harness.log.of( "log.truncated" )[ 0 ][ "dropped" ] == 4 and harness.log.of( "log.truncated" )[ 0 ][ "stream" ] == "stderr"
    run( go() )


# ---------------------------------------------------------------- resume mismatch

def test_resume_mismatch_closes_by_default_and_alerts( tmp_path ):
    """
    Verify that a resume conversation ID mismatch closes the session and raises an alert.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - A mismatch logs session.resume_mismatch with action set to close.
        - One alert is recorded, the session closes, and conversation_id stays unchanged.

    Raises:
        - AssertionError when the mismatch log, alert count, session state, or ID differs.
    """
    async def go():
        """
        Verify that a resume conversation ID mismatch closes the session and emits an alert.

        Ensures:
            - The session logs a `session.resume_mismatch` event with the close action.
            - One alert is recorded and the session transitions to the closed state.
            - The session keeps the originally requested conversation ID.

        Raises:
            - AssertionError when the mismatch log, alert count, session state, or conversation ID differs from expected.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_INIT_ID": "bbbb" }, conversation_id="aaaa" )
        await harness.session.start()
        mismatch = harness.log.of( "session.resume_mismatch" )[ 0 ]
        assert mismatch == { "requested": "aaaa", "got": "bbbb", "action": "close" } and len( harness.alerts ) == 1
        assert harness.session.state == SessionState.closed and harness.session.conversation_id == "aaaa"
    run( go() )


def test_resume_mismatch_continues_only_when_the_manifest_says_so( tmp_path ):
    """
    Verify that a resume mismatch continues the session when configured to do so.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The mismatch log records the `continue` action and emits one alert.
        - The session reaches `SessionState.idle` with the new conversation ID.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that resume mismatch with continue action logs, alerts, and adopts the new ID.

        Ensures:
            - The session starts with a mismatched conversation ID and `on_resume_mismatch="continue"`.
            - A `session.resume_mismatch` log entry records the `continue` action and one alert is raised.
            - The session transitions to idle with the new conversation ID and finishes cleanly.

        Raises:
            - AssertionError when any log, alert, state, or conversation ID check fails.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_INIT_ID": "bbbb" }, conversation_id="aaaa", on_resume_mismatch="continue" )
        await harness.session.start()
        assert harness.log.of( "session.resume_mismatch" )[ 0 ][ "action" ] == "continue" and len( harness.alerts ) == 1
        assert harness.session.state == SessionState.idle and harness.session.conversation_id == "bbbb"
        await finish( harness )
    run( go() )


def test_a_resumed_conversation_that_matches_is_not_a_mismatch( tmp_path ):
    """
    Verify that resuming a matching conversation ID logs no mismatch.

    Ensures:
        - No `session.resume_mismatch` event is logged when starting with a matching ID.
        - The session keeps the configured conversation ID.
        - The spawned process receives the `--conversation` argument.

    Raises:
        - AssertionError when any session assertion fails.
    """
    async def go():
        """
        Verify that starting a session with a conversation ID resumes without mismatch.

        Ensures:
            - The session starts with conversation_id "aaaa" and logs no resume mismatch.
            - The spawned process receives the "--conversation" flag.
            - The harness finishes cleanly.

        Raises:
            - AssertionError when a resume mismatch occurs, the conversation ID differs, or "--conversation" is missing.
        """
        harness = Harness( tmp_path, conversation_id="aaaa" )
        await harness.session.start()
        assert harness.log.of( "session.resume_mismatch" ) == [] and harness.session.conversation_id == "aaaa"
        assert "--conversation" in harness.log.of( "session.spawned" )[ 0 ][ "argv" ]
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- Launch-1

def test_launch_1_a_refused_launch_of_a_new_persona_closes_it_and_tells_its_manager( tmp_path ):
    """
    Verify a refused new-persona launch closes the session and alerts its manager.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - session.start() returns "refused" and transitions to SessionState.closed.
        - Exactly one session.launch_refused event is logged with error, exit code, and model.
        - No session.crashed or session.launch_silent events are logged.
        - One alert block and alert card are delivered to the manager.
        - A failed spawn row with reason "engine_refused" is recorded.

    Raises:
        - AssertionError when any expected log, alert, row, or session state check fails.
    """
    async def go():
        """
        Verify session startup handling when the engine refuses the launch.

        Ensures:
            - `harness.session.start()` returns `"refused"` and transitions the session state to `SessionState.closed`.
            - The log records one `session.launch_refused` event with the error, exit code, and requested model.
            - Neither `session.crashed` nor `session.launch_silent` is logged.
            - One alert block, one alert card, and a failed spawn row with reason `engine_refused` are recorded.

        Raises:
            - AssertionError when any launch-refusal expectation fails.
        """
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
    """
    Verify that a refused wake defers delivery until launch is allowed again.

    Ensures:
        - Starting a refusing engine returns "refused", logs a deferred resume, and emits a deferred alert.
        - The session stays idle without crashing and marks launch_blocked as "refused".
        - Delivering a message while blocked queues it as deferred without respawning the engine.
        - Calling allow_launch after clearing the refusal spawns the engine, delivers the queued message, and clears launch_blocked.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that a refused launch defers messages until allow_launch succeeds.

        Runs an existing session whose engine refuses the initial launch. Confirms the session stays idle, queues incoming messages, and delivers them after launch is allowed.

        Ensures:
            - The test harness is cleaned up via finish after all assertions pass.

        Raises:
            - AssertionError when a session deferral, queueing, or recovery check fails.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=False )
        session = harness.session
        assert await session.start() == "refused"
        assert harness.log.of( "session.resume_deferred" ) == [ { "reason": "engine_refused" } ]
        assert harness.blocks[ 0 ][ 1 ].startswith( "[kernel 12:00:00 alert deferred a1b2c3d4]\nAlpha's wake is deferred: its engine refused the launch." )
        assert "session.crashed" not in harness.log.kinds() and session.state == SessionState.idle and session.launch_blocked == { "refused" }
        assert await session.deliver( harness.message( "kept" ) ) == DISPOSITION_DEFERRED
        assert len( harness.log.of( "session.spawned" ) ) == 1 and len( harness.inbox.queue ) == 1       # not launched again
        harness.environment[ "SCRIPT_MODE" ] = "normal"
        assert await session.allow_launch( "refused" ) is True
        assert len( harness.log.of( "session.spawned" ) ) == 2
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 1 and session.state == SessionState.idle )
        assert sent( harness, 0 ).endswith( "\nkept" ) and session.launch_blocked == set()
        await finish( harness )
    run( go() )


def test_launch_1_allow_launch_with_nothing_to_lift_starts_no_engine_and_writes_no_record( tmp_path ):
    """
    Verify `allow_launch` returns False and appends no log records with nothing to lift.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - `allow_launch` returns False on a newly started session.
        - No new log records are written and `session.spawned` stays at one.

    Raises:
        - AssertionError when `allow_launch` returns True or appends log records.
    """
    async def go():
        """
        Verify that allow_launch returns False and emits no log records after session start.

        Ensures:
            - `harness.session.allow_launch()` returns `False` after `harness.session.start()`.
            - Log records remain unchanged and contain one `session.spawned` entry.
            - The test harness is cleaned up via `finish`.

        Raises:
            - AssertionError when any session or log assertion fails.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        before = list( harness.log.records )
        assert await harness.session.allow_launch( "refused" ) is False
        assert harness.log.records == before and len( harness.log.of( "session.spawned" ) ) == 1
        await finish( harness )
    run( go() )


def test_launch_1_a_silent_launch_is_ended_at_the_launch_clock_and_said_once( tmp_path ):
    """
    Verify a silent launch times out at the launch clock and reports failure once.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - session.start returns "silent" after the 1-second launch timeout.
        - session.launch_silent is logged once without launch_refused or crashed events.
        - One failure block is emitted, stderr warnings are logged, and session state is closed.

    Raises:
        - AssertionError when any launch timeout, logging, output, or state check fails.
    """
    async def go():
        """
        Verify that a silent engine launch times out and closes the session.

        Runs a new session with a one-second opening timeout against a silent script.

        Ensures:
            - The session start returns "silent" after waiting about one second.
            - The log records a silent launch event and stderr output without refusal or crash events.
            - One error block reports the timeout and the session ends in the closed state.

        Raises:
            - AssertionError when any launch timeout, log, block, or state check fails.
        """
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
    """
    Verify that starting in strict permission mode refuses the launch promptly.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - `harness.session.start()` returns `"refused"` in under five seconds.
        - The log records `session.launch_refused` with the permission mismatch error and no exit code.
        - Neither `session.launch_silent` nor `session.crashed` is logged.
        - The session transitions to `SessionState.closed`.

    Raises:
        - AssertionError when any launch refusal expectation fails.
    """
    async def go():
        """
        Verify that starting a session in strict mode is refused immediately.

        Ensures:
            - The session returns refused within five seconds and ends closed.
            - A session.launch_refused event records the permission-mode error with no exit code.
            - Neither session.launch_silent nor session.crashed is logged.

        Raises:
            - AssertionError when any launch-refusal expectation fails.
        """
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
    """
    Verify that a trailing space in the permission value still starts the session.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Starting the session with "always-proceed " returns "started".
        - The test harness finishes cleanly after the check.

    Raises:
        - AssertionError when starting the session does not return "started".
    """
    async def go():
        """
        Start a session with a trailing-space script permission and assert it starts.

        Ensures:
            - the session starts and finishes cleanly with a trailing space in the permission value

        Raises:
            - AssertionError when the session does not return "started
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_PERMISSION": "always-proceed " } )
        assert await harness.session.start() == "started"
        await finish( harness )
    run( go() )


def test_launch_1_a_quiet_turn_is_advised_once_in_a_sentence_that_states_its_age( tmp_path ):
    """
    Verify a quiet turn emits one advisory alert stating its age without interrupting.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - One watch.held_turn entry is logged with action advise and no tool or call ID.
        - One alert block is emitted with the held prefix and the turn age in seconds.
        - No session.interrupt event is logged.

    Raises:
        - AssertionError when the logged events or emitted alert block fail any check.
    """
    async def go():
        """
        Verify that a quiet turn emits one held-turn advisory without interrupting.

        Starts a session with a one-second held-turn threshold and delivers a quiet message. Checks that one advisory event and one alert block occur, then finishes the harness.

        Ensures:
            - Only one watch.held_turn event is logged with action set to advise.
            - One alert block reports the engine silence duration.
            - No session.interrupt event is logged.
            - The test harness is shut down before returning.

        Raises:
            - AssertionError when any held-turn, alert block, or interrupt assertion fails.
        """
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
    """
    Verify that a held tool call is advised once without interrupting the session.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - A single watch.held_turn event is logged for call_id 4 and run_command.
        - The advisory block reports the open call and states it is not interrupted.
        - The session remains in SessionState.busy after the threshold passes.

    Raises:
        - AssertionError when the advisory event, block text, or session state mismatches.
    """
    async def go():
        """
        Verify that a held tool call logs one watch event and leaves the session busy.

        Ensures:
            - One watch.held_turn event is logged with call_id 4 and tool run_command.
            - The notification block reports the open tool call without interruption.
            - The session remains in the busy state and finishes cleanly.

        Raises:
            - AssertionError when the logged event, block text, or session state mismatches.
        """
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
    """
    Verify that a held open call under interrupt mode interrupts and respawns the session.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - One session.respawn event is logged within eight seconds of the hold-tool message.
        - The first session.interrupt event logs cause "held_turn" and open_call_id "4".
        - The first output block includes "It has been interrupted." and the session returns to idle.

    Raises:
        - AssertionError when the interrupt log entry or block text does not match.
    """
    async def go():
        """
        Verify that a held turn interrupts and respawns the session.

        Requires:
            - `tmp_path` is bound in the enclosing test scope.

        Ensures:
            - One `session.respawn` event is logged within 8 seconds.
            - The `session.interrupt` event records `cause="held_turn"` and `open_call_id="4"`.
            - The interrupted notice appears in the first block and the session returns to idle.

        Raises:
            - AssertionError when the interrupt event or notice does not match.
        """
        harness = Harness( tmp_path, held_turn_seconds=1, held_turn_action="interrupt" )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 1, 8 )
        assert harness.log.of( "session.interrupt" )[ 0 ] == { "cause": "held_turn", "open_call_id": "4" }
        assert "It has been interrupted." in harness.blocks[ 0 ][ 1 ]
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_launch_1_each_launch_records_the_engine_version_read_for_it_and_a_failed_read_keeps_the_built_one( tmp_path ):
    """
    Verify `session.spawned` carries the version read at that launch.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the first launch records the first version read and the respawn records the second.
        - a launch whose read returns nothing records the identity's version.

    Raises:
        - AssertionError when a `session.spawned` record carries a stale version.
    """
    async def go():
        """
        Launch, change the fake version, respawn, then launch once more with no read.

        Ensures:
            - the clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        harness = Harness( tmp_path, held_turn_seconds=1, held_turn_action="interrupt" )
        harness.session.identity.engine_version = "built-1.0"
        harness.engine_versions = [ "read-1.1", "read-1.2" ]
        await harness.session.start()
        await harness.session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 1, 8 )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        assert [ data[ "engine_version" ] for data in harness.log.of( "session.spawned" ) ] == [ "read-1.1", "read-1.2" ]
        await harness.session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 2, 8 )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        assert [ data[ "engine_version" ] for data in harness.log.of( "session.spawned" ) ] == [ "read-1.1", "read-1.2", "built-1.0" ]
        await finish( harness )
    run( go() )


def test_launch_1_a_first_turn_with_usage_and_no_model_name_writes_one_pressure_unmeasured_and_tells_no_one( tmp_path ):
    """
    Verify two idle turns log one unmeasured pressure event with no blocks or cards.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Two delivered messages complete and return the session to idle.
        - The pressure.unmeasured log contains only turn_id 1.
        - Neither blocks nor cards are emitted during the session.

    Raises:
        - AssertionError when the logged pressure events, blocks, or cards do not match.
    """
    async def go():
        """
        Run a two-turn session and verify unmeasured pressure logging.

        Ensures:
            - The session processes two delivered messages and returns to idle after each.
            - The log records one unmeasured pressure entry for the first turn with no blocks or cards.
            - The test harness is finished before returning.

        Raises:
            - AssertionError when the logged pressure entries, blocks, or cards do not match expected values.
        """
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
    """
    Start the harness session and report the model with "hook_payload".

    Requires:
        - harness exposes a session with async start and report_model methods.

    Ensures:
        - The session is started before reporting model with "hook_payload".

    Raises:
        - nothing
    """
    await harness.session.start()
    await harness.session.report_model( model, "hook_payload" )


async def send_and_wait( harness, text ):
    """
    Deliver a message and wait until the session logs stdin and becomes idle.

    Ensures:
        - `harness.session` receives the message built from `text`.
        - At least one new `engine.stdin` entry is recorded in `harness.log`.
        - `harness.session.state` is `SessionState.idle` before returning.

    Raises:
        - nothing
    """
    count = len( harness.log.of( "engine.stdin" ) )
    await harness.session.deliver( harness.message( text ) )
    await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) >= count + 1 and harness.session.state == SessionState.idle )


def test_pressure_1_two_lines_on_a_256000_ceiling_and_the_respin_request( tmp_path ):
    """
    Verify notice and respin pressure thresholds on a 256,000-token ceiling.

    Drives usage across the notice and respin thresholds under the respin action. Confirms each upward crossing logs once and that crossing into over-budget emits a respin request, block, and card.

    Requires:
        - tmp_path is a writable temporary directory path.

    Ensures:
        - Usage below the notice threshold keeps status at ok with no pressure log.
        - Crossing the notice threshold logs a notice entry without emitting blocks.
        - Crossing the respin threshold logs a respin entry, requests a respin, and emits a block and card.
        - Further usage above the respin threshold does not add another pressure log entry.

    Raises:
        - AssertionError when any pressure status, log, block, or card check fails.
    """
    async def go():
        """
        Verify pressure thresholds, respin requests, and deduplication across usage updates.

        Drives a respin-configured harness through ok, notice, over-budget, and repeat usage levels.

        Ensures:
            - Each upward threshold crossing logs one watch.pressure record with expected fields.
            - Crossing the respin threshold asks the host for a re-spin once; declined, it emits the alert block and card saying not now.
            - Further usage above the respin threshold does not log duplicate pressure records.

        Raises:
            - AssertionError when any pressure status, log entry, block, or card check fails.
        """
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
        assert respin[ "line" ] == "respin" and respin[ "action" ] == "advise" and respin[ "ratio" ] == round( 200000 / 256000, 4 )
        assert last_pressure( harness )[ "status" ] == "over_budget" and last_pressure( harness )[ "reason" ] is None
        assert harness.log.of( "respin.requested" ) == [] and harness.respin_requests == [ ( "a1b2c3d4", "pressure" ) ]
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ] == ( "[kernel 12:00:00 alert pressure a1b2c3d4]\n"
                                                                            "Alpha is at 78% of its 256,000-token ceiling. The kernel will not re-spin it now." )
        assert harness.blocks[ 0 ][ 2 ] is True and harness.cards[ 0 ][ "priority" ] == "high" and harness.cards[ 0 ][ "message" ] == harness.blocks[ 0 ][ 1 ].split( "\n", 1 )[ 1 ]
        await send_and_wait( harness, "usage:210000" )
        assert len( harness.log.of( "watch.pressure" ) ) == 2                                     # one record for each upward crossing
        await finish( harness )
    run( go() )


@pytest.mark.parametrize( "setting, taken, calls, action, said", [
    ( "respin", True,  1, "respin", "The kernel is re-spinning it." ),
    ( "respin", False, 1, "advise", "The kernel will not re-spin it now." ),
    ( "advise", True,  0, "advise", "The kernel will not re-spin it: its settings say advise only." ) ] )
def test_pressure_1_the_respin_line_asks_the_host_once_and_says_what_it_did( tmp_path, setting, taken, calls, action, said ):
    """
    Ensures: one crossing asks the host at most once, and says what it did.

    Under `respin` the record and the line say whether it was taken. Under `advise` nothing is called.
    """
    async def go():
        """Ensures: one session over both lines."""
        harness, asked = Harness( tmp_path, action=setting ), []
        harness.session.collaborators.request_respin = lambda persona_id, trigger: asked.append( trigger ) or taken
        await start_with_model( harness )
        for usage in ( "usage:160000:1000", "usage:200000", "usage:210000" ): await send_and_wait( harness, usage )
        assert asked == [ "pressure" ] * calls and harness.log.of( "watch.pressure" )[ 1 ][ "action" ] == action
        assert harness.blocks[ 0 ][ 1 ].endswith( said ) and harness.log.of( "session.stopped" ) == []
        await finish( harness )
    run( go() )


def test_pressure_1_a_card_refused_with_a_400_keeps_the_block_and_writes_one_undelivered_record( tmp_path ):
    """
    Verify a rejected pressure card keeps the block and logs one undelivered record.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - A failed card delivery with a respin setting leaves one block and no cards.
        - One advice.undelivered kernel record is written for channel card, level alert and word pressure.
        - No respin.requested log entry is recorded.

    Raises:
        - AssertionError when any delivery, record, or log assertion fails.
    """
    async def go():
        """
        Verify failed card delivery records advice.undelivered and requests no respin.

        Ensures:
            - One block is recorded and no cards are delivered.
            - The kernel records a single advice.undelivered event for the card channel.
            - No respin.requested entry is logged and the harness finishes cleanly.

        Raises:
            - AssertionError when any card failure, kernel record, or respin expectation fails.
        """
        harness = Harness( tmp_path, action="respin" )
        harness.fail_card = True
        await start_with_model( harness )
        await send_and_wait( harness, "usage:200000" )
        assert len( harness.blocks ) == 1 and harness.cards == []
        assert [ name for name, _ in harness.kernel_records ] == [ "advice.undelivered" ]
        fields = harness.kernel_records[ 0 ][ 1 ]
        assert fields[ "channel" ] == "card" and fields[ "persona_id" ] == "a1b2c3d4" and fields[ "level" ] == "alert" and fields[ "word" ] == "pressure"
        assert harness.log.of( "respin.requested" ) == []
        await finish( harness )
    run( go() )


def test_pressure_2_advise_sends_one_alert_and_requests_no_respin( tmp_path ):
    """
    Verify that advise mode emits one pressure alert without requesting a respin.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The harness logs notice and respin pressure events with action set to advise.
        - No respin.requested event is logged.
        - One high-priority pressure alert block is emitted with the advise-only message.

    Raises:
        - AssertionError when any pressure log, alert block, or card priority check fails.
    """
    async def go():
        """
        Verify that advise mode logs a pressure alert without requesting a respin.

        Requires:
            - tmp_path is an existing temporary directory in the enclosing test scope.

        Ensures:
            - watch.pressure logs both notice and respin lines with advise action.
            - No respin.requested event is logged.
            - One high-priority alert block with advise-only text is emitted.
            - The test harness finishes cleanly.

        Raises:
            - AssertionError when any pressure alert or respin assertion fails.
        """
        harness = Harness( tmp_path, action="advise" )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:200000" )
        assert [ data[ "line" ] for data in harness.log.of( "watch.pressure" ) ] == [ "notice", "respin" ]
        assert harness.log.of( "watch.pressure" )[ 1 ][ "action" ] == "advise" and harness.log.of( "respin.requested" ) == []
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ].startswith( "[kernel 12:00:00 alert pressure a1b2c3d4]" ) and harness.blocks[ 0 ][ 2 ] is True
        assert "The kernel will not re-spin it: its settings say advise only." in harness.blocks[ 0 ][ 1 ] and harness.cards[ 0 ][ "priority" ] == "high"
        await finish( harness )
    run( go() )


def test_pressure_3_an_explicit_compaction_and_an_implicit_one_each_ask_for_a_memento_and_tell_the_manager( tmp_path ):
    """
    Verify implicit compaction notice and memento prompt, plus explicit compaction logging.

    Triggers an implicit compaction via a token drop, then an explicit compaction via checkpoint. Checks both record watch.compacted events without respawning the session.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Implicit compaction logs watch.compacted, notifies the manager, and sends a memento prompt.
        - Explicit compaction logs watch.compacted with explicit true and stall_seconds set.
        - Neither compaction triggers a session.respawn event.

    Raises:
        - AssertionError when any compaction log, manager notice, memento prompt, or respawn check fails.
    """
    async def go():
        """
        Verify implicit and explicit compaction logging and memento prompting without respawn.

        Drives a token drop from 240000 to 45000, then sends a checkpoint turn.

        Ensures:
            - Implicit compaction logs `watch.compacted`, emits an info block, and sends a memento prompt.
            - Explicit checkpoint logs a second `watch.compacted` event with `stall_seconds` set to 2.5.
            - No `session.respawn` event is logged and the harness finishes cleanly.

        Raises:
            - AssertionError when any compaction, memento, or respawn assertion fails.
        """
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
    """
    Verify that pressure compaction with interrupt action interrupts the active turn.

    Starts a session with compaction_action set to "interrupt", delivers a checkpoint message, and waits for compaction and respawn to idle.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest

    Ensures:
        - The session logs a single session.interrupt event with cause "pressure_compaction" and open_call_id None

    Raises:
        - AssertionError when the recorded session.interrupt log does not match the expected payload
    """
    async def go():
        """
        Verify that pressure compaction interrupts and respawns the session.

        Ensures:
            - Delivers a checkpoint message and waits for compaction and session respawn.
            - Asserts that one pressure compaction interrupt was logged with no open call.
            - Finishes the test harness cleanly.

        Raises:
            - AssertionError when the logged interrupt events do not match the expected pressure compaction entry.
        """
        harness = Harness( tmp_path, compaction_action="interrupt" )
        await start_with_model( harness )
        await harness.session.deliver( harness.message( "checkpoint" ) )
        await wait_until( lambda: len( harness.log.of( "watch.compacted" ) ) == 1 )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 1 and harness.session.state == SessionState.idle )
        assert harness.log.of( "session.interrupt" ) == [ { "cause": "pressure_compaction", "open_call_id": None } ]
        await finish( harness )
    run( go() )


def test_pressure_a_model_with_no_row_is_unknown_and_nothing_follows_from_usage( tmp_path ):
    """
    Verify that an unmapped model reports unknown pressure and suppresses watch actions.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - Starting with model "auto" logs one `pressure.window_unknown` event for engine "agy".
        - Sending usage produces an unknown pressure status with a `None` ratio.
        - No `watch.pressure` events or blocks are emitted after usage arrives.
        - Reporting model "auto" again does not emit a duplicate `pressure.window_unknown` event.

    Raises:
        - AssertionError when any pressure state, log entry, or block assertion fails.
    """
    async def go():
        """
        Verify pressure handling and deduplicated logging when the model window is unknown.

        Ensures:
            - `pressure.window_unknown` is logged once for model `"auto"`, even after re-reporting.
            - Usage reporting yields unknown pressure status with `None` ratio and no blocks or watch events.

        Raises:
            - AssertionError when any pressure state or log expectation fails.
        """
        harness = Harness( tmp_path )
        await start_with_model( harness, model="auto" )
        assert harness.log.of( "pressure.window_unknown" ) == [ { "engine": "agy", "model": "auto" } ]
        await send_and_wait( harness, "usage:2000000" )
        assert last_pressure( harness ) == { "ratio": None, "status": "unknown", "reason": "window_unknown", "measured_at": last_pressure( harness )[ "measured_at" ] }
        assert harness.log.of( "watch.pressure" ) == [] and harness.blocks == []
        await harness.session.report_model( "auto", "hook_payload" )
        assert len( harness.log.of( "pressure.window_unknown" ) ) == 1
        await finish( harness )
    run( go() )


def test_pressure_before_the_first_report_nothing_is_read( tmp_path ):
    """
    Verify pressure status remains unknown and unread before the first report.

    Ensures:
        - last_pressure(harness)["status"] is "unknown" after sending "usage:200000".
        - harness.log.of("watch.pressure") is empty.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that usage updates leave pressure status unknown without watch.pressure logs.

        Ensures:
            - The session starts, processes "usage:200000", and finishes.
            - The last pressure status is "unknown" and no watch.pressure log entries exist.

        Raises:
            - AssertionError when pressure status is not "unknown" or watch.pressure entries exist.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        await send_and_wait( harness, "usage:200000" )
        assert last_pressure( harness )[ "status" ] == "unknown" and harness.log.of( "watch.pressure" ) == []
        await finish( harness )
    run( go() )


def test_the_model_report_comes_only_from_the_engines_own_source_and_a_later_name_is_recorded_once( tmp_path ):
    """
    Verify model reporting accepts only hook payloads and deduplicates model changes.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - An opening_frame report emits no session.model_reported event.
        - A hook_payload report emits session.model_reported once and stores reported_model.
        - Repeated hook_payload reports of a new model emit session.model_changed once.
        - An unrecognized source name raises ValueError.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify session model reporting, change logging, and source validation.

        Ensures:
            - Opening-frame model reports do not emit a model_reported event.
            - First hook-payload report logs model_reported and stores reported_model.
            - Subsequent distinct hook-payload reports log model_changed once per change.
            - An unrecognized report source raises ValueError.
            - The test harness is shut down via finish.

        Raises:
            - AssertionError when any model reporting expectation fails.
        """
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
    """
    Verify urgent interruption waits for engine exit and resumes the same conversation.

    Delivers an urgent message while a tool call is open and the engine exits after 0.4 seconds. Checks that the session respawns on the same conversation and delivers the queued urgent message.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The interrupt exit is unforced and logged with the open call ID.
        - The respawned engine receives the same conversation ID and the urgent message.
        - No crash or resume mismatch events are logged.

    Raises:
        - AssertionError when any session state, event log, or delivered message check fails.
    """
    async def go():
        """
        Verify that an urgent message interrupts an open tool call and respawns cleanly.

        Starts a session with a delayed exit, opens a tool call, and delivers an urgent message. Checks the interrupt logs, respawn arguments, and resumed prompt.

        Ensures:
            - The session interrupts without a forced exit and respawns with the same conversation ID.
            - The resumed prompt includes the interruption notice and the queued urgent message.
            - No crash or resume mismatch events are logged before the harness finishes.

        Raises:
            - AssertionError when any session state, log, or prompt assertion fails.
        """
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


def test_interrupt_1_an_urgent_message_in_a_turn_with_no_tool_open_still_opens_the_next_turn_with_the_notice( tmp_path ):
    """
    Verify an urgent interrupt with no open tool writes the notice without a tool clause.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the respawned engine's first envelope opens with the notice that names no tool call.
        - a second interrupt-free turn after it carries no notice.

    Raises:
        - AssertionError when the notice is missing, names a tool, or repeats.
    """
    async def go():
        """
        Interrupt a quiet turn with an urgent message, then send an ordinary message.

        Ensures:
            - the clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_EXIT_DELAY": "0.2" } )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "quiet" ) )
        await wait_until( lambda: session.state == SessionState.busy and not session.has_open_call() )
        assert await session.deliver( harness.message( "stop-it", urgent=True ) ) == DISPOSITION_QUEUED
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 and session.state == SessionState.idle )
        assert session.interrupted_tool is None                                    # read once by the respawn
        cut = sent( harness, 1 )
        assert cut.startswith( "[inbox: 2 messages" ) and "Your previous turn was interrupted by the urgent message below." in cut and "tool call" not in cut and cut.endswith( "\nstop-it" )
        await session.deliver( harness.message( "plain" ) )
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 3 and session.state == SessionState.idle )
        assert "interrupted" not in sent( harness, 2 )
        await finish( harness )
    run( go() )


def test_interrupt_1_a_non_urgent_interrupt_with_no_tool_open_opens_the_next_turn_with_no_notice( tmp_path ):
    """
    Verify only an urgent cause gets the bare notice when no tool call is open.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - a pressure-compaction interrupt with no tool open leaves `interrupted_tool` as `None`.
        - the next envelope, carrying an ordinary queued message, holds no interrupt notice.

    Raises:
        - AssertionError when the notice appears or `interrupted_tool` is not `None`.
    """
    async def go():
        """
        Queue a message in a quiet turn, interrupt for compaction, and read the next envelope.

        Ensures:
            - the clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_EXIT_DELAY": "0.5" } )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "quiet" ) )
        await wait_until( lambda: session.state == SessionState.busy and not session.has_open_call() )
        await session.deliver( harness.message( "later" ) )
        await session.interrupt( "pressure_compaction" )
        assert session.interrupted_tool is None
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 2 and session.state == SessionState.idle )
        assert "interrupted" not in sent( harness, 1 ) and sent( harness, 1 ).endswith( "later" )
        await finish( harness )
    run( go() )


@pytest.mark.parametrize( "fields, expected", [
    ( { "sender_persona_id": "p1234567", "sender_name": "Ada", "broadcast_from": "human", "channel": "web" }, "p1234567" ),
    ( { "sender_name": "Ada", "broadcast_from": "human", "channel": "web" }, "Ada" ),
    ( { "broadcast_from": "human", "channel": "web" }, "human" ),
    ( { "channel": "web" }, "web" ),
    ( {}, None ),
] )
def test_get_sender_of_names_the_persona_then_the_name_then_the_broadcast_then_the_channel( fields, expected ):
    """
    Verify each branch of `get_sender_of` in order of precedence.

    Requires:
        - `fields` are the sender fields of an `InboundMessage`, the rest left empty.

    Ensures:
        - the first present of persona id, name, broadcast origin and channel is returned, else `None`.

    Raises:
        - AssertionError when a branch is skipped or out of order.
    """
    message = InboundMessage( "a1b2c3d4", "n-1", "dm", fields.get( "channel" ), "hello", False, 0.0, sender_name=fields.get( "sender_name" ),
                              sender_persona_id=fields.get( "sender_persona_id" ), broadcast_from=fields.get( "broadcast_from" ) )
    assert session_module.get_sender_of( message ) == expected


def test_interrupt_2_an_engine_that_ignores_the_signal_is_killed_at_the_limit_and_the_session_respawns( tmp_path ):
    """
    Verify an engine ignoring the interrupt signal is force-killed and respawned.

    Starts a session with a one-second interrupt exit limit and an engine that ignores interrupts. Delivers an urgent message during an open tool call, then checks the forced exit record and clean respawn.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - The interrupt exit record marks `forced` as `True` with elapsed time between 1.0 and 5 seconds.
        - The session respawns to idle, receives the urgent message, and logs no crash event.

    Raises:
        - `AssertionError` when the forced exit record, timing, or crash-free respawn check fails.
    """
    async def go():
        """
        Verify that an urgent message forces an unresponsive engine to exit and respawn.

        Starts an engine that ignores interrupt signals, then clears that setting before
        sending an urgent message.

        Ensures:
            - The interrupt exit record marks a forced exit between 1 and 5 seconds.
            - No session crash event is logged before the harness shuts down.

        Raises:
            - AssertionError when the forced exit record or crash check fails.
        """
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
    """
    Verify that interrupting an idle session logs no event and leaves it idle.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Calling interrupt on an idle session emits no session.interrupt log entry.
        - The session remains in SessionState.idle after the interrupt call.

    Raises:
        - AssertionError when an interrupt event is logged or the session state changes.
    """
    async def go():
        """
        Verify interrupting an idle session logs no interrupt event and stays idle.

        Ensures:
            - The session starts, receives an interrupt, logs no interrupt event, and remains idle.
            - The harness finishes cleanly.

        Raises:
            - AssertionError when an interrupt event is logged or the session leaves idle state.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.interrupt( "urgent" )
        assert harness.log.of( "session.interrupt" ) == [] and harness.session.state == SessionState.idle
        await finish( harness )
    run( go() )


def test_a_urgent_message_to_an_idle_session_is_a_plain_turn( tmp_path ):
    """
    Verify an urgent message to an idle session runs as a plain turn without interrupting.

    Requires:
        - `tmp_path` is a writable directory for the session harness.

    Ensures:
        - The urgent message is written without logging a `session.interrupt` event.
        - The session returns to the idle state before teardown.

    Raises:
        - AssertionError when the delivery result, logged events, or final state differ from expected.
    """
    async def go():
        """
        Verify urgent delivery writes without logging an interrupt event.

        Starts a session, delivers an urgent message, waits for idle state, and finishes the harness.

        Ensures:
            - Urgent message delivery returns `DISPOSITION_WRITTEN`.
            - No `session.interrupt` event appears in the harness log.
            - The session reaches `SessionState.idle` before finishing.

        Raises:
            - `AssertionError` when delivery disposition or logged events fail assertions.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        assert await harness.session.deliver( harness.message( "now", urgent=True ) ) == DISPOSITION_WRITTEN
        assert "session.interrupt" not in harness.log.kinds()
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_pressure_the_memento_block_keeps_its_head_through_the_real_inbox_envelope( tmp_path ):
    """
    Verify the memento envelope keeps its header after context compaction.

    Sends high then low usage values to trigger a memento message. Checks the
    third engine.stdin envelope for the timestamped header and compaction notice.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The third engine.stdin envelope starts with the memento header and compaction notice.
        - The harness shuts down cleanly.

    Raises:
        - AssertionError when the memento envelope does not match the expected format.
    """
    async def go():
        """
        Verify that a large usage drop triggers a kernel memento compaction notice.

        Ensures:
            - The third message sent to the engine matches the kernel memento compaction notice.
            - The test harness is shut down cleanly after the assertion passes.

        Raises:
            - AssertionError when the third engine message does not match the expected memento format.
        """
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
    """
    Verify boundary conditions for pressure line crossings and compaction drops.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Pressure events fire at exact 0.60 and 0.75 usage ratios.
        - Compaction fires only when usage drops strictly below half the prior value.

    Raises:
        - AssertionError when any pressure or compaction expectation fails.
    """
    async def go():
        """
        Verify pressure thresholds and compaction detection across a sequence of usage updates.

        Sends usage updates at 0.60, 0.75, half, and below half of the prior value. Checks the resulting watch.pressure and watch.compacted log entries.

        Ensures:
            - Pressure logs record "notice" at 0.60 and "respin" at 0.75 of 256,000.
            - Compaction is logged only when usage drops strictly below half the previous value.
            - The harness is cleanly finished after the assertions pass.

        Raises:
            - AssertionError when any logged pressure or compaction event does not match expectations.
        """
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
    """
    Verify that session.exited records either the exit code or the terminating signal.

    Triggers a process crash with exit code 3, then kills an idle session with signal 9.
    Also confirms that killing an idle process does not emit a second session.crashed event.

    Requires:
        - tmp_path is a writable directory for the test harness.

    Ensures:
        - The first session.exited event carries code 3, no signal, and expected False.
        - The second session.exited event carries no code, signal 9, and expected False.
        - Only one session.crashed event is logged across both terminations.

    Raises:
        - AssertionError when any logged event payload or count does not match.
    """
    import os, signal as signal_module
    async def go():
        """
        Verify session exit and crash logging for turn crashes and idle process deaths.

        Ensures:
            - Non-zero exit during a turn logs exit code 3 and one crash event.
            - Killing an idle session process logs signal 9 without adding a crash event.

        Raises:
            - AssertionError when logged exit or crash events do not match expectations.
        """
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
    """
    Verify inbox deduplication, urgent ordering, and absence of a separate session queue.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - A repeated queued message returns `"duplicate"` and logs one `inbox.duplicate` event.
        - Urgent messages queue ahead of plain messages in arrival order.
        - The session completes the interrupted turn without holding its own `queue` attribute.

    Raises:
        - AssertionError when any inbox ordering, deduplication, or session state check fails.
    """
    async def go():
        """
        Verify inbox deduplication, urgent queue ordering, and respawn turn state.

        Ensures:
            - Duplicate deliveries return "duplicate" and log one `inbox.duplicate` entry.
            - Urgent messages are placed ahead of queued plain messages in the inbox.
            - The session reaches turn 2 without a `queue` attribute and finishes the harness.

        Raises:
            - AssertionError when deduplication, queue ordering, or session state assertions fail.
        """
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
    """
    Verify duplicate message delivery is ignored and engine stdin is written once.

    Requires:
        - tmp_path is a writable directory path for the test harness.

    Ensures:
        - The ledger records the delivered message notification ID as seen.
        - Redelivering the same message via pull returns "duplicate".
        - The engine stdin log contains only the first delivery.

    Raises:
        - AssertionError when duplicate detection or ledger tracking fails.
    """
    async def go():
        """
        Verify duplicate pull delivery is ignored after initial message handling.

        Requires:
            - tmp_path is bound in the enclosing test scope

        Ensures:
            - the ledger records the delivered message ID
            - redelivering the same message via pull returns "duplicate"
            - engine.stdin receives only one entry before the harness finishes

        Raises:
            - AssertionError when deduplication or ledger recording fails
        """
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
    """
    Verify that a receipt is sent only after the inbox record finishes syncing.

    Delays completion of the inbox.written log append by 0.3 seconds and records event order.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The receipt event is recorded after the inbox.written sync completes.

    Raises:
        - AssertionError when the recorded event order does not match synced before receipt.
    """
    async def go():
        """
        Verify that delivery receipts wait for the inbox log append to finish.

        Delays the inbox.written log append by 0.3 seconds and checks that the receipt is sent after the append resolves.

        Ensures:
            - The receipt is recorded after the delayed inbox.written append resolves.
            - The test harness is cleaned up with finish.

        Raises:
            - AssertionError when the receipt is recorded before the inbox.written append finishes.
        """
        harness = Harness( tmp_path )
        events = []
        original = harness.log.append
        def slow_append( kind, data, turn_id=None, durable=False ):
            """
            Delay completion of inbox.written appends by 0.3 seconds.

            Requires:
                - An active asyncio event loop when kind is "inbox.written".

            Ensures:
                - Calls original with the given arguments.
                - Returns the original future when kind is not "inbox.written".
                - Returns a delayed future that appends "synced" to events after 0.3 seconds.

            Raises:
                - RuntimeError when kind is "inbox.written" and no event loop is running.
            """
            future = original( kind, data, turn_id, durable )
            if kind != "inbox.written": return future
            late = asyncio.get_running_loop().create_future()
            def finish_sync():
                """
                Record the sync event and resolve the late future.

                Ensures:
                    - Appends "synced" to events.
                    - Sets the result of late to None.

                Raises:
                    - nothing
                """
                events.append( "synced" ); late.set_result( None )
            asyncio.get_running_loop().call_later( 0.3, finish_sync )
            return late
        harness.log.append = slow_append
        harness.session.collaborators.send_receipt = lambda messages: events.append( "receipt" )
        await harness.session.start()
        await harness.session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: "receipt" in events )
        assert events == [ "synced", "receipt" ]
        await finish( harness )
    run( go() )


class BrokenPipe:
    """
    Test double for a writer whose write method raises BrokenPipeError.

    Its drain and close methods are no-ops.
    """
    def write( self, data ):
        """
        Simulate a broken pipe on every write call.

        Raises:
            - BrokenPipeError when called.
        """
        raise BrokenPipeError
    async def drain( self ):
        """
        Return immediately without performing any action.

        Ensures:
            - returns None without side effects

        Raises:
            - nothing
        """
        pass
    def close( self ):
        """
        Perform no action when closing.

        Ensures:
            - no state is modified

        Raises:
            - nothing
        """
        pass


def test_a_failed_stdin_write_requeues_and_acknowledges_nothing( tmp_path ):
    """
    Verify that a broken stdin pipe requeues a message without acknowledging it.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Delivery returns a queued disposition when stdin fails with a broken pipe.
        - The message remains in the inbox queue and unseen by the ledger.
        - No inbox.written log entry is recorded and session state remains idle.

    Raises:
        - AssertionError when any session, inbox, ledger, or log check fails.
    """
    async def go():
        """
        Verify that delivery queues the message when writing to stdin hits a broken pipe.

        Ensures:
            - The session runs with a broken stdin pipe and returns the queued disposition on delivery.
            - The message stays in the inbox queue, unseen by the ledger, with no inbox.written log entry.
            - The session remains idle with turn ID 0 and no in-flight messages.
            - The original stdin stream is restored and the harness is shut down.

        Raises:
            - AssertionError when any delivery, queue, ledger, log, or session state check fails.
        """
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
    """
    Verify that a process crash queues a crash block repeating the in-flight message.

    Ensures:
        - the crashed turn clears `in_flight`, logs crash state, and queues a crash block
        - the next turn delivers both the crash block and the new message together

    Raises:
        - nothing
    """
    async def go():
        """
        Verify session crash recovery, message requeuing, and resumption on the next delivery.

        Ensures:
            - A crashed worker clears in-flight messages and returns the session to idle.
            - The interrupted message is requeued with a crash notice and recorded in session rows.
            - Delivering a subsequent message resumes the session with both messages batched.

        Raises:
            - AssertionError when any crash-recovery or resumption check fails.
        """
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
    """
    Verify that an in-flight message is cleared when the session becomes idle.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The delivered sleep message appears in session.in_flight before completion.
        - session.in_flight is empty once the session returns to idle.

    Raises:
        - AssertionError when the in-flight list does not match the expected state.
    """
    async def go():
        """
        Verify that a delivered message leaves in_flight when the session becomes idle.

        Ensures:
            - The delivered message appears in `session.in_flight` before completion.
            - `session.in_flight` is empty after the session returns to idle.
            - The harness is finished before returning.

        Raises:
            - AssertionError when `session.in_flight` does not match the expected messages.
        """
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
    """
    Verify session.adopt trims a leading buffer fragment and resumes a running engine.

    Starts a live subprocess and reads its opening frame before calling session.adopt.
    The buffer holds a leading fragment, one complete JSON frame, and a trailing partial frame.

    Ensures:
        - session.reattached logs the discarded leading bytes and the adopted idle state.
        - The complete buffered frame is parsed without logging session.spawned.
        - Delivering a new message succeeds and session.stop drains the adopted process.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify session adoption with buffered partial and complete frames.

        Spawns an engine process, reads its opening line, and passes buffered bytes to `session.adopt`.
        Confirms the cut leading line is discarded, the complete frame is parsed, and subsequent delivery succeeds.

        Ensures:
            - The adopted session logs reattachment without spawning, processes a new message, and drains on stop.

        Raises:
            - AssertionError when any reattachment, frame, delivery, or shutdown check fails.
        """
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
    """
    Verify stopping a self-ending engine logs session.exited and reports drained.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - `session.stop(by="cli")` returns `"drained"`.
        - `session.exited` is logged with code 0, signal None, and expected True.
        - `session.exited` appears in the log before `session.stopped`.

    Raises:
        - AssertionError when any session stop or log assertion fails.
    """
    async def go():
        """
        Verify that stopping a session by CLI drains cleanly and logs exit before stop.

        Ensures:
            - The session starts and stops via CLI with a drained result.
            - The log records a single expected exit with code 0 and no signal.
            - The session.exited event appears before session.stopped in the log.

        Raises:
            - AssertionError when the stop result or logged events do not match expectations.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        assert await harness.session.stop( by="cli" ) == "drained"
        assert harness.log.of( "session.exited" ) == [ { "code": 0, "signal": None, "expected": True } ]
        assert harness.log.kinds().index( "session.exited" ) < harness.log.kinds().index( "session.stopped" )
    run( go() )


def test_a_stop_reports_cut_for_a_busy_engine_that_does_not_finish_and_killed_when_it_ignores_the_signal( tmp_path ):
    """
    Verify stop outcomes for drained, cut, and killed busy engines.

    Checks three stop paths using a temporary harness. A busy engine that finishes within the drain window reports drained. One that misses the drain window reports cut, or killed with signal 9 when it ignores the termination signal.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Stopping a session that ignores the termination signal returns killed and logs expected exit with signal 9.
        - Stopping a session that finishes during the drain window returns drained.
        - Stopping a busy session that honors the termination signal returns cut.

    Raises:
        - AssertionError when any stop outcome, elapsed duration, or exit log entry differs from expected.
    """
    async def go():
        """
        Verify session stop outcomes for killed, drained, and cut shutdown paths.

        Runs three harness sessions against tmp_path to exercise forced kill after SIGTERM, graceful drain before timeout, and SIGTERM cut.

        Requires:
            - tmp_path is available in the enclosing test scope.

        Ensures:
            - Returns None after asserting all three stop outcomes and exit log fields.

        Raises:
            - AssertionError when any stop outcome, elapsed time, or exit log entry fails.
        """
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
    """
    Verify that the snap check inspects the engine binary rather than the wrapper.

    Ensures:
        - Session startup succeeds when only the wrapper path resolves under /snap/.
        - Session startup raises RuntimeError and logs no session.spawned event when the engine binary resolves under /snap/.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that snap-path rejection applies to the launched command and ignores the wrapper.

        Starts one session with a wrapper resolving under `/snap/` and confirms it starts. Starts a second session with a command resolving under `/snap/` and confirms it raises `RuntimeError` without spawning.

        Ensures:
            - The first session starts and finishes cleanly when only the wrapper resolves under `/snap/`.
            - The second session raises `RuntimeError` matching `agy` and records no `session.spawned` event.
            - The second session's monitor task is cancelled before returning.

        Raises:
            - AssertionError when a startup or log assertion fails.
        """
        harness = Harness( tmp_path )
        argv    = harness.build_launch_line( None )
        wrapper = tmp_path / "wrapper"
        wrapper.symlink_to( sys.executable )                                              # stands for `systemd-run`: the command's first word
        wrapped = [ str( wrapper ) ] + argv[ 1: ]
        monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/wrapper" if name == str( wrapper ) else "/usr/bin/python3" )
        harness.session.collaborators.build_launch = lambda conversation_id: Launch( argv, wrapped, {} )
        assert await harness.session.start() == "started"                                 # the wrapper resolves under /snap/ and is not asked about
        await finish( harness )
        other = Harness( tmp_path / "second" if ( tmp_path / "second" ).mkdir() is None else tmp_path )
        monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/agy" if name == "agy" else "/usr/bin/python3" )
        other.session.collaborators.build_launch = lambda conversation_id: Launch( [ "agy" ], wrapped, {} )
        with pytest.raises( RuntimeError, match="agy" ): await other.session.start()
        assert other.log.of( "session.spawned" ) == []
        other.session.monitor_task.cancel()
    run( go() )


def test_every_clock_the_session_writes_is_on_the_application_zone( tmp_path ):
    """
    Verify session clock outputs use the application timezone.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - get_now returns a timestamp in the application timezone at 12:00:00.
        - get_clock_words returns "12:00:00".

    Raises:
        - AssertionError when any clock output mismatches the expected timezone or time.
    """
    async def go():
        """
        Verify that a new session reports the expected timezone and noon clock values.

        Requires:
            - Enclosing test scope provides `tmp_path` and the expected timezone.

        Ensures:
            - Session time matches the expected timezone and formats as 12:00:00.
            - Session clock words equal 12:00:00.
            - Session monitor task is cleared to None after assertions pass.

        Raises:
            - AssertionError when the session timezone, formatted time, or clock words do not match.
        """
        harness = Harness( tmp_path )
        assert harness.session.get_now().tzinfo == ZONE and harness.session.get_now().strftime( "%H:%M:%S" ) == "12:00:00"
        assert harness.session.get_clock_words() == "12:00:00"
        harness.session.monitor_task = None
    run( go() )


def test_contract_9_an_override_set_on_a_live_session_is_read_at_the_next_crossing( tmp_path ):
    """
    Word the pressure line from the setting in force at the crossing.

    Ensures:
        - a session built to say `respin` says `advise only` once the override says `advise`
    """
    async def go():
        """Ensures: the clause of the enclosing test."""
        harness, row_settings                              = Harness( tmp_path, action="respin" ), {}
        harness.session.collaborators.read_persona_setting = lambda key, default: read_persona_setting( key, row_settings, None, default )
        await start_with_model( harness )
        row_settings[ "pressure.action" ] = "advise"
        await send_and_wait( harness, "usage:200000" )
        assert "its settings say advise only." in harness.blocks[ 0 ][ 1 ]
        await finish( harness )
    run( go() )


def test_contract_9_an_override_set_on_a_live_session_is_read_at_the_next_held_call( tmp_path ):
    """
    Interrupt a held call once the override says so.

    Ensures:
        - a session built to say `advise` interrupts under the override `interrupt`
    """
    async def go():
        """Ensures: the clause of the enclosing test."""
        harness, row_settings                              = Harness( tmp_path, held_turn_seconds=1, held_turn_action="advise" ), {}
        harness.session.collaborators.read_persona_setting = lambda key, default: read_persona_setting( key, row_settings, None, default )
        await harness.session.start()
        row_settings[ "watch.held_turn_action" ] = "interrupt"
        await harness.session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: len( harness.log.of( "session.respawn" ) ) == 1, 8 )
        assert harness.log.of( "watch.held_turn" )[ 0 ][ "action" ] == "interrupt"
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await finish( harness )
    run( go() )


def test_w3_an_unknown_stored_conversation_under_close_is_reported_as_a_mismatch_and_closes( tmp_path ):
    """
    Close the session when the engine refuses the launch for a conversation it does not have.

    Ensures:
        - one `session.launch_refused`, then one `session.resume_mismatch` with `got` null and `action` close, and one alert naming the persona
        - the session is closed, with no `session.resume_deferred`, no held launch and no advice to the manager
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        harness = Harness( tmp_path, environment={ "SCRIPT_UNKNOWN_CONVERSATION": "aaaa" }, conversation_id="aaaa" )
        await harness.session.start()
        assert harness.log.of( "session.resume_mismatch" ) == [ { "requested": "aaaa", "got": None, "action": "close" } ]
        assert len( harness.log.of( "session.launch_refused" ) ) == 1 and harness.log.of( "session.resume_deferred" ) == []
        assert len( harness.alerts ) == 1 and "aaaa" in harness.alerts[ 0 ] and "does not have it" in harness.alerts[ 0 ]
        assert harness.session.state == SessionState.closed and harness.session.launch_blocked == set() and harness.blocks == []
        await finish( harness )
    run( go() )


def test_w3_an_unknown_stored_conversation_under_continue_launches_once_more_with_none_named( tmp_path ):
    """
    Launch again with no conversation and keep the new one.

    Ensures:
        - the record says `continue`, the alert is still posted, and the second launch names no conversation
        - the session is idle on a new conversation, and a message queued before is answered on it
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        harness = Harness( tmp_path, environment={ "SCRIPT_UNKNOWN_CONVERSATION": "aaaa" }, conversation_id="aaaa", on_resume_mismatch="continue" )
        await harness.session.start()
        assert [ data[ "action" ] for data in harness.log.of( "session.resume_mismatch" ) ] == [ "continue" ] and len( harness.alerts ) == 1
        assert [ data[ "conversation_id_requested" ] for data in harness.log.of( "session.spawned" ) ] == [ "aaaa", None ]
        assert { "conversation_id": None } in harness.rows
        assert harness.session.state == SessionState.idle and harness.session.conversation_id not in ( None, "aaaa" )
        assert harness.log.of( "session.resume_deferred" ) == []
        await send_and_wait( harness, "hello" )
        await finish( harness )
    run( go() )


def test_w3_a_launch_refused_for_another_reason_stays_a_refused_launch( tmp_path ):
    """
    Keep the refused launch for any cause but an unknown conversation.

    Ensures:
        - `session.launch_refused` and `session.resume_deferred`, no `session.resume_mismatch`, no alert, and the session not closed
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, conversation_id="aaaa" )
        await harness.session.start()
        assert len( harness.log.of( "session.launch_refused" ) ) == 1 and len( harness.log.of( "session.resume_deferred" ) ) == 1
        assert harness.log.of( "session.resume_mismatch" ) == [] and harness.alerts == []
        assert harness.session.state == SessionState.idle and harness.session.conversation_id == "aaaa"
        await finish( harness )
    run( go() )


def test_w3_a_continue_launch_that_is_refused_too_is_a_refused_launch( tmp_path ):
    """
    Treat the second refusal as any other.

    Ensures:
        - one mismatch, two `session.launch_refused`, one `session.resume_deferred`, and no third launch
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        harness                                  = Harness( tmp_path, environment={ "SCRIPT_UNKNOWN_CONVERSATION": "aaaa" }, conversation_id="aaaa", on_resume_mismatch="continue" )
        harness.session.collaborators.post_alert = lambda text: ( harness.alerts.append( text ), harness.environment.update( SCRIPT_MODE="refuse" ) )
        await harness.session.start()
        assert len( harness.log.of( "session.resume_mismatch" ) ) == 1 and len( harness.log.of( "session.launch_refused" ) ) == 2
        assert len( harness.log.of( "session.resume_deferred" ) ) == 1 and len( harness.log.of( "session.spawned" ) ) == 2
        await finish( harness )
    run( go() )


def test_w3_the_adapter_reads_the_not_found_words_only_for_the_id_asked( tmp_path ):
    """Ensures: only the asked id in the not-found words, on either stream, is a not-found."""
    words = 'conversation "aaaa" not found'
    assert adapter.is_conversation_not_found( "aaaa", words, [] )
    assert adapter.is_conversation_not_found( "aaaa", None, [ "warning: x", f"error: {words}" ] )
    assert not adapter.is_conversation_not_found( "bbbb", words, [ words ] )
    assert not adapter.is_conversation_not_found( "aaaa", "model 'nope' is not available", [] )
    assert not adapter.is_conversation_not_found( None, words, [] )
    assert adapter.build_transcript_path( "/h", "aaaa" ) == "/h/.gemini/antigravity-cli/brain/aaaa/.system_generated/logs/transcript.jsonl"


def test_row_337_an_unknown_pressure_says_why( tmp_path ):
    """
    Verify the reason written for a measured reading with no window row.

    Ensures:
        - before the engine names a model the reason is `model_unreported`; with a named model that has no row, `window_unknown`
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.assess_pressure( {} )
        assert last_pressure( harness )[ "reason" ] == "model_unreported"
        harness.session.reading = harness.session.reading._replace( model="a-model-with-no-row" )
        await harness.session.assess_pressure( {} )
        assert ( last_pressure( harness )[ "status" ], last_pressure( harness )[ "reason" ] ) == ( "unknown", "window_unknown" )
        await finish( harness )
    run( go() )


def test_pressure_a_compaction_during_a_handshake_asks_for_no_second_memento( tmp_path ):
    """Ensures: the compaction is recorded, and no memento request follows the result."""
    async def go():
        """Ensures: a drop of more than half while a re-spin's ask is running."""
        harness = Harness( tmp_path )
        await start_with_model( harness )
        await send_and_wait( harness, "usage:240000" )
        harness.session.is_asking_for_memento = True
        harness.session.collaborators.inbox.receive( harness.message( "usage:45000" ), "live" )
        assert await harness.session.write_next_turn() is False                  # queued messages wait, whoever asks to write
        assert await harness.session.write_request( "usage:45000" ) is True
        await wait_until( lambda: harness.log.of( "watch.compacted" ) and harness.session.state == SessionState.idle )
        assert [ message.content for message in harness.session.collaborators.inbox.queue if "memento" in str( message ) ] == []
        await finish( harness )
    run( go() )
