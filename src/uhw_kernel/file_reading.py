"""
Read a small text file, and find a field in its text: the two readers the kernel shares.

This module has no dependencies, so any kernel module may import it.
"""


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
