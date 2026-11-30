#!/usr/bin/env python3
"""Row 158: whether Claude Code writes an opening frame, and a model name, before it is given any input.

Usage:
    python3 src/captures/t23_opening_frame_before_input_claude.py            # no model, opus, OPUS
    python3 src/captures/t23_opening_frame_before_input_claude.py opus sonnet

Requires:
    - `claude` on PATH, signed in
Ensures:
    - Claude Code is launched in a throwaway folder with stream-json input and output, once for each model named and
      once with none, each both with its input held open and with its input closed at once
    - NOTHING is written to its standard input, so no model is called: zero tokens
    - every frame written in the first eight seconds is printed with its type and the model it names, then the process
      group is ended
    - the report is printed and written under src/captures/out/

Why: an engine's opening frame is never read as the engine's own name for its model (context exhaustion spec, the
amendments of 2026-11-29, rows 155 and 158). AGY writes its `init` frame before any input and echoes the launch's
spelling in it (t23_opening_frame_model_name.py). This script shows whether Claude Code writes one before input at all.
What its `init` frame holds once a turn begins costs a model call and is left to the Claude adapter.
"""
import datetime, json, os, pathlib, select, signal, socket, subprocess, sys, tempfile, time, zoneinfo

HERE = pathlib.Path( __file__ ).resolve().parent
WAIT = 8.0


def build_launch( model ):
    argv = [ "claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose" ]
    if model is not None: argv += [ "--model", model ]
    return argv


def read_opening_frames( model, close_input ):
    """Ensures: ( frames as ( seconds, frame ), still running after the wait, exit code )."""
    folder  = tempfile.mkdtemp( prefix="row158-" )
    started = time.monotonic()
    process = subprocess.Popen( build_launch( model ), cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, start_new_session=True )
    if close_input: process.stdin.close()
    os.set_blocking( process.stdout.fileno(), False )
    buffer, frames = b"", []
    while time.monotonic() - started < WAIT:
        ready, _, _ = select.select( [ process.stdout ], [], [], 0.2 )
        if ready:
            buffer += process.stdout.read( 65536 ) or b""
            while b"\n" in buffer:
                line, buffer = buffer.split( b"\n", 1 )
                try: frames.append( ( round( time.monotonic() - started, 2 ), json.loads( line ) ) )
                except ValueError: continue
        elif process.poll() is not None:
            break
    alive = process.poll() is None
    try: os.killpg( process.pid, signal.SIGINT )
    except ProcessLookupError: pass
    try: process.wait( timeout=10 )
    except subprocess.TimeoutExpired:
        os.killpg( process.pid, signal.SIGKILL ); process.wait()
    return frames, alive, process.returncode


def main():
    try:
        version = subprocess.run( [ "claude", "--version" ], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30 ).stdout.strip().splitlines()[ 0 ]
    except ( OSError, IndexError, subprocess.TimeoutExpired ):
        sys.exit( "claude: not on this host" )
    host   = socket.gethostname()
    now    = datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) )      # app timezone, for the clock and the file's date
    models = [ None ] + ( sys.argv[ 1: ] or [ "opus", "OPUS" ] )
    lines  = [ f"# Claude Code's opening frame before any input · claude {version} · {host} · {now.strftime( '%Y-%m-%d %H:%M' )} US East Coast",
               "# nothing is written to the engine's input: zero tokens", "" ]
    launches = opened = named = 0
    for model in models:
        for close_input in ( False, True ):
            frames, alive, code = read_opening_frames( model, close_input )
            launches += 1
            opened   += any( frame.get( "subtype" ) == "init" for _, frame in frames )
            named    += any( frame.get( "model" ) for _, frame in frames )
            lines.append( f"launched with --model {model!r}, input {'closed at once' if close_input else 'held open'}; still running after {WAIT:.0f} s: {alive}; exit code {code}" )
            for seconds, frame in frames:
                lines.append( f"    {seconds:5.2f} s  type={frame.get( 'type' )}  subtype={frame.get( 'subtype' )}  model={frame.get( 'model' )!r}" )
            if not frames: lines.append( "    no frame" )
            lines.append( "" )
    lines.append( f"VERDICT: of {launches} launches given no input, {opened} wrote an init frame and {named} wrote a frame naming a model." )
    lines.append( "Before its first turn Claude Code gives nothing that could be taken for a report of its model (row 158, ruling 5)." if not named else
                  "Claude Code names a model before its first turn: read the frames above against row 158, ruling 5." )
    report = "\n".join( lines ) + "\n"
    sys.stdout.write( report )
    out = HERE / "out" / f"t23-opening-frame-before-input-claude-{host}-{now.strftime( '%Y%m%d' )}.txt"
    out.write_text( report )
    print( f"written: {out}" )


if __name__ == "__main__":
    main()
