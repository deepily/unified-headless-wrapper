"""Tests for launch_outcome.py (rows 156 and 163 of "Outstanding actions", ruled 2026-11-29)."""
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

    def test_an_opening_frame_is_a_started_launch_even_after_the_clock( self ):
        self.assertEqual( decide_launch_outcome( True, False, 0.89, 30 ), STARTED )
        self.assertEqual( decide_launch_outcome( True, True, 45, 30 ), STARTED )

    def test_an_exit_with_no_opening_frame_is_a_refusal_as_measured( self ):
        self.assertEqual( decide_launch_outcome( False, True, 0.85, 30 ), REFUSED )

    def test_an_exit_after_the_clock_with_no_opening_frame_is_still_a_refusal( self ):
        self.assertEqual( decide_launch_outcome( False, True, 31, 30 ), REFUSED )

    def test_no_opening_frame_at_the_clock_is_a_silent_launch( self ):
        self.assertEqual( decide_launch_outcome( False, False, 30, 30 ), SILENT )

    def test_before_the_clock_the_kernel_waits( self ):
        self.assertEqual( decide_launch_outcome( False, False, 29.9, 30 ), WAITING )

    def test_neither_is_retried_or_counted_as_a_crash( self ):
        for outcome in ( REFUSED, SILENT ):
            self.assertFalse( is_retried( outcome ) )
            self.assertFalse( is_counted_as_crash( outcome ) )
        self.assertEqual( ( get_reason( REFUSED ), get_reason( SILENT ) ), ( ENGINE_REFUSED, ENGINE_SILENT ) )
        for call in ( is_retried, is_counted_as_crash, get_reason ):
            self.assertRaises( ValueError, call, STARTED )


class TheFirstAnswerStands( unittest.TestCase ):
    """Row 163, ruling 3: one launch, one outcome."""

    def test_only_waiting_is_undecided_and_another_word_is_refused( self ):
        self.assertEqual( [ is_decided( outcome ) for outcome in ( STARTED, REFUSED, SILENT, WAITING ) ], [ True, True, True, False ] )
        self.assertRaises( ValueError, is_decided, "crashed" )
        self.assertRaises( ValueError, is_decided, None )

    def test_a_silent_launch_the_kernel_then_ends_stays_silent( self ):
        outcome, exited, answers = WAITING, False, []
        for now in ( 10, 20, 30, 31, 32 ):
            if not is_decided( outcome ):
                outcome = decide_launch_outcome( False, exited, now, 30 )
                if outcome == SILENT: exited = True       # the kernel ends the process group; the exit is seen on the next tick
            answers.append( outcome )
        self.assertEqual( answers, [ WAITING, WAITING, SILENT, SILENT, SILENT ] )
        self.assertEqual( decide_launch_outcome( False, exited, 31, 30 ), REFUSED )    # what asking again would have answered


class TheEnginesSentenceIsOneLine( unittest.TestCase ):

    def test_the_results_error_is_taken_first_and_cut( self ):
        sentence = read_engine_sentence( MEASURED_ERROR, MEASURED_STANDARD_ERROR )
        self.assertEqual( sentence, MEASURED_ERROR.replace( '"', "'" ) )    # 161 characters: under the limit, kept whole
        self.assertNotIn( '"', sentence )
        long = read_engine_sentence( "x" * 500, [] )
        self.assertEqual( ( len( long ), long[ -3: ] ), ( SENTENCE_LIMIT, "..." ) )

    def test_standard_errors_error_line_is_taken_when_no_result_was_written( self ):
        sentence = read_engine_sentence( None, MEASURED_STANDARD_ERROR )
        self.assertTrue( sentence.startswith( "invalid model selection" ) )
        self.assertNotIn( "warning", sentence )

    def test_the_prefix_is_read_in_either_case( self ):
        self.assertEqual( read_engine_sentence( None, [ "Error: sign-in required" ] ), "sign-in required" )

    def test_an_error_that_is_not_text_is_passed_over( self ):
        for error in ( { "code": 400, "message": "bad model" }, 400, [ "bad model" ], True ):
            self.assertEqual( read_engine_sentence( error, [ "error: bad model" ] ), "bad model" )
            self.assertEqual( read_engine_sentence( error, [] ), NO_SENTENCE )

    def test_the_last_line_is_taken_when_no_line_says_error( self ):
        self.assertEqual( read_engine_sentence( "", [ "first", "  ", "panic:   out of\tluck" ] ), "panic: out of luck" )

    def test_nothing_written_is_said_in_the_kernels_words( self ):
        self.assertEqual( read_engine_sentence( None, [] ), NO_SENTENCE )
        self.assertEqual( read_engine_sentence( "  ", [ " " ] ), NO_SENTENCE )


class TheLinesAreBuiltByTheModulesThatHoldThem( unittest.TestCase ):
    """Row 163, ruling 5: this module words nothing; what it returns is what the two line-building modules take."""

    def test_the_reasons_are_the_deferred_wakes_causes( self ):
        for outcome in ( REFUSED, SILENT ):
            deferred_wake.check_reason( get_reason( outcome ) )

    def test_the_sentence_as_read_goes_into_both_lines_whole( self ):
        sentence = read_engine_sentence( MEASURED_ERROR, MEASURED_STANDARD_ERROR )
        new      = manager_advice.build_refused_launch_advice( "Ada", sentence )
        existing = deferred_wake.build_deferral_advice( "Ada", get_reason( REFUSED ), engine_sentence=sentence )
        self.assertEqual( new.body, f'Ada did not start: its engine refused the launch. The engine said: "{sentence}".' )
        self.assertEqual( existing.body, f'Ada\'s wake is deferred: its engine refused the launch. The engine said: "{sentence}". '
                                         "Its message is kept, and it wakes when it is re-spun." )
        self.assertEqual( ( new.body.count( '"' ), existing.body.count( '"' ) ), ( 2, 2 ) )

    def test_the_kernels_own_words_stand_where_the_engine_gave_none( self ):
        self.assertEqual( manager_advice.build_refused_launch_advice( "Ada", read_engine_sentence( None, [] ) ).body,
                          'Ada did not start: its engine refused the launch. The engine said: "the engine gave no reason".' )


class TheHeldTurnWatchCoversAQuietTurn( unittest.TestCase ):

    def test_busy_with_no_open_call_and_nothing_for_the_threshold( self ):
        self.assertTrue( is_quiet_turn( True, False, 600, 600, False ) )

    def test_not_before_the_threshold_not_twice_not_idle_not_with_an_open_call( self ):
        self.assertFalse( is_quiet_turn( True, False, 599, 600, False ) )
        self.assertFalse( is_quiet_turn( True, False, 900, 600, True ) )
        self.assertFalse( is_quiet_turn( False, False, 900, 600, False ) )
        self.assertFalse( is_quiet_turn( True, True, 900, 600, False ) )


class ALaunchNotYetMeasuredIsRecordedOnce( unittest.TestCase ):

    def test_at_the_end_of_the_first_turn_with_usage_and_no_model_name( self ):
        self.assertTrue( is_unmeasured( True, True, None, False ) )

    def test_not_twice_not_mid_turn_not_without_usage_not_once_named( self ):
        self.assertFalse( is_unmeasured( True, True, None, True ) )
        self.assertFalse( is_unmeasured( False, True, None, False ) )
        self.assertFalse( is_unmeasured( True, False, None, False ) )
        self.assertFalse( is_unmeasured( True, True, "gemini-3.5-flash-lite", False ) )


if __name__ == "__main__":
    unittest.main()
