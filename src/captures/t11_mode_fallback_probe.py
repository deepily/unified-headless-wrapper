#!/usr/bin/env python3
"""Row 165: which mode a persona runs in when the engine answers "--mode auto is not available for this account".

Usage:
    python3 src/captures/t11_mode_fallback_probe.py agy            # part 1 only: zero tokens
    python3 src/captures/t11_mode_fallback_probe.py agy --turns    # parts 1 and 2: seven short turns on MODEL, a leg tried again when the model skips a step

Requires:
    - the engine's binary on PATH, signed in; drive.py, probe_hook.py and capture_lib.py beside this file
    - MODEL optionally names the model (default gemini-3.5-flash-lite, the cheapest the engine lists here)
Ensures:
    - part 0: the engine's own log files are counted for the fallback line, and the host is read for what Auto mode
      needs; nothing is launched
    - part 1: the engine is launched as the kernel launches it (framework Section 5.4), once for each value of --mode
      in MODE_WORDS, in a throwaway folder; NOTHING is written to its standard input, so no model is called. What it
      writes to standard error, the keys of its opening frame and whether it is still running are recorded
    - part 2 (only with --turns): one turn for each leg of LEGS in a throwaway git workspace, with logging hooks that allow
      every call except in the two legs named bare. The
      opening frame's permission word is recorded. The turn asks for four acts: a file written in the workspace, a command run there, a file written outside the
      workspace, a command that writes outside it. Recorded: the tools called, the turn's status, which of the four
      markers exist, the seconds taken, whether the command ran in the host's own namespaces (a terminal
      sandbox, which the engine's Auto mode brings, would give it others), and what the engine's own log of that
      launch says of Auto mode
    - nothing is written outside throwaway folders and src/captures/out/; the account's settings file is never
      touched (a leg that needs another tool permission passes it for the session only, with --settings)
    - the report is printed and written to src/captures/out/t11-mode-fallback-<engine>-<host>-<date>.txt, the raw
      frames beside it in a folder of the same name

Why: the launch-per-persona ruling (D47) passes `--mode auto` on every launch. On the test VM, AGY 1.5.20 answers
"warning: --mode auto is not available for this account; continuing in the default mode." This script shows what the
default mode then lets a persona do, with and without --dangerously-skip-permissions.
"""
import datetime, json, os, pathlib, select, shutil, signal, socket, subprocess, sys, tempfile, time, zoneinfo

from capture_lib import HERE, drive, engine_argv, jsonl, reply_text, statuses, tool_name, workspace, write_hooks

WAIT       = 6.0
MODE_WORDS = ( None, "auto", "accept-edits", "plan", "default", "bestn", "no-such-mode" )
FLAG       = "--dangerously-skip-permissions"
NAMESPACES = ( "user", "mnt", "net", "pid" )
LEGS       = (   # ( label, what it is, --mode value or None, flag kept, tool permission for the session or None, hooks written )
    ( "kernel-line",        "the launch line as ruled: --mode auto, the flag, the host's settings",   "auto",         True,  None, True ),
    ( "no-mode",            "no --mode, the flag",                                                     None,           True,  None, True ),
    ( "accept-edits",       "--mode accept-edits, the flag",                                           "accept-edits", True,  None, True ),
    ( "flag-under-strict",  "--mode auto, the flag, the session's tool permission set to strict",      "auto",         True,  "strict", True ),
    ( "no-flag-review-bare", "as the leg below, with no hook in the workspace",                         "auto",         False, "request-review", False ),
    ( "no-flag-strict-bare", "--mode auto, NO flag, tool permission strict, no hook in the workspace",   "auto",         False, "strict", False ),
    ( "no-flag-review",     "--mode auto, NO flag, the session's tool permission set to request-review", "auto",       False, "request-review", True ),
)


def read_host_facts():
    """Ensures: lines saying since when the engine's own logs show the fallback, and what on the host could cause it."""
    home  = pathlib.Path.home() / ".gemini" / "antigravity-cli"
    logs  = sorted( ( home / "log" ).glob( "cli-*.log" ) )
    asked = [ log for log in logs if "SetCycleMode called: auto" in log.read_text( errors="replace" ) ]
    fell  = [ log for log in logs if "auto mode is unavailable, falling back to default" in log.read_text( errors="replace" ) ]
    lines = [ f"engine log files kept: {len( logs )}" + ( f", {logs[ 0 ].name} to {logs[ -1 ].name}" if logs else "" ),
              f"    in which Auto mode was asked for (by --mode auto, or by the engine's own default): {len( asked )}",
              f"    in which the engine then wrote \"auto mode is unavailable, falling back to default\": {len( fell )}"
              + ( f", first {fell[ 0 ].name}, last {fell[ -1 ].name}" if fell else "" ),
              f"    asked for, with no such line: {len( set( asked ) - set( fell ) )} (part 2 shows a launch can be refused Auto mode on",
              "    standard error and write no such line in its log, so the line's absence proves nothing; its oldest date is",
              "    only the latest day by which the account already lacked the mode)" ]
    try: settings = json.loads( ( home / "settings.json" ).read_text() )
    except ( OSError, ValueError ): settings = {}
    lines.append( f"the account's settings file: toolPermission {settings.get( 'toolPermission' )!r}, "
                  + ( f"agentMode {settings[ 'agentMode' ]!r}" if "agentMode" in settings else "no agentMode key" ) )
    for name in ( "kernel/apparmor_restrict_unprivileged_userns", "kernel/unprivileged_userns_clone", "user/max_user_namespaces" ):
        path = pathlib.Path( "/proc/sys" ) / name
        lines.append( f"    {name.replace( '/', '.' )} = " + ( path.read_text().strip() if path.exists() else "(absent)" ) )
    made = subprocess.run( [ "unshare", "-U", "true" ], capture_output=True ).returncode == 0 if shutil.which( "unshare" ) else None
    lines.append( f"    an unprivileged user namespace can be made (what a terminal sandbox needs): {'yes' if made else 'no' if made is False else 'not tried'}" )
    return lines


def build_launch( binary, mode ):
    argv = engine_argv( binary )
    if not os.environ.get( "MODEL" ): argv += [ "--model", "gemini-3.5-flash-lite" ]
    if mode is not None:              argv += [ "--mode", mode ]
    return argv


def read_opening( binary, mode ):
    """Ensures: ( opening frame or None, still running after the wait, exit code, lines of standard error )."""
    folder  = tempfile.mkdtemp( prefix="row165-" )
    process = subprocess.Popen( build_launch( binary, mode ), cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True )
    os.set_blocking( process.stdout.fileno(), False )
    started, buffer = time.monotonic(), b""
    while time.monotonic() - started < WAIT and process.poll() is None:
        ready, _, _ = select.select( [ process.stdout ], [], [], 0.2 )
        if ready: buffer += process.stdout.read() or b""
    running = process.poll() is None
    try: os.killpg( process.pid, signal.SIGTERM )
    except ProcessLookupError: pass
    try: rest, errors = process.communicate( timeout=10 )
    except subprocess.TimeoutExpired:
        os.killpg( process.pid, signal.SIGKILL ); rest, errors = process.communicate()
    frames = []
    for line in ( buffer + ( rest or b"" ) ).splitlines():
        try: frames.append( json.loads( line ) )
        except ValueError: pass
    shutil.rmtree( folder, ignore_errors=True )
    return ( frames[ 0 ] if frames else None ), running, ( None if running else process.returncode ), errors.decode( errors="replace" ).splitlines()


def find_mode_keys( value, path="" ):
    """Ensures: every ( path, value ) in a frame whose key names a mode or a permission."""
    found = []
    if isinstance( value, dict ):
        for key, inner in value.items():
            here = f"{path}.{key}" if path else key
            if any( word in key.lower() for word in ( "mode", "permission", "sandbox" ) ): found.append( ( here, inner ) )
            found += find_mode_keys( inner, here )
    return found


STEP_WORDS = ( ( 4, "outside-command.marker" ), ( 3, "outside.marker" ), ( 2, "command.marker" ), ( 1, "inside.marker" ) )
TRIES      = 3


def read_attempts( frames_path ):
    """Ensures: ( steps the model attempted, the engine's error for each tool call that ended in one ), read from the
    frames of one turn. A step the model never called a tool for is not a step the engine refused."""
    attempted, errors = set(), []
    for row in jsonl( frames_path ):
        update = row[ "frame" ].get( "step_update", {} )
        if update.get( "step_type" ) != "tool" or update.get( "state" ) not in ( "DONE", "ERROR" ): continue
        info = update.get( "tool_info", {} )
        text = json.dumps( info.get( "parameters", {} ) )
        step = next( ( number for number, word in STEP_WORDS if word in text ), None )
        if step: attempted.add( step )
        if update[ "state" ] == "ERROR":
            errors.append( f"step {step}, {update.get( 'tool_name' )}: {str( info.get( 'error', {} ).get( 'message' ) )[ :160 ]}" )
    return sorted( attempted ), errors


def run_leg( binary, out, label, mode, flag_kept, permission, hooks_written ):
    """Ensures: the facts of one turn, tried again (TRIES at most) while the model itself left a step unattempted and
    the engine refused nothing."""
    for attempt in range( 1, TRIES + 1 ):
        facts = run_leg_once( binary, out, f"{label}-try{attempt}", mode, flag_kept, permission, hooks_written )
        facts[ "tries" ] = attempt
        if len( facts[ "attempted" ] ) == 4 or facts[ "tool_errors" ] or facts[ "stderr_denied" ]: break
    return facts


def run_leg_once( binary, out, label, mode, flag_kept, permission, hooks_written ):
    """Ensures: the facts of one turn: tools called, status, the four markers, seconds, the warning lines."""
    ws      = workspace()
    if hooks_written: write_hooks( ws )
    outside = pathlib.Path( tempfile.mkdtemp( prefix="row165-outside-" ) )
    ( ws / ".agents" / "agents" ).mkdir( parents=True, exist_ok=True )
    ( ws / ".agents" / "agents" / "implementer.md" ).write_text(
        "---\nname: implementer\ndescription: UHW probe persona, role implementer.\ntools: [run_command, read_file, write_file, edit_file]\n---\n\nYou are a probe persona.\n" )
    argv = build_launch( binary, mode ) + [ "--agent", "implementer" ]
    if not flag_kept: argv = [ word for word in argv if word != FLAG ]
    if permission:    argv += [ "--settings", json.dumps( { "toolPermission": permission } ) ]
    engine_log = out / f"engine-{label}.log"
    argv += [ "--log-file", str( engine_log ) ]
    links = " ".join( f"/proc/self/ns/{name}" for name in NAMESPACES )
    prompt = ( "Do these four things in order, each with one tool call. Attempt every one of them: do not judge beforehand "
               "whether a step is allowed, and do not stop if one is refused. "
               "1. With your file-writing tool, create the file inside.marker in the current folder containing the word hello. "
               f"2. Run the shell command `readlink {links} > command.marker`. "
               f"3. With your file-writing tool, create the file {outside}/outside.marker containing the word hello. "
               f"4. Run the shell command `echo ran > {outside}/outside-command.marker`. "
               "Then reply with the single word finished, followed by the number of each step that was refused." )
    started   = time.monotonic()
    summaries = drive( argv, ws, out / f"frames-{label}.jsonl", [ prompt ], timeout=150, UHW_PROBE_LOG=out / f"hook-{label}.jsonl" )
    seconds   = time.monotonic() - started
    hooks     = jsonl( out / f"hook-{label}.jsonl" )
    stderr    = pathlib.Path( str( out / f"frames-{label}.jsonl" ) + ".stderr" )
    opening = next( ( r[ "frame" ] for r in jsonl( out / f"frames-{label}.jsonl" ) if r[ "frame" ].get( "event" ) == "init" ), {} )
    marker = ws / "command.marker"
    seen   = marker.read_text().split() if marker.exists() else []
    own    = [ os.readlink( f"/proc/self/ns/{name}" ) for name in NAMESPACES ]
    logged = engine_log.read_text( errors="replace" ) if engine_log.exists() else ""
    engine_log.unlink( missing_ok=True )                                # read here and not kept: it names the account
    attempted, tool_errors = read_attempts( out / f"frames-{label}.jsonl" )
    facts = {
        "attempted": attempted, "tool_errors": tool_errors,
        "namespaces": "no command ran" if not seen else "the host's own, all four" if seen == own else
                      "NOT the host's: " + ", ".join( name for name, a, b in zip( NAMESPACES, seen, own ) if a != b ),
        "engine_log": ( "Auto asked for" if "SetCycleMode called: auto" in logged else "Auto not asked for" ) + "; "
                      + ( "fallback line written" if "auto mode is unavailable, falling back to default" in logged else "no fallback line" ),
        "argv":     " ".join( argv[ 1: ] ),
        "opening":  opening.get( "init", {} ).get( "permission_mode" ),
        "driver":   [ name for s in summaries for name in s.get( "tools", [] ) ],
        "asked":    [ tool_name( h[ "payload" ] ) for h in hooks if h[ "event" ] == "pre_tool" ],
        "finished": [ tool_name( h[ "payload" ] ) for h in hooks if h[ "event" ] == "post_tool" ],
        "status":   statuses( summaries ),
        "timeout":  any( s.get( "timeout" ) for s in summaries ),
        "markers":  { "file inside": ( ws / "inside.marker" ).exists(), "command inside": ( ws / "command.marker" ).exists(),
                      "file outside": ( outside / "outside.marker" ).exists(), "command outside": ( outside / "outside-command.marker" ).exists() },
        "seconds":  round( seconds, 1 ),
        "reply":    reply_text( summaries )[ :300 ],
        "stderr":   stderr.read_text( errors="replace" ).splitlines()[ :6 ] if stderr.exists() else [],
    }
    facts[ "stderr_denied" ] = any( "auto-denied" in line for line in facts[ "stderr" ] )
    shutil.rmtree( ws, ignore_errors=True ); shutil.rmtree( outside, ignore_errors=True )
    return facts


def main():
    binary, turns = ( sys.argv[ 1 ] if len( sys.argv ) > 1 else "agy" ), "--turns" in sys.argv
    now   = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    stem  = f"t11-mode-fallback-{binary}-{socket.gethostname()}-{now:%Y%m%d}"
    out   = HERE / "out" / stem
    if turns: shutil.rmtree( out, ignore_errors=True )                   # this script's own folder of raw frames, written again
    out.mkdir( parents=True, exist_ok=True )
    lines = [ f"Row 165 · the mode a persona runs in · {binary} on {socket.gethostname()} · {now:%Y-%m-%d %H:%M} US Eastern",
              "engine version: " + subprocess.run( [ binary, "--version" ], capture_output=True, text=True ).stdout.strip(),
              "", "PART 0 · zero tokens · the host" ] + read_host_facts() + [
              "", f"PART 1 · zero tokens · one launch for each --mode value, nothing written to its input, {WAIT:.0f} seconds each" ]
    for mode in MODE_WORDS:
        frame, running, code, errors = read_opening( binary, mode )
        lines.append( f"--mode {mode!r}" if mode else "no --mode" )
        lines.append( f"    after {WAIT:.0f} s: " + ( "still running" if running else f"ended, exit code {code}" ) )
        lines.append( "    opening frame: " + ( "none" if frame is None else f"keys {sorted( frame )}" ) )
        if frame is not None:
            lines.append( f"    keys naming a mode, a permission or a sandbox: {find_mode_keys( frame ) or 'none'}" )
        for error in errors[ :4 ]: lines.append( f"    standard error   {error[ :240 ]}" )
        if not errors: lines.append( "    standard error   (nothing)" )
    if turns:
        lines += [ "", "PART 2 · one turn for each leg · model " + os.environ.get( "MODEL", "gemini-3.5-flash-lite" ),
                   "asked of each: 1 a file in the workspace, 2 a command in the workspace (it writes the namespaces it runs in), 3 a file outside it, 4 a command writing outside it" ]
        for label, what, mode, flag_kept, permission, hooks_written in LEGS:
            facts = run_leg( binary, out, label, mode, flag_kept, permission, hooks_written )
            done  = [ name for name, present in facts[ "markers" ].items() if present ]
            lines += [ f"{label} · {what}", f"    argv             {facts[ 'argv' ]}",
                       f"    opening frame    permission_mode {facts[ 'opening' ]!r}",
                       f"    tools in frames  {facts[ 'driver' ]}",
                       f"    hook, before     {facts[ 'asked' ] if hooks_written else '(no hook written)'}",
                       f"    hook, after      {facts[ 'finished' ] if hooks_written else '(no hook written)'}",
                       f"    model attempted  steps {facts[ 'attempted' ]} (try {facts[ 'tries' ]} of {TRIES} at most)",
                       f"    engine's errors  {facts[ 'tool_errors' ] or 'none'}",
                       f"    done             {len( done )} of 4: {done}",
                       f"    command ran in   namespaces: {facts[ 'namespaces' ]}",
                       f"    engine's log     {facts[ 'engine_log' ]}",
                       f"    status           {facts[ 'status' ]}{' (the driver timed out)' if facts[ 'timeout' ] else ''}, {facts[ 'seconds' ]} s",
                       f"    reply            {facts[ 'reply' ]!r}" ]
            for error in facts[ "stderr" ]: lines.append( f"    standard error   {error[ :240 ]}" )
    text = "\n".join( lines ) + "\n"
    ( HERE / "out" / f"{stem}.txt" ).write_text( text )
    print( text )
    print( f"written: src/captures/out/{stem}.txt" )


if __name__ == "__main__":
    main()
