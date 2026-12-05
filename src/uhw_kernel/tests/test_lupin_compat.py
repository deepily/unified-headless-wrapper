"""
Tests for lupin_compat.py (D5): the boundary module holds the listener's prefix, and in phase 4 nothing else
(row 216, ruling 7: the dismissal's two calls are not built). The prefix is assembled from fragments, so this file holds none.
"""

import ast

from uhw_kernel import lupin_compat
from uhw_kernel.tests import engine_neutral_names as names


def test_the_listener_prefix_is_the_one_naming_1_allows():
    assert lupin_compat.LISTENER_PREFIX == names.LISTENER_PREFIX


def test_the_module_holds_the_prefix_and_imports_only_the_two_copies_of_lupins_listener():
    """Row 217, ruling 1: the copy of lupin's listener class and its figures stand behind this file, and nothing else is imported."""
    with open( lupin_compat.__file__, encoding="utf-8" ) as handle: tree = ast.parse( handle.read() )
    statements = [ node for node in tree.body if not ( isinstance( node, ast.Expr ) and isinstance( node.value, ast.Constant ) ) ]
    assert len( statements ) == 3
    assert isinstance( statements[ 0 ], ast.Assign ) and statements[ 0 ].targets[ 0 ].id == "LISTENER_PREFIX"
    assert [ node.module for node in statements[ 1: ] if isinstance( node, ast.ImportFrom ) ] == [ "uhw_kernel.lupin_listener", "uhw_kernel.lupin_listener_figures" ]

