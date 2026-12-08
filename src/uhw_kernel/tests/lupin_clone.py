"""
A local clone of lupin's checkout for each test VM test that starts a kernel.

Rick ruled open decision 12 as option a. A test kernel cuts each persona's tree from its main checkout, which defaults to `LUPIN_ROOT`.
It also spills its reply documents under `LUPIN_ROOT/io`. So every test VM test starts its kernel on a clone in its own folder.
A plain-process kernel gets `LUPIN_ROOT=<clone>` in its environment.
A kernel under the unit gets it through `install-lupin-kernel.sh`, which renders `Environment=LUPIN_ROOT=` from its own environment.

The clone is `git clone --local --shared`, though the ruling names `git clone --local`.
On the test VM the deployed tree's objects belong to another user, so the hard links of `--local` are refused.
And `--no-hardlinks` copies 3.2 GB in about 23 seconds per clone.
With `--shared` the clone reads the source's objects through `objects/info/alternates`: about 2 seconds and 170 MB.
Like `--local`, it writes nothing in the source. The flag is open to planning (`.scratch/k7-clone/report.md`).

Nothing here writes under the source checkout: the clone and the settings copy only read it.
And `read_checkout_state` runs `git status` with `--no-optional-locks`, so git does not refresh the source's index.
"""
import contextlib
import os
import shutil
import subprocess
from pathlib import Path

from uhw_kernel.tests.start_support import LAUNCH_VALUE, LUPIN_CHECKOUT, replace_setting

CLONE_FLAGS          = ( "--local", "--shared" )
SETTINGS_FILES       = ( "src/conf/lupin-app.ini", "src/conf/lupin-app-splainer.ini" )
DOCUMENT_FOLDERS     = ( "io/tmp", "io/write-ups" )
WORKTREE_ROOT_NAME   = "kernel fleet worktree root"
CLONE_NAME           = "lupin"
TREES_NAME           = "trees"
GIT_SECONDS          = 300
WORKTREE_PATH_PREFIX = "worktree "


def write_clone_git_configuration( work, source ):
    """
    Write a git configuration of the test's own that names the source checkout safe.

    The deployed tree is owned by another user. The host's global configuration names its folder safe, but not its `.git`.
    That `.git` is the path `git clone` opens, and git 2.34 reads `safe.directory` only from a global or system file.
    So the clone alone runs with `GIT_CONFIG_GLOBAL` naming this file. The host's own configuration is never written.

    Requires:
        - work is an existing folder owned by the test.
        - source is the path of the checkout to clone.

    Ensures:
        - Returns the path of a file under work holding `safe.directory` for the source and for its `.git`.

    Raises:
        - OSError when the file cannot be written.
    """
    path = Path( work ) / "clone-git-configuration"
    path.write_text( f"[safe]\n\tdirectory = {source}\n\tdirectory = {source}/.git\n", encoding="utf-8" )
    return path


def clone_lupin_checkout( work, source=LUPIN_CHECKOUT, edits=None ):
    """
    Clone lupin's checkout into the test's folder and copy its settings files over the clone.

    Requires:
        - work is a folder owned by the test, without a `lupin` or `trees` entry.
        - source is a git checkout holding both files of SETTINGS_FILES.
        - edits maps setting names to new values, or None to remove a setting, for the clone's settings copy.

    Ensures:
        - Returns the clone's path, `<work>/lupin`, a git checkout at the source's `HEAD` whose objects are read from the source.
        - The clone's two settings files are byte copies of the source's working files, including changes not committed.
        - `kernel fleet worktree root` in the copy names `<work>/trees`, so the personas' trees go with the test's folder; edits
          are applied after it.
        - The clone holds both documents folders, `io/tmp` and `io/write-ups`.
        - Writes nothing under source.

    Raises:
        - subprocess.CalledProcessError when `git clone` fails.
        - FileNotFoundError when a settings file is absent from source.
    """
    work, source = Path( work ), Path( source )
    work.mkdir( parents=True, exist_ok=True )
    clone         = work / CLONE_NAME
    configuration = write_clone_git_configuration( work, source )
    subprocess.run( [ "git", "clone", "-q", *CLONE_FLAGS, str( source ), str( clone ) ], check=True, capture_output=True, text=True,
                    timeout=GIT_SECONDS, env={ **os.environ, "GIT_CONFIG_GLOBAL": str( configuration ) } )
    for relative in SETTINGS_FILES:
        shutil.copyfile( source / relative, clone / relative )
    settings = { WORKTREE_ROOT_NAME: str( work / TREES_NAME ), **( edits or {} ) }
    ini_path = clone / SETTINGS_FILES[ 0 ]
    ini      = ini_path.read_text( encoding="utf-8" )
    for name, value in settings.items():
        ini = replace_setting( ini, name, value )
    ini_path.write_text( ini, encoding="utf-8" )
    for relative in DOCUMENT_FOLDERS:
        ( clone / relative ).mkdir( parents=True, exist_ok=True )
    return clone


def build_clone_environment( clone ):
    """
    Return the two variables a kernel started on the clone needs.

    Requires:
        - clone is the path `clone_lupin_checkout` returned.

    Ensures:
        - Returns a dict with `LUPIN_ROOT` naming the clone and `LUPIN_CONFIG_MGR_CLI_ARGS` naming its settings under `Lupin: Testing`.
        - Is the same environment the installer is run with for a kernel under the unit.
    """
    return { "LUPIN_ROOT": str( clone ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }


def read_checkout_state( checkout ):
    """
    Read what a test could change in a checkout: its files' status and its worktrees' paths.

    A deploy moves the HEAD or branch of a worktree while a test runs; that is not a test writing the checkout.
    So only the `worktree <path>` lines of the listing are kept: a tree added or removed shows, a HEAD that moves does not.

    Requires:
        - checkout is a git checkout this user may read (lupin's is named safe by the host's global configuration).

    Ensures:
        - Returns a tuple of the output of `git status --porcelain` and the `worktree <path>` lines of
          `git worktree list --porcelain`, one per line; the `HEAD`, `branch`, `detached`, `locked` and `prunable` lines are dropped.
        - Runs `git status` with `--no-optional-locks`, so the checkout's index is not refreshed and nothing is written.

    Raises:
        - subprocess.CalledProcessError when either command fails.
    """
    status    = subprocess.run( [ "git", "--no-optional-locks", "-C", str( checkout ), "status", "--porcelain" ],
                                check=True, capture_output=True, text=True, timeout=GIT_SECONDS ).stdout
    worktrees = subprocess.run( [ "git", "--no-optional-locks", "-C", str( checkout ), "worktree", "list", "--porcelain" ],
                                check=True, capture_output=True, text=True, timeout=GIT_SECONDS ).stdout
    paths     = "".join( line + "\n" for line in worktrees.splitlines() if line.startswith( WORKTREE_PATH_PREFIX ) )
    return status, paths


def describe_state_change( before, after ):
    """
    Describe how a checkout's state changed, line by line.

    Requires:
        - before and after are tuples `read_checkout_state` returned.

    Ensures:
        - Returns an empty string when both are equal.
        - Otherwise returns one line per added or removed line, prefixed `status +`, `status -`, `worktree +` or `worktree -`.
    """
    lines = []
    for label, old, new in ( ( "status", before[ 0 ], after[ 0 ] ), ( "worktree", before[ 1 ], after[ 1 ] ) ):
        old_lines, new_lines = old.splitlines(), new.splitlines()
        lines += [ f"{label} + {line}" for line in new_lines if line not in old_lines ]
        lines += [ f"{label} - {line}" for line in old_lines if line not in new_lines ]
    return "\n".join( lines )


@contextlib.contextmanager
def require_checkout_unchanged( checkout=LUPIN_CHECKOUT ):
    """
    Assert that a checkout's status and worktrees are the same after the block as before it.

    Requires:
        - checkout is a git checkout this user may read.

    Ensures:
        - Reads the checkout's state on entry and again when the block ends without an exception.
        - Leaves an exception raised in the block to propagate unchanged.

    Raises:
        - AssertionError naming every changed line when the state differs.
    """
    before = read_checkout_state( checkout )
    yield
    change = describe_state_change( before, read_checkout_state( checkout ) )
    assert not change, f"the run changed {checkout}:\n{change}"
