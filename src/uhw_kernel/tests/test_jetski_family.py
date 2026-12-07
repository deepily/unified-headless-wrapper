"""
Tests for the jetski family engine adapter.

Covers launch line building, snap binary checks, and frame parsing for agy and jetski. Also verifies tool call mapping, model report rules, and metadata extraction helpers.
"""
import pytest

from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.events import EngineEvent


def parse_all( frame ):
    """
    Collect all parsed items from adapter.parse_frame into a list.

    Ensures:
        - Returns a list containing all items yielded by adapter.parse_frame(frame).

    Raises:
        - nothing
    """
    return list( adapter.parse_frame( frame ) )


def test_agy_launch_line_has_accept_edits_once_and_no_auto():
    """
    Verify that the agy launch command sets accept-edits mode once and omits auto.

    Ensures:
        - The built launch line starts with agy and ends with --print-timeout 0.
        - The --mode flag appears once with value accept-edits and no auto token.
        - The launch line includes --agent and --dangerously-skip-permissions.

    Raises:
        - AssertionError when any launch-line invariant fails.
    """
    line = adapter.build_launch_line( "agy", "fable-5.2-high", "chief" )
    assert line.count( "--mode" ) == 1 and line[ line.index( "--mode" ) + 1 ] == "accept-edits" and "auto" not in line
    assert line[ -2: ] == [ "--print-timeout", "0" ] and line[ 0 ] == "agy"
    assert "--agent" in line and "--dangerously-skip-permissions" in line


def test_jetski_launch_line_keeps_auto_and_its_flag():
    """
    Verify jetski launch line includes auto mode, devtools flag, and conversation ID.

    Ensures:
        - `--mode` is followed by `auto` in the built launch line.
        - `--use_ls_chrome_devtools_mcp=false` is present and `--conversation abc` is at the end.
        - `--print-timeout` is absent from the built launch line.

    Raises:
        - AssertionError when any launch line assertion fails.
    """
    line = adapter.build_launch_line( "jetski", "m", "r", conversation_id="abc" )
    assert line[ line.index( "--mode" ) + 1 ] == "auto"
    assert "--use_ls_chrome_devtools_mcp=false" in line and line[ -2: ] == [ "--conversation", "abc" ]
    assert "--print-timeout" not in line


def test_launch_line_refuses_unknown_binary_and_mode():
    """
    Verify build_launch_line raises ValueError for unknown binary or mode.

    Ensures:
        - build_launch_line raises ValueError for an unsupported binary name.
        - build_launch_line raises ValueError for an unsupported mode.

    Raises:
        - nothing
    """
    with pytest.raises( ValueError ): adapter.build_launch_line( "claude", "m", "r" )
    with pytest.raises( ValueError ): adapter.build_launch_line( "agy", "m", "r", mode="plan" )


def test_user_frame_and_interrupt():
    """
    Verify user frame structure and that interrupt frames return None.

    Ensures:
        - `adapter.build_user_frame` returns a user event dictionary with role and content.
        - `adapter.build_interrupt_frame` returns None.

    Raises:
        - AssertionError when either adapter frame check fails.
    """
    assert adapter.build_user_frame( "hi" ) == { "event": "user", "message": { "role": "user", "content": "hi" } }
    assert adapter.build_interrupt_frame( 1 ) is None


def test_snap_binary_is_refused( monkeypatch ):
    """
    Verify that snap binaries are detected and refused while other paths pass.

    Requires:
        - monkeypatch is a pytest fixture that stubs adapter.shutil.which.

    Ensures:
        - Snap paths trigger is_snap_binary and raise RuntimeError in refuse_snap_binary.
        - Non-snap paths pass refuse_snap_binary and missing binaries return false from is_snap_binary.

    Raises:
        - nothing
    """
    monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/agy" )
    assert adapter.is_snap_binary( "agy" )
    with pytest.raises( RuntimeError ): adapter.refuse_snap_binary( "agy" )
    monkeypatch.setattr( adapter.shutil, "which", lambda name: "/usr/local/bin/agy" )
    adapter.refuse_snap_binary( "agy" )
    monkeypatch.setattr( adapter.shutil, "which", lambda name: None )
    assert not adapter.is_snap_binary( "agy" )


def test_init_reads_the_conversation_id_and_never_the_model():
    """
    Verify that an init frame yields its conversation ID with empty text.

    Ensures:
        - An init frame produces one event carrying `conversation_id` and empty `text`.

    Raises:
        - AssertionError when the parsed event tuple does not match the expected values.
    """
    frame  = { "event": "init", "conversation_id": "c1", "init": { "model": "echoed" } }
    events = parse_all( frame )
    assert [ ( e.kind, e.conversation_id, e.text ) for e in events ] == [ ( "init", "c1", "" ) ]


def test_text_tool_start_and_tool_end():
    """
    Verify that step_update events parse into text, tool_start, and tool_end items.

    Ensures:
        - `parse_all` extracts `text_delta` from a `step_update` event.
        - `parse_all` maps active and done tool steps to `tool_start` and `tool_end` events with the tool name.

    Raises:
        - AssertionError when any parsed event differs from the expected kind or text.
    """
    assert parse_all( { "event": "step_update", "step_update": { "text_delta": "hi" } } )[ 0 ].text == "hi"
    active = parse_all( { "event": "step_update", "step_update": { "step_type": "tool", "state": "ACTIVE", "tool_name": "run_command" } } )
    done   = parse_all( { "event": "step_update", "step_update": { "step_type": "tool", "state": "DONE", "tool_name": "run_command" } } )
    assert [ ( e.kind, e.text ) for e in active + done ] == [ ( "tool_start", "run_command" ), ( "tool_end", "run_command" ) ]


def test_usage_comes_only_from_the_agent_response_done_step():
    """
    Verify that usage events are emitted only for completed agent_response steps.

    Ensures:
        - `parse_all` returns a `usage` event with raw usage data for a done `agent_response` step.
        - `parse_all` returns no events for an active `agent_response` step with usage data.
        - `parse_all` returns only a `tool_end` event for a done `tool` step with usage data.

    Raises:
        - `AssertionError` when any assertion fails.
    """
    usage = { "input_tokens": 5, "cache_read_tokens": 7 }
    done  = { "event": "step_update", "step_update": { "step_type": "agent_response", "state": "DONE", "usage": usage } }
    assert parse_all( done ) == [ EngineEvent( "usage", raw=usage ) ]
    active = { "event": "step_update", "step_update": { "step_type": "agent_response", "state": "ACTIVE", "usage": usage } }
    other  = { "event": "step_update", "step_update": { "step_type": "tool", "state": "DONE", "usage": usage, "tool_name": "x" } }
    assert parse_all( active ) == [] and [ e.kind for e in parse_all( other ) ] == [ "tool_end" ]


def test_result_frame_never_yields_cumulative_usage():
    """
    Verify that a result frame with usage yields only a single result event.

    Ensures:
        - `parse_all` returns one event with kind `"result"`, status `"success"`, and conversation ID `"c"`.
        - No cumulative usage event is emitted from the frame's usage payload.

    Raises:
        - AssertionError when the parsed events do not match the expected result event.
    """
    frame = { "event": "result", "result": { "status": "SUCCESS", "response": "done", "conversation_id": "c", "usage": { "input_tokens": 9 } } }
    events = parse_all( frame )
    assert [ e.kind for e in events ] == [ "result" ] and events[ 0 ].status == "success" and events[ 0 ].conversation_id == "c"


def test_checkpoint_step_is_compacted():
    """
    Verify that a checkpoint step update parses into a compacted event.

    Ensures:
        - `parse_all` returns a single event with kind `compacted` for a completed checkpoint step update.

    Raises:
        - AssertionError when the parsed event kinds do not equal `["compacted"]`.
    """
    events = parse_all( { "event": "step_update", "step_update": { "step_type": "checkpoint", "state": "DONE" } } )
    assert [ e.kind for e in events ] == [ "compacted" ]


def test_result_statuses_and_empty_conversation_id():
    """
    Verify result event status mapping and empty conversation ID normalization.

    Ensures:
        - An interrupted error maps to status "interrupted" and normalizes an empty conversation ID to None.
        - A generic error maps to status "error" with the error message preserved in text.

    Raises:
        - AssertionError when parsed status, conversation ID, or text differs from expected values.
    """
    interrupted = parse_all( { "event": "result", "result": { "status": "ERROR", "error": "interrupted", "conversation_id": "" } } )[ 0 ]
    failed      = parse_all( { "event": "result", "result": { "status": "ERROR", "error": "boom" } } )[ 0 ]
    assert ( interrupted.status, interrupted.conversation_id ) == ( "interrupted", None )
    assert ( failed.status, failed.text ) == ( "error", "boom" )


def test_unknown_frame_yields_nothing():
    """
    Verify parse_all returns an empty list for unknown or empty frames.

    Ensures:
        - parse_all returns an empty list for an unrecognized event frame.
        - parse_all returns an empty list for an empty frame dictionary.

    Raises:
        - AssertionError when parse_all returns a non-empty list for either input.
    """
    assert parse_all( { "event": "mystery" } ) == [] and parse_all( {} ) == []


def test_tool_tables_cover_both_spellings():
    """
    Verify that adapter.map_tool_call normalizes supported tool calls and arguments.

    Covers shell, file read, write, edit, URL fetch, MCP, and subagent mappings, including workspace fallback and alternate edit spellings.

    Ensures:
        - Each supported tool call maps to its expected canonical tool name and arguments.

    Raises:
        - AssertionError when any mapped tool call differs from the expected output.
    """
    shell = adapter.map_tool_call( "run_command", { "CommandLine": "ls" }, workspace="/w" )
    assert shell == { "tool": "shell", "arguments": { "command": "ls", "cwd": "/w" } }
    assert adapter.map_tool_call( "run_command", { "CommandLine": "ls", "Cwd": "/c" } )[ "arguments" ][ "cwd" ] == "/c"
    assert adapter.map_tool_call( "view_file", { "AbsolutePath": "/a" } ) == { "tool": "read", "arguments": { "path": "/a" } }
    assert adapter.map_tool_call( "write_to_file", { "TargetFile": "/f", "CodeContent": "x" } )[ "arguments" ] == { "path": "/f", "content": "x" }
    edit = adapter.map_tool_call( "replace_file_content", { "TargetFile": "/f", "TargetContent": "a", "ReplacementContent": "b" } )
    assert edit[ "arguments" ] == { "path": "/f", "old": "a", "new": "b" }
    assert adapter.map_tool_call( "edit_file", { "Path": "/f", "Target": "a", "Replacement": "b" } )[ "arguments" ][ "new" ] == "b"
    assert adapter.map_tool_call( "read_url_content", { "Url": "u" } ) == { "tool": "fetch", "arguments": { "url": "u" } }
    mcp = adapter.map_tool_call( "call_mcp_tool", { "ServerName": "s", "ToolName": "t", "Arguments": { "k": 1 } } )
    assert mcp == { "tool": "mcp", "arguments": { "server": "s", "tool": "t", "arguments": { "k": 1 } } }
    sub = adapter.map_tool_call( "invoke_subagent", { "Prompt": "p", "Role": "r", "TypeName": "t" } )
    assert sub[ "arguments" ] == { "prompt": "p", "role": "r", "type": "t", "model": None, "workspace": None }


def test_unlisted_tool_maps_to_other():
    """
    Verify that an unlisted tool call maps to the other tool wrapper.

    Ensures:
        - The adapter wraps an unlisted tool name and arguments under the other tool.

    Raises:
        - AssertionError when the mapped payload does not match the expected dictionary.
    """
    assert adapter.map_tool_call( "search_web", { "q": 1 } ) == { "tool": "other", "arguments": { "name": "search_web", "args": { "q": 1 } } }


def test_report_rule_is_closed_and_refuses_the_opening_frame():
    """
    Verify adapter.is_model_report rejects opening_frame and unknown values.

    Ensures:
        - adapter.is_model_report returns False for "agy" with "opening_frame".
        - adapter.is_model_report returns True for "jetski" with "hook_payload".
        - adapter.is_model_report raises ValueError for "fake" with "hook_payload".

    Raises:
        - AssertionError when an assertion fails.
    """
    assert not adapter.is_model_report( "agy", "opening_frame" )
    assert adapter.is_model_report( "jetski", "hook_payload" )
    with pytest.raises( ValueError ): adapter.is_model_report( "fake", "hook_payload" )


def test_the_family_queues_mid_turn_input_and_names_where_display_text_sits():
    """
    Verify mid-turn input queueing, text path lookup, and call ID extraction.

    Ensures:
        - Adapter rejects mid-turn input.
        - Adapter resolves text paths for text events and returns None for usage.
        - Adapter extracts string step index as call ID for step updates and returns None for init.

    Raises:
        - AssertionError when any adapter check fails.
    """
    assert adapter.ACCEPTS_INPUT_MID_TURN is False
    assert adapter.find_text_path( "text" ) == [ "step_update", "text_delta" ] and adapter.find_text_path( "usage" ) is None
    assert adapter.get_call_id( { "event": "step_update", "step_update": { "step_index": 7 } } ) == "7"
    assert adapter.get_call_id( { "event": "init" } ) is None
