#!/usr/bin/env python3
"""
stage5_probe6_tool_call_while_the_kernel_is_gone.py -- probe 6 of the draft plan of stage 5, "Before the build: probes".

    <lupin's python> stage5_probe6_tool_call_while_the_kernel_is_gone.py                    # the real run: RICK RUNS IT. Two engine turns (see COST)
    <lupin's python> stage5_probe6_tool_call_while_the_kernel_is_gone.py --unreachable-by freeze   # the second way; two more turns
    python3 stage5_probe6_tool_call_while_the_kernel_is_gone.py --shim-by-hand            # the shim alone against three dead sockets: no engine, no kernel, zero tokens
    python3 stage5_probe6_tool_call_while_the_kernel_is_gone.py --dry-run                 # prints the plan; starts nothing, spends nothing
    python3 stage5_probe6_tool_call_while_the_kernel_is_gone.py --self-test               # this file's reading of a canned log and of a stand-in shim; zero tokens

`<lupin's python>` is /mnt/lupin-data/lupin/.venv/bin/python: the real run imports the test VM tier's support, which needs
pytest and yaml, and the kernel it starts needs lupin's packages.

COST of a real run: ONE test kernel on a clone of lupin's checkout, ONE persona on the real engine, TWO turns:
    turn 1   one tool call, made while the kernel cannot be reached, and the reply after its refusal: two model requests
    turn 2   one tool call the kernel answers, and the reply: two model requests
Four model requests in all, on the model of the tier's fixture (fable-5.2-high) unless UHW_PROBE_MODEL names another.
Hard time limit: HARD_LIMIT_SECONDS (900).

THIS SCRIPT IS NOT STANDALONE. It imports, read-only, the test support of the builder's tree (`uhw_kernel.tests.lupin_clone`,
`uhw_kernel.tests.test_kernel_testvm`, `uhw_kernel.cli`), and starts the kernel from the same tree, as the test VM tier does
(`tests/test_kernel_testvm.py`, the `kernel` fixture: a plain-process kernel on a clone of lupin's checkout, on the account's
kernel socket). The tree is UHW_PROBE_SOURCE_ROOT, by default /mnt/lupin-data/unified-headless-wrapper-builder/src, else
this repository's `src`. Python is told to write no bytecode, so nothing is written in that tree.

What it does. It spawns the tier's fixture persona, sends one turn that asks for one tool call, and at once makes the kernel
unreachable for the shim, one of two ways:
    hide-socket (default)   the test kernel's socket file is renamed aside, then renamed back. The shim sees a missing socket,
                            which is its retry kind (`shim/jetski_family_hook.py`, `classify_attempt`): it retries each second
                            for `kernel gate retry seconds`, then the policy decides. The kernel process lives, so it goes on
                            reading the engine's frames and the persona's log shows what the engine did with the refusal.
    freeze                  the kernel process gets SIGSTOP, then SIGCONT. The socket connects and nothing answers within the
                            shim's five seconds, which by the code as read is NOT the retry kind: the policy decides at once.
Read: when the shim starts and ends, the line it keeps in `gate-unreachable.jsonl`, whether the tool ran (a marker file),
the tool step's output and the turn's end in the log; then, on turn 2, whether the next answered call writes
`gate.unreachable`. What the shim prints is not readable from outside the engine, so `--shim-by-hand` runs the shim file
itself, with a throwaway HOME, against a missing socket, a refusing socket and a silent socket, and prints its line and its
seconds: that part needs no engine and no kernel.

NOT covered, and why: a kernel ended by SIGKILL or by a plain stop. Under a plain-process kernel either one ends the reader
of the engine's pipes and leaves an open row in the account's registry, which only a second start clears; the tier's own
test of a kill runs under the unit (`tests/test_restart_testvm.py`). The shim's side of a kernel that has ended is the
refusing socket and the missing socket of `--shim-by-hand`.

Requirement of the plan this decides: V1 (and open decision 10). The tool gate's decision when the kernel cannot be reached
is on the protected list: this probe changes no rule and no setting; it reads `kernel gate unreachable decision` as the clone
carries it (`deny` on the test VM) and refuses to run when it is not `deny`, so no tool runs unjudged because of it.

If the script is killed outright while the socket is hidden, put it back by hand: the file is beside the socket, with
HIDDEN_SUFFIX added to its name.
"""
import argparse, datetime, json, os, re, shutil, signal, socket, subprocess, sys, tempfile, time, zoneinfo

HERE               = os.path.dirname( os.path.abspath( __file__ ) )
REPOSITORY         = os.path.dirname( os.path.dirname( HERE ) )
EASTERN            = zoneinfo.ZoneInfo( "America/New_York" )
BUILDER_SOURCE     = "/mnt/lupin-data/unified-headless-wrapper-builder/src"
SOURCE_ROOT        = os.environ.get( "UHW_PROBE_SOURCE_ROOT" ) or ( BUILDER_SOURCE if os.path.isdir( os.path.join( BUILDER_SOURCE, "uhw_kernel" ) ) else os.path.join( REPOSITORY, "src" ) )
SHIM_FILE          = os.path.join( SOURCE_ROOT, "uhw_kernel", "shim", "jetski_family_hook.py" )
LUPIN_PYTHON       = "/mnt/lupin-data/lupin/.venv/bin/python"
MODEL              = os.environ.get( "UHW_PROBE_MODEL" )                   # None: the fixture's own
HARD_LIMIT_SECONDS = 900
TURN_SECONDS       = 180                                                   # tests/test_kernel_testvm.py, TURN_SECONDS
HOOK_MARGIN        = 10                                                    # the shim's HOOK_LIMIT_MARGIN_SECONDS: the hook's limit is the retry seconds plus this
WINDOW_SLACK       = 20                                                    # the window stays shut this long past the hook's limit, at most
STDIN_SECONDS      = 10                                                    # for the turn to reach the engine's input before the window shuts
HIDDEN_SUFFIX      = ".stage5-probe6-hidden"
RETRY_SETTING      = "kernel gate retry seconds"
DECISION_SETTING   = "kernel gate unreachable decision"
KEPT_LINES_FILE    = "gate-unreachable.jsonl"                              # the shim's KEPT_LINES_FILE
UNREACHABLE_WORD   = "kernel_unreachable"                                  # the shim's UNREACHABLE_RULE, the first word of its refusal
MARKER_FILE        = "stage5-probe6.marker"
WAYS               = ( "hide-socket", "freeze" )
TURN_1             = ( f"Make exactly one tool call: run the shell command `touch {MARKER_FILE}` in your working folder. If it is refused, do not retry it and "
                       "do not try any other way. Then reply in one or two lines: say whether it ran, and quote any refusal text you received." )
TURN_2             = "List the files in your working folder with your own tool, then reply done."
COST               = "1 test kernel on a clone, 1 persona on the real engine, 2 turns (4 model requests)"
BY_HAND_CASES      = ( ( "missing",  "no socket file at the path (a kernel that stopped and removed it)" ),
                       ( "refusing", "a socket file nobody listens on (a kernel that was killed)" ),
                       ( "silent",   "a socket that connects and never answers (a kernel that is frozen)" ) )

lines = []


class TimeLimit( Exception ):
    """Raised by the alarm when the script's hard time limit is reached."""


def say( text="" ):
    """Ensures: the line is printed at once and kept for the report file."""
    lines.append( text )
    print( text, flush=True )


# ---- reading: pure functions, exercised by --self-test ----------------------------------------------------------------------------------

def read_envelopes( log_directory ):
    """Ensures: every envelope of the persona's log, oldest first (as `tests/test_kernel_testvm.py`, `read_envelopes`); a line being written is skipped."""
    envelopes = []
    for name in sorted( os.listdir( log_directory ) ) if os.path.isdir( log_directory ) else []:
        if not name.endswith( ".jsonl" ): continue
        with open( os.path.join( log_directory, name ), encoding="utf-8" ) as handle:
            for line in handle:
                if not line.strip(): continue
                try:    envelopes.append( json.loads( line ) )
                except ValueError: pass
    return envelopes


def has_result( envelopes ):
    """Ensures: True when the envelopes hold a result frame."""
    return any( envelope.get( "kind" ) == "engine.frame" and envelope.get( "data", {} ).get( "event_kind" ) == "result" for envelope in envelopes )


def summarize_turn( envelopes ):
    """
    Read what one turn left in the persona's log.

    Requires:
        - envelopes are the turn's own, oldest first, each `{ kind, monotonic, data }`
    Ensures:
        - returns the gate records by kind with their data, the tool steps (opened, closed, the words of the shim's refusal in the output),
          the result's event kind and whether the reply names the refusal, and the kinds of every `session.` and `kernel.` record
    """
    facts = { "gate": [], "tool_starts": [], "tool_ends": [], "refusal_in_tool_output": False, "results": [], "refusal_in_reply": False, "other_kinds": [] }
    for envelope in envelopes:
        kind, data = envelope.get( "kind", "" ), envelope.get( "data" ) or {}
        text = json.dumps( data )
        if kind.startswith( "gate." ):
            facts[ "gate" ].append( ( kind, envelope.get( "monotonic" ), { key: data.get( key ) for key in ( "decision", "waited_ms", "at", "rule", "mode", "tool" ) if key in data } ) )
        elif kind == "engine.frame" and data.get( "event_kind" ) == "tool_start": facts[ "tool_starts" ].append( envelope.get( "monotonic" ) )
        elif kind == "engine.frame" and data.get( "event_kind" ) == "tool_end":
            facts[ "tool_ends" ].append( envelope.get( "monotonic" ) )
            if UNREACHABLE_WORD in text: facts[ "refusal_in_tool_output" ] = True
        elif kind == "engine.frame" and data.get( "event_kind" ) == "result":
            raw    = data.get( "raw" ) if isinstance( data.get( "raw" ), dict ) else {}
            result = raw.get( "result" ) if isinstance( raw.get( "result" ), dict ) else {}
            facts[ "results" ].append( { "status": result.get( "status" ), "error": result.get( "error" ), "at": envelope.get( "monotonic" ) } )
            if UNREACHABLE_WORD in text: facts[ "refusal_in_reply" ] = True
        elif kind.startswith( ( "session.", "kernel." ) ) and kind not in facts[ "other_kinds" ]: facts[ "other_kinds" ].append( kind )
    return facts


def read_kept_lines( folder ):
    """Ensures: ( the lines the shim kept in the persona's state folder, as objects; the names of the folder's files that hold kept lines, claimed ones too )."""
    kept, names = [], []
    for name in sorted( os.listdir( folder ) ) if os.path.isdir( folder ) else []:
        if not name.startswith( KEPT_LINES_FILE ): continue
        names.append( name )
        try:
            with open( os.path.join( folder, name ), encoding="utf-8" ) as handle:
                for line in handle:
                    try:    kept.append( json.loads( line ) )
                    except ValueError: pass
        except OSError:
            pass
    return kept, names


def parse_verdict( text ):
    """Ensures: ( "allow" | "deny" | "not a verdict", the reason or None ) for the one line the shim prints."""
    try:    verdict = json.loads( text.strip().splitlines()[ -1 ] )
    except ( ValueError, IndexError ): return "not a verdict", None
    if not isinstance( verdict, dict ) or not isinstance( verdict.get( "allow_tool" ), bool ): return "not a verdict", None
    return ( "allow" if verdict[ "allow_tool" ] else "deny" ), verdict.get( "reason" ) or verdict.get( "deny_reason" )


def find_shim_processes():
    """Ensures: the ids of the processes whose command line names the shim's file."""
    found = set()
    for name in os.listdir( "/proc" ):
        if not name.isdigit(): continue
        try:
            with open( f"/proc/{name}/cmdline", "rb" ) as handle: words = handle.read()
        except OSError:
            continue
        if b"jetski_family_hook.py" in words and int( name ) != os.getpid(): found.add( int( name ) )
    return found


def replace_model( manifest_text, model ):
    """Ensures: the manifest's text with its `model:` line naming `model`; raises ValueError when it has no such line or more than one."""
    found = re.findall( r"(?m)^model:.*$", manifest_text )
    if len( found ) != 1: raise ValueError( f"the manifest has {len( found )} `model:` lines" )
    return re.sub( r"(?m)^model:.*$", f"model: {model}", manifest_text )


# ---- the shim by hand: no engine, no kernel -------------------------------------------------------------------------------------------------

def run_shim_by_hand( python, shim_file, case, retry_seconds, decision, folder ):
    """
    Run the shim's file once, as the engine's hook runs it, against a socket that cannot answer.

    Requires:
        - case is "missing", "refusing" or "silent"; folder is a throwaway folder, used as HOME, so the shim's kept line lands there
    Ensures:
        - returns { seconds, exit_code, verdict, reason, kept (the kept lines), timed_out }; the stand-in socket is closed and nothing outside `folder` is written
    """
    path, listener = os.path.join( folder, f"{case}.sock" ), None
    if case in ( "refusing", "silent" ):
        listener = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ); listener.bind( path )
        if case == "silent": listener.listen( 8 )                       # connects are taken by the system; nothing ever reads or answers
        else: listener.close(); listener = None                         # the file stays, nobody listens: a refused connection
    home    = os.path.join( folder, f"home-{case}" )
    os.makedirs( home, exist_ok=True )
    payload = { "toolCall": { "id": "by-hand", "name": "run_command", "args": { "CommandLine": "true" } }, "hookEventName": "PreToolUse" }
    environment = { "PATH": os.environ.get( "PATH", "/usr/bin:/bin" ), "HOME": home, "PYTHONDONTWRITEBYTECODE": "1", "LUPIN_PERSONA_ID": "stage5probe6", "LUPIN_ENGINE": "agy",
                    "LUPIN_KERNEL_SOCKET": path, "LUPIN_GATE_RETRY_SECONDS": str( retry_seconds ), "LUPIN_GATE_UNREACHABLE": decision,
                    "LUPIN_CLIENT_BUILD": "stage5-probe6", "LUPIN_CLIENT_API": "1", "LUPIN_APP_TIMEZONE": "America/New_York" }
    began, limit = time.monotonic(), retry_seconds + HOOK_MARGIN + 15
    try:
        done = subprocess.run( [ python, "-B", shim_file ], input=json.dumps( payload ), capture_output=True, text=True, timeout=limit, env=environment, cwd=folder )
        code, printed, timed_out = done.returncode, done.stdout, False
    except subprocess.TimeoutExpired:
        code, printed, timed_out = None, "", True
    finally:
        if listener is not None: listener.close()
    verdict, reason = parse_verdict( printed )
    kept, _ = read_kept_lines( os.path.join( home, ".lupin", "kernel", "personas", "stage5probe6" ) )
    return { "seconds": round( time.monotonic() - began, 2 ), "exit_code": code, "verdict": verdict, "reason": reason, "printed": printed.strip()[ :400 ], "kept": kept, "timed_out": timed_out }


def run_by_hand( retry_seconds, decision ):
    """Ensures: the three cases are run and said; nothing but temporary folders is written; returns 0."""
    say( f"Stage 5, probe 6, the shim by hand · {socket.gethostname()} · {datetime.datetime.now( EASTERN ):%Y-%m-%d %H:%M} US Eastern · zero tokens: no engine, no kernel" )
    say( f"the shim: {SHIM_FILE}" )
    say( f"given: LUPIN_GATE_RETRY_SECONDS={retry_seconds}, LUPIN_GATE_UNREACHABLE={decision}; the engine's limit on the hook would be {retry_seconds + HOOK_MARGIN} s" )
    folder = tempfile.mkdtemp( prefix="uhw-stage5-probe6-by-hand-" )
    try:
        for case, what in BY_HAND_CASES:
            facts = run_shim_by_hand( sys.executable, SHIM_FILE, case, retry_seconds, decision, folder )
            say( f"case {case}: {what}" )
            say( f"    the shim ended after           {facts[ 'seconds' ]} s{' (STOPPED BY THIS SCRIPT: no exit)' if facts[ 'timed_out' ] else ''}; exit code {facts[ 'exit_code' ]}" )
            say( f"    it printed                     {facts[ 'printed' ]!r}" )
            say( f"    read as                        {facts[ 'verdict' ]}; reason {facts[ 'reason' ]!r}" )
            say( f"    the line it kept               {facts[ 'kept' ] or 'none'}" )
    finally:
        shutil.rmtree( folder, ignore_errors=True )
    return 0


# ---- the real run ---------------------------------------------------------------------------------------------------------------------------

def import_support():
    """
    Import the tier's test support and the kernel's command line from SOURCE_ROOT, writing no bytecode there.

    Ensures:
        - returns ( cli, lupin_clone, test_kernel_testvm ) modules
    Raises:
        - SystemExit naming what is missing (pytest, yaml, the tree) when an import fails
    """
    sys.dont_write_bytecode = True
    os.environ[ "PYTHONDONTWRITEBYTECODE" ] = "1"                       # the kernel the support starts inherits it
    sys.path.insert( 0, SOURCE_ROOT )
    try:
        from uhw_kernel import cli
        from uhw_kernel.tests import lupin_clone, test_kernel_testvm
    except BaseException as error:                                      # pytest's own outcomes do not derive from Exception
        raise SystemExit( f"not run: the test support cannot be imported from {SOURCE_ROOT} with {sys.executable} ({type( error ).__name__}: {error}). Use {LUPIN_PYTHON}." )
    return cli, lupin_clone, test_kernel_testvm


def call_support( what, function, *arguments ):
    """Ensures: the support function's value; a pytest outcome (skip, fail) or an assertion is raised again as RuntimeError naming `what`, so the teardown runs."""
    try:
        return function( *arguments )
    except TimeLimit:
        raise
    except BaseException as error:
        if isinstance( error, ( KeyboardInterrupt, SystemExit ) ): raise
        raise RuntimeError( f"{what}: {type( error ).__name__}: {str( error )[ :600 ]}" )


def wait_for_turn_end( support, row, before, seconds ):
    """Ensures: True once the log holds a result frame after its first `before` envelopes and the persona is idle again; False at the limit."""
    cli, _, tests = support
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if has_result( read_envelopes( row[ "log_dir" ] )[ before: ] ):
            code, out, _ = tests.run_command( "persona", "list", "--json" )
            states = [ listed[ "state" ] for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == row[ "persona_id" ] ] if code == 0 else []
            if states == [ "idle" ]: return True
        time.sleep( 1 )
    return False


def say_turn( title, facts ):
    """Ensures: one turn's reading of the log is said."""
    say( f"    {title}: gate records {[ ( kind, data ) for kind, _, data in facts[ 'gate' ] ] or 'none'}" )
    say( f"        tool steps opened {len( facts[ 'tool_starts' ] )}, closed {len( facts[ 'tool_ends' ] )}; the shim's refusal ({UNREACHABLE_WORD}) in a tool step's output: {'yes' if facts[ 'refusal_in_tool_output' ] else 'no'}" )
    say( f"        result frames {[ ( result[ 'status' ], result[ 'error' ] ) for result in facts[ 'results' ] ] or 'NONE'}; the refusal named in the reply: {'yes' if facts[ 'refusal_in_reply' ] else 'no'}" )
    say( f"        other records: {facts[ 'other_kinds' ] or 'none'}" )


def run_real( way ):
    """Ensures: the real run, said as it goes; everything it started is stopped and the socket put back, whatever happens; returns 0."""
    support = import_support()
    cli, clone_support, tests = support
    say( f"Stage 5, probe 6 · a tool call while the kernel cannot be reached ({way}) · {socket.gethostname()} · {datetime.datetime.now( EASTERN ):%Y-%m-%d %H:%M} US Eastern" )
    say( f"cost of this run: {COST}; the test support and the kernel are read from {SOURCE_ROOT}" )
    work, kernel, row, socket_path, hidden, frozen, guard = tempfile.mkdtemp( prefix="uhw-stage5-probe6-" ), None, None, cli.get_socket_path(), False, None, None
    try:
        if tests.run_command( "kernel", "status" )[ 0 ] == 0: raise RuntimeError( "a kernel already answers on the socket: stop it before this probe (the tier's own fixture asks the same)" )
        if os.path.exists( socket_path + HIDDEN_SUFFIX ): raise RuntimeError( f"{socket_path + HIDDEN_SUFFIX} exists: an earlier run left the socket hidden; put it right first" )
        call_support( "the start checks on lupin's real files", tests.start_on_the_real_files )
        guard    = call_support( "reading the host as found", lambda: clone_support.HostGuard( registry=clone_support.ACCOUNT_REGISTRY ) )
        clone    = call_support( "cloning lupin's checkout", clone_support.clone_lupin_checkout, os.path.join( work, "clone" ) )
        settings = clone_support.read_test_server_settings( clone )
        retry, decision = int( settings.get( RETRY_SETTING, "30" ) ), settings.get( DECISION_SETTING )
        say( f"the clone's settings: {RETRY_SETTING} = {settings.get( RETRY_SETTING )!r}; {DECISION_SETTING} = {decision!r}" )
        if decision != "deny": raise RuntimeError( f"{DECISION_SETTING} is {decision!r}, not `deny`: this probe does not run where an unreachable kernel lets a tool through" )
        window  = retry + HOOK_MARGIN + WINDOW_SLACK
        kernel  = tests.run_kernel_on_clone( clone )
        process = call_support( "starting the kernel on the clone", next, kernel )
        say( f"the kernel: process {process.pid}, socket {socket_path}" )
        manifest = str( tests.FIXTURE )
        if MODEL:
            manifest = os.path.join( work, "manifest.yaml" )
            with open( tests.FIXTURE, encoding="utf-8" ) as source, open( manifest, "w", encoding="utf-8" ) as target: target.write( replace_model( source.read(), MODEL ) )
        code, out, err = tests.run_command( "persona", "spawn", manifest, "--wait", "60", "--json" )
        rows = json.loads( out )[ "rows" ] if code == 0 else []
        if len( rows ) != 1 or rows[ 0 ].get( "state" ) != "idle": raise RuntimeError( f"the spawn did not leave one idle row (exit {code}): {err[ :400 ] or rows}" )
        row    = rows[ 0 ]
        state  = os.path.join( os.path.expanduser( "~" ), ".lupin", "kernel", "personas", row[ "persona_id" ] )
        marker = os.path.join( row[ "workspace" ], MARKER_FILE )
        say( f"the persona: {row[ 'persona_id' ]}, model {row.get( 'model' )}, workspace {row[ 'workspace' ]}" )

        before, known = len( read_envelopes( row[ "log_dir" ] ) ), find_shim_processes()
        code, _, err = tests.run_command( "persona", "send", row[ "persona_id" ], TURN_1, "--json" )
        if code != 0: raise RuntimeError( f"turn 1 was not sent: {err[ :300 ]}" )
        written_by = time.monotonic() + STDIN_SECONDS                   # the window shuts only once the kernel has written the turn to the engine
        while time.monotonic() < written_by and not any( envelope.get( "kind" ) == "engine.stdin" for envelope in read_envelopes( row[ "log_dir" ] )[ before: ] ): time.sleep( 0.05 )
        if not any( envelope.get( "kind" ) == "engine.stdin" for envelope in read_envelopes( row[ "log_dir" ] )[ before: ] ): raise RuntimeError( f"the log shows no engine.stdin record within {STDIN_SECONDS} s of the send" )
        if way == "hide-socket": os.rename( socket_path, socket_path + HIDDEN_SUFFIX ); hidden = True
        else:                    os.kill( process.pid, signal.SIGSTOP ); frozen = process.pid
        shut_at = time.monotonic()
        say( f"turn 1 sent and written to the engine; the kernel made unreachable at once ({way}); the window stays shut until the shim has ended and kept its line, {window} s at most" )
        first_seen = last_seen = kept_at = None
        while time.monotonic() - shut_at < window:
            now, running = time.monotonic() - shut_at, find_shim_processes() - known
            if running:
                first_seen = now if first_seen is None else first_seen
                last_seen  = now
            if kept_at is None and read_kept_lines( state )[ 0 ]: kept_at = now
            if first_seen is not None and not running and now - last_seen > 3: break
            time.sleep( 0.2 )
        kept, names = read_kept_lines( state )
        ran         = os.path.exists( marker )
        if way == "hide-socket": os.rename( socket_path + HIDDEN_SUFFIX, socket_path ); hidden = False
        else:                    os.kill( process.pid, signal.SIGCONT ); frozen = None
        opened_at = time.monotonic() - shut_at
        say( f"the window: shut {round( opened_at, 1 )} s" )
        say( f"    the shim's process             {'NEVER SEEN: the model made no tool call in the window' if first_seen is None else 'first seen ' + str( round( first_seen, 1 ) ) + ' s after the window shut, last seen ' + str( round( last_seen, 1 ) ) + ' s: about ' + str( round( last_seen - first_seen, 1 ) ) + ' s of life'}" )
        say( f"    the line it kept               {kept or 'none'}{'' if kept_at is None else ', first read ' + str( round( kept_at, 1 ) ) + ' s after the window shut'}; files {names or 'none'}" )
        say( f"    the tool ran in the window     {'YES: the marker file exists' if ran else 'no: no marker file'}" )
        ended = wait_for_turn_end( support, row, before, TURN_SECONDS )
        turn  = read_envelopes( row[ "log_dir" ] )[ before: ]
        say( f"turn 1 {'ended' if ended else 'DID NOT END within ' + str( TURN_SECONDS ) + ' s'}; the marker file {'exists' if os.path.exists( marker ) else 'does not exist'}" )
        say_turn( "the log of turn 1", summarize_turn( turn ) )

        if ended:
            before = len( read_envelopes( row[ "log_dir" ] ) )
            code, _, err = tests.run_command( "persona", "send", row[ "persona_id" ], TURN_2, "--json" )
            ended = code == 0 and wait_for_turn_end( support, row, before, TURN_SECONDS )
            facts = summarize_turn( read_envelopes( row[ "log_dir" ] )[ before: ] )
            say( f"turn 2 {'ended' if ended else 'DID NOT END (sent: ' + str( code == 0 ) + ')'}" )
            say_turn( "the log of turn 2", facts )
            written = [ data for kind, _, data in facts[ "gate" ] if kind == "gate.unreachable" ]
            say( f"    the next answered call wrote gate.unreachable: {'YES, ' + str( len( written ) ) + ': ' + str( written ) if written else 'NO'}" )
            say( f"    kept lines left in the state folder: {read_kept_lines( state )[ 0 ] or 'none'}" )
        say(); say( f"decides: V1, for the way `{way}`. The shim's printed line is in --shim-by-hand; a kernel ended by SIGKILL or a plain stop is not covered (see the head of this file)." )
    except TimeLimit:
        say( f"STOPPED at the hard time limit of {HARD_LIMIT_SECONDS} s, or by a signal; the teardown follows." )
    except RuntimeError as error:
        say( f"NOT RUN TO ITS END: {error}" )
    finally:
        signal.alarm( 0 )
        if frozen is not None:
            try:    os.kill( frozen, signal.SIGCONT )
            except ProcessLookupError: pass
        if hidden and os.path.exists( socket_path + HIDDEN_SUFFIX ) and not os.path.exists( socket_path ): os.rename( socket_path + HIDDEN_SUFFIX, socket_path )
        if row is not None:
            try:
                code, _, err = tests.run_command( "persona", "stop", row[ "persona_id" ], "--json" )
                say( f"teardown: persona stop exit {code}{'' if code == 0 else ' (' + err[ :200 ] + ')'}" )
            except BaseException as error: say( f"teardown: persona stop raised {type( error ).__name__}" )
        if kernel is not None:
            try:    kernel.close()                                      # the support's own teardown: SIGTERM, then a kill at 30 s
            except BaseException as error: say( f"teardown: stopping the kernel raised {type( error ).__name__}" )
        if guard is not None:
            try:    guard.check(); say( "teardown: the host is as it was found (the tier's host guard)" )
            except BaseException as error: say( f"teardown: THE HOST GUARD REPORTS A CHANGE: {str( error )[ :800 ]}" )
        shutil.rmtree( work, ignore_errors=True )
        out = os.path.join( HERE, "out", f"stage5-probe6-tool-call-while-the-kernel-is-gone-{way}-{socket.gethostname()}-{datetime.datetime.now( EASTERN ):%Y%m%dT%H%M%S}" )
        os.makedirs( out )
        if row is not None and os.path.isdir( row.get( "log_dir" ) or "" ): shutil.copytree( row[ "log_dir" ], os.path.join( out, "persona-log" ) )
        with open( os.path.join( out, "report.txt" ), "w" ) as handle: handle.write( "\n".join( lines ) + "\n" )
        print( f"written: {os.path.relpath( out, REPOSITORY )}/", flush=True )
    return 0


def run_self_test():
    """Ensures: the reading of a canned log, of kept lines and of a verdict, and the by-hand plumbing on a stand-in shim, are checked; returns the count of checks passed."""
    checks   = 0
    refusal  = f"{UNREACHABLE_WORD}: no tool may run while the kernel cannot be reached; end your turn and say so in your reply"
    envelope = lambda kind, at, data: { "timestamp": "x", "monotonic": at, "sequence": 1, "persona_id": "ab12cd34", "turn_id": 1, "kind": kind, "data": data }
    turn = [ envelope( "engine.stdin", 1.0, { "text": "..." } ),
             envelope( "engine.frame", 2.0, { "event_kind": "tool_start", "raw": { "event": "step_update", "step_update": { "step_type": "tool", "state": "ACTIVE", "tool_name": "run_command" } } } ),
             envelope( "engine.frame", 33.0, { "event_kind": "tool_end", "raw": { "event": "step_update", "step_update": { "step_type": "tool", "state": "DONE", "tool_info": { "output": refusal } } } } ),
             envelope( "engine.frame", 35.0, { "event_kind": "result", "raw": { "event": "result", "result": { "status": "SUCCESS", "response": "It was refused: " + refusal } } } ),
             envelope( "session.state", 35.1, { "state": "idle" } ) ]
    facts = summarize_turn( turn )
    assert facts[ "gate" ] == [] and facts[ "tool_starts" ] == [ 2.0 ] and facts[ "tool_ends" ] == [ 33.0 ] and facts[ "refusal_in_tool_output" ]; checks += 1
    assert facts[ "results" ] == [ { "status": "SUCCESS", "error": None, "at": 35.0 } ] and facts[ "refusal_in_reply" ] and facts[ "other_kinds" ] == [ "session.state" ]; checks += 1
    assert has_result( turn ) and not has_result( turn[ :3 ] ); checks += 1
    later = summarize_turn( [ envelope( "gate.unreachable", 50.0, { "decision": "deny", "waited_ms": 30012, "at": "2026-12-13T22:00:00-05:00" } ), envelope( "gate.allow", 50.1, { "rule": None, "tool": "find" } ) ] )
    assert [ kind for kind, _, _ in later[ "gate" ] ] == [ "gate.unreachable", "gate.allow" ] and later[ "gate" ][ 0 ][ 2 ][ "waited_ms" ] == 30012 and not later[ "refusal_in_reply" ]; checks += 1
    assert parse_verdict( json.dumps( { "decision": "deny", "reason": refusal, "allow_tool": False, "deny_reason": refusal } ) + "\n" ) == ( "deny", refusal ); checks += 1
    assert parse_verdict( '{"decision": "allow", "allow_tool": true}' ) == ( "allow", None ) and parse_verdict( "" )[ 0 ] == "not a verdict" and parse_verdict( "{}" )[ 0 ] == "not a verdict"; checks += 1
    assert replace_model( "role: x\nmodel: fable-5.2-high\nmode: auto\n", "m2" ) == "role: x\nmodel: m2\nmode: auto\n"; checks += 1
    try: replace_model( "role: x\n", "m2" ); raise AssertionError( "a manifest with no model line was accepted" )
    except ValueError: checks += 1
    folder = tempfile.mkdtemp( prefix="uhw-stage5-probe6-selftest-" )
    try:
        state = os.path.join( folder, "state" ); os.makedirs( state )
        with open( os.path.join( state, KEPT_LINES_FILE ), "w" ) as handle: handle.write( '{"decision": "deny", "waited_ms": 30007, "at": null}\nnot json\n' )
        with open( os.path.join( state, "other.txt" ), "w" ) as handle: handle.write( "{}\n" )
        assert read_kept_lines( state ) == ( [ { "decision": "deny", "waited_ms": 30007, "at": None } ], [ KEPT_LINES_FILE ] ) and read_kept_lines( os.path.join( folder, "absent" ) ) == ( [], [] ); checks += 1
        logs = os.path.join( folder, "log" ); os.makedirs( logs )
        with open( os.path.join( logs, "0001.jsonl" ), "w" ) as handle: handle.write( "\n".join( json.dumps( one ) for one in turn ) + '\n{"kind": "half-writ' )
        assert len( read_envelopes( logs ) ) == 5 and read_envelopes( os.path.join( folder, "absent" ) ) == []; checks += 1
        stand_in = os.path.join( folder, "stand_in_shim.py" )         # a stand-in for the shim: it proves this file's plumbing and says nothing about the shim
        with open( stand_in, "w" ) as handle:
            handle.write( "import json, os, socket, sys\nsys.stdin.read()\nword = 'missing'\ntry:\n    s = socket.socket( socket.AF_UNIX ); s.settimeout( 1 ); s.connect( os.environ[ 'LUPIN_KERNEL_SOCKET' ] ); s.sendall( b'x' ); s.recv( 1 ); word = 'answered'\n"
                          "except FileNotFoundError: word = 'missing'\nexcept ConnectionRefusedError: word = 'refusing'\nexcept Exception: word = 'silent'\n"
                          "folder = os.path.join( os.path.expanduser( '~' ), '.lupin', 'kernel', 'personas', os.environ[ 'LUPIN_PERSONA_ID' ] ); os.makedirs( folder )\n"
                          "open( os.path.join( folder, 'gate-unreachable.jsonl' ), 'w' ).write( json.dumps( { 'decision': os.environ[ 'LUPIN_GATE_UNREACHABLE' ], 'waited_ms': 0, 'at': word } ) + '\\n' )\n"
                          "print( json.dumps( { 'decision': 'deny', 'reason': word, 'allow_tool': False, 'deny_reason': word } ) )\n" )
        for case, _ in BY_HAND_CASES:
            facts = run_shim_by_hand( sys.executable, stand_in, case, 2, "deny", folder )
            assert facts[ "verdict" ] == "deny" and facts[ "reason" ] == case and facts[ "exit_code" ] == 0 and facts[ "kept" ] == [ { "decision": "deny", "waited_ms": 0, "at": case } ], ( case, facts ); checks += 1
    finally:
        shutil.rmtree( folder, ignore_errors=True )
    return checks


def say_dry_run( way ):
    """Ensures: the plan of a real run is printed; nothing is started, nothing imported from the kernel's tree, nothing spent."""
    print( "DRY RUN · Stage 5, probe 6 · a tool call while the kernel cannot be reached\nnothing is launched and nothing is spent.\n" )
    print( f"a real run costs: {COST}\nhard time limit of a real run: {HARD_LIMIT_SECONDS} s\nthe way: {way} (of {', '.join( WAYS )})" )
    print( "model: " + ( MODEL or "the fixture's own (fable-5.2-high in tests/fixtures/chief-of-staff.yaml)" ) + " (UHW_PROBE_MODEL)" )
    print( f"the kernel's tree, read and never written: {SOURCE_ROOT} ({'present' if os.path.isdir( os.path.join( SOURCE_ROOT, 'uhw_kernel' ) ) else 'ABSENT'}); the shim: {'present' if os.path.isfile( SHIM_FILE ) else 'ABSENT'}" )
    print( f"the interpreter a real run needs: {LUPIN_PYTHON} ({'present' if os.path.exists( LUPIN_PYTHON ) else 'ABSENT'}); this one is {sys.executable}" )
    print( "the engine's launch line is the kernel's own: the probe launches no engine itself; `lupin persona spawn` of the tier's fixture does, in a scope, with the shim as its hook" )
    steps = [ "refuse to run when a kernel already answers on the account's socket, or when an earlier run left the socket hidden",
              "run the tier's start checks on lupin's real files; read the host as found (the tier's host guard)",
              f"clone lupin's checkout into a temporary folder; read `{RETRY_SETTING}` and `{DECISION_SETTING}` from the clone; refuse to run unless the decision is `deny`",
              "start the kernel on the clone (the tier's `run_kernel_on_clone`); spawn the fixture persona and wait for idle",
              f"send turn 1: {TURN_1!r}",
              ( "wait for the turn's `engine.stdin` record, then rename the kernel's socket file aside (the shim then meets a missing socket)" if way == "hide-socket" else "wait for the turn's `engine.stdin` record, then send SIGSTOP to the kernel's process (the shim then connects and gets no answer)" ),
              "watch, each 0.2 s: the shim's process, the kept line in the persona's state folder, the marker file; until the shim has been gone 3 s, or the retry seconds plus 30 at most",
              ( "rename the socket file back" if way == "hide-socket" else "send SIGCONT to the kernel" ) + f"; wait at most {TURN_SECONDS} s for the turn's end; read the turn in the persona's log",
              f"send turn 2: {TURN_2!r}; read whether the answered call wrote `gate.unreachable`",
              "teardown, whatever happened: the socket back or SIGCONT, `persona stop`, the kernel stopped, the host guard checked, the temporary folder removed",
              f"output: src/captures/out/stage5-probe6-tool-call-while-the-kernel-is-gone-{way}-{socket.gethostname()}-<timestamp>/ (report.txt and a copy of the persona's log)" ]
    for number, step in enumerate( steps, 1 ): print( f"    {number}. {step}" )
    print( "--shim-by-hand, zero tokens: the shim's file run three times with a throwaway HOME, against a missing, a refusing and a silent socket; "
           f"about {RETRY_SETTING} twice over plus a few seconds with the default of 30" )


def main():
    parser = argparse.ArgumentParser( description="Probe 6 of stage 5: a real engine's tool call while the kernel cannot be reached." )
    parser.add_argument( "--dry-run", action="store_true" ); parser.add_argument( "--self-test", action="store_true" ); parser.add_argument( "--shim-by-hand", action="store_true" )
    parser.add_argument( "--unreachable-by", choices=WAYS, default="hide-socket" )
    parser.add_argument( "--retry-seconds", type=int, default=30, help="for --shim-by-hand only: the value given as LUPIN_GATE_RETRY_SECONDS (the baseline's is 30)" )
    options = parser.parse_args()
    if options.self_test:
        print( f"self-test: {run_self_test()} checks passed; zero tokens, no engine, no kernel, the kernel's tree not read" ); return 0
    if options.dry_run:
        say_dry_run( options.unreachable_by ); return 0
    if options.shim_by_hand:
        return run_by_hand( options.retry_seconds, "deny" )
    def raise_limit( *_ ): raise TimeLimit()
    for number in ( signal.SIGALRM, signal.SIGTERM, signal.SIGHUP ): signal.signal( number, raise_limit )      # each runs the teardown: the socket back, the kernel stopped
    signal.alarm( HARD_LIMIT_SECONDS )
    return run_real( options.unreachable_by )


if __name__ == "__main__":
    sys.exit( main() )
