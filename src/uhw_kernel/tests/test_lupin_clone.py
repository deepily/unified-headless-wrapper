"""
Tests for lupin_clone.py, the test VM tests' local clone of lupin's checkout.

The tests run on a scratch git repository.

The scratch repository stands in for lupin's deployed tree; the real tree is never cloned or read here. Each test checks that the
source's status and worktrees are the same after the helper ran, which is the rule the helper exists for.
"""
import functools
import os
import subprocess
import time
from pathlib import Path

import pytest

from uhw_kernel.tests import conftest, lupin_clone, signed_in_client
from uhw_kernel.tests.lupin_clone import (
    CLONE_FLAGS, SETTINGS_FILES, WORKTREE_ROOT_NAME, build_clone_environment, clone_lupin_checkout, describe_state_change, read_checkout_state,
    require_checkout_unchanged,
)
from uhw_kernel.tests.start_support import LAUNCH_VALUE

COMMITTED_INI   = "[default]\nkernel fleet worktree root = ~/.lupin/kernel/worktrees\nkernel spill = 2000\n"
WORKING_INI     = COMMITTED_INI + "kernel only in the working file = yes\n"
SPLAINER        = "[default]\nkernel spill = How long an abstract may be.\n"


def git( directory, *arguments ):
    """
    Run a git command in a directory and return its standard output.

    Requires:
        - directory is a git checkout or a folder git may create one in.

    Ensures:
        - returns the captured standard output as a string.

    Raises:
        - subprocess.CalledProcessError when git exits with a non-zero status.
    """
    return subprocess.run( [ "git", "-C", str( directory ), *arguments ], capture_output=True, text=True, check=True ).stdout


@pytest.fixture
def source( tmp_path ):
    """
    A scratch checkout standing in for lupin's deployed tree.

    Ensures:
        - returns a git checkout with one commit holding both settings files and a tracked `README`.
        - its settings file in the working tree differs from the committed one, as a deployed file not yet committed would.
    """
    folder = tmp_path / "deployed" / "lupin"
    ( folder / "src/conf" ).mkdir( parents=True )
    git( folder, "init", "-q" )
    git( folder, "config", "user.email", "t@example.invalid" )
    git( folder, "config", "user.name", "t" )
    ( folder / SETTINGS_FILES[ 0 ] ).write_text( COMMITTED_INI )
    ( folder / SETTINGS_FILES[ 1 ] ).write_text( SPLAINER )
    ( folder / "README" ).write_text( "lupin\n" )
    git( folder, "add", "." )
    git( folder, "commit", "-q", "-m", "first" )
    ( folder / SETTINGS_FILES[ 0 ] ).write_text( WORKING_INI )
    return folder


def test_the_clone_is_a_checkout_of_the_source_head_in_the_tests_folder_and_the_source_is_unchanged( source, tmp_path ):
    """
    Verify the clone is a checkout at the source's HEAD and the source is unchanged.

    Ensures:
        - the clone is `<work>/lupin`, a git checkout whose HEAD is the source's and whose tracked files are the source's
        - the clone reads the source's objects through alternates (`--shared`) rather than copying them
        - the source's status and worktrees are the same before and after

    Raises:
        - AssertionError when any check fails.
    """
    work   = tmp_path / "work"
    before = read_checkout_state( source )
    clone  = clone_lupin_checkout( work, source=source )
    assert clone == work / "lupin" and ( clone / ".git" ).is_dir()
    assert git( clone, "rev-parse", "HEAD" ) == git( source, "rev-parse", "HEAD" )
    assert ( clone / "README" ).read_text() == "lupin\n"
    assert CLONE_FLAGS == ( "--local", "--shared" ) and ( clone / ".git/objects/info/alternates" ).read_text().strip() == str( source / ".git/objects" )
    assert read_checkout_state( source ) == before


def test_the_clones_settings_are_the_sources_working_files_with_the_worktree_root_in_the_tests_folder( source, tmp_path ):
    """
    Verify the clone's settings copy the source's working files, with the worktree root moved.

    Ensures:
        - the settings file carries the line only the source's working file has
        - `kernel fleet worktree root` names `<work>/trees`, and every other line is the source's
        - the splainer is a byte copy, and both documents folders exist

    Raises:
        - AssertionError when any check fails.
    """
    work  = tmp_path / "work"
    clone = clone_lupin_checkout( work, source=source )
    assert ( clone / SETTINGS_FILES[ 0 ] ).read_text() == WORKING_INI.replace( "~/.lupin/kernel/worktrees", str( work / "trees" ) )
    assert ( clone / SETTINGS_FILES[ 1 ] ).read_bytes() == ( source / SETTINGS_FILES[ 1 ] ).read_bytes()
    assert ( clone / "io/tmp" ).is_dir() and ( clone / "io/write-ups" ).is_dir()


def test_edits_apply_to_the_clones_settings_after_the_worktree_root_and_none_removes_a_line( source, tmp_path ):
    """
    Verify edits change the clone's settings copy, and None removes a line.

    Ensures:
        - an edit replaces a value, an edit of the worktree root wins over the default, and None removes the line
        - the source's settings file is unchanged

    Raises:
        - AssertionError when any check fails.
    """
    clone = clone_lupin_checkout( tmp_path / "work", source=source, edits={ "kernel spill": "40", WORKTREE_ROOT_NAME: "/elsewhere", "kernel only in the working file": None } )
    assert ( clone / SETTINGS_FILES[ 0 ] ).read_text() == "[default]\nkernel fleet worktree root = /elsewhere\nkernel spill = 40\n"
    assert ( source / SETTINGS_FILES[ 0 ] ).read_text() == WORKING_INI


def test_a_persona_tree_cut_from_the_clone_lands_in_the_clones_git_not_the_sources( source, tmp_path ):
    """
    Verify a tree cut from the clone, as a spawn cuts one, is listed by the clone only.

    Ensures:
        - the clone lists the new tree, the source's worktree list is unchanged, and the source has no `.git/worktrees`

    Raises:
        - AssertionError when any check fails.
    """
    clone  = clone_lupin_checkout( tmp_path / "work", source=source )
    before = read_checkout_state( source )
    tree   = tmp_path / "work" / "trees" / "lupin" / "ab12cd34"
    git( clone, "worktree", "add", "-q", "--detach", str( tree ), "HEAD" )
    assert f"worktree {tree}" in git( clone, "worktree", "list", "--porcelain" )
    assert read_checkout_state( source ) == before and not ( source / ".git/worktrees" ).exists()


def test_a_clone_that_fails_raises_and_writes_nothing_in_the_source( tmp_path ):
    """
    Verify that cloning a folder that is no git checkout raises CalledProcessError.

    Ensures:
        - `clone_lupin_checkout` raises and the folder holds what it held

    Raises:
        - AssertionError when the call does not raise or the folder changed.
    """
    folder = tmp_path / "not-a-checkout"
    folder.mkdir()
    with pytest.raises( subprocess.CalledProcessError ):
        clone_lupin_checkout( tmp_path / "work", source=folder )
    assert list( folder.iterdir() ) == []


def test_the_clone_environment_names_the_clone_and_the_testing_block( tmp_path ):
    """
    Verify the clone's environment holds exactly `LUPIN_ROOT` and the launch variable.

    Ensures:
        - `LUPIN_ROOT` is the clone's path and `LUPIN_CONFIG_MGR_CLI_ARGS` is the testing block's launch value

    Raises:
        - AssertionError when the mapping differs.
    """
    assert build_clone_environment( tmp_path / "lupin" ) == { "LUPIN_ROOT": str( tmp_path / "lupin" ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }


def test_reading_the_state_does_not_refresh_the_sources_index( source ):
    """
    Verify that `read_checkout_state` does not rewrite the source's index.

    A plain `git status` rewrites the index to record the new time; `--no-optional-locks` must not.

    Ensures:
        - the index's modification time and bytes are the same after the read
        - a plain `git status` on the same checkout does rewrite it, so the check can fail

    Raises:
        - AssertionError when any check fails.
    """
    index = source / ".git/index"
    later = time.time() + 5
    os.utime( source / "README", ( later, later ) )
    held  = ( index.stat().st_mtime_ns, index.read_bytes() )
    read_checkout_state( source )
    assert ( index.stat().st_mtime_ns, index.read_bytes() ) == held
    git( source, "status", "--porcelain" )
    assert index.read_bytes() != held[ 1 ]


def test_require_checkout_unchanged_passes_on_a_run_that_only_reads( source ):
    """
    Verify the assertion helper passes when the block only reads the checkout.

    Ensures:
        - the block runs and no AssertionError is raised

    Raises:
        - AssertionError when the helper fails a reading run.
    """
    ran = []
    with require_checkout_unchanged( source ):
        ran.append( ( source / "README" ).read_text() )
    assert ran == [ "lupin\n" ]


def test_require_checkout_unchanged_fails_on_a_new_file_and_names_it( source ):
    """
    Verify the assertion helper fails on a new file and names its status line.

    Ensures:
        - AssertionError whose text names the checkout and the line `status + ?? stray.txt`

    Raises:
        - AssertionError when the helper does not fail.
    """
    with pytest.raises( AssertionError ) as failure:
        with require_checkout_unchanged( source ):
            ( source / "stray.txt" ).write_text( "x" )
    assert str( source ) in str( failure.value ) and "status + ?? stray.txt" in str( failure.value )


def test_require_checkout_unchanged_fails_on_a_worktree_cut_from_the_checkout( source, tmp_path ):
    """
    Verify the assertion helper fails on a worktree cut from the checkout.

    Ensures:
        - AssertionError whose text names the line `worktree + worktree <tree>`

    Raises:
        - AssertionError when the helper does not fail.
    """
    tree = tmp_path / "tree"
    with pytest.raises( AssertionError ) as failure:
        with require_checkout_unchanged( source ):
            git( source, "worktree", "add", "-q", "--detach", str( tree ), "HEAD" )
    assert f"worktree + worktree {tree}" in str( failure.value )


def test_require_checkout_unchanged_fails_on_a_dirtied_tracked_file_and_names_it( source ):
    """
    Verify the assertion helper fails when a tracked file is changed.

    Ensures:
        - AssertionError whose text names the line `status +  M README`

    Raises:
        - AssertionError when the helper does not fail.
    """
    with pytest.raises( AssertionError ) as failure:
        with require_checkout_unchanged( source ):
            ( source / "README" ).write_text( "changed\n" )
    assert "status +  M README" in str( failure.value )


def test_require_checkout_unchanged_fails_on_a_removed_worktree( source, tmp_path ):
    """
    Verify the assertion helper fails when a worktree of the checkout is removed.

    Ensures:
        - AssertionError whose text names the line `worktree - worktree <tree>`

    Raises:
        - AssertionError when the helper does not fail.
    """
    tree = tmp_path / "tree"
    git( source, "worktree", "add", "-q", "--detach", str( tree ), "HEAD" )
    with pytest.raises( AssertionError ) as failure:
        with require_checkout_unchanged( source ):
            git( source, "worktree", "remove", "--force", str( tree ) )
    assert f"worktree - worktree {tree}" in str( failure.value )


def test_require_checkout_unchanged_passes_when_a_deploy_moves_a_worktrees_head( source, tmp_path ):
    """
    Verify the assertion helper passes when new commits move a checkout's HEAD and its tree's.

    A deploy during the regression at e4977d9 moved a worktree HEAD of lupin's checkout; that is not a test writing it.

    Ensures:
        - no AssertionError is raised, though both HEAD lines of the worktree listing changed in the block

    Raises:
        - AssertionError when the helper fails the run.
    """
    tree = tmp_path / "tree"
    git( source, "worktree", "add", "-q", "--detach", str( tree ), "HEAD" )
    listing = git( source, "worktree", "list", "--porcelain" )
    with require_checkout_unchanged( source ):
        git( tree, "commit", "-q", "--allow-empty", "-m", "deployed in the tree" )
        git( source, "commit", "-q", "--allow-empty", "-m", "deployed in the checkout" )
    moved = git( source, "worktree", "list", "--porcelain" )
    assert moved != listing and moved.count( "HEAD " ) == listing.count( "HEAD " ) == 2


def test_reading_the_state_keeps_only_the_worktree_path_lines( source, tmp_path ):
    """
    Verify the state's worktree part is the listing's path lines alone.

    Ensures:
        - the second element is `worktree <source>` and `worktree <tree>`, one per line, with no HEAD, branch or detached line

    Raises:
        - AssertionError when other lines remain.
    """
    tree = tmp_path / "tree"
    git( source, "worktree", "add", "-q", "--detach", str( tree ), "HEAD" )
    assert read_checkout_state( source )[ 1 ] == f"worktree {source}\nworktree {tree}\n"


def test_require_checkout_unchanged_lets_an_exception_of_the_block_through( source ):
    """
    Verify an exception raised inside the block reaches the caller unchanged.

    Ensures:
        - the block's KeyError propagates

    Raises:
        - AssertionError when another exception or none arrives.
    """
    with pytest.raises( KeyError ):
        with require_checkout_unchanged( source ):
            ( source / "stray.txt" ).write_text( "x" )
            raise KeyError( "from the block" )


def test_describe_state_change_is_empty_for_equal_states_and_names_removed_lines():
    """
    Verify the change description is empty for equal states and marks removed lines.

    Ensures:
        - equal states give an empty string; a removed worktree line gives `worktree - <line>`

    Raises:
        - AssertionError when the description differs.
    """
    assert describe_state_change( ( "a\n", "w1\n" ), ( "a\n", "w1\n" ) ) == ""
    assert describe_state_change( ( "", "w1\nw2\n" ), ( "", "w1\n" ) ) == "worktree - w2"


def test_the_test_accounts_root_is_a_clone_of_the_checkout_with_its_settings_edited( source, tmp_path, monkeypatch ):
    """
    Verify `build_test_account_root` makes its Lupin root a clone, with its edits applied.

    Ensures:
        - the root is a git checkout at the source's HEAD and `LUPIN_ROOT` names it
        - the settings copy keeps the source's working lines, names `<work>/trees` as the worktree root
        - the source's state is unchanged

    Raises:
        - AssertionError when any check fails.
    """
    monkeypatch.setattr( signed_in_client, "clone_lupin_checkout", functools.partial( lupin_clone.clone_lupin_checkout, source=source ) )
    work   = tmp_path / "work"
    before = read_checkout_state( source )
    built  = signed_in_client.build_test_account_root( work, "tester@example.invalid", { "kernel spill": "40" } )
    assert built[ "root" ] == work / "lupin" and built[ "environment" ][ "LUPIN_ROOT" ] == str( work / "lupin" )
    assert git( built[ "root" ], "rev-parse", "HEAD" ) == git( source, "rev-parse", "HEAD" )
    ini = built[ "settings_path" ].read_text()
    assert f"{WORKTREE_ROOT_NAME} = {work / 'trees'}\n" in ini and "kernel spill = 40\n" in ini and "kernel only in the working file = yes\n" in ini
    assert read_checkout_state( source ) == before


def test_the_test_kernels_launch_no_longer_points_the_persona_host_at_lupins_checkout():
    """
    Verify the test kernel's launch leaves the main checkout at its default, the clone.

    Ensures:
        - the launch script neither replaces `find_main_checkout` nor names lupin's checkout

    Raises:
        - AssertionError when the launch still patches the persona host.
    """
    assert "find_main_checkout" not in signed_in_client.KERNEL_LAUNCH and "PersonaHost" not in signed_in_client.KERNEL_LAUNCH


def build_home( folder ):
    """Ensures: a home holding a lock, a checkout with one file and a memento folder."""
    for name in lupin_clone.HOME_PATHS: ( folder / name ).parent.mkdir( parents=True, exist_ok=True )
    lock, checkout, mementos = ( folder / name for name in lupin_clone.HOME_PATHS )
    lock.write_text( "locked\n" )
    checkout.mkdir()
    ( checkout / "SKILLS.yaml" ).write_text( "a\n" )
    mementos.mkdir()
    return folder


@pytest.mark.parametrize( "change, line", [
    ( lambda lock, checkout, mementos: lock.write_text( "other\n" ),                  "home ~ .lupin/kernel/planning-is-prompting.lock" ),
    ( lambda lock, checkout, mementos: lock.unlink(),                                 "home - .lupin/kernel/planning-is-prompting.lock" ),
    ( lambda lock, checkout, mementos: ( checkout / "new" ).write_text( "" ),         "home + .lupin/planning-is-prompting/new" ),
    ( lambda lock, checkout, mementos: ( checkout / "SKILLS.yaml" ).chmod( 0o400 ),   "home ~ .lupin/planning-is-prompting/SKILLS.yaml" ),
    ( lambda lock, checkout, mementos: ( mementos / "lupin" ).mkdir(),                "home + .lupin/mementos/lupin" ),
    ( lambda lock, checkout, mementos: ( mementos / "link" ).symlink_to( checkout ),  "home + .lupin/mementos/link" ),
] )
def test_the_host_guard_names_a_change_to_the_homes_three_paths( source, tmp_path, change, line ):
    """Ensures: each change under the three paths fails the guard, which names that path alone."""
    home  = build_home( tmp_path / "home" )
    guard = lupin_clone.HostGuard( checkout=source, run=lambda argv: ( 0, "" ), home=home )
    guard.check()
    change( *( home / name for name in lupin_clone.HOME_PATHS ) )
    with pytest.raises( AssertionError ) as failed: guard.check()
    assert str( failed.value ).split( "\n" )[ 1 ] == line and str( failed.value ).count( "home " ) == 1


@pytest.mark.parametrize( "name, fails", [ ( "lupin/sam-aaaa0001.md", False ), ( "lupin/sam-bbbb0002.md", True ), ( "lupin/notes.md", True ) ] )
def test_the_host_guard_passes_over_the_record_of_a_persona_open_before_the_test( source, tmp_path, name, fails ):
    """Ensures: the record of a persona already open passes; any other new file fails."""
    home, registry = build_home( tmp_path / "home" ), tmp_path / "registry.json"
    registry.write_text( '{ "rows": [ { "persona_id": "aaaa0001", "state": "idle" } ] }' )
    guard  = lupin_clone.HostGuard( checkout=source, run=lambda argv: ( 0, "" ), registry=registry, home=home )
    record = home / lupin_clone.HOME_PATHS[ 2 ] / name
    record.parent.mkdir()
    record.write_text( "mine\n" )
    if not fails: return guard.check()
    with pytest.raises( AssertionError, match=name ): guard.check()


def test_the_host_guard_fails_when_a_path_absent_before_appears( source, tmp_path ):
    """Ensures: as on a host with no real checkout yet."""
    home  = tmp_path / "home"
    home.mkdir()
    guard = lupin_clone.HostGuard( checkout=source, run=lambda argv: ( 0, "" ), home=home )
    ( home / lupin_clone.HOME_PATHS[ 2 ] ).mkdir( parents=True )
    with pytest.raises( AssertionError, match="home [+] .lupin/mementos" ): guard.check()


def test_the_test_vm_guard_watches_the_accounts_home( monkeypatch ):
    """Ensures: the fixture every test VM test takes hands the guard the home."""
    taken = {}

    class Recorder:
        """Ensures: keeps what the fixture handed it."""
        def __init__( self, **words ):
            """Ensures: the words are kept."""
            taken.update( words )

        def check( self ):
            """Ensures: the check is noted."""
            taken[ "checked" ] = True

    monkeypatch.setattr( lupin_clone, "HostGuard", Recorder )
    fixture = conftest.host_guard.__wrapped__()
    next( fixture )
    assert list( fixture ) == [] and taken[ "home" ] == Path.home() and taken[ "checked" ]
