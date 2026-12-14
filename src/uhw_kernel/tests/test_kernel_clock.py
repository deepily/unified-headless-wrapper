"""
Tests for the kernel clock helpers and stray clock-read checks.

Covers zone loading, timestamp parsing and formatting, current-time reads, and DST edge cases. Also verifies that no non-test module in `uhw_kernel` outside `kernel_clock.py` reads the host clock directly.
"""
import os
import time
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import uhw_kernel
from uhw_kernel.control_api import KernelError
from uhw_kernel.kernel_clock import ZONE_SETTING, find_stray_clock_reads, format_precise_time, format_time, get_now, get_zone, read_moment, read_seconds
from uhw_kernel.tests.project_paths import get_package_root

EAST = ZoneInfo( "America/New_York" )


SHIM_FILE = "shim/jetski_family_hook.py"      # exempt by name: a process of its own that may import nothing of the kernel (Rick, 2026-12-11)


class TheZone( unittest.TestCase ):

    """
    Tests zone lookup via get_zone for valid, missing, blank, and unknown settings.

    Checks that a configured zone name resolves to its timezone and that missing, blank, or unknown values raise KernelError with internal_error.
    """
    def test_the_zone_is_the_setting_in_force( self ):
        """
        Verify that get_zone returns the configured time zone.

        Ensures:
            - passes when get_zone resolves America/New_York to the Eastern zone.

        Raises:
            - AssertionError when get_zone returns a different zone.
        """
        self.assertEqual( get_zone( { ZONE_SETTING: "America/New_York" } ), EAST )

    def test_no_setting_a_blank_one_or_an_unknown_zone_is_refused( self ):
        """
        Verify get_zone rejects missing, blank, unknown, or None zone settings.

        Ensures:
            - Each invalid input raises KernelError with code "internal_error".

        Raises:
            - AssertionError when get_zone does not raise the expected KernelError.
        """
        for pairs in ( {}, { ZONE_SETTING: "" }, { ZONE_SETTING: "  " }, { ZONE_SETTING: "Washington" }, { ZONE_SETTING: None } ):
            with self.assertRaises( KernelError ) as caught: get_zone( pairs )
            self.assertEqual( caught.exception.code, "internal_error" )


class ATimeRead( unittest.TestCase ):

    """
    Verify time parsing behavior for read_seconds and read_moment.

    Covers local-time defaults for naive timestamps, explicit UTC offsets, and fractional seconds. Also checks daylight-saving transitions, invalid inputs, and zone conversion in read_moment.
    """
    def test_a_time_with_no_offset_is_local_time_in_winter( self ):
        """
        Verify that a naive winter timestamp parses as eastern standard time.

        Ensures:
            - Parsing a winter timestamp without an offset matches the same time with a -05:00 offset.

        Raises:
            - AssertionError when the two parsed timestamps differ.
        """
        self.assertEqual( read_seconds( "2026-12-05T15:03:05", EAST ), read_seconds( "2026-12-05T15:03:05-05:00", EAST ) )

    def test_a_time_with_no_offset_is_local_time_in_summer( self ):
        """
        Verify that read_seconds parses a naive summer timestamp as local time.

        Ensures:
            - A July timestamp without an offset equals the same time with a -04:00 offset.

        Raises:
            - AssertionError when the two parsed timestamps differ.
        """
        self.assertEqual( read_seconds( "2026-07-01T12:00:00", EAST ), read_seconds( "2026-07-01T12:00:00-04:00", EAST ) )

    def test_a_time_with_no_offset_is_never_utc( self ):
        """
        Verify that an offset-free timestamp differs from its UTC equivalent.

        Ensures:
            - The naive timestamp and the UTC timestamp differ by five hours.

        Raises:
            - AssertionError when the naive timestamp is treated as UTC.
        """
        self.assertEqual( read_seconds( "2026-12-05T15:03:05", EAST ) - read_seconds( "2026-12-05T15:03:05+00:00", EAST ), 5 * 3600 )

    def test_a_utc_time_with_its_offset_is_the_same_instant_as_the_local_one( self ):
        """
        Verify that UTC and local timestamps for the same instant produce equal seconds.

        Ensures:
            - Both `+00:00` and `Z` UTC forms match the equivalent `-05:00` local timestamp.

        Raises:
            - AssertionError when the UTC and local timestamps resolve to different seconds.
        """
        self.assertEqual( read_seconds( "2026-12-05T20:03:05+00:00", EAST ), read_seconds( "2026-12-05T15:03:05-05:00", EAST ) )
        self.assertEqual( read_seconds( "2026-12-05T20:03:05Z", EAST ), read_seconds( "2026-12-05T15:03:05-05:00", EAST ) )

    def test_fractions_of_a_second_are_kept( self ):
        """
        Verify read_seconds preserves fractional seconds in timestamp strings.

        Ensures:
            - The difference between a fractional timestamp and its whole-second counterpart equals 0.25 seconds.

        Raises:
            - AssertionError when the difference between parsed timestamps is not almost equal to 0.25 seconds.
        """
        self.assertAlmostEqual( read_seconds( "2026-12-05T15:03:05.250000", EAST ) - read_seconds( "2026-12-05T15:03:05", EAST ), 0.25 )

    def test_in_the_repeated_hour_a_time_with_no_offset_is_the_earlier_of_the_two( self ):
        """
        Verify that a naive time in a repeated hour resolves to the earlier offset.

        Ensures:
            - read_seconds matches the earlier offset during a daylight-saving fallback hour.

        Raises:
            - AssertionError when the naive and offset timestamps do not match.
        """
        self.assertEqual( read_seconds( "2026-11-01T01:30:00", EAST ), read_seconds( "2026-11-01T01:30:00-04:00", EAST ) )

    def test_in_the_skipped_hour_a_time_with_no_offset_is_read_and_not_refused( self ):
        """
        Verify that read_seconds accepts a naive timestamp in a skipped hour.

        Ensures:
            - Parsing the naive skipped-hour timestamp matches parsing it with a -05:00 offset.

        Raises:
            - AssertionError when the two read_seconds results differ.
        """
        self.assertEqual( read_seconds( "2026-03-08T02:30:00", EAST ), read_seconds( "2026-03-08T02:30:00-05:00", EAST ) )

    def test_what_is_no_time_is_refused( self ):
        """
        Verify that read_seconds rejects empty, non-string, and non-time inputs with ValueError.

        Ensures:
            - Empty strings, whitespace, None, integers, and unparseable text each raise ValueError.

        Raises:
            - AssertionError when read_seconds does not raise ValueError for any invalid input.
        """
        for text in ( "", "   ", None, 12, "yesterday" ):
            with self.assertRaises( ValueError ): read_seconds( text, EAST )

    def test_a_moment_is_the_same_instant_in_the_applications_zone( self ):
        """
        Verify that parsing a UTC timestamp preserves the instant in the target time zone.

        Ensures:
            - The returned moment uses the application's time zone.
            - The returned moment has the same Unix timestamp as the equivalent local time.

        Raises:
            - AssertionError when the zone or timestamp does not match.
        """
        moment = read_moment( "2026-12-05T20:03:05Z", EAST )
        self.assertIs( moment.tzinfo, EAST )
        self.assertEqual( moment.timestamp(), read_seconds( "2026-12-05T15:03:05", EAST ) )


class ATimeWritten( unittest.TestCase ):

    """
    Tests formatting instants with `format_time` and round-tripping via `read_seconds`.

    Checks that formatted strings use local time to the second with their offset and parse back to the same instant.
    """
    def test_a_time_is_written_as_local_time_with_its_offset_to_the_second( self ):
        """
        Verify format_time outputs local time to the second with the zone offset.

        Ensures:
            - Both standard time and daylight saving time offsets are formatted correctly.
            - Sub-second precision from the input timestamp is truncated.

        Raises:
            - AssertionError when formatted output does not match the expected string.
        """
        self.assertEqual( format_time( read_seconds( "2026-11-06T18:03:05.900000+00:00", EAST ), EAST ), "2026-11-06T13:03:05-05:00" )
        self.assertEqual( format_time( read_seconds( "2026-07-01T16:00:00Z", EAST ), EAST ), "2026-07-01T12:00:00-04:00" )

    def test_what_is_written_is_read_back_as_the_same_instant( self ):
        """
        Verify that formatting and parsing a timestamp preserves the original second count.

        Ensures:
            - Round-tripping sample timestamps through `format_time` and `read_seconds` yields the original seconds.

        Raises:
            - AssertionError when the parsed timestamp does not match the input seconds.
        """
        for seconds in ( 0, 1793988185, 1782921600 ):
            self.assertEqual( read_seconds( format_time( seconds, EAST ), EAST ), seconds )

    def test_a_precise_time_is_local_to_the_microsecond_with_its_offset( self ):
        """
        Verify that format_precise_time writes local time, its offset and six decimals.

        Ensures:
            - winter and summer instants carry -05:00 and -04:00
            - the two instants of the repeated autumn hour differ in their offset
            - each text reads back as the same instant

        Raises:
            - AssertionError when a text or a round trip differs
        """
        self.assertEqual( format_precise_time( 1796609126.123456, EAST ), "2026-12-06T21:05:26.123456-05:00" )
        self.assertEqual( format_precise_time( 1782921600.5, EAST ), "2026-07-01T12:00:00.500000-04:00" )
        first, second = 1793511000, 1793514600                         # 2026-11-01 01:30 EDT, then 01:30 EST
        self.assertEqual( ( format_precise_time( first, EAST )[ 11:16 ], format_precise_time( second, EAST )[ 11:16 ] ), ( "01:30", "01:30" ) )
        self.assertEqual( ( format_precise_time( first, EAST )[ -6: ], format_precise_time( second, EAST )[ -6: ] ), ( "-04:00", "-05:00" ) )
        for seconds in ( first, second, 1796609126.123456 ):
            self.assertAlmostEqual( read_seconds( format_precise_time( seconds, EAST ), EAST ), seconds, places=6 )


class ThePresent( unittest.TestCase ):

    """
    Test that kernel clock functions use the given timezone regardless of host settings.

    Checks that get_now returns the current time in the requested timezone. Also verifies that setting the host timezone to UTC leaves get_now and read_seconds unaffected.
    """
    def test_the_present_is_in_the_applications_zone( self ):
        """
        Verify get_now returns the current time in the requested timezone.

        Ensures:
            - The returned datetime has the requested timezone attached.
            - The returned timestamp is within five seconds of the current wall-clock time.

        Raises:
            - AssertionError when the timezone does not match or the timestamp differs by five seconds or more.
        """
        now = get_now( EAST )
        self.assertIs( now.tzinfo, EAST )
        self.assertLess( abs( now.timestamp() - time.time() ), 5 )

    def test_a_host_whose_own_clock_is_on_utc_changes_nothing( self ):
        """
        Verify that setting the host timezone to UTC does not affect clock conversions.

        Ensures:
            - `get_now` and `read_seconds` return expected values while the host timezone is UTC.
            - The `TZ` environment variable and process timezone are restored after the test.

        Raises:
            - AssertionError when `get_now` or `read_seconds` output differs from the expected value.
        """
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

    """
    Verify stray clock read detection and enforce it across the uhw_kernel package.

    Tests that find_stray_clock_reads flags unzoned or host-zone clock calls. Verifies that it ignores explicit zones, epoch reads, and comments. Scans all non-test package modules except kernel_clock.py for stray clock reads.
    """
    def test_the_hosts_zone_and_a_time_read_alone_are_found( self ):
        """
        Verify find_stray_clock_reads flags host-zone and bare time reads.

        Ensures:
            - Every sample line using datetime or time host-clock calls is reported by line number.

        Raises:
            - AssertionError when find_stray_clock_reads does not report lines 1 through 5.
        """
        source = "\n".join( [ "started = datetime.now().astimezone().isoformat( timespec=\"seconds\" )",
                              "moment  = datetime.fromisoformat( text )",
                              "stamp   = datetime.utcnow()",
                              "local   = datetime.fromtimestamp( seconds )",
                              "parts   = time.localtime()" ] )
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( source ) ], [ 1, 2, 3, 4, 5 ] )

    def test_an_explicit_utc_read_or_write_and_a_zone_given_by_hand_are_found( self ):
        """
        Verify that an explicit UTC form, or a hand-made zoned time of day, is a stray read.

        Ensures:
            - each sample line is reported, by line number

        Raises:
            - AssertionError when any line goes unreported
        """
        lines = [ "stamp = datetime.fromtimestamp( seconds, timezone.utc )",
                  "text  = moment.strftime( \"%Y-%m-%dT%H:%M:%S.%fZ\" )",
                  "stamp = datetime.utcfromtimestamp( seconds )",
                  "zone  = ZoneInfo( \"UTC\" )",
                  "local = datetime.fromtimestamp( seconds, zone )",
                  "day   = moment.astimezone( timezone.utc ).date()",
                  "zone  = datetime.UTC",
                  "from datetime import UTC",
                  "from datetime import datetime, UTC",
                  "zone  = ZoneInfo( \"utc\" )",
                  "zone  = ZoneInfo( \"Etc/UTC\" )",
                  "zone  = ZoneInfo( \"GMT\" )",
                  "zone  = ZoneInfo( \"Zulu\" )",
                  "zone  = ZoneInfo( key=\"UTC\" )",
                  "zone  = ZoneInfo( key = 'etc/utc' )",
                  "zone  = timezone( timedelta( 0 ) )",
                  "text  = moment.isoformat() + \"Z\"",
                  "text  = moment.isoformat( timespec=\"seconds\" ) + 'Z'",
                  "text  = moment.isoformat().replace( \"+00:00\", \"Z\" )",
                  "text  = moment.strftime( \"%S.%f\" + \"Z\" )",
                  "text  = f\"{moment:%H:%M:%S}Z\"",
                  "stamp = datetime.fromtimestamp( seconds, tz=UTC )",
                  "zone = UTC",
                  "stamp = moment.astimezone( UTC )" ]
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( "\n".join( lines ) ) ], list( range( 1, len( lines ) + 1 ) ) )
        split = "stamp = datetime.fromtimestamp( seconds,\n                                tz=UTC\n)"
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( split ) ], [ 1, 2 ] )

    def test_a_host_zone_time_call_of_the_time_module_is_found( self ):
        """
        Verify find_stray_clock_reads flags time.strftime, localtime, ctime and asctime.

        Ensures:
            - Each call, alone on a line, is reported at that line number.

        Raises:
            - AssertionError when any of the four calls is not reported.
        """
        for call in ( "strftime( \"%H:%M\" )", "localtime()", "ctime()", "asctime()" ):
            with self.subTest( call=call ):
                self.assertEqual( [ number for number, _ in find_stray_clock_reads( f"stamp = time.{call}" ) ], [ 1 ] )

    def test_gmtime_the_present_time_and_a_bare_astimezone_are_each_found_alone( self ):
        """
        Verify that each of these reads is found on a line that holds no other stray read.

        Ensures:
            - each sample is reported at line 1

        Raises:
            - AssertionError when any sample goes unreported
        """
        for source in ( "parts = time.gmtime()", "started = datetime.now()", "local = moment.astimezone()" ):
            with self.subTest( source=source ):
                self.assertEqual( [ number for number, _ in find_stray_clock_reads( source ) ], [ 1 ] )

    def test_a_z_after_a_format_field_or_a_joined_format_is_found( self ):
        """
        Verify that a `Z` after a `.format` field or a joined format is a stray write.

        Ensures:
            - each sample is reported at line 1

        Raises:
            - AssertionError when any sample goes unreported
        """
        for source in ( "text = '{0:%H:%M}Z'.format( moment )", "text = moment.strftime( '%Y-' + '%S' + 'Z' )" ):
            with self.subTest( source=source ):
                self.assertEqual( [ number for number, _ in find_stray_clock_reads( source ) ], [ 1 ] )

    def test_a_z_after_an_f_string_field_that_formats_no_time_is_not_found( self ):
        """
        Verify that a `Z` after a number's f-string field is no stray write.

        Requires:
            - nothing

        Ensures:
            - the sample is not reported

        Raises:
            - AssertionError when the sample is reported
        """
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( 'text = f"{number:03d}Z"' ) ], [] )

    def test_a_later_use_of_an_aliased_utc_name_is_found( self ):
        """
        Verify that a name bound to `datetime.UTC` is followed past its import.

        Requires:
            - nothing

        Ensures:
            - the import and the later use are both reported

        Raises:
            - AssertionError when either line goes unreported
        """
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( "from datetime import UTC as zulu\nstamp = get_now( zulu )" ) ], [ 1, 2 ] )

    def test_an_assignment_to_the_name_utc_is_not_found( self ):
        """
        Verify that binding the name `UTC` is no stray read.

        Requires:
            - nothing

        Ensures:
            - the sample is not reported

        Raises:
            - AssertionError when the sample is reported
        """
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( 'UTC = "label"' ) ], [] )

    def test_a_docstring_that_writes_a_zoned_format_is_not_found( self ):
        """
        Verify that a docstring whose text is a time format ending in `Z` is no stray write.

        Requires:
            - nothing

        Ensures:
            - the sample is not reported

        Raises:
            - AssertionError when the sample is reported
        """
        self.assertEqual( [ number for number, _ in find_stray_clock_reads( '"""Written as %H:%M:%SZ"""' ) ], [] )

    def test_seconds_since_the_epoch_a_zone_given_and_a_comment_are_not( self ):
        """
        Verify that safe time calls and comments are ignored by find_stray_clock_reads.

        Checks epoch timestamps, zone-aware conversions, and commented-out calls.

        Ensures:
            - find_stray_clock_reads returns an empty list for the sample source.

        Raises:
            - AssertionError when find_stray_clock_reads reports any stray clock read.
        """
        source = "\n".join( [ "now = time.time()",
                              "local = get_now( zone, seconds )",
                              "local = last.astimezone( self.zone )",
                              "# datetime.now() was here",
                              "moment = read_seconds( text, zone )",
                              "\"\"\"A time with an offset, or a Z, is read as UTC.\"\"\"",
                              "clock  = get_now( zone ).strftime( \"%H:%M:%S %Z\" )",
                              "name   = \"app timezone\"; zone = ZoneInfo( name )",
                              "raise ValueError( \"UTC is no zone of the kernel\" )",
                              "text   = format_time( seconds, zone )" ] )
        self.assertEqual( find_stray_clock_reads( source ), [] )

    def test_no_file_of_the_package_reads_a_clock_by_itself( self ):
        """
        Verify that no package module outside tests or kernel_clock reads a clock directly.

        Scans every Python file under uhw_kernel with find_stray_clock_reads, skipping the tests tree, kernel_clock.py and the shim.
        The shim is a process of its own and imports nothing of the kernel, so it makes the time itself. The exemption is the file, not the pattern.

        Ensures:
            - The assertion passes when no stray clock reads are found.

        Raises:
            - AssertionError when any scanned file contains a stray clock read.
        """
        package = get_package_root()
        strays  = {}
        for path in sorted( package.rglob( "*.py" ) ):
            relative = path.relative_to( package )
            if relative.parts[ 0 ] == "tests" or relative.name == "kernel_clock.py" or relative.as_posix() == SHIM_FILE: continue
            found = find_stray_clock_reads( path.read_text( encoding="utf-8" ) )
            if found: strays[ str( relative ) ] = found
        self.assertEqual( strays, {} )


if __name__ == "__main__":
    unittest.main()
