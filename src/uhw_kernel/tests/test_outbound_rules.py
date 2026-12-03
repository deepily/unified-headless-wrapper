"""
Tests for outbound_rules.py: the seventeen reference tests of the Phase 1 spec's amendment of 2026-12-02 (row 216),
with only the import changed. Console-1 gains the five level tests; Voice-2 the seven document tests; the stop of
every phase on the test VM the four restart tests.
"""

import unittest

from uhw_kernel import outbound_rules as rules


def fail_if_called():
    raise AssertionError( "the folders were checked" )


class VoicePostedLevel( unittest.TestCase ):

    def test_an_answered_post_is_info( self ):
        for status in ( 200, 204, 299 ):
            self.assertEqual( rules.get_level_of_voice_posted( { "http_status": status, "delivered": False } ), rules.INFO )

    def test_a_post_with_no_answer_is_a_notice( self ):
        self.assertEqual( rules.get_level_of_voice_posted( { "http_status": None } ), rules.NOTICE )
        self.assertEqual( rules.get_level_of_voice_posted( {} ), rules.NOTICE )

    def test_an_answer_outside_200_to_299_is_a_notice( self ):
        for status in ( 199, 300, 404, 500 ):
            self.assertEqual( rules.get_level_of_voice_posted( { "http_status": status } ), rules.NOTICE )

    def test_a_status_that_is_no_whole_number_is_a_notice( self ):
        for status in ( True, "200", 200.0 ):
            self.assertEqual( rules.get_level_of_voice_posted( { "http_status": status } ), rules.NOTICE )

    def test_an_undelivered_card_is_a_notice( self ):
        self.assertEqual( rules.LEVEL_OF_ADVICE_UNDELIVERED, rules.NOTICE )


class Documents( unittest.TestCase ):

    def test_off_checks_nothing_and_records_nothing( self ):
        self.assertEqual( rules.resolve_documents( "off", fail_if_called ), { "mode": "off", "refused": False, "reason": None } )

    def test_upload_runs_off_with_a_reason_and_checks_nothing( self ):
        self.assertEqual( rules.resolve_documents( "upload", fail_if_called ), { "mode": "off", "refused": False, "reason": rules.UPLOAD_UNAVAILABLE } )

    def test_write_on_writable_folders_writes( self ):
        self.assertEqual( rules.resolve_documents( "write", lambda: True ), { "mode": "write", "refused": False, "reason": None } )

    def test_write_on_unwritable_folders_is_refused( self ):
        self.assertEqual( rules.resolve_documents( "write", lambda: False ), { "mode": "off", "refused": True, "reason": rules.FOLDERS_UNWRITABLE } )

    def test_auto_on_writable_folders_writes( self ):
        self.assertEqual( rules.resolve_documents( "auto", lambda: True ), { "mode": "write", "refused": False, "reason": None } )

    def test_auto_on_unwritable_folders_runs_off_with_a_reason( self ):
        self.assertEqual( rules.resolve_documents( "auto", lambda: False ), { "mode": "off", "refused": False, "reason": rules.FOLDERS_UNWRITABLE } )

    def test_the_folders_are_checked_once( self ):
        calls = []
        rules.resolve_documents( "auto", lambda: calls.append( 1 ) or True )
        self.assertEqual( len( calls ), 1 )

    def test_any_other_word_is_refused( self ):
        for word in ( "", "Write", "on", None ):
            with self.assertRaises( ValueError ): rules.resolve_documents( word, fail_if_called )


class Restarts( unittest.TestCase ):

    def test_a_connection_failure_is_rerun_once( self ):
        self.assertTrue( rules.decide_rerun( True, 0 ) )
        self.assertFalse( rules.decide_rerun( True, 1 ) )

    def test_any_other_failure_stands( self ):
        self.assertFalse( rules.decide_rerun( False, 0 ) )

    def test_the_server_is_restarted_only_when_nobody_else_is_in_flight( self ):
        self.assertTrue( rules.may_restart_test_server( 0, False ) )
        self.assertFalse( rules.may_restart_test_server( 1, False ) )

    def test_the_server_is_not_restarted_during_a_deploy( self ):
        self.assertFalse( rules.may_restart_test_server( 0, True ) )


if __name__ == "__main__":
    unittest.main()
