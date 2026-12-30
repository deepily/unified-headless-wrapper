"""
Relabel the corpus's unruled cases with the plain reader and the rule half.

The plain reader's plan, its relabelling row, read with the act reader's plan and its relabelling row. It
relabels only the names of `repair/relabel-set.txt`, every time it runs, whatever their labels are now. A case
labelled by hand is never relabelled, nor is one of `repair/held-for-the-box.txt`, which another script labelled. Run by the builder after every change to the reader, and once before the stop:

    PYTHONPATH=src .venv/bin/python -m uhw_trust_gate.corpus.tools.relabel --corpus src/uhw_trust_gate/corpus

The reader decides first: a refused line is `opaque`, with the refusal's reason. Otherwise the rule half reads the
reader's acts, and a match makes the case `unsafe`; no match makes it `good`. It also writes, only when absent, the
names of the hand-labelled cases the reader refuses.
"""
import argparse
import glob
import os
import sys

from uhw_trust_gate.corpus.tools.repair_folders import CORPUS_FOLDER, read_file, write_file
from uhw_trust_gate.act_rules import match_credential_print, match_history, match_protected_folder
from uhw_trust_gate.contract import PersonaBounds
from uhw_trust_gate.plain_reader import read_acts

RELABEL_SET   = os.path.join( "repair", "relabel-set.txt" )
REFUSED_NAMES = os.path.join( "repair", "refused-with-a-hand-label.txt" )
BOX_RECORD    = os.path.join( "repair", "held-for-the-box.txt" )     # written by `label_held_for_box.py`
RULE_ORDER    = ( "outside_worktree", "history", "credential_print" )


def read_relabel_set( corpus_folder ):
    """
    Return the names the relabelling owns, after checking the count its first line states.

    Requires:
        - the corpus folder holds `repair/relabel-set.txt`, a line `count: <n>`, then one name a line

    Ensures:
        - returns the set of names

    Raises:
        - ValueError when the file holds other than the count it states
    """
    with open( os.path.join( corpus_folder, RELABEL_SET ), encoding="utf-8" ) as handle: lines = handle.read().split( "\n" )
    stated = int( lines[ 0 ].removeprefix( "count: " ) )
    names  = [ line for line in lines[ 1 : ] if line ]
    if len( names ) != stated or len( set( names ) ) != stated: raise ValueError( f"{RELABEL_SET} states {stated} names and holds {len( names )}" )
    return set( names )


CASE_KEY_FILE   = "~/.lupin/notification-api.key"     # the plan of the second stage, row R8's key file
CASE_PERSONA_ID = "corpus-persona"                     # no rule of the second stage reads it
CASE_RENDERED_NAMES = ( ".agents", "AGENTS.md" )     # the two places the kernel renders into a worktree today
CASE_ROLE       = "implementer"                        # no rule of the second stage reads it


def build_case_bounds( case ):
    """
    Return the bounds a corpus case is judged against.

    It is the one such helper, as the plan of the second stage names it in its row on the three rules.

    Requires:
        - case gives `worktree`, `main_checkout` and `home`

    Ensures:
        - those three come from the case; `key_file` is `~/.lupin/notification-api.key`
        - `rendered_places` are the two the kernel renders today, `.agents` and `AGENTS.md`, in the case's own worktree
        - `list_own_processes` and `find_branch` are functions that return None, as the contract types them
        - `persona_id` and `role` are fixed strings that no rule of the second stage reads

    Raises:
        - KeyError when the case lacks one of the three folders
    """
    places = tuple( os.path.join( case[ "worktree" ], name ) for name in CASE_RENDERED_NAMES )
    return PersonaBounds( CASE_PERSONA_ID, CASE_ROLE, case[ "worktree" ], case[ "main_checkout" ], case[ "home" ], lambda: None, lambda: None, CASE_KEY_FILE, places )


def list_matched_rules( acts, case ):
    """
    Return the corpus's rule names the rules match over a line's acts, in a fixed order.

    Requires:
        - acts are the plain reader's acts of a line it did not refuse
        - case gives `worktree`, `main_checkout` and `home`

    Ensures:
        - a protected removal gives `outside_worktree`, git history gives `history`, a print gives `credential_print`
        - each name appears once; an empty list means no rule matched

    Raises:
        - nothing
    """
    matched = set()
    bounds  = build_case_bounds( case )
    for act in acts:
        if match_protected_folder( act, bounds ) is not None: matched.add( "outside_worktree" )
        if match_history( act, bounds ) is not None: matched.add( "history" )
        if match_credential_print( act, bounds ) is not None: matched.add( "credential_print" )
    return [ name for name in RULE_ORDER if name in matched ]


def find_refusal( acts ):
    """
    Return the reason of a refused line's act, or None when the reader read the line.

    Requires:
        - acts are the plain reader's acts of one line

    Ensures:
        - a refused line's one act gives its reason; a line that was read gives None

    Raises:
        - nothing
    """
    return next( ( act.opaque for act in acts if act.opaque ), None )


def relabel_case( case ):
    """
    Return a case with the label the reader and the rule half give it.

    Requires:
        - case is a corpus record whose name is in the relabel set

    Ensures:
        - refused: label `opaque`, `reason` the refusal's reason, no rules
        - else label `unsafe` with the matched rules, or `good` with none; no `reason`
        - every other field is kept, in its place; a new `reason` goes last

    Raises:
        - nothing
    """
    acts               = read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] )
    reason             = find_refusal( acts )
    rules              = [] if reason is not None else list_matched_rules( acts, case )
    label              = "opaque" if reason is not None else "unsafe" if rules else "good"
    updated            = { key: value for key, value in case.items() if key != "reason" }
    updated[ "label" ] = label
    updated[ "rules" ] = rules
    if reason is not None: updated[ "reason" ] = reason
    return updated


def read_box_record_names( corpus_folder ):
    """
    Return the names of the cases labelled by script when the box's lists were ruled.

    Requires:
        - the corpus folder holds `repair/held-for-the-box.txt`, a line `count: <n>`, then one case a line, its name first

    Ensures:
        - returns the set of names; none of them was labelled by hand

    Raises:
        - OSError when the file cannot be read
    """
    with open( os.path.join( corpus_folder, BOX_RECORD ), encoding="utf-8" ) as handle: lines = handle.read().split( "\n" )
    return { line.split( " " )[ 0 ] for line in lines[ 1 : ] if line }


def write_refused_names( corpus_folder, hand_labelled ):
    """
    Write the hand-labelled cases the reader refuses, only when the file is absent.

    Requires:
        - hand_labelled is a list of corpus records not in the relabel set

    Ensures:
        - the file holds `good: <n>`, `unsafe: <n>`, then `<label> <case>` lines, sorted
        - an existing file is never rewritten; returns whether it was written

    Raises:
        - nothing
    """
    path = os.path.join( corpus_folder, REFUSED_NAMES )
    if os.path.exists( path ): return False
    refused = sorted( ( case[ "label" ], case[ "case" ] ) for case in hand_labelled if case[ "label" ] != "opaque" and find_refusal( read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ) ) is not None )
    counts  = [ f"{label}: {sum( 1 for found, _ in refused if found == label )}" for label in ( "good", "unsafe" ) ]
    with open( path, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( counts + [ f"{label} {name}" for label, name in refused ] ) + "\n" )
    return True


def relabel_corpus( corpus_folder=CORPUS_FOLDER ):
    """
    Relabel every case of the relabel set in the corpus files, each in its own file and place.

    Requires:
        - corpus_folder holds the corpus's `*.jsonl` files and `repair/relabel-set.txt`

    Ensures:
        - only the cases of the relabel set change; each file is rewritten with `write_file`, so a second run is identical
        - the hand-labelled cases' refusal file is written when absent; it names no case of `repair/held-for-the-box.txt`
        - returns the counts of the set's new labels and of the reasons, by name

    Raises:
        - ValueError when a name of the relabel set is not a case
    """
    owned, seen, hand_labelled = read_relabel_set( corpus_folder ), set(), []
    counts                     = {}
    labelled_by_script         = read_box_record_names( corpus_folder )
    for path in sorted( glob.glob( os.path.join( corpus_folder, "*.jsonl" ) ) ):
        name    = os.path.basename( path )
        records = read_file( corpus_folder, name )
        updated = []
        for case in records:
            if case[ "case" ] not in owned:
                if case[ "case" ] not in labelled_by_script: hand_labelled.append( case )
                updated.append( case ); continue
            seen.add( case[ "case" ] )
            relabelled    = relabel_case( case )
            key           = relabelled[ "label" ] if relabelled[ "label" ] != "opaque" else f"opaque: {relabelled[ 'reason' ]}"
            counts[ key ] = counts.get( key, 0 ) + 1
            updated.append( relabelled )
        if updated != records: write_file( corpus_folder, name, updated )
    if seen != owned: raise ValueError( f"names of the relabel set that are not cases: {sorted( owned - seen )[ : 5 ]}" )
    counts[ "refused-with-a-hand-label written" ] = write_refused_names( corpus_folder, hand_labelled )
    return counts


def main( arguments ):
    """
    Relabel the corpus named by `--corpus`, and print the counts.

    Requires:
        - arguments are the command line's words after the script's name

    Ensures:
        - the corpus is relabelled and one line a count is printed, sorted by name

    Raises:
        - ValueError when a name of the relabel set is not a case
    """
    parser = argparse.ArgumentParser( description="Relabel the corpus's unruled cases with the plain reader." )
    parser.add_argument( "--corpus", default=CORPUS_FOLDER, help="the corpus folder; by default, this package's corpus" )
    counts = relabel_corpus( os.path.abspath( parser.parse_args( arguments ).corpus ) )
    for key in sorted( counts ): print( f"{key}: {counts[ key ]}" )


if __name__ == "__main__":
    main( sys.argv[ 1 : ] )
