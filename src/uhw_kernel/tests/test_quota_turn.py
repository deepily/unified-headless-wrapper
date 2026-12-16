"""
The pure acts and words of a turn that meets the quota (`quota_turn.py`).

The cases are those of the reference module in the quota spec.
"""
import unittest

from uhw_kernel.quota_turn import ( CARRY_ON, ERROR_EXIT, WAIT, apply_short_reset_rule, build_manager_quota_block, build_own_turn_block, build_pool_blocked_card,
                         build_pool_reopened_card, build_quota_restored_block, build_sign_in_restored_block, decide_after_error_result, decide_quota_acts,
                         group_waiting_reports, is_quota_hold_due, is_result_posted, list_waiting )

ROSTER = [
    { "name": "Ada",  "state": "idle",       "pool": "third_party_models", "manager": None   },     # the chief of staff
    { "name": "Cass", "state": "busy",       "pool": "third_party_models", "manager": "Ada"  },
    { "name": "Dana", "state": "idle",       "pool": "third_party_models", "manager": "Ada"  },
    { "name": "Eli",  "state": "hibernated", "pool": "third_party_models", "manager": "Ada"  },
    { "name": "Finn", "state": "closed",     "pool": "third_party_models", "manager": "Cass" },
    { "name": "Gus",  "state": "idle",       "pool": "gemini_pro",         "manager": "Cass" },
]
MESSAGE = "[voice 14:54:58]\nPlease summarize the build log."


class TheActsTests( unittest.TestCase ):
    """The acts of a turn that meets the quota."""

    def test_a_reset_under_a_minute_is_the_engines_own_to_retry( self ):
        """
        Verify a reset under a minute is read as a rate limit.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( apply_short_reset_rule( "quota_exhausted", 0 ),  ( "rate_limited", None ) )      # every refusal this host has logged
        self.assertEqual( apply_short_reset_rule( "quota_exhausted", 59 ), ( "rate_limited", None ) )
        self.assertEqual( apply_short_reset_rule( "quota_exhausted", 60 ), ( "quota_exhausted", 60 ) )
        self.assertEqual( apply_short_reset_rule( "quota_exhausted", 535768 ), ( "quota_exhausted", 535768 ) )

    def test_no_other_kind_is_changed( self ):
        """
        Verify the short-reset rule changes no other kind.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        for pair in ( ( "login_lapsed", None ), ( "refused_429", None ), ( "rate_limited", None ), ( "other", None ) ):
            self.assertEqual( apply_short_reset_rule( *pair ), pair )

    def test_one_rule_whether_the_engine_is_still_there_or_not( self ):
        """
        Verify a live and an ended engine differ only in the interrupt.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        alive, gone = decide_quota_acts( True ), decide_quota_acts( False )
        self.assertEqual( ( alive.interrupt, gone.interrupt ), ( True, False ) )
        for acts in ( alive, gone ):
            self.assertEqual( ( acts.state, acts.launch_hold, acts.keeps_message, acts.counts_as_crash, acts.relaunches ),
                              ( "quota_blocked", "quota", True, False, False ) )

    def test_nothing_is_written_for_two_seconds_after_an_error_result( self ):
        """
        Verify the wait after an error result lasts 2 seconds.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( decide_after_error_result( 0.0, False ), WAIT )
        self.assertEqual( decide_after_error_result( 1.99, False ), WAIT )
        self.assertEqual( decide_after_error_result( 2.0, False ), CARRY_ON )

    def test_an_exit_after_an_error_result_is_the_errors_exit( self ):
        """
        Verify an exit after an error result belongs to the error.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( decide_after_error_result( 0.28, True ), ERROR_EXIT )     # the longest gap measured: 0.28 s, on AGY 1.5.31
        self.assertEqual( decide_after_error_result( 5.0, True ), ERROR_EXIT )

    def test_the_engines_sentence_is_not_the_reply_for_a_quota_or_a_sign_in( self ):
        """
        Verify which results are posted as replies.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertTrue( is_result_posted( "success" ) )
        self.assertFalse( is_result_posted( "interrupted" ) )
        self.assertFalse( is_result_posted( "error", "quota_exhausted" ) )
        self.assertFalse( is_result_posted( "error", "login_lapsed" ) )
        for kind in ( "rate_limited", "refused_429", "unavailable", "stale_error", "other", None ):
            self.assertTrue( is_result_posted( "error", kind ) )

    def test_the_hold_lifts_at_the_reset( self ):
        """
        Verify the hold is due from the stated reset on.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertFalse( is_quota_hold_due( 1000.0, 999.9 ) )
        self.assertTrue( is_quota_hold_due( 1000.0, 1000.0 ) )


class TheWordsTests( unittest.TestCase ):
    """The words of a turn that meets the quota."""

    def test_the_line_that_reopens_a_turn_stopped_at_the_limit( self ):
        """
        Verify the words of the quota's reopening line.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( build_quota_restored_block( "15:42:07", "Claude", "2:55 PM Thursday", MESSAGE ),
                          "[kernel 15:42:07 quota restored]\n"
                          "Your previous turn was stopped at 2:55 PM Thursday because the Claude token buffet was exhausted; it has refilled."
                          " The message it was answering is repeated below; decide what still needs doing.\n\n" + MESSAGE )

    def test_a_stopped_turn_that_answered_no_message_ends_after_the_first_sentence( self ):
        """
        Verify a cut turn with no message is not repeated.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( build_quota_restored_block( "15:42:07", "Claude", "2:55 PM Thursday" ),
                          "[kernel 15:42:07 quota restored]\nYour previous turn was stopped at 2:55 PM Thursday because the Claude token buffet was exhausted; it has refilled." )

    def test_the_sign_in_line_repeats_the_message_only_when_a_turn_was_cut( self ):
        """
        Verify the words of the sign-in's line.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( build_sign_in_restored_block( "15:42:07", "2:55 PM Thursday" ),
                          "[kernel 15:42:07 sign-in restored]\nYour engine's sign-in lapsed at 2:55 PM Thursday and has been restored." )
        self.assertEqual( build_sign_in_restored_block( "15:42:07", "2:55 PM Thursday", MESSAGE ),
                          "[kernel 15:42:07 sign-in restored]\nYour engine's sign-in lapsed at 2:55 PM Thursday and has been restored."
                          " The message your previous turn was answering is repeated below; decide what still needs doing.\n\n" + MESSAGE )

    def test_no_line_a_persona_reads_says_pool_or_carries_a_comma_in_its_head( self ):
        """
        Verify a persona's line never says pool.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        for block in ( build_quota_restored_block( "15:42:07", "Claude", "2:55 PM Thursday", MESSAGE ), build_sign_in_restored_block( "15:42:07", "2:55 PM Thursday" ) ):
            head = block.split( "\n", 1 )[ 0 ]
            self.assertNotIn( ",", head )
            self.assertNotIn( "pool", block.replace( MESSAGE, "" ) )
        with self.assertRaises( ValueError ):
            build_own_turn_block( "15:42:07", "quota restored, pool third_party", "x" )

    def test_the_card_counts_every_running_persona_on_the_allowance( self ):
        """
        Verify the waiting list holds the running personas.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( [ row[ "name" ] for row in list_waiting( ROSTER, "third_party_models" ) ], [ "Ada", "Cass", "Dana" ] )
        self.assertEqual( [ row[ "name" ] for row in list_waiting( ROSTER, "gemini_pro" ) ], [ "Gus" ] )

    def test_each_manager_is_told_of_its_own_running_reports( self ):
        """
        Verify waiting reports are grouped by manager.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( group_waiting_reports( ROSTER, "third_party_models" ), { "Ada": [ "Cass", "Dana" ] } )     # Eli sleeps; Finn is closed; Gus draws elsewhere
        self.assertEqual( group_waiting_reports( ROSTER, "gemini_pro" ), { "Cass": [ "Gus" ] } )

    def test_the_managers_line( self ):
        """
        Verify the words of the manager's line.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( build_manager_quota_block( "14:55:09", "Claude", "3:42 PM Thursday", [ "Cass", "Dana" ] ),
                          "[kernel 14:55:09 info quota]\n"
                          "The Claude token buffet is exhausted until 3:42 PM Thursday. Waiting on it among your reports: Cass, Dana. "
                          "Their messages are kept, and their turns start again when the buffet refills." )
        self.assertIn( "among your reports: Cass. Their", build_manager_quota_block( "14:55:09", "Claude", "3:42 PM Thursday", [ "Cass" ] ) )
        with self.assertRaises( ValueError ):
            build_manager_quota_block( "14:55:09", "Claude", "3:42 PM Thursday", [] )

    def test_the_pools_card( self ):
        """
        Verify the card of an exhausted pool.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( build_pool_blocked_card( "Claude", "lupin-host-test", "3:42 PM Thursday", "America/New_York", 5 ),
                          { "message": "the Claude token buffet on lupin-host-test is exhausted until 3:42 PM Thursday (America/New_York); 5 personas are waiting",
                            "priority": "high", "type": "alert" } )
        self.assertTrue( build_pool_blocked_card( "Claude", "h", "3:42 PM Thursday", "America/New_York", 1 )[ "message" ].endswith( "; 1 persona is waiting" ) )

    def test_the_reopening_card( self ):
        """
        Verify the card of a reopened pool.

        Ensures:
            - each assertion on it holds

        Raises:
            - AssertionError when one differs
        """
        self.assertEqual( build_pool_reopened_card( "Claude", "lupin-host-test", "2:55 PM Thursday" ),
                          { "message": "the Claude token buffet on lupin-host-test has refilled; it was exhausted from 2:55 PM Thursday", "priority": "low", "type": "info" } )


if __name__ == "__main__":
    unittest.main()
