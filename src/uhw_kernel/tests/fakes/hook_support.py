"""
Build a hook's payload and read its verdict as the engine does.

Standard library only: the scripted engine runs as a script of its own and imports this file from its own folder. Probe 1 measured the payload's keys. Probes 2, 3 and 5 measured how the engine reads what a hook prints. Each lives here once, so a key the engine renames, or a verdict it reads differently, is changed in one place.
"""
import json

PRE_TOOL_EVENT = "PreToolUse"


def build_hook_payload( tool, args, conversation_id="c-1", root_conversation_id=None, model="fable-5.2-high", parent_conversation_id=None, step=1, call_id=None ):
    """
    Build the payload the engine sends a PreToolUse hook.

    The payload has the eleven keys probe 1 measured.

    Requires:
        - tool is the engine's name for the tool; args is the dict of its arguments
        - conversation_id and root_conversation_id are the ids of the call's conversation and of its root (the root defaults to the conversation); model is the model's name
        - parent_conversation_id is given only for a call from a Jetski subagent; step is the step index; call_id names the call (default `toolu_` and the conversation id)

    Ensures:
        - returns a JSON-serialisable dict of `artifactDirectoryPath`, `conversationId`, `cwd`, `hookEventName`, `lastUserInput`, `modelName`, `rootConversationId`, `stepIdx`, `toolCall`, `transcriptPath` and `workspacePaths`
        - `toolCall` holds `args`, a non-empty `id` and `name`
        - `parentConversationId` is added only when `parent_conversation_id` is given

    Raises:
        - nothing
    """
    payload = { "artifactDirectoryPath": "/tmp/artifacts", "conversationId": conversation_id, "cwd": "/workspace", "hookEventName": PRE_TOOL_EVENT,
                "lastUserInput": "go", "modelName": model, "rootConversationId": root_conversation_id or conversation_id, "stepIdx": step,
                "toolCall": { "args": args, "id": call_id or f"toolu_{conversation_id}", "name": tool }, "transcriptPath": "/tmp/transcript.jsonl",
                "workspacePaths": [ "/workspace" ] }
    if parent_conversation_id is not None: payload[ "parentConversationId" ] = parent_conversation_id
    return payload


def read_hook_verdict( exit_code, standard_output, timed_out ):
    """
    Read what a hook did as the engine does, and give whether the tool runs and why not.

    Requires:
        - exit_code is the hook's exit status; standard_output is its output as text; timed_out is True when it ran past its limit

    Ensures:
        - returns ( allow, reason )
        - a hook past its limit, a non-zero exit, or output that is not a JSON object (nothing at all included) lets the tool run
        - `{}` refuses with an empty reason
        - `allow_tool: false`, `decision: deny` or either pair together refuses, with the reason (`deny_reason` or `reason`) word for word
        - `allow_tool: true` and `decision: allow` allow

    Raises:
        - nothing
    """
    if timed_out or exit_code != 0: return True, ""
    text = standard_output.strip()
    if not text: return True, ""
    try: printed = json.loads( text )
    except ValueError: return True, ""
    if not isinstance( printed, dict ): return True, ""
    if printed.get( "allow_tool" ) is False or printed.get( "decision" ) == "deny": return False, printed.get( "deny_reason" ) or printed.get( "reason" ) or ""
    if printed.get( "allow_tool" ) is True or printed.get( "decision" ) == "allow": return True, ""
    return False, ""
