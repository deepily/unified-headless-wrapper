"""Tests for deferred_wake.py (rows 104, 108, 106, 21, 156 and 163 of "Outstanding actions", ruled 2026-11-20 to 2026-11-29)."""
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

    def test_the_two_lines_of_the_first_ruling( self ):
        self.assertEqual( build_manager_sentence( "Cass", "configuration", "kernel fleet batch cap" ),
            "Cass's wake is deferred: the kernel's settings file has a bad key, kernel fleet batch cap. Its message is kept, and it wakes when the file is corrected." )
        self.assertEqual( build_manager_sentence( "Cass", "host_capacity" ),
            "Cass's wake is deferred: the host has no room for it. Its message is kept, and it wakes when room is freed." )

    def test_the_two_lines_of_the_sign_in_and_quota_ruling( self ):
        self.assertEqual( build_manager_sentence( "Cass", "engine_login" ),
            "Cass's wake is deferred: its engine's sign-in has lapsed. Its message is kept, and it wakes when the sign-in is restored." )
        self.assertEqual( build_manager_sentence( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING ),
            "Cass's wake is deferred: the Claude and GPT token buffet is exhausted until 3:42 PM Thursday. Its message is kept, and it wakes when the buffet refills." )

    def test_every_cause_makes_two_sentences( self ):
        lines = [ build_manager_sentence( "Cass", "configuration", key ) for key in KEYS ]
        lines += [ build_manager_sentence( "Cass", "host_capacity" ), build_manager_sentence( "Cass", "engine_login" ),
                   build_manager_sentence( "Cass", "engine_quota", pool_name="Gemini", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING ) ]
        for line in lines:
            self.assertTrue( line.endswith( "." ) and line.count( ". " ) == 1, line )

    def test_a_key_is_named_for_a_broken_file_and_for_nothing_else( self ):
        with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "configuration" )
        for reason in ( "host_capacity", "engine_login" ):
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", reason, "kernel fleet batch cap" )
        with self.assertRaises( ValueError ):
            build_manager_sentence( "Cass", "engine_quota", "kernel fleet batch cap", pool_name="Gemini", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )

    def test_an_empty_or_blank_key_is_refused_like_a_missing_one( self ):
        for key in ( "", "   " ):
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "configuration", key )
            with self.assertRaises( ValueError ): build_deferral_advice( "Cass", "configuration", key )
            with self.assertRaises( ValueError ): build_manager_sentence( "Cass", "host_capacity", key )

    def test_a_pool_and_its_reset_time_are_named_for_an_exhausted_allowance_and_for_nothing_else( self ):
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
        for reason in ( "engine_meter", "reserve", "", None ):
            for call in ( deferred_wake.check_reason, lambda r: build_manager_sentence( "Cass", r ), lambda r: build_deferral_advice( "Cass", r ) ):
                with self.assertRaises( ValueError ): call( reason )

    def test_a_person_never_reads_the_word_pool( self ):
        line = build_manager_sentence( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )
        self.assertNotIn( "pool", line )
        self.assertEqual( line.count( "buffet" ), 2 )

    def test_all_six_causes_of_a_deferred_wake_have_words( self ):
        six = { "configuration", "host_capacity", "engine_login", "engine_quota", "engine_refused", "engine_silent" }
        for table in ( deferred_wake.LEVELS, deferred_wake.CAUSES, deferred_wake.REMEDIES ):
            self.assertEqual( set( table ), six )

class TheResetTimeIsWrittenWithItsWeekday( unittest.TestCase ):

    def test_the_form_of_the_ruling( self ):
        self.assertEqual( format_reset_time( THURSDAY_AFTERNOON, MONDAY_MORNING ), "3:42 PM Thursday" )

    def test_midnight_noon_and_a_single_digit_minute( self ):
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 23, 0, 5 ),   MONDAY_MORNING ), "12:05 AM Monday" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 28, 12, 0 ),  MONDAY_MORNING ), "12:00 PM Saturday" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 28, 23, 59 ), MONDAY_MORNING ), "11:59 PM Saturday" )

    def test_a_zone_is_never_named( self ):
        eastern = datetime.timezone( datetime.timedelta( hours=-5 ), "EST" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 26, 15, 42, tzinfo=eastern ), datetime.datetime( 2026, 11, 23, 9, 0, tzinfo=eastern ) ), "3:42 PM Thursday" )

class AResetSixOrMoreDaysAwayCarriesItsDate( unittest.TestCase ):

    def test_the_same_weekday_a_week_on_is_told_from_today( self ):
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 12, 3, 15, 42 ), datetime.datetime( 2026, 11, 26, 16, 0 ) ), "3:42 PM Thursday, December 3" )

    def test_the_date_begins_at_six_days_to_the_second( self ):
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 29, 9, 0 ),  MONDAY_MORNING ), "9:00 AM Sunday, November 29" )
        self.assertEqual( format_reset_time( datetime.datetime( 2026, 11, 29, 8, 59 ), MONDAY_MORNING ), "8:59 AM Sunday" )

    def test_the_reset_the_older_engine_stated_148_hours_ahead( self ):
        moment = MONDAY_MORNING + datetime.timedelta( hours=148, minutes=49, seconds=28 )
        self.assertEqual( format_reset_time( moment, MONDAY_MORNING ), "1:49 PM Sunday, November 29" )

    def test_the_deferred_wake_sentence_carries_the_date( self ):
        self.assertEqual( build_manager_sentence( "Cass", "engine_quota", pool_name="Claude", reset_time=datetime.datetime( 2026, 12, 3, 15, 42 ), now=THURSDAY_AFTERNOON ),
            "Cass's wake is deferred: the Claude token buffet is exhausted until 3:42 PM Thursday, December 3. Its message is kept, and it wakes when the buffet refills." )

class TheLevelsFollowWhoMustAct( unittest.TestCase ):

    def test_a_person_must_act_for_an_alert_and_time_ends_an_info( self ):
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
        lapsed = build_deferral_advice( "Cass", "engine_login" )
        spent  = build_deferral_advice( "Cass", "engine_quota", pool_name="Claude and GPT", reset_time=THURSDAY_AFTERNOON, now=MONDAY_MORNING )
        self.assertEqual( manager_advice.build_manager_block( "14:02:11", "9f3c2a71", lapsed.level, lapsed.word, lapsed.body ).splitlines()[ 0 ],
                          "[kernel 14:02:11 alert deferred 9f3c2a71]" )
        self.assertEqual( manager_advice.build_manager_block( "14:02:11", "9f3c2a71", spent.level, spent.word, spent.body ).splitlines()[ 0 ],
                          "[kernel 14:02:11 info deferred 9f3c2a71]" )
        self.assertEqual( manager_advice.build_human_card( lapsed.level, lapsed.body ), { "message": lapsed.body, "priority": "high", "type": "alert" } )
        self.assertEqual( manager_advice.build_human_card( spent.level, spent.body ),   { "message": spent.body, "priority": "low", "type": "info" } )

    def test_each_conditions_own_line( self ):
        self.assertEqual( deferred_wake.SETTINGS_FILE_NOTICE_LEVEL, ( "urgent", "alert" ) )
        self.assertEqual( deferred_wake.SIGN_IN_NOTICE_LEVEL,       ( "urgent", "alert" ) )
        self.assertEqual( deferred_wake.POOL_BLOCKED_NOTICE_LEVEL,  ( "high", "alert" ) )
        self.assertEqual( deferred_wake.POOL_REOPENED_NOTICE_LEVEL, ( "low", "info" ) )

    def test_the_module_sends_nothing_and_holds_no_second_copy_of_the_levels( self ):
        for retired in ( "NOTICE_LEVELS", "BLOCK_WORDS", "get_notice_level", "build_manager_block", "build_human_card" ):
            self.assertFalse( hasattr( deferred_wake, retired ), retired )

class ALaunchThatDidNotStartDefersTheWake( unittest.TestCase ):
    """Rows 156 and 163: the fifth and sixth causes, held in this module's tables with the other four."""

    def test_the_two_sentences( self ):
        self.assertEqual( build_manager_sentence( "Cass", "engine_refused", engine_sentence="model x is not recognized" ),
            'Cass\'s wake is deferred: its engine refused the launch. The engine said: "model x is not recognized". '
            "Its message is kept, and it wakes when it is re-spun." )
        self.assertEqual( build_manager_sentence( "Cass", "engine_silent", opening_seconds=30 ),
            "Cass's wake is deferred: its engine was not ready within 30 seconds. Its message is kept, and it wakes when it is re-spun." )
        self.assertIn( "within 1 second. Its", build_manager_sentence( "Cass", "engine_silent", opening_seconds=1 ) )

    def test_both_are_alerts_sent_as_every_deferred_wake_is( self ):
        refused = build_deferral_advice( "Cass", "engine_refused", engine_sentence="model x is not recognized" )
        silent  = build_deferral_advice( "Cass", "engine_silent", opening_seconds=30 )
        for line in ( refused, silent ):
            self.assertEqual( ( line.level, line.word ), ( "alert", "deferred" ) )
            self.assertTrue( manager_advice.build_manager_block( "13:02:10", "3f9a1c2e", line.level, line.word, line.body ).startswith( "[kernel 13:02:10 alert deferred 3f9a1c2e]\n" ) )
            self.assertEqual( manager_advice.build_human_card( line.level, line.body ), { "message": line.body, "priority": "high", "type": "alert" } )

    def test_each_part_is_named_for_its_own_cause_and_for_nothing_else( self ):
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
