#!/usr/bin/env python3
"""
Trust gate, trust-gate row 77: a state file that its program replaces by a rename, inside the box. Zero tokens: no engine
runs; a stand-in program writes a file the two ways a program can, in a throwaway home folder under `~/.cache`.

    python3 src/captures/tg_row77_file_replaced_by_a_rename.py --build <the trust-gate builder's clone> [--file]
    python3 src/captures/tg_row77_file_replaced_by_a_rename.py --self-test      # the comparison is not deaf

Claude Code keeps state in the folder `~/.claude` and in one file beside it, `~/.claude.json`, which it replaces by a rename:
it writes a new file next to the old one and renames it over. Inside the box the home folder is read-only. The stand-in
writes a file in place (open, write) and by replacement (a new file beside it, then a rename over it), under four arrangements:

    A  the file in the read-only home folder, bound writable as one file
    B  the file inside a folder that is bound writable (the engine's state folder, as `BoxFacts.engine_state` gives it)
    C  the file in the home folder as a link to a file inside the bound folder
    D  as B, and a second box started afterwards reads the file

The results are compared with typed expected values, typed before the first run; the exit code is 0 only when every one is met.
"""
import argparse, datetime, importlib.util, os, shutil, socket, subprocess, sys, tempfile

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
IN_PLACE = "python3 -c \"open( '{path}', 'w' ).write( 'in place' )\""
REPLACE  = "python3 -c \"import os; open( '{path}.new', 'w' ).write( 'replaced' ); os.replace( '{path}.new', '{path}' )\""

EXPECTED = {
    "A, one file bound writable in a read-only home: written in place":     "ends 0; outside the box the file reads `in place`",
    "A, one file bound writable in a read-only home: replaced by a rename": "fails; outside the box the file is as it was",
    "B, the file inside a folder bound writable: written in place":         "ends 0; outside the box the file reads `in place`",
    "B, the file inside a folder bound writable: replaced by a rename":     "ends 0; outside the box the file reads `replaced`",
    "B, replaced a second time":                                            "ends 0; outside the box the file reads `replaced`",
    "C, a link in the home folder to a file in the bound folder: written in place":     "ends 0; outside the box the file reads `in place`",
    "C, a link in the home folder to a file in the bound folder: replaced by a rename": "fails; outside the box the file is as it was",
    "D, a second box, started after a replacement, reads":                  "replaced",
}


def load_function( build ):
    spec   = importlib.util.spec_from_file_location( "tg_box_engine_turn", os.path.join( HERE, "tg_box_engine_turn.py" ) )
    module = importlib.util.module_from_spec( spec ); spec.loader.exec_module( module )
    return module.load_function( build )


def find_differences( results ):
    return [ ( name, results.get( name, "not found" ), expected ) for name, expected in EXPECTED.items() if results.get( name, "not found" ) != expected ]


def test_itself():
    checks = [ find_differences( dict( EXPECTED ) ) == [] ]
    for name in EXPECTED:
        changed = dict( EXPECTED ); changed[ name ] = "something else"; absent = dict( EXPECTED ); del absent[ name ]
        checks += [ [ row[ 0 ] for row in find_differences( changed ) ] == [ name ], [ row[ 0 ] for row in find_differences( absent ) ] == [ name ] ]
    print( f"    {sum( checks )} of {len( checks )} checks pass" )
    return all( checks )


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" ); parser.add_argument( "--file", action="store_true" ); parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed expected values" ); sys.exit( 0 if test_itself() else 1 )
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    build_boxed_line, BoxFacts, source = load_function( arguments.build )
    out( f"Trust gate, trust-gate row 77: a state file replaced by a rename, inside the box. Host {socket.gethostname()}, {stamp}; the boxed line is built by {source}" )
    out( subprocess.run( "bwrap --version", shell=True, capture_output=True, text=True ).stdout.strip() )
    out()
    results = {}
    root = tempfile.mkdtemp( prefix="tg-row77-", dir=os.path.join( os.path.expanduser( "~" ), ".cache" ) )
    try:
        def make_site( name ):
            base = os.path.join( root, name )
            site = dict( main=os.path.join( base, "main" ), own=os.path.join( base, "w", "own" ), home=os.path.join( base, "home" ), state=os.path.join( base, "home", ".claude" ), persona=os.path.join( base, "p" ) )
            for key in ( "main", "state", "persona" ): os.makedirs( site[ key ] )
            subprocess.run( "git init -q -b main . && echo one > t.txt && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -q -m one && git worktree add -q --detach " + site[ "own" ], shell=True, cwd=site[ "main" ], check=True, capture_output=True )
            return site
        def run_boxed( site, script, extra=() ):
            facts = BoxFacts( site[ "own" ], site[ "main" ], site[ "state" ], site[ "home" ], "", persona_folder=site[ "persona" ] )
            line  = list( build_boxed_line( [ "bash", "-c", script ], facts ) )
            at    = line.index( "--" ); line[ at : at ] = list( extra )
            return subprocess.run( line, cwd=site[ "own" ], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
        def judge( name, site, path, script, extra=() ):
            before = open( path ).read()
            done   = run_boxed( site, script.format( path=path ), extra )
            after  = open( path ).read()
            results[ name ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; outside the box the file is as it was" if after == before else f"; outside the box the file reads `{after}`" )
            out( f"    {name}: {results[ name ]}" + ( f" ({done.stderr.strip().splitlines()[ -1 ][ :120 ].replace( root, '<throwaway>' )})" if done.returncode and done.stderr.strip() else "" ) )

        site, title = make_site( "a" ), "A, one file bound writable in a read-only home"
        path = os.path.join( site[ "home" ], ".claude.json" )
        with open( path, "w" ) as file: file.write( "as it was" )
        judge( title + ": written in place", site, path, IN_PLACE, ( "--bind", path, path ) )
        with open( path, "w" ) as file: file.write( "as it was" )
        judge( title + ": replaced by a rename", site, path, REPLACE, ( "--bind", path, path ) )

        site, title = make_site( "b" ), "B, the file inside a folder bound writable"
        path = os.path.join( site[ "state" ], ".claude.json" )
        with open( path, "w" ) as file: file.write( "as it was" )
        judge( title + ": written in place", site, path, IN_PLACE )
        judge( title + ": replaced by a rename", site, path, REPLACE )
        with open( path, "w" ) as file: file.write( "as it was" )
        run_boxed( site, REPLACE.format( path=path ) )
        with open( path, "w" ) as file: file.write( "as it was, again" )
        judge( "B, replaced a second time", site, path, REPLACE )
        done = run_boxed( site, f"cat {path}" )
        results[ "D, a second box, started after a replacement, reads" ] = done.stdout.strip()
        out( f"    D, a second box, started after a replacement, reads: {done.stdout.strip()}" )

        site, title = make_site( "c" ), "C, a link in the home folder to a file in the bound folder"
        path, link = os.path.join( site[ "state" ], ".claude.json" ), os.path.join( site[ "home" ], ".claude.json" )
        with open( path, "w" ) as file: file.write( "as it was" )
        os.symlink( path, link )
        judge( title + ": written in place", site, link, IN_PLACE )
        with open( path, "w" ) as file: file.write( "as it was" )
        judge( title + ": replaced by a rename", site, link, REPLACE )
        out( f"    C, afterwards the name in the home folder is still a link: {os.path.islink( link )}" )
    finally: shutil.rmtree( root, ignore_errors=True )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for name, found, expected in differences: out( f"    DIFFERS {name}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row77-file-replaced-by-a-rename-{'build-' if arguments.build else ''}{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
