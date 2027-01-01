"""
Test VM tests of the stored conversation on a real engine.

A persona is answered on its stored conversation after the kernel's stop and start and after its engine's crash. A conversation the engine does not have is a mismatch, and a refusal for any other cause stays a refused launch. Each kernel runs on a copy of the test account's settings, so nothing reaches the owner. All carry the `testvm` marker and are deselected by default. Run them one at a time via `bash -ic`, with no other kernel on the host.
"""
import contextlib
import os
import re
import secrets
import shutil
import tempfile
import time
import uuid
from pathlib import Path

import pytest

from uhw_kernel.card_post import read_owner_address
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.kernel_service import SOCKET_NAME, get_kernel_directory
from uhw_kernel.manager_advice import ALERT, CARD_LEVELS
from uhw_kernel.registry import Registry
from uhw_kernel.tests.lifecycle_support import ( has_turn_ended, kill_in_turn, read_row, run_kernel_under_its_unit, send, start_unit, stop_unit,
                                                 wait_for )
from uhw_kernel.tests.lupin_clone import require_checkout_unchanged
from uhw_kernel.tests.signed_in_client import ( SOCKET_VARIABLE, SignedInClient, build_test_account_root, read_notification, read_test_account,
                                                run_test_account_kernel, run_with_one_rerun, start_kernel, wait_for_health )
from uhw_kernel.tests.test_inbound_testvm import get_log_directory
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, spawn_the_chief_of_staff, stop_persona
from uhw_kernel.tests.test_restart_testvm import dismiss_personas
from uhw_kernel.tests.test_tool_turns_testvm import read_result_words

pytestmark = pytest.mark.testvm

PRESENT_PROMPT   = "Reply with the single word received, and nothing else. Use no tool."
RECALL_PROMPT    = "What was the first thing I asked you? Quote it. Use no tool."
NO_ALERT_SECONDS = 30                                  # how long no alert card may arrive (the plan's reading)
ANSWER_SECONDS   = 30                                  # how long a reply's or a card's frame may take to reach the client
BAD_MODEL        = "uhw-no-such-model-7731"            # the launch test's model the engine does not know


def build_first_prompt():
    """Ensures: returns a marker word and the first thing the persona is asked, which holds it."""
    marker = "uhwmark" + secrets.token_hex( 4 )
    return marker, f"Remember the word {marker}. Reply with the single word noted, and nothing else. Use no tool."


def run_answered_turn( client, row, text ):
    """
    Send one message and read it answered.

    Ensures:
        - returns the records of the turn, once a `voice.posted` among them has reached the signed-in client

    Raises:
        - AssertionError when the client receives no frame with the reply's notification id
        - Failed when no reply is posted within TURN_SECONDS
    """
    log_directory = Path( row[ "log_dir" ] )
    before        = len( read_envelopes( log_directory ) )
    send( row[ "persona_id" ], text )
    wait_for( lambda: any( e[ "kind" ] == "voice.posted" for e in read_envelopes( log_directory )[ before: ] ), TURN_SECONDS, "no reply was posted" )
    wait_for( lambda: has_turn_ended( row, before ), TURN_SECONDS, "the turn did not end" )
    turn   = read_envelopes( log_directory )[ before: ]
    posted = next( e[ "data" ] for e in turn if e[ "kind" ] == "voice.posted" )
    assert client.wait_for_notification( posted[ "notification_id" ], ANSWER_SECONDS ) is not None, "the signed-in client received no frame with the reply's notification id"
    return turn


def assert_stored_conversation( turn, conversation, engine_home, marker ):
    """
    Read the turn as one on the stored conversation.

    Ensures:
        - the engine's opening frame names `conversation`
        - the engine's transcript of it exists and holds the first message's marker

    Raises:
        - AssertionError naming the clause that did not hold
    """
    opened = [ e[ "data" ][ "raw" ].get( "conversation_id" ) for e in turn if e[ "kind" ] == "engine.frame" and e[ "data" ][ "raw" ].get( "event" ) == "init" ]
    assert opened == [ conversation ], f"the opening frames name {opened}, not the stored {conversation}"
    transcript = Path( adapter.build_transcript_path( str( engine_home ), conversation ) )
    assert transcript.is_file(), f"no transcript at {transcript}: the engine's folder is not where the adapter says"
    assert marker in transcript.read_text( encoding="utf-8", errors="replace" ), f"{transcript} does not hold the first message"


def find_alert( client, words ):
    """Ensures: returns the client's first alert card whose message matches `words`, or None."""
    priority = CARD_LEVELS[ ALERT ][ 0 ]
    with client.arrived: frames = list( client.frames )
    notes = [ read_notification( frame ) for frame in frames ]
    return next( ( note for note in notes if note and note.get( "priority" ) == priority and words.search( note.get( "message", "" ) ) ), None )


@contextlib.contextmanager
def keep_one_kernel_folder( work ):
    """
    Give a kernel folder that outlives a stop, on a copy of the test account's settings.

    Ensures:
        - yields the copy, the kernel's home, the folder under it and the account's address and password
        - `LUPIN_KERNEL_SOCKET` names that folder's socket for the block; the home is removed and lupin's checkout unchanged afterwards

    Raises:
        - AssertionError when lupin's checkout changed
    """
    email, password = read_test_account()
    wait_for_health()
    work                          = Path( work ) / secrets.token_hex( 3 )
    built                         = build_test_account_root( work, email )
    home                          = tempfile.mkdtemp( prefix="uhw-kernel-" )
    held                          = os.environ.get( SOCKET_VARIABLE )
    os.environ[ SOCKET_VARIABLE ] = os.path.join( get_kernel_directory( home ), SOCKET_NAME )
    try:
        with require_checkout_unchanged():
            yield { "work": work, "built": built, "home": home, "directory": Path( get_kernel_directory( home ) ),
                    "email": email, "password": password, "owner": read_owner_address( str( built[ "owner_file" ] ) ) }
    finally:
        if held is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:            os.environ[ SOCKET_VARIABLE ] = held
        shutil.rmtree( home, ignore_errors=True )


@run_with_one_rerun
def test_kernel_8_after_a_plain_stop_and_start_the_next_message_is_answered_on_the_stored_conversation( tmp_path ):
    """
    Verify the stored conversation across a stop and a start of the kernel's unit.

    Ensures:
        - the next message is answered, on an engine whose opening frame names the stored conversation
        - the engine's transcript of it holds the first message
        - the model's answer to what it was asked first is printed, and decides nothing

    Raises:
        - AssertionError naming the clause that did not hold
    """
    email, password = read_test_account()
    marker, first   = build_first_prompt()
    record          = {}
    with run_kernel_under_its_unit( tmp_path, record, "kernel-8-stop-record.json" ) as unit:
        with SignedInClient( email, password ) as client:
            row = spawn_the_chief_of_staff( is_stand_in=False )     # a unit kernel cannot be handed the stand-in
            unit.spawned.append( row[ "persona_id" ] )
            run_answered_turn( client, row, first )
            conversation = read_row( row[ "persona_id" ] )[ "conversation_id" ]
            stopped      = stop_unit()
            assert stopped.returncode == 0, stopped.stderr[ -500: ]
            start_unit()
            turn = run_answered_turn( client, row, PRESENT_PROMPT )
            assert_stored_conversation( turn, conversation, unit.home, marker )
            print( f"Kernel-8 after a stop, the model's answer to what it was asked first: {read_result_words( run_answered_turn( client, row, RECALL_PROMPT ) )}" )
            record[ "dismissal" ] = dismiss_personas( unit.spawned )


@run_with_one_rerun
def test_kernel_8_after_an_engine_crash_the_next_message_is_answered_on_the_stored_conversation( tmp_path ):
    """
    Verify the stored conversation across an engine killed in a turn.

    Ensures:
        - the next message is answered, on an engine whose opening frame names the stored conversation
        - the engine's transcript of it holds the first message
        - the model's answer to what it was asked first is printed, and decides nothing

    Raises:
        - AssertionError naming the clause that did not hold
    """
    marker, first = build_first_prompt()
    with run_test_account_kernel( tmp_path ) as kernel:
        with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
            row = spawn_the_chief_of_staff()
            try:
                run_answered_turn( client, row, first )
                conversation = read_row( row[ "persona_id" ] )[ "conversation_id" ]
                kill_in_turn( row )
                turn = run_answered_turn( client, row, PRESENT_PROMPT )
                assert_stored_conversation( turn, conversation, os.path.expanduser( "~" ), marker )
                print( f"Kernel-8 after a crash, the model's answer to what it was asked first: {read_result_words( run_answered_turn( client, row, RECALL_PROMPT ) )}" )
            finally:
                stop_persona( row[ "persona_id" ] )


@run_with_one_rerun
def test_kernel_8_a_stored_conversation_the_engine_does_not_have_is_a_mismatch_that_closes_the_row( tmp_path ):
    """
    Verify the `close` answer to a conversation the real engine does not have.

    Ensures:
        - one `session.resume_mismatch` with `got` null and `action` close, and one alert card naming the persona
        - the row is closed

    Raises:
        - AssertionError naming the clause that did not hold
    """
    unknown = str( uuid.uuid4() )
    words   = re.compile( rf"\S.* asked for conversation {unknown} and the engine does not have it\." )
    with keep_one_kernel_folder( tmp_path ) as kept:
        with SignedInClient( kept[ "email" ], kept[ "password" ] ) as client:
            with start_kernel( kept[ "work" ], kept[ "built" ], kept[ "home" ] ):
                row = spawn_the_chief_of_staff()
                run_answered_turn( client, row, PRESENT_PROMPT )
            registry = Registry( kept[ "directory" ] / "registry.json" )
            registry.load()                                                   # a new registry holds no row until it is read
            registry.update_row( row[ "persona_id" ], { "conversation_id": unknown } )
            with start_kernel( kept[ "work" ], kept[ "built" ], kept[ "home" ] ):
                before = len( read_envelopes( get_log_directory( row ) ) )
                send( row[ "persona_id" ], PRESENT_PROMPT )
                wait_for( lambda: read_row( row[ "persona_id" ] )[ "state" ] == "closed", TURN_SECONDS, "the row was not closed" )
                wait_for( lambda: find_alert( client, words ) is not None, ANSWER_SECONDS, "no alert card reached the client" )
                later    = read_envelopes( get_log_directory( row ) )[ before: ]
                mismatch = [ e[ "data" ] for e in later if e[ "kind" ] == "session.resume_mismatch" ]
                assert mismatch == [ { "requested": unknown, "got": None, "action": "close" } ], mismatch
                assert not [ e for e in later if e[ "kind" ] == "session.resume_deferred" ]


@run_with_one_rerun
def test_kernel_8_a_launch_refused_for_another_cause_stays_a_refused_launch_on_the_real_engine( tmp_path ):
    """
    Verify a model the engine does not know is no mismatch, though a conversation is stored.

    Ensures:
        - `session.launch_refused` and `session.resume_deferred`, no `session.resume_mismatch`
        - no alert card for the persona arrives within NO_ALERT_SECONDS, and the row is open

    Raises:
        - AssertionError naming the clause that did not hold
    """
    with keep_one_kernel_folder( tmp_path ) as kept:
        with SignedInClient( kept[ "email" ], kept[ "password" ] ) as client:
            with start_kernel( kept[ "work" ], kept[ "built" ], kept[ "home" ] ):
                row = spawn_the_chief_of_staff()
                run_answered_turn( client, row, PRESENT_PROMPT )
            manifest = kept[ "directory" ] / "personas" / row[ "persona_id" ] / "manifest.yaml"
            text     = manifest.read_text( encoding="utf-8" )
            changed  = re.sub( r"(?m)^model:.*$", f"model: {BAD_MODEL}", text )
            assert changed != text, "the rendered manifest has no `model:` line to change"
            manifest.write_text( changed, encoding="utf-8" )
            with start_kernel( kept[ "work" ], kept[ "built" ], kept[ "home" ] ):
                before = len( read_envelopes( get_log_directory( row ) ) )
                try:
                    send( row[ "persona_id" ], PRESENT_PROMPT )
                    kinds = lambda: [ e[ "kind" ] for e in read_envelopes( get_log_directory( row ) )[ before: ] ]
                    wait_for( lambda: "session.resume_deferred" in kinds(), TURN_SECONDS, "no `session.resume_deferred`" )
                    time.sleep( NO_ALERT_SECONDS )
                    assert "session.launch_refused" in kinds() and "session.resume_mismatch" not in kinds(), kinds()
                    assert find_alert( client, re.compile( r" asked for conversation " ) ) is None, "an alert card for a mismatch arrived"
                    assert read_row( row[ "persona_id" ] )[ "state" ] != "closed"
                finally:
                    stop_persona( row[ "persona_id" ] )
