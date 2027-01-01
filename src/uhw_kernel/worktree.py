"""
Manage one private git working tree per persona outside every repository.

Each tree lives at `<worktree_root>/<repository>/<persona_id>`, detached at the main
checkout's `HEAD` and locked as `lupin-persona:<persona_id>`. The tree outlives the
process across re-spins, hibernation, and engine changes; only dismissal removes it.
This module runs before provisioning, uses the standard library only, and never modifies
the main checkout's working tree.
"""
import asyncio
import contextlib
import os
import re
import signal
import subprocess
from pathlib import Path

PERSONA_ID_PATTERN  = re.compile( r"^[0-9a-f]{8}$" )
LOCK_REASON_PREFIX  = "lupin-persona:"
STATUS_CREATED      = "created"
STATUS_REUSED       = "reused"
STATUS_REFUSED      = "refused"
LEVEL_INFO          = "info"
LEVEL_ALERT         = "alert"
SETUP_LIMIT_SECONDS = 600      # Not ruled: how long one setup command may run before its process group is killed
EXCLUDED_PATTERNS   = ( "AGENTS.md", ".agents/", ".lupin/", "/.agent/", "/_agents/", "/_agent/", ".claude/settings*.json" )


def run_git( directory, *arguments ):
    """
    Run git in the given directory and return the completed process.

    Ensures:
        - Returns the completed process for `git -C <directory> <arguments>` with text output captured.
        - Does not raise on a non-zero exit status.

    Raises:
        - nothing
    """
    return subprocess.run( [ "git", "-C", str( directory ), *arguments ], capture_output=True, text=True )


def remove_empty_folders( folder, stop ):
    """
    Remove `folder` and its empty parent directories below `stop`.

    Ensures:
        - `folder` and each empty parent below `stop` is removed.
        - Stops at the first non-empty or unremovable directory.
        - `stop` and directories outside `stop` are not touched.

    Raises:
        - nothing
    """
    folder, stop = Path( folder ), Path( stop )
    while folder != stop and stop in folder.parents:
        try:    folder.rmdir()
        except OSError: return
        folder = folder.parent


def append_exclude_patterns( main ):
    """
    Add the kernel-written instruction files to the exclude file every tree shares.

    Requires:
        - `main` is a Path to the main checkout of the repository.

    Ensures:
        - Each line of `EXCLUDED_PATTERNS` is in `info/exclude` of the common git directory, which git reads for the main checkout and every linked tree.
        - Git is run in `main` only; no program is started in a persona's tree.
        - A line already present is not written again, so a second call changes nothing.
        - Returns the list of lines this call appended.
        - Writes nothing when git cannot name the common git directory.

    Raises:
        - OSError when the exclude file cannot be read or written.
    """
    located = run_git( main, "rev-parse", "--path-format=absolute", "--git-common-dir" )
    if located.returncode != 0: return []
    exclude_file = Path( located.stdout.strip() ) / "info" / "exclude"
    exclude_file.parent.mkdir( parents=True, exist_ok=True )
    present = exclude_file.read_text().splitlines() if exclude_file.exists() else []
    missing = [ pattern for pattern in EXCLUDED_PATTERNS if pattern not in present ]
    if missing:
        separator = "\n" if exclude_file.exists() and exclude_file.read_text() and not exclude_file.read_text().endswith( "\n" ) else ""
        with exclude_file.open( "a" ) as handle: handle.write( separator + "\n".join( missing ) + "\n" )
    return missing


def find_base_commit( main, path ):
    """
    Return the commit a worktree stands at, read from the main checkout's list of worktrees.

    Requires:
        - `main` is a Path to the main checkout; `path` is the resolved Path of a worktree.

    Ensures:
        - Returns the `HEAD` commit that the main checkout's `git worktree list --porcelain` gives for `path`, read now.
        - Returns the empty string when the list does not name `path` or git fails.
        - Git is run in `main` only; no program is started in the worktree.

    Raises:
        - nothing
    """
    listed, current = run_git( main, "worktree", "list", "--porcelain" ).stdout.splitlines(), None
    for line in listed:
        if line.startswith( "worktree " ): current = line[ len( "worktree " ): ]
        elif line.startswith( "HEAD " ) and current == str( path ): return line[ len( "HEAD " ): ].strip()
    return ""


async def run_setup_command( words, path, limit ):
    """
    Run one setup command as a process of its own, awaited on the event loop.

    Requires:
        - words is the program and its arguments; path is the worktree; limit is seconds.

    Ensures:
        - Returns the exit code once the program ends; the loop serves everything else meanwhile.
        - The program leads a process group of its own, reads nothing and has its output dropped.
        - The whole group is killed when the program ends, at the limit and when the wait is cancelled; at the limit None is returned.
        - A child that left the group, as by `setsid`, is not reached: with no box it lives on.

    Raises:
        - OSError when the program cannot be started
    """
    process = await asyncio.create_subprocess_exec( *words, cwd=path, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL,
                                                    stderr=asyncio.subprocess.DEVNULL, start_new_session=True )
    try: return await asyncio.wait_for( process.wait(), limit )
    except asyncio.TimeoutError: return None
    finally:
        with contextlib.suppress( ProcessLookupError ): os.killpg( process.pid, signal.SIGKILL )
        if process.returncode is None: await process.wait()


async def run_setup_commands( path, commands, box=None, limit=SETUP_LIMIT_SECONDS ):
    """
    Run a project's setup commands in a worktree, inside the box when one is given.

    Requires:
        - path is the worktree; commands is a sequence of shell commands.
        - box is None, or the function that boxes a list of words; limit is the seconds one command may run.

    Ensures:
        - The commands run one after another, each by `run_setup_command`.
        - With no box each command runs in `/bin/sh`; with one it is boxed as `sh -c <command>` and only the boxed words are run.
        - Returns one `{ command, exit_code }` for each, in order; a nonzero exit stops nothing.
        - A command the box refuses, or whose boxed words cannot be started, is not run: `{ command, exit_code: None, refused }`.
        - A command killed at the limit is `{ command, exit_code: None, limit_seconds }`.

    Raises:
        - nothing with a box; OSError with none, when the shell cannot be started
    """
    steps = []
    for command in commands:
        try:
            words = [ "/bin/sh", "-c", command ] if box is None else box( [ "sh", "-c", command ] )
            code  = await run_setup_command( words, path, limit )
        except Exception as problem:            # Not ruled (detail 390): a command the box refuses is a failed step, and the spawn goes on
            if box is None: raise
            steps.append( { "command": command, "exit_code": None, "refused": " ".join( str( problem ).split() ) } )
            continue
        step = { "command": command, "exit_code": code }
        if code is None: step[ "limit_seconds" ] = limit                # Not ruled: the record of a step killed at the limit
        steps.append( step )
    return steps


def create_worktree( main,worktree_root, persona_id, setup=() ):
    """
    Create or reuse a locked git worktree for a persona and run its setup commands.

    Requires:
        - `main` is a Path to a git main checkout; `worktree_root` is an expanded Path.
        - `persona_id` is an eight-digit hex string.
        - `setup` is a sequence of shell commands to run in the worktree.

    Ensures:
        - Returns a dict with `path`, `status` (`created`, `reused`, or `refused`), `setup`, and optional `reason` and `base_commit`.
        - Leaves the main checkout's working tree untouched.
        - On `created`, detaches `<worktree_root>/<repository>/<persona_id>` at main's `HEAD`, locks it as `lupin-persona:<persona_id>`, and sets `base_commit` to that `HEAD`.
        - Runs git in `main` only, never in the persona's tree; `base_commit` is read after the setup steps from the main checkout's list of worktrees, and is the empty string when that list does not name the tree.
        - On `reused`, keeps an existing worktree of this repository at that path and locks it again.
        - Refuses on an invalid `persona_id`, an occupied non-worktree path, or a failed `git worktree add`.
        - On `refused`, leaves nothing behind, including folders created during this call.
        - Records each setup command's exit code as `{command, exit_code}` without failing the worktree on nonzero exits.

    Raises:
        - nothing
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
    append_exclude_patterns( main )
    steps = [ { "command": command, "exit_code": subprocess.run( command, shell=True, cwd=path, capture_output=True ).returncode } for command in setup ]
    return { "path": str( path ), "status": status, "base_commit": find_base_commit( main, path ), "setup": steps }


def find_record_level( result ):
    """
    Return the level of a `provision.worktree` record.

    Requires:
        - result is what `create_worktree` returned, or the `data` of a `provision.worktree` record; `setup`, when absent or None, counts as no steps

    Ensures:
        - returns `alert` when the tree was refused or a setup step failed, else `info`: the level of the persona's
          `provision.worktree` record (fleet spec, Section 14); the log mapper reads this one rule

    Raises:
        - nothing
    """
    failed = any( step.get( "exit_code" ) != 0 for step in result.get( "setup" ) or [] )
    return LEVEL_ALERT if result.get( "status" ) == STATUS_REFUSED or failed else LEVEL_INFO


def build_record_fields( result ):
    """
    Build the field dict for a `provision.worktree` record.

    Requires:
        - `result` is a mapping containing `path`, `status`, and `setup`.

    Ensures:
        - Returns a dict with keys `path`, `status`, `base_commit`, and `setup`.
        - Sets `base_commit` to `None` when absent, such as for a refused tree.

    Raises:
        - KeyError when `result` lacks `path`, `status`, or `setup`.
    """
    return { "path": result[ "path" ], "status": result[ "status" ], "base_commit": result.get( "base_commit" ), "setup": result[ "setup" ] }
