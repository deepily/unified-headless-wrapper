"""
Tests for heap key validation and launch environment generation.

The heap key is accepted only for Jetski and refused by name on every other engine. Only Jetski receives the two heap environment variables.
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
    Return a copy of pairs with named keys updated or removed.

    Ensures:
        - returns a copy of pairs with each named key replaced
        - removes a named key when its new value is None

    Raises:
        - nothing
    """
    result = dict( pairs )
    for key, value in changes.items():
        result.pop( key, None ) if value is None else result.__setitem__( key, value )
    return result

class TheHeapSettingIsWithdrawnForAgyAndKeptForJetski( unittest.TestCase ):

    """
    Verify heap configuration and launch environment rules for agy, claude, and jetski.

    Checks that only jetski accepts a heap setting and receives heap-related launch variables. Heap keys for agy and claude raise ConfigurationError with the withdrawal reason.
    """
    def test_only_jetski_may_carry_a_heap( self ):
        """
        Verify that `HEAP_ENGINES` contains only `"jetski"`.

        Ensures:
            - `HEAP_ENGINES` equals `("jetski",)`.

        Raises:
            - AssertionError when `HEAP_ENGINES` differs from `("jetski",)`.
        """
        self.assertEqual( HEAP_ENGINES, ( "jetski", ) )

    def test_a_heap_key_on_agy_or_claude_is_refused_by_name( self ):
        """
        Verify that check_heap_keys rejects heap mebibyte keys for agy and claude.

        Ensures:
            - check_heap_keys raises ConfigurationError naming the offending key for agy and claude.

        Raises:
            - nothing
        """
        for engine in ( "agy", "claude" ):
            table = load_memory( change( BASELINE, **{ f"kernel memory {engine} heap mebibytes": "6144" } ), ENGINES )
            with self.assertRaises( ConfigurationError ) as caught: check_heap_keys( table )
            self.assertEqual( caught.exception.key, f"kernel memory {engine} heap mebibytes" )

    def test_a_heap_key_on_jetski_and_no_heap_key_at_all_both_pass( self ):
        """
        Verify heap key validation accepts a jetski heap key and no heap key.

        Ensures:
            - check_heap_keys succeeds when `kernel memory jetski heap mebibytes` is set to 6144.
            - check_heap_keys succeeds when no heap key is configured.

        Raises:
            - nothing
        """
        check_heap_keys( load_memory( change( BASELINE, **{ "kernel memory jetski heap mebibytes": "6144" } ), ENGINES ) )
        check_heap_keys( load_memory( BASELINE, ENGINES ) )

    def test_agy_and_claude_are_launched_with_no_runtime_setting( self ):
        """
        Verify that agy and claude launch environments are empty.

        Ensures:
            - Asserts `build_launch_environment` returns `{}` for agy and claude with two- and three-argument memory specs.

        Raises:
            - AssertionError when either engine returns a non-empty launch environment.
        """
        for engine in ( "agy", "claude" ):
            self.assertEqual( build_launch_environment( engine, EngineMemory( 2, 8 ) ), {} )
            self.assertEqual( build_launch_environment( engine, EngineMemory( 2, 8, 6144 ) ), {} )

    def test_jetski_is_sent_both_variables_when_its_row_carries_a_heap_and_neither_otherwise( self ):
        """
        Verify jetski receives both environment variables with a heap and neither without.

        Ensures:
            - A jetski row with a heap produces both relaunch and heap environment variables.
            - A jetski row without a heap produces an empty environment dictionary.

        Raises:
            - AssertionError when either environment check fails.
        """
        self.assertEqual( build_launch_environment( "jetski", EngineMemory( 2, 8, 6144 ) ),
                          { "GEMINI_CLI_NO_RELAUNCH": "true", "NODE_OPTIONS": "--max-old-space-size=6144" } )
        self.assertEqual( build_launch_environment( "jetski", EngineMemory( 2, 8 ) ), {} )

    def test_the_reason_names_where_the_key_is_still_read( self ):
        """
        Verify that heap-key refusal names jetski as the only engine that reads it.

        Ensures:
            - The refusal message states that the heap setting is read for jetski only.
            - Checking heap keys for agy and claude raises ConfigurationError with that refusal reason.

        Raises:
            - nothing
        """
        self.assertEqual( HEAP_KEY_REFUSAL, "withdrawn: the heap setting is read for jetski only" )
        for engine in ( "agy", "claude" ):
            table = load_memory( change( BASELINE, **{ f"kernel memory {engine} heap mebibytes": "6144" } ), ENGINES )
            with self.assertRaises( ConfigurationError ) as caught: check_heap_keys( table )
            self.assertEqual( caught.exception.reason, HEAP_KEY_REFUSAL )

if __name__ == "__main__":
    unittest.main()
