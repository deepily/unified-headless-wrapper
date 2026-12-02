"""The Jetski family's adapter: AGY and Jetski, one engine schema (Phase 1 spec, Section 5).

Holds the launch line, the user frame, the interrupt, the frame parser and the tool tables. Extends the prototype's
`JetskiFamily.parse` and frame handling in `src/lupin_headless.py`; names follow the naming rule (a verb in every
function name, no abbreviations). Standard library only; nothing is imported from lupin.

Amendments applied: the mode word is the engine's own (row 165, through `launch_mode.build_mode_arguments`); a model
name is passed on as a report only when `reported_model.is_report( engine, source )` is true, never from the opening
frame (rows 155 and 158).
"""
import shutil
import signal

from uhw_kernel import launch_mode, reported_model
from uhw_kernel.events import EngineEvent

BINARIES               = ( "agy", "jetski" )
INTERRUPT_SIGNAL       = signal.SIGINT        # sent to the process group; the process exits after its result frame
SUPPORTS_CONTROL_FRAME = False                # control_request: "not supported yet" (AGY, 2026-10-12)
ACCEPTS_INPUT_MID_TURN = False                # inbox envelope spec, Section 7: the Jetski family queues, Claude writes at once

# Where the display text sits in the frame (log spec, Section 4.3 `text_at`), by the kind of event the frame carried.
TEXT_PATHS = {
    "text"       : [ "step_update", "text_delta" ],
    "tool_start" : [ "step_update", "tool_name" ],
    "tool_end"   : [ "step_update", "tool_info", "output" ],
    "result"     : [ "result", "response" ],
}

# Each common shape: ( name on AGY 1.4 and Jetski, alias on AGY 1.3 ) and the argument keys, one tuple per spelling.
# A common key maps to the first engine key the call carries.
TOOL_NAMES = {
    "run_command"          : "shell",
    "read_file"            : "read",
    "view_file"            : "read",
    "write_file"           : "write",
    "write_to_file"        : "write",
    "edit_file"            : "edit",
    "replace_file_content" : "edit",
    "read_url_content"     : "fetch",
    "call_mcp_tool"        : "mcp",
    "invoke_subagent"      : "subagent",
}

ARGUMENT_KEYS = {
    "shell"    : { "command": ( "CommandLine", ),                 "cwd": ( "Cwd", ) },
    "read"     : { "path": ( "Path", "AbsolutePath" ) },
    "write"    : { "path": ( "Path", "TargetFile" ),              "content": ( "Content", "CodeContent" ) },
    "edit"     : { "path": ( "Path", "TargetFile" ),              "old": ( "Target", "TargetContent" ),
                   "new": ( "Replacement", "ReplacementContent" ) },
    "fetch"    : { "url": ( "Url", ) },
    "mcp"      : { "server": ( "ServerName", ),                   "tool": ( "ToolName", ),  "arguments": ( "Arguments", ) },
    "subagent" : { "prompt": ( "Prompt", ),                       "role": ( "Role", ),      "type": ( "TypeName", ),
                   "model": ( "Model", ),                         "workspace": ( "Workspace", ) },
}


def build_launch_line( binary, model, role, conversation_id=None, mode="auto" ):
    """
    Requires:
        - binary is "agy" or "jetski"
        - mode is a manifest mode `launch_mode` knows for that binary (only "auto" today)
        - role names <workspace>/.agents/agents/<role>.md
    Ensures:
        - returns the launch line as a list of words; --agent is always present and the mode words are the engine's own
        - AGY carries --print-timeout 0; Jetski carries --use_ls_chrome_devtools_mcp=false
        - --conversation is present only when conversation_id is given
    Raises:
        - ValueError for a binary or a mode the kernel does not launch
    """
    if binary not in BINARIES: raise ValueError( f"unknown binary {binary!r}: build_launch_line knows {', '.join( BINARIES )}" )
    command = [ binary, "--input-format", "stream-json", "--output-format", "stream-json",
                "--dangerously-skip-permissions", "--model", model,
                *launch_mode.build_mode_arguments( binary, mode ), "--agent", role ]
    if binary == "agy":    command += [ "--print-timeout", "0" ]
    if binary == "jetski": command += [ "--use_ls_chrome_devtools_mcp=false" ]
    if conversation_id:    command += [ "--conversation", conversation_id ]
    return command


def build_user_frame( text ):
    """Ensures: the frame that gives the engine one user message."""
    return { "event": "user", "message": { "role": "user", "content": text } }


def build_interrupt_frame( request_number ):
    """Ensures: None. This family has no interrupt frame; the session sends INTERRUPT_SIGNAL to the process group.
    request_number is not read: it keeps the interface the engines share (a control frame carries a request number)."""
    return None


def is_snap_binary( binary ):
    """Ensures: True when the binary resolves under /snap/ (D34), False when it resolves elsewhere or not at all."""
    path = shutil.which( binary )
    return path is not None and path.startswith( "/snap/" )


def refuse_snap_binary( binary ):
    """Raises: RuntimeError when the binary is a snap install (D34), so the spawn is refused."""
    if is_snap_binary( binary ): raise RuntimeError( f"refusing to spawn {binary!r}: it resolves to a snap install ({shutil.which( binary )})" )


def find_text_path( event_kind ):
    """Ensures: the list of keys that reaches the display text in a frame of that event kind, or None for a kind with none."""
    return TEXT_PATHS.get( event_kind )


def get_call_id( frame ):
    """Ensures: the id of the tool call a `step_update` frame belongs to (its step index, as text), or None for a frame without one."""
    update = frame.get( "step_update" )
    index  = update.get( "step_index" ) if isinstance( update, dict ) else None
    return None if index is None else str( index )


def parse_frame( frame ):
    """
    Requires: frame is one parsed JSON line of the engine's stdout
    Ensures:
        - yields zero or more EngineEvent
        - init: the conversation id only; the frame's `model` is never read (it echoes the launch's spelling)
        - text: a text_delta, including the tail on a DONE frame
        - tool_start on ACTIVE, tool_end on any other state of a tool step
        - usage: one per agent_response DONE step that carries usage; result.usage is cumulative and is never used
        - compacted: one per checkpoint step
        - result: status success | error | interrupted; conversation_id None when the frame carries an empty one
    """
    kind = frame.get( "event" )
    if kind == "init":
        yield EngineEvent( "init", conversation_id=frame.get( "conversation_id" ), raw=frame )
    elif kind == "step_update":
        update = frame.get( "step_update", {} )
        if update.get( "text_delta" ):
            yield EngineEvent( "text", update[ "text_delta" ], raw=frame )
        step_type = update.get( "step_type" )
        if step_type == "tool":                                        # ACTIVE = before the call, DONE = after
            yield EngineEvent( "tool_start" if update.get( "state" ) == "ACTIVE" else "tool_end", update.get( "tool_name", "" ), raw=update )
        if step_type == "checkpoint":
            yield EngineEvent( "compacted", raw=update )
        if step_type == "agent_response" and update.get( "state" ) == "DONE" and "usage" in update:
            yield EngineEvent( "usage", raw=update[ "usage" ] )
    elif kind == "result":
        result = frame.get( "result", {} )
        status = ( "success"     if result.get( "status" ) == "SUCCESS"
                   else "interrupted" if result.get( "error" ) == "interrupted" else "error" )
        yield EngineEvent( "result", result.get( "response" ) or result.get( "error", "" ),
                           result.get( "conversation_id" ) or None,   # "" on early errors: never overwrite a known id
                           status, result.get( "structured_output" ) or {} )


def map_tool_call( tool_name, arguments, workspace=None ):
    """
    Requires: arguments is the dictionary of the call's arguments, in the engine's own keys
    Ensures:
        - returns { "tool": common name, "arguments": common keys } for a name in TOOL_NAMES; a key the call lacks is None
        - shell's cwd is the workspace when the call carries none (Jetski)
        - any other name returns { "tool": "other", "arguments": { "name": tool_name, "args": arguments } }
    """
    common = TOOL_NAMES.get( tool_name )
    if common is None:
        return { "tool": "other", "arguments": { "name": tool_name, "args": arguments } }
    mapped = {}
    for common_key, engine_keys in ARGUMENT_KEYS[ common ].items():
        mapped[ common_key ] = next( ( arguments[ key ] for key in engine_keys if key in arguments ), None )
    if common == "shell" and mapped[ "cwd" ] is None: mapped[ "cwd" ] = workspace
    return { "tool": common, "arguments": mapped }


def is_model_report( engine, source ):
    """Ensures: True only when a model name read from `source` is the engine's own report (never the opening frame).
    Raises: ValueError for an engine or a source outside reported_model's tables."""
    return reported_model.is_report( engine, source )
