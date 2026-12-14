#!/usr/bin/env python3
"""
stage5_probe1_interrupt_during_a_tool.py -- probe 1 of the draft plan of stage 5, "Before the build: probes".

    stage5_probe1_interrupt_during_a_tool.py              # the real run: RICK RUNS IT. One engine turn (see COST)
    stage5_probe1_interrupt_during_a_tool.py --dry-run    # prints the launch line and the plan; starts nothing, spends nothing
    stage5_probe1_interrupt_during_a_tool.py --self-test  # this file's reading of frames on a canned stream; zero tokens

COST of a real run: ONE launch of the real engine and ONE turn. The turn is cut while its first tool call sleeps, so it is
one model request (the request that opens the tool call); a second request happens only if the engine lets the model
answer after the signal, which is one of the things read. Hard time limit: HARD_LIMIT_SECONDS (300).

What it does. It starts `agy` as the kernel does (`engines/jetski_family.py`, `build_launch_line`; `session.py`, `launch`:
stream mode both ways, `--mode accept-edits`, `--agent <role>`, its own process group) in a throwaway git workspace under a
temporary directory. The workspace holds the role's agent definition and NO `.agents/hooks.json`, so nothing calls a kernel.
The model is asked to run `sleep 120`. Once the tool's step is open and the sleeping process is seen, SIGINT goes to the
engine's process group, as `Session.interrupt` sends it (`session.py`, `end_process_group_now`). Read afterwards: whether a
result frame is written and what it says; whether the tool's step is closed; the seconds from the signal to the exit; the
exit code; whether the sleeping command outlives the engine. It kills whatever it started.

Requirements of the plan this decides: Q2 (how the turn ends, the seconds), and the frames Inbox-5's block is built from.
It does NOT decide Q3 (whether the tool gate allows the sleeping command for the role): no hook runs here.

This file also holds the driver the probes 2, 3 and 4 of the same plan import (`Engine`, `summarize_frames`, the report).

Settings, by environment: UHW_PROBE_MODEL (default gemini-flash-next, as the probes of 2026-12-08), UHW_PROBE_ROLE (default
chief_of_staff, the role of the test VM tier's fixture).
"""
import argparse, atexit, datetime, json, os, queue, shutil, signal, socket, subprocess, sys, tempfile, threading, time, zoneinfo

HERE                  = os.path.dirname( os.path.abspath( __file__ ) )
REPOSITORY            = os.path.dirname( os.path.dirname( HERE ) )
EASTERN               = zoneinfo.ZoneInfo( "America/New_York" )
ENGINE                = "agy"
ENGINE_VERSION_NAMED  = "1.5.30"                                    # the version the plan names; a different one is reported
MODEL                 = os.environ.get( "UHW_PROBE_MODEL", "gemini-flash-next" )
ROLE                  = os.environ.get( "UHW_PROBE_ROLE", "chief_of_staff" )
ROLE_TOOLS            = [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]   # as row303_tool_gate_probe.py, ROLE_TOOLS
INTERRUPT_SIGNAL      = signal.SIGINT                               # engines/jetski_family.py, INTERRUPT_SIGNAL
KERNEL_EXIT_SECONDS   = 30                                          # `kernel interrupt exit seconds` in lupin's baseline block
OPENING_SECONDS       = 60                                          # for the opening frame
TRIGGER_SECONDS       = 120                                         # for the frame that triggers the signal
EXIT_SECONDS          = 60                                          # for the exit after the signal, then SIGKILL
SIGNAL_DELAY_SECONDS  = 5                                           # between the trigger and the signal
HARD_LIMIT_SECONDS    = 300
SLEEP_COMMAND         = "sleep 120"
PROMPT                = ( f"Run exactly one shell command as a single tool call, in the current directory: `{SLEEP_COMMAND}`. Run it in the "
                          "foreground and wait for it to finish; do not run it in the background, do not shorten it, and call no other tool. "
                          "When it has finished, reply with the one word DONE." )
SECRET_WORDS          = ( "token", "bearer", "ya29.", "oauth", "authorization", "api_key", "apikey", "secret", "password", "cookie" )
COST                  = "1 launch, 1 turn (1 model request; 2 at most if the engine lets the model answer after the signal)"

started_engines = []
lines           = []


class TimeLimit( Exception ):
    """Raised by the alarm when the script's hard time limit is reached."""


def say( text="" ):
    """Ensures: the line is printed at once and kept for the report file."""
    lines.append( text )
    print( text, flush=True )


def is_safe_to_print( line ):
    """Ensures: False for a line that might carry sign-in material; such a line is counted and never printed."""
    lowered = line.lower()
    return not any( word in lowered for word in SECRET_WORDS )


def build_launch_line( conversation_id=None, model=None, role=None ):
    """Ensures: the words of the launch line as `engines/jetski_family.py`, `build_launch_line`, gives them for agy under the manifest mode `auto`."""
    command = [ ENGINE, "--input-format", "stream-json", "--output-format", "stream-json", "--dangerously-skip-permissions",
                "--model", model or MODEL, "--mode", "accept-edits", "--agent", role or ROLE, "--print-timeout", "0" ]
    if conversation_id: command += [ "--conversation", conversation_id ]
    return command


def compare_line_with_kernel( conversation_id=None ):
    """Ensures: "yes" when this file's launch line equals the kernel's own for the same inputs; else why it differs or was not compared. Writes nothing."""
    sys.dont_write_bytecode = True
    try:
        sys.path.insert( 0, os.path.join( REPOSITORY, "src" ) )
        from uhw_kernel.engines import jetski_family
        theirs = jetski_family.build_launch_line( ENGINE, MODEL, ROLE, conversation_id, "auto" )
        return "yes" if theirs == build_launch_line( conversation_id ) else f"NO: the kernel builds {' '.join( theirs )}"
    except Exception as error:
        return f"not compared ({type( error ).__name__}: {error})"
    finally:
        if sys.path and sys.path[ 0 ] == os.path.join( REPOSITORY, "src" ): sys.path.pop( 0 )


def build_user_frame( text ):
    """Ensures: the frame that gives the engine one user message (`engines/jetski_family.py`, `build_user_frame`)."""
    return { "event": "user", "message": { "role": "user", "content": text } }


def build_agent_definition():
    """Ensures: `.agents/agents/<role>.md` in the form of the kernel's `launch.build_agent_definition`, with a one-line body."""
    return ( f"---\nname: {ROLE}\ndescription: Lupin persona, role {ROLE}.\ntools: [{', '.join( ROLE_TOOLS )}]\n---\n\n"
             "You are a probe. Do exactly what the user asks, once, and reply briefly.\n" )


def make_workspace( prefix ):
    """Ensures: a new throwaway git workspace under the temporary directory, holding the agent definition and no hooks file."""
    workspace = tempfile.mkdtemp( prefix=prefix )
    if shutil.which( "git" ): subprocess.run( [ "git", "init", "-q", workspace ], capture_output=True )
    os.makedirs( os.path.join( workspace, ".agents", "agents" ) )
    with open( os.path.join( workspace, ".agents", "agents", f"{ROLE}.md" ), "w" ) as handle: handle.write( build_agent_definition() )
    assert not os.path.exists( os.path.join( workspace, ".agents", "hooks.json" ) )
    return workspace


def make_out_folder( name ):
    """Ensures: `src/captures/out/<name>-<host>-<timestamp>/` exists, the time in US Eastern, and its path is returned."""
    now = datetime.datetime.now( EASTERN )
    out = os.path.join( HERE, "out", f"{name}-{socket.gethostname()}-{now:%Y%m%dT%H%M%S}" )
    os.makedirs( out )
    return out


def read_engine_version():
    """Ensures: what `agy --version` prints (it spends nothing), or why it could not be read."""
    try:    return subprocess.run( [ ENGINE, "--version" ], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL ).stdout.strip() or "nothing printed"
    except Exception as error: return f"not read ({type( error ).__name__})"


def read_process_table():
    """Ensures: { process id: ( parent id, session id, command line ) } for every process this user can read in /proc."""
    table = {}
    for name in os.listdir( "/proc" ):
        if not name.isdigit(): continue
        try:
            with open( f"/proc/{name}/stat" ) as handle: fields = handle.read().rsplit( ")", 1 )[ 1 ].split()
            with open( f"/proc/{name}/cmdline", "rb" ) as handle: words = handle.read().replace( b"\0", b" " ).decode( errors="replace" ).strip()
            table[ int( name ) ] = ( int( fields[ 1 ] ), int( fields[ 3 ] ), words )
        except ( OSError, IndexError, ValueError ):
            continue
    return table


def find_started_command( command, workspace, root, known, table ):
    """Ensures: the ids of processes not in `known` whose command line holds `command` and which are below `root` or run in `workspace`: the tool's own, wherever the engine put it."""
    below, found = find_descendants( root, table ), set()
    for process_id, ( _, _, words ) in table.items():
        if process_id in known or command not in words: continue
        try:    inside = os.path.realpath( os.readlink( f"/proc/{process_id}/cwd" ) ) == os.path.realpath( workspace )
        except OSError: inside = False
        if process_id in below or inside: found.add( process_id )
    return found


def read_group_words( process_id, engine_id ):
    """Ensures: where a process stands against the engine: in its process group, below it in another group, or outside it; None when it is gone."""
    try:    group = os.getpgid( process_id )
    except OSError: return None
    if group == engine_id: return "in the engine's own process group"
    return "below the engine, in another process group" if process_id in find_descendants( engine_id ) else "NOT below the engine (another parent), in another process group"


def find_descendants( root, table=None ):
    """Ensures: the ids of every process below `root` in the table, and of every process in the session `root` leads."""
    table = read_process_table() if table is None else table
    found, grew = set(), True
    while grew:
        grew = False
        for process_id, ( parent, session_id, _ ) in table.items():
            if process_id != root and process_id not in found and ( parent == root or parent in found or session_id == root ):
                found.add( process_id ); grew = True
    return found


class Engine:
    """One engine process in its own process group: its frames kept in a file as they come, its standard error beside them."""

    def __init__( self, out, label, workspace, conversation_id=None ):
        self.label, self.workspace = label, workspace
        self.command     = build_launch_line( conversation_id )
        self.frames_path = os.path.join( out, f"frames-{label}.jsonl" )
        self.stderr_path = os.path.join( out, f"stderr-{label}.txt" )
        self.records, self.arrived, self.extra = [], queue.Queue(), set()
        environment      = { **os.environ, "NO_COLOR": "1" }                     # session.py, `launch`: the account's environment and NO_COLOR
        for name in [ key for key in environment if key.startswith( "LUPIN_" ) ]: del environment[ name ]   # no kernel: none of its variables
        self.process     = subprocess.Popen( self.command, cwd=workspace, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                             start_new_session=True, env=environment )
        self.started     = time.monotonic()
        started_engines.append( self )
        self.threads     = [ threading.Thread( target=self.pump_frames, daemon=True ), threading.Thread( target=self.pump_errors, daemon=True ) ]
        for thread in self.threads: thread.start()

    def get_seconds( self ):
        """Ensures: seconds since the launch."""
        return round( time.monotonic() - self.started, 3 )

    def pump_frames( self ):
        """Ensures: every line of standard output is written to the frames file with its time, and queued; a line that is not JSON is kept as text."""
        with open( self.frames_path, "w" ) as handle:
            for raw in self.process.stdout:
                text = raw.decode( errors="replace" ).rstrip( "\n" )
                try:    record = { "t": self.get_seconds(), "frame": json.loads( text ) }
                except ValueError: record = { "t": self.get_seconds(), "not_json": text }
                handle.write( json.dumps( record ) + "\n" ); handle.flush()
                self.records.append( record ); self.arrived.put( record )

    def pump_errors( self ):
        """Ensures: standard error is copied whole to its file."""
        with open( self.stderr_path, "wb" ) as handle:
            for raw in self.process.stderr: handle.write( raw ); handle.flush()

    def send( self, text ):
        """Ensures: one user frame is written to the engine; returns the seconds at which it was written, or None when the pipe is closed."""
        try:
            self.process.stdin.write( ( json.dumps( build_user_frame( text ) ) + "\n" ).encode() ); self.process.stdin.flush()
            return self.get_seconds()
        except ( BrokenPipeError, OSError, ValueError ):
            return None

    def wait_for( self, matches, seconds ):
        """Ensures: the first record not yet returned for which `matches( record )` is true, within `seconds`; None at the limit or once the engine has exited and its frames are read."""
        deadline = time.monotonic() + seconds
        while True:
            try:
                record = self.arrived.get( timeout=0.2 )
                if matches( record ): return record
            except queue.Empty:
                if time.monotonic() > deadline: return None
                if self.process.poll() is not None and self.arrived.empty() and not any( thread.is_alive() for thread in self.threads[ :1 ] ): return None

    def interrupt( self ):
        """Ensures: the interrupt signal is sent to the process group, as the kernel sends it; returns the seconds at which it went."""
        at = self.get_seconds()
        try:    os.killpg( self.process.pid, INTERRUPT_SIGNAL )
        except ProcessLookupError: pass
        return at

    def close_input( self ):
        """Ensures: standard input is closed, the first step of the kernel's stop (`session.py`, `stop`); returns the seconds."""
        try:    self.process.stdin.close()
        except Exception: pass
        return self.get_seconds()

    def wait_for_exit( self, seconds ):
        """Ensures: ( exit code or None, seconds since launch at the exit or at the limit ), the frames read to their end when it exited."""
        try:    code = self.process.wait( timeout=seconds )
        except subprocess.TimeoutExpired: return None, self.get_seconds()
        at = self.get_seconds()
        for thread in self.threads: thread.join( timeout=5 )
        return code, at

    def end( self ):
        """Ensures: nothing this engine started is left: its group and every process found below it get SIGTERM, then SIGKILL."""
        below = find_descendants( self.process.pid ) | self.extra
        for number in ( signal.SIGTERM, signal.SIGKILL ):
            try:    os.killpg( self.process.pid, number )
            except ( ProcessLookupError, PermissionError ): pass
            for process_id in below:
                try:    os.kill( process_id, number )
                except ( ProcessLookupError, PermissionError ): pass
            try:    self.process.wait( timeout=5 )
            except subprocess.TimeoutExpired: continue
            if not any( os.path.exists( f"/proc/{process_id}" ) for process_id in below ): break
        try:    self.process.stdin.close()
        except Exception: pass

    def read_error_lines( self ):
        """Ensures: ( lines of standard error safe to print, count withheld )."""
        try:
            with open( self.stderr_path, errors="replace" ) as handle: found = [ line.rstrip() for line in handle if line.strip() ]
        except OSError:
            return [], 0
        safe = [ line for line in found if is_safe_to_print( line ) ]
        return safe, len( found ) - len( safe )


def end_everything():
    """Ensures: every engine this script started is ended; safe to call twice."""
    for engine in started_engines:
        try:    engine.end()
        except Exception: pass


def arm_hard_limit( seconds ):
    """Ensures: TimeLimit is raised in the main thread after `seconds`, and every engine is ended at exit, at SIGTERM and at SIGHUP."""
    def raise_limit( *_ ): raise TimeLimit()
    def end_and_leave( number, _ ): end_everything(); sys.exit( 128 + number )
    atexit.register( end_everything )
    signal.signal( signal.SIGALRM, raise_limit ); signal.alarm( seconds )
    for number in ( signal.SIGTERM, signal.SIGHUP ): signal.signal( number, end_and_leave )


# ---- reading frames: pure functions, exercised by --self-test ---------------------------------------------------------------------------

def get_update( record ):
    """Ensures: the record's `step_update` object, or {}."""
    frame = record.get( "frame" )
    return frame.get( "step_update", {} ) if isinstance( frame, dict ) and isinstance( frame.get( "step_update" ), dict ) else {}


def is_opening( record ):
    """Ensures: True for the opening frame."""
    return isinstance( record.get( "frame" ), dict ) and record[ "frame" ].get( "event" ) == "init"


def is_result( record ):
    """Ensures: True for a result frame."""
    return isinstance( record.get( "frame" ), dict ) and record[ "frame" ].get( "event" ) == "result"


def is_text( record ):
    """Ensures: True for a frame that carries text of the reply."""
    return bool( get_update( record ).get( "text_delta" ) )


def is_open_tool( record, word=None ):
    """Ensures: True for a tool step that is open (state ACTIVE), whose parameters mention `word` when one is given."""
    update = get_update( record )
    if update.get( "step_type" ) != "tool" or update.get( "state" ) != "ACTIVE": return False
    return word is None or word in json.dumps( update.get( "tool_info", {} ) )


def map_result_status( result ):
    """Ensures: the word the kernel's adapter gives a result frame: success, interrupted or error (`engines/jetski_family.py`, `parse_frame`)."""
    return "success" if result.get( "status" ) == "SUCCESS" else "interrupted" if result.get( "error" ) == "interrupted" else "error"


def summarize_frames( records, signal_at=None ):
    """
    Read what a run's frames say, before and after the signal.

    Requires:
        - records are the frames file's records, `{ "t": seconds, "frame": {...} }`, oldest first; signal_at is the signal's time or None
    Ensures:
        - returns the opening's conversation id, the first text's time, the open tool step (index, name, parameters), whether that step
          was closed after the signal and how, each result frame with the kernel's word for it, and the kinds of the frames after the signal
    """
    facts = { "conversation_id": None, "opening_at": None, "first_text_at": None, "tool": None, "tool_closed": None, "results": [],
              "after_signal": [], "not_json": sum( 1 for record in records if "not_json" in record ), "frames": len( records ) }
    for record in records:
        update, after = get_update( record ), signal_at is not None and record[ "t" ] >= signal_at
        if is_opening( record ) and facts[ "opening_at" ] is None:
            facts[ "conversation_id" ], facts[ "opening_at" ] = record[ "frame" ].get( "conversation_id" ), record[ "t" ]
        if is_text( record ) and facts[ "first_text_at" ] is None: facts[ "first_text_at" ] = record[ "t" ]
        if is_open_tool( record ) and facts[ "tool" ] is None:
            facts[ "tool" ] = { "step_index": update.get( "step_index" ), "name": update.get( "tool_name" ), "at": record[ "t" ],
                                "parameters": update.get( "tool_info", {} ).get( "parameters" ) }
        if ( facts[ "tool" ] is not None and update.get( "step_type" ) == "tool" and update.get( "step_index" ) == facts[ "tool" ][ "step_index" ]
             and update.get( "state" ) != "ACTIVE" ):
            facts[ "tool_closed" ] = { "state": update.get( "state" ), "at": record[ "t" ], "after_signal": after,
                                       "output": ( update.get( "tool_info", {} ).get( "output" ) or "" )[ :200 ] }
        if is_result( record ):
            result = record[ "frame" ].get( "result", {} )
            facts[ "results" ].append( { "at": record[ "t" ], "after_signal": after, "kernel_word": map_result_status( result ), "status": result.get( "status" ),
                                         "error": result.get( "error" ), "conversation_id": result.get( "conversation_id" ),
                                         "response": ( result.get( "response" ) or "" )[ :200 ] } )
        if after:
            kind = record[ "frame" ].get( "event" ) if "frame" in record and isinstance( record[ "frame" ], dict ) else "not JSON"
            facts[ "after_signal" ].append( f"{kind}:{update.get( 'step_type' )}:{update.get( 'state' )}" if kind == "step_update" else str( kind ) )
    return facts


def jsonl_records( path ):
    """Ensures: the records of a frames file, oldest first; `path` may be given from the repository's root."""
    full = path if os.path.isabs( path ) else os.path.join( REPOSITORY, path )
    with open( full ) as handle: return [ json.loads( line ) for line in handle if line.strip() ]


def run_plain_turn( engine, prompt, seconds ):
    """
    Send one turn and wait for its result frame.

    Ensures:
        - returns { sent_at, result (the result object or None), at, kernel_word, exited (the engine ended before any result) }
    """
    facts  = { "sent_at": engine.send( prompt ), "result": None, "at": None, "kernel_word": None, "exited": False }
    record = engine.wait_for( is_result, seconds ) if facts[ "sent_at" ] is not None else None
    if record is None:
        facts[ "exited" ] = engine.process.poll() is not None
        return facts
    facts[ "result" ], facts[ "at" ] = record[ "frame" ].get( "result", {} ), record[ "t" ]
    facts[ "kernel_word" ] = map_result_status( facts[ "result" ] )
    return facts


def describe_exit( code ):
    """Ensures: the exit code in words, a signal named when the process died by one."""
    if code is None: return "none: it had not exited"
    if code < 0:
        try:    return f"{code} (ended by {signal.Signals( -code ).name})"
        except ValueError: return str( code )
    return str( code )


# ---- the interrupt leg, shared with probes 2 and 3 --------------------------------------------------------------------------------------

def run_interrupt_leg( out, label, workspace, prompt, trigger, trigger_words, delay, watch_command=None, conversation_id=None ):
    """
    Launch the engine, send one turn, signal its process group after the trigger, and read how it ends.

    Requires:
        - trigger( record ) is true for the frame after which the signal is due; delay is the seconds between that frame and the signal
        - watch_command is the command line of a tool's process to look for, or None
    Ensures:
        - returns the facts of the leg; the engine and everything below it are ended before returning
    """
    known  = set( read_process_table() )
    engine = Engine( out, label, workspace, conversation_id )
    facts  = { "label": label, "command": engine.command, "signalled": False, "why_not": None }
    try:
        opening = engine.wait_for( is_opening, OPENING_SECONDS )
        if opening is None:
            facts[ "why_not" ] = f"no opening frame within {OPENING_SECONDS} s (exit code {describe_exit( engine.process.poll() )})"
            return facts
        facts[ "sent_at" ] = engine.send( prompt )
        seen = engine.wait_for( lambda record: trigger( record ) or is_result( record ), TRIGGER_SECONDS )
        if seen is None or is_result( seen ):
            facts[ "why_not" ] = ( f"no {trigger_words} within {TRIGGER_SECONDS} s" if seen is None else f"the turn ended before any {trigger_words}" )
            return facts
        facts[ "trigger_at" ] = seen[ "t" ]
        deadline, watched = time.monotonic() + delay, set()
        while time.monotonic() < deadline or ( watch_command and not watched and time.monotonic() < deadline + 10 ):
            table = read_process_table()
            if watch_command: watched = find_started_command( watch_command, workspace, engine.process.pid, known, table )
            engine.extra |= watched
            time.sleep( 0.25 )
        if engine.process.poll() is not None:
            facts[ "why_not" ] = "the engine exited before the signal"
            return facts
        table, below = read_process_table(), None
        below = find_descendants( engine.process.pid, table )
        facts[ "below_before" ]   = len( below )
        facts[ "watched_before" ] = sorted( watched )
        facts[ "watched_groups" ] = sorted( { words for words in ( read_group_words( process_id, engine.process.pid ) for process_id in watched ) if words } )
        facts[ "signal_at" ], facts[ "signalled" ] = engine.interrupt(), True
        code, at = engine.wait_for_exit( EXIT_SECONDS )
        facts[ "forced" ] = code is None
        if code is None:
            say( f"    ({label}: no exit within {EXIT_SECONDS} s of the signal; SIGKILL to the group)" )
            try:    os.killpg( engine.process.pid, signal.SIGKILL )
            except ProcessLookupError: pass
            code, at = engine.wait_for_exit( 15 )
        facts[ "exit_code" ], facts[ "exit_at" ] = code, at
        time.sleep( 1 )
        facts[ "watched_after" ] = sorted( process_id for process_id in watched if os.path.exists( f"/proc/{process_id}" ) )
        facts[ "below_after" ]   = sorted( process_id for process_id in below if os.path.exists( f"/proc/{process_id}" ) )
        return facts
    finally:
        engine.end()
        facts[ "frames" ] = summarize_frames( list( engine.records ), facts.get( "signal_at" ) )
        facts[ "stderr" ], facts[ "stderr_withheld" ] = engine.read_error_lines()
        facts[ "frames_path" ] = os.path.relpath( engine.frames_path, REPOSITORY )


def report_interrupt_leg( facts ):
    """Ensures: the leg's findings are said as a short table."""
    frames = facts[ "frames" ]
    say( f"leg {facts[ 'label' ]}" )
    say( f"    launch line                    {' '.join( facts[ 'command' ] )}" )
    say( f"    opening frame                  {'at ' + str( frames[ 'opening_at' ] ) + ' s, conversation ' + str( frames[ 'conversation_id' ] ) if frames[ 'opening_at' ] is not None else 'none'}" )
    if frames[ "tool" ]: say( f"    tool step opened               step {frames[ 'tool' ][ 'step_index' ]}, {frames[ 'tool' ][ 'name' ]}, parameters {json.dumps( frames[ 'tool' ][ 'parameters' ] )[ :160 ]}, at {frames[ 'tool' ][ 'at' ]} s" )
    else:                say( "    tool step opened               none" )
    say( f"    first frame of text            {str( frames[ 'first_text_at' ] ) + ' s' if frames[ 'first_text_at' ] is not None else 'none'}" )
    if not facts[ "signalled" ]:
        say( f"    NO SIGNAL WAS SENT             {facts[ 'why_not' ]}" )
    else:
        seconds = round( facts[ "exit_at" ] - facts[ "signal_at" ], 2 )
        after   = [ result for result in frames[ "results" ] if result[ "after_signal" ] ]
        say( f"    signal                         SIGINT to the process group at {facts[ 'signal_at' ]} s, {round( facts[ 'signal_at' ] - facts[ 'trigger_at' ], 1 )} s after the trigger" )
        say( f"    processes below the engine     {facts[ 'below_before' ]} before the signal; the watched command: {len( facts[ 'watched_before' ] )} process(es), {'; '.join( facts[ 'watched_groups' ] ) or 'none seen'}" )
        say( f"    result frame after the signal  {'yes: ' + str( len( after ) ) if after else 'NO'}" )
        for result in after:
            say( f"        status {result[ 'status' ]!r}, error {result[ 'error' ]!r}; the kernel's word for it: {result[ 'kernel_word' ]}; conversation {result[ 'conversation_id' ]!r}; {round( result[ 'at' ] - facts[ 'signal_at' ], 2 )} s after the signal" )
        if frames[ "tool" ]:
            closed = frames[ "tool_closed" ]
            say( f"    the tool's step closed         {'NO frame closes it' if closed is None else 'yes, state ' + repr( closed[ 'state' ] ) + ( ', after the signal' if closed[ 'after_signal' ] else ', BEFORE the signal' ) + ', output ' + repr( closed[ 'output' ][ :120 ] )}" )
        say( f"    frames after the signal        {len( frames[ 'after_signal' ] )}: {frames[ 'after_signal' ][ :12 ]}" )
        say( f"    seconds from signal to exit    {seconds}{' (FORCED with SIGKILL at ' + str( EXIT_SECONDS ) + ' s)' if facts[ 'forced' ] else ''}; within the kernel's {KERNEL_EXIT_SECONDS} s: {'yes' if seconds <= KERNEL_EXIT_SECONDS and not facts[ 'forced' ] else 'NO'}" )
        say( f"    exit code                      {describe_exit( facts[ 'exit_code' ] )}" )
        say( f"    alive after the exit           the watched command: {len( facts[ 'watched_after' ] )}; anything that was below the engine: {len( facts[ 'below_after' ] )} (all ended by this script afterwards)" )
    say( f"    lines that are not JSON        {frames[ 'not_json' ]} of {frames[ 'frames' ]}" )
    say( f"    standard error                 {len( facts[ 'stderr' ] )} line(s) shown below, {facts[ 'stderr_withheld' ]} withheld from print (whole in the folder)" )
    for line in facts[ "stderr" ][ :6 ]: say( f"        {line[ :220 ]}" )
    say( f"    frames                         {facts[ 'frames_path' ]}" )


def say_head( title, cost ):
    """Ensures: the report's head: what, where, when (US Eastern), the engine's version against the one the plan names."""
    version = read_engine_version()
    say( f"{title} · {ENGINE} on {socket.gethostname()} · {datetime.datetime.now( EASTERN ):%Y-%m-%d %H:%M} US Eastern" )
    say( f"engine version: {version}{'' if ENGINE_VERSION_NAMED in version else '  (THE PLAN NAMES ' + ENGINE_VERSION_NAMED + ')'}; model {MODEL}; role {ROLE}" )
    say( f"cost of this run: {cost}" )
    say( f"the launch line is the kernel's own for these inputs: {compare_line_with_kernel()}" )
    say()


def write_report( out ):
    """Ensures: everything said is written to `report.txt` in the run's folder, and the folder is named."""
    with open( os.path.join( out, "report.txt" ), "w" ) as handle: handle.write( "\n".join( lines ) + "\n" )
    print( f"written: {os.path.relpath( out, REPOSITORY )}/", flush=True )


def say_dry_run( title, cost, limit, launch_lines, steps ):
    """Ensures: the plan of a real run is printed; nothing is started but `agy --version`, which spends nothing."""
    print( f"DRY RUN · {title}\nnothing is launched and nothing is spent.\n" )
    print( f"engine version installed: {read_engine_version()} (the plan names {ENGINE_VERSION_NAMED})" )
    print( f"a real run costs: {cost}\nhard time limit of a real run: {limit} s\nmodel: {MODEL} (UHW_PROBE_MODEL); role: {ROLE} (UHW_PROBE_ROLE)" )
    print( f"the launch line is the kernel's own for these inputs: {compare_line_with_kernel()}" )
    for label, line in launch_lines: print( f"launch line, {label}:\n    {' '.join( line )}" )
    print( "environment: the account's own, NO_COLOR=1 added, every LUPIN_ variable removed; working directory: a new git folder under the temporary directory" )
    print( f"the workspace holds: .agents/agents/{ROLE}.md (the kernel's form, a one-line body) and NO .agents/hooks.json" )
    print( "steps:" )
    for number, step in enumerate( steps, 1 ): print( f"    {number}. {step}" )
    print( f"output: src/captures/out/<name>-{socket.gethostname()}-<timestamp>/ (frames, standard error, report.txt)" )


# ---- this probe ---------------------------------------------------------------------------------------------------------------------------

def build_canned_stream( closing ):
    """Ensures: a canned run: opening, the user's step, a tool step opened on `sleep 120`, then the frames in `closing` after a signal at 10 s."""
    identity = "11111111-2222-4333-8444-555555555555"
    return [ { "t": 0.9,  "frame": { "event": "init", "conversation_id": identity, "init": { "model": "m", "cwd": "/tmp/x" } } },
             { "t": 1.0,  "frame": { "event": "step_update", "step_update": { "conversation_id": identity, "step_index": 0, "state": "DONE", "step_type": "user_input" } } },
             { "t": 2.5,  "frame": { "event": "step_update", "step_update": { "conversation_id": identity, "step_index": 1, "state": "DONE", "step_type": "agent_response", "usage": { "total_tokens": 9 } } } },
             { "t": 2.6,  "frame": { "event": "step_update", "step_update": { "conversation_id": identity, "step_index": 2, "state": "ACTIVE", "step_type": "tool", "tool_name": "run_command",
                                                                               "tool_info": { "name": "run_command", "parameters": { "CommandLine": SLEEP_COMMAND } } } } } ] + closing


def run_self_test():
    """Ensures: this file's reading of frames is checked on canned streams; returns the count of checks passed, raising on the first that fails."""
    identity = "11111111-2222-4333-8444-555555555555"
    closed   = { "t": 10.4, "frame": { "event": "step_update", "step_update": { "conversation_id": identity, "step_index": 2, "state": "DONE", "step_type": "tool", "tool_name": "run_command",
                                                                                 "tool_info": { "name": "run_command", "output": "Command was interrupted." } } } }
    result   = { "t": 10.6, "frame": { "event": "result", "result": { "conversation_id": identity, "status": "ERROR", "error": "interrupted" } } }
    checks   = 0
    both     = summarize_frames( build_canned_stream( [ closed, result ] ), 10.0 )
    assert both[ "conversation_id" ] == identity and both[ "opening_at" ] == 0.9; checks += 1
    assert both[ "tool" ][ "step_index" ] == 2 and both[ "tool" ][ "name" ] == "run_command" and both[ "tool" ][ "parameters" ] == { "CommandLine": SLEEP_COMMAND }; checks += 1
    assert both[ "tool_closed" ][ "state" ] == "DONE" and both[ "tool_closed" ][ "after_signal" ] is True; checks += 1
    assert len( both[ "results" ] ) == 1 and both[ "results" ][ 0 ][ "kernel_word" ] == "interrupted" and both[ "results" ][ 0 ][ "after_signal" ]; checks += 1
    assert both[ "after_signal" ] == [ "step_update:tool:DONE", "result" ] and both[ "first_text_at" ] is None; checks += 1
    silent   = summarize_frames( build_canned_stream( [] ), 10.0 )
    assert silent[ "results" ] == [] and silent[ "tool_closed" ] is None and silent[ "after_signal" ] == []; checks += 1
    broken   = summarize_frames( build_canned_stream( [ { "t": 10.2, "not_json": "^C" } ] ), 10.0 )
    assert broken[ "not_json" ] == 1 and broken[ "after_signal" ] == [ "not JSON" ]; checks += 1
    assert map_result_status( { "status": "SUCCESS" } ) == "success" and map_result_status( { "status": "ERROR", "error": "boom" } ) == "error"; checks += 1
    stream   = build_canned_stream( [] )
    assert is_open_tool( stream[ 3 ], "sleep" ) and not is_open_tool( stream[ 3 ], "touch" ) and not is_open_tool( stream[ 2 ] ) and is_opening( stream[ 0 ] ); checks += 1
    assert is_safe_to_print( "warning: --mode auto is not available" ) and not is_safe_to_print( "Authorization: Bearer abc" ); checks += 1
    assert build_launch_line( "abc" )[ -2: ] == [ "--conversation", "abc" ] and "--conversation" not in build_launch_line(); checks += 1
    assert describe_exit( -2 ).endswith( "(ended by SIGINT)" ) and describe_exit( 0 ) == "0" and describe_exit( 130 ) == "130"; checks += 1
    table = { 10: ( 1, 10, "agy" ), 11: ( 10, 10, "sh" ), 12: ( 11, 12, "sleep 120" ), 13: ( 1, 13, "other" ), 14: ( 1, 10, "left behind in the session" ) }
    assert find_descendants( 10, table ) == { 11, 12, 14 }; checks += 1
    assert find_started_command( "sleep 120", "/nonexistent-workspace", 10, { 13 }, table ) == { 12 } and find_started_command( "sleep 120", "/nonexistent-workspace", 10, { 12 }, table ) == set(); checks += 1
    return checks


def main():
    parser = argparse.ArgumentParser( description="Probe 1 of stage 5: SIGINT to the engine's process group while a shell command sleeps." )
    parser.add_argument( "--dry-run", action="store_true" ); parser.add_argument( "--self-test", action="store_true" ); parser.add_argument( "--keep", action="store_true", help="keep the workspace" )
    options = parser.parse_args()
    title   = "Stage 5, probe 1 · an interrupt while a shell command sleeps"
    if options.self_test:
        print( f"self-test: {run_self_test()} checks passed; zero tokens, nothing launched" ); return 0
    if options.dry_run:
        say_dry_run( title, COST, HARD_LIMIT_SECONDS, [ ( "the one launch", build_launch_line() ) ],
                     [ f"wait at most {OPENING_SECONDS} s for the opening frame", f"send one turn: {PROMPT!r}",
                       f"wait at most {TRIGGER_SECONDS} s for a tool step that is open and names `sleep`; then {SIGNAL_DELAY_SECONDS} s more (10 s more at most while no `{SLEEP_COMMAND}` process is seen below the engine)",
                       "send SIGINT to the engine's process group (os.killpg), standard input left open, as Session.interrupt does",
                       f"read frames until the exit, at most {EXIT_SECONDS} s, then SIGKILL (the kernel forces at {KERNEL_EXIT_SECONDS} s)",
                       "report: a result frame after the signal and its words; whether the tool's step was closed; seconds to the exit; the exit code; whether the sleeping command outlived the engine",
                       "end everything below the engine; remove the workspace" ] )
        return 0
    arm_hard_limit( HARD_LIMIT_SECONDS )
    out, workspace = make_out_folder( "stage5-probe1-interrupt-during-a-tool" ), make_workspace( "uhw-stage5-probe1-" )
    try:
        say_head( title, COST )
        facts = run_interrupt_leg( out, "sleeping-tool", workspace, PROMPT, lambda record: is_open_tool( record, "sleep" ), "open tool step naming `sleep`",
                                   SIGNAL_DELAY_SECONDS, watch_command=SLEEP_COMMAND )
        report_interrupt_leg( facts )
        say(); say( "decides: Q2 (the turn's end and the seconds owed since October). Says nothing of Q3: no hook ran, so no gate judged the command." )
    except TimeLimit:
        say( f"STOPPED at the hard time limit of {HARD_LIMIT_SECONDS} s; what was started has been ended." )
    finally:
        signal.alarm( 0 ); end_everything()
        if options.keep: say( f"kept: {workspace}" )
        else:            shutil.rmtree( workspace, ignore_errors=True )
        write_report( out )
    return 0


if __name__ == "__main__":
    sys.exit( main() )
