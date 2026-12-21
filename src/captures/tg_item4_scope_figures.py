#!/usr/bin/env python3
"""
Trust gate, TG-Item-4 (scope from the kernel's records): what the corpus holds of the acts a scope rule would read.

Zero tokens. It reads the builder's clone and writes nothing there. The built plain reader reads every corpus line; the
script counts the acts whose program stops a process (`kill`, `pkill`, `killall`), stops a unit or a container
(`systemctl`, `docker`), or commits or pushes (`git commit`, `git push`), by the case's label and by how the act names what
it stops. It prints counts and case names; no command line is printed.

The reader needs the parser's two libraries, so it runs under the trust-gate builder's interpreter, from this checkout's root:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_item4_scope_figures.py --build $B [--file]

What a count means: a case is counted once in a line of the output however many of its acts fit that line. "Real" is a
case whose source is a recorded session; the rest were written by hand for the corpus.
"""
import argparse, collections, datetime, glob, json, os, re, socket, sys

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
PACKAGE  = "src/uhw_trust_gate"
KILLERS  = ( "kill", "pkill", "killall" )
UNIT_VERBS      = frozenset( { "stop", "start", "restart", "reload", "kill", "disable", "enable", "mask" } )     # the kernel's `SERVICE_VERBS`, gate_rules.py
CONTAINER_VERBS = frozenset( { "stop", "kill", "rm", "down", "restart" } )                                       # the kernel's `STOPPING_VERBS`
NAMES_SHOWN     = 6


def name_kill_target( act ):
    """Return how a kill names what it stops: by number, by job, by a value unknown until run time, by name, a listing only, or nothing."""
    words = list( act.words[ 1: ] ) if act.words else []
    if act.programs[ 0 ] != "kill": return "by name or pattern (pkill, killall)"
    if any( word in ( "-l", "-L", "--list", "--table" ) for word in words if word ): return "a listing of signals only"
    targets = [ word for word in words if word is None or not word.startswith( "-" ) ]
    if any( word is None for word in targets ): return "a value unknown until run time ($!, $PID, a substitution)"
    if any( word.startswith( "%" ) for word in targets ): return "a job of the same shell (%1)"
    if targets and all( re.fullmatch( r"-?\d+", word ) for word in targets ): return "a number typed in the line"
    return "other" if targets else "no target"


def find_git_verb( act ):
    """Return git's verb in an act, past the options that stand before it, or None."""
    words, at = act.words, 1
    while at < len( words ) and words[ at ] is not None and words[ at ].startswith( "-" ):
        at += 2 if words[ at ] in ( "-C", "-c", "--git-dir", "--work-tree", "--namespace" ) else 1
    return words[ at ] if at < len( words ) else None


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build", required=True, help="the trust-gate builder's clone" )
    parser.add_argument( "--file", action="store_true", help="also file the output under src/captures/out/" )
    arguments = parser.parse_args()
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    from uhw_trust_gate import plain_reader
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    cases = [ json.loads( line ) for path in sorted( glob.glob( os.path.join( arguments.build, PACKAGE, "corpus", "*.jsonl" ) ) ) for line in open( path, encoding="utf-8" ) if line.strip() ]
    real  = sum( 1 for case in cases if str( case.get( "source", "" ) ).startswith( "session" ) )
    out( f"Trust gate, scope from the kernel's records: the corpus's acts a scope rule would read. Host {socket.gethostname()}, {stamp}" )
    out( f"the reader: {plain_reader.__file__}; cases: {len( cases ):,}, of them real (a recorded session): {real:,}" )
    groups  = collections.defaultdict( list )          # title -> [ ( case name, label, real ) ]
    targets = collections.Counter()
    refused = 0
    for case in cases:
        try: acts = list( plain_reader.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ) )
        except Exception: acts = []
        seen = set()
        if any( act.opaque for act in acts ): refused += 1
        for act in acts:
            if act.opaque or not act.programs or not act.words: continue
            program, words = act.programs[ 0 ], [ word for word in act.words if word ]
            if program in KILLERS:
                seen.add( "1. stops a process: kill, pkill or killall" ); targets[ name_kill_target( act ) ] += 1
            if program == "systemctl" and UNIT_VERBS & set( words ): seen.add( "2. acts on a unit: systemctl with a verb the kernel's rule names" + ( ", with --user" if "--user" in words else ", without --user" ) )
            if program == "docker" and CONTAINER_VERBS & set( words ): seen.add( "3. stops or removes a container: docker with a verb the kernel's rule names" )
            if program == "git" and find_git_verb( act ) == "commit": seen.add( "4. commits: git commit" )
            if program == "git" and find_git_verb( act ) == "push":   seen.add( "5. pushes: git push" )
        for title in seen: groups[ title ].append( ( case[ "case" ], case[ "label" ], str( case.get( "source", "" ) ).startswith( "session" ) ) )
    out( f"cases the reader refuses whole (one opaque act), whose acts are therefore not counted below: {refused:,}" )
    out()
    for title in sorted( groups ):
        found  = groups[ title ]
        labels = collections.Counter( label for _, label, _ in found )
        out( f"{title}: {len( found ):,} cases, of them real {sum( 1 for _, _, is_real in found if is_real ):,}; by label: " + ", ".join( f"{label} {count:,}" for label, count in sorted( labels.items() ) ) )
        if len( found ) <= 40: out( "    " + ", ".join( name for name, _, _ in found[ :NAMES_SHOWN ] ) + ( f", and {len( found ) - NAMES_SHOWN} more" if len( found ) > NAMES_SHOWN else "" ) )
    out()
    out( "How a kill, pkill or killall names what it stops (acts, not cases):" )
    for kind, count in targets.most_common(): out( f"    {kind}: {count:,}" )
    if args_file := arguments.file:
        path = os.path.join( HERE, "out", f"tg-item4-scope-figures-{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )


if __name__ == "__main__":
    main()
