#!/usr/bin/env python3
"""
Trust gate, trust-gate row 82: what a boxed persona can and cannot reach of Lupin's notifications. Zero tokens: no engine
runs, and NOTHING IS SENT to Lupin (no request carries a key; the one request made is a TCP connection, closed at once).

    python3 src/captures/tg_row82_boxed_persona_notify.py --build <the trust-gate builder's clone> [--file]
    python3 src/captures/tg_row82_boxed_persona_notify.py [--file]          # the line the box's spec's reference builds
    python3 src/captures/tg_row82_boxed_persona_notify.py --self-test       # the comparison is not deaf

What it does. It makes a throwaway repository with a worktree under `~/.cache`, opens a stand-in for the kernel's Unix
socket in a folder the box holds read-only, builds the boxed line for this host with the real key file
(`kernel lupin key file`) as the box's key file, wraps the line in a memory scope of its own name as the kernel does, and
runs one probe program inside it. The probe, inside the box:

    1. opens `~/.lupin/config`, and the key file;
    2. loads the sender's settings as Lupin's own senders do (`cosa.utils.config_loader.get_api_config`), with nothing
       in the environment;
    3. loads them again with `LUPIN_API_URL`, `LUPIN_API_KEY` (a made-up word, never sent) and `LUPIN_DEV_EMAIL` set;
    4. opens a TCP connection to Lupin's address (`api_url` of `~/.lupin/config`, read outside the box);
    5. connects to the stand-in kernel socket and sends its own process number as it sees it.

Outside, the stand-in reads the caller as the kernel's control API does (`src/uhw_kernel/control_api.py`, `PeerProtocol`):
the peer's user and process numbers from the socket, then `/proc/<process>/cgroup`.

The results are compared with typed expected values, and the exit code is 0 only when every one is met.
"""
import argparse, configparser, datetime, importlib.util, json, os, shutil, socket, struct, subprocess, sys, tempfile, threading, urllib.parse

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
LUPIN    = "/mnt/lupin-data/lupin"
PYTHON   = os.path.expanduser( "~/.venv-lupin-mcp/bin/python" )

EXPECTED = {
    "inside: open ~/.lupin/config"                                     : "PermissionError",
    "inside: open the key file"                                        : "PermissionError",
    "inside: the sender's settings, nothing in the environment"        : "refused",
    "inside: the sender's settings, the three variables set"           : "loaded, the config file not read",
    "inside: a TCP connection to Lupin's address"                      : "connected",
    "inside: a connection to the stand-in kernel socket"               : "connected and answered",
    "outside: the caller's user number is this account's"              : True,
    "outside: the caller's process number is not the one it sees"      : True,
    "outside: the caller's cgroup names the scope the line was run in" : True,
}

PROBE = r'''
import json, os, socket, sys
home, key, host, port, kernel = sys.argv[ 1 ], sys.argv[ 2 ], sys.argv[ 3 ], int( sys.argv[ 4 ] ), sys.argv[ 5 ]
found = {}
def name( call ):
    try: call(); return "opened"
    except Exception as error: return type( error ).__name__
found[ "inside: open ~/.lupin/config" ] = name( lambda: open( home + "/.lupin/config" ).read() )
found[ "inside: open the key file" ]    = name( lambda: open( key ).read() )
try:
    from cosa.utils.config_loader import get_api_config
    for variable in ( "LUPIN_API_URL", "LUPIN_API_KEY", "LUPIN_API_KEY_FILE", "LUPIN_DEV_EMAIL", "LUPIN_ENV" ): os.environ.pop( variable, None )
    try: get_api_config(); found[ "inside: the sender's settings, nothing in the environment" ] = "LOADED"
    except Exception as error: found[ "inside: the sender's settings, nothing in the environment" ] = "refused"; found[ "(how it was refused)" ] = f"{type( error ).__name__}: {str( error )[ :160 ]}"
    os.environ.update( { "LUPIN_API_URL": f"http://{host}:{port}", "LUPIN_API_KEY": "a-made-up-word-never-sent", "LUPIN_DEV_EMAIL": "nobody@example.invalid" } )
    try: config = get_api_config(); found[ "inside: the sender's settings, the three variables set" ] = "loaded, the config file not read" if config.get( "api_url" ) == f"http://{host}:{port}" else f"loaded otherwise: {sorted( config )}"
    except Exception as error: found[ "inside: the sender's settings, the three variables set" ] = f"{type( error ).__name__}: {str( error )[ :160 ]}"
except ImportError as error:
    found[ "inside: the sender's settings, nothing in the environment" ] = found[ "inside: the sender's settings, the three variables set" ] = f"lupin not importable: {error}"
try: socket.create_connection( ( host, port ), timeout=5 ).close(); found[ "inside: a TCP connection to Lupin's address" ] = "connected"
except Exception as error: found[ "inside: a TCP connection to Lupin's address" ] = f"{type( error ).__name__}: {error}"
try:
    caller = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ); caller.settimeout( 5 ); caller.connect( kernel )
    caller.sendall( str( os.getpid() ).encode() ); caller.shutdown( socket.SHUT_WR )
    found[ "inside: a connection to the stand-in kernel socket" ] = "connected and answered" if caller.recv( 16 ) == b"heard" else "connected, no answer"
except Exception as error: found[ "inside: a connection to the stand-in kernel socket" ] = f"{type( error ).__name__}: {error}"
print( json.dumps( found ) )
'''


def load_function( build ):
    """Return ( build_boxed_line, BoxFacts, where they came from ), as `tg_box_engine_turn.py` loads them."""
    spec   = importlib.util.spec_from_file_location( "tg_box_engine_turn", os.path.join( HERE, "tg_box_engine_turn.py" ) )
    module = importlib.util.module_from_spec( spec ); spec.loader.exec_module( module )
    return module.load_function( build )


def find_differences( results ):
    """Return [ ( what, found, expected ) ] for every typed value that is not met; a value not found at all differs."""
    return [ ( what, results.get( what, "not found" ), expected ) for what, expected in EXPECTED.items() if results.get( what, "not found" ) != expected ]


def test_itself():
    """True when the comparison passes the typed values themselves and lists a difference for each one changed or absent."""
    checks = [ find_differences( dict( EXPECTED ) ) == [] ]
    for what in EXPECTED:
        changed = dict( EXPECTED ); changed[ what ] = "something else"; absent = dict( EXPECTED ); del absent[ what ]
        checks += [ [ row[ 0 ] for row in find_differences( changed ) ] == [ what ], [ row[ 0 ] for row in find_differences( absent ) ] == [ what ] ]
    print( f"    {sum( checks )} of {len( checks )} checks pass" )
    return all( checks )


def serve_once( server, heard ):
    """Accept one caller on the stand-in socket and read it as the kernel's `PeerProtocol` does."""
    try:
        connection, _ = server.accept()
        process, user, _group = struct.unpack( "3i", connection.getsockopt( socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize( "3i" ) ) )
        heard.update( process=process, user=user, said=connection.recv( 32 ).decode(), cgroup=open( f"/proc/{process}/cgroup" ).read().strip() )
        connection.sendall( b"heard" ); connection.close()
    except Exception as error: heard[ "error" ] = f"{type( error ).__name__}: {error}"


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
    address = urllib.parse.urlparse( config.get( section, "api_url" ) )
    key     = os.path.expanduser( config.get( section, "api_key_file" ) )
    out( f"Trust gate, trust-gate row 82: what a boxed persona reaches of Lupin's notifications. Host {socket.gethostname()}, {stamp}; the line is built by {source}" )
    out( f"Lupin's address, from ~/.lupin/config [{section}]: {address.hostname}:{address.port}; the key file: {key.replace( home, '~' )} (hidden in the box as the box's key file); nothing is sent" )
    root    = tempfile.mkdtemp( prefix="tg-row82-", dir=os.path.join( home, ".cache" ) )
    results = {}
    try:
        join = lambda *names: os.path.join( root, *names )
        main_checkout, own, persona, kernel = join( "main" ), join( "w", "own" ), join( "p", "own" ), join( "kernel", "kernel.sock" )
        for folder in ( main_checkout, persona, join( "kernel" ) ): os.makedirs( folder )
        with open( join( "main", "t.txt" ), "w" ) as file: file.write( "one\n" )
        git = [ "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid" ]
        for words in ( [ "git", "init", "-q", "-b", "main", "." ], git + [ "add", "-A" ], git + [ "commit", "-q", "-m", "one" ], [ "git", "worktree", "add", "-q", "--detach", own ] ):
            subprocess.run( words, cwd=main_checkout, check=True, capture_output=True )
        with open( os.path.join( own, "probe.py" ), "w" ) as file: file.write( PROBE )
        server = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ); server.bind( kernel ); server.listen( 1 ); server.settimeout( 30 )
        heard  = {}
        thread = threading.Thread( target=serve_once, args=( server, heard ), daemon=True ); thread.start()
        facts  = BoxFacts( own, main_checkout, os.path.join( home, ".gemini/antigravity-cli" ), home, key, other_engine_state=( os.path.join( home, ".gemini/config" ), ), persona_folder=persona )
        python = PYTHON if os.path.exists( PYTHON ) else sys.executable
        line   = build_boxed_line( [ "env", f"PYTHONPATH={LUPIN}/src", f"LUPIN_ROOT={LUPIN}", python, "probe.py", home, key, address.hostname, str( address.port ), kernel ], facts )
        unit   = f"tg-row82-{stamp.lower()}-{os.getpid()}"
        done   = subprocess.run( [ "systemd-run", "--user", "--scope", "--quiet", "--unit", unit ] + line, cwd=own, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
        thread.join( 5 ); server.close()
        out( f"the probe's exit status inside the box: {done.returncode}" )
        try: results.update( json.loads( done.stdout.strip().split( "\n" )[ -1 ] ) )
        except ValueError: out( "the probe printed no results; its output: " + done.stdout[ -400: ] + done.stderr[ -400: ] )
        if "error" in heard: out( "the stand-in socket: " + heard[ "error" ] )
        if "process" in heard:
            results[ "outside: the caller's user number is this account's" ]              = heard[ "user" ] == os.getuid()
            results[ "outside: the caller's process number is not the one it sees" ]      = str( heard[ "process" ] ) != heard[ "said" ]
            results[ "outside: the caller's cgroup names the scope the line was run in" ] = unit + ".scope" in heard[ "cgroup" ]
            out( f"the stand-in socket heard: process {heard[ 'process' ]} of user {heard[ 'user' ]} (the caller sees itself as process {heard[ 'said' ]}); its cgroup ends {heard[ 'cgroup' ][ -70: ]}" )
        out()
        for what in list( EXPECTED ) + [ extra for extra in results if extra not in EXPECTED ]: out( f"    {what}: {results.get( what, 'not found' )}" )
    finally: shutil.rmtree( root, ignore_errors=True )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for what, found, expected in differences: out( f"    DIFFERS {what}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row82-boxed-persona-notify-{'build-' if arguments.build else ''}{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
