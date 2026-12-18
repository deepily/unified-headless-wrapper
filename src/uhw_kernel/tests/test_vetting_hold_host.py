"""
Tests of a persona held for vetting, through the host.

Section AA of the vetting plan (AA1 to AA3, AA5 to AA7, and the lines H2 and H3 carried from section Z).
It covers the lift, the message route and the dismissal's wait.
A persona is made by a whole spawn, stopped for the kernel, and woken by a message: the stored entry then decides the launch.
The trial is the counted stand-in of `test_vetting_host.py`; the engine is the scripted one.
"""
import asyncio
import os
from dataclasses import replace
from pathlib import Path

import pytest

from uhw_kernel import kernel_clock, vetting
from uhw_kernel.events import InboundMessage
from uhw_kernel.tests.fakes.program_support import read_program_key, replace_program
from uhw_kernel.tests.test_persona_host import wait_until
from uhw_kernel.tests.test_vetting_host import PASS, Vetted
from uhw_kernel.tests.test_vetting_timing import START, FakeClock

FAILED, UNFINISHED = vetting.ENGINE_VETTING_FAILED, vetting.ENGINE_VETTING_UNFINISHED
NO_VERDICT         = vetting.TrialOutcome( None, "time_limit" )


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


def entry_of( vetted, verdict ):
    """Return a judged entry for the installed program file."""
    return { "verdict": verdict, **( { "cause": "hook_silent", "detail": "the gate was not asked" } if verdict == "refused" else {} ), **read_program_key( vetted.programs, "agy" ) }


async def make_stopped( vetted, client ):
    """Spawn a persona (its version passes), stop it for the kernel, and return its id."""
    persona_id = await vetted.kit.spawn( client )
    await vetted.kit.finish()
    await vetted.kit.host.stop_for_kernel( vetted.kit.registry.get_row( persona_id ), 1, 1 )
    return persona_id


async def send( vetted, client, persona_id, text ):
    """Send an operator message, wait for its delivery, and return the reply's body."""
    reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": text, "channel": "operator" } )
    assert reply.status_code == 200, reply.text
    await vetted.kit.finish()
    return reply.json()


async def hold( vetted, client, persona_id, word, text="kept" ):
    """Hold a stopped persona under `word` by sending it a message, and return the session."""
    if word == FAILED: vetted.write_entry( entry_of( vetted, "refused" ) )
    else:
        os.remove( vetted.path )
        vetted.outcome = NO_VERDICT
    await send( vetted, client, persona_id, text )
    session = vetted.kit.host.sessions[ persona_id ]
    assert session.launch_blocked == { word } and session.process is None
    return session


def report_version( vetted, version ):
    """Make the host's `--version` read answer `version`."""
    async def read( engine ):
        """Answer the version the test set."""
        vetted.kit.versions_read.append( engine )
        return version
    vetted.kit.host.read_version = read


# ---- AA2, AA3: the lift ----

def test_one_lift_frees_a_persona_held_for_each_word_and_starts_no_second_trial( tmp_path, monkeypatch ):
    """
    Two personas of one engine, one held as failed and one as unfinished.

    A pass stored for the version, one `lift_vetting_holds`: both start for the message they kept, and no trial runs.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            first, second = await make_stopped( vetted, client ), await make_stopped( vetted, client )
            held_first  = await hold( vetted, client, first, FAILED )
            held_second = await hold( vetted, client, second, UNFINISHED )
            trials, launches = len( vetted.trials ), vetted.kit.launches
            vetted.write_entry( entry_of( vetted, "passed" ) )
            assert await vetted.kit.host.lift_vetting_holds( "agy" ) == 2
            assert vetted.kit.launches - launches == 2 and len( vetted.trials ) == trials
            for session in ( held_first, held_second ): assert not session.launch_blocked and session.process is not None
            await wait_until( lambda: held_first.turn_id == 1 and held_second.turn_id == 1 )
            await vetted.kit.stop_all()
    run( go() )


def test_a_pass_of_a_changed_file_lifts_every_hold_of_the_engine( tmp_path, monkeypatch ):
    """
    A persona held as failed is lifted when a new version passes at another's message.

    The new version's trial is the only trial run, and the lift starts the engine through the stored pass.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            first, second = await make_stopped( vetted, client ), await make_stopped( vetted, client )
            held_first  = await hold( vetted, client, first, FAILED )
            held_second = await hold( vetted, client, second, UNFINISHED )
            vetted.outcome = PASS
            replace_program( vetted.programs, "agy", "2.0-new", 3_000_000 )
            report_version( vetted, "2.0-new" )
            trials = len( vetted.trials )
            await send( vetted, client, second, "after the update" )
            await asyncio.gather( *vetted.kit.host.trial_tasks )
            assert vetted.trials[ trials: ] == [ ( "agy", "2.0-new" ) ]
            for session in ( held_first, held_second ): assert not session.launch_blocked and session.process is not None
            await vetted.kit.stop_all()
    run( go() )


def test_a_refusal_lifts_no_hold( tmp_path, monkeypatch ):
    """A trial that refuses a new version leaves the other held persona held."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            first, second = await make_stopped( vetted, client ), await make_stopped( vetted, client )
            held_first  = await hold( vetted, client, first, FAILED )
            await hold( vetted, client, second, UNFINISHED )
            vetted.outcome = vetting.TrialOutcome( vetting.REFUSED, "hook_silent", "the gate was not asked" )
            replace_program( vetted.programs, "agy", "2.0-new", 3_000_000 )
            report_version( vetted, "2.0-new" )
            await send( vetted, client, second, "after the update" )
            await asyncio.gather( *vetted.kit.host.trial_tasks )
            assert held_first.launch_blocked == { FAILED } and held_first.process is None
            assert vetted.kit.host.sessions[ second ].launch_blocked == { FAILED }
    run( go() )


def test_a_delivery_and_a_lift_arriving_together_start_one_engine( tmp_path, monkeypatch ):
    """The wake lock serializes a lift and a delivery: the lift starts the one engine."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            session    = await hold( vetted, client, persona_id, UNFINISHED )
            vetted.write_entry( entry_of( vetted, "passed" ) )
            launches = vetted.kit.launches
            row      = vetted.kit.registry.get_row( persona_id )
            now      = vetted.kit.services.clock.time()
            await asyncio.gather( vetted.kit.host.lift_vetting_holds( "agy" ), vetted.kit.host.deliver( row, InboundMessage( persona_id, "m2", "voice", "operator", "second", False, now ) ) )
            assert vetted.kit.launches - launches == 1 and session.process is not None and not session.launch_blocked
            await vetted.kit.stop_all()
    run( go() )


def test_a_lift_queued_and_then_a_kernel_stop_starts_no_engine( tmp_path, monkeypatch ):
    """A lift waiting at a kernel stop is cancelled with the trials, and the persona stays held."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            session    = await hold( vetted, client, persona_id, UNFINISHED )
            vetted.write_entry( entry_of( vetted, "passed" ) )
            launches = vetted.kit.launches
            async with vetted.kit.host.get_wake_lock( persona_id ):
                vetted.kit.host.start_lift( "agy" )
                await asyncio.sleep( 0.05 )
                stopping = asyncio.ensure_future( vetted.kit.host.cancel_trials() )
                await asyncio.sleep( 0.05 )
            await stopping
            assert vetted.kit.launches == launches and session.launch_blocked == { UNFINISHED } and session.process is None
    run( go() )


def test_a_lift_queued_and_then_a_dismissal_starts_no_engine( tmp_path, monkeypatch ):
    """A dismissal that took the wake lock first leaves the lift behind it nothing to start."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            await hold( vetted, client, persona_id, UNFINISHED )
            vetted.write_entry( entry_of( vetted, "passed" ) )
            launches = vetted.kit.launches
            async with vetted.kit.host.get_wake_lock( persona_id ):
                dismissal = asyncio.ensure_future( vetted.kit.host.begin_dismissal( vetted.kit.registry.get_row( persona_id ) ) )
                await asyncio.sleep( 0.05 )
                vetted.kit.host.start_lift( "agy" )
                await asyncio.sleep( 0.05 )
            await dismissal
            await asyncio.gather( *vetted.kit.host.trial_tasks )
            assert vetted.kit.launches == launches and persona_id not in vetted.kit.host.sessions
            assert vetted.kit.registry.get_row( persona_id ).state == "closed"
    run( go() )


def test_a_lift_whose_check_finds_a_refusal_stored_since_starts_no_engine( tmp_path, monkeypatch ):
    """The lift's launch asks the check again: a refusal stored since holds the persona again."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            session    = await hold( vetted, client, persona_id, UNFINISHED )
            vetted.write_entry( entry_of( vetted, "refused" ) )
            launches = vetted.kit.launches
            await vetted.kit.host.lift_vetting_holds( "agy" )
            assert vetted.kit.launches == launches and session.launch_blocked == { FAILED } and session.process is None
    run( go() )


# ---- AA2, AA6: a restart, a re-spin, the kept message ----

def test_a_hold_does_not_outlast_a_restart_and_the_launch_is_refused_again_from_the_entry( tmp_path, monkeypatch ):
    """A kernel stop drops the session; the next message rebuilds the hold from the entry."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            await hold( vetted, client, persona_id, FAILED )
            trials = len( vetted.trials )
            await vetted.kit.host.stop_for_kernel( vetted.kit.registry.get_row( persona_id ), 1, 1 )
            assert persona_id not in vetted.kit.host.sessions
            await send( vetted, client, persona_id, "after the restart" )
            session = vetted.kit.host.sessions[ persona_id ]
            assert session.launch_blocked == { FAILED } and len( vetted.trials ) == trials
            assert [ message.text for message in session.collaborators.inbox.queue ][ -1: ] == [ "after the restart" ]       # the `restarted` block stands before it
    run( go() )


@pytest.mark.parametrize( "word", [ FAILED, UNFINISHED ] )
def test_a_respin_keeps_the_held_message_and_a_refusal_stays_held( tmp_path, monkeypatch, word ):
    """
    An operator's re-spin of a persona held under either word keeps its queue.

    The persona stays held while the stored refusal stands, or the trial ends with no verdict, for the installed version.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            await hold( vetted, client, persona_id, word )
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            assert reply.status_code == 202, reply.text
            await vetted.kit.finish()
            session = vetted.kit.host.sessions[ persona_id ]
            assert session.launch_blocked == { word } and session.process is None
            assert [ message.text for message in session.collaborators.inbox.queue ][ -1: ] == [ "kept" ]       # the `restarted` block may stand before it
    run( go() )


def test_under_trust_at_a_restart_a_stored_refusal_refuses_nothing_and_no_trial_runs( tmp_path, monkeypatch ):
    """A persona held on a refused version starts when the kernel is restarted under `trust`."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            await hold( vetted, client, persona_id, FAILED )
            await vetted.kit.host.stop_for_kernel( vetted.kit.registry.get_row( persona_id ), 1, 1 )
            vetted.kit.host.session_settings = replace( vetted.kit.host.session_settings, engine_update_policy="trust" )
            trials = len( vetted.trials )
            await send( vetted, client, persona_id, "under trust" )
            session = vetted.kit.host.sessions[ persona_id ]
            assert not session.launch_blocked and session.process is not None and len( vetted.trials ) == trials
            await vetted.kit.stop_all()
    run( go() )


# ---- AA5: a message to a held persona ----

def test_a_message_to_a_persona_held_as_unfinished_starts_one_trial_and_no_engine_and_is_answered_waking( tmp_path, monkeypatch ):
    """
    The send's answer is `waking`, one trial runs, and no engine starts.

    The fake counts launches by the row's id: the stand-in trial makes none.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            session    = await hold( vetted, client, persona_id, UNFINISHED )
            trials, launches = len( vetted.trials ), vetted.kit.launches
            body = await send( vetted, client, persona_id, "again" )
            assert body[ "disposition" ] == "waking" and len( vetted.trials ) == trials + 1 and vetted.kit.launches == launches
            assert session.launch_blocked == { UNFINISHED }
    run( go() )


def test_after_a_repair_a_held_persona_starts_at_its_next_message( tmp_path, monkeypatch ):
    """
    A damaged record holds the persona; once it is repaired the next message starts it.

    This is the line H2 carried from section Z.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            Path( vetted.path ).write_text( "{ not json", encoding="utf-8" )
            await send( vetted, client, persona_id, "while damaged" )
            session = vetted.kit.host.sessions[ persona_id ]
            assert session.launch_blocked == { UNFINISHED } and session.process is None
            vetted.write_entry( entry_of( vetted, "passed" ) )
            await send( vetted, client, persona_id, "after the repair" )
            assert not session.launch_blocked and session.process is not None
            await vetted.kit.stop_all()
    run( go() )


# ---- AA7: the wake lock, the route's answer, the dismissal's wait ----

def test_a_message_during_a_trial_is_answered_waking_at_once_and_delivered_once_when_it_ends( tmp_path, monkeypatch ):
    """
    A persona woken by a message while its trial hangs, the limit set above 200 seconds.

    The reply is `waking` at once; the trial then ends and the message is delivered exactly once.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        clock  = FakeClock()
        vetted.kit.host.clock               = clock
        vetted.kit.host.trial_limit_seconds = 300
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            os.remove( vetted.path )
            vetted.gate = asyncio.Event()
            reply = await asyncio.wait_for( client.post( f"/personas/{persona_id}/messages", json={ "text": "wait for it", "channel": "operator" } ), timeout=2 )
            assert reply.status_code == 200 and reply.json()[ "disposition" ] == "waking" and reply.json()[ "queued_position" ] == 1
            await wait_until( lambda: len( vetted.trials ) == 2 )
            assert persona_id not in vetted.kit.host.sessions or vetted.kit.host.sessions[ persona_id ].process is None
            clock.advance( 200 )
            vetted.gate.set()
            await vetted.kit.finish()
            assert vetted.read_entry()[ "vetted_at" ] == kernel_clock.format_time( START + 200, vetted.kit.host.get_zone() )
            session = vetted.kit.host.sessions[ persona_id ]
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
            assert session.turn_id == 1 and not session.collaborators.inbox.queue and vetted.kit.launches == 2       # one turn held it, and it is not queued again
            await vetted.kit.stop_all()
    run( go() )


def test_a_delivery_that_fails_after_the_reply_is_told_as_undelivered( tmp_path, monkeypatch ):
    """A delivery that raises after the reply is told by a record and a deferral line."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )

            async def fail( row, message, via="live" ):
                """Fail as a delivery that raises does."""
                raise RuntimeError( "no room" )
            vetted.kit.services.deliver = fail
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "lost", "channel": "operator" } )
            await vetted.kit.finish()
            assert reply.status_code == 200 and reply.json()[ "disposition" ] == "waking"
            told = [ data for kind, data in vetted.kit.records if kind == "advice.undelivered" and data.get( "channel" ) == "message" ]
            assert len( told ) == 1 and told[ 0 ][ "persona_id" ] == persona_id and "no room" in told[ 0 ][ "error" ]
            assert [ card[ "message" ] for card in vetted.kit.cards if "could not be delivered" in card[ "message" ] ] == [ "chief_of_staff's wake is deferred: a message to it could not be delivered (RuntimeError). Send it again." ]
    run( go() )


def test_under_trust_a_message_to_a_waking_persona_is_still_answered_after_its_delivery( tmp_path, monkeypatch ):
    """Under `trust` no trial can wait, so the reply still comes after the delivery."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.kit.host.session_settings = replace( vetted.kit.host.session_settings, engine_update_policy="trust" )
        async with vetted.kit.client() as client:
            persona_id = await make_stopped( vetted, client )
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "now", "channel": "operator" } )
            assert reply.json()[ "disposition" ] == "waking" and persona_id in vetted.kit.host.sessions
            await vetted.kit.stop_all()
    run( go() )


def test_a_dismissal_during_a_spawns_trial_waits_for_the_wake_lock_and_the_trial_ends_first( tmp_path, monkeypatch ):
    """
    The spawn's launch holds the wake lock for its trial, so a dismissal waits for it.

    This is the line H3 carried from section Z.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.gate = asyncio.Event()
        async with vetted.kit.client() as client:
            persona_id = await vetted.kit.spawn( client )
            await wait_until( lambda: len( vetted.trials ) == 1 )
            assert vetted.kit.host.get_wake_lock( persona_id ).locked()
            dismissal = asyncio.ensure_future( vetted.kit.host.begin_dismissal( vetted.kit.registry.get_row( persona_id ) ) )
            await asyncio.sleep( 0.2 )
            assert not dismissal.done() and not Path( vetted.path ).exists()
            vetted.gate.set()
            await asyncio.wait_for( dismissal, timeout=10 )
            await vetted.kit.finish()
            assert vetted.read_entry()[ "verdict" ] == "passed" and vetted.kit.registry.get_row( persona_id ).state == "closed"
    run( go() )
