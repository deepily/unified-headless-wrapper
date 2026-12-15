"""
Test VM tests of the interrupt on a real engine.

Each test starts a kernel on a copy of the test account's settings. It speaks to the chief of staff over its socket, as the human does. So nothing reaches the owner. Each waits for `/health` and reruns once on a refused or reset connection. All carry the `testvm` marker and are deselected by default. Run them one at a time via `bash -ic`.
"""
import time

import pytest

from uhw_kernel import cli
from uhw_kernel.inbox import INTERRUPT_BARE
from uhw_kernel.tests.signed_in_client import SignedInClient, run_test_account_kernel, run_with_one_rerun
from uhw_kernel.tests.test_inbound_testvm import SOCKET_SECONDS, get_log_directory, speak_to_persona, wait_for_records
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

FIRST_TEXT_SECONDS = 60                 # the first frame of text came at 2.3 s in probe 2
SETTLE_SECONDS     = 60                 # how long an interrupted engine and its relaunch may take to be idle
TEXT_PROMPT        = "Count slowly from 1 to 300, one number on each line, and use no tool."
URGENT_WORDS       = "!Reply with the single word received, and nothing else. Use no tool."


def wait_for_envelope( row, matches, seconds, what ):
    """
    Wait for the first record of the persona's log that matches.

    Requires:
        - matches is a function( envelope ) -> bool

    Ensures:
        - returns the first matching envelope

    Raises:
        - Failed when none arrives within `seconds`, naming `what`
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        for envelope in read_envelopes( get_log_directory( row ) ):
            if matches( envelope ): return envelope
        time.sleep( 0.5 )
    pytest.fail( f"no {what} within {seconds} seconds" )


def read_step( envelope ):
    """Ensures: returns an engine frame record's step update, or `{}` for any other record."""
    if envelope[ "kind" ] != "engine.frame" or not isinstance( envelope[ "data" ].get( "raw" ), dict ): return {}
    return envelope[ "data" ][ "raw" ].get( "step_update", {} )


def read_current_row( persona_id ):
    """Ensures: returns the persona's row as `GET /personas/{id}` answers it."""
    status, row = cli.call_kernel( "GET", f"/personas/{persona_id}" )
    assert status == 200, ( status, row )
    return row


def wait_for_reply_after_the_exit( client, row ):
    """
    Wait for the relaunched session's reply and for its frame on the client.

    Ensures:
        - returns the records written after `session.interrupt_exit`, once a `voice.posted` among them has reached the client

    Raises:
        - AssertionError when the client receives no frame with the reply's notification id
    """
    envelopes = read_envelopes( get_log_directory( row ) )
    exit_at   = [ index for index, e in enumerate( envelopes ) if e[ "kind" ] == "session.interrupt_exit" ][ 0 ]
    wait_for_envelope( row, lambda e: e[ "kind" ] == "voice.posted" and e[ "sequence" ] > envelopes[ exit_at ][ "sequence" ], TURN_SECONDS, "voice.posted after the exit" )
    later  = read_envelopes( get_log_directory( row ) )[ exit_at + 1: ]
    posted = [ e[ "data" ] for e in later if e[ "kind" ] == "voice.posted" ][ 0 ]
    assert client.wait_for_notification( posted[ "notification_id" ], 30 ) is not None, "the signed-in client received no frame with the reply's notification id"
    return later


def read_kinds( row ):
    """Ensures: returns the set of record kinds in the persona's log."""
    return { e[ "kind" ] for e in read_envelopes( get_log_directory( row ) ) }


@run_with_one_rerun
def test_q1_an_urgent_message_in_a_turn_of_text_interrupts_relaunches_and_is_answered( tmp_path ):
    """
    Verify the urgent prefix on the socket interrupts a turn of text on the real engine.

    Ensures:
        - one `session.interrupt_exit`, a relaunch on the same conversation, the old turn's result `interrupted`
        - the next envelope opens with the bare interrupt block and the urgent message is answered
        - no `session.crashed` is written and the row's crash count is 0

    Raises:
        - AssertionError or Failed naming the clause that did not hold
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        row = spawn_the_chief_of_staff()
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                speak_to_persona( client, row, TEXT_PROMPT )
                wait_for_envelope( row, lambda e: "text_delta" in read_step( e ), FIRST_TEXT_SECONDS, "first frame of text (FIRST_TEXT_SECONDS)" )
                conversation = read_current_row( row[ "persona_id" ] )[ "conversation_id" ]
                speak_to_persona( client, row, URGENT_WORDS )
                wait_for_envelope( row, lambda e: e[ "kind" ] == "session.interrupt_exit", SETTLE_SECONDS, "session.interrupt_exit" )
                later = wait_for_reply_after_the_exit( client, row )
                envelopes = read_envelopes( get_log_directory( row ) )
                assert len( [ e for e in envelopes if e[ "kind" ] == "session.interrupt_exit" ] ) == 1
                assert any( e[ "kind" ] == "engine.frame" and e[ "data" ][ "raw" ].get( "result", {} ).get( "error" ) == "interrupted" for e in envelopes )
                assert [ e[ "data" ][ "conversation_id" ] for e in envelopes if e[ "kind" ] == "session.respawn" ] == [ conversation ]
                stdin = [ e for e in later if e[ "kind" ] == "engine.stdin" ]
                assert INTERRUPT_BARE in stdin[ 0 ][ "data" ][ "raw" ][ "message" ][ "content" ]
                assert "session.crashed" not in read_kinds( row ) and read_current_row( row[ "persona_id" ] )[ "crash_count" ] == 0
        finally:
            stop_persona( row[ "persona_id" ] )
