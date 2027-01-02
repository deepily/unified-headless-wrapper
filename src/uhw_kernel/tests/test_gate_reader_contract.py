"""
The kernel's side of `trust-gate.contract-1`: TG-Reader-1 and its half of TG-Rules-1.

The file is read from the project root, or from `TRUST_GATE_CONTRACT` when that is set. Every assertion names the path read.
"""
import configparser
import copy
import dataclasses
import json
import os

import pytest

from uhw_kernel import gate_reader
from uhw_kernel.config.kernel_settings import SETTINGS
from uhw_kernel.engine_account_host import make_shared_hook_file
from uhw_kernel.tests.project_paths import get_project_root
from uhw_kernel.tests.start_support import build_linked_worktree

CONTRACT_RELATIVE = "src/rnd/v0.0.1/trust-gate/trust-gate.contract-1.json"


def find_contract_path():
    """Return the contract file's path: the environment's, or the project's."""
    return os.environ.get( "TRUST_GATE_CONTRACT" ) or os.path.join( str( get_project_root() ), CONTRACT_RELATIVE )


@pytest.fixture
def document():
    """Return the parsed contract file."""
    with open( find_contract_path(), encoding="utf-8" ) as handle: return json.load( handle )


def find_differences( document, **keywords ):
    """Return the check's answer over the kernel's records."""
    return gate_reader.list_contract_differences( document, **keywords )


def test_the_kernels_records_and_functions_agree_with_the_file( document ):
    """The records, their types, the functions and their inputs equal the file."""
    print( f"contract file read: {find_contract_path()}" )        # named on a pass as on a failure
    assert find_differences( document, read_acts=gate_reader.read_acts ) == [], find_contract_path()


def test_a_changed_revision_is_found( document ):
    """Case 1: the contract or its revision."""
    document[ "revision" ] += 1
    assert find_differences( document ) == [ "contract or revision" ], find_contract_path()


def test_a_changed_field_order_is_found( document ):
    """Case 2: a record's field names or their order."""
    fields = document[ "records" ][ "Act" ][ "fields" ]
    fields[ 0 ], fields[ 1 ] = fields[ 1 ], fields[ 0 ]
    assert find_differences( document ) == [ "fields of Act" ], find_contract_path()


def test_a_changed_type_wording_is_found( document ):
    """Case 3: the file's type wording."""
    document[ "records" ][ "Act" ][ "fields" ][ -1 ][ "type" ] = "str"
    assert find_differences( document ) == [ "type of Act.folder" ], find_contract_path()


@pytest.mark.parametrize( "annotation", [ str, int ] )
def test_a_drifted_annotation_is_found_even_outside_the_mapping( document, annotation ):
    """Case 4: an annotation that drifts, among them one the mapping does not hold."""
    drifted = dataclasses.make_dataclass( "PersonaBounds", [ ( item.name, annotation if item.name == "key_file" else item.type ) for item in dataclasses.fields( gate_reader.PersonaBounds ) ] )
    records = { **gate_reader.RECORDS, "PersonaBounds": drifted }
    expected = [] if annotation is str else [ "type of PersonaBounds.key_file" ]
    assert find_differences( document, records=records ) == expected, find_contract_path()


@pytest.mark.parametrize( "change", [ "missing", "added" ] )
def test_a_function_missing_or_added_is_found( document, change ):
    """Case 5: a function missing or added among the four."""
    if change == "missing": del document[ "functions" ][ "build_general_key" ]
    else: document[ "functions" ][ "read_more" ] = {}
    assert find_differences( document ) == [ "functions" ], find_contract_path()


def test_other_inputs_of_read_acts_are_found( document ):
    """Case 6: the inputs of `read_acts`, which the kernel offers."""
    def read_acts( line, folder, home ): """Stand in for the kernel's reader."""
    assert find_differences( document, read_acts=read_acts ) == [], find_contract_path()
    document[ "functions" ][ "read_acts" ][ "inputs" ].append( "row" )
    assert find_differences( document, read_acts=read_acts ) == [ "inputs of read_acts" ], find_contract_path()


@pytest.mark.parametrize( "name", [ "match_acts", "match_file_call", "build_boxed_line" ] )
def test_other_inputs_of_a_called_function_are_found( document, name ):
    """Case 7: the inputs of a function the kernel calls, as it calls them."""
    changed = copy.deepcopy( document )
    changed[ "functions" ][ name ][ "inputs" ].reverse()
    assert find_differences( changed ) == [ f"inputs of {name}" ], find_contract_path()


def test_the_opaque_act_and_every_act_need_their_folder():
    """An act or an opaque act built without its folder fails to build."""
    with pytest.raises( TypeError ): gate_reader.Act( "x", (), (), (), (), "" )
    with pytest.raises( TypeError ): gate_reader.build_opaque_act( "x", "why" )
    assert gate_reader.build_opaque_act( "x", "", "/w" ).opaque


def read_baseline():
    """Return the baseline block of the settings fixture, a setting's name to its text."""
    parser = configparser.ConfigParser( interpolation=None )
    parser.read( get_project_root() / "src" / "uhw_kernel" / "tests" / "fixtures" / "kernel_settings_baseline.ini", encoding="utf-8" )
    return dict( parser.items( "Lupin: Baseline" ) )


def test_the_kernels_settings_and_their_defaults_agree_with_the_file( document ):
    """The settings' values and defaults equal the file's, from the kernel's own entries."""
    assert find_differences( document, settings=SETTINGS, defaults=read_baseline() ) == [], find_contract_path()


@pytest.mark.parametrize( "name, changes", [
    ( "kernel gate reader", { "words": ( "strings", "acts" ) } ),
    ( "kernel gate box enabled", { "kind": "word", "words": ( "false", "maybe" ) } ),
    ( "kernel gate box shared writable folders", { "kind": "sentence" } ),
] )
def test_a_settings_values_that_drift_are_found( document, name, changes ):
    """Case 8: a setting's values against `kernel_settings.SETTINGS`."""
    settings = tuple( dataclasses.replace( item, **changes ) if item.name == name else item for item in SETTINGS )
    assert find_differences( document, settings=settings, defaults=read_baseline() ) == [ f"values of {name}" ], find_contract_path()


@pytest.mark.parametrize( "name, value", [ ( "kernel gate reader", "acts" ), ( "kernel gate box enabled", "true" ),
                                           ( "kernel gate box shared writable folders", "/srv" ), ( "kernel gate reader", None ) ] )
def test_a_default_that_drifts_is_found( document, name, value ):
    """Case 9: a default against the baseline fixture; a missing line is one that differs."""
    defaults = { **read_baseline(), name: value }
    if value is None: del defaults[ name ]
    assert find_differences( document, settings=SETTINGS, defaults=defaults ) == [ f"default of {name}" ], find_contract_path()


def test_the_real_box_line_accepts_the_kernels_facts_with_no_rendered_place( home_folder ):
    """
    The trust gate builds the line from the kernel's facts, the new field at its default.

    Requires:
        - the trust gate's box module is on this branch

    Ensures:
        - the line ends in the engine's words and holds no bind under the worktree but the worktree's own

    Raises:
        - AssertionError, or the trust gate's refusal, when the facts are not accepted
    """
    box = pytest.importorskip( "uhw_trust_gate.box_line" )

    class HostWithBwrap( box.Host ):
        """The real host, with `bwrap` taken as present."""
        def find_program( self, name ):
            """
            Say where a program would be.

            Requires:
                - name is a program's name

            Ensures:
                - returns a path for any name

            Raises:
                - nothing
            """
            return f"/usr/bin/{name}"

    for name in ( "home", "state" ): ( home_folder / name ).mkdir( parents=True )
    build_linked_worktree( home_folder / "main", home_folder / "worktree" )          # the box refuses a worktree whose git entry it cannot confirm
    assert make_shared_hook_file( str( home_folder / "home" ) ) is None
    worktree = str( home_folder / "worktree" )
    facts    = gate_reader.BoxFacts( worktree, str( home_folder / "main" ), str( home_folder / "state" ), str( home_folder / "home" ), "~/k.key" )
    line     = box.build_boxed_line( [ "engine", "--go" ], facts, HostWithBwrap() )
    assert facts.rendered_places == () and line[ -2: ] == [ "engine", "--go" ]
    assert [ word for word in line if word.startswith( worktree ) ] == [ worktree, worktree ]


def test_the_real_rules_accept_the_kernels_bounds_with_no_rendered_place():
    """
    The trust gate's rules read the kernel's own bounds, the new field left at its default.

    Requires:
        - the trust gate's rules module is on this branch

    Ensures:
        - an `ls` of the worktree and a redirect into it are matched by no rule

    Raises:
        - AssertionError, or the trust gate's own error, when the bounds are not accepted
    """
    rules  = pytest.importorskip( "uhw_trust_gate.act_rules" )
    bounds = gate_reader.PersonaBounds( "p", "implementer", "/m/w", "/m", "/home/persona", lambda: None, lambda: None, "~/k.key" )
    acts   = [ gate_reader.Act( "ls > out", ( "ls", ), ( "ls", ), (), ( ( "write", "/m/w/AGENTS.md" ), ), "", "/m/w" ) ]
    assert bounds.rendered_places == () and rules.match_acts( acts, bounds ) == []
