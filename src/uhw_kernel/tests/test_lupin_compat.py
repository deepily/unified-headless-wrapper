"""
Tests for the lupin_compat boundary module.

Verifies that lupin_compat defines the listener prefix and imports only the two listener modules. The expected prefix is assembled from fragments, so this file contains no literal prefix.
"""

import ast

from uhw_kernel import lupin_compat
from uhw_kernel.tests import engine_neutral_names as names


def test_the_listener_prefix_is_the_one_naming_1_allows():
    """
    Verify that `lupin_compat` uses the canonical listener prefix.

    Ensures:
        - The compatibility listener prefix equals the canonical prefix defined in `names`.

    Raises:
        - AssertionError when the two listener prefixes do not match.
    """
    assert lupin_compat.LISTENER_PREFIX == names.LISTENER_PREFIX


def describe_statement( node ):
    """
    Name one top-level statement by its type and what it binds.

    Ensures:
        - returns ( the node's type, the module imported, the names assigned or the name defined ); `""` for any other.

    Raises:
        - nothing
    """
    if isinstance( node, ast.Import ): names = [ alias.name for alias in node.names ]
    elif isinstance( node, ast.ImportFrom ): names = [ node.module ]
    elif isinstance( node, ast.Assign ): names = [ ast.unparse( target ) for target in node.targets ]
    else: names = [ node.name ] if isinstance( node, ( ast.FunctionDef, ast.ClassDef ) ) else []
    return type( node ).__name__, ",".join( names )


def test_the_module_holds_the_names_the_two_listener_imports_and_the_ack_writer():
    """
    Verify lupin_compat holds its names, two listener imports and the ack writer.

    Ensures:
        - the module's top-level statements are exactly its imports, its names and its two acknowledgement functions.
        - its only kernel imports are uhw_kernel.lupin_listener and uhw_kernel.lupin_listener_figures.

    Raises:
        - AssertionError when the module body does not match the expected structure.
    """
    with open( lupin_compat.__file__, encoding="utf-8" ) as handle: tree = ast.parse( handle.read() )
    statements = [ node for node in tree.body if not ( isinstance( node, ast.Expr ) and isinstance( node.value, ast.Constant ) ) ]
    assigned   = [ "ACK_TOPIC", "ACK_SUMMARY_CHARS", "ENTRY_SEPARATOR", "SCHEMA_VERSION", "DEFAULT_PERSONA_ICON", "DEFAULT_PERSONA_COLOR", "CONTAINERS" ]
    expected   = [ ( "Import", name ) for name in ( "fcntl", "json", "os" ) ] + [ ( "Assign", name ) for name in [ "LISTENER_PREFIX" ] + assigned ]
    expected  += [ ( "ImportFrom", "uhw_kernel.lupin_listener" ), ( "ImportFrom", "uhw_kernel.lupin_listener_figures" ),
                   ( "FunctionDef", "build_ack_entry" ), ( "FunctionDef", "write_broadcast_ack" ) ]
    assert [ describe_statement( node ) for node in statements ] == expected
    imported = [ node for node in ast.walk( tree ) if isinstance( node, ( ast.Import, ast.ImportFrom ) ) ]
    assert len( imported ) == 5                                              # none inside a function either

