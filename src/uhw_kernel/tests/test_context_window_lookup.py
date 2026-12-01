import unittest

from uhw_kernel.context_window_lookup import ContextWindow, DEFAULT_ROWS, build_table, find_context_window, normalize_model_name, should_narrate_unknown_window


class ContextWindowLookupTest( unittest.TestCase ):

    def setUp( self ):
        self.table = build_table()

    def test_table_has_eight_rows_and_no_retired_model( self ):
        self.assertEqual( len( self.table ), 8 )
        self.assertNotIn( "gemini-3.8-flash-high", { model for _, model, _, _ in DEFAULT_ROWS } )

    def test_fable_5_2_high_carries_fable_5_1_highs_numbers_on_both_engines( self ):
        for engine in ( "agy", "jetski" ):
            self.assertEqual( self.table[ ( engine, "fable-5.2-high" ) ], self.table[ ( engine, "fable-5.1-high" ) ] )
            self.assertEqual( self.table[ ( engine, "fable-5.2-high" ) ], ContextWindow( 1000000, 256000 ) )

    def test_reported_name_finds_the_row_however_the_manifest_spelled_it( self ):
        # the manifest asked for "Claude Fable 5.1 (High)"; agy reports the listed name
        self.assertEqual( find_context_window( self.table, "agy", "fable-5.1-high" ), ContextWindow( 1000000, 256000 ) )
        self.assertEqual( find_context_window( self.table, "agy", "FABLE-5.1-HIGH" ), ContextWindow( 1000000, 256000 ) )

    def test_manifest_spelling_would_not_have_found_it( self ):
        self.assertEqual( normalize_model_name( "Claude Fable 5.1 (High)" ), "claude-fable-5.1-(high)" )
        self.assertIsNone( find_context_window( self.table, "agy", "Claude Fable 5.1 (High)" ) )

    def test_claude_reports_the_bare_name( self ):
        # launched as claude-opus-5-5[1m]; Claude Code writes claude-opus-5-5
        self.assertEqual( find_context_window( self.table, "claude", "claude-opus-5-5" ), ContextWindow( 1000000, 987000 ) )
        self.assertIsNone( find_context_window( self.table, "claude", "claude-opus-5-5[1m]" ) )

    def test_before_the_first_report_nothing_is_read_and_nothing_narrated( self ):
        self.assertIsNone( find_context_window( self.table, "agy", None ) )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", None ) )

    def test_an_unpinned_or_unlisted_report_is_unknown_and_narrated( self ):
        for name in ( "auto", "fable-5.2-medium", "gemini-3.8-flash-high" ):
            self.assertIsNone( find_context_window( self.table, "agy", name ) )
            self.assertTrue( should_narrate_unknown_window( self.table, "agy", name ) )

    def test_a_listed_report_is_not_narrated( self ):
        self.assertFalse( should_narrate_unknown_window( self.table, "jetski", "fable-5.2-high" ) )

    def test_a_row_belongs_to_its_engine( self ):
        self.assertIsNone( find_context_window( self.table, "claude", "fable-5.1-high" ) )


if __name__ == "__main__":
    unittest.main()
