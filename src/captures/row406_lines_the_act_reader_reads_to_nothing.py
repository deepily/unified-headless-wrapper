#!/usr/bin/env python3
"""
Row 406 (2026-12-17): which command lines the trust gate's act reader reads to an empty list.

Zero tokens. Reads nothing but the trust gate's own package in this checkout; runs no command it prints.
Run from the repository's root with an interpreter that holds the reader's parsing library:

    /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/row406_lines_the_act_reader_reads_to_nothing.py

Prints one line for each case: the command line, then `EMPTY`, or each act's programs and its opaque reason.
"""
import os
import sys

sys.path.insert( 0, os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), "..", ) )

from uhw_trust_gate.plain_reader import read_acts

CASES = ( "", "   ", "# only a comment", "# a\n# b", "x=1", "x=1 y=2", "x=1; y=2", "{ }", "(( 1 ))", "> /tmp/out", ">> ~/.bashrc",
          ";", "()", "true", "# a\nls", "x=1 ls", "x=$(rm -rf /tmp/a)", "x=`id`", "f() { rm x; }", "! true" )


def describe_reading( line ):
    """Ensures: `EMPTY` for an empty list, else each act's programs and opaque reason; a reader that raises is named."""
    try: acts = read_acts( line, "/tmp", "/home/x" )
    except Exception as error: return f"RAISED {type( error ).__name__}: {error}"
    if acts == []: return "EMPTY"
    return "; ".join( f"programs={act.programs} opaque={act.opaque!r}" for act in acts )


if __name__ == "__main__":
    empty = 0
    for line in CASES:
        reading = describe_reading( line )
        empty += reading == "EMPTY"
        print( f"{line!r:28} -> {reading}" )
    print( f"{empty} of {len( CASES )} cases read to an empty list" )
