#!/usr/bin/env python3
"""Row 206: the tests of phase 3's stop, by name. Zero tokens; reads this checkout only, runs no test.

It reads the reviewed plan of the first stage for the tests it names at phase 3's stop on the test VM, and the tests it
leaves to later stages; then the builder's test files under `src/uhw_kernel/tests/`, and says for each named test whether
a test function carries its name behind the `testvm` marker, in the unit tier, in both or in neither. It also lists the
hook events the workspace's hooks file names, since AGY gives its model's name only in a hook's payload.

    python3 src/captures/row206_stop_tests_by_name.py            # the table
    python3 src/captures/row206_stop_tests_by_name.py --check    # exits 1 while a named test has no test function
"""
import pathlib
import re
import sys

ROOT  = pathlib.Path( __file__ ).resolve().parents[ 2 ]
PLAN  = ROOT / "src/rnd/v0.0.1/plans/reviews/stage-1/2026.12.01-plan-stage-1-kernel-1-and-kernel-2-reviewed.md"
TESTS = ROOT / "src/uhw_kernel/tests"
STOP_HEADING  = "**Tests proved at this stop on the test VM"
LATER_HEADING = "## Tests of these gates proved in later stages"


def read_table_names( lines, heading, gate ):
    """Ensures: the first cell of each row of the first table after `heading` whose second cell is `gate`, in order."""
    start = next( i for i, line in enumerate( lines ) if line.startswith( heading ) )
    names, in_table = [], False
    for line in lines[ start + 1: ]:
        if line.startswith( "|" ):
            in_table = True
            cells = [ cell.strip() for cell in line.strip().strip( "|" ).split( "|" ) ]
            if len( cells ) > 1 and cells[ 1 ] == gate: names.append( cells[ 0 ] )
        elif in_table: break
    return names


def find_test_functions():
    """Ensures: { test name such as 'Quota-13': { 'testvm': [...], 'unit': [...] } } from each `def test_<word>_<n>_…`."""
    found = {}
    for path in sorted( TESTS.glob( "test_*.py" ) ):
        text = path.read_text()
        tier = "testvm" if re.search( r"^pytestmark\s*=\s*pytest\.mark\.testvm", text, re.M ) else "unit"
        for function in re.findall( r"^def (test_[a-z]+_\d+_\w+)", text, re.M ):
            word, number = re.match( r"test_([a-z]+)_(\d+)_", function ).groups()
            found.setdefault( f"{word.capitalize()}-{number}", { "testvm": [], "unit": [] } )[ tier ].append( f"{path.name}::{function}" )
    return found


def find_header_mentions( name ):
    """Ensures: the unit-tier test files whose module docstring names the test (a test proved under another function name)."""
    return [ path.name for path in sorted( TESTS.glob( "test_*.py" ) )
             if "pytest.mark.testvm" not in path.read_text() and re.search( rf"\b{re.escape( name )}\b", ( path.read_text().split( '"""' ) + [ "" ] )[ 1 ] ) ]


def main():
    lines     = PLAN.read_text().splitlines()
    stop      = read_table_names( lines, STOP_HEADING, "Kernel-2" )
    later     = read_table_names( lines, LATER_HEADING, "Kernel-2" )
    functions = find_test_functions()
    print( f"plan: {PLAN.relative_to( ROOT )}" )
    print( f"named at phase 3's stop, with Kernel-2: {len( stop )}" )
    print( f"left to later stages, with Kernel-2:    {len( later )} ({', '.join( later )})" )
    print()
    print( f"{'test':<14}{'testvm':<8}{'unit':<6}where" )
    missing = []
    for name in stop:
        held    = functions.get( name, { "testvm": [], "unit": [] } )
        mention = [] if held[ "testvm" ] or held[ "unit" ] else find_header_mentions( name )
        where   = "; ".join( held[ "testvm" ] + held[ "unit" ] ) or ( "named in the header of " + ", ".join( mention ) if mention else "NO TEST FUNCTION" )
        if not held[ "testvm" ] and not held[ "unit" ] and not mention: missing.append( name )
        print( f"{name:<14}{len( held[ 'testvm' ] ):<8}{len( held[ 'unit' ] ) or ( 'hdr' if mention else 0 )!s:<6}{where[ :150 ]}" )
    testvm_all = sorted( function for held in functions.values() for function in held[ "testvm" ] )
    outside    = sorted( name for name, held in functions.items() if held[ "testvm" ] and name not in stop )
    print()
    print( f"test functions behind the testvm marker: {len( testvm_all )}" )
    print( f"  of the plan's {len( stop )} names:            {sum( 1 for name in stop if functions.get( name, {} ).get( 'testvm' ) )}" )
    print( f"  under a name the plan's table lacks: {', '.join( outside ) or 'none'}" )
    print( f"named tests with a unit test only:     {', '.join( name for name in stop if not functions.get( name, {} ).get( 'testvm' ) and name not in missing )}" )
    print( f"named tests with no test function:     {', '.join( missing ) or 'none'}" )
    launch = ( ROOT / "src/uhw_kernel/launch.py" ).read_text()
    print( f"hook events launch.py writes into the hooks file: {', '.join( sorted( set( re.findall( r'(PreToolUse|PostToolUse|Stop|SessionStart|UserPromptSubmit)', launch ) ) ) )}" )
    return 1 if "--check" in sys.argv and missing else 0


if __name__ == "__main__":
    sys.exit( main() )
