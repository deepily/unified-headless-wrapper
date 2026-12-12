"""
Inbox-4 on the fakes: a kernel killed before its ledger is written, and a deleted ledger.

These are the fakes proofs of the plan's rows for the kill and the deleted ledger, under open decision 6. Each test runs one
kernel's objects on a folder, throws them away, and builds them again on the same folder. That is a kernel started again.
The second kernel holds the persona's socket on a stand-in for Lupin. The persona has no session at the connect. Its
catch-up therefore runs after the live message that wakes it. Every engine is the scripted one; nothing reaches a network.
"""
import asyncio
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from uhw_kernel.config.kernel_settings import SIGN_IN_SECTION
from uhw_kernel.events import InboundMessage
from uhw_kernel.socket_catch_up import build_direct_message
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_persona_socket import ADDRESS, KEY, PASSWORD, FakeConnection, FakeLupin, dm_item, signed_in
from uhw_kernel.tests.test_session import wait_until
from uhw_kernel.log.segment_reader import read_records_newest_first
from zoneinfo import ZoneInfo
from uhw_kernel.tests.project_paths import get_source_root

ZONE = ZoneInfo( "America/New_York" )


def run( coroutine ):
    """
    Run a coroutine to completion in a new event loop.

    Ensures:
        - returns the coroutine's result

    Raises:
        - any exception the coroutine raises
    """
    return asyncio.run( coroutine )


def build_direct( persona_id, number ):
    """
    Build the `InboundMessage` of the stand-in direct message `number` to the persona.

    Ensures:
        - returns the message the catch-up's reader builds from `dm_item( number, to=persona_id )`

    Raises:
        - nothing
    """
    return InboundMessage( **build_direct_message( dm_item( number, to=persona_id ), persona_id, ZONE ) )


def build_restarted_kit( tmp_path, lupin ):
    """
    Build the second kernel's objects on the first kernel's folder.

    Its sockets sign in through a stand-in for Lupin.

    Requires:
        - a first `Kit` ran on `tmp_path` and its sessions are stopped

    Ensures:
        - returns a `Kit` whose registry is read again from the folder and whose host signs its sockets in through `lupin`
        - the host posts no reply to Lupin: the reply's own route is not under test here

    Raises:
        - nothing
    """
    kit = Kit( tmp_path )
    kit.registry.load()
    kit.host.sender_timeout_seconds          = 3
    kit.host.state.connection.url            = "http://lupin.test"
    kit.host.state.key                       = KEY
    kit.host.state.owner_address             = "owner@example.org"
    kit.host.state.values[ SIGN_IN_SECTION ] = "lupin"
    ( tmp_path / "home" / ".lupin" ).mkdir( parents=True, exist_ok=True )
    ( tmp_path / "home" / ".lupin" / "config" ).write_text( f"[lupin]\nemail = {ADDRESS}\npassword = {PASSWORD}\n" )
    kit.host.socket_stand_ins = { "send": lupin.send, "sleep": lupin.sleep, "connect": lupin.connect }
    kit.host.build_post_reply = lambda row: None
    return kit


async def end_kernel( kit ):
    """
    End every engine of the kit's kernel and keep each row open, as a kernel that ends does.

    Ensures:
        - every session is stopped through `stop_for_kernel`; no row is closed and no row keeps a process

    Raises:
        - nothing
    """
    for persona_id in list( kit.host.sessions ): await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )


def read_persona_records( kit, persona_id ):
    """
    Read the persona's session log from its folder, oldest record first, across every segment.

    Ensures:
        - returns every complete record of the persona's log on disk, oldest first

    Raises:
        - nothing
    """
    return list( reversed( list( read_records_newest_first( Path( kit.host.get_persona_directory( persona_id ) ) / "log" ) ) ) )


def read_kinds( records, kind ):
    """Ensures: the data of every record of the kind, in order."""
    return [ record[ "data" ] for record in records if record[ "kind" ] == kind ]


def drop_kernel_blocks( identifiers ):
    """Ensures: the identifiers in order, without the kernel's own blocks (`kernel-…`)."""
    return [ identifier for identifier in identifiers if not identifier.startswith( "kernel-" ) ]


def read_ledger( kit, persona_id ):
    """Ensures: the persona's `inbox.json` as a dictionary, or None when the file is absent."""
    path = Path( kit.host.get_persona_directory( persona_id ) ) / "inbox.json"
    return json.loads( path.read_text() ) if path.exists() else None


def read_envelopes( records ):
    """Ensures: the text of every envelope written to the engine's stdin, in order."""
    return [ data[ "raw" ][ "message" ][ "content" ] for data in read_kinds( records, "engine.stdin" ) ]


async def wake_and_catch_up( kit, lupin, persona_id ):
    """
    Wake the persona in the second kernel and wait for the catch-up that follows.

    The sockets start first; the live direct message 3 is the waking message.

    Ensures:
        - the persona's socket connected with no session and owed its catch-up before the wake
        - the wake succeeded and the catch-up that followed it wrote `socket.caught_up`
        - every turn has ended and the persona is idle

    Raises:
        - AssertionError when any of these does not happen in time
    """
    assert kit.host.start_open_sockets() == [ persona_id ]
    socket = kit.host.sockets.sockets[ persona_id ][ 0 ]
    await wait_until( lambda: socket.catch_up_owed )                                         # the connect found no session (row 250)
    assert persona_id not in kit.host.sessions
    await kit.host.deliver( kit.registry.get_row( persona_id ), build_direct( persona_id, 3 ) )
    await wait_until( lambda: read_kinds( read_persona_records( kit, persona_id ), "socket.caught_up" ) )
    await wait_until( lambda: len( read_kinds( read_persona_records( kit, persona_id ), "voice.result" ) ) >= 1 and kit.registry.get_row( persona_id ).state == "idle" and not kit.host.sessions[ persona_id ].collaborators.inbox.queue )


def test_inbox_4_a_kernel_killed_between_the_write_and_the_ledger_writes_the_message_once_more_after_the_waking_turn( tmp_path ):
    """
    Inbox-4 on the fakes: the engine's write succeeds and the ledger's write raises.

    The first kernel writes direct message 1 and acknowledges it. It writes direct message 2 to the engine, and the ledger's
    write raises before `inbox.json` holds it. The second kernel, on the same folder, is woken by direct message 3, and its
    catch-up returns messages 1 and 2.

    Ensures:
        - after the first kernel, `inbox.json` holds message 1 and not message 2, and message 2 has no `inbox.written`
        - in the second kernel message 2 is queued once and written once, in the envelope after the waking message's
        - message 1, which the ledger holds, is not written again and leaves one `inbox.duplicate { via: pull }`

    Raises:
        - AssertionError when any of these does not hold
    """
    async def go():
        """Run the two kernels in turn on one folder; see the test's docstring."""
        first = Kit( tmp_path )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
        row = first.registry.get_row( persona_id )
        await first.host.deliver( row, build_direct( persona_id, 1 ) )
        await wait_until( lambda: first.registry.get_row( persona_id ).state == "idle" and ( read_ledger( first, persona_id ) or {} ).get( "acknowledged" ) == [ "m-0001" ] )
        ledger = first.host.sessions[ persona_id ].collaborators.inbox.ledger

        def die():
            """Raises: OSError, as a kernel killed at the ledger's write leaves it unwritten."""
            raise OSError( "the kernel is killed before inbox.json is written" )
        ledger.save = die
        try:
            await first.host.deliver( first.registry.get_row( persona_id ), build_direct( persona_id, 2 ) )
            raise AssertionError( "the ledger's write did not raise" )
        except OSError:
            pass
        await wait_until( lambda: len( read_kinds( read_persona_records( first, persona_id ), "engine.stdin" ) ) == 2 )
        assert read_ledger( first, persona_id )[ "acknowledged" ] == [ "m-0001" ]               # a kill that came too late would have written m-0002
        assert "hello 2" in read_envelopes( read_persona_records( first, persona_id ) )[ 1 ]                # the engine's write succeeded
        assert [ data[ "notification_id" ] for data in read_kinds( read_persona_records( first, persona_id ), "inbox.written" ) ] == [ "m-0001" ]
        await end_kernel( first )
        first_records = len( read_persona_records( first, persona_id ) )

        lupin  = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ],
                                                                  "/api/dm/list": [ ( 200, { "messages": [ dm_item( 2, to=persona_id ), dm_item( 1, to=persona_id ) ] } ) ] } )
        second = build_restarted_kit( tmp_path, lupin )
        try:
            await wake_and_catch_up( second, lupin, persona_id )
            await wait_until( lambda: len( read_kinds( read_persona_records( second, persona_id )[ first_records: ], "voice.result" ) ) >= 2 )
            later = read_persona_records( second, persona_id )[ first_records: ]
            assert [ data[ "notification_id" ] for data in read_kinds( later, "inbox.received" ) ] == [ "m-0003", "m-0002" ]          # queued once
            assert read_kinds( later, "inbox.duplicate" ) == [ { "notification_id": "m-0001", "via": "pull" } ]
            written = [ data[ "notification_id" ] for data in read_kinds( later, "inbox.written" ) ]
            assert written[ 0 ].startswith( "kernel-" ) and written[ 1: ] == [ "m-0003", "m-0002" ]           # the `restarted` block (G3), then after the waking message's turn
            envelopes = read_envelopes( later )
            assert len( envelopes ) == 2 and "hello 3" in envelopes[ 0 ] and "hello 2" in envelopes[ 1 ] and "hello 1" not in "".join( envelopes )
            assert read_kinds( later, "socket.caught_up" ) == [ { "answers": 0, "direct_messages": 2, "queued": 1, "cut": False } ]
            assert drop_kernel_blocks( read_ledger( second, persona_id )[ "acknowledged" ] ) == [ "m-0001", "m-0003", "m-0002" ]
        finally:
            await second.host.close_sockets()
            await end_kernel( second )
    run( go() )


def test_inbox_4_a_deleted_ledger_is_rebuilt_at_the_waking_message_and_nothing_older_than_its_cursor_is_written_again( tmp_path ):
    """
    Inbox-4 on the fakes: `inbox.json` deleted, a start, and a waking message.

    The first kernel writes direct message 1 and acknowledges it. `inbox.json` is deleted. The second kernel, on the same
    folder, holds the persona's socket with no session, so nothing is rebuilt until direct message 3 wakes the persona.

    Ensures:
        - no `inbox.rebuilt` is written before the wake, and exactly one at it, with `from_log_lines` and `ids_found` 1
        - the rebuilt ledger holds message 1 and its direct-message cursor is the newest `inbox.received` of a direct message
        - the catch-up asks for direct messages since that cursor, and message 1, which it returns, is a duplicate, not written

    Raises:
        - AssertionError when any of these does not hold
    """
    async def go():
        """Run the two kernels in turn on one folder; see the test's docstring."""
        first = Kit( tmp_path )
        async with first.client() as client:
            persona_id = await first.spawn( client )
            await first.finish()
        await first.host.deliver( first.registry.get_row( persona_id ), build_direct( persona_id, 1 ) )
        await wait_until( lambda: first.registry.get_row( persona_id ).state == "idle" and ( read_ledger( first, persona_id ) or {} ).get( "acknowledged" ) == [ "m-0001" ] )
        await end_kernel( first )
        os.remove( Path( first.host.get_persona_directory( persona_id ) ) / "inbox.json" )
        first_records = read_persona_records( first, persona_id )
        received_at   = [ record[ "timestamp" ] for record in first_records if record[ "kind" ] == "inbox.received" ][ -1 ]

        lupin  = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ],
                                                                  "/api/dm/list": [ ( 200, { "messages": [ dm_item( 1, to=persona_id ) ] } ) ] } )
        second = build_restarted_kit( tmp_path, lupin )
        try:
            assert second.host.start_open_sockets() == [ persona_id ]
            socket = second.host.sockets.sockets[ persona_id ][ 0 ]
            await wait_until( lambda: socket.catch_up_owed )
            assert read_kinds( read_persona_records( second, persona_id ), "inbox.rebuilt" ) == [] and read_ledger( second, persona_id ) is None      # under 6a, nothing before the wake
            await second.host.deliver( second.registry.get_row( persona_id ), build_direct( persona_id, 3 ) )
            await wait_until( lambda: read_kinds( read_persona_records( second, persona_id ), "socket.caught_up" ) )
            await wait_until( lambda: second.registry.get_row( persona_id ).state == "idle" and read_kinds( read_persona_records( second, persona_id )[ len( first_records ): ], "voice.result" ) )
            later   = read_persona_records( second, persona_id )[ len( first_records ): ]
            rebuilt = read_kinds( later, "inbox.rebuilt" )
            assert len( rebuilt ) == 1 and rebuilt[ 0 ][ "ids_found" ] == 1 and rebuilt[ 0 ][ "from_log_lines" ] >= 1
            ledger = read_ledger( second, persona_id )
            assert drop_kernel_blocks( ledger[ "acknowledged" ] ) == [ "m-0001", "m-0003" ] and ledger[ "dm_cursor" ] == received_at
            asked = lupin.asked( "/api/dm/list" )
            assert len( asked ) == 1 and parse_qs( urlsplit( asked[ 0 ][ 1 ] ).query )[ "since" ] == [ received_at ]       # nothing older than the recovered cursor is asked for
            assert read_kinds( later, "inbox.duplicate" ) == [ { "notification_id": "m-0001", "via": "pull" } ]
            written = [ data[ "notification_id" ] for data in read_kinds( later, "inbox.written" ) ]
            assert written[ 0 ].startswith( "kernel-" ) and written[ 1: ] == [ "m-0003" ]               # the `restarted` block (G3), then the waking message
            assert "hello 1" not in "".join( read_envelopes( later ) )
        finally:
            await second.host.close_sockets()
            await end_kernel( second )
    run( go() )


KILL_CHILD = """
import sys, time
from zoneinfo import ZoneInfo
{patch}
from uhw_kernel.events import InboundMessage
from uhw_kernel.inbox import Ledger
ledger = Ledger( sys.argv[ 1 ], ZoneInfo( "America/New_York" ) )
ledger.acknowledge( [ InboundMessage( "aaaa0001", "n-plain", "voice", "web", "plain words", False, time.time() ) ] )
ledger.acknowledge( [ InboundMessage( "aaaa0001", "n-killed", "voice", "web", sys.argv[ 2 ], False, time.time() ) ] )
"""


def test_the_test_vm_launchers_patch_kills_the_kernel_before_the_ledger_holds_the_marked_message( tmp_path ):
    """
    Verify the test VM launcher's kill patch on a real `Ledger`, in a child process.

    Ensures:
        - an envelope without the marker is acknowledged and saved
        - the envelope with the marker kills the process with SIGKILL before `inbox.json` holds its identifier

    Raises:
        - AssertionError when the child ends otherwise or the file holds the marked message
    """
    import signal
    import subprocess
    import sys
    from uhw_kernel.tests.test_inbox_across_a_kill_testvm import KILL_MARKER, KILL_PATCH
    path    = tmp_path / "inbox.json"
    source  = str( get_source_root() )
    child   = subprocess.run( [ sys.executable, "-c", KILL_CHILD.format( patch=KILL_PATCH.format( marker=KILL_MARKER ) ), str( path ), f"{KILL_MARKER} words" ],
                              env={ **os.environ, "PYTHONPATH": source }, capture_output=True, text=True, timeout=60 )
    assert child.returncode == -signal.SIGKILL, child.stderr
    assert json.loads( path.read_text() )[ "acknowledged" ] == [ "n-plain" ]
