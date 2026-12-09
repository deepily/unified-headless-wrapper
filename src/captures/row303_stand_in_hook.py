#!/usr/bin/env python3
"""
row303_stand_in_hook.py -- the stand-in for the kernel's shim in the eight probes of row 303.

The probe copies this file into `<workspace>/.agents/` beside `hooks.json` and registers it as the kernel registers its shim:
`<python> -m row303_stand_in_hook`, no argument. It imports the standard library only.

Requires:
    - `row303-probe.json` beside this file: { "log": path, "legs": { tag: behaviour }, "default": behaviour }
    - a behaviour is { "stdout": text, "stderr": text, "exit": code, "sleep": seconds, "socket": path }, every key optional
    - standard input carries one hook payload
Ensures:
    - the leg is the first tag found in the payload's tool call (never in `lastUserInput`), else "default"
    - appends a `start` record before anything else is done and an `end` record immediately before it prints, so a hook the
      engine killed leaves a start with no end
    - then, in this order: the socket call, the sleep, the line on standard error, the text on standard output, the exit code
"""
import json, os, socket, sys, time

HERE = os.path.dirname( os.path.abspath( __file__ ) )
ENVIRONMENT_NAMES = ( "LUPIN_PERSONA_ID", "LUPIN_ENGINE", "LUPIN_KERNEL_SOCKET", "PYTHONPATH", "PWD", "HOME" )   # exact names only


def measure_seconds_since_exec():
    """Ensures: seconds between this process's start, as the host's process table has it, and now (10 ms steps); None when unreadable."""
    try:
        with open( "/proc/self/stat" ) as handle: start_ticks = int( handle.read().rsplit( ")", 1 )[ 1 ].split()[ 19 ] )
        with open( "/proc/uptime" ) as handle:    uptime = float( handle.read().split()[ 0 ] )
        return round( uptime - start_ticks / os.sysconf( "SC_CLK_TCK" ), 3 )
    except ( OSError, ValueError, IndexError ):
        return None


def call_gate( path, payload ):
    """Ensures: one `POST /gate` over the Unix socket at `path`; returns { connect_seconds, answer_seconds, status } or { error }."""
    body = json.dumps( { "persona_id": os.environ.get( "LUPIN_PERSONA_ID" ), "engine": os.environ.get( "LUPIN_ENGINE" ), "payload": payload } ).encode()
    began = time.monotonic()
    try:
        with socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ) as client:
            client.settimeout( 10 )
            client.connect( path )
            connected = time.monotonic()
            client.sendall( b"POST /gate HTTP/1.1\r\nHost: kernel\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: "
                            + str( len( body ) ).encode() + b"\r\n\r\n" + body )
            answer = b""
            while True:
                chunk = client.recv( 65536 )
                if not chunk: break
                answer += chunk
        return { "connect_seconds": round( connected - began, 4 ), "answer_seconds": round( time.monotonic() - began, 4 ),
                 "status": answer.split( b"\r\n", 1 )[ 0 ].decode( errors="replace" ) }
    except OSError as error:
        return { "error": f"{type( error ).__name__}: {error}", "answer_seconds": round( time.monotonic() - began, 4 ) }


def main():
    since_exec = measure_seconds_since_exec()
    with open( os.path.join( HERE, "row303-probe.json" ) ) as handle: plan = json.load( handle )

    def write_record( record ):
        with open( plan[ "log" ], "a" ) as log: log.write( json.dumps( { "t": time.time(), "pid": os.getpid(), **record } ) + "\n" )

    raw = sys.stdin.read()
    try: payload = json.loads( raw )
    except ValueError: payload = { "unparsed": raw }
    call = payload.get( "toolCall", { key: value for key, value in payload.items() if key != "lastUserInput" } ) if isinstance( payload, dict ) else payload
    text = json.dumps( call )
    leg  = next( ( tag for tag in plan.get( "legs", {} ) if tag in text ), "default" )
    behaviour = plan.get( "legs", {} ).get( leg ) or plan.get( "default", {} )
    try:
        with open( "/proc/self/cgroup" ) as handle: control_group = handle.read().strip().splitlines()[ -1 ]
    except OSError: control_group = None
    write_record( { "record": "start", "leg": leg, "argv": sys.argv, "cwd": os.getcwd(), "seconds_since_exec": since_exec, "control_group": control_group,
                    "environment": { name: os.environ[ name ] for name in ENVIRONMENT_NAMES if name in os.environ },
                    "stdin_is_json": "unparsed" not in payload if isinstance( payload, dict ) else False, "payload": payload } )
    gate = call_gate( behaviour[ "socket" ], payload ) if behaviour.get( "socket" ) else None
    if behaviour.get( "sleep" ): time.sleep( behaviour[ "sleep" ] )
    write_record( { "record": "end", "leg": leg, "gate": gate, "seconds_since_exec": measure_seconds_since_exec() } )
    if behaviour.get( "stderr" ): print( behaviour[ "stderr" ], file=sys.stderr, flush=True )
    sys.stdout.write( behaviour.get( "stdout", "" ) )
    sys.stdout.flush()
    return int( behaviour.get( "exit", 0 ) )


sys.exit( main() )
