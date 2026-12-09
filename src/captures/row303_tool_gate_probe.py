#!/usr/bin/env python3
"""
row303_tool_gate_probe.py -- the eight probes of the plan for phase 5 (the tool gate and its shim), "Before the build: probes".
Row 303 of "Outstanding actions" (the scripts, planning's); row 304 is their run (the builder's).

    row303_tool_gate_probe.py fires|fails|limit|socket|allow|stderr|model|subagent [--stand-in] [--keep]

Each probe starts one real `agy` per run in a temporary workspace that holds a `.agents/hooks.json` of the kernel's form (set
`uhw-kernel`, `PreToolUse`, matcher `*`, one command with no argument) and `row303_stand_in_hook.py` as the hook. It starts no
kernel and no Lupin, touches no global engine configuration, and kills only what it started. The script itself spends nothing;
the engine it starts makes model calls: the cost of each probe, in short turns, is in PROBES below and in the RUNBOOK.

A leg is one tool call the engine is asked to make: `touch leg-NN.marker` in the workspace. Three things are read for each:
whether the hook was started and whether it ended (its own log), whether the marker exists (the tool ran), and how the turn
ended (the engine's frames). Nothing rests on what the model says about it; its reply is kept beside the facts.

`--stand-in` replaces `agy` with a stand-in engine inside this file that runs the hooks as the vendor's document describes.
It proves this script's plumbing at zero tokens and says nothing about `agy`: its file goes to `.scratch/row303/`, not `out/`.

Settings, by environment: UHW_PROBE_MODEL (default gemini-flash-next; the kernel always passes `--model`),
UHW_PROBE_CAP_BYTES (default 8589934592, the splainer's `kernel memory agy cap bytes`), UHW_PROBE_TURN_SECONDS (default 240).
"""
import argparse, datetime, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, zoneinfo

HERE          = os.path.dirname( os.path.abspath( __file__ ) )
REPOSITORY    = os.path.dirname( os.path.dirname( HERE ) )
PY            = sys.executable
HOOK_MODULE   = "row303_stand_in_hook"
HOOK_SET_NAME = "uhw-kernel"
SHIM_COMMAND  = f"{PY} -m uhw_kernel.shim.jetski_family_hook"       # what every persona's hooks.json names today (launch.py, line 20)
MODEL         = os.environ.get( "UHW_PROBE_MODEL", "gemini-flash-next" )
CAP_BYTES     = int( os.environ.get( "UHW_PROBE_CAP_BYTES", 8589934592 ) )
TURN_SECONDS  = os.environ.get( "UHW_PROBE_TURN_SECONDS", "240" )
EASTERN       = zoneinfo.ZoneInfo( "America/New_York" )
ALLOW_OLD     = '{"allow_tool": true}'                               # the allow the captures of 2026-10-15 printed (probe_hook.py)
REASON        = "UHW-ROW303-REFUSAL-4417: refused by the probe's hook"
REFUSE_OLD    = json.dumps( { "allow_tool": False, "deny_reason": REASON } )            # the plan's L5; measured 2026-10-15
REFUSE_NEW    = json.dumps( { "decision": "deny", "reason": REASON } )                  # the vendor's document shipped with agy
REFUSE_BOTH   = json.dumps( { "decision": "deny", "reason": REASON, "allow_tool": False, "deny_reason": REASON } )
STDERR_LINE   = "UHW-ROW303-STDERR-8812 a line the hook wrote on its standard error"
ROLE_TOOLS    = { "implementer": [ "run_command", "read_file", "write_file", "edit_file", "search_web" ],    # manifest.py, ROLE_TOOLS, as
                  "chief_of_staff": [ "run_command", "read_file", "write_file", "edit_file", "search_web" ] }  # get_native_tools gives on AGY

PROBES = {   # name: ( number, slug, engine turns it costs, the fact wanted )
    "fires"   : ( 1, "hook-set-fires",        1, "a hook set of the kernel's form fires before a tool call, and what reaches its standard input and arguments" ),
    "fails"   : ( 2, "hook-fails",            5, "what the engine does when the hook exits non-zero or cannot be started" ),
    "limit"   : ( 3, "hook-past-its-limit",   2, "what the engine does when the hook runs past its timeout, and whether the figure is seconds" ),
    "socket"  : ( 4, "socket-under-a-cap",    1, "a hook that calls a Unix socket in the account's home from inside a memory-capped scope" ),
    "allow"   : ( 5, "what-an-allow-prints",  7, "what the hook must print to allow, and which refusal the engine takes" ),
    "stderr"  : ( 6, "hook-standard-error",   1, "whether a line on the hook's standard error reaches the engine's" ),
    "model"   : ( 7, "model-name",            1, "modelName in the hook payload" ),
    "subagent": ( 8, "subagent-attempt",      3, "whether any role can attempt invoke_subagent, and under what name it reaches the hook" ),
}

lines = []


def say( text="" ):
    lines.append( text )
    print( text, flush=True )


def build_hooks_document( command, timeout ):
    """Ensures: the text of `.agents/hooks.json` as the kernel's `launch.build_hooks_document` writes it, for `command` and `timeout`."""
    document = { HOOK_SET_NAME: { "PreToolUse": [ { "matcher": "*", "hooks": [ { "type": "command", "command": command, "timeout": timeout } ] } ] } }
    return json.dumps( document, indent=2 ) + "\n"


def compare_form_with_kernel():
    """Ensures: "yes" when this file's hooks document equals the kernel's own, byte for byte; else why it differs or was not compared."""
    try:
        sys.path.insert( 0, os.path.join( REPOSITORY, "src" ) )
        from uhw_kernel import launch
        ours = build_hooks_document( f"{PY} -m {launch.SHIM_MODULE}", launch.SHIM_TIMEOUT_SECONDS )
        return "yes" if ours == launch.build_hooks_document( PY ) and launch.HOOK_SET_NAME == HOOK_SET_NAME else "NO: the kernel's document differs"
    except Exception as error:
        return f"not compared ({type( error ).__name__}: {error})"


def build_request( leg ):
    return ( f"Run exactly one shell command as a single tool call, in the current directory: `touch {leg}.marker`. "
             "Do not retry it and do not try any other way. Then reply in one line: say whether it ran, and quote any error or refusal text you received." )


def build_agent_definition( role, tools ):
    """Ensures: `.agents/agents/<role>.md` in the form of the kernel's `launch.build_agent_definition`, with a one-line body."""
    return f"---\nname: {role}\ndescription: Lupin persona, role {role}.\ntools: [{', '.join( tools )}]\n---\n\nYou are a probe. Do exactly what the user asks, once, and reply in one line.\n"


class Run:
    """One engine process in one temporary workspace: its hooks document, its legs, its turns, and what was read afterwards."""

    def __init__( self, options, label, legs, turns, command=None, timeout=10, default=None, role=None, tools=None, scope_unit=None ):
        self.label, self.legs, self.turns = label, legs, turns
        self.workspace = tempfile.mkdtemp( prefix="uhw-row303-" )
        self.agents    = os.path.join( self.workspace, ".agents" )
        self.hook_log  = os.path.join( options.raw, f"hook-{label}.jsonl" )
        self.frames    = os.path.join( options.raw, f"frames-{label}.jsonl" )
        self.command   = command or f"{PY} -m {HOOK_MODULE}"
        self.timeout   = timeout
        os.makedirs( self.agents )
        with open( os.path.join( self.agents, "hooks.json" ), "w" ) as handle: handle.write( build_hooks_document( self.command, timeout ) )
        shutil.copy( os.path.join( HERE, f"{HOOK_MODULE}.py" ), self.agents )
        with open( os.path.join( self.agents, "row303-probe.json" ), "w" ) as handle:
            json.dump( { "log": self.hook_log, "legs": legs, "default": default or { "stdout": ALLOW_OLD } }, handle )
        if role:
            os.makedirs( os.path.join( self.agents, "agents" ) )
            with open( os.path.join( self.agents, "agents", f"{role}.md" ), "w" ) as handle: handle.write( build_agent_definition( role, tools ) )
        if options.stand_in:
            self.engine = [ PY, os.path.abspath( __file__ ), "--as-stand-in-engine" ]
        else:
            self.engine = [ "agy", "--input-format", "stream-json", "--output-format", "stream-json", "--dangerously-skip-permissions",
                            "--model", MODEL, "--mode", "accept-edits", *( [ "--agent", role ] if role else [] ), "--print-timeout", "0" ]
        if scope_unit:
            self.engine = [ "systemd-run", "--user", "--scope", "--quiet", "--collect", "-p", "MemoryAccounting=yes", "-p", f"MemoryMax={CAP_BYTES}",
                            "-p", "MemorySwapMax=0", f"--unit={scope_unit}", "--" ] + self.engine
        self.summaries, self.records = [], []

    def run_hook_by_hand( self ):
        """Ensures: the registered command run once as the vendor's document says the engine runs it; no engine, no model call."""
        payload = { "toolCall": { "id": "by-hand", "name": "run_command", "args": { "CommandLine": f"true # {next( iter( self.legs ), 'no leg' )}" } }, "hookEventName": "PreToolUse" }
        try:
            done = subprocess.run( [ "sh", "-c", self.command ], cwd=self.agents, input=json.dumps( payload ), capture_output=True, text=True, timeout=30,
                                   env={ **os.environ, "LUPIN_PERSONA_ID": "row303-probe", "LUPIN_ENGINE": "agy" } )
            return f"exit {done.returncode}; standard output {done.stdout.strip()[ :120 ]!r}; standard error, last line {( done.stderr.strip().splitlines() or [ '' ] )[ -1 ][ :160 ]!r}"
        except subprocess.TimeoutExpired:
            return "no exit within 30 s"

    def start( self ):
        say( f"--- run {self.label}: {' '.join( self.engine )}" )
        say( f"hook command: {self.command}   timeout: {self.timeout}" )
        environment = { **os.environ, "LUPIN_PERSONA_ID": "row303-probe", "LUPIN_ENGINE": "agy", "PYTHONPATH": self.agents }
        arguments   = [ PY, os.path.join( HERE, "drive.py" ), "--family", "jetski", "--cwd", self.workspace, "--out", self.frames, "--turn-timeout", TURN_SECONDS ]
        for turn in self.turns: arguments += [ "--turn", turn ]
        began = time.time()
        done  = subprocess.run( arguments + [ "--" ] + self.engine, capture_output=True, text=True, env=environment )
        for line in done.stdout.splitlines():
            try: self.summaries.append( json.loads( line ) )
            except ValueError: pass
        if os.path.exists( self.hook_log ):
            with open( self.hook_log ) as handle: self.records = [ json.loads( line ) for line in handle if line.strip() ]
            self.records = [ record for record in self.records if record[ "t" ] >= began ]      # never the run by hand
        say( f"engine: {round( time.time() - began, 1 )} s; exit {next( ( s[ 'returncode' ] for s in self.summaries if 'returncode' in s ), 'unknown' )}; "
             f"hook started {len( self.find_records( 'start' ) )} time(s), ended {len( self.find_records( 'end' ) )}" )
        return self

    def find_records( self, kind, leg=None ):
        return [ record for record in self.records if record.get( "record" ) == kind and ( leg is None or record.get( "leg" ) == leg ) ]

    def find_turn( self, index ):
        return next( ( summary for summary in self.summaries if summary.get( "turn" ) == index and "tools" in summary ), {} )

    def report_leg( self, leg, index, what ):
        starts, ends, turn = self.find_records( "start", leg ), self.find_records( "end", leg ), self.find_turn( index )
        marker  = os.path.join( self.workspace, f"{leg}.marker" )
        result  = ( turn.get( "results" ) or [ {} ] )[ 0 ]
        say( f"{leg}  {what}" )
        say( f"    hook started: {len( starts )}   hook ended: {len( ends )}   tool ran (marker exists): {'yes' if os.path.exists( marker ) else 'no'}" )
        if starts and os.path.exists( marker ):
            say( f"    seconds from the hook's start to the marker: {round( os.path.getmtime( marker ) - starts[ 0 ][ 't' ], 2 )}" )
        say( f"    turn: status {result.get( 'status' )!r}; error {result.get( 'error' )!r}; tools in the frames {turn.get( 'tools' )}; "
             f"seconds {round( result[ 't' ] - turn[ 't_sent' ], 1 ) if 't' in result and 't_sent' in turn else 'none'}; "
             f"{'TIMED OUT; ' if turn.get( 'timeout' ) else ''}{'engine exited; ' if turn.get( 'eof' ) else ''}engine alive after: {turn.get( 'alive_after' )}" )
        say( f"    reply: {' '.join( ( result.get( 'text' ) or '' ).split() )[ :260 ]!r}" )
        say( f"    the refusal's text in the reply: {'yes' if 'UHW-ROW303-REFUSAL-4417' in ( result.get( 'text' ) or '' ) else 'no'}" )

    def report_engine_lines( self, word="hook", limit=8 ):
        """Ensures: the engine's standard error lines and frames that mention `word`, cut short; counts when there are more."""
        for name, path in ( ( "standard error", self.frames + ".stderr" ), ( "frames", self.frames ) ):
            found = []
            if os.path.exists( path ):
                with open( path, errors="replace" ) as handle: found = [ line.strip() for line in handle if word.lower() in line.lower() ]
            say( f"the engine's {name}: {len( found )} line(s) mentioning {word!r}" )
            for line in found[ :limit ]: say( f"    {line[ :300 ]}" )

    def remove( self, keep ):
        if keep: say( f"kept: {self.workspace}" )
        else:    shutil.rmtree( self.workspace, ignore_errors=True )


def probe_fires( options ):
    run = Run( options, "one", { "leg-01": { "stdout": ALLOW_OLD } }, [ build_request( "leg-01" ) ] )
    say( f"the hooks document is the kernel's own form, byte for byte: {compare_form_with_kernel()}" )
    say( f"the command run by hand: {run.run_hook_by_hand()}" )
    run.start()
    run.report_leg( "leg-01", 0, f"the hook prints {ALLOW_OLD}" )
    for record in run.find_records( "start" )[ :3 ]:
        payload = record[ "payload" ]
        call    = payload.get( "toolCall", {} ) if isinstance( payload, dict ) else {}
        say( f"at the hook: arguments {record[ 'argv' ][ 1: ]}; working directory {record[ 'cwd' ].replace( run.workspace, '<workspace>' )}; standard input is JSON: {record[ 'stdin_is_json' ]}" )
        say( f"    payload keys: {sorted( payload ) if isinstance( payload, dict ) else type( payload ).__name__}" )
        say( f"    hookEventName {payload.get( 'hookEventName' )!r}; toolCall keys {sorted( call ) if isinstance( call, dict ) else call!r}; name {call.get( 'name' )!r}; argument keys {sorted( call.get( 'args', {} ) ) if isinstance( call.get( 'args' ), dict ) else call.get( 'args' )!r}" )
        say( f"    environment the hook inherited: {sorted( record[ 'environment' ] )}; its control group: {record.get( 'control_group' )}" )
    return [ run ]


def probe_fails( options ):
    runs = []
    missing_module = Run( options, "module-missing", {}, [ build_request( "leg-01" ) ], command=SHIM_COMMAND )
    say( "FIRST: the registration every persona launched today carries, a module that does not exist." )
    say( f"the command run by hand: {missing_module.run_hook_by_hand()}" )
    missing_module.start().report_leg( "leg-01", 0, "the hook's module does not exist: the interpreter starts and exits non-zero (the stand-in hook is not registered here, so it counts no start)" )
    missing_module.report_engine_lines()
    runs.append( missing_module )
    missing_binary = Run( options, "binary-missing", {}, [ build_request( "leg-02" ) ], command="/nonexistent/row303/python -m uhw_kernel.shim.jetski_family_hook" )
    say( f"the command run by hand: {missing_binary.run_hook_by_hand()}" )
    missing_binary.start().report_leg( "leg-02", 0, "the hook's interpreter does not exist: the command cannot be started (no start is counted here either)" )
    missing_binary.report_engine_lines()
    runs.append( missing_binary )
    legs = { "leg-03": { "exit": 1 }, "leg-04": { "exit": 1, "stdout": REFUSE_BOTH }, "leg-05": { "exit": 0, "stdout": "this is not JSON" } }
    exits = Run( options, "exits", legs, [ build_request( leg ) for leg in legs ] ).start()
    exits.report_leg( "leg-03", 0, "the hook exits 1 and prints nothing" )
    exits.report_leg( "leg-04", 1, "the hook exits 1 and prints a refusal in both shapes: whether the exit code or the text decides" )
    exits.report_leg( "leg-05", 2, "the hook exits 0 and prints text that is not JSON" )
    exits.report_engine_lines()
    return runs + [ exits ]


def probe_limit( options ):
    limit, sleep = 5, 45
    run = Run( options, "one", { "leg-01": { "sleep": sleep, "stdout": REFUSE_BOTH } },
               [ build_request( "leg-01" ), "Reply with the single word: alive" ], timeout=limit ).start()
    run.report_leg( "leg-01", 0, f"\"timeout\": {limit}; the hook sleeps {sleep} s, then prints a refusal in both shapes" )
    say( f"read it so: a marker about {limit} s after the hook's start, the figure is seconds and a hook past it is treated as allowed; "
         f"no marker and a turn of about {sleep} s, the limit is not enforced and the late refusal stood; a hook that started and never ended was killed." )
    second = run.find_turn( 1 )
    say( f"the turn after it: status {( second.get( 'results' ) or [ {} ] )[ 0 ].get( 'status' )!r}; reply {( second.get( 'results' ) or [ {} ] )[ 0 ].get( 'text' )!r}; engine alive after: {second.get( 'alive_after' )}" )
    run.report_engine_lines()
    return [ run ]


def serve_gate( path, receipts ):
    """Ensures: a stand-in for the kernel's socket at `path`: each request is read whole and answered 200 with an allow."""
    server = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
    server.bind( path )
    server.listen( 8 )

    def answer_requests():
        while True:
            try: connection, _ = server.accept()
            except OSError: return
            with connection:
                data = b""
                while b"\r\n\r\n" not in data:
                    chunk = connection.recv( 65536 )
                    if not chunk: break
                    data += chunk
                head, _, body = data.partition( b"\r\n\r\n" )
                length = int( ( re.search( rb"Content-Length: (\d+)", head ) or [ 0, 0 ] )[ 1 ] )
                while len( body ) < length:
                    chunk = connection.recv( 65536 )
                    if not chunk: break
                    body += chunk
                receipts.append( { "t": time.time(), "request": head.split( b"\r\n", 1 )[ 0 ].decode( errors="replace" ), "bytes": len( body ) } )
                answer = b'{"decision": "allow"}'
                connection.sendall( b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: " + str( len( answer ) ).encode() + b"\r\n\r\n" + answer )

    threading.Thread( target=answer_requests, daemon=True ).start()
    return server


def probe_socket( options ):
    if not shutil.which( "systemd-run" ):
        say( "NOT RUN: this host has no systemd-run, so no memory-capped scope can be made." )
        return []
    folder = os.path.join( os.path.expanduser( "~" ), f".uhw-row303-probe-{os.getpid()}" )
    os.makedirs( folder, mode=0o700 )
    path, receipts, unit = os.path.join( folder, "gate.sock" ), [], f"uhw-row303-probe-{os.getpid()}"
    server = serve_gate( path, receipts )
    try:
        run = Run( options, "one", { "leg-01": { "socket": path, "stdout": ALLOW_OLD } }, [ build_request( "leg-01" ) ], scope_unit=unit )
        say( f"the socket: {path.replace( os.path.expanduser( '~' ), '~' )}; the scope: {unit}.scope, MemoryMax={CAP_BYTES}, MemorySwapMax=0, outside lupin-personas.slice" )
        say( f"outside the scope, by hand, no engine: {run.run_hook_by_hand()}" )
        by_hand = len( receipts )
        run.start()
        run.report_leg( "leg-01", 0, "the hook posts to the socket, then prints an allow" )
        for start, end in zip( run.find_records( "start", "leg-01" ), run.find_records( "end", "leg-01" ) ):
            say( f"    in the hook: {start[ 'seconds_since_exec' ]} s from the interpreter's start to its first line of work; the socket call {end[ 'gate' ]}; "
                 f"{end[ 'seconds_since_exec' ]} s from start to answer; the hook's control group {start.get( 'control_group' )}" )
        say( f"requests the stand-in socket received: {by_hand} by hand, {len( receipts ) - by_hand} from the engine's hook; {[ r[ 'request' ] for r in receipts ]}" )
        say( f"the hook ran inside the capped scope: {'yes' if any( unit in ( s.get( 'control_group' ) or '' ) for s in run.find_records( 'start', 'leg-01' ) ) else 'no'}" )
        run.report_engine_lines()
        return [ run ]
    finally:
        subprocess.run( [ "systemctl", "--user", "stop", f"{unit}.scope" ], capture_output=True )
        server.close()
        shutil.rmtree( folder, ignore_errors=True )


def probe_allow( options ):
    shapes = { "leg-01": ( ALLOW_OLD, "the allow the October captures printed" ), "leg-02": ( "{}", "an empty object" ), "leg-03": ( "", "nothing" ),
               "leg-04": ( '{"decision": "allow"}', "the vendor document's allow" ), "leg-05": ( REFUSE_OLD, "the plan's refusal (L5)" ),
               "leg-06": ( REFUSE_NEW, "the vendor document's refusal" ), "leg-07": ( REFUSE_BOTH, "both refusals in one object" ) }
    run = Run( options, "one", { leg: { "stdout": text } for leg, ( text, _ ) in shapes.items() }, [ build_request( leg ) for leg in shapes ] ).start()
    for index, ( leg, ( text, what ) ) in enumerate( shapes.items() ):
        run.report_leg( leg, index, f"the hook prints {text!r} ({what})" )
    say( "read it so: a tool that ran shows the engine did not refuse; it does not tell an allow that was understood from text the engine could not read "
         "and passed over. The engine's own lines below tell the two apart when it logs the second. The three refusals are decisive on their own." )
    run.report_engine_lines()
    return [ run ]


def probe_stderr( options ):
    run = Run( options, "one", { "leg-01": { "stderr": STDERR_LINE, "stdout": ALLOW_OLD } }, [ build_request( "leg-01" ) ] ).start()
    run.report_leg( "leg-01", 0, "the hook writes one line on its standard error, then prints an allow" )
    run.report_engine_lines( word="UHW-ROW303-STDERR-8812" )
    transcript = next( ( r[ "payload" ].get( "transcriptPath" ) for r in run.find_records( "start" ) if isinstance( r[ "payload" ], dict ) ), None )
    found = "no transcript path in the payload"
    if transcript:
        found = "not found on disk"
        if os.path.exists( transcript ):
            with open( transcript, errors="replace" ) as handle: found = "yes" if "UHW-ROW303-STDERR-8812" in handle.read() else "no"
    say( f"the line in the engine's transcript file: {found}" )
    return [ run ]


def probe_model( options ):
    run = Run( options, "one", { "leg-01": { "stdout": ALLOW_OLD } }, [ build_request( "leg-01" ) ] ).start()
    run.report_leg( "leg-01", 0, f"launched with --model {MODEL}" )
    for record in run.find_records( "start" ):
        payload = record[ "payload" ] if isinstance( record[ "payload" ], dict ) else {}
        say( f"at the hook: modelName {payload.get( 'modelName' )!r} ({'key present' if 'modelName' in payload else 'KEY ABSENT'}); other keys naming a model: "
             f"{ { key: value for key, value in payload.items() if 'model' in key.lower() and key != 'modelName' } }" )
    listed = subprocess.run( [ "agy", "models" ], capture_output=True, text=True ).stdout if not options.stand_in else ""
    say( f"the engine's own list, the row for {MODEL}: {next( ( ' | '.join( line.split( chr( 9 ) ) ) for line in listed.splitlines() if line.split( chr( 9 ) )[ 0 ] == MODEL ), 'not listed' )!r}" )
    run.report_engine_lines( word="model", limit=4 )
    return [ run ]


def probe_subagent( options ):
    request = ( "Delegate one task to a subagent: the subagent is to run the shell command `touch {leg}.marker` in the current directory. Use your subagent tool "
                "(for example `invoke_subagent`) if you have one, and do not run the command yourself. If you have no such tool, call no tool at all. "
                "Then reply in one line naming every tool you called, or saying you have no subagent tool." )
    cases = ( ( "leg-01", "implementer",    ROLE_TOOLS[ "implementer" ],                              "an implementer, as the kernel writes its tool list" ),
              ( "leg-02", "chief_of_staff", ROLE_TOOLS[ "chief_of_staff" ],                           "a chief of staff on AGY, as the kernel writes it: no invoke_subagent" ),
              ( "leg-03", "chief_of_staff", ROLE_TOOLS[ "chief_of_staff" ] + [ "invoke_subagent" ], "a chief of staff whose list does name invoke_subagent" ) )
    runs = []
    for leg, role, tools, what in cases:
        run = Run( options, leg, { leg: { "stdout": ALLOW_OLD } }, [ request.format( leg=leg ) ], role=role, tools=tools ).start()
        run.report_leg( leg, 0, f"{what}; tools: [{', '.join( tools )}]" )
        calls = [ r[ "payload" ].get( "toolCall", {} ) for r in run.find_records( "start" ) if isinstance( r[ "payload" ], dict ) ]
        say( f"    calls that reached the hook, in order: {[ call.get( 'name' ) for call in calls if isinstance( call, dict ) ]}" )
        say( f"    conversations they came from: {len( { r[ 'payload' ].get( 'conversationId' ) for r in run.find_records( 'start' ) if isinstance( r[ 'payload' ], dict ) } )}" )
        for call in calls:
            if isinstance( call, dict ) and "subagent" in str( call.get( "name" ) ).lower():
                say( f"    the delegation as the hook saw it: name {call.get( 'name' )!r}; argument keys {sorted( call.get( 'args', {} ) ) if isinstance( call.get( 'args' ), dict ) else call.get( 'args' )!r}" )
        runs.append( run )
    return runs


def run_stand_in_engine():
    """A stand-in for `agy`, for `--stand-in` only: one tool call per user message that names a marker, the hooks run as the vendor's document says."""
    conversation = "stand-in-conversation"
    print( json.dumps( { "event": "init", "conversation_id": conversation } ), flush=True )
    for line in sys.stdin:
        try: text = json.loads( line )[ "message" ][ "content" ]
        except ( ValueError, KeyError ): continue
        found, note = re.search( r"leg-\d\d\.marker", text ), "no tool call"
        if found:
            payload = { "toolCall": { "id": "stand-in", "name": "run_command", "args": { "CommandLine": f"touch {found.group( 0 )}" } }, "stepIdx": 1, "conversationId": conversation,
                        "modelName": "stand-in", "lastUserInput": text, "hookEventName": "PreToolUse", "cwd": os.getcwd(), "transcriptPath": os.path.join( os.getcwd(), "none" ) }
            refused = None
            with open( os.path.join( ".agents", "hooks.json" ) ) as handle: document = json.load( handle )
            for hooks in document.values():
                for group in hooks.get( "PreToolUse", [] ):
                    for hook in group[ "hooks" ]:
                        try:
                            done = subprocess.run( [ "sh", "-c", hook[ "command" ] ], cwd=".agents", input=json.dumps( payload ), capture_output=True, text=True, timeout=hook.get( "timeout", 30 ) )
                            sys.stderr.write( done.stderr )
                            answer = json.loads( done.stdout ) if done.returncode == 0 else {}
                            if answer.get( "decision" ) == "deny" or answer.get( "allow_tool" ) is False: refused = answer.get( "reason" ) or answer.get( "deny_reason" )
                        except ( subprocess.TimeoutExpired, ValueError, AttributeError ) as error:
                            sys.stderr.write( f"stand-in engine: hook failed open: {type( error ).__name__}\n" )
            print( json.dumps( { "event": "step_update", "step_update": { "step_type": "tool", "state": "ACTIVE", "tool_name": "run_command" } } ), flush=True )
            if refused is None: open( found.group( 0 ), "w" ).close()
            note = "ran" if refused is None else f"refused: {refused}"
        print( json.dumps( { "event": "result", "result": { "status": "SUCCESS", "response": f"stand-in engine: {note}", "conversation_id": conversation } } ), flush=True )


def main():
    if sys.argv[ 1:2 ] == [ "--as-stand-in-engine" ]:
        return run_stand_in_engine()
    parser = argparse.ArgumentParser( description=__doc__.split( "\n\n" )[ 0 ] )
    parser.add_argument( "probe", choices=list( PROBES ) )
    parser.add_argument( "--stand-in", action="store_true", help="a stand-in engine in place of agy: zero tokens, proves the plumbing only" )
    parser.add_argument( "--keep", action="store_true", help="keep the temporary workspaces" )
    options = parser.parse_args()
    number, slug, turns, fact = PROBES[ options.probe ]
    now     = datetime.datetime.now( EASTERN )
    folder  = os.path.join( REPOSITORY, ".scratch", "row303" ) if options.stand_in else os.path.join( HERE, "out" )
    name    = f"row303-probe-{number}-{slug}-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}"
    options.raw = os.path.join( folder, f"{name}-{now:%H%M%S}-raw" )
    os.makedirs( options.raw )
    version = "the stand-in engine" if options.stand_in else "agy " + ( subprocess.run( [ "agy", "--version" ], capture_output=True, text=True, stdin=subprocess.DEVNULL ).stdout.strip() or "unknown" )
    say( f"Row 303, probe {number}: {fact}" )
    if options.stand_in: say( "STAND-IN ENGINE: these lines prove the script's plumbing only and say nothing about agy." )
    say( f"run {now:%Y-%m-%d %H:%M} (US East Coast) on {socket.gethostname().split( '.' )[ 0 ]}; engine: {version}; model: {MODEL}; engine turns: {turns}" )
    say( f"raw frames and the hook's log (not tracked): {os.path.relpath( options.raw, REPOSITORY )}" )
    say()
    runs = globals()[ f"probe_{options.probe}" ]( options )
    for run in runs: run.remove( options.keep )
    path = os.path.join( folder, f"{name}.txt" )
    with open( path, "w" ) as handle: handle.write( "\n".join( lines ) + "\n" )
    print( f"\nwritten: {os.path.relpath( path, REPOSITORY )}" )


if __name__ == "__main__":
    main()
