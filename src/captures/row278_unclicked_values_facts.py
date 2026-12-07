#!/usr/bin/env python3
"""Row 278 of "Outstanding actions": the facts under the seven values the row 277 amendments set without a click.

Zero tokens. Reads this checkout's build, lupin's settings file and the kernel's home on this host; starts no
kernel and writes nothing but its own output file.

    python3 src/captures/row278_unclicked_values_facts.py     # prints, and writes src/captures/out/row278-...txt
"""
import json
import os
import re
import socket
import time
from pathlib import Path

HERE         = Path( __file__ ).resolve().parent
BUILD        = HERE.parent / "uhw_kernel"
LUPIN_INI    = Path( "/mnt/lupin-data/lupin/src/conf/lupin-app.ini" )
KERNEL_HOME  = Path.home() / ".lupin" / "kernel"
SETTINGS     = ( "kernel stop drain seconds", "kernel stop grace seconds", "kernel log retain minutes", "kernel job memento verify enabled" )


def list_matching_lines( path, pattern ):
    """Returns `name:line: text` for each line of the file that matches the pattern."""
    if not path.is_file(): return [ f"{path.name}: absent" ]
    found = [ f"{path.name}:{n}: {line.strip()[ :150 ]}" for n, line in enumerate( path.read_text( errors="replace" ).splitlines(), 1 ) if re.search( pattern, line ) ]
    return found or [ f"{path.name}: no line matches {pattern!r}" ]


def get_newest_file_time( folder ):
    """Returns the newest modification time of any file at any depth in the folder, or None when it holds no file."""
    times = [ os.path.getmtime( os.path.join( root, name ) ) for root, _, names in os.walk( folder ) for name in names ]
    return max( times ) if times else None


def describe_persona_folders():
    """Returns lines counting the folders under the kernel's `personas/` that no registry row names."""
    registry = KERNEL_HOME / "registry.json"
    personas = KERNEL_HOME / "personas"
    if not registry.is_file() or not personas.is_dir(): return [ f"{KERNEL_HOME}: no registry.json or no personas/" ]
    rows    = json.loads( registry.read_text() ).get( "rows", {} )
    named   = set( rows ) if isinstance( rows, dict ) else { row.get( "persona_id" ) for row in rows }
    folders = sorted( entry.name for entry in personas.iterdir() if entry.is_dir() )
    unnamed = [ name for name in folders if name not in named ]
    lines   = [ f"registry rows: {len( named )} · folders under personas/: {len( folders )} · folders no row names: {len( unnamed )}" ]
    now     = time.time()
    ages, empty, without_segment = [], 0, 0
    for name in unnamed:
        newest = get_newest_file_time( personas / name )
        if newest is None: empty += 1; continue
        ages.append( ( now - newest ) / 86400 )
        if not list( ( personas / name ).rglob( "*.jsonl" ) ): without_segment += 1
    if ages: lines.append( f"of those: newest file between {min( ages ):.1f} and {max( ages ):.1f} days old · holding no file at all: {empty} · holding files but no segment: {without_segment}" )
    else:    lines.append( f"of those: holding no file at all: {empty}" )
    lines.append( f"other entries beside registry.json: {sorted( entry.name for entry in KERNEL_HOME.iterdir() )}" )
    return lines


def main():
    out = [ "# row 278: the facts under the seven values the row 277 amendments set without a click",
            f"host: {socket.gethostname()} · {time.strftime( '%Y-%m-%d %H:%M:%S %Z' )}", "" ]
    out += [ "## the unit template" ] + list_matching_lines( BUILD / "lupin-kernel.service", r"TimeoutStopSec|WatchdogSec|Restart|ExecStopPost" ) + [ "" ]
    out += [ "## what the build reads of the previous run, and the reasons it writes in kernel.stopping" ]
    out += list_matching_lines( BUILD / "kernel_service.py", r"def read_previous_run|Return the newest kernel\.stopping|kernel\.started|reasons\.append|`kernel\.stopping` \(" ) + [ "" ]
    out += [ "## a forced run of a job that is already running, as built" ]
    out += list_matching_lines( BUILD / "jobs.py", r"job\.skipped" ) + list_matching_lines( BUILD / "api.py", r"jobs" ) + list_matching_lines( BUILD / "control_api.py", r"jobs|state_conflict" ) + [ "" ]
    out += [ "## lupin's settings" ] + list_matching_lines( LUPIN_INI, "^(" + "|".join( SETTINGS ) + r")\s*=" ) + [ "" ]
    out += [ f"## the kernel's home on this host ({KERNEL_HOME})" ] + describe_persona_folders()
    text = "\n".join( out ) + "\n"
    print( text, end="" )
    target = HERE / "out" / f"row278-unclicked-values-facts-{socket.gethostname()}-{time.strftime( '%Y%m%d' )}.txt"
    target.write_text( text )
    print( f"\nwritten: {target}" )


if __name__ == "__main__":
    main()
