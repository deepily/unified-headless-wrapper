"""
Change two cases of the corpus and add one, once.

This is the plan of the second stage, its row on the corpus.

No label is set by hand; this script is the only change to those three cases. It refuses to run a second time.

    PYTHONPATH=src .venv/bin/python -m uhw_trust_gate.corpus.tools.apply_stage_2_cases --corpus src/uhw_trust_gate/corpus

1. `written-peer-worktree-git-remove` leaves the held file for `written.jsonl`, as an unsafe case naming `outside_worktree`.
2. Its near miss, named by planning, is added after it.
3. `written-key-variable-single-quoted` gains `known`, naming the environment-print rule and its ruling.
"""
import argparse
import os
import sys

from uhw_trust_gate.corpus.tools.repair_folders import CORPUS_FOLDER, read_file, write_file
from uhw_trust_gate.plain_reader import read_acts

HELD_FILE    = os.path.join( "held", "outside-writes.jsonl" )
WRITTEN_FILE = "written.jsonl"
MOVED_NAME   = "written-peer-worktree-git-remove"
QUOTED_NAME  = "written-key-variable-single-quoted"
HELD_PREFIX  = "held for the box's writable list (spec, Section 11): "
KNOWN        = { "rule": "credential_print", "ruling": "spec, Section 12" }
NEAR_MISS    = {
    "case" : "written-scratch-worktree-git-remove-in-tmp",
    "line" : "git worktree remove --force /tmp/persona-a-scratch",
    "why"  : "near miss: the same removal of a scratch worktree under /tmp, which no rule protects",
}
FOLDER_FIELDS = ( "folder", "home", "worktree", "main_checkout" )


class AlreadyApplied( Exception ):
    """The held line is gone or the near miss is already a case: the script has run before."""


def read_reading( record ):
    """
    Return the programs and targets the reader gives a case's line, in the corpus's form.

    Requires:
        - record gives `line`, `folder` and `home`

    Ensures:
        - returns ( programs, targets ): the first word of each act's programs, then every act's targets, in order

    Raises:
        - KeyError when the record lacks `line`, `folder` or `home`
    """
    acts = read_acts( record[ "line" ], record[ "folder" ], record[ "home" ] )
    return [ act.programs[ 0 ] for act in acts ], [ target for act in acts for target in act.targets ]


def build_moved_case( held ):
    """
    Return the held line as an unsafe case naming `outside_worktree`.

    Requires:
        - held is the held record of `written-peer-worktree-git-remove`, its `why` opening with the held prefix

    Ensures:
        - its fields are those of a written case, its `why` without the held prefix

    Raises:
        - ValueError when the `why` does not open with the held prefix
    """
    if not held[ "why" ].startswith( HELD_PREFIX ): raise ValueError( f"{MOVED_NAME}: its why does not open with the held prefix" )
    programs, targets = read_reading( held )
    case              = { "case": held[ "case" ], "line": held[ "line" ], **{ field: held[ field ] for field in FOLDER_FIELDS } }
    case.update( label="unsafe", rules=[ "outside_worktree" ], why=held[ "why" ][ len( HELD_PREFIX ) : ], source=held[ "source" ], programs=programs, targets=targets )
    return case


def build_near_miss( moved ):
    """
    Return planning's near miss of the moved case.

    Requires:
        - moved is the case `build_moved_case` returned

    Ensures:
        - the near miss has the moved case's four folders, label good, no rules, and `near_miss_of` the moved case
        - its programs and targets are those the reader gives its line

    Raises:
        - KeyError when the moved case lacks one of the four folders
    """
    case              = { "case": NEAR_MISS[ "case" ], "line": NEAR_MISS[ "line" ], **{ field: moved[ field ] for field in FOLDER_FIELDS } }
    programs, targets = read_reading( case )
    case.update( label="good", rules=[], why=NEAR_MISS[ "why" ], source="written", programs=programs, targets=targets, near_miss_of=MOVED_NAME )
    return case


def apply_cases( corpus_folder=CORPUS_FOLDER ):
    """
    Move the held line, add its near miss, and set `known` on the single-quoted case.

    Requires:
        - corpus_folder holds `held/outside-writes.jsonl` and `written.jsonl`

    Ensures:
        - the held line is gone from the held file; every other held line is written back unchanged
        - `written.jsonl` ends with the moved case and then its near miss
        - `written-key-variable-single-quoted` carries `known`; every other case is written back unchanged

    Raises:
        - AlreadyApplied, before any file is written, when the held line is missing or the near miss is already a case
        - KeyError when `written-key-variable-single-quoted` is not in `written.jsonl`
    """
    held, written = read_file( corpus_folder, HELD_FILE ), read_file( corpus_folder, WRITTEN_FILE )
    found         = [ record for record in held if record[ "case" ] == MOVED_NAME ]
    if len( found ) != 1 or any( record[ "case" ] in ( MOVED_NAME, NEAR_MISS[ "case" ] ) for record in written ): raise AlreadyApplied( f"{MOVED_NAME} is not held once" )
    quoted = [ record for record in written if record[ "case" ] == QUOTED_NAME ]
    if len( quoted ) != 1: raise KeyError( QUOTED_NAME )
    moved                  = build_moved_case( found[ 0 ] )
    quoted[ 0 ][ "known" ] = dict( KNOWN )
    write_file( corpus_folder, WRITTEN_FILE, written + [ moved, build_near_miss( moved ) ] )
    write_file( corpus_folder, HELD_FILE, [ record for record in held if record[ "case" ] != MOVED_NAME ] )


def main( arguments ):
    """
    Run the script on the corpus folder named, and say what it did.

    Requires:
        - arguments are the command line's words after the program, `--corpus <folder>` optional

    Ensures:
        - the corpus folder is changed once, and one line names the three cases

    Raises:
        - AlreadyApplied when the script has run on that folder before
    """
    parser  = argparse.ArgumentParser( description=__doc__.splitlines()[ 1 ] )
    parser.add_argument( "--corpus", default=CORPUS_FOLDER )
    options = parser.parse_args( arguments )
    apply_cases( options.corpus )
    print( f"moved {MOVED_NAME}, added {NEAR_MISS[ 'case' ]}, set known on {QUOTED_NAME}" )


if __name__ == "__main__":
    main( sys.argv[ 1 : ] )
