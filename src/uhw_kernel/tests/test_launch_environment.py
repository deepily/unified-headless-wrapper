"""
Capacity-8: launch_environment.py (host capacity spec, amendments of 2026-11-23, rows 61, 124 and 125): the heap key
is Jetski's alone, refused by name on every other engine, and only Jetski is sent the two variables.
"""
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError, EngineMemory, load_memory
from uhw_kernel.launch_environment import HEAP_ENGINES, HEAP_KEY_REFUSAL, build_launch_environment, check_heap_keys

ENGINES  = ( "agy", "jetski", "claude" )
BASELINE = { "kernel memory agy reserve bytes": "2147483648", "kernel memory agy cap bytes": "8589934592",
             "kernel memory jetski reserve bytes": "2147483648", "kernel memory jetski cap bytes": "8589934592",
             "kernel memory claude reserve bytes": "2147483648", "kernel memory claude cap bytes": "8589934592" }

def change( pairs, **changes ):
    """
    Ensures:
        - returns a copy of pairs with each named key replaced, or removed when its new value is None
    """
    result = dict( pairs )
    for key, value in changes.items():
        result.pop( key, None ) if value is None else result.__setitem__( key, value )
    return result

class TheHeapSettingIsWithdrawnForAgyAndKeptForJetski( unittest.TestCase ):

    def test_only_jetski_may_carry_a_heap( self ):
        self.assertEqual( HEAP_ENGINES, ( "jetski", ) )

    def test_a_heap_key_on_agy_or_claude_is_refused_by_name( self ):
        for engine in ( "agy", "claude" ):
            table = load_memory( change( BASELINE, **{ f"kernel memory {engine} heap mebibytes": "6144" } ), ENGINES )
            with self.assertRaises( ConfigurationError ) as caught: check_heap_keys( table )
            self.assertEqual( caught.exception.key, f"kernel memory {engine} heap mebibytes" )

    def test_a_heap_key_on_jetski_and_no_heap_key_at_all_both_pass( self ):
        check_heap_keys( load_memory( change( BASELINE, **{ "kernel memory jetski heap mebibytes": "6144" } ), ENGINES ) )
        check_heap_keys( load_memory( BASELINE, ENGINES ) )

    def test_agy_and_claude_are_launched_with_no_runtime_setting( self ):
        for engine in ( "agy", "claude" ):
            self.assertEqual( build_launch_environment( engine, EngineMemory( 2, 8 ) ), {} )
            self.assertEqual( build_launch_environment( engine, EngineMemory( 2, 8, 6144 ) ), {} )

    def test_jetski_is_sent_both_variables_when_its_row_carries_a_heap_and_neither_otherwise( self ):
        self.assertEqual( build_launch_environment( "jetski", EngineMemory( 2, 8, 6144 ) ),
                          { "GEMINI_CLI_NO_RELAUNCH": "true", "NODE_OPTIONS": "--max-old-space-size=6144" } )
        self.assertEqual( build_launch_environment( "jetski", EngineMemory( 2, 8 ) ), {} )

    def test_the_reason_names_where_the_key_is_still_read( self ):
        self.assertEqual( HEAP_KEY_REFUSAL, "withdrawn: the heap setting is read for jetski only" )
        for engine in ( "agy", "claude" ):
            table = load_memory( change( BASELINE, **{ f"kernel memory {engine} heap mebibytes": "6144" } ), ENGINES )
            with self.assertRaises( ConfigurationError ) as caught: check_heap_keys( table )
            self.assertEqual( caught.exception.reason, HEAP_KEY_REFUSAL )

if __name__ == "__main__":
    unittest.main()
