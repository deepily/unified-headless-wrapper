"""
Read and check `<worktree>/.lupin/project.yaml`, which a project commits for its personas.

The file names the project's short prefix, its history and to-do files, the groups of skills and the setup commands.
The kernel runs outside every box, so it follows no link a persona could have made on the way to the file. No error
quotes what the file holds: a fault names the field.
"""
import os
import stat
from dataclasses import dataclass
from pathlib import PurePosixPath

import yaml

from uhw_kernel.manifest import check_text_field

PROJECT_FOLDER  = ".lupin"
PROJECT_FILE    = "project.yaml"
SKILL_GROUPS    = ( "session", "planning", "doing", "talking" )
REQUIRED_FIELDS = ( "prefix", "history_file", "todo_file" )
ADMITTED_FIELDS = REQUIRED_FIELDS + ( "skill_groups", "worktree_setup" )
KEY_WIDTH       = 60        # the most of an unknown key's name a fault carries


class ProjectFileError( ValueError ):
    """The project file cannot be used; the message is one fault."""


@dataclass( frozen=True )
class ProjectFile:
    """What a checked project file says; `skill_groups` and `worktree_setup` are tuples."""
    prefix         : str
    history_file   : str
    todo_file      : str
    skill_groups   : tuple = SKILL_GROUPS
    worktree_setup : tuple = ()


def read_project_text( worktree ):
    """
    Read the project file's text without following a link below the worktree.

    Requires:
        - worktree is the path of the persona's worktree.

    Ensures:
        - `.lupin` is opened from the worktree as a folder and `project.yaml` from that folder, neither through a link.
        - The open descriptor must be a regular file, so a pipe or a device is never read and never waited on.
        - Returns the file's text.

    Raises:
        - ProjectFileError when the file is missing, is or lies behind a link, is no regular file, cannot be read or is not UTF-8.
    """
    opened = []
    try:
        opened.append( os.open( worktree, os.O_RDONLY | os.O_DIRECTORY ) )
        for name, flags in ( ( PROJECT_FOLDER, os.O_DIRECTORY ), ( PROJECT_FILE, os.O_NONBLOCK ) ):
            try: opened.append( os.open( name, os.O_RDONLY | os.O_NOFOLLOW | flags, dir_fd=opened[ -1 ] ) )
            except FileNotFoundError: raise ProjectFileError( "missing" ) from None
            except OSError:
                if stat.S_ISLNK( os.stat( name, dir_fd=opened[ -1 ], follow_symlinks=False ).st_mode ):
                    raise ProjectFileError( f"{name} is a link, and the kernel follows none here" ) from None
                raise
        if not stat.S_ISREG( os.fstat( opened[ -1 ] ).st_mode ): raise ProjectFileError( "not a regular file" )
        with open( opened[ -1 ], "rb", closefd=False ) as handle: return handle.read().decode( "utf-8" )
    except UnicodeDecodeError: raise ProjectFileError( "not UTF-8 text" ) from None
    except OSError as error: raise ProjectFileError( f"cannot be read: {error.strerror}" ) from None
    finally:
        for descriptor in opened: os.close( descriptor )


def check_relative_path( faults, name, value ):
    """
    Add a fault unless the value names a place inside the repository.

    Ensures:
        - A fault is added for a value that is not a non-blank string, is an absolute path, or holds a `..` part.

    Raises:
        - nothing
    """
    found = len( faults )
    check_text_field( faults, name, value )
    if len( faults ) > found: return
    if os.path.isabs( value ): faults.append( f"{name}: must be relative to the repository, not an absolute path" )
    elif ".." in PurePosixPath( value ).parts: faults.append( f"{name}: must not climb out of the repository with '..'" )


def parse_project_text( text ):
    """
    Parse and check the project file's text.

    Requires:
        - text is a string.

    Ensures:
        - Returns a `ProjectFile`; `skill_groups` is all four groups when the file names none.
        - One fault is reported, the first in this order: required fields in the order of `REQUIRED_FIELDS`, unknown keys,
          then the values in the order of `ADMITTED_FIELDS`.
        - No fault quotes a value of the file.

    Raises:
        - ProjectFileError with that fault, or when the text is not YAML or not a mapping.
    """
    try: document = yaml.safe_load( text )
    except Exception as error:                                  # the loader raises more than its own errors on a bad date or a deep nest
        mark = getattr( error, "problem_mark", None )           # its message quotes the file, so only the line is taken
        raise ProjectFileError( "not valid YAML" + ( f", line {mark.line + 1}" if mark is not None else "" ) ) from None
    if not isinstance( document, dict ): raise ProjectFileError( "not a mapping of keys to values" )
    faults = [ f"{name}: required" for name in REQUIRED_FIELDS if name not in document ]
    faults += [ f"{str( key )[ :KEY_WIDTH ]}: not a key of the project file" for key in document if key not in ADMITTED_FIELDS ]
    if faults: raise ProjectFileError( faults[ 0 ] )
    check_text_field( faults, "prefix", document[ "prefix" ] )
    check_relative_path( faults, "history_file", document[ "history_file" ] )
    check_relative_path( faults, "todo_file", document[ "todo_file" ] )
    groups = document.get( "skill_groups", list( SKILL_GROUPS ) )
    if not isinstance( groups, list ) or any( group not in SKILL_GROUPS for group in groups ):
        faults.append( f"skill_groups: must be a list of names among {', '.join( SKILL_GROUPS )}" )
    commands = document.get( "worktree_setup", [] )
    if not isinstance( commands, list ) or any( not isinstance( command, str ) or not command.strip() for command in commands ):
        faults.append( "worktree_setup: must be a list of commands, each a non-blank string" )
    if faults: raise ProjectFileError( faults[ 0 ] )
    return ProjectFile( document[ "prefix" ], document[ "history_file" ], document[ "todo_file" ], tuple( groups ), tuple( commands ) )


def read_project_file( worktree ):
    """
    Read and check the worktree's project file.

    Ensures:
        - Returns the `ProjectFile`.

    Raises:
        - ProjectFileError naming the file's full path and the first fault.
    """
    try: return parse_project_text( read_project_text( worktree ) )
    except ProjectFileError as error: raise ProjectFileError( f"{os.path.join( worktree, PROJECT_FOLDER, PROJECT_FILE )}: {error}" ) from None
