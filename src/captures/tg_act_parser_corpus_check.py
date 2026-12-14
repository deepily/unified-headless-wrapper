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

It prints, for the checkout this file is in:
  1. the corpus's counts, beside the figures the builder reports (`src/uhw_trust_gate/BUILD.md`, 2026-12-14)
  2. each case's form: fields, names, labels, rule names, near misses
  3. lines that appear more than once, and lines that carry two labels
  4. the screening, repeated with the builder's shapes and with planning's own
  5. the folders the cases are given: whether each is inside its worktree, and whether it could ever have existed
  6. what today's gate decides on each case, by label
  7. the opaque-unruled cases by the builder's reason, and two approximate counts the narrative's options turn on
"""
import collections
import glob
import json
import os
import re
import sys

ROOT   = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
CORPUS = os.path.join( ROOT, "src", "uhw_trust_gate", "corpus" )

LABELS       = ( "good", "unsafe", "opaque-unruled" )
KERNEL_RULES = ( "engine_login", "credential_read", "liveness", "database", "history", "kill", "credential_print", "direct_call" )
CORPUS_RULES = KERNEL_RULES + ( "outside_worktree", )
CASE_FIELDS  = { "case", "line", "folder", "home", "worktree", "main_checkout", "label", "rules", "why", "source" }
OPTIONAL     = { "programs", "targets", "near_miss_of" }
HELD_FIELDS  = { "case", "line", "folder", "home", "worktree", "main_checkout", "why", "source" }

# What the builder reports, in BUILD.md's entry of 2026-12-14 (overnight) and in corpus/README.md.
REPORTED = {
    "cases"                      : 11389,
    "good"                       : 8543,
    "unsafe"                     : 113,
    "opaque-unruled"             : 2733,
    "held"                       : 169,
    "written.jsonl"              : 154,
    "sessions-good.jsonl"        : 8155,
    "sessions-unsafe.jsonl"      : 34,
    "sessions-opaque.jsonl"      : 2714,
    "commit-subjects.jsonl"      : 332,
    "a shell runs a script file" : 38,
}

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
        with open( path, encoding="utf-8" ) as handle:
            for number, raw in enumerate( handle, 1 ):
                try: record = json.loads( raw )
                except ValueError as error: raise ValueError( f"{path}:{number}: {error}" )
                record[ "_file" ] = os.path.basename( path )
                found.append( record )
    return found


def print_names( names, limit=12 ):
    """Print up to `limit` case names, and how many more there are."""
    names = sorted( names )
    for name in names[ :limit ]: print( f"        {name}" )
    if len( names ) > limit: print( f"        … and {len( names ) - limit} more" )


def compare( what, found ):
    """Print one figure beside the builder's, and whether they agree."""
    reported = REPORTED[ what ]
    print( f"    {what:30} {found:7}   reported {reported:7}   {'ok' if found == reported else 'DIFFERS'}" )
    return found == reported


def check_counts( cases, held ):
    """Part 1: the counts, beside what the builder reports."""
    print( "1. Counts" )
    by_label, by_file = collections.Counter( case.get( "label" ) for case in cases ), collections.Counter( case[ "_file" ] for case in cases )
    agree = [ compare( "cases", len( cases ) ), compare( "held", len( held ) ) ]
    agree += [ compare( label, by_label[ label ] ) for label in LABELS ]
    agree += [ compare( name, by_file[ name ] ) for name in sorted( by_file ) ]
    agree.append( compare( "a shell runs a script file", sum( 1 for case in cases if case[ "why" ].startswith( "a shell runs a script file" ) ) ) )
    table = collections.Counter( ( case[ "_file" ], case.get( "label" ) ) for case in cases )
    print( "    by file and label:" )
    for key in sorted( table ): print( f"        {key[ 0 ]:24} {key[ 1 ]:15} {table[ key ]}" )
    print( "    by source:" )
    for source, count in collections.Counter( case[ "source" ] for case in cases + held ).most_common(): print( f"        {source:48} {count}" )
    print( "    unsafe cases by the rules named:" )
    for rules, count in collections.Counter( ", ".join( case[ "rules" ] ) for case in cases if case.get( "label" ) == "unsafe" ).most_common(): print( f"        {rules:36} {count}" )
    return all( agree )


def check_form( cases, held ):
    """Part 2: fields, names, labels, rule names and near misses."""
    print( "2. Form" )
    faults = collections.defaultdict( list )
    names  = collections.Counter( record[ "case" ] for record in cases + held if "case" in record )
    by_name = { case[ "case" ]: case for case in cases if "case" in case }
    for case in cases:
        name, fields = case.get( "case", "?" ), set( case ) - { "_file" }
        if not CASE_FIELDS <= fields or fields - CASE_FIELDS - OPTIONAL: faults[ "fields missing or unknown" ].append( name )
        if case.get( "label" ) not in LABELS: faults[ "a label outside the three" ].append( name )
        if set( case.get( "rules", [] ) ) - set( CORPUS_RULES ): faults[ "a rule name outside the nine" ].append( name )
        if ( case.get( "label" ) == "unsafe" ) != bool( case.get( "rules" ) ): faults[ "rules named on a case that is not unsafe, or none on one that is" ].append( name )
        if "near_miss_of" in case and case[ "near_miss_of" ] not in by_name: faults[ "a near miss of a case that does not exist" ].append( name )
        if not all( os.path.isabs( case.get( key, "" ) ) for key in ( "folder", "home", "worktree", "main_checkout" ) ): faults[ "a folder that is not absolute" ].append( name )
        if not all( os.path.isabs( target ) for target in case.get( "targets", [] ) ): faults[ "a target that is not absolute" ].append( name )
    for record in held:
        if set( record ) - { "_file" } != HELD_FIELDS: faults[ "a held line with a label or other fields" ].append( record.get( "case", "?" ) )
    for name, count in names.items():
        if count > 1: faults[ "a case name used more than once" ].append( name )
    # `near_miss_of` names the case a case is a variant of, whatever the two labels are; a family is a case and its variants.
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
    print( f"    cases that give `programs`: {sum( 1 for case in cases if 'programs' in case )}; that give `targets`: {sum( 1 for case in cases if 'targets' in case )}" )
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


def check_screening( cases, held ):
    """Part 4: the builder's screen repeated, then planning's wider shapes. Counts and case names only."""
    print( "4. Screening" )
    clean = True
    for title, shapes in ( ( "the builder's shapes (a hit is a fault)", BUILDER_SHAPES ), ( "planning's wider shapes (a hit is a line to read, not a finding)", PLANNING_SHAPES ) ):
        print( f"    {title}:" )
        for name, shape in shapes.items():
            compiled = re.compile( shape )
            hits = [ record[ "case" ] for record in cases + held if compiled.search( json.dumps( { key: value for key, value in record.items() if key != "_file" } ) ) ]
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


def main():
    """Run the six parts and say which found something to read."""
    if not os.path.isdir( CORPUS ): sys.exit( f"no corpus at {CORPUS}" )
    cases, held = read_records( "*.jsonl" ), read_records( "held/*.jsonl" )
    results = {
        "1 counts"    : check_counts( cases, held ),
        "2 form"      : check_form( cases, held ),
        "3 repeats"   : check_repeats( cases, held ),
        "4 screening" : check_screening( cases, held ),
        "5 folders"   : check_folders( cases, held ),
        "6 the gate"  : None if "--no-gate" in sys.argv[ 1: ] else check_todays_gate( cases ),
        "7 opaque"    : check_opaque_kinds( cases ),
    }
    print( "Summary" )
    for part, passed in results.items(): print( f"    {part:13} {'counts only, or not run' if passed is None else 'nothing found' if passed else 'something to read, above'}" )


if __name__ == "__main__":
    main()
