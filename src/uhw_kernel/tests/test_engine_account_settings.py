"""
Unit tests for engine_account_settings.py.

Integration tests for admission re-reads live with configuration_reread.py. Heap refusal tests live with launch_environment.py.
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
    Return a copy of a settings dict with keyword updates applied.

    Requires:
        - pairs is a dict of settings
        - each keyword change is keyed by setting name, with None removing that setting

    Ensures:
        - returns a copy of pairs with the changes applied

    Raises:
        - nothing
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

    """
    Verify that load_account_timings enforces required keys and lower bounds.

    Checks that missing keys raise ConfigurationError with the offending key name. Verifies lower bounds on meter interval, reading max age, login reminder, and reopen threshold, with no upper bound.
    """
    def test_the_ruled_values_load( self ):
        """
        Verify that load_account_timings returns the expected AccountTimings values.

        Ensures:
            - The loaded AccountTimings instance matches AccountTimings(300, 900, 6, 15).

        Raises:
            - AssertionError when load_account_timings returns a different AccountTimings value.
        """
        self.assertEqual( load_account_timings( TIMINGS ), AccountTimings( 300, 900, 6, 15 ) )

    def test_each_key_is_required_and_refused_by_its_own_name( self ):
        """
        Verify that omitting any timing key raises ConfigurationError naming that key.

        Ensures:
            - Each timing key set to None makes load_account_timings fail with ConfigurationError carrying that key and the missing-key reason.

        Raises:
            - nothing
        """
        for key in TIMING_KEYS:
            with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ key: None } ) )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ), ( key, "missing: the key is required" ) )

    def test_the_meter_is_read_no_more_often_than_its_own_time_limit( self ):
        """
        Verify that meter_seconds requires an integer of at least 60.

        Ensures:
            - Values below 60, floats, non-numeric strings, and empty strings raise ConfigurationError for the meter setting key.
            - The value 60 is accepted and stored as 60.

        Raises:
            - AssertionError when an invalid value is accepted, the error key mismatches, or the returned meter_seconds is not 60.
            - ConfigurationError when "60" is rejected by load_account_timings.
        """
        for bad in ( "59", "0", "-300", "300.0", "five minutes", "" ):
            with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ METER_SECONDS: bad } ) )
            self.assertEqual( caught.exception.key, METER_SECONDS, bad )
        self.assertEqual( load_account_timings( change( TIMINGS, **{ METER_SECONDS: "60" } ) ).meter_seconds, 60 )

    def test_a_reading_must_outlive_the_interval_between_reads( self ):
        """
        Verify meter_max_age_seconds must exceed the interval between reads.

        Ensures:
            - load_account_timings raises ConfigurationError for invalid meter_max_age_seconds values.
            - load_account_timings accepts 301 as a valid meter_max_age_seconds value.

        Raises:
            - nothing
        """
        for bad in ( "60", "300", "299", "0", "" ):
            with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ METER_MAX_AGE_SECONDS: bad } ) )
            self.assertEqual( caught.exception.key, METER_MAX_AGE_SECONDS, bad )
        self.assertEqual( load_account_timings( change( TIMINGS, **{ METER_MAX_AGE_SECONDS: "301" } ) ).meter_max_age_seconds, 301 )

    def test_the_reminder_is_at_least_one_hour_and_the_reopening_threshold_may_be_zero( self ):
        """
        Verify minimum bounds for login reminder hours and card reopening threshold.

        Ensures:
            - A zero login reminder hour raises `ConfigurationError` for the reminder key.
            - A zero card reopening threshold loads with value `0`.
            - A negative card reopening threshold raises `ConfigurationError` for the threshold key.

        Raises:
            - nothing
        """
        with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ LOGIN_REMIND_HOURS: "0" } ) )
        self.assertEqual( caught.exception.key, LOGIN_REMIND_HOURS )
        self.assertEqual( load_account_timings( change( TIMINGS, **{ REOPEN_CARD_MIN_MINUTES: "0" } ) ).reopen_card_min_minutes, 0 )
        with self.assertRaises( ConfigurationError ) as caught: load_account_timings( change( TIMINGS, **{ REOPEN_CARD_MIN_MINUTES: "-1" } ) )
        self.assertEqual( caught.exception.key, REOPEN_CARD_MIN_MINUTES )

    def test_there_is_no_upper_bound( self ):
        """
        Verify that load_account_timings accepts large timing values without an upper bound.

        Ensures:
            - load_account_timings accepts large meter and login reminder settings without error.

        Raises:
            - nothing
        """
        load_account_timings( change( TIMINGS, **{ METER_SECONDS: "86400", METER_MAX_AGE_SECONDS: "172800", LOGIN_REMIND_HOURS: "720" } ) )

class TheOverageSwitchIsRequiredAndOneOfTwoWords( unittest.TestCase ):

    """
    Verify parse_overage accepts only "never" or "allow" for the overage setting.

    Checks that case and surrounding spaces are normalized for valid values. Verifies that missing or invalid values raise ConfigurationError naming the key and quoting the raw input.
    """
    def test_case_and_surrounding_spaces_are_forgiven( self ):
        """
        Verify that parse_overage normalizes letter case and strips surrounding spaces.

        Ensures:
            - Each mixed-case or padded input maps to its lowercase trimmed value.

        Raises:
            - AssertionError when parse_overage returns an unexpected value.
        """
        for word, expected in ( ( "never", "never" ), ( " Allow ", "allow" ), ( "NEVER", "never" ) ):
            self.assertEqual( parse_overage( { OVERAGE: word } ), expected )

    def test_a_missing_key_and_any_other_word_are_refused_by_name( self ):
        """
        Verify parse_overage rejects a missing overage key and unknown values by key name.

        Checks an empty mapping and the values "", "yes", "allowed", and "true".

        Ensures:
            - Each invalid input raises ConfigurationError naming the overage key.

        Raises:
            - AssertionError when parse_overage accepts an invalid input or omits the key name.
        """
        for pairs in ( {}, { OVERAGE: "" }, { OVERAGE: "yes" }, { OVERAGE: "allowed" }, { OVERAGE: "true" } ):
            with self.assertRaises( ConfigurationError ) as caught: parse_overage( pairs )
            self.assertEqual( caught.exception.key, OVERAGE )

    def test_the_refusal_repeats_the_value_as_typed( self ):
        """
        Verify that parse_overage echoes the unstripped invalid value in its error reason.

        Ensures:
            - parse_overage raises ConfigurationError for an invalid overage value.
            - The exception reason includes the exact input string with surrounding spaces.

        Raises:
            - nothing
        """
        with self.assertRaises( ConfigurationError ) as caught: parse_overage( { OVERAGE: " Sometimes " } )
        self.assertEqual( caught.exception.reason, "not one of the following values [never, allow]: ' Sometimes '" )

class AWithdrawnKeyIsAcceptedAndIgnored( unittest.TestCase ):

    """
    Verify that withdrawn account setting keys are accepted and ignored.

    Checks that loading settings with the five withdrawn keys matches the baseline. Also checks that the file storage environment variable remains enabled regardless of the withdrawn key.
    """
    WITHDRAWN = { "kernel engine login check seconds": "600", "kernel engine login warn hours": "24",
                  "kernel engine force file storage": "false", "kernel usage rollup at": "00:10", "kernel engine prices": "" }

    def test_a_file_that_still_carries_the_five_older_keys_loads_as_one_without_them( self ):
        """
        Verify that withdrawn account setting keys are ignored when loading settings.

        Ensures:
            - Loading settings with the withdrawn keys matches loading the baseline settings.

        Raises:
            - AssertionError when the loaded settings differ.
        """
        self.assertEqual( load_account_settings( { **BASELINE, **self.WITHDRAWN } ), load_account_settings( BASELINE ) )

    def test_the_file_storage_variables_are_sent_whatever_the_file_says( self ):
        """
        Verify that file storage stays enabled even when settings disable it.

        Ensures:
            - `FILE_STORAGE_ENVIRONMENT` holds both file-storage variables after loading settings with file storage disabled.

        Raises:
            - AssertionError when the environment mapping does not match the expected value.
        """
        load_account_settings( { **BASELINE, "kernel engine force file storage": "false" } )
        self.assertEqual( FILE_STORAGE_ENVIRONMENT, { "GEMINI_FORCE_FILE_STORAGE": "true", "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "1" } )

class APoolNameKeyCarriesAName( unittest.TestCase ):

    """
    Tests loading and validation of engine pool name settings via load_pool_names.

    Checks key normalization, whitespace stripping, optionality, and ignoring malformed keys. Also verifies ConfigurationError on blank values or duplicate pool entries.
    """
    def test_names_load_under_the_pool_key( self ):
        """
        Verify that load_pool_names maps pool keys and strips whitespace from names.

        Ensures:
            - Pool name keys map to underscore-separated pool identifiers with trimmed values.

        Raises:
            - AssertionError when load_pool_names returns an unexpected mapping.
        """
        pairs = { "kernel engine pool name third party models": " Claude ", "kernel engine pool name gemini pro next": "Gemini Pro" }
        self.assertEqual( load_pool_names( pairs ), { "third_party_models": "Claude", "gemini_pro_next": "Gemini Pro" } )

    def test_no_name_key_is_required( self ):
        """
        Verify that load_pool_names returns an empty dict when no name key is present.

        Ensures:
            - Asserts that load_pool_names returns an empty dict for input without a name key.

        Raises:
            - AssertionError when load_pool_names returns a non-empty result.
        """
        self.assertEqual( load_pool_names( TIMINGS ), {} )

    def test_a_blank_value_is_refused_by_the_key( self ):
        """
        Verify that blank pool names raise ConfigurationError with the offending key.

        Ensures:
            - load_pool_names raises ConfigurationError for empty and whitespace-only values.
            - The raised exception records the offending configuration key.

        Raises:
            - AssertionError when an assertion fails.
        """
        for blank in ( "", "   " ):
            with self.assertRaises( ConfigurationError ) as caught: load_pool_names( { "kernel engine pool name third party models": blank } )
            self.assertEqual( caught.exception.key, "kernel engine pool name third party models" )

    def test_a_second_setting_for_one_pool_is_refused_by_its_name( self ):
        """
        Verify load_pool_names rejects a second key naming the same pool.

        Two keys that differ only by a space and an underscore map to the same pool name.

        Ensures:
            - load_pool_names raises ConfigurationError when two keys name the same pool.
            - The exception key and reason identify the duplicate key, the pool, and the earlier key.

        Raises:
            - AssertionError when ConfigurationError is not raised or its key or reason differs.
        """
        pairs = { "kernel engine pool name third party models": "Claude", "kernel engine pool name third_party models": "Other" }
        with self.assertRaises( ConfigurationError ) as caught: load_pool_names( pairs )
        self.assertEqual( caught.exception.key, "kernel engine pool name third_party models" )
        self.assertEqual( caught.exception.reason, "a second name for the pool 'third_party_models': `kernel engine pool name third party models` already names it" )

    def test_the_bare_key_and_a_misspelled_one_are_passed_over( self ):
        """
        Verify that load_pool_names ignores bare and misspelled pool-name keys.

        Ensures:
            - load_pool_names returns an empty dictionary for both invalid keys.

        Raises:
            - AssertionError when load_pool_names returns a non-empty dictionary.
        """
        self.assertEqual( load_pool_names( { "kernel engine pool name": "Claude", "kernel engine pool names x": "Claude" } ), {} )

class PricesAreOneKeyForEachNumber( unittest.TestCase ):

    """
    Tests loading and validating per-model price settings from configuration keys.

    Checks that complete model rows load as prices while absent models return None. Verifies that partial rows, invalid numeric formats, unknown quantities, and multi-word model names raise ConfigurationError.
    """
    PRICED = { f"{FABLE} input": "3.00", f"{FABLE} output": "15", f"{FABLE} cache read": "0.30" }

    def test_a_whole_row_loads_and_an_absent_model_is_unpriced( self ):
        """
        Verify that complete price rows load and absent models return None.

        Ensures:
            - `load_prices` parses `self.PRICED` into a `ModelPrice` for `"Claude-Fable-5.2"`.
            - `get_model_price` returns None for an absent model name.
            - `load_prices` returns an empty dict for `TIMINGS`.

        Raises:
            - nothing
        """
        prices = load_prices( self.PRICED )
        self.assertEqual( get_model_price( prices, "Claude-Fable-5.2" ), ModelPrice( 3.0, 15.0, 0.3 ) )
        self.assertIsNone( get_model_price( prices, "gemini-pro-next" ) )
        self.assertEqual( load_prices( TIMINGS ), {} )

    def test_a_model_spelled_with_side_by_side_separators_finds_its_price_by_one_hyphen( self ):
        """
        Verify the price key and the price lookup share the one separator rule.

        Ensures:
            - A row written through `build_price_key` for `Vendor:=Model` loads under `vendor-model`.
            - `get_model_price` finds it by `Vendor:=Model` and by `vendor-model`.

        Raises:
            - AssertionError when either lookup misses.
        """
        pairs  = { build_price_key( "Vendor:=Model", quantity ): value for quantity, value in ( ( "input", "3" ), ( "output", "15" ), ( "cache read", "0.3" ) ) }
        prices = load_prices( pairs )
        self.assertEqual( list( prices ), [ "vendor-model" ] )
        self.assertEqual( get_model_price( prices, "Vendor:=Model" ), ModelPrice( 3.0, 15.0, 0.3 ) )
        self.assertEqual( get_model_price( prices, "vendor-model" ), ModelPrice( 3.0, 15.0, 0.3 ) )

    def test_a_partial_row_is_refused_by_the_missing_key( self ):
        """
        Verify load_prices rejects a partial price row and reports the missing key.

        Ensures:
            - Each missing quantity ("input", "output", "cache read") raises ConfigurationError.
            - The raised error's key matches the missing price key for claude-fable-5.2.

        Raises:
            - nothing
        """
        for quantity in ( "input", "output", "cache read" ):
            with self.assertRaises( ConfigurationError ) as caught: load_prices( change( self.PRICED, **{ f"{FABLE} {quantity}": None } ) )
            self.assertEqual( caught.exception.key, build_price_key( "claude-fable-5.2", quantity ) )

    def test_a_price_is_digits_with_at_most_one_decimal_point( self ):
        """
        Verify load_prices rejects malformed prices and parses valid decimal strings.

        Ensures:
            - Each invalid price string raises ConfigurationError with the offending key and reason.
            - Each valid price string parses to the expected dollar float value.

        Raises:
            - AssertionError when load_prices accepts an invalid price or parses a valid price incorrectly.
        """
        for bad in ( "-1", "free", "", "nan", "inf", "Infinity", "3_0", "3e0", "1e-3", ".5", "3.", "+3", "-0", "0x10", "$3.00", "3,00", "3.0.0", "３" ):
            with self.assertRaises( ConfigurationError ) as caught: load_prices( change( self.PRICED, **{ f"{FABLE} output": bad } ) )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ),
                              ( f"{FABLE} output", f"not a price in digits with at most one decimal point: {bad!r}" ), bad )
        for good, dollars in ( ( "0", 0.0 ), ( " 3.00 ", 3.0 ), ( "0.30", 0.3 ), ( "15", 15.0 ) ):
            self.assertEqual( load_prices( change( self.PRICED, **{ f"{FABLE} cache read": good } ) )[ "claude-fable-5.2" ].cache_read_dollars, dollars )

    def test_an_unknown_quantity_and_a_model_of_several_words_are_refused( self ):
        """
        Verify that load_prices rejects keys with unknown quantities or invalid model names.

        Ensures:
            - Each invalid price key raises ConfigurationError with its key attribute set to that key.

        Raises:
            - nothing
        """
        for key in ( f"{FABLE} cache write", f"{FABLE} thinking", "kernel engine prices claude fable input", "kernel engine prices input" ):
            with self.assertRaises( ConfigurationError ) as caught: load_prices( { key: "1" } )
            self.assertEqual( caught.exception.key, key )

class ALapseRecordsTheTimeSinceTheLastSignIn( unittest.TestCase ):

    """
    Verify that lapse records compute whole seconds elapsed since the last sign-in.

    Covers missing prior sign-in timestamps, floor rounding of elapsed time, zero elapsed seconds, and clocks moved backward.
    """
    def test_the_first_lapse_the_kernel_sees_has_no_figure_and_a_later_one_has( self ):
        """
        Verify build_lapse_record handles missing and present sign-in timestamps.

        Ensures:
            - Passing None for the sign-in time produces a None elapsed duration.
            - Passing a sign-in timestamp computes the integer seconds since sign-in.

        Raises:
            - AssertionError when build_lapse_record returns an unexpected record.
        """
        self.assertEqual( build_lapse_record( None, 5_000 ), { "state": "lapsed", "seconds_since_sign_in": None } )
        self.assertEqual( build_lapse_record( 1_000, 605_800.9 ), { "state": "lapsed", "seconds_since_sign_in": 604_800 } )

    def test_the_figure_is_rounded_down_and_is_none_when_the_clock_was_set_back( self ):
        """
        Verify elapsed seconds are floored and set to None when now precedes sign-in.

        Ensures:
            - Positive and zero elapsed durations floor seconds_since_sign_in to an integer.
            - Negative elapsed durations yield state "lapsed" and seconds_since_sign_in as None.

        Raises:
            - AssertionError when an assertion fails.
        """
        self.assertEqual( build_lapse_record( 100.9, 700.0 )[ "seconds_since_sign_in" ], 599 )
        self.assertEqual( build_lapse_record( 100.0, 100.0 )[ "seconds_since_sign_in" ], 0 )
        for now in ( 699.5, 100.0, 99.1 ):
            self.assertEqual( build_lapse_record( 700.0, now ), { "state": "lapsed", "seconds_since_sign_in": None } )
