"""
Tests for the engine parameter helper and for the real-engine tests that use it.

The helper reads `UHW_TEST_ENGINES` and a model for each engine, with no default in code. The real-engine tests of this stage name no engine in a body and are collected once for each engine listed. The two document turns no longer call `pytest.xfail`, so a void turn fails the test.
"""
import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uhw_kernel.tests.engine_parameters import ENGINES_VARIABLE, read_test_engines
from uhw_kernel.tests.project_paths import get_tests_root

TESTS    = get_tests_root()
PACKAGE  = TESTS.parent
P_FILE   = TESTS / "test_tool_turns_testvm.py"
ENGINES  = ( "agy", "jetski", "claude" )


def test_the_helper_reads_the_engines_and_each_ones_model_from_the_environment():
    """
    Verify `read_test_engines` returns the pairs in the order listed.

    Ensures:
        - commas and spaces both separate; a repeated engine is listed once; names are lower-cased

    Raises:
        - AssertionError when a pair or the order differs
    """
    environment = { ENGINES_VARIABLE: "AGY, jetski agy", "UHW_TEST_MODEL_AGY": "m-one", "UHW_TEST_MODEL_JETSKI": "m-two" }
    assert read_test_engines( environment ) == [ ( "agy", "m-one" ), ( "jetski", "m-two" ) ]


def test_the_helper_has_no_default_an_absent_list_is_empty_and_a_missing_model_is_named():
    """
    Verify nothing is assumed.

    Ensures:
        - an absent or blank list gives no pair; a listed engine with no model raises naming `UHW_TEST_MODEL_<ENGINE>`

    Raises:
        - AssertionError when a default appears or the error does not name the variable
    """
    assert read_test_engines( {} ) == [] and read_test_engines( { ENGINES_VARIABLE: "  " } ) == []
    with pytest.raises( ValueError, match="UHW_TEST_MODEL_JETSKI" ):
        read_test_engines( { ENGINES_VARIABLE: "jetski" } )


def test_the_helper_holds_no_engine_name_as_a_default():
    """
    Verify the helper's source writes no engine name in code.

    Ensures:
        - no string constant of `engine_parameters.py` outside its docstrings equals an engine's name

    Raises:
        - AssertionError when one does
    """
    tree = ast.parse( ( TESTS / "engine_parameters.py" ).read_text() )
    docs = { id( node.body[ 0 ].value ) for node in ast.walk( tree ) if isinstance( node, ( ast.Module, ast.FunctionDef ) ) and node.body and isinstance( node.body[ 0 ], ast.Expr ) }
    assert [ node.value for node in ast.walk( tree ) if isinstance( node, ast.Constant ) and id( node ) not in docs and node.value in ENGINES ] == []


def test_the_tool_turn_tests_name_no_engine_in_a_body_and_take_the_parameter_from_the_helper():
    """
    Verify no tool-turn test body names an engine, and the parameters come from the helper.

    Ensures:
        - no string constant in a test function's body equals an engine name, and the file calls `read_test_engines`

    Raises:
        - AssertionError when an engine is written in a body or the helper is not used
    """
    source = P_FILE.read_text()
    tree   = ast.parse( source )
    bodies = [ node for node in ast.walk( tree ) if isinstance( node, ast.FunctionDef ) and node.name.startswith( "test_" ) ]
    named  = [ ( node.name, child.value ) for node in bodies for child in ast.walk( node ) if isinstance( child, ast.Constant ) and child.value in ENGINES ]
    assert named == [] and "build_parameters()" in source


def test_the_collection_lists_each_tool_turn_once_under_each_engine_the_settings_name():
    """
    Verify the tier's collection of the tool-turn file, with the settings naming one engine.

    Ensures:
        - with `UHW_TEST_ENGINES=agy` and its model set, P1 to P4 are each collected once and under `agy`

    Raises:
        - AssertionError when a test is missing, doubled or under another id
    """
    environment = { "PATH": os.environ[ "PATH" ], "UHW_TEST_ENGINES": "agy", "UHW_TEST_MODEL_AGY": "a-model" }
    done = subprocess.run( [ sys.executable, "-m", "pytest", "--collect-only", "-q", "-m", "testvm", "-p", "no:cacheprovider", str( P_FILE ) ],
                           capture_output=True, text=True, cwd=PACKAGE, env=environment, timeout=120 )
    ids = [ line for line in done.stdout.splitlines() if "::test_p" in line ]
    assert len( ids ) == 4 and all( "[agy-" in line for line in ids ), done.stdout[ -1500: ]
    assert sorted( line.split( "::" )[ 1 ][ :8 ] for line in ids ) == [ "test_p1_", "test_p2_", "test_p3_", "test_p4_" ]


def test_the_two_document_turns_no_longer_call_xfail():
    """
    Verify `test_outbound_testvm.py` holds no call to `pytest.xfail`.

    Ensures:
        - no call of an attribute named `xfail` appears anywhere in the file

    Raises:
        - AssertionError when one remains, so a void document turn would still be excused
    """
    tree  = ast.parse( ( TESTS / "test_outbound_testvm.py" ).read_text() )
    calls = [ node.lineno for node in ast.walk( tree ) if isinstance( node, ast.Call ) and isinstance( node.func, ast.Attribute ) and node.func.attr == "xfail" ]
    assert calls == [], calls


def test_with_no_engine_named_each_tool_turn_is_collected_once_and_reported_not_run():
    """
    Verify an unset `UHW_TEST_ENGINES` gives one skipped parameter, not an empty set.

    Ensures:
        - `build_parameters` returns one parameter whose skip mark says `not run: UHW_TEST_ENGINES is not set`
        - with an engine named it returns the plain pairs

    Raises:
        - AssertionError when the parameter list is empty or the reason does not say not run
    """
    from uhw_kernel.tests.engine_parameters import build_parameters
    parameters = build_parameters( {} )
    assert len( parameters ) == 1 and parameters[ 0 ].id == "unset"
    assert parameters[ 0 ].marks[ 0 ].name == "skip" and parameters[ 0 ].marks[ 0 ].kwargs[ "reason" ].startswith( "not run: UHW_TEST_ENGINES is not set" )
    assert build_parameters( { ENGINES_VARIABLE: "agy", "UHW_TEST_MODEL_AGY": "m" } ) == [ ( "agy", "m" ) ]


def test_every_tool_turn_test_is_wrapped_to_read_its_precondition_and_watch_for_a_restart():
    """
    Verify each tool-turn test carries the precondition and restart-watch wrapper.

    Ensures:
        - each test function is decorated with `is_a_real_engine_clause`, and the wrapper calls both `read_preconditions` and `require_server_unrestarted`

    Raises:
        - AssertionError when a test is not wrapped
    """
    tree  = ast.parse( P_FILE.read_text() )
    tests = [ node for node in ast.walk( tree ) if isinstance( node, ast.FunctionDef ) and node.name.startswith( "test_p" ) ]
    assert len( tests ) == 4
    for node in tests:
        assert any( isinstance( item, ast.Name ) and item.id == "is_a_real_engine_clause" for item in node.decorator_list ), node.name
    source = P_FILE.read_text()
    assert "read_preconditions( read_test_server_settings() )" in source and "with require_server_unrestarted()" in source
