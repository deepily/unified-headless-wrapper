"""
Unit tests for uhw_kernel.outbound_rules.

Covers voice-posted severity levels, document mode resolution, and test-server restart and rerun decisions.
"""

import unittest

from uhw_kernel import outbound_rules as rules


def fail_if_called():
    """
    Raise AssertionError unconditionally when called.

    Raises:
        - AssertionError when called, reporting that the folders were checked.
    """
    raise AssertionError( "the folders were checked" )


class VoicePostedLevel( unittest.TestCase ):

    """
    Test log level classification for posted voice messages and undelivered advice.

    Covers HTTP 2xx responses, missing or non-integer statuses, out-of-range codes, and the undelivered advice constant.
    """
    def test_an_answered_post_is_info( self ):
        """
        Verify that 2xx HTTP statuses classify an undelivered voice post as info.

        Ensures:
            - Assertion passes for HTTP statuses 200, 204, and 299 when delivered is false.

        Raises:
            - AssertionError when get_level_of_voice_posted returns a level other than info.
        """
        for status in ( 200, 204, 299 ):
            self.assertEqual( rules.get_level_of_voice_posted( { "http_status": status, "delivered": False } ), rules.INFO )

    def test_a_post_with_no_answer_is_a_notice( self ):
        """
        Verify that a post with no HTTP status maps to the notice voice level.

        Ensures:
            - `rules.get_level_of_voice_posted` returns the notice level when `http_status` is `None` or omitted.

        Raises:
            - AssertionError when the returned voice level does not equal the notice level.
        """
        self.assertEqual( rules.get_level_of_voice_posted( { "http_status": None } ), rules.NOTICE )
        self.assertEqual( rules.get_level_of_voice_posted( {} ), rules.NOTICE )

    def test_an_answer_outside_200_to_299_is_a_notice( self ):
        """
        Verify that HTTP status codes outside 200 to 299 map to the notice voice level.

        Ensures:
            - Status codes 199, 300, 404, and 500 each return the notice level.

        Raises:
            - AssertionError when any tested status code returns a different level.
        """
        for status in ( 199, 300, 404, 500 ):
            self.assertEqual( rules.get_level_of_voice_posted( { "http_status": status } ), rules.NOTICE )

    def test_a_status_that_is_no_whole_number_is_a_notice( self ):
        """
        Verify that non-integer HTTP statuses resolve to the notice level.

        Ensures:
            - Boolean, string, and float http_status values each resolve to the notice level.

        Raises:
            - AssertionError when any tested status resolves to another level.
        """
        for status in ( True, "200", 200.0 ):
            self.assertEqual( rules.get_level_of_voice_posted( { "http_status": status } ), rules.NOTICE )

    def test_an_undelivered_card_is_a_notice( self ):
        """
        Verify that an undelivered card uses the notice advice level.

        Ensures:
            - The undelivered advice level equals the notice level.

        Raises:
            - AssertionError when the undelivered advice level does not equal the notice level.
        """
        self.assertEqual( rules.LEVEL_OF_ADVICE_UNDELIVERED, rules.NOTICE )


class Documents( unittest.TestCase ):

    """
    Test cases for `rules.resolve_documents` across modes and folder writability.

    Covers off, upload, write, and auto modes, single-check folder probing, and invalid inputs.
    """
    def test_off_checks_nothing_and_records_nothing( self ):
        """
        Verify that off mode skips the callback and returns an unrefused result.

        Ensures:
            - Calls `rules.resolve_documents` with `"off"` and `fail_if_called` without invoking the callback.
            - Asserts the result equals `{"mode": "off", "refused": False, "reason": None}`.

        Raises:
            - AssertionError when the returned result does not match the expected off-mode dictionary.
        """
        self.assertEqual( rules.resolve_documents( "off", fail_if_called ), { "mode": "off", "refused": False, "reason": None } )

    def test_upload_runs_off_with_a_reason_and_checks_nothing( self ):
        """
        Verify upload document resolution returns off mode without invoking the check callback.

        Ensures:
            - `rules.resolve_documents` returns off mode, unrefused status, and `rules.UPLOAD_UNAVAILABLE` for upload.
            - The `fail_if_called` callback is never invoked.

        Raises:
            - AssertionError when the returned dictionary differs from the expected result.
        """
        self.assertEqual( rules.resolve_documents( "upload", fail_if_called ), { "mode": "off", "refused": False, "reason": rules.UPLOAD_UNAVAILABLE } )

    def test_write_on_writable_folders_writes( self ):
        """
        Verify that resolve_documents allows writes when folders are writable.

        Ensures:
            - resolve_documents returns mode "write", refused False, and reason None.

        Raises:
            - AssertionError when the returned dictionary does not match the expected write result.
        """
        self.assertEqual( rules.resolve_documents( "write", lambda: True ), { "mode": "write", "refused": False, "reason": None } )

    def test_write_on_unwritable_folders_is_refused( self ):
        """
        Verify that write mode is refused when folders are unwritable.

        Ensures:
            - Asserts `rules.resolve_documents` returns off mode, refused flag, and unwritable reason.

        Raises:
            - AssertionError when the resolved document dictionary does not match the expected refusal.
        """
        self.assertEqual( rules.resolve_documents( "write", lambda: False ), { "mode": "off", "refused": True, "reason": rules.FOLDERS_UNWRITABLE } )

    def test_auto_on_writable_folders_writes( self ):
        """
        Verify that auto document mode resolves to write when folders are writable.

        Ensures:
            - rules.resolve_documents returns mode write, refused False, and reason None when the writability check returns True.

        Raises:
            - AssertionError when the resolved dictionary does not match the expected write result.
        """
        self.assertEqual( rules.resolve_documents( "auto", lambda: True ), { "mode": "write", "refused": False, "reason": None } )

    def test_auto_on_unwritable_folders_runs_off_with_a_reason( self ):
        """
        Verify auto mode falls back to off when folders are unwritable.

        Ensures:
            - Asserts that resolving documents in auto mode with unwritable folders returns off mode, unrefused, with the unwritable folders reason.

        Raises:
            - AssertionError when the returned dictionary does not match the expected result.
        """
        self.assertEqual( rules.resolve_documents( "auto", lambda: False ), { "mode": "off", "refused": False, "reason": rules.FOLDERS_UNWRITABLE } )

    def test_the_folders_are_checked_once( self ):
        """
        Verify that auto document resolution invokes the folder check callback once.

        Ensures:
            - The callback passed to `rules.resolve_documents` is called exactly once in auto mode.

        Raises:
            - AssertionError when the callback is not called exactly once.
        """
        calls = []
        rules.resolve_documents( "auto", lambda: calls.append( 1 ) or True )
        self.assertEqual( len( calls ), 1 )

    def test_any_other_word_is_refused( self ):
        """
        Verify that rules.resolve_documents rejects unrecognized inputs with ValueError.

        Tests empty string, mixed-case "Write", "on", and None with fail_if_called.

        Ensures:
            - Each tested input raises ValueError from rules.resolve_documents.

        Raises:
            - nothing
        """
        for word in ( "", "Write", "on", None ):
            with self.assertRaises( ValueError ): rules.resolve_documents( word, fail_if_called )


class Restarts( unittest.TestCase ):

    """
    Tests rerun and test-server restart rules.

    Covers connection-failure rerun limits in rules.decide_rerun and restart eligibility in rules.may_restart_test_server.
    """
    def test_a_connection_failure_is_rerun_once( self ):
        """
        Verify that decide_rerun allows one retry on a connection failure.

        Ensures:
            - decide_rerun returns True at zero prior retries and False at one prior retry.

        Raises:
            - AssertionError when an assertion fails.
        """
        self.assertTrue( rules.decide_rerun( True, 0 ) )
        self.assertFalse( rules.decide_rerun( True, 1 ) )

    def test_any_other_failure_stands( self ):
        """
        Verify decide_rerun returns False when given False and 0.

        Ensures:
            - Asserts that rules.decide_rerun(False, 0) returns a falsy value.

        Raises:
            - AssertionError when rules.decide_rerun(False, 0) returns a truthy value.
        """
        self.assertFalse( rules.decide_rerun( False, 0 ) )

    def test_the_server_is_restarted_only_when_nobody_else_is_in_flight( self ):
        """
        Verify server restart is allowed only when no other requests are in flight.

        Ensures:
            - may_restart_test_server returns True with zero in-flight requests and False with one.

        Raises:
            - AssertionError when either restart rule check fails.
        """
        self.assertTrue( rules.may_restart_test_server( 0, False ) )
        self.assertFalse( rules.may_restart_test_server( 1, False ) )

    def test_the_server_is_not_restarted_during_a_deploy( self ):
        """
        Verify that may_restart_test_server returns False during an active deploy.

        Ensures:
            - The assertion passes when may_restart_test_server(0, True) returns False.

        Raises:
            - AssertionError when may_restart_test_server(0, True) returns True.
        """
        self.assertFalse( rules.may_restart_test_server( 0, True ) )


if __name__ == "__main__":
    unittest.main()
