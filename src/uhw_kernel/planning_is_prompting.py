"""
The pinned planning-is-prompting checkout on this host: its lock, its files and the pin.

One checkout per host stands at `<home>/.lupin/planning-is-prompting`. Its commit is named by the lock
beside the kernel's files. A launch only reads, and never fetches or checks out. The operator's
`lupin planning-is-prompting pin` does both.
"""
import json
import os
import re
import subprocess

from uhw_kernel.kernel_clock import format_time
from uhw_kernel.launch import write_launch_files
from uhw_kernel.skill_files import PinError
from uhw_kernel.worktree import run_git

CHECKOUT_FOLDER = os.path.join( ".lupin", "planning-is-prompting" )
LOCK_PATH       = os.path.join( ".lupin", "kernel", "planning-is-prompting.lock" )
COMMIT_PATTERN  = re.compile( r"^[0-9a-f]{40}$" )
LINK_MODE       = "120000 "      # git's mode of a symbolic link, whose content is its target's path


def check_checkout( checkout ):
    """
    Require that the path is the top of a git checkout of its own.

    Requires:
        - checkout is the path of a folder that may not exist.

    Ensures:
        - Returns nothing for the top folder of a checkout; a folder inside some other repository does not count.

    Raises:
        - PinError naming the checkout when it is missing or is no git checkout.
    """
    if not os.path.isdir( checkout ): raise PinError( f"no planning-is-prompting checkout at {checkout}" )
    top = run_git( checkout, "rev-parse", "--show-toplevel" )
    if top.returncode != 0 or os.path.realpath( top.stdout.strip() ) != os.path.realpath( checkout ):
        raise PinError( f"the planning-is-prompting folder {checkout} is not a git checkout" )


def read_pinned_commit( home ):
    """
    Return the commit every launch reads PiP's files by.

    Requires:
        - home is the kernel account's home folder.

    Ensures:
        - Returns the lock's 40 hex digits when the checkout's `HEAD` is that commit.
        - Writes, fetches and checks out nothing.

    Raises:
        - PinError naming which: the lock is missing or unreadable, the checkout is missing, or `HEAD` is another commit.
    """
    lock, checkout = os.path.join( home, LOCK_PATH ), os.path.join( home, CHECKOUT_FOLDER )
    try:
        with open( lock, encoding="utf-8" ) as handle: commit = json.load( handle )[ "commit" ]
    except FileNotFoundError: raise PinError( f"no planning-is-prompting lock at {lock}" ) from None
    except ( OSError, ValueError, KeyError, TypeError, RecursionError ): raise PinError( f"the planning-is-prompting lock {lock} cannot be read" ) from None
    if not isinstance( commit, str ) or not COMMIT_PATTERN.match( commit ): raise PinError( f"the planning-is-prompting lock {lock} names no commit" )
    check_checkout( checkout )
    head = run_git( checkout, "rev-parse", "--verify", "HEAD" ).stdout.strip()
    if head != commit: raise PinError( f"the planning-is-prompting checkout {checkout} is not at the lock's commit {commit}: its HEAD is {head or 'no commit'}" )
    return commit


def read_pinned_file( home, commit, path ):
    """
    Read one of PiP's files as the commit holds it, whatever the working file says.

    Requires:
        - commit is what `read_pinned_commit` returned; path is relative to the checkout.

    Ensures:
        - Returns the text of `<commit>:<path>`, its bytes decoded as UTF-8 with no newline changed.

    Raises:
        - PinError naming the path when the commit holds no such file, holds a symbolic link there, or it is not UTF-8 text.
    """
    listed = run_git( os.path.join( home, CHECKOUT_FOLDER ), "ls-tree", commit, "--", path )
    if listed.stdout.startswith( LINK_MODE ): raise PinError( f"planning-is-prompting's {path} at {commit} is a symbolic link, not a file" )
    shown = subprocess.run( [ "git", "-C", os.path.join( home, CHECKOUT_FOLDER ), "cat-file", "blob", f"{commit}:{path}" ], capture_output=True )   # not `run_git`, whose text mode changes newlines
    if shown.returncode != 0: raise PinError( f"planning-is-prompting at {commit} holds no {path}" )
    try: return shown.stdout.decode( "utf-8" )
    except UnicodeDecodeError: raise PinError( f"planning-is-prompting's {path} at {commit} is not UTF-8 text" ) from None


def pin_commit( home, argument, login, seconds, zone ):
    """
    Fetch in the pinned checkout, check out the named commit and rewrite the lock.

    Requires:
        - home is the operator's home folder; argument is a commit id, a short one or a branch; login is the operator's login.
        - seconds is seconds since the epoch; zone is the application's ZoneInfo.

    Ensures:
        - A branch name means the branch as just fetched from `origin`, when `origin` has it.
        - The checkout is made first and the lock written last, so a failure between them leaves the two disagreeing.
        - The lock is `{ commit, pinned_at, pinned_by }`, `commit` the full id and `pinned_at` ISO 8601 in the application's zone with its offset.
        - Returns the full commit id.

    Raises:
        - PinError when the checkout is missing or modified, the fetch or the checkout fails, or the checkout holds no such commit.
        - OSError when the lock cannot be written.
    """
    checkout = os.path.join( home, CHECKOUT_FOLDER )
    check_checkout( checkout )
    status = run_git( checkout, "status", "--porcelain" )
    if status.returncode != 0: raise PinError( f"git cannot read the state of {checkout}" )
    if status.stdout.strip(): raise PinError( f"the planning-is-prompting checkout {checkout} is modified; nothing was pinned" )
    if run_git( checkout, "fetch", "--tags", "--prune" ).returncode != 0: raise PinError( f"the fetch in {checkout} failed; nothing was pinned" )   # git's own words may carry the remote's address
    for name in ( f"refs/remotes/origin/{argument}", argument ):
        found = run_git( checkout, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}" )
        if found.returncode == 0: break
    else: raise PinError( f"the planning-is-prompting checkout {checkout} holds no commit {argument}" )
    commit = found.stdout.strip()
    if run_git( checkout, "checkout", "--quiet", "--detach", commit ).returncode != 0: raise PinError( f"git could not check out {commit} in {checkout}" )
    pinned_at = format_time( seconds, zone )          # waits for planning: detail 390 orders UTC, the kernel's clock rule allows no UTC write
    record = { "commit": commit, "pinned_at": pinned_at, "pinned_by": login }
    write_launch_files( { os.path.join( home, LOCK_PATH ): json.dumps( record, indent=2 ) + "\n" } )
    return commit
