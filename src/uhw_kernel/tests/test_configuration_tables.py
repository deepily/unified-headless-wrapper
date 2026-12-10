"""
Tests for configuration_tables.py using Python's ConfigParser.

Inputs are built as lupin's ConfigurationManager builds them.
"""
import configparser
import unittest

from uhw_kernel.config.configuration_tables import (
    ConfigurationError, ContextPressure, ContextWindow, EngineMemory, MemorySettings, build_context_key, build_context_lines,
    get_context_window, load_context_pressure, load_context_windows, load_memory, load_memory_settings, get_engine_memory,
    build_memory_key, build_memory_lines, normalize_model_name,
)

ENGINES = ( "agy", "jetski", "claude" )

WINDOWS = [                                                  # the context-exhaustion spec's seven rows, values unchanged
    ( "agy",    "fable-5.1-high",        1000000, 256000 ),
    ( "agy",    "opus-5.5-high",         1000000, 256000 ),
    ( "agy",    "gemini-3.8-flash-high", 1048576, 256000 ),
    ( "jetski", "fable-5.1-high",        1000000, 256000 ),
    ( "jetski", "opus-5.5-high",         1000000, 256000 ),
    ( "claude", "claude-fable-5-1",      1000000, 987000 ),
    ( "claude", "claude-opus-5-5",       1000000, 987000 ),
]
MEMORY = [                                                   # the host-capacity spec's three rows, values unchanged
    ( "agy",    2147483648, 8589934592, 6144 ),
    ( "jetski", 2147483648, 8589934592, 6144 ),
    ( "claude", 2147483648, 8589934592, None ),
]
SINGLE = [ "kernel memory notice ratio = 0.60", "kernel memory respin ratio = 0.80", "kernel memory respin window hours = 6" ]

def read_pairs( lines, override=() ):
    """
    Return the merged key-value pairs for a parent block and child overrides.

    Parses lines as a parent INI section and override as a child section. Child keys overwrite parent keys one key at a time, matching manager inheritance.

    Requires:
        - lines and override are iterables of INI key-value lines.

    Ensures:
        - returns a dict of parent pairs updated with child pairs.

    Raises:
        - configparser.Error when lines or override contain invalid INI syntax.
    """
    parser = configparser.ConfigParser()
    parser.read_string( "[parent]\n" + "\n".join( lines ) + "\n[child]\n" + "\n".join( override ) )
    pairs = dict( parser.items( "parent" ) )
    pairs.update( parser.items( "child" ) )
    return pairs

PRESSURE = [                                                 # the context-exhaustion spec's six keys, values unchanged
    "kernel context pressure notice ratio 1m class = 0.40",   "kernel context pressure respin ratio 1m class = 0.50",
    "kernel context pressure notice ratio 200k class = 0.60", "kernel context pressure respin ratio 200k class = 0.75",
    "kernel context pressure class boundary tokens = 500000", "kernel context pressure compaction drop fraction = 0.50",
]

def build_base_lines():
    """
    Build the baseline configuration table lines.

    Ensures:
        - Returns the concatenated context, memory, single, and pressure lines.

    Raises:
        - nothing
    """
    return build_context_lines( WINDOWS ) + build_memory_lines( MEMORY ) + SINGLE + PRESSURE

class TheTablesLoad( unittest.TestCase ):

    """
    Verify loading of context window and engine memory configuration tables.

    Covers line counts, round-trip parsing, single-value child overrides, and missing entries. Checks that an absent model returns None while an absent engine raises ConfigurationError.
    """
    def test_line_counts( self ):
        """
        Verify that context and memory line builders return the expected line counts.

        Ensures:
            - `build_context_lines` returns 14 lines.
            - `build_memory_lines` returns 8 lines.

        Raises:
            - AssertionError when either line count differs from the expected value.
        """
        self.assertEqual( len( build_context_lines( WINDOWS ) ), 14 )
        self.assertEqual( len( build_memory_lines( MEMORY ) ), 8 )

    def test_context_windows_round_trip( self ):
        """
        Verify that loading context windows from base lines produces the expected table.

        Ensures:
            - Asserts the loaded table has seven entries and matches expected window sizes for sample pairs.

        Raises:
            - AssertionError when the table size or sampled context windows differ from expected values.
        """
        table = load_context_windows( read_pairs( build_base_lines() ), ENGINES )
        self.assertEqual( len( table ), 7 )
        self.assertEqual( table[ ( "agy", "gemini-3.8-flash-high" ) ], ContextWindow( 1048576, 256000 ) )
        self.assertEqual( table[ ( "claude", "claude-opus-5-5" ) ], ContextWindow( 1000000, 987000 ) )

    def test_memory_round_trip_and_claude_has_no_heap( self ):
        """
        Verify memory table loading for all engines and that claude has no heap.

        Ensures:
            - `table["agy"]` matches the expected `EngineMemory` values.
            - `table["claude"].heap_mebibytes` is `None`.
            - The loaded table contains keys `"agy"`, `"claude"`, and `"jetski"`.

        Raises:
            - AssertionError when any memory table assertion fails.
        """
        table = load_memory( read_pairs( build_base_lines() ), ENGINES )
        self.assertEqual( table[ "agy" ], EngineMemory( 2147483648, 8589934592, 6144 ) )
        self.assertIsNone( table[ "claude" ].heap_mebibytes )
        self.assertEqual( sorted( table ), [ "agy", "claude", "jetski" ] )

    def test_a_child_block_overrides_one_number( self ):
        """
        Verify that a child block overrides individual memory and context window numbers.

        Ensures:
            - The overridden memory cap and context ceiling replace base values while sibling fields stay intact.

        Raises:
            - AssertionError when loaded memory or context window values do not match expected results.
        """
        pairs = read_pairs( build_base_lines(), [ "kernel memory agy cap bytes = 4294967296", build_context_key( "agy", "opus-5.5-high", "ceiling tokens" ) + " = 200000" ] )
        self.assertEqual( load_memory( pairs, ENGINES )[ "agy" ], EngineMemory( 2147483648, 4294967296, 6144 ) )
        self.assertEqual( load_context_windows( pairs, ENGINES )[ ( "agy", "opus-5.5-high" ) ], ContextWindow( 1000000, 200000 ) )

    def test_an_absent_model_is_unknown_and_an_absent_engine_is_refused( self ):
        """
        Verify missing models return None while missing engines raise ConfigurationError.

        Ensures:
            - get_context_window returns None for a model absent from the loaded table.
            - get_engine_memory raises ConfigurationError naming the missing reserve-bytes key.

        Raises:
            - nothing
        """
        pairs = read_pairs( [ line for line in build_base_lines() if " jetski " not in line ] )
        self.assertIsNone( get_context_window( load_context_windows( pairs, ENGINES ), "agy", "some-new-model" ) )
        with self.assertRaises( ConfigurationError ) as caught:
            get_engine_memory( load_memory( pairs, ENGINES ), "jetski" )
        self.assertEqual( caught.exception.key, "kernel memory jetski reserve bytes" )

class TheRefusalOfAMisspeltQuantityHasOneForm( unittest.TestCase ):

    """
    Tests the error format when a context-window quantity is misspelt.

    Checks that load_context_windows raises ConfigurationError reporting the key's last two words against the allowed quantity names.
    """
    def test_the_offending_text_is_the_keys_last_two_words( self ):
        """
        Verify that an unknown metric key reports its last two words as the offending text.

        Ensures:
            - `load_context_windows` raises `ConfigurationError` whose reason quotes `'ceilng tokens'` as the invalid value.

        Raises:
            - nothing
        """
        pairs = read_pairs( build_base_lines(), [ "kernel context windows agy opus-5.5-high ceilng tokens = 1000" ] )
        with self.assertRaises( ConfigurationError ) as caught:
            load_context_windows( pairs, ENGINES )
        self.assertEqual( caught.exception.reason, "not one of the following values [window tokens, ceiling tokens]: 'ceilng tokens'" )

class TheEdgesOfTheOrderingsAreAccepted( unittest.TestCase ):

    """
    Tests that configuration loaders accept equal boundary values for ordered limits.

    Covers a context ceiling equal to its window and a memory reserve equal to its cap.
    """
    def test_a_ceiling_equal_to_its_window_and_a_reserve_equal_to_its_cap_are_accepted( self ):
        """
        Verify equal ceiling-to-window and reserve-to-cap boundary values are accepted.

        Ensures:
            - `load_context_windows` accepts a ceiling equal to the context window size.
            - `load_memory` accepts a reserve equal to the memory cap.

        Raises:
            - AssertionError when a loaded configuration does not match the expected boundary value.
        """
        window = build_context_key( "agy", "opus-5.5-high", "ceiling tokens" )
        pairs  = read_pairs( build_base_lines(), [ window + " = 1000000", "kernel memory agy reserve bytes = 8589934592" ] )
        self.assertEqual( load_context_windows( pairs, ENGINES )[ ( "agy", "opus-5.5-high" ) ], ContextWindow( 1000000, 1000000 ) )
        self.assertEqual( load_memory( pairs, ENGINES )[ "agy" ], EngineMemory( 8589934592, 8589934592, 6144 ) )

class TheModelNameIsNormalized( unittest.TestCase ):

    """
    Tests model name normalization and normalized context window lookup.

    Covers lowercasing, separator replacement, preserved punctuation, and looking up context windows with unnormalized model names.
    """
    def test_normalize( self ):
        """
        Verify that normalize_model_name canonicalizes model name strings as expected.

        Ensures:
            - Uppercase letters are lowercased.
            - Colons, equals signs, and whitespace are normalized to hyphens.
            - Brackets, slashes, and periods are preserved.

        Raises:
            - AssertionError when any normalized output differs from the expected value.
        """
        self.assertEqual( normalize_model_name( "Fable-5.1-High" ), "fable-5.1-high" )
        self.assertEqual( normalize_model_name( "vendor:Model 1" ), "vendor-model-1" )
        self.assertEqual( normalize_model_name( " a=b  c " ), "a-b-c" )
        self.assertEqual( normalize_model_name( "claude-fable-5-1[1m]" ), "claude-fable-5-1[1m]" )
        self.assertEqual( normalize_model_name( "vendor/model.2" ), "vendor/model.2" )
        self.assertEqual( normalize_model_name( "a: b=c" ), "a-b-c" )

    def test_separators_at_the_edges_and_side_by_side_each_leave_one_hyphen( self ):
        """
        Verify normalize_model_name keeps one hyphen for a separator run, including at the ends.

        Ensures:
            - A trailing or leading separator after the strip becomes one hyphen, kept.
            - A name of separators only becomes one hyphen.
            - Mixed adjacent separators `:`, `=` and whitespace in any order become one hyphen.

        Raises:
            - AssertionError when any normalized output differs from the expected value.
        """
        self.assertEqual( normalize_model_name( "a:" ), "a-" )
        self.assertEqual( normalize_model_name( ":a" ), "-a" )
        self.assertEqual( normalize_model_name( "::" ), "-" )
        self.assertEqual( normalize_model_name( "a =: b" ), "a-b" )
        self.assertEqual( normalize_model_name( "a:\t=b" ), "a-b" )

    def test_a_configured_name_with_side_by_side_separators_is_found_by_the_same_name( self ):
        """
        Verify a row set as `Vendor: Model` is found as `Vendor: Model` and as `vendor-model`.

        Ensures:
            - Both the load and the lookup apply the one rule, so `Vendor: Model` and `vendor-model` find the same row.

        Raises:
            - AssertionError when either lookup misses.
        """
        lines = build_base_lines() + build_context_lines( [ ( "claude", "Vendor: Model", 200000, 187000 ) ] )
        table = load_context_windows( read_pairs( lines ), ENGINES )
        self.assertEqual( get_context_window( table, "claude", "Vendor: Model" ), ContextWindow( 200000, 187000 ) )
        self.assertEqual( get_context_window( table, "claude", "vendor-model" ), ContextWindow( 200000, 187000 ) )

    def test_a_name_with_a_colon_and_capitals_finds_its_row( self ):
        """
        Verify context window lookup matches model names containing colons and capitals.

        Ensures:
            - Exact lookup returns the matching context window for names with colons and capitals.
            - Existing base entries remain retrievable alongside added entries.

        Raises:
            - AssertionError when a context window lookup does not return the expected value.
        """
        lines = build_base_lines() + build_context_lines( [ ( "claude", "Vendor:Model 1", 200000, 187000 ) ] )
        table = load_context_windows( read_pairs( lines ), ENGINES )
        self.assertEqual( get_context_window( table, "claude", "Vendor:Model 1" ), ContextWindow( 200000, 187000 ) )
        self.assertEqual( get_context_window( table, "agy", "Fable-5.1-High" ), ContextWindow( 1000000, 256000 ) )

class ABadRowIsRefused( unittest.TestCase ):

    """
    Verify that configuration table loaders reject malformed rows with ConfigurationError.

    Covers incomplete rows, misspelled quantities, unknown engines, multi-word model names, invalid values, and broken ordering. Also verifies that failed reloads leave existing tables untouched and single-valued keys are ignored.
    """
    def assert_refused( self, loader, lines, key, override=() ):
        """
        Assert that loader rejects the parsed lines with a ConfigurationError for key.

        Ensures:
            - loader raises ConfigurationError with its key attribute equal to key.
            - The string form of the raised error contains key.

        Raises:
            - AssertionError when loader does not raise ConfigurationError or the error omits key.
        """
        with self.assertRaises( ConfigurationError ) as caught:
            loader( read_pairs( lines, override ), ENGINES )
        self.assertEqual( caught.exception.key, key )
        self.assertIn( key, str( caught.exception ) )

    def test_half_a_row( self ):
        """
        Verify loaders refuse tables missing a required row entry.

        Removes one key from the base configuration lines and checks that
        load_context_windows and load_memory each reject the incomplete input.

        Ensures:
            - Both loaders reject inputs missing a required key.

        Raises:
            - AssertionError when either loader accepts an incomplete table.
        """
        key = build_context_key( "agy", "opus-5.5-high", "ceiling tokens" )
        self.assert_refused( load_context_windows, [ line for line in build_base_lines() if not line.startswith( key ) ], key )
        self.assert_refused( load_memory, [ line for line in build_base_lines() if not line.startswith( "kernel memory claude cap bytes" ) ], "kernel memory claude cap bytes" )

    def test_a_misspelled_quantity( self ):
        """
        Verify that loaders refuse configuration keys with misspelled quantity names.

        Checks both `load_context_windows` and `load_memory` against base lines with an invalid quantity key appended.

        Ensures:
            - Both loaders reject the appended malformed key via `assert_refused`.

        Raises:
            - AssertionError when either loader fails to refuse the misspelled key.
        """
        key = "kernel context windows agy opus-5.5-high cieling tokens"
        self.assert_refused( load_context_windows, build_base_lines() + [ key + " = 256000" ], key )
        self.assert_refused( load_memory, build_base_lines() + [ "kernel memory agy heap mib = 6144" ], "kernel memory agy heap mib" )

    def test_an_unknown_engine( self ):
        """
        Verify that memory and context-window loaders refuse unknown engine names.

        Ensures:
            - load_memory rejects a configuration key naming an unknown engine.
            - load_context_windows rejects a configuration key naming an unknown engine.

        Raises:
            - AssertionError when either loader accepts a key with an unknown engine.
        """
        self.assert_refused( load_memory, build_base_lines() + [ "kernel memory gemini cap bytes = 1" ], "kernel memory gemini cap bytes" )
        self.assert_refused( load_context_windows, build_base_lines() + [ "kernel context windows agi m window tokens = 1" ], "kernel context windows agi m window tokens" )

    def test_a_model_name_of_two_words( self ):
        """
        Verify that load_context_windows refuses a key with a two-word model name.

        Ensures:
            - load_context_windows rejects a context-window key whose model name contains two words.

        Raises:
            - nothing
        """
        key = "kernel context windows agy fable 5.1 window tokens"
        self.assert_refused( load_context_windows, build_base_lines() + [ key + " = 1000000" ], key )

    def test_not_a_number_and_a_trailing_comment( self ):
        """
        Verify that loaders refuse non-numeric values, trailing comments, and zero windows.

        Ensures:
            - `load_memory` refuses values with unit suffixes, trailing comments, or `"none"`.
            - `load_context_windows` refuses a zero token window.

        Raises:
            - AssertionError when a loader accepts an invalid configuration value.
        """
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy cap bytes", [ "kernel memory agy cap bytes = 8 GiB" ] )
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy cap bytes", [ "kernel memory agy cap bytes = 8589934592   ; 8 GiB" ] )
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy heap mebibytes", [ "kernel memory agy heap mebibytes = none" ] )
        self.assert_refused( load_context_windows, build_base_lines(), build_context_key( "agy", "opus-5.5-high", "window tokens" ), [ build_context_key( "agy", "opus-5.5-high", "window tokens" ) + " = 0" ] )

    def test_a_broken_ordering( self ):
        """
        Verify that context-window and memory loaders refuse broken ordering.

        Ensures:
            - `load_context_windows` refuses a ceiling tokens value of 1000001 for `claude-opus-5-5`.
            - `load_memory` refuses a `kernel memory agy cap bytes` value of 1073741824 against `kernel memory agy reserve bytes`.

        Raises:
            - AssertionError when either loader accepts the invalid ordering.
        """
        key = build_context_key( "claude", "claude-opus-5-5", "ceiling tokens" )
        self.assert_refused( load_context_windows, build_base_lines(), key, [ key + " = 1000001" ] )
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy reserve bytes", [ "kernel memory agy cap bytes = 1073741824" ] )

    def test_a_failed_re_read_leaves_the_table_in_use_untouched( self ):
        """
        Verify that a failed reload leaves the active memory table unchanged.

        Ensures:
            - load_memory raises ConfigurationError when given an invalid cap value.
            - The previously loaded memory table remains equal to its prior snapshot.

        Raises:
            - nothing
        """
        in_use = load_memory( read_pairs( build_base_lines() ), ENGINES )
        before = dict( in_use )
        with self.assertRaises( ConfigurationError ):
            load_memory( read_pairs( build_base_lines(), [ "kernel memory agy cap bytes = oops" ] ), ENGINES )
        self.assertEqual( in_use, before )

    def test_the_single_valued_keys_are_passed_over( self ):
        """
        Verify that memory loading skips single-valued keys and formats memory keys.

        Ensures:
            - `load_memory` returns three entries from the base configuration lines.
            - `build_memory_key` formats `"agy"` and `"cap bytes"` as `"kernel memory agy cap bytes"`.

        Raises:
            - AssertionError when an assertion fails.
        """
        self.assertEqual( len( load_memory( read_pairs( build_base_lines() ), ENGINES ) ), 3 )
        self.assertEqual( build_memory_key( "agy", "cap bytes" ), "kernel memory agy cap bytes" )

class TheSingleValuedKeysAreRequiredAndBounded( unittest.TestCase ):

    """
    Tests validation of single-valued memory and context-pressure configuration keys.

    Covers valid defaults, ratio bounds, ordering between notice and respin ratios, whole-number fields, drop fractions, and missing or misspelled keys. Each invalid case asserts that the loader raises ConfigurationError naming the expected key.
    """
    def assert_refused( self, loader, key, override=(), without=None ):
        """
        Assert that the loader rejects the modified base configuration for the given key.

        Builds base lines, drops any line starting with `without` if given, applies `override`, and passes the resulting pairs to `loader`.

        Requires:
            - `loader` is a callable accepting the output of `read_pairs`.
            - `override` is an iterable of key-value overrides accepted by `read_pairs`.

        Ensures:
            - `loader` raises `ConfigurationError` whose `key` attribute equals `key`.

        Raises:
            - `AssertionError` when `loader` does not raise `ConfigurationError` or when the exception key differs from `key`.
        """
        lines = [ line for line in build_base_lines() if without is None or not line.startswith( without + " =" ) ]
        with self.assertRaises( ConfigurationError ) as caught:
            loader( read_pairs( lines, override ) )
        self.assertEqual( caught.exception.key, key )

    def test_the_specs_values_load( self ):
        """
        Verify base configuration lines load expected memory settings and context pressure.

        Ensures:
            - `load_memory_settings` returns `MemorySettings(0.60, 0.80, 6)` for base lines.
            - `load_context_pressure` returns expected thresholds, token limit, and floor.

        Raises:
            - AssertionError when loaded configuration values do not match expected defaults.
        """
        self.assertEqual( load_memory_settings( read_pairs( build_base_lines() ) ), MemorySettings( 0.60, 0.80, 6 ) )
        self.assertEqual( load_context_pressure( read_pairs( build_base_lines() ) ),
                          ContextPressure( { "1m": 0.40, "200k": 0.60 }, { "1m": 0.50, "200k": 0.75 }, 500000, 0.50 ) )

    def test_a_ratio_out_of_range( self ):
        """
        Verify that out-of-range or non-numeric ratio settings are refused by the loaders.

        Ensures:
            - Both load_memory_settings and load_context_pressure reject invalid ratio values.

        Raises:
            - AssertionError when any loader accepts an invalid ratio setting.
        """
        self.assert_refused( load_memory_settings, "kernel memory respin ratio", [ "kernel memory respin ratio = 8.0" ] )
        self.assert_refused( load_memory_settings, "kernel memory notice ratio", [ "kernel memory notice ratio = 0" ] )
        self.assert_refused( load_memory_settings, "kernel memory notice ratio", [ "kernel memory notice ratio = sixty percent" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure respin ratio 200k class", [ "kernel context pressure respin ratio 200k class = 75" ] )

    def test_a_ratio_of_one_is_allowed( self ):
        """
        Verify that a respin ratio of 1 is accepted as a valid memory setting.

        Ensures:
            - load_memory_settings returns a respin_ratio of 1.0 for input 1.

        Raises:
            - AssertionError when respin_ratio does not equal 1.0.
        """
        self.assertEqual( load_memory_settings( read_pairs( build_base_lines(), [ "kernel memory respin ratio = 1" ] ) ).respin_ratio, 1.0 )

    def test_notice_not_below_respin( self ):
        """
        Verify notice ratios below the respin threshold are refused.

        Ensures:
            - `load_memory_settings` refuses a kernel memory notice ratio of 0.80.
            - `load_context_pressure` refuses a 1m-class context pressure notice ratio of 0.55.

        Raises:
            - nothing
        """
        self.assert_refused( load_memory_settings, "kernel memory notice ratio", [ "kernel memory notice ratio = 0.80" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure notice ratio 1m class", [ "kernel context pressure notice ratio 1m class = 0.55" ] )

    def test_the_whole_numbers_and_the_drop_fraction( self ):
        """
        Verify invalid whole-number settings and drop fraction values are refused.

        Checks zero, fractional, and suffixed whole-number inputs, plus a drop fraction of one.

        Ensures:
            - Memory respin window hours refuse zero and fractional values.
            - Context pressure class boundary tokens refuse suffixed values.
            - Context pressure compaction drop fraction refuses a value of one.

        Raises:
            - AssertionError when any invalid configuration value is accepted.
        """
        self.assert_refused( load_memory_settings, "kernel memory respin window hours", [ "kernel memory respin window hours = 0" ] )
        self.assert_refused( load_memory_settings, "kernel memory respin window hours", [ "kernel memory respin window hours = 6.5" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure class boundary tokens", [ "kernel context pressure class boundary tokens = 500k" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure compaction drop fraction", [ "kernel context pressure compaction drop fraction = 1" ] )

    def test_a_missing_or_misspelled_key_is_refused_by_its_right_name( self ):
        """
        Verify missing or misspelled configuration keys are refused by expected name.

        Ensures:
            - `load_memory_settings` refuses a misspelled `kernel memory respin ratio` key by its expected name.
            - `load_context_pressure` refuses a missing `kernel context pressure compaction drop fraction` key by its expected name.

        Raises:
            - AssertionError when either loader fails to refuse the invalid key by its expected name.
        """
        self.assert_refused( load_memory_settings, "kernel memory respin ratio", [ "kernel memory respin ration = 0.80" ], without="kernel memory respin ratio" )
        self.assert_refused( load_context_pressure, "kernel context pressure compaction drop fraction", without="kernel context pressure compaction drop fraction" )

if __name__ == "__main__":
    unittest.main()
