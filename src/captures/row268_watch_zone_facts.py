#!/usr/bin/env python3
"""
The facts behind row 268 of "Outstanding actions": how `lupin persona watch` learns the application's zone. Zero tokens;
it reads this checkout's build, lupin's settings file and the builder's folder of logs, starts no kernel and asks no server.

    python3 src/captures/row268_watch_zone_facts.py
"""
import glob, os, re, socket, subprocess, sys, time

HERE    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
BUILDER = "/mnt/lupin-data/unified-headless-wrapper-builder"
PACKAGE = os.path.join( HERE, "src/uhw_kernel" )
LUPIN   = "/mnt/lupin-data/lupin"
PYTHON  = os.path.join( BUILDER, ".venv/bin/python" )
lines   = []
if os.path.exists( PYTHON ) and os.path.abspath( sys.executable ) != PYTHON and not os.environ.get( "ROW268_FACTS_REEXEC" ):
    os.environ.update( ROW268_FACTS_REEXEC="1", PYTHONDONTWRITEBYTECODE="1" )            # the build imports fastapi, which only the builder's environment holds
    os.execv( PYTHON, [ PYTHON, os.path.abspath( __file__ ), *sys.argv[ 1: ] ] )


def say( text="" ):
    """Ensures: the line is printed and kept for the output file."""
    print( text ); lines.append( text )


def read( path ):
    """Ensures: returns the file's text."""
    with open( path, encoding="utf-8" ) as handle: return handle.read()


def find( name, pattern, limit=8 ):
    """Ensures: says every line of the build's file that matches, with its number."""
    for number, line in enumerate( read( os.path.join( PACKAGE, name ) ).splitlines(), 1 ):
        if re.search( pattern, line ) and limit:
            say( f"     {name}:{number}: {line.strip()[ :170 ]}" ); limit -= 1


head = subprocess.run( [ "git", "-C", HERE, "log", "-1", "--format=%h %s", "--", "src/uhw_kernel" ], capture_output=True, text=True ).stdout.strip()
say( f"Row 268, how the watch learns the zone · {socket.gethostname()} · the build as last changed at {head[ :110 ]}" )

say(); say( "== What the watch reads today" )
find( "watch.py", r"^def read_zone|setdefault\( LAUNCH_VARIABLE|read_lupin_root\( environment \)|build_settings_reader\(|^def render|clock = get_now" )
find( "lupin_root.py", r"^DEFAULT_BLOCK|^DEFAULT_LAUNCH|^ROOT_VARIABLE|^LAUNCH_VARIABLE" )
find( "cli.py", r"watch\.read_zone\(\)|except \w+ as error" )
find( "lupin-kernel.service", r"^Environment=" )

say(); say( "== The watch's zone, tried here in four shells (the function is called; no kernel runs)" )
sys.path.insert( 0, os.path.join( HERE, "src" ) )
from uhw_kernel import watch
block = "config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id="
cases = ( ( "neither variable", {} ), ( "LUPIN_ROOT alone", { "LUPIN_ROOT": LUPIN } ),
          ( "both, the unit's own value", { "LUPIN_ROOT": LUPIN, "LUPIN_CONFIG_MGR_CLI_ARGS": block + "Lupin:+Testing" } ),
          ( "both, another block (Lupin: Baseline)", { "LUPIN_ROOT": LUPIN, "LUPIN_CONFIG_MGR_CLI_ARGS": block + "Lupin:+Baseline" } ) )
for title, environment in cases:
    try:                       answer = f"the zone {watch.read_zone( environment, reset_singleton=True )}"
    except Exception as error: answer = f"{type( error ).__name__}: {str( error )[ :110 ]}"
    say( f"     {title}: {answer}" )

say(); say( "== Where `app timezone` stands in lupin's settings" )
block_name = None
for number, line in enumerate( read( os.path.join( LUPIN, "src/conf/lupin-app.ini" ) ).splitlines(), 1 ):
    if line.startswith( "[" ): block_name = line.strip()
    if re.match( r"^app timezone\s*=", line ): say( f"     lupin-app.ini:{number}, in the block {block_name}: {line.strip()}" )

say(); say( "== What the kernel already tells a caller" )
find( "api.py", r"@application\.get\( \"/status\" \)|@application\.get\( \"/personas/\{persona_id\}\" \)|\"started_at\"" )
find( "kernel_service.py", r"\"started_at\": context\.started_at|format_time\( time\.time\(\), zone \)" )
contract = read( os.path.join( PACKAGE, "control-api.contract-1.json" ) )
say( f"     the contract file names a zone or a timezone: {bool( re.search( r'zone|timezone', contract, re.I ) )}; `started_at` appears in it: {'started_at' in contract}" )

say(); say( "== What a log line carries since the local-time build" )
find( "session_log.py", r"\"timestamp\": format_precise_time" )
find( "log/mapper.py", r"\"ts\"" , limit=4 )

say(); say( "== The builder's runs of the test VM's tests, newest last" )
for path in sorted( glob.glob( os.path.join( BUILDER, "io/tmp/maria-testvm-*.log" ) ), key=os.path.getmtime )[ -3: ]:
    last = [ line for line in read( path ).splitlines() if re.match( r"^=+ .* in [\d.]+s", line ) ]
    say( f"     {os.path.basename( path )} · {time.strftime( '%Y-%m-%d %H:%M %Z', time.localtime( os.path.getmtime( path ) ) )} · {last[ -1 ].strip( '= ' ) if last else 'not ended'}" )
after = subprocess.run( [ "git", "-C", HERE, "log", "--format=%h %ci %s", "6e4d4e5..HEAD", "--", "src/uhw_kernel/watch.py", "src/uhw_kernel/lupin_root.py", "src/uhw_kernel/cli.py", "src/uhw_kernel/tests/test_outbound_testvm.py" ], capture_output=True, text=True ).stdout.strip()
say( "-- commits to the watch, the root reader, the command line and the failing test file since the build that was run:" )
for line in after.splitlines(): say( f"     {line[ :150 ]}" )

out = os.path.join( HERE, "src/captures/out", f"row268-watch-zone-facts-{socket.gethostname()}-{time.strftime( '%Y%m%d' )}.txt" )
with open( out, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( lines ) + "\n" )
print( f"\nwritten: {os.path.relpath( out, HERE )}" )
