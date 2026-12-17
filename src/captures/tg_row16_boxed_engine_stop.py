#!/usr/bin/env python3
"""
Trust-gate row 16: what each of the kernel's ways of ending an engine does when the engine runs inside a bubblewrap box.
Zero tokens; no engine is launched; about three minutes. Standard library only.

    python3 src/captures/tg_row16_boxed_engine_stop.py            # every part
    python3 src/captures/tg_row16_boxed_engine_stop.py --runs 1   # one run a line instead of three
    python3 src/captures/tg_row16_boxed_engine_stop.py --corpus /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus
                                                                  # part 6 as well: who would notice a process table of their own
    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_row16_boxed_engine_stop.py --build $B
                                                                  # stop clause 3 of the box's stage (trust-gate row 80): only the ruled
                                                                  # line and the build's, parts 2 to 5, then part 7, which compares each
                                                                  # with the typed expected rows (`EXPECTED_ROWS`) and with the other, act
                                                                  # by act, and exits 1 on a difference, a failed run or a stray process
    python3 src/captures/tg_row16_boxed_engine_stop.py --stand-in # the same on tg_box_agreement.py's stand-in made from the reference

The kernel launches an engine in a session of its own (`start_new_session=True`, `src/uhw_kernel/session.py`) and ends it
in three ways, each addressed to the process GROUP, not to the one process it holds: an interrupt (SIGINT to the group),
a stop (stdin closed, then SIGTERM to the group, then SIGKILL to the group), and a kill (SIGKILL to the group). It counts
an engine as exited when the process it holds is reaped AND both output pipes are at their end. This script launches a
stand-in the same way, under each launch line, does each of those things, and prints what happened.

The stand-in for an engine (written to a temporary folder, removed at the end):
    - records each SIGINT and SIGTERM it receives, then takes 0.6 s to "shut down cleanly", says so, and exits 7;
    - exits 5 when its stdin ends;
    - has two children: `child`, a process in its own group (as a program an engine runs directly), and `tool`, a process
      started in a session of its own, which is how Claude Code starts each shell tool on this host (seen with `ps`).
The naive stand-in is `sleep`: no handler of its own, so a signal does whatever the launch line left it to do.

Parts:
    1. the host: versions;
    2. every launch line under every way of ending, the engine-like stand-in;
    3. the same lines inside a memory scope, with two more ways: the scope stopped, the scope killed;
    4. the naive stand-in, where an ignored signal would show;
    5. the launching process dies (a kernel restart leaves its engines running and takes them back): what survives;
    6. with `--corpus`: the real lines of the trust gate's corpus that name a program which lists, inspects or signals
       processes. A rough count by pattern, in front of any here-document: an upper bound on the lines that would behave
       differently in a box with a process table of its own, where only the box's own processes exist.

Columns: `code` is what the launching process is given as the exit status (negative: killed by that signal); `heard` is
what the stand-in recorded; `clean` says whether it finished its clean shutdown; `seen at` is when the kernel would count
the engine exited, in seconds after the act (`never`: not within 5 s); `left` names what was still running 5 s after.

It writes nothing outside a temporary folder and its own transient scopes, and ends every process it started.
"""
import argparse
import concurrent.futures
import os
import glob
import json
import random
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

HERE_FOLDER   = os.path.dirname( os.path.abspath( __file__ ) )
WATCH_SECONDS = 5.0
READY_SECONDS = 10.0
SESSION       = random.randint( 100, 899 )

STAND_IN = r'''
import os, select, signal, subprocess, sys, time
folder, child_seconds, tool_seconds, reads_stdin = sys.argv[ 2 ], sys.argv[ 3 ], sys.argv[ 4 ], sys.argv[ 5 ] == "stdin"
heard = []
def note( name, text="" ):
    with open( os.path.join( folder, name ), "a" ) as file: file.write( text )
def hear( number, frame ):
    heard.append( number )
    note( "heard", signal.Signals( number ).name + " " )
signal.signal( signal.SIGINT, hear )
signal.signal( signal.SIGTERM, hear )
quiet = dict( stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
subprocess.Popen( [ "sleep", child_seconds ], **quiet )
subprocess.Popen( [ "sleep", tool_seconds ], start_new_session=True, **quiet )
note( "ready" )
while not heard:
    if reads_stdin:
        ready, _, _ = select.select( [ sys.stdin ], [], [], 0.05 )
        if ready and os.read( 0, 4096 ) == b"":
            note( "eof" )
            sys.exit( 5 )
    else:
        time.sleep( 0.05 )
time.sleep( 0.6 )
note( "clean" )
sys.exit( 7 )
'''

NAIVE = r'''
import os, sys
open( os.path.join( sys.argv[ 2 ], "ready" ), "a" ).close()
os.execvp( "sleep", [ "sleep", sys.argv[ 3 ] ] )
'''


def build_box( folder, *options ):
    return [ "bwrap", *options, "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", folder, folder, "--" ]


DEAF_OUTSIDE = [ "env", "--ignore-signal=INT,TERM" ]
DEAF_INSIDE  = [ "env", "--default-signal=INT,TERM" ]
# the box's first process is a shell that runs the engine as its child, waits, and exits with its status; when the first
# process of a process table exits, Linux ends every process left in that table
WAITING_SHELL = [ "sh", "-c", 'env --default-signal=INT,TERM "$@"; exit $?', "sh" ]

# name -> ( words in front of the box, the box's options, words between the box and the engine ); None for no box
LINES = {
    "no box (today)"                    : None,
    "box, die-with-parent (the sketch)" : ( [], [ "--die-with-parent" ], [] ),
    "box alone"                         : ( [], [], [] ),
    "deaf box alone"                    : ( DEAF_OUTSIDE, [], DEAF_INSIDE ),
    "box, own process table, die-w-p"   : ( [], [ "--die-with-parent", "--unshare-pid" ], [] ),
    "box, own process table"            : ( [], [ "--unshare-pid" ], [] ),
    "box, own table, new session"       : ( [], [ "--unshare-pid", "--new-session" ], [] ),
    "deaf box, own process table"       : ( DEAF_OUTSIDE, [ "--unshare-pid" ], DEAF_INSIDE ),
    "deaf box, own table, die-w-p"      : ( DEAF_OUTSIDE, [ "--die-with-parent", "--unshare-pid" ], DEAF_INSIDE ),
    "deaf box, signals not given back"  : ( DEAF_OUTSIDE, [ "--unshare-pid" ], [] ),
    "deaf box, own table, engine first" : ( DEAF_OUTSIDE, [ "--unshare-pid", "--as-pid-1" ], DEAF_INSIDE ),
    "box, own table, shell first"       : ( [], [ "--unshare-pid", "--as-pid-1" ], WAITING_SHELL[ :2 ] + [ '"$@"; exit $?', "sh" ] ),
    "deaf box, own table, shell first"  : ( DEAF_OUTSIDE, [ "--unshare-pid", "--as-pid-1" ], WAITING_SHELL ),
}
PART_2_LINES = [ name for name in LINES if name != "deaf box, signals not given back" ]
PART_3_LINES = [ "no box (today)", "box, own process table, die-w-p", "deaf box, own table, shell first" ]
PART_4_LINES = [ "no box (today)", "deaf box alone", "box, own process table", "deaf box, own process table", "deaf box, signals not given back",
                 "deaf box, own table, engine first", "box, own table, shell first", "deaf box, own table, shell first" ]
PART_5_LINES = [ "no box (today)", "box, die-with-parent (the sketch)", "box alone", "deaf box alone", "box, own process table, die-w-p",
                 "box, own process table", "deaf box, own process table", "deaf box, own table, die-w-p",
                 "deaf box, own table, engine first", "box, own table, shell first", "deaf box, own table, shell first" ]

ACTS       = [ "interrupt: INT to the group", "stop, step 1: stdin closed", "stop, step 2: TERM to the group",
               "kill: KILL to the group", "TERM to the one process", "KILL to the one process" ]
SCOPE_ACTS = [ "the scope stopped", "the scope killed" ]
NAIVE_ACTS = [ "interrupt: INT to the group", "stop, step 2: TERM to the group" ]

# `--build` (trust-gate row 80; the plan of the box's stage, row B10, `TG-Box-3` to `TG-Box-6`): the ruled line as the
# build makes it, with the box's full options, measured beside the ruled line as this script measured it for the stopping
# spec's Section 10. The two rows of each act are compared cell by cell; `seen at` only as seen or never, being a time
RULED_LINE = "deaf box, own table, shell first"
BUILT_LINE = "the build's line"
BUILT      = []                                                  # the function that makes the build's line for a run's folder
SEED_DEAFNESS_DROPPED = False                                    # `--seed`: part 7 must list the acts this changes and exit 1


# What a pass is, typed (the plan of the box's stage, row B10 and stop clause 3): the ruled line's row for each act, as the
# stopping spec's Section 10 gives it for the test VM (2026-12-15: heard and finished, the engine's own status, nothing
# left, the exit counted on time, the engine surviving the launching process; the same inside a memory scope, and
# stopping or killing the scope leaves nothing), in this script's columns. ( part, act, in a scope ) -> code, heard,
# clean, `seen at` as seen or never, left; part 5 has the one column, left. The two acts on the one process are no act
# of the kernel's: the kernel signals the group, and the row says what the fallback that signals the one process leaves.
EXPECTED_ROWS = {
    ( 2, "interrupt: INT to the group",     False ) : [ "7",    "SIGINT",       "yes", "seen",  "nothing" ],
    ( 2, "stop, step 1: stdin closed",      False ) : [ "5",    "end of stdin", "yes", "seen",  "nothing" ],
    ( 2, "stop, step 2: TERM to the group", False ) : [ "7",    "SIGTERM",      "yes", "seen",  "nothing" ],
    ( 2, "kill: KILL to the group",         False ) : [ "-9",   "nothing",      "no",  "seen",  "nothing" ],
    ( 2, "TERM to the one process",         False ) : [ "None", "nothing",      "no",  "never", "engine, child, tool, box" ],
    ( 2, "KILL to the one process",         False ) : [ "-9",   "nothing",      "no",  "never", "engine, child, tool, box" ],
    ( 3, "interrupt: INT to the group",     True  ) : [ "7",    "SIGINT",       "yes", "seen",  "nothing" ],
    ( 3, "stop, step 1: stdin closed",      True  ) : [ "5",    "end of stdin", "yes", "seen",  "nothing" ],
    ( 3, "stop, step 2: TERM to the group", True  ) : [ "7",    "SIGTERM",      "yes", "seen",  "nothing" ],
    ( 3, "kill: KILL to the group",         True  ) : [ "-9",   "nothing",      "no",  "seen",  "nothing" ],
    ( 3, "the scope stopped",               True  ) : [ "7",    "SIGTERM",      "yes", "seen",  "nothing" ],
    ( 3, "the scope killed",                True  ) : [ "-9",   "nothing",      "no",  "seen",  "nothing" ],
    ( 4, "interrupt: INT to the group",     False ) : [ "130",  "nothing",      "no",  "seen",  "nothing" ],
    ( 4, "stop, step 2: TERM to the group", False ) : [ "143",  "nothing",      "no",  "seen",  "nothing" ],
    ( 5, "the launching process dies",      False ) : [ "engine, child, tool, box" ],
    ( 5, "the launching process dies",      True  ) : [ "engine, child, tool, box" ],
}


def compare_with_typed( key, row ):
    """Return the columns in which a measured row differs from the typed expected row of its act; every column when the act has no typed row."""
    expected = EXPECTED_ROWS.get( key )
    if expected is None: return [ "no typed row for this act" ]
    if any( cell.startswith( "FAULT" ) for cell in row ): return [ "a run failed" ]
    coarse = [ cell if index != 3 or len( row ) == 1 else ( "never" if "never" in cell else "seen" ) for index, cell in enumerate( row ) ]
    heads  = [ "left" ] if len( expected ) == 1 else [ "code", "heard", "clean", "seen at", "left" ]
    return [ f"{head} `{found}`, typed `{wanted}`" for head, found, wanted in zip( heads, coarse, expected ) if found != wanted ] + ( [ "the row's length" ] if len( coarse ) != len( expected ) else [] )


def make_built_line( module, root ):
    """Return a function ( folder, engine ) -> the build's boxed line, the run's folder its worktree, the box's full options."""
    main, home = os.path.join( root, "main" ), os.path.expanduser( "~" )
    os.makedirs( os.path.join( main, ".git", "hooks" ) )
    state = os.path.join( home, ".gemini", "antigravity-cli" )
    if not os.path.isdir( state ): state = os.path.join( root, "state" ); os.makedirs( state )

    def built( folder, engine ):
        """The build's line around one run's engine."""
        facts = module.BoxFacts( worktree=folder, main_checkout=main, engine_state=state, home=home, key_file=os.path.join( home, ".lupin", "notification-api.key" ),
                                 other_engine_state=(), persona_folder="", shared_folders=() )
        line = module.build_boxed_line( engine, facts, module.Host() )
        return line[ 2: ] if SEED_DEAFNESS_DROPPED else line      # the self-check's seed: bubblewrap no longer deaf
    return built


def compare_rows( ruled, built ):
    """Return the columns in which the build's row differs from the ruled line's; `seen at` compared as seen or never."""
    if any( cell.startswith( "FAULT" ) for cell in ruled + built ): return [ "a run failed" ]
    coarse = lambda row: [ cell if index != 3 or len( row ) == 1 else ( "never" if "never" in cell else "seen" ) for index, cell in enumerate( row ) ]
    heads  = [ "left" ] if len( ruled ) == 1 else [ "code", "heard", "clean", "seen at", "left" ]
    return [ head for head, one, other in zip( heads, coarse( ruled ), coarse( built ) ) if one != other ]


def list_processes():
    found = []
    for name in os.listdir( "/proc" ):
        if not name.isdigit(): continue
        try:
            with open( f"/proc/{name}/cmdline", "rb" ) as file: words = file.read().split( b"\0" )
        except OSError:
            continue
        found.append( ( int( name ), [ word.decode( "utf-8", "replace" ) for word in words if word ] ) )
    return found


def find_left( token, seconds ):
    """Which of the run's processes exist now: the engine, its child, its tool, the naive sleep; with their process numbers."""
    names, numbers = [], []
    for number, words in list_processes():
        if number == os.getpid(): continue
        kind = None
        if token in words and words[ 0 ] not in ( "bwrap", "env", "systemd-run", "sh" ): kind = "engine"
        elif words[ :1 ] == [ "sleep" ] and words[ 1: ] == [ seconds[ "child" ] ]: kind = "child"
        elif words[ :1 ] == [ "sleep" ] and words[ 1: ] == [ seconds[ "tool" ] ]:  kind = "tool"
        elif words[ :1 ] == [ "sleep" ] and words[ 1: ] == [ seconds[ "naive" ] ]: kind = "engine"
        elif token in words: kind = "box"
        if kind is not None:
            numbers.append( number )
            if kind not in names: names.append( kind )
    order = [ "engine", "child", "tool", "box" ]
    return [ name for name in order if name in names ], numbers


def read_note( folder, name ):
    try:
        with open( os.path.join( folder, name ) ) as file: return file.read().strip()
    except OSError:
        return None


def run_once( number, line, act, root, scoped=False, naive=False, parent_dies=False ):
    token   = f"tgrow16-{SESSION}-{number:04d}"
    folder  = os.path.join( root, token )
    os.mkdir( folder )
    seconds = { key: f"{SESSION}{number:04d}{digit}" for key, digit in ( ( "child", 1 ), ( "tool", 2 ), ( "naive", 3 ) ) }
    if naive: engine = [ sys.executable, os.path.join( root, "naive.py" ), token, folder, seconds[ "naive" ] ]
    else:     engine = [ sys.executable, os.path.join( root, "stand_in.py" ), token, folder, seconds[ "child" ], seconds[ "tool" ],
                         "none" if parent_dies else "stdin" ]
    shape = LINES[ line ]
    if shape == "build": command = BUILT[ 0 ]( folder, engine )
    else:                command = engine if shape is None else shape[ 0 ] + build_box( folder, *shape[ 1 ] ) + shape[ 2 ] + engine
    unit = f"{token}.scope"
    if scoped: command = [ "systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={token}", "--" ] + command
    result = { "code": None, "heard": "", "clean": False, "eof": False, "exit_at": None, "pipes_at": None, "left": [], "fault": None }
    process = None
    try:
        if parent_dies:
            helper = ( "import subprocess, sys\n"
                       "subprocess.Popen( sys.argv[ 1: ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True )\n"
                       "import time; time.sleep( 1.0 )\n" )
            subprocess.Popen( [ sys.executable, "-c", helper ] + command, cwd=folder )
        else:
            process = subprocess.Popen( command, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True )
            os.set_blocking( process.stdout.fileno(), False )
        limit = time.monotonic() + READY_SECONDS
        while read_note( folder, "ready" ) is None and time.monotonic() < limit: time.sleep( 0.02 )
        if read_note( folder, "ready" ) is None:
            result[ "fault" ] = "never ready" + ( "" if process is None or process.poll() is None else f": {process.stderr.read()[ :200 ]!r}" )
            return result
        time.sleep( 0.3 )
        if parent_dies:
            time.sleep( 3.0 )                                    # the helper is gone after one second
            result[ "left" ], _ = find_left( token, seconds )
            return result
        started = time.monotonic()
        if   act == "interrupt: INT to the group":     os.killpg( process.pid, signal.SIGINT )
        elif act == "stop, step 2: TERM to the group": os.killpg( process.pid, signal.SIGTERM )
        elif act == "kill: KILL to the group":         os.killpg( process.pid, signal.SIGKILL )
        elif act == "TERM to the one process":         os.kill( process.pid, signal.SIGTERM )
        elif act == "KILL to the one process":         os.kill( process.pid, signal.SIGKILL )
        elif act == "stop, step 1: stdin closed":      process.stdin.close()
        elif act == "the scope stopped":               subprocess.Popen( [ "systemctl", "--user", "stop", unit ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
        elif act == "the scope killed":                subprocess.Popen( [ "systemctl", "--user", "kill", "--signal=KILL", unit ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
        else: raise ValueError( act )
        while time.monotonic() - started < WATCH_SECONDS:
            now = time.monotonic() - started
            if result[ "exit_at" ] is None and process.poll() is not None: result[ "exit_at" ] = now
            if result[ "pipes_at" ] is None:
                try:
                    if process.stdout.read( 4096 ) == b"": result[ "pipes_at" ] = now
                except BlockingIOError:
                    pass
            if result[ "exit_at" ] is not None and result[ "pipes_at" ] is not None: break
            time.sleep( 0.01 )
        time.sleep( max( 0.0, WATCH_SECONDS - ( time.monotonic() - started ) ) )
        result[ "code" ]  = process.poll()
        result[ "heard" ] = read_note( folder, "heard" ) or ""
        result[ "clean" ] = read_note( folder, "clean" ) is not None
        result[ "eof" ]   = read_note( folder, "eof" ) is not None
        result[ "left" ], _ = find_left( token, seconds )
        return result
    except Exception as fault:                                   # a run that fails is reported, never hidden
        result[ "fault" ] = f"{type( fault ).__name__}: {fault}"
        return result
    finally:
        if scoped:
            for words in ( [ "kill", "--signal=KILL", unit ], [ "stop", unit ] ):
                subprocess.run( [ "systemctl", "--user" ] + words, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20 )
        if process is not None:
            try: os.killpg( process.pid, signal.SIGKILL )
            except ( ProcessLookupError, PermissionError ): pass
        for _ in range( 3 ):
            _, numbers = find_left( token, seconds )
            for found in numbers:
                try: os.kill( found, signal.SIGKILL )
                except ( ProcessLookupError, PermissionError ): pass
            if not numbers: break
            time.sleep( 0.1 )
        if process is not None:
            try: process.wait( timeout=5 )
            except subprocess.TimeoutExpired: pass
            for stream in ( process.stdin, process.stdout, process.stderr ):
                try: stream.close()
                except Exception: pass


def summarize( results, parent_dies=False ):
    """One table cell per column; runs that agree are shown once, runs that differ are shown each, separated by ` / `."""
    def show( values ):
        values = [ str( value ) for value in values ]
        return values[ 0 ] if len( set( values ) ) == 1 else " / ".join( values )
    faults = [ result[ "fault" ] for result in results if result[ "fault" ] ]
    if faults: return [ "FAULT: " + show( faults ) ]
    left = show( [ ", ".join( result[ "left" ] ) or "nothing" for result in results ] )
    if parent_dies: return [ left ]
    seen = []
    for result in results:
        seen.append( None if result[ "exit_at" ] is None or result[ "pipes_at" ] is None else max( result[ "exit_at" ], result[ "pipes_at" ] ) )
    seen_text = "never" if all( value is None for value in seen ) else ( f"{statistics.median( seen ):.1f}" if None not in seen else show( [ "never" if value is None else f"{value:.1f}" for value in seen ] ) )
    heard = show( [ ( result[ "heard" ] or ( "end of stdin" if result[ "eof" ] else "nothing" ) ) for result in results ] )
    return [ show( [ result[ "code" ] for result in results ] ), heard, show( [ "yes" if result[ "clean" ] or result[ "eof" ] else "no" for result in results ] ), seen_text, left ]


def print_table( title, heads, rows ):
    print( f"\n{title}\n" )
    print( "| " + " | ".join( heads ) + " |" )
    print( "|" + "---|" * len( heads ) )
    for row in rows: print( "| " + " | ".join( row ) + " |" )


PROCESS_WORDS = ( "ps", "pgrep", "pkill", "kill", "killall", "top", "htop", "lsof", "fuser", "pidof", "strace" )


def count_process_lines( corpus ):
    """Count the corpus's real lines that name a program of PROCESS_WORDS in a command's first position, or `/proc/`."""
    counts, lines, total = {}, 0, 0
    for path in sorted( glob.glob( os.path.join( corpus, "sessions-*.jsonl" ) ) ):
        with open( path ) as file:
            for row in file:
                total += 1
                body  = re.split( r"<<-?\s*['\"]?\w+", json.loads( row )[ "line" ] )[ 0 ]
                found = { word for word in PROCESS_WORDS
                          if re.search( r"(^|[;&|(]\s*|\b(sudo|timeout \S+|xargs)\s+)" + re.escape( word ) + r"(\s|$)", body ) }
                if "/proc/" in body: found.add( "/proc/" )
                if found: lines += 1
                for word in found: counts[ word ] = counts.get( word, 0 ) + 1
    return total, lines, counts


def main():
    parser = argparse.ArgumentParser( description="Trust-gate row 16: ending a boxed engine, measured." )
    parser.add_argument( "--runs", type=int, default=3 )
    parser.add_argument( "--workers", type=int, default=10 )
    parser.add_argument( "--corpus", default=None )
    parser.add_argument( "--build", default=None, help="the trust-gate builder's clone: measure its `build_boxed_line` beside the ruled line" )
    parser.add_argument( "--stand-in", action="store_true", help="as --build, on tg_box_agreement.py's stand-in made from the reference" )
    parser.add_argument( "--seed", action="store_true", help="drop the build's `env --ignore-signal` words, to check that part 7 lists the difference" )
    arguments = parser.parse_args()
    building = bool( arguments.build ) or arguments.stand_in
    global SEED_DEAFNESS_DROPPED; SEED_DEAFNESS_DROPPED = arguments.seed
    for program in ( "bwrap", "env", "systemd-run", "systemctl" ):
        if shutil.which( program ) is None: sys.exit( f"{program} is not installed" )
    root = tempfile.mkdtemp( prefix="tg-row16-" )
    with open( os.path.join( root, "stand_in.py" ), "w" ) as file: file.write( STAND_IN )
    with open( os.path.join( root, "naive.py" ), "w" ) as file: file.write( NAIVE )

    print( "1. The host\n" )
    for words in ( [ "uname", "-sr" ], [ "bwrap", "--version" ], [ "env", "--version" ], [ "systemctl", "--version" ] ):
        print( "    " + subprocess.run( words, capture_output=True, text=True ).stdout.splitlines()[ 0 ] )
    print( f"    runs for each line: {arguments.runs}; the launching process starts each stand-in in a session of its own, as the kernel does" )

    plan = []                                                    # ( part, line, act, keyword arguments )
    if building:
        sys.path.insert( 0, HERE_FOLDER ); sys.dont_write_bytecode = True
        import tg_box_agreement as agreement
        _, reference_path, _ = agreement.load_reference()
        clone = os.path.abspath( arguments.build ) if arguments.build else agreement.make_stand_in( reference_path )
        module, module_path = agreement.load_build( clone )
        _, commit = agreement.run_git( clone, "log", "-1", "--format=%h", "--", agreement.PACKAGE, agreement.LOG_ASIDE )
        print( f"    the build: {'(stand-in) ' if arguments.stand_in else ''}{commit} {os.path.relpath( module_path, clone )}, beside the ruled line ({RULED_LINE})" )
        LINES[ BUILT_LINE ] = "build"; BUILT.append( make_built_line( module, root ) )
        for line in ( RULED_LINE, BUILT_LINE ):
            for act in ACTS: plan.append( ( 2, line, act, {} ) )
            for act in ACTS[ :4 ] + SCOPE_ACTS: plan.append( ( 3, line, act, { "scoped": True } ) )
            for act in NAIVE_ACTS: plan.append( ( 4, line, act, { "naive": True } ) )
            plan.append( ( 5, line, "the launching process dies", { "parent_dies": True } ) )
            plan.append( ( 5, line, "the launching process dies", { "parent_dies": True, "scoped": True } ) )
    for line in ( [] if building else PART_2_LINES ):
        for act in ACTS: plan.append( ( 2, line, act, {} ) )
    for line in ( [] if building else PART_3_LINES ):
        for act in ACTS[ :4 ] + SCOPE_ACTS: plan.append( ( 3, line, act, { "scoped": True } ) )
    for line in ( [] if building else PART_4_LINES ):
        for act in NAIVE_ACTS: plan.append( ( 4, line, act, { "naive": True } ) )
    for line in ( [] if building else PART_5_LINES ): plan.append( ( 5, line, "the launching process dies", { "parent_dies": True } ) )
    for line in ( [] if building else ( "box, own process table, die-w-p", "deaf box, own table, shell first" ) ):
        plan.append( ( 5, line, "the launching process dies", { "parent_dies": True, "scoped": True } ) )

    jobs, number = {}, 0
    with concurrent.futures.ThreadPoolExecutor( max_workers=arguments.workers ) as pool:
        for index, ( part, line, act, keywords ) in enumerate( plan ):
            for _ in range( arguments.runs ):
                number += 1
                jobs.setdefault( index, [] ).append( pool.submit( run_once, number, line, act, root, **keywords ) )
        done = { index: [ job.result() for job in found ] for index, found in jobs.items() }

    heads = [ "launch line", "the kernel's act", "code", "heard", "clean", "seen at", "left" ]
    for part, title in ( ( 2, "2. Each launch line under each way of ending (the engine-like stand-in)" ),
                         ( 3, "3. The same inside a memory scope (`systemd-run --user --scope`), with the scope's own two ways" ),
                         ( 4, "4. The naive stand-in (`sleep`, no handler of its own)" ) ):
        rows = [ [ line, act ] + summarize( done[ index ] ) for index, ( found, line, act, _ ) in enumerate( plan ) if found == part ]
        print_table( title, heads, rows )
    rows = [ [ line + ( ", in a scope" if keywords.get( "scoped" ) else "" ) ] + summarize( done[ index ], True )
             for index, ( found, line, _, keywords ) in enumerate( plan ) if found == 5 ]
    print_table( "5. The launching process dies and nothing is signalled: what is still running 3 s later", [ "launch line", "left" ], rows )

    if arguments.corpus:
        total, lines, counts = count_process_lines( arguments.corpus )
        print( f"\n6. Real lines of the corpus that name a program which lists, inspects or signals processes\n" )
        print( f"    real lines: {total}; lines naming one: {lines} ({100 * lines / total:.1f}%)" )
        print( "    " + ", ".join( f"{word} {count}" for word, count in sorted( counts.items(), key=lambda item: -item[ 1 ] ) ) )

    faults = []
    if building:
        cells = { ( part, line, act, bool( keywords.get( "scoped" ) ) ): summarize( done[ index ], part == 5 )
                  for index, ( part, line, act, keywords ) in enumerate( plan ) }
        pairs = [ key for key in cells if key[ 1 ] == RULED_LINE ]
        print( "\n7. The build's line against the ruled line, act by act (`seen at` as seen or never)\n" )
        for part, _, act, scoped in pairs:
            differ = compare_rows( cells[ ( part, RULED_LINE, act, scoped ) ], cells[ ( part, BUILT_LINE, act, scoped ) ] )
            if differ: faults.append( f"part {part}, {act}{', in a scope' if scoped else ''}: {', '.join( differ )}" ); print( "    " + faults[ -1 ] )
        print( f"    rows compared: {len( pairs )}; alike: {len( pairs ) - len( faults )}" )
        print( "\n    Each line against the typed expected rows (the stopping spec, Section 10, the ruled line's row)\n" )
        typed = []
        for ( part, line, act, scoped ), row in cells.items():
            differ = compare_with_typed( ( part, act, scoped ), row )
            if differ: typed.append( f"part {part}, {line}, {act}{', in a scope' if scoped else ''}: {'; '.join( differ )}" ); print( "    " + typed[ -1 ] )
        missing = [ key for key in EXPECTED_ROWS for line in ( RULED_LINE, BUILT_LINE ) if ( key[ 0 ], line, key[ 1 ], key[ 2 ] ) not in cells ]
        if missing: typed.append( f"{len( missing )} typed rows were not measured" ); print( "    " + typed[ -1 ] )
        print( f"    rows compared: {len( cells )} (typed {2 * len( EXPECTED_ROWS )}); as typed: {len( cells ) - len( [ fault for fault in typed if fault.startswith( 'part' ) ] )}" )
        faults += typed

    shutil.rmtree( root, ignore_errors=True )
    stray = [ number for number, words in list_processes() if any( f"tgrow16-{SESSION}-" in word for word in words ) ]
    print( f"\nprocesses of this run still alive at the end: {len( stray )}" )
    if building:
        print( "exit " + ( "0: the build's line is the ruled line's, act by act, and both are as typed" if not ( faults or stray ) else "1: a row differs, a run failed, or a process was left" ) )
        sys.exit( 1 if faults or stray else 0 )


if __name__ == "__main__":
    main()
