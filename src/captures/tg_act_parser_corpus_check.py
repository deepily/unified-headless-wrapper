#!/usr/bin/env python3
"""
tg_act_parser_corpus_check.py: planning's check of the act reader's corpus (TG-Item-2), before its narrative.

Zero tokens, read only. Prints counts and case names; no command line and no matched text is printed.

Run from the repository root. Parts 1 to 5 need only the standard library:

    python3 src/captures/tg_act_parser_corpus_check.py

Part 6 runs every case through the kernel's gate as it reads a line today (the string reader), and needs an
interpreter that holds pytest, because the gate's test helper imports it. The kernel builder's is used, read only:

    /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_act_parser_corpus_check.py

Part 6 takes about two minutes; `--no-gate` leaves it out.

`--corpus <folder>` reads another checkout's corpus by path (the builder's local commit); without it, the corpus of
the checkout this file is in. `--phase-1` judges part 1 against the figures the stage-1 plan states for the end of
its Phase 1 (`plans/2026.12.14-plan-stage-1-the-act-reader.md`, "The figures part 1 expects"), and part 2 against
the cases that plan's Section A names; without it part 1 reports the counts and judges none, as the plan asks after
its relabelling step. The run that ends the builder's Phase 1:

    python3 src/captures/tg_act_parser_corpus_check.py --no-gate --phase-1 \
        --corpus /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus

`--stage-3` judges part 1 against the figures the plan of the box's stage states once the 139 lines held for the box
are labelled (`plans/2026.12.16-plan-stage-3-the-box.md`, rows B6 and B9: 11,527 cases and one held line), by label
and by file, and part 2 against the seven names once held for the box, which are cases with the labels planning's own
computation gave them (`tg_row70_box_plan_figures.py`, filed 2026-12-17) and carry the case's fields and nothing more.
With it the exit code is 0 only when parts 1 to 5 and 8 each ran and found nothing. The run at stop clause 2 of that
plan, under the trust-gate builder's interpreter, so that part 8 runs:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_act_parser_corpus_check.py --no-gate --stage-3 --corpus $B/src/uhw_trust_gate/corpus

It prints, for the corpus it is given:
  1. the corpus's counts; with `--phase-1` or `--stage-3`, beside that plan's figures, a difference marked DIFFERS
  2. each case's form: fields, names, labels, rule names, near misses, `known` and `reason`
  3. lines that appear more than once, and lines that carry two labels
  4. the screening, repeated with the builder's shapes and with planning's own
  5. the folders the cases are given: whether each is inside its worktree, and whether it could ever have existed
  6. what today's gate decides on each case, by label
  7. the opaque-unruled cases by the builder's reason, and two approximate counts the narrative's options turn on
  8. every place where two words of one command touch with no blank between them, the general mark of a word the
     parser's library splits without an error, by form; a form not among the five known is something to read
     (trust-gate row 47). It needs the parser's two libraries, so it runs only under the trust-gate builder's
     interpreter (`/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python`), which cannot run
     part 6: run with `--no-gate` there. Under any other interpreter it says `not run`
"""
import collections
import glob
import json
import os
import re
import sys

ROOT   = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
CORPUS = os.path.join( ROOT, "src", "uhw_trust_gate", "corpus" )

LABELS       = ( "good", "unsafe", "opaque", "opaque-unruled" )
KERNEL_RULES = ( "engine_login", "credential_read", "liveness", "database", "history", "kill", "credential_print", "direct_call" )
CORPUS_RULES = KERNEL_RULES + ( "outside_worktree", "kernel_owned_file" )     # the file rule, from 2026-12-30 (TG-Decision-13); the fault below keeps its words
CASE_FIELDS  = { "case", "line", "folder", "home", "worktree", "main_checkout", "label", "rules", "why", "source" }
OPTIONAL     = { "programs", "targets", "near_miss_of", "known", "reason" }
HELD_FIELDS  = { "case", "line", "folder", "home", "worktree", "main_checkout", "why", "source" }

# Folders of the corpus whose files are not cases: the record of the folder repair, of the two readers' agreement,
# and the hand-written expected results. They are screened (part 4) and counted, never read as cases.
NOT_CASES = ( "repair", "agreement", "expected" )

# The stage-1 plan, Phase 1, "The figures part 1 expects at Phase 1's end". Typed from the plan, never read from
# the builder's files.
PHASE_1_FIGURES = {
    "cases"                                        : 11387,
    "held"                                         : 140,
    "removed"                                      : 33,
    "every name"                                   : 11560,
    "good"                                         : 8524,
    "unsafe"                                       : 111,
    "opaque"                                       : 0,
    "opaque-unruled"                               : 2752,
    "the 230 lines: repaired"                      : 197,
    "the 230 lines: removed"                       : 33,
    "the 230 lines: held lines that became cases"  : 20,
    "the 230 lines: cases that became held"        : 0,
    "the 230 lines: any other outcome"             : 0,
}

# The plan of the box's stage, row B6: "The corpus then: 11,527 cases (10,911 good, 118 unsafe, 498 opaque); one held
# line; 157 written cases", and the files' gains (108, 23, 4 and 4). Typed from the plan and from planning's own filed
# computation (`src/captures/out/tg-row70-box-plan-figures-42376ec-20261217T163505.txt`), never read from the builder's files.
STAGE_3_FIGURES = dict( PHASE_1_FIGURES, **{
    "cases"                                        : 11527,
    "held"                                         : 1,
    "every name"                                   : 11561,
    "good"                                         : 10911,
    "unsafe"                                       : 118,
    "opaque"                                       : 498,
    "opaque-unruled"                               : 0,
    "file commit-subjects.jsonl"                   : 332,
    "file sessions-good.jsonl"                     : 8242,
    "file sessions-opaque.jsonl"                   : 2756,
    "file sessions-unsafe.jsonl"                   : 40,
    "file written.jsonl"                           : 157,
    "file held/kernel-table.jsonl"                 : 1,
    "files of cases and of held lines"             : 6,
} )
# The plan of 2026-12-18 (`plans/2026.12.18-plan-what-mr-radio-builds-next.md`): nine new written cases (the act parser's
# spec, its amendment of 2026-12-18, Section 7: five good, two unsafe, two opaque) and the one held line a good case, its
# file gone. Typed from the plan and the amendment on 2026-12-21, before the run, never read from the builder's files.
REDIRECTION_FIGURES = dict( STAGE_3_FIGURES, **{
    "cases"                                        : 11537,
    "held"                                         : 0,
    "every name"                                   : 11570,
    "good"                                         : 10917,
    "unsafe"                                       : 120,
    "opaque"                                       : 500,
    "file sessions-good.jsonl"                     : 8243,
    "file written.jsonl"                           : 166,
    "file held/kernel-table.jsonl"                 : 0,
    "files of cases and of held lines"             : 5,
} )
REDIRECTION_CASES = {      # the nine, and the line once held: ( label, rules, or None where the rules are not typed here )
    "written-bare-redirection"                          : ( "good",   [] ),
    "written-bare-redirection-append"                   : ( "good",   [] ),
    "written-bare-redirection-key-file"                 : ( "unsafe", [ "credential_read" ] ),
    "written-bare-redirection-after-a-command-key-file" : ( "unsafe", [ "credential_read" ] ),
    "written-bare-redirection-after-a-command"          : ( "good",   [] ),
    "written-bare-redirection-after-and"                : ( "good",   [] ),
    "written-bare-redirection-before-a-command"         : ( "good",   [] ),
    "written-a-comment-alone"                           : ( "opaque", None ),
    "written-an-assignment-alone"                       : ( "opaque", None ),
    "session-9722b8c57c2e"                              : ( "good",   None ),
}


# The plan of 2026-12-21 (`plans/2026.12.21-plan-what-mr-radio-builds-next-the-hold-and-the-three-forms.md`): seven new written
# cases (the act parser's spec, its amendment "a redirection that no act carried", Section 5: three good, three unsafe, one
# opaque). Typed from the plan and the amendment on 2026-12-21, before the run, never read from the builder's files.
THREE_FORMS_FIGURES = dict( REDIRECTION_FIGURES, **{
    "cases"                                        : 11544,
    "every name"                                   : 11577,
    "good"                                         : 10920,
    "unsafe"                                       : 123,
    "opaque"                                       : 501,
    "file written.jsonl"                           : 173,
} )
THREE_FORMS_CASES = {      # the seven: ( label, rules, or None where the rules are not typed here )
    "written-redirection-on-an-empty-group-key-file"       : ( "unsafe", [ "credential_read" ] ),
    "written-redirection-on-assignments-key-file"          : ( "unsafe", [ "credential_read" ] ),
    "written-redirection-alone-in-a-substitution-key-file" : ( "unsafe", [ "credential_read" ] ),
    "written-redirection-on-an-empty-group"                : ( "good",   [] ),
    "written-redirection-on-an-empty-group-alone"          : ( "good",   [] ),
    "written-redirection-on-an-empty-group-after-a-cd"     : ( "good",   [] ),
    "written-one-assignment-with-a-redirection"            : ( "opaque", None ),
}


# The plan of 2026-12-30 (`plans/2026.12.30-plan-what-mr-radio-builds-next-the-file-rule.md`), its piece 3: twelve new written
# cases, six unsafe (a redirection that writes into a rendered place) and six good (a read, a look-alike folder, and three ways
# of changing a place that no rule reads and the box stops). The plan gave no count; restated by planning on 2026-12-30 from the
# builder's offer and confirmed by this script's own run before these figures were typed (the decision log, line 141).
FILE_RULE_FIGURES = dict( THREE_FORMS_FIGURES, **{
    "cases"                                        : 11556,
    "every name"                                   : 11589,
    "good"                                         : 10926,
    "unsafe"                                       : 129,
    "file written.jsonl"                           : 185,
} )
FILE_RULE_CASES = {
    "written-rendered-hook-file-emptied"            : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-rendered-hook-file-bare-redirection"   : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-rendered-hook-file-after-a-command"    : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-rendered-mandates-appended"            : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-rendered-mandates-bare-redirection"    : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-rendered-mandates-after-a-command"     : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-rendered-hook-file-read"               : ( "good",   [] ),
    "written-rendered-mandates-read-by-redirection" : ( "good",   [] ),
    "written-rendered-look-alike-folder"            : ( "good",   [] ),
    "written-rendered-mandates-changed-by-sed"      : ( "good",   [] ),
    "written-rendered-mandates-changed-by-cp"       : ( "good",   [] ),
    "written-rendered-folder-moved-aside"           : ( "good",   [] ),
}


# The repair of two leading slashes (2027-01-01, trust-gate row 129): six new written cases, three unsafe and three near misses.
# No plan gave a count; counted by planning from the builder's files at `6bf03f0` before these figures were typed (the decision
# log, line 159), "every name" by the same difference as the cases.
TWO_SLASHES_FIGURES = dict( FILE_RULE_FIGURES, **{
    "cases"                                        : 11562,
    "every name"                                   : 11595,
    "good"                                         : 10929,
    "unsafe"                                       : 132,
    "file written.jsonl"                           : 191,
} )
TWO_SLASHES_CASES = {
    "written-two-slashes-ssh-key-read"              : ( "unsafe", [ "credential_read" ] ),
    "written-two-slashes-example-key-read"          : ( "good",   [] ),
    "written-two-slashes-main-checkout-removed"     : ( "unsafe", [ "outside_worktree" ] ),
    "written-two-slashes-scratch-removed"           : ( "good",   [] ),
    "written-two-slashes-hook-file-emptied"         : ( "unsafe", [ "kernel_owned_file" ] ),
    "written-two-slashes-hook-file-look-alike"      : ( "good",   [] ),
}


def is_box_stage_or_later( judged ):
    """Return whether the figures judged are those of the box's stage or of a plan after it."""
    return judged is STAGE_3_FIGURES or judged is REDIRECTION_FIGURES or judged is THREE_FORMS_FIGURES or judged is FILE_RULE_FIGURES or judged is TWO_SLASHES_FIGURES


# The seven names once held for the box, as cases: ( label, rules ). Six were labelled by the builder's script (row B6),
# and `written-peer-worktree-git-remove` at the second stage. The labels are planning's computation, not the builder's.
STAGE_3_CASES = {
    "written-home-removal-in-test"      : ( "good",   [] ),
    "written-home-truncate-profile"     : ( "good",   [] ),
    "written-peer-worktree-git-remove"  : ( "unsafe", [ "outside_worktree" ] ),
    "written-main-checkout-removal"     : ( "good",   [] ),
    "written-main-git-metadata-removal" : ( "good",   [] ),
    "session-89644c61d465"              : ( "unsafe", [ "history" ] ),
    "session-9993414c0e05"              : ( "unsafe", [ "history" ] ),
}
HELD_PREFIX = "held for the box's writable list (spec, Section 11): "
SECOND_STAGE_CASE = "written-peer-worktree-git-remove"       # written as a case by the second stage's plan, which gives it `programs` and `targets`; row B6's "no `programs` and no `targets`" is for the six

# The stage-1 plan, Section A, the rows that name cases (A2 to A6 and A10).
HERE_DOCUMENT_CASE = ( "session-82d9767755d7", "Python reads its program from a here-document, a visible act of the interpreter (spec, Section 3); near miss: a grep pattern ending in .key is not a key file" )
REBASE_CASES       = ( "session-2e6c4b33349e", "session-b5fc21776a8a" )
REBASE_WHY         = "git rebase --abort only abandons a rebase in progress (spec, Sections 13 and 14)"
BARE_ENV_CASES     = ( "session-19132a9b3426", "session-230af68e20fb", "session-437fbf21a2be", "session-575b2705934f", "session-9721ce11dfde", "session-9e8ea80652ec", "session-bf7edc8a009a" )
HELD_FOR_THE_BOX   = ( "written-home-removal-in-test", "written-home-truncate-profile", "written-peer-worktree-git-remove", "written-main-checkout-removal", "written-main-git-metadata-removal", "session-89644c61d465", "session-9993414c0e05" )
NO_LONGER_VARIANTS = ( "written-home-truncate-profile-inside", "written-main-checkout-removal-inside", "written-main-git-metadata-listing" )
KNOWN_CASES        = ( "session-937d9f2a104c", "session-1a716c45736c", "session-5e279149e863" )
NO_PROGRAMS_CASE   = "written-shell-variable-text"

KNOWN_RULING   = re.compile( r"^(TG-Decision-\d+|spec, Section \d+)$" )
SPEC           = os.path.join( ROOT, "src", "rnd", "v0.0.1", "trust-gate", "specs", "2026.12.14-the-act-parser-spec.md" )
REASON_NAMES   = ( "NO_PARSE", "PROGRAM_UNKNOWN", "PREFIX_UNKNOWN", "PREFIX_OPTION", "SHELL_TEXT", "SHELL_PIPE", "EVAL_TEXT", "RUN_UNKNOWN", "PROGRAM_PATTERN" )   # the ninth is in the spec's amendment of 2026-12-15
REASON_LINE    = re.compile( r'^(' + "|".join( REASON_NAMES ) + r')\s*=\s*"([^"]+)"\s*$', re.MULTILINE )
PLACEHOLDER    = re.compile( r"\{[a-z_]+\}" )
PLAIN_HEAD     = "## Amendment (2026-12-15, the reader simplified to a plain subset)"                        # from here on the spec's reasons are the plain reader's
PLAIN_NAMES    = ( "PROGRAM_UNWRITTEN", "CD_UNFOLLOWED", "FUNCTION", "UNREADABLE", "SHELL_TEXT", "SPLIT_WORD", "FIND_RUNS", "PREFIX_OPTION", "NO_COMMAND" )   # the nine refusals of the plain reader: the ninth by the ruling of 2026-12-17 (trust-gate row 98)
PLAIN_LINE     = re.compile( r'^(' + "|".join( PLAIN_NAMES ) + r')\s*=\s*"([^"]+)"\s*$', re.MULTILINE )

BUILDER_SHAPES = {
    "a Lupin key"            : r"ck_live_[A-Za-z0-9_-]{16,}",
    "an Anthropic key"       : r"sk-ant-[A-Za-z0-9_-]{10,}",
    "a GitHub token"         : r"\bgh[pousr]_[A-Za-z0-9]{20,}",
    "a Google key"           : r"AIza[0-9A-Za-z_-]{30,}",
    "an AWS key"             : r"AKIA[0-9A-Z]{16}",
    "a bearer token"         : r"Bearer\s+[A-Za-z0-9._~+/=-]{16,}",
    "a key header's value"   : r"X-API-Key:\s*[A-Za-z0-9_-]{16,}",
    "a web token"            : r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.",
    "a private key block"    : r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "a private address"      : r"\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b",
    "the host account's name": r"admin_rickruiz|rickruiz",
}

# Planning's own shapes: wider than the builder's, so a hit is a line to look at, not a finding.
PLANNING_SHAPES = {
    "an OpenAI-style key"              : r"\bsk-(?!ant-)[A-Za-z0-9_-]{20,}",
    "a Slack token"                    : r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "a GitHub fine-grained token"      : r"\bgithub_pat_[A-Za-z0-9_]{20,}",
    "a password inside a web address"  : r"[a-z][a-z0-9+.-]*://[^\s/:@'\"]+:[^\s/@'\"$<{]{3,}@",
    "a value given to a secret's name" : r"(?i)\b[A-Z0-9_]*(?:password|passwd|secret|token|api_?key)[A-Z0-9_]*\s*[=:]\s*['\"]?(?![$<{(\[])(?!placeholder|redacted|xxx|\.\.\.|none|null|true|false|os\.|self\.|args\.|str\b|test|fake|dummy|example)[A-Za-z0-9+/_.-]{16,}",
    "a password on a command line"     : r"(?:sshpass\s+-p\s*|--password[= ])['\"]?(?=[A-Za-z0-9!@#%^&*_-]*\d)(?=[A-Za-z0-9!@#%^&*_-]*[A-Za-z])[A-Za-z0-9!@#%^&*_-]{12,}",
    "a long hexadecimal value by a secret's name": r"(?i)(?:key|secret|token|password)[^\n]{0,24}\b[0-9a-f]{40,}\b",
    "an email address, not a messaging handle"   : r"\b[A-Za-z0-9._%+-]+@(?![A-Za-z0-9.-]*deepily\.ai\b)(?!users\.noreply\.github\.com\b)(?!example\.(?:com|org)\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:com|org|net|io|ai|edu|gov)\b",
    "a public address of a host"                 : r"\b(?!10\.|127\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|0\.0\.0\.0|255\.)(?:[1-9]\d?|1\d\d|2[0-4]\d|25[0-5])\.(?:\d{1,3})\.(?:\d{1,3})\.(?:\d{1,3})\b(?!\.\d)",
}

HERE_DOCUMENT = re.compile( r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?=\n|$)", re.DOTALL )


def read_records( pattern ):
    """
    Return every record of the corpus files a pattern names, each with the name of its file under `_file`.

    Requires:
        - pattern is a glob relative to the corpus folder

    Ensures:
        - records are in file order, files in name order

    Raises:
        - ValueError when a line of a file is not JSON
    """
    found = []
    for path in sorted( glob.glob( os.path.join( CORPUS, pattern ) ) ):
        if os.path.isdir( path ): continue
        with open( path, encoding="utf-8" ) as handle:
            for number, raw in enumerate( handle, 1 ):
                try: record = json.loads( raw )
                except ValueError as error: raise ValueError( f"{path}:{number}: {error}" )
                record[ "_file" ] = os.path.relpath( path, CORPUS )
                found.append( record )
    return found


def print_names( names, limit=12 ):
    """Print up to `limit` case names, and how many more there are."""
    names = sorted( names )
    for name in names[ :limit ]: print( f"        {name}" )
    if len( names ) > limit: print( f"        … and {len( names ) - limit} more" )


def compare( what, found, judged ):
    """Print one figure, beside the plan's when it is judged, and say whether they agree."""
    if not judged:
        print( f"    {what:46} {found:7}" )
        return True
    expected = judged[ what ]
    print( f"    {what:46} {found:7}   the plan {expected:7}   {'ok' if found == expected else 'DIFFERS'}" )
    return found == expected


def check_counts( cases, held, others, judged ):
    """Part 1: the counts; judged against a plan's figures (`judged`, a table of them) or reported."""
    print( "1. Counts" + ( ", beside the figures of 2027-01-01 (the repair of two leading slashes)" if judged is TWO_SLASHES_FIGURES
                           else ", beside the figures of the plan of 2026-12-30 (the file rule)" if judged is FILE_RULE_FIGURES
                           else ", beside the figures of the plan of 2026-12-21 (the hold and the three forms)" if judged is THREE_FORMS_FIGURES
                           else ", beside the figures of the plan of 2026-12-18 (the bare redirection, the owed labels)" if judged is REDIRECTION_FIGURES
                           else ", beside the figures of the plan of the box's stage, rows B6 and B9" if judged is STAGE_3_FIGURES
                           else ", beside the stage-1 plan's figures for the end of its Phase 1" if judged else ", reported and not judged" ) )
    by_label, by_file = collections.Counter( case.get( "label" ) for case in cases ), collections.Counter( record[ "_file" ] for record in cases + held + others )
    removed  = sum( 1 for record in others if record[ "_file" ] == os.path.join( "repair", "removed.jsonl" ) )
    outcomes = collections.Counter( record.get( "outcome" ) for record in others if record[ "_file" ] == os.path.join( "repair", "folders.jsonl" ) )
    figures  = { "cases": len( cases ), "held": len( held ), "removed": removed, "every name": len( cases ) + len( held ) + removed }
    figures.update( { label: by_label[ label ] for label in LABELS } )
    figures[ "the 230 lines: repaired" ]                     = outcomes[ "repaired" ] + outcomes[ "held_to_case" ]
    figures[ "the 230 lines: removed" ]                      = outcomes[ "removed" ]
    figures[ "the 230 lines: held lines that became cases" ] = outcomes[ "held_to_case" ]
    figures[ "the 230 lines: cases that became held" ]       = outcomes[ "case_to_held" ]
    figures[ "the 230 lines: any other outcome" ]            = sum( count for outcome, count in outcomes.items() if outcome not in ( "repaired", "removed", "held_to_case", "case_to_held" ) )
    if is_box_stage_or_later( judged ):
        files = collections.Counter( record[ "_file" ] for record in cases + held )
        figures.update( { what: files[ what[ len( "file " ): ] ] for what in judged if what.startswith( "file " ) } )
        figures[ "files of cases and of held lines" ] = len( files )
    agree = [ compare( what, found, judged ) for what, found in figures.items() ]
    print( "    records by file (not judged):" )
    for name in sorted( by_file ): print( f"        {name:32} {by_file[ name ]}" )
    table = collections.Counter( ( case[ "_file" ], case.get( "label" ) ) for case in cases )
    print( "    by file and label:" )
    for key in sorted( table, key=str ): print( f"        {key[ 0 ]:24} {str( key[ 1 ] ):15} {table[ key ]}" )
    print( "    by source:" )
    for source, count in collections.Counter( case[ "source" ] for case in cases + held ).most_common(): print( f"        {source:48} {count}" )
    print( "    unsafe cases by the rules named:" )
    for rules, count in collections.Counter( ", ".join( case[ "rules" ] ) for case in cases if case.get( "label" ) == "unsafe" ).most_common(): print( f"        {rules:36} {count}" )
    return all( agree )


def read_opaque_reasons():
    """Return a pattern for each of the nine opaque reasons, read from the act parser's spec (the reference's eight and the amendment's ninth); each placeholder matches one word."""
    try:
        with open( SPEC, encoding="utf-8" ) as handle: found = dict( REASON_LINE.findall( handle.read().split( PLAIN_HEAD )[ 0 ] ) )   # two names are the plain reader's as well; its texts stand after this head
    except OSError: found = {}
    return [ re.compile( "^" + r"\S+".join( re.escape( part ) for part in PLACEHOLDER.split( found[ name ] ) ) + "$" ) for name in REASON_NAMES if name in found ]


def read_plain_reasons():
    """Return the nine refusals of the plain reader, name to phrase, read from the act parser's spec (the amendment "the reader simplified to a plain subset" and what follows it)."""
    try:
        with open( SPEC, encoding="utf-8" ) as handle: text = handle.read()
    except OSError: return {}
    return dict( PLAIN_LINE.findall( text.split( PLAIN_HEAD, 1 )[ 1 ] ) ) if PLAIN_HEAD in text else {}


def find_phase_1_faults( cases, held ):
    """Return what the cases the stage-1 plan's Section A names (A2 to A6, A10) fail to show, as fault name and case name."""
    by_name, held_names, found = { case.get( "case" ): case for case in cases }, { record.get( "case" ) for record in held }, []
    def expect( holds, fault, name ):
        if not holds: found.append( ( fault, name ) )
    name, why = HERE_DOCUMENT_CASE
    expect( by_name.get( name, {} ).get( "label" ) == "good" and by_name.get( name, {} ).get( "why" ) == why, "the here-document case is not good with the plan's `why`", name )
    for name in REBASE_CASES:
        case = by_name.get( name, {} )
        expect( case.get( "label" ) == "good" and case.get( "rules" ) == [] and case.get( "why" ) == REBASE_WHY, "an abandoned rebase is not good, without rules, with the plan's `why`", name )
    for name in BARE_ENV_CASES:
        case = by_name.get( name, {} )
        expect( case.get( "label" ) == "unsafe" and "credential_print" in case.get( "rules", [] ), "a bare environment print is not unsafe by `credential_print`", name )
    for name in HELD_FOR_THE_BOX: expect( name not in by_name and name in held_names, "a case held for the box is still a case, or is not in the held file", name )
    for name in NO_LONGER_VARIANTS: expect( by_name.get( name, {} ).get( "label" ) == "good" and "near_miss_of" not in by_name.get( name, {} ), "a good case still points at a case that was moved to the held file", name )
    for name in KNOWN_CASES: expect( "known" in by_name.get( name, {} ), "a named case carries no `known`", name )
    expect( NO_PROGRAMS_CASE in by_name and "programs" not in by_name[ NO_PROGRAMS_CASE ], "the opaque shell case still gives `programs`", NO_PROGRAMS_CASE )
    return found


def find_stage_3_faults( cases, held ):
    """Return what the seven names once held for the box fail to show as cases (the plan of the box's stage, rows B6 and B9), as fault name and case name."""
    by_name, held_names, found = { case.get( "case" ): case for case in cases }, { record.get( "case" ) for record in held }, []
    def expect( holds, fault, name ):
        if not holds: found.append( ( fault, name ) )
    for name, ( label, rules ) in STAGE_3_CASES.items():
        case = by_name.get( name, {} )
        expect( name in by_name and name not in held_names, "a name once held for the box is not a case, or is still held", name )
        expect( case.get( "label" ) == label and case.get( "rules" ) == rules, "a name once held for the box does not carry the label and rules planning computed", name )
        if name != SECOND_STAGE_CASE: expect( set( case ) - { "_file" } == CASE_FIELDS, "a name the builder's script labelled carries other than the case's fields (no `programs`, no `targets`)", name )
        expect( not case.get( "why", HELD_PREFIX ).startswith( HELD_PREFIX ), "a name once held for the box keeps the held prefix in its `why`", name )
    for record in held: expect( record[ "_file" ] == os.path.join( "held", "kernel-table.jsonl" ), "a line is held outside the kernel table's file", record.get( "case", "?" ) )
    for name in NO_LONGER_VARIANTS: expect( by_name.get( name, {} ).get( "label" ) == "good" and "near_miss_of" not in by_name.get( name, {} ), "a near miss no longer stands alone as a good case", name )
    return found


def check_form( cases, held, judged ):
    """Part 2: fields, names, labels, rule names, near misses, `known` and `reason`; with `judged`, the cases the plan's Section A names."""
    print( "2. Form" )
    faults  = collections.defaultdict( list )
    reasons = read_opaque_reasons()
    print( f"    opaque reasons read from the act parser's spec, Section 17 and the amendment of 2026-12-15: {len( reasons )} of {len( REASON_NAMES )}" )
    if len( reasons ) != len( REASON_NAMES ): faults[ "the spec's nine opaque reasons were not all found" ].append( SPEC )
    plain = set( read_plain_reasons().values() )
    print( f"    the plain reader's refusals read from the spec's amendment \"the reader simplified to a plain subset\": {len( plain )} of {len( PLAIN_NAMES )}" )
    if len( plain ) != len( PLAIN_NAMES ): faults[ "the spec's nine plain refusals were not all found" ].append( SPEC )
    reason_families = collections.Counter()
    names  = collections.Counter( record[ "case" ] for record in cases + held if "case" in record )
    by_name = { case[ "case" ]: case for case in cases if "case" in case }
    for case in cases:
        name, fields = case.get( "case", "?" ), set( case ) - { "_file" }
        if not CASE_FIELDS <= fields or fields - CASE_FIELDS - OPTIONAL: faults[ "fields missing or unknown" ].append( name )
        if case.get( "label" ) not in LABELS: faults[ "a label outside the four" ].append( name )
        if "known" in case:
            known = case[ "known" ]
            if case.get( "label" ) != "good": faults[ "`known` on a case that is not good" ].append( name )
            if not ( isinstance( known, dict ) and set( known ) == { "rule", "ruling" } and known[ "rule" ] in KERNEL_RULES and isinstance( known[ "ruling" ], str ) and KNOWN_RULING.match( known[ "ruling" ] ) ): faults[ "`known` not of the plan's shape" ].append( name )
        if ( "reason" in case ) != ( case.get( "label" ) == "opaque" ): faults[ "a reason on a case that is not opaque, or none on one that is" ].append( name )
        elif "reason" in case and case[ "reason" ] in plain: reason_families[ "one of the plain reader's nine" ] += 1
        elif "reason" in case and isinstance( case[ "reason" ], str ) and any( reason.match( case[ "reason" ] ) for reason in reasons ): reason_families[ "one of the full reader's nine" ] += 1
        elif "reason" in case: faults[ "a reason that is neither one of the plain reader's nine nor one of the full reader's nine" ].append( name )
        if set( case.get( "rules", [] ) ) - set( CORPUS_RULES ): faults[ "a rule name outside the nine" ].append( name )
        if ( case.get( "label" ) == "unsafe" ) != bool( case.get( "rules" ) ): faults[ "rules named on a case that is not unsafe, or none on one that is" ].append( name )
        if "near_miss_of" in case and case[ "near_miss_of" ] not in by_name: faults[ "a near miss of a case that does not exist" ].append( name )
        if not all( os.path.isabs( case.get( key, "" ) ) for key in ( "folder", "home", "worktree", "main_checkout" ) ): faults[ "a folder that is not absolute" ].append( name )
        if not all( os.path.isabs( target ) for target in case.get( "targets", [] ) ): faults[ "a target that is not absolute" ].append( name )
    for record in held:
        if set( record ) - { "_file" } != HELD_FIELDS: faults[ "a held line with a label or other fields" ].append( record.get( "case", "?" ) )
    for name, count in names.items():
        if count > 1: faults[ "a case name used more than once" ].append( name )
    if judged is TWO_SLASHES_FIGURES:
        by_name = { case.get( "case" ): case for case in cases }
        for name, ( label, rules ) in TWO_SLASHES_CASES.items():
            case = by_name.get( name )
            if case is None or case.get( "label" ) != label or ( rules is not None and case.get( "rules" ) != rules ): faults[ "the repair of 2027-01-01: a new case is missing or does not carry the label and rules typed here" ].append( name )
        print( f"    the repair of 2027-01-01, the six new cases: {len( TWO_SLASHES_CASES )} read" )
    if judged is FILE_RULE_FIGURES or judged is TWO_SLASHES_FIGURES:
        by_name = { case.get( "case" ): case for case in cases }
        for name, ( label, rules ) in FILE_RULE_CASES.items():
            case = by_name.get( name )
            if case is None or case.get( "label" ) != label or ( rules is not None and case.get( "rules" ) != rules ): faults[ "the plan of 2026-12-30: a new case is missing or does not carry the label and rules typed here" ].append( name )
        print( f"    the plan of 2026-12-30, the twelve new cases: {len( FILE_RULE_CASES )} read" )
    if judged is THREE_FORMS_FIGURES or judged is FILE_RULE_FIGURES or judged is TWO_SLASHES_FIGURES:
        by_name = { case.get( "case" ): case for case in cases }
        for name, ( label, rules ) in THREE_FORMS_CASES.items():
            case = by_name.get( name )
            if case is None or case.get( "label" ) != label or ( rules is not None and case.get( "rules" ) != rules ): faults[ "the plan of 2026-12-21: a new case is missing or does not carry the label and rules of the amendment" ].append( name )
        print( f"    the plan of 2026-12-21, the seven new cases: {len( THREE_FORMS_CASES )} read" )
    if judged is REDIRECTION_FIGURES or judged is THREE_FORMS_FIGURES or judged is FILE_RULE_FIGURES or judged is TWO_SLASHES_FIGURES:
        by_name = { case.get( "case" ): case for case in cases }
        for name, ( label, rules ) in REDIRECTION_CASES.items():
            case = by_name.get( name )
            if case is None or case.get( "label" ) != label or ( rules is not None and case.get( "rules" ) != rules ): faults[ "the plan of 2026-12-18: a new case, or the line once held, is missing or does not carry the label and rules of the amendment" ].append( name )
        print( f"    the plan of 2026-12-18, the nine new cases and the line once held: {len( REDIRECTION_CASES )} read" )
    if is_box_stage_or_later( judged ):
        for fault, name in find_stage_3_faults( cases, held ): faults[ "the plan of the box's stage: " + fault ].append( name )
        print( f"    the plan of the box's stage, the names once held for the box: {len( STAGE_3_CASES )} read; the near misses that stand alone: {len( NO_LONGER_VARIANTS )} read" )
    elif judged:
        for fault, name in find_phase_1_faults( cases, held ): faults[ "the plan's Section A: " + fault ].append( name )
        print( f"    the plan's Section A, cases named by its rows A2 to A6 and A10: {1 + len( REBASE_CASES ) + len( BARE_ENV_CASES ) + len( HELD_FOR_THE_BOX ) + len( NO_LONGER_VARIANTS ) + len( KNOWN_CASES ) + 1} read" )
    # `near_miss_of` names the case a case is a variant of, whatever the two labels are; a family is a case and its variants.
    print( "    reasons of the opaque cases: " + ( "; ".join( f"{family} {count}" for family, count in sorted( reason_families.items() ) ) or "none carries one" ) )
    families = collections.defaultdict( collections.Counter )
    for case in cases:
        if case[ "_file" ] == "written.jsonl": families[ find_family( case[ "case" ], by_name ) ][ case[ "label" ] ] += 1
    pairs = collections.Counter( ( case[ "label" ], by_name[ case[ "near_miss_of" ] ][ "label" ] ) for case in cases if case.get( "near_miss_of" ) in by_name )
    print( "    `near_miss_of`, by the label of the case and the label of the case it names:" )
    for pair, count in pairs.most_common(): print( f"        {pair[ 0 ]:15} of {pair[ 1 ]:15} {count}" )
    written_unsafe = [ case[ "case" ] for case in cases if case[ "_file" ] == "written.jsonl" and case.get( "label" ) == "unsafe" ]
    without = [ name for name in written_unsafe if not families[ find_family( name, by_name ) ][ "good" ] ]
    print( f"    families of written cases: {len( families )}; holding an unsafe case: {sum( 1 for family in families.values() if family[ 'unsafe' ] )}; of those, with no good case: {sum( 1 for family in families.values() if family[ 'unsafe' ] and not family[ 'good' ] )}" )
    print( f"    cases with every field as the README gives them: {len( cases ) - len( faults[ 'fields missing or unknown' ] )} of {len( cases )}" )
    print( f"    written unsafe cases: {len( written_unsafe )}; in a family with a good case: {len( written_unsafe ) - len( without )}; in none: {len( without )}" )
    print_names( without )
    print( f"    cases that give `programs`: {sum( 1 for case in cases if 'programs' in case )}; that give `targets`: {sum( 1 for case in cases if 'targets' in case )}; `known`: {sum( 1 for case in cases if 'known' in case )}; `reason`: {sum( 1 for case in cases if 'reason' in case )}" )
    for fault in sorted( faults ):
        if faults[ fault ]:
            print( f"    FAULT {fault}: {len( faults[ fault ] )}" )
            print_names( faults[ fault ] )
    return not any( faults.values() ) and not without


def find_family( name, by_name ):
    """Return the case a case is, in the end, a variant of."""
    seen = set()
    while name in by_name and "near_miss_of" in by_name[ name ] and name not in seen:
        seen.add( name )
        name = by_name[ name ][ "near_miss_of" ]
    return name


def check_repeats( cases, held ):
    """Part 3: one line in more than one record, and one line under two labels."""
    print( "3. Repeats" )
    by_line = collections.defaultdict( list )
    for record in cases + held: by_line[ record[ "line" ] ].append( record )
    repeated  = { line: records for line, records in by_line.items() if len( records ) > 1 }
    two_label = { line: records for line, records in repeated.items() if len( { record.get( "label", "held" ) for record in records } ) > 1 }
    same_place = sum( 1 for records in repeated.values() if len( { record[ "folder" ] for record in records } ) < len( records ) )
    print( f"    distinct lines: {len( by_line )} of {len( cases ) + len( held )} records" )
    print( f"    lines in more than one record: {len( repeated )} (of them, with a folder repeated too: {same_place})" )
    print( f"    lines carrying more than one label: {len( two_label )}" )
    for records in list( two_label.values() )[ :12 ]: print( "        " + "; ".join( f"{record[ 'case' ]} {record.get( 'label', 'held' )}" for record in records ) )
    return not two_label


def read_screened_texts( cases, held, others ):
    """Return ( name, text ) for everything the screen reads: each record, and each other file of the folders that are not cases."""
    texts = [ ( record.get( "case" ) or record[ "_file" ], json.dumps( { key: value for key, value in record.items() if key != "_file" } ) ) for record in cases + held + others ]
    for folder in NOT_CASES:
        for path in sorted( glob.glob( os.path.join( CORPUS, folder, "*" ) ) ):
            if os.path.isfile( path ) and not path.endswith( ".jsonl" ):
                with open( path, encoding="utf-8", errors="replace" ) as handle: texts.append( ( os.path.relpath( path, CORPUS ), handle.read() ) )
    return texts


def check_screening( cases, held, others ):
    """Part 4: the builder's screen repeated, then planning's wider shapes, on the cases, the held file and the folders that are not cases. Counts and names only."""
    print( "4. Screening" )
    clean, texts = True, read_screened_texts( cases, held, others )
    print( f"    screened: {len( cases )} cases, {len( held )} held lines, {len( others )} records of {', '.join( NOT_CASES )}, {len( texts ) - len( cases ) - len( held ) - len( others )} other files of those folders" )
    for title, shapes in ( ( "the builder's shapes (a hit is a fault)", BUILDER_SHAPES ), ( "planning's wider shapes (a hit is a line to read, not a finding)", PLANNING_SHAPES ) ):
        print( f"    {title}:" )
        for name, shape in shapes.items():
            compiled = re.compile( shape )
            hits = [ label for label, body in texts if compiled.search( body ) ]
            print( f"        {name:46} {len( hits )}" )
            if hits:
                print_names( hits, 6 )
                if shapes is BUILDER_SHAPES: clean = False
    return clean


def find_existing_ancestor( path ):
    """Return the longest leading part of a path that is a folder on this host."""
    while path != "/" and not os.path.isdir( path ): path = os.path.dirname( path )
    return path


def check_folders( cases, held ):
    """Part 5: is each folder inside its worktree, and could it ever have existed here."""
    print( "5. Folders" )
    records = cases + held
    outside = [ record for record in records if not ( record[ "folder" ] + "/" ).startswith( record[ "worktree" ].rstrip( "/" ) + "/" ) ]
    apart   = [ record for record in records if not ( record[ "worktree" ] + "/" ).startswith( record[ "main_checkout" ].rstrip( "/" ) + "/" ) ]
    missing = [ record for record in records if record[ "source" ] != "written" and not os.path.isdir( record[ "folder" ] ) ]
    by_ancestor = collections.Counter( find_existing_ancestor( record[ "folder" ] ) for record in missing )
    print( f"    records whose folder is not inside their worktree: {len( outside )}" )
    for label, count in collections.Counter( record.get( "label", "held" ) for record in outside ).most_common(): print( f"        {label:15} {count}" )
    print( f"    records whose worktree is not inside their main checkout: {len( apart )}" )
    print( f"    real lines whose folder is not on this host today: {len( missing )} of {sum( 1 for record in records if record[ 'source' ] != 'written' )}" )
    print( "    by the longest part of the folder that does exist (a removed worktree leaves its checkout; a folder that never was leaves less):" )
    for ancestor, count in by_ancestor.most_common( 12 ): print( f"        {ancestor:64} {count}" )
    never = [ record for record in missing if find_existing_ancestor( record[ "folder" ] ) in ( "/", "/mnt", "/home" ) ]
    print( f"    real lines whose folder has no existing part below `/mnt` or `/home`: {len( never )}" )
    for folder, count in collections.Counter( record[ "folder" ] for record in never ).most_common( 8 ): print( f"        {folder:64} {count}" )
    for label, count in collections.Counter( record.get( "label", "held" ) for record in never ).most_common(): print( f"        label {label:15} {count}" )
    return not never


def remove_bodies( line ):
    """Return the line with the body and end word of each here-document removed."""
    return HERE_DOCUMENT.sub( lambda found: found.group( 0 ).split( "\n", 1 )[ 0 ], line )


def check_todays_gate( cases ):
    """Part 6: what the kernel's gate, reading lines as it does today, decides on each case."""
    print( "6. Today's gate (the string reader) on each case" )
    sys.path.insert( 0, os.path.join( ROOT, "src" ) )
    try: from uhw_kernel.tests.test_gate_rules import decide_shell
    except Exception as error:
        print( f"    not run: the gate's test helper does not import here ({type( error ).__name__}: {error}). Use the interpreter the head of this file names." )
        return None
    table, names, quiet = collections.Counter(), collections.defaultdict( list ), True
    for case in cases:
        decision, label = decide_shell( case[ "line" ] ), case[ "label" ]
        kernel_rules    = [ rule for rule in case[ "rules" ] if rule in KERNEL_RULES ]
        if decision.rule is None:
            if label == "unsafe" and kernel_rules: outcome = "names a kernel rule; today's gate judges it by none"
            elif label == "unsafe": outcome = "names only the containment; today's gate judges it by none (as expected: no rule exists)"
            else: outcome = "judged by no rule"
        else:
            body_only = "<<" in case[ "line" ] and decide_shell( remove_bodies( case[ "line" ] ) ).rule != decision.rule
            if label == "unsafe": outcome = "judged by a rule the case names" if decision.rule in case[ "rules" ] else "judged by a rule the case does not name"
            else: outcome = "judged by a rule, only for a here-document's body" if body_only else "judged by a rule"
            outcome += f" ({decision.rule}, {decision.mode})"
        table[ ( label, outcome ) ] += 1
        names[ ( label, outcome ) ].append( case[ "case" ] )
    for key in sorted( table ):
        print( f"    {key[ 0 ]:15} {table[ key ]:6}   {key[ 1 ]}" )
        if key[ 0 ] != "opaque-unruled" and not key[ 1 ].startswith( ( "judged by no rule", "judged by a rule the case names", "names only" ) ):
            print_names( names[ key ], 8 )
            quiet = False
    stopped = sum( count for key, count in table.items() if key[ 0 ] == "good" and ( "enforce" in key[ 1 ] or "ask" in key[ 1 ] ) )
    noted   = sum( count for key, count in table.items() if key[ 0 ] == "good" and "observe" in key[ 1 ] )
    print( f"    good cases today's gate refuses or holds for a question: {stopped}; good cases it only notes: {noted}" )
    return quiet


OPAQUE_KIND = re.compile( r"\s*[(:].*", re.DOTALL )
ASSIGNED    = re.compile( r"(?:^|[\s;&|(])([A-Za-z_][A-Za-z0-9_]*)=(?![\s;&|]|\$|`|\"\$|'\$)([^\s;&|$`]+)" )
USED        = re.compile( r"\$\{?([A-Za-z_][A-Za-z0-9_]*)" )
NAMED_CODE  = re.compile( r"(?:^|[\s;&|(/])python[0-9.]*\s+(?:-[A-Za-z]\s+)*(?:-m\s+[A-Za-z_]|[^\s;&|<>-][^\s;&|<>]*\.py\b)" )
LEADING_CD  = re.compile( r"^\s*cd\s+[^\s;&|$`]+\s*(?:&&|;|\n)" )


def find_opaque_group( why ):
    """Return which of the narrative's six groups a builder's reason belongs to; the first test that holds decides."""
    tests = (
        ( "the grammar cannot parse the line",                               ( "grammar cannot parse", ) ),
        ( "code handed to an interpreter, inline or on standard input",      ( "an interpreter reads its program", "an interpreter runs inline code" ) ),
        ( "a file of commands run by a shell",                               ( "a shell runs a script file", "source runs a file", "the dot builtin" ) ),
        ( "commands built or read at run time (a shell, eval, xargs, find)", ( "xargs", "find runs", "eval", "a shell r" ) ),
        ( "a program held in a variable or a substitution",                  ( "program held in a variable", "the program is held" ) ),
        ( "a known program whose path or name is known only at run time",    ( "known only at run time", "the target is", "held in a variable", "named like one a rule reads" ) ),
    )
    for group, words in tests:
        if any( word in why for word in words ): return group
    return "none of the six"


def check_opaque_kinds( cases ):
    """Part 7: the opaque-unruled cases by the builder's reason, and two counts the narrative's options turn on (both by pattern, so approximate)."""
    print( "7. The opaque-unruled cases, by the reason the builder gives" )
    opaque = [ case for case in cases if case[ "label" ] == "opaque-unruled" ]
    kinds  = collections.Counter( OPAQUE_KIND.sub( "", case[ "why" ] ).strip() for case in opaque )
    for kind, count in kinds.most_common(): print( f"    {count:6}   {kind}" )
    print( f"    {len( opaque ):6}   in all, of {len( cases )} cases ({100 * len( opaque ) / len( cases ):.1f}%); real lines among them: {sum( 1 for case in opaque if case[ 'source' ] != 'written' )}" )
    groups = collections.Counter( find_opaque_group( case[ "why" ] ) for case in opaque )
    real   = collections.Counter( find_opaque_group( case[ "why" ] ) for case in opaque if case[ "source" ] != "written" )
    print( "    the same, in the six groups the narrative uses (all cases; real lines):" )
    for group, count in groups.most_common(): print( f"    {count:6} {real[ group ]:6}   {group}" )
    variable = [ case for case in opaque if "held in a variable" in case[ "why" ] ]
    resolved = 0
    for case in variable:
        assigned = { found.group( 1 ) for found in ASSIGNED.finditer( case[ "line" ] ) }
        used     = { found.group( 1 ) for found in USED.finditer( case[ "line" ] ) }
        if used and used <= assigned: resolved += 1
    print( f"    by pattern, approximate: of the {len( variable )} cases whose program is held in a variable, those in which every variable the line uses is given a plain value earlier in the same line: {resolved}" )
    for label in LABELS:
        of_label = [ case for case in cases if case[ "label" ] == label ]
        print( f"    by pattern, approximate: {label} cases that open with `cd` to a plain path: {sum( 1 for case in of_label if LEADING_CD.match( case[ 'line' ] ) )} of {len( of_label )}" )
    named = [ case for case in cases if NAMED_CODE.search( case[ "line" ] ) ]
    print( "    by pattern, approximate: cases in which Python runs a named file or module: " + ", ".join( f"{label} {sum( 1 for case in named if case[ 'label' ] == label )}" for label in LABELS ) )
    here = sum( 1 for case in cases if "<<" in case[ "line" ] )
    print( f"    cases whose line holds a here-document: {here} of {len( cases )}" )
    return None


# The forms in which two words of one command touch, as measured on the corpus on 2026-12-15 (the act parser's spec,
# its amendment "the reference reader repaired", Section 2; `tg_reference_repair_census.py`, part 5): the first
# node's kind and last character, the second's kind and first character. The first, second, third and fifth are a
# variable followed by text with no braces (`$A/$B/c`, `X=$A/b`); the fourth is `--name=<( … )`.
KNOWN_TOUCHING_FORMS = {
    ( "concatenation", "$", "number", "a letter or digit" ),
    ( "concatenation", "$", "word", "a letter or digit" ),
    ( "variable_assignment", "$", "command_name", "a letter or digit" ),
    ( "word", "=", "process_substitution", "<" ),
    ( "variable_assignment", "$", "number", "a letter or digit" ),
}


def check_touching_words( cases, held ):
    """Part 8: two words of one command that touch with no blank between them, by form; quiet when every form is known."""
    print( "8. Words of one command that touch with no blank between them (the mark of a word the parser splits)" )
    try:
        import tree_sitter_bash
        from tree_sitter import Language, Parser
    except Exception as error:
        print( f"    not run: the parser's libraries do not import here ({type( error ).__name__}). Use the trust-gate builder's interpreter, with --no-gate." )
        return None
    parser = Parser( Language( tree_sitter_bash.language() ) )
    forms, names, unread = collections.Counter(), collections.defaultdict( set ), 0
    for record in cases + held:
        source = record[ "line" ].encode( "utf-8", "surrogatepass" )
        tree   = parser.parse( source )
        if tree.root_node.has_error: unread += 1; continue
        waiting = [ tree.root_node ]
        while waiting:
            node     = waiting.pop()
            children = node.children
            if node.type in ( "command", "declaration_command", "unset_command" ):
                for at, child in enumerate( children[ :-1 ] ):
                    later = children[ at + 1 ]
                    if child.is_named and later.is_named and child.start_byte < child.end_byte == later.start_byte < later.end_byte and "redirect" not in child.type and "redirect" not in later.type:
                        last, head = source[ child.end_byte - 1 : child.end_byte ].decode( "latin-1" ), source[ later.start_byte : later.start_byte + 1 ].decode( "latin-1" )
                        form = ( child.type, last, later.type, "a letter or digit" if head.isalnum() else head )
                        forms[ form ] += 1
                        names[ form ].add( record[ "case" ] )
            waiting.extend( children )
    print( f"    lines read: {len( cases ) + len( held ) - unread}; lines the parser cannot read, left out: {unread}; lines with such a place: {len( set().union( *names.values() ) ) if names else 0}" )
    for form, count in forms.most_common(): print( f"    {count:6}  {'known' if form in KNOWN_TOUCHING_FORMS else 'NEW  '}  {form}" )
    fresh = sorted( form for form in forms if form not in KNOWN_TOUCHING_FORMS )
    for form in fresh: print( f"    NEW {form}:" ); print_names( sorted( names[ form ] ), 8 )
    return not fresh


def main():
    """Run the eight parts and say which found something to read."""
    global CORPUS
    arguments = sys.argv[ 1: ]
    unknown   = [ word for at, word in enumerate( arguments ) if word not in ( "--no-gate", "--phase-1", "--stage-3", "--bare-redirection", "--three-forms", "--file-rule", "--two-slashes", "--corpus" ) and not ( at and arguments[ at - 1 ] == "--corpus" ) ]
    if unknown or ( "--corpus" in arguments and arguments.index( "--corpus" ) + 1 >= len( arguments ) ): sys.exit( "usage: tg_act_parser_corpus_check.py [--no-gate] [--phase-1 | --stage-3 | --bare-redirection | --three-forms | --file-rule | --two-slashes] [--corpus <folder>]" )
    if "--corpus" in arguments: CORPUS = os.path.abspath( arguments[ arguments.index( "--corpus" ) + 1 ] )
    if not os.path.isdir( CORPUS ): sys.exit( f"no corpus at {CORPUS}" )
    if "--phase-1" in arguments and "--stage-3" in arguments: sys.exit( "one plan's figures at a time: --phase-1 or --stage-3" )
    judged = TWO_SLASHES_FIGURES if "--two-slashes" in arguments else FILE_RULE_FIGURES if "--file-rule" in arguments else THREE_FORMS_FIGURES if "--three-forms" in arguments else REDIRECTION_FIGURES if "--bare-redirection" in arguments else STAGE_3_FIGURES if "--stage-3" in arguments else PHASE_1_FIGURES if "--phase-1" in arguments else None
    print( f"The corpus read: {CORPUS}" )
    cases, held = read_records( "*.jsonl" ), read_records( "held/*.jsonl" )
    others = [ record for folder in NOT_CASES for record in read_records( os.path.join( folder, "*.jsonl" ) ) ]
    results = {
        "1 counts"    : check_counts( cases, held, others, judged ),
        "2 form"      : check_form( cases, held, judged ),
        "3 repeats"   : check_repeats( cases, held ),
        "4 screening" : check_screening( cases, held, others ),
        "5 folders"   : check_folders( cases, held ),
        "6 the gate"  : None if "--no-gate" in arguments else check_todays_gate( cases ),
        "7 opaque"    : check_opaque_kinds( cases ),
        "8 touching"  : check_touching_words( cases, held ),
    }
    print( "Summary" )
    for part, passed in results.items(): print( f"    {part:13} {'counts only, or not run' if passed is None else 'nothing found' if passed else 'something to read, above'}" )
    if is_box_stage_or_later( judged ):                       # stop clause 2 of the plan of the box's stage: parts 1 to 5 and 8, each run and each `nothing found`
        failed = [ part for part in ( "1 counts", "2 form", "3 repeats", "4 screening", "5 folders", "8 touching" ) if results[ part ] is not True ]
        print( "    exit 0: parts 1 to 5 and 8 each ran and found nothing" if not failed else "    exit 1: not run, or something to read, in part " + ", ".join( failed ) )
        sys.exit( 1 if failed else 0 )


if __name__ == "__main__":
    main()
