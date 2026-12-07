"""
Read-only tail of a persona's log through the mapper for `lupin persona watch`.

Requires no credential and uses no terminal library.
"""

import http.client
import json
import os
import re
import socket
import sys
import time
from pathlib import Path

from uhw_kernel.log.mapper import map_record, is_visible

COLOUR      = { "info": "\033[2m", "notice": "\033[33m", "alert": "\033[1;31m" }
CLOCK_SHAPE = re.compile( r"^\d{4}-\d{2}-\d{2}T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:\d{2})$" )
UTC_MARK    = "Z"                     # after the clock of a line written before 2026-12-06, so nobody takes it for local time


def cut_clock( timestamp ):
    """
    Return the clock the watch prints for one line of a log (row 268).

    Requires:
        - timestamp is the line's `timestamp` (the mapper's `ts`), as the log holds it

    Ensures:
        - a line written with an offset (every line since the log spec's local-time ruling) gives its own hour, minute
          and second: the local time the kernel wrote, whatever zone the watcher's shell is in
        - a line written with `Z` (before that ruling) gives its clock as written, followed by `Z`: it is not converted
        - anything else gives the eleventh to the nineteenth characters of its text, as the watch did before
        - reads no clock, setting, file or environment

    Raises:
        - nothing
    """
    found = CLOCK_SHAPE.match( timestamp ) if isinstance( timestamp, str ) else None
    if found is None: return str( timestamp )[ 11:19 ]
    return found.group( 1 ) + ( UTC_MARK if found.group( 2 ) == "Z" else "" )


class UnixConnection( http.client.HTTPConnection ):
    """An HTTP connection over a Unix socket."""

    def __init__( self, path ):
        """
        Requires:
            - path is the filesystem path of a Unix socket
        """
        super().__init__( "kernel" )
        self.path = path

    def connect( self ):
        """
        Raises:
            - OSError if the socket cannot be reached
        """
        self.sock = socket.socket( socket.AF_UNIX )
        self.sock.connect( self.path )


def get_log_directory( persona_id, socket_path ):
    """
    Requires:
        - persona_id is a non-empty string
        - socket_path is the kernel's Unix socket

    Ensures:
        - returns the Path named by "log_dir" in GET /personas/{persona_id}

    Raises:
        - OSError if the socket cannot be reached
        - KeyError if the answer has no "log_dir"
    """
    connection = UnixConnection( socket_path )
    try:
        connection.request( "GET", f"/personas/{persona_id}" )
        return Path( json.load( connection.getresponse() )[ "log_dir" ] )
    finally:
        connection.close()


def read_records( directory, poll_seconds=0.25, follow=True ):
    """
    Yield every record, oldest segment first; hop when a newer segment appears.

    Requires:
        - directory is a Path holding *.jsonl segments

    Ensures:
        - yields each complete line once, in lexical order of segment names
        - a partial last line is left for the writer to finish
        - with follow False, returns when the segments are read; with follow True, waits for more
    """
    done = set()
    while True:
        segments = sorted( path for path in directory.glob( "*.jsonl" ) if path not in done )
        if not segments:
            if not follow: return
            time.sleep( poll_seconds ); continue
        current = segments[ 0 ]
        with current.open() as handle:
            while True:
                line = handle.readline()
                if line.endswith( "\n" ): yield json.loads( line ); continue
                newer = any( path > current for path in directory.glob( "*.jsonl" ) )
                if newer or not follow: break
                handle.seek( handle.tell() - len( line ) ); time.sleep( poll_seconds )
        done.add( current )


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


def render( block, colour ):
    """
    Return one display row of a block, with the clock its line carries.

    Requires:
        - block is a block built by map_record; a kernel block has a "level"

    Ensures:
        - returns one display row; coloured by level when colour is True
        - the clock is cut from block["ts"] as written: a line with an offset shows its own local time, and an old
          line written with `Z` shows its clock followed by `Z`, not converted (row 268)
        - a ts that is no ISO 8601 time shows the text at 11 to 19 instead, and the view goes on

    Raises:
        - nothing
    """
    clock = cut_clock( block[ "ts" ] )
    if block[ "kind" ] == "kernel":
        row = f"{clock} │ {block[ 'name' ]:<18} {block[ 'text' ]}"
        return f"{COLOUR[ block[ 'level' ] ]}{row}\033[0m" if colour else row
    mark = { "tool_call": "▸", "tool_result": "◂" }.get( block[ "kind" ], "you:" if block[ "role" ] == "user" else "said:" )
    return f"{clock} {mark} {block.get( 'name' ) or ''} {block[ 'text' ]}".replace( "  ", " " )


def watch( directory, view="work", follow=True, out=sys.stdout ):
    """
    Print the log of one persona through the mapper and the view.

    Requires:
        - directory is a Path of segments
        - view is "conversation", "work" or "everything"

    Ensures:
        - one row for each visible block; consecutive engine.stderr blocks fold into one
          "stderr × N" row, shown in the everything view only
    """
    call_names, stderr_count, colour = {}, 0, out.isatty()

    def flush():
        """
        Print the pending stderr count in everything view and reset the counter.

        Ensures:
            - A summary line with `stderr_count` is written to `out` when `stderr_count` is non-zero and `view` is `"everything"`.
            - `stderr_count` is reset to `0`.

        Raises:
            - nothing
        """
        nonlocal stderr_count
        if stderr_count and view == "everything": print( f"         │ stderr × {stderr_count}", file=out )
        stderr_count = 0

    for record in read_records( directory, follow=follow ):
        block = map_record( record, call_names )
        if block is None or not is_visible( block, view ): continue
        if block.get( "name" ) == "engine.stderr": stderr_count += 1; continue
        flush(); print( render( block, colour ), file=out, flush=True )
    flush()


def main( arguments ):
    """
    Requires:
        - arguments is [ persona_id ] or [ persona_id, view ]
    """
    socket_path = os.environ.get( "LUPIN_KERNEL_SOCKET", os.path.expanduser( "~/.lupin/kernel/kernel.sock" ) )
    watch( get_log_directory( arguments[ 0 ], socket_path ), view=arguments[ 1 ] if len( arguments ) > 1 else "work" )


if __name__ == "__main__":
    main( sys.argv[ 1: ] )
