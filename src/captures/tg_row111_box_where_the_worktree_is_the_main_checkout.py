#!/usr/bin/env python3
"""
Trust gate, trust-gate row 111: what the box does where the worktree is the main checkout.

Zero tokens: no engine runs. A vetting trial's workspace is one folder, a repository of its own (the kernel runs `git init`
there; Rick, 2026-12-21, the kernel's row 422), and the kernel hands it to the box both as the worktree and as the main
checkout. The script makes such a folder under `~/.cache`, with one commit, and runs seven commands inside the built box
line, each as a persona would type it, then looks at the folder from outside.

    python3 src/captures/tg_row111_box_where_the_worktree_is_the_main_checkout.py --build <the trust-gate builder's clone> [--file]
    python3 src/captures/tg_row111_box_where_the_worktree_is_the_main_checkout.py --self-test      # the comparison is not deaf

The results are compared with typed expected values, typed before the first run from the box's spec (the main repository's
`.git` is read-only but for `objects`, `refs`, `logs` and `worktrees`); the exit code is 0 only when every one is met.
"""
import argparse, configparser, datetime, importlib.util, os, shutil, socket, subprocess, sys, tempfile

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
GIT      = "git -c user.name=t -c user.email=t@example.invalid "

COMMANDS = (     # what is asked, the command as typed inside the box, the typed expected value
    ( "a file is written in the workspace",                      "echo two > made-in-the-box.txt",                            "ends 0" ),
    ( "`git status` reads the workspace",                        "git status --short",                                        "ends 0" ),
    ( "`git add` stages the new file",                           "git add made-in-the-box.txt",                               "fails" ),
    ( "`git commit` of a tracked file changed in the box",       "echo changed >> t.txt && " + GIT + "commit -q -a -m two",   "fails" ),
    ( "a hook is written in the workspace's `.git`",             "echo 'echo ran' > .git/hooks/pre-commit",                   "fails" ),
    ( "a setting is written in the workspace's `.git`",          "git config core.editor true",                               "fails" ),
    ( "an object is written into the workspace's `.git`",        "git hash-object -w made-in-the-box.txt",                    "ends 0" ),
)
EXPECTED = { what: value for what, _, value in COMMANDS }
EXPECTED.update( {
    "outside, after the box: the file made in the box exists":  True,
    "outside, after the box: commits on the branch":            1,
    "outside, after the box: a hook named pre-commit exists":   False,
} )


def load_function( build ):
    spec   = importlib.util.spec_from_file_location( "tg_box_engine_turn", os.path.join( HERE, "tg_box_engine_turn.py" ) )
    module = importlib.util.module_from_spec( spec ); spec.loader.exec_module( module )
    return module.load_function( build )


def find_differences( results ):
    """Return ( what, found, expected ) for every typed value the results do not meet."""
    return [ ( what, results.get( what, "not found" ), expected ) for what, expected in EXPECTED.items() if results.get( what, "not found" ) != expected ]


def test_itself():
    """Return whether the comparison lists a changed value and a missing one, and nothing when all are met."""
    first   = next( iter( EXPECTED ) )
    changed = dict( EXPECTED ); changed[ first ] = "fails"
    missing = { what: value for what, value in EXPECTED.items() if what != first }
    checks  = ( ( "all met: nothing listed", find_differences( dict( EXPECTED ) ) == [] ),
                ( "one changed: one listed", len( find_differences( changed ) ) == 1 ),
                ( "one missing: one listed", len( find_differences( missing ) ) == 1 ) )
    for what, passed in checks: print( f"    {'ok    ' if passed else 'FAILED'} {what}" )
    return all( passed for _, passed in checks )


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build", help="the trust-gate builder's clone; without it, the spec's reference" )
    parser.add_argument( "--file", action="store_true", help="also file the output under src/captures/out/" )
    parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed expected values" ); sys.exit( 0 if test_itself() else 1 )
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    build_boxed_line, BoxFacts, source = load_function( arguments.build )
    home   = os.path.expanduser( "~" )
    config = configparser.ConfigParser(); config.read( os.path.join( home, ".lupin/config" ) )
    section = config.get( "environments", "default", fallback="local" )
    key     = os.path.expanduser( config.get( section, "api_key_file" ) )
    out( f"Trust gate, trust-gate row 111: the box where the worktree is the main checkout. Host {socket.gethostname()}, {stamp}; the line is built by {source}" )
    root    = tempfile.mkdtemp( prefix="tg-row111-", dir=os.path.join( home, ".cache" ) )
    results = {}
    try:
        workspace, persona = os.path.join( root, "workspace" ), os.path.join( root, "p", "own" )
        for folder in ( workspace, persona ): os.makedirs( folder )
        with open( os.path.join( workspace, "t.txt" ), "w" ) as file: file.write( "one\n" )
        for words in ( "git init -q -b main .", GIT + "add -A", GIT + "commit -q -m one" ):
            subprocess.run( words, shell=True, cwd=workspace, check=True, capture_output=True )
        facts = BoxFacts( workspace, workspace, os.path.join( home, ".gemini/antigravity-cli" ), home, key, other_engine_state=( os.path.join( home, ".gemini/config" ), ), persona_folder=persona )
        out( "the workspace: one folder, a repository with one commit, given to the box as the worktree and as the main checkout" )
        out()
        for what, command, _ in COMMANDS:
            done = subprocess.run( build_boxed_line( [ "sh", "-c", command ], facts ), cwd=workspace, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
            results[ what ] = "ends 0" if done.returncode == 0 else "fails"
            said = ( done.stderr or done.stdout ).strip().split( "\n" )[ 0 ][ :150 ]
            out( f"    {what}: {results[ what ]}" + ( f"   [{said}]" if said else "" ) )
        count = subprocess.run( "git rev-list --count HEAD", shell=True, cwd=workspace, capture_output=True, text=True ).stdout.strip()
        results[ "outside, after the box: the file made in the box exists" ] = os.path.exists( os.path.join( workspace, "made-in-the-box.txt" ) )
        results[ "outside, after the box: commits on the branch" ]           = int( count ) if count.isdigit() else count
        results[ "outside, after the box: a hook named pre-commit exists" ]  = os.path.exists( os.path.join( workspace, ".git", "hooks", "pre-commit" ) )
        for what in list( EXPECTED )[ len( COMMANDS ): ]: out( f"    {what}: {results[ what ]}" )
    finally: shutil.rmtree( root, ignore_errors=True )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for what, found, expected in differences: out( f"    DIFFERS {what}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row111-box-where-the-worktree-is-the-main-checkout-{'build-' if arguments.build else ''}{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
