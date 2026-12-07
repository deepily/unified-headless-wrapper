#!/usr/bin/env python3
"""
The facts behind the nine details the amendment of 2026-12-06 for rows 251, 259 and 260 set without a click (row 263 of
"Outstanding actions"). Zero tokens; it reads this checkout's build, the spec and the test VM's registry, and writes only
its own output file and a throwaway folder under the system's temporary directory. It signals no process: whether a
process exists is read from /proc.

    python3 src/captures/row263_inbound_fault_details_facts.py
"""
import glob, json, os, re, socket, subprocess, sys, tempfile, time

HERE    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
PACKAGE = os.path.join( HERE, "src/uhw_kernel" )
SPECS   = os.path.join( HERE, "src/rnd/v0.0.1/specs" )
SPEC    = os.path.join( SPECS, "2026.10.24-phase1-kernel-and-jetski-family-adapter-spec.md" )
lines   = []


def say( text="" ):
    """Ensures: the line is printed and kept for the output file."""
    print( text ); lines.append( text )


def read( path ):
    """Ensures: returns the file's text."""
    with open( path, encoding="utf-8" ) as handle: return handle.read()


def find( name, pattern, limit=6 ):
    """Ensures: says every line of the build's file that matches, with its number."""
    hits = [ ( number, line.strip() ) for number, line in enumerate( read( os.path.join( PACKAGE, name ) ).splitlines(), 1 ) if re.search( pattern, line ) ]
    for number, line in hits[ :limit ]: say( f"     {name}:{number}: {line[ :170 ]}" )
    if not hits: say( f"     {name}: no line matches {pattern!r}" )
    return hits


head = subprocess.run( [ "git", "-C", HERE, "log", "-1", "--format=%h", "--", "src/uhw_kernel" ], capture_output=True, text=True ).stdout.strip()
say( f"Row 263, the nine details of the inbound-faults amendment · {socket.gethostname()} · the build as last changed at {head}" )

say(); say( "== Nothing of the amendment is built yet" )
names  = [ "settle_row_in_passage", "build_undelivered_record", "tells_operator", "build_undelivered_card", "has_room_to_wake", "PASSAGE_STATES", "registry.row_settled", "inbox.undelivered", "can_fit_wake" ]
source = { path: read( path ) for path in glob.glob( os.path.join( PACKAGE, "**/*.py" ), recursive=True ) }
for name in names:
    files = sorted( { os.path.relpath( path, PACKAGE ) for path, text in source.items() if name in text } )
    say( f"-- {name}: {len( files )} files{': ' + ', '.join( files ) if files else ''}" )

say(); say( "== Details 1 to 3: the start, the reattach plan, the spawn's order" )
say( "-- the plan is applied in the start's preparation, and the kernel's log is opened later, in the serving:" )
find( "kernel_service.py", r"plan = apply_start_plan\(|^def prepare_service|log = SessionLog\(|^async def serve_kernel|^def is_process_alive|os\.kill\(" )
say( "-- the reattach plan's test of a living engine (a process that exists and all three descriptors handed back):" )
find( "lifecycle.py", r"if row\.process_id and alive\(|have  = all\(" )
say( "-- the spawn: the engine is started, then the state is written, then the process:" )
find( "persona_host.py", r"if await session\.start\(\) == STARTED|\"state\": session\.state\.value \} \)|await self\.record_process\( row\.persona_id, session \)|changes = \{ \"process_id\"" )
say( "-- a dismissal in a living kernel, and the write that makes a row `respinning`:" )
find( "persona_host.py", r"outcome = await self\.stop_session\( row, \"dismissal\" \)|\"state\": \"respinning\"|\"dismiss\": \{ \"status\": \"done\"" )
say( "-- the record kinds of the family `registry.` in the build today:" )
kinds = sorted( set( re.findall( r"\"(registry\.[a-z_]+)\"", "\n".join( text for path, text in source.items() if "/tests/" not in path ) ) ) - { "registry.json" } )
say( f"     {kinds}" )

say( "-- the test VM's registry, as it stands (read only):" )
registry = os.path.expanduser( "~/.lupin/kernel/registry.json" )
if os.path.exists( registry ):
    document = json.loads( read( registry ) )
    rows     = document.get( "rows", document.get( "personas", document if isinstance( document, list ) else [] ) )
    rows     = list( rows.values() ) if isinstance( rows, dict ) else rows
    states   = {}
    for row in rows: states[ row.get( "state" ) ] = states.get( row.get( "state" ), 0 ) + 1
    say( f"     {len( rows )} rows; by state: {states}; schema {document.get( 'schema_version' ) if isinstance( document, dict ) else 'not stated'}" )
    for row in rows:
        if row.get( "state" ) in ( "provisioning", "dismissing", "respinning" ):
            process = row.get( "process_id" )
            exists  = os.path.exists( f"/proc/{process}" ) if process else False
            command = read( f"/proc/{process}/comm" ).strip() if exists else None
            say( f"     {row.get( 'persona_id' )}: {row.get( 'state' )}, process_id {process}, a process of that number exists now: {exists}{' (' + command + ')' if command else ''}, conversation {'named' if row.get( 'conversation_id' ) else 'none'}, cgroup_path {'set' if row.get( 'cgroup_path' ) else 'none'}" )
else:
    say( f"     no file at {registry}" )
unit = subprocess.run( [ "systemctl", "--user", "is-active", "lupin-kernel.service" ], capture_output=True, text=True ).stdout.strip()
say( f"     the kernel's unit on this host: {unit or 'not installed'}" )

say(); say( "== Details 4 and 5: the record of a message not delivered" )
say( "-- where a frame's fault ends today:" )
find( "frame_delivery.py", r"except Exception as error|was not delivered|InboundMessage\( \*\*fields \)|fields = build_message_from_frame|catch-up recovers" )
say( "-- the writer the record goes through, and whether it waits for the write:" )
find( "persona_host.py", r"def write_persona_record|log\.append\( kind, data \)|else: self\.write_kernel_record\( kind, \{ \"persona_id\"" )
say( "-- the durable kinds today, and what `inbox.received` carries:" )
find( "session_log.py", r"^DURABLE_KINDS|^DURABLE_OWNERS" )
find( "inbox.py", r"\"inbox\.received\"", limit=3 )

say(); say( "== Detail 6: the card" )
find( "manager_advice.py", r"^CARD_LEVELS|^def build_human_card" )
find( "card_poster.py", r"def post_card|context = \{" )
say( "-- the words other cards to the human carry today (for comparison):" )
find( "session.py", r"post_alert\( f\"", limit=4 )
find( "persona_socket.py", r"word=REFUSED_WORD|^REFUSED_WORD" )

say(); say( "== Details 7 and 8: the tests' names and their gates" )
text = "\n".join( read( path ) for path in glob.glob( os.path.join( SPECS, "*.md" ) ) ) + read( os.path.join( HERE, "src/rnd/v0.0.1/01-framework.md" ) )
for family in ( "Lifecycle", "Inbox", "Capacity", "Fleet" ):
    numbers = sorted( { int( number ) for number in re.findall( family + r"-(\d+)", text ) } )
    say( f"-- {family}: the numbers the specs and the framework name: {numbers}" )
check = subprocess.run( [ "bash", os.path.join( HERE, "src/captures/t19_acceptance_phase_check.sh" ), "--check" ], capture_output=True, text=True, cwd=HERE )
say( f"-- the acceptance phase check (each test in one phase, in its spec and in the framework's table): exit {check.returncode}; {( ( check.stdout + check.stderr ).strip().splitlines() or [ '' ] )[ -1 ][ :160 ]}" )
phases = subprocess.run( [ "bash", os.path.join( HERE, "src/captures/t19_acceptance_phase_check.sh" ) ], capture_output=True, text=True, cwd=HERE ).stdout
for name in ( "Lifecycle-8", "Inbox-10", "Capacity-5" ):
    for line in phases.splitlines():
        if re.search( name + r"\b", line ): say( f"     the check's own line for {name}: {line.strip()[ :170 ]}" )

say(); say( "== Detail 9: the reference module, extracted from the spec and run" )
spec    = read( SPEC ).splitlines()
start   = next( number for number, line in enumerate( spec ) if line.startswith( "## Amendment (2026-12-06, rows 251, 259 and 260" ) )
blocks  = re.findall( r"`([a-z_]+\.py)`[^\n]*:\n\n```python\n(.*?)\n```", "\n".join( spec[ start:start + 290 ] ), re.S )
scratch = tempfile.mkdtemp( prefix="row263-facts-" )
for name, body in blocks:
    with open( os.path.join( scratch, name ), "w" ) as handle: handle.write( body + "\n" )
for name, body in blocks:
    defined = re.findall( r"^def (\w+)", body, re.M )
    label = str( len( re.findall( "def test_", body ) ) ) + " tests" if name.startswith( "test_" ) else "functions " + ", ".join( defined )
    say( f"-- {name}: {len( body.splitlines() )} lines; {label}" )
tests = [ name for name, body in blocks if name.startswith( "test_" ) ]
done  = subprocess.run( [ sys.executable, "-m", "unittest", "-q", *[ name[ :-3 ] for name in tests ] ], cwd=scratch, capture_output=True, text=True )
result = done.stderr.strip().splitlines()
say( f"-- run here: {'; '.join( line for line in result if line.startswith( ( 'Ran', 'OK', 'FAILED' ) ) )}" )

out = os.path.join( HERE, "src/captures/out", f"row263-inbound-fault-details-facts-{socket.gethostname()}-{time.strftime( '%Y%m%d' )}.txt" )
with open( out, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( lines ) + "\n" )
print( f"\nwritten: {os.path.relpath( out, HERE )}" )
