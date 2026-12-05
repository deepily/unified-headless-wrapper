"""Tests of `socket_admission.py`, the rulings of 2026-12-05 (row 239 of "Outstanding actions"), copied from the amendment, with one added: the bounds are the copied listener's own."""
import re
import unittest
from unittest import mock

from uhw_kernel import lupin_listener
from uhw_kernel.socket_admission import ( CLOSED, ENGINE_WORDS, TEST_VOICE_NAME, asks_for_owed_answers, build_account_address, get_reconnect_bounds,
                                          holds_socket, list_account_addresses, takes_live_answer )
from uhw_kernel.registry import STATES as REGISTRY_STATES

STATES = ( "provisioning", "idle", "busy", "awaiting_human", "interrupting", "respawning", "respinning", "dismissing", "hibernated", "closed" )
ANSWER = { "notification_id": "0f4c2a9e-1111-4222-8333-444455556666", "response_value": "yes", "timestamp": "2026-12-04T21:50:00+00:00",
           "time_display": "21:50", "date_display": "2026-12-04" }


class TheAccountAPersonsMessageIsAddressedTo( unittest.TestCase ):

    def test_the_address_is_the_personas_sender_up_to_its_hash( self ):
        sender = "agy@lupin.deepily.ai#a3ad84a8"
        self.assertEqual( build_account_address( "agy", "lupin" ), sender.split( "#" )[ 0 ] )

    def test_each_engine_has_its_own_address_in_a_project( self ):
        self.assertEqual( list_account_addresses( [ "lupin" ] ), [ "agy@lupin.deepily.ai", "jetski@lupin.deepily.ai" ] )

    def test_one_account_serves_every_persona_of_an_engine_in_a_project( self ):
        self.assertEqual( len( list_account_addresses( [ "lupin", "lupin" ] ) ), len( ENGINE_WORDS ) )

    def test_each_project_needs_its_own_accounts( self ):
        self.assertEqual( list_account_addresses( [ "lupin", "lookml" ] ),
                          [ "agy@lookml.deepily.ai", "agy@lupin.deepily.ai", "jetski@lookml.deepily.ai", "jetski@lupin.deepily.ai" ] )

    def test_the_service_accounts_word_is_no_engines( self ):
        with self.assertRaises( ValueError ): build_account_address( "service.account", "lupin" )

    def test_an_empty_project_is_refused( self ):
        for project in ( "", None ):
            with self.assertRaises( ValueError ): build_account_address( "agy", project )


class ALiveAnswer( unittest.TestCase ):

    def test_the_frame_as_lupin_sends_it_names_no_asker_and_is_taken( self ):
        self.assertNotIn( "job_id", ANSWER )
        self.assertTrue( takes_live_answer( ANSWER, "a3ad84a8" ) )

    def test_an_empty_asker_is_no_asker( self ):
        self.assertTrue( takes_live_answer( { **ANSWER, "job_id": "" }, "a3ad84a8" ) )

    def test_a_frame_that_names_this_persona_is_taken( self ):
        self.assertTrue( takes_live_answer( { **ANSWER, "job_id": "a3ad84a8" }, "a3ad84a8" ) )

    def test_a_frame_that_names_another_asker_is_passed_over( self ):
        self.assertFalse( takes_live_answer( { **ANSWER, "job_id": "96383f5a" }, "a3ad84a8" ) )

    def test_a_frame_with_no_notification_identifier_is_passed_over( self ):
        for identifier in ( None, "", 7 ):
            self.assertFalse( takes_live_answer( { **ANSWER, "notification_id": identifier }, "a3ad84a8" ) )

    def test_a_frame_with_no_answer_is_passed_over( self ):
        self.assertFalse( takes_live_answer( { **ANSWER, "response_value": None }, "a3ad84a8" ) )

    def test_an_answer_that_is_not_text_is_still_an_answer( self ):
        self.assertTrue( takes_live_answer( { **ANSWER, "response_value": { "value": "yes" } }, "a3ad84a8" ) )

    def test_a_frame_that_cannot_be_read_is_passed_over( self ):
        for data in ( None, "notification_responded", [] ):
            self.assertFalse( takes_live_answer( data, "a3ad84a8" ) )


class TheVoiceName( unittest.TestCase ):

    def test_a_persona_with_no_voice_name_asks_for_nothing( self ):
        for name in ( None, "" ):
            self.assertFalse( asks_for_owed_answers( name ) )

    def test_the_tests_name_asks( self ):
        self.assertTrue( asks_for_owed_answers( TEST_VOICE_NAME ) )

    def test_the_tests_name_is_in_key_form( self ):
        self.assertRegex( TEST_VOICE_NAME, re.compile( r"^[a-z0-9]+( [a-z0-9]+)*$" ) )


class WhichPersonasHoldASocket( unittest.TestCase ):

    def test_every_state_but_closed_holds_one( self ):
        self.assertEqual( [ state for state in STATES if not holds_socket( state ) ], [ CLOSED ] )

    def test_a_hibernated_persona_holds_one( self ):
        self.assertTrue( holds_socket( "hibernated" ) )

    def test_the_states_are_the_registrys( self ):
        self.assertEqual( tuple( STATES ), tuple( REGISTRY_STATES ) )


class TheReconnectWaits( unittest.TestCase ):

    def test_the_first_wait_is_between_one_and_two_seconds( self ):
        self.assertEqual( get_reconnect_bounds( 1 ), ( 1.0, 2.0 ) )

    def test_the_base_doubles_to_four_and_eight( self ):
        self.assertEqual( [ get_reconnect_bounds( attempt )[ 1 ] for attempt in ( 2, 3 ) ], [ 4.0, 8.0 ] )

    def test_no_wait_is_longer_than_ten_seconds( self ):
        self.assertEqual( { get_reconnect_bounds( attempt ) for attempt in ( 4, 5, 50, 5000 ) }, { ( 5.0, 10.0 ) } )

    def test_an_attempt_below_one_is_refused( self ):
        for attempt in ( 0, -1, 1.5, True ):
            with self.assertRaises( ValueError ): get_reconnect_bounds( attempt )

    def test_the_bounds_are_the_copied_listeners_own( self ):
        listener = object.__new__( lupin_listener.BaseWebSocketListener )
        for attempt in ( 1, 2, 3, 4, 5, 50 ):
            listener._attempt = attempt
            waits = []
            for fraction in ( 0.5, 1.0 ):
                with mock.patch.object( lupin_listener.random, "uniform", lambda low, high, fraction=fraction: fraction ):
                    waits.append( listener._get_next_delay() )
            self.assertEqual( tuple( waits ), get_reconnect_bounds( attempt ) )


if __name__ == "__main__":
    unittest.main()
