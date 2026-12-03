#!/usr/bin/env python3
"""A scripted Jetski-family engine for the session's tests: the frames and the failures a test asks for, by environment and by message.

usage: scripted_engine.py [--conversation ID] [...ignored flags]

Environment:
    SCRIPT_MODE         normal | refuse | silent | strict (permission word) | no_frames_then_exit
    SCRIPT_INIT_ID      the conversation id the opening frame carries (default: the --conversation value, else a new id)
    SCRIPT_IGNORE_SIGINT  1: the engine ignores SIGINT
    SCRIPT_IGNORE_TERM  1: the engine ignores SIGTERM too
    SCRIPT_EXIT_DELAY   seconds the engine takes to exit after SIGINT (default 0)
    SCRIPT_PERMISSION   the opening frame's permission word in normal mode (default always-proceed)
    SCRIPT_CRASH_MARKER a file path: `crash` crashes only while the file does not exist, and creates it
    SCRIPT_STDERR_LINES how many warning lines the engine writes to standard error at the start (default 1)

A user message is answered by its first word: `hold-tool` opens a tool call and stays; `quiet` says nothing and stays; `sleep:N` answers after N seconds;
`usage:N[:C]` writes one model call's usage (N input tokens, C cached) and a result; `malformed:<code>` answers the malformed reply of
that repair code (`malformed_replies.py`, beside this file); `checkpoint` writes a checkpoint step
and a result; a message with the memento request in it is answered with no usage; `crash` exits at once with no result; anything else is a short reply with small usage and a result.
"""
import json, os, signal, sys, time, uuid

from malformed_replies import MALFORMED_REPLIES      # beside this file: the script's folder is on the import path

mode     = os.environ.get( "SCRIPT_MODE", "normal" )
args     = sys.argv[ 1: ]
requested = args[ args.index( "--conversation" ) + 1 ] if "--conversation" in args else None
conversation = os.environ.get( "SCRIPT_INIT_ID" ) or requested or uuid.uuid4().hex[ :8 ]
state    = { "in_turn": False }


DIRECTIVES = ( "hold-tool", "quiet", "checkpoint", "crash" )


def find_directive( text ):
    """The first word of the message that names a scenario, wherever the inbox's header and count line put it."""
    for token in text.split():
        if token in DIRECTIVES or token.startswith( ( "usage:", "sleep:", "malformed:" ) ): return token
    return "memento" if "memento_io.py" in text else ""


def out( frame ):
    sys.stdout.write( json.dumps( frame ) + "\n" ); sys.stdout.flush()


def result( status, response="", error=None ):
    body = { "conversation_id": conversation, "status": status, "response": response, "usage": { "input_tokens": 999999 } }
    if error: body[ "error" ] = error
    out( { "event": "result", "result": body } )


def on_sigint( number, frame ):
    if os.environ.get( "SCRIPT_IGNORE_SIGINT" ) == "1": return
    if state[ "in_turn" ]: result( "ERROR", error="interrupted" )
    time.sleep( float( os.environ.get( "SCRIPT_EXIT_DELAY", "0" ) ) )
    os._exit( 0 )


signal.signal( signal.SIGINT, on_sigint )
if os.environ.get( "SCRIPT_IGNORE_TERM" ) == "1": signal.signal( signal.SIGTERM, signal.SIG_IGN )
for number in range( int( os.environ.get( "SCRIPT_STDERR_LINES", "1" ) ) ):
    sys.stderr.write( f"warning: this is a scripted engine {number}\n" ); sys.stderr.flush()

if mode == "refuse":
    sys.stderr.write( "error: model 'nope' is not available\n" ); sys.stderr.flush()
    result( "ERROR", error="model 'nope' is not available" )
    sys.exit( 1 )
if mode == "silent":
    time.sleep( 600 )
permission = "strict" if mode == "strict" else os.environ.get( "SCRIPT_PERMISSION", "always-proceed" )
out( { "event": "init", "conversation_id": conversation, "init": { "model": "echo", "permission_mode": permission } } )
if mode == "strict":
    time.sleep( 600 )

for line in sys.stdin:
    message = json.loads( line )
    text    = message[ "message" ][ "content" ]
    word    = find_directive( text )
    state[ "in_turn" ] = True
    if word == "crash":
        marker = os.environ.get( "SCRIPT_CRASH_MARKER" )                  # crash once: the crash block repeats the message that crashed it
        if marker is None or not os.path.exists( marker ):
            if marker: open( marker, "w" ).close()
            os._exit( 3 )
    if word == "hold-tool":
        out( { "event": "step_update", "step_update": { "step_index": 4, "state": "ACTIVE", "step_type": "tool", "tool_name": "run_command" } } )
        while True: time.sleep( 0.05 )
    if word.startswith( "sleep:" ):
        time.sleep( float( word.split( ":" )[ 1 ] ) )
        result( "SUCCESS", "slept" )
        state[ "in_turn" ] = False
        continue
    if word == "quiet":
        while True: time.sleep( 0.05 )
    if word.startswith( "usage:" ):
        parts = word.split( ":" )
        usage = { "input_tokens": int( parts[ 1 ] ), "output_tokens": 5, "cache_read_tokens": int( parts[ 2 ] ) if len( parts ) > 2 else 0 }
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "ok ", "usage": usage } } )
        result( "SUCCESS", "ok" )
    elif word.startswith( "malformed:" ):
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "..." } } )
        result( "SUCCESS", MALFORMED_REPLIES[ word.split( ":", 1 )[ 1 ] ][ 0 ] )
    elif word == "checkpoint":
        out( { "event": "step_update", "step_update": { "step_index": 3, "state": "DONE", "step_type": "checkpoint", "duration_seconds": 2.5 } } )
        result( "SUCCESS", "ok" )
    elif word == "memento":                              # a kernel block (the memento request): answered with no usage
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "noted " } } )
        result( "SUCCESS", "noted" )
    else:
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "hi ",
                                                        "usage": { "input_tokens": 100, "output_tokens": 2 } } } )
        result( "SUCCESS", "hi" )
    state[ "in_turn" ] = False
