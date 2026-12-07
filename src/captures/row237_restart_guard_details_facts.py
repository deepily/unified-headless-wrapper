#!/usr/bin/env python3
"""
Row 237: the six details the amendment for the reconnect test's guard set without a click, each read against what is built.
Zero tokens. It reads this checkout's copy of the kernel, the Phase 1 spec and the builder's log of the test's one live run; it runs
the guard's unit tests when the builder's environment has pytest; it asks no server and restarts nothing.

    python3 src/captures/row237_restart_guard_details_facts.py
"""
import datetime, io, json, os, re, socket, subprocess, zoneinfo

HERE    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
BUILDER = os.environ.get( "BUILDER_CLONE", "/mnt/lupin-data/unified-headless-wrapper-builder" )
ZONE    = zoneinfo.ZoneInfo( "America/New_York" )
SPEC    = os.path.join( HERE, "src/rnd/v0.0.1/specs/2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md" )
GUARD   = os.path.join( HERE, "src/uhw_kernel/restart_guard.py" )
SUPPORT = os.path.join( HERE, "src/uhw_kernel/tests/restart_support.py" )
TEST    = os.path.join( HERE, "src/uhw_kernel/tests/test_reconnect_testvm.py" )
out     = io.StringIO()

def say( text="" ):
    print( text ); out.write( text + "\n" )

def read( path ): return open( path, encoding="utf-8" ).read()

def find( path, text ):
    return [ number for number, line in enumerate( read( path ).split( "\n" ), 1 ) if text in line ]

now = datetime.datetime.now( ZONE )
head = subprocess.run( [ "git", "-C", HERE, "rev-parse", "--short", "HEAD" ], capture_output=True, text=True ).stdout.strip()
say( f"row 237 · the details of the reconnect test's guard · {now:%Y-%m-%d %H:%M %Z} · {socket.gethostname().split( '.' )[ 0 ]} · this repository {head}" )

spec    = read( SPEC )
start   = spec.index( "## Amendment (2026-12-04, row 220 " )
section = spec[ start : spec.index( "\n## Amendment", start + 10 ) ]
blocks  = section.split( "```python\n" )
reference, reference_tests = blocks[ 1 ].split( "\n```", 1 )[ 0 ], blocks[ 2 ].split( "\n```", 1 )[ 0 ]
built   = read( GUARD )

def list_functions( text ): return re.findall( r"^def (\w+)", text, re.M )
def list_constants( text ): return dict( re.findall( r"^([A-Z_]+)\s*=\s*(.+?)\s*(?:#.*)?$", text, re.M ) )

say(); say( "== The amendment's own line" )
say( "   " + [ line for line in section.split( "\n" ) if line.startswith( "1. Three readings" ) ][ 0 ][ :600 ] )

say(); say( "== Detail 1: three readings" )
say( f"-- the test takes them at test_reconnect_testvm.py lines {find( TEST, 'take_reading(' )} and from the guard's last asking (line {find( TEST, 'build_asker(' )}); judged at line {find( TEST, 'guard.judge_restart(' )}" )
say( f"-- the third is taken after the wait for the second `socket.connected` (line {find( TEST, 'reconnected              = wait_for' )}), whether or not it was seen" )

say(); say( "== Detail 2: an unreadable stamp or container" )
say( f"-- before the restart: restart_guard.py line {find( GUARD, 'if stamped is None or started is None: holds.append( HOLD_UNREADABLE )' )}" )
say( f"-- after the restart, a reading that fails gives None for each field (restart_support.py lines {find( SUPPORT, 'return None, None' )}); judge_restart compares them first for a deploy: restart_guard.py lines {find( GUARD, 'return False, VOID_DEPLOY, None' )}" )
TRIAL = """
import datetime, zoneinfo
from uhw_kernel import restart_guard as guard
moment = datetime.datetime( 2026, 12, 5, 20, 0, tzinfo=zoneinfo.ZoneInfo( 'America/New_York' ) )
good   = guard.Reading( created=moment, started=moment, stamp='a' )
later  = guard.Reading( created=moment, started=moment + datetime.timedelta( minutes=20 ), stamp='a' )
blank  = guard.Reading( created=None, started=None, stamp=None )
print( guard.judge_restart( good, later, blank, moment + datetime.timedelta( minutes=19 ) )[ :2 ] )
print( guard.judge_restart( good, blank, later, moment + datetime.timedelta( minutes=19 ) )[ :2 ] )
"""
trial = subprocess.run( [ os.path.join( BUILDER, ".venv/bin/python" ), "-c", TRIAL ], cwd=os.path.join( HERE, "src" ), capture_output=True, text=True, env={ **os.environ, "PYTHONDONTWRITEBYTECODE": "1" } )
answers = trial.stdout.strip().split( "\n" ) if trial.returncode == 0 else [ trial.stderr.strip().split( "\n" )[ -1 ] ]
say( f"-- tried here, a good restart and then the third reading unreadable -> {answers[ 0 ]}" )
if len( answers ) > 1: say( f"-- tried here, the second reading unreadable and the third good -> {answers[ 1 ]}" )

say(); say( "== Detail 3: the idle check's 30 seconds" )
say( f"-- {[ line.strip() for line in built.split( chr( 10 ) ) if line.startswith( 'IDLE_CHECK_TIMEOUT_SECONDS' ) ][ 0 ]} (restart_guard.py); a check that cannot be run returns None (restart_support.py line {find( SUPPORT, 'when the command cannot be run or does not end' )}), and any code but 0 or 1 is `the queue could not be read` (restart_guard.py line {find( GUARD, 'elif idle_exit_code != IDLE_EXIT_CODE' )})" )
say( f"-- the same 30 seconds is the limit of `docker inspect` (restart_support.py line {find( SUPPORT, 'COMMAND_SECONDS = guard.IDLE_CHECK_TIMEOUT_SECONDS' )}); `docker restart` is given 120 (line {find( SUPPORT, 'guard.build_restart_command(), None, None, 120' )}), a figure no ruling names" )

say(); say( "== Detail 4: the sentences" )
ref_c, built_c = list_constants( reference ), list_constants( built )
say( f"-- constants in the reference {len( ref_c )}, in the build {len( built_c )}, differing {sum( 1 for key in set( ref_c ) | set( built_c ) if ref_c.get( key ) != built_c.get( key ) )}" )
for key, value in built_c.items():
    if key.startswith( ( "HOLD_", "VOID_" ) ): say( f"     {key:<22} {value}" )

say(); say( "== Detail 5: the names" )
ref_f, built_f = list_functions( reference ), list_functions( built )
say( f"-- functions in the reference {len( ref_f )}, defined in the built module {len( built_f )}; in the reference only: {sorted( set( ref_f ) - set( built_f ) )}; in the build only: {sorted( set( built_f ) - set( ref_f ) )}" )
say( f"-- the built module imports it instead: line {find( GUARD, 'from uhw_kernel.outbound_rules import may_restart_test_server' )}" )
changed = [ name for name in ref_f if name in built_f and re.search( rf"^def {name}\((.*)\):", reference, re.M ).group( 1 ) != re.search( rf"^def {name}\((.*)\):", built, re.M ).group( 1 ) ]
say( f"-- functions whose arguments differ from the reference's: {changed}" )
say( f"-- the support module's clock: restart_support.py lines {find( SUPPORT, 'datetime.timezone.utc' )}: {read( SUPPORT ).split( chr( 10 ) )[ find( SUPPORT, 'datetime.timezone.utc' )[ 0 ] - 1 ].strip()}" )

say(); say( "== Detail 6: how the runner shows `not run`" )
for number in find( TEST, "pytest.skip(" ): say( f"     test_reconnect_testvm.py:{number}: {read( TEST ).split( chr( 10 ) )[ number - 1 ].strip()[ :150 ]}" )
say( f"-- a `docker restart` that does not end with 0 is a failed test, not a run not run: line {find( TEST, 'assert code == 0' )}" )

say(); say( "== The tests" )
reference_count = len( re.findall( r"^\s+def test_", reference_tests, re.M ) )
count_tests     = lambda name: len( re.findall( r"^\s*def test_", read( os.path.join( HERE, "src/uhw_kernel/tests", name ) ), re.M ) )
say( f"-- tests in the reference: {reference_count}; in the build: test_restart_guard.py {count_tests( 'test_restart_guard.py' )}, test_restart_support.py {count_tests( 'test_restart_support.py' )}" )
python = os.path.join( BUILDER, ".venv/bin/python" )
if os.path.exists( python ):
    done = subprocess.run( [ python, "-m", "pytest", "-p", "no:cacheprovider", "-q", "uhw_kernel/tests/test_restart_guard.py", "uhw_kernel/tests/test_restart_support.py" ],
                           cwd=os.path.join( HERE, "src" ), capture_output=True, text=True, env={ **os.environ, "PYTHONDONTWRITEBYTECODE": "1" } )
    say( f"-- run here, on this checkout's copy, with the builder's environment: {done.stdout.strip().split( chr( 10 ) )[ -1 ]}" )

say(); say( "== The one live run (the builder's log, read here)" )
log = os.path.join( BUILDER, "io/tmp/maria-testvm-reconnect-894725c.log" )
if os.path.exists( log ):
    text  = read( log )
    run   = json.loads( text[ text.index( '{"restart_guard"' ) : text.index( "}}", text.index( '{"restart_guard"' ) ) + 2 ] )[ "restart_guard" ]
    local = lambda stamp: datetime.datetime.fromisoformat( stamp.replace( "Z", "+00:00" ) ).astimezone( ZONE ).strftime( "%H:%M:%S" )
    for name in ( "before", "after_restart", "at_end" ):
        taken = run[ name ]
        say( f"     {name:<14} at {local( taken[ 'now' ] )}  idle check {taken[ 'idle_exit_code' ]}  created {local( taken[ 'created' ] )}  started {local( taken[ 'started' ] )}  stamped {local( taken[ 'stamped' ] )}" )
    say( f"     commanded {local( run[ 'commanded' ] )}; counted {run[ 'counted' ]}; cause {run[ 'cause' ]}; waited {run[ 'waited_seconds' ]} seconds" )
    say( f"     the container was {( datetime.datetime.fromisoformat( run[ 'before' ][ 'now' ] ) - datetime.datetime.fromisoformat( run[ 'before' ][ 'started' ] ) ).total_seconds():.0f} seconds old at the asking (the settling time is 300)" )
    say( "     " + [ line for line in text.split( "\n" ) if " passed" in line or " skipped" in line or " failed" in line ][ -1 ].strip( "= " ) )
else:
    say( "-- the log is not here" )

target = os.path.join( HERE, "src/captures/out", f"row237-restart-guard-details-facts-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt" )
open( target, "w", encoding="utf-8" ).write( out.getvalue() )
print( f"\nwritten: {os.path.relpath( target, HERE )}" )
