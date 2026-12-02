"""Tests for configuration_tables.py, through Python's ConfigParser as lupin's ConfigurationManager builds it."""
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
    """The keys in force: a parent block, then a child block's keys over it, one key at a time, as the manager inherits."""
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
    return build_context_lines( WINDOWS ) + build_memory_lines( MEMORY ) + SINGLE + PRESSURE

class TheTablesLoad( unittest.TestCase ):

    def test_line_counts( self ):
        self.assertEqual( len( build_context_lines( WINDOWS ) ), 14 )
        self.assertEqual( len( build_memory_lines( MEMORY ) ), 8 )

    def test_context_windows_round_trip( self ):
        table = load_context_windows( read_pairs( build_base_lines() ), ENGINES )
        self.assertEqual( len( table ), 7 )
        self.assertEqual( table[ ( "agy", "gemini-3.8-flash-high" ) ], ContextWindow( 1048576, 256000 ) )
        self.assertEqual( table[ ( "claude", "claude-opus-5-5" ) ], ContextWindow( 1000000, 987000 ) )

    def test_memory_round_trip_and_claude_has_no_heap( self ):
        table = load_memory( read_pairs( build_base_lines() ), ENGINES )
        self.assertEqual( table[ "agy" ], EngineMemory( 2147483648, 8589934592, 6144 ) )
        self.assertIsNone( table[ "claude" ].heap_mebibytes )
        self.assertEqual( sorted( table ), [ "agy", "claude", "jetski" ] )

    def test_a_child_block_overrides_one_number( self ):
        pairs = read_pairs( build_base_lines(), [ "kernel memory agy cap bytes = 4294967296", build_context_key( "agy", "opus-5.5-high", "ceiling tokens" ) + " = 200000" ] )
        self.assertEqual( load_memory( pairs, ENGINES )[ "agy" ], EngineMemory( 2147483648, 4294967296, 6144 ) )
        self.assertEqual( load_context_windows( pairs, ENGINES )[ ( "agy", "opus-5.5-high" ) ], ContextWindow( 1000000, 200000 ) )

    def test_an_absent_model_is_unknown_and_an_absent_engine_is_refused( self ):
        pairs = read_pairs( [ line for line in build_base_lines() if " jetski " not in line ] )
        self.assertIsNone( get_context_window( load_context_windows( pairs, ENGINES ), "agy", "some-new-model" ) )
        with self.assertRaises( ConfigurationError ) as caught:
            get_engine_memory( load_memory( pairs, ENGINES ), "jetski" )
        self.assertEqual( caught.exception.key, "kernel memory jetski reserve bytes" )

class TheRefusalOfAMisspeltQuantityHasOneForm( unittest.TestCase ):

    def test_the_offending_text_is_the_keys_last_two_words( self ):
        pairs = read_pairs( build_base_lines(), [ "kernel context windows agy opus-5.5-high ceilng tokens = 1000" ] )
        with self.assertRaises( ConfigurationError ) as caught:
            load_context_windows( pairs, ENGINES )
        self.assertEqual( caught.exception.reason, "not one of the following values [window tokens, ceiling tokens]: 'ceilng tokens'" )

class TheEdgesOfTheOrderingsAreAccepted( unittest.TestCase ):

    def test_a_ceiling_equal_to_its_window_and_a_reserve_equal_to_its_cap_are_accepted( self ):
        window = build_context_key( "agy", "opus-5.5-high", "ceiling tokens" )
        pairs  = read_pairs( build_base_lines(), [ window + " = 1000000", "kernel memory agy reserve bytes = 8589934592" ] )
        self.assertEqual( load_context_windows( pairs, ENGINES )[ ( "agy", "opus-5.5-high" ) ], ContextWindow( 1000000, 1000000 ) )
        self.assertEqual( load_memory( pairs, ENGINES )[ "agy" ], EngineMemory( 8589934592, 8589934592, 6144 ) )

class TheModelNameIsNormalized( unittest.TestCase ):

    def test_normalize( self ):
        self.assertEqual( normalize_model_name( "Fable-5.1-High" ), "fable-5.1-high" )
        self.assertEqual( normalize_model_name( "vendor:Model 1" ), "vendor-model-1" )
        self.assertEqual( normalize_model_name( " a=b  c " ), "a-b-c" )
        self.assertEqual( normalize_model_name( "claude-fable-5-1[1m]" ), "claude-fable-5-1[1m]" )
        self.assertEqual( normalize_model_name( "vendor/model.2" ), "vendor/model.2" )

    def test_a_name_with_a_colon_and_capitals_finds_its_row( self ):
        lines = build_base_lines() + build_context_lines( [ ( "claude", "Vendor:Model 1", 200000, 187000 ) ] )
        table = load_context_windows( read_pairs( lines ), ENGINES )
        self.assertEqual( get_context_window( table, "claude", "Vendor:Model 1" ), ContextWindow( 200000, 187000 ) )
        self.assertEqual( get_context_window( table, "agy", "Fable-5.1-High" ), ContextWindow( 1000000, 256000 ) )

class ABadRowIsRefused( unittest.TestCase ):

    def assert_refused( self, loader, lines, key, override=() ):
        with self.assertRaises( ConfigurationError ) as caught:
            loader( read_pairs( lines, override ), ENGINES )
        self.assertEqual( caught.exception.key, key )
        self.assertIn( key, str( caught.exception ) )

    def test_half_a_row( self ):
        key = build_context_key( "agy", "opus-5.5-high", "ceiling tokens" )
        self.assert_refused( load_context_windows, [ line for line in build_base_lines() if not line.startswith( key ) ], key )
        self.assert_refused( load_memory, [ line for line in build_base_lines() if not line.startswith( "kernel memory claude cap bytes" ) ], "kernel memory claude cap bytes" )

    def test_a_misspelled_quantity( self ):
        key = "kernel context windows agy opus-5.5-high cieling tokens"
        self.assert_refused( load_context_windows, build_base_lines() + [ key + " = 256000" ], key )
        self.assert_refused( load_memory, build_base_lines() + [ "kernel memory agy heap mib = 6144" ], "kernel memory agy heap mib" )

    def test_an_unknown_engine( self ):
        self.assert_refused( load_memory, build_base_lines() + [ "kernel memory gemini cap bytes = 1" ], "kernel memory gemini cap bytes" )
        self.assert_refused( load_context_windows, build_base_lines() + [ "kernel context windows agi m window tokens = 1" ], "kernel context windows agi m window tokens" )

    def test_a_model_name_of_two_words( self ):
        key = "kernel context windows agy fable 5.1 window tokens"
        self.assert_refused( load_context_windows, build_base_lines() + [ key + " = 1000000" ], key )

    def test_not_a_number_and_a_trailing_comment( self ):
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy cap bytes", [ "kernel memory agy cap bytes = 8 GiB" ] )
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy cap bytes", [ "kernel memory agy cap bytes = 8589934592   ; 8 GiB" ] )
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy heap mebibytes", [ "kernel memory agy heap mebibytes = none" ] )
        self.assert_refused( load_context_windows, build_base_lines(), build_context_key( "agy", "opus-5.5-high", "window tokens" ), [ build_context_key( "agy", "opus-5.5-high", "window tokens" ) + " = 0" ] )

    def test_a_broken_ordering( self ):
        key = build_context_key( "claude", "claude-opus-5-5", "ceiling tokens" )
        self.assert_refused( load_context_windows, build_base_lines(), key, [ key + " = 1000001" ] )
        self.assert_refused( load_memory, build_base_lines(), "kernel memory agy reserve bytes", [ "kernel memory agy cap bytes = 1073741824" ] )

    def test_a_failed_re_read_leaves_the_table_in_use_untouched( self ):
        in_use = load_memory( read_pairs( build_base_lines() ), ENGINES )
        before = dict( in_use )
        with self.assertRaises( ConfigurationError ):
            load_memory( read_pairs( build_base_lines(), [ "kernel memory agy cap bytes = oops" ] ), ENGINES )
        self.assertEqual( in_use, before )

    def test_the_single_valued_keys_are_passed_over( self ):
        self.assertEqual( len( load_memory( read_pairs( build_base_lines() ), ENGINES ) ), 3 )
        self.assertEqual( build_memory_key( "agy", "cap bytes" ), "kernel memory agy cap bytes" )

class TheSingleValuedKeysAreRequiredAndBounded( unittest.TestCase ):

    def assert_refused( self, loader, key, override=(), without=None ):
        lines = [ line for line in build_base_lines() if without is None or not line.startswith( without + " =" ) ]
        with self.assertRaises( ConfigurationError ) as caught:
            loader( read_pairs( lines, override ) )
        self.assertEqual( caught.exception.key, key )

    def test_the_specs_values_load( self ):
        self.assertEqual( load_memory_settings( read_pairs( build_base_lines() ) ), MemorySettings( 0.60, 0.80, 6 ) )
        self.assertEqual( load_context_pressure( read_pairs( build_base_lines() ) ),
                          ContextPressure( { "1m": 0.40, "200k": 0.60 }, { "1m": 0.50, "200k": 0.75 }, 500000, 0.50 ) )

    def test_a_ratio_out_of_range( self ):
        self.assert_refused( load_memory_settings, "kernel memory respin ratio", [ "kernel memory respin ratio = 8.0" ] )
        self.assert_refused( load_memory_settings, "kernel memory notice ratio", [ "kernel memory notice ratio = 0" ] )
        self.assert_refused( load_memory_settings, "kernel memory notice ratio", [ "kernel memory notice ratio = sixty percent" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure respin ratio 200k class", [ "kernel context pressure respin ratio 200k class = 75" ] )

    def test_a_ratio_of_one_is_allowed( self ):
        self.assertEqual( load_memory_settings( read_pairs( build_base_lines(), [ "kernel memory respin ratio = 1" ] ) ).respin_ratio, 1.0 )

    def test_notice_not_below_respin( self ):
        self.assert_refused( load_memory_settings, "kernel memory notice ratio", [ "kernel memory notice ratio = 0.80" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure notice ratio 1m class", [ "kernel context pressure notice ratio 1m class = 0.55" ] )

    def test_the_whole_numbers_and_the_drop_fraction( self ):
        self.assert_refused( load_memory_settings, "kernel memory respin window hours", [ "kernel memory respin window hours = 0" ] )
        self.assert_refused( load_memory_settings, "kernel memory respin window hours", [ "kernel memory respin window hours = 6.5" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure class boundary tokens", [ "kernel context pressure class boundary tokens = 500k" ] )
        self.assert_refused( load_context_pressure, "kernel context pressure compaction drop fraction", [ "kernel context pressure compaction drop fraction = 1" ] )

    def test_a_missing_or_misspelled_key_is_refused_by_its_right_name( self ):
        self.assert_refused( load_memory_settings, "kernel memory respin ratio", [ "kernel memory respin ration = 0.80" ], without="kernel memory respin ratio" )
        self.assert_refused( load_context_pressure, "kernel context pressure compaction drop fraction", without="kernel context pressure compaction drop fraction" )

if __name__ == "__main__":
    unittest.main()
