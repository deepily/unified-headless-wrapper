#!/usr/bin/env python3
"""
Trust gate, trust-gate row 76: how long the build's reader takes on the longest line the kernel passes it. Zero tokens.

    <the builder's clone>/.venv/bin/python src/captures/tg_row76_reader_time_at_the_cap.py --build <the builder's clone> [--file]

The kernel refuses a command line longer than `kernel gate command line maximum bytes` (65,536) before any reader sees
it. This script builds lines of exactly that length in shapes chosen to be slow for a parser (deep nesting, unclosed
quotes, long chains, many substitutions, bytes that are no shell), times `read_acts` on each, three runs, and prints the
slowest run of each and what the reader gave. The reader's ruled bound is 250 ms a line (the act parser's spec, its
amendment of 2026-12-15, the nine questions). Exit 0 when every shape is read within the bound, 1 when one is not.
"""
import argparse, datetime, os, socket, subprocess, sys, time

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
CAP      = 65536
BOUND    = 0.250


def fill( unit, tail="" ):
    """Repeat `unit` to the cap exactly, ending with `tail`, padded with blanks."""
    count = ( CAP - len( tail ) ) // len( unit )
    text  = unit * count + tail
    return text + " " * ( CAP - len( text ) )


SHAPES = [
    ( "one command with many words",              fill( "a " ) ),
    ( "many commands joined by ;",                fill( "ls; " ) ),
    ( "many commands joined by &&",               fill( "ls && ", "ls" ) ),
    ( "a long pipe",                              fill( "cat | ", "cat" ) ),
    ( "substitutions side by side",               fill( "echo $(id) " ) ),
    ( "substitutions nested, never closed",       fill( "$(" ) ),
    ( "substitutions nested and closed",          "echo " + "$(" * 16000 + "id" + ")" * 16000 ),
    ( "parentheses nested, never closed",         fill( "(" ) ),
    ( "arithmetic nested, never closed",          fill( "((" ) ),
    ( "braces nested, never closed",              fill( "{ " ) ),
    ( "one double quote, never closed",           '"' + "a" * ( CAP - 1 ) ),
    ( "backticks, never paired",                  fill( "`" ) ),
    ( "many redirections",                        fill( "> f " ) ),
    ( "many assignments",                         fill( "x=1 " ) ),
    ( "a here-document, never ended",             "cat <<EOF\n" + "a\n" * ( ( CAP - 10 ) // 2 ) ),
    ( "if without fi, repeated",                  fill( "if true; then " ) ),
    ( "backslashes",                              fill( "\\" ) ),
    ( "bytes that are no shell",                  fill( "\x01\x7f\u00e9" ) ),
    ( "variables side by side, no blank",         fill( "$A/$B" ) ),
]


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build", required=True ); parser.add_argument( "--file", action="store_true" )
    arguments = parser.parse_args()
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    from uhw_trust_gate import plain_reader
    commit = subprocess.run( [ "git", "-C", arguments.build, "log", "-1", "--format=%h", "--", "src/uhw_trust_gate", ":(exclude)src/uhw_trust_gate/BUILD.md" ], capture_output=True, text=True ).stdout.strip()
    lines  = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    out( f"Trust gate, trust-gate row 76: the reader's time on lines at the kernel's cap of {CAP} bytes. Host {socket.gethostname()}, {stamp}; the build's reader at {commit}; the bound is {BOUND * 1000:.0f} ms" )
    out()
    slow = 0
    for name, line in SHAPES:
        line  = line[ :CAP ]
        worst = 0.0
        for _ in range( 3 ):
            began = time.perf_counter()
            try: acts = plain_reader.read_acts( line, "/w/own", "/home/persona" ); gave = f"{len( acts )} act(s)" + ( f", the first opaque: {acts[ 0 ].opaque}" if acts and acts[ 0 ].opaque else "" )
            except Exception as error: gave = f"RAISED {type( error ).__name__}"
            worst = max( worst, time.perf_counter() - began )
        slow += worst > BOUND
        out( f"    {worst * 1000:9.1f} ms  {'OVER' if worst > BOUND else 'ok  '}  {len( line.encode() ):6} bytes  {name}: {gave[ :110 ]}" )
    out()
    out( f"over the bound: {slow} of {len( SHAPES )}" )
    out( "exit " + ( "0: every shape is read within the bound" if not slow else "1: a shape is read slower than the bound" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row76-reader-time-at-the-cap-{commit}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if slow else 0 )


if __name__ == "__main__":
    main()
