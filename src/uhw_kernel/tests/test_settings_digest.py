"""
Tests for settings_digest.py replayed on a small settings file.

Covers digest selection, nine edit scenarios, and change detection during kernel runs.
"""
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
    """
    Resolve effective settings for a block as a stand-in for lupin's reader.

    Applies the block's settings over those it inherits, then applies launch overrides over the file's settings.

    Requires:
        - blocks contains block and every block referenced by an inherits key without cycles

    Ensures:
        - returns a dict merging inherited blocks, the target block, and overrides in precedence order

    Raises:
        - KeyError when block or an inherited block name is missing from blocks
    """
    chain = [ block ]
    while "inherits" in blocks[ chain[ -1 ] ]: chain.append( blocks[ chain[ -1 ] ][ "inherits" ] )
    pairs = {}
    for name in reversed( chain ): pairs.update( blocks[ name ] )
    pairs.update( overrides or {} )
    return pairs

def edit_blocks( block, name, value ):
    """
    Return a copy of the base block mapping with one setting replaced.

    Requires:
        - `block` is a key in the base block mapping.

    Ensures:
        - The returned mapping stores `value` under `block` and `name`.
        - The base block mapping and its inner dictionaries remain unchanged.

    Raises:
        - KeyError when `block` is not in the base block mapping.
    """
    blocks = { key: dict( settings ) for key, settings in BLOCKS.items() }
    blocks[ block ][ name ] = value
    return blocks

TODAY = read_settings_in_force( BLOCKS )

class TestWhatTheDigestCovers( unittest.TestCase ):

    """
    Verify kernel setting selection, canonical JSON formatting, and digest computation.

    Checks that only kernel settings enter the digest and that key order does not affect it. Also verifies newline isolation and rejection of non-string kernel values.
    """
    def test_only_the_kernels_settings_are_selected( self ):
        """
        Verify that select_kernel_settings returns only the kernel settings.

        Ensures:
            - The returned mapping contains only the expected kernel setting keys and values.

        Raises:
            - AssertionError when the returned mapping does not match the expected dictionary.
        """
        self.assertEqual( select_kernel_settings( TODAY ), { "kernel fleet size cap": "14", "kernel accept seconds": "2", "kernel host class": "test" } )

    def test_the_text_is_json_with_sorted_names_and_no_spaces( self ):
        """
        Verify that build_settings_text returns compact JSON with sorted keys.

        Ensures:
            - The output matches the expected compact JSON with sorted setting names.

        Raises:
            - AssertionError when the output does not match the expected JSON.
        """
        self.assertEqual( build_settings_text( TODAY ), '{"kernel accept seconds":"2","kernel fleet size cap":"14","kernel host class":"test"}' )

    def test_the_digest_of_a_known_text( self ):
        """
        Verify settings text serialization and digest output against known values.

        Ensures:
            - `build_settings_text` formats filtered, sorted kernel pairs into the expected JSON string.
            - `compute_settings_digest` returns the expected hex digest for both sample and empty inputs.

        Raises:
            - AssertionError when the serialized text or computed digest differs from the expected value.
        """
        pairs = { "kernel b": "é", "kernel a": "1", "other": "x" }
        self.assertEqual( build_settings_text( pairs ), '{"kernel a":"1","kernel b":"é"}' )
        self.assertEqual( compute_settings_digest( pairs ), "7f798cbd753137471dcd3e3f5362e95e029b299417bdb19a78697eb0f95eb41d" )
        self.assertEqual( compute_settings_digest( {} ), "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a" )

    def test_the_order_the_reader_returns_them_in_changes_nothing( self ):
        """
        Verify that compute_settings_digest is independent of dictionary insertion order.

        Compares the digest of the test settings against a copy with reversed item order.

        Ensures:
            - Both digests are equal.

        Raises:
            - AssertionError when the two digests differ.
        """
        self.assertEqual( compute_settings_digest( dict( reversed( list( TODAY.items() ) ) ) ), compute_settings_digest( TODAY ) )

    def test_a_value_holding_a_line_end_is_not_mistaken_for_two_settings( self ):
        """
        Verify that a newline in a value does not collide with two separate settings.

        Ensures:
            - A setting value with a newline produces a different digest than two separate settings.

        Raises:
            - AssertionError when the two digests are equal.
        """
        self.assertNotEqual( compute_settings_digest( { "kernel a": "1\nkernel b=2" } ), compute_settings_digest( { "kernel a": "1", "kernel b": "2" } ) )

    def test_a_value_that_is_not_text_is_refused_by_name( self ):
        """
        Verify non-text values for known settings raise TypeError naming the key.

        Also checks that a non-text value for an unrecognised setting produces the same digest as an empty mapping.

        Ensures:
            - compute_settings_digest raises TypeError with the setting name for a non-text known setting.
            - compute_settings_digest ignores a non-text value for an unrecognised setting.

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( TypeError, "kernel fleet size cap: its value is not text: 14" ):
            compute_settings_digest( { "kernel fleet size cap": 14 } )
        self.assertEqual( compute_settings_digest( { "app port": 7999 } ), compute_settings_digest( {} ) )

class TestTheNineEdits( unittest.TestCase ):

    """
    Verify which configuration edits change the settings digest.

    Checks that formatting changes, non-kernel settings, and unused host blocks preserve the digest. Confirms that active kernel setting changes alter the digest identically regardless of source.
    """
    def assert_same( self, pairs ):
        """
        Assert that the settings digest for pairs matches the baseline digest.

        Requires:
            - pairs is an iterable of key-value pairs accepted by compute_settings_digest.

        Ensures:
            - Returns None when the computed digest equals the baseline digest.

        Raises:
            - AssertionError when the computed digest differs from the baseline digest.
        """
        self.assertEqual( compute_settings_digest( pairs ), compute_settings_digest( TODAY ) )
    def assert_moved( self, pairs ):
        """
        Assert that the settings digest for `pairs` differs from the reference digest.

        Requires:
            - `pairs` is a valid input to `compute_settings_digest`.

        Ensures:
            - The digest for `pairs` does not equal the reference digest.

        Raises:
            - AssertionError when the two digests are equal.
        """
        self.assertNotEqual( compute_settings_digest( pairs ), compute_settings_digest( TODAY ) )

    def test_edits_1_2_3_9_the_file_copied_commented_realigned_or_its_explanations_reworded( self ):
        """
        Verify that reading a copied settings mapping produces the baseline digest.

        Ensures:
            - The digest for the copied settings matches the baseline digest.

        Raises:
            - AssertionError when the computed digest does not match the baseline.
        """
        self.assert_same( read_settings_in_force( { key: dict( settings ) for key, settings in BLOCKS.items() } ) )

    def test_edit_4_a_setting_of_lupins_own( self ):
        """
        Verify settings remain the same after editing a Lupin baseline setting.

        Ensures:
            - `self.assert_same` succeeds for the settings read after setting "stop hook threshold seconds" to "601" in "Lupin: Baseline".

        Raises:
            - AssertionError when `self.assert_same` fails.
        """
        self.assert_same( read_settings_in_force( edit_blocks( "Lupin: Baseline", "stop hook threshold seconds", "601" ) ) )

    def test_edit_5_a_block_this_host_does_not_read( self ):
        """
        Verify editing an unread host block leaves the settings digest unchanged.

        Ensures:
            - The digest after editing the Lupin Testing-GCS block matches the baseline.

        Raises:
            - AssertionError when the digest differs from the baseline.
        """
        self.assert_same( read_settings_in_force( edit_blocks( "Lupin: Testing-GCS", "kernel fleet size cap", "3" ) ) )

    def test_edit_6_a_kernel_setting_in_the_baseline_block( self ):
        """
        Verify that editing a baseline kernel setting moves the settings in force.

        Ensures:
            - Edits "kernel fleet size cap" to "15" in "Lupin: Baseline" and checks assert_moved.

        Raises:
            - AssertionError when the resulting settings fail assert_moved.
        """
        self.assert_moved( read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) ) )

    def test_edit_7_the_same_setting_in_this_hosts_block( self ):
        """
        Verify that editing a setting in this host's block moves the settings digest.

        Ensures:
            - `self.assert_moved` passes after setting `"kernel fleet size cap"` to `"15"` in `"Lupin: Testing"`.

        Raises:
            - AssertionError when `self.assert_moved` fails.
        """
        self.assert_moved( read_settings_in_force( edit_blocks( "Lupin: Testing", "kernel fleet size cap", "15" ) ) )

    def test_edit_8_the_same_setting_given_at_the_launch( self ):
        """
        Verify that overriding the fleet size cap at launch moves the digest.

        Ensures:
            - `self.assert_moved` succeeds for `BLOCKS` with `kernel fleet size cap` overridden to `"15"`.

        Raises:
            - AssertionError when the settings digest does not move.
        """
        self.assert_moved( read_settings_in_force( BLOCKS, overrides={ "kernel fleet size cap": "15" } ) )

    def test_edits_6_7_and_8_give_one_digest_because_the_kernel_runs_on_one_value( self ):
        """
        Verify that equivalent cap edits across blocks and overrides yield one settings digest.

        Setting the fleet size cap to 15 in Baseline, in Testing, or via overrides must hash to the same digest.

        Ensures:
            - All three settings sources produce the exact same digest.

        Raises:
            - AssertionError when the computed digests differ.
        """
        digests = { compute_settings_digest( pairs ) for pairs in (
            read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) ),
            read_settings_in_force( edit_blocks( "Lupin: Testing", "kernel fleet size cap", "15" ) ),
            read_settings_in_force( BLOCKS, overrides={ "kernel fleet size cap": "15" } ) ) }
        self.assertEqual( len( digests ), 1 )

class TestAReadWhileTheKernelRuns( unittest.TestCase ):

    """
    Verify settings-change detection during a live kernel run.

    Covers unchanged reads, single-setting edits, added and removed keys, and reverting to the starting values.
    """
    def test_a_read_that_changed_none_of_the_kernels_settings_writes_nothing( self ):
        """
        Verify no settings-changed record is built when kernel settings are unchanged.

        Ensures:
            - Asserts `build_settings_changed_record` returns `None` after editing a non-kernel setting.

        Raises:
            - AssertionError when a settings-changed record is unexpectedly returned.
        """
        self.assertIsNone( build_settings_changed_record( TODAY, read_settings_in_force( edit_blocks( "Lupin: Baseline", "stop hook threshold seconds", "601" ) ) ) )

    def test_a_read_that_changed_one_names_it_and_carries_both_digests( self ):
        """
        Verify that a single changed setting produces a record with its name and both digests.

        Ensures:
            - The record includes the new digest, the previous digest, and the changed setting name.

        Raises:
            - AssertionError when the returned record differs from the expected digests or setting name.
        """
        after  = read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) )
        record = build_settings_changed_record( TODAY, after )
        self.assertEqual( record, { "settings_sha256": compute_settings_digest( after ), "previous_sha256": compute_settings_digest( TODAY ), "names": [ "kernel fleet size cap" ] } )

    def test_a_setting_added_and_a_setting_removed_are_both_named_in_order( self ):
        """
        Verify find_changed_names reports both removed and added settings in sorted order.

        Ensures:
            - Removing "kernel accept seconds" and adding "kernel zeal" returns both names in order.
            - Adding "app debug" does not appear in the returned tuple.

        Raises:
            - AssertionError when find_changed_names does not return the expected tuple.
        """
        after = dict( TODAY ); del after[ "kernel accept seconds" ]; after[ "kernel zeal" ] = "1"; after[ "app debug" ] = "False"
        self.assertEqual( find_changed_names( TODAY, after ), ( "kernel accept seconds", "kernel zeal" ) )

    def test_changed_since_the_start_is_false_again_when_the_settings_are_put_back( self ):
        """
        Verify change detection resets when settings match the initial values.

        Ensures:
            - `has_changed_since_start` returns True after editing the fleet size cap.
            - `has_changed_since_start` returns False when given a copy of the initial settings.

        Raises:
            - AssertionError when either change-detection check fails.
        """
        after = read_settings_in_force( edit_blocks( "Lupin: Baseline", "kernel fleet size cap", "15" ) )
        self.assertTrue( has_changed_since_start( TODAY, after ) )
        self.assertFalse( has_changed_since_start( TODAY, dict( TODAY ) ) )

if __name__ == "__main__":
    unittest.main()
