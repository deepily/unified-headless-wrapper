#!/usr/bin/env python3
"""
The facts behind row 271 of "Outstanding actions": the builder's run of the test VM's tests on the build whose watch
prints each line's own time and reads no settings. Zero tokens; it reads the builder's kept logs, this checkout's
history and build, and the kernel's folder on this host. It starts no kernel, no engine and asks no server.

    python3 src/captures/row271_watch_run_read.py
"""
import datetime, glob, hashlib, io, json, os, re, shutil, socket, subprocess, sys, tempfile, zoneinfo

HERE    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
BUILDER = "/mnt/lupin-data/unified-headless-wrapper-builder"
PYTHON  = os.path.join( BUILDER, ".venv/bin/python" )
KERNEL  = os.path.expanduser( "~/.lupin/kernel" )
ZONE    = zoneinfo.ZoneInfo( "America/New_York" )
RUNS    = ( "d204feb", "9b12a96", "645f4e9" )               # the run row 269 read; row 271's run; the run on the build that stands
PACKAGE = ( "watch.py", "cli.py", "lupin_root.py", "watch_clock.py" )
GONE    = r"read_zone|DEFAULT_BLOCK|DEFAULT_LAUNCH"
lines   = []


def say( text="" ):
    """Ensures: the line is printed and kept for the output file."""
    print( text ); lines.append( text )


def run( *argv, folder=HERE, environment=None ):
    """Ensures: returns the command's standard output and standard error as one text, stripped."""
    done = subprocess.run( argv, cwd=folder, env=environment, capture_output=True, text=True )
    return ( done.stdout + done.stderr ).strip()


def get_log_path( commit ):
    """Ensures: returns the path of the builder's kept log of the run at commit."""
    return os.path.join( BUILDER, "io/tmp", f"maria-testvm-regression-{commit}.log" )


def read_outcomes( commit ):
    """Ensures: returns { test: outcome } for every result line of the kept log of the run at commit."""
    with open( get_log_path( commit ), encoding="utf-8" ) as handle:
        return dict( re.findall( r"^(tests/\S+) (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b", handle.read(), re.M ) )


def format_local( seconds ):
    """Ensures: returns the time as a clock of the US East Coast."""
    return datetime.datetime.fromtimestamp( seconds, ZONE ).strftime( "%H:%M:%S" )


say( f"Row 271, the builder's run of the watch · {socket.gethostname()} · {datetime.datetime.now( ZONE ).strftime( '%Y-%m-%d %H:%M' )} US East Coast" )
say( f"  this checkout {run( 'git', 'log', '-1', '--format=%h' )}; its build last changed at {run( 'git', 'log', '-1', '--format=%h %s', '--', 'src/uhw_kernel' )[ :100 ]}" )
say( f"  the build differs from 645f4e9 in: {run( 'git', 'diff', '--stat', '645f4e9', 'HEAD', '--', 'src/uhw_kernel' ).splitlines()[ :-1 ] or 'nothing'}" )

say(); say( "1. The kept logs, counted line by line" )
windows = {}
for commit in RUNS:
    path = get_log_path( commit )
    with open( path, "rb" ) as handle: raw = handle.read()
    text     = raw.decode( "utf-8" )
    outcomes = read_outcomes( commit )
    count    = { word: sum( 1 for outcome in outcomes.values() if outcome == word ) for word in ( "PASSED", "SKIPPED", "XFAIL", "FAILED", "ERROR", "XPASS" ) }
    last     = text.strip().splitlines()[ -1 ].strip( "= " )
    summary  = re.search( r"(\d+) passed, (\d+) skipped, (\d+) deselected, (\d+) xfailed in ([\d.]+)s", last )
    agrees   = bool( summary ) and ( count[ "PASSED" ], count[ "SKIPPED" ], count[ "XFAIL" ] ) == tuple( int( summary.group( n ) ) for n in ( 1, 2, 4 ) )
    ended    = os.path.getmtime( path )
    began    = ended - float( summary.group( 5 ) ) if summary else ended
    commit_time = int( run( "git", "log", "-1", "--format=%ct", commit ) )
    windows[ commit ] = ( began, ended )
    say( f"   {commit}: {len( text.splitlines() )} lines, sha256 {hashlib.sha256( raw ).hexdigest()[ :12 ]}; {re.search( r'collected .*', text ).group( 0 )}" )
    say( f"     result lines: {count}; no result line lacks an outcome: {len( outcomes ) == len( re.findall( r'^tests/', text, re.M ) )}" )
    say( f"     last line: {last}; the lines counted agree with it: {agrees}" )
    say( f"     commit made {format_local( commit_time )}; log last written {format_local( ended )}; less the run's length, begun about {format_local( began )}: {int( began - commit_time )} s after the commit" )
    say( f"     the log names its commit nowhere but in its file name: {commit not in text}; it prints no reason for the skip or the expected failure: {'SKIPPED [' not in text.split( '====' )[ -2 ]}" )
for older, newer in zip( RUNS, RUNS[ 1: ] ):
    before, after = read_outcomes( older ), read_outcomes( newer )
    say( f"   {older} to {newer}: the same {len( after )} tests: {sorted( before ) == sorted( after )}; outcomes that differ: {[ name for name in after if before.get( name ) != after[ name ] ] or 'none'}" )
outcomes = read_outcomes( "9b12a96" )
for word in ( "kernel_3", "kernel_4", "console_2", "log_6" ):
    say( f"   9b12a96, {word}: " + "; ".join( f"{outcome} {name.split( '::' )[ 1 ][ :70 ]}" for name, outcome in outcomes.items() if f"test_{word}_" in name ) )
say( "   9b12a96, not passed: " + "; ".join( f"{outcome} {name.split( '::' )[ 1 ][ :90 ]}" for name, outcome in outcomes.items() if outcome != "PASSED" ) )

say(); say( "2. The count each log opens with, collected again from the commit (nothing is run)" )
for commit in RUNS:
    folder = tempfile.mkdtemp( prefix=f"row271-{commit}-" )
    try:
        archive = subprocess.run( [ "git", "-C", HERE, "archive", commit, "src/uhw_kernel" ], capture_output=True ).stdout
        subprocess.run( [ "tar", "-x", "-C", folder ], input=archive )
        base  = os.path.join( folder, "src/uhw_kernel" )
        quiet = dict( os.environ, PYTHONDONTWRITEBYTECODE="1" )
        every = run( PYTHON, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "-m", "testvm or not testvm", "tests/", folder=base, environment=quiet ).splitlines()
        vm    = [ line for line in run( PYTHON, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "-m", "testvm", "tests/", folder=base, environment=quiet ).splitlines() if "::" in line ]
        apart = sorted( set( vm ) - set( read_outcomes( commit ) ) )
        say( f"   {commit}: {every[ -1 ].strip()}; marked for the test VM {len( vm )}; of those not in the log: {[ name.split( '::' )[ 1 ][ :80 ] for name in apart ]}" )
    finally:
        shutil.rmtree( folder, ignore_errors=True )

say(); say( "3. What the watch reads, at row 271's commit and in the build that stands" )
for commit in ( "d204feb", "9b12a96", "HEAD" ):
    held  = [ name for name in PACKAGE if run( "git", "cat-file", "-e", f"{commit}:src/uhw_kernel/{name}" ) == "" ]
    found = run( "git", "grep", "-c", "-E", GONE, commit, "--", "src/uhw_kernel" ).splitlines()
    watch = run( "git", "show", f"{commit}:src/uhw_kernel/watch.py" )
    say( f"   {commit}: holds {held}; files naming read_zone, DEFAULT_BLOCK or DEFAULT_LAUNCH: {[ line.split( ':', 1 )[ 1 ] for line in found ] or 'none'}" )
    say( f"     watch.py reads from the environment: {sorted( set( re.findall( r'LUPIN_[A-Z_]+', watch ) ) ) or 'nothing'}; names a settings reader: {bool( re.search( r'build_settings_reader|ConfigurationManager|read_lupin_root', watch ) )}; render's signature: {re.search( r'^def render.*', watch, re.M ).group( 0 )}" )
say( f"   9b12a96 changed: {run( 'git', 'show', '--stat', '--format=', '9b12a96' ).splitlines()[ 0 ].strip()}" )
say( f"   9b12a96 to 645f4e9, the build's files that changed outside new tests: {[ line.split( '|' )[ 0 ].strip().replace( 'src/uhw_kernel/', '' ) for line in run( 'git', 'diff', '--stat', '9b12a96', '645f4e9', '--', 'src/uhw_kernel' ).splitlines()[ :-1 ] ]}" )

say(); say( "4. The persona logs the runs left in the kernel's folder on this host" )
for commit in ( "9b12a96", "645f4e9" ):
    began, ended = windows[ commit ]
    stamps = [ format_local( began - 5 ).replace( ":", "" ), format_local( ended + 5 ).replace( ":", "" ) ]
    day    = datetime.datetime.fromtimestamp( began, ZONE ).strftime( "%Y.%m.%d" )
    held   = sorted( path for path in glob.glob( os.path.join( KERNEL, "personas/*/log", f"{day}-*.jsonl" ) ) if stamps[ 0 ] <= os.path.basename( path )[ 11:17 ] <= stamps[ 1 ] )
    say( f"   {commit}, {stamps[ 0 ]} to {stamps[ 1 ]} local: {len( held )} segments of {len( { path.split( os.sep )[ -3 ] for path in held } )} personas named inside the run's window" )
    endings = {}
    for path in held:
        with open( path, encoding="utf-8" ) as handle:
            for line in handle:
                try: stamp = str( json.loads( line ).get( "timestamp", "" ) )
                except ValueError: stamp = "unreadable"
                endings[ stamp[ 19: ].lstrip( ".0123456789" ) or stamp[ -1: ] ] = endings.get( stamp[ 19: ].lstrip( ".0123456789" ) or stamp[ -1: ], 0 ) + 1
    say( f"     how their lines' times end: {endings}" )
    if held and commit == "9b12a96": sample = os.path.dirname( max( held, key=os.path.getsize ) )

say(); say( "5. The watch that stands, run on one of those folders from a process with an empty environment" )
probe = (
    "import io, json, glob, os, sys\n"
    "from pathlib import Path\n"
    "from uhw_kernel import watch\n"
    "out = io.StringIO(); watch.watch( Path( sys.argv[ 1 ] ), 'everything', follow=False, out=out )\n"
    "rows = out.getvalue().splitlines()\n"
    "clocks = { str( json.loads( line ).get( 'timestamp', '' ) )[ 11:19 ] for path in glob.glob( sys.argv[ 1 ] + '/*.jsonl' ) for line in open( path, encoding='utf-8' ) }\n"
    "shown = [ row[ :8 ] for row in rows if row[ :2 ].isdigit() ]\n"
    "print( len( os.environ ), len( rows ), len( shown ), sum( 1 for clock in shown if clock in clocks ), rows[ 0 ][ :60 ] if rows else '' )\n" )
try:
    answer = subprocess.run( [ "/usr/bin/env", "-i", PYTHON, "-B", "-c", probe, sample ], cwd=os.path.join( HERE, "src" ), capture_output=True, text=True )
    say( f"   folder {sample.replace( os.path.expanduser( '~' ), '~' )}" )
    say( f"   variables in the environment, rows printed, rows with a clock, clocks that are a line's own: {answer.stdout.strip() or answer.stderr.strip()[ -300: ]}" )
except NameError:
    say( "   no folder from row 271's run is left to read" )
say( f"   the unit tier's tests of the watch and the command line, on the build that stands: {run( PYTHON, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests/test_watch.py', 'tests/test_cli.py', folder=os.path.join( HERE, 'src/uhw_kernel' ) ).splitlines()[ -1 ]}" )

name = os.path.join( HERE, "src/captures/out", f"row271-watch-run-read-{socket.gethostname()}-{datetime.datetime.now( ZONE ).strftime( '%Y%m%d' )}.txt" )
with open( name, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( lines ) + "\n" )
print(); print( f"written: {os.path.relpath( name, HERE )}" )
