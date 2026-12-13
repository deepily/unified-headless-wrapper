"""
The file readers the kernel shares: text, one field, and a JSON object.

This module uses the standard library only, so any kernel module may import it.
"""
import json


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
