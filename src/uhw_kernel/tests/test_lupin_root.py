"""
Tests for lupin_root.py covering the lupin checkout path and launch variable.
"""
import os
import tempfile
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.lupin_root import LAUNCH_VARIABLE, ROOT_VARIABLE, build_launch_refusal_text, get_settings_block, read_launch_words, read_lupin_root

WORDS = "config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id=Lupin:+Testing"

def get_refusal( read, environment, **options ):
    """
    Call a reader and return the ConfigurationError it raises.

    Requires:
        - read is a callable accepting environment and keyword options.

    Ensures:
        - returns the ConfigurationError raised by read.

    Raises:
        - AssertionError when read completes without raising ConfigurationError.
    """
    try:
        read( environment, **options )
    except ConfigurationError as error:
        return error
    raise AssertionError( "not refused" )

class TestLupinRoot( unittest.TestCase ):

    """
    Tests reading and validating the Lupin root environment variable.

    Covers valid folder paths, trailing-slash normalization, and refusal reasons for missing, blank, relative, padded, or non-directory values. Also verifies launch refusal text formatting.
    """
    def test_the_variable_names_a_folder_and_is_returned_as_held( self ):
        """
        Verify read_lupin_root returns the folder path unchanged when it exists.

        Ensures:
            - read_lupin_root returns the temporary directory path given in the mapping.

        Raises:
            - AssertionError when the returned path does not match the temporary directory.
        """
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual( read_lupin_root( { ROOT_VARIABLE: folder } ), folder )

    def test_a_closing_slash_is_dropped_so_a_path_joined_to_it_has_one( self ):
        """
        Verify that read_lupin_root strips a trailing slash from the root path.

        Ensures:
            - Joining a relative path to the returned root produces a single slash.

        Raises:
            - AssertionError when the returned root keeps the trailing slash.
        """
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual( read_lupin_root( { ROOT_VARIABLE: folder + "/" } ) + "/src/conf/lupin-app.ini", folder + "/src/conf/lupin-app.ini" )

    def test_no_space_is_dropped_so_the_kernel_accepts_no_root_the_reader_cannot_use( self ):
        """
        Verify read_lupin_root refuses leading and trailing spaces in the root variable.

        Ensures:
            - a leading space is refused as not a full path
            - a trailing space is refused as not a folder on this host

        Raises:
            - AssertionError when either refusal reason does not match
        """
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: f" {folder}" } ).reason, f"not a full path: {' ' + folder!r}" )
            self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: f"{folder} " } ).reason, f"not a folder on this host: {folder + ' '!r}" )

    def test_an_unset_variable_is_refused_and_lupins_container_path_is_never_assumed( self ):
        """
        Verify `read_lupin_root` refuses an unset `LUPIN_ROOT` without assuming a default path.

        Ensures:
            - `read_lupin_root` refuses an empty mapping even when every path passes `is_folder`.
            - The refusal reports key `LUPIN_ROOT` and reason `"missing: the variable is required"`.

        Raises:
            - AssertionError when the refusal key or reason does not match.
        """
        error = get_refusal( read_lupin_root, {}, is_folder=lambda path: True )
        self.assertEqual( ( error.key, error.reason ), ( "LUPIN_ROOT", "missing: the variable is required" ) )

    def test_a_blank_variable_is_refused( self ):
        """
        Verify that a whitespace-only root variable is refused.

        Ensures:
            - read_lupin_root refuses a whitespace-only root variable with the blank-variable reason.

        Raises:
            - AssertionError when the refusal reason does not match the expected message.
        """
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "   " } ).reason, "blank: the variable is required" )

    def test_a_path_from_the_working_folder_is_refused( self ):
        """
        Verify read_lupin_root refuses a relative path even when it matches a folder.

        Ensures:
            - The refusal reason for a relative root path matches the expected message.

        Raises:
            - AssertionError when the refusal reason does not match the expected message.
        """
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "lupin" }, is_folder=lambda path: True ).reason, "not a full path: 'lupin'" )

    def test_a_home_folder_sign_is_not_expanded_and_is_refused( self ):
        """
        Verify that a tilde-prefixed root path is refused without home expansion.

        Ensures:
            - Asserts `read_lupin_root` refuses `"~/lupin"` with `"not a full path: '~/lupin'"`.

        Raises:
            - AssertionError when the refusal reason does not match.
        """
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "~/lupin" }, is_folder=lambda path: True ).reason, "not a full path: '~/lupin'" )

    def test_a_path_that_is_no_folder_is_refused( self ):
        """
        Verify read_lupin_root refuses a nonexistent folder path.

        Ensures:
            - The refusal reason reports that the path is not a folder on this host.

        Raises:
            - AssertionError when the refusal reason does not match the expected message.
        """
        self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: "/no/such/folder" } ).reason, "not a folder on this host: '/no/such/folder'" )

    def test_a_file_is_no_folder( self ):
        """
        Verify that read_lupin_root refuses a regular file path.

        Ensures:
            - read_lupin_root refuses a temporary file path with a non-folder reason.

        Raises:
            - AssertionError when the refusal reason does not match.
        """
        with tempfile.NamedTemporaryFile() as file:
            self.assertEqual( get_refusal( read_lupin_root, { ROOT_VARIABLE: file.name } ).reason, f"not a folder on this host: {file.name!r}" )

    def test_the_refusal_says_where_the_variable_is_set_and_quotes_no_splainer_line( self ):
        """
        Verify the missing-root refusal names the variable location and omits Splainer quotes.

        Ensures:
            - The first line states that `LUPIN_ROOT` is missing and required.
            - The text includes the `Environment=LUPIN_ROOT=…` setting hint.
            - The text does not contain a "Splainer says" quote.

        Raises:
            - AssertionError when the refusal text fails any assertion.
        """
        text = build_launch_refusal_text( get_refusal( read_lupin_root, {} ) )
        self.assertEqual( text.split( "\n" )[ 0 ], "LUPIN_ROOT: missing: the variable is required" )
        self.assertIn( "`Environment=LUPIN_ROOT=…`", text )
        self.assertNotIn( "Splainer says", text )

class TestLaunchWords( unittest.TestCase ):

    """
    Tests parsing, validation, and refusal formatting for launch words.

    Covers valid extraction, extra overrides, duplicate precedence, and settings block formatting. Also checks refusal reasons for missing, blank, or empty launch variable values.
    """
    def test_the_three_words_are_returned_as_held_and_an_override_is_left_to_the_reader( self ):
        """
        Verify read_launch_words returns the three launch words and ignores an extra override.

        Ensures:
            - The returned dict matches the expected config_path, splainer_path, and config_block_id values.

        Raises:
            - AssertionError when the returned dict does not match the expected values.
        """
        words = read_launch_words( { LAUNCH_VARIABLE: WORDS + " app_debug=True" } )
        self.assertEqual( words, { "config_path": "/src/conf/lupin-app.ini", "splainer_path": "/src/conf/lupin-app-splainer.ini", "config_block_id": "Lupin:+Testing" } )

    def test_an_unset_and_a_blank_variable_are_refused_by_the_variables_name( self ):
        """
        Verify read_launch_words refuses an unset or blank launch variable.

        Ensures:
            - An empty environment produces a refusal with the variable name and a missing reason.
            - A whitespace-only value produces a refusal with a blank reason.

        Raises:
            - AssertionError when an assertion fails.
        """
        error = get_refusal( read_launch_words, {} )
        self.assertEqual( ( error.key, error.reason ), ( "LUPIN_CONFIG_MGR_CLI_ARGS", "missing: the variable is required" ) )
        self.assertEqual( get_refusal( read_launch_words, { LAUNCH_VARIABLE: "  " } ).reason, "blank: the variable is required" )

    def test_one_word_of_three_as_an_unquoted_unit_line_leaves_it_is_refused_with_its_cure( self ):
        """
        Verify that a launch variable holding only one of three words is refused with its cure.

        Ensures:
            - `read_launch_words` refuses a launch variable truncated to its first word with the expected reason.

        Raises:
            - AssertionError when the refusal reason does not match the expected message.
        """
        error = get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS.split( " " )[ 0 ] } )
        self.assertEqual( error.reason, "no word `splainer_path=`: the variable holds 1 of its 3 words (in a service unit the whole assignment is written in quotes)" )

    def test_a_word_with_nothing_after_its_equals_sign_is_refused_as_empty_and_not_as_missing( self ):
        """
        Verify that launch words with empty values are refused with an empty-word reason.

        Ensures:
            - `read_launch_words` refuses `config_block_id=` with the empty-word reason.
            - `read_launch_words` refuses `config_path=` with the empty-word reason.

        Raises:
            - AssertionError when either refusal reason does not match the expected empty-word message.
        """
        error = get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS.replace( "config_block_id=Lupin:+Testing", "config_block_id=" ) } )
        self.assertEqual( error.reason, "empty word `config_block_id=`: nothing follows its `=`" )
        self.assertEqual( get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS.replace( "/src/conf/lupin-app.ini", "" ) } ).reason, "empty word `config_path=`: nothing follows its `=`" )

    def test_a_missing_word_is_reported_before_an_empty_one_and_an_empty_word_counts_as_held( self ):
        """
        Verify read_launch_words reports a missing word before an empty one.

        Ensures:
            - The refusal names the missing splainer_path= word and counts the empty word as held.

        Raises:
            - AssertionError when the refusal reason does not start with the expected prefix.
        """
        error = get_refusal( read_launch_words, { LAUNCH_VARIABLE: "config_path= config_block_id=Lupin:+Testing" } )
        self.assertTrue( error.reason.startswith( "no word `splainer_path=`: the variable holds 2 of its 3 words" ) )

    def test_of_a_word_written_twice_the_last_counts_as_it_does_for_lupin( self ):
        """
        Verify that the last occurrence of a duplicate launch word wins.

        Ensures:
            - A trailing empty duplicate causes a refusal.
            - A leading empty duplicate is overridden by a later value.

        Raises:
            - AssertionError when an assertion fails.
        """
        self.assertEqual( get_refusal( read_launch_words, { LAUNCH_VARIABLE: WORDS + " config_block_id=" } ).reason, "empty word `config_block_id=`: nothing follows its `=`" )
        self.assertEqual( read_launch_words( { LAUNCH_VARIABLE: "config_block_id= " + WORDS } )[ "config_block_id" ], "Lupin:+Testing" )

    def test_the_start_record_holds_the_block_as_the_settings_file_names_it( self ):
        """
        Verify the start record exposes the settings block named "Lupin: Testing".

        Ensures:
            - get_settings_block returns "Lupin: Testing" for the parsed launch words.

        Raises:
            - AssertionError when the returned settings block differs from "Lupin: Testing".
        """
        self.assertEqual( get_settings_block( read_launch_words( { LAUNCH_VARIABLE: WORDS } ) ), "Lupin: Testing" )

    def test_the_refusal_shows_the_unit_line_in_quotes( self ):
        """
        Verify the launch refusal text quotes the environment unit line and omits Splainer.

        Ensures:
            - The refusal text includes the quoted environment unit line.
            - The refusal text omits the "Splainer says" phrase.

        Raises:
            - AssertionError when the refusal text fails either check.
        """
        text = build_launch_refusal_text( get_refusal( read_launch_words, {} ) )
        self.assertIn( "`Environment=\"LUPIN_CONFIG_MGR_CLI_ARGS=…\"`", text )
        self.assertNotIn( "Splainer says", text )

if __name__ == "__main__":
    unittest.main()
