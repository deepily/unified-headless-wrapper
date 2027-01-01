"""
Tests for uhw_kernel.launch_outcome.
"""
import unittest

from uhw_kernel import deferred_wake
from uhw_kernel import manager_advice
from uhw_kernel.launch_outcome import ( ENGINE_REFUSED, ENGINE_SILENT, NO_SENTENCE, REFUSED, SENTENCE_LIMIT, SILENT, STARTED, WAITING,
                             decide_launch_outcome, get_reason, is_counted_as_crash, is_decided, is_quiet_turn, is_retried,
                             is_unmeasured, read_engine_sentence )

MEASURED_ERROR = ( 'invalid model selection (--model "gemini-3.8-flash-high" --effort ""): model gemini-3.8-flash-high '
                   'is not recognized as a known model or custom model in settings' )
MEASURED_STANDARD_ERROR = [ "warning: --mode auto is not available for this account; continuing in the default mode.",
                            "error: " + MEASURED_ERROR, "Available models:", "  Gemini Pro Next" ]


class TheLaunchOutcomeIsReadFromTheOpeningFrame( unittest.TestCase ):

    """
    Verify launch outcome classification and policy helpers from opening-frame signals.

    Checks how decide_launch_outcome maps opening frames, process exits, and elapsed time to started, refused, silent, and waiting states. Also verifies that refused and silent outcomes are not retried or counted as crashes, and that policy helpers reject started outcomes.
    """
    def test_an_opening_frame_is_a_started_launch_even_after_the_clock( self ):
        """
        Verify that an opening frame reports a started launch even past the deadline.

        Ensures:
            - Both checks pass for opening frames before and after the deadline.

        Raises:
            - AssertionError when `decide_launch_outcome` returns any other outcome.
        """
        self.assertEqual( decide_launch_outcome( True, False, 0.89, 30 ), STARTED )
        self.assertEqual( decide_launch_outcome( True, True, 45, 30 ), STARTED )

    def test_an_exit_with_no_opening_frame_is_a_refusal_as_measured( self ):
        """
        Verify that an exit without an opening frame classifies as a refusal.

        Ensures:
            - `decide_launch_outcome` returns the refusal outcome for an exited process with no opening frame.

        Raises:
            - AssertionError when the returned launch outcome is not a refusal.
        """
        self.assertEqual( decide_launch_outcome( False, True, 0.85, 30 ), REFUSED )

    def test_an_exit_after_the_clock_with_no_opening_frame_is_still_a_refusal( self ):
        """
        Verify that an exit after the deadline without an opening frame is a refusal.

        Ensures:
            - `decide_launch_outcome` returns a refusal when the process exits after the clock with no opening frame.

        Raises:
            - nothing
        """
        self.assertEqual( decide_launch_outcome( False, True, 31, 30 ), REFUSED )

    def test_no_opening_frame_at_the_clock_is_a_silent_launch( self ):
        """
        Verify that no opening frame at the clock yields a silent launch.

        Ensures:
            - asserts that decide_launch_outcome returns the silent outcome for equal clock values without an opening frame.

        Raises:
            - AssertionError when decide_launch_outcome returns any other outcome.
        """
        self.assertEqual( decide_launch_outcome( False, False, 30, 30 ), SILENT )

    def test_before_the_clock_the_kernel_waits( self ):
        """
        Verify that decide_launch_outcome waits before the clock expires.

        Ensures:
            - The outcome for inputs (False, False, 29.9, 30) equals the waiting state.

        Raises:
            - AssertionError when decide_launch_outcome returns a different outcome.
        """
        self.assertEqual( decide_launch_outcome( False, False, 29.9, 30 ), WAITING )

    def test_neither_is_retried_or_counted_as_a_crash( self ):
        """
        Verify retry, crash, and reason behavior for refused, silent, and started outcomes.

        Ensures:
            - `is_retried` and `is_counted_as_crash` return False for `REFUSED` and `SILENT`.
            - `get_reason` maps `REFUSED` to `ENGINE_REFUSED` and `SILENT` to `ENGINE_SILENT`.
            - `is_retried`, `is_counted_as_crash`, and `get_reason` raise ValueError for `STARTED`.

        Raises:
            - AssertionError when an assertion fails.
        """
        for outcome in ( REFUSED, SILENT ):
            self.assertFalse( is_retried( outcome ) )
            self.assertFalse( is_counted_as_crash( outcome ) )
        self.assertEqual( ( get_reason( REFUSED ), get_reason( SILENT ) ), ( ENGINE_REFUSED, ENGINE_SILENT ) )
        for call in ( is_retried, is_counted_as_crash, get_reason ):
            self.assertRaises( ValueError, call, STARTED )


class TheFirstAnswerStands( unittest.TestCase ):
    """
    Verify that each launch settles on a single outcome once decided.
    """

    def test_only_waiting_is_undecided_and_another_word_is_refused( self ):
        """
        Verify `is_decided` treats only waiting as undecided and rejects unknown values.

        Ensures:
            - `is_decided` returns `True` for started, refused, and silent outcomes.
            - `is_decided` returns `False` for the waiting outcome.
            - `is_decided` raises `ValueError` for an unrecognized string or `None`.

        Raises:
            - AssertionError when an assertion fails.
        """
        self.assertEqual( [ is_decided( outcome ) for outcome in ( STARTED, REFUSED, SILENT, WAITING ) ], [ True, True, True, False ] )
        self.assertRaises( ValueError, is_decided, "crashed" )
        self.assertRaises( ValueError, is_decided, None )

    def test_a_silent_launch_the_kernel_then_ends_stays_silent( self ):
        """
        Verify a silent launch stays silent after the kernel ends the process group.

        Once the outcome is decided, polling stops and later ticks keep the silent result. Asking again after the process exits would return refused instead.

        Ensures:
            - The tick sequence stays waiting until the deadline, then remains silent.
            - A direct call after exit returns refused.

        Raises:
            - AssertionError when the recorded outcomes or the post-exit call differ from expected values.
        """
        outcome, exited, answers = WAITING, False, []
        for now in ( 10, 20, 30, 31, 32 ):
            if not is_decided( outcome ):
                outcome = decide_launch_outcome( False, exited, now, 30 )
                if outcome == SILENT: exited = True       # the kernel ends the process group; the exit is seen on the next tick
            answers.append( outcome )
        self.assertEqual( answers, [ WAITING, WAITING, SILENT, SILENT, SILENT ] )
        self.assertEqual( decide_launch_outcome( False, exited, 31, 30 ), REFUSED )    # what asking again would have answered


class TheEnginesSentenceIsOneLine( unittest.TestCase ):

    """
    Tests for extracting a single-line error sentence with read_engine_sentence.

    Covers result error precedence, standard error fallback, quote replacement, truncation, and whitespace normalization. Also checks non-string error handling and the empty-input fallback.
    """
    def test_the_results_error_is_taken_first_and_cut( self ):
        """
        Verify read_engine_sentence prefers the error, replaces quotes, and truncates long text.

        Ensures:
            - The measured error is returned over standard error with double quotes replaced by single quotes.
            - A 500-character error is truncated to the sentence limit ending with `...`.

        Raises:
            - AssertionError when any assertion on `read_engine_sentence` fails.
        """
        sentence = read_engine_sentence( MEASURED_ERROR, MEASURED_STANDARD_ERROR )
        self.assertEqual( sentence, MEASURED_ERROR.replace( '"', "'" ) )    # 161 characters: under the limit, kept whole
        self.assertNotIn( '"', sentence )
        long = read_engine_sentence( "x" * 500, [] )
        self.assertEqual( ( len( long ), long[ -3: ] ), ( SENTENCE_LIMIT, "..." ) )

    def test_standard_errors_error_line_is_taken_when_no_result_was_written( self ):
        """
        Verify read_engine_sentence uses the error line when no result file is provided.

        Ensures:
            - the returned sentence starts with "invalid model selection" and omits "warning".

        Raises:
            - AssertionError when the returned sentence fails either check.
        """
        sentence = read_engine_sentence( None, MEASURED_STANDARD_ERROR )
        self.assertTrue( sentence.startswith( "invalid model selection" ) )
        self.assertNotIn( "warning", sentence )

    def test_the_prefix_is_read_in_either_case( self ):
        """
        Verify that read_engine_sentence strips a title-case error prefix.

        Ensures:
            - Passes when "Error: sign-in required" yields "sign-in required".

        Raises:
            - AssertionError when the returned sentence differs from the expected text.
        """
        self.assertEqual( read_engine_sentence( None, [ "Error: sign-in required" ] ), "sign-in required" )

    def test_an_error_that_is_not_text_is_passed_over( self ):
        """
        Verify read_engine_sentence skips non-string errors and checks lines instead.

        Ensures:
            - Each non-string error value falls back to the message in the lines list.
            - Each non-string error value returns `NO_SENTENCE` when the lines list is empty.

        Raises:
            - AssertionError when read_engine_sentence returns an unexpected value.
        """
        for error in ( { "code": 400, "message": "bad model" }, 400, [ "bad model" ], True ):
            self.assertEqual( read_engine_sentence( error, [ "error: bad model" ] ), "bad model" )
            self.assertEqual( read_engine_sentence( error, [] ), NO_SENTENCE )

    def test_the_last_line_is_taken_when_no_line_says_error( self ):
        """
        Verify read_engine_sentence falls back to the last line when none mentions error.

        Ensures:
            - read_engine_sentence returns the last line with internal whitespace collapsed to single spaces.

        Raises:
            - AssertionError when the returned sentence does not match the expected text.
        """
        self.assertEqual( read_engine_sentence( "", [ "first", "  ", "panic:   out of\tluck" ] ), "panic: out of luck" )

    def test_nothing_written_is_said_in_the_kernels_words( self ):
        """
        Verify read_engine_sentence returns NO_SENTENCE for empty or blank inputs.

        Ensures:
            - `read_engine_sentence( None, [] )` equals `NO_SENTENCE`.
            - `read_engine_sentence( "  ", [ " " ] )` equals `NO_SENTENCE`.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertEqual( read_engine_sentence( None, [] ), NO_SENTENCE )
        self.assertEqual( read_engine_sentence( "  ", [ " " ] ), NO_SENTENCE )


class TheLinesAreBuiltByTheModulesThatHoldThem( unittest.TestCase ):
    """
    Verify launch_outcome outputs feed directly into the two line-building modules.

    The module formats no lines itself. Its reasons and engine sentences pass directly to manager_advice and deferred_wake.
    """

    def test_the_reasons_are_the_deferred_wakes_causes( self ):
        """
        Verify that refused and silent outcomes yield valid deferred-wake reasons.

        Ensures:
            - `deferred_wake.check_reason` accepts the reason for each refused and silent outcome.

        Raises:
            - nothing
        """
        for outcome in ( REFUSED, SILENT ):
            deferred_wake.check_reason( get_reason( outcome ) )

    def test_the_sentence_as_read_goes_into_both_lines_whole( self ):
        """
        Verify both advice builders embed the read engine sentence verbatim in quotes.

        Ensures:
            - Refused-launch advice quotes the read engine sentence verbatim with two quote characters.
            - Deferral advice quotes the read engine sentence verbatim with two quote characters.

        Raises:
            - AssertionError when either advice body or its quote count differs from the expected text.
        """
        sentence = read_engine_sentence( MEASURED_ERROR, MEASURED_STANDARD_ERROR )
        new      = manager_advice.build_refused_launch_advice( "Ada", sentence )
        existing = deferred_wake.build_deferral_advice( "Ada", get_reason( REFUSED ), engine_sentence=sentence )
        self.assertEqual( new.body, f'Ada did not start: its engine refused the launch. The engine said: "{sentence}".' )
        self.assertEqual( existing.body, f'Ada\'s wake is deferred: its engine refused the launch. The engine said: "{sentence}". '
                                         "Its message is kept while the kernel runs, and it wakes when it is re-spun, or at its next message once the engine or its settings have changed." )
        self.assertEqual( ( new.body.count( '"' ), existing.body.count( '"' ) ), ( 2, 2 ) )

    def test_the_kernels_own_words_stand_where_the_engine_gave_none( self ):
        """
        Verify refused launch advice uses a fallback phrase when the engine gives no reason.

        Ensures:
            - Asserts exact equality for `"Ada"` with `read_engine_sentence( None, [] )`. The expected advice body is `'Ada did not start: its engine refused the launch. The engine said: "the engine gave no reason".'`.

        Raises:
            - AssertionError when the advice body does not match the expected fallback message.
        """
        self.assertEqual( manager_advice.build_refused_launch_advice( "Ada", read_engine_sentence( None, [] ) ).body,
                          'Ada did not start: its engine refused the launch. The engine said: "the engine gave no reason".' )


class TheHeldTurnWatchCoversAQuietTurn( unittest.TestCase ):

    """
    Tests quiet-turn detection for the held-turn watch.

    Verifies that is_quiet_turn returns true only when busy with no open call at or past the threshold. Also checks false cases before the threshold, on repeat firing, when idle, or with an open call.
    """
    def test_busy_with_no_open_call_and_nothing_for_the_threshold( self ):
        """
        Verify that is_quiet_turn returns True at the quiet threshold with no open call.

        Ensures:
            - is_quiet_turn(True, False, 600, 600, False) evaluates to True.

        Raises:
            - AssertionError when is_quiet_turn does not return True.
        """
        self.assertTrue( is_quiet_turn( True, False, 600, 600, False ) )

    def test_not_before_the_threshold_not_twice_not_idle_not_with_an_open_call( self ):
        """
        Verify that `is_quiet_turn` returns false when any guard condition fails.

        Ensures:
            - `is_quiet_turn` returns false before the threshold, when already triggered, when idle, or with an open call.

        Raises:
            - AssertionError when `is_quiet_turn` returns a truthy value for any tested case.
        """
        self.assertFalse( is_quiet_turn( True, False, 599, 600, False ) )
        self.assertFalse( is_quiet_turn( True, False, 900, 600, True ) )
        self.assertFalse( is_quiet_turn( False, False, 900, 600, False ) )
        self.assertFalse( is_quiet_turn( True, True, 900, 600, False ) )


class ALaunchNotYetMeasuredIsRecordedOnce( unittest.TestCase ):

    """
    Verifies when is_unmeasured flags a launch as not yet measured.

    Checks that is_unmeasured returns true at the end of a turn with usage and no model name. It returns false when already recorded, mid-turn, without usage, or once a model name is present.
    """
    def test_at_the_end_of_the_first_turn_with_usage_and_no_model_name( self ):
        """
        Verify is_unmeasured returns True when model name is missing on the first turn.

        Ensures:
            - is_unmeasured(True, True, None, False) returns True.

        Raises:
            - nothing
        """
        self.assertTrue( is_unmeasured( True, True, None, False ) )

    def test_not_twice_not_mid_turn_not_without_usage_not_once_named( self ):
        """
        Verify that `is_unmeasured` returns False for each disqualifying condition.

        Checks the four cases where a call is already handled, mid-turn, missing usage, or already named.

        Ensures:
            - Each of the four `is_unmeasured` calls evaluates to False.

        Raises:
            - AssertionError when any call to `is_unmeasured` returns a truthy value.
        """
        self.assertFalse( is_unmeasured( True, True, None, True ) )
        self.assertFalse( is_unmeasured( False, True, None, False ) )
        self.assertFalse( is_unmeasured( True, False, None, False ) )
        self.assertFalse( is_unmeasured( True, True, "gemini-3.5-flash-lite", False ) )


if __name__ == "__main__":
    unittest.main()
