"""
The clock `lupin persona watch` prints, and the line of a command lacking what it needs.

Row 268 of "Outstanding actions", copied from the console spec's amendment for that row (row 271). The standard library
only; nothing here reads a clock, a setting, a file or the environment.

  cut_clock            the time each line carries, cut from its text
  build_refusal_line   one line and the refusal's exit code
"""
import re

CLOCK_SHAPE  = re.compile( r"^\d{4}-\d{2}-\d{2}T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:\d{2})$" )
UTC_MARK     = "Z"                    # after the clock of a line written before 2026-12-06, so nobody takes it for local time
EXIT_REFUSED = 1                      # the command line's code for a refusal (`cli.py` takes it from here)
PROGRAM      = "lupin"


def cut_clock( timestamp ):
    """
    Return the clock the watch prints for one line of a log.

    Requires:
        - timestamp is the line's `timestamp` (the mapper's `ts`), as the log holds it

    Ensures:
        - a line written with an offset (every line since the log spec's local-time ruling) gives its own hour, minute
          and second: the local time the kernel wrote, whatever zone the watcher's shell is in
        - a line written with `Z` (before that ruling) gives its clock as written, followed by `Z`: it is not converted
        - anything else gives the eleventh to the nineteenth characters of its text, as the watch did before

    Raises:
        - nothing
    """
    found = CLOCK_SHAPE.match( timestamp ) if isinstance( timestamp, str ) else None
    if found is None: return str( timestamp )[ 11:19 ]
    return found.group( 1 ) + ( UTC_MARK if found.group( 2 ) == "Z" else "" )


def build_refusal_line( error ):
    """
    Return the line printed on standard error when a command lacks something it needs.

    Requires:
        - error is the exception that named what is missing

    Ensures:
        - returns ( line, exit code ): `lupin: <the error's own words>` on one line, and the refusal's code
        - an error with no words is named by its class, so the line is never empty after the colon

    Raises:
        - nothing
    """
    words = " ".join( str( error ).split() )
    return f"{PROGRAM}: {words or type( error ).__name__}", EXIT_REFUSED
