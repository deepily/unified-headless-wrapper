"""
Unit tests for `socket_admission.py` admission rules and reconnect bounds.

Covers account address formatting, live answer filtering, voice name checks, and socket retention across persona states. Also verifies that reconnect delay bounds match `lupin_listener.BaseWebSocketListener`.
"""
import re
import unittest
from unittest import mock

from uhw_kernel import lupin_listener
from uhw_kernel.socket_admission import ( CLOSED, ENGINE_WORDS, TEST_VOICE_NAME, asks_for_owed_answers, build_account_address, get_reconnect_bounds,
                                          holds_socket, list_account_addresses, takes_live_answer )
from uhw_kernel.registry import STATES as REGISTRY_STATES

STATES = ( "provisioning", "idle", "busy", "awaiting_human", "quota_blocked", "login_held", "interrupting", "respawning", "respinning", "dismissing", "hibernated", "closed" )
ANSWER = { "notification_id": "0f4c2a9e-1111-4222-8333-444455556666", "response_value": "yes", "timestamp": "2026-12-04T21:50:00+00:00",
           "time_display": "21:50", "date_display": "2026-12-04" }


class TheAccountAPersonsMessageIsAddressedTo( unittest.TestCase ):

    """
    Verify account address formatting, enumeration, and input validation.

    Covers build_account_address and list_account_addresses across engines and projects. Checks deduplication of repeated projects and ValueError on invalid engine words or empty projects.
    """
    def test_the_address_is_the_personas_sender_up_to_its_hash( self ):
        """
        Verify that build_account_address matches the persona sender prefix before the hash.

        Ensures:
            - build_account_address("agy", "lupin") equals the portion of the sender before "#".

        Raises:
            - AssertionError when the built address differs from the expected sender prefix.
        """
        sender = "agy@lupin.deepily.ai#a3ad84a8"
        self.assertEqual( build_account_address( "agy", "lupin" ), sender.split( "#" )[ 0 ] )

    def test_each_engine_has_its_own_address_in_a_project( self ):
        """
        Verify that list_account_addresses returns one address per engine for a project.

        Ensures:
            - Asserts `list_account_addresses` returns `agy@lupin.deepily.ai` and `jetski@lupin.deepily.ai` for project `lupin`.

        Raises:
            - AssertionError when the returned address list does not match the expected addresses.
        """
        self.assertEqual( list_account_addresses( [ "lupin" ] ), [ "agy@lupin.deepily.ai", "jetski@lupin.deepily.ai" ] )

    def test_one_account_serves_every_persona_of_an_engine_in_a_project( self ):
        """
        Verify that one account resolves to one address per engine persona.

        Ensures:
            - The address count for a single project account matches the number of engine words.

        Raises:
            - AssertionError when the address count does not match the number of engine words.
        """
        self.assertEqual( len( list_account_addresses( [ "lupin", "lupin" ] ) ), len( ENGINE_WORDS ) )

    def test_each_project_needs_its_own_accounts( self ):
        """
        Verify that list_account_addresses returns separate accounts for each project.

        Ensures:
            - Asserts that list_account_addresses returns agy and jetski addresses for both projects.

        Raises:
            - AssertionError when the returned addresses do not match the expected sorted list.
        """
        self.assertEqual( list_account_addresses( [ "lupin", "lookml" ] ),
                          [ "agy@lookml.deepily.ai", "agy@lupin.deepily.ai", "jetski@lookml.deepily.ai", "jetski@lupin.deepily.ai" ] )

    def test_the_service_accounts_word_is_no_engines( self ):
        """
        Verify build_account_address raises ValueError for "service.account" and "lupin".

        Ensures:
            - Calling build_account_address with "service.account" and "lupin" raises ValueError.

        Raises:
            - AssertionError when build_account_address does not raise ValueError.
        """
        with self.assertRaises( ValueError ): build_account_address( "service.account", "lupin" )

    def test_an_empty_project_is_refused( self ):
        """
        Verify that build_account_address rejects an empty or None project.

        Ensures:
            - build_account_address raises ValueError for an empty string and for None.

        Raises:
            - AssertionError when build_account_address does not raise ValueError.
        """
        for project in ( "", None ):
            with self.assertRaises( ValueError ): build_account_address( "agy", project )


class ALiveAnswer( unittest.TestCase ):

    """
    Tests admission rules for live answer frames via takes_live_answer.

    Covers asker matching on job_id, required notification_id and response_value fields, non-text responses, and unreadable frames.
    """
    def test_the_frame_as_lupin_sends_it_names_no_asker_and_is_taken( self ):
        """
        Verify that a Lupin answer frame omits job_id and is accepted.

        Ensures:
            - The answer frame does not contain a job_id key.
            - takes_live_answer returns True for the frame and a sample job ID.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertNotIn( "job_id", ANSWER )
        self.assertTrue( takes_live_answer( ANSWER, "a3ad84a8" ) )

    def test_an_empty_asker_is_no_asker( self ):
        """
        Verify takes_live_answer accepts a payload with an empty job_id.

        Ensures:
            - takes_live_answer returns True when job_id is an empty string.

        Raises:
            - AssertionError when takes_live_answer returns a falsy value.
        """
        self.assertTrue( takes_live_answer( { **ANSWER, "job_id": "" }, "a3ad84a8" ) )

    def test_a_frame_that_names_this_persona_is_taken( self ):
        """
        Verify that a live answer frame matching the job ID is accepted.

        Ensures:
            - `takes_live_answer` returns True when the frame's `job_id` matches the target ID.

        Raises:
            - AssertionError when `takes_live_answer` returns False.
        """
        self.assertTrue( takes_live_answer( { **ANSWER, "job_id": "a3ad84a8" }, "a3ad84a8" ) )

    def test_a_frame_that_names_another_asker_is_passed_over( self ):
        """
        Verify that takes_live_answer rejects a frame addressed to a different job.

        Ensures:
            - takes_live_answer returns False when the frame job_id differs from the expected job ID.

        Raises:
            - nothing
        """
        self.assertFalse( takes_live_answer( { **ANSWER, "job_id": "96383f5a" }, "a3ad84a8" ) )

    def test_a_frame_with_no_notification_identifier_is_passed_over( self ):
        """
        Verify takes_live_answer rejects frames with missing or non-string notification IDs.

        Ensures:
            - takes_live_answer returns False for None, empty string, and integer notification_id values.

        Raises:
            - AssertionError when takes_live_answer accepts a frame with an invalid notification_id.
        """
        for identifier in ( None, "", 7 ):
            self.assertFalse( takes_live_answer( { **ANSWER, "notification_id": identifier }, "a3ad84a8" ) )

    def test_a_frame_with_no_answer_is_passed_over( self ):
        """
        Verify that takes_live_answer rejects a frame with a None response_value.

        Ensures:
            - takes_live_answer returns False when response_value is None.

        Raises:
            - AssertionError when takes_live_answer returns a truthy value.
        """
        self.assertFalse( takes_live_answer( { **ANSWER, "response_value": None }, "a3ad84a8" ) )

    def test_an_answer_that_is_not_text_is_still_an_answer( self ):
        """
        Verify takes_live_answer accepts a non-text response_value.

        Ensures:
            - takes_live_answer returns True when response_value is a dict.

        Raises:
            - AssertionError when takes_live_answer returns False.
        """
        self.assertTrue( takes_live_answer( { **ANSWER, "response_value": { "value": "yes" } }, "a3ad84a8" ) )

    def test_a_frame_that_cannot_be_read_is_passed_over( self ):
        """
        Verify takes_live_answer rejects unreadable frame payloads.

        Ensures:
            - takes_live_answer returns False for None, string, and list inputs.

        Raises:
            - AssertionError when takes_live_answer returns a truthy value.
        """
        for data in ( None, "notification_responded", [] ):
            self.assertFalse( takes_live_answer( data, "a3ad84a8" ) )


class TheVoiceName( unittest.TestCase ):

    """
    Tests `asks_for_owed_answers` and the format of the test voice name.

    Verifies that missing or empty voice names do not ask for owed answers. Checks that the test voice name asks for owed answers and uses lowercase alphanumeric words separated by single spaces.
    """
    def test_a_persona_with_no_voice_name_asks_for_nothing( self ):
        """
        Verify asks_for_owed_answers returns False for None or an empty voice name.

        Ensures:
            - asks_for_owed_answers returns False when given None or "".

        Raises:
            - AssertionError when asks_for_owed_answers returns a truthy value for None or "".
        """
        for name in ( None, "" ):
            self.assertFalse( asks_for_owed_answers( name ) )

    def test_the_tests_name_asks( self ):
        """
        Verify that the test voice name asks for owed answers.

        Ensures:
            - Asserts that `asks_for_owed_answers` returns true for the test voice name.

        Raises:
            - AssertionError when `asks_for_owed_answers` returns a falsy value.
        """
        self.assertTrue( asks_for_owed_answers( TEST_VOICE_NAME ) )

    def test_the_tests_name_is_in_key_form( self ):
        """
        Verify that the test voice name uses lowercase alphanumeric key form.

        Ensures:
            - The test voice name consists of space-separated lowercase alphanumeric tokens.

        Raises:
            - AssertionError when the test voice name does not match the key pattern.
        """
        self.assertRegex( TEST_VOICE_NAME, re.compile( r"^[a-z0-9]+( [a-z0-9]+)*$" ) )


class WhichPersonasHoldASocket( unittest.TestCase ):

    """
    Verify which persona states hold a socket.

    Checks that every state except closed holds a socket, including hibernated. Also verifies that the checked states match the registry states.
    """
    def test_every_state_but_closed_holds_one( self ):
        """
        Verify that every state except closed holds a socket.

        Ensures:
            - `holds_socket` returns false only for the closed state across all defined states.

        Raises:
            - AssertionError when any other state fails to hold a socket or closed holds one.
        """
        self.assertEqual( [ state for state in STATES if not holds_socket( state ) ], [ CLOSED ] )

    def test_a_hibernated_persona_holds_one( self ):
        """
        Verify that a hibernated persona holds a socket.

        Ensures:
            - Asserts that `holds_socket("hibernated")` returns True.

        Raises:
            - AssertionError when `holds_socket("hibernated")` does not return a truthy value.
        """
        self.assertTrue( holds_socket( "hibernated" ) )

    def test_the_states_are_the_registrys( self ):
        """
        Verify that the module state sequence matches the registry state sequence.

        Ensures:
            - The tuple of module states equals the tuple of registry states.

        Raises:
            - AssertionError when the two state sequences differ.
        """
        self.assertEqual( tuple( STATES ), tuple( REGISTRY_STATES ) )


class TheReconnectWaits( unittest.TestCase ):

    """
    Verify reconnect backoff bounds and parity with BaseWebSocketListener.

    Checks exponential growth, the ten-second cap, invalid attempt rejection, and alignment with BaseWebSocketListener._get_next_delay.
    """
    def test_the_first_wait_is_between_one_and_two_seconds( self ):
        """
        Verify that the first reconnect wait bounds are one to two seconds.

        Ensures:
            - get_reconnect_bounds(1) returns (1.0, 2.0).

        Raises:
            - AssertionError when get_reconnect_bounds(1) does not return (1.0, 2.0).
        """
        self.assertEqual( get_reconnect_bounds( 1 ), ( 1.0, 2.0 ) )

    def test_the_base_doubles_to_four_and_eight( self ):
        """
        Verify that reconnect upper bounds double to 4.0 and 8.0 on attempts 2 and 3.

        Ensures:
            - The second element of get_reconnect_bounds equals 4.0 for attempt 2 and 8.0 for attempt 3.

        Raises:
            - AssertionError when the returned bounds do not match [4.0, 8.0].
        """
        self.assertEqual( [ get_reconnect_bounds( attempt )[ 1 ] for attempt in ( 2, 3 ) ], [ 4.0, 8.0 ] )

    def test_no_wait_is_longer_than_ten_seconds( self ):
        """
        Verify reconnect bounds cap at 5.0 to 10.0 seconds for attempt 4 and higher.

        Ensures:
            - Reconnect bounds equal (5.0, 10.0) for attempts 4, 5, 50, and 5000.

        Raises:
            - AssertionError when any tested attempt returns bounds other than (5.0, 10.0).
        """
        self.assertEqual( { get_reconnect_bounds( attempt ) for attempt in ( 4, 5, 50, 5000 ) }, { ( 5.0, 10.0 ) } )

    def test_an_attempt_below_one_is_refused( self ):
        """
        Verify get_reconnect_bounds rejects invalid attempt values.

        Ensures:
            - get_reconnect_bounds raises ValueError for 0, -1, 1.5, and True.

        Raises:
            - nothing
        """
        for attempt in ( 0, -1, 1.5, True ):
            with self.assertRaises( ValueError ): get_reconnect_bounds( attempt )

    def test_the_bounds_are_the_copied_listeners_own( self ):
        """
        Verify reconnect bounds match BaseWebSocketListener._get_next_delay() extremes.

        Patches random.uniform to return its lower and upper bound across attempts 1, 2, 3, 4, 5, and 50.

        Ensures:
            - get_reconnect_bounds(attempt) matches the listener's delay extremes for each tested attempt.

        Raises:
            - AssertionError when get_reconnect_bounds(attempt) differs from the listener's delay extremes.
        """
        listener = object.__new__( lupin_listener.BaseWebSocketListener )
        for attempt in ( 1, 2, 3, 4, 5, 50 ):
            listener._attempt = attempt
            waits = []
            for pick in ( min, max ):
                with mock.patch.object( lupin_listener.random, "uniform", lambda low, high, pick=pick: pick( low, high ) ):
                    waits.append( listener._get_next_delay() )
            self.assertEqual( tuple( waits ), get_reconnect_bounds( attempt ) )


if __name__ == "__main__":
    unittest.main()
