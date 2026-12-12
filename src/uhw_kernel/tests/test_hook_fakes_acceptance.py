"""
Acceptance tests for Kernel-6: the fakes that carry a hook.

Written from the plan's acceptance cells alone, apart from the code they test. The plan names `read_hook_verdict` and `build_hook_payload` and puts them in `tests/fakes/`, but names no file. Each is found by its `def` line. A verdict reads as `( allow, reason )`, and `read_verdict` also takes a dictionary or a boolean. The probe hook is run as the kernel runs a hook: no argument, the payload on standard input. The scripted engine's new directive is checked only for existing. Its release-file interface is not in the plan.
"""
import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from uhw_kernel.tests.project_paths import get_tests_root

FAKES = get_tests_root() / "fakes"
PROBE = FAKES / "probe_hook.py"
KEYS  = { "artifactDirectoryPath", "conversationId", "cwd", "hookEventName", "lastUserInput", "modelName", "rootConversationId", "stepIdx",
          "toolCall", "transcriptPath", "workspacePaths" }


def find_fake( name ):
    """
    Return the function `name` defined in a module of `tests/fakes/`, found by its `def` line.

    Requires:
        - the fakes that run at import (the scripted engine and the probes) are never imported: only a file holding the `def` is

    Ensures:
        - returns the function

    Raises:
        - AssertionError when no file in the folder defines it
    """
    for path in sorted( FAKES.glob( "*.py" ) ):
        if path.stem in ( "scripted_engine", "probe_hook", "probe_mcp", "fake_engine" ): continue
        if re.search( rf"^def {name}\b", path.read_text( encoding="utf-8" ), re.MULTILINE ):
            return getattr( importlib.import_module( f"uhw_kernel.tests.fakes.{path.stem}" ), name )
    raise AssertionError( f"no module in tests/fakes defines {name}" )


def build_payload( tool, arguments, conversation_id, root_conversation_id, model ):
    """
    Build a hook payload with the plan's builder, or probe 1's keys if it is unwritten.

    Ensures:
        - returns the payload of the fakes' `build_hook_payload` when a module defines it, else a payload of the same eleven keys
    """
    try: return find_fake( "build_hook_payload" )( tool, arguments, conversation_id, root_conversation_id, model )
    except AssertionError:
        return { "artifactDirectoryPath": "/tmp/a", "conversationId": conversation_id, "cwd": "/w", "hookEventName": "PreToolUse", "lastUserInput": "go",
                 "modelName": model, "rootConversationId": root_conversation_id, "stepIdx": 1, "toolCall": { "args": arguments, "id": "toolu_1", "name": tool },
                 "transcriptPath": "/tmp/t.jsonl", "workspacePaths": [ "/w" ] }


def read_verdict( exit_code, standard_output, timed_out=False ):
    """
    Read a hook's outcome with the plan's function, as ( allow, reason ).

    Ensures:
        - returns a boolean and a text, whichever of the three shapes the function gives
    """
    got = find_fake( "read_hook_verdict" )( exit_code, standard_output, timed_out )
    if isinstance( got, bool ): return got, ""
    if isinstance( got, dict ): return got[ "allow" ], got.get( "reason", "" ) or ""
    return got[ 0 ], ( got[ 1 ] if len( got ) > 1 else "" ) or ""


# ---- build_hook_payload: probe 1's keys, in one place

def test_the_payload_builder_gives_probe_1s_keys_and_carries_what_it_is_given():
    """
    Verify `build_hook_payload` builds the payload of probe 1.

    Ensures:
        - the keys are the eleven probe 1 measured, no more and no fewer
        - `toolCall` holds the tool's name, its arguments and a non-empty id; the two conversation ids and the model name are as given
        - the event is `PreToolUse`

    Raises:
        - AssertionError when a key differs or a given value is lost
    """
    payload = find_fake( "build_hook_payload" )( "run_command", { "CommandLine": "ls" }, "conv-1", "root-1", "fable-5.2-high" )
    assert set( payload ) == KEYS, set( payload ) ^ KEYS
    assert payload[ "toolCall" ][ "name" ] == "run_command" and payload[ "toolCall" ][ "args" ] == { "CommandLine": "ls" }
    assert isinstance( payload[ "toolCall" ][ "id" ], str ) and payload[ "toolCall" ][ "id" ]
    assert ( payload[ "conversationId" ], payload[ "rootConversationId" ], payload[ "modelName" ] ) == ( "conv-1", "root-1", "fable-5.2-high" )
    assert payload[ "hookEventName" ] == "PreToolUse"
    json.dumps( payload )


# ---- read_hook_verdict: probe 5's table and the fail-open legs of probes 2 and 3

@pytest.mark.parametrize( "text", [ '{"allow_tool": true}', '{"decision": "allow"}', '{"decision": "allow", "allow_tool": true}', "", "\n" ] )
def test_an_allow_or_nothing_printed_lets_the_tool_run( text ):
    """
    Verify `allow_tool: true`, `decision: allow` and nothing printed are each an allow.

    Raises:
        - AssertionError when the tool would not run
    """
    assert read_verdict( 0, text )[ 0 ] is True


def test_an_empty_object_refuses_with_an_empty_reason():
    """
    Verify `{}` refuses, as probe 5 measured, and the reason is empty.

    Raises:
        - AssertionError when `{}` allows or carries a reason
    """
    assert read_verdict( 0, "{}" ) == ( False, "" )


@pytest.mark.parametrize( "text", [ '{"allow_tool": false, "deny_reason": "no way"}', '{"decision": "deny", "reason": "no way"}',
                                    '{"decision": "deny", "reason": "no way", "allow_tool": false, "deny_reason": "no way"}' ] )
def test_either_refusing_pair_or_both_refuse_with_the_reason_word_for_word( text ):
    """
    Verify each refusing form refuses and gives its reason unchanged.

    Raises:
        - AssertionError when the tool would run or the reason differs
    """
    assert read_verdict( 0, text ) == ( False, "no way" )


@pytest.mark.parametrize( "exit_code,text,timed_out", [ ( 1, '{"decision": "deny", "reason": "x"}', False ), ( 2, "", False ), ( 0, "not json at all", False ),
                                                        ( 0, '{"decision": "deny", "reason": "x"}', True ), ( 0, "", True ) ] )
def test_a_non_zero_exit_text_that_is_not_json_or_a_hook_past_its_limit_lets_the_tool_run( exit_code, text, timed_out ):
    """
    Verify the fail-open legs of probes 2 and 3.

    Raises:
        - AssertionError when the tool would not run
    """
    assert read_verdict( exit_code, text, timed_out )[ 0 ] is True


# ---- probe_hook.py in its fixed form

def run_probe( tmp_path, payload, **environment ):
    """
    Run `probe_hook.py` as the kernel runs a hook: no argument, the payload on standard input.

    Requires:
        - tmp_path is a writable Path for the probe's log

    Ensures:
        - returns the finished process, text output
    """
    variables = { "PATH": os.environ[ "PATH" ], "UHW_PROBE_LOG": str( tmp_path / "probe.jsonl" ), **environment }
    return subprocess.run( [ sys.executable, str( PROBE ) ], input=json.dumps( payload ), capture_output=True, text=True, env=variables, timeout=60 )


def test_the_probe_reads_the_event_from_the_payload_and_allows_with_both_pairs_of_keys( tmp_path ):
    """
    Verify a `PreToolUse` payload is a pre-tool event and an allow prints both pairs.

    Ensures:
        - exit 0; the printed object is not `{}` and holds `decision` allow and `allow_tool` true

    Raises:
        - AssertionError when it prints `{}` or one pair only
    """
    payload = find_fake( "build_hook_payload" )( "view_file", { "AbsolutePath": "/w/a.txt" }, "c", "c", "m" )
    done    = run_probe( tmp_path, payload )
    printed = json.loads( done.stdout )
    assert done.returncode == 0 and printed != {}
    assert printed.get( "decision" ) == "allow" and printed.get( "allow_tool" ) is True, printed


def test_the_probe_refuses_with_both_pairs_of_keys_and_a_reason_that_is_never_empty( tmp_path ):
    """
    Verify a refusal prints both pairs of keys with one non-empty reason.

    Ensures:
        - with `UHW_DENY_ALL=1` the object refuses under both pairs

    Raises:
        - AssertionError when a pair is missing or a reason is empty
    """
    payload = find_fake( "build_hook_payload" )( "run_command", { "CommandLine": "ls" }, "c", "c", "m" )
    done    = run_probe( tmp_path, payload, UHW_DENY_ALL="1" )
    printed = json.loads( done.stdout )
    assert done.returncode == 0
    assert printed.get( "decision" ) == "deny" and printed.get( "allow_tool" ) is False
    assert printed.get( "reason" ) and printed.get( "reason" ) == printed.get( "deny_reason" ), printed


def test_the_probe_never_prints_an_empty_object_for_a_pre_tool_event( tmp_path ):
    """
    Verify no pre-tool payload gets `{}`, allowed or refused.

    Raises:
        - AssertionError when `{}` is printed
    """
    payload = find_fake( "build_hook_payload" )( "run_command", { "CommandLine": "ls" }, "c", "c", "m" )
    for environment in ( {}, { "UHW_DENY_ALL": "1" }, { "UHW_DENY_TOOL": "run_command" } ):
        assert json.loads( run_probe( tmp_path, payload, **environment ).stdout ) != {}, environment


# ---- the scripted engine's new directive

def test_the_scripted_engine_gains_one_directive_and_hold_tool_stays():
    """
    Verify `DIRECTIVES` holds the four it held and one more, the directive that runs the hook.

    Ensures:
        - `hold-tool`, `quiet`, `checkpoint` and `crash` are still there, and exactly one name is new

    Raises:
        - AssertionError when the tuple is unchanged or holds more than one new name
    """
    text   = ( FAKES / "scripted_engine.py" ).read_text( encoding="utf-8" )
    names  = set( re.findall( r'"([\w-]+)"', re.search( r"^DIRECTIVES\s*=\s*\((.*?)\)", text, re.MULTILINE | re.DOTALL ).group( 1 ) ) )
    assert { "hold-tool", "quiet", "checkpoint", "crash" } <= names
    assert len( names - { "hold-tool", "quiet", "checkpoint", "crash" } ) == 1, names
