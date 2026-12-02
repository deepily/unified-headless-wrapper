"""Built-in tools of the Jetski-family engines: the per-engine table, the launch check, the gate's
handling of the background-task tool and of an unknown tool, and the vetting comparison (D74, T14).

Dependency-free. Measured on AGY 1.5.9 and Jetski 2026.11.13 (capture C17, 2026-11-16).
The argument names of the background-task tool were read from a hook payload on both engines
(Tools-6, 2026-11-16). As confirmed on 2026-11-18 (row 54 of "Outstanding actions").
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

    Requires: engine in ENGINES; names is a list of strings
    Ensures: returns the list unchanged when every name is a current, grantable name, once
    Raises: ToolListError naming every fault: a retired name with its current name, a retired
            no-op, a tool that is never granted, a duplicate, an unknown name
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
    The tools a persona should report having: those granted, and each ungranted arrival whose first half is granted.

    Requires: granted is an iterable of current names
    Ensures: returns a frozenset; manage_task is in it exactly when run_command is granted
    """
    granted = frozenset( granted )
    return granted | frozenset( tool for tool in ARRIVES_UNGRANTED if COMPANION_OF[ tool ] in granted )


def is_known_to_gate( engine, name ):
    """
    Whether the gate has a shape for a built-in tool name on this engine (ruling 5).

    Requires: engine in ENGINES
    Ensures: True for current grantable names, their retired aliases, the ungranted arrivals and the tool-server call
    """
    return name in GRANTABLE or name in RETIRED_ALIAS or name in ARRIVES_UNGRANTED or name == TOOL_SERVER_CALL


def get_canonical_name( name ):
    """The current name for a call the hook reports under a retired alias; any other name unchanged."""
    return RETIRED_ALIAS.get( name, name )


def build_gate_shapes( engine, name, arguments ):
    """
    Turn one built-in call into the common shapes the gate's rules read.

    Requires: engine in ENGINES; arguments is a dict
    Ensures: returns ( "deny", reason ) for a tool the gate does not know (ruling 5)
    Ensures: returns ( "shapes", [ ... ] ) otherwise; for the background-task tool the list holds
             task{action, task_id} and, for send_input, shell_input{task_id, command} whose command
             is the text sent, to be judged by the command-line rules (ruling 3); a kill carries
             task_kill{task_id} for the process rule (ruling 2)
    Ensures: an action outside the four known ones is denied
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
    What, if anything, the gate does not know in one built-in call.

    Requires: engine in ENGINES; arguments is a dict
    Ensures: returns None when the gate can shape the call
    Ensures: returns ( tool, "" ) for a tool the gate does not know
    Ensures: returns ( "manage_task", action ) for an action outside the known ones; a missing action is ""
    """
    if not is_known_to_gate( engine, name ): return ( name, "" )
    if get_canonical_name( name ) == "manage_task" and arguments.get( TASK_ACTION ) not in TASK_ACTIONS:
        return ( "manage_task", str( arguments.get( TASK_ACTION ) or "" ) )
    return None


def note_unknown( version_entry, tool, action="" ):
    """
    Remember, on an engine version's entry in the vetted-versions file, that a tool or an action was refused as unknown.

    Requires: version_entry is the dict held for one ( engine, engine_version ); the caller writes the file
    Ensures: returns True the first time this ( tool, action ) is noted on the entry, and records it there
    Ensures: returns False every later time, so the record and the notice are written once and survive a restart
    """
    seen = version_entry.setdefault( UNKNOWN_TOOLS_SEEN, [] )
    pair = [ tool, action ]
    if pair in seen: return False
    seen.append( pair )
    return True


def build_unknown_tool_record( engine, engine_version, tool, action, persona_id ):
    """
    The payload of gate.unknown_tool, written to the kernel's log the first time note_unknown returns True.

    Ensures: action is "" when a whole tool is unknown; persona_id names the persona that met it first
    """
    return { "engine": engine, "engine_version": engine_version, "tool": tool, "action": action, "persona_id": persona_id }


NAME_PATTERN = re.compile( r"`([a-z][a-z0-9_]*)`" )


def find_names_in_reply( reply ):
    """The tool names a model's reply puts in backticks, as a set."""
    return set( NAME_PATTERN.findall( reply or "" ) )


def compare_vetting_reply( granted, reply ):
    """
    Compare the tools a model says it has with the tools it was given (ruling 6).

    Requires: granted is the tool list the vetting launch wrote; reply is the model's answer to VETTING_PROMPT
    Ensures: verdict "refuse" when a core tool that was granted is missing, or the reply names no tool at all
    Ensures: verdict "admit" otherwise, with not_delivered (granted, absent), unexpected (present,
             neither granted nor a known ungranted arrival) and told (what the persona is told it has)
    Ensures: the tool-server call, which the vetting run itself uses, is never in unexpected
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