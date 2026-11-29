#!/usr/bin/env python3
"""Row 155: under which name an engine's opening frame gives the model, and whether it arrives before any input.

Usage:
    python3 src/captures/t23_opening_frame_model_name.py agy       # or: jetski
    python3 src/captures/t23_opening_frame_model_name.py agy fable-5.1-high

Requires:
    - the engine's binary on PATH, signed in
Ensures:
    - the engine is launched four times as the kernel launches it (framework Section 5.4), in a throwaway folder:
      under a listed model name, under that model's display name, under the listed name in capitals, and with no model
    - NOTHING is written to the engine's standard input, so no model is called: zero tokens
    - every frame the engine writes in the first eight seconds is printed with the model it names, then the process
      group is ended
    - the report is printed and written under src/captures/out/

Why: the kernel consults the context windows table under the name the engine reports, never the name the manifest
asked for (context exhaustion spec, the amendments of 2026-11-29). On AGY 1.5.20 the opening frame echoes the launch's
own spelling, so it is not a report; the hook payload is. This script shows the first half on any host; the second
half costs one tool call (see RUNBOOK.md).
"""
import datetime, json, os, pathlib, select, signal, socket, subprocess, sys, tempfile, time, zoneinfo

HERE = pathlib.Path( __file__ ).resolve().parent
WAIT = 8.0


def build_launch( binary, model ):
    argv = [ binary, "--input-format", "stream-json", "--output-format", "stream-json", "--dangerously-skip-permissions" ]
    if binary == "agy":    argv += [ "--print-timeout", "0" ]
    if binary == "jetski": argv += [ "--use_ls_chrome_devtools_mcp=false" ]
    if model is not None:  argv += [ "--model", model ]
    return argv


def find_display_name( binary, listed ):
    """Ensures: the display name the engine's own list gives beside a listed name, or None."""
    try:
        done = subprocess.run( [ binary, "models" ], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60 )
    except ( OSError, subprocess.TimeoutExpired ):
        return None
    for line in done.stdout.splitlines():
        parts = line.split( "\t" )
        if len( parts ) >= 2 and parts[ 0 ].strip() == listed:
            return parts[ 1 ].strip()
    return None


def read_opening_frames( binary, model ):
    """Ensures: ( frames as ( seconds, frame ), still running after the wait, exit code, first lines of stderr )."""
    folder  = tempfile.mkdtemp( prefix="row155-" )
    started = time.monotonic()
    process = subprocess.Popen( build_launch( binary, model ), cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True )
    os.set_blocking( process.stdout.fileno(), False )
    buffer, frames = b"", []
    while time.monotonic() - started < WAIT and process.poll() is None:
        ready, _, _ = select.select( [ process.stdout ], [], [], 0.2 )
        if not ready: continue
        buffer += process.stdout.read( 65536 ) or b""
        while b"\n" in buffer:
            line, buffer = buffer.split( b"\n", 1 )
            try: frames.append( ( round( time.monotonic() - started, 2 ), json.loads( line ) ) )
            except ValueError: continue
    alive = process.poll() is None
    try: os.killpg( process.pid, signal.SIGINT )
    except ProcessLookupError: pass
    try: process.wait( timeout=10 )
    except subprocess.TimeoutExpired:
        os.killpg( process.pid, signal.SIGKILL ); process.wait()
    return frames, alive, process.returncode, process.stderr.read().decode( errors="replace" ).strip().splitlines()[ :2 ]


def main():
    if len( sys.argv ) < 2 or sys.argv[ 1 ] not in ( "agy", "jetski" ):
        sys.exit( "usage: t23_opening_frame_model_name.py agy|jetski [listed model name]" )
    binary = sys.argv[ 1 ]
    listed = sys.argv[ 2 ] if len( sys.argv ) > 2 else "fable-5.1-high"
    try:
        version = subprocess.run( [ binary, "--version" ], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30 ).stdout.strip().splitlines()[ 0 ]
    except ( OSError, IndexError, subprocess.TimeoutExpired ):
        sys.exit( f"{binary}: not on this host" )
    host    = socket.gethostname()
    display = find_display_name( binary, listed )
    lines   = [ f"# The opening frame's model name · {binary} {version} · {host} · {datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ).strftime( '%Y-%m-%d %H:%M' )} US East Coast",
                f"# nothing is written to the engine's input: zero tokens. Listed name {listed!r}; its display name {display!r}", "" ]
    echoed = normalized = 0
    forms  = [ ( "the listed name", listed ), ( "the display name", display ), ( "the listed name in capitals", listed.upper() ), ( "no model", None ) ]
    for what, form in forms:
        if what == "the display name" and form is None:
            lines.append( f"{what}: the engine's list gives none for {listed!r}; not launched" ); continue
        frames, alive, code, stderr = read_opening_frames( binary, form )
        lines.append( f"launched with {what}, --model {form!r}; still running after {WAIT:.0f} s: {alive}" )
        for seconds, frame in frames:
            kind = frame.get( "event" ) or frame.get( "type" )
            init = frame.get( "init" ) if isinstance( frame.get( "init" ), dict ) else frame
            name = init.get( "model" )
            lines.append( f"    {seconds:5.2f} s  {kind}  model={name!r}  conversation id: {'yes' if frame.get( 'conversation_id' ) or frame.get( 'session_id' ) else 'no'}" )
            if kind == "init" and form is not None and form != listed:
                echoed     += name == form
                normalized += name == listed
        if not frames: lines.append( "    no frame before any input" )
        lines.append( "" )
    lines.append( f"VERDICT: of the two launches spelled another way, the opening frame echoed the launch's spelling in {echoed} and gave the listed name in {normalized}." )
    lines.append( "An echo is the asked-for name, not the engine's report: the opening frame is never passed to the model-name reader (row 155, ruling 7)." )
    report = "\n".join( lines ) + "\n"
    sys.stdout.write( report )
    out = HERE / "out" / f"t23-opening-frame-model-name-{binary}-{host}-{time.strftime( '%Y%m%d' )}.txt"
    out.write_text( report )
    print( f"written: {out}" )


if __name__ == "__main__":
    main()
