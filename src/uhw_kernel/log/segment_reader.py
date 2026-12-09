"""
The newest-first reader of a persona's log segments, for rebuilding the inbox ledger.

Standard library only. It lives apart from `watch`, which holds the tail and the three views.
"""

import json


def read_records_newest_first( directory ):
    """
    Yield complete JSON object records, newest segment and newest line first.

    Requires:
        - directory is a Path holding *.jsonl segments

    Ensures:
        - segments are read lazily, one at a time, as the caller consumes records
        - a caller that stops early reads no further segments
        - a partial last line without a trailing newline is skipped
        - a complete line that does not parse as a JSON object is skipped
        - a missing directory or one with no segments yields nothing

    Raises:
        - nothing
    """
    for segment in sorted( directory.glob( "*.jsonl" ), reverse=True ):
        with segment.open() as handle: lines = [ line for line in handle.readlines() if line.endswith( "\n" ) ]
        for line in reversed( lines ):
            try:    record = json.loads( line )
            except ValueError: continue                       # a complete line that does not parse is skipped, as `read_last_sequence` skips it
            if isinstance( record, dict ): yield record
