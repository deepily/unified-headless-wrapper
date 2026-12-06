"""
Adapter for the Jetski engine family, covering AGY and Jetski under one schema.

Provides launch line building, user frames, interrupt handling, frame parsing, and tool tables. Uses only the standard library and `uhw_kernel`, with no imports from `lupin`. Mode arguments come from `launch_mode.build_mode_arguments`. Model names are reported only when `reported_model.is_report` returns true, never from the opening frame.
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
    Build the launch command line for an agy or jetski engine.

    Requires:
        - binary is "agy" or "jetski".
        - mode is a manifest mode that launch_mode knows for binary.
        - role names <workspace>/.agents/agents/<role>.md.

    Ensures:
        - returns the launch line as a list of words with --agent and engine mode arguments.
        - includes --print-timeout 0 for agy and --use_ls_chrome_devtools_mcp=false for jetski.
        - includes --conversation only when conversation_id is given.

    Raises:
        - ValueError when binary or mode is not supported.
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
    """
    Return None because this engine family has no interrupt frame.

    The session interrupts work by sending `INTERRUPT_SIGNAL` to the process group. The `request_number` parameter is unused; it matches the shared engine interface where control frames carry a request number.

    Ensures:
        - returns None

    Raises:
        - nothing
    """
    return None


def is_snap_binary( binary ):
    """
    Check whether a binary resolves under /snap/.

    Ensures:
        - Returns True when binary resolves to a path starting with /snap/.
        - Returns False when binary resolves elsewhere or is not found.

    Raises:
        - nothing
    """
    path = shutil.which( binary )
    return path is not None and path.startswith( "/snap/" )


def refuse_snap_binary( binary ):
    """
    Refuse to spawn a binary that resolves to a snap install.

    Raises:
        - RuntimeError when the binary resolves to a snap install.
    """
    if is_snap_binary( binary ): raise RuntimeError( f"refusing to spawn {binary!r}: it resolves to a snap install ({shutil.which( binary )})" )


def find_text_path( event_kind ):
    """
    Return the key path to display text for an event kind.

    Ensures:
        - Returns the list of keys reaching display text in that event kind's frame.
        - Returns None when the event kind has no display text path.

    Raises:
        - nothing
    """
    return TEXT_PATHS.get( event_kind )


def get_call_id( frame ):
    """
    Return the tool call ID for a step_update frame, or None.

    Requires:
        - `frame` is a mapping.

    Ensures:
        - Returns the stringified `step_index` from `frame["step_update"]` when present.
        - Returns `None` when `step_update` is not a dict or lacks `step_index`.

    Raises:
        - nothing
    """
    update = frame.get( "step_update" )
    index  = update.get( "step_index" ) if isinstance( update, dict ) else None
    return None if index is None else str( index )


def parse_frame( frame ):
    """
    Translate one parsed JSON stdout frame into zero or more EngineEvent objects.

    Requires:
        - frame is a dict parsed from one JSON line of the engine's stdout.

    Ensures:
        - yields zero or more EngineEvent objects.
        - init: yields conversation_id only and ignores the frame's model field, which only echoes the launch's spelling.
        - text: yields text_delta whenever present, including the tail on a completed step.
        - tool_start on active tool steps, and tool_end on any other tool step state.
        - usage: yields one event per completed agent_response step carrying usage.
        - result.usage is cumulative and is never emitted.
        - compacted: yields one event per checkpoint step.
        - result: maps status to success, error, or interrupted, and maps empty conversation_id to None.

    Raises:
        - nothing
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
    Map an engine tool call to the common tool name and argument keys.

    Requires:
        - arguments is a dict of the call's arguments using engine keys.

    Ensures:
        - Returns {"tool": common_name, "arguments": mapped_args} when tool_name is in TOOL_NAMES.
        - Missing argument keys map to None.
        - Shell calls default cwd to workspace when the call omits it.
        - Unknown tool names return {"tool": "other", "arguments": {"name": tool_name, "args": arguments}}.

    Raises:
        - nothing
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
    """
    Check whether a model name from `source` is the engine's own report.

    Ensures:
        - Returns True only when `source` carries the engine's own report, never the opening frame.

    Raises:
        - ValueError when `engine` or `source` is outside `reported_model`'s tables.
    """
    return reported_model.is_report( engine, source )
