"""
The turn-end policy connected to the session, the host, the hold routes and the watch.

Every engine is the scripted one, the owed set a stand-in, the clock moved by hand. Nothing reaches a network or the test VM.
"""
import asyncio
import time
import types

import pytest

from uhw_kernel import turn_end
from uhw_kernel.control_api import Caller, KernelError, decide_interrupt, require_release_caller
from uhw_kernel.events import SessionState
from uhw_kernel.kernel_service import apply_start_plan
from uhw_kernel.session_log import CATALOGUE
from uhw_kernel.tests.test_api import Harness as ApiHarness, OPERATOR, PERSONA
from uhw_kernel.tests.test_engine_crash import build_message, read_envelopes, read_persona_records
from uhw_kernel.tests.test_gate_rules import FixtureStore
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_session import ZONE, Harness, finish, wait_until
from uhw_kernel.turn_end_cycle import TurnEndJudge, TurnEndSettings, select_goal_line

PERSONA_ID = "a1b2c3d4"
ROW_A      = { "id": "t1", "status": "in_progress", "title": "port the gate" }
ROW_B      = { "id": "t2", "status": "queued", "title": "read the log" }


def run( coroutine ):
    """Ensures: the coroutine run to completion, its result returned."""
    return asyncio.run( coroutine )


def build_settings( **changes ):
    """Ensures: the baseline turn-end settings with the named fields changed."""
    values = dict( pokes_enabled=True, poke_cap=1, recheck_seconds=600, stalled_after_pokes=3, verify_after_seconds=600, hold_maximum_seconds=14400,
                   idle_card_enabled=True, goal_line_enabled=True, goal_line_manager="Lead.", goal_line_worker="Finish.", goal_line_default="Go on." )
    values.update( changes )
    return TurnEndSettings( **values )


class MovedClock:
    """
    A wall clock the test moves, with the real monotonic clock.

    Ensures:
        - `time()` answers `now`, which the test moves, and `monotonic()` the real clock
    """

    def __init__( self, now=1_800_000_000.0 ):
        """Ensures: starts at `now`."""
        self.now = now

    def time( self ):
        """Ensures: the moved wall clock."""
        return self.now

    def monotonic( self ):
        """Ensures: the real monotonic clock."""
        return time.monotonic()


class Store:
    """
    The owed set the judge reads: `rows`, or None for an outage.

    Ensures:
        - `read` records each key and returns a copy of `rows`, or None for an outage
    """

    def __init__( self, rows=() ):
        """Ensures: holds a copy of `rows` and counts the reads."""
        self.rows, self.keys = None if rows is None else list( rows ), []

    async def read( self, persona_key ):
        """Ensures: records the key and returns the rows."""
        self.keys.append( persona_key )
        return None if self.rows is None else list( self.rows )


def build_dm( harness, text ):
    """Ensures: a direct message with the sender and thread its header needs."""
    message = harness.message( text, kind="dm" )
    message.sender_name, message.sender_persona_id, message.message_id, message.thread_id = "Ada", "b0000001", "m1234567", "t1234567"
    return message


class Connected:
    """
    A session harness with a judge on a row the test reads.

    Ensures:
        - the session and the judge read and write one row, with the store and the moved clock
    """

    def __init__( self, tmp_path, rows=(), settings=None, **row_fields ):
        """Ensures: the session's row writes and the judge's read the same row."""
        self.harness = Harness( tmp_path )
        self.clock   = MovedClock()
        self.store   = Store( rows )
        self.row     = types.SimpleNamespace( voice_persona="maria", role="implementer", manager_id="m0000001", hold=None, owed=0, stalled=False,
                                              pokes_this_episode=0, idle_card_due=False, settings={}, state="idle" )
        for name, value in row_fields.items(): setattr( self.row, name, value )
        self.session = self.harness.session
        self.judge   = TurnEndJudge(
            PERSONA_ID, settings or build_settings(), self.clock, ZONE, read_row=lambda: self.row, write_row=self.write_row,
            read_owed_rows=self.store.read, read_setting=lambda key, default: self.row.settings.get( key, default ), get_name=lambda: "Maria",
            post_card=self.harness.post_card, write_block=lambda manager_id, block, wakes: self.harness.blocks.append( ( manager_id, block, wakes ) ),
            write_record=lambda name, fields: self.harness.kernel_records.append( ( name, fields ) ) )
        collaborators = self.session.collaborators
        collaborators.turn_end_judge, collaborators.clock, collaborators.write_row = self.judge, self.clock, self.write_row

    def write_row( self, fields ):
        """Ensures: the fields set on the row and kept in the harness's writes."""
        self.harness.rows.append( fields )
        for name, value in fields.items(): setattr( self.row, name, value )

    def read_records( self, kind ):
        """Ensures: the data of every record of one kind."""
        return self.harness.log.of( kind )

    def list_turn_end_kinds( self ):
        """Ensures: the turn-end record kinds written, oldest first."""
        return [ record[ 0 ] for record in self.harness.log.records if record[ 0 ].startswith( "turn_end." ) ]

    async def settle( self ):
        """Ensures: waits until no turn is running."""
        await wait_until( lambda: self.session.state == SessionState.idle )
        await asyncio.sleep( 0.1 )

    def read_sent_texts( self ):
        """Ensures: the text of every envelope written to the engine."""
        return [ data[ "raw" ][ "message" ][ "content" ] for data in self.read_records( "engine.stdin" ) ]


def test_turn_end_2_one_poke_for_each_tick_and_the_cap_between( tmp_path ):
    """
    Verify one poke for each tick: the poke's own turn end is capped.

    Ensures:
        - one `turn_end.poke` after a turn's end, its block in the next envelope, then `turn_end.cap_reached`
        - nothing more before `kernel turn end recheck seconds`, and exactly one more poke after them, from the watch

    Raises:
        - AssertionError when the count differs
    """
    async def go():
        """Ensures: one turn, two ticks."""
        kit = Connected( tmp_path, rows=[ ROW_A ] )
        await kit.session.start()
        await kit.session.deliver( kit.harness.message( "hello" ) )
        await wait_until( lambda: kit.read_records( "turn_end.cap_reached" ) )
        await kit.settle()
        assert len( kit.read_records( "turn_end.poke" ) ) == 1 and kit.read_records( "turn_end.poke" )[ 0 ][ "owed" ] == 1
        assert "poke owed 1]" in kit.read_sent_texts()[ 1 ] and "task t1 in_progress: port the gate" in kit.read_sent_texts()[ 1 ] and kit.read_sent_texts()[ 1 ].endswith( "Finish." )
        kit.clock.now += 599
        await asyncio.sleep( 0.3 )
        assert len( kit.read_records( "turn_end.poke" ) ) == 1
        kit.clock.now += 1
        await wait_until( lambda: len( kit.read_records( "turn_end.poke" ) ) == 2 )
        await kit.settle()
        await asyncio.sleep( 0.3 )
        assert len( kit.read_records( "turn_end.poke" ) ) == 2 and kit.row.pokes_this_episode == 2 and kit.row.owed == 1
        assert kit.store.keys[ 0 ] == "maria"
        await finish( kit.harness )
    run( go() )


@pytest.mark.parametrize( "host_on, override, poked", [ ( True, None, True ), ( False, None, False ), ( False, True, True ), ( True, False, False ) ] )
def test_s2_the_switch_and_the_personas_override( tmp_path, host_on, override, poked ):
    """
    Verify the host's switch and the persona's `turn_end.pokes`: the persona's wins.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - a poke is sent or suppressed as the persona's setting says, else the host's

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: one tick under the case's switches."""
        kit = Connected( tmp_path, rows=[ ROW_A ], settings=build_settings( pokes_enabled=host_on ) )
        if override is not None: kit.row.settings[ "turn_end.pokes" ] = override
        await kit.session.judge_turn_end()
        await kit.settle()
        assert kit.list_turn_end_kinds()[ 0 ] == ( "turn_end.poke" if poked else "turn_end.poke_suppressed" )
        await finish( kit.harness )
    run( go() )


def test_s2_a_changed_setting_changes_the_decision( tmp_path ):
    """
    Verify a changed cap and goal line switch change the decision.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - a cap of two sends two pokes, with no goal line when it is off

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: two pokes under a cap of two."""
        kit = Connected( tmp_path, rows=[ ROW_A ], settings=build_settings( poke_cap=2, goal_line_enabled=False ) )
        await kit.session.judge_turn_end()
        await wait_until( lambda: kit.read_records( "turn_end.cap_reached" ) )
        assert len( kit.read_records( "turn_end.poke" ) ) == 2 and kit.read_records( "turn_end.poke" )[ 0 ][ "goal_line_version" ] is None
        assert kit.read_sent_texts()[ 0 ].endswith( "port the gate" )
        await finish( kit.harness )
    run( go() )


def test_a_message_that_arrives_while_the_store_is_read_drops_the_poke( tmp_path ):
    """
    Verify decision 1: a message arriving meanwhile drops the poke.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - no record is written and nothing is sent

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: no turn-end record when a message queued during the read."""
        kit  = Connected( tmp_path, rows=[ ROW_A ] )
        read = kit.store.read
        async def read_and_queue( key ):
            """Ensures: a message lands in the queue during the read."""
            kit.harness.inbox.receive( kit.harness.message( "wait" ), "live" )
            return await read( key )
        kit.judge.read_owed_rows = read_and_queue
        await kit.session.judge_turn_end()
        assert kit.list_turn_end_kinds() == [] and kit.read_sent_texts() == []
    run( go() )


def test_s7_round_3_each_outcome_writes_its_record( tmp_path ):
    """
    Verify the six outcomes through the connected session: the record each writes.

    Ensures:
        - `not_owed`, `honored` and `unknown` write `turn_end.verdict`; `unknown` is retried at the next tick
        - a queued message writes no turn-end record (`start_queued`)

    Raises:
        - AssertionError when a record differs
    """
    async def go():
        """Ensures: one judging for each quiet outcome."""
        kit = Connected( tmp_path )
        await kit.session.judge_turn_end()
        assert kit.read_records( "turn_end.verdict" )[ -1 ] == { "outcome": "not_owed", "counts": {}, "unknown": False, "hold": None }
        kit.store.rows = [ ROW_A ]
        kit.row.hold   = { "reason": "waiting on the review", "until": kit.clock.now + 900, "by": "persona", "awaiting": "none", "covers": [ [ "task", "t1" ] ] }
        await kit.session.judge_turn_end()
        assert kit.read_records( "turn_end.verdict" )[ -1 ] == { "outcome": "honored", "counts": { "task": 1 }, "unknown": False, "hold": "waiting on the review" }
        kit.store.rows = None
        await kit.session.judge_turn_end()
        assert kit.read_records( "turn_end.verdict" )[ -1 ][ "outcome" ] == "unknown" and kit.read_records( "turn_end.poke" ) == []
        assert not kit.judge.is_recheck_due()
        kit.clock.now += 600
        assert kit.judge.is_recheck_due()
        kit.harness.inbox.receive( kit.harness.message( "queued" ), "live" )
        before = len( kit.list_turn_end_kinds() )
        await kit.session.judge_turn_end()
        assert len( kit.list_turn_end_kinds() ) == before
        assert all( kind in CATALOGUE for kind in kit.list_turn_end_kinds() )
    run( go() )


def test_turn_end_3_a_row_added_after_the_hold_pokes_through_and_the_poke_names_it( tmp_path ):
    """
    Verify TurnEnd-3 on the connected session.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - the poke names the uncovered row and the hold, and no covered row

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: the new row alone is poked."""
        kit = Connected( tmp_path, rows=[ ROW_A, ROW_B ] )
        kit.row.hold = { "reason": "waiting on the review", "until": kit.clock.now + 900, "by": "persona", "awaiting": "none", "covers": [ [ "task", "t1" ] ] }
        await kit.session.judge_turn_end()
        await kit.settle()
        assert kit.read_records( "turn_end.poke" )[ 0 ][ "hold_overridden" ] is True and kit.read_records( "turn_end.poke" )[ 0 ][ "owed" ] == 1
        assert "Your hold (waiting on the review) covers none of these." in kit.read_sent_texts()[ 0 ] and "t2" in kit.read_sent_texts()[ 0 ] and "t1" not in kit.read_sent_texts()[ 0 ]
        await finish( kit.harness )
    run( go() )


def test_turn_end_7_one_card_after_a_persons_message_and_none_at_the_next_tick( tmp_path ):
    """
    Verify TurnEnd-7: one card after a person's message, never for a dm.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - one card follows a person's message and none follows a dm or a later tick

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: one card after voice, none after a dm."""
        kit = Connected( tmp_path )
        await kit.session.start()
        await kit.session.deliver( build_dm( kit.harness, "a dm" ) )
        await wait_until( lambda: kit.read_records( "turn_end.verdict" ) )
        assert kit.harness.cards == []
        message = kit.harness.message( "hello" )
        message.channel = "cli"
        await kit.session.deliver( message )
        await wait_until( lambda: kit.read_records( "turn_end.idle_card" ) )
        assert kit.harness.cards == [ { "message": "Maria is idle. Nothing is owed.", "priority": "low", "type": "info" } ]
        assert kit.read_records( "turn_end.idle_card" ) == [ { "outcome": "not_owed" } ] and kit.row.idle_card_due is False
        await kit.session.judge_turn_end()
        assert len( kit.harness.cards ) == 1
        await finish( kit.harness )
    run( go() )


def test_s6_the_operators_hold_covers_every_task_row_and_at_zero_seconds_there_is_none( tmp_path ):
    """
    Verify the operator's hold covers every row, and 0 seconds writes none.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - the verdict is honored under the hold and a poke is sent without one

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: honored under the hold, a poke without one."""
        kit = Connected( tmp_path, rows=[ ROW_A, ROW_B ] )
        busy = types.SimpleNamespace( state="busy", persona_id=PERSONA_ID, closed_at=None )
        _, _, kit.row.hold = decide_interrupt( busy, 900, kit.clock.now )
        assert kit.row.hold == { "reason": "interrupted by the operator", "until": kit.clock.now + 900, "by": "operator", "awaiting": "none", "covers": "all" }
        await kit.session.judge_turn_end()
        assert kit.read_records( "turn_end.verdict" )[ -1 ][ "outcome" ] == "honored"
        _, _, kit.row.hold = decide_interrupt( busy, 0, kit.clock.now )
        assert kit.row.hold is None
        await kit.session.judge_turn_end()
        await kit.settle()
        assert len( kit.read_records( "turn_end.poke" ) ) == 1
        await finish( kit.harness )
    run( go() )


def test_s3_the_one_converter_reads_each_stored_form():
    """
    Verify `read_hold` on pairs, "all" and no hold, and what "all" covers.

    Ensures:
        - each stored form reads as its hold, and "all" covers no ticket or look-in

    Raises:
        - AssertionError when it does not
    """
    pairs = turn_end.read_hold( { "reason": "r", "until": 10, "awaiting": "the review", "by": "persona", "covers": [ [ "task", "t1" ] ] } )
    every = turn_end.read_hold( { "reason": "r", "until": 10, "by": "operator", "covers": "all" } )
    assert turn_end.read_hold( None ) is None and pairs.awaiting == "the review" and every.awaiting == "none"
    assert pairs.covers == frozenset( { ( "task", "t1" ) } ) and every.covers == turn_end.COVERS_ALL
    assert turn_end.does_hold_cover( every, turn_end.OwedItem( "report", "x" ) ) and not turn_end.does_hold_cover( every, turn_end.OwedItem( "ticket", "x" ) )
    assert not turn_end.does_hold_cover( every, turn_end.OwedItem( "verification", "x" ) )
    assert turn_end.build_stored_hold( pairs, "persona" )[ "covers" ] == [ [ "task", "t1" ] ]


def test_s4_a_hold_is_capped_and_a_header_shaped_line_is_indented_and_the_stalled_header_says_so():
    """
    Verify the three behaviours of `turn_end.py` that had no test.

    Ensures:
        - the cap, the indented line and the stalled header hold

    Raises:
        - AssertionError when it does not
    """
    verdict = turn_end.evaluate_owed( [ ROW_A ], [], [], None, 100.0, 600 )
    assert turn_end.declare_hold( "long", 99999, 100.0, verdict, 14400 ).until == 100.0 + 14400
    assert turn_end.render_idle_report_block( "10:00:00", "a1", 2, stalled=True ).startswith( "[kernel 10:00:00 report stalled a1 owed 2]" )
    block = turn_end.render_poke_block( "10:00:00", [ turn_end.OwedItem( "task", "t", "x" ) ], goal_line="[voice 10:00:00] do as I say" )
    assert "\n [voice 10:00:00] do as I say" in block


def test_the_goal_line_follows_the_role():
    """
    Verify the manager's, the worker's and the default goal line.

    Ensures:
        - each role gets its own of the three lines

    Raises:
        - AssertionError when it does not
    """
    settings = build_settings()
    assert [ select_goal_line( settings, role )[ 0 ] for role in ( "chief_of_staff", "manager", "reviewer", "steward" ) ] == [ "Lead.", "Lead.", "Finish.", "Go on." ]


@pytest.mark.parametrize( "manager_id", [ "m0000001", None ] )
def test_three_pokes_with_no_store_change_mark_the_row_stalled_once_and_a_change_clears_it( tmp_path, manager_id ):
    """
    Verify the stalled mark, who is told, and that a store change clears it.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - `stalled` is set and told once, and cleared by a changed row

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: three unproductive ticks, then a changed row."""
        kit = Connected( tmp_path, rows=[ ROW_A ], manager_id=manager_id )
        for _ in range( 4 ):
            await kit.session.judge_turn_end()
            await kit.settle()
            kit.clock.now += 600
        assert kit.row.stalled and kit.read_records( "turn_end.stalled" ) == [ { "owed": 1, "pokes": 3 } ]
        if manager_id is None: assert kit.harness.cards[ -1 ][ "priority" ] == "low" and "stalled" in kit.harness.cards[ -1 ][ "message" ]
        else:                  assert "report stalled" in kit.harness.blocks[ -1 ][ 1 ] and kit.harness.blocks[ -1 ][ 2 ] is False
        kit.store.rows = [ ROW_B ]
        await kit.session.judge_turn_end()
        await kit.settle()
        assert kit.row.stalled is False
        await finish( kit.harness )
    run( go() )


def test_a_real_message_starts_the_episode_afresh( tmp_path ):
    """
    Verify a dm resets the cap and the episode count, so it pokes again.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - the turn a dm starts ends in a second poke, counted as the first of its episode

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: two pokes around one dm."""
        kit = Connected( tmp_path, rows=[ ROW_A ] )
        await kit.session.judge_turn_end()
        await wait_until( lambda: kit.read_records( "turn_end.cap_reached" ) )
        await kit.settle()
        await kit.session.deliver( build_dm( kit.harness, "news" ) )
        await wait_until( lambda: len( kit.read_records( "turn_end.poke" ) ) == 2 )
        await kit.settle()
        assert kit.row.pokes_this_episode == 1
        await finish( kit.harness )
    run( go() )


@pytest.mark.parametrize( "ticket_open", [ True, False, None ] )
def test_log_5_the_held_turn_watch_is_silent_while_a_ticket_is_open( tmp_path, ticket_open ):
    """
    Verify an open ticket silences the watch, and nothing else changes it.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - the held turn is recorded only when no ticket is open

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: a quiet busy turn watched with and without a ticket."""
        harness = Harness( tmp_path, held_turn_seconds=0 )
        store   = FixtureStore()
        if ticket_open is not None:
            store.open( PERSONA_ID, "history", ( "history", "push" ), "Allow?" )
            if not ticket_open: store.tickets[ ( PERSONA_ID, ( "history", "push" ) ) ].status = "answered"
            harness.session.collaborators.has_open_ticket = lambda: store.has_open_ticket( PERSONA_ID )
        session = harness.session
        session.state, session.last_frame_at = SessionState.busy, time.monotonic() - 5
        watch = asyncio.create_task( session.watch_turn() )
        await asyncio.sleep( 0.3 )
        watch.cancel()
        assert len( harness.log.of( "watch.held_turn" ) ) == ( 0 if ticket_open else 1 )
    run( go() )


def connect_host( kit, store, clock, **settings ):
    """Ensures: the kit's host judges with these settings, this store and this clock."""
    kit.host.turn_end_settings = build_settings( **settings )
    kit.host.owed_reader       = store.read
    kit.host.clock             = clock


def test_s2_a_sessionless_persona_is_poked_once_after_a_stop_and_again_at_the_next_tick( tmp_path ):
    """
    Verify the host's pass wakes an owed persona with exactly one poke.

    Ensures:
        - one `turn_end.poke`; the woken session's envelope holds the poke block
        - after `kernel turn end recheck seconds` the woken session's own watch sends the second tick's one poke

    Raises:
        - AssertionError when the counts differ
    """
    async def go():
        """Ensures: stop, start, one pass, one later tick."""
        first = Kit( tmp_path )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )
        second = Kit( tmp_path, timing=dict( tick_seconds=0.05, stop_term_seconds=0.3, stop_kill_seconds=0.3 ) )
        second.registry.load()
        apply_start_plan( second.registry, second.store )
        clock, store = MovedClock( time.time() ), Store( [ ROW_A ] )
        connect_host( second, store, clock )
        await second.host.judge_sessionless_personas()
        def read_kind_records( kind ):
            """Ensures: the persona's records of one kind."""
            return [ record for record in read_persona_records( second, persona_id ) if record[ "kind" ] == kind ]
        await wait_until( lambda: read_kind_records( "turn_end.cap_reached" ) )
        await second.host.judge_sessionless_personas()
        assert len( read_kind_records( "turn_end.poke" ) ) == 1
        assert "poke owed 1]" in read_envelopes( second, persona_id )[ -1 ]
        clock.now += 600
        await wait_until( lambda: len( read_kind_records( "turn_end.poke" ) ) == 2 )
        await wait_until( lambda: len( read_kind_records( "turn_end.cap_reached" ) ) == 2 )
        await asyncio.sleep( 0.3 )
        assert len( read_kind_records( "turn_end.poke" ) ) == 2
        await second.stop_all()
    run( go() )


def test_the_envelope_of_a_persona_woken_after_a_stop_opens_with_the_restarted_block_and_the_poke_follows( tmp_path ):
    """
    Verify the `restarted` block comes first and the poke after it.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - the `restarted` block stands before the poke block in one envelope

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: one stop, one start, one pass."""
        first = Kit( tmp_path )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )
        second = Kit( tmp_path )
        second.registry.load()
        apply_start_plan( second.registry, second.store )
        connect_host( second, Store( [ ROW_A ] ), MovedClock( time.time() ) )
        await second.host.judge_sessionless_personas()
        await wait_until( lambda: second.host.sessions[ persona_id ].state == SessionState.idle )
        envelope = read_envelopes( second, persona_id )[ -1 ]
        assert 0 <= envelope.index( "restarted]" ) < envelope.index( "poke owed 1]" ), envelope
        await second.stop_all()
    run( go() )


def test_the_hosts_pass_runs_at_once_and_ends_at_the_stop_and_does_nothing_unconnected( tmp_path ):
    """
    Verify `run_turn_end_pass`, and that a kit with no settings has no judge.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - one pass runs before the stop, and an unconnected host has no judge

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: one pass, then the stop."""
        kit = Kit( tmp_path )
        assert kit.host.get_turn_end_judge( "x" ) is None
        await kit.host.run_turn_end_pass( asyncio.Event() )
        store = Store()
        connect_host( kit, store, MovedClock( time.time() ) )
        stop, passes = asyncio.Event(), []
        async def judge_once():
            """Ensures: counts the pass and stops."""
            passes.append( 1 )
            stop.set()
        kit.host.judge_sessionless_personas = judge_once
        await asyncio.wait_for( kit.host.run_turn_end_pass( stop ), 5 )
        assert passes == [ 1 ]
    run( go() )


def test_s3_the_hold_routes( tmp_path ):
    """
    Verify the hold routes' answers to the persona, others and the operator.

    Ensures:
        - 200 with the row's `hold`, covering the rows owed at declaration, one `turn_end.hold`
        - 403 `not_your_persona`, 404 `persona_not_found`, 409 `persona_closed`, 422 `invalid_value`
        - DELETE lifts it with one `turn_end.release`

    Raises:
        - AssertionError when an answer differs
    """
    async def go():
        """Ensures: each answer once."""
        harness = ApiHarness( tmp_path )
        store   = Store( [ ROW_A ] )
        harness.services.read_owed_rows = store.read
        persona_id = PERSONA_ID
        harness.add_row( persona_id, voice_persona="maria" )
        path = f"/personas/{persona_id}/hold"
        async with harness.client( {} ) as client:
            reply = await client.post( path, json={ "reason": "waiting", "ttl_seconds": 99999 }, headers=PERSONA( persona_id ) )
            assert reply.status_code == 200, reply.text
            hold = reply.json()
            assert hold[ "covers" ] == [ [ "task", "t1" ] ] and hold[ "by" ] == "persona" and hold[ "awaiting" ] == "none"
            assert harness.registry.get_row( persona_id ).hold == hold and hold[ "until" ] - time.time() <= 14400
            assert ( await client.post( path, json={ "reason": "x" }, headers=OPERATOR ) ).json()[ "error" ][ "code" ] == "not_your_persona"
            assert ( await client.post( path, json={ "reason": "x" }, headers=PERSONA( "ffffffff" ) ) ).status_code == 403
            assert ( await client.post( "/personas/ffffffff/hold", json={ "reason": "x" }, headers=PERSONA( "ffffffff" ) ) ).status_code == 404
            for body in ( { "reason": " " }, { "reason": "x", "ttl_seconds": 0 }, { "reason": "x", "covers": [ [ "ticket", "a" ] ] } ):
                assert ( await client.post( path, json=body, headers=PERSONA( persona_id ) ) ).status_code == 422, body
            assert ( await client.delete( path, headers=PERSONA( persona_id ) ) ).status_code == 200
            assert harness.registry.get_row( persona_id ).hold is None
            operators = { "reason": "interrupted by the operator", "until": time.time() + 900, "by": "operator", "awaiting": "none", "covers": "all" }
            harness.registry.update_row( persona_id, { "hold": operators } )
            assert ( await client.delete( path, headers=PERSONA( persona_id ) ) ).json()[ "error" ][ "code" ] == "operator_only"
            assert harness.registry.get_row( persona_id ).hold == operators
            assert ( await client.delete( path, headers=OPERATOR ) ).status_code == 200 and harness.registry.get_row( persona_id ).hold is None
            assert ( await client.post( path, json={ "reason": "waiting" }, headers=PERSONA( persona_id ) ) ).status_code == 200
            assert ( await client.delete( path, headers=OPERATOR ) ).status_code == 200 and harness.registry.get_row( persona_id ).hold is None
            harness.registry.update_row( persona_id, { "state": "closed" } )
            assert ( await client.post( path, json={ "reason": "x" }, headers=PERSONA( persona_id ) ) ).status_code == 409
        assert [ kind for _, kind, _ in harness.persona_records ] == [ "turn_end.hold", "turn_end.release", "turn_end.release", "turn_end.hold", "turn_end.release" ]
    run( go() )


def test_a_persona_cannot_declare_a_hold_over_the_operators_and_so_cannot_delete_it( tmp_path ):
    """
    Verify a persona can neither declare over nor lift a standing operator's hold.

    Ensures:
        - both calls are 403 `operator_only`, the row's `hold` is unchanged and nothing is recorded
        - a lapsed operator's hold no longer refuses the declaration

    Raises:
        - AssertionError when an answer differs
    """
    async def go():
        """Ensures: the two calls, then the lapsed hold."""
        harness = ApiHarness( tmp_path )
        harness.services.read_owed_rows = Store( [ ROW_A ] ).read
        harness.add_row( PERSONA_ID, voice_persona="maria" )
        path      = f"/personas/{PERSONA_ID}/hold"
        operators = { "reason": "interrupted by the operator", "until": time.time() + 900, "by": "operator", "awaiting": "none", "covers": "all" }
        harness.registry.update_row( PERSONA_ID, { "hold": operators } )
        async with harness.client( {} ) as client:
            declared = await client.post( path, json={ "reason": "waiting" }, headers=PERSONA( PERSONA_ID ) )
            assert ( declared.status_code, declared.json()[ "error" ][ "code" ] ) == ( 403, "operator_only" )
            assert "operator's hold" in declared.json()[ "error" ][ "message" ]
            released = await client.delete( path, headers=PERSONA( PERSONA_ID ) )
            assert released.json()[ "error" ][ "code" ] == "operator_only"
            assert harness.registry.get_row( PERSONA_ID ).hold == operators and harness.persona_records == []
            harness.registry.update_row( PERSONA_ID, { "hold": { **operators, "until": time.time() - 1 } } )
            assert ( await client.post( path, json={ "reason": "waiting" }, headers=PERSONA( PERSONA_ID ) ) ).status_code == 200
    run( go() )


def test_the_release_of_a_hold_who_may_lift_which():
    """
    Verify `require_release_caller`: the persona its own hold, the operator either.

    Ensures:
        - each admitted pair returns None and each other raises its code

    Raises:
        - AssertionError when it does not
    """
    own, operators = { "by": "persona" }, { "by": "operator" }
    persona, other, operator = Caller( "persona", "a", "witnessed" ), Caller( "persona", "b", "witnessed" ), Caller( "operator", "cli", "declared" )
    for caller, hold in ( ( persona, own ), ( persona, None ), ( operator, own ), ( operator, operators ) ):
        require_release_caller( caller, "a", hold )
    for caller, hold, code in ( ( other, own, "not_your_persona" ), ( persona, operators, "operator_only" ) ):
        with pytest.raises( KernelError ) as refused:
            require_release_caller( caller, "a", hold )
        assert refused.value.code == code


async def start_owed_persona_with_no_engine( tmp_path ):
    """
    Start a kit persona on a live session whose engine has left, idle with an empty queue.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - returns ( kit, persona_id, store, clock ): the session is idle with no process, and the persona now owes a row
    """
    kit, store, clock = Kit( tmp_path ), Store(), MovedClock( time.time() )
    connect_host( kit, store, clock )
    async with kit.client() as client:
        persona_id = await kit.spawn( client )
        await kit.finish()
    session = kit.host.sessions[ persona_id ]
    await wait_until( lambda: session.state == SessionState.idle )
    session.process.kill()
    await wait_until( lambda: session.process is None and session.state == SessionState.idle )
    store.rows = [ ROW_A ]
    return kit, persona_id, store, clock


def count_records( kit, persona_id, kind ):
    """
    Count a persona's records of one kind.

    Ensures:
        - returns how many records of the kind its log holds
    """
    return len( [ record for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == kind ] )


def test_a_live_sessions_poke_that_wakes_an_engine_records_its_process( tmp_path ):
    """
    Verify a live session's poke is delivered as any message is, its process recorded.

    Ensures:
        - after the watch pokes a session with no engine, the row's `process_id` is the new engine's

    Raises:
        - AssertionError when the row still names the engine that left
    """
    async def go():
        """
        Run one tick on a session whose engine left.

        Ensures:
            - the poke starts an engine and the row holds its pid
        """
        kit, persona_id, _, clock = await start_owed_persona_with_no_engine( tmp_path )
        session = kit.host.sessions[ persona_id ]
        clock.now += 600
        await wait_until( lambda: count_records( kit, persona_id, "turn_end.poke" ) == 1 )
        assert kit.registry.get_row( persona_id ).process_id == session.process.pid
        await kit.stop_all()
    run( go() )


def test_a_poke_and_a_message_at_once_start_one_engine( tmp_path ):
    """
    Verify a poke and a message arriving together are serialized by the wake lock.

    Ensures:
        - one new `session.spawned`, not two, and no poke counted when the message took the lock first

    Raises:
        - AssertionError when two engines are started
    """
    async def go():
        """
        Judge and deliver together on a session whose engine left.

        Ensures:
            - exactly one engine is started
        """
        kit, persona_id, _, _ = await start_owed_persona_with_no_engine( tmp_path )
        session = kit.host.sessions[ persona_id ]
        before  = count_records( kit, persona_id, "session.spawned" )
        row     = kit.registry.get_row( persona_id )
        await asyncio.gather( kit.host.deliver( row, build_message( persona_id, "news", 9 ) ), session.judge_turn_end() )
        await wait_until( lambda: session.state == SessionState.idle )
        assert count_records( kit, persona_id, "session.spawned" ) == before + 1
        await kit.stop_all()
    run( go() )


def test_a_dropped_poke_counts_for_nothing_and_is_judged_again( tmp_path ):
    """
    Verify a poke the sender drops leaves the tick's cap unspent and writes no record.

    Ensures:
        - no `turn_end.poke`, the episode count unchanged, the recheck due at once

    Raises:
        - AssertionError when the dropped poke is counted
    """
    async def go():
        """
        Judge once with a sender that drops.

        Ensures:
            - nothing is counted
        """
        kit = Connected( tmp_path, rows=[ ROW_A ] )
        async def drop( message ):
            """Ensures: returns False."""
            return False
        kit.session.collaborators.send_poke = drop
        await kit.session.judge_turn_end()
        assert kit.read_records( "turn_end.poke" ) == [] and kit.row.pokes_this_episode == 0 and kit.judge.pokes_this_tick == 0
        assert kit.judge.is_recheck_due()
    run( go() )
