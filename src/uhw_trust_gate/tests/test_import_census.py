"""
The import census (TG-Decision-2): the trust gate imports nothing from `uhw_kernel` and nothing from lupin.

It reads every Python file of the package and allows only the standard library, the package itself and the
libraries named in `requirements.txt`. Anything else, the kernel and lupin included, fails the census.
"""
import ast
import os
import sys
import unittest

PACKAGE_FOLDER    = os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) )
PACKAGE_NAME      = "uhw_trust_gate"
ALLOWED_LIBRARIES = { "tree_sitter", "tree_sitter_bash", "pytest" }
FORBIDDEN_NAMES   = { "uhw_kernel", "cosa", "lupin_app", "lupin_arbiter_app", "lupin_cli", "lupin_mcp", "lupin_model_server" }


def list_imported_modules( source ):
    """
    Return the top-level module names a piece of Python source imports.

    Requires:
        - source is Python source text that parses

    Ensures:
        - absolute imports give their first name; relative imports give the package's own name
        - imports inside functions and conditions are counted too

    Raises:
        - SyntaxError when the source does not parse
    """
    names = set()
    for node in ast.walk( ast.parse( source ) ):
        if isinstance( node, ast.Import ):
            names |= { alias.name.split( "." )[ 0 ] for alias in node.names }
        elif isinstance( node, ast.ImportFrom ):
            names.add( PACKAGE_NAME if node.level else node.module.split( "." )[ 0 ] )
    return names


def list_disallowed_imports( source ):
    """
    Return the imported names a piece of source may not import: neither standard library, package nor allowed library.

    Requires:
        - source is Python source text that parses

    Ensures:
        - the kernel and every lupin package are always disallowed

    Raises:
        - SyntaxError when the source does not parse
    """
    allowed = set( sys.stdlib_module_names ) | ALLOWED_LIBRARIES | { PACKAGE_NAME }
    return sorted( name for name in list_imported_modules( source ) if name in FORBIDDEN_NAMES or name not in allowed )


def list_package_files():
    """Return the paths of every Python file in the package, tests included."""
    found = []
    for folder, children, files in os.walk( PACKAGE_FOLDER ):
        children[ : ] = [ child for child in children if child not in ( "__pycache__", ".venv" ) ]
        found += [ os.path.join( folder, name ) for name in files if name.endswith( ".py" ) ]
    return sorted( found )


class ImportCensusTest( unittest.TestCase ):

    def test_the_package_imports_no_kernel_and_no_lupin( self ):
        offenders = {}
        for path in list_package_files():
            with open( path, encoding="utf-8" ) as handle: bad = list_disallowed_imports( handle.read() )
            if bad: offenders[ os.path.relpath( path, PACKAGE_FOLDER ) ] = bad
        self.assertEqual( offenders, {} )

    def test_the_census_reads_at_least_this_file( self ):
        self.assertIn( os.path.abspath( __file__ ), list_package_files() )

    def test_the_census_catches_each_forbidden_spelling( self ):
        spellings = [ "import uhw_kernel", "from uhw_kernel.gate_rules import x", "import uhw_kernel.command_parts as c",
                      "import cosa.utils.util as cu", "from lupin_app import main", "def f():\n    import lupin_cli",
                      "try:\n    import uhw_kernel\nexcept ImportError:\n    pass", "import some_unknown_library" ]
        for source in spellings:
            self.assertTrue( list_disallowed_imports( source ), source )

    def test_the_census_allows_the_standard_library_and_the_parser( self ):
        source = "import os, json\nfrom dataclasses import dataclass\nimport tree_sitter_bash\nfrom tree_sitter import Parser\nfrom . import contract"
        self.assertEqual( list_disallowed_imports( source ), [] )


if __name__ == "__main__":
    unittest.main()
