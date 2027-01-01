"""
The file readers the kernel shares: text, a plain file, one field and a JSON object.

This module uses the standard library only, so any kernel module may import it.
"""
import json
import os
import stat

PLAIN_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK          # a link is not followed, and a pipe is not waited for
FOUND_WORDS = ( ( stat.S_ISLNK, "a link" ), ( stat.S_ISFIFO, "a pipe" ), ( stat.S_ISSOCK, "a socket" ),
                ( stat.S_ISDIR, "a folder" ), ( stat.S_ISCHR, "a device" ), ( stat.S_ISBLK, "a device" ) )


class NotPlainFile( Exception ):
    """A name that is no plain file; `found` says what was found, never its content."""

    def __init__( self, found ):
        """
        Hold what was found at the name.

        Requires:
            - found is text that names a kind, never a file's content.

        Ensures:
            - `found` is held.
        """
        super().__init__( found )
        self.found = found


def read_entry( parent, name ):
    """
    Return the status of a name in an open folder, no link followed, or None.

    Requires:
        - parent is an open folder's descriptor.

    Ensures:
        - None for a name that is absent or cannot be examined.

    Raises:
        - nothing
    """
    try: return os.stat( name, dir_fd=parent, follow_symlinks=False )
    except OSError: return None


def find_kind_words( entry ):
    """
    Return the words for what an entry is when it is not a plain file, else None.

    Requires:
        - entry is a status from `os.stat` or `os.fstat`, or None.

    Ensures:
        - None for a plain file and for no entry.

    Raises:
        - nothing
    """
    if entry is None: return None
    return next( ( words for is_kind, words in FOUND_WORDS if is_kind( entry.st_mode ) ), None )


def read_plain_text( folder, name, open_stream=open ):
    """
    Return the bytes of a plain file in an open folder, or None when nothing has that name.

    Requires:
        - folder is an open folder's descriptor; open_stream opens a descriptor as `open` does.

    Ensures:
        - The name is opened once, no link followed and no pipe waited for, and what was opened is what is checked and read.
        - The caller decodes.

    Raises:
        - NotPlainFile with what was found, for anything that is no plain file and for a file that cannot be read
    """
    try: descriptor = os.open( name, PLAIN_FLAGS, dir_fd=folder )
    except FileNotFoundError: return None
    except OSError as error: raise NotPlainFile( find_kind_words( read_entry( folder, name ) ) or error.strerror or type( error ).__name__ ) from None
    try:
        found = find_kind_words( os.fstat( descriptor ) )
        if found is None:
            with open_stream( descriptor, "rb", closefd=False ) as handle: return handle.read()
    except OSError as error: found = error.strerror or type( error ).__name__
    finally: os.close( descriptor )
    raise NotPlainFile( found )


def read_text_file( path ):
    """
    Return a file's text, or None when it cannot be read.

    Requires:
        - path is a file path

    Ensures:
        - returns the file's whole text when it opens and reads
        - returns None for any OSError

    Raises:
        - nothing
    """
    try:
        with open( path ) as handle: return handle.read()
    except OSError:
        return None


def find_field_value( text, key ):
    """
    Return the whole number beside a key in a two-word-line file's text, or None.

    Requires:
        - text is a key-value file's text (`memory.stat`, `memory.events`) or None
        - key is the field name

    Ensures:
        - returns the integer on the first line of exactly two words whose first word is key
        - returns None when no such line exists or text is None

    Raises:
        - ValueError when the key's value is not an integer
    """
    for line in ( text or "" ).splitlines():
        words = line.split()
        if len( words ) == 2 and words[ 0 ] == key: return int( words[ 1 ] )
    return None


def read_json_object( path ):
    """
    Read a file that must hold a JSON object.

    Requires:
        - path is a file path; the file may be absent

    Ensures:
        - returns the object as a dict
        - returns an empty dict when the file is absent

    Raises:
        - ValueError when the file is not JSON or does not hold an object, so a damaged file is never taken for an absent one
        - OSError when the file exists and cannot be read
    """
    try:
        with open( path, encoding="utf-8" ) as handle: document = json.load( handle )
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as error:
        raise ValueError( f"{path}: not JSON ({error})" ) from error
    if not isinstance( document, dict ): raise ValueError( f"{path}: not a JSON object" )
    return document
