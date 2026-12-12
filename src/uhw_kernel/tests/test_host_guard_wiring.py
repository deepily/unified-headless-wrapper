"""
Tests that the host-state guard is on every test VM test and bites.

The guard is an autouse fixture. A guard switched off passes every unit test of its readings. So these tests run pytest itself. One run uses a small folder with a test that leaves a scope behind. The other uses this package's own test VM tests. Nothing here reads a server or a real scope.
"""
import os
import re
import subprocess
import sys
from pathlib import Path
from uhw_kernel.tests.project_paths import get_package_root

PACKAGE = get_package_root()
SOURCE  = str( PACKAGE.parent )

CONFTEST = """
from uhw_kernel.tests import lupin_clone
from uhw_kernel.tests.conftest import host_guard, leave_host_as_found, pytest_addoption, pytest_collection_modifyitems

scopes = []
lupin_clone.read_checkout_state = lambda checkout: ( "", "" )
lupin_clone.read_scope_names    = lambda run=None: list( scopes )
"""

TESTS = """
import pytest
from conftest import scopes

pytestmark = pytest.mark.testvm

def test_that_leaves_a_scope_behind():
    scopes.append( "lupin-persona-aaaa0001.scope" )

def test_that_leaves_nothing():
    pass
"""


def run_pytest( folder, *arguments, environment=None ):
    """
    Run pytest in a subprocess and return it.

    Requires:
        - folder is the directory pytest runs in

    Ensures:
        - returns the finished process, text output; the package's source is on the import path
    """
    variables = { "PATH": os.environ[ "PATH" ], "PYTHONPATH": SOURCE, **( environment or {} ) }
    return subprocess.run( [ sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *arguments ], capture_output=True, text=True, cwd=folder, env=variables, timeout=300 )


def test_a_test_vm_test_that_leaves_a_scope_behind_fails_at_its_end_naming_the_scope( tmp_path ):
    """
    Verify the autouse guard bites.

    Ensures:
        - with the guard's fixtures loaded, a `testvm` test that adds a scope fails at teardown with `scope + lupin-persona-aaaa0001.scope`
        - it is the only error, and the test that leaves nothing is not one

    Raises:
        - AssertionError when the first test passes, which is what a guard switched off would do
    """
    ( tmp_path / "conftest.py" ).write_text( CONFTEST )
    ( tmp_path / "test_wiring.py" ).write_text( TESTS )
    done = run_pytest( tmp_path, "-m", "testvm", "-q", "--no-header" )
    assert "scope + lupin-persona-aaaa0001.scope" in done.stdout, done.stdout[ -2500: ]
    assert "ERROR test_wiring.py::test_that_leaves_a_scope_behind" in done.stdout and re.search( r"\b1 error\b", done.stdout ), done.stdout[ -800: ]


def test_every_test_vm_test_of_this_package_gets_the_guard():
    """
    Verify the guard is in the fixtures of each collected `testvm` test.

    Ensures:
        - the number of `leave_host_as_found` setups in the plan equals the number of `testvm` tests selected that are not skipped (a skipped test runs no setup)

    Raises:
        - AssertionError when a test is left out
    """
    done     = run_pytest( PACKAGE, "tests/", "-m", "testvm", "--setup-plan", "-q" )
    selected = re.search( r"collected \d+ items / \d+ deselected / (\d+) selected", run_pytest( PACKAGE, "tests/", "-m", "testvm", "--setup-plan" ).stdout )
    skipped  = re.search( r"\b(\d+) skipped\b", done.stdout )
    expected = int( selected.group( 1 ) ) - ( int( skipped.group( 1 ) ) if skipped else 0 )
    assert selected and expected > 0
    assert done.stdout.count( "SETUP    F leave_host_as_found" ) == expected, done.stdout[ -1500: ]
