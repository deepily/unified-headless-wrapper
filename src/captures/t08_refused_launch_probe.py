#!/usr/bin/env python3
"""Row 156: what the kernel sees when an engine refuses a launch (a model name it does not list).

Usage:
    python3 src/captures/t08_refused_launch_probe.py agy       # or: jetski

Requires:
    - the engine's binary on PATH, signed in
Ensures:
    - the engine is launched as the kernel launches it (framework Section 5.4), in a throwaway folder, under three
      model names: one the engine lists, the retired `gemini-3.8-flash-high`, and a name no engine has had
    - each name is launched twice: once with NOTHING written to the engine's standard input, and once with one user
      frame whose text is `/usage`, the engine's own meter command, which calls no model: zero tokens either way
    - for each launch: every frame written in the wait, with its seconds from the launch; whether the process had
      ended, after how many seconds and with which exit code; the first lines of standard error
    - the report is printed and written under src/captures/out/

Why: the kernel lifecycle spec (Section 6) treats every process end without a result as a crash, restarts the engine
at the persona's next message, and tells the manager only at the third crash in ten minutes. A launch the engine
refuses can never succeed on a retry. This script shows where the refusal appears (before the opening frame or after
it; on standard error or as a frame), how fast, and with which exit code, so that the kernel can tell it from a crash.
"""
import datetime, json, os, pathlib, select, signal, socket, subprocess, sys, tempfile, time, zoneinfo

HERE    = pathlib.Path( __file__ ).resolve().parent
WAIT    = 12.0
RETIRED = "gemini-3.8-flash-high"
NEVER   = "no-such-model-row-156"


def build_launch( binary, model ):
    argv = [ binary, "--input-format", "stream-json", "--output-format", "stream-json", "--dangerously-skip-permissions",
             "--model", model, "--mode", "auto" ]
    if binary == "agy":    argv += [ "--print-timeout", "0" ]
    if binary == "jetski": argv += [ "--use_ls_chrome_devtools_mcp=false" ]
    return argv


def build_user_frame( text ):
    return ( json.dumps( { "event": "user", "message": { "role": "user", "content": text } } ) + "\n" ).encode()


def watch_launch( binary, model, text ):
    """Ensures: ( lines as ( seconds, frame or raw text ), seconds to the exit or None, exit code, standard error lines )."""
    folder  = tempfile.mkdtemp( prefix="row156-" )
    started = time.monotonic()
    process = subprocess.Popen( build_launch( binary, model ), cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True )
    if text is not None:
        try:
            process.stdin.write( build_user_frame( text ) ); process.stdin.flush()
        except ( BrokenPipeError, OSError ):
            pass
    os.set_blocking( process.stdout.fileno(), False )
    buffer, seen, ended = b"", [], None
    while time.monotonic() - started < WAIT:
        if process.poll() is not None and ended is None:
            ended = round( time.monotonic() - started, 2 )
        ready, _, _ = select.select( [ process.stdout ], [], [], 0.2 )
        if ready:
            buffer += process.stdout.read( 65536 ) or b""
        while b"\n" in buffer:
            line, buffer = buffer.split( b"\n", 1 )
            try:               seen.append( ( round( time.monotonic() - started, 2 ), json.loads( line ) ) )
            except ValueError: seen.append( ( round( time.monotonic() - started, 2 ), line.decode( errors="replace" ) ) )
        if ended is not None and not ready: break
    if process.poll() is None:
        try: os.killpg( process.pid, signal.SIGINT )
        except ProcessLookupError: pass
        try: process.wait( timeout=10 )
        except subprocess.TimeoutExpired:
            os.killpg( process.pid, signal.SIGKILL ); process.wait()
    return seen, ended, process.returncode, process.stderr.read().decode( errors="replace" ).strip().splitlines()[ :4 ]


def describe_frame( frame ):
    if not isinstance( frame, dict ): return f"not a frame: {frame[ :200 ]!r}"
    kind = frame.get( "event" ) or frame.get( "type" )
    keep = { key: frame[ key ] for key in ( "subtype", "status", "is_error", "error", "model" ) if key in frame }
    text = frame.get( "result" ) or frame.get( "message" ) or frame.get( "response" )
    if isinstance( text, ( dict, list ) ): text = json.dumps( text )
    return f"{kind}  {json.dumps( keep )}  {( text or '' )[ :160 ]!r}"


def main():
    if len( sys.argv ) < 2 or sys.argv[ 1 ] not in ( "agy", "jetski" ):
        sys.exit( "usage: t08_refused_launch_probe.py agy|jetski [listed model name]" )
    binary = sys.argv[ 1 ]
    listed = sys.argv[ 2 ] if len( sys.argv ) > 2 else "gemini-3.5-flash-lite"
    try:
        version = subprocess.run( [ binary, "--version" ], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30 ).stdout.strip().splitlines()[ 0 ]
    except ( OSError, IndexError, subprocess.TimeoutExpired ):
        sys.exit( f"{binary}: not on this host" )
    host  = socket.gethostname()
    lines = [ f"# A launch the engine refuses · {binary} {version} · {host} · {datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ).strftime( '%Y-%m-%d %H:%M' )} US East Coast",
              f"# zero tokens: the only text written to an engine is `/usage`. Waited {WAIT:.0f} s for each launch", "" ]
    for what, model in ( ( "a listed model", listed ), ( "the retired model", RETIRED ), ( "a name no engine has had", NEVER ) ):
        for text in ( None, "/usage" ):
            seen, ended, code, stderr = watch_launch( binary, model, text )
            wrote = "nothing written to its input" if text is None else f"one user frame written, {text!r}"
            lines.append( f"{what}, --model {model!r}; {wrote}" )
            lines.append( f"    ended by itself: {'no, still running after the wait' if ended is None else f'yes, at {ended:.2f} s, exit code {code}'}" )
            for seconds, frame in seen:
                lines.append( f"    {seconds:5.2f} s  standard output  {describe_frame( frame )}" )
            if not seen: lines.append( "    standard output: nothing" )
            for line in stderr:
                lines.append( f"    standard error   {line[ :220 ]}" )
            if not stderr: lines.append( "    standard error: nothing" )
            lines.append( "" )
    report = "\n".join( lines ) + "\n"
    sys.stdout.write( report )
    out = HERE / "out" / f"t08-refused-launch-{binary}-{host}-{datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ).strftime( '%Y%m%d' )}.txt"
    out.write_text( report )
    print( f"written: {out}" )


if __name__ == "__main__":
    main()
