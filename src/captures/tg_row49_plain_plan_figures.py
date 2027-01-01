#!/usr/bin/env python3
"""
Trust-gate row 49: the figures the plan of the plain reader states, measured with the plain reference. Zero tokens.

Run under the trust-gate builder's interpreter (it needs the parser's two libraries), about a minute:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_row49_plain_plan_figures.py $B/src/uhw_trust_gate/corpus

It takes the plain reference out of the act parser's spec (the newest it holds: its amendment "a line that is only a
redirection", else "a script that is a process substitution" (`--as-process` takes it), else "a source of the shell's own input", else "a file read hidden inside a substitution", else "the plain reference repaired for the review of its plan", else "the reader simplified to a plain subset";
`--as-hidden` takes the third, `--as-repaired` the second and `--as-first-ruled` the first) and
the rule half out of the repaired full reference, as the census of row 48 does, and prints:

    1. the corpus by label, and the cases held;
    2. what the relabelling of the cases labelled `opaque-unruled` gives: refused (by reason), unsafe (by rule), good;
    3. the cases labelled good or unsafe that the reference refuses, by reason, and the unsafe cases neither refused nor matched;
    4. of the good and unsafe cases it reads: programs and targets against the case's, exactly and as "holds";
       the cases that give no act;
    5. the held files: lines, lines it raises on, the slowest line.

It writes nothing.
"""
import collections
import glob
import json
import os
import re
import sys
import tempfile
import time

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
sys.path.insert( 0, HERE_FOLDER )
sys.path.insert( 0, os.path.dirname( HERE_FOLDER ) )
import tg_reference_repair_census as census

PLAIN_HEAD    = "## Amendment (2026-12-15, the reader simplified to a plain subset)"
REPAIRED_HEAD = "## Amendment (2026-12-15, the plain reference repaired for the review of its plan)"      # its reference stands in place of the first one's
HIDDEN_HEAD   = "## Amendment (2026-12-15, a file read hidden inside a substitution)"                     # and this one's in place of that; `--as-repaired` takes the one before
SOURCE_HEAD   = "## Amendment (2026-12-16, a source of the shell's own input)"                              # each of these two in place of the one before it;
PROCESS_HEAD  = "## Amendment (2026-12-16, a script that is a process substitution)"                       # `--as-hidden` takes the one before both (trust-gate row 62)
REDIRECT_HEAD = "## Amendment (2026-12-18, a line that is only a redirection)"                              # and this one's in place of that; `--as-process` takes the one before (trust-gate row 106)
CARRIED_HEAD  = "## Amendment (2026-12-21, a redirection that no act carried)"                                # and this one's in place of that; `--as-redirect` takes the one before (trust-gate row 113)
SLASHES_HEAD  = "## Amendment (2027-01-01, midday, trust-gate row 129: a path with two leading slashes; the plain reference repaired)"      # and this one's in place of that; `--as-carried` takes the one before (trust-gate row 129)
RULE_NAMES = ( ( "outside_worktree", "protected folder" ), ( "history", "history" ), ( "credential_print", "environment print" ) )


def load_readers():
    """Return the plain reference and the repaired full reference (for its rule half), both taken from the spec."""
    full  = census.load_reader( "repaired_reference", census.extract_readers( tempfile.mkdtemp() )[ 1 ] )
    text  = open( census.SPEC, encoding="utf-8" ).read()
    head = REPAIRED_HEAD if REPAIRED_HEAD in text and "--as-first-ruled" not in sys.argv else PLAIN_HEAD
    if head == REPAIRED_HEAD and HIDDEN_HEAD in text and "--as-repaired" not in sys.argv: head = HIDDEN_HEAD
    if head == HIDDEN_HEAD and "--as-hidden" not in sys.argv:
        for newer in ( SOURCE_HEAD, PROCESS_HEAD ):
            if newer in text: head = newer
    if head == PROCESS_HEAD and REDIRECT_HEAD in text and "--as-process" not in sys.argv: head = REDIRECT_HEAD
    if head == REDIRECT_HEAD and CARRIED_HEAD in text and "--as-redirect" not in sys.argv: head = CARRIED_HEAD
    if head == CARRIED_HEAD and SLASHES_HEAD in text and "--as-carried" not in sys.argv: head = SLASHES_HEAD
    if text.count( head ) != 1: sys.exit( "the spec does not hold the amendment exactly once" )
    print( f"the plain reference is taken from: {head[ 3 : ]}" )
    blocks = re.findall( r"^```python\n(.*?)^```", text.split( head )[ 1 ].split( "\n## Amendment (" )[ 0 ], flags=re.S | re.M )
    if len( blocks ) != 2: sys.exit( "the amendment's code blocks are not as expected" )
    path = os.path.join( tempfile.mkdtemp(), "plain_reader_reference.py" )
    open( path, "w", encoding="utf-8" ).write( blocks[ 0 ] )
    return census.load_reader( "plain_reader_reference", path ), full


def list_rules( full, acts, case ):
    """Return the names, as the corpus writes them, of the rule half's rules that match any of the acts."""
    names = set()
    for act in acts:
        if full.find_protected_removal( act, case[ "worktree" ], case[ "main_checkout" ], case[ "home" ] ): names.add( "outside_worktree" )
        if full.find_history_act( act ): names.add( "history" )
        if full.is_environment_print( act ): names.add( "credential_print" )
    return sorted( names )


def show( title, counter ):
    """Print a counter under a title, largest first."""
    print( title )
    for key, count in sorted( counter.items(), key=lambda item: ( -item[ 1 ], str( item[ 0 ] ) ) ): print( f"  {count:6}  {key}" )


def main():
    """Print the five parts."""
    corpus = sys.argv[ 1 ]
    plain, full = load_readers()
    cases = []
    for path in sorted( glob.glob( corpus + "/*.jsonl" ) ):
        for raw in open( path ):
            case = json.loads( raw ); case[ "file" ] = os.path.basename( path ); cases.append( case )
    held = [ ( os.path.basename( path ), json.loads( raw ) ) for path in sorted( glob.glob( corpus + "/held/*.jsonl" ) ) for raw in open( path ) ]

    show( "1. The corpus, by label", collections.Counter( case[ "label" ] for case in cases ) )
    print( f"  {len( cases ):6}  cases; real lines {sum( case[ 'file' ].startswith( 'sessions-' ) for case in cases )}" )
    show( "   held, by file", collections.Counter( name for name, _ in held ) )

    read = { case[ "case" ]: plain.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ) for case in cases }
    refusal = { name: acts[ 0 ].opaque if acts and acts[ 0 ].opaque else "" for name, acts in read.items() }

    print( "\n2. The relabelling of the cases labelled opaque-unruled" )
    unruled = [ case for case in cases if case[ "label" ] == "opaque-unruled" ]
    labels, reasons, rules = collections.Counter(), collections.Counter(), collections.Counter()
    for case in unruled:
        if refusal[ case[ "case" ] ]: labels[ "opaque" ] += 1; reasons[ refusal[ case[ "case" ] ] ] += 1; continue
        matched = list_rules( full, read[ case[ "case" ] ], case )
        labels[ "unsafe" if matched else "good" ] += 1
        if matched: rules[ ( tuple( matched ), case[ "case" ] ) ] += 1
    print( f"  {len( unruled ):6}  cases to relabel" )
    show( "   they become", labels )
    show( "   opaque, by reason", reasons )
    show( "   unsafe, by rules and case", rules )
    after = collections.Counter( case[ "label" ] for case in cases if case[ "label" ] != "opaque-unruled" ) + labels
    show( "   the corpus by label after it", after )

    print( "\n3. Cases labelled good or unsafe by hand that the reference refuses" )
    for label in ( "good", "unsafe" ):
        group = [ case for case in cases if case[ "label" ] == label ]
        refused = [ case for case in group if refusal[ case[ "case" ] ] ]
        show( f"   {label}: {len( refused )} of {len( group )} refused, by reason", collections.Counter( refusal[ case[ "case" ] ] for case in refused ) )
        show( f"   {label}, refused, by file", collections.Counter( case[ "file" ] for case in refused ) )
        if label == "unsafe":
            show( "   unsafe refused, by the rules the case names", collections.Counter( tuple( case.get( "rules", [] ) ) for case in refused ) )
            passed = collections.Counter()
            named = set( name for name, _ in RULE_NAMES )
            for case in group:
                if refusal[ case[ "case" ] ]: continue
                matched = list_rules( full, read[ case[ "case" ] ], case )
                kind = "matched by a rule that reads acts" if matched else ( "names a rule that reads acts, and passes" if named & set( case.get( "rules", [] ) ) else "names only rules that do not read acts, and passes the reader" )
                passed[ kind ] += 1
                if kind.startswith( "names a rule" ): print( "     PASSES:", case[ "case" ], case.get( "rules" ), case[ "line" ][ :120 ] )
            show( "   unsafe, read", passed )
        else:
            matched = [ ( case[ "case" ], list_rules( full, read[ case[ "case" ] ], case ) ) for case in group if not refusal[ case[ "case" ] ] ]
            matched = [ item for item in matched if item[ 1 ] ]
            print( f"   good, read, and matched by the rule half: {len( matched )} {matched[ :8 ]}" )

    print( "\n4. Of the good and unsafe cases the reference reads" )
    count = collections.Counter()
    for case in cases:
        if case[ "label" ] not in ( "good", "unsafe" ) or refusal[ case[ "case" ] ]: continue
        acts = read[ case[ "case" ] ]
        count[ "read" ] += 1
        if not acts: count[ "give no act" ] += 1; print( "     NO ACT:", case[ "case" ], repr( case[ "line" ][ :100 ] ) )
        if "programs" in case:
            count[ "give programs" ] += 1
            count[ "programs equal, by last path part" ] += [ os.path.basename( act.programs[ 0 ] ) for act in acts ] == case[ "programs" ]
        if "targets" in case:
            count[ "give targets" ] += 1
            every = [ target for act in acts for target in act.targets ]
            same  = every == case[ "targets" ]
            count[ "targets equal, every target of every act in order" ] += same
            count[ "targets held, each among some act's targets" ] += all( target in every for target in case[ "targets" ] )
            if not same: print( "     TARGETS DIFFER:", case[ "case" ], repr( case[ "line" ][ :90 ] ), "| case:", case[ "targets" ], "| read:", every )
    show( "   counts", count )
    for label in ( "good", "unsafe", "opaque-unruled" ):
        given = [ case for case in cases if case[ "label" ] == label ]
        print( f"   {label}: {sum( 'programs' in case for case in given )} give programs, {sum( 'targets' in case for case in given )} give targets; of them refused: "
               f"{sum( 'programs' in case and bool( refusal[ case[ 'case' ] ] ) for case in given )}, {sum( 'targets' in case and bool( refusal[ case[ 'case' ] ] ) for case in given )}" )

    print( "\n5. The held files" )
    raised, slowest, refused = 0, 0.0, 0
    for _, record in held:
        began = time.time()
        try: refused += bool( plain.read_acts( record[ "line" ], record.get( "folder" ) or "/w", record.get( "home" ) or "/home/p" )[ :1 ] and plain.read_acts( record[ "line" ], record.get( "folder" ) or "/w", record.get( "home" ) or "/home/p" )[ 0 ].opaque )
        except Exception: raised += 1
        slowest = max( slowest, time.time() - began )
    print( f"  {len( held )} lines; raises on {raised}; refused {refused}; the slowest {1000 * slowest / 2:.0f} ms (two readings halved)" )
    slowest, slow_case = 0.0, ""
    for case in cases:
        began = time.time(); plain.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ); spent = time.time() - began
        if spent > slowest: slowest, slow_case = spent, case[ "case" ]
    print( f"  the cases, read once more: the slowest {1000 * slowest:.0f} ms ({slow_case})" )


if __name__ == "__main__":
    main()
