"""
Tests for engine_account_settings.py (Quota-14 and the module's own tests, alone). The tests that join it to the
admission's re-read (`configuration_reread.py`, phase 2) and the heap refusal (`launch_environment.py`) go with those
modules.
"""
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.engine_account_settings import ( FILE_STORAGE_ENVIRONMENT, LOGIN_REMIND_HOURS, METER_MAX_AGE_SECONDS,
                                                         METER_SECONDS, OVERAGE, REOPEN_CARD_MIN_MINUTES, TIMING_KEYS, AccountTimings,
                                                         ModelPrice, build_lapse_record, build_price_key, get_model_price,
                                                         load_account_settings, load_account_timings, load_pool_names, load_prices,
                                                         parse_overage )


def change( pairs, **changes ):
    """
    Requires:
        - pairs is a dict of settings; each change is keyed by the setting's name, None meaning removed

    Ensures:
        - returns a copy of pairs with the changes made
    """
    changed = dict( pairs )
    for name, value in changes.items():
        if value is None: changed.pop( name, None )
        else:             changed[ name ] = value
    return changed


TIMINGS  = { METER_SECONDS: "300", METER_MAX_AGE_SECONDS: "900", LOGIN_REMIND_HOURS: "6", REOPEN_CARD_MIN_MINUTES: "15" }
BASELINE = { **TIMINGS, OVERAGE: "never" }
FABLE    = "kernel engine prices claude-fable-5.2"

class TheFourTimingKeysAreRequiredAndBounded( unittest.TestCase ):

    def test_the_ruled_values_load( self ):
        self.assertEqual( load_account_timings( TIMINGS ), AccountTimings( 300, 900, 6, 15 ) )

    def test_each_key_is_required_and_refused_by_its_own_name( self ):
        for key in TIMING_KEYS:
            with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ key: None } ) )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ), ( key, "missing: the key is required" ) )

    def test_the_meter_is_read_no_more_often_than_its_own_time_limit( self ):
        for bad in ( "59", "0", "-300", "300.0", "five minutes", "" ):
            with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ METER_SECONDS: bad } ) )
            self.assertEqual( caught.exception.key, METER_SECONDS, bad )
        self.assertEqual( load_account_timings( change( TIMINGS, **{ METER_SECONDS: "60" } ) ).meter_seconds, 60 )

    def test_a_reading_must_outlive_the_interval_between_reads( self ):
        for bad in ( "60", "300", "299", "0", "" ):
            with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ METER_MAX_AGE_SECONDS: bad } ) )
            self.assertEqual( caught.exception.key, METER_MAX_AGE_SECONDS, bad )
        self.assertEqual( load_account_timings( change( TIMINGS, **{ METER_MAX_AGE_SECONDS: "301" } ) ).meter_max_age_seconds, 301 )

    def test_the_reminder_is_at_least_one_hour_and_the_reopening_threshold_may_be_zero( self ):
        with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ LOGIN_REMIND_HOURS: "0" } ) )
        self.assertEqual( caught.exception.key, LOGIN_REMIND_HOURS )
        self.assertEqual( load_account_timings( change( TIMINGS, **{ REOPEN_CARD_MIN_MINUTES: "0" } ) ).reopen_card_min_minutes, 0 )
        with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ REOPEN_CARD_MIN_MINUTES: "-1" } ) )
        self.assertEqual( caught.exception.key, REOPEN_CARD_MIN_MINUTES )

    def test_there_is_no_upper_bound( self ):
        load_account_timings( change( TIMINGS, **{ METER_SECONDS: "86400", METER_MAX_AGE_SECONDS: "172800", LOGIN_REMIND_HOURS: "720" } ) )

class TheOverageSwitchIsRequiredAndOneOfTwoWords( unittest.TestCase ):

    def test_case_and_surrounding_spaces_are_forgiven( self ):
        for word, expected in ( ( "never", "never" ), ( " Allow ", "allow" ), ( "NEVER", "never" ) ):
            self.assertEqual( parse_overage( { OVERAGE: word } ), expected )

    def test_a_missing_key_and_any_other_word_are_refused_by_name( self ):
        for pairs in ( {}, { OVERAGE: "" }, { OVERAGE: "yes" }, { OVERAGE: "allowed" }, { OVERAGE: "true" } ):
            with self.assertRaises( ConfigurationError ) as caught: parse_overage( pairs )
            self.assertEqual( caught.exception.key, OVERAGE )

    def test_the_refusal_repeats_the_value_as_typed( self ):
        with self.assertRaises( ConfigurationError ) as caught: parse_overage( { OVERAGE: " Sometimes " } )
        self.assertEqual( caught.exception.reason, "not one of the following values [never, allow]: ' Sometimes '" )

class AWithdrawnKeyIsAcceptedAndIgnored( unittest.TestCase ):

    WITHDRAWN = { "kernel engine login check seconds": "600", "kernel engine login warn hours": "24",
                  "kernel engine force file storage": "false", "kernel usage rollup at": "00:10", "kernel engine prices": "" }

    def test_a_file_that_still_carries_the_five_older_keys_loads_as_one_without_them( self ):
        self.assertEqual( load_account_settings( { **BASELINE, **self.WITHDRAWN } ), load_account_settings( BASELINE ) )

    def test_the_file_storage_variable_is_sent_whatever_the_file_says( self ):
        load_account_settings( { **BASELINE, "kernel engine force file storage": "false" } )
        self.assertEqual( FILE_STORAGE_ENVIRONMENT, { "GEMINI_FORCE_FILE_STORAGE": "true" } )

class APoolNameKeyCarriesAName( unittest.TestCase ):

    def test_names_load_under_the_pool_key( self ):
        pairs = { "kernel engine pool name third party models": " Claude ", "kernel engine pool name gemini pro next": "Gemini Pro" }
        self.assertEqual( load_pool_names( pairs ), { "third_party_models": "Claude", "gemini_pro_next": "Gemini Pro" } )

    def test_no_name_key_is_required( self ):
        self.assertEqual( load_pool_names( TIMINGS ), {} )

    def test_a_blank_value_is_refused_by_the_key( self ):
        for blank in ( "", "   " ):
            with self.assertRaises( ConfigurationError ) as caught: load_pool_names( { "kernel engine pool name third party models": blank } )
            self.assertEqual( caught.exception.key, "kernel engine pool name third party models" )

    def test_a_second_setting_for_one_pool_is_refused_by_its_name( self ):
        pairs = { "kernel engine pool name third party models": "Claude", "kernel engine pool name third_party models": "Other" }
        with self.assertRaises( ConfigurationError ) as caught: load_pool_names( pairs )
        self.assertEqual( caught.exception.key, "kernel engine pool name third_party models" )
        self.assertEqual( caught.exception.reason, "a second name for the pool 'third_party_models': `kernel engine pool name third party models` already names it" )

    def test_the_bare_key_and_a_misspelled_one_are_passed_over( self ):
        self.assertEqual( load_pool_names( { "kernel engine pool name": "Claude", "kernel engine pool names x": "Claude" } ), {} )

class PricesAreOneKeyForEachNumber( unittest.TestCase ):

    PRICED = { f"{FABLE} input": "3.00", f"{FABLE} output": "15", f"{FABLE} cache read": "0.30" }

    def test_a_whole_row_loads_and_an_absent_model_is_unpriced( self ):
        prices = load_prices( self.PRICED )
        self.assertEqual( get_model_price( prices, "Claude-Fable-5.2" ), ModelPrice( 3.0, 15.0, 0.3 ) )
        self.assertIsNone( get_model_price( prices, "gemini-pro-next" ) )
        self.assertEqual( load_prices( TIMINGS ), {} )

    def test_a_partial_row_is_refused_by_the_missing_key( self ):
        for quantity in ( "input", "output", "cache read" ):
            with self.assertRaises( ConfigurationError ) as caught: load_prices( change( self.PRICED, **{ f"{FABLE} {quantity}": None } ) )
            self.assertEqual( caught.exception.key, build_price_key( "claude-fable-5.2", quantity ) )

    def test_a_price_is_digits_with_at_most_one_decimal_point( self ):
        for bad in ( "-1", "free", "", "nan", "inf", "Infinity", "3_0", "3e0", "1e-3", ".5", "3.", "+3", "-0", "0x10", "$3.00", "3,00", "3.0.0", "３" ):
            with self.assertRaises( ConfigurationError ) as caught: load_prices( change( self.PRICED, **{ f"{FABLE} output": bad } ) )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ),
                              ( f"{FABLE} output", f"not a price in digits with at most one decimal point: {bad!r}" ), bad )
        for good, dollars in ( ( "0", 0.0 ), ( " 3.00 ", 3.0 ), ( "0.30", 0.3 ), ( "15", 15.0 ) ):
            self.assertEqual( load_prices( change( self.PRICED, **{ f"{FABLE} cache read": good } ) )[ "claude-fable-5.2" ].cache_read_dollars, dollars )

    def test_an_unknown_quantity_and_a_model_of_several_words_are_refused( self ):
        for key in ( f"{FABLE} cache write", f"{FABLE} thinking", "kernel engine prices claude fable input", "kernel engine prices input" ):
            with self.assertRaises( ConfigurationError ) as caught: load_prices( { key: "1" } )
            self.assertEqual( caught.exception.key, key )

class ALapseRecordsTheTimeSinceTheLastSignIn( unittest.TestCase ):

    def test_the_first_lapse_the_kernel_sees_has_no_figure_and_a_later_one_has( self ):
        self.assertEqual( build_lapse_record( None, 5_000 ), { "state": "lapsed", "seconds_since_sign_in": None } )
        self.assertEqual( build_lapse_record( 1_000, 605_800.9 ), { "state": "lapsed", "seconds_since_sign_in": 604_800 } )

    def test_the_figure_is_rounded_down_and_is_none_when_the_clock_was_set_back( self ):
        self.assertEqual( build_lapse_record( 100.9, 700.0 )[ "seconds_since_sign_in" ], 599 )
        self.assertEqual( build_lapse_record( 100.0, 100.0 )[ "seconds_since_sign_in" ], 0 )
        for now in ( 699.5, 100.0, 99.1 ):
            self.assertEqual( build_lapse_record( 700.0, now ), { "state": "lapsed", "seconds_since_sign_in": None } )
