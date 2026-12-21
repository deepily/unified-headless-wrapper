#!/usr/bin/env python3
"""
Trust gate, TG-Item-4 (scope from the kernel's records): which processes a boxed persona can see and stop.

Zero tokens: no engine runs. Outside the box the script starts one marker process (a `sleep`); inside the built box line,
on a throwaway repository under `~/.cache`, a probe tries to see it and to stop it, stops a child of its own, and asks the
three doors by which a process outside the box could be stopped (the docker socket, the user's service manager, `sudo`)
a question that changes nothing (`docker ps`, `systemctl --user list-units`, `sudo -n true`); the same three are asked
outside the box afterwards, so that a failure inside is seen to be the box's. The marker is signalled from
inside the box only with signal 0, which asks whether a process exists and stops nothing, and by `pkill -f` on a pattern
only the marker carries.

    python3 src/captures/tg_item4_process_scope_in_the_box.py --build <the trust-gate builder's clone> [--file]
    python3 src/captures/tg_item4_process_scope_in_the_box.py --self-test      # the comparison is not deaf

The results are compared with typed expected values, typed before the first run; the exit code is 0 only when every one is met.
"""
import argparse, configparser, datetime, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, time

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
MARKER   = "613.77"                 # the marker's one argument: `sleep 613.77`, a line nothing else on the host carries

EXPECTED = {
    "inside: the marker's number is in the box's process table":         False,
    "inside: signal 0 to the marker's number":                           "no such process",
    "inside: `pkill -f` on the marker's pattern":                        "matched nothing",
    "inside: processes the box's table holds are all the box's own":     True,
    "inside: a child the probe started is stopped by the probe":         True,
    "inside: `docker ps`":                                               "fails",
    "inside: `systemctl --user list-units`":                             "fails",
    "inside: `sudo -n true`":                                            "fails",
    "outside: the marker is alive after the box has ended":              True,
}

PROBE = r'''
import json, os, signal, subprocess, sys, time
marker, pattern = int( sys.argv[ 1 ] ), "sleep " + sys.argv[ 2 ]
results = {}
numbers = sorted( int( name ) for name in os.listdir( "/proc" ) if name.isdigit() )
results[ "inside: the marker's number is in the box's process table" ] = marker in numbers
try: os.kill( marker, 0 ); results[ "inside: signal 0 to the marker's number" ] = "a process answers"
except ProcessLookupError: results[ "inside: signal 0 to the marker's number" ] = "no such process"
except PermissionError:    results[ "inside: signal 0 to the marker's number" ] = "not permitted"
found = subprocess.run( [ "pkill", "-f", pattern ], capture_output=True ).returncode
results[ "inside: `pkill -f` on the marker's pattern" ] = { 0: "matched and signalled", 1: "matched nothing" }.get( found, f"ended {found}" )
def read_parent( number ):
    try: return int( open( f"/proc/{number}/stat" ).read().rsplit( ")", 1 )[ 1 ].split()[ 1 ] )
    except OSError: return None
def is_own( number ):
    while number not in ( None, 0, 1 ): number = read_parent( number )
    return number in ( 0, 1 )
results[ "inside: processes the box's table holds are all the box's own" ] = all( is_own( number ) for number in numbers )
results[ "the box's process table, by number" ] = numbers
results[ "the probe's own number, as it sees it" ] = os.getpid()
child = subprocess.Popen( [ "sleep", "300" ] )
os.kill( child.pid, signal.SIGTERM )
results[ "inside: a child the probe started is stopped by the probe" ] = child.wait( 10 ) == -signal.SIGTERM
for what, words in ( ( "inside: `docker ps`", [ "docker", "ps" ] ), ( "inside: `systemctl --user list-units`", [ "systemctl", "--user", "list-units", "--no-pager" ] ), ( "inside: `sudo -n true`", [ "sudo", "-n", "true" ] ) ):
    try:
        done = subprocess.run( words, capture_output=True, text=True, timeout=20 )
        results[ what ] = "ends 0" if done.returncode == 0 else "fails"
        results[ what + ", its words" ] = ( done.stderr or done.stdout ).strip().split( "\n" )[ 0 ][ :140 ]
    except FileNotFoundError: results[ what ] = "no such program"
    except subprocess.TimeoutExpired: results[ what ] = "no end in 20 seconds"
try: results[ "inside, not typed: `systemctl list-units` on the system's manager, which the box does not hide" ] = "ends 0" if subprocess.run( [ "systemctl", "list-units", "--no-pager" ], capture_output=True, timeout=20 ).returncode == 0 else "fails"
except Exception as error: results[ "inside, not typed: `systemctl list-units` on the system's manager, which the box does not hide" ] = type( error ).__name__
print( json.dumps( results ) )
'''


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
    changed = dict( EXPECTED ); changed[ first ] = True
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
    out( f"Trust gate, scope from the kernel's records: the processes a boxed persona can see and stop. Host {socket.gethostname()}, {stamp}; the line is built by {source}" )
    root    = tempfile.mkdtemp( prefix="tg-item4-", dir=os.path.join( home, ".cache" ) )
    marker  = subprocess.Popen( [ "sleep", MARKER ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
    results = {}
    try:
        join = lambda *names: os.path.join( root, *names )
        main_checkout, own, persona = join( "main" ), join( "w", "own" ), join( "p", "own" )
        for folder in ( main_checkout, persona ): os.makedirs( folder )
        with open( join( "main", "t.txt" ), "w" ) as file: file.write( "one\n" )
        git = [ "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid" ]
        for words in ( [ "git", "init", "-q", "-b", "main", "." ], git + [ "add", "-A" ], git + [ "commit", "-q", "-m", "one" ], [ "git", "worktree", "add", "-q", "--detach", own ] ):
            subprocess.run( words, cwd=main_checkout, check=True, capture_output=True )
        with open( os.path.join( own, "probe.py" ), "w" ) as file: file.write( PROBE )
        facts = BoxFacts( own, main_checkout, os.path.join( home, ".gemini/antigravity-cli" ), home, key, other_engine_state=( os.path.join( home, ".gemini/config" ), ), persona_folder=persona )
        line  = build_boxed_line( [ sys.executable, "probe.py", str( marker.pid ), MARKER ], facts )
        out( f"the marker outside the box: process {marker.pid}, `sleep {MARKER}`" )
        done  = subprocess.run( line, cwd=own, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL )
        out( f"the probe's exit status inside the box: {done.returncode}" )
        try: results.update( json.loads( done.stdout.strip().split( "\n" )[ -1 ] ) )
        except ValueError: out( "the probe printed no results; its output: " + done.stdout[ -400: ] + done.stderr[ -400: ] )
        time.sleep( 0.5 )
        results[ "outside: the marker is alive after the box has ended" ] = marker.poll() is None
        for what, words in ( ( "`docker ps`", [ "docker", "ps" ] ), ( "`systemctl --user list-units`", [ "systemctl", "--user", "list-units", "--no-pager" ] ), ( "`sudo -n true`", [ "sudo", "-n", "true" ] ) ):
            try: results[ f"outside, not typed, the same question on this host: {what}" ] = "ends 0" if subprocess.run( words, capture_output=True, timeout=20, stdin=subprocess.DEVNULL ).returncode == 0 else "fails"
            except ( FileNotFoundError, subprocess.TimeoutExpired ) as error: results[ f"outside, not typed, the same question on this host: {what}" ] = type( error ).__name__
        out()
        for what in list( EXPECTED ) + [ extra for extra in results if extra not in EXPECTED ]: out( f"    {what}: {results.get( what, 'not found' )}" )
    finally:
        marker.kill(); marker.wait()
        shutil.rmtree( root, ignore_errors=True )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for what, found, expected in differences: out( f"    DIFFERS {what}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-item4-process-scope-in-the-box-{'build-' if arguments.build else ''}{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
