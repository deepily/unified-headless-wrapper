import os
import time
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import uhw_kernel
from uhw_kernel.control_api import KernelError
from uhw_kernel.kernel_clock import ZONE_SETTING, find_stray_clock_reads, format_time, get_now, get_zone, read_moment, read_seconds

EAST = ZoneInfo( "America/New_York" )


class TheZone( unittest.TestCase ):

    def test_the_zone_is_the_setting_in_force( self ):
        self.assertEqual( get_zone( { ZONE_SETTING: "America/New_York" } ), EAST )

    def test_no_setting_a_blank_one_or_an_unknown_zone_is_refused( self ):
        for pairs in ( {}, { ZONE_SETTING: "" }, { ZONE_SETTING: "  " }, { ZONE_SETTING: "Washington" }, { ZONE_SETTING: None } ):
            with self.assertRaises( KernelError ) as caught: get_zone( pairs )
            self.assertEqual( caught.exception.code, "internal_error" )


class ATimeRead( unittest.TestCase ):

    def test_a_time_with_no_offset_is_local_time_in_winter( self ):
        self.assertEqual( read_seconds( "2026-12-05T15:03:05", EAST ), read_seconds( "2026-12-05T15:03:05-05:00", EAST ) )

    def test_a_time_with_no_offset_is_local_time_in_summer( self ):
        self.assertEqual( read_seconds( "2026-07-01T12:00:00", EAST ), read_seconds( "2026-07-01T12:00:00-04:00", EAST ) )

    def test_a_time_with_no_offset_is_never_utc( self ):
        self.assertEqual( read_seconds( "2026-12-05T15:03:05", EAST ) - read_seconds( "2026-12-05T15:03:05+00:00", EAST ), 5 * 3600 )

    def test_a_utc_time_with_its_offset_is_the_same_instant_as_the_local_one( self ):
        self.assertEqual( read_seconds( "2026-12-05T20:03:05+00:00", EAST ), read_seconds( "2026-12-05T15:03:05-05:00", EAST ) )
        self.assertEqual( read_seconds( "2026-12-05T20:03:05Z", EAST ), read_seconds( "2026-12-05T15:03:05-05:00", EAST ) )

    def test_fractions_of_a_second_are_kept( self ):
        self.assertAlmostEqual( read_seconds( "2026-12-05T15:03:05.250000", EAST ) - read_seconds( "2026-12-05T15:03:05", EAST ), 0.25 )

    def test_in_the_repeated_hour_a_time_with_no_offset_is_the_earlier_of_the_two( self ):
        self.assertEqual( read_seconds( "2026-11-01T01:30:00", EAST ), read_seconds( "2026-11-01T01:30:00-04:00", EAST ) )

    def test_in_the_skipped_hour_a_time_with_no_offset_is_read_and_not_refused( self ):
        self.assertEqual( read_seconds( "2026-03-08T02:30:00", EAST ), read_seconds( "2026-03-08T02:30:00-05:00", EAST ) )

    def test_what_is_no_time_is_refused( self ):
        for text in ( "", "   ", None, 12, "yesterday" ):
            with self.assertRaises( ValueError ): read_seconds( text, EAST )

    def test_a_moment_is_the_same_instant_in_the_applications_zone( self ):
        moment = read_moment( "2026-12-05T20:03:05Z", EAST )
        self.assertIs( moment.tzinfo, EAST )
        self.assertEqual( moment.timestamp(), read_seconds( "2026-12-05T15:03:05", EAST ) )


class ATimeWritten( unittest.TestCase ):

    def test_a_time_is_written_as_local_time_with_its_offset_to_the_second( self ):
        self.assertEqual( format_time( read_seconds( "2026-11-06T18:03:05.900000+00:00", EAST ), EAST ), "2026-11-06T13:03:05-05:00" )
        self.assertEqual( format_time( read_seconds( "2026-07-01T16:00:00Z", EAST ), EAST ), "2026-07-01T12:00:00-04:00" )

    def test_what_is_written_is_read_back_as_the_same_instant( self ):
        for seconds in ( 0, 1793988185, 1782921600 ):
            self.assertEqual( read_seconds( format_time( seconds, EAST ), EAST ), seconds )


class ThePresent( unittest.TestCase ):

    def test_the_present_is_in_the_applications_zone( self ):
        now = get_now( EAST )
        self.assertIs( now.tzinfo, EAST )
        self.assertLess( abs( now.timestamp() - time.time() ), 5 )

    def test_a_host_whose_own_clock_is_on_utc_changes_nothing( self ):
        before = os.environ.get( "TZ" )
        os.environ[ "TZ" ] = "UTC"; time.tzset()
        try:
            self.assertEqual( get_now( EAST, 1793988185 ).isoformat(), "2026-11-06T13:03:05-05:00" )
            self.assertEqual( read_seconds( "2026-11-06T13:03:05", EAST ), 1793988185 )
        finally:
            if before is None: del os.environ[ "TZ" ]
            else: os.environ[ "TZ" ] = before
            time.tzset()


class StrayClockReads( unittest.TestCase ):

    def test_the_hosts_zone_and_a_time_read_alone_are_found( self ):
        source = "\n".join( [ "started = datetime.now().astimezone().isoformat( timespec=\"seconds\" )",
                              "moment  = datetime.fromisoformat( text )",
                              "stamp   = datetime.utcnow()",
                              "local   = datetime.fromtimestamp( seconds )",
                              "parts   = time.localtime()" ] )
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( source ) ], [ 1, 2, 3, 4, 5 ] )

    def test_seconds_since_the_epoch_a_zone_given_and_a_comment_are_not( self ):
        source = "\n".join( [ "now = time.time()",
                              "local = datetime.fromtimestamp( seconds, zone )",
                              "local = last.astimezone( self.zone )",
                              "# datetime.now() was here",
                              "moment = read_seconds( text, zone )" ] )
        self.assertEqual( find_stray_clock_reads( source ), [] )

    def test_no_file_of_the_package_reads_a_clock_by_itself( self ):
        package = Path( uhw_kernel.__file__ ).parent
        strays  = {}
        for path in sorted( package.rglob( "*.py" ) ):
            relative = path.relative_to( package )
            if relative.parts[ 0 ] == "tests" or relative.name == "kernel_clock.py": continue
            found = find_stray_clock_reads( path.read_text( encoding="utf-8" ) )
            if found: strays[ str( relative ) ] = found
        self.assertEqual( strays, {} )


if __name__ == "__main__":
    unittest.main()
