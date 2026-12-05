import unittest

from uhw_kernel.lupin_compat import LISTENER_PREFIX

from uhw_kernel.socket_sign_in import ( ACCEPTED, AWAY, REFUSED, SignInGate, build_auth_message, build_refusal_card,
                             classify_sign_in_answer, find_sign_in_fault, read_sign_in )

CONFIG = """
[testing]
api_url = http://localhost:8000

[lupin]
email = Service.Account@lupin.deepily.ai
password = not-a-real-password

[half]
email = half@lupin.deepily.ai
"""


class ReadSignIn( unittest.TestCase ):

    def test_a_whole_section_is_read_and_the_address_lowered( self ):
        self.assertEqual( read_sign_in( CONFIG, "lupin" ), ( ( "service.account@lupin.deepily.ai", "not-a-real-password" ), None ) )

    def test_a_missing_section_is_named( self ):
        sign_in, sentence = read_sign_in( CONFIG, "absent" )
        self.assertIsNone( sign_in ); self.assertIn( "[absent]", sentence )

    def test_a_section_without_a_password_is_refused( self ):
        sign_in, sentence = read_sign_in( CONFIG, "half" )
        self.assertIsNone( sign_in ); self.assertIn( "both an email and a password", sentence )

    def test_a_section_with_no_sign_in_is_refused( self ):
        self.assertIsNone( read_sign_in( CONFIG, "testing" )[ 0 ] )

    def test_a_blank_or_misformed_name_is_refused( self ):
        for name in ( "", None, "Lupin", "lupin app", "-lupin" ):
            self.assertIsNone( read_sign_in( CONFIG, name )[ 0 ], name )

    def test_no_sentence_holds_the_password( self ):
        for name in ( "lupin", "absent", "half", "testing", "" ):
            self.assertNotIn( "not-a-real-password", read_sign_in( CONFIG, name )[ 1 ] or "" )

    def test_a_file_that_is_not_a_settings_file_is_refused( self ):
        self.assertIsNone( read_sign_in( "no section here\n", "lupin" )[ 0 ] )


class SignInFault( unittest.TestCase ):

    def test_a_service_account_passes( self ):
        self.assertIsNone( find_sign_in_fault( "service.account@lupin.deepily.ai", "owner@example.com", [ "owner@example.com" ] ) )

    def test_the_owners_account_is_refused_whatever_its_case( self ):
        self.assertIn( "owner's own account", find_sign_in_fault( "Owner@Example.com", " owner@example.com ", [] ) )

    def test_an_approvers_account_is_refused( self ):
        self.assertIn( "approver map", find_sign_in_fault( "second@example.com", "owner@example.com", [ "Second@Example.com" ] ) )

    def test_no_owner_file_does_not_match_an_address( self ):
        self.assertIsNone( find_sign_in_fault( "service.account@lupin.deepily.ai", "", [] ) )


class Answers( unittest.TestCase ):

    def test_a_token_is_accepted( self ):
        self.assertEqual( classify_sign_in_answer( 200, True ), ACCEPTED )

    def test_three_statuses_are_refusals( self ):
        for status in ( 401, 403, 429 ): self.assertEqual( classify_sign_in_answer( status, False ), REFUSED )

    def test_everything_else_is_away( self ):
        for status in ( None, 500, 502, 503, 404 ): self.assertEqual( classify_sign_in_answer( status, False ), AWAY )

    def test_an_accepted_status_without_a_token_is_away( self ):
        self.assertEqual( classify_sign_in_answer( 200, False ), AWAY )


class Gate( unittest.TestCase ):

    def test_open_until_a_refusal_and_told_once( self ):
        gate = SignInGate()
        self.assertTrue( gate.may_try() )
        self.assertFalse( gate.note_answer( AWAY ) ); self.assertTrue( gate.may_try() )
        self.assertTrue( gate.note_answer( REFUSED, 401 ) ); self.assertFalse( gate.may_try() )
        self.assertFalse( gate.note_answer( REFUSED, 401 ) )

    def test_an_accepted_answer_leaves_it_open( self ):
        gate = SignInGate()
        self.assertFalse( gate.note_answer( ACCEPTED, 200 ) ); self.assertTrue( gate.may_try() )

    def test_a_reset_opens_it_and_a_new_refusal_is_told_again( self ):
        gate = SignInGate(); gate.note_answer( REFUSED, 429 ); gate.reset()
        self.assertTrue( gate.may_try() ); self.assertTrue( gate.note_answer( REFUSED, 401 ) )


class Words( unittest.TestCase ):

    def test_the_card_names_the_section_and_the_status_only( self ):
        card = build_refusal_card( "lupin", 401 )
        self.assertIn( "[lupin]", card ); self.assertIn( "HTTP 401", card ); self.assertNotIn( "@", card )

    def test_the_first_message_has_four_fields( self ):
        message = build_auth_message( "Bearer t", LISTENER_PREFIX + "0b5e7ab1" )
        self.assertEqual( sorted( message ), [ "session_id", "subscribed_events", "token", "type" ] )
        self.assertEqual( message[ "type" ], "auth_request" )


if __name__ == "__main__":
    unittest.main()
