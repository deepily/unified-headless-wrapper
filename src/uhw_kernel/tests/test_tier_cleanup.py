"""
Tests that the test VM tier empties its own pytest base temp when a run ends.

The hooks are in `conftest.py`, so these tests run pytest itself, as `test_host_guard_wiring.py` does.
Each child run gets a temporary root of its own through `PYTEST_DEBUG_TEMPROOT`.
So the child's base temp is a numbered folder under `<root>/pytest-of-<user>/`, never the real `/tmp/pytest-of-<user>`.
The child's test VM test cuts a locked, detached git worktree into its folder, as `worktree.create_worktree` does.
It also plants a link to a folder outside the base temp.
Nothing here reads a server, starts a kernel or touches the deployed tree.
"""
import os
import subprocess
import sys
from types import SimpleNamespace

from uhw_kernel.tests.project_paths import get_package_root
from uhw_kernel.tests.tier_cleanup import RAN_TESTVM_KEY, clean_tier_folder, empty_folder, read_run_folder

SOURCE = str( get_package_root().parent )

CONFTEST = """
from uhw_kernel.tests.conftest import pytest_runtest_setup, pytest_sessionfinish
"""

TESTS = '''
import os, subprocess
import pytest
{mark}

def git( *words, cwd ):
    subprocess.run( [ "git", *words ], cwd=cwd, check=True, capture_output=True )

def test_the_run_fills_its_folder( tmp_path ):
    main = tmp_path / "lupin"
    main.mkdir()
    git( "init", "-q", cwd=main )
    ( main / "file.txt" ).write_text( "x" )
    git( "add", "file.txt", cwd=main )
    git( "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "first", cwd=main )
    git( "worktree", "add", "--detach", "-q", str( tmp_path / "trees" / "persona" ), cwd=main )
    git( "worktree", "lock", str( tmp_path / "trees" / "persona" ), cwd=main )
    ( tmp_path / "trees" / "persona" / "big.bin" ).write_bytes( b"0" * 1_000_000 )
    ( tmp_path / "a-folder-nobody-may-write" ).mkdir( mode=0o500 )
    os.symlink( os.environ[ "OUTSIDE" ], tmp_path / "link-out" )
    assert {outcome}, "the child's own failure text"
'''


def run_child( folder, mark="pytestmark = pytest.mark.testvm", outcome="True", *arguments ):
    """
    Run a child pytest on one test that fills its own folder.

    Requires:
        - folder is an empty folder this test owns

    Ensures:
        - returns the finished process, the child's temp root and the outside folder
        - the child's base temp is under `<folder>/root`
        - the outside folder `<folder>/outside` holds `keep.txt` and is the target of a link the child plants
        - the child's conftest imports the tier's hooks from this package's conftest
    """
    ( folder / "tests" ).mkdir()
    ( folder / "tests" / "conftest.py" ).write_text( CONFTEST, encoding="utf-8" )
    ( folder / "tests" / "test_child.py" ).write_text( TESTS.format( mark=mark, outcome=outcome ), encoding="utf-8" )
    outside = folder / "outside"
    outside.mkdir()
    ( outside / "keep.txt" ).write_text( "keep", encoding="utf-8" )
    root = folder / "root"
    root.mkdir()
    variables = { "PATH": os.environ[ "PATH" ], "PYTHONPATH": SOURCE, "HOME": str( folder ), "OUTSIDE": str( outside ), "PYTEST_DEBUG_TEMPROOT": str( root ) }
    done = subprocess.run( [ sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "tests", *arguments ], capture_output=True, text=True, cwd=folder,
                           env=variables, timeout=300 )
    return done, root, outside


def read_run_folders( root ):
    """
    Return the numbered base temp folders a child run made under its temp root.

    Requires:
        - root is the temp root given to the child run

    Ensures:
        - returns the sorted paths matching `pytest-of-*/pytest-*` under root; a missing root gives an empty list
    """
    return sorted( root.glob( "pytest-of-*/pytest-*" ) )


def test_a_passing_test_vm_run_leaves_its_base_temp_empty_and_the_outside_folder_alone( tmp_path ):
    """
    Verify a passing run empties its base temp and follows no link.

    The folder holds a locked git worktree and a read-only folder, and the run plants a link to a folder outside it.

    Ensures:
        - the child passes, its one numbered base temp exists and is empty, and says it emptied it
        - the file the planted link pointed at is still there
    """
    done, root, outside = run_child( tmp_path )
    folders = [ folder for folder in read_run_folders( root ) if not folder.is_symlink() ]
    assert done.returncode == 0, done.stdout + done.stderr
    assert len( folders ) == 1
    assert [ entry.name for entry in folders[ 0 ].iterdir() if entry.name != ".lock" ] == []
    assert "test VM tier: emptied" in done.stdout
    assert ( outside / "keep.txt" ).read_text( encoding="utf-8" ) == "keep"


def test_a_failing_test_vm_run_empties_its_base_temp_and_still_prints_the_failure( tmp_path ):
    """
    Verify a failing run is emptied too, and the report text of the failure is kept.

    Ensures:
        - the child fails, the assertion's text is in its output, and the base temp holds no test folder
    """
    done, root, outside = run_child( tmp_path, outcome="False" )
    folders = [ folder for folder in read_run_folders( root ) if not folder.is_symlink() ]
    assert done.returncode == 1 and "the child's own failure text" in done.stdout
    assert [ entry.name for entry in folders[ 0 ].iterdir() if entry.name != ".lock" ] == []
    assert ( outside / "keep.txt" ).is_file()


def test_a_run_with_no_test_vm_test_leaves_its_base_temp_as_it_was( tmp_path ):
    """
    Verify a run in which no test VM test ran empties nothing, so the unit tier is unchanged.

    Ensures:
        - the child's test folder is still there after the run
    """
    done, root, outside = run_child( tmp_path, mark="" )
    folders = [ folder for folder in read_run_folders( root ) if not folder.is_symlink() ]
    assert done.returncode == 0, done.stdout + done.stderr
    assert "test VM tier" not in done.stdout
    assert any( entry.name.startswith( "test_the_run_fills" ) for entry in folders[ 0 ].iterdir() )


def test_a_run_given_basetemp_is_not_emptied_because_the_folder_is_not_the_tiers_to_judge( tmp_path ):
    """
    Verify a folder given as `--basetemp` is left alone.

    Ensures:
        - after a test VM run with `--basetemp`, the folder still holds the test's folder
    """
    given = tmp_path / "given"
    done, root, outside = run_child( tmp_path, "pytestmark = pytest.mark.testvm", "True", f"--basetemp={given}" )
    assert done.returncode == 0, done.stdout + done.stderr
    assert any( entry.name.startswith( "test_the_run_fills" ) for entry in given.iterdir() )


def test_empty_folder_removes_a_link_without_following_it_and_keeps_the_folder( tmp_path ):
    """
    Verify `empty_folder` unlinks a link to an outside folder and never enters it.

    Ensures:
        - the outside file stays, the link is gone, the folder stays, and nothing is reported as left
    """
    outside, run = tmp_path / "outside", tmp_path / "run"
    outside.mkdir()
    run.mkdir()
    ( outside / "keep.txt" ).write_text( "keep", encoding="utf-8" )
    os.symlink( outside, run / "link" )
    ( run / "nested" ).mkdir()
    ( run / "nested" / "file" ).write_text( "x", encoding="utf-8" )
    assert empty_folder( run ) == []
    assert run.is_dir() and list( run.iterdir() ) == [] and ( outside / "keep.txt" ).is_file()


def test_read_run_folder_refuses_a_link_a_foreign_parent_and_a_given_basetemp( tmp_path ):
    """
    Verify `read_run_folder` names no folder it should not empty.

    Ensures:
        - a link, a folder whose parent is not a `pytest-of-` folder, and a run given `--basetemp` each give None and a reason
    """
    factory = lambda folder: SimpleNamespace( getbasetemp=lambda: folder )
    Config  = lambda folder, basetemp=None: SimpleNamespace( _tmp_path_factory=factory( folder ), option=SimpleNamespace( basetemp=basetemp ) )

    owned = tmp_path / "pytest-of-someone" / "pytest-0"
    owned.mkdir( parents=True )
    link = tmp_path / "pytest-of-someone" / "pytest-1"
    os.symlink( owned, link )
    foreign = tmp_path / "elsewhere" / "pytest-0"
    foreign.mkdir( parents=True )
    assert read_run_folder( Config( owned ) ) == ( owned, "" )
    assert read_run_folder( Config( link ) )[ 0 ] is None
    assert read_run_folder( Config( foreign ) )[ 0 ] is None
    assert read_run_folder( Config( owned, basetemp=str( owned ) ) )[ 0 ] is None


def test_a_pytest_without_a_base_temp_factory_says_so_and_empties_nothing( tmp_path, capsys ):
    """
    Verify a config with no `_tmp_path_factory` is refused out loud, not silently.

    Ensures:
        - `read_run_folder` gives None and a reason naming `_tmp_path_factory`
        - `clean_tier_folder` prints one line saying the base temp was left, and removes nothing from a folder beside it
    """
    ( tmp_path / "kept.txt" ).write_text( "kept", encoding="utf-8" )
    stash  = { RAN_TESTVM_KEY: True }
    config = SimpleNamespace( option=SimpleNamespace( basetemp=None ), stash=SimpleNamespace( get=stash.get ) )
    assert read_run_folder( config )[ 0 ] is None and "_tmp_path_factory" in read_run_folder( config )[ 1 ]
    clean_tier_folder( config )
    printed = capsys.readouterr().out
    assert printed.count( "left the run's base temp as it was" ) == 1 and "_tmp_path_factory" in printed
    assert ( tmp_path / "kept.txt" ).is_file()
