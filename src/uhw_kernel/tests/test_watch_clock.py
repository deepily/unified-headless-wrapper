"""
Tests for `watch_clock`: the clock the watch prints, and the one-line refusal (row 268).

The ten tests of the console spec's amendment for row 268, as written there, with docstrings added.
"""
import unittest

from uhw_kernel import watch_clock
from uhw_kernel.watch_clock import EXIT_REFUSED, UTC_MARK, build_refusal_line, cut_clock


class TheClockOfALine( unittest.TestCase ):
    """The clock cut from a line's own `timestamp`."""

    def test_a_line_with_an_offset_gives_its_own_local_clock( self ):
        """
        Ensures:
            - a line with an offset shows the hour, minute and second it carries
        """
        self.assertEqual( cut_clock( "2026-12-06T21:05:26.123456-05:00" ), "21:05:26" )

    def test_summer_time_and_winter_time_are_each_shown_as_written( self ):
        """
        Ensures:
            - the repeated hour of the autumn change shows as written under either offset
        """
        self.assertEqual( cut_clock( "2026-11-01T01:30:00.000000-04:00" ), "01:30:00" )
        self.assertEqual( cut_clock( "2026-11-01T01:30:00.000000-05:00" ), "01:30:00" )

    def test_a_line_with_no_fraction_is_read_too( self ):
        """
        Ensures:
            - a timestamp without fractional seconds is cut the same way
        """
        self.assertEqual( cut_clock( "2026-12-06T21:05:26-05:00" ), "21:05:26" )

    def test_a_line_written_with_z_is_shown_as_written_and_marked( self ):
        """
        Ensures:
            - a `Z` line shows its clock unconverted, followed by `Z`
        """
        self.assertEqual( cut_clock( "2026-12-05T23:00:00.000000Z" ), "23:00:00Z" )
        self.assertTrue( cut_clock( "2026-12-05T23:00:00Z" ).endswith( UTC_MARK ) )

    def test_a_line_from_another_zone_is_not_converted( self ):
        """
        Ensures:
            - a line written in another zone shows its own clock, not the watcher's
        """
        self.assertEqual( cut_clock( "2026-12-06T18:05:26.000000-08:00" ), "18:05:26" )

    def test_what_is_no_time_never_raises( self ):
        """
        Ensures:
            - text that is no time gives its characters 11 to 19; no value raises
        """
        self.assertEqual( cut_clock( "not a time at all, but long enough" ), "at all, " )
        for value in ( None, 7, "", "short" ): self.assertIsInstance( cut_clock( value ), str )

    def test_no_clock_and_no_setting_is_read( self ):
        """
        Ensures:
            - the module's code imports no clock or zone and reads no environment or file
        """
        with open( watch_clock.__file__, encoding="utf-8" ) as handle: source = handle.read()
        for word in ( "import time", "datetime", "zoneinfo", "environ", "open(" ): self.assertNotIn( word, source.split( '"""', 2 )[ 2 ], word )


class ARefusal( unittest.TestCase ):
    """The one line a command prints when it lacks what it needs."""

    def test_the_line_names_what_is_missing_and_the_code_is_the_refusals( self ):
        """
        Verify the line's words and the refusal's exit code.

        Ensures:
            - the line carries the error's own words after `lupin: `, and the code is the refusal's
        """
        line, code = build_refusal_line( KeyError( "LUPIN_ROOT" ) )
        self.assertEqual( ( line, code ), ( "lupin: 'LUPIN_ROOT'", EXIT_REFUSED ) )
        self.assertEqual( build_refusal_line( ValueError( "LUPIN_ROOT: missing: the variable is required" ) )[ 0 ], "lupin: LUPIN_ROOT: missing: the variable is required" )

    def test_the_line_is_one_line( self ):
        """
        Ensures:
            - line breaks in the error's words become single spaces
        """
        self.assertNotIn( "\n", build_refusal_line( ValueError( "first\nsecond\n  third" ) )[ 0 ] )
        self.assertEqual( build_refusal_line( ValueError( "first\nsecond" ) )[ 0 ], "lupin: first second" )

    def test_an_error_with_no_words_is_named_by_its_class( self ):
        """
        Ensures:
            - an error with no words is named by its class
        """
        self.assertEqual( build_refusal_line( RuntimeError() )[ 0 ], "lupin: RuntimeError" )


if __name__ == "__main__":
    unittest.main()
