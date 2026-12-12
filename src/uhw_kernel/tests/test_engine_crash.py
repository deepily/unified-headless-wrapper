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
from uhw_kernel.log.segment_reader import read_records_newest_first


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
    Verify that `session.crashed` carries the signal of an engine killed in a turn.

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
    Verify that the stored crash block is cleared once a turn has carried it to the engine.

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
    Verify that after a crash and a kernel restart the wake rebuilds the crash block.

    The first kernel's engine crashes in a turn. Its objects are thrown away and built again on the same folder. A message
    then wakes the persona.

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
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )      # the kernel ends: the row stays open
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


# ---------------------------------------------------------------- H2: the crash guard connected, and the held launch keyed by cause


def count_crashes( kit, persona_id ):
    """Ensures: the number of `session.crashed` records in the persona's log on disk."""
    return sum( 1 for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.crashed" )


async def crash_in_turn( kit, client, persona_id, text ):
    """
    Send a message that holds the engine in a turn, then kill the engine with SIGKILL.

    Ensures:
        - the message was accepted, the engine was killed while busy, and one more `session.crashed` is on the log
        - returns the send's reply as a dictionary

    Raises:
        - AssertionError when the crash is not recorded in time
    """
    before  = count_crashes( kit, persona_id )
    reply   = await client.post( f"/personas/{persona_id}/messages", json={ "text": text, "channel": "operator" } )
    assert reply.status_code == 200, reply.text
    session = kit.host.sessions[ persona_id ]
    await wait_until( lambda: session.state == SessionState.busy and session.process is not None )
    os.kill( session.process.pid, signal.SIGKILL )
    await wait_until( lambda: count_crashes( kit, persona_id ) == before + 1 and session.process is None and session.state == SessionState.idle )
    return reply.json()


def test_lifecycle_4_a_crash_removes_the_engines_three_names_before_the_relaunch_pushes_new_ones( tmp_path ):
    """
    Lifecycle-4, row 284: a crash takes the dead engine's pipes out of the descriptor store.

    Ensures:
        - after the crash, one `FDSTOREREMOVE=1` goes out for each of the persona's three names
        - all three removals come before the relaunch's three `FDSTORE=1` pushes

    Raises:
        - AssertionError when a removal is missing or follows a push
    """
    async def go():
        """Ensures: the removals between the first launch's pushes and the relaunch's."""
        from uhw_kernel.lifecycle import build_descriptor_names
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            names   = build_descriptor_names( persona_id )
            stored  = lambda: [ text for text in kit.sent if text.startswith( ( "FDSTORE=1", "FDSTOREREMOVE=1" ) ) ]
            await crash_in_turn( kit, client, persona_id, "hold-tool" )
            before  = len( stored() )
            removes = [ f"FDSTOREREMOVE=1\nFDNAME={name}\n" for name in names ]
            assert stored()[ -3: ] == removes
            reply   = await client.post( f"/personas/{persona_id}/messages", json={ "text": "after the crash", "channel": "operator" } )
            assert reply.status_code == 200, reply.text
            await wait_until( lambda: len( stored() ) >= before + 3 )              # the relaunch replays the held turn, so it stays busy
            assert stored()[ before - 3:before + 3 ] == removes + [ f"FDSTORE=1\nFDNAME={name}\n" for name in names ]
            await kit.stop_all()
    run( go() )


def test_lifecycle_4_three_crashes_of_a_fake_engine_hold_the_launch_and_a_fourth_message_is_queued_with_no_process( tmp_path ):
    """
    Verify the guard on the session alone: three crashes in the window hold the launch.

    Ensures:
        - the first two crashes each send one `alert crashed` line; the third fires the guard and sends no `crashed` line
        - the held causes are `{ crash_looping }`; a fourth message is answered deferred, is queued, and starts no process

    Raises:
        - AssertionError when the guard does not hold the launch
    """
    async def go():
        """Ensures: three crashes, then a held launch."""
        from uhw_kernel.lifecycle import CrashGuard
        from uhw_kernel.session import CRASH_LOOPING, DISPOSITION_DEFERRED
        guard   = CrashGuard( 3, 10 )
        harness = Harness( tmp_path )
        session = harness.session
        session.collaborators.record_crash = lambda now: guard.record( "a1b2c3d4", now )
        await session.start()
        for number in range( 3 ):
            await session.deliver( harness.message( "crash" ) )
            await wait_until( lambda: len( harness.log.of( "session.crashed" ) ) == number + 1 and session.process is None and session.state == SessionState.idle )
        assert session.launch_blocked == { CRASH_LOOPING }
        assert len( [ block for _, block, _ in harness.blocks if " alert crashed " in block ] ) == 2
        spawned = len( harness.log.of( "session.spawned" ) )
        assert await session.deliver( harness.message( "fourth" ) ) == DISPOSITION_DEFERRED
        assert len( harness.log.of( "session.spawned" ) ) == spawned and session.process is None and harness.inbox.queue[ -1 ].text == "fourth"
        await finish( harness )
    run( go() )


def test_a_crash_loop_hold_and_a_refusal_hold_must_both_be_lifted_before_the_engine_starts( tmp_path ):
    """
    Verify the held launch is keyed by cause: the engine starts once every cause is lifted.

    Ensures:
        - with both causes held, a message is deferred and starts nothing
        - lifting `crash_looping` alone starts nothing; lifting `refused` then starts the engine for the queued message
        - lifting a cause that is not held returns False

    Raises:
        - AssertionError when the engine starts early or not at all
    """
    async def go():
        """Ensures: two causes, two lifts, one start."""
        from uhw_kernel.launch_outcome import REFUSED
        from uhw_kernel.session import CRASH_LOOPING, DISPOSITION_DEFERRED
        harness = Harness( tmp_path )
        session = harness.session
        session.launch_blocked.update( { REFUSED, CRASH_LOOPING } )
        assert await session.deliver( harness.message( "kept" ) ) == DISPOSITION_DEFERRED
        assert await session.allow_launch( CRASH_LOOPING ) is True
        assert harness.log.of( "session.spawned" ) == [] and session.launch_blocked == { REFUSED }
        assert await session.allow_launch( CRASH_LOOPING ) is False
        assert await session.allow_launch( REFUSED ) is True
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 1 and session.state == SessionState.idle )
        assert len( harness.log.of( "session.spawned" ) ) == 1 and harness.log.of( "engine.stdin" )[ 0 ][ "raw" ][ "message" ][ "content" ].endswith( "\nkept" )
        await finish( harness )
    run( go() )


def test_lifecycle_4_three_kills_set_the_rows_flag_and_the_send_route_answers_held_crash_looping_with_no_new_process( tmp_path ):
    """
    Verify the guard through the host and the send route: three kills, then no fourth start.

    Ensures:
        - each crash writes the row's `crash_count`; the third sets `crash_looping` and writes `session.crash_looping { crashes: 3, window_minutes: 10 }`
        - a fourth send is answered `held_crash_looping` with its `queued_position`, the message is queued, and no engine is launched

    Raises:
        - AssertionError when any of these does not hold
    """
    async def go():
        """Ensures: the flag, the record and the held send."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            for number in range( 3 ):
                await crash_in_turn( kit, client, persona_id, "hold-tool" )
                assert kit.registry.get_row( persona_id ).crash_count == number + 1
            row = kit.registry.get_row( persona_id )
            assert row.crash_looping is True
            looping = [ record[ "data" ] for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.crash_looping" ]
            assert len( looping ) == 1 and looping[ 0 ][ "crashes" ] == 3 and looping[ 0 ][ "window_minutes" ] == 10
            launches = kit.launches
            reply    = await client.post( f"/personas/{persona_id}/messages", json={ "text": "fourth", "channel": "operator" } )
            body     = reply.json()
            session  = kit.host.sessions[ persona_id ]
            assert reply.status_code == 200 and body[ "disposition" ] == "held_crash_looping" and body[ "queued_position" ] == len( session.collaborators.inbox.queue ) >= 1
            await asyncio.sleep( 0.2 )
            assert kit.launches == launches and session.process is None and session.collaborators.inbox.queue[ -1 ].text == "fourth"
            await kit.stop_all()
    run( go() )


def test_a_respin_clears_the_flag_and_the_guard_and_starts_the_engine_for_the_held_messages( tmp_path ):
    """
    Verify that a re-spin clears the flag and starts the engine for the held message.

    Ensures:
        - after the re-spin the row's `crash_looping` is False and `crash_count` 0, and the guard holds no crash for the persona
        - the fresh engine's first turn carries the held message

    Raises:
        - AssertionError when the flag survives or the held message is lost
    """
    async def go():
        """Ensures: the re-spin lifts the hold and keeps the messages."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            for _ in range( 3 ): await crash_in_turn( kit, client, persona_id, "hold-tool" )
            await client.post( f"/personas/{persona_id}/messages", json={ "text": "fourth", "channel": "operator" } )
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            row = kit.registry.get_row( persona_id )
            assert row.crash_looping is False and row.crash_count == 0 and persona_id not in kit.host.get_crash_guard().sightings
            session = kit.host.sessions[ persona_id ]
            assert session.process is not None and session.launch_blocked == set()
            await wait_until( lambda: any( "fourth" in text for text in read_envelopes( kit, persona_id ) ) )
            await kit.stop_all()
    run( go() )


def test_begin_respin_writes_one_request_record_unless_the_caller_already_did( tmp_path ):
    """
    Verify `begin_respin` writes one `respin.requested` unless the caller already did.

    Ensures:
        - an operator re-spin adds exactly one `respin.requested` record
        - a re-spin with `record_request=False` (the pressure path) adds none

    Raises:
        - AssertionError when a count differs
    """
    async def go():
        """Ensures: the two counts are one and then none."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            written = []
            original = kit.host.write_persona_record
            kit.host.write_persona_record = lambda persona, kind, data: ( written.append( ( persona, kind, data ) ), original( persona, kind, data ) )[ 1 ]
            def count_requests():
                """Ensures: the number of `respin.requested` writes seen so far."""
                return sum( 1 for _, kind, _ in written if kind == "respin.requested" )
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            assert count_requests() == 1
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "pressure", record_request=False )
            assert count_requests() == 1
            await kit.stop_all()
    run( go() )


def test_the_sessions_request_respin_asks_the_host_without_a_second_record( tmp_path ):
    """
    Verify `request_respin` reaches `begin_respin` with `record_request=False`.

    Ensures:
        - one call to `begin_respin` with trigger `pressure` and `record_request` False

    Raises:
        - AssertionError when the call or its flag differs
    """
    async def go():
        """Ensures: one host call that writes no second record."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            calls = []
            async def record_call( row, trigger, record_request=True ):
                """Ensures: the call is noted."""
                calls.append( ( row.persona_id, trigger, record_request ) )
            kit.host.begin_respin = record_call
            kit.host.sessions[ persona_id ].collaborators.request_respin( persona_id, "pressure" )
            await asyncio.sleep( 0.1 )
            assert calls == [ ( persona_id, "pressure", False ) ]
            await kit.stop_all()
    run( go() )


def test_a_dismissal_clears_the_flag_and_the_guard( tmp_path ):
    """
    Verify that a dismissal resets the guard and clears the row's flag.

    Ensures:
        - after the dismissal the guard holds no crash for the persona; the row's `crash_looping` is False and `crash_count` 0

    Raises:
        - AssertionError when the flag or the guard's sightings survive
    """
    async def go():
        """Ensures: the dismissal clears what the crashes set."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            for _ in range( 3 ): await crash_in_turn( kit, client, persona_id, "hold-tool" )
            await kit.host.begin_dismissal( kit.registry.get_row( persona_id ) )
            row = kit.registry.get_row( persona_id )
            assert row.state == "closed" and row.crash_looping is False and row.crash_count == 0
            assert persona_id not in kit.host.get_crash_guard().sightings
    run( go() )


def test_a_session_built_after_a_kernel_restart_takes_the_hold_from_the_row_and_the_guards_window_starts_afresh( tmp_path ):
    """
    Verify what a kernel restart does to the guard (open sub-question 5, ruled a).

    Ensures:
        - a flagged row's session, built by the second kernel, holds its launch: a message is deferred and launches nothing
        - two crashes before a restart and one after it do not fire the guard: the window starts afresh, `crash_count` is 1

    Raises:
        - AssertionError when the hold is lost or the window survives the restart
    """
    async def go():
        """Ensures: the flag survives a restart and the sightings do not."""
        from uhw_kernel.session import CRASH_LOOPING
        flagged, counted = tmp_path / "flagged", tmp_path / "counted"
        flagged.mkdir()
        counted.mkdir()
        first = Kit( flagged )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            for _ in range( 3 ): await crash_in_turn( first, client, persona_id, "hold-tool" )
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )
        second = Kit( flagged )
        second.registry.load()
        await second.host.deliver( second.registry.get_row( persona_id ), build_message( persona_id, "after the restart", 1 ) )
        session = second.host.sessions[ persona_id ]
        assert CRASH_LOOPING in session.launch_blocked and second.launches == 0 and session.process is None
        await second.stop_all()
        first = Kit( counted )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
            for _ in range( 2 ): await crash_in_turn( first, client, persona_id, "hold-tool" )
            await first.host.stop_for_kernel( first.registry.get_row( persona_id ), 1, 1 )
        second = Kit( counted )
        second.registry.load()
        async with second.client() as client:
            await crash_in_turn( second, client, persona_id, "hold-tool" )
            row = second.registry.get_row( persona_id )
            assert row.crash_looping is False and row.crash_count == 1
            await second.stop_all()
    run( go() )


# ---------------------------------------------------------------- H3: the notice when the guard fires (row 167's lines)


def test_lifecycle_4_the_manager_is_told_once_two_crashed_lines_then_one_looping_line_and_a_card_for_each( tmp_path ):
    """
    Verify "the manager told once" on the fakes, with two rows, one the other's manager.

    Ensures:
        - the manager's inbox receives two `alert crashed` blocks and exactly one `alert looping` block, worded by
          `build_crash_loop_advice` on the guard's settings in force (3 in 10 minutes)
        - Rick receives three cards: two `crashed` and one `looping`; no card carries the withdrawn sentence of the old build
        - `session.crash_looping.notified` is True

    Raises:
        - AssertionError when any count or word differs
    """
    async def go():
        """Ensures: one looping block to the manager, one card for each line."""
        from uhw_kernel.manager_advice import build_crash_advice, build_crash_loop_advice
        from uhw_kernel.tests.test_persona_host import plant_row
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            plant_row( kit, "0000beef", "idle", conversation_id="c0ffee02" )
            kit.registry.update_row( persona_id, { "manager_id": "0000beef" } )
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )    # the next message builds a session that knows its manager
            for _ in range( 3 ): await crash_in_turn( kit, client, persona_id, "hold-tool" )
            name    = kit.host.sessions[ persona_id ].identity.name
            looping = build_crash_loop_advice( name, 3, 10 ).body
            crashed = build_crash_advice( name ).body

            def read_manager_text():
                """Ensures: every envelope written to the manager's engine, joined."""
                return "\n".join( read_envelopes( kit, "0000beef" ) )
            await wait_until( lambda: read_manager_text().count( f" alert crashed {persona_id}]" ) == 2 and f" alert looping {persona_id}]" in read_manager_text() )
            await asyncio.sleep( 0.2 )
            text = read_manager_text()
            assert text.count( f" alert looping {persona_id}]\n" + looping ) == 1 and text.count( f" alert crashed {persona_id}]\n" + crashed ) == 2
            messages = [ card[ "message" ] for card in kit.cards ]
            assert messages.count( looping ) == 1 and messages.count( crashed ) == 2
            assert not [ message for message in messages if "engine process ended during a turn" in message ]
            records = [ record[ "data" ] for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.crash_looping" ]
            assert len( records ) == 1 and records[ 0 ][ "notified" ] is True
            await kit.stop_all()
    run( go() )


def test_lifecycle_4_with_no_manager_the_looping_card_stands_for_the_notice_and_notified_is_false( tmp_path ):
    """
    Verify the notice for a persona with no manager: Rick's card alone, `notified: false`.

    Ensures:
        - one `looping` card, no block anywhere, and `session.crash_looping.notified` is False

    Raises:
        - AssertionError when the card is missing or `notified` is True
    """
    async def go():
        """Ensures: the card and `notified: false`."""
        from uhw_kernel.manager_advice import build_crash_loop_advice
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            assert kit.registry.get_row( persona_id ).manager_id is None
            for _ in range( 3 ): await crash_in_turn( kit, client, persona_id, "hold-tool" )
            looping = build_crash_loop_advice( kit.host.sessions[ persona_id ].identity.name, 3, 10 ).body
            assert [ card[ "message" ] for card in kit.cards ].count( looping ) == 1
            records = [ record[ "data" ] for record in read_persona_records( kit, persona_id ) if record[ "kind" ] == "session.crash_looping" ]
            assert len( records ) == 1 and records[ 0 ][ "notified" ] is False
            await kit.stop_all()
    run( go() )


def test_the_crash_that_fires_the_guard_sends_looping_even_when_its_memory_kill_was_told( tmp_path ):
    """
    Verify that the crash firing the guard sends `looping` even after a told memory kill.

    Ensures:
        - with every kill told, no `alert crashed` block is sent for any of the three crashes
        - the third crash still sends one `alert looping` block and the session's launch is held

    Raises:
        - AssertionError when a `crashed` line is sent or the `looping` line is missing
    """
    async def go():
        """Ensures: told kills, no `crashed`, one `looping`."""
        from uhw_kernel.lifecycle import CrashGuard
        from uhw_kernel.manager_advice import build_crash_loop_advice
        from uhw_kernel.session import CRASH_LOOPING
        guard   = CrashGuard( 3, 10 )
        harness = Harness( tmp_path )
        session = harness.session

        def record_crash( now ):
            """Ensures: the guard's verdict, and the host's notice when it fires."""
            fired = guard.record( "a1b2c3d4", now )
            if fired: session.advise( build_crash_loop_advice( session.identity.name, 3, 10 ) )
            return fired
        session.collaborators.record_crash = record_crash
        session.collaborators.is_kill_told = lambda process: True
        await session.start()
        for number in range( 3 ):
            await session.deliver( harness.message( "crash" ) )
            await wait_until( lambda: len( harness.log.of( "session.crashed" ) ) == number + 1 and session.process is None and session.state == SessionState.idle )
        blocks = [ block for _, block, _ in harness.blocks ]
        assert not [ block for block in blocks if " alert crashed " in block ] and len( [ block for block in blocks if " alert looping " in block ] ) == 1
        assert session.launch_blocked == { CRASH_LOOPING }
        await finish( harness )
    run( go() )


def test_begin_respin_stops_with_no_drain_only_when_it_cuts_and_stops_nothing_while_it_waits( tmp_path ):
    """
    Verify `begin_respin` cuts with no drain and stops nothing while it waits.

    Ensures:
        - an idle persona's re-spin, with either `record_request`, stops the session once, by `respin`, with no drain and no grace.
        - a busy persona's re-spin that waits for the turn's end makes no stop call and leaves its trigger in `respin_waiting`.
        - a busy persona's re-spin that does not wait cuts it: one stop call, no drain, no grace.

    Raises:
        - AssertionError when a stop call carries a drain or grace, or a waiting re-spin stops the session.
    """
    async def go():
        """Ensures: four re-spins and the stop calls the clauses of the enclosing test expect."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            stops    = []
            original = kit.host.stop_session
            async def watch( row, by, *args, **kwargs ):
                """Ensures: the call's arguments are noted, then forwarded."""
                stops.append( ( by, args, kwargs ) )
                return await original( row, by, *args, **kwargs )
            kit.host.stop_session = watch
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "pressure", record_request=False )
            assert stops == [ ( "respin", (), {} ), ( "respin", (), {} ) ]
            session = kit.host.sessions[ persona_id ]
            session.state = SessionState.busy                                                   # a turn is running
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator", wait_for_turn_end=True )
            assert len( stops ) == 2 and kit.host.respin_waiting == { persona_id: "operator" } and kit.host.sessions[ persona_id ] is session
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            assert stops[ 2: ] == [ ( "respin", (), {} ) ] and kit.host.respin_waiting == {}
            await kit.stop_all()
    run( go() )


def test_a_kernel_stop_that_meets_a_dismissal_leaves_the_row_closed_as_the_log_says( tmp_path ):
    """
    Verify that a row found `dismissing` by the kernel's stop ends `closed`, not `dismissing`.

    Ensures:
        - the row's state was read as `dismissing` before the stop, and the stop's session close was written to its log; the row ends `closed`
        - `closed_reason` is `dismissed`, `process_id` is None and `dismiss.status` is `done`

    Raises:
        - AssertionError when the row keeps `dismissing` after the stop
    """
    async def go():
        """Ensures: the dismissal requested before the stop is finished by the stop."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            kit.registry.update_row( persona_id, { "state": "dismissing", "dismiss": { "status": "requested" } } )   # requested; its begin_dismissal has not run
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
            row = kit.registry.get_row( persona_id )
            assert row.state == "closed" and row.process_id is None and row.closed_reason == "dismissed" and row.dismiss[ "status" ] == "done"
    run( go() )
