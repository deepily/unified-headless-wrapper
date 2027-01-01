"""
Unit tests, written apart from the fix: a kernel stop must not leave a row `dismissing`.

Covers the stop's write to the registry and the host guard's watch of the account registry.
"""
import asyncio

import pytest

from uhw_kernel.kernel_service import settle_rows_in_passage
from uhw_kernel.lifecycle import settle_row_in_passage
from uhw_kernel.registry import Registry
from uhw_kernel.session import SessionState
from uhw_kernel.tests.lupin_clone import HostGuard
from uhw_kernel.tests.test_engine_crash import read_persona_records, run
from uhw_kernel.tests.test_host_state import make_checkout, write_registry
from uhw_kernel.tests.test_persona_host import Kit


def read_state_from_disk( tmp_path, persona_id ):
    """Return the row the registry file holds on disk, read by a new registry."""
    registry = Registry( tmp_path / "kernel" / "registry.json" )
    registry.load()
    return registry.get_row( persona_id )


@pytest.mark.parametrize( "dismiss", [ { "status": "requested" }, { "status": "running" }, None ] )
def test_a_stop_of_a_dismissing_row_ends_closed_in_the_file_and_in_the_log( tmp_path, dismiss ):
    """Verify a stop of a dismissing row ends it closed on disk and in the log."""
    async def go():
        """Ensures: the row on disk is closed and dismissed, and the log ends closed."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            changes = { "state": "dismissing" } if dismiss is None else { "state": "dismissing", "dismiss": dismiss }
            kit.registry.update_row( persona_id, changes )
            outcome = await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
            row     = read_state_from_disk( tmp_path, persona_id )
            states  = [ record for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.state" ]
            assert row.state == "closed", row.state
            assert row.process_id is None and row.closed_at is not None and row.closed_reason == "dismissed"
            assert row.dismiss[ "status" ] == "done" and row.dismiss[ "stop" ] == outcome
            assert states and states[ -1 ][ "data" ][ "to" ] == "closed", states[ -1: ]
    run( go() )


@pytest.mark.parametrize( "finished_first", [ True, False ] )
def test_a_dismissal_is_not_lost_when_a_turns_end_wrote_over_dismissing_and_the_kernel_stops( tmp_path, monkeypatch, finished_first ):
    """
    Verify a kernel stop keeps a dismissal, finished during it or not yet run.

    Ensures:
        - the row on disk ends closed and dismissed, with no process and the dismissal done
    """
    async def go():
        """Ensures: the row on disk is closed and dismissed."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            kit.registry.update_row( persona_id, { "state": "dismissing", "dismiss": { "status": "requested" } } )
            kit.host.sessions[ persona_id ].collaborators.write_row( { "state": "idle" } )      # what the turn's end writes, on 2027-01-01 at 16:10:52
            stop_session = kit.host.stop_session

            async def stop_in_order( row, by, *waits ):
                """Ensures: a kernel stop returns after the dismissal wrote, when that runs first."""
                outcome = await stop_session( row, by, *waits )
                if by == "kernel_stop" and finished_first: await dismissal
                return outcome

            monkeypatch.setattr( kit.host, "stop_session", stop_in_order )
            dismissal = asyncio.ensure_future( kit.host.begin_dismissal( row ) ) if finished_first else None
            await kit.host.stop_for_kernel( row, 1, 1 )
            found = read_state_from_disk( tmp_path, persona_id )
            assert found.state == "closed" and found.closed_reason == "dismissed", ( found.state, found.closed_reason, found.dismiss )
            assert found.process_id is None and found.dismiss[ "status" ] == "done"
    run( go() )


async def end_turn_of_a_dismissing_persona( kit, client ):
    """Ensures: returns the id of a persona whose turn ended after its dismissal was asked for."""
    persona_id = await kit.spawn( client )
    await kit.finish()
    kit.registry.update_row( persona_id, { "state": "dismissing", "dismiss": { "status": "requested" } } )
    session       = kit.host.sessions[ persona_id ]
    session.state = SessionState.busy                                    # the turn the dismissal found running
    await session.set_state( SessionState.idle, "result" )
    return persona_id


def test_a_kernel_killed_after_a_turns_end_settles_the_dismissing_row_closed( tmp_path ):
    """
    Verify the next start finds a persona dismissed, though its turn ended first.

    Ensures:
        - the row on disk still reads dismissing, and a start's settling closes it
    """
    async def go():
        """Ensures: the row on disk still reads dismissing, and a start's settling closes it."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await end_turn_of_a_dismissing_persona( kit, client )
            found      = read_state_from_disk( tmp_path, persona_id )          # all a killed kernel leaves
            assert found.state == "dismissing", found.state
            assert settle_row_in_passage( found.state, found.conversation_id, 1.0, None )[ 0 ][ "state" ] == "closed"
    run( go() )


def test_a_start_closes_a_trial_row_it_finds_dismissing( tmp_path ):
    """
    Verify a trial row's settling, which carries no `dismiss`, still closes it.

    Ensures:
        - the trial row ends closed, with the settling's time as `closed_at`
    """
    registry = Registry( tmp_path / "registry.json" )
    trial    = registry.add_trial_row( "agy", "fable-5.2-high", "/w/run/workspace" )
    registry.update_row( trial.persona_id, { "state": "dismissing", "dismiss": { "status": "requested" } } )
    settle_rows_in_passage( registry, {}, 1.0 )
    assert trial.state == "closed" and trial.closed_at == 1.0, ( trial.state, trial.closed_reason )


def test_a_respin_asked_for_after_a_turns_end_finds_the_persona_dismissing_and_a_message_ends_refused( tmp_path ):
    """
    Verify what arrives between the turn's end and the dismissal's own write.

    Ensures:
        - a re-spin and a waiting message are refused, and the row ends closed
    """
    async def go():
        """Ensures: a re-spin is refused, and a message that waited for the dismissal is refused."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await end_turn_of_a_dismissing_persona( kit, client )
            async with kit.host.get_wake_lock( persona_id ):
                dismissal = asyncio.ensure_future( kit.host.begin_dismissal( kit.registry.get_row( persona_id ) ) )
                await asyncio.sleep( 0 )                                       # the dismissal is first in the lock's queue
                respin  = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator", "now": True } )
                message = asyncio.ensure_future( client.post( f"/personas/{persona_id}/messages", json={ "text": "late", "channel": "operator" } ) )
                await asyncio.sleep( 0.1 )
            await dismissal
            reply = await message
            await kit.finish()
            assert respin.status_code == 409 and respin.json()[ "error" ][ "code" ] == "respawn_blocked", respin.text
            assert reply.json()[ "error" ][ "code" ] == "persona_closed", reply.text
            assert read_state_from_disk( tmp_path, persona_id ).state == "closed"
    run( go() )


@pytest.mark.parametrize( "start, kept", [ ( "idle", "idle" ), ( "busy", "idle" ), ( "awaiting_human", "awaiting_human" ) ] )
def test_a_stop_of_a_row_not_dismissing_keeps_its_state_and_marks_it_restarted( tmp_path, start, kept ):
    """Verify the stop keeps every other row open, with no process and a resume reason."""
    async def go():
        """Ensures: the row keeps the state the stop's contract names and is not dismissed."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            kit.registry.update_row( persona_id, { "state": start } )
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
            row = read_state_from_disk( tmp_path, persona_id )
            assert row.state == kept and row.process_id is None
            assert row.resume_reason == "kernel_restart" and row.closed_reason != "dismissed"
    run( go() )


def test_a_stop_with_no_session_still_closes_a_dismissing_row( tmp_path ):
    """Verify a dismissing row with no session is closed by the stop, outcome None."""
    async def go():
        """Ensures: the row ends closed and dismissed with `dismiss.stop` None."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.host.stop_session( kit.registry.get_row( persona_id ), "kernel_stop", 1, 1 )
            kit.registry.update_row( persona_id, { "state": "dismissing", "dismiss": { "status": "requested" } } )
            outcome = await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
            row     = read_state_from_disk( tmp_path, persona_id )
            assert outcome is None and row.state == "closed" and row.dismiss[ "stop" ] is None
    run( go() )


def test_a_guard_with_no_registry_watches_no_row( tmp_path ):
    """Verify a guard made without a registry never fails for a row."""
    guard = HostGuard( make_checkout( tmp_path ), run=lambda argv: ( 0, "" ) )
    assert guard.registry_paths == []
    guard.check()


@pytest.mark.parametrize( "state", [ "dismissing", "idle", "busy" ] )
def test_a_guard_fails_each_row_a_test_leaves_open_in_the_registry( tmp_path, state ):
    """Verify a row left open by the test fails the guard and is named."""
    registry = tmp_path / "registry.json"
    write_registry( registry )
    guard = HostGuard( make_checkout( tmp_path ), run=lambda argv: ( 0, "" ), registry=registry )
    write_registry( registry, ( "cccc0003", state ) )
    with pytest.raises( AssertionError, match="row \\+ cccc0003" ):
        guard.check()


def test_a_guard_passes_a_row_the_test_opened_and_closed_and_one_left_open_before( tmp_path ):
    """Verify a closed row, and one open before the guard, do not fail it."""
    registry = tmp_path / "registry.json"
    write_registry( registry, ( "aaaa0001", "idle" ) )
    guard = HostGuard( make_checkout( tmp_path ), run=lambda argv: ( 0, "" ), registry=registry )
    write_registry( registry, ( "aaaa0001", "idle" ), ( "dddd0004", "closed" ) )
    guard.check()
