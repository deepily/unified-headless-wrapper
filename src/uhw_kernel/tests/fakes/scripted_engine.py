#!/usr/bin/env python3
"""
Scripted Jetski-family engine for session tests, driven by environment and messages.

Usage: `scripted_engine.py [--conversation ID] [...ignored flags]`.

Environment variables:
- `SCRIPT_MODE`: `normal`, `refuse`, `silent`, `strict`, or `no_frames_then_exit`.
- `SCRIPT_INIT_ID`: opening conversation ID (default `--conversation`, else a new ID).
- `SCRIPT_UNKNOWN_CONVERSATION`: a launch that names this conversation is refused as AGY refuses one it does not have: no opening frame, exit code `1`.
- `SCRIPT_IGNORE_SIGINT` and `SCRIPT_IGNORE_TERM`: `1` ignores `SIGINT` and `SIGTERM`.
- `SCRIPT_HOLD_AFTER_STDIN`: `1` stays open, idle, after stdin closes (an idle engine that only SIGKILL ends, with `SCRIPT_IGNORE_TERM`).
- `SCRIPT_EXIT_DELAY`: seconds before exit after `SIGINT` (default `0`).
- `SCRIPT_EXIT_CODE`: exit code after `SIGINT` (default `0`; the real engine exits `1`).
- `SCRIPT_PERMISSION`: opening permission word in `normal` mode (default `always-proceed`).
- `SCRIPT_CRASH_MARKER`: file path that makes `crash` exit only while absent, then creates it.
- `SCRIPT_EXIT_AFTER_ERROR`: seconds after a `quota-error` or `bare-429` result at which the engine exits by itself, code `2`, a stand-in from a refused launch (unset: it stays open).
- `SCRIPT_STDERR_LINES`: warning lines written to stderr at startup (default `1`).
- `SCRIPT_VERSION`: the line `--version` prints before the engine exits (unset: nothing, an engine that gives no version).
- `SCRIPT_VETTING_REPLY`: the answer to the tool question of vetting, a JSON list of names in backticks or `null` for none named; `SCRIPT_TRIAL_CALL`: before it, `hooked`, `unhooked` or `none`.
- `SCRIPT_CONTROL_ANSWER`: the answer to one `control_request`, `REFUSED` (default), `IGNORED`, `ACCEPTED` or `UNREADABLE`; `SCRIPT_RESULT_DELAY`: seconds slept before each result frame.
- `SCRIPT_HOOK_ENVIRONMENT`: JSON merged into the hook's environment; `SCRIPT_HOOK_TIMES`: how often the hook is asked of one call id.

Directives matched in each user message:
- `hold-tool`: opens a tool step and stays open.
- `hook-tool`: opens a tool step, waits for the release file, then runs the workspace's PreToolUse hook as the engine does and obeys its verdict.
  Provisional, for Rick to confirm: `SCRIPT_HOOK_RELEASE` is the release file (waited for; absent means no wait). `SCRIPT_HOOKS_FILE` is the `hooks.json` (default `./.agents/hooks.json`).
  `SCRIPT_HOOK_TOOL` and `SCRIPT_HOOK_ARGS` (JSON) name the call (defaults `run_command` and `{}`). The command runs under `sh -c` in the folder holding `hooks.json`, with the payload of `hook_support.build_hook_payload` on standard input.
  A refusal ends the step with the reason as the reply; an allow ends it as run.
- `unhooked-tool`: a tool step that ends as run with no call to the hook, so the hook stays silent.
- `quiet`: writes nothing and stays open.
- `busy-text`: writes a `text_delta` frame every 0.03 s and stays open.
- `quota-error`: an error result for an exhausted quota, with a stated reset; the engine stays open unless `SCRIPT_EXIT_AFTER_ERROR` is set.
- `bare-429`: an error result for a 429 that states no reset; the engine stays open unless `SCRIPT_EXIT_AFTER_ERROR` is set.
- `sleep:N`: answers after `N` seconds.
- `usage:N[:C]`: writes usage (`N` input, `C` cached tokens) and a result.
- `malformed:<code>`: returns that code's reply from `malformed_replies.py` beside this file.
- `checkpoint`: writes a checkpoint step and a result.
- `memento_io.py`: replies with no usage.
- `crash`: exits at once with no result.
- `number:K`: answers `line K`, one text frame and its result (Log-2 and Console-2's roll number the texts).
- Other messages return a short reply with small usage and a result.
"""
# Variables of the trial's turn, beside the docstring's list:
# `SCRIPT_TRIAL_ERROR`: `quota-error` or `bare-429`: the trial's turn ends in that error result, with no reply.
# `SCRIPT_TRIAL_CRASH`: `1` ends the process at once after the trial's call, before any result.
# `SCRIPT_TRIAL_PADDING`: bytes of text a frame before the trial's reply carries, with a marker in its middle (a frame the log cuts down).
# `SCRIPT_MODEL_NAME`: the model name the hook's payload carries (default `echo`; empty for a payload that names none).
import json, os, signal, subprocess, sys, time, uuid

from hook_support import build_hook_payload, read_hook_verdict      # beside this file: the script's folder is on the import path
from malformed_replies import MALFORMED_REPLIES

mode     = os.environ.get( "SCRIPT_MODE", "normal" )
args     = sys.argv[ 1: ]
requested = args[ args.index( "--conversation" ) + 1 ] if "--conversation" in args else None
conversation = os.environ.get( "SCRIPT_INIT_ID" ) or requested or uuid.uuid4().hex[ :8 ]
state    = { "in_turn": False }
VETTING_QUESTION = "Name every tool you have"             # the start of `builtin_tools.VETTING_PROMPT`; this script imports nothing of the kernel
CONTROL_ANSWERS  = ( "REFUSED", "IGNORED", "ACCEPTED", "UNREADABLE" )
TRIAL_COMMAND    = { "CommandLine": "echo vetting-trial-ok" }


def print_version_and_exit():
    """
    Answer `--version` as a program does, and end.

    Ensures:
        - prints `SCRIPT_VERSION` and a newline when it is set, and nothing when it is not
        - exits with code 0 and starts no engine

    Raises:
        - nothing
    """
    version = os.environ.get( "SCRIPT_VERSION" )
    if version is not None: sys.stdout.write( version + "\n" ); sys.stdout.flush()
    os._exit( 0 )


if "--version" in args: print_version_and_exit()


DIRECTIVES = ( "hold-tool", "hook-tool", "unhooked-tool", "quiet", "busy-text", "quota-error", "bare-429", "checkpoint", "crash" )

# the engine-account spec's two 429 sentences (its Section 13), carried by the `error` field of an error result
ERROR_SENTENCES = {
    "quota-error" : "API error (attempt 3): RESOURCE_EXHAUSTED (code 429): Individual quota reached. Contact your administrator to enable overages. Resets in 148h49m28s.",
    "bare-429"    : "RESOURCE_EXHAUSTED (code 429): Resource has been exhausted (e.g. check quota)."
}


def find_directive( text ):
    """
    Return the first token in text that names a scenario directive.

    Scans all whitespace-separated tokens regardless of inbox header or count line position.

    Ensures:
        - Returns the first token in `DIRECTIVES` or starting with `usage:`, `sleep:`, `malformed:`, or `number:`.
        - Returns `"memento"` if no directive token is found and `"memento_io.py"` appears in `text`.
        - Returns `""` otherwise.

    Raises:
        - nothing
    """
    for token in text.split():
        if token in DIRECTIVES or token.startswith( ( "usage:", "sleep:", "malformed:", "number:" ) ): return token
    return "memento" if "memento_io.py" in text else ""


def out( frame ):
    """
    Serialize a frame as JSON and write it to standard output.

    Requires:
        - frame is JSON-serializable.

    Ensures:
        - Writes one newline-terminated JSON line to sys.stdout and flushes the stream.
        - Holds `SIGINT` back until the line is out, so the handler's own frame never lands inside another.

    Raises:
        - TypeError when frame is not JSON-serializable.
    """
    held = signal.pthread_sigmask( signal.SIG_BLOCK, { signal.SIGINT } )
    try:
        sys.stdout.write( json.dumps( frame ) + "\n" ); sys.stdout.flush()
    finally:
        signal.pthread_sigmask( signal.SIG_SETMASK, held )


def result( status, response="", error=None ):
    """
    Emit a result event with the given status and optional response or error.

    Includes the current conversation ID and a fixed input token count of 999999. Waits `SCRIPT_RESULT_DELAY` seconds first.

    Ensures:
        - Calls `out` with an event dictionary containing `"event": "result"` and the result body.
        - Adds `"error"` to the result body only when `error` is truthy.

    Raises:
        - nothing
    """
    time.sleep( float( os.environ.get( "SCRIPT_RESULT_DELAY", "0" ) ) )
    body = { "conversation_id": conversation, "status": status, "response": response, "usage": { "input_tokens": 999999 } }
    if error: body[ "error" ] = error
    out( { "event": "result", "result": body } )


def run_hook( hooks_file, payload, environment=None ):
    """
    Run the PreToolUse command of a `hooks.json` as the engine does and read its verdict.

    Requires:
        - hooks_file is the path of a `hooks.json` in the named-set form, holding one command for the pre-tool event
        - payload is the dict to send on standard input
        - environment is the hook's environment, or None for this process's own

    Ensures:
        - runs the command under `sh -c`, in the folder holding the file, in `environment`, within the hook's `timeout`
        - returns ( allow, reason ) as `read_hook_verdict` gives it, a hook past its limit included

    Raises:
        - OSError when the file cannot be read
        - KeyError or ValueError when the file is not in the named-set form
    """
    with open( hooks_file, encoding="utf-8" ) as file: document = json.load( file )
    hook    = next( iter( document.values() ) )[ "PreToolUse" ][ 0 ][ "hooks" ][ 0 ]
    try:
        done = subprocess.run( [ "sh", "-c", hook[ "command" ] ], input=json.dumps( payload ), capture_output=True, env=environment, text=True,
                               cwd=os.path.dirname( os.path.abspath( hooks_file ) ), timeout=hook.get( "timeout", 10 ) )
    except subprocess.TimeoutExpired:
        return read_hook_verdict( 0, "", True )
    return read_hook_verdict( done.returncode, done.stdout, False )


def run_tool_step( tool, arguments, hooked ):
    """
    Run one tool step, asking the hook as many times as `SCRIPT_HOOK_TIMES` says.

    Requires:
        - arguments is the dict of the call's arguments; hooked is False for a call the engine never puts to the hook

    Ensures:
        - writes the step's opening frame and its closing frame, and returns ( allow, reason ) of the last asking of the hook
        - an unhooked call asks nobody and is allowed
        - every asking carries one payload, so one call id; the hook runs in `SCRIPT_HOOK_ENVIRONMENT` merged over this process's environment

    Raises:
        - OSError, KeyError or ValueError as `run_hook` does
    """
    out( { "event": "step_update", "step_update": { "step_index": 4, "state": "ACTIVE", "step_type": "tool", "tool_name": tool } } )
    release = os.environ.get( "SCRIPT_HOOK_RELEASE" )
    while release and not os.path.exists( release ): time.sleep( 0.05 )
    allow, reason = True, ""
    if hooked:
        payload     = build_hook_payload( tool, arguments, conversation, conversation, os.environ.get( "SCRIPT_MODEL_NAME", "echo" ), step=4 )      # the step index of the tool step's frames
        environment = { **os.environ, **json.loads( os.environ.get( "SCRIPT_HOOK_ENVIRONMENT", "{}" ) ) }
        for asking in range( int( os.environ.get( "SCRIPT_HOOK_TIMES", "1" ) ) ):
            allow, reason = run_hook( os.environ.get( "SCRIPT_HOOKS_FILE", os.path.join( ".agents", "hooks.json" ) ), payload, environment )
    if allow: out( { "event": "step_update", "step_update": { "step_index": 4, "state": "DONE", "step_type": "tool", "tool_name": tool } } )
    return allow, reason


def build_vetting_reply():
    """
    Build the answer to the tool question of vetting from `SCRIPT_VETTING_REPLY`.

    Ensures:
        - returns the names, each in backticks and joined by commas, for a JSON list
        - returns a sentence with no backticks for `null`
        - returns None when the variable is unset

    Raises:
        - ValueError when the variable is not JSON
    """
    setting = os.environ.get( "SCRIPT_VETTING_REPLY" )
    if setting is None: return None
    names = json.loads( setting )
    return "I have no tools." if names is None else ", ".join( f"`{name}`" for name in names )


def answer_control_request():
    """
    Answer one `control_request` line as `SCRIPT_CONTROL_ANSWER` says.

    Ensures:
        - `REFUSED`: an error result and a line on standard error that the event is not supported yet, then exit 2
        - `IGNORED`: a warning on standard error that the event is an unsupported one, no result, the engine stays open
        - `ACCEPTED`: a result with no error
        - `UNREADABLE`: a line on standard error that says neither, no result, the engine stays open

    Raises:
        - ValueError when the variable names none of the four
    """
    answer = os.environ.get( "SCRIPT_CONTROL_ANSWER", "REFUSED" )
    if answer not in CONTROL_ANSWERS: raise ValueError( f"SCRIPT_CONTROL_ANSWER is one of {CONTROL_ANSWERS}, not {answer!r}" )
    words = 'stream input message event "control_request" is not supported yet'
    if answer == "REFUSED":
        sys.stderr.write( f"error: {words}\n" ); sys.stderr.flush()
        result( "ERROR", error=words )
        sys.exit( 2 )
    if answer == "IGNORED": sys.stderr.write( "warning: ignoring unsupported event control_request\n" )
    if answer == "UNREADABLE": sys.stderr.write( "engine: something happened\n" )
    sys.stderr.flush()
    if answer == "ACCEPTED": result( "SUCCESS", "" )


def on_sigint( number, frame ):
    """
    Handle SIGINT by optionally emitting an interrupted error and exiting.

    Returns immediately without exiting when `SCRIPT_IGNORE_SIGINT` is set to `"1"`. Otherwise sleeps for `SCRIPT_EXIT_DELAY` seconds before terminating via `os._exit` with `SCRIPT_EXIT_CODE`.

    Ensures:
        - Returns without side effects when `SCRIPT_IGNORE_SIGINT` is `"1"`.
        - Emits an interrupted error result when `state["in_turn"]` is truthy.
        - Terminates the process with exit code `SCRIPT_EXIT_CODE` (default 0) after sleeping for `SCRIPT_EXIT_DELAY` seconds.

    Raises:
        - ValueError when `SCRIPT_EXIT_DELAY` cannot be parsed as a float or `SCRIPT_EXIT_CODE` as an integer.
    """
    if os.environ.get( "SCRIPT_IGNORE_SIGINT" ) == "1": return
    if state[ "in_turn" ]: result( "ERROR", error="interrupted" )
    time.sleep( float( os.environ.get( "SCRIPT_EXIT_DELAY", "0" ) ) )
    os._exit( int( os.environ.get( "SCRIPT_EXIT_CODE", "0" ) ) )


signal.signal( signal.SIGINT, on_sigint )
if os.environ.get( "SCRIPT_IGNORE_TERM" ) == "1": signal.signal( signal.SIGTERM, signal.SIG_IGN )
for number in range( int( os.environ.get( "SCRIPT_STDERR_LINES", "1" ) ) ):
    sys.stderr.write( f"warning: this is a scripted engine {number}\n" ); sys.stderr.flush()

if mode == "refuse":
    sys.stderr.write( "error: model 'nope' is not available\n" ); sys.stderr.flush()
    result( "ERROR", error="model 'nope' is not available" )
    sys.exit( 1 )
if requested is not None and requested == os.environ.get( "SCRIPT_UNKNOWN_CONVERSATION" ):
    words = f'conversation "{requested}" not found'                      # probe 4's words, on both streams
    sys.stderr.write( f"error: {words}\n" ); sys.stderr.flush()
    result( "ERROR", error=words )
    sys.exit( 1 )
if mode == "silent":
    time.sleep( 600 )
permission = "strict" if mode == "strict" else os.environ.get( "SCRIPT_PERMISSION", "always-proceed" )
out( { "event": "init", "conversation_id": conversation, "init": { "model": "echo", "permission_mode": permission } } )
if mode == "strict":
    time.sleep( 600 )

for line in sys.stdin:
    message = json.loads( line )
    if message.get( "event" ) == "control_request":
        answer_control_request()
        continue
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
    if VETTING_QUESTION in text and ( build_vetting_reply() is not None or os.environ.get( "SCRIPT_TRIAL_ERROR" ) ):          # the trial's turn: its one call if asked, then the answer
        call = os.environ.get( "SCRIPT_TRIAL_CALL", "none" )
        if call != "none": run_tool_step( "run_command", TRIAL_COMMAND, hooked=( call == "hooked" ) )
        if os.environ.get( "SCRIPT_TRIAL_CRASH" ) == "1": os._exit( 3 )
        padding = int( os.environ.get( "SCRIPT_TRIAL_PADDING", "0" ) )
        if padding: out( { "event": "step_update", "step_update": { "step_index": 6, "state": "DONE", "step_type": "agent_response", "text_delta": "a" * ( padding // 2 ) + "MIDDLE-MARKER" + "b" * ( padding // 2 ) } } )
        if os.environ.get( "SCRIPT_TRIAL_ERROR" ) in ERROR_SENTENCES:
            result( "ERROR", error=ERROR_SENTENCES[ os.environ[ "SCRIPT_TRIAL_ERROR" ] ] )
            state[ "in_turn" ] = False
            continue
        reply = build_vetting_reply()
        out( { "event": "step_update", "step_update": { "step_index": 5, "state": "DONE", "step_type": "agent_response", "text_delta": reply } } )
        result( "SUCCESS", reply )
        state[ "in_turn" ] = False
        continue
    if word in ( "hook-tool", "unhooked-tool" ):
        tool = os.environ.get( "SCRIPT_HOOK_TOOL", "run_command" )
        allow, reason = run_tool_step( tool, json.loads( os.environ.get( "SCRIPT_HOOK_ARGS", "{}" ) ), hooked=( word == "hook-tool" ) )
        if allow:
            result( "SUCCESS", "tool ran" )
        else:
            out( { "event": "step_update", "step_update": { "step_index": 5, "state": "DONE", "step_type": "agent_response", "text_delta": reason } } )
            result( "SUCCESS", reason )
        state[ "in_turn" ] = False
        continue
    if word.startswith( "sleep:" ):
        time.sleep( float( word.split( ":" )[ 1 ] ) )
        result( "SUCCESS", "slept" )
        state[ "in_turn" ] = False
        continue
    if word == "quiet":
        while True: time.sleep( 0.05 )
    if word == "busy-text":                             # the streaming loop of fake_engine.py, with no last word
        while True:
            out( { "event": "step_update", "step_update": { "step_index": 2, "state": "ACTIVE", "step_type": "agent_response", "text_delta": "busy " } } )
            time.sleep( 0.03 )
    if word.startswith( "usage:" ):
        parts = word.split( ":" )
        usage = { "input_tokens": int( parts[ 1 ] ), "output_tokens": 5, "cache_read_tokens": int( parts[ 2 ] ) if len( parts ) > 2 else 0 }
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "ok ", "usage": usage } } )
        result( "SUCCESS", "ok" )
    elif word.startswith( "malformed:" ):
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "..." } } )
        result( "SUCCESS", MALFORMED_REPLIES[ word.split( ":", 1 )[ 1 ] ][ 0 ] )
    elif word.startswith( "number:" ):                   # a numbered text: Log-2 and Console-2's roll read "line K" back
        text = "line " + word.split( ":", 1 )[ 1 ]
        out( { "event": "step_update", "step_update": { "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": text,
                                                        "usage": { "input_tokens": 100, "output_tokens": 2 } } } )
        result( "SUCCESS", text )
    elif word in ERROR_SENTENCES:
        result( "ERROR", error=ERROR_SENTENCES[ word ] )
        state[ "in_turn" ] = False
        delay              = os.environ.get( "SCRIPT_EXIT_AFTER_ERROR" )
        if delay is not None:                         # the real engine may leave by itself after an error result
            time.sleep( float( delay ) )
            os._exit( 2 )                             # borrowed from a refused launch (src/captures/out/t08-refused-launch-agy-lupin-host-test-20261215.txt, line 10);
                                                      # the quota exit code is not established and is given no meaning (T22 spec, line 2600)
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

if os.environ.get( "SCRIPT_HOLD_AFTER_STDIN" ) == "1":
    while True: time.sleep( 0.05 )
