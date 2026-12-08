"""
Lifecycle-4 on the fakes: one engine crashing (Kernel-7 plan, Section H).

The session's tests drive one `Session` on the scripted engine through `test_session.Harness`. The host's tests drive a
`PersonaHost` through `test_persona_host.Kit`; a second `Kit` on the same folder is the kernel started again. Every engine
is the scripted one; nothing reaches a network, and nothing here runs on the test VM.
"""
import asyncio
import os
import re
import signal
from pathlib import Path

from uhw_kernel.events import InboundMessage, SessionState
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_session import Harness, finish, wait_until
from uhw_kernel.watch import read_records_newest_first


def run( coroutine ):
    """
    Run a coroutine to completion in a new event loop.

    Ensures:
        - returns the coroutine's result

    Raises:
        - any exception the coroutine raises
    """
    return asyncio.run( coroutine )


def read_persona_records( kit, persona_id ):
    """Ensures: every complete record of the persona's log on disk, oldest first."""
    return list( reversed( list( read_records_newest_first( Path( kit.host.get_persona_directory( persona_id ) ) / "log" ) ) ) )


def read_envelopes( kit, persona_id ):
    """Ensures: the text of every envelope written to the persona's engine, oldest first."""
    return [ record[ "data" ][ "raw" ][ "message" ][ "content" ] for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "engine.stdin" ]


def build_message( persona_id, text, number ):
    """Ensures: a non-urgent voice message to the persona, its identifier unique by `number`."""
    return InboundMessage( persona_id, f"n-crash-{number}", "voice", "web", text, False, 1764608400.0 + number )


# ---------------------------------------------------------------- H1: the crash, and the return


def test_lifecycle_4_an_engine_killed_by_signal_9_in_a_turn_gives_signal_9_on_the_crash( tmp_path ):
    """
    Verify that `session.crashed` carries the signal of an engine killed in a turn, worked out as `session.exited` does.

    Ensures:
        - an engine killed with SIGKILL while it holds a turn writes `session.crashed { in_turn: true, signal: 9 }`
        - `session.exited` and `session.crashed` agree on the signal

    Raises:
        - AssertionError when the signal is not 9
    """
    async def go():
        """Ensures: the kill gives `signal: 9` on both records."""
        harness = Harness( tmp_path )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "hold-tool" ) )
        await wait_until( lambda: session.state == SessionState.busy )
        os.kill( session.process.pid, signal.SIGKILL )
        await wait_until( lambda: session.process is None and session.state == SessionState.idle )
        crashed = harness.log.of( "session.crashed" )[ 0 ]
        assert crashed[ "in_turn" ] is True and crashed[ "signal" ] == 9
        assert harness.log.of( "session.exited" )[ 0 ][ "signal" ] == 9
        assert re.match( r"\[kernel \d\d:\d\d:\d\d crashed signal 9\]", harness.inbox.queue[ 0 ].text )
        await finish( harness )
    run( go() )


def test_lifecycle_4_the_turn_that_delivers_the_crash_block_clears_the_rows_interrupted_block( tmp_path ):
    """
    Verify that the crash's stored block is cleared once the next turn has carried the crash block to the engine.

    Ensures:
        - the crash writes `interrupted_block { text, reason }` on the row
        - the next message's turn opens with the crash block, and the row's `interrupted_block` is then set to None, once

    Raises:
        - AssertionError when the block is not stored or not cleared
    """
    async def go():
        """Ensures: stored at the crash, cleared by the delivering turn."""
        harness = Harness( tmp_path, environment={ "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) } )
        session = harness.session
        await session.start()
        await session.deliver( harness.message( "crash" ) )
        await wait_until( lambda: session.process is None and session.state == SessionState.idle )
        stored = [ fields[ "interrupted_block" ] for fields in harness.rows if "interrupted_block" in fields ]
        assert len( stored ) == 1 and stored[ 0 ][ "reason" ] == "exit 3" and stored[ 0 ][ "text" ].endswith( "\ncrash" )
        await session.deliver( harness.message( "hello" ) )
        await wait_until( lambda: session.state == SessionState.idle and session.turn_id == 2 )
        cleared = [ fields for fields in harness.rows if fields.get( "interrupted_block", "absent" ) is None ]
        assert len( cleared ) == 1 and session.crash_block_id is None
        await finish( harness )
    run( go() )


def test_lifecycle_4_a_crash_then_a_kernel_restart_opens_the_next_turn_with_the_crash_block_rebuilt_from_the_row( tmp_path ):
    """
    Verify that a crash followed by a kernel restart rebuilds the crash block from the row at the wake (H-K2).

    The first kernel's engine crashes in a turn; its objects are thrown away and built again on the same folder; a message then
    wakes the persona.

    Ensures:
        - the woken engine's first envelope opens with `[kernel HH:MM:SS crashed exit 3]` and repeats the interrupted text
        - the interrupted message is not written to the engine again as a message of its own: it appears only inside the block
        - the row's `interrupted_block` is cleared by that turn, so a later wake rebuilds nothing

    Raises:
        - AssertionError when the envelope does not open with the rebuilt block
    """
    async def go():
        """Ensures: the block survives the restart through the row and is delivered once."""
        environment = { "SCRIPT_CRASH_MARKER": str( tmp_path / "crashed" ) }
        first = Kit( tmp_path, engine_environment=environment )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "crash", "channel": "operator" } )
            assert reply.status_code == 200
            await wait_until( lambda: first.registry.get_row( persona_id ).resume_reason == "crash" )
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1 )      # the kernel ends: the row stays open
        second = Kit( tmp_path, engine_environment=environment )
        second.registry.load()
        row = second.registry.get_row( persona_id )
        assert row.interrupted_block[ "reason" ] == "exit 3" and persona_id not in second.host.sessions
        await second.host.deliver( row, build_message( persona_id, "hello again", 1 ) )
        session = second.host.sessions[ persona_id ]
        await wait_until( lambda: session.state == SessionState.idle and session.turn_id >= 1 )
        envelopes = read_envelopes( second, persona_id )
        woken     = envelopes[ -1 ]
        assert woken.startswith( "[inbox: 2 messages" ) and re.search( r"\[kernel \d\d:\d\d:\d\d crashed exit 3\]\nYour previous turn ended without a result", woken )
        assert woken.index( "crashed exit 3]" ) < woken.index( "hello again" ) and woken.count( "\ncrash" ) == 1
        assert second.registry.get_row( persona_id ).interrupted_block is None
        await second.stop_all()
    run( go() )
