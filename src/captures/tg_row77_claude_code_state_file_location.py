#!/usr/bin/env python3
"""
Trust gate, trust-gate row 77: where Claude Code writes its one state file when its state folder is named by a setting.

Zero tokens: no model is called and nothing is signed in. Claude Code runs three commands that start no session
(`--version`, `mcp list`, `plugin list`) with a throwaway home folder and `CLAUDE_CONFIG_DIR` naming a folder inside it;
the script then lists what was written, and where. The account's own `~/.claude.json` is read for its time and size
before and after, and never written: the throwaway home folder keeps Claude Code away from it.

    python3 src/captures/tg_row77_claude_code_state_file_location.py [--file]
    python3 src/captures/tg_row77_claude_code_state_file_location.py --self-test      # the comparison is not deaf

Why it is asked: inside the box the home folder is read-only, and a file replaced by a rename can be held only inside a
folder that is bound writable (`tg_row77_file_replaced_by_a_rename.py`). Without the setting Claude Code keeps the file
beside its folder, at `~/.claude.json`.

The results are compared with typed expected values; the exit code is 0 only when every one is met. The values were typed
after one try by hand of the same commands (2026-12-21), which showed the file inside the folder, and before this script's first run.
"""
import argparse, datetime, os, shutil, socket, subprocess, sys, tempfile

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
COMMANDS = ( ( "--version", ), ( "mcp", "list" ), ( "plugin", "list" ) )
SECONDS  = 40

EXPECTED = {
    "every command ends 0":                                              True,
    "`.claude.json` is written inside the folder the setting names":     True,
    "a `.claude.json` is written in the home folder, beside the folder": False,
    "anything at all is written in the home folder outside that folder": False,
    "the account's own `~/.claude.json` is as it was":                   True,
}


def find_differences( results ):
    """Return ( what, found, expected ) for every typed value the results do not meet."""
    return [ ( what, results.get( what, "not found" ), expected ) for what, expected in EXPECTED.items() if results.get( what, "not found" ) != expected ]


def test_itself():
    """Return whether the comparison lists a changed value and a missing one, and nothing when all are met."""
    met     = dict( EXPECTED )
    changed = dict( EXPECTED ); changed[ "every command ends 0" ] = False
    missing = { what: value for what, value in EXPECTED.items() if what != "every command ends 0" }
    checks  = ( ( "all met: nothing listed", find_differences( met ) == [] ),
                ( "one changed: one listed", len( find_differences( changed ) ) == 1 ),
                ( "one missing: one listed", len( find_differences( missing ) ) == 1 ) )
    for what, passed in checks: print( f"    {'ok    ' if passed else 'FAILED'} {what}" )
    return all( passed for _, passed in checks )


def get_stamp( path ):
    """Return a file's time of change and size, or None when it does not exist."""
    return ( os.stat( path ).st_mtime_ns, os.stat( path ).st_size ) if os.path.exists( path ) else None


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--claude", default=shutil.which( "claude" ) or os.path.expanduser( "~/.local/bin/claude" ), help="Claude Code's program" )
    parser.add_argument( "--file", action="store_true", help="also file the output under src/captures/out/" )
    parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed expected values" ); sys.exit( 0 if test_itself() else 1 )
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp   = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    own     = os.path.expanduser( "~/.claude.json" )
    before  = get_stamp( own )
    home    = tempfile.mkdtemp( prefix="tg-row77-" )
    folder  = os.path.join( home, "state" )
    os.makedirs( folder )
    results = {}
    try:
        version = subprocess.run( [ arguments.claude, "--version" ], capture_output=True, text=True, timeout=SECONDS, stdin=subprocess.DEVNULL ).stdout.strip()
        out( f"Trust gate, trust-gate row 77: where Claude Code writes its state file under `CLAUDE_CONFIG_DIR`. Host {socket.gethostname()}, {stamp}; {version}" )
        out( "a throwaway home folder, and the setting naming the folder `state` inside it; no session, no model call, nothing signed in" )
        environment = dict( os.environ, HOME=home, CLAUDE_CONFIG_DIR=folder )
        codes = []
        for words in COMMANDS:
            try: code = subprocess.run( [ arguments.claude ] + list( words ), cwd=home, env=environment, capture_output=True, text=True, timeout=SECONDS, stdin=subprocess.DEVNULL ).returncode
            except subprocess.TimeoutExpired: code = f"no end in {SECONDS} seconds"
            codes.append( code )
            out( f"    claude {' '.join( words )}: ends {code}" )
        written = sorted( os.path.relpath( os.path.join( base, name ), home ) for base, _, names in os.walk( home ) for name in names )
        out( "written under the throwaway home folder:" )
        for path in written: out( f"    {path}" )
        results[ "every command ends 0" ]                                              = all( code == 0 for code in codes )
        results[ "`.claude.json` is written inside the folder the setting names" ]     = "state/.claude.json" in written
        results[ "a `.claude.json` is written in the home folder, beside the folder" ] = ".claude.json" in written
        results[ "anything at all is written in the home folder outside that folder" ] = any( not path.startswith( "state/" ) for path in written )
        results[ "the account's own `~/.claude.json` is as it was" ]                   = get_stamp( own ) == before
    finally: shutil.rmtree( home, ignore_errors=True )
    out()
    for what in EXPECTED: out( f"    {what}: {results.get( what, 'not found' )}" )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for what, found, expected in differences: out( f"    DIFFERS {what}: {found}, expected {expected}" )
    out( "not shown by this run: where a signed-in Claude Code keeps its sign-in under the setting; what a session writes; any other version" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row77-claude-code-state-file-location-{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
