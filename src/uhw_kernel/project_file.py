"""
Read and check `<worktree>/.lupin/project.yaml`, which a project commits for its personas.

The file names the project's short prefix, its history and to-do files, the groups of skills and the setup commands.
The kernel runs outside every box, so it follows no link a persona could have made on the way to the file. No error
quotes what the file holds: a fault names the field.
"""
import os
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

import yaml

from uhw_kernel.file_reading import NotPlainFile, find_kind_words, read_entry, read_plain_text
from uhw_kernel.manifest import check_text_field

PROJECT_FOLDER  = ".lupin"
PROJECT_FILE    = "project.yaml"
SKILL_GROUPS    = ( "session", "planning", "doing", "talking" )
REQUIRED_FIELDS = ( "prefix", "history_file", "todo_file" )
ADMITTED_FIELDS = REQUIRED_FIELDS + ( "skill_groups", "worktree_setup" )
KEY_WIDTH       = 60        # the most of an unknown key's name a fault carries
# Control characters, the line and paragraph separators, the marks that turn the reading direction, and lone surrogates.
UNWRITABLE      = re.compile( "[\\x00-\\x1f\\x7f-\\x9f\\u061c\\u200e\\u200f\\u2028-\\u202e\\u2066-\\u2069\\ud800-\\udfff]" )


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
        - `.lupin` is opened from the worktree as a folder, not through a link, and `project.yaml` by `read_plain_text`.
        - Returns the file's text.

    Raises:
        - ProjectFileError when the file is missing, is or lies behind a link, is no plain file, cannot be read or is not UTF-8.
    """
    opened = []
    try:
        opened.append( os.open( worktree, os.O_RDONLY | os.O_DIRECTORY ) )
        try: opened.append( os.open( PROJECT_FOLDER, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=opened[ -1 ] ) )
        except FileNotFoundError: raise ProjectFileError( "missing" ) from None
        except OSError:
            found = find_kind_words( read_entry( opened[ -1 ], PROJECT_FOLDER ) )
            if found == "a link": raise ProjectFileError( f"{PROJECT_FOLDER} is a link, and the kernel follows none here" ) from None
            raise
        data = read_plain_text( opened[ -1 ], PROJECT_FILE )
        if data is None: raise ProjectFileError( "missing" )
        return data.decode( "utf-8" )
    except NotPlainFile as refusal:
        if refusal.found == "a link": raise ProjectFileError( f"{PROJECT_FILE} is a link, and the kernel follows none here" ) from None
        raise ProjectFileError( f"{PROJECT_FILE} cannot be taken: {refusal.found}" ) from None
    except UnicodeDecodeError: raise ProjectFileError( "not UTF-8 text" ) from None
    except OSError as error: raise ProjectFileError( f"cannot be read: {error.strerror}" ) from None
    finally:
        for descriptor in opened: os.close( descriptor )


def check_characters( faults, name, value, allowed="" ):
    """
    Add a fault when a string holds a control character or text that cannot be encoded.

    Requires:
        - value is any value of the file; allowed is a string of characters that this one value may hold.

    Ensures:
        - A fault is added for a string with a control character, a line or paragraph separator, a mark that turns the
          reading direction or a lone surrogate, unless it is in `allowed`; anything else adds nothing.

    Raises:
        - nothing
    """
    if isinstance( value, str ) and any( found not in allowed for found in UNWRITABLE.findall( value ) ):
        faults.append( f"{name}: holds a control character or text that cannot be encoded" )


class UniqueKeyLoader( yaml.SafeLoader ):
    """The safe loader, but a key written twice in one mapping is a fault and not the last value."""

    def construct_mapping( self, node, deep=False ):
        """
        Requires:
            - node is a mapping node.

        Ensures:
            - returns what the safe loader returns for it.

        Raises:
            - ProjectFileError when two keys of the node are written alike
        """
        seen = set()
        for key, _ in node.value:
            if not isinstance( key, yaml.ScalarNode ): continue
            if ( key.tag, key.value ) in seen: raise ProjectFileError( "a key is written twice" )
            seen.add( ( key.tag, key.value ) )
        return super().construct_mapping( node, deep )


def check_relative_path( faults, name, value ):
    """
    Add a fault unless the value names a place inside the repository.

    Requires:
        - faults is the list to add to; name is the field's name.

    Ensures:
        - A fault is added for a value that is not a non-blank string, is an absolute path, or holds a `..` part.

    Raises:
        - nothing
    """
    found = len( faults )
    check_text_field( faults, name, value )
    check_characters( faults, name, value )
    if len( faults ) > found: return
    if os.path.isabs( value ): faults.append( f"{name}: must be relative to the repository, not an absolute path" )
    elif ".." in PurePosixPath( value ).parts: faults.append( f"{name}: must not climb out of the repository with '..'" )


def check_document( text ):
    """
    Load and check the project file's text, as `parse_project_text` says.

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
    try: document = yaml.load( text, Loader=UniqueKeyLoader )
    except ProjectFileError: raise
    except Exception as error:                                  # the loader raises more than its own errors on a bad date or a deep nest
        mark = getattr( error, "problem_mark", None )           # its message quotes the file, so only the line is taken
        raise ProjectFileError( "not valid YAML" + ( f", line {mark.line + 1}" if mark is not None else "" ) ) from None
    if not isinstance( document, dict ): raise ProjectFileError( "not a mapping of keys to values" )
    faults = [ f"{name}: required" for name in REQUIRED_FIELDS if name not in document ]
    for key in document:
        if key in ADMITTED_FIELDS: continue
        named = key[ :KEY_WIDTH ] if isinstance( key, str ) else "a key that is not a string"     # a huge number cannot be written out
        check_characters( faults, "a key", key )
        faults.append( f"{named}: not a key of the project file" )
    if faults: raise ProjectFileError( faults[ 0 ] )
    check_text_field( faults, "prefix", document[ "prefix" ] )
    check_characters( faults, "prefix", document[ "prefix" ] )
    check_relative_path( faults, "history_file", document[ "history_file" ] )
    check_relative_path( faults, "todo_file", document[ "todo_file" ] )
    groups = document.get( "skill_groups", list( SKILL_GROUPS ) )
    if not isinstance( groups, list ) or any( group not in SKILL_GROUPS for group in groups ):
        faults.append( f"skill_groups: must be a list of names among {', '.join( SKILL_GROUPS )}" )
    commands = document.get( "worktree_setup", [] )
    if not isinstance( commands, list ) or any( not isinstance( command, str ) or not command.strip() for command in commands ):
        faults.append( "worktree_setup: must be a list of commands, each a non-blank string" )
    elif isinstance( commands, list ):
        for command in commands: check_characters( faults, "worktree_setup", command, allowed="\t\n" )
    if faults: raise ProjectFileError( faults[ 0 ] )
    return ProjectFile( document[ "prefix" ], document[ "history_file" ], document[ "todo_file" ], tuple( groups ), tuple( commands ) )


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
        - ProjectFileError with that fault; nothing else leaves it, whatever the text holds
    """
    try: return check_document( text )
    except ProjectFileError: raise
    except Exception: raise ProjectFileError( "cannot be checked" ) from None


def read_project_file( worktree ):
    """
    Read and check the worktree's project file.

    Requires:
        - worktree is the path of the persona's worktree.

    Ensures:
        - Returns the `ProjectFile`.

    Raises:
        - ProjectFileError naming the file's full path and the first fault.
    """
    try: return parse_project_text( read_project_text( worktree ) )
    except ProjectFileError as error: raise ProjectFileError( f"{os.path.join( worktree, PROJECT_FOLDER, PROJECT_FILE )}: {error}" ) from None
