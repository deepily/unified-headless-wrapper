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


def test_the_module_holds_the_prefix_the_container_list_and_the_two_listener_imports():
    """
    Verify lupin_compat holds the prefix, the container list and two listener imports.

    Ensures:
        - lupin_compat contains exactly four non-docstring top-level statements.
        - The first two assign the listener prefix and the role-keyed list of Lupin's containers.
        - The remaining two statements import from uhw_kernel.lupin_listener and uhw_kernel.lupin_listener_figures.

    Raises:
        - AssertionError when the module body does not match the expected structure.
    """
    with open( lupin_compat.__file__, encoding="utf-8" ) as handle: tree = ast.parse( handle.read() )
    statements = [ node for node in tree.body if not ( isinstance( node, ast.Expr ) and isinstance( node.value, ast.Constant ) ) ]
    assert len( statements ) == 4
    assert [ node.targets[ 0 ].id for node in statements[ :2 ] ] == [ "LISTENER_PREFIX", "CONTAINERS" ]
    assert [ node.module for node in statements[ 2: ] if isinstance( node, ast.ImportFrom ) ] == [ "uhw_kernel.lupin_listener", "uhw_kernel.lupin_listener_figures" ]

