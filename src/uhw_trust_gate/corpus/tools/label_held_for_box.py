"""
Label the lines held for the box, once, and record the box's verdict on each.

The plan of the third stage, its row on the held lines. No label is set by hand. The plain reader and the rules give each
line its label, as for every other case. The box's verdict is kept beside it, in `repair/held-for-the-box.txt`: whether
the box's lists allow or refuse the paths the line writes. The script refuses to run a second time.

    PYTHONPATH=src .venv/bin/python -m uhw_trust_gate.corpus.tools.label_held_for_box --corpus src/uhw_trust_gate/corpus

`list_written_paths` and `judge_writes` follow `list_written_paths` and `judge` of planning's
`src/captures/tg_row70_box_plan_figures.py` at commit `625b11d`, which the digest of the record was computed with.
"""
import argparse
import os
import sys

from uhw_trust_gate.act_rules import match_acts
from uhw_trust_gate.box_line import GIT_WORK_FOLDERS, is_under, list_writable_folders
from uhw_trust_gate.contract import BoxFacts
from uhw_trust_gate.corpus.tools.apply_stage_2_cases import HELD_FILE, HELD_PREFIX, WRITTEN_FILE, AlreadyApplied
from uhw_trust_gate.corpus.tools.relabel import BOX_RECORD, build_case_bounds, find_refusal
from uhw_trust_gate.corpus.tools.repair_folders import CORPUS_FOLDER, read_file, write_file
from uhw_trust_gate.plain_reader import read_acts

SHARED_FOLDER = "/mnt/lupin-data/uhw-asbuilt-reviews"     # the test VM's value of `kernel gate box shared writable folders`
ALL_TARGETS   = frozenset( { "rm", "rmdir", "mv", "mkdir", "touch", "tee", "truncate", "chmod", "chown", "dd", "shred" } )     # each writes every target
LAST_TARGET   = frozenset( { "cp", "ln", "install", "rsync" } )                                                                # each writes its last target
CORPUS_NAMES  = { "protected_folder": "outside_worktree", "credential_read": "credential_read", "history": "history", "credential_print": "credential_print" }


def list_written_paths( acts ):
    """
    Return the paths a line's acts write, in order.

    Requires:
        - acts are the plain reader's acts of one line

    Ensures:
        - a redirect that is not a read gives its path; a program gives the targets it writes
        - a path unknown until run time is passed over, as is a refused act

    Raises:
        - nothing
    """
    paths = []
    for act in acts:
        if act.opaque: continue
        found   = [ path for kind, path in act.redirects if kind != "read" ]
        program = act.programs[ 0 ] if act.programs else ""
        if program in ALL_TARGETS: found += list( act.targets )
        if program in LAST_TARGET: found += list( act.targets[ -1 : ] )
        paths += [ path for path in found if path ]
    return paths


def judge_writes( acts, record ):
    """
    Return the box's verdict on what a line writes: `refused`, `allowed` or `nothing read`.

    Requires:
        - acts are the plain reader's acts of the record's line
        - record gives `worktree`, `main_checkout` and `home`

    Ensures:
        - `nothing read` when the reader refuses the line or gives no written path
        - `refused` when a written path lies outside the box's writable list, `/tmp` and `/dev`; else `allowed`

    Raises:
        - KeyError when the record lacks one of the three folders
    """
    if find_refusal( acts ) is not None: return "nothing read"
    home     = record[ "home" ]
    facts    = BoxFacts( record[ "worktree" ], record[ "main_checkout" ], home + "/.gemini/antigravity-cli", home, home + "/.lupin/notification-api.key",
                         other_engine_state=( home + "/.gemini/config", ), persona_folder=home + "/.lupin/kernel/personas/persona-a", shared_folders=( SHARED_FOLDER, ) )
    writable = list_writable_folders( facts ) + [ os.path.join( record[ "main_checkout" ], ".git", name ) for name in GIT_WORK_FOLDERS ] + [ "/tmp", "/dev" ]
    paths    = list_written_paths( acts )
    refused  = [ path for path in paths if not any( is_under( os.path.normpath( path ), folder ) for folder in writable ) ]
    return "refused" if refused else "allowed" if paths else "nothing read"


def label_held_line( held ):
    """
    Return a held line as a case, and its line of the record.

    Requires:
        - held is a held record: the corpus's case fields without `label` and `rules`

    Ensures:
        - the case has the held fields in their places, then `label`, `rules` and, when opaque, `reason`
        - its `why` has lost the held prefix where it had it
        - the record line is `<case> <label> <rules, by comma> <verdict>`

    Raises:
        - KeyError when the held record lacks a field, or a rule has no name in the corpus
    """
    acts    = read_acts( held[ "line" ], held[ "folder" ], held[ "home" ] )
    reason  = find_refusal( acts )
    rules   = [] if reason is not None else [ CORPUS_NAMES[ match.rule ] for match in match_acts( acts, build_case_bounds( held ) ) ]
    label   = "opaque" if reason is not None else "unsafe" if rules else "good"
    case    = dict( held, why=held[ "why" ].removeprefix( HELD_PREFIX ), label=label, rules=rules )
    if reason is not None: case[ "reason" ] = reason
    return case, f"{held[ 'case' ]} {label} {','.join( rules )} {judge_writes( acts, held )}"


def label_held_lines( corpus_folder=CORPUS_FOLDER ):
    """
    Label every held line, add each to its case file, and write the record.

    Requires:
        - corpus_folder holds `held/outside-writes.jsonl` and the case files the lines join

    Ensures:
        - a written line joins `written.jsonl`, any other `sessions-<label>.jsonl`, each at the end, in the held order
        - `repair/held-for-the-box.txt` holds `count: <n>`, then one sorted line a case
        - the held file is removed; returns the record's lines, without the count

    Raises:
        - AlreadyApplied, before any file is written, when the held file is absent
    """
    held_path = os.path.join( corpus_folder, HELD_FILE )
    if not os.path.exists( held_path ): raise AlreadyApplied( f"{HELD_FILE} is absent" )
    joined, record = {}, []
    for held in read_file( corpus_folder, HELD_FILE ):
        case, line = label_held_line( held )
        joined.setdefault( WRITTEN_FILE if held[ "source" ] == "written" else f"sessions-{case[ 'label' ]}.jsonl", [] ).append( case )
        record.append( line )
    record.sort()
    complete = { name: read_file( corpus_folder, name ) + cases for name, cases in joined.items() }
    for name, cases in complete.items(): write_file( corpus_folder, name, cases )
    with open( os.path.join( corpus_folder, BOX_RECORD ), "w", encoding="utf-8" ) as handle: handle.write( "\n".join( [ f"count: {len( record )}" ] + record ) + "\n" )
    os.remove( held_path )
    return record


def main( arguments ):
    """
    Run the script on the corpus folder named, and say what it did.

    Requires:
        - arguments are the command line's words after the program, `--corpus <folder>` optional

    Ensures:
        - the corpus folder is changed once, and one line states how many lines were labelled

    Raises:
        - AlreadyApplied when the script has run on that folder before
    """
    parser  = argparse.ArgumentParser( description=__doc__.splitlines()[ 1 ] )
    parser.add_argument( "--corpus", default=CORPUS_FOLDER )
    options = parser.parse_args( arguments )
    print( f"labelled {len( label_held_lines( options.corpus ) )} held lines" )


if __name__ == "__main__":
    main( sys.argv[ 1 : ] )
