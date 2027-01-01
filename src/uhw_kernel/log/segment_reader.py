"""
The newest-first reader of a persona's log segments, for rebuilding the inbox ledger.

Standard library only. It lives apart from `watch`, which holds the tail and the three views.
"""

import json


def read_records_newest_first( directory, opened=None ):
    """
    Yield complete JSON object records, newest segment and newest line first.

    Requires:
        - directory is a Path holding *.jsonl segments
        - opened, when given, takes the path of each segment before it is read

    Ensures:
        - segments are read lazily, one at a time, as the caller consumes records
        - a caller that stops early reads no further segments
        - a partial last line without a trailing newline is skipped, even where it ends inside a multi-byte character
        - a complete line that does not decode as UTF-8, or does not parse as a JSON object, is skipped
        - a missing directory or one with no segments yields nothing

    Raises:
        - nothing
    """
    for segment in sorted( directory.glob( "*.jsonl" ), reverse=True ):
        if opened is not None: opened( segment )
        with segment.open( "rb" ) as handle: lines = [ line for line in handle.readlines() if line.endswith( b"\n" ) ]       # bytes: a last line cut inside a character is dropped before any decode
        for line in reversed( lines ):
            try:    record = json.loads( line.decode( "utf-8" ) )
            except ValueError: continue                       # a complete line that does not decode or parse is skipped (`UnicodeDecodeError` is a `ValueError`)
            if isinstance( record, dict ): yield record
