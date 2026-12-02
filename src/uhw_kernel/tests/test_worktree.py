"""Fleet-2 on a scratch repository (fleet spec, Section 16): the tree at `<root>/<repository>/<id>`, detached and locked, the main
checkout unchanged; a failing setup step is an alert and the tree stands; an occupied path is refused. Real git, no network."""
import subprocess
from pathlib import Path

import pytest

from uhw_kernel import worktree
from uhw_kernel.worktree import build_record_fields, create_worktree, find_record_level, remove_empty_folders

PERSONA = "ab12cd34"


def git( directory, *arguments ):
    return subprocess.run( [ "git", "-C", str( directory ), *arguments ], capture_output=True, text=True, check=True ).stdout


@pytest.fixture
def main( tmp_path ):
    """A scratch main checkout with one commit and a file the tests can watch."""
    folder = tmp_path / "repos" / "project"
    folder.mkdir( parents=True )
    git( folder, "init", "-q" )
    git( folder, "config", "user.email", "t@example.invalid" )
    git( folder, "config", "user.name", "t" )
    ( folder / "tracked.txt" ).write_text( "one" )
    git( folder, "add", "tracked.txt" )
    git( folder, "commit", "-q", "-m", "first" )
    return folder


def snapshot( folder ):
    """Ensures: what Fleet-2 means by the main checkout unchanged: its HEAD, branch, working-tree status and files."""
    return ( git( folder, "rev-parse", "HEAD" ), git( folder, "symbolic-ref", "HEAD" ), git( folder, "status", "--porcelain" ),
             sorted( path.name for path in folder.iterdir() ) )


def test_fleet_2_the_tree_is_made_detached_locked_and_the_main_checkout_is_unchanged( main, tmp_path ):
    before = snapshot( main )
    root   = tmp_path / "trees"
    result = create_worktree( main, root, PERSONA )
    path   = root / "project" / PERSONA
    assert result == { "path": str( path.resolve() ), "status": "created", "base_commit": git( main, "rev-parse", "HEAD" ).strip(), "setup": [] }
    assert ( path / "tracked.txt" ).read_text() == "one"
    assert subprocess.run( [ "git", "-C", str( path ), "symbolic-ref", "-q", "HEAD" ], capture_output=True ).returncode != 0      # detached
    listing = git( main, "worktree", "list", "--porcelain" )
    assert f"worktree {path.resolve()}" in listing and f"locked lupin-persona:{PERSONA}" in listing
    assert snapshot( main ) == before


def test_the_tree_is_made_at_the_main_checkouts_head_not_at_an_older_commit( main, tmp_path ):
    ( main / "tracked.txt" ).write_text( "two" )
    git( main, "commit", "-q", "-am", "second" )
    result = create_worktree( main, tmp_path / "trees", PERSONA )
    assert result[ "base_commit" ] == git( main, "rev-parse", "HEAD" ).strip()
    assert ( Path( result[ "path" ] ) / "tracked.txt" ).read_text() == "two"


def test_a_second_call_reuses_the_tree_and_keeps_it_locked( main, tmp_path ):
    first  = create_worktree( main, tmp_path / "trees", PERSONA )
    second = create_worktree( main, tmp_path / "trees", PERSONA )
    assert ( first[ "status" ], second[ "status" ] ) == ( "created", "reused" ) and second[ "base_commit" ] == first[ "base_commit" ]
    assert f"locked lupin-persona:{PERSONA}" in git( main, "worktree", "list", "--porcelain" )


def test_two_personas_have_two_trees_of_their_own( main, tmp_path ):
    first  = create_worktree( main, tmp_path / "trees", PERSONA )
    second = create_worktree( main, tmp_path / "trees", "12345678" )
    assert first[ "path" ] != second[ "path" ] and Path( second[ "path" ] ).name == "12345678"


def test_fleet_2_an_occupied_path_is_refused_and_left_as_it_was( main, tmp_path ):
    occupied = tmp_path / "trees" / "project" / PERSONA
    occupied.mkdir( parents=True )
    ( occupied / "mine.txt" ).write_text( "keep" )
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=[ "touch ran.txt" ] )
    assert result == { "path": str( occupied.resolve() ), "status": "refused", "reason": "path exists and is not a worktree of this repository", "setup": [] }
    assert sorted( path.name for path in occupied.iterdir() ) == [ "mine.txt" ]
    assert find_record_level( result ) == "alert"


def test_a_refused_add_leaves_nothing_behind_not_even_the_folders_this_call_made( tmp_path ):
    not_a_repository = tmp_path / "plain"
    not_a_repository.mkdir()
    root   = tmp_path / "trees"
    result = create_worktree( not_a_repository, root, PERSONA )
    assert result[ "status" ] == "refused" and result[ "reason" ] != "" and result[ "setup" ] == [] and "base_commit" not in result
    assert not root.exists()


def test_a_refused_add_keeps_a_root_that_was_there_before( tmp_path ):
    root = tmp_path / "trees"
    ( root / "other" ).mkdir( parents=True )
    plain = tmp_path / "plain"
    plain.mkdir()
    create_worktree( plain, root, PERSONA )
    assert root.exists() and ( root / "other" ).exists() and not ( root / "plain" ).exists()


def test_a_persona_id_that_is_not_eight_hex_digits_is_refused_before_anything_is_made( main, tmp_path ):
    for bad in ( "ab12cd3", "AB12CD34", "../../etc/x", "ab12cd34/../x", "" ):
        result = create_worktree( main, tmp_path / "trees", bad )
        assert result[ "status" ] == "refused" and "eight hex digits" in result[ "reason" ] and result[ "path" ] is None
    assert not ( tmp_path / "trees" ).exists()


def test_fleet_2_a_failing_setup_step_is_an_alert_and_the_tree_stands_with_every_exit_code( main, tmp_path ):
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=[ "touch ran-one.txt", "exit 3", "touch ran-three.txt" ] )
    assert result[ "status" ] == "created"
    assert result[ "setup" ] == [ { "command": "touch ran-one.txt", "exit_code": 0 }, { "command": "exit 3", "exit_code": 3 },
                                  { "command": "touch ran-three.txt", "exit_code": 0 } ]
    assert ( Path( result[ "path" ] ) / "ran-one.txt" ).exists() and ( Path( result[ "path" ] ) / "ran-three.txt" ).exists()      # run in the tree, in order, none skipped
    assert not ( main / "ran-one.txt" ).exists()
    assert find_record_level( result ) == "alert"


def test_the_record_is_info_for_a_clean_tree_and_alert_for_a_refusal_and_a_failed_step( main, tmp_path ):
    assert find_record_level( create_worktree( main, tmp_path / "a", PERSONA, setup=[ "true" ] ) ) == "info"
    assert find_record_level( create_worktree( main, tmp_path / "a", PERSONA ) ) == "info"            # reused
    assert find_record_level( { "status": "refused", "setup": [] } ) == "alert"
    assert find_record_level( { "status": "created", "setup": [ { "command": "x", "exit_code": 1 } ] } ) == "alert"


def test_the_record_fields_are_path_status_commit_and_steps( main, tmp_path ):
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=[ "true" ] )
    assert build_record_fields( result ) == { "path": result[ "path" ], "status": "created", "base_commit": result[ "base_commit" ], "setup": result[ "setup" ] }
    refused = { "path": "/p", "status": "refused", "reason": "r", "setup": [] }
    assert build_record_fields( refused ) == { "path": "/p", "status": "refused", "base_commit": None, "setup": [] }


def test_empty_folders_are_removed_up_to_the_stop_and_no_further( tmp_path ):
    ( tmp_path / "keep" / "a" / "b" ).mkdir( parents=True )
    remove_empty_folders( tmp_path / "keep" / "a" / "b", tmp_path / "keep" )
    assert ( tmp_path / "keep" ).exists() and not ( tmp_path / "keep" / "a" ).exists()
    ( tmp_path / "keep" / "x" / "y" ).mkdir( parents=True )
    ( tmp_path / "keep" / "x" / "file" ).write_text( "z" )
    remove_empty_folders( tmp_path / "keep" / "x" / "y", tmp_path / "keep" )
    assert ( tmp_path / "keep" / "x" ).exists() and not ( tmp_path / "keep" / "x" / "y" ).exists()


def test_the_persona_id_pattern_is_eight_lowercase_hex_digits():
    assert worktree.PERSONA_ID_PATTERN.pattern == r"^[0-9a-f]{8}$"


def test_empty_folders_are_never_removed_when_the_stop_is_not_above_them( tmp_path ):
    ( tmp_path / "one" / "two" ).mkdir( parents=True )
    ( tmp_path / "elsewhere" ).mkdir()
    remove_empty_folders( tmp_path / "one" / "two", tmp_path / "elsewhere" )
    assert ( tmp_path / "one" / "two" ).exists()
    remove_empty_folders( tmp_path / "one" / "two", tmp_path / "one" / "two" )
    assert ( tmp_path / "one" / "two" ).exists()
