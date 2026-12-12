"""
What the tool gate does after it has decided, for the effects its route makes.

Two effects. A refusal under `unknown_builtin_tool` writes one `gate.unknown_tool` and one notice, once for each engine version, tool and action. That "once" is kept in the vetted-versions file, so a restart changes nothing.
A refusal under the contract starts one waiting re-spin, so the persona is restarted when its turn ends.
Nothing here awaits between reading the vetted-versions file and writing it, so two calls on one event loop cannot post two notices.
"""
import json
import os

from uhw_kernel import builtin_tools
from uhw_kernel.launch import write_launch_files

VETTED_ENGINES_PATH = os.path.join( ".lupin", "kernel", "engines", "vetted-engines.json" )
UNKNOWN_TOOL_RECORD = "gate.unknown_tool"
UPGRADE_TRIGGER     = "upgrade"
UNKNOWN_TOOL_RULE   = builtin_tools.UNKNOWN_TOOL_RULE
CONTRACT_RULE       = "contract"
CARD_PRIORITY, CARD_TYPE = "low", "info"


def find_vetted_engines_path( home ):
    """
    Return the path of the vetted-versions file under a home folder.

    Ensures:
        - The path is `<home>/.lupin/kernel/engines/vetted-engines.json`.

    Raises:
        - nothing
    """
    return os.path.join( home, VETTED_ENGINES_PATH )


def read_vetted_engines( path ):
    """
    Read the vetted-versions file as a dict of engine to version to entry.

    Requires:
        - path is a file path; the file may be absent.

    Ensures:
        - Returns an empty dict for an absent file.

    Raises:
        - ValueError when the file holds something that is not a JSON object, so a damaged file is never overwritten.
    """
    if not os.path.exists( path ): return {}
    with open( path, encoding="utf-8" ) as handle:
        try: data = json.load( handle )
        except json.JSONDecodeError as error: raise ValueError( f"{path}: not JSON ({error})" ) from error
    if not isinstance( data, dict ): raise ValueError( f"{path}: not a JSON object" )
    return data


def mark_unknown_tool_seen( path, engine, engine_version, tool, action="" ):
    """
    Remember an unknown tool or action on an engine version, and say if it is the first.

    Requires:
        - path is the vetted-versions file's path; action is "" for a whole tool.

    Ensures:
        - Returns True on the first call for the four values, after the file is written whole through `write_launch_files`.
        - Returns False on every later call, and writes nothing.
        - The file is created with the one key if it is absent; other entries are kept.
        - Nothing is awaited between the read and the write.

    Raises:
        - ValueError when the existing file is not a JSON object.
    """
    data  = read_vetted_engines( path )
    entry = data.setdefault( engine, {} ).setdefault( engine_version, {} )
    if not builtin_tools.note_unknown( entry, tool, action ): return False
    write_launch_files( { path: json.dumps( data, indent=2, sort_keys=True ) + "\n" } )
    return True


def build_unknown_tool_card( engine, engine_version, tool, action ):
    """
    Build the notice for the first refusal of an unknown tool or action.

    Ensures:
        - Returns { message, priority, type } with type `info` and priority `low`.

    Raises:
        - nothing
    """
    what = f"the action {action} of {tool}" if action else f"the tool {tool}"
    return { "message": f"A persona met {what} on {engine} {engine_version}; the gate refused it and will not say so again.", "priority": CARD_PRIORITY, "type": CARD_TYPE }


def build_settle_gate( vetted_path, write_kernel_record, post_card, begin_respin ):
    """
    Build the function the route awaits after each decision and before its reply.

    Requires:
        - vetted_path is the vetted-versions file's path.
        - write_kernel_record( name, fields ) writes to the kernel's log; post_card( card, persona_id=... ) is `CardPoster.post_card`.
        - begin_respin is `PersonaHost.begin_respin`.

    Ensures:
        - The function takes ( row, call, decision, engine_version ).
        - A decision under `unknown_builtin_tool` marks "once" and writes the file first; on the first time it then writes `gate.unknown_tool` and posts one notice.
        - A decision under the contract starts one waiting re-spin with trigger `upgrade`, and none for the same persona until a call of its is no longer refused so.
        - Any other decision does nothing.

    Raises:
        - nothing
    """
    asked = set()

    async def settle_gate( row, call, decision, engine_version ):
        """Make the effects of one decision."""
        if decision.rule != CONTRACT_RULE: asked.discard( row.persona_id )
        if decision.rule == CONTRACT_RULE and row.persona_id not in asked:
            asked.add( row.persona_id )
            await begin_respin( row, UPGRADE_TRIGGER, wait_for_turn_end=True )
        if decision.rule != UNKNOWN_TOOL_RULE: return
        tool, action = builtin_tools.find_unknown( call[ "engine" ], call[ "engine_tool" ], call[ "engine_arguments" ] )
        if not mark_unknown_tool_seen( vetted_path, call[ "engine" ], engine_version, tool, action ): return
        write_kernel_record( UNKNOWN_TOOL_RECORD, builtin_tools.build_unknown_tool_record( call[ "engine" ], engine_version, tool, action, row.persona_id ) )
        post_card( build_unknown_tool_card( call[ "engine" ], engine_version, tool, action ), persona_id=row.persona_id )
    return settle_gate
