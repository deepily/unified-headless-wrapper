"""One private working tree for each persona, outside every repository (fleet spec, Section 6; D59 part 3).

It replaces lupin's `cosa/utils/seat_worktree.py` (`provision_seat_worktree`) and `scripts/provision-seat-worktree.sh`, which the
fleet spec puts on the deletion list. The tree is `<worktree_root>/<repository>/<persona_id>`, made detached at the main
checkout's `HEAD` and locked `lupin-persona:<persona_id>`. It outlives the process: a re-spin, a hibernation and an engine change
keep it; only a dismissal touches it. Runs before provisioning. Standard library only; the main checkout's working tree is never touched.

Reference code of the fleet spec's Section 6, copied and renamed: `_git` is `run_git`.
"""
import os
import re
import subprocess
from pathlib import Path

PERSONA_ID_PATTERN = re.compile( r"^[0-9a-f]{8}$" )
LOCK_REASON_PREFIX = "lupin-persona:"
STATUS_CREATED     = "created"
STATUS_REUSED      = "reused"
STATUS_REFUSED     = "refused"
LEVEL_INFO         = "info"
LEVEL_ALERT        = "alert"


def run_git( directory, *arguments ):
    """Ensures: the finished `git -C <directory> <arguments>` with its text output captured; never raises for a failing command."""
    return subprocess.run( [ "git", "-C", str( directory ), *arguments ], capture_output=True, text=True )


def remove_empty_folders( folder, stop ):
    """Ensures: `folder` and each parent below `stop` is removed while it is empty; nothing else is touched."""
    folder, stop = Path( folder ), Path( stop )
    while folder != stop and stop in folder.parents:
        try:    folder.rmdir()
        except OSError: return
        folder = folder.parent


def create_worktree( main, worktree_root, persona_id, setup=() ):
    """
    Requires:
        - main is a git main checkout (a Path); worktree_root is a full path (a Path), `~` already expanded
        - persona_id is eight hex digits (the persona's id)
        - setup is a sequence of shell commands, the project's `worktree_setup:` (they run in the tree)

    Ensures:
        - returns `{ path, status: created | reused | refused, reason?, base_commit?, setup: [ { command, exit_code } ] }`
        - never raises; the main checkout's working tree is untouched
        - created: the tree is `<worktree_root>/<repository>/<persona_id>`, detached at the main checkout's `HEAD` and locked
          `lupin-persona:<persona_id>`; its `base_commit` is that `HEAD`
        - reused: a tree already listed for this repository at that path is kept and locked again (already locked is no failure)
        - refused: a path that exists and is no tree of this repository, a failed `git worktree add`, or an id that is not
          eight hex digits; a refused tree leaves nothing behind, not even a folder this call made
        - each setup step's exit code is recorded; a failing step does not fail the tree (the caller writes it at alert)
    """
    main, worktree_root = Path( main ), Path( worktree_root )
    if not PERSONA_ID_PATTERN.match( str( persona_id ) ):
        return { "path": None, "status": STATUS_REFUSED, "reason": f"persona id {persona_id!r} is not eight hex digits", "setup": [] }
    path   = ( worktree_root / main.name / persona_id ).resolve()
    listed = run_git( main, "worktree", "list", "--porcelain" ).stdout.splitlines()
    if f"worktree {path}" in listed:
        status = STATUS_REUSED
    elif path.exists():
        return { "path": str( path ), "status": STATUS_REFUSED, "reason": "path exists and is not a worktree of this repository", "setup": [] }
    else:
        existing = path.parent
        while not existing.exists(): existing = existing.parent                  # the folders this call is about to make lie below this one
        path.parent.mkdir( parents=True, exist_ok=True )
        added = run_git( main, "worktree", "add", "--detach", str( path ), "HEAD" )
        if added.returncode != 0:
            remove_empty_folders( path.parent, existing )
            return { "path": str( path ), "status": STATUS_REFUSED, "reason": added.stderr.strip(), "setup": [] }
        status = STATUS_CREATED
    run_git( main, "worktree", "lock", "--reason", f"{LOCK_REASON_PREFIX}{persona_id}", str( path ) )     # already locked is not a failure
    steps = [ { "command": command, "exit_code": subprocess.run( command, shell=True, cwd=path, capture_output=True ).returncode } for command in setup ]
    return { "path": str( path ), "status": status, "base_commit": run_git( path, "rev-parse", "HEAD" ).stdout.strip(), "setup": steps }


def find_record_level( result ):
    """
    Requires:
        - result is what `create_worktree` returned

    Ensures:
        - returns `alert` when the tree was refused or a setup step failed, else `info`: the level of the persona's
          `provision.worktree` record (fleet spec, Section 14)
    """
    if result[ "status" ] == STATUS_REFUSED or any( step[ "exit_code" ] != 0 for step in result[ "setup" ] ): return LEVEL_ALERT
    return LEVEL_INFO


def build_record_fields( result ):
    """Ensures: the fields of `provision.worktree`: `{ path, status, base_commit, setup }`, the commit None for a refused tree."""
    return { "path": result[ "path" ], "status": result[ "status" ], "base_commit": result.get( "base_commit" ), "setup": result[ "setup" ] }
