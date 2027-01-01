"""
Tests of the vetting decisions: what a launch does from the cache.

What a trial's three checks decide and which word a new persona carries.
They need no process and no file of the account's.
The cause key of `compare_vetting_reply` is checked here beside its use.
"""
import os

import pytest

from uhw_kernel import vetting
from uhw_kernel.builtin_tools import compare_vetting_reply
from uhw_kernel.registry import SPAWN_REASONS
from uhw_kernel.tests.fakes.program_support import install_program, read_program_key

GRANTED = [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
FULL    = "I have `run_command`, `read_file`, `write_file`, `edit_file`, `search_web` and `manage_task`."


def test_the_comparison_returns_a_cause_key_for_each_outcome():
    """
    The cause key is `no_tool_named`, `core_tool_missing` or empty.

    So no caller reads the reason's prose.
    """
    assert compare_vetting_reply( GRANTED, "nothing named" )[ "cause" ] == "no_tool_named"
    assert compare_vetting_reply( GRANTED, FULL.replace( "`edit_file`, ", "" ) )[ "cause" ] == "core_tool_missing"
    assert compare_vetting_reply( GRANTED, FULL )[ "cause" ] == ""


@pytest.mark.parametrize( "entry, expected", [
    ( {},                                                   ( "trial",  "" ) ),
    ( { "unknown_tools_seen": [ "x" ] },                    ( "trial",  "" ) ),
    ( { "verdict": "passed" },                              ( "launch", "" ) ),
    ( { "verdict": "refused", "cause": "hook_silent" },     ( "refuse", "hook_silent" ) ),
] )
def test_a_launch_under_vet_is_answered_from_its_entry( entry, expected ):
    """
    A passed entry launches, a refused one refuses with its cause.

    And an entry with no verdict goes to a trial.
    """
    assert vetting.decide_at_launch( "vet", entry ) == expected


def test_trust_launches_whatever_the_entry_says():
    """Under `trust` nothing of the cache is read."""
    assert vetting.decide_at_launch( "trust", { "verdict": "refused", "cause": "hook_silent" } ) == ( "launch", "" )


def test_a_policy_that_is_not_one_of_the_two_words_raises():
    """The policy has two words and no third."""
    with pytest.raises( ValueError ): vetting.decide_at_launch( "yes", {} )


def test_a_version_is_found_by_the_program_key_of_a_judged_entry_only( tmp_path ):
    """
    A judged entry with the key matches; an entry the tool gate wrote.

    Or another key, does not.
    """
    install_program( tmp_path, "agy", "1.0", 1_000_000 )
    key  = read_program_key( tmp_path, "agy" )
    data = { "agy": { "1.0": { "verdict": "passed", **key }, "0.9": { **key, "unknown_tools_seen": [] }, "0.8": { "verdict": "passed", **{ **key, "program_inode": -1 } } } }
    assert vetting.find_version_by_program_key( data, "agy", key ) == "1.0"
    assert vetting.find_version_by_program_key( data, "agy", { **key, "program_modified_time": 5.0 } ) is None
    assert vetting.find_version_by_program_key( data, "agy", None ) is None
    assert vetting.find_version_by_program_key( {}, "agy", key ) is None


def test_the_key_is_of_the_file_a_launch_runs( tmp_path, monkeypatch ):
    """
    The key's file is the one `shutil.which` gives, resolved through a link.

    And it is the file a launch would run.
    """
    real = install_program( tmp_path, "agy-real", "1.0", 1_000_000 )
    os.symlink( real, tmp_path / "agy" )
    monkeypatch.setenv( "PATH", str( tmp_path ) )
    key = vetting.read_program_key( "agy" )
    assert key[ "program_path" ] == os.path.realpath( real ) and key == read_program_key( tmp_path, "agy" )
    assert key[ "program_inode" ] == os.stat( real ).st_ino and key[ "program_modified_time" ] == 1_000_000
    assert vetting.read_program_key( "no-such-engine" ) is None


def build_comparison( reply ):
    """Return what `compare_vetting_reply` gives for a reply to the vetting question."""
    return compare_vetting_reply( GRANTED, reply )


def test_a_silent_hook_refuses_the_version():
    """A shell call with no gate record is `hook_silent`."""
    assert vetting.decide_verdict( True, True, False, build_comparison( FULL ) )[ :2 ] == ( "refused", "hook_silent" )


def test_a_reply_naming_no_tool_refuses_the_version():
    """A reply that names no tool is `no_tool_named`."""
    assert vetting.decide_verdict( True, True, True, build_comparison( "nothing named" ) )[ :2 ] == ( "refused", "no_tool_named" )


def test_a_missing_core_tool_refuses_the_version():
    """A granted core tool the reply leaves out is `core_tool_missing`."""
    assert vetting.decide_verdict( True, True, True, build_comparison( FULL.replace( "`edit_file`, ", "" ) ) )[ :2 ] == ( "refused", "core_tool_missing" )


def test_three_good_checks_pass_and_the_model_never_enters():
    """
    Passing needs the three checks alone; the function takes no model.

    So a differing or empty reported model cannot change it.
    """
    assert vetting.decide_verdict( True, True, True, build_comparison( FULL ) ) == ( "passed", "", "" )
    assert vetting.decide_verdict.__code__.co_varnames[ :4 ] == ( "run_finished", "tool_call_seen", "hook_asked", "comparison" )


@pytest.mark.parametrize( "finished, called, comparison", [ ( False, True, FULL ), ( True, False, FULL ), ( True, True, None ) ] )
def test_a_run_that_could_not_finish_or_made_no_shell_call_gives_no_verdict( finished, called, comparison ):
    """
    An unfinished run, a run with no shell call in its frames.

    And a missing comparison store nothing.
    """
    result = None if comparison is None else build_comparison( comparison )
    assert vetting.decide_verdict( finished, called, True, result ) is None


@pytest.mark.parametrize( "cause, word", [
    ( "time_limit", "engine_silent" ), ( "engine_refused", "engine_refused" ), ( "no_shell_call", "engine_refused" ), ( "no_version", "engine_refused" ),
    ( "hook_unreachable", "engine_refused" ), ( "two_gate_records", "engine_refused" ), ( "box_refused", "box_refused" ),
    ( "hook_check_failed", "hook_check_failed" ), ( "configuration", "configuration" ), ( "record_unreadable", "configuration" ),
    ( "protected_folder_refused", "protected_folder_refused" ),
] )
def test_each_unfinished_cause_gives_a_word_of_the_closed_set( cause, word ):
    """A cause maps to the ruled word, and the word is one of the closed set."""
    assert vetting.find_spawn_reason( cause ) == word and word in SPAWN_REASONS


def test_a_cause_with_no_word_raises():
    """A cause not listed is never given a word by guess."""
    with pytest.raises( KeyError ): vetting.find_spawn_reason( "no_such_cause" )
