"""Tests of `lupin_root.py`: the kernel's one source for lupin's checkout, and its reading of the launch variable."""
import os
import tempfile
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.lupin_root import LAUNCH_VARIABLE, ROOT_VARIABLE, build_launch_refusal_text, get_settings_block, read_launch_words, read_lupin_root

WORDS = "config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id=Lupin:+Testing"

def get_refusal( read, environment, **options ):
    try:
        read( environment, **options )
    except ConfigurationError as error:
        return error
    raise AssertionError( "not refused" )

class TestLupinRoot( unittest.TestCase ):

    def test_the_variable_names_a_folder_and_is_returned_as_held( self ):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual( read_lupin_root( { ROOT_VARIABLE: folder } ), folder )

    def test_a_closing_slash_is_dropped_so_a_path_joined_to_it_has_one( self ):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual( read_lupin_root( { ROOT_VARIABLE: folder + "/" } ) + "/src/conf/lupin-app.ini", folder + "/src/conf/lupin-app.ini" )

    def test_no_space_is_dropped_so_the_kernel_accepts_no_root_the_reader_cannot_use( self ):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: f" {folder}" } ).reason, f"not a full path: {' ' + folder!r}" )
            self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: f"{folder} " } ).reason, f"not a folder on this host: {folder + ' '!r}" )

    def test_an_unset_variable_is_refused_and_lupins_container_path_is_never_assumed( self ):
        error = get_refusal( read_lupin_root, {}, is_folder=lambda path: True )
        self.assertEqual( ( error.key, error.reason ), ( "LUPIN_ROOT", "missing: the variable is required" ) )

    def test_a_blank_variable_is_refused( self ):
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "   " } ).reason, "blank: the variable is required" )

    def test_a_path_from_the_working_folder_is_refused( self ):
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "lupin" }, is_folder=lambda path: True ).reason, "not a full path: 'lupin'" )

    def test_a_home_folder_sign_is_not_expanded_and_is_refused( self ):
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "~/lupin" }, is_folder=lambda path: True ).reason, "not a full path: '~/lupin'" )

    def test_a_path_that_is_no_folder_is_refused( self ):
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "/no/such/folder" } ).reason, "not a folder on this host: '/no/such/folder'" )

    def test_a_file_is_no_folder( self ):
        with tempfile.NamedTemporaryFile() as file:
            self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: file.name } ).reason, f"not a folder on this host: {file.name!r}" )

    def test_the_refusal_says_where_the_variable_is_set_and_quotes_no_splainer_line( self ):
        text = build_launch_refusal_text( get_refusal( read_lupin_root, {} ) )
        self.assertEqual( text.split( "\n" )[ 0 ], "LUPIN_ROOT: missing: the variable is required" )
        self.assertIn( "`Environment=LUPIN_ROOT=…`", text )
        self.assertNotIn( "Splainer says", text )

class TestLaunchWords( unittest.TestCase ):

    def test_the_three_words_are_returned_as_held_and_an_override_is_left_to_the_reader( self ):
        words = read_launch_words( { LAUNCH_VARIABLE: WORDS + " app_debug=True" } )
        self.assertEqual( words, { "config_path": "/src/conf/lupin-app.ini", "splainer_path": "/src/conf/lupin-app-splainer.ini", "config_block_id": "Lupin:+Testing" } )

    def test_an_unset_and_a_blank_variable_are_refused_by_the_variables_name( self ):
        error = get_refusal( read_launch_words, {} )
        self.assertEqual( ( error.key, error.reason ), ( "LUPIN_CONFIG_MGR_CLI_ARGS", "missing: the variable is required" ) )
        self.assertEqual( get_refusal( read_launch_words, { LAUNCH_VARIABLE: "  " } ).reason, "blank: the variable is required" )

    def test_one_word_of_three_as_an_unquoted_unit_line_leaves_it_is_refused_with_its_cure( self ):
        error = get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS.split( " " )[ 0 ] } )
        self.assertEqual( error.reason, "no word `splainer_path=`: the variable holds 1 of its 3 words (in a service unit the whole assignment is written in quotes)" )

    def test_a_word_with_nothing_after_its_equals_sign_is_refused_as_empty_and_not_as_missing( self ):
        error = get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS.replace( "config_block_id=Lupin:+Testing", "config_block_id=" ) } )
        self.assertEqual( error.reason, "empty word `config_block_id=`: nothing follows its `=`" )
        self.assertEqual( get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS.replace( "/src/conf/lupin-app.ini", "" ) } ).reason, "empty word `config_path=`: nothing follows its `=`" )

    def test_a_missing_word_is_reported_before_an_empty_one_and_an_empty_word_counts_as_held( self ):
        error = get_refusal( read_launch_words, { LAUNCH_VARIABLE: "config_path= config_block_id=Lupin:+Testing" } )
        self.assertTrue( error.reason.startswith( "no word `splainer_path=`: the variable holds 2 of its 3 words" ) )

    def test_of_a_word_written_twice_the_last_counts_as_it_does_for_lupin( self ):
        self.assertEqual( get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS + " config_block_id=" } ).reason, "empty word `config_block_id=`: nothing follows its `=`" )
        self.assertEqual( read_launch_words( { LAUNCH_VARIABLE: "config_block_id= " + WORDS } )[ "config_block_id" ], "Lupin:+Testing" )

    def test_the_start_record_holds_the_block_as_the_settings_file_names_it( self ):
        self.assertEqual( get_settings_block( read_launch_words( { LAUNCH_VARIABLE: WORDS } ) ), "Lupin: Testing" )

    def test_the_refusal_shows_the_unit_line_in_quotes( self ):
        text = build_launch_refusal_text( get_refusal( read_launch_words, {} ) )
        self.assertIn( "`Environment=\"LUPIN_CONFIG_MGR_CLI_ARGS=…\"`", text )
        self.assertNotIn( "Splainer says", text )

if __name__ == "__main__":
    unittest.main()
