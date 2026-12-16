"""
The quota block and the sign-in hold connected to the session and the host.

Every engine is the scripted one and the engine account a real `EngineAccount` behind a stand-in monitor. Nothing reaches a network or the test VM.
"""
import asyncio
import dataclasses
import time
import types

import pytest

from uhw_kernel.engine_account import EngineAccount
from uhw_kernel.engines.jetski_family import parse_frame
from uhw_kernel.events import SessionState
from uhw_kernel.kernel_service import apply_start_plan
from uhw_kernel.tests.test_engine_crash import build_message, read_envelopes, read_persona_records
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_session import wait_until
from uhw_kernel.tests.test_turn_end_connected import MovedClock, Store, connect_host


def run( coroutine ):
    """Ensures: the coroutine run to completion, its result returned."""
    return asyncio.run( coroutine )


def connect_quota( kit, login="ok", reserve_mode="observe" ):
    """
    Give the kit's host a monitored engine account.

    Ensures:
        - returns the account; `kit.host` builds its quota keeper from it on first use
    """
    account = EngineAccount( login=login )
    monitor = types.SimpleNamespace( account=account, host_name="testhost", meter_seconds=300, list_held_personas=None,
                                     poll=lambda: account.login == "ok",
                                     build_status=lambda overage: { "login": account.login, "buckets": [], "blocked_until": dict( account.blocked_until ), "overage": overage } )
    kit.host.state.monitor          = monitor
    kit.host.state.account_settings = types.SimpleNamespace( pool_names={}, timings=types.SimpleNamespace( reopen_card_min_minutes=15, meter_max_age_seconds=900 ) )
    kit.host.state.admission_reader.configuration.quota = types.SimpleNamespace( spawn_floor=0.05, reserve=0.2, reserved_roles=( "chief_of_staff", ), reserve_mode=reserve_mode )
    return account


def build_kinds( kit, persona_id ):
    """Ensures: the kinds of the persona's records, oldest first."""
    return [ record[ "kind" ] for record in read_persona_records( kit, persona_id ) ]


async def start_blocked_persona( tmp_path ):
    """
    Spawn a persona and give it a message its engine answers with an exhausted quota.

    Ensures:
        - returns ( kit, persona_id, account, clock ) once the row is `quota_blocked` and no engine runs
    """
    kit, clock = Kit( tmp_path ), MovedClock( time.time() )
    account = connect_quota( kit )
    connect_host( kit, Store(), clock )
    async with kit.client() as client:
        persona_id = await kit.spawn( client )
        await kit.finish()
    session = kit.host.sessions[ persona_id ]
    await wait_until( lambda: session.state == SessionState.idle )
    await session.deliver( build_message( persona_id, "please port the gate quota-error", 1 ) )
    await wait_until( lambda: kit.registry.get_row( persona_id ).state == "quota_blocked" and session.process is None )
    return kit, persona_id, account, clock


def test_t1_an_exhausted_quota_blocks_the_persona_keeps_its_message_and_counts_no_crash( tmp_path ):
    """
    Verify the row, the records and the one card after a turn meets the quota.

    Ensures:
        - the row is `quota_blocked` until the stated reset, with the stopped message and no process
        - one card names the token buffet; no crash and no reply of the error is recorded

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: one blocked turn."""
        kit, persona_id, account, clock = await start_blocked_persona( tmp_path )
        row = kit.registry.get_row( persona_id )
        assert row.state == "quota_blocked" and row.process_id is None and row.crash_looping is False
        assert 147 * 3600 < row.blocked_until - time.time() < 150 * 3600
        assert "please port the gate" in row.interrupted_block[ "text" ] and row.interrupted_block[ "reason" ] == "quota"
        kinds = build_kinds( kit, persona_id )
        assert "session.crashed" not in kinds and "session.respawn" not in kinds and "voice.posted" not in kinds
        assert "engine.quota_exhausted" in [ kind for kind, _ in kit.records ]
        assert [ card for card in kit.cards if "token buffet" in card[ "message" ] ] and len( kit.cards ) == 1
        await kit.stop_all()
    run( go() )


def test_t7_a_message_during_the_block_is_not_written_and_the_reset_reopens_the_turn( tmp_path ):
    """
    Verify a block writes nothing and the reset writes the `quota restored` line first.

    Ensures:
        - a message delivered during the block launches no engine, and the persona is not poked
        - after the reset the row is idle with no blocked fields and the envelope opens with the kernel's line, then the stopped message

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: a block, a message, a pass, the reset, a pass."""
        kit, persona_id, account, clock = await start_blocked_persona( tmp_path )
        session  = kit.host.sessions[ persona_id ]
        launches = kit.launches
        await session.deliver( build_message( persona_id, "and the log", 2 ) )
        await kit.host.run_quota_pass()
        await kit.host.judge_sessionless_personas()
        await session.judge_turn_end()
        assert kit.launches == launches and len( read_envelopes( kit, persona_id ) ) == 1
        assert "turn_end.poke" not in build_kinds( kit, persona_id )
        clock.now = kit.registry.get_row( persona_id ).blocked_until + 1
        await kit.host.run_quota_pass()
        await wait_until( lambda: len( read_envelopes( kit, persona_id ) ) == 2 )
        envelope = read_envelopes( kit, persona_id )[ -1 ]
        assert envelope.index( "quota restored]" ) < envelope.index( "please port the gate" ) < envelope.index( "and the log" ), envelope
        row = kit.registry.get_row( persona_id )
        assert row.blocked_pool is None and row.blocked_until is None and row.state != "quota_blocked"
        assert "engine.pool_reopened" in [ kind for kind, _ in kit.records ]
        assert [ card for card in kit.cards if "has refilled" in card[ "message" ] ]
        await kit.stop_all()
    run( go() )


def test_t7_a_restart_during_the_block_keeps_it_and_the_pass_lifts_it_with_no_message( tmp_path ):
    """
    Verify a kernel started again holds the block and lifts it at its time.

    Ensures:
        - the second host's pass leaves the row blocked before the reset and reopens the turn after it

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: block, stop, start, two passes."""
        first, persona_id, account, clock = await start_blocked_persona( tmp_path )
        second = Kit( tmp_path )
        second.registry.load()
        apply_start_plan( second.registry, second.store )
        account = connect_quota( second )
        connect_host( second, Store(), clock )
        await second.host.run_quota_pass()
        assert second.registry.get_row( persona_id ).state == "quota_blocked" and second.launches == 0
        assert account.blocked_until
        await second.host.deliver( second.registry.get_row( persona_id ), build_message( persona_id, "still there", 2 ) )
        assert second.launches == 0 and second.registry.get_row( persona_id ).state == "quota_blocked"
        clock.now = second.registry.get_row( persona_id ).blocked_until + 1
        await second.host.run_quota_pass()
        await wait_until( lambda: any( "quota restored" in envelope for envelope in read_envelopes( second, persona_id ) ) )
        assert second.registry.get_row( persona_id ).blocked_pool is None
        await second.stop_all()
    run( go() )


def test_t7_the_reopened_card_is_suppressed_for_a_short_block( tmp_path ):
    """
    Verify the card of a reopened pool on each side of 15 minutes.

    Ensures:
        - a block of 14 minutes posts no reopened card and one of 15 does

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: two episodes by hand."""
        for minutes, cards in ( ( 14, 0 ), ( 15, 1 ) ):
            kit, clock = Kit( tmp_path ), MovedClock( time.time() )
            account = connect_quota( kit )
            kit.host.clock = clock
            keeper = kit.host.get_quota_keeper()
            account.note_exhaustion( "p", minutes * 60, clock.now )
            keeper.episodes[ "p" ] = { "since": clock.now, "waiting": 1 }
            clock.now += minutes * 60
            keeper.reopen_due_pools()
            assert len( [ card for card in kit.cards if "has refilled" in card[ "message" ] ] ) == cards, minutes
    run( go() )


def test_t5_the_second_bare_429_in_a_row_is_recorded_once_and_blocks_nothing( tmp_path ):
    """
    Verify two bare 429s raise `engine.refused_429_repeat` and hold nothing.

    Ensures:
        - one record after the second, none after the first; the persona stays unheld

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: two turns."""
        kit = Kit( tmp_path )
        connect_quota( kit )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        session = kit.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle )
        for number, expected in ( ( 1, 0 ), ( 2, 1 ) ):
            await session.deliver( build_message( persona_id, "try bare-429", number ) )
            await wait_until( lambda: session.state == SessionState.idle and not session.in_flight and not session.is_waiting_after_error() )
            assert build_kinds( kit, persona_id ).count( "engine.refused_429_repeat" ) == expected, number
        assert session.hold_cause is None and kit.registry.get_row( persona_id ).blocked_pool is None
        await kit.stop_all()
    run( go() )


def test_t8_a_lapsed_sign_in_holds_the_persona_until_the_meter_reads_good( tmp_path ):
    """
    Verify a turn not written for a lapsed sign-in, the hold, and its lift.

    Ensures:
        - the row is `login_held` and no message is written; once the account reads ok the pass writes the `sign-in restored` line

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: lapse, message, pass, restore, pass."""
        kit = Kit( tmp_path )
        account = connect_quota( kit )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        session = kit.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle )
        written = len( read_envelopes( kit, persona_id ) )
        account.login = "lapsed"
        await session.deliver( build_message( persona_id, "are you there", 1 ) )
        await wait_until( lambda: kit.registry.get_row( persona_id ).state == "login_held" and session.process is None )
        await kit.host.run_quota_pass()
        assert kit.registry.get_row( persona_id ).state == "login_held" and len( read_envelopes( kit, persona_id ) ) == written
        account.login = "ok"
        await kit.host.run_quota_pass()
        await wait_until( lambda: len( read_envelopes( kit, persona_id ) ) == written + 1 )
        envelope = read_envelopes( kit, persona_id )[ -1 ]
        assert envelope.index( "sign-in restored]" ) < envelope.index( "are you there" ), envelope
        await kit.stop_all()
    run( go() )


def test_t6_the_reserve_records_under_observe_and_keeps_the_message_under_enforce( tmp_path ):
    """
    Verify the reserve in both modes for an implementer and a reserved role.

    Ensures:
        - `observe` writes the turn and records `would_defer`; `enforce` keeps it queued until the meter shows allowance

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: both modes by the keeper's gate."""
        kit = Kit( tmp_path )
        account = connect_quota( kit )
        keeper  = kit.host.get_quota_keeper()
        keeper.account.pool_by_model = { "m": "p" }
        account.buckets    = [ types.SimpleNamespace( pool="p", window="5h", remaining_fraction=0.1, reset_time=None ) ]
        account.sampled_at = time.time()
        assert keeper.gate( "implementer", "m" )[ 0 ] == "would_defer"
        assert keeper.gate( "chief_of_staff", "m" ) == ( "start", "reserved_role" )
        kit.host.state.admission_reader.configuration.quota.reserve_mode = "enforce"
        assert keeper.gate( "implementer", "m" ) == ( "defer", "reserve" )
    run( go() )


def test_t1_a_quota_met_mid_turn_interrupts_the_engine_and_launches_nothing( tmp_path ):
    """
    Verify an error read while the engine is in its turn cuts it with no relaunch.

    Ensures:
        - `session.interrupt` names the cause `quota_exhausted`, the exit is recorded, no `session.respawn` follows
        - the row is `quota_blocked` with no process and the launch count is unchanged

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: one held tool call, then the error's text."""
        kit = Kit( tmp_path )
        connect_quota( kit )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        session = kit.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle )
        await session.deliver( build_message( persona_id, "run it hold-tool", 1 ) )
        await wait_until( lambda: session.has_open_call() )
        launches = kit.launches
        await session.read_engine_error( "RESOURCE_EXHAUSTED (code 429): Individual quota reached. Resets in 148h49m28s." )
        await wait_until( lambda: kit.registry.get_row( persona_id ).state == "quota_blocked" and session.process is None )
        records = read_persona_records( kit, persona_id )
        assert [ record[ "data" ][ "cause" ] for record in records if record[ "kind" ] == "session.interrupt" ] == [ "quota_exhausted" ]
        kinds = [ record[ "kind" ] for record in records ]
        assert "session.interrupt_exit" in kinds and "session.respawn" not in kinds and "session.crashed" not in kinds
        assert kit.launches == launches
        await kit.stop_all()
    run( go() )


def test_t1_an_error_step_with_text_is_an_error_event_and_one_without_is_not():
    """
    Verify the adapter yields an `error` event for an error step that carries text.

    Ensures:
        - the text is the event's; a step with no text yields no error event

    Raises:
        - AssertionError when one differs
    """
    frame = lambda **fields: { "event": "step_update", "step_update": { "step_type": "error_message", **fields } }
    assert [ ( event.kind, event.text ) for event in parse_frame( frame( text_delta="quota reached" ) ) if event.kind == "error" ] == [ ( "error", "quota reached" ) ]
    assert [ event for event in parse_frame( frame() ) if event.kind == "error" ] == []


def test_t6_an_implementers_turn_under_the_reserve_in_a_session( tmp_path ):
    """
    Verify a session writes the turn under `observe` and keeps it under `enforce`.

    Ensures:
        - `observe` records `session.turn_deferred { would_defer: true }` and writes the turn
        - `enforce` writes nothing until the pass finds the clock above the reserve

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: one turn in each mode."""
        kit = Kit( tmp_path )
        account = connect_quota( kit )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        session = kit.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle )
        session.identity = dataclasses.replace( session.identity, role="implementer" )
        bucket = types.SimpleNamespace( pool="p", window="5h", remaining_fraction=0.1, reset_time=None )
        account.pool_by_model, account.buckets = { session.identity.model_requested: "p" }, [ bucket ]
        await session.deliver( build_message( persona_id, "first", 1 ) )
        await wait_until( lambda: session.state == SessionState.idle and not session.in_flight )
        deferred = lambda: [ record[ "data" ][ "would_defer" ] for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.turn_deferred" ]
        assert len( read_envelopes( kit, persona_id ) ) == 1 and deferred() == [ True ]
        kit.host.state.admission_reader.configuration.quota.reserve_mode = "enforce"
        await session.deliver( build_message( persona_id, "second", 2 ) )
        await kit.host.run_quota_pass()
        assert len( read_envelopes( kit, persona_id ) ) == 1 and deferred() == [ True, False ]
        bucket.remaining_fraction = 0.9
        await kit.host.run_quota_pass()
        await wait_until( lambda: len( read_envelopes( kit, persona_id ) ) == 2 )
        await kit.stop_all()
    run( go() )


async def start_persona_whose_engine_leaves_after_an_error( tmp_path ):
    """
    Spawn a persona on an engine that leaves by itself shortly after an error result.

    Ensures:
        - returns ( kit, persona_id, session ) with the session idle
    """
    kit = Kit( tmp_path, engine_environment={ "SCRIPT_EXIT_AFTER_ERROR": "0.5" } )
    connect_quota( kit )
    async with kit.client() as client:
        persona_id = await kit.spawn( client )
        await kit.finish()
    session = kit.host.sessions[ persona_id ]
    await wait_until( lambda: session.state == SessionState.idle )
    return kit, persona_id, session


def test_t1_an_engine_that_leaves_after_an_error_leaves_no_process_on_the_row( tmp_path ):
    """
    Verify the error exit leaves the row idle with no process and is no crash.

    Ensures:
        - the row's `process_id` is None and no `session.crashed` is written

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: one failed turn and the engine's exit."""
        kit, persona_id, session = await start_persona_whose_engine_leaves_after_an_error( tmp_path )
        await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, "try bare-429", 1 ) )
        await wait_until( lambda: session.exited and session.process is None and not session.is_waiting_after_error() )
        row = kit.registry.get_row( persona_id )
        assert row.state == "idle" and row.process_id is None
        assert "session.crashed" not in build_kinds( kit, persona_id )
        await kit.stop_all()
    run( go() )


@pytest.mark.parametrize( "second_after_the_exit", [ False, True ] )
def test_t1_the_turn_after_an_error_exit_launches_one_engine_and_records_it( tmp_path, second_after_the_exit ):
    """
    Verify a message queued through an error exit launches once, through the host.

    Ensures:
        - one launch, also with a second delivery at the exit; the row holds the live engine's process id

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: a failed turn, a queued message, the exit."""
        kit, persona_id, session = await start_persona_whose_engine_leaves_after_an_error( tmp_path )
        row = kit.registry.get_row( persona_id )
        await kit.host.deliver( row, build_message( persona_id, "try bare-429", 1 ) )
        await wait_until( session.is_waiting_after_error )
        first, launches = session.process, kit.launches
        await kit.host.deliver( row, build_message( persona_id, "and then this", 2 ) )
        if second_after_the_exit:
            await wait_until( lambda: session.exited )
            await kit.host.deliver( row, build_message( persona_id, "and this too", 3 ) )
        await wait_until( lambda: session.process not in ( None, first ) and not session.is_waiting_after_error() )
        await asyncio.sleep( 0.5 )
        assert kit.launches == launches + 1
        assert kit.registry.get_row( persona_id ).process_id == session.process.pid
        await kit.stop_all()
    run( go() )


def test_t3_a_stopped_message_that_travelled_in_a_crash_block_is_kept( tmp_path ):
    """
    Verify a turn answering a crash block keeps that block's message through a quota block.

    Ensures:
        - the row's `interrupted_block` holds the cut message's text

    Raises:
        - AssertionError when it does not
    """
    async def go():
        """Ensures: one turn of a crash block that meets the quota."""
        kit = Kit( tmp_path )
        connect_quota( kit )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        session = kit.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle )
        session.requeue_crash_block( "[kernel 10:00:00 crashed]\nquota-error please port the gate", "[voice]\nplease port the gate" )
        await session.write_next_turn()
        await wait_until( lambda: kit.registry.get_row( persona_id ).state == "quota_blocked" and session.process is None )
        assert kit.registry.get_row( persona_id ).interrupted_block[ "text" ] == "[voice]\nplease port the gate"
        await kit.stop_all()
    run( go() )


def test_t7_a_held_persona_is_not_re_spun( tmp_path ):
    """
    Verify both doors of a re-spin launch nothing for a held persona.

    Ensures:
        - the route answers `respawn_blocked`; the host's re-spin records its deferral
        - the row stays blocked with its message, and no engine is launched

    Raises:
        - AssertionError when one differs
    """
    async def go():
        """Ensures: the route, then the host's function."""
        kit, persona_id, account, clock = await start_blocked_persona( tmp_path )
        launches = kit.launches
        async with kit.client() as client:
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await kit.finish()
        assert reply.json()[ "error" ][ "code" ] == "respawn_blocked", reply.text
        await kit.host.begin_respin( kit.registry.get_row( persona_id ), "pressure" )
        row = kit.registry.get_row( persona_id )
        assert kit.launches == launches and row.state == "quota_blocked" and row.interrupted_block[ "text" ]
        assert [ data[ "reason" ] for kind, data in kit.records if kind == "session.resume_deferred" ] == [ "respin_while_held" ]
        await kit.stop_all()
    run( go() )
