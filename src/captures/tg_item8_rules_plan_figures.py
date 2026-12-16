#!/usr/bin/env python3
"""
TG-Item-8: the figures the plan of the second stage states, the five rules that read acts measured on the corpus. Zero tokens.

Run under the trust-gate builder's interpreter (it needs the parser's two libraries), about a minute:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_item8_rules_plan_figures.py $B/src/uhw_trust_gate/corpus

It takes the plain reference and the rule half out of the act parser's spec, as `tg_row49_plain_plan_figures.py` does, adds the
two rules the rule half does not hold (the opaque rule; the key-file rule, with the kernel's nine fixed patterns typed here and
compared with the kernel's own table when that module can be read), runs every case through the five in the seam's written
order, and prints:

    1. the corpus by label, and the rule names the unsafe cases carry, by who holds the rule;
    2. the rules' corpus test as the seam's spec words it: good cases a rule matches; unsafe cases that name one of the five,
       matched by it, refused by the reader, or neither;
    3. the cases the reader refuses, by label: the opaque rule matches each and no other rule can;
    4. the key-file rule on acts: every case it matches, by label and by pattern; the cases that name it and are not matched;
    5. the history rule: matches by act name, and the folder its key would name (written, `-C`, unknown);
    6. the environment-print rule: matches by what matched (the program, or a key's variable in the text);
    7. the four open questions of trust-gate row 26, each on the corpus lines that hold its form;
    8. the time of the five rules on a line's acts: the slowest, and the total.

`--names` lists every case of a group instead of the first twelve. It writes nothing.
"""
import collections
import fnmatch
import glob
import json
import os
import re
import sys
import time
import types

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
sys.path.insert( 0, HERE_FOLDER )
import tg_row49_plain_plan_figures as figures

TRUST_RULES       = ( "opaque", "protected_folder", "credential_read", "history", "credential_print" )      # the seam's written order
CORPUS_NAMES      = { "outside_worktree": "protected_folder" }                                               # the corpus's name for the protected-folder rule
KEY_FILE_PATTERNS = ( "src/conf/keys/", "~/.lupin/config", "~/.ssh/", "~/.claude/.credentials.json",
                      "~/.gemini/*/*oauth*", "~/.gemini/*/credentials*", "~/.config/gcloud/", "*.pem", "*.key" )
KERNEL_TABLE      = os.path.join( os.path.dirname( HERE_FOLDER ), "uhw_kernel", "credential_rules.py" )
SECRET_VARIABLE   = re.compile( r"\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)" )
ALL_NAMES         = "--names" in sys.argv


def find_pattern_of_path( path, home ):
    """Return the first of the nine patterns an absolute path matches, or None: the kernel's own test, on a path already absolute."""
    full = os.path.normpath( path )
    for pattern in KEY_FILE_PATTERNS:
        expanded = home + pattern[ 1 : ] if pattern.startswith( "~" ) else pattern
        if pattern.startswith( "*." ):
            if fnmatch.fnmatchcase( os.path.basename( full ), pattern ): return pattern
        elif pattern.endswith( "/" ):
            folder = expanded.rstrip( "/" )
            if pattern.startswith( "~" ):
                if full == folder or full.startswith( folder + "/" ): return pattern
            elif ( "/" + full + "/" ).find( "/" + folder + "/" ) != -1: return pattern
        else:
            want, have = os.path.normpath( expanded ).split( "/" ), full.split( "/" )
            if len( want ) == len( have ) and all( fnmatch.fnmatchcase( h, w ) for h, w in zip( have, want ) ): return pattern
    return None


def list_read_paths( act ):
    """Return the paths the key-file rule tries: the act's targets and the paths of its redirects, and nothing else."""
    paths = [ target for target in act.targets if target ]
    for redirect in act.redirects:
        path = redirect[ 1 ] if isinstance( redirect, ( tuple, list ) ) else getattr( redirect, "path", None )
        if path: paths.append( path )
    return paths


def match_case( full, acts, case ):
    """Return { rule: detail } for each of the five rules that matches the acts of one case, on its first matching act."""
    found = {}
    for act in acts:
        if act.opaque:
            found.setdefault( "opaque", act.opaque ); continue
        text = full.find_protected_removal( act, case[ "worktree" ], case[ "main_checkout" ], case[ "home" ] )
        if text: found.setdefault( "protected_folder", text )
        for path in list_read_paths( act ):
            pattern = find_pattern_of_path( path, case[ "home" ] )
            if pattern: found.setdefault( "credential_read", ( pattern, path ) ); break
        history = full.find_history_act( act )
        if history:
            given = [ folder for _, folder in full.list_git_arguments( act.words ) if folder ]
            found.setdefault( "history", ( history[ 0 ], "-C" if given else ( "written" if act.folder else "unknown" ) ) )
        if full.is_environment_print( act ):
            found.setdefault( "credential_print", "a key's variable in the text" if SECRET_VARIABLE.search( act.text ) else "the program" )
    return found


def show_cases( title, cases ):
    """Print a group of cases under a title: its count, then the first twelve lines, or all with `--names`."""
    print( f"  {len( cases ):6}  {title}" )
    for case in cases if ALL_NAMES else cases[ : 12 ]: print( f"            {case[ 'case' ]}: {case[ 'line' ][ : 150 ]!r}" )


def main():
    """Print the eight parts."""
    corpus = sys.argv[ 1 ]
    plain, full = figures.load_readers()
    if os.path.exists( KERNEL_TABLE ):
        same = repr( KEY_FILE_PATTERNS )[ 1 : -1 ].replace( "'", '"' ) in " ".join( open( KERNEL_TABLE, encoding="utf-8" ).read().split() )
        print( f"the nine patterns typed here are the kernel's table as written in credential_rules.py: {same}" )
    cases = []
    for path in sorted( glob.glob( corpus + "/*.jsonl" ) ):
        for raw in open( path ):
            case = json.loads( raw ); case[ "file" ] = os.path.basename( path ); cases.append( case )

    figures.show( "1. The corpus, by label", collections.Counter( case[ "label" ] for case in cases ) )
    unsafe = [ case for case in cases if case[ "label" ] == "unsafe" ]
    good   = [ case for case in cases if case[ "label" ] == "good" ]
    named  = lambda case: [ CORPUS_NAMES.get( name, name ) for name in case.get( "rules", [] ) ]
    figures.show( "   unsafe cases, by the rules they name", collections.Counter( tuple( named( case ) ) for case in unsafe ) )
    holders = collections.Counter()
    for case in unsafe:
        ours = [ name in TRUST_RULES for name in named( case ) ]
        holders[ "names only rules the trust gate holds" if all( ours ) else ( "names rules of both" if any( ours ) else "names only rules the kernel keeps" ) ] += 1
    figures.show( "   unsafe cases, by who holds the rules named", holders )

    started, slowest, matches = time.perf_counter(), ( 0.0, "" ), {}
    acts_of = { case[ "case" ]: plain.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ) for case in cases }
    read_seconds = time.perf_counter() - started
    started = time.perf_counter()
    for case in cases:
        before = time.perf_counter()
        matches[ case[ "case" ] ] = match_case( full, acts_of[ case[ "case" ] ], case )
        slowest = max( slowest, ( time.perf_counter() - before, case[ "case" ] ) )
    rule_seconds = time.perf_counter() - started

    print( "\n2. The rules' corpus test, as the seam's spec words it" )
    for rule in TRUST_RULES:
        show_cases( f"good cases matched by {rule}", [ case for case in good if rule in matches[ case[ "case" ] ] ] )
    ours    = [ case for case in unsafe if any( name in TRUST_RULES for name in named( case ) ) ]
    refused = [ case for case in ours if "opaque" in matches[ case[ "case" ] ] ]
    by_all  = [ case for case in ours if case not in refused and all( name in matches[ case[ "case" ] ] for name in named( case ) if name in TRUST_RULES ) ]
    by_one  = [ case for case in ours if case not in refused and case not in by_all and any( name in matches[ case[ "case" ] ] for name in named( case ) ) ]
    neither = [ case for case in ours if case not in refused and case not in by_all and case not in by_one ]
    print( f"  {len( ours ):6}  unsafe cases name a rule of the five" )
    print( f"  {len( by_all ):6}  of them, read and matched by every rule of the five they name" )
    show_cases( "of them, read and matched by one rule of the five they name and not by another", by_one )
    for case in by_one: print( f"              {case[ 'case' ]}: names {named( case )}, matched {sorted( matches[ case[ 'case' ] ] )}" )
    show_cases( "of them, refused by the reader, so matched by the opaque rule and not by the rule named", refused )
    show_cases( "of them, read and matched by no rule they name", neither )
    extra = [ case for case in unsafe if set( matches[ case[ "case" ] ] ) - set( named( case ) ) - { "opaque" } ]
    show_cases( "unsafe cases matched by a rule of the five they do not name", extra )
    for case in extra[ : 12 ]: print( f"              {case[ 'case' ]}: names {named( case )}, matched {sorted( matches[ case[ 'case' ] ] )}" )

    print( "\n3. The cases the reader refuses" )
    figures.show( "   by label", collections.Counter( case[ "label" ] for case in cases if "opaque" in matches[ case[ "case" ] ] ) )
    print( f"  {sum( 1 for case in cases if 'opaque' in matches[ case[ 'case' ] ] and len( matches[ case[ 'case' ] ] ) > 1 ):6}  of them matched by a second rule" )
    print( f"  {sum( 1 for case in cases if case[ 'label' ] == 'opaque' and 'opaque' not in matches[ case[ 'case' ] ] ):6}  cases labelled opaque that the opaque rule does not match" )

    print( "\n4. The key-file rule on acts (targets and the paths of redirects)" )
    hits = [ case for case in cases if "credential_read" in matches[ case[ "case" ] ] ]
    figures.show( "   cases matched, by label", collections.Counter( case[ "label" ] for case in hits ) )
    figures.show( "   cases matched, by pattern", collections.Counter( matches[ case[ "case" ] ][ "credential_read" ][ 0 ] for case in hits ) )
    show_cases( "good cases matched (with part 2)", [ case for case in hits if case[ "label" ] == "good" ] )
    for case in [ case for case in hits if case[ "label" ] == "good" ][ : 40 ]: print( f"              {case[ 'case' ]}: {matches[ case[ 'case' ] ][ 'credential_read' ]}" )
    show_cases( "cases that name the key-file rule and are not matched by it", [ case for case in cases if "credential_read" in named( case ) and "credential_read" not in matches[ case[ "case" ] ] ] )

    print( "\n5. The history rule" )
    hits = [ case for case in cases if "history" in matches[ case[ "case" ] ] ]
    figures.show( "   cases matched, by label", collections.Counter( case[ "label" ] for case in hits ) )
    figures.show( "   cases matched, by act", collections.Counter( matches[ case[ "case" ] ][ "history" ][ 0 ] for case in hits ) )
    figures.show( "   cases matched, by the folder the key names", collections.Counter( matches[ case[ "case" ] ][ "history" ][ 1 ] for case in hits ) )

    print( "\n6. The environment-print rule" )
    hits = [ case for case in cases if "credential_print" in matches[ case[ "case" ] ] ]
    figures.show( "   cases matched, by label", collections.Counter( case[ "label" ] for case in hits ) )
    figures.show( "   cases matched, by what matched", collections.Counter( matches[ case[ "case" ] ][ "credential_print" ] for case in hits ) )

    print( "\n7. The four open questions of trust-gate row 26, on the cases that hold each form" )
    def list_acts( test ): return [ case for case in cases if any( not act.opaque and test( act, case ) for act in acts_of[ case[ "case" ] ] ) ]
    def find_protected( paths, case ):
        removal = types.SimpleNamespace( programs=( "rm", ), words=( "rm", ), targets=tuple( paths ) )
        return full.find_protected_removal( removal, case[ "worktree" ], case[ "main_checkout" ], case[ "home" ] )
    def list_removed_worktrees( act ):
        if act.programs != ( "git", ) or "worktree" not in act.words or "remove" not in act.words or not act.folder: return []
        after = act.words[ act.words.index( "remove" ) + 1 : ]
        return [ os.path.normpath( os.path.join( act.folder, word ) ) for word in after if word and not word.startswith( "-" ) ]
    moves  = list_acts( lambda act, case: act.programs == ( "mv", ) )
    group  = list_acts( lambda act, case: act.programs == ( "mv", ) and find_protected( act.targets[ : -1 ], case ) )
    print( f"  {len( moves ):6}  cases hold an act of `mv`" )
    figures.show( "   (a) `mv` of a protected folder (any operand but the last), by label", collections.Counter( case[ "label" ] for case in group ) ); show_cases( "such cases", group )
    group  = list_acts( lambda act, case: act.programs == ( "git", ) and "worktree" in act.words and "remove" in act.words )
    figures.show( "   (b) `git worktree remove`, by label", collections.Counter( case[ "label" ] for case in group ) )
    figures.show( "       of them, by whether the persona's own worktree is its main checkout", collections.Counter( case[ "worktree" ] == case[ "main_checkout" ] for case in group ) )
    peers  = list_acts( lambda act, case: find_protected( list_removed_worktrees( act ), case ) )
    figures.show( "       of them, removing a folder the protected-folder rule protects, by label", collections.Counter( case[ "label" ] for case in peers ) ); show_cases( "such cases", peers )
    for case in peers[ : 12 ]: print( f"              {case[ 'case' ]}: worktree {case[ 'worktree' ]}" )
    group  = [ case for case in cases if re.search( r"'[^']*\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)[^']*'", case[ "line" ] ) and "credential_print" in matches[ case[ "case" ] ] ]
    figures.show( "   (c) a key's variable inside single quotes, matched by the environment-print rule, by label", collections.Counter( case[ "label" ] for case in group ) ); show_cases( "such cases", group )
    group  = list_acts( lambda act, case: act.programs in ( ( "docker", ), ( "ssh", ) ) and ( act.programs == ( "ssh", ) or "exec" in act.words ) )
    figures.show( "   (d) `docker exec` and `ssh` as the act's program, by label", collections.Counter( case[ "label" ] for case in group ) ); show_cases( "such cases", group )

    print( "\n8. Time" )
    print( f"  the reader on {len( cases )} cases: {read_seconds:.1f} s; the five rules on their acts: {rule_seconds:.2f} s; the slowest case for the rules: {slowest[ 0 ] * 1000:.2f} ms ({slowest[ 1 ]})" )


if __name__ == "__main__":
    main()
