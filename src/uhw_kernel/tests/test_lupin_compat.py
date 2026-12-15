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


def test_the_module_holds_the_names_the_two_listener_imports_and_the_ack_writer():
    """
    Verify lupin_compat holds its names, two listener imports and the ack writer.

    Ensures:
        - lupin_compat assigns the listener prefix, the role-keyed list of containers and the commons file form.
        - it imports from uhw_kernel.lupin_listener and uhw_kernel.lupin_listener_figures and from no other kernel module.
        - its two functions build and write the broadcast acknowledgement.

    Raises:
        - AssertionError when the module body does not match the expected structure.
    """
    with open( lupin_compat.__file__, encoding="utf-8" ) as handle: tree = ast.parse( handle.read() )
    statements = [ node for node in tree.body if not ( isinstance( node, ast.Expr ) and isinstance( node.value, ast.Constant ) ) ]
    assert [ node.targets[ 0 ].id for node in statements if isinstance( node, ast.Assign ) ] == [
        "LISTENER_PREFIX", "ACK_TOPIC", "ACK_SUMMARY_CHARS", "ENTRY_SEPARATOR", "SCHEMA_VERSION", "DEFAULT_PERSONA_ICON", "DEFAULT_PERSONA_COLOR", "CONTAINERS" ]
    assert [ node.module for node in statements if isinstance( node, ast.ImportFrom ) ] == [ "uhw_kernel.lupin_listener", "uhw_kernel.lupin_listener_figures" ]
    assert [ node.name for node in statements if isinstance( node, ast.FunctionDef ) ] == [ "build_ack_entry", "write_broadcast_ack" ]

