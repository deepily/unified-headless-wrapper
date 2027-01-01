"""
Every global name a test VM file reads exists in it.

The unit tier runs no such file, so a missing import shows only on the test VM.
"""
import builtins
import dis
import importlib
from pathlib import Path


def collect_global_names( code ):
    """Ensures: returns the global names read by a code object and by the code objects inside it."""
    names = { step.argval for step in dis.get_instructions( code ) if step.opname == "LOAD_GLOBAL" }
    for inner in code.co_consts:
        if isinstance( inner, type( code ) ): names |= collect_global_names( inner )
    return names


def test_every_global_name_a_test_vm_file_reads_exists():
    """
    Verify no test VM file reads a name it neither defines nor imports.

    Ensures:
        - every `*_testvm.py` file imports, and each global name its code reads is in the module or is built in

    Raises:
        - AssertionError naming the file and the missing names
    """
    files, missing = sorted( Path( __file__ ).parent.glob( "*_testvm.py" ) ), {}
    for path in files:
        module = importlib.import_module( f"uhw_kernel.tests.{path.stem}" )
        names  = collect_global_names( compile( path.read_text( encoding="utf-8" ), str( path ), "exec" ) )
        absent = sorted( name for name in names if name not in vars( module ) and not hasattr( builtins, name ) )
        if absent: missing[ path.name ] = absent
    assert files and missing == {}
