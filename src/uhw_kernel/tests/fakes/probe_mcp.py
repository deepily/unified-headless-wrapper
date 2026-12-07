#!/usr/bin/env python3
"""
Dependency-free stdio MCP server that logs process identity and tool timing.

Speaks newline-delimited JSON-RPC 2.0 over stdio. On startup, it appends process IDs, working directory, and selected environment variables to UHW_PROBE_MCP_LOG (default /tmp/uhw-mcp-probe.jsonl). It exposes whoami to return that identity record as text. It also exposes wait_seconds, which sleeps on a background thread while the main loop keeps reading stdin. Call start, call end, cancellation notifications, and stdin EOF are all logged with timestamps.
"""
import json, os, sys, threading, time

NAMES    = { "UHW_PROBE_TAG", "UHW_PROBE_BLOCK", "UHW_PROBE_EXPANDED",      # exact names only: a prefix match once
             "LUPIN_PERSONA_ID", "CLAUDE_SESSION_ID", "CLAUDE_PROJECT_DIR", "PWD" }   # logged LUPIN_DEV_PASSWORD (2026-10-15)
IDENTITY = { "t": time.time(), "pid": os.getpid(), "ppid": os.getppid(), "cwd": os.getcwd(),
             "env": { k: v for k, v in os.environ.items() if k in NAMES } }
LOG      = os.environ.get( "UHW_PROBE_MCP_LOG", "/tmp/uhw-mcp-probe.jsonl" )
LOCK     = threading.Lock()


def note( record ):
    """
    Append a JSON-encoded record to the probe log file.

    Requires:
        - record is JSON-serializable.

    Ensures:
        - A single JSON line representing record is appended to the log file under the module lock.

    Raises:
        - TypeError when record is not JSON-serializable.
        - OSError when the log file cannot be opened or written.
    """
    with LOCK, open( LOG, "a" ) as log:
        log.write( json.dumps( record ) + "\n" )


note( IDENTITY )

WHOAMI = { "name": "whoami", "description": "Report the identity this MCP server process was started with.",
           "inputSchema": { "type": "object", "properties": {} } }
WAIT   = { "name": "wait_seconds", "description": "Wait the given number of seconds, then report how long it waited.",
           "inputSchema": { "type": "object", "properties": { "seconds": { "type": "number" } }, "required": [ "seconds" ] } }


def reply( message ):
    """
    Write a JSON-encoded message line to stdout under the module lock.

    Requires:
        - message is JSON-serializable.

    Ensures:
        - message is written to sys.stdout as a single JSON line and flushed under the module lock.

    Raises:
        - TypeError when message cannot be serialized to JSON.
    """
    with LOCK:
        sys.stdout.write( json.dumps( message ) + "\n" ); sys.stdout.flush()


def wait_then_answer( request_id, seconds ):
    """
    Sleep for the requested duration, log phase notes, and send a JSON-RPC reply.

    Requires:
        - seconds is a non-negative number accepted by time.sleep.

    Ensures:
        - Logs start and end phase notes around the sleep.
        - Sends a JSON-RPC 2.0 reply with the rounded elapsed duration in seconds.
        - Logs a reply_failed note if sending the reply raises BrokenPipeError or OSError.

    Raises:
        - nothing
    """
    started = time.time()
    note( { "call": "wait_seconds", "phase": "start", "id": request_id, "seconds": seconds, "t": started } )
    time.sleep( seconds )
    note( { "call": "wait_seconds", "phase": "end", "id": request_id, "seconds": seconds, "t": time.time() } )
    try:
        reply( { "jsonrpc": "2.0", "id": request_id,
                 "result": { "content": [ { "type": "text", "text": f"waited {round( time.time() - started )} seconds" } ] } } )
    except ( BrokenPipeError, OSError ):
        note( { "call": "wait_seconds", "phase": "reply_failed", "id": request_id, "t": time.time() } )


def answer( request ):
    """
    Return a fake MCP response payload for a JSON-RPC request.

    Handles initialize, tools/list, tools/call for whoami, and ping methods.

    Requires:
        - request is a mapping with a method key and optional params mapping.

    Ensures:
        - Returns the response dict for the matched method.

    Raises:
        - LookupError when the method or tool name is not supported.
    """
    method, params = request.get( "method" ), request.get( "params" ) or {}
    if method == "initialize":
        return { "protocolVersion": params.get( "protocolVersion", "2025-06-18" ),
                 "capabilities": { "tools": {} }, "serverInfo": { "name": "uhw-probe", "version": "0.1" } }
    if method == "tools/list":
        return { "tools": [ WHOAMI, WAIT ] }
    if method == "tools/call" and params.get( "name" ) == "whoami":
        return { "content": [ { "type": "text", "text": json.dumps( IDENTITY ) } ] }
    if method == "ping":
        return {}
    raise LookupError( method )


for line in sys.stdin:
    try: request = json.loads( line )
    except ValueError: continue
    if "id" not in request:                                        # notifications need no reply; cancellations are C14 data
        if "cancel" in str( request.get( "method" ) ):
            note( { "call": "notification", "method": request.get( "method" ), "params": request.get( "params" ), "t": time.time() } )
        continue
    params = request.get( "params" ) or {}
    if request.get( "method" ) == "tools/call" and params.get( "name" ) == "wait_seconds":
        seconds = float( ( params.get( "arguments" ) or {} ).get( "seconds", 0 ) )
        threading.Thread( target=wait_then_answer, args=( request[ "id" ], seconds ), daemon=True ).start()
        continue
    try:
        reply( { "jsonrpc": "2.0", "id": request[ "id" ], "result": answer( request ) } )
    except LookupError as missing:
        reply( { "jsonrpc": "2.0", "id": request[ "id" ], "error": { "code": -32601, "message": f"no method {missing}" } } )
note( { "call": "stdin", "phase": "eof", "t": time.time() } )
