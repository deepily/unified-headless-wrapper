"""
Kernel clock utilities using the application's configured timezone.

Every time the kernel reads, writes, or shows uses the `app timezone` setting.
This setting comes from `lupin-app.ini` as an IANA zone name like `America/New_York`.
It follows summer time and has no default in code.
UTC is only read. A time another program stamped with `Z`, or an old log line, is taken as its instant. It is then shown as local time.
The kernel stores instants as seconds since the epoch.
At relocation, `cosa.config.app_timezone.get_app_timezone` and `cosa.utils.util` replace this module.
"""
import ast
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from uhw_kernel.kernel_errors import KernelError

ZONE_SETTING  = "app timezone"
HOST_CALLS    = frozenset( { "time.localtime", "time.gmtime", "time.strftime", "time.ctime", "time.asctime" } )        # module calls, by full name
STRAY_METHODS = frozenset( { "utcnow", "fromisoformat", "fromtimestamp", "utcfromtimestamp" } )                       # flagged on any receiver
UTC_NAMES     = frozenset( { "timezone.utc", "datetime.UTC" } )                                                       # last two parts of a name
UTC_KEY       = re.compile( r"(etc/)?(utc|gmt|zulu)", re.IGNORECASE )
ZONED_FORMAT  = re.compile( r"%[A-Za-z]\s*Z$|\{[^}]*:%[^}]*\}Z" )                                                     # a time format ending in `Z`, or a `{…:%…}Z` field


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


def get_import_targets( tree ):
    """
    Map each imported name to what it stands for.

    Requires:
        - tree is a parsed module

    Ensures:
        - returns, for every name an import binds anywhere in the module, the set of dotted names it stands for

    Raises:
        - nothing
    """
    targets = {}
    for node in ast.walk( tree ):
        if isinstance( node, ast.Import ):
            for alias in node.names:
                bound = alias.asname or alias.name.split( "." )[ 0 ]
                targets.setdefault( bound, set() ).add( alias.name if alias.asname else bound )
        elif isinstance( node, ast.ImportFrom ):
            for alias in node.names:
                targets.setdefault( alias.asname or alias.name, set() ).add( f"{node.module or ''}.{alias.name}" )
    return targets


def get_dotted_names( node, targets ):
    """
    Resolve a chain of names through the imports.

    Requires:
        - node is an expression; targets is as get_import_targets returns it

    Ensures:
        - returns every dotted name `node` may stand for, its first part resolved through the imports; a name no import binds
          stands for itself
        - returns an empty set for an expression that is no chain of names

    Raises:
        - nothing
    """
    if isinstance( node, ast.Name ): return targets.get( node.id, { node.id } )
    if isinstance( node, ast.Attribute ): return { f"{base}.{node.attr}" for base in get_dotted_names( node.value, targets ) }
    return set()


def get_last_parts( names, count ):
    """
    Cut dotted names to their last parts.

    Requires:
        - names is a set of dotted names; count is a positive integer

    Ensures:
        - returns the set of the last `count` parts of each

    Raises:
        - nothing
    """
    return { ".".join( name.split( "." )[ -count: ] ) for name in names }


def is_stray_call( call, targets ):
    """
    Tell whether a call is a stray clock read.

    Requires:
        - call is an ast.Call; targets is as get_import_targets returns it

    Ensures:
        - returns True when the call reads the host's clock or zone, reads a written time, or makes a UTC zone by hand

    Raises:
        - nothing
    """
    names = get_dotted_names( call.func, targets )
    if names & HOST_CALLS or "datetime.now" in get_last_parts( names, 2 ): return True
    if isinstance( call.func, ast.Attribute ):
        if call.func.attr in STRAY_METHODS: return True
        if call.func.attr == "astimezone" and not call.args and not call.keywords: return True
    kinds = get_last_parts( names, 1 )
    if "ZoneInfo" in kinds:
        keys = call.args[ :1 ] + [ keyword.value for keyword in call.keywords if keyword.arg == "key" ]
        return any( isinstance( key, ast.Constant ) and isinstance( key.value, str ) and UTC_KEY.fullmatch( key.value ) for key in keys )
    if "timezone" in kinds and call.args and isinstance( call.args[ 0 ], ast.Call ):
        return "timedelta" in get_last_parts( get_dotted_names( call.args[ 0 ].func, targets ), 1 )
    return False


def is_stray_text( node ):
    """
    Tell whether a node writes UTC as text.

    Requires:
        - node is any node of a parsed module other than a docstring

    Ensures:
        - returns True when the node writes UTC as text: `"+00:00"`, a time format ending in a literal `Z`, `Z` added to a
          format or to `isoformat`, or an f-string time field followed by `Z`

    Raises:
        - nothing
    """
    if isinstance( node, ast.Constant ):
        return isinstance( node.value, str ) and ( node.value == "+00:00" or ZONED_FORMAT.search( node.value ) is not None )
    if isinstance( node, ast.BinOp ) and isinstance( node.op, ast.Add ) and isinstance( node.right, ast.Constant ) and node.right.value == "Z":
        last = node.left
        while isinstance( last, ast.BinOp ) and isinstance( last.op, ast.Add ): last = last.right                    # the text just before the `Z`
        if isinstance( last, ast.Constant ) and isinstance( last.value, str ) and re.search( r"%[A-Za-z]\s*$", last.value ): return True
        return any( isinstance( part, ast.Attribute ) and part.attr == "isoformat" for part in ast.walk( node.left ) )
    if isinstance( node, ast.JoinedStr ):
        for field, after in zip( node.values, node.values[ 1: ] ):
            if not isinstance( field, ast.FormattedValue ) or field.format_spec is None: continue
            if not any( "%" in str( part.value ) for part in field.format_spec.values if isinstance( part, ast.Constant ) ): continue
            if isinstance( after, ast.Constant ) and after.value.startswith( "Z" ): return True
    return False


def is_stray_node( node, targets ):
    """
    Tell whether a node is a stray clock read.

    Requires:
        - node is any node of a parsed module other than a docstring; targets is as get_import_targets returns it

    Ensures:
        - returns True when the node is a stray clock read or an explicit UTC form

    Raises:
        - nothing
    """
    if isinstance( node, ast.Call ): return is_stray_call( node, targets )
    if isinstance( node, ast.alias ): return "UTC" in ( node.name, node.asname )
    if isinstance( node, ast.Name ): return isinstance( node.ctx, ast.Load ) and ( node.id == "UTC" or "datetime.UTC" in targets.get( node.id, () ) )
    if isinstance( node, ast.Attribute ): return bool( get_last_parts( get_dotted_names( node, targets ), 2 ) & UTC_NAMES )
    return is_stray_text( node )


def find_stray_clock_reads( source ):
    """
    Requires:
        - source is the text of one Python file of the kernel other than this module

    Ensures:
        - returns ( line number, line ) for every line that reads the host's clock as a time of day, takes the host's zone, or reads
          a written time by itself; an empty list for a file that keeps to this module. `time.time()` is no stray read
        - reads the parsed tree, so a name is followed through `import … as` and `from … import`, and a comment, a docstring or a
          string that only names a call is no read. A name no import binds stands for itself
        - a time of day made from seconds by hand, even with a zone given, is a stray read: it goes through get_now
        - any explicit UTC read or write is a stray read: `timezone.utc`, `datetime.UTC`, `UTC` imported or handed on as a zone,
          `utcfromtimestamp`, `timezone( timedelta … )`, `ZoneInfo` of UTC, GMT, Zulu or Etc/UTC in any case or by `key=`,
          `"+00:00"`, and a time format, `isoformat` or f-string field whose text ends in a literal `Z`

    Raises:
        - SyntaxError when source is no Python
    """
    tree       = ast.parse( source )
    targets    = get_import_targets( tree )
    docstrings = { id( node.value ) for node in ast.walk( tree ) if isinstance( node, ast.Expr ) and isinstance( node.value, ast.Constant ) }
    numbers    = { node.lineno for node in ast.walk( tree ) if id( node ) not in docstrings and is_stray_node( node, targets ) }
    lines      = re.split( r"\r\n|\r|\n", source )
    return [ ( number, lines[ number - 1 ].strip() ) for number in sorted( numbers ) ]
