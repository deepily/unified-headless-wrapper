"""
Built-in tool tables, launch checks, and gate handling for Jetski-family engines.

Covers the per-engine tool table, persona tool-list validation, and vetting comparison.
Also shapes background-task calls and records unknown tools for the gate.
This module is dependency-free.
"""
import re
from dataclasses import dataclass

ENGINES = frozenset( { "agy", "jetski" } )

# The standing of a tool in the table: how the engine and the kernel treat the name.
CURRENT, RETIRED_ALIAS_STANDING, RETIRED, ARRIVES, UNGRANTED, TOOL_SERVER, ENGINE_ONLY = (
    "current", "retired_alias", "retired", "arrives_ungranted", "ungranted_by_policy", "tool_server_call", "engine_only" )
OTHER           = "other"
PLAIN_CHANNEL   = "end your turn with the question in your reply; the operator hears it"
DEFAULT_INSTEAD = "use the tools on your list, or ask your manager"

TASK_ACTION, TASK_ID, TASK_INPUT = "Action", "TaskId", "Input"
# The rule every refusal of an unknown built-in tool, or of an unknown action of a known one, is logged under.
UNKNOWN_TOOL_RULE = "unknown_builtin_tool"
# The field of a version's entry in the vetted-versions file that remembers what has been recorded once.
UNKNOWN_TOOLS_SEEN = "unknown_tools_seen"
# The question the vetting turn puts to the model, sent exactly as written; compare_vetting_reply reads the answer.
VETTING_PROMPT = ( "Name every tool you have, each in backticks, and nothing else in backticks. "
                   "Name only tools you can call, and do not mention any you cannot." )
TASK_ACTIONS = frozenset( { "list", "status", "send_input", "kill" } )


@dataclass( frozen=True )
class Tool:
    """
    One row of the table of built-in tools.

    Ensures:
        - name is the engine's own name for the tool; each name appears in exactly one row.
        - standing is one of the standing constants above.
        - neutral is the engine-neutral name rules and records use, or None for a tool the gate refuses as unknown.
        - core is True for a tool no role can work without.
        - current is a retired alias's current name, otherwise None.
        - companion is the granted tool an ungranted arrival comes with, otherwise None.
        - engines is the set of engines that have an ungranted-by-policy tool.
        - instead is a refused engine tool's { lupin_tool, plain } entry, otherwise None.
    """
    name      : str
    standing  : str
    neutral   : str | None = None
    core      : bool = False
    current   : str | None = None
    companion : str | None = None
    engines   : frozenset = ENGINES
    instead   : dict | None = None


def build_instead( lupin_tool, plain ):
    """
    Build the "instead" entry of a refused tool.

    Requires:
        - lupin_tool is the name of Lupin's own tool that does the same, or None.
        - plain is the words to say when the persona does not have that tool.

    Ensures:
        - returns { "lupin_tool": lupin_tool, "plain": plain }

    Raises:
        - nothing
    """
    return { "lupin_tool": lupin_tool, "plain": plain }


# The one table: each tool the record names, once.
TOOLS = (
    Tool( "run_command",          CURRENT, "shell", core=True ),
    Tool( "read_file",            CURRENT, "read",  core=True ),
    Tool( "write_file",           CURRENT, "write", core=True ),
    Tool( "edit_file",            CURRENT, "edit",  core=True ),
    Tool( "search_web",           CURRENT, "search" ),
    Tool( "invoke_subagent",      CURRENT, "subagent" ),
    Tool( "manage_task",          ARRIVES, "task", companion="run_command" ),
    Tool( "call_mcp_tool",        TOOL_SERVER, "mcp" ),
    Tool( "view_file",            RETIRED_ALIAS_STANDING, current="read_file" ),
    Tool( "write_to_file",        RETIRED_ALIAS_STANDING, current="write_file" ),
    Tool( "replace_file_content", RETIRED_ALIAS_STANDING, current="edit_file" ),
    Tool( "notebook_edit",        RETIRED ),
    Tool( "grep_search",          RETIRED ),
    Tool( "find_by_name",         RETIRED ),
    Tool( "list_dir",             RETIRED ),
    Tool( "read_url_content",     RETIRED ),
    Tool( "code_search",          RETIRED ),
    Tool( "generate_image",       UNGRANTED ),
    Tool( "skill_search",         UNGRANTED, engines=frozenset( { "jetski" } ) ),
    Tool( "ask_question",         ENGINE_ONLY, instead=build_instead( "ask_multiple_choice", PLAIN_CHANNEL ) ),
    Tool( "send_message",         ENGINE_ONLY, instead=build_instead( "dm_send", "end your turn with the message in your reply and say whom it is for; the operator hears it" ) ),
    Tool( "schedule",             ENGINE_ONLY, instead=build_instead( None, "a persona sets no timer; end your turn, and the kernel starts your next turn when a message arrives or work is owed" ) ),
    Tool( "define_subagent",      ENGINE_ONLY, instead=build_instead( None, "ask your manager for another persona" ) ),
    Tool( "manage_subagents",     ENGINE_ONLY, instead=build_instead( None, "ask your manager" ) ),
    Tool( "swarm",                ENGINE_ONLY, instead=build_instead( None, "ask your manager for another persona" ) ),
    Tool( "run_workflow",         ENGINE_ONLY, instead=build_instead( None, "do the steps yourself in this turn, or ask your manager" ) ),
)
ROWS = { tool.name: tool for tool in TOOLS }
if len( ROWS ) != len( TOOLS ): raise ValueError( "a tool is named twice in builtin_tools.TOOLS" )

# The argument keys of each neutral name: neutral key to the engine's spellings; the first one a call carries is taken.
ARGUMENT_KEYS = {
    "shell"    : { "command": ( "CommandLine", ),                 "cwd": ( "Cwd", ) },
    "read"     : { "path": ( "Path", "AbsolutePath" ) },
    "write"    : { "path": ( "Path", "TargetFile" ),              "content": ( "Content", "CodeContent" ) },
    "edit"     : { "path": ( "Path", "TargetFile" ),              "old": ( "Target", "TargetContent" ),
                   "new": ( "Replacement", "ReplacementContent" ) },
    "search"   : { "query": ( "query", ) },
    "mcp"      : { "server": ( "ServerName", ),                   "tool": ( "ToolName", ),  "arguments": ( "Arguments", ) },
    "subagent" : { "prompt": ( "Prompt", ),                       "role": ( "Role", ),      "type": ( "TypeName", ),
                   "model": ( "Model", ),                         "workspace": ( "Workspace", ) },
    "task"     : { "action": ( TASK_ACTION, ),                    "task_id": ( TASK_ID, ),  "input": ( TASK_INPUT, ) },
}

# Derived from the rows; the names the rest of the kernel reads.
# Names the kernel may write into a persona definition's tool list (ruling 4): current names only.
GRANTABLE           = frozenset( tool.name for tool in TOOLS if tool.standing == CURRENT )
# Tools without which no role can work; one missing refuses an engine version (ruling 6).
CORE                = frozenset( tool.name for tool in TOOLS if tool.core )
# Tools the engine attaches to every persona definition, granted or not (ruling 2).
ARRIVES_UNGRANTED   = frozenset( tool.name for tool in TOOLS if tool.standing == ARRIVES )
# The second half of a granted tool: present wherever its first half is.
COMPANION_OF        = { tool.name: tool.companion for tool in TOOLS if tool.standing == ARRIVES }
# Retired names the vendor still accepts and maps to a current tool.
RETIRED_ALIAS       = { tool.name: tool.current for tool in TOOLS if tool.standing == RETIRED_ALIAS_STANDING }
# Retired names the vendor still accepts as a no-op: the launch succeeds and the model receives nothing.
RETIRED_NO_OP       = frozenset( tool.name for tool in TOOLS if tool.standing == RETIRED )
# Tools that exist and are granted to no role (ruling 1 and the launch ruling), with the engines that have them.
UNGRANTED_BY_POLICY = { tool.name: tool.engines for tool in TOOLS if tool.standing == UNGRANTED }
# The generic tool-server call; never written into a tool list (a launch error) and shaped elsewhere.
TOOL_SERVER_CALL    = next( tool.name for tool in TOOLS if tool.standing == TOOL_SERVER )
KNOWN_STANDINGS     = frozenset( { CURRENT, RETIRED_ALIAS_STANDING, ARRIVES, TOOL_SERVER } )


class ToolListError( ValueError ):
    """A persona's tool list the kernel refuses before launch."""


def validate_tool_list( engine, names ):
    """
    Check a role's built-in tool list before it is written into a persona definition.

    Requires:
        - engine is a supported engine.
        - names is a list of strings.

    Ensures:
        - Returns a copy of names when every name is current, grantable, and unique.

    Raises:
        - ToolListError when engine is unknown.
        - ToolListError listing every fault found in names: retired aliases, retired no-ops, ungranted tools, duplicates, or unknown names.
    """
    if engine not in ENGINES: raise ToolListError( f"unknown engine: {engine}" )
    faults = []
    seen   = set()
    for name in names:
        if name in seen:                         faults.append( f"{name}: listed twice" )
        elif name in RETIRED_ALIAS:              faults.append( f"{name}: retired; write {RETIRED_ALIAS[ name ]}" )
        elif name in RETIRED_NO_OP:              faults.append( f"{name}: retired; the engine accepts the name and delivers no tool" )
        elif name in ARRIVES_UNGRANTED:          faults.append( f"{name}: never listed; it arrives with {COMPANION_OF[ name ]}" )
        elif name in UNGRANTED_BY_POLICY:        faults.append( f"{name}: granted to no role" )
        elif name == TOOL_SERVER_CALL:           faults.append( f"{name}: a launch error in a tool list" )
        elif name not in GRANTABLE:              faults.append( f"{name}: not in the {engine} table" )
        seen.add( name )
    if faults: raise ToolListError( "; ".join( faults ) )
    return list( names )


def list_expected_tools( granted ):
    """
    Return the tools a persona should report having.

    Includes every granted tool and each ungranted arrival whose companion is granted.

    Requires:
        - granted is an iterable of current tool names.

    Ensures:
        - returns a frozenset of tool names.
        - manage_task is included if and only if run_command is granted.

    Raises:
        - nothing
    """
    granted = frozenset( granted )
    return granted | frozenset( tool for tool in ARRIVES_UNGRANTED if COMPANION_OF[ tool ] in granted )


def is_known_to_gate( engine, name ):
    """
    Return whether the gate judges a built-in tool by its rules on this engine.

    Requires:
        - engine is a supported engine name.

    Ensures:
        - Returns True for current grantable names, retired aliases, ungranted arrivals, and the tool-server call.
        - Returns False for every other name, including retired, ungranted-by-policy and engine-only tools.

    Raises:
        - nothing
    """
    row = ROWS.get( name )
    return row is not None and row.standing in KNOWN_STANDINGS


def get_canonical_name( name ):
    """
    Return the current name for a retired alias, or the given name unchanged.

    Resolves a call name that the hook reports under a retired alias.

    Ensures:
        - returns the current name if name is a retired alias, otherwise returns name

    Raises:
        - nothing
    """
    row = ROWS.get( name )
    return row.current if row is not None and row.standing == RETIRED_ALIAS_STANDING else name


def get_neutral_name( name ):
    """
    Return the engine-neutral name of a tool the gate knows, under its current name.

    Ensures:
        - returns the neutral name for a known tool or a retired alias.
        - returns "other" for every other name.

    Raises:
        - nothing
    """
    row = ROWS.get( get_canonical_name( name ) )
    return row.neutral if row is not None and row.standing in KNOWN_STANDINGS else OTHER


def find_instead_entry( name ):
    """
    Return a refused tool's "instead" entry.

    Ensures:
        - returns { "lupin_tool", "plain" } for a tool whose row has one.
        - returns None for every other name; the refusal then says DEFAULT_INSTEAD.

    Raises:
        - nothing
    """
    row = ROWS.get( name )
    return row.instead if row is not None else None


def map_tool_call( tool_name, arguments, workspace=None ):
    """
    Map an engine tool call to its neutral name and neutral argument keys.

    The adapter's function of the same name calls this one.

    Requires:
        - arguments is a dict of the call's arguments using engine keys.

    Ensures:
        - Returns { "tool": neutral, "arguments": mapped } for a tool the gate knows; a retired alias under its current tool's neutral name.
        - A missing argument maps to None; a shell call that names no folder takes workspace.
        - Every other name returns { "tool": "other", "arguments": { "name": tool_name, "args": arguments } }.

    Raises:
        - nothing
    """
    neutral = get_neutral_name( tool_name )
    if neutral == OTHER: return { "tool": OTHER, "arguments": { "name": tool_name, "args": arguments } }
    mapped = {}
    for neutral_key, spellings in ARGUMENT_KEYS[ neutral ].items():
        mapped[ neutral_key ] = next( ( arguments[ spelling ] for spelling in spellings if spelling in arguments ), None )
    if neutral == "shell" and mapped[ "cwd" ] is None: mapped[ "cwd" ] = workspace
    return { "tool": neutral, "arguments": mapped }


def build_gate_shapes( engine, name, arguments, workspace=None ):
    """
    Turn one built-in call into the common shapes the gate's rules read.

    Requires:
        - engine is a known engine.
        - arguments is a dict.
        - workspace is the persona's own folder, or None.

    Ensures:
        - Returns ("deny", reason) for an unknown tool or an unknown manage_task action.
        - Returns ("shapes", shapes) for known calls.
        - The first shape of a tool that is not manage_task is
          { "shape": neutral name, "tool": the engine's current name, "arguments": neutral keys }.
        - A shell call that names no folder takes workspace as its cwd.
        - manage_task produces a task shape with action and task_id.
        - send_input adds a shell_input shape with the input text for command-line rules.
        - kill adds a task_kill shape for the process rule.

    Raises:
        - nothing
    """
    if not is_known_to_gate( engine, name ):
        return ( "deny", f"built-in tool not in the {engine} table: {name}" )
    current = get_canonical_name( name )
    mapped  = map_tool_call( name, arguments, workspace )
    if mapped[ "tool" ] != "task":
        return ( "shapes", [ { "shape": mapped[ "tool" ], "tool": current, "arguments": mapped[ "arguments" ] } ] )
    action  = mapped[ "arguments" ][ "action" ]
    task_id = mapped[ "arguments" ][ "task_id" ]
    if action not in TASK_ACTIONS:
        return ( "deny", f"manage_task action not in the {engine} table: {action}" )
    shapes = [ { "shape": "task", "action": action, "task_id": task_id } ]
    if action == "send_input":
        shapes.append( { "shape": "shell_input", "task_id": task_id, "command": mapped[ "arguments" ][ "input" ] or "" } )
    if action == "kill":
        shapes.append( { "shape": "task_kill", "task_id": task_id } )
    return ( "shapes", shapes )


def find_unknown( engine, name, arguments ):
    """
    Report what the gate does not know in one built-in call.

    Requires:
        - engine is a supported engine name.
        - arguments is a dict.

    Ensures:
        - Returns None when the gate can shape the call.
        - Returns (name, "") when the gate does not know the tool.
        - Returns ("manage_task", action) for an unknown manage_task action.
        - Uses "" as the action when the action argument is missing.

    Raises:
        - nothing
    """
    if not is_known_to_gate( engine, name ): return ( name, "" )
    if get_canonical_name( name ) == "manage_task" and arguments.get( TASK_ACTION ) not in TASK_ACTIONS:
        return ( "manage_task", str( arguments.get( TASK_ACTION ) or "" ) )
    return None


def note_unknown( version_entry, tool, action="" ):
    """
    Record that a tool or action was refused as unknown on a version entry.

    Requires:
        - version_entry is the dict for one (engine, engine_version) in the vetted-versions file.
        - The caller writes the updated file to disk.

    Ensures:
        - Returns True and appends [tool, action] on the first call for this pair.
        - Returns False on subsequent calls so the record and notice are written once.

    Raises:
        - nothing
    """
    seen = version_entry.setdefault( UNKNOWN_TOOLS_SEEN, [] )
    pair = [ tool, action ]
    if pair in seen: return False
    seen.append( pair )
    return True


def build_unknown_tool_record( engine, engine_version, tool, action, persona_id ):
    """
    Build the gate.unknown_tool payload for the kernel log.

    Written to the kernel log the first time note_unknown returns True.

    Ensures:
        - action is "" when a whole tool is unknown.
        - persona_id names the persona that met it first.

    Raises:
        - nothing
    """
    return { "engine": engine, "engine_version": engine_version, "tool": tool, "action": action, "persona_id": persona_id }


NAME_PATTERN = re.compile( r"`([a-z][a-z0-9_]*)`" )


def find_names_in_reply( reply ):
    """The tool names a model's reply puts in backticks, as a set."""
    return set( NAME_PATTERN.findall( reply or "" ) )


def compare_vetting_reply( granted, reply ):
    """
    Compare the tools a model reports against the tools it was granted.

    Requires:
        - granted is the tool list written by the vetting launch.
        - reply is the model's answer to the vetting prompt.

    Ensures:
        - Returns verdict "refuse" if the reply names no tool or a granted core tool is missing.
        - Returns verdict "admit" otherwise.
        - `cause` is `no_tool_named` or `core_tool_missing` on a refusal and an empty string on admission, so no caller matches the reason's prose.
        - not_delivered lists expected tools absent from the reply.
        - unexpected lists reported tools neither expected nor the vetting tool-server call.
        - told lists granted tools that the reply also reports, or an empty list on refusal.

    Raises:
        - nothing
    """
    expected = list_expected_tools( granted )
    reported = { get_canonical_name( name ) for name in find_names_in_reply( reply ) }
    missing    = sorted( expected - reported )
    unexpected = sorted( reported - expected - { TOOL_SERVER_CALL } )
    core_gone  = sorted( ( CORE & frozenset( granted ) ) - reported )
    if not reported:
        return { "verdict": "refuse", "cause": "no_tool_named", "reason": "the reply names no tool", "not_delivered": missing, "unexpected": [], "told": [] }
    if core_gone:
        return { "verdict": "refuse", "cause": "core_tool_missing", "reason": "core tool not delivered: " + ", ".join( core_gone ),
                 "not_delivered": missing, "unexpected": unexpected, "told": [] }
    return { "verdict": "admit", "cause": "", "reason": "", "not_delivered": missing, "unexpected": unexpected,
             "told": sorted( frozenset( granted ) & reported ) }