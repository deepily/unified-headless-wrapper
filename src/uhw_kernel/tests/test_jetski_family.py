import pytest

from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.events import EngineEvent


def parse_all( frame ):
    return list( adapter.parse_frame( frame ) )


def test_agy_launch_line_has_accept_edits_once_and_no_auto():
    line = adapter.build_launch_line( "agy", "fable-5.2-high", "chief" )
    assert line.count( "--mode" ) == 1 and line[ line.index( "--mode" ) + 1 ] == "accept-edits" and "auto" not in line
    assert line[ -2: ] == [ "--print-timeout", "0" ] and line[ 0 ] == "agy"
    assert "--agent" in line and "--dangerously-skip-permissions" in line


def test_jetski_launch_line_keeps_auto_and_its_flag():
    line = adapter.build_launch_line( "jetski", "m", "r", conversation_id="abc" )
    assert line[ line.index( "--mode" ) + 1 ] == "auto"
    assert "--use_ls_chrome_devtools_mcp=false" in line and line[ -2: ] == [ "--conversation", "abc" ]
    assert "--print-timeout" not in line


def test_launch_line_refuses_unknown_binary_and_mode():
    with pytest.raises( ValueError ): adapter.build_launch_line( "claude", "m", "r" )
    with pytest.raises( ValueError ): adapter.build_launch_line( "agy", "m", "r", mode="plan" )


def test_user_frame_and_interrupt():
    assert adapter.build_user_frame( "hi" ) == { "event": "user", "message": { "role": "user", "content": "hi" } }
    assert adapter.build_interrupt_frame( 1 ) is None


def test_snap_binary_is_refused( monkeypatch ):
    monkeypatch.setattr( adapter.shutil, "which", lambda name: "/snap/bin/agy" )
    assert adapter.is_snap_binary( "agy" )
    with pytest.raises( RuntimeError ): adapter.refuse_snap_binary( "agy" )
    monkeypatch.setattr( adapter.shutil, "which", lambda name: "/usr/local/bin/agy" )
    adapter.refuse_snap_binary( "agy" )
    monkeypatch.setattr( adapter.shutil, "which", lambda name: None )
    assert not adapter.is_snap_binary( "agy" )


def test_init_reads_the_conversation_id_and_never_the_model():
    frame  = { "event": "init", "conversation_id": "c1", "init": { "model": "echoed" } }
    events = parse_all( frame )
    assert [ ( e.kind, e.conversation_id, e.text ) for e in events ] == [ ( "init", "c1", "" ) ]


def test_text_tool_start_and_tool_end():
    assert parse_all( { "event": "step_update", "step_update": { "text_delta": "hi" } } )[ 0 ].text == "hi"
    active = parse_all( { "event": "step_update", "step_update": { "step_type": "tool", "state": "ACTIVE", "tool_name": "run_command" } } )
    done   = parse_all( { "event": "step_update", "step_update": { "step_type": "tool", "state": "DONE", "tool_name": "run_command" } } )
    assert [ ( e.kind, e.text ) for e in active + done ] == [ ( "tool_start", "run_command" ), ( "tool_end", "run_command" ) ]


def test_usage_comes_only_from_the_agent_response_done_step():
    usage = { "input_tokens": 5, "cache_read_tokens": 7 }
    done  = { "event": "step_update", "step_update": { "step_type": "agent_response", "state": "DONE", "usage": usage } }
    assert parse_all( done ) == [ EngineEvent( "usage", raw=usage ) ]
    active = { "event": "step_update", "step_update": { "step_type": "agent_response", "state": "ACTIVE", "usage": usage } }
    other  = { "event": "step_update", "step_update": { "step_type": "tool", "state": "DONE", "usage": usage, "tool_name": "x" } }
    assert parse_all( active ) == [] and [ e.kind for e in parse_all( other ) ] == [ "tool_end" ]


def test_result_frame_never_yields_cumulative_usage():
    frame = { "event": "result", "result": { "status": "SUCCESS", "response": "done", "conversation_id": "c", "usage": { "input_tokens": 9 } } }
    events = parse_all( frame )
    assert [ e.kind for e in events ] == [ "result" ] and events[ 0 ].status == "success" and events[ 0 ].conversation_id == "c"


def test_checkpoint_step_is_compacted():
    events = parse_all( { "event": "step_update", "step_update": { "step_type": "checkpoint", "state": "DONE" } } )
    assert [ e.kind for e in events ] == [ "compacted" ]


def test_result_statuses_and_empty_conversation_id():
    interrupted = parse_all( { "event": "result", "result": { "status": "ERROR", "error": "interrupted", "conversation_id": "" } } )[ 0 ]
    failed      = parse_all( { "event": "result", "result": { "status": "ERROR", "error": "boom" } } )[ 0 ]
    assert ( interrupted.status, interrupted.conversation_id ) == ( "interrupted", None )
    assert ( failed.status, failed.text ) == ( "error", "boom" )


def test_unknown_frame_yields_nothing():
    assert parse_all( { "event": "mystery" } ) == [] and parse_all( {} ) == []


def test_tool_tables_cover_both_spellings():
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
    assert adapter.map_tool_call( "search_web", { "q": 1 } ) == { "tool": "other", "arguments": { "name": "search_web", "args": { "q": 1 } } }


def test_report_rule_is_closed_and_refuses_the_opening_frame():
    assert not adapter.is_model_report( "agy", "opening_frame" )
    assert adapter.is_model_report( "jetski", "hook_payload" )
    with pytest.raises( ValueError ): adapter.is_model_report( "fake", "hook_payload" )


def test_the_family_queues_mid_turn_input_and_names_where_display_text_sits():
    assert adapter.ACCEPTS_INPUT_MID_TURN is False
    assert adapter.find_text_path( "text" ) == [ "step_update", "text_delta" ] and adapter.find_text_path( "usage" ) is None
    assert adapter.get_call_id( { "event": "step_update", "step_update": { "step_index": 7 } } ) == "7"
    assert adapter.get_call_id( { "event": "init" } ) is None
