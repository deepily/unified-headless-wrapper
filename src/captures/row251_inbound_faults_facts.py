#!/usr/bin/env python3
"""
Rows 251, 259 and 260: the three faults of the inbound path. The facts the narrative states, read from this checkout's copy of
the kernel, from lupin's checkout and from the account's own kernel directory on the test VM. Zero tokens. It reads files only:
no server is asked anything, and nothing is written but the output file under src/captures/out/.

    python3 src/captures/row251_inbound_faults_facts.py

Of the account's registry it prints the first eight characters of each id, the state and four facts about the row; no name, no
sender and no text.
"""
import collections, datetime, io, json, os, re, socket, subprocess, sys, zoneinfo

HERE    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
KERNEL  = os.path.join( HERE, "src", "uhw_kernel" )
LUPIN   = os.environ.get( "LUPIN_CHECKOUT", "/mnt/lupin-data/lupin" )
BUILDER = os.environ.get( "BUILDER_CLONE", "/mnt/lupin-data/unified-headless-wrapper-builder" )
HOME    = os.path.expanduser( os.environ.get( "KERNEL_DIRECTORY", "~/.lupin/kernel" ) )
ZONE    = zoneinfo.ZoneInfo( "America/New_York" )

out = io.StringIO()

def say( text="" ):
    print( text ); out.write( text + "\n" )

def read_head( path, short=7 ):
    try:    return subprocess.run( [ "git", "-C", path, "rev-parse", f"--short={short}", "HEAD" ], capture_output=True, text=True ).stdout.strip() or "?"
    except OSError: return "?"

def read_lines( path ):
    with open( path, encoding="utf-8" ) as file: return file.read().split( "\n" )

def list_modules( with_tests=False ):
    found = []
    for folder, folders, files in os.walk( KERNEL ):
        folders[ : ] = [ name for name in folders if name != "__pycache__" and ( with_tests or name != "tests" ) ]
        found += [ os.path.join( folder, name ) for name in files if name.endswith( ".py" ) ]
    return sorted( found )

def find_uses( word, with_tests=False ):
    """Lines that hold the word as a whole word, the line that defines it and comment-only lines left out."""
    pattern, uses = re.compile( rf"(?<![A-Za-z0-9_]){re.escape( word )}(?![A-Za-z0-9_])" ), []
    for path in list_modules( with_tests ):
        for number, line in enumerate( read_lines( path ), 1 ):
            stripped = re.sub( r"\s{2,}#.*$", "", line ).strip()                 # a trailing comment is no use of the word
            if not pattern.search( stripped ) or stripped.startswith( "#" ) or re.match( rf"(async )?def {re.escape( word )}\b", stripped ): continue
            uses.append( ( os.path.relpath( path, KERNEL ), number, stripped ) )
    return uses

def is_code( path, number ):
    """True when the line stands outside every docstring of its file (an odd count of triple quotes above it means inside one)."""
    return "".join( read_lines( path )[ : number - 1 ] ).count( '"""' ) % 2 == 0 and '"""' not in read_lines( path )[ number - 1 ]

def show_calls( word ):
    calls = [ use for use in find_uses( word ) if is_code( os.path.join( KERNEL, use[ 0 ] ), use[ 1 ] ) and "(" in use[ 2 ].split( word, 1 )[ 1 ][ : 2 ] ]
    named = [ use for use in find_uses( word ) if use not in calls and is_code( os.path.join( KERNEL, use[ 0 ] ), use[ 1 ] ) ]
    tests = len( find_uses( word, with_tests=True ) ) - len( find_uses( word ) )
    say( f"-- {word}: called {len( calls )} time(s) outside the tests; named without a call {len( named )} time(s); lines in the tests {tests}" )
    for name, number, line in calls: say( f"     call   {name}:{number}: {line[ :150 ]}" )
    for name, number, line in named: say( f"     named  {name}:{number}: {line[ :150 ]}" )

def find_line( name, text, nth=1 ):
    seen = 0
    for number, line in enumerate( read_lines( os.path.join( KERNEL, name ) ), 1 ):
        if text in line:
            seen += 1
            if seen == nth: return number
    return None

def find_block( name, opening ):
    """( first, last ) line numbers of the function or method whose `def` line holds `opening`."""
    lines = read_lines( os.path.join( KERNEL, name ) )
    first = next( number for number, line in enumerate( lines, 1 ) if opening in line )
    indent = len( lines[ first - 1 ] ) - len( lines[ first - 1 ].lstrip() )
    last = first
    for number in range( first + 1, len( lines ) + 1 ):
        line = lines[ number - 1 ]
        if line.strip() and len( line ) - len( line.lstrip() ) <= indent and not line.lstrip().startswith( ")" ): break
        if line.strip(): last = number
    return first, last

now = datetime.datetime.now( ZONE )
say( f"rows 251, 259 and 260 · the inbound faults · {now:%Y-%m-%d %H:%M %Z} · {socket.gethostname().split( '.' )[ 0 ]}" )
say( f"this repository {read_head( HERE )} · lupin {read_head( LUPIN, 10 )} · the builder's clone {read_head( BUILDER )}" )
ahead = subprocess.run( [ "git", "-C", BUILDER, "rev-list", "--count", "origin/wip-v0.0.1-2026.10.15-planning-prep..HEAD" ], capture_output=True, text=True ).stdout.strip()
changed = subprocess.run( [ "git", "-C", BUILDER, "diff", "--stat", "origin/wip-v0.0.1-2026.10.15-planning-prep", "HEAD", "--", "src/uhw_kernel" ], capture_output=True, text=True ).stdout.strip().split( "\n" )[ -1 ].strip()
say( f"the builder's clone is {ahead} commit(s) ahead of the pushed branch; in src/uhw_kernel: {changed or 'no difference'}" )
say( "every line number below is of this repository's copy of the kernel, the pushed branch" )

say(); say( "== 1. The registry's states, and which hold a socket (row 251)" )
states = re.search( r"^STATES\s*=\s*\(([^)]*)\)", "\n".join( read_lines( os.path.join( KERNEL, "registry.py" ) ) ), re.M ).group( 1 )
states = [ word.strip().strip( '"' ) for word in states.split( "," ) if word.strip() ]
say( f"-- registry.py:{find_line( 'registry.py', 'STATES ' )}: {len( states )} states: {', '.join( states )}" )
first, last = find_block( "socket_admission.py", "def holds_socket" )
say( f"-- socket_admission.py:{first} to {last}, holds_socket; its return line:" )
for number in range( first, last + 1 ):
    line = read_lines( os.path.join( KERNEL, "socket_admission.py" ) )[ number - 1 ]
    if line.strip().startswith( "return" ): say( f"     {number}: {line.strip()}" )
sys.path.insert( 0, os.path.join( HERE, "src" ) )
try:
    from uhw_kernel.socket_admission import holds_socket
    holders = [ state for state in states if holds_socket( state ) ]
    say( f"-- states for which it answers True: {len( holders )} of {len( states )}: {', '.join( holders )}" )
except Exception as error:
    say( f"-- holds_socket could not be imported here: {type( error ).__name__}: {error}" )
say( "-- where a row's state is written `provisioning`, `hibernated`, `dismissing`, `respinning` (outside the tests, code lines only):" )
for word in ( "provisioning", "hibernated", "dismissing", "respinning" ):
    writes = [ use for use in find_uses( '"' + word + '"' ) if is_code( os.path.join( KERNEL, use[ 0 ] ), use[ 1 ] ) and re.search( '"?state"?\\s*[:=]\\s*"' + word + '"', use[ 2 ] ) ]
    say( f"     {word}: {len( writes )} line(s)" )
    for name, number, line in writes: say( f"       {name}:{number}: {line[ :140 ]}" )
say( f"-- a new row's state is the record's own default: registry.py:{find_line( 'registry.py', 'state               : str         = ' )}: {read_lines( os.path.join( KERNEL, 'registry.py' ) )[ find_line( 'registry.py', 'state               : str         = ' ) - 1 ].strip()}" )
first, last = find_block( "persona_host.py", "async def provision" )
state_line  = find_line( "persona_host.py", 'self.registry.update_row( row.persona_id, { "state": session.state.value } )' )
say( f"-- persona_host.py:{first} to {last}, provision: the manifest is written at line {find_line( 'persona_host.py', 'write_rendered_manifest( self.get_persona_directory' )}, the engine started at line {find_line( 'persona_host.py', 'if await session.start() == STARTED' )}, the row's state written at line {state_line}" )
first, last = find_block( "persona_host.py", "def start_open_sockets" )
say( f"-- persona_host.py:{first} to {last}, start_open_sockets; called at kernel_service.py:{find_line( 'kernel_service.py', 'host.start_open_sockets()' )}" )
first, last = find_block( "lifecycle.py", "def plan_reattach" )
body = read_lines( os.path.join( KERNEL, "lifecycle.py" ) )[ first - 1 : last ]
quoted = [ '"' + word + '"' for word in states if word != "closed" ]
naming = sum( 1 for line in body if any( word in line for word in quoted ) )
say( f"-- lifecycle.py:{first} to {last}, plan_reattach; lines of it that name a state other than `closed`: {naming}" )

say(); say( "== 2. A wake that fails, and what the socket's path does with the message (row 259)" )
first, last = find_block( "persona_host.py", "async def wake_session" )
say( f"-- persona_host.py:{first} to {last}, wake_session; it loads the manifest at line {find_line( 'persona_host.py', 'load_manifest( os.path.join( self.get_persona_directory' )}" )
first, last = find_block( "persona_host.py", "async def deliver( self, row, message" )
say( f"-- persona_host.py:{first} to {last}, deliver; the wake is line {find_line( 'persona_host.py', 'if woken: session = await self.wake_session( row )' )}; no `except` in it: {not any( line.strip().startswith( 'except' ) for line in read_lines( os.path.join( KERNEL, 'persona_host.py' ) )[ first - 1 : last ] )}" )
first, last = find_block( "frame_delivery.py", "async def deliver_frame" )
body = read_lines( os.path.join( KERNEL, "frame_delivery.py" ) )[ first - 1 : last ]
say( f"-- frame_delivery.py:{first} to {last}, deliver_frame; its `except` and what follows:" )
for offset, line in enumerate( body ):
    if line.strip().startswith( "except" ):
        for number in range( first + offset, last + 1 ): say( f"     {number}: {read_lines( os.path.join( KERNEL, 'frame_delivery.py' ) )[ number - 1 ].strip()[ :170 ]}" )
whole = read_lines( os.path.join( KERNEL, "frame_delivery.py" ) )
writers = sum( 1 for line in whole if re.search( r"write_persona_record|write_kernel_record|\.record\(", line ) )
say( f"-- lines of frame_delivery.py that write a record (`write_persona_record`, `write_kernel_record`, `.record(`): {writers}" )
say( f"-- lines of frame_delivery.py that print to standard error: {sum( 1 for line in whole if 'file=sys.stderr' in line )}" )
say( "-- the same hand-over on the two other paths into `deliver`:" )
first, last = find_block( "persona_host.py", "async def deliver_pulled" )
say( f"     the catch-up: persona_host.py:{first} to {last}, deliver_pulled (a fault is raised to the catch-up)" )
say( f"     the control API: api.py:{find_line( 'api.py', 'queued_position = await services.deliver( row, message )' )} (a fault is raised to the route's caller)" )
say( "-- what the catch-up fetches (persona_socket.py: the one line that asks, and every `pull_` method of the file):" )
for number, line in enumerate( read_lines( os.path.join( KERNEL, "persona_socket.py" ) ), 1 ):
    if "await asyncio.gather( self.pull_" in line or re.match( r"async def pull_", line.strip() ): say( f"     {number}: {line.strip()[ :170 ]}" )
say( "-- Lupin's answer to the web client when a listener's socket took the message (notifications.py):" )
door = os.path.join( LUPIN, "src", "cosa", "rest", "routers", "notifications.py" )
for number, line in enumerate( read_lines( door ), 1 ):
    if '"delivered_via_listener"' in line or 'if dispatch_result[ "listener_delivered" ]' in line or "_update_notification_state_sync, db_notification_id, \"delivered\"" in line:
        say( f"     {number}: {line.strip()[ :150 ]}" )

say(); say( "== 3. The checks before a wake (row 260)" )
for word in ( "can_fit_wake", "defer_wake", "count_fitting", "check_admission", "build_resume_deferred_record", "build_deferred_wake_record", "gate_turn", "allow_launch" ):
    show_calls( word )
say( "-- calls that pass `is_wake` (outside the tests):" )
uses = [ use for use in find_uses( "is_wake" ) if is_code( os.path.join( KERNEL, use[ 0 ] ), use[ 1 ] ) ]
for name, number, line in uses: say( f"     {name}:{number}: {line[ :150 ]}" )
say( f"     {len( uses )} line(s)" )
say( "-- every writer of `session.resume_deferred` outside the tests, with the reason it writes:" )
for name, number, line in find_uses( '"session.resume_deferred"' ):
    if is_code( os.path.join( KERNEL, name ), number ) and ( "record" in line ): say( f"     {name}:{number}: {line[ :170 ]}" )
first, last = find_block( "control_api.py", "def decide_send_disposition" )
worded    = find_line( "api.py", "disposition = decide_send_disposition" )
delivered = find_line( "api.py", "queued_position = await services.deliver( row, message )" )
testing   = sum( 1 for line in read_lines( os.path.join( KERNEL, "api.py" ) )[ worded : delivered - 1 ] if re.search( r"if .*disposition", line ) )
say( f"-- control_api.py:{first} to {last}, decide_send_disposition; the send route, api.py:{worded} (the word) and api.py:{delivered} (the delivery); lines between them that test the word: {testing}" )

say(); say( f"== 4. The account's own registry on this host ({HOME}/registry.json)" )
path = os.path.join( HOME, "registry.json" )
if not os.path.exists( path ):
    say( "-- no registry here" )
else:
    rows = json.load( open( path, encoding="utf-8" ) ).get( "rows" )
    rows = list( rows.values() ) if isinstance( rows, dict ) else rows
    written = datetime.datetime.fromtimestamp( os.path.getmtime( path ), ZONE )
    say( f"-- last written {written:%Y-%m-%d %H:%M %Z}; {len( rows )} row(s)" )
    by_state = collections.Counter( row.get( "state" ) for row in rows )
    say( "-- by state: " + ", ".join( f"{state} {count}" for state, count in sorted( by_state.items() ) ) )
    open_rows = [ row for row in rows if row.get( "state" ) != "closed" ]
    say( f"-- not closed: {len( open_rows )}; each would be given a socket at the next start. Of them:" )
    without = 0
    for row in open_rows:
        identifier = str( row.get( "persona_id" ) )
        manifest   = os.path.exists( os.path.join( HOME, "personas", identifier, "manifest.yaml" ) )
        process    = row.get( "process_id" )
        alive      = process is not None and os.path.exists( f"/proc/{process}" )
        without   += 0 if manifest else 1
        say( f"     {identifier[ :8 ]}  state {row.get( 'state' ):<14} spawn {str( ( row.get( 'spawn' ) or {} ).get( 'status' ) ):<12} manifest {'yes' if manifest else 'NO ':<4} process {'none' if process is None else ( 'alive' if alive else 'gone' )}" )
    say( f"-- not closed and with no rendered manifest (a wake of it raises): {without}" )
running = subprocess.run( [ "pgrep", "-af", "python.* -m uhw_kernel" ], capture_output=True, text=True ).stdout.strip().split( "\n" )
say( f"-- kernel processes running now: {len( [ line for line in running if line ] )}" )
unit = subprocess.run( [ "systemctl", "--user", "is-enabled", "lupin-kernel" ], capture_output=True, text=True )
say( f"-- the unit `lupin-kernel` under this account: {( unit.stdout.strip() or unit.stderr.strip() or 'no answer' )[ :100 ]}" )

folder = os.path.join( HERE, "src", "captures", "out" )
os.makedirs( folder, exist_ok=True )
target = os.path.join( folder, f"row251-inbound-faults-facts-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt" )
with open( target, "w", encoding="utf-8" ) as file: file.write( out.getvalue() )
print( f"\nwritten: {os.path.relpath( target, HERE )}" )
