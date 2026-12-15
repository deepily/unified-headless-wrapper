"""
Lifecycle-4 on the test VM: the real engine killed in a turn, three times in ten minutes.

The kernel runs as a plain process on the test account's copy of lupin's checkout (`signed_in_client.test_account_kernel`).
Every card it posts goes to the test account. Each kill is made in a turn. The test sends a long turn of plain text and
waits for that envelope's `inbox.written`, the turn not yet ended. It then kills the engine's process group with SIGKILL,
as the kernel kills an engine. A kill that finds the turn already ended is retried, not counted.
Tests are marked `testvm` and deselected by default; one kernel runs on the host at a time.

A signed-in client of the test account is held open for the whole test, as Voice-6 holds one. The three cards (crashed,
crashed, looping) are therefore delivered, not answered `user_not_available`. The test asserts that each reached the
client and that none was recorded as undelivered. `session.resumed { reason: crash }`, now built, is asserted at the return.
"""
import time

import pytest

from uhw_kernel.tests.lifecycle_support import LONG_TURN, TURN_SECONDS, has_turn_ended, kill_in_turn, read_after, read_row, send, wait_for
from uhw_kernel.tests.signed_in_client import SignedInClient, read_notification, test_account_kernel   # noqa: F401 (`test_account_kernel` is the fixture)
from uhw_kernel.tests.test_inbound_testvm import get_log_directory
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, read_records, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

SHORT_TURN     = "Reply with the single word received, and nothing else. Use no tool."
CARD_SECONDS   = 60          # how long the three cards may take to reach the signed-in client after the last kill
CRASHED_CARD   = "Its row is kept, and it starts again at its next message"     # `manager_advice.build_crash_advice`'s words
LOOPING_CARD   = "It is not started again, and its messages are kept"           # `manager_advice.build_crash_loop_advice`'s words


def count_cards( client, words ):
    """
    Count the cards the signed-in client has received whose message holds the words.

    Ensures:
        - returns how many collected queue update frames carry a notification whose `message` contains `words`

    Raises:
        - nothing
    """
    with client.arrived: frames = list( client.frames )
    return sum( 1 for frame in frames if words in str( ( read_notification( frame ) or {} ).get( "message", "" ) ) )


def test_lifecycle_4_a_kill_in_a_turn_the_return_on_the_same_conversation_and_three_kills_hold_the_persona( test_account_kernel ):
    """
    Lifecycle-4 on the real engine.

    Ensures:
        - each kill in a turn writes `session.crashed { in_turn: true, signal: 9 }`
        - the next message starts the engine on the same conversation; its envelope opens with the crash block carrying the
          interrupted text, and the interrupted envelope's identifier has one `inbox.written`, from before the crash
        - `session.resumed { reason: crash }` is written at the return
        - three kills inside ten minutes: `session.crash_looping`, the row's `crash_looping`, and a fourth message answered
          `held_crash_looping` with its `queued_position` and no new process
        - the three cards (crashed, crashed, looping) reach the signed-in test client, and none is recorded as undelivered

    Raises:
        - AssertionError when any clause fails
    """
    kernel     = test_account_kernel
    client     = SignedInClient( kernel[ "email" ], kernel[ "password" ] ).open()    # held for every card: nobody connected answers `user_not_available`
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        conversation = read_row( persona_id )[ "conversation_id" ]
        killed, _    = kill_in_turn( row )
        start        = len( read_envelopes( get_log_directory( row ) ) )
        returned     = send( persona_id, SHORT_TURN )[ "message_id" ]
        wait_for( lambda: has_turn_ended( row, start ), TURN_SECONDS, "the returning turn did not end" )
        stdin = [ envelope[ "data" ][ "raw" ][ "message" ][ "content" ] for envelope in read_after( row, start, "engine.stdin" ) ]
        assert len( stdin ) == 1, f"the engine received {len( stdin )} envelopes after the crash, not one"
        assert " crashed signal 9]" in stdin[ 0 ].split( "\n\n" )[ 0 ] + stdin[ 0 ] and LONG_TURN in stdin[ 0 ], stdin[ 0 ][ :400 ]
        assert stdin[ 0 ].index( "crashed signal 9]" ) < stdin[ 0 ].index( SHORT_TURN )
        assert read_row( persona_id )[ "conversation_id" ] == conversation
        written = [ envelope[ "data" ][ "notification_id" ] for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "inbox.written" ]
        assert written.count( killed ) == 1 and written.index( killed ) < written.index( returned ), "the interrupted turn was run again"
        resumed = [ envelope[ "data" ] for envelope in read_after( row, start, "session.resumed" ) ]
        assert [ data for data in resumed if data[ "reason" ] == "crash" ], f"no session.resumed {{ reason: crash }} at the return: {resumed}"
        kill_in_turn( row )
        kill_in_turn( row )
        looping = [ envelope[ "data" ] for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "session.crash_looping" ]
        assert len( looping ) == 1 and looping[ 0 ][ "notified" ] is False, looping                  # the test VM's persona has no manager (detail 3)
        assert read_row( persona_id )[ "crash_looping" ] is True
        spawned = len( [ envelope for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "session.spawned" ] )
        held    = send( persona_id, SHORT_TURN )
        assert held[ "disposition" ] == "held_crash_looping" and held[ "queued_position" ] >= 1, held
        time.sleep( 10 )
        assert read_row( persona_id )[ "process_id" ] is None
        assert len( [ envelope for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "session.spawned" ] ) == spawned, "a fourth start"
        wait_for( lambda: count_cards( client, CRASHED_CARD ) >= 2 and count_cards( client, LOOPING_CARD ) >= 1, CARD_SECONDS,
                  "the three cards (crashed, crashed, looping) did not reach the signed-in client" )
        assert ( count_cards( client, CRASHED_CARD ), count_cards( client, LOOPING_CARD ) ) == ( 2, 1 )
        undelivered = [ data for kind, data in read_records( kernel[ "kernel_directory" ] / "log" ) if kind == "advice.undelivered" and data.get( "persona_id" ) == persona_id ]
        assert undelivered == [], undelivered
    finally:
        stop_persona( persona_id )
        client.close()
