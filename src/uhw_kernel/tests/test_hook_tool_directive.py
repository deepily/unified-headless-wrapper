"""
Tests of the scripted engine's `hook-tool` directive.

The directive runs the workspace's hook as the engine does. The engine is run as a process of its own against `probe_hook.py` in its fixed form, once allowing and once refusing. The release file, the folder the hook runs in, the verdict read and the turn's end are each checked. The directive's name and variables are a provisional choice, named in the builder's report.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from uhw_kernel.tests.project_paths import get_tests_root

FAKES  = get_tests_root() / "fakes"
ENGINE = FAKES / "scripted_engine.py"
PROBE  = FAKES / "probe_hook.py"


def build_workspace( tmp_path, command, timeout=10 ):
    """
    Make a workspace whose `.agents/hooks.json` names a command.

    Requires:
        - command is the shell text the hook runs

    Ensures:
        - returns the path of the `hooks.json`
    """
    folder = tmp_path / "work" / ".agents"
    folder.mkdir( parents=True )
    path   = folder / "hooks.json"
    path.write_text( json.dumps( { "uhw-kernel": { "PreToolUse": [ { "matcher": "*", "hooks": [ { "type": "command", "command": command, "timeout": timeout } ] } ] } } ), encoding="utf-8" )
    return path


def run_engine( tmp_path, hooks_file, release, **environment ):
    """
    Start the engine, send it a `hook-tool` message, and give the process.

    Requires:
        - hooks_file is a `hooks.json`; release is the path of the release file, not yet made

    Ensures:
        - returns the process, started from the tmp folder with `SCRIPT_HOOKS_FILE` and `SCRIPT_HOOK_RELEASE` set
    """
    variables = { "PATH": os.environ[ "PATH" ], "UHW_PROBE_LOG": str( tmp_path / "probe.jsonl" ), "SCRIPT_HOOKS_FILE": str( hooks_file ),
                  "SCRIPT_HOOK_RELEASE": str( release ), "SCRIPT_STDERR_LINES": "0", **environment }
    engine    = subprocess.Popen( [ sys.executable, str( ENGINE ) ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=variables, cwd=str( tmp_path ) )
    engine.stdin.write( json.dumps( { "message": { "content": "please hook-tool now" } } ) + "\n" ); engine.stdin.flush()
    return engine


def read_frames( engine, until_result ):
    """
    Read the engine's frames.

    Requires:
        - the engine was started by `run_engine`

    Ensures:
        - returns the frames read, up to and including the first step update when `until_result` is False, or through the result when True
    """
    frames = []
    for line in engine.stdout:
        frames.append( json.loads( line ) )
        if frames[ -1 ][ "event" ] == ( "result" if until_result else "step_update" ): break
    return frames


def finish( engine ):
    """
    End the engine.

    Ensures:
        - the process has ended
    """
    engine.stdin.close(); engine.wait( timeout=30 )


def test_it_waits_on_the_release_file_then_runs_the_hook_and_obeys_an_allow( tmp_path ):
    """
    Verify an allow: the step stays open until the release.

    The step then ends and the turn ends with a result.

    Ensures:
        - before the release the hook has not run and no result is out
        - after it the hook ran once, in the folder holding `hooks.json`, with a PreToolUse payload on standard input
        - the step ends and the result reads `tool ran`

    Raises:
        - AssertionError when the order, the folder or the reply differs
    """
    command = f"pwd > ran-in.txt; {sys.executable} {PROBE}"
    hooks   = build_workspace( tmp_path, command )
    release = tmp_path / "release"
    engine  = run_engine( tmp_path, hooks, release )
    first   = read_frames( engine, until_result=False )
    time.sleep( 0.3 )
    assert first[ -1 ][ "step_update" ][ "state" ] == "ACTIVE" and not ( hooks.parent / "ran-in.txt" ).exists() and not ( tmp_path / "probe.jsonl" ).exists()
    release.write_text( "go" )
    rest = read_frames( engine, until_result=True )
    finish( engine )
    assert [ frame[ "event" ] for frame in rest ] == [ "step_update", "result" ] and rest[ 0 ][ "step_update" ][ "state" ] == "DONE"
    assert rest[ 1 ][ "result" ][ "response" ] == "tool ran"
    assert ( hooks.parent / "ran-in.txt" ).read_text().strip() == os.path.realpath( hooks.parent )
    logged = [ json.loads( line ) for line in ( tmp_path / "probe.jsonl" ).read_text().splitlines() ]
    assert len( logged ) == 1 and logged[ 0 ][ "payload" ][ "hookEventName" ] == "PreToolUse" and logged[ 0 ][ "deny" ] is False


def test_it_obeys_a_refusal_and_gives_its_reason_as_the_reply( tmp_path ):
    """
    Verify a refusal: the engine ends its turn with the reason.

    The probe refuses every call.

    Ensures:
        - no `tool` step ends as done, and the result carries the probe's reason word for word

    Raises:
        - AssertionError when the tool ran or the reason differs
    """
    hooks   = build_workspace( tmp_path, f"{sys.executable} {PROBE}" )
    release = tmp_path / "release"; release.write_text( "go" )
    engine  = run_engine( tmp_path, hooks, release, UHW_DENY_ALL="1" )
    frames  = read_frames( engine, until_result=True )
    finish( engine )
    reason  = "UHW-VETO-7731: blocked by the capture hook"
    assert frames[ -1 ][ "result" ][ "response" ] == reason
    assert not [ frame for frame in frames if frame[ "event" ] == "step_update" and frame[ "step_update" ][ "step_type" ] == "tool" and frame[ "step_update" ][ "state" ] == "DONE" ]


def test_a_hook_that_fails_lets_the_tool_run_as_probes_2_and_3_measured( tmp_path ):
    """
    Verify the fail-open legs through the directive.

    Ensures:
        - a hook that exits 1, and one past its limit, both let the tool run

    Raises:
        - AssertionError when either refuses
    """
    for command, timeout in ( ( "exit 1", 10 ), ( "sleep 5", 1 ) ):
        folder  = tmp_path / str( timeout )
        folder.mkdir()
        hooks   = build_workspace( folder, command, timeout )
        engine  = run_engine( folder, hooks, folder / "release" )
        ( folder / "release" ).write_text( "go" )
        frames  = read_frames( engine, until_result=True )
        finish( engine )
        assert frames[ -1 ][ "result" ][ "response" ] == "tool ran", command


def test_the_tool_and_its_arguments_reach_the_hook_in_the_payload( tmp_path ):
    """
    Verify `SCRIPT_HOOK_TOOL` and `SCRIPT_HOOK_ARGS` name the call.

    Ensures:
        - the probe's log holds that tool name and those arguments

    Raises:
        - AssertionError when they differ
    """
    hooks   = build_workspace( tmp_path, f"{sys.executable} {PROBE}" )
    release = tmp_path / "release"; release.write_text( "go" )
    engine  = run_engine( tmp_path, hooks, release, SCRIPT_HOOK_TOOL="view_file", SCRIPT_HOOK_ARGS='{"AbsolutePath": "/w/a.txt"}' )
    read_frames( engine, until_result=True ); finish( engine )
    call = json.loads( ( tmp_path / "probe.jsonl" ).read_text().splitlines()[ 0 ] )[ "payload" ][ "toolCall" ]
    assert ( call[ "name" ], call[ "args" ] ) == ( "view_file", { "AbsolutePath": "/w/a.txt" } )
