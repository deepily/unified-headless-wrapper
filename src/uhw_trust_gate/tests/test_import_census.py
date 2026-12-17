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
TOOLS_PATH        = "uhw_trust_gate.corpus.tools"
KEPT_MODULES      = ( "uhw_trust_gate.reader_tables", "uhw_trust_gate.prefix_grammar", "uhw_trust_gate.path_grammar" )
PLAIN_MODULES     = ( "plain_reader.py", "plain_reader_tables.py" )
RULES_MODULE      = "uhw_trust_gate.act_rules"
RULES_ALLOWED     = ( "uhw_trust_gate.contract", "uhw_trust_gate.plain_reader_tables" )     # the plan of the second stage, its row on the module
RULES_STANDARD    = frozenset( { "fnmatch", "os", "re" } )                                     # the standard library modules the module names, typed
BOX_MODULE        = "uhw_trust_gate.box_line"
BOX_ALLOWED       = ( "uhw_trust_gate.contract", )                                              # the plan of the third stage, its row on the module
BOX_STANDARD      = frozenset( { "os", "shutil" } )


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


def list_imported_paths( source, module ):
    """
    Return the full dotted path of everything a piece of Python source imports, relative imports resolved.

    Requires:
        - source is Python source text that parses
        - module is the importing module's dotted name; a package's own file ends in `.__init__`

    Ensures:
        - `import a.b` gives `a.b`; `from a.b import c` gives `a.b.c`, since c may be a module
        - a relative import is resolved against the importing module's package, one level up for each further dot
        - `from a import *` gives `a`; imports inside functions and conditions are counted too

    Raises:
        - SyntaxError when the source does not parse
    """
    paths = set()
    for node in ast.walk( ast.parse( source ) ):
        if isinstance( node, ast.Import ):
            paths |= { alias.name for alias in node.names }
        elif isinstance( node, ast.ImportFrom ):
            base = node.module or ""
            if node.level:
                package = module.split( "." )[ : -node.level ]
                base    = ".".join( package + ( [ node.module ] if node.module else [] ) )
            paths |= { base if alias.name == "*" else f"{base}.{alias.name}" for alias in node.names }
    return paths


def is_under( path, prefix ):
    """Return whether a dotted path is a module or lies inside it."""
    return path == prefix or path.startswith( prefix + "." )


def name_module( path ):
    """Return the dotted name of a package file, `__init__` kept for a package's own file."""
    relative = os.path.relpath( path, os.path.dirname( PACKAGE_FOLDER ) )
    return relative.removesuffix( ".py" ).replace( os.sep, "." )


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


def list_module_disallowed_imports( source, module, standard, allowed ):
    """
    Return what a piece of source may not import if it were a module with an allow-list of its own.

    Requires:
        - source is Python source text that parses
        - module is the module's dotted name; standard holds the standard library modules it may import
        - allowed holds the dotted paths of the package it may import, each with whatever lies under it

    Ensures:
        - anything outside the two lists is returned, sorted: any other standard module, package module or library

    Raises:
        - SyntaxError when the source does not parse
    """
    paths = list_imported_paths( source, module )
    return sorted( path for path in paths if path.split( "." )[ 0 ] not in standard and not any( is_under( path, name ) for name in allowed ) )


def list_rules_disallowed_imports( source ):
    """
    Return what a piece of source may not import if it were the rules' module: the allow-list of row R2.

    Requires:
        - source is Python source text that parses

    Ensures:
        - allowed are the three standard library modules it names, `uhw_trust_gate.contract` and `uhw_trust_gate.plain_reader_tables`
        - anything else is returned, sorted: any other standard module, the reader, the kept code, the tools, the kernel, any library

    Raises:
        - SyntaxError when the source does not parse
    """
    return list_module_disallowed_imports( source, RULES_MODULE, RULES_STANDARD, RULES_ALLOWED )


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


class ImportPathCensusTest( unittest.TestCase ):
    """The plain reader's plan, its row on the kept code: the readers use none of it, nor the corpus's tools."""

    def test_each_spelling_resolves_to_its_full_path( self ):
        module   = "uhw_trust_gate.tests.test_x"
        expected = {
            "import uhw_trust_gate.corpus.tools.relabel"                 : { "uhw_trust_gate.corpus.tools.relabel" },
            "import uhw_trust_gate.reader_tables as tables"              : { "uhw_trust_gate.reader_tables" },
            "from uhw_trust_gate.corpus.tools import relabel"            : { "uhw_trust_gate.corpus.tools.relabel" },
            "from uhw_trust_gate.corpus import tools"                    : { "uhw_trust_gate.corpus.tools" },
            "from uhw_trust_gate.path_grammar import read_path"          : { "uhw_trust_gate.path_grammar.read_path" },
            "from . import test_corpus"                                  : { "uhw_trust_gate.tests.test_corpus" },
            "from .. import prefix_grammar"                              : { "uhw_trust_gate.prefix_grammar" },
            "from ..corpus.tools import reference_rules"                 : { "uhw_trust_gate.corpus.tools.reference_rules" },
            "from ..corpus.tools.repair_folders import *"                : { "uhw_trust_gate.corpus.tools.repair_folders" },
            "def f():\n    from ..reader_tables import GIT_FLAGS"        : { "uhw_trust_gate.reader_tables.GIT_FLAGS" },
        }
        for source, paths in expected.items(): self.assertEqual( list_imported_paths( source, module ), paths, source )

    def test_a_package_file_resolves_against_its_own_package( self ):
        self.assertEqual( list_imported_paths( "from . import relabel", "uhw_trust_gate.corpus.tools.__init__" ), { "uhw_trust_gate.corpus.tools.relabel" } )
        self.assertEqual( name_module( os.path.join( PACKAGE_FOLDER, "corpus", "tools", "__init__.py" ) ), "uhw_trust_gate.corpus.tools.__init__" )

    def test_the_census_catches_one_forbidden_import_of_each_kind( self ):
        module = "uhw_trust_gate.plain_reader"
        for source in ( "import uhw_trust_gate.reader_tables", "from uhw_trust_gate import prefix_grammar", "from .path_grammar import read_path",
                        "from . import reader_tables", "from .corpus.tools import reference_rules", "import uhw_trust_gate.corpus.tools.relabel as r" ):
            paths = list_imported_paths( source, module )
            self.assertTrue( any( is_under( path, forbidden ) for path in paths for forbidden in KEPT_MODULES + ( TOOLS_PATH, ) ), source )

    def test_the_plain_readers_import_neither_the_kept_code_nor_the_tools( self ):
        for name in PLAIN_MODULES:
            path = os.path.join( PACKAGE_FOLDER, name )
            with open( path, encoding="utf-8" ) as handle: paths = list_imported_paths( handle.read(), name_module( path ) )
            self.assertEqual( sorted( path for path in paths if any( is_under( path, forbidden ) for forbidden in KEPT_MODULES + ( TOOLS_PATH, ) ) ), [], name )

    def test_only_the_tools_and_the_tests_import_the_tools( self ):
        offenders = {}
        for path in list_package_files():
            module = name_module( path )
            if is_under( module, TOOLS_PATH ) or is_under( module, "uhw_trust_gate.tests" ): continue
            with open( path, encoding="utf-8" ) as handle: found = [ item for item in list_imported_paths( handle.read(), module ) if is_under( item, TOOLS_PATH ) ]
            if found: offenders[ module ] = sorted( found )
        self.assertEqual( offenders, {} )



class RulesAllowListTest( unittest.TestCase ):
    """The plan of the second stage, row R2: the rules' module imports the standard library, the contract and the plain tables, nothing else."""

    def read_rules_source( self ):
        """
        Return the text of the rules' module.

        Requires:
            - `act_rules.py` exists in the package folder

        Ensures:
            - returns the file's whole text, read as UTF-8

        Raises:
            - OSError when the file cannot be read
        """
        with open( os.path.join( PACKAGE_FOLDER, "act_rules.py" ), encoding="utf-8" ) as handle: return handle.read()

    def test_the_rules_module_imports_only_what_the_list_allows( self ):
        self.assertEqual( list_rules_disallowed_imports( self.read_rules_source() ), [] )

    def test_a_seeded_import_of_the_reader_is_caught( self ):
        seeded = self.read_rules_source() + "\nfrom uhw_trust_gate import plain_reader\n"
        self.assertEqual( list_rules_disallowed_imports( seeded ), [ "uhw_trust_gate.plain_reader" ] )

    def test_each_other_kind_of_forbidden_import_is_caught( self ):
        for source in ( "import uhw_trust_gate.reader_tables", "from uhw_trust_gate.corpus.tools import relabel", "import tree_sitter", "import uhw_kernel",
                        "import subprocess", "from time import time" ):
            self.assertTrue( list_rules_disallowed_imports( source ), source )


class BoxAllowListTest( unittest.TestCase ):
    """The plan of the third stage, its row on the module: the box imports `os`, `shutil` and the contract, nothing else."""

    def read_box_source( self ):
        """
        Return the text of the box's module.

        Requires:
            - `box_line.py` exists in the package folder

        Ensures:
            - returns the file's whole text, read as UTF-8

        Raises:
            - OSError when the file cannot be read
        """
        with open( os.path.join( PACKAGE_FOLDER, "box_line.py" ), encoding="utf-8" ) as handle: return handle.read()

    def test_the_box_module_imports_only_what_the_list_allows( self ):
        self.assertEqual( list_module_disallowed_imports( self.read_box_source(), BOX_MODULE, BOX_STANDARD, BOX_ALLOWED ), [] )

    def test_a_seeded_import_of_the_reader_is_caught( self ):
        seeded = self.read_box_source() + "\nimport uhw_trust_gate.plain_reader\n"
        self.assertEqual( list_module_disallowed_imports( seeded, BOX_MODULE, BOX_STANDARD, BOX_ALLOWED ), [ "uhw_trust_gate.plain_reader" ] )

    def test_each_other_kind_of_forbidden_import_is_caught( self ):
        for source in ( "import subprocess", "from uhw_trust_gate import act_rules", "from uhw_trust_gate.corpus.tools import relabel", "import tree_sitter", "import uhw_kernel" ):
            self.assertTrue( list_module_disallowed_imports( source, BOX_MODULE, BOX_STANDARD, BOX_ALLOWED ), source )


if __name__ == "__main__":
    unittest.main()
