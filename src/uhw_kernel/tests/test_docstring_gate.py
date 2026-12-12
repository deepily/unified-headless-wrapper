"""
Gate the package's docstrings through lupin's docstring linter, run as a subprocess.

The kernel never imports lupin, so the linter runs in an interpreter that has its requirements. A missing docstring is counted here with `ast`, because the linter does not report one.

The overrides `LUPIN_ROOT` and `LUPIN_DOCSTRING_PYTHON` come first, and the default checkout and the known virtual environments follow. So a bogus override does not switch the gate off: the fallbacks keep it running. It skips only when no fallback works either.
"""
import ast
import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from uhw_kernel.tests.project_paths import get_package_root

PACKAGE            = get_package_root()
DEFAULT_LUPIN_ROOT = "/mnt/lupin-data/lupin"
LINTER_RELATIVE    = "src/cosa/repo/doc_lint/docstring_lint.py"
PROBE_SECONDS      = 60
LINT_SECONDS       = 300
VERBATIM_COPIES    = ( "config/configuration_manager.py", )       # copied from another repository; exempt from the docstring mandate (ruling 9)
LINT_SCRIPT        = """
import json, pathlib, sys
sys.path.insert( 0, sys.argv[ 1 ] + "/src" )
import cosa.repo.doc_lint.word_list as word_list
import cosa.repo.doc_lint.docstring_lint as docstring_lint
word_list.configure_root( sys.argv[ 1 ] )
for name in sys.argv[ 2: ]:
    path = pathlib.Path( name )
    for finding in docstring_lint.lint_source( name, path.read_text( encoding="utf-8" ) ):
        print( json.dumps( { "path": finding.path, "line": finding.line, "rule": finding.rule, "message": finding.message } ) )
"""


def find_lupin_root():
    """
    Find the lupin checkout that holds the docstring linter.

    Ensures:
        - Returns the checkout's path as a string when `LUPIN_ROOT`, or else the default location, holds the linter.
        - Returns None when neither does.

    Raises:
        - nothing
    """
    for candidate in ( os.environ.get( "LUPIN_ROOT" ), DEFAULT_LUPIN_ROOT ):
        if candidate and ( pathlib.Path( candidate ) / LINTER_RELATIVE ).is_file(): return candidate
    return None


def list_builder_roots():
    """
    List the builder's checkout and, in a worktree, the main checkout it belongs to.

    Ensures:
        - Returns a list of paths, the package's own checkout first.

    Raises:
        - nothing
    """
    roots = [ PACKAGE.parent.parent ]
    run   = subprocess.run( [ "git", "rev-parse", "--path-format=absolute", "--git-common-dir" ], capture_output=True, text=True, cwd=PACKAGE )
    if run.returncode == 0 and run.stdout.strip(): roots.append( pathlib.Path( run.stdout.strip() ).parent )
    return roots


def find_linter_interpreter( lupin_root ):
    """
    Find an interpreter that can import lupin's linter.

    Ensures:
        - Tries `LUPIN_DOCSTRING_PYTHON`, then each builder checkout's `.venv-lupin`, then `~/.venv-lupin-mcp`.
        - Returns the first interpreter that imports the linter, or None when none does.
        - An interpreter whose probe runs longer than PROBE_SECONDS is passed over.

    Raises:
        - nothing
    """
    candidates = [ os.environ.get( "LUPIN_DOCSTRING_PYTHON" ) ]
    candidates += [ str( root / ".venv-lupin/bin/python" ) for root in list_builder_roots() ]
    candidates += [ str( pathlib.Path.home() / ".venv-lupin-mcp/bin/python" ) ]
    for candidate in candidates:
        if not candidate or not pathlib.Path( candidate ).is_file(): continue
        try:
            probe = subprocess.run( [ candidate, "-c", LINT_SCRIPT.split( "for name" )[ 0 ], lupin_root ], capture_output=True, text=True, timeout=PROBE_SECONDS )
        except subprocess.TimeoutExpired:
            continue
        if probe.returncode == 0: return candidate
    return None


def read_linter_commit( lupin_root ):
    """
    Read the commit of the lupin checkout that holds the linter.

    Ensures:
        - Returns the short commit hash, or `unknown` when git cannot say.

    Raises:
        - nothing
    """
    try:
        run = subprocess.run( [ "git", "-C", lupin_root, "rev-parse", "--short", "HEAD" ], capture_output=True, text=True, timeout=PROBE_SECONDS )
    except subprocess.TimeoutExpired:
        return "unknown"
    return run.stdout.strip() if run.returncode == 0 and run.stdout.strip() else "unknown"


def lint_files( interpreter, lupin_root, paths ):
    """
    Run lupin's linter over files in a subprocess.

    Requires:
        - interpreter is one that find_linter_interpreter returned
        - paths are Python files

    Ensures:
        - Returns a list of strings, one `path:line rule message` for each finding.

    Raises:
        - RuntimeError when the subprocess exits with a failure or runs longer than LINT_SECONDS
    """
    try:
        run = subprocess.run( [ interpreter, "-c", LINT_SCRIPT, lupin_root, *[ str( path ) for path in paths ] ], capture_output=True, text=True, timeout=LINT_SECONDS )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError( f"the docstring linter ran longer than {LINT_SECONDS} seconds and was stopped: {error}" ) from error
    if run.returncode != 0: raise RuntimeError( f"the docstring linter failed: {run.stderr.strip()}" )
    return [ f"{found[ 'path' ]}:{found[ 'line' ]} {found[ 'rule' ]} {found[ 'message' ]}" for found in map( json.loads, run.stdout.splitlines() ) ]


def find_missing_docstrings( paths ):
    """
    Find every module, class and function that has no docstring.

    Requires:
        - paths are Python files that parse

    Ensures:
        - Returns a list of strings, one `path:line missing-docstring kind name` for each one found.

    Raises:
        - SyntaxError when a file does not parse
    """
    missing = []
    for path in paths:
        tree = ast.parse( pathlib.Path( path ).read_text( encoding="utf-8" ), filename=str( path ) )
        for node in ast.walk( tree ):
            if not isinstance( node, ( ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef ) ): continue
            if ast.get_docstring( node, clean=False ) is not None: continue
            name = "<module>" if isinstance( node, ast.Module ) else node.name
            line = 1 if isinstance( node, ast.Module ) else node.lineno
            missing.append( f"{path}:{line} missing-docstring {type( node ).__name__} {name}" )
    return missing


def list_package_files():
    """
    List every Python file of the package, tests included, except the verbatim copies.

    Ensures:
        - Returns a sorted list of paths, with no cache folders and none of `VERBATIM_COPIES`.

    Raises:
        - nothing
    """
    return sorted( path for path in PACKAGE.rglob( "*.py" ) if "__pycache__" not in path.parts and path.relative_to( PACKAGE ).as_posix() not in VERBATIM_COPIES )


class TestDocstringGate( unittest.TestCase ):

    """
    Gate the package's docstrings through lupin's linter.

    Fails on a missing docstring or a linter finding, and skips when no usable lupin checkout or interpreter exists. A second test proves the gate reports what it should.
    """
    def setUp( self ):
        """
        Find lupin and an interpreter, or skip the test.

        Ensures:
            - Sets `lupin_root` and `interpreter`, or skips with a sentence that names the reason.

        Raises:
            - unittest.SkipTest when no checkout or interpreter is usable
        """
        self.lupin_root = find_lupin_root()
        if self.lupin_root is None: self.skipTest( f"no lupin checkout holds {LINTER_RELATIVE}: set LUPIN_ROOT to one" )
        self.interpreter = find_linter_interpreter( self.lupin_root )
        if self.interpreter is None: self.skipTest( "no interpreter can import lupin's linter: set LUPIN_DOCSTRING_PYTHON to one that has its requirements" )

    def test_the_package_has_no_missing_docstring_and_no_linter_finding( self ):
        """
        Verify that every file of the package, tests included, passes the gate.

        Ensures:
            - The list of missing docstrings and the list of linter findings are both empty.

        Raises:
            - AssertionError listing each problem as `path:line rule message`
        """
        paths    = list_package_files()
        problems = find_missing_docstrings( paths ) + lint_files( self.interpreter, self.lupin_root, paths )
        header   = f"linter from lupin {self.lupin_root} at commit {read_linter_commit( self.lupin_root )}, run by {self.interpreter}"
        self.assertEqual( problems, [], f"\n{header}\n" + "\n".join( problems ) )

    def test_the_gate_reports_a_missing_docstring_and_a_dated_docstring( self ):
        """
        Verify that the gate bites on a file with two known defects.

        Ensures:
            - The file's undocumented function is reported as missing.
            - The linter reports the ISO date in the other function's docstring.

        Raises:
            - AssertionError when either defect goes unreported
        """
        source = 'def bare():\n    return 1\n\n\ndef dated():\n    """\n    Fixed on 2026-12-06.\n    """\n    return 2\n'
        with tempfile.TemporaryDirectory() as work:
            path = pathlib.Path( work ) / "defective.py"
            path.write_text( source, encoding="utf-8" )
            missing  = find_missing_docstrings( [ path ] )
            findings = lint_files( self.interpreter, self.lupin_root, [ path ] )
        self.assertTrue( any( "FunctionDef bare" in line for line in missing ), missing )
        self.assertTrue( any( ":7 " in line for line in findings ), findings )


if __name__ == "__main__":
    unittest.main()
