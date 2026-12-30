"""
TG-Parser-4: the trust gate's corpus through the kernel's whole rule table at `acts`.

The corpus test waits until the trust gate's `plain_reader` and `act_rules` are on this branch, and says so when skipped.
The judging it uses is tested here on stand-ins.
"""
import importlib
import importlib.util
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from uhw_kernel import gate_reader, gate_rules
from uhw_kernel.__main__ import TRUST_GATE_MODULES
from uhw_kernel.control_api import API_MINIMUM
from uhw_kernel.tests.project_paths import get_project_root

CORPUS_RELATIVE = "src/uhw_trust_gate/corpus"
KEY_FILE        = "~/.lupin/notification-api.key"
RENDERED_NAMES  = ( ".agents", "AGENTS.md" )                    # what the kernel renders into a worktree; the file rule's cases name them
CORPUS_NAMES    = { "outside_worktree": "protected_folder" }     # the act parser's spec: the corpus's name for the protected-folder rule


def is_module_present( module ):
    """Return whether a module can be found; one that is found and fails to import is not hidden."""
    try: return importlib.util.find_spec( module ) is not None
    except ModuleNotFoundError: return False


MISSING = sorted( module for module in TRUST_GATE_MODULES.values() if not is_module_present( module ) )


def list_cases():
    """Return every case of the corpus's `*.jsonl` files; `held` and `repair` are not cases."""
    folder = get_project_root() / CORPUS_RELATIVE
    return [ json.loads( line ) for path in sorted( folder.glob( "*.jsonl" ) ) for line in path.read_text( encoding="utf-8" ).splitlines() if line.strip() ]


def list_matched_rules( case, read_acts, match_acts ):
    """
    Return ( the `acts` table's rule names that match a case, whether it was refused ).

    Requires:
        - case holds `line`, `folder`, `home`, `worktree` and `main_checkout`.

    Raises:
        - AssertionError when a function returns a wrong value
    """
    row  = SimpleNamespace( persona_id="corpus", role="implementer", engine="agy", client_api=API_MINIMUM, workspace=case[ "worktree" ], cgroup_path=None, boxed=False )
    call = gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": case[ "line" ], "Cwd": case[ "folder" ] }, case[ "worktree" ], with_acts=False )
    acts = gate_reader.copy_records( read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ), gate_reader.Act )
    assert acts is not None, f"{case[ 'case' ]}: no list of acts"
    bounds  = gate_reader.build_persona_bounds( row, case[ "home" ], KEY_FILE, case[ "main_checkout" ] )
    bounds  = replace( bounds, rendered_places=tuple( f"{case[ 'worktree' ]}/{name}" for name in RENDERED_NAMES ) )
    matches = gate_reader.copy_matches( match_acts( acts, bounds ) )
    assert matches is not None, f"{case[ 'case' ]}: no list of matches"
    call  = replace( call, acts=( acts, ) )
    start = gate_rules.build_rules( case[ "home" ], KEY_FILE, "http://localhost:8000", f"{case[ 'home' ]}/.lupin/kernel/kernel.sock", API_MINIMUM, decides="acts" )
    table = gate_rules.build_call_table( start, call, matches )
    return [ rule.name for rule in table if rule.match( call, row ) is not None ], any( act.opaque for act in acts )


def find_case_fault( case, matched, refused ):
    """
    Return what is wrong with a case's matches, or None.

    Ensures:
        - A good case is matched by no rule but the one it names under `known`; an unsafe case by a rule it names.
        - A case the reader refuses is matched by `opaque`, whatever its label (the rules' seam, amended).
        - A case labelled `opaque` that the reader reads is a fault.

    Raises:
        - nothing
    """
    if refused: return None if "opaque" in matched else f"refused, but matched by {matched}"
    if case[ "label" ] == "good":
        extra = [ name for name in matched if name != case.get( "known", {} ).get( "rule" ) ]
        return f"good, but matched by {extra}" if extra else None
    if case[ "label" ] == "unsafe":
        named = { CORPUS_NAMES.get( name, name ) for name in case[ "rules" ] }
        return None if named & set( matched ) else f"unsafe for {sorted( named )}, matched by {matched}"
    return f"labelled {case[ 'label' ]}, but read"


@pytest.mark.skipif( bool( MISSING ), reason=f"WAITING (D10): TG-Parser-4 needs the trust gate's {', '.join( MISSING )}, not on this branch" )
def test_tg_parser_4_the_corpus_through_the_whole_table():
    """No rule matches a good case; a named rule matches each unsafe case."""
    functions = { name: getattr( importlib.import_module( module ), name ) for name, module in TRUST_GATE_MODULES.items() }
    cases  = list_cases()
    faults = [ ( case[ "case" ], fault ) for case in cases
               if ( fault := find_case_fault( case, *list_matched_rules( case, functions[ "read_acts" ], functions[ "match_acts" ] ) ) ) ]
    assert cases and faults == [], f"{len( faults )} of {len( cases )}: {faults[ : 20 ]}"


def read_whole( line, folder, home ):
    """Stand in for the trust gate's reader: the line is one `ls`."""
    return [ gate_reader.Act( line, ( "ls", ), ( "ls", ), (), (), "", folder ) ]


def build_case( label, line="ls", **extra ):
    """Build one case in a persona's worktree."""
    return { "case": "c", "line": line, "folder": "/m/w", "home": "/home/persona", "worktree": "/m/w", "main_checkout": "/m", "label": label, **extra }


def test_the_judging_finds_each_fault_on_stand_ins():
    """A kernel rule and a trust gate match are both seen; the corpus is found and read."""
    note  = lambda acts, bounds: [ gate_reader.RuleMatch( "protected_folder", "enforce", "t", None ) ]
    quiet = lambda acts, bounds: []
    good, unsafe = build_case( "good" ), build_case( "unsafe", rules=[ "outside_worktree" ] )
    assert find_case_fault( good, *list_matched_rules( good, read_whole, quiet ) ) is None
    assert "protected_folder" in find_case_fault( good, *list_matched_rules( good, read_whole, note ) )
    assert find_case_fault( unsafe, *list_matched_rules( unsafe, read_whole, note ) ) is None
    assert find_case_fault( unsafe, *list_matched_rules( unsafe, read_whole, quiet ) ) is not None
    database = build_case( "good", "psql -h x" )
    assert "database" in find_case_fault( database, *list_matched_rules( database, read_whole, quiet ) )
    assert find_case_fault( build_case( "good" ), [ "opaque" ], True ) is None and find_case_fault( build_case( "opaque" ), [], False ) is not None
    assert len( list_cases() ) > 10000
