#!/usr/bin/env python3
"""
Three builds of the builder's that planning had not checked, read against the code (zero tokens; writes nothing but its
own output file and a throwaway folder under the system's temporary directory).

  1. the figures for Kernel-4's acceptance tests on the test VM (the builder's entry of 2026-12-05 15:12)
  2. the one clock, `kernel_clock.py` (row 249 of "Outstanding actions"; her entry of 2026-12-05 22:10)
  3. local time everywhere, the session log included (row 262; pushed 2026-12-06, her entry of 22:06)

It asks no server, starts no engine and runs no test marked `testvm`. The builder's clone is read, never written.

    python3 src/captures/row262_three_unchecked_builds_facts.py            # prints, and writes src/captures/out/…
"""
import asyncio, glob, json, os, re, socket, subprocess, sys, tempfile, time
from datetime import datetime

HERE    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
BUILDER = "/mnt/lupin-data/unified-headless-wrapper-builder"
PACKAGE = os.path.join( HERE, "src/uhw_kernel" )
SPEC    = os.path.join( HERE, "src/rnd/v0.0.1/specs/2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md" )
PYTHON  = os.path.join( BUILDER, ".venv/bin/python" )
lines   = []
if os.path.exists( PYTHON ) and os.path.abspath( sys.executable ) != PYTHON and not os.environ.get( "ROW262_FACTS_REEXEC" ):
    os.environ.update( ROW262_FACTS_REEXEC="1", PYTHONDONTWRITEBYTECODE="1" )          # the build imports fastapi, which only the builder's environment holds
    os.execv( PYTHON, [ PYTHON, os.path.abspath( __file__ ), *sys.argv[ 1: ] ] )


def say( text="" ):
    """Ensures: the line is printed and kept for the output file."""
    print( text ); lines.append( text )


def read( path ):
    """Ensures: returns the file's text."""
    with open( path, encoding="utf-8" ) as handle: return handle.read()


def run_git( *arguments, where=HERE ):
    """Ensures: returns git's standard output, stripped."""
    return subprocess.run( [ "git", "-C", where, *arguments ], capture_output=True, text=True ).stdout.strip()


def run_pytest( arguments, where, extra_path=None ):
    """Ensures: returns ( the last line pytest printed, its whole output ), run with the builder's environment."""
    environment = { **os.environ, "PYTHONDONTWRITEBYTECODE": "1" }
    if extra_path: environment[ "PYTHONPATH" ] = extra_path
    done = subprocess.run( [ PYTHON, "-m", "pytest", "-p", "no:cacheprovider", "-q", *arguments ], cwd=where, capture_output=True, text=True, env=environment )
    text = ( done.stdout + done.stderr ).strip()
    return ( text.splitlines() or [ "" ] )[ -1 ], text


say( f"Three unchecked builds, read against the code · {socket.gethostname()} · {datetime.now().astimezone().isoformat( timespec='seconds' )}" )
say( f"this checkout {run_git( 'rev-parse', '--short', 'HEAD' )}; src/uhw_kernel last changed at {run_git( 'log', '-1', '--format=%h %s', '--', 'src/uhw_kernel' )[ :110 ]}" )
say( f"the builder's clone {run_git( 'rev-parse', '--short', 'HEAD', where=BUILDER )}; uncommitted there: {run_git( 'status', '--porcelain', where=BUILDER ) or 'nothing'}" )

# ------------------------------------------------------------------------------------------------- 1. the fourth gate's figures
say(); say( "== 1. Kernel-4's figures on the test VM (the builder's logs, read here; no test VM test is run by this script)" )
for log in [ os.path.join( BUILDER, f"io/tmp/maria-testvm-regression-{commit}.log" ) for commit in ( "894725c", "afaec31" ) ]:
    text     = read( log )
    summary  = [ line for line in text.splitlines() if re.match( r"^=+ .*(passed|failed|error).* in ", line ) ]
    outcomes = { word: len( re.findall( rf"^tests/\S+ {word}\b", text, re.M ) ) for word in ( "PASSED", "FAILED", "SKIPPED", "XFAIL", "XPASS", "ERROR" ) }
    say( f"-- {os.path.basename( log )} · written {datetime.fromtimestamp( os.path.getmtime( log ) ).astimezone().isoformat( timespec='minutes' )}" )
    say( f"     collected: {( re.findall( r'collected .*', text ) or [ 'not stated' ] )[ 0 ]}" )
    say( f"     counted line by line: { {word: count for word, count in outcomes.items() if count} }" )
    say( f"     its own last line: {summary[ -1 ].strip( '= ' ) if summary else 'none'}" )
    say( f"     reruns named: {len( re.findall( r'RERUN|ServerRerunWarning', text ) )}; 'warning' in the last line: {'warning' in ( summary[ -1 ] if summary else '' )}" )
newest = os.path.join( BUILDER, "io/tmp/maria-testvm-regression-894725c.log" )
if os.path.exists( newest ):
    text = read( newest )
    say( "-- in the log of 894725c, the lines of the gate (Kernel-4's own, Inbox-7) and the two that did not pass:" )
    for line in text.splitlines():
        if re.search( r"test_kernel_4_|test_inbox_|SKIPPED|XFAIL", line ): say( f"     {line.split( '::' )[ -1 ][ :175 ]}" )
facts = os.path.join( BUILDER, "io/tmp/p4e-inbox7-host-facts.json" )
if os.path.exists( facts ): say( f"-- the host facts file: {json.dumps( json.loads( read( facts ) ) )[ :600 ]}" )
say( "-- the test VM tests in this checkout (counted in the files, by their marker):" )
marked = 0
for path in sorted( glob.glob( os.path.join( PACKAGE, "tests/test_*testvm*.py" ) ) ):
    count = len( re.findall( r"^def test_", read( path ), re.M ) ); marked += count
    say( f"     {os.path.basename( path )}: {count}" )
say( f"     together: {marked} (the logs select 33 and leave out the restart test, which runs alone under its guard)" )
for commit in ( "894725c", "afaec31" ):
    changed = run_git( "diff", "--stat", f"{commit}..HEAD", "--", "src/uhw_kernel" ).splitlines()
    say( f"-- changed in src/uhw_kernel since {commit}: {changed[ -1 ].strip() if changed else 'nothing'}" )
changed = run_git( "diff", "--numstat", "afaec31..HEAD", "--", "src/uhw_kernel" ).splitlines()
kept    = [ line.split( "\t" ) for line in changed if "/tests/" not in line and line.endswith( ".py" ) ]
say( f"     of them, modules outside tests/ changed since afaec31 (the last commit with a test VM log): {len( kept )}" )
def strip_docstrings( source ):
    """Ensures: returns the dump of the source's syntax tree with every docstring removed, so two texts that differ only in docstrings and comments are equal."""
    import ast
    tree = ast.parse( source )
    for node in ast.walk( tree ):
        body = getattr( node, "body", None )
        if isinstance( node, ( ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef ) ) and body and isinstance( body[ 0 ], ast.Expr ) and isinstance( getattr( body[ 0 ], "value", None ), ast.Constant ) and isinstance( body[ 0 ].value.value, str ):
            node.body = body[ 1: ] or [ ast.Pass() ]
    return ast.dump( tree )


differ = { "modules": [], "tests": [] }
for name in run_git( "ls-tree", "-r", "--name-only", "HEAD", "--", "src/uhw_kernel" ).splitlines():
    if not name.endswith( ".py" ): continue
    old = subprocess.run( [ "git", "-C", HERE, "show", f"afaec31:{name}" ], capture_output=True, text=True )
    if old.returncode != 0 or strip_docstrings( old.stdout ) != strip_docstrings( read( os.path.join( HERE, name ) ) ):
        differ[ "tests" if "/tests/" in name else "modules" ].append( os.path.basename( name ) + ( " (new)" if old.returncode != 0 else "" ) )
say( f"     of the Python files, those whose code differs from afaec31 once docstrings and comments are set aside: {len( differ[ 'modules' ] )} modules, {len( differ[ 'tests' ] )} test files" )
say( f"       modules: {', '.join( differ[ 'modules' ] )}" )
say( f"       test files: {', '.join( differ[ 'tests' ] )}" )
say( f"-- a test VM log for any commit after afaec31: {[ os.path.basename( p ) for p in glob.glob( os.path.join( BUILDER, 'io/tmp/*testvm*' ) ) if os.path.getmtime( p ) > os.path.getmtime( os.path.join( BUILDER, 'io/tmp/maria-testvm-regression-afaec31.log' ) ) ] or 'none'}" )

# ------------------------------------------------------------------------------------------------------------ 2. the one clock
say(); say( "== 2. The one clock (row 249)" )
clock = read( os.path.join( PACKAGE, "kernel_clock.py" ) )
names = [ "get_zone", "get_now", "read_seconds", "format_time", "find_stray_clock_reads", "ZONE_SETTING", "STRAY_READS" ]
present = { name: bool( re.search( r"^(def )?" + name + r"\b", clock, re.M ) ) for name in names }
defined = re.findall( r"^def (\w+)", clock, re.M )
say( f"-- the ruled names present in kernel_clock.py: {present}" )
say( f"-- functions the build defines: {defined}" )
say( f"-- imports of the clock module: {[ line for line in clock.splitlines() if line.startswith( ( 'import ', 'from ' ) ) ]}" )
spec     = read( SPEC ).splitlines()
start    = next( number for number, line in enumerate( spec ) if line.startswith( "## Amendment (2026-12-05, row 249" ) )
blocks   = re.findall( r"```python\n(.*?)\n```", "\n".join( spec[ start:start + 260 ] ), re.S )
scratch  = tempfile.mkdtemp( prefix="row262-facts-" )
with open( os.path.join( scratch, "kernel_clock.py" ), "w" ) as handle: handle.write( "from uhw_kernel.kernel_clock import *\n" )
with open( os.path.join( scratch, "test_reference_clock.py" ), "w" ) as handle: handle.write( blocks[ 1 ] + "\n" )
last, whole = run_pytest( [ os.path.join( scratch, "test_reference_clock.py" ) ], scratch, extra_path=os.pathsep.join( [ scratch, os.path.join( HERE, "src" ) ] ) )
say( f"-- the reference's tests in the spec: {len( re.findall( r'def test_', blocks[ 1 ] ) )}; run against the build's module: {last.strip( '= ' )}" )
for line in whole.splitlines():
    if line.startswith( "FAILED" ) or re.match( r"^E  ", line ): say( f"     {line[ :230 ]}" )
last, whole = run_pytest( [ "tests/test_kernel_clock.py" ], PACKAGE )
say( f"-- the build's own tests/test_kernel_clock.py ({len( re.findall( r'def test_', read( os.path.join( PACKAGE, 'tests/test_kernel_clock.py' ) ) ) )} tests): {last.strip( '= ' )}" )

sys.path.insert( 0, os.path.join( HERE, "src" ) )
from uhw_kernel import kernel_clock                                                                   # the build's module, imported to be applied
modules = sorted( path for path in glob.glob( os.path.join( PACKAGE, "**/*.py" ), recursive=True ) if "/tests/" not in path and not path.endswith( "kernel_clock.py" ) )
tests   = sorted( glob.glob( os.path.join( PACKAGE, "tests/*.py" ) ) )
found   = [ ( os.path.relpath( path, PACKAGE ), number, line ) for path in modules for number, line in kernel_clock.find_stray_clock_reads( read( path ) ) ]
say( f"-- the build's find_stray_clock_reads over {len( modules )} modules (not the clock module, not the tests): {len( found )} lines" )
for item in found[ :12 ]: say( f"     {item[ 0 ]}:{item[ 1 ]}: {item[ 2 ][ :150 ]}" )
found = [ ( os.path.relpath( path, PACKAGE ), number, line ) for path in tests for number, line in kernel_clock.find_stray_clock_reads( read( path ) ) ]
say( f"-- the same check over the {len( tests )} files of tests/, which the build's own test passes over: {len( found )} lines in {len( { item[ 0 ] for item in found } )} files" )
for name in sorted( { item[ 0 ] for item in found } ): say( f"     {name}: {sum( 1 for item in found if item[ 0 ] == name )}" )

OTHER = ( r"\bdate\.today\(", r"\bdatetime\.today\(", r"\btime\.strftime\(", r"\btime\.ctime\(", r"\btime\.asctime\(", r"\btime\.mktime\(", r"\btime\.tzset\(", r"\btime\.timezone\b",
          r"\btime\.altzone\b", r"\btzlocal\b", r"environ.*\bTZ\b", r"(?i)\butc\b", r"(?i)\bgmt\b", r"\bcalendar\.timegm\(", r"\bemail\.utils\b", r"\bstrptime\(" )
say( "-- planning's own patterns, which the build's check does not hold (a time of day from the host's zone by another road, or the letters UTC), over the same modules:" )
count = 0
for path in modules + [ os.path.join( PACKAGE, "kernel_clock.py" ) ]:
    for number, line in enumerate( read( path ).splitlines(), 1 ):
        hits = [ pattern for pattern in OTHER if re.search( pattern, line ) ]
        if not hits: continue
        count += 1
        in_code = not line.lstrip().startswith( "#" ) and '"""' not in line
        say( f"     {os.path.relpath( path, PACKAGE )}:{number} [{'line' if in_code else 'comment'}] {line.strip()[ :165 ]}" )
say( f"     lines found: {count} (each read below by eye: code, or words in a docstring or a comment)" )
shells = sorted( glob.glob( os.path.join( PACKAGE, "*.sh" ) ) + glob.glob( os.path.join( PACKAGE, "*.service" ) ) + glob.glob( os.path.join( PACKAGE, "config/*" ) ) )
for path in shells:
    for number, line in enumerate( read( path ).splitlines(), 1 ) if os.path.isfile( path ) else []:
        if re.search( r"\bdate\b.*(-u|--utc)|TZ=|(?i:\butc\b)", line ): say( f"     (not Python) {os.path.relpath( path, PACKAGE )}:{number}: {line.strip()[ :150 ]}" )

say( "-- the start refuses a missing or unknown `app timezone`:" )
service = read( os.path.join( PACKAGE, "kernel_service.py" ) ).splitlines()
for number, line in enumerate( service, 1 ):
    if re.search( r"get_zone\(|ServiceRefused\(.*zone|app timezone", line ) and not line.strip().startswith( "-" ): say( f"     kernel_service.py:{number}: {line.strip()[ :170 ]}" )
for path in tests:
    for number, line in enumerate( read( path ).splitlines(), 1 ):
        if re.search( r"def test_.*(timezone|zone).*(refus|78|missing|unknown)|def test_.*(refus|78|missing|unknown).*(timezone|zone)", line ): say( f"     {os.path.basename( path )}:{number}: {line.strip()[ :170 ]}" )
inbound = read( os.path.join( PACKAGE, "tests/test_inbound_testvm.py" ) )
reason  = "Phase 2: Lupin stamps a kernel persona's question with its voice name from the Move clock, by the roster reader (row 249, Inbox-9)"
say( f"-- the owed route's test: named test_inbox_9_…: {'def test_inbox_9_the_owed_route' in inbound}; test_inbox_7_the_owed_route gone: {'def test_inbox_7_the_owed_route' not in inbound}; strict expected failure with the ruled reason, word for word: {( 'xfail( strict=True, reason=' + json.dumps( reason ) ) in inbound}" )

# --------------------------------------------------------------------------------------------------- 3. local time everywhere
say(); say( "== 3. Local time everywhere, the session log included (row 262)" )
from zoneinfo import ZoneInfo
from uhw_kernel.session_log import LogSettings, SessionLog
EAST = ZoneInfo( "America/New_York" )


class StepClock:
    """A clock the probe moves by hand."""

    def __init__( self, text ): self.now, self.ticks = kernel_clock.read_seconds( text, EAST ), 0.0

    def time( self ): return self.now

    def monotonic( self ):
        self.ticks += 0.001
        return self.ticks


async def write_at( directory, moments, old_segment=None ):
    """Ensures: one record is written at each moment (a local time with no offset, or seconds); returns [ ( segment, timestamp, reason ) ] of every line."""
    os.makedirs( directory, exist_ok=True )
    if old_segment: open( os.path.join( directory, old_segment ), "w" ).write( '{"timestamp":"2026-12-06T23:00:00.000000Z","monotonic":1.0,"sequence":7,"persona_id":null,"turn_id":null,"kind":"log.segment","data":{"reason":"start"}}\n' )
    clock = StepClock( moments[ 0 ] ) if isinstance( moments[ 0 ], str ) else StepClock( "2026-01-01T00:00:00" )
    if not isinstance( moments[ 0 ], str ): clock.now = moments[ 0 ]
    log = SessionLog( directory, "a1b2c3d4", LogSettings( segment_max_megabytes=64, frame_max_kilobytes=256 ), clock=clock, identity={}, zone=EAST )
    await log.start()
    for moment in moments:
        clock.now = kernel_clock.read_seconds( moment, EAST ) if isinstance( moment, str ) else moment
        await log.append( "probe.written", { "at": str( moment ) } )
    await log.close()
    found = []
    for name in sorted( os.listdir( directory ) ):
        for line in read( os.path.join( directory, name ) ).splitlines():
            record = json.loads( line )
            found.append( ( name, record[ "timestamp" ], record[ "data" ].get( "reason" ), record[ "sequence" ] ) )
    return found


def show( title, found ):
    """Ensures: the probe's lines are said."""
    say( f"-- probe: {title}" )
    for name, timestamp, reason, sequence in found: say( f"     {name}  {timestamp}  sequence {sequence}{'  log.segment, reason ' + reason if reason else ''}" )


root = os.path.join( scratch, "logs" )
show( "a record each side of local midnight (23:59:58 and 00:00:02 Eastern): one roll, reason day",
      asyncio.run( write_at( os.path.join( root, "a" ), [ "2026-12-06T23:59:58", "2026-12-07T00:00:02" ] ) ) )
show( "a record each side of UTC midnight (18:59:58 and 19:00:02 Eastern): no roll",
      asyncio.run( write_at( os.path.join( root, "b" ), [ "2026-12-06T18:59:58", "2026-12-06T19:00:02" ] ) ) )
first = kernel_clock.read_seconds( "2026-11-01T01:30:00-04:00", EAST )
show( "the repeated hour of 2026-11-01: 01:30 on summer time, then 01:10 and 01:30 on winter time (40 and 60 minutes later), one segment, the offsets tell them apart",
      asyncio.run( write_at( os.path.join( root, "c" ), [ first, first + 2400, first + 3600 ] ) ) )
show( "a log begun at 18:30 Eastern over an old segment named in UTC (2026.12.06-233000, the same instant): the new name sorts after the old, and sequence goes on from 7",
      asyncio.run( write_at( os.path.join( root, "d" ), [ "2026-12-06T18:30:05" ], old_segment="2026.12.06-233000.jsonl" ) ) )

say( "-- the six reads the ruling names, as they stand (every line of these files that names the clock module or a zone handed on):" )
for name in ( "inbox.py", "lifecycle.py", "persona_host.py", "session.py", "jobs.py" ):
    text = read( os.path.join( PACKAGE, name ) ).splitlines()
    hits = [ ( number, line.strip() ) for number, line in enumerate( text, 1 ) if re.search( r"kernel_clock|get_now\(|format_time\(|format_precise_time\(|read_seconds\(|read_moment\(", line ) and not line.strip().startswith( ( "-", "#" ) ) ]
    say( f"     {name}: {len( hits )} lines" )
    for number, line in hits[ :9 ]: say( f"        {number}: {line[ :160 ]}" )
say( "-- who calls jobs.write_last_run outside the tests:" )
callers = [ f"{os.path.relpath( path, PACKAGE )}:{number}" for path in modules for number, line in enumerate( read( path ).splitlines(), 1 ) if "write_last_run(" in line and not line.lstrip().startswith( "def " ) ]
say( f"     {callers or 'nobody'}" )
say( "-- the widened check against the four things the ruling names, and a few it does not (one line of source each; True is found):" )
samples = [ ( "timezone.utc", "moment = datetime.now( timezone.utc )" ), ( "utcnow", "moment = datetime.utcnow()" ), ( "utcfromtimestamp", "moment = datetime.utcfromtimestamp( seconds )" ),
            ( "a format that ends in a literal Z", 'text = moment.strftime( "%Y-%m-%dT%H:%M:%S.%fZ" )' ), ( "time.strftime with the host's zone", 'text = time.strftime( "%H:%M:%S" )' ),
            ( "date.today", "today = date.today()" ), ( "datetime.today", "now = datetime.today()" ), ( "time.ctime", "text = time.ctime()" ),
            ( "a zone named by hand", 'zone = ZoneInfo( "America/New_York" )' ), ( "time.time, which is no stray read", "now = time.time()" ) ]
for title, source in samples: say( f"     {title}: {bool( kernel_clock.find_stray_clock_reads( source ) )}" )
say( "-- `lupin-kernel watch` and the settings (the builder's one thing owed to planning):" )
watch = read( os.path.join( PACKAGE, "watch.py" ) ).splitlines()
for number, line in enumerate( watch, 1 ):
    if re.search( r"^def read_zone|read_zone\(|ConfigurationManager|configuration_manager|load_settings|read_settings|sys\.stderr", line ): say( f"     watch.py:{number}: {line.strip()[ :170 ]}" )
cli = read( os.path.join( PACKAGE, "cli.py" ) ).splitlines()
for number, line in enumerate( cli, 1 ):
    if re.search( r"read_zone|watch\.watch\(", line ): say( f"     cli.py:{number}: {line.strip()[ :170 ]}" )
from uhw_kernel import watch as watch_module
for title, environment in ( ( "no variable at all", {} ), ( "LUPIN_ROOT alone", { "LUPIN_ROOT": "/mnt/lupin-data/lupin" } ) ):
    try:                       answer = f"the zone {watch_module.read_zone( environment )}"
    except Exception as error: answer = f"{type( error ).__name__}: {str( error )[ :120 ]}"
    say( f"     watch.read_zone in a shell with {title}: {answer}" )
caught = sorted( set( re.findall( r"except \(?\s*([A-Za-z_., ]+?)\s*\)?( as \w+)?:", "\n".join( cli ) ) ) )
say( f"     what cli.py catches anywhere: {[ item[ 0 ] for item in caught ]}" )
say( "-- a time compared as text in the tests of the test VM (the one the builder changed, unrun):" )
stop = read( os.path.join( PACKAGE, "tests/test_stop_testvm.py" ) ).splitlines()
for number, line in enumerate( stop, 1 ):
    if re.search( r"def find_kernel_records_since|def get_present_seconds|read_seconds\(", line ): say( f"     test_stop_testvm.py:{number}: {line.strip()[ :170 ]}" )

unit = os.path.join( HERE, ".scratch/row262/unit-tier.log" )
say(); say( "== The unit tier, run on this checkout with the builder's environment (a separate run, read here)" )
say( f"-- {( read( unit ).strip().splitlines() or [ 'not run' ] )[ -1 ].strip( '= ' ) if os.path.exists( unit ) else 'not run: .scratch/row262/unit-tier.log is absent'}" )

out = os.path.join( HERE, "src/captures/out", f"row262-three-unchecked-builds-facts-{socket.gethostname()}-{time.strftime( '%Y%m%d' )}.txt" )
with open( out, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( lines ) + "\n" )
print( f"\nwritten: {os.path.relpath( out, HERE )}" )
