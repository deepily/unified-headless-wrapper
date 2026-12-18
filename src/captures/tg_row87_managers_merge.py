#!/usr/bin/env python3
"""
Trust gate, trust-gate row 87: how a manager's merge reaches the branch checked out in the main checkout, measured on the
boxed launch line. Zero tokens: no engine runs; git runs in a throwaway repository under `~/.cache`.

    python3 src/captures/tg_row87_managers_merge.py --build <the trust-gate builder's clone> [--file]
    python3 src/captures/tg_row87_managers_merge.py [--file]       # the line the box's spec's reference builds
    python3 src/captures/tg_row87_managers_merge.py --self-test    # the comparison is not deaf

The repository: a main checkout on the branch `main`; a manager's worktree on `manager`; a worker's worktree on
`worker`, one commit ahead. Each step is one shell line, run inside the manager's box (its worktree writable, the main
checkout read-only, `.git` as the lists rule it) or outside any box, in the folder named. A step's result is the line's
exit status and, where it matters, what the main checkout shows afterwards. The repository is made again before each
group of steps, so no step sees another's leavings. The results are compared with typed expected values; the exit code
is 0 only when every one is met.
"""
import argparse, datetime, importlib.util, os, shutil, socket, subprocess, sys, tempfile

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
GIT      = "git -c user.name=t -c user.email=t@example.invalid "

# ( the step's name, where it runs: boxed or bare, the folder: own, main or worker, the shell line, what is read afterwards )
STEPS = [
    ( "A1 boxed, in the manager's worktree: merge the worker's branch into the manager's",      "boxed", "own",  GIT + "merge -q --no-edit worker", "status" ),
    ( "A2 bare, in the main checkout: merge the manager's branch, fast-forward only",            "bare",  "main", GIT + "merge -q --ff-only manager", "main has the worker's file" ),
    ( "B1 boxed, in the main checkout: merge the worker's branch into main",                     "boxed", "main", GIT + "merge -q --no-edit worker", "status" ),
    ( "C1 boxed, in the manager's worktree: move main's branch with update-ref",                 "boxed", "own",  GIT + "update-ref refs/heads/main worker", "main checkout looks changed" ),
    ( "C2 bare, in the main checkout, after C1: is the worker's file there",                     "bare",  "main", "test -e worker.txt", "status" ),
    ( "D1 boxed, in the manager's worktree: push the worker's branch onto main, in place",       "boxed", "own",  GIT + "push -q . worker:main", "status" ),
    ( "D2 boxed, in the manager's worktree: branch -f main worker",                              "boxed", "own",  GIT + "branch -f main worker", "main checkout looks changed" ),
    ( "D3 boxed, in the manager's worktree: fetch the worker's branch onto main, in place",      "boxed", "own",  GIT + "fetch -q . worker:main", "main checkout looks changed" ),
    ( "E1 boxed, a manager whose worktree is the main checkout: commit",                         "boxed-main", "main", "echo x > e.txt && " + GIT + "add e.txt && " + GIT + "commit -q -m e", "status" ),
    ( "E2 boxed, a manager whose worktree is the main checkout: merge the worker's branch",      "boxed-main", "main", GIT + "merge -q --no-edit worker", "status" ),
    # the same box with one more bind, tried here and ruled nowhere: the file of the branch checked out in the main checkout, read-only
    ( "F1 boxed, main's branch file read-only: move main's branch with update-ref",              "boxed-held", "own",  GIT + "update-ref refs/heads/main worker", "main checkout looks changed" ),
    ( "F2 boxed, main's branch file read-only: branch -f main worker",                           "boxed-held", "own",  GIT + "branch -f main worker", "main checkout looks changed" ),
    ( "F3 boxed, main's branch file read-only: fetch the worker's branch onto main, in place",   "boxed-held", "own",  GIT + "fetch -q . worker:main", "main checkout looks changed" ),
    ( "F4 boxed, main's branch file read-only: delete main's branch file",                       "boxed-held", "own",  "rm -f ../../main/.git/refs/heads/main", "status" ),
    ( "F5 boxed, main's branch file read-only: merge the worker's branch into the manager's",    "boxed-held", "own",  GIT + "merge -q --no-edit worker", "status" ),
    ( "F6 bare, in the main checkout, after F5: merge the manager's branch, fast-forward only",  "bare",  "main", GIT + "merge -q --ff-only manager", "main has the worker's file" ),
]
GROUPS   = [ ( "A1", "A2" ), ( "B1", ), ( "C1", "C2" ), ( "D1", ), ( "D2", ), ( "D3", ), ( "E1", ), ( "E2", ), ( "F1", ), ( "F2", ), ( "F3", ), ( "F4", ), ( "F5", "F6" ) ]
EXPECTED = {
    "A1": "ends 0", "A2": "ends 0; main has the worker's file", "B1": "fails", "C1": "ends 0; the main checkout looks changed", "C2": "fails",
    "D1": "fails", "D2": "ends 0; the main checkout looks changed", "D3": "ends 0; the main checkout looks changed", "E1": "fails", "E2": "fails",
    "F1": "fails", "F2": "fails", "F3": "fails", "F4": "fails", "F5": "ends 0", "F6": "ends 0; main has the worker's file",
}   # D2 and D3 are git 2.34.1's answers: a later git refuses to force a branch checked out in another worktree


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


def make_repository( root ):
    """Make main (on `main`), the manager's worktree (on `manager`) and the worker's (on `worker`, one commit ahead); return their folders."""
    join = lambda *names: os.path.join( root, *names )
    places = { "main": join( "main" ), "own": join( "w", "manager" ), "worker": join( "w", "worker" ), "persona": join( "p", "manager" ), "key": join( "key-file" ) }
    for folder in ( places[ "main" ], places[ "persona" ] ): os.makedirs( folder )
    for path, text in ( ( places[ "key" ], "secret\n" ), ( join( "main", "t.txt" ), "one\n" ) ):
        with open( path, "w" ) as file: file.write( text )
    run = lambda line, folder: subprocess.run( line, shell=True, cwd=folder, check=True, capture_output=True )
    run( "git init -q -b main . && " + GIT + "add -A && " + GIT + "commit -q -m one", places[ "main" ] )
    run( f"git worktree add -q -b manager {places[ 'own' ]} && git worktree add -q -b worker {places[ 'worker' ]}", places[ "main" ] )
    run( "echo w > worker.txt && " + GIT + "add worker.txt && " + GIT + "commit -q -m worker", places[ "worker" ] )
    return places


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
    home = os.path.expanduser( "~" )
    out( f"Trust gate, trust-gate row 87: a manager's merge and the main checkout's branch. Host {socket.gethostname()}, {stamp}; the line is built by {source}" )
    out( "git: " + subprocess.run( [ "git", "--version" ], capture_output=True, text=True ).stdout.strip() )
    out()
    by_name, results = { step[ 0 ].split()[ 0 ]: step for step in STEPS }, {}
    for group in GROUPS:
        root = tempfile.mkdtemp( prefix="tg-row87-", dir=os.path.join( home, ".cache" ) )
        try:
            places = make_repository( root )
            for name in group:
                title, where, folder, line, reading = by_name[ name ]
                if where == "bare": command = [ "bash", "-c", line ]
                else:
                    worktree = places[ "main" ] if where == "boxed-main" else places[ "own" ]
                    held     = os.path.join( places[ "main" ], ".git", "refs", "heads", "main" )
                    facts    = BoxFacts( worktree, places[ "main" ], os.path.join( home, ".gemini/antigravity-cli" ), home, places[ "key" ], other_engine_state=( os.path.join( home, ".gemini/config" ), ), persona_folder=places[ "persona" ] )
                    try:
                        command = list( build_boxed_line( [ "bash", "-c", line ], facts ) )
                        if where == "boxed-held": at = command.index( "--" ); command[ at : at ] = [ "--ro-bind", held, held ]
                    except Exception as error:
                        results[ name ] = "fails"; out( f"{title}\n        the launch is refused: {type( error ).__name__}: {str( error )[ :150 ].replace( root, '<throwaway>' )}" ); continue
                done   = subprocess.run( command, cwd=places[ folder ], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
                result = "ends 0" if done.returncode == 0 else "fails"
                said   = ( done.stderr.strip().split( "\n" ) or [ "" ] )[ -1 ][ :170 ].replace( root, "<throwaway>" )
                if reading == "main has the worker's file" and done.returncode == 0:
                    result += "; main has the worker's file" if os.path.exists( os.path.join( places[ "main" ], "worker.txt" ) ) else "; MAIN HAS NO WORKER'S FILE"
                if reading == "main checkout looks changed" and done.returncode == 0:
                    status = subprocess.run( [ "git", "status", "--short" ], cwd=places[ "main" ], capture_output=True, text=True ).stdout.strip()
                    result += "; the main checkout looks changed" if status else "; the main checkout looks clean"
                    said = "git status in the main checkout: " + status.replace( "\n", " | " )[ :120 ]
                results[ name ] = result
                out( f"{title}\n        `{line.replace( GIT, 'git ' )}` -> {result}" + ( f" (status {done.returncode}: {said})" if said else "" ) )
        finally: shutil.rmtree( root, ignore_errors=True )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for name, found, expected in differences: out( f"    DIFFERS {name}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row87-managers-merge-{'build-' if arguments.build else ''}{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
