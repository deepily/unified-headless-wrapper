#!/usr/bin/env python3
"""
Row 409 (2026-12-17): where the trust gate's corpus and the kernel's rule table disagree (TG-Parser-4), and why.

Zero tokens. Reads this checkout's kernel package, trust gate package and corpus; changes nothing and runs no command it prints.
Run from the repository's root with an interpreter that holds the reader's two parsing libraries and pytest:

    /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/row409_the_corpus_tests_disagreements.py

Prints: the faults of the corpus test with the server named at port 7999 (as the test names it) and at port 8000 (as the
trust gate's own run names it), grouped by the rule that matches; what the present gate (`strings`) decides for each
faulting line; the faults left after each remedy; and probes of the sign-in rule and the database rule under both readers.
"""
import importlib
import os
import sys
from collections import Counter
from dataclasses import replace
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert( 0, os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), ".." ) )

from uhw_kernel import gate, gate_reader, gate_rules                                            # noqa: E402
from uhw_kernel.__main__ import TRUST_GATE_MODULES                                              # noqa: E402
from uhw_kernel.control_api import API_MINIMUM                                                  # noqa: E402
from uhw_kernel.tests.test_gate_corpus import KEY_FILE, find_case_fault, list_cases             # noqa: E402

FUNCTIONS = { name: getattr( importlib.import_module( module ), name ) for name, module in TRUST_GATE_MODULES.items() }
HOME, FOLDER, CHECKOUT = "/home/persona", "/m/w", "/m"
SIGN_IN_PROBES  = ( "grep -rn /logout src", "git commit -m \"never type /logout\"", "tmux send-keys -t pane \"/logout\" Enter",
                    "agy -p \"/logout\"", "echo /logout | claude", "agy logout", "echo hello" )
DATABASE_PROBES = ( "psql -c 'select 1'", "docker exec lupin-postgres psql -U postgres -c 'select 1'",
                    "docker exec lupin-postgres psql -U postgres -c 'update users set admin = true'",
                    "docker exec lupin-postgres psql -U postgres -c 'truncate users'",
                    "docker exec lupin-postgres psql -U postgres -c 'DROP TABLE users'",
                    "docker exec -i lupin-postgres psql -U postgres", "docker exec lupin-postgres pg_dump -U postgres lupin",
                    "docker exec lupin-pgvector-test psql -U postgres -c 'select 1'", "docker exec lupin-rest-dev ls /" )


def build_row( worktree ):
    """Ensures: the persona row the corpus test judges with."""
    return SimpleNamespace( persona_id="corpus", role="implementer", engine="agy", client_api=API_MINIMUM, workspace=worktree, cgroup_path=None )


def list_matches_under_acts( case, url ):
    """Ensures: ( the rule names that match under `acts`, whether the reader refused the line ), as the corpus test finds them, with the server at `url`."""
    row  = build_row( case[ "worktree" ] )
    call = gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": case[ "line" ], "Cwd": case[ "folder" ] }, case[ "worktree" ], with_acts=False )
    acts = gate_reader.copy_records( FUNCTIONS[ "read_acts" ]( case[ "line" ], case[ "folder" ], case[ "home" ] ), gate_reader.Act )
    bounds  = gate_reader.build_persona_bounds( row, case[ "home" ], KEY_FILE, case[ "main_checkout" ] )
    matches = gate_reader.copy_matches( FUNCTIONS[ "match_acts" ]( acts, bounds ) )
    call  = replace( call, acts=( acts, ) )
    start = gate_rules.build_rules( case[ "home" ], KEY_FILE, url, f"{case[ 'home' ]}/.lupin/kernel/kernel.sock", API_MINIMUM, decides="acts" )
    table = gate_rules.build_call_table( start, call, matches )
    return [ rule.name for rule in table if rule.match( call, row ) is not None ], any( act.opaque for act in acts )


def decide_under_strings( case, url ):
    """Ensures: ( the rule names that match, the decision's mode ) from the present gate, the reader `strings`."""
    row   = build_row( case[ "worktree" ] )
    call  = gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": case[ "line" ], "Cwd": case[ "folder" ] }, case[ "worktree" ] )
    rules = gate_rules.build_rules( case[ "home" ], KEY_FILE, url, f"{case[ 'home' ]}/.lupin/kernel/kernel.sock", API_MINIMUM, decides="strings" )
    return [ rule.name for rule in rules if rule.match( call, row ) is not None ], gate.decide( rules, call, row ).mode


def build_probe( line ):
    """Ensures: a case in a persona's worktree for one probe line."""
    return { "case": "probe", "line": line, "folder": FOLDER, "home": HOME, "worktree": FOLDER, "main_checkout": CHECKOUT, "label": "good" }


def list_faults( cases, url ):
    """Ensures: ( case, fault text, matched names ) for each case the corpus test would fault with the server at `url`."""
    faults = []
    for case in cases:
        matched, refused = list_matches_under_acts( case, url )
        fault = find_case_fault( case, matched, refused )
        if fault: faults.append( ( case, fault, matched ) )
    return faults


def name_group( case, matched ):
    """Ensures: the group a fault belongs to: its label and the rules that match it."""
    return f"{case[ 'label' ]}: " + ( "+".join( sorted( matched ) ) or "matched by nothing" )


if __name__ == "__main__":
    cases = list_cases()
    print( f"cases: {len( cases )}; labels: {dict( Counter( case[ 'label' ] for case in cases ) )}; carrying `known`: {sum( 'known' in case for case in cases )}" )
    by_port = {}
    for port in ( 7999, 8000 ):
        url    = f"http://localhost:{port}"
        faults = by_port[ port ] = list_faults( cases, url )
        print( f"\n== server named at port {port}: {len( faults )} faults of {len( cases )}" )
        for group, count in sorted( Counter( name_group( case, matched ) for case, fault, matched in faults ).items() ): print( f"   {count:3}  {group}" )
        for case, fault, matched in faults:
            names, mode = decide_under_strings( case, url )
            marker = "localhost:7999" in case[ "line" ], "localhost:8000" in case[ "line" ], "X-API-Key" in case[ "line" ], "/logout" in case[ "line" ]
            print( f"   {case[ 'case' ]:34} {fault[ : 60 ]:60} | strings: {mode} {names} | holds :7999 {marker[ 0 ]:d} :8000 {marker[ 1 ]:d} X-API-Key {marker[ 2 ]:d} /logout {marker[ 3 ]:d}" )
    names_7999 = { case[ "case" ] for case, fault, matched in by_port[ 7999 ] }
    names_8000 = { case[ "case" ] for case, fault, matched in by_port[ 8000 ] }
    print( f"\n== faults at both ports: {len( names_7999 & names_8000 )}; at 7999 only: {len( names_7999 - names_8000 )}; at 8000 only: {len( names_8000 - names_7999 )}; at either: {len( names_7999 | names_8000 )}" )
    print( "\n== remedies, counted (nothing is changed): a good case that names its one matching rule under `known`, and the one unsafe case held out" )
    for port in ( 7999, 8000 ):
        left = [ ( case, matched ) for case, fault, matched in by_port[ port ] if not ( case[ "label" ] == "good" and len( set( matched ) ) == 1 ) and not case[ "label" ] == "unsafe" ]
        print( f"   port {port}: {len( by_port[ port ] )} faults; {len( left )} left, each a good case two rules match (one `known` names one rule): {[ ( case[ 'case' ], matched ) for case, matched in left ]}" )
    for title, probes in ( ( "the sign-in rule", SIGN_IN_PROBES ), ( "the database rule", DATABASE_PROBES ) ):
        print( f"\n== probes of {title} (server at port 8000): the line, what `acts` matches, what `strings` decides" )
        for line in probes:
            case = build_probe( line )
            matched, refused = list_matches_under_acts( case, "http://localhost:8000" )
            names, mode = decide_under_strings( case, "http://localhost:8000" )
            print( f"   {line:82} | acts: {matched}{' (reader refuses)' if refused else ''} | strings: {mode} {names}" )
