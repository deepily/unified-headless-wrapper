"""
Lifecycle-3's return on the fakes: after a plain stop, the `restarted` block.

A `Kit` on a folder is one kernel; a second `Kit` on the same folder is the kernel started again. The session's own test
uses `test_session.Harness`. Every engine is the scripted one; nothing reaches a network or the test VM.
"""
import asyncio
import re

from uhw_kernel.events import SessionState
from uhw_kernel.kernel_service import apply_start_plan
from uhw_kernel.persona_host import RESTARTED_SENTENCE
from uhw_kernel.tests.test_engine_crash import build_message, read_envelopes, read_persona_records
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_session import Harness, finish, wait_until


def run( coroutine ):
    """Ensures: the coroutine run to completion in a new event loop, its result returned."""
    return asyncio.run( coroutine )


def read_resumed( kit, persona_id ):
    """Ensures: the data of every `session.resumed` in the persona's log, oldest first."""
    return [ record[ "data" ] for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.resumed" ]


def test_lifecycle_3_after_a_plain_stop_and_a_start_the_next_message_opens_with_the_restarted_block( tmp_path ):
    """
    Verify the return after a plain stop: the reason, the block, the record, then no reason.

    Ensures:
        - the plain stop writes `resume_reason: kernel_restart`; the next start plans the persona `resume_pending`
        - the next message's envelope opens with `[kernel HH:MM:SS restarted]` and the spec's sentence, before the message
        - `session.resumed { reason: kernel_restart, conversation_id }` is written once, on the stored conversation
        - the row's `resume_reason` is then None, so a later wake queues no second block

    Raises:
        - AssertionError when any of these does not hold
    """
    async def go():
        """Ensures: one stop, one start, one return with its block."""
        first = Kit( tmp_path )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            conversation = first.registry.get_row( persona_id ).conversation_id
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )
            assert first.registry.get_row( persona_id ).resume_reason == "kernel_restart"
        second = Kit( tmp_path )
        second.registry.load()
        assert apply_start_plan( second.registry, second.store )[ "resume_pending" ] == [ persona_id ]
        await second.host.deliver( second.registry.get_row( persona_id ), build_message( persona_id, "back again", 1 ) )
        session = second.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle and session.turn_id >= 1 )
        woken = read_envelopes( second, persona_id )[ -1 ]
        assert re.search( r"\[kernel \d\d:\d\d:\d\d restarted\]\n" + re.escape( RESTARTED_SENTENCE ), woken ), woken
        assert woken.index( "restarted]" ) < woken.index( "back again" )
        assert read_resumed( second, persona_id ) == [ { "reason": "kernel_restart", "conversation_id": conversation } ]
        assert second.registry.get_row( persona_id ).resume_reason is None
        await second.host.stop_session( second.registry.get_row( persona_id ), "hibernation" )
        second.registry.update_row( persona_id, { "state": "idle", "process_id": None } )
        await second.host.deliver( second.registry.get_row( persona_id ), build_message( persona_id, "once more", 2 ) )
        session = second.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle and session.turn_id >= 2 )
        assert "restarted]" not in read_envelopes( second, persona_id )[ -1 ] and len( read_resumed( second, persona_id ) ) == 1
        await second.stop_all()
    run( go() )


def test_a_plain_stop_keeps_a_crash_return_still_owed_and_the_start_returns_it_with_the_crash_block_alone( tmp_path ):
    """
    Verify that a plain stop after a crash, before its return, keeps the reason `crash`.

    Ensures:
        - the row's `resume_reason` stays `crash` across the stop
        - the next message's envelope opens with the crash block and carries no `restarted` block
        - `session.resumed { reason: crash }` is written, and the row's reason is then None

    Raises:
        - AssertionError when the stop overwrites the reason or both blocks are sent
    """
    async def go():
        """Ensures: the crash's return survives the stop."""
        environment = { "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) }
        first = Kit( tmp_path, engine_environment=environment )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            await client.post( f"/personas/{persona_id}/messages", json={ "text": "crash", "channel": "operator" } )
            await wait_until( lambda: first.registry.get_row( persona_id ).resume_reason == "crash" )
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )
            assert first.registry.get_row( persona_id ).resume_reason == "crash"
        second = Kit( tmp_path, engine_environment=environment )
        second.registry.load()
        await second.host.deliver( second.registry.get_row( persona_id ), build_message( persona_id, "hello again", 1 ) )
        session = second.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle and session.turn_id >= 1 )
        woken = read_envelopes( second, persona_id )[ -1 ]
        assert "crashed exit 3]" in woken and "restarted]" not in woken
        assert [ data[ "reason" ] for data in read_resumed( second, persona_id ) ] == [ "crash" ]
        assert second.registry.get_row( persona_id ).resume_reason is None
        await second.stop_all()
    run( go() )


def test_the_return_after_a_crash_in_the_same_kernel_writes_session_resumed_with_the_reason_crash( tmp_path ):
    """
    Verify that the launch after a crash writes `session.resumed { reason: crash }`.

    Ensures:
        - the first launch on the stored conversation writes no `session.resumed` (no reason is owed)
        - after the crash, the next launch writes one, on the same conversation, and sets the row's `resume_reason` to None

    Raises:
        - AssertionError when the record is missing, doubled or written at the first launch
    """
    async def go():
        """Ensures: one record, after the crash."""
        harness = Harness( tmp_path, conversation_id="c0ffee01", environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) } )
        session = harness.session
        await session.start()
        assert harness.log.of( "session.resumed" ) == []
        await session.deliver( harness.message( "crash" ) )
        await wait_until( lambda: session.process is None and session.state == SessionState.idle )
        await session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: session.state == SessionState.idle and session.turn_id == 2 )
        assert harness.log.of( "session.resumed" ) == [ { "reason": "crash", "conversation_id": "c0ffee01" } ]
        assert harness.rows.index( { "resume_reason": None } ) > max( index for index, fields in enumerate( harness.rows ) if fields.get( "resume_reason" ) == "crash" )
        await finish( harness )
    run( go() )
