"""
Unit tests for socket sign-in configuration, gating, and message formatting.

Covers credential reading, account fault checks, and HTTP answer classification in uhw_kernel.socket_sign_in. Also verifies SignInGate state transitions, refusal cards, and authentication request payloads.
"""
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

    """
    Tests reading sign-in credentials from configuration text with read_sign_in.

    Covers valid sections, lowercased addresses, missing or incomplete sections, invalid names, malformed input, and password omission from error messages.
    """
    def test_a_whole_section_is_read_and_the_address_lowered( self ):
        """
        Verify `read_sign_in` returns the lowered address and password with no error.

        Ensures:
            - `read_sign_in` returns the lowered address, password, and `None` error for `lupin`.

        Raises:
            - AssertionError when the returned tuple does not match the expected value.
        """
        self.assertEqual( read_sign_in( CONFIG, "lupin" ), ( ( "service.account@lupin.deepily.ai", "not-a-real-password" ), None ) )

    def test_a_missing_section_is_named( self ):
        """
        Verify read_sign_in reports a missing section by name.

        Ensures:
            - read_sign_in returns None for an absent section.
            - The returned message names the missing section in brackets.

        Raises:
            - nothing
        """
        sign_in, sentence = read_sign_in( CONFIG, "absent" )
        self.assertIsNone( sign_in ); self.assertIn( "[absent]", sentence )

    def test_a_section_without_a_password_is_refused( self ):
        """
        Verify that read_sign_in refuses a config section missing a password.

        Ensures:
            - read_sign_in returns None for the "half" section.
            - The returned message mentions both an email and a password.

        Raises:
            - AssertionError when the section is accepted or the message lacks the expected text.
        """
        sign_in, sentence = read_sign_in( CONFIG, "half" )
        self.assertIsNone( sign_in ); self.assertIn( "both an email and a password", sentence )

    def test_a_section_with_no_sign_in_is_refused( self ):
        """
        Verify read_sign_in returns None as its first element for a section without sign-in.

        Ensures:
            - The first element returned by read_sign_in for the testing section is None.

        Raises:
            - AssertionError when the first element returned by read_sign_in is not None.
        """
        self.assertIsNone( read_sign_in( CONFIG, "testing" )[ 0 ] )

    def test_a_blank_or_misformed_name_is_refused( self ):
        """
        Verify read_sign_in refuses blank and misformed names.

        Ensures:
            - read_sign_in returns None as the first element for empty, None, uppercase, spaced, and hyphen-prefixed names.

        Raises:
            - AssertionError when read_sign_in accepts a blank or misformed name.
        """
        for name in ( "", None, "Lupin", "lupin app", "-lupin" ):
            self.assertIsNone( read_sign_in( CONFIG, name )[ 0 ], name )

    def test_no_sentence_holds_the_password( self ):
        """
        Verify that no sign-in sentence contains the test password.

        Checks the second element returned by read_sign_in across five fixture account names.

        Ensures:
            - Every tested account name produces a sentence without the password string.

        Raises:
            - AssertionError when any returned sentence contains the password string.
        """
        for name in ( "lupin", "absent", "half", "testing", "" ):
            self.assertNotIn( "not-a-real-password", read_sign_in( CONFIG, name )[ 1 ] or "" )

    def test_a_file_that_is_not_a_settings_file_is_refused( self ):
        """
        Verify that read_sign_in rejects input without a settings section.

        Ensures:
            - The first element returned by read_sign_in is None for sectionless text.

        Raises:
            - AssertionError when the first element returned by read_sign_in is not None.
        """
        self.assertIsNone( read_sign_in( "no section here\n", "lupin" )[ 0 ] )


class SignInFault( unittest.TestCase ):

    """
    Verify find_sign_in_fault rules for service, owner, and approver accounts.

    Checks case-insensitive matching against the owner address and approver list. Also verifies that an empty owner address matches no account.
    """
    def test_a_service_account_passes( self ):
        """
        Verify that a service account passes sign-in fault checking.

        Ensures:
            - find_sign_in_fault returns None for a service account address.

        Raises:
            - AssertionError when find_sign_in_fault returns a fault.
        """
        self.assertIsNone( find_sign_in_fault( "service.account@lupin.deepily.ai", "owner@example.com", [ "owner@example.com" ] ) )

    def test_the_owners_account_is_refused_whatever_its_case( self ):
        """
        Verify that find_sign_in_fault rejects the owner's address across case and whitespace.

        Ensures:
            - The returned fault message contains "owner's own account".

        Raises:
            - AssertionError when the fault message omits "owner's own account".
        """
        self.assertIn( "owner's own account", find_sign_in_fault( "Owner@Example.com", " owner@example.com ", [] ) )

    def test_an_approvers_account_is_refused( self ):
        """
        Verify that an approver account is refused regardless of email case.

        Ensures:
            - find_sign_in_fault returns a message mentioning the approver map for a case-insensitive match.

        Raises:
            - AssertionError when the returned fault does not contain "approver map".
        """
        self.assertIn( "approver map", find_sign_in_fault( "second@example.com", "owner@example.com", [ "Second@Example.com" ] ) )

    def test_no_owner_file_does_not_match_an_address( self ):
        """
        Verify that an empty owner file produces no sign-in fault for an address.

        Ensures:
            - find_sign_in_fault returns None for an address with an empty owner file and an empty list.

        Raises:
            - nothing
        """
        self.assertIsNone( find_sign_in_fault( "service.account@lupin.deepily.ai", "", [] ) )


class Answers( unittest.TestCase ):

    """
    Tests how classify_sign_in_answer maps HTTP statuses and tokens to outcomes.

    Covers accepted responses with a token, refused statuses, and away fallbacks for other statuses or missing tokens.
    """
    def test_a_token_is_accepted( self ):
        """
        Verify that a 200 sign-in response with a token is classified as accepted.

        Ensures:
            - classify_sign_in_answer returns the accepted result for status 200 with a token.

        Raises:
            - AssertionError when the classification does not match the accepted result.
        """
        self.assertEqual( classify_sign_in_answer( 200, True ), ACCEPTED )

    def test_three_statuses_are_refusals( self ):
        """
        Verify HTTP statuses 401, 403, and 429 classify as refusals.

        Ensures:
            - Asserts classify_sign_in_answer returns a refusal for statuses 401, 403, and 429.

        Raises:
            - AssertionError when any tested status is not classified as a refusal.
        """
        for status in ( 401, 403, 429 ): self.assertEqual( classify_sign_in_answer( status, False ), REFUSED )

    def test_everything_else_is_away( self ):
        """
        Verify non-success sign-in statuses classify as away.

        Ensures:
            - classify_sign_in_answer returns the away constant for None, 404, 500, 502, and 503.

        Raises:
            - AssertionError when any tested status does not classify as away.
        """
        for status in ( None, 500, 502, 503, 404 ): self.assertEqual( classify_sign_in_answer( status, False ), AWAY )

    def test_an_accepted_status_without_a_token_is_away( self ):
        """
        Verify that an HTTP 200 response without a token classifies as away.

        Ensures:
            - classify_sign_in_answer(200, False) returns the away state.

        Raises:
            - AssertionError when the classification is not away.
        """
        self.assertEqual( classify_sign_in_answer( 200, False ), AWAY )


class Gate( unittest.TestCase ):

    """
    Tests SignInGate open, refusal, acceptance, and reset behavior.

    Verifies that a gate stays open on away or accepted answers. Checks that a refusal closes it, reports once, and resets cleanly.
    """
    def test_open_until_a_refusal_and_told_once( self ):
        """
        Verify that SignInGate stays open until the first refusal and reports it once.

        Ensures:
            - An away answer leaves the gate open and returns False.
            - The first refusal closes the gate and returns True.
            - A repeated refusal returns False.

        Raises:
            - AssertionError when any gate state check fails.
        """
        gate = SignInGate()
        self.assertTrue( gate.may_try() )
        self.assertFalse( gate.note_answer( AWAY ) ); self.assertTrue( gate.may_try() )
        self.assertTrue( gate.note_answer( REFUSED, 401 ) ); self.assertFalse( gate.may_try() )
        self.assertFalse( gate.note_answer( REFUSED, 401 ) )

    def test_an_accepted_answer_leaves_it_open( self ):
        """
        Verify that recording an accepted answer keeps the sign-in gate open.

        Ensures:
            - Recording an accepted status with code 200 returns False and leaves may_try True.

        Raises:
            - AssertionError when note_answer returns True or may_try returns False.
        """
        gate = SignInGate()
        self.assertFalse( gate.note_answer( ACCEPTED, 200 ) ); self.assertTrue( gate.may_try() )

    def test_a_reset_opens_it_and_a_new_refusal_is_told_again( self ):
        """
        Verify that resetting SignInGate reopens attempts and reports a new refusal.

        Ensures:
            - `gate.may_try()` returns True after a reset following a 429 refusal.
            - `gate.note_answer()` returns True for a subsequent 401 refusal.

        Raises:
            - AssertionError when any assertion fails.
        """
        gate = SignInGate(); gate.note_answer( REFUSED, 429 ); gate.reset()
        self.assertTrue( gate.may_try() ); self.assertTrue( gate.note_answer( REFUSED, 401 ) )


class Words( unittest.TestCase ):

    """
    Tests refusal card formatting and auth message structure for socket sign-in.

    Verifies that refusal cards include the section and HTTP status while omitting "@". Also checks that auth messages contain the four expected fields with type "auth_request".
    """
    def test_the_card_names_the_section_and_the_status_only( self ):
        """
        Verify that build_refusal_card includes the section and HTTP status without '@'.

        Ensures:
            - The returned card contains "[lupin]" and "HTTP 401".
            - The returned card does not contain "@".

        Raises:
            - AssertionError when the refusal card fails any of these checks.
        """
        card = build_refusal_card( "lupin", 401 )
        self.assertIn( "[lupin]", card ); self.assertIn( "HTTP 401", card ); self.assertNotIn( "@", card )

    def test_the_first_message_has_four_fields( self ):
        """
        Verify that build_auth_message returns the four expected auth_request fields.

        Ensures:
            - The returned dictionary has keys session_id, subscribed_events, token, and type.
            - The type field equals auth_request.

        Raises:
            - AssertionError when the keys or type value do not match expectations.
        """
        message = build_auth_message( "Bearer t", LISTENER_PREFIX + "0b5e7ab1" )
        self.assertEqual( sorted( message ), [ "session_id", "subscribed_events", "token", "type" ] )
        self.assertEqual( message[ "type" ], "auth_request" )


if __name__ == "__main__":
    unittest.main()
