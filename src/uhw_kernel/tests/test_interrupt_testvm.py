"""
Test VM tests of the interrupt and the operator's hold on a real engine.

Each test starts a kernel on a copy of the test account's settings. It speaks to the chief of staff over its socket, as the human does. So nothing reaches the owner. Each waits for `/health` and reruns once on a refused or reset connection. All carry the `testvm` marker and are deselected by default. Run them one at a time via `bash -ic`.
"""
import time

import pytest

from uhw_kernel import cli
from uhw_kernel.inbox import INTERRUPT_BARE, INTERRUPT_BODY
from uhw_kernel.tests.process_support import is_gone_or_zombie, list_descendants
from uhw_kernel.tests.signed_in_client import SignedInClient, run_test_account_kernel, run_with_one_rerun
from uhw_kernel.tests.test_inbound_testvm import SOCKET_SECONDS, get_log_directory, speak_to_persona, wait_for_records
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

FIRST_TEXT_SECONDS = 60                 # the first frame of text came at 2.3 s in probe 2
TOOL_STEP_SECONDS  = 60                 # the tool step opened at 6.7 s and at 2.7 s in probe 1
SETTLE_SECONDS     = 60                 # how long an interrupted engine and its relaunch may take to be idle
SLEEP_COMMAND      = "sleep 120"
TEXT_PROMPT        = "Count slowly from 1 to 300, one number on each line, and use no tool."
SLEEP_PROMPT       = ( f"Run exactly one shell command as a single tool call, in the current directory: `{SLEEP_COMMAND}`. Run it in the "
                       "foreground and wait for it to finish; do not run it in the background, do not shorten it, and call no other tool. "
                       "When it has finished, reply with the one word DONE." )        # probe 1's prompt, mirrored and never imported
URGENT_WORDS       = "!Reply with the single word received, and nothing else. Use no tool."
LIFTING_WORDS      = "Reply with the single word lifted, and nothing else. Use no tool."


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


def wait_for_row( persona_id, matches, seconds, what ):
    """Ensures: returns the row once `matches( row )` holds; fails naming `what` after `seconds`."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        row = read_current_row( persona_id )
        if matches( row ): return row
        time.sleep( 0.5 )
    pytest.fail( f"no {what} within {seconds} seconds" )


def wait_for_sleeping_tool( row ):
    """
    Wait for the sleeping command's tool step to be open and its process to be running.

    Ensures:
        - returns the processes below the engine while the step is open

    Raises:
        - AssertionError when the model wrote any command line other than the one asked for
        - Failed when the step or the process is not seen within TOOL_STEP_SECONDS
    """
    step    = read_step( wait_for_envelope( row, lambda e: read_step( e ).get( "step_type" ) == "tool" and read_step( e ).get( "state" ) == "ACTIVE",
                                            TOOL_STEP_SECONDS, "open tool step" ) )
    command = step.get( "tool_info", {} ).get( "parameters", {} ).get( "CommandLine" )
    assert command == SLEEP_COMMAND, f"the model wrote the command line {command!r}, not {SLEEP_COMMAND!r}"
    deadline = time.monotonic() + TOOL_STEP_SECONDS
    while time.monotonic() < deadline:
        found = list_descendants( read_current_row( row[ "persona_id" ] )[ "process_id" ] )
        if any( line.endswith( SLEEP_COMMAND ) for _, line in found ): return found
        time.sleep( 0.5 )
    pytest.fail( f"no `{SLEEP_COMMAND}` process below the engine within {TOOL_STEP_SECONDS} seconds" )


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
                heard = read_envelopes( get_log_directory( row ) )[ -1 ][ "sequence" ]     # the first turn's text is in the log already
                speak_to_persona( client, row, TEXT_PROMPT )
                wait_for_envelope( row, lambda e: "text_delta" in read_step( e ) and e[ "sequence" ] > heard, FIRST_TEXT_SECONDS, "first frame of text (FIRST_TEXT_SECONDS)" )
                conversation = read_current_row( row[ "persona_id" ] )[ "conversation_id" ]
                speak_to_persona( client, row, URGENT_WORDS )
                wait_for_envelope( row, lambda e: e[ "kind" ] == "session.interrupt_exit", SETTLE_SECONDS, "session.interrupt_exit" )
                later     = wait_for_reply_after_the_exit( client, row )
                envelopes = read_envelopes( get_log_directory( row ) )
                assert len( [ e for e in envelopes if e[ "kind" ] == "session.interrupt_exit" ] ) == 1
                assert any( e[ "kind" ] == "engine.frame" and e[ "data" ][ "raw" ].get( "result", {} ).get( "error" ) == "interrupted" for e in envelopes )
                assert [ e[ "data" ][ "conversation_id" ] for e in envelopes if e[ "kind" ] == "session.respawn" ] == [ conversation ]
                stdin = [ e for e in later if e[ "kind" ] == "engine.stdin" ]
                assert INTERRUPT_BARE in stdin[ 0 ][ "data" ][ "raw" ][ "message" ][ "content" ]
                assert "session.crashed" not in read_kinds( row ) and read_current_row( row[ "persona_id" ] )[ "crash_count" ] == 0
        finally:
            stop_persona( row[ "persona_id" ] )


@run_with_one_rerun
def test_q2_an_urgent_message_during_a_tool_names_the_tool_and_ends_the_command( tmp_path ):
    """
    Verify an urgent message during a sleeping command ends it and names the tool.

    Ensures:
        - the next envelope opens with the block naming `run_command`, and the exit was not forced
        - no process the engine had started is still alive
        - the seconds from the signal to the exit are printed for the build log

    Raises:
        - AssertionError or Failed naming the clause that did not hold
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        row = spawn_the_chief_of_staff()
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                speak_to_persona( client, row, SLEEP_PROMPT )
                started = wait_for_sleeping_tool( row )
                speak_to_persona( client, row, URGENT_WORDS )
                exit_record = wait_for_envelope( row, lambda e: e[ "kind" ] == "session.interrupt_exit", SETTLE_SECONDS, "session.interrupt_exit" )[ "data" ]
                alive       = [ ( pid, line ) for pid, line in started if not is_gone_or_zombie( pid ) ]      # before the reply's wait, in which a survivor could end by itself
                assert alive == [], f"still alive after the exit: {alive}"
                later       = wait_for_reply_after_the_exit( client, row )
                print( f"Q2 interrupt exit: {exit_record}" )
                assert exit_record[ "forced" ] is False, exit_record
                stdin = [ e for e in later if e[ "kind" ] == "engine.stdin" ]
                assert INTERRUPT_BODY.format( tool="run_command" ) in stdin[ 0 ][ "data" ][ "raw" ][ "message" ][ "content" ]
        finally:
            stop_persona( row[ "persona_id" ] )


@run_with_one_rerun
def test_q4_the_operators_interrupt_holds_a_busy_engine_until_a_person_speaks( tmp_path ):
    """
    Verify the operator's default hold and its lift by a person's words.

    Ensures:
        - `session.interrupt` by `operator`, the hold on the row, and the hold gone once the person speaks
        - the next envelope opens with the operator's interrupt block

    Raises:
        - AssertionError or Failed naming the clause that did not hold
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                speak_to_persona( client, row, SLEEP_PROMPT )
                wait_for_sleeping_tool( row )
                status, answer = cli.call_kernel( "POST", f"/personas/{persona_id}/interrupt", body={} )
                assert status == 200 and answer[ "interrupted" ] is True, ( status, answer )
                held = wait_for_row( persona_id, lambda current: current[ "state" ] == "idle", SETTLE_SECONDS, "idle persona after the interrupt" )
                assert held[ "hold" ] is not None and held[ "hold" ][ "by" ] == "operator", held[ "hold" ]
                causes = [ e[ "data" ][ "cause" ] for e in read_envelopes( get_log_directory( row ) ) if e[ "kind" ] == "session.interrupt" ]
                assert causes == [ "operator" ], causes
                heard = read_envelopes( get_log_directory( row ) )[ -1 ][ "sequence" ]
                speak_to_persona( client, row, LIFTING_WORDS )
                wait_for_row( persona_id, lambda current: current[ "hold" ] is None, SETTLE_SECONDS, "lifted hold" )
                opened = wait_for_envelope( row, lambda e: e[ "kind" ] == "engine.stdin" and e[ "sequence" ] > heard, SETTLE_SECONDS, "envelope after the lifting words" )
                assert "interrupted by the operator" in opened[ "data" ][ "raw" ][ "message" ][ "content" ]
        finally:
            stop_persona( persona_id )
