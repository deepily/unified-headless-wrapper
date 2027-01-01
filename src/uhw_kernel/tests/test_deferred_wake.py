"""
Tests for deferred_wake.py.

Covers manager sentence formatting, reset-time formatting, deferral advice levels,
and argument validation across all six deferred-wake causes.
"""
import datetime
import unittest

from uhw_kernel import deferred_wake
from uhw_kernel import manager_advice
from uhw_kernel.deferred_wake import build_deferral_advice, build_manager_sentence, format_reset_time

KEYS = ( "kernel fleet size cap", "kernel fleet size cap maximum", "kernel fleet batch cap", "kernel fleet skeleton crew",
         "kernel host reserve ratio", "kernel host reserve floor bytes", "kernel memory agy reserve bytes",
         "kernel memory agy cap bytes", "kernel memory notice ratio", "kernel memory respin ratio", "kernel memory respin window hours" )

THURSDAY_AFTERNOON = datetime.datetime( 2026, 11, 26, 15, 42 )
MONDAY_MORNING     = datetime.datetime( 2026, 11, 23, 9, 0 )      # three days before it

class TheManagersLineHasOneForm( unittest.TestCase ):

    """
    Tests the wording and argument validation of deferred-wake manager sentences.

    Covers exact two-sentence phrasing for configuration, capacity, login, and quota deferrals. Checks `ValueError` handling for unknown reasons and mismatched arguments. Verifies that all six deferred-wake causes appear in the module's wording tables.
    """
    def test_the_two_lines_of_the_first_ruling( self ):
        """
        Verify build_manager_sentence output for configuration and host capacity deferrals.

        Ensures:
            - Configuration deferral includes the bad key name and file-correction wording.
            - Host capacity deferral states that the host has no room and wakes when room is freed.

        Raises:
            - AssertionError when either generated sentence differs from the expected text.
        """
        self.assertEqual( build_manager_sentence( "Cass", "configuration", "kernel fleet batch cap" ),
            "Cass's wake is deferred: the kernel's settings file has a bad key, kernel fleet batch cap. Its message is kept, and it wakes when the file is corrected." )
        self.assertEqual( build_manager_sentence( "Cass", "host_capacity" ),
            "Cass's wake is deferred: the host has no room for it. Its message is kept, and it wakes when room is freed." )

    def test_the_two_lines_of_the_sign_in_and_quota_ruling( self ):
        """
        Verify manager sentences for engine login and engine quota deferrals.

        Ensures:
            - `build_manager_sentence` formats the expected deferred-wake message for `engine_login`.
            - `build_manager_sentence` formats the expected deferred-wake message for `engine_quota` with pool name and reset time.

        Raises:
            - AssertionError when either formatted sentence does not match the expected text.
        """
        self.assertEqual( build_manager_sentence( "Cass", "engine_login" ),
            "Cass's wake is deferred: its engine's sign-in has lapsed. Its message is kept, and it wakes when the sign-in is restored." )
        self.assertEqual( build_manager_sentence( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING ),
            "Cass's wake is deferred: the Claude and GPT token buffet is exhausted until 3:42 PM Thursday. Its message is kept, and it wakes when the buffet refills." )

    def test_every_cause_makes_two_sentences( self ):
        """
        Verify every deferred-wake cause produces two sentences.

        Checks configuration keys alongside host_capacity, engine_login, and engine_quota.

        Ensures:
            - Every output from `build_manager_sentence` ends with a period and contains one `". "` separator.

        Raises:
            - AssertionError when any output does not form two sentences.
        """
        lines = [ build_manager_sentence( "Cass", "configuration", key ) for key in KEYS ]
        lines += [ build_manager_sentence( "Cass", "host_capacity" ), build_manager_sentence( "Cass", "engine_login" ),
                   build_manager_sentence( "Cass", "engine_quota", pool_name="Gemini", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING ) ]
        for line in lines:
            self.assertTrue( line.endswith( "." ) and line.count( ". " ) == 1, line )

    def test_a_key_is_named_for_a_broken_file_and_for_nothing_else( self ):
        """
        Verify build_manager_sentence requires a key for configuration and rejects it elsewhere.

        Ensures:
            - `build_manager_sentence` raises `ValueError` when `configuration` omits a key.
            - `build_manager_sentence` raises `ValueError` when `host_capacity`, `engine_login`, or `engine_quota` supplies a key.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "configuration" )
        for reason in ( "host_capacity", "engine_login" ):
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", reason, "kernel fleet batch cap" )
        with self.assertRaises( ValueError ):
            build_manager_sentence( "Cass", "engine_quota", "kernel fleet batch cap", pool_name="Gemini", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )

    def test_an_empty_or_blank_key_is_refused_like_a_missing_one( self ):
        """
        Verify empty and whitespace-only keys raise ValueError in wake builders.

        Ensures:
            - `build_manager_sentence` raises `ValueError` for empty and blank keys with `configuration` and `host_capacity`.
            - `build_deferral_advice` raises `ValueError` for empty and blank keys with `configuration`.

        Raises:
            - nothing
        """
        for key in ( "", "   " ):
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "configuration", key )
            with self.assertRaises( ValueError ): build_deferral_advice( "Cass", "configuration", key )
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "host_capacity", key )

    def test_a_pool_and_its_reset_time_are_named_for_an_exhausted_allowance_and_for_nothing_else( self ):
        """
        Verify pool and reset-time arguments apply only to engine_quota.

        Ensures:
            - Both builders raise ValueError for engine_quota when pool_name, reset_time, or now is missing or blank.
            - build_manager_sentence raises ValueError when pool_name, reset_time, or now is passed for other reasons.

        Raises:
            - AssertionError when any invalid call fails to raise ValueError.
        """
        for arguments in ( {}, { "pool_name": "Gemini" }, { "reset_time": THURSDAY_AFTERNOON }, { "now": MONDAY_MORNING },
                           { "pool_name": "Gemini", "reset_time": THURSDAY_AFTERNOON }, { "pool_name": "Gemini", "now": MONDAY_MORNING },
                           { "pool_name": "", "reset_time": THURSDAY_AFTERNOON }, { "pool_name": "  ", "reset_time": THURSDAY_AFTERNOON } ):
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "engine_quota", **arguments )
            with self.assertRaises( ValueError ): build_deferral_advice( "Cass", "engine_quota", **arguments )
        for reason, key in ( ( "configuration", "kernel fleet batch cap" ), ( "host_capacity", None ), ( "engine_login", None ) ):
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", reason, key, pool_name="Gemini" )
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", reason, key, reset_time=THURSDAY_AFTERNOON )
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", reason, key, now=MONDAY_MORNING )

    def test_a_cause_the_module_does_not_know_is_a_value_error_on_every_path( self ):
        """
        Verify unknown deferral reasons raise ValueError on every entry point.

        Checks check_reason, build_manager_sentence, and build_deferral_advice with unrecognized strings, an empty string, and None.

        Ensures:
            - Each tested entry point raises ValueError for every unknown reason input.

        Raises:
            - AssertionError when any tested call does not raise ValueError.
        """
        for reason in ( "engine_meter", "reserve", "", None ):
            for call in ( deferred_wake.check_reason, lambda r: build_manager_sentence( "Cass", r ), lambda r: build_deferral_advice( "Cass", r ) ):
                with self.assertRaises( ValueError ): call( reason )

    def test_a_person_never_reads_the_word_pool( self ):
        """
        Verify that the manager sentence omits the word pool and uses buffet twice.

        Ensures:
            - The generated sentence for an engine quota does not contain "pool".
            - The generated sentence contains the word "buffet" twice.

        Raises:
            - AssertionError when the sentence includes "pool" or lacks two occurrences of "buffet".
        """
        line = build_manager_sentence( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )
        self.assertNotIn( "pool", line )
        self.assertEqual( line.count( "buffet" ), 2 )

    def test_all_eight_causes_of_a_deferred_wake_have_words( self ):
        """
        Verify all eight deferred-wake causes exist in every lookup table.

        Ensures:
            - The level, cause, and remedy tables each match the eight expected cause keys.

        Raises:
            - AssertionError when any table is missing a cause key or has an extra key.
        """
        eight = { "configuration", "host_capacity", "engine_login", "engine_quota", "engine_refused", "engine_silent", "engine_vetting_failed", "engine_vetting_unfinished" }
        for table in ( deferred_wake.LEVELS, deferred_wake.CAUSES, deferred_wake.REMEDIES ):
            self.assertEqual( set( table ), eight )

class TheResetTimeIsWrittenWithItsWeekday( unittest.TestCase ):

    """
    Tests that format_reset_time renders a 12-hour time with its weekday.

    Covers standard afternoon times, midnight, noon, and single-digit minutes. Also verifies that timezone names are omitted for timezone-aware inputs.
    """
    def test_the_form_of_the_ruling( self ):
        """
        Verify format_reset_time outputs "3:42 PM Thursday" for a Thursday afternoon reset.

        Ensures:
            - format_reset_time returns "3:42 PM Thursday" for the Thursday afternoon and Monday morning inputs.

        Raises:
            - AssertionError when format_reset_time returns a different string.
        """
        self.assertEqual( format_reset_time( THURSDAY_AFTERNOON, MONDAY_MORNING ), "3:42 PM Thursday" )

    def test_midnight_noon_and_a_single_digit_minute( self ):
        """
        Verify format_reset_time handles midnight, noon, and single-digit minutes.

        Ensures:
            - Midnight, noon, and late-evening datetimes format in 12-hour clock with zero-padded minutes.
            - Each formatted string includes the weekday name matching the input date.

        Raises:
            - AssertionError when any formatted output differs from the expected string.
        """
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 23, 0, 5 ),   MONDAY_MORNING ), "12:05 AM Monday" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 28, 12, 0 ),  MONDAY_MORNING ), "12:00 PM Saturday" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 28, 23, 59 ), MONDAY_MORNING ), "11:59 PM Saturday" )

    def test_a_zone_is_never_named( self ):
        """
        Verify that format_reset_time omits the timezone name from its output.

        Ensures:
            - Formatting a timezone-aware datetime returns the time and weekday without a zone name.

        Raises:
            - AssertionError when the formatted output does not match the expected string.
        """
        eastern = datetime.timezone( datetime.timedelta( hours=-5 ), "EST" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 26, 15, 42, tzinfo=eastern ), datetime.datetime( 2026, 11, 23, 9, 0, tzinfo=eastern ) ), "3:42 PM Thursday" )

class AResetSixOrMoreDaysAwayCarriesItsDate( unittest.TestCase ):

    """
    Verify that reset times six or more days away include the calendar date.

    Checks the six-day boundary in format_reset_time and confirms that build_manager_sentence carries the date in deferred-wake notices.
    """
    def test_the_same_weekday_a_week_on_is_told_from_today( self ):
        """
        Verify that a reset time one week later includes the calendar date.

        Ensures:
            - format_reset_time formats a timestamp seven days ahead with weekday, month, and day.

        Raises:
            - AssertionError when the formatted reset time differs from the expected string.
        """
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 12, 3, 15, 42 ), datetime.datetime( 2026, 11, 26, 16, 0 ) ), "3:42 PM Thursday, December 3" )

    def test_the_date_begins_at_six_days_to_the_second( self ):
        """
        Verify that format_reset_time includes the calendar date at the six-day boundary.

        Ensures:
            - A timestamp at six days from the reference time includes the month and day.
            - A timestamp one minute earlier omits the month and day.

        Raises:
            - AssertionError when either formatted string does not match the expected output.
        """
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 29, 9, 0 ),  MONDAY_MORNING ), "9:00 AM Sunday, November 29" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 29, 8, 59 ), MONDAY_MORNING ), "8:59 AM Sunday" )

    def test_the_reset_the_older_engine_stated_148_hours_ahead( self ):
        """
        Verify format_reset_time formats a reset 148 hours ahead with weekday and date.

        Ensures:
            - format_reset_time returns the 12-hour time, weekday, and month-day for a reset 148 hours and 49 minutes ahead.

        Raises:
            - nothing
        """
        moment = MONDAY_MORNING + datetime.timedelta( hours=148, minutes=49, seconds=28 )
        self.assertEqual( format_reset_time( moment, MONDAY_MORNING ), "1:49 PM Sunday, November 29" )

    def test_the_deferred_wake_sentence_carries_the_date( self ):
        """
        Verify that the deferred-wake sentence includes the reset time and calendar date.

        Ensures:
            - `build_manager_sentence` formats an `engine_quota` deferral with the pool name, reset time, and date.

        Raises:
            - AssertionError when the formatted sentence does not match the expected text.
        """
        self.assertEqual( build_manager_sentence( "Cass", "engine_quota", pool_name="Claude", reset_time=datetime.datetime( 2026, 12, 3, 15, 42 ), now=THURSDAY_AFTERNOON ),
            "Cass's wake is deferred: the Claude token buffet is exhausted until 3:42 PM Thursday, December 3. Its message is kept, and it wakes when the buffet refills." )

class TheLevelsFollowWhoMustAct( unittest.TestCase ):

    """
    Verify deferral notice levels, formatted outputs, and module boundaries.

    Checks that alert levels apply when a person must act and info levels apply when time resolves the condition. Also verifies manager blocks, human cards, notice level constants, and the absence of retired helpers on deferred_wake.
    """
    def test_a_person_must_act_for_an_alert_and_time_ends_an_info( self ):
        """
        Verify deferral advice levels, words, and bodies across four deferral reasons.

        Ensures:
            - configuration and engine_login advice use level "alert" and word "deferred".
            - host_capacity and engine_quota advice use level "info" and word "deferred".
            - Advice bodies match build_manager_sentence for configuration and engine_quota.

        Raises:
            - AssertionError when any advice level, word, or body differs from expected values.
        """
        broken = build_deferral_advice( "Cass", "configuration", "kernel fleet batch cap" )
        full   = build_deferral_advice( "Cass", "host_capacity" )
        lapsed = build_deferral_advice( "Cass", "engine_login" )
        spent  = build_deferral_advice( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )
        self.assertEqual( ( broken.level, broken.word ), ( "alert", "deferred" ) )
        self.assertEqual( ( full.level, full.word ),     ( "info", "deferred" ) )
        self.assertEqual( ( lapsed.level, lapsed.word ), ( "alert", "deferred" ) )
        self.assertEqual( ( spent.level, spent.word ),   ( "info", "deferred" ) )
        self.assertEqual( broken.body, build_manager_sentence( "Cass", "configuration", "kernel fleet batch cap" ) )
        self.assertEqual( spent.body,  build_manager_sentence( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING ) )

    def test_the_blocks_and_cards_as_advise_manager_sends_them( self ):
        """
        Verify manager blocks and human cards built from deferral advice.

        Checks both `engine_login` and `engine_quota` advice through `manager_advice.build_manager_block` and `manager_advice.build_human_card`.

        Ensures:
            - `engine_login` advice produces an `alert deferred` header and a high-priority `alert` card.
            - `engine_quota` advice produces an `info deferred` header and a low-priority `info` card.

        Raises:
            - AssertionError when any formatted block header or human card differs from the expected value.
        """
        lapsed = build_deferral_advice( "Cass", "engine_login" )
        spent  = build_deferral_advice( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )
        self.assertEqual( manager_advice.build_manager_block( "14:02:11", "9f3c2a71", lapsed.level, lapsed.word, lapsed.body ).splitlines()[ 0 ],
                          "[kernel 14:02:11 alert deferred 9f3c2a71]" )
        self.assertEqual( manager_advice.build_manager_block( "14:02:11", "9f3c2a71", spent.level, spent.word, spent.body ).splitlines()[ 0 ],
                          "[kernel 14:02:11 info deferred 9f3c2a71]" )
        self.assertEqual( manager_advice.build_human_card( lapsed.level, lapsed.body ), { "message": lapsed.body, "priority": "high", "type": "alert" } )
        self.assertEqual( manager_advice.build_human_card( spent.level, spent.body ),   { "message": spent.body, "priority": "low", "type": "info" } )

    def test_each_conditions_own_line( self ):
        """
        Verify each deferred wake condition maps to its expected notice level tuple.

        Ensures:
            - Each of the four notice level constants matches its expected priority and severity pair.

        Raises:
            - AssertionError when any notice level constant differs from its expected tuple.
        """
        self.assertEqual( deferred_wake.SETTINGS_FILE_NOTICE_LEVEL, ( "urgent", "alert" ) )
        self.assertEqual( deferred_wake.SIGN_IN_NOTICE_LEVEL,       ( "urgent", "alert" ) )
        self.assertEqual( deferred_wake.POOL_BLOCKED_NOTICE_LEVEL,  ( "high", "alert" ) )
        self.assertEqual( deferred_wake.POOL_REOPENED_NOTICE_LEVEL, ( "low", "info" ) )

    def test_the_module_sends_nothing_and_holds_no_second_copy_of_the_levels( self ):
        """
        Verify that deferred_wake omits the retired notice-level and card-building symbols.

        Ensures:
            - `deferred_wake` has none of the five retired notice-level or formatting attributes.

        Raises:
            - AssertionError when `deferred_wake` exposes any of the retired attributes.
        """
        for retired in ( "NOTICE_LEVELS", "BLOCK_WORDS", "get_notice_level", "build_manager_block", "build_human_card" ):
            self.assertFalse( hasattr( deferred_wake, retired ), retired )

class ALaunchThatDidNotStartDefersTheWake( unittest.TestCase ):
    """
    Tests deferred-wake messages and alerts for engine_refused and engine_silent causes.

    Covers sentence formatting, alert delivery shape, and strict per-cause argument validation.
    """

    def test_the_two_sentences( self ):
        """
        Verify manager sentences for engine_refused and engine_silent deferred wakes.

        Ensures:
            - The engine_refused sentence includes the quoted engine error and deferral notice.
            - The engine_silent sentence formats plural and singular opening_seconds counts.

        Raises:
            - AssertionError when any built manager sentence does not match expected text.
        """
        self.assertEqual( build_manager_sentence( "Cass", "engine_refused", engine_sentence="model x is not recognized" ),
            'Cass\'s wake is deferred: its engine refused the launch. The engine said: "model x is not recognized". '
            "Its message is kept while the kernel runs, and it wakes when it is re-spun, or at its next message once the engine or its settings have changed." )
        self.assertEqual( build_manager_sentence( "Cass", "engine_silent", opening_seconds=30 ),
            "Cass's wake is deferred: its engine was not ready within 30 seconds. Its message is kept while the kernel runs, and it wakes when it is re-spun, "
            "or at its next message once the engine or its settings have changed." )
        self.assertIn( "within 1 second. Its", build_manager_sentence( "Cass", "engine_silent", opening_seconds=1 ) )

    def test_both_are_alerts_sent_as_every_deferred_wake_is( self ):
        """
        Verify that refused and silent deferrals emit alert-level deferred advice.

        Ensures:
            - Both engine_refused and engine_silent advice use level "alert" and word "deferred".
            - Manager blocks start with the alert-deferred kernel header.
            - Human cards have high priority and alert type.

        Raises:
            - AssertionError when any alert level, word, manager block, or human card check fails.
        """
        refused = build_deferral_advice( "Cass", "engine_refused", engine_sentence="model x is not recognized" )
        silent  = build_deferral_advice( "Cass", "engine_silent", opening_seconds=30 )
        for line in ( refused, silent ):
            self.assertEqual( ( line.level, line.word ), ( "alert", "deferred" ) )
            self.assertTrue( manager_advice.build_manager_block( "13:02:10", "3f9a1c2e", line.level, line.word, line.body ).startswith( "[kernel 13:02:10 alert deferred 3f9a1c2e]\n" ) )
            self.assertEqual( manager_advice.build_human_card( line.level, line.body ), { "message": line.body, "priority": "high", "type": "alert" } )

    def test_each_part_is_named_for_its_own_cause_and_for_nothing_else( self ):
        """
        Verify build_manager_sentence rejects missing, blank, or mismatched cause arguments.

        Ensures:
            - Missing or blank required fields for engine_refused and engine_silent raise ValueError.
            - Extra fields belonging to another cause raise ValueError.

        Raises:
            - AssertionError when an invalid call does not raise ValueError.
        """
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_refused" )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_refused", engine_sentence="  " )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_silent" )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_silent", opening_seconds=0 )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_silent", engine_sentence="x", opening_seconds=30 )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_refused", engine_sentence="x", opening_seconds=30 )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_login", engine_sentence="x" )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "host_capacity", opening_seconds=30 )
        self.assertRaises( ValueError, build_manager_sentence, "Cass", "engine_refused", key="kernel fleet size cap", engine_sentence="x" )

if __name__ == "__main__":
    unittest.main()
