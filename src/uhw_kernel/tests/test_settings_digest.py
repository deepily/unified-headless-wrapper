"""Tests for settings_digest.py: the nine edits of the row 161 narrative, replayed on a small settings file."""
import unittest

from uhw_kernel.settings_digest import ( build_settings_changed_record, build_settings_text, compute_settings_digest,
                              find_changed_names, has_changed_since_start, select_kernel_settings )

BLOCKS = {
    "Lupin: Baseline"    : { "kernel fleet size cap": "14", "kernel accept seconds": "2", "stop hook threshold seconds": "600" },
    "Lupin: Development" : { "inherits": "Lupin: Baseline", "app debug": "True" },
    "Lupin: Testing"     : { "inherits": "Lupin: Development", "kernel host class": "test" },
    "Lupin: Testing-GCS" : { "inherits": "Lupin: Development", "kernel host class": "test" },
}

def read_settings_in_force( blocks, block="Lupin: Testing", overrides=None ):
    """A stand-in for lupin's reader: the block's settings over those it inherits, then the launch's over the file's."""
    chain = [ block ]
    while "inherits" in blocks[ chain[ -1 ] ]: chain.append( blocks[ chain[ -1 ] ][ "inherits" ] )
    pairs = {}
    for name in reversed( chain ): pairs.update( blocks[ name ] )
    pairs.update( overrides or {} )
    return pairs

def edit_blocks( block, name, value ):
    blocks = { key: dict( settings ) for key, settings in BLOCKS.items() }
    blocks[ block ][ name ] = value
    return blocks

TODAY = read_settings_in_force( BLOCKS )

class TestWhatTheDigestCovers( unittest.TestCase ):

    def test_only_the_kernels_settings_are_selected( self ):
        self.assertEqual( select_kernel_settings( TODAY ), { "kernel fleet size cap": "14", "kernel accept seconds": "2", "kernel host class": "test" } )

    def test_the_text_is_json_with_sorted_names_and_no_spaces( self ):
        self.assertEqual( build_settings_text( TODAY ), '{"kernel accept seconds":"2","kernel fleet size cap":"14","kernel host class":"test"}' )

    def test_the_digest_of_a_known_text( self ):
        pairs = { "kernel b": "é", "kernel a": "1", "other": "x" }
        self.assertEqual( build_settings_text( pairs ), '{"kernel a":"1","kernel b":"é"}' )
        self.assertEqual( compute_settings_digest( pairs ), "7f798cbd753137471dcd3e3f5362e95e029b299417bdb19a78697eb0f95eb41d" )
        self.assertEqual( compute_settings_digest( {} ), "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a" )

    def test_the_order_the_reader_returns_them_in_changes_nothing( self ):
        self.assertEqual( compute_settings_digest( dict( reversed( list( TODAY.items() ) ) ) ), compute_settings_digest( TODAY ) )

    def test_a_value_holding_a_line_end_is_not_mistaken_for_two_settings( self ):
        self.assertNotEqual( compute_settings_digest( { "kernel a": "1\nkernel b=2" } ), compute_settings_digest( { "kernel a": "1", "kernel b": "2" } ) )

    def test_a_value_that_is_not_text_is_refused_by_name( self ):
        with self.assertRaisesRegex( TypeError, "kernel fleet size cap: its value is not text: 14" ):
            compute_settings_digest( { "kernel fleet size cap": 14 } )
        self.assertEqual( compute_settings_digest( { "app port": 7999 } ), compute_settings_digest( {} ) )

class TestTheNineEdits( unittest.TestCase ):

    def assert_same( self, pairs ): self.assertEqual( compute_settings_digest( pairs ), compute_settings_digest( TODAY ) )
    def assert_moved( self, pairs ): self.assertNotEqual( compute_settings_digest( pairs ), compute_settings_digest( TODAY ) )

    def test_edits_1_2_3_9_the_file_copied_commented_realigned_or_its_explanations_reworded( self ):
        self.assert_same( read_settings_in_force( { key: dict( settings ) for key, settings in BLOCKS.items() } ) )

    def test_edit_4_a_setting_of_lupins_own( self ):
        self.assert_same( read_settings_in_force( edit_blocks( "Lupin: Baseline", "stop hook threshold seconds", "601" ) ) )

    def test_edit_5_a_block_this_host_does_not_read( self ):
        self.assert_same( read_settings_in_force( edit_blocks( "Lupin: Testing-GCS", "kernel fleet size cap", "3" ) ) )

    def test_edit_6_a_kernel_setting_in_the_baseline_block( self ):
        self.assert_moved( read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) ) )

    def test_edit_7_the_same_setting_in_this_hosts_block( self ):
        self.assert_moved( read_settings_in_force( edit_blocks( "Lupin: Testing", "kernel fleet size cap", "15" ) ) )

    def test_edit_8_the_same_setting_given_at_the_launch( self ):
        self.assert_moved( read_settings_in_force( BLOCKS, overrides={ "kernel fleet size cap": "15" } ) )

    def test_edits_6_7_and_8_give_one_digest_because_the_kernel_runs_on_one_value( self ):
        digests = { compute_settings_digest( pairs ) for pairs in (
            read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) ),
            read_settings_in_force( edit_blocks( "Lupin: Testing", "kernel fleet size cap", "15" ) ),
            read_settings_in_force( BLOCKS, overrides={ "kernel fleet size cap": "15" } ) ) }
        self.assertEqual( len( digests ), 1 )

class TestAReadWhileTheKernelRuns( unittest.TestCase ):

    def test_a_read_that_changed_none_of_the_kernels_settings_writes_nothing( self ):
        self.assertIsNone( build_settings_changed_record( TODAY, read_settings_in_force( edit_blocks( "Lupin: Baseline", "stop hook threshold seconds", "601" ) ) ) )

    def test_a_read_that_changed_one_names_it_and_carries_both_digests( self ):
        after  = read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) )
        record = build_settings_changed_record( TODAY, after )
        self.assertEqual( record, { "settings_sha256": compute_settings_digest( after ), "previous_sha256": compute_settings_digest( TODAY ), "names": [ "kernel fleet size cap" ] } )

    def test_a_setting_added_and_a_setting_removed_are_both_named_in_order( self ):
        after = dict( TODAY ); del after[ "kernel accept seconds" ]; after[ "kernel zeal" ] = "1"; after[ "app debug" ] = "False"
        self.assertEqual( find_changed_names( TODAY, after ), ( "kernel accept seconds", "kernel zeal" ) )

    def test_changed_since_the_start_is_false_again_when_the_settings_are_put_back( self ):
        after = read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) )
        self.assertTrue( has_changed_since_start( TODAY, after ) )
        self.assertFalse( has_changed_since_start( TODAY, dict( TODAY ) ) )

if __name__ == "__main__":
    unittest.main()
