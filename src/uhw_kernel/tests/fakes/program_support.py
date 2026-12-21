"""
A program file a test can install, replace and read the cache's key of.

The file is a shell script that runs the scripted engine and prints a version for `--version`.
A replacement is a new file renamed over the old one, so its inode is new.
The test sets the modified time itself with `os.utime`, because on a fast replace the same inode and the same second can recur.
"""
import os
import shlex
import shutil
import sys
from pathlib import Path

from uhw_kernel.vetting import build_program_key

ENGINE = Path( __file__ ).resolve().parent / "scripted_engine.py"
GIT    = shutil.which( "git" )          # found at import, before a test narrows its PATH to the programs folder


def install_program( folder, name, version, modified_time ):
    """
    Write an executable program file in `folder` that runs the scripted engine.

    Requires:
        - folder is a folder that exists; modified_time is seconds since the epoch

    Ensures:
        - the file is a new file (a new inode), executable, with its modified time set to `modified_time`
        - the folder also holds a link to the real `git`, since a vetting trial's `git init` finds it on the path a test narrows
        - returns its path as text

    Raises:
        - OSError when the file cannot be written
    """
    if GIT is not None and not ( Path( folder ) / "git" ).exists(): os.symlink( GIT, Path( folder ) / "git" )
    path    = Path( folder ) / name
    pending = Path( folder ) / ( name + ".new" )
    pending.write_text( f"#!/bin/sh\nSCRIPT_VERSION={shlex.quote( version )} exec {shlex.quote( sys.executable )} {shlex.quote( str( ENGINE ) )} \"$@\"\n", encoding="utf-8" )
    pending.chmod( 0o755 )
    os.utime( pending, ( modified_time, modified_time ) )
    os.replace( pending, path )
    return str( path )


def replace_program( folder, name, version, modified_time ):
    """
    Replace a program file with a new one that reports `version`.

    Ensures:
        - as `install_program`: the old file is replaced by a new inode and the time the test gives

    Raises:
        - OSError when the file cannot be written
    """
    return install_program( folder, name, version, modified_time )


def read_program_key( folder, name ):
    """
    Read the cache's key of a program as a launch does.

    Requires:
        - `name` is an executable file in `folder`

    Ensures:
        - the program is found by `shutil.which( name, path=folder )` and resolved with `os.path.realpath`
        - returns the `build_program_key` of its resolved path, its inode and its modified time

    Raises:
        - FileNotFoundError when `shutil.which` finds nothing
    """
    found = shutil.which( name, path=str( folder ) )
    if found is None: raise FileNotFoundError( f"{name} is not on {folder}" )
    resolved = os.path.realpath( found )
    status   = os.stat( resolved )
    return build_program_key( resolved, status.st_ino, status.st_mtime )
