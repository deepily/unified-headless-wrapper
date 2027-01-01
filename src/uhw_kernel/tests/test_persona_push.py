"""
A boxed persona pushes from its detached tree and makes no local branch (AP7, detail 399).

The box line is the trust gate's real one, run by bubblewrap. The remote is a local bare repository:
no network, no credentials, no engine. It lies under `/tmp`, which every box may write, so this shows
nothing of a push over the network.
"""
import os
import shutil
import subprocess

import pytest

from uhw_kernel import gate_reader
from uhw_kernel.engine_account_host import make_shared_hook_file

box_line = pytest.importorskip( "uhw_trust_gate.box_line" )


def can_run_bubblewrap():
    """Ensures: returns True when bubblewrap makes a namespace on this host."""
    return shutil.which( "bwrap" ) is not None and subprocess.run( [ "bwrap", "--ro-bind", "/", "/", "true" ], capture_output=True, timeout=30 ).returncode == 0


pytestmark = pytest.mark.skipif( not can_run_bubblewrap(), reason="bubblewrap cannot run on this host" )


def build_environment( home ):
    """Ensures: returns an environment with no git variable, setting or sign-in of the caller's."""
    environment = { name: value for name, value in os.environ.items() if not name.startswith( "GIT_" ) }
    environment.update( HOME=str( home ), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_TERMINAL_PROMPT="0",
                        GIT_AUTHOR_NAME="probe", GIT_AUTHOR_EMAIL="probe@localhost", GIT_COMMITTER_NAME="probe", GIT_COMMITTER_EMAIL="probe@localhost" )
    return environment


def run_git( environment, folder, *words ):
    """Ensures: returns the finished git command run in `folder`, outside any box."""
    return subprocess.run( [ "git", "-C", str( folder ), *words ], env=environment, capture_output=True, text=True, timeout=30 )


def build_repositories( home_folder, remote ):
    """
    Ensures: returns ( environment, main checkout, detached linked worktree, box facts ).

    `remote` is made a bare repository and is the main checkout's `origin`.
    """
    home, main, tree = home_folder / "home", home_folder / "main", home_folder / "trees" / "persona"
    for folder in ( home / ".gemini" / "antigravity-cli", main, tree.parent ): folder.mkdir( parents=True )
    assert make_shared_hook_file( str( home ) ) is None                               # the kernel makes what the box holds and binds there
    environment = build_environment( home )
    for folder, words in ( ( home_folder, [ "init", "-q", "--bare", str( remote ) ] ),
                           ( main,        [ "init", "-q" ] ),
                           ( main,        [ "commit", "-q", "--allow-empty", "-m", "base" ] ),
                           ( main,        [ "remote", "add", "origin", str( remote ) ] ),
                           ( main,        [ "worktree", "add", "-q", "--detach", str( tree ) ] ) ):
        done = run_git( environment, folder, *words )
        assert done.returncode == 0, done.stderr
    facts = gate_reader.BoxFacts( str( tree ), str( main ), str( home / ".gemini" / "antigravity-cli" ), str( home ), "",
                                  ( str( home / ".gemini" / "config" ), ) )
    return environment, main, tree, facts


def run_boxed( environment, facts, tree, *words ):
    """Ensures: returns the finished git command run in the worktree inside the real box."""
    line = box_line.build_boxed_line( [ "git", "-C", str( tree ), *words ], facts )
    return subprocess.run( line, env=environment, capture_output=True, text=True, timeout=60 )


def list_branches( environment, repository ):
    """Ensures: returns the repository's local branch names."""
    return run_git( environment, repository, "for-each-ref", "--format=%(refname:short)", "refs/heads" ).stdout.split()


def test_a_boxed_persona_pushes_its_commit_to_a_branch_of_the_remote( home_folder, tmp_path ):
    """Ensures: a commit made in the box reaches the remote's new branch, and then moves it."""
    remote                         = tmp_path / "remote.git"
    environment, main, tree, facts = build_repositories( home_folder, remote )
    before                         = list_branches( environment, main )
    for message in ( "first", "second" ):
        committed = run_boxed( environment, facts, tree, "commit", "-q", "--allow-empty", "-m", message )
        assert committed.returncode == 0, committed.stderr
        pushed = run_boxed( environment, facts, tree, "push", "origin", "HEAD:refs/heads/persona-work" )
        assert pushed.returncode == 0, pushed.stderr
        head = run_git( environment, tree, "rev-parse", "HEAD" ).stdout
        assert run_git( environment, remote, "rev-parse", "refs/heads/persona-work" ).stdout == head
    assert list_branches( environment, main ) == before


@pytest.mark.parametrize( "words", [ ( "branch", "x" ), ( "checkout", "-b", "x" ), ( "switch", "-c", "x" ), ( "worktree", "add", "-b", "x", "sibling" ) ] )
def test_a_boxed_persona_makes_no_local_branch( home_folder, tmp_path, words ):
    """Ensures: each of the four forms fails in the box, and the branch is not there after it."""
    environment, main, tree, facts = build_repositories( home_folder, tmp_path / "remote.git" )
    made                           = run_boxed( environment, facts, tree, *words )
    assert made.returncode != 0 and "Read-only file system" in made.stderr, made.stderr
    assert "x" not in list_branches( environment, main )


def test_outside_the_box_the_same_repository_takes_a_branch( home_folder, tmp_path ):
    """Ensures: the refusals above are the box's and not the repository's."""
    environment, main, tree, _ = build_repositories( home_folder, tmp_path / "remote.git" )
    assert run_git( environment, tree, "branch", "x" ).returncode == 0
    assert "x" in list_branches( environment, main )
