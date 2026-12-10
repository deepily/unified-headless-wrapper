"""
Unit tests for context window lookup table construction, model matching, and narration.

Verifies default table entries, case-insensitive and engine-scoped lookups, name normalization, and unknown-window narration decisions in uhw_kernel.context_window_lookup.
"""
import unittest

from uhw_kernel.config.configuration_tables import get_context_window, normalize_model_name
from uhw_kernel.context_window_lookup import ContextWindow, DEFAULT_ROWS, build_table, should_narrate_unknown_window


class ContextWindowLookupTest( unittest.TestCase ):

    """
    Tests context-window table construction, model lookup, and unknown-window narration.

    Covers default row counts, case-insensitive lookup by reported model name, engine scoping, and narration rules for missing or unlisted models.
    """
    def setUp( self ):
        """
        Build a fresh lookup table before each test method.

        Ensures:
            - self.table holds the table returned by build_table().

        Raises:
            - nothing
        """
        self.table = build_table()

    def test_table_has_eight_rows_and_no_retired_model( self ):
        """
        Verify the lookup table has eight rows and omits the retired model.

        Ensures:
            - `self.table` contains exactly eight entries.
            - The retired `gemini-3.8-flash-high` model is absent from the default rows.

        Raises:
            - AssertionError when the row count differs from eight or the retired model is present.
        """
        self.assertEqual( len( self.table ), 8 )
        self.assertNotIn( "gemini-3.8-flash-high", { model for _, model, _, _ in DEFAULT_ROWS } )

    def test_fable_5_2_high_carries_fable_5_1_highs_numbers_on_both_engines( self ):
        """
        Verify fable-5.2-high matches fable-5.1-high context limits on agy and jetski.

        Requires:
            - self.table contains entries for fable-5.2-high and fable-5.1-high on agy and jetski.

        Ensures:
            - Both engines map fable-5.2-high to the same ContextWindow as fable-5.1-high.
            - Both engines map fable-5.2-high to ContextWindow( 1000000, 256000 ).

        Raises:
            - AssertionError when any context window assertion fails.
        """
        for engine in ( "agy", "jetski" ):
            self.assertEqual( self.table[ ( engine, "fable-5.2-high" ) ], self.table[ ( engine, "fable-5.1-high" ) ] )
            self.assertEqual( self.table[ ( engine, "fable-5.2-high" ) ], ContextWindow( 1000000, 256000 ) )

    def test_reported_name_finds_the_row_however_the_manifest_spelled_it( self ):
        """
        Verify reported model names match the lookup table regardless of casing.

        Requires:
            - self.table contains the agy entry for the reported model name.

        Ensures:
            - get_context_window returns ContextWindow( 1000000, 256000 ) for both lowercase and uppercase inputs.

        Raises:
            - nothing
        """
        # the manifest asked for "Claude Fable 5.1 (High)"; agy reports the listed name
        self.assertEqual( get_context_window( self.table, "agy", "fable-5.1-high" ), ContextWindow( 1000000, 256000 ) )
        self.assertEqual( get_context_window( self.table, "agy", "FABLE-5.1-HIGH" ), ContextWindow( 1000000, 256000 ) )

    def test_manifest_spelling_would_not_have_found_it( self ):
        """
        Verify manifest model spelling normalizes literally and misses context window lookup.

        Requires:
            - `self.table` holds the context window lookup table.

        Ensures:
            - `normalize_model_name` converts `"Claude Fable 5.1 (High)"` to `"claude-fable-5.1-(high)"`.
            - `get_context_window` returns `None` for provider `"agy"` and that manifest spelling.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertEqual( normalize_model_name( "Claude Fable 5.1 (High)" ), "claude-fable-5.1-(high)" )
        self.assertIsNone( get_context_window( self.table, "agy", "Claude Fable 5.1 (High)" ) )

    def test_claude_reports_the_bare_name( self ):
        """
        Verify Claude context window lookup matches the bare model name.

        Claude Code reports the bare model name without the bracketed suffix. The lookup returns the window for the bare name and None for the suffixed name.

        Requires:
            - `self.table` contains the Claude context window entry for `claude-opus-5-5`.

        Ensures:
            - `get_context_window` returns `ContextWindow(1000000, 987000)` for `claude-opus-5-5`.
            - `get_context_window` returns `None` for `claude-opus-5-5[1m]`.

        Raises:
            - `AssertionError` when a lookup result does not match the expected value.
        """
        # launched as claude-opus-5-5[1m]; Claude Code writes claude-opus-5-5
        self.assertEqual( get_context_window( self.table, "claude", "claude-opus-5-5" ), ContextWindow( 1000000, 987000 ) )
        self.assertIsNone( get_context_window( self.table, "claude", "claude-opus-5-5[1m]" ) )

    def test_before_the_first_report_nothing_is_read_and_nothing_narrated( self ):
        """
        Verify that a None model returns no context window and suppresses narration.

        Ensures:
            - get_context_window returns None when the model is None.
            - should_narrate_unknown_window returns False when the model is None.

        Raises:
            - nothing
        """
        self.assertIsNone( get_context_window( self.table, "agy", None ) )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", None ) )

    def test_an_unpinned_or_unlisted_report_is_unknown_and_narrated( self ):
        """
        Verify unpinned and unlisted model names return no window and trigger narration.

        Ensures:
            - get_context_window returns None for each tested model name under "agy".
            - should_narrate_unknown_window returns True for each tested model name under "agy".

        Raises:
            - AssertionError when a lookup returns a window or narration is false.
        """
        for name in ( "auto", "fable-5.2-medium", "gemini-3.8-flash-high" ):
            self.assertIsNone( get_context_window( self.table, "agy", name ) )
            self.assertTrue( should_narrate_unknown_window( self.table, "agy", name ) )

    def test_a_listed_report_is_not_narrated( self ):
        """
        Verify that a listed model report suppresses unknown-window narration.

        Requires:
            - `self.table` contains an entry for `jetski` and `fable-5.2-high`.

        Ensures:
            - `should_narrate_unknown_window` returns `False` for the listed entry.

        Raises:
            - AssertionError when `should_narrate_unknown_window` returns a truthy value.
        """
        self.assertFalse( should_narrate_unknown_window( self.table, "jetski", "fable-5.2-high" ) )

    def test_a_row_belongs_to_its_engine( self ):
        """
        Verify that context window lookup ignores rows registered under a different engine.

        Requires:
            - self.table is populated by the test fixture.

        Ensures:
            - get_context_window returns None when the model name belongs to another engine.

        Raises:
            - nothing
        """
        self.assertIsNone( get_context_window( self.table, "claude", "fable-5.1-high" ) )


if __name__ == "__main__":
    unittest.main()
