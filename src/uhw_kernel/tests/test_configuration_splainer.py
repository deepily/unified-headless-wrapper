"""
Tests for configuration_splainer.py and the kernel_splainer_lines.ini fixture.
"""
import configparser
import os
import unittest

from uhw_kernel.config.configuration_splainer import SPLAINER_FILE, build_refusal_text, find_unexplained_settings, get_splainer_line
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.engine_account_settings import OVERAGE, TIMING_KEYS, build_price_key, load_account_timings, parse_overage
from uhw_kernel.tests.project_paths import get_tests_root

# The address and key file of lupin's server are read by `lupin_connection.py` (phase 3); only their names are needed here.
LUPIN_URL      = "kernel lupin url"
LUPIN_KEY_FILE = "kernel lupin key file"

def read_lines():
    """As lupin's reader loads its splainer: one ConfigParser, the `[default]` section."""
    parser = configparser.ConfigParser()
    parser.read( os.path.join( str( get_tests_root() ), "fixtures", "kernel_splainer_lines.ini" ) )
    return dict( parser.items( "default" ) )

LINES    = read_lines()
REQUIRED = ( *TIMING_KEYS, OVERAGE, LUPIN_URL, LUPIN_KEY_FILE )
POOL     = "kernel engine pool name third party models"

class TheLinesOfTheSettingsRuledOn20261123( unittest.TestCase ):

    """
    Verify that the configuration splainer defines complete, clean lines for all settings.

    Checks that every required setting and the pool name have a period-terminated explanation. Also verifies that no setting name contains placeholder characters.
    """
    def test_eight_lines_parse_as_lupins_reader_parses_them( self ):
        """
        Verify that configured lines match the expected keys and end with a period.

        Ensures:
            - The configured line names equal the required names plus the pool name.
            - Every configured line ends with a period.

        Raises:
            - AssertionError when the line names differ or a line lacks a trailing period.
        """
        self.assertEqual( sorted( LINES ), sorted( ( *REQUIRED, POOL ) ) )
        for name, line in LINES.items():
            self.assertTrue( line.endswith( "." ), name )

    def test_each_of_the_seven_required_settings_and_the_one_pool_name_has_a_line_of_its_own( self ):
        """
        Verify that every required setting and the pool name is explained on its own line.

        Ensures:
            - find_unexplained_settings returns an empty list for all required settings and the pool name.

        Raises:
            - AssertionError when any required setting or the pool name has no matching explanation line.
        """
        self.assertEqual( find_unexplained_settings( LINES, ( *REQUIRED, POOL ) ), [] )

    def test_no_name_in_the_splainer_holds_a_placeholder( self ):
        """
        Verify that no splainer entry contains placeholder punctuation.

        Ensures:
            - Each name in the splainer has no angle brackets, braces, square brackets, or asterisks.

        Raises:
            - AssertionError when any splainer name matches the placeholder character pattern.
        """
        for name in LINES:
            self.assertNotRegex( name, r"[<>{}*\[\]]" )

class ASettingIsExplainedByItsOwnLineAndNoOther( unittest.TestCase ):

    """
    Verify that splainer lookups require an exact, non-blank explanation line.

    Checks that sibling keys, missing pool or price keys, and whitespace-only values are reported as unexplained.
    """
    def test_a_setting_with_no_line_is_never_explained_by_a_sibling( self ):
        """
        Verify that a prefix-matching sibling key does not explain a missing setting.

        Ensures:
            - get_splainer_line returns None when only a prefix-matching key is present.
            - find_unexplained_settings returns the missing setting in its result list.

        Raises:
            - AssertionError when a prefix-matching key satisfies a missing setting lookup.
        """
        lines = { "kernel engine quota reserve": "The share of the lowest clock held back." }
        self.assertIsNone( get_splainer_line( lines, "kernel engine quota reserve mode" ) )
        self.assertEqual( find_unexplained_settings( lines, [ "kernel engine quota reserve", "kernel engine quota reserve mode" ] ), [ "kernel engine quota reserve mode" ] )

    def test_a_pool_or_a_price_that_is_written_without_its_line_is_unexplained( self ):
        """
        Verify that pool and price keys missing from configuration lines are unexplained.

        Ensures:
            - `find_unexplained_settings` returns the pool key and all three price keys unchanged.

        Raises:
            - AssertionError when `find_unexplained_settings` does not return the expected keys.
        """
        keys = [ "kernel engine pool name gemini pro next", *( build_price_key( "claude-fable-5.2", quantity ) for quantity in ( "input", "output", "cache read" ) ) ]
        self.assertEqual( find_unexplained_settings( LINES, keys ), keys )

    def test_a_blank_line_is_no_line( self ):
        """
        Verify that get_splainer_line returns None for a whitespace-only value.

        Ensures:
            - get_splainer_line returns None when the configured value contains only spaces.

        Raises:
            - AssertionError when get_splainer_line does not return None.
        """
        self.assertIsNone( get_splainer_line( { LUPIN_URL: "  " }, LUPIN_URL ) )

class ARefusalCarriesTheSettingsLine( unittest.TestCase ):

    """
    Verify that configuration refusal messages include the matching splainer line.

    Tests cover missing settings, invalid values, and keys absent from the splainer.
    They also verify lookup results from get_splainer_line for present and missing keys.
    """
    def get_refusal( self, load, pairs ):
        """
        Run load on pairs, assert it raises ConfigurationError, and return the exception.

        Requires:
            - load is a callable accepting pairs.

        Ensures:
            - returns the ConfigurationError raised by load(pairs).

        Raises:
            - AssertionError when load(pairs) does not raise ConfigurationError.
        """
        with self.assertRaises( ConfigurationError ) as caught: load( pairs )
        return caught.exception

    def test_a_missing_setting_is_refused_in_the_kernels_sentence_then_the_splainers( self ):
        """
        Verify refusal text shows the kernel error before the splainer explanation.

        Ensures:
            - build_refusal_text formats the missing setting error on the first line.
            - The second line appends the matching splainer entry.

        Raises:
            - AssertionError when the refusal text does not match the expected output.
        """
        text = build_refusal_text( ConfigurationError( LUPIN_URL, "missing: the key is required" ), LINES )
        self.assertEqual( text, f"kernel lupin url: missing: the key is required\n'Splainer says: [kernel lupin url] = {LINES[ LUPIN_URL ]}" )

    def test_a_bad_value_carries_the_line_as_a_missing_setting_does( self ):
        """
        Verify that refusal text for an invalid setting value includes its splainer line.

        Ensures:
            - Refusal text for a below-minimum timing value has two lines: the error and the splainer line.

        Raises:
            - AssertionError when the refusal text lines do not match the expected error and splainer line.
        """
        timings = { TIMING_KEYS[ 0 ]: "59", TIMING_KEYS[ 1 ]: "900", TIMING_KEYS[ 2 ]: "6", TIMING_KEYS[ 3 ]: "15" }
        text    = build_refusal_text( self.get_refusal( load_account_timings, timings ), LINES )
        self.assertEqual( text.splitlines(), [ "kernel engine meter seconds: not a whole number of at least 60: '59'",
                                               f"'Splainer says: [kernel engine meter seconds] = {LINES[ TIMING_KEYS[ 0 ] ]}" ] )

    def test_a_setting_the_splainer_does_not_hold_says_so( self ):
        """
        Verify refusal text reports a missing splainer entry for an unknown setting.

        Ensures:
            - `build_refusal_text` returns the configuration error followed by a missing-line notice referencing the splainer file.

        Raises:
            - AssertionError when the refusal text does not match the expected fallback format.
        """
        error = ConfigurationError( "kernel fleet size cap", "missing: the key is required" )
        self.assertEqual( build_refusal_text( error, LINES ), f"kernel fleet size cap: missing: the key is required\n'Splainer says: no line for [kernel fleet size cap] in {SPLAINER_FILE}" )

    def test_a_refused_admissions_line_is_the_setting_s_own_and_none_when_the_splainer_has_none( self ):
        """
        Verify `get_splainer_line` returns the setting's line or None when absent.

        Other detail fields come from `configuration_reread.py`; this covers the `splainer` field.

        Ensures:
            - The refused setting's key maps to its splainer line when present.
            - An empty splainer mapping returns None for the setting key.

        Raises:
            - nothing
        """
        error = self.get_refusal( parse_overage, { OVERAGE: "sometimes" } )
        self.assertEqual( error.reason, "not one of the following values [never, allow]: 'sometimes'" )
        self.assertEqual( get_splainer_line( LINES, error.key ), LINES[ OVERAGE ] )
        self.assertIsNone( get_splainer_line( {}, OVERAGE ) )

if __name__ == "__main__":
    unittest.main()
