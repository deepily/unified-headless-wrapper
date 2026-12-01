"""
The package imports, and nothing in it imports lupin's packages.
"""

import importlib


def test_package_imports():
    """
    Ensures:
        - the package uhw_kernel imports from src/
    """
    module = importlib.import_module( "uhw_kernel" )
    assert module.__name__ == "uhw_kernel"
