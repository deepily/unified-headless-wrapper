"""
Naming-1: the kernel package scan of the engine-neutral naming spec (T38 -> D71), Section 12.

Only the scan is here: the pattern, the finder, the two-entry allow-list and the scanner. The other rulings
of that reference module (exemptions, configuration keys, listener names, the wire, the ratchet) quote the old
names in their text and belong to lupin's side; they would fail this scan, so they are not copied
(spec Section 12: "in lupin it lives beside the ratchet, not in the kernel package").

The patterns are assembled from fragments so this file holds no engine name itself.
"""

import os
import re

# The fragments an engine's name is made of.
SHORT   = "c" + "c"
UPPER   = "C" + "C"
MIXED   = "C" + "c"
VENDOR  = "claude"
PRODUCT = "Claude" + "Code"
LISTENER_PREFIX = SHORT + "-listener-"

# An engine's name inside an identifier: the short form as a word-part, the vendor-and-product forms
# with a separator, the upper-case prefix, the camel-case product, the short form opening a capitalized word.
ENGINE_NAME = re.compile(
    r"(?:^|(?<=[^A-Za-z0-9]))" + SHORT + r"[_-](?=[a-z{$])"
    r"|[_-]" + SHORT + r"[_-]"
    r"|[_-]" + SHORT + r"(?=[^A-Za-z0-9_-]|$)"
    r"|" + VENDOR + r"[_.-]" + "code"
    r"|(?:^|(?<=[^A-Za-z0-9]))" + UPPER + r"_(?=[A-Z])"
    r"|_" + UPPER + r"_"
    r"|" + PRODUCT +
    r"|(?:^|(?<=[^A-Za-z0-9]))C[" + "Cc" + r"](?=[A-Z][a-z])"
)
IDENTIFIER = re.compile( r"[A-Za-z0-9_.{}-]+" )

# Two entries and no third: the listener constant in the boundary module, the Claude adapter (phase 3).
ALLOWED = {
    "lupin_compat.py"   : ( LISTENER_PREFIX, ),
    "engines/claude.py" : ( VENDOR + "." + "code", "CLAUDE" + "_CODE_", "." + VENDOR ),
}
SCANNED_SUFFIXES = ( ".py", ".sh", ".ini", ".json", ".toml", ".service" )   # code; documentation is history (ruling 10)


def find_engine_names( text ):
    """
    Requires:
        - text is a string

    Ensures:
        - returns every identifier in the text that carries an engine's name, in order, repeats kept
    """
    return [ word for word in IDENTIFIER.findall( text ) if ENGINE_NAME.search( word ) ]


def find_violations_in( relative_path, text, allowed=ALLOWED ):
    """
    Requires:
        - relative_path is a path inside the package, relative to its root
        - text is the file's contents

    Ensures:
        - returns [ ( relative_path, line_number, name ) ] for each engine name the file's allow-list entry does not cover
    """
    permitted = allowed.get( relative_path.replace( os.sep, "/" ), () )
    found     = []
    for line_number, line in enumerate( text.splitlines(), start=1 ):
        for name in find_engine_names( line ):
            if not any( literal in name for literal in permitted ):
                found.append( ( relative_path, line_number, name ) )
    return found


def scan_package( root, allowed=ALLOWED ):
    """
    Naming-1: every violation under a package root, tests included (ruling 10: tests follow their code).

    Requires:
        - root is a directory

    Ensures:
        - returns the violations of every file with a scanned suffix, in path order
    """
    found = []
    for directory, _, files in sorted( os.walk( root ) ):
        for file_name in sorted( files ):
            if not file_name.endswith( SCANNED_SUFFIXES ): continue
            path = os.path.join( directory, file_name )
            with open( path, encoding="utf-8", errors="replace" ) as handle:
                found.extend( find_violations_in( os.path.relpath( path, root ), handle.read(), allowed ) )
    return found
