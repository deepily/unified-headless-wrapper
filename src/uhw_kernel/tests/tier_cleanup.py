"""
The test VM tier's own cleanup: it empties the run's pytest base temp when the run ends.

A test VM test clones lupin's checkout into its own folder, and the kernel cuts each persona's worktree there (`lupin_clone.py`).
The clone is about 170 MB and each tree about 166 MB. Nothing removed them, so a run left about 13 GB under `/tmp/pytest-of-<user>`.
Every tree a test VM test makes lives under that run's base temp.
Emptying the base temp removes the clone, the trees, and the git records of the trees, which are kept inside the clone.

Only a run's own, default base temp is emptied. It is the folder pytest numbered for this run, owned by this user, and not a link.
It is emptied only when a test VM test ran. A run given `--basetemp` names a folder that is not ours to judge, so it is left as it is.
"""
import os
import shutil
import stat
from pathlib import Path

import pytest

RAN_TESTVM_KEY     = pytest.StashKey[ bool ]()
USER_FOLDER_PREFIX = "pytest-of-"


def read_run_folder( config ):
    """
    Return the run's own base temp folder and why it is not ours to empty.

    Requires:
        - config is the pytest `Config` of the run

    Ensures:
        - returns ( folder, "" ) only when the folder is a real folder, not a link, owned by this user, whose parent is a `pytest-of-<name>` folder
        - otherwise returns ( None, reason ), the reason naming the run's `--basetemp`, the missing base temp, or the guard that refused it
        - makes the run's base temp when the run has not made one yet, as `getbasetemp` does; changes nothing else
    """
    if config.option.basetemp is not None: return None, f"the run was given --basetemp={config.option.basetemp}"
    factory = config._tmp_path_factory if hasattr( config, "_tmp_path_factory" ) else None
    if factory is None: return None, "this pytest has no `_tmp_path_factory`, so the run's base temp could not be found"
    folder = Path( factory.getbasetemp() )
    if folder.is_symlink() or not folder.is_dir(): return None, f"{folder} is a link or not a folder"
    if not folder.parent.name.startswith( USER_FOLDER_PREFIX ) or folder.parent.is_symlink(): return None, f"{folder} is not inside a `{USER_FOLDER_PREFIX}<name>` folder"
    if folder.stat().st_uid != os.getuid(): return None, f"{folder} is not owned by this user"
    return folder, ""


def make_writable( function, path, error ):
    """
    Make the entry's folder and the entry writable, then try the removal once more.

    Requires:
        - arguments are those `shutil.rmtree` gives its error handler

    Ensures:
        - a path that is a link is never followed; a file or folder that still cannot be removed is left, not raised
    """
    try:
        os.chmod( Path( path ).parent, stat.S_IRWXU )
        if not os.path.islink( path ): os.chmod( path, stat.S_IRWXU )
        function( path )
    except OSError:
        pass


def empty_folder( folder ):
    """
    Remove everything inside a folder and keep the folder.

    Requires:
        - folder is an existing folder this run owns (`read_run_folder`)

    Ensures:
        - every entry directly inside is removed; a link is removed itself and never followed, so nothing it points to is touched
        - returns the names of the entries that could not be removed, empty when all went
    """
    left = []
    for entry in Path( folder ).iterdir():
        try:
            if entry.is_symlink() or not entry.is_dir(): entry.unlink()
            else:                                         shutil.rmtree( entry, onerror=make_writable )
        except OSError:
            pass
        if os.path.lexists( entry ): left.append( entry.name )
    return left


def note_testvm_ran( item ):
    """
    Record on the run that a test VM test is about to run.

    Ensures:
        - the run's stash says so when the item carries the `testvm` mark; any other item changes nothing
    """
    if item.get_closest_marker( "testvm" ) is not None: item.config.stash[ RAN_TESTVM_KEY ] = True


def clean_tier_folder( config ):
    """
    Empty the run's own base temp when a test VM test ran in it.

    Ensures:
        - does nothing for a run in which no test VM test ran, so the unit tier is unchanged
        - otherwise empties the folder `read_run_folder` names, and says in the terminal what it removed and what it could not
        - when `read_run_folder` names no folder, says in one terminal line that the folder was left and why
        - runs after every test's teardown, so the host guard has already checked and reported any leak
    """
    if not config.stash.get( RAN_TESTVM_KEY, False ): return
    folder, reason = read_run_folder( config )
    if folder is None:
        print( f"\ntest VM tier: left the run's base temp as it was: {reason}" )
        return
    left = empty_folder( folder )
    print( f"\ntest VM tier: emptied {folder}" + ( f"; could not remove {', '.join( left )}" if left else "" ) )
