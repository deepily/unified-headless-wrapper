"""
Kernel clock utilities using the application's configured timezone.

Every time the kernel reads, writes, or shows uses the `app timezone` setting.
This setting comes from `lupin-app.ini` as an IANA zone name like `America/New_York`.
It follows summer time and has no default in code.
UTC is only read. A time another program stamped with `Z`, or an old log line, is taken as its instant. It is then shown as local time.
The kernel stores instants as seconds since the epoch.
At relocation, `cosa.config.app_timezone.get_app_timezone` and `cosa.utils.util` replace this module.
"""
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from uhw_kernel.kernel_errors import KernelError

ZONE_SETTING = "app timezone"
STRAY_READS  = ( r"datetime\.now\(", r"\.utcnow\(", r"\.astimezone\(\s*\)", r"\.fromisoformat\(", r"\btime\.localtime\(", r"\btime\.gmtime\(", r"\btime\.strftime\(", r"\btime\.ctime\(", r"\btime\.asctime\(",
                 r"\.fromtimestamp\(", r"\.utcfromtimestamp\(", r"\btimezone\.utc\b", r"\bdatetime\.UTC\b",
                 r"\bimport\b.*\bUTC\b", r"[(,=]\s*UTC\s*($|[),])",                                            # `from datetime import UTC`, `UTC` handed on as a zone
                 r"(?i)ZoneInfo\(\s*(key\s*=\s*)?[\"'](Etc/)?(UTC|GMT|Zulu)[\"']", r"\btimezone\(\s*timedelta",
                 r"%[A-Za-z][\"']?\s*(\+\s*)?[\"']?Z[\"']", r"isoformat\(.*\+\s*[\"']Z[\"']", r"[\"']\+00:00[\"']", r"\{[^}]*:%[^}]*\}Z" )


def get_zone( pairs ):
    """
    Requires:
        - pairs is the mapping of settings in force

    Ensures:
        - returns the application's ZoneInfo

    Raises:
        - KernelError `internal_error` when the setting is absent, blank or no IANA zone, as the kernel's start raises for a
          missing `app timezone`; the kernel has no zone of its own to fall back on
    """
    name = pairs.get( ZONE_SETTING )
    if not isinstance( name, str ) or not name.strip(): raise KernelError( "internal_error", f"The setting `{ZONE_SETTING}` is not in force, so no persona can start." )
    try:
        return ZoneInfo( name.strip() )
    except ( ZoneInfoNotFoundError, ValueError ):
        raise KernelError( "internal_error", f"The setting `{ZONE_SETTING}` names no zone: {name!r}" ) from None


def get_now( zone, seconds=None ):
    """
    Requires:
        - zone is the application's ZoneInfo; seconds is None or seconds since the epoch

    Ensures:
        - returns the present time, or the instant `seconds`, as a datetime in the application's zone; never the host's zone
    """
    return datetime.fromtimestamp( time.time() if seconds is None else seconds, zone )


def read_seconds( text, zone ):
    """
    Requires:
        - text is an ISO 8601 time; zone is the application's ZoneInfo

    Ensures:
        - returns seconds since the epoch. A time with an offset, or a `Z`, is that instant. A time with no offset is local
          time in the application's zone, never UTC; in the hour that summer time repeats it is the earlier of the two

    Raises:
        - ValueError when text is no ISO 8601 time
    """
    if not isinstance( text, str ) or not text.strip(): raise ValueError( "a time is a text that is not empty" )
    moment = datetime.fromisoformat( text.strip().replace( "Z", "+00:00" ) )
    if moment.tzinfo is None: moment = moment.replace( tzinfo=zone, fold=0 )
    return moment.timestamp()


def read_moment( text, zone ):
    """
    Requires:
        - as read_seconds

    Ensures:
        - returns the time `read_seconds` reads, as an aware datetime in the application's zone

    Raises:
        - ValueError when text is no ISO 8601 time
    """
    return get_now( zone, read_seconds( text, zone ) )


def format_time( seconds, zone ):
    """
    Requires:
        - seconds is seconds since the epoch; zone is the application's ZoneInfo

    Ensures:
        - returns the instant as local time in the application's zone with its offset, to the second (`2026-11-06T13:03:05-05:00`)
    """
    return get_now( zone, seconds ).isoformat( timespec="seconds" )


def format_precise_time( seconds, zone ):
    """
    Return an instant as local time in the application's zone, to the microsecond.

    Requires:
        - seconds is seconds since the epoch; zone is the application's ZoneInfo

    Ensures:
        - returns RFC 3339 local time with its offset and six fractional digits (`2026-12-06T21:05:26.123456-05:00`)
        - the offset tells apart the two instants of the hour that summer time repeats

    Raises:
        - nothing
    """
    return get_now( zone, seconds ).isoformat( timespec="microseconds" )


def find_stray_clock_reads( source ):
    """
    Requires:
        - source is the text of one Python file of the kernel other than this module

    Ensures:
        - returns ( line number, line ) for every line that reads the host's clock as a time of day, takes the host's zone, or reads
          a written time by itself; an empty list for a file that keeps to this module. `time.time()` is no stray read
        - a time of day made from seconds by hand, even with a zone given, is a stray read: it goes through get_now
        - any explicit UTC read or write is a stray read: `timezone.utc`, `datetime.UTC`, `UTC` imported or handed on as a zone,
          `utcfromtimestamp`, `timezone( timedelta … )`, `ZoneInfo` of UTC, GMT, Zulu or Etc/UTC in any case or by `key=`,
          `"+00:00"`, and a time format, `isoformat` or f-string field whose text ends in a literal `Z`

    Raises:
        - nothing
    """
    return [ ( number, line.strip() ) for number, line in enumerate( source.splitlines(), 1 )
             if not line.lstrip().startswith( "#" ) and any( re.search( pattern, line ) for pattern in STRAY_READS ) ]
