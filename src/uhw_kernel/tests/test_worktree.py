"""
Tests for worktree creation and cleanup on a scratch git repository.

Uses real git with no network access. Verifies detached and locked trees at `<root>/<repository>/<id>` with the main checkout unchanged. Checks that occupied paths are refused and failing setup steps are reported as alerts while the tree stands.
"""
import subprocess
from pathlib import Path

import pytest

from uhw_kernel import worktree
from uhw_kernel.worktree import build_record_fields, create_worktree, find_record_level, remove_empty_folders

PERSONA = "ab12cd34"


def git( directory, *arguments ):
    """
    Run a git command in a directory and return its standard output.

    Requires:
        - directory is convertible to a string path.
        - arguments are string arguments for git.

    Ensures:
        - returns the captured standard output as a string.

    Raises:
        - subprocess.CalledProcessError when git exits with a non-zero status.
    """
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
    """
    Capture a checkout's HEAD, branch, working-tree status, and top-level entries.

    Requires:
        - folder is a Path to a git repository checkout

    Ensures:
        - returns a tuple of HEAD commit, symbolic branch ref, porcelain status, and sorted entry names

    Raises:
        - nothing
    """
    return ( git( folder, "rev-parse", "HEAD" ), git( folder, "symbolic-ref", "HEAD" ), git( folder, "status", "--porcelain" ),
             sorted( path.name for path in folder.iterdir() ) )


def test_fleet_2_the_tree_is_made_detached_locked_and_the_main_checkout_is_unchanged( main, tmp_path ):
    """
    Verify create_worktree creates a detached, locked worktree and leaves main unchanged.

    Requires:
        - main is a git repository fixture containing tracked.txt with content "one".
        - tmp_path is a writable temporary directory.

    Ensures:
        - create_worktree returns the created path, status, base commit, and empty setup list.
        - The new worktree is detached and locked with the persona reason.
        - The main checkout snapshot matches its state before worktree creation.

    Raises:
        - AssertionError when any worktree or main checkout check fails.
    """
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
    """
    Verify that a new worktree starts from the main checkout's latest commit.

    Requires:
        - main is a git repository fixture containing tracked.txt.
        - tmp_path is a writable temporary directory.

    Ensures:
        - The returned base_commit matches the main checkout's latest commit.
        - The new worktree contains the updated content of tracked.txt.

    Raises:
        - nothing
    """
    ( main / "tracked.txt" ).write_text( "two" )
    git( main, "commit", "-q", "-am", "second" )
    result = create_worktree( main, tmp_path / "trees", PERSONA )
    assert result[ "base_commit" ] == git( main, "rev-parse", "HEAD" ).strip()
    assert ( Path( result[ "path" ] ) / "tracked.txt" ).read_text() == "two"


def test_a_second_call_reuses_the_tree_and_keeps_it_locked( main, tmp_path ):
    """
    Verify that a second create_worktree call reuses the worktree and preserves its lock.

    Requires:
        - main is a git repository fixture and tmp_path is a temporary directory.

    Ensures:
        - The first call returns status "created" and the second returns "reused" with the same base_commit.
        - The git worktree list reports the worktree as locked for the persona.

    Raises:
        - AssertionError when the status, base_commit, or lock state does not match.
    """
    first  = create_worktree( main, tmp_path / "trees", PERSONA )
    second = create_worktree( main, tmp_path / "trees", PERSONA )
    assert ( first[ "status" ], second[ "status" ] ) == ( "created", "reused" ) and second[ "base_commit" ] == first[ "base_commit" ]
    assert f"locked lupin-persona:{PERSONA}" in git( main, "worktree", "list", "--porcelain" )


def test_two_personas_have_two_trees_of_their_own( main, tmp_path ):
    """
    Verify that two personas receive distinct worktree directories.

    Requires:
        - main is a valid repository fixture and tmp_path is a writable temporary directory.

    Ensures:
        - Both created worktrees have different paths.
        - The second worktree directory name matches its persona identifier.

    Raises:
        - AssertionError when the worktree paths collide or the directory name does not match.
    """
    first  = create_worktree( main, tmp_path / "trees", PERSONA )
    second = create_worktree( main, tmp_path / "trees", "12345678" )
    assert first[ "path" ] != second[ "path" ] and Path( second[ "path" ] ).name == "12345678"


def test_fleet_2_an_occupied_path_is_refused_and_left_as_it_was( main, tmp_path ):
    """
    Verify that create_worktree refuses an occupied target path without modifying it.

    Requires:
        - `main` is a repository fixture and `tmp_path` is a temporary directory.

    Ensures:
        - `create_worktree` returns a refused status with an alert log level.
        - Existing files in the target directory remain untouched and setup commands do not run.

    Raises:
        - AssertionError when any expectation fails.
    """
    occupied = tmp_path / "trees" / "project" / PERSONA
    occupied.mkdir( parents=True )
    ( occupied / "mine.txt" ).write_text( "keep" )
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=[ "touch ran.txt" ] )
    assert result == { "path": str( occupied.resolve() ), "status": "refused", "reason": "path exists and is not a worktree of this repository", "setup": [] }
    assert sorted( path.name for path in occupied.iterdir() ) == [ "mine.txt" ]
    assert find_record_level( result ) == "alert"


def test_a_refused_add_leaves_nothing_behind_not_even_the_folders_this_call_made( tmp_path ):
    """
    Verify create_worktree leaves no directories behind when refused.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Calling create_worktree on a non-repository returns a refused status with a reason.
        - The refused result has an empty setup list and no base_commit key.
        - The target worktree root directory does not exist after refusal.

    Raises:
        - AssertionError when the returned payload or filesystem state mismatches.
    """
    not_a_repository = tmp_path / "plain"
    not_a_repository.mkdir()
    root   = tmp_path / "trees"
    result = create_worktree( not_a_repository, root, PERSONA )
    assert result[ "status" ] == "refused" and result[ "reason" ] != "" and result[ "setup" ] == [] and "base_commit" not in result
    assert not root.exists()


def test_a_refused_add_keeps_a_root_that_was_there_before( tmp_path ):
    """
    Verify that a refused worktree add preserves a pre-existing root directory.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The pre-existing root directory and its existing subdirectory remain intact.
        - No directory is created under the root for the refused plain directory.

    Raises:
        - AssertionError when the root or its subdirectory is missing, or the refused directory exists.
    """
    root = tmp_path / "trees"
    ( root / "other" ).mkdir( parents=True )
    plain = tmp_path / "plain"
    plain.mkdir()
    create_worktree( plain, root, PERSONA )
    assert root.exists() and ( root / "other" ).exists() and not ( root / "plain" ).exists()


def test_a_persona_id_that_is_not_eight_hex_digits_is_refused_before_anything_is_made( main, tmp_path ):
    """
    Verify create_worktree refuses invalid persona IDs without creating the trees directory.

    Requires:
        - main is a valid repository fixture and tmp_path is a writable temporary directory.

    Ensures:
        - Each malformed persona ID returns a refused status, an eight-hex-digits reason, and no path.
        - The trees directory under tmp_path is never created.

    Raises:
        - AssertionError when any invalid persona ID is accepted or the trees directory is created.
    """
    for bad in ( "ab12cd3", "AB12CD34", "../../etc/x", "ab12cd34/../x", "" ):
        result = create_worktree( main, tmp_path / "trees", bad )
        assert result[ "status" ] == "refused" and "eight hex digits" in result[ "reason" ] and result[ "path" ] is None
    assert not ( tmp_path / "trees" ).exists()


def test_fleet_2_a_failing_setup_step_is_an_alert_and_the_tree_stands_with_every_exit_code( main, tmp_path ):
    """
    Verify a failing setup command keeps the worktree, runs all steps, and logs an alert.

    Requires:
        - main is a git repository fixture and tmp_path is a writable directory.

    Ensures:
        - create_worktree returns status "created" and records every setup command exit code.
        - All setup commands run inside the new worktree, leaving main untouched.
        - The recorded log level for the result is "alert".

    Raises:
        - AssertionError when any assertion fails.
    """
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=[ "touch ran-one.txt", "exit 3", "touch ran-three.txt" ] )
    assert result[ "status" ] == "created"
    assert result[ "setup" ] == [ { "command": "touch ran-one.txt", "exit_code": 0 }, { "command": "exit 3", "exit_code": 3 },
                                  { "command": "touch ran-three.txt", "exit_code": 0 } ]
    assert ( Path( result[ "path" ] ) / "ran-one.txt" ).exists() and ( Path( result[ "path" ] ) / "ran-three.txt" ).exists()      # run in the tree, in order, none skipped
    assert not ( main / "ran-one.txt" ).exists()
    assert find_record_level( result ) == "alert"


def test_the_record_is_info_for_a_clean_tree_and_alert_for_a_refusal_and_a_failed_step( main, tmp_path ):
    """
    Verify record levels for clean, reused, refused, and failed worktree records.

    Requires:
        - `main` is a valid repository fixture and `tmp_path` is a writable directory.

    Ensures:
        - Cleanly created and reused worktrees resolve to the `"info"` record level.
        - Refused records and records with a non-zero setup exit code resolve to `"alert"`.

    Raises:
        - AssertionError when `find_record_level` returns an unexpected level.
    """
    assert find_record_level( create_worktree( main, tmp_path / "a", PERSONA, setup=[ "true" ] ) ) == "info"
    assert find_record_level( create_worktree( main, tmp_path / "a", PERSONA ) ) == "info"            # reused
    assert find_record_level( { "status": "refused", "setup": [] } ) == "alert"
    assert find_record_level( { "status": "created", "setup": [ { "command": "x", "exit_code": 1 } ] } ) == "alert"


def test_the_record_fields_are_path_status_commit_and_steps( main, tmp_path ):
    """
    Verify build_record_fields extracts path, status, base_commit, and setup.

    Requires:
        - main is a valid repository fixture and tmp_path is a writable directory.

    Ensures:
        - Created worktree results map to path, status, base_commit, and setup fields.
        - Refused results default base_commit to None and drop extra keys like reason.

    Raises:
        - AssertionError when build_record_fields returns unexpected keys or values.
    """
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=[ "true" ] )
    assert build_record_fields( result ) == { "path": result[ "path" ], "status": "created", "base_commit": result[ "base_commit" ], "setup": result[ "setup" ] }
    refused = { "path": "/p", "status": "refused", "reason": "r", "setup": [] }
    assert build_record_fields( refused ) == { "path": "/p", "status": "refused", "base_commit": None, "setup": [] }


def test_empty_folders_are_removed_up_to_the_stop_and_no_further( tmp_path ):
    """
    Verify remove_empty_folders stops at the stop directory or a non-empty parent.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Empty nested directories are removed while the stop directory remains.
        - Pruning stops at any ancestor directory that still contains files.

    Raises:
        - AssertionError when remove_empty_folders removes too much or leaves empty folders behind.
    """
    ( tmp_path / "keep" / "a" / "b" ).mkdir( parents=True )
    remove_empty_folders( tmp_path / "keep" / "a" / "b", tmp_path / "keep" )
    assert ( tmp_path / "keep" ).exists() and not ( tmp_path / "keep" / "a" ).exists()
    ( tmp_path / "keep" / "x" / "y" ).mkdir( parents=True )
    ( tmp_path / "keep" / "x" / "file" ).write_text( "z" )
    remove_empty_folders( tmp_path / "keep" / "x" / "y", tmp_path / "keep" )
    assert ( tmp_path / "keep" / "x" ).exists() and not ( tmp_path / "keep" / "x" / "y" ).exists()


def test_the_persona_id_pattern_is_eight_lowercase_hex_digits():
    """
    Verify that the persona ID regex matches eight lowercase hexadecimal digits.

    Ensures:
        - `worktree.PERSONA_ID_PATTERN.pattern` equals `r"^[0-9a-f]{8}$"`.

    Raises:
        - AssertionError when the pattern does not equal `r"^[0-9a-f]{8}$"`.
    """
    assert worktree.PERSONA_ID_PATTERN.pattern == r"^[0-9a-f]{8}$"


def test_empty_folders_are_never_removed_when_the_stop_is_not_above_them( tmp_path ):
    """
    Verify remove_empty_folders preserves folders when the stop path is not an ancestor.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Empty folders remain when the stop path is a sibling directory.
        - Empty folders remain when the stop path equals the starting folder.

    Raises:
        - AssertionError when either call deletes the starting folder.
    """
    ( tmp_path / "one" / "two" ).mkdir( parents=True )
    ( tmp_path / "elsewhere" ).mkdir()
    remove_empty_folders( tmp_path / "one" / "two", tmp_path / "elsewhere" )
    assert ( tmp_path / "one" / "two" ).exists()
    remove_empty_folders( tmp_path / "one" / "two", tmp_path / "one" / "two" )
    assert ( tmp_path / "one" / "two" ).exists()


def test_the_kernel_written_instruction_files_are_ignored_in_a_created_tree_and_the_exclude_is_not_doubled( main, tmp_path ):
    """
    Verify a created tree ignores the three kernel-written instruction paths, once each.

    Requires:
        - main is a scratch git checkout with one commit; tmp_path is a writable directory.

    Ensures:
        - `git check-ignore` reports each of the three paths ignored inside the created tree.
        - The tracked file is not ignored.
        - A second call (reuse) and a second persona's tree leave each pattern in the exclude file exactly once.
        - The main checkout's working tree reports no change.

    Raises:
        - AssertionError when a path is not ignored or a pattern is written twice.
    """
    first  = create_worktree( main, tmp_path / "trees", PERSONA )
    path   = Path( first[ "path" ] )
    ignored = lambda name: subprocess.run( [ "git", "-C", str( path ), "check-ignore", "-q", name ] ).returncode == 0
    assert ignored( "AGENTS.md" ) and ignored( ".agents/agents/implementer.md" ) and ignored( ".claude/settings.json" ) and ignored( ".claude/settings.local.json" )
    assert not ignored( "tracked.txt" )
    create_worktree( main, tmp_path / "trees", PERSONA )
    create_worktree( main, tmp_path / "trees", "cd34ab12" )
    exclude = Path( git( path, "rev-parse", "--git-path", "info/exclude" ).strip() )
    lines   = exclude.read_text().splitlines()
    assert all( lines.count( pattern ) == 1 for pattern in worktree.EXCLUDED_PATTERNS )
    assert git( main, "status", "--porcelain" ) == ""


def test_an_exclude_file_without_a_final_newline_keeps_its_last_line_intact( main, tmp_path ):
    """
    Verify an exclude line with no trailing newline is not fused with the first added pattern.

    Requires:
        - main is a scratch git checkout with one commit; tmp_path is a writable directory.

    Ensures:
        - The old line survives as its own line and every pattern is present once.

    Raises:
        - AssertionError when lines are fused or a pattern is missing.
    """
    exclude = Path( git( main, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude" ).strip() )
    exclude.parent.mkdir( parents=True, exist_ok=True )
    exclude.write_text( "scratch.tmp" )
    create_worktree( main, tmp_path / "trees", PERSONA )
    lines = exclude.read_text().splitlines()
    assert "scratch.tmp" in lines and all( lines.count( pattern ) == 1 for pattern in worktree.EXCLUDED_PATTERNS )


def test_a_record_with_no_steps_listed_is_info_and_a_missing_status_is_not_a_refusal():
    """
    Verify find_record_level treats an absent or None `setup` as no steps.

    Requires:
        - nothing

    Ensures:
        - returns info for `setup` None or absent and no refusal; returns alert for a refusal with `setup` None.

    Raises:
        - AssertionError when the level differs.
    """
    assert find_record_level( { "status": "reused", "setup": None } ) == "info"
    assert find_record_level( { "status": "reused" } ) == "info"
    assert find_record_level( { "status": "refused", "setup": None } ) == "alert"


def test_a_setup_step_with_a_nonzero_negative_or_missing_exit_code_is_an_alert():
    """
    Verify find_record_level reads any exit code other than 0 as a failed step.

    Requires:
        - nothing

    Ensures:
        - alert for exit code 1, -9 (killed by a signal) and an absent `exit_code`; info when every step exits 0.

    Raises:
        - AssertionError when the level differs.
    """
    assert find_record_level( { "status": "created", "setup": [ { "exit_code": 0 } ] } ) == "info"
    assert find_record_level( { "status": "created", "setup": [ { "exit_code": 1 } ] } ) == "alert"
    assert find_record_level( { "status": "created", "setup": [ { "exit_code": -9 } ] } ) == "alert"
    assert find_record_level( { "status": "created", "setup": [ { "command": "make" } ] } ) == "alert"


def record_directories( monkeypatch ):
    """Wrap `worktree.run_git` and `subprocess.run` to record each directory a program is started in; returns the list."""
    seen, real_git, real_run = [], worktree.run_git, subprocess.run
    def recording_git( directory, *arguments ):
        """Record, then run git."""
        seen.append( Path( directory ) )
        return real_git( directory, *arguments )
    def recording_run( command, *args, **kwargs ):
        """Record the working directory a setup step runs in, then run it."""
        if kwargs.get( "cwd" ) is not None: seen.append( Path( kwargs[ "cwd" ] ) )
        return real_run( command, *args, **kwargs )
    monkeypatch.setattr( worktree, "run_git", recording_git )
    monkeypatch.setattr( worktree.subprocess, "run", recording_run )
    return seen


def test_no_git_is_started_in_a_persona_tree_for_a_created_or_a_reused_tree( main, tmp_path, monkeypatch ):
    """
    TG-Git-5: git runs in the main checkout only, on creation and on reuse.

    Ensures:
        - Every directory `run_git` is given is the main checkout; the status and base commit are as before.
    """
    seen    = record_directories( monkeypatch )
    created = create_worktree( main, tmp_path / "trees", PERSONA )
    reused  = create_worktree( main, tmp_path / "trees", PERSONA )
    tree    = Path( created[ "path" ] )
    assert ( created[ "status" ], reused[ "status" ] ) == ( "created", "reused" )
    assert seen and all( directory == main for directory in seen ), seen
    assert tree not in seen
    assert created[ "base_commit" ] == reused[ "base_commit" ] == git( main, "rev-parse", "HEAD" ).strip()


def test_a_setup_step_that_moves_head_is_reflected_in_the_base_commit( main, tmp_path ):
    """TG-Git-6: the base commit is read after the setup steps, from the main checkout's list of worktrees."""
    before = git( main, "rev-parse", "HEAD" ).strip()
    step   = "git -c user.email=t@example.invalid -c user.name=t commit -q --allow-empty -m moved"
    result = create_worktree( main, tmp_path / "trees", PERSONA, setup=( step, ) )
    moved  = git( result[ "path" ], "rev-parse", "HEAD" ).strip()
    assert moved != before and result[ "base_commit" ] == moved


def test_the_base_commit_of_a_tree_the_list_does_not_name_is_the_empty_string( main, tmp_path ):
    """TG-Git-7: `find_base_commit` of an unlisted path is empty; of the main checkout it is main's HEAD."""
    assert worktree.find_base_commit( main, tmp_path / "nowhere" ) == ""
    assert worktree.find_base_commit( main, main.resolve() ) == git( main, "rev-parse", "HEAD" ).strip()


def test_append_exclude_patterns_takes_the_main_checkout_and_writes_the_shared_file_once( main ):
    """TG-Git-8: the first call appends the three lines to the common folder's `info/exclude`; a second appends nothing."""
    first  = worktree.append_exclude_patterns( main )
    exclude = main / ".git" / "info" / "exclude"
    assert first == list( worktree.EXCLUDED_PATTERNS ) and worktree.append_exclude_patterns( main ) == []
    assert all( exclude.read_text().splitlines().count( pattern ) == 1 for pattern in worktree.EXCLUDED_PATTERNS )
