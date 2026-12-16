"""
The kernel's side of `trust-gate.contract-1`: TG-Reader-1 and its half of TG-Rules-1.

The file is read from the project root, or from `TRUST_GATE_CONTRACT` when that is set. Every assertion names the path read.
"""
import copy
import dataclasses
import json
import os

import pytest

from uhw_kernel import gate_reader
from uhw_kernel.tests.project_paths import get_project_root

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


@pytest.mark.parametrize( "name", [ "match_acts", "build_boxed_line" ] )
def test_other_inputs_of_a_called_function_are_found( document, name ):
    """Case 7: the inputs of `match_acts` or of `build_boxed_line`, as the kernel calls them."""
    changed = copy.deepcopy( document )
    changed[ "functions" ][ name ][ "inputs" ].reverse()
    assert find_differences( changed ) == [ f"inputs of {name}" ], find_contract_path()


def test_the_opaque_act_and_every_act_need_their_folder():
    """An act or an opaque act built without its folder fails to build."""
    with pytest.raises( TypeError ): gate_reader.Act( "x", (), (), (), (), "" )
    with pytest.raises( TypeError ): gate_reader.build_opaque_act( "x", "why" )
    assert gate_reader.build_opaque_act( "x", "", "/w" ).opaque
