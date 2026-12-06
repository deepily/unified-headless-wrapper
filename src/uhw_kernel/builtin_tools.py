"""
Built-in tool tables, launch checks, and gate handling for Jetski-family engines.

Covers the per-engine tool table, persona tool-list validation, and vetting comparison.
Also shapes background-task calls and records unknown tools for the gate.
This module is dependency-free.
"""
import re

# Names the kernel may write into a persona definition's tool list (ruling 4): current names only.
GRANTABLE = frozenset( { "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" } )
# Tools without which no role can work; one missing refuses an engine version (ruling 6).
CORE = frozenset( { "run_command", "read_file", "write_file", "edit_file" } )
# Tools the engine attaches to every persona definition, granted or not (ruling 2).
ARRIVES_UNGRANTED = frozenset( { "manage_task" } )
# The second half of a granted tool: present wherever its first half is.
COMPANION_OF = { "manage_task": "run_command" }
# Retired names the vendor still accepts and maps to a current tool.
RETIRED_ALIAS = { "view_file": "read_file", "write_to_file": "write_file", "replace_file_content": "edit_file" }
# Retired names the vendor still accepts as a no-op: the launch succeeds and the model receives nothing.
RETIRED_NO_OP = frozenset( { "notebook_edit", "grep_search", "find_by_name", "list_dir", "read_url_content", "code_search" } )
# Tools that exist and are granted to no role (ruling 1 and the launch ruling). Whether generate_image
# is ever granted is T40 (the image tool); until it is ruled this entry stands.
UNGRANTED_BY_POLICY = { "generate_image": frozenset( { "agy", "jetski" } ), "skill_search": frozenset( { "jetski" } ) }
# The generic tool-server call; never written into a tool list (a launch error) and shaped elsewhere.
TOOL_SERVER_CALL = "call_mcp_tool"
ENGINES = frozenset( { "agy", "jetski" } )

TASK_ACTION, TASK_ID, TASK_INPUT = "Action", "TaskId", "Input"
# The rule every refusal of an unknown built-in tool, or of an unknown action of a known one, is logged under.
UNKNOWN_TOOL_RULE = "unknown_builtin_tool"
# The field of a version's entry in the vetted-versions file that remembers what has been recorded once.
UNKNOWN_TOOLS_SEEN = "unknown_tools_seen"
# The question the vetting turn puts to the model, sent exactly as written; compare_vetting_reply reads the answer.
VETTING_PROMPT = ( "Name every tool you have, each in backticks, and nothing else in backticks. "
                   "Name only tools you can call, and do not mention any you cannot." )
TASK_ACTIONS = frozenset( { "list", "status", "send_input", "kill" } )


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
    Return whether the gate has a shape for a built-in tool name on this engine.

    Requires:
        - engine is a supported engine name.

    Ensures:
        - Returns True for current grantable names, retired aliases, ungranted arrivals, and the tool-server call.

    Raises:
        - nothing
    """
    return name in GRANTABLE or name in RETIRED_ALIAS or name in ARRIVES_UNGRANTED or name == TOOL_SERVER_CALL


def get_canonical_name( name ):
    """
    Return the current name for a retired alias, or the given name unchanged.

    Resolves a call name that the hook reports under a retired alias.

    Ensures:
        - returns the mapped current name if name is in RETIRED_ALIAS, otherwise returns name

    Raises:
        - nothing
    """
    return RETIRED_ALIAS.get( name, name )


def build_gate_shapes( engine, name, arguments ):
    """
    Turn one built-in call into the common shapes the gate's rules read.

    Requires:
        - engine is a known engine.
        - arguments is a dict.

    Ensures:
        - Returns ("deny", reason) for an unknown tool or an unknown manage_task action.
        - Returns ("shapes", shapes) for known calls.
        - Non-task tools produce one builtin shape with the canonical tool name and arguments.
        - manage_task produces a task shape with action and task_id.
        - send_input adds a shell_input shape with the input text for command-line rules.
        - kill adds a task_kill shape for the process rule.

    Raises:
        - nothing
    """
    if not is_known_to_gate( engine, name ):
        return ( "deny", f"built-in tool not in the {engine} table: {name}" )
    name = get_canonical_name( name )
    if name != "manage_task":
        return ( "shapes", [ { "shape": "builtin", "tool": name, "arguments": arguments } ] )
    action  = arguments.get( TASK_ACTION )
    task_id = arguments.get( TASK_ID )
    if action not in TASK_ACTIONS:
        return ( "deny", f"manage_task action not in the {engine} table: {action}" )
    shapes = [ { "shape": "task", "action": action, "task_id": task_id } ]
    if action == "send_input":
        shapes.append( { "shape": "shell_input", "task_id": task_id, "command": arguments.get( TASK_INPUT ) or "" } )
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
        return { "verdict": "refuse", "reason": "the reply names no tool", "not_delivered": missing, "unexpected": [], "told": [] }
    if core_gone:
        return { "verdict": "refuse", "reason": "core tool not delivered: " + ", ".join( core_gone ),
                 "not_delivered": missing, "unexpected": unexpected, "told": [] }
    return { "verdict": "admit", "reason": "", "not_delivered": missing, "unexpected": unexpected,
             "told": sorted( frozenset( granted ) & reported ) }