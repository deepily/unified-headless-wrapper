"""Tests for configuration_splainer.py, and for the splainer lines of the settings ruled on 2026-11-23 (kernel_splainer_lines.ini)."""
import configparser
import os
import unittest

from uhw_kernel.config.configuration_splainer import SPLAINER_FILE, build_refusal_text, find_unexplained_settings, get_splainer_line
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.engine_account_settings import OVERAGE, TIMING_KEYS, build_price_key, load_account_timings, parse_overage

# The address and key file of lupin's server are read by `lupin_connection.py` (phase 3); only their names are needed here.
LUPIN_URL      = "kernel lupin url"
LUPIN_KEY_FILE = "kernel lupin key file"

def read_lines():
    """As lupin's reader loads its splainer: one ConfigParser, the `[default]` section."""
    parser = configparser.ConfigParser()
    parser.read( os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), "fixtures", "kernel_splainer_lines.ini" ) )
    return dict( parser.items( "default" ) )

LINES    = read_lines()
REQUIRED = ( *TIMING_KEYS, OVERAGE, LUPIN_URL, LUPIN_KEY_FILE )
POOL     = "kernel engine pool name third party models"

class TheLinesOfTheSettingsRuledOn20261123( unittest.TestCase ):

    def test_eight_lines_parse_as_lupins_reader_parses_them( self ):
        self.assertEqual( sorted( LINES ), sorted( ( *REQUIRED, POOL ) ) )
        for name, line in LINES.items():
            self.assertTrue( line.endswith( "." ), name )

    def test_each_of_the_seven_required_settings_and_the_one_pool_name_has_a_line_of_its_own( self ):
        self.assertEqual( find_unexplained_settings( LINES, ( *REQUIRED, POOL ) ), [] )

    def test_no_name_in_the_splainer_holds_a_placeholder( self ):
        for name in LINES:
            self.assertNotRegex( name, r"[<>{}*\[\]]" )

class ASettingIsExplainedByItsOwnLineAndNoOther( unittest.TestCase ):

    def test_a_setting_with_no_line_is_never_explained_by_a_sibling( self ):
        lines = { "kernel engine quota reserve": "The share of the lowest clock held back." }
        self.assertIsNone( get_splainer_line( lines, "kernel engine quota reserve mode" ) )
        self.assertEqual( find_unexplained_settings( lines, [ "kernel engine quota reserve", "kernel engine quota reserve mode" ] ), [ "kernel engine quota reserve mode" ] )

    def test_a_pool_or_a_price_that_is_written_without_its_line_is_unexplained( self ):
        keys = [ "kernel engine pool name gemini pro next", *( build_price_key( "claude-fable-5.2", quantity ) for quantity in ( "input", "output", "cache read" ) ) ]
        self.assertEqual( find_unexplained_settings( LINES, keys ), keys )

    def test_a_blank_line_is_no_line( self ):
        self.assertIsNone( get_splainer_line( { LUPIN_URL: "  " }, LUPIN_URL ) )

class ARefusalCarriesTheSettingsLine( unittest.TestCase ):

    def get_refusal( self, load, pairs ):
        with self.assertRaises( ConfigurationError ) as caught: load( pairs )
        return caught.exception

    def test_a_missing_setting_is_refused_in_the_kernels_sentence_then_the_splainers( self ):
        text = build_refusal_text( ConfigurationError( LUPIN_URL, "missing: the key is required" ), LINES )
        self.assertEqual( text, f"kernel lupin url: missing: the key is required\n'Splainer says: [kernel lupin url] = {LINES[ LUPIN_URL ]}" )

    def test_a_bad_value_carries_the_line_as_a_missing_setting_does( self ):
        timings = { TIMING_KEYS[ 0 ]: "59", TIMING_KEYS[ 1 ]: "900", TIMING_KEYS[ 2 ]: "6", TIMING_KEYS[ 3 ]: "15" }
        text    = build_refusal_text( self.get_refusal( load_account_timings, timings ), LINES )
        self.assertEqual( text.splitlines(), [ "kernel engine meter seconds: not a whole number of at least 60: '59'",
                                               f"'Splainer says: [kernel engine meter seconds] = {LINES[ TIMING_KEYS[ 0 ] ]}" ] )

    def test_a_setting_the_splainer_does_not_hold_says_so( self ):
        error = ConfigurationError( "kernel fleet size cap", "missing: the key is required" )
        self.assertEqual( build_refusal_text( error, LINES ), f"kernel fleet size cap: missing: the key is required\n'Splainer says: no line for [kernel fleet size cap] in {SPLAINER_FILE}" )

    def test_a_refused_admissions_line_is_the_setting_s_own_and_none_when_the_splainer_has_none( self ):
        """The detail's other fields come from `configuration_reread.py` (phase 2); the `splainer` field is this."""
        error = self.get_refusal( parse_overage, { OVERAGE: "sometimes" } )
        self.assertEqual( error.reason, "not one of the following values [never, allow]: 'sometimes'" )
        self.assertEqual( get_splainer_line( LINES, error.key ), LINES[ OVERAGE ] )
        self.assertIsNone( get_splainer_line( {}, OVERAGE ) )

if __name__ == "__main__":
    unittest.main()
