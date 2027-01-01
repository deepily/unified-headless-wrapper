#!/usr/bin/env python3
"""
tg_rules_agreement.py: the built rules that read acts against planning's reference, on every corpus line (trust-gate row 62).

Zero tokens. It reads the builder's clone and writes nothing there. It proves `TG-Rules-9`, row R9 of the plan
`src/rnd/v0.0.1/trust-gate/plans/2026.12.15-plan-stage-2-the-rules-that-read-acts.md`. Its model is
`src/captures/tg_reader_agreement.py`. It prints counts, case names and kinds of difference; a command line is printed only
by `--show`.

The build's reader needs the parser's two libraries, so it runs under the trust-gate builder's interpreter, from this
checkout's root:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_rules_agreement.py --build $B --file

    --build <clone>       the builder's clone; the build is `src/uhw_trust_gate/act_rules.py` there, as the files stand, and
                          every line is read by the build's own reader, `src/uhw_trust_gate/plain_reader.py`
    --corpus <folder>     another corpus folder; without it, the clone's `src/uhw_trust_gate/corpus`
    --commit <sha>        the commit the builder named; the run fails unless the package's last commit is that one
    --kernel-file <path>  another file to read the kernel's nine patterns from; without it, this checkout's
                          `src/uhw_kernel/credential_rules.py`
    --file                also write what is printed under `src/captures/out/`, the build's commit in the file's name
    --show <case>         print one line, its acts and both lists of matches, and stop
    --self-test           seed one difference of each kind and check that it is listed; check what makes a run not count; then
                          run this script once on each seeded kind, and once on a kernel's table with one pattern changed,
                          and check that each run lists what was seeded, fails for that and nothing else, and exits non-zero. A kind is
                          seeded into the first corpus line that can take it; a difference of order, which no corpus line
                          can take (none is matched by two rules), into a typed line beside the corpus

Parts:
    head  this checkout's commit; the build's commit and files; the reference's heading, commit and file; the lines compared
    1.    each line, labelled or held, on which the build's `match_acts` and the reference's differ: in the rules matched,
          in their order, or in a match's mode, text or key; or on which the build's reader or either function raises.
          There are no settlements: a line listed fails the run
    2.    the nine patterns of the key-file rule, read from the text of the kernel's file, of the build's and of the
          reference's, and never imported: the same nine in the same order

The exit code is 0 only when all of these hold: 11,544 cases and no held line were compared; the reference matched a rule
on the typed count of lines, and so did the build; the build's module and the reference were loaded from two different
files that differ; the reference is the block the seam's spec holds at the commit named below; the clone has no uncommitted
change under the package (and its commit is `--commit`'s, when given); no line is listed; and part 2 finds the three tables
alike.

The bounds of a case are built here, not by the builder's `build_case_bounds`, with the values the plan's row R3 names:
`worktree`, `main_checkout` and `home` from the case, the key file `~/.lupin/notification-api.key`, and the contract's two
functions returning nothing.
"""
import argparse
import ast
import collections
import datetime
import glob
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import zoneinfo

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
ROOT        = os.path.dirname( os.path.dirname( HERE_FOLDER ) )

CASES_EXPECTED    = 11562                     # 2027-01-01 (trust-gate row 129): six new written cases of two leading slashes (11,556 until then); the plan of 2026-12-30 (the file rule): twelve new written cases (11,544 until then); the plan of 2026-12-21 (the hold and the three forms): seven new written cases (11,537 at the stop of the bare
                                              # redirection, the plan of 2026-12-18: nine new written cases and the held line a good case; 11,527 and 1 at the box's stop,
                                              # its plan's rows B6 and B9; 11,388 and 140 at the rules' stop, rows R7 and R9 of its plan):
HELD_EXPECTED     = 0                         # the 139 lines once held for the box are cases; the run counts only at these two numbers
MATCHED_EXPECTED  = 633                       # 2027-01-01, typed before the run: three of the six new cases of two leading slashes are unsafe, one each by `credential_read`, `outside_worktree` and `kernel_owned_file` (630 until then); 2026-12-30: the six new unsafe cases, each matched by the file rule with the places in its bounds (624 until then); 2026-12-21, evening, typed before the run from the act parser's spec, its amendment "a redirection that no act carried",
                                              # Section 5: the 620 lines and four of the seven new cases (three on the key file by `credential_read`, one the parser
                                              # cannot read by `opaque`). 620 was typed earlier that day from its amendment of 2026-12-18, Section 7: the 616 lines and
                                              # four of the nine new cases (two on the key file by `credential_read`, two that run no command by `opaque`).
                                              # Lines on which a rule matches: measured by planning with the rules' reference on the acts of the
                                              # plain reference, neither of them the build's (2026-12-16: 589 cases and 27 held lines; none by two rules;
                                              # 2026-12-17: the same 616 lines, all cases now, the one line still held matched by no rule)
PATTERNS_EXPECTED = 9                         # the key-file rule's patterns, before the bounds' key file
REFERENCE_COMMIT  = "936fbf4"                 # the amendment of 2027-01-01, a path with two leading slashes (trust-gate row 129); `f5dea54` until then, the file rule's; the commit that holds the rules' reference the build copies (`73ab111` until 2026-12-21, the reference of 2026-12-16)
REFERENCE_HEAD    = "## Amendment (2027-01-01, midday, trust-gate row 129: a path with two leading slashes; the rules' reference repaired)"     # 2026-12-30 to 2027-01-01: "the file rule; the contract at revision 5", at `f5dea54`; 2026-12-21 to 2026-12-30: "the rules' reference takes the ninth refusal's rewrite", at `7337b96`; 2026-12-16 to 2026-12-21: "the reference repaired for the review of the plan of the second stage", at `73ab111`
SPEC              = os.path.join( ROOT, "src", "rnd", "v0.0.1", "trust-gate", "specs", "2026.12.14-the-rules-seam-spec.md" )
KERNEL_FILE       = os.path.join( ROOT, "src", "uhw_kernel", "credential_rules.py" )
PACKAGE           = os.path.join( "src", "uhw_trust_gate" )
KEY_FILE          = "~/.lupin/notification-api.key"            # the plan, row R3
PERSONA_ID, ROLE  = "planning-persona", "implementer"          # no rule of this stage reads either


class Raised:
    """What stands for a list of matches when the function, or the reader before it, raised on the line."""

    def __init__( self, error, where="" ):
        """Keep the error's kind and where it was raised."""
        self.kind, self.where = type( error ).__name__, where


def run_git( folder, *words ):
    """Return ( exit code, output ) of one read-only git command in a folder."""
    result = subprocess.run( ( "git", "-C", folder ) + words, capture_output=True, text=True )
    return result.returncode, result.stdout.strip()


def get_digest( path ):
    """Return the first twelve characters of a file's SHA-256."""
    return hashlib.sha256( open( path, "rb" ).read() ).hexdigest()[ :12 ]


def read_lines( corpus ):
    """Return ( the corpus's cases, its held lines ), each record with the file it stands in."""
    groups = []
    for pattern, prefix in ( ( "*.jsonl", "" ), ( os.path.join( "held", "*.jsonl" ), "held/" ) ):
        records = []
        for path in sorted( glob.glob( os.path.join( corpus, pattern ) ) ):
            for raw in open( path, encoding="utf-8" ):
                record = json.loads( raw ); record[ "file" ] = prefix + os.path.basename( path ); records.append( record )
        groups.append( records )
    return groups[ 0 ], groups[ 1 ]


def extract_blocks( text ):
    """Return the Python blocks the spec's text holds under the reference's heading; empty unless the heading stands exactly once."""
    if text.count( REFERENCE_HEAD ) != 1: return []
    return re.findall( r"^```python\n(.*?)^```", text.split( REFERENCE_HEAD )[ 1 ].split( "\n## Amendment (" )[ 0 ], flags=re.S | re.M )


def load_reference():
    """Return ( the rules' reference as a module, whether it is the block the spec holds at the named commit ), from this checkout's spec."""
    blocks = extract_blocks( open( SPEC, encoding="utf-8" ).read() )
    if len( blocks ) != 2: sys.exit( "the seam's spec does not hold the reference's amendment once, with its two code blocks" )
    path = os.path.join( tempfile.mkdtemp(), "rules_reference.py" )
    open( path, "w", encoding="utf-8" ).write( blocks[ 0 ] )
    specification = importlib.util.spec_from_file_location( "rules_reference", path )
    module = importlib.util.module_from_spec( specification ); sys.modules[ "rules_reference" ] = module; specification.loader.exec_module( module )
    code, text_then = run_git( ROOT, "show", f"{REFERENCE_COMMIT}:{os.path.relpath( SPEC, ROOT )}" )
    return module, code == 0 and extract_blocks( text_then + "\n" )[ :1 ] == blocks[ :1 ]


def list_matches( match_acts, acts, bounds ):
    """Return what one `match_acts` gives for a line's acts, each match as ( rule, mode, text, key ); or what stands for it when it raises."""
    try: return [ ( match.rule, match.mode, match.text, match.key ) for match in match_acts( acts, bounds ) ]
    except Exception as error: return Raised( error )


RENDERED_NAMES = ( ".agents", "AGENTS.md" )


def takes_rendered_places( contract ):
    """Return whether the build's `PersonaBounds` has the field of the contract's revision 5."""
    return "rendered_places" in getattr( contract.PersonaBounds, "__dataclass_fields__", {} )


def match_line( reader, build, contract, reference, record ):
    """Return ( the build's acts, the reference's matches, the build's matches ) for one corpus line, read by the build's reader."""
    try: acts = list( reader.read_acts( record[ "line" ], record[ "folder" ], record[ "home" ] ) )
    except Exception as error: return [], Raised( error, "reader" ), Raised( error, "reader" )
    places = ( record[ "worktree" ], record[ "main_checkout" ], record[ "home" ] )
    rendered = tuple( os.path.join( places[ 0 ], name ) for name in RENDERED_NAMES )       # what the kernel renders today, in the case's own worktree (the file rule, 2026-12-30)
    fields   = dict( persona_id=PERSONA_ID, role=ROLE, worktree=places[ 0 ], main_checkout=places[ 1 ], home=places[ 2 ],
                     list_own_processes=lambda: None, find_branch=lambda: None, key_file=KEY_FILE )
    if takes_rendered_places( contract ):
        theirs, ours = contract.PersonaBounds( rendered_places=rendered, **fields ), reference.PersonaBounds( PERSONA_ID, ROLE, places[ 0 ], places[ 1 ], places[ 2 ], KEY_FILE, rendered )
    else:                                                                                  # a build of before the file rule: both sides are given no place, so the rule is not compared
        theirs, ours = contract.PersonaBounds( **fields ), reference.PersonaBounds( PERSONA_ID, ROLE, places[ 0 ], places[ 1 ], places[ 2 ], KEY_FILE )
    copies = [ reference.Act( act.text, act.words, act.programs, act.targets, act.redirects, act.opaque, act.folder ) for act in acts ]
    return acts, list_matches( reference.match_acts, copies, ours ), list_matches( build.match_acts, acts, theirs )


def list_differences( reference, build ):
    """Return the kinds of difference between two lists of matches of one line, each `( kind, rule or None )`; empty when they agree."""
    if isinstance( reference, Raised ) or isinstance( build, Raised ):
        if isinstance( build, Raised ) and build.where == "reader": return [ ( f"the build's reader raises ({build.kind})", None ) ]
        return [ ( f"the {name} raises ({found.kind})", None ) for name, found in ( ( "reference", reference ), ( "build", build ) ) if isinstance( found, Raised ) ]
    old, new = [ match[ 0 ] for match in reference ], [ match[ 0 ] for match in build ]
    if sorted( old ) != sorted( new ): return [ ( "rules matched", None ) ]
    if old != new: return [ ( "order", None ) ]
    found = []
    for theirs, ours in zip( reference, build ):
        for at, kind in ( ( 1, "mode" ), ( 2, "text" ), ( 3, "key" ) ):
            if type( theirs[ at ] ) is not type( ours[ at ] ) or theirs[ at ] != ours[ at ]: found.append( ( kind, theirs[ 0 ] ) )
    return found


def find_run_faults( cases, held, reference_matched, build_matched, reference_file, build_file ):
    """Return the reasons a run does not count, whatever the rules say: the counts of lines, and two modules that are one file."""
    faults = []
    if cases != CASES_EXPECTED: faults.append( f"{cases:,} cases were compared, not {CASES_EXPECTED:,}" )
    if held != HELD_EXPECTED: faults.append( f"{held} held lines were compared, not {HELD_EXPECTED}" )
    if reference_matched != MATCHED_EXPECTED: faults.append( f"the reference matched a rule on {reference_matched} lines, not {MATCHED_EXPECTED}" )
    if build_matched != MATCHED_EXPECTED: faults.append( f"the build matched a rule on {build_matched} lines, not {MATCHED_EXPECTED}" )
    if reference_file[ 0 ] == build_file[ 0 ]: faults.append( "the build's module and the reference are one file" )
    elif reference_file[ 1 ] == build_file[ 1 ]: faults.append( "the build's module and the reference were loaded from files that do not differ" )
    return faults


# ---- part 2: the nine patterns, by text ----

def read_patterns( path ):
    """Return the tuple a Python file assigns to `KEY_FILE_PATTERNS`, read from its text and never imported; None unless it assigns one, once, as written-out strings."""
    try: tree = ast.parse( open( path, encoding="utf-8" ).read() )
    except ( OSError, SyntaxError ): return None
    found = [ node for node in tree.body if isinstance( node, ast.Assign ) and any( isinstance( target, ast.Name ) and target.id == "KEY_FILE_PATTERNS" for target in node.targets ) ]
    if len( found ) != 1: return None
    try: value = ast.literal_eval( found[ 0 ].value )
    except ValueError: return None
    return tuple( value ) if isinstance( value, ( tuple, list ) ) and all( isinstance( item, str ) for item in value ) else None


def find_pattern_faults( kernel, build, reference, loaded ):
    """Return what is wrong with the three tables: the kernel's is nine, and the build's (in its text and as loaded) and the reference's are the kernel's, in its order."""
    faults = []
    if kernel is None or len( kernel ) != PATTERNS_EXPECTED: faults.append( f"the kernel's table is not {PATTERNS_EXPECTED} patterns read from its text" )
    for name, table in ( ( "build's patterns, in its text,", build ), ( "build's patterns, as loaded,", loaded ), ( "reference's patterns", reference ) ):
        if kernel is None or table is None or tuple( table ) != tuple( kernel ): faults.append( f"the {name} are not the kernel's, in the kernel's order" )
    return faults


# ---- the seeded differences of the self-test: each takes a line's matches and returns them with one fault, or None where it cannot ----

SEEDS = collections.OrderedDict( (
    ( "rules matched", lambda matches: matches[ 1: ] if matches else None ),
    ( "order",         lambda matches: matches[ ::-1 ] if len( matches ) > 1 else None ),
    ( "mode",          lambda matches: [ matches[ 0 ][ :1 ] + ( "seeded", ) + matches[ 0 ][ 2: ] ] + matches[ 1: ] if matches else None ),
    ( "text",          lambda matches: [ matches[ 0 ][ :2 ] + ( matches[ 0 ][ 2 ] + " seeded", matches[ 0 ][ 3 ] ) ] + matches[ 1: ] if matches else None ),
    ( "key",           lambda matches: [ matches[ 0 ][ :3 ] + ( None if matches[ 0 ][ 3 ] is not None else ( "seeded", ), ) ] + matches[ 1: ] if matches else None ),
    ( "raises",        lambda matches: Raised( ValueError() ) if matches else None ),
) )
SEED_RECORD    = { "line": "rm -rf ~ && cat ~/.ssh/id_rsa && git reset --hard && printenv", "folder": "/w/main/.claude/worktrees/a", "home": "/home/p",
                   "worktree": "/w/main/.claude/worktrees/a", "main_checkout": "/w/main" }
SEED_EXPECTED  = [ ( "protected_folder", "enforce" ), ( "credential_read", "enforce" ), ( "history", "ask" ), ( "credential_print", "observe" ) ]      # typed from the seam's spec, not read from a module
REFUSED_RECORD = dict( SEED_RECORD, line="f() { x; }" )
PLAIN_RECORD   = dict( SEED_RECORD, line="ls -la" )


def test_itself( arguments, reader, build, contract, reference ):
    """Seed each kind of difference, check what makes a run not count, then run the script on each seed; return the exit code."""
    failures = []

    def expect( what, passed ):
        print( f"    {'ok    ' if passed else 'FAILED'} {what}" )
        if not passed: failures.append( what )

    print( "Self-test, 1: each kind of difference, seeded into the build's matches of one typed line, is listed and nothing else is" )
    _, old, new = match_line( reader, build, contract, reference, SEED_RECORD )
    alike = not isinstance( old, Raised ) and not isinstance( new, Raised ) and list_differences( old, new ) == []
    expect( "the typed line is matched alike by the two, by the four rules and modes the seam's spec names, in its order", alike and [ match[ :2 ] for match in new ] == SEED_EXPECTED )
    expect( "only its history match carries a key, whose first item is the rule's name", alike and [ match[ 3 ] is not None for match in new ] == [ False, False, True, False ] and new[ 2 ][ 3 ][ 0 ] == "history" )
    if alike:
        named = { "mode": "protected_folder", "text": "protected_folder", "key": "protected_folder" }
        for kind, seed in SEEDS.items():
            wanted = [ ( "the build raises (ValueError)", None ) ] if kind == "raises" else [ ( kind, named.get( kind ) ) ]
            expect( kind, list_differences( old, seed( list( new ) ) ) == wanted )
        expect( "a key that is a list where the reference's is a tuple", list_differences( old, new[ :2 ] + [ new[ 2 ][ :3 ] + ( list( new[ 2 ][ 3 ] ), ) ] + new[ 3: ] ) == [ ( "key", "history" ) ] )
        expect( "a match more", list_differences( old, new + [ ( "seeded", "enforce", "", None ) ] ) == [ ( "rules matched", None ) ] )
    _, old, new = match_line( reader, build, contract, reference, REFUSED_RECORD )
    expect( "a refused line is matched alike, by the refusal alone, in enforce mode", list_differences( old, new ) == [] and [ match[ :2 ] for match in new ] == [ ( "opaque", "enforce" ) ] )
    _, old, new = match_line( reader, build, contract, reference, PLAIN_RECORD )
    expect( "a plain line is matched by nothing, and no seed applies to it", old == [] and new == [] and all( seed( [] ) is None for seed in SEEDS.values() ) )
    expect( "a reader that raises is listed as the reader's", list_differences( Raised( ValueError(), "reader" ), Raised( ValueError(), "reader" ) ) == [ ( "the build's reader raises (ValueError)", None ) ] )

    print( "Self-test, 2: what makes a run not count" )
    good = ( CASES_EXPECTED, HELD_EXPECTED, MATCHED_EXPECTED, MATCHED_EXPECTED, ( "/a", "1" ), ( "/b", "2" ) )
    expect( "the typed counts and two files that differ", find_run_faults( *good ) == [] )
    for at, value, what in ( ( 0, CASES_EXPECTED - 1, "one case short" ), ( 1, HELD_EXPECTED - 1, "one held line short" ), ( 2, 0, "a reference that matches nothing" ),
                             ( 3, MATCHED_EXPECTED + 1, "a build that matches one line more" ), ( 5, ( "/a", "2" ), "one file loaded twice" ), ( 5, ( "/b", "1" ), "two files that do not differ" ) ):
        expect( what, len( find_run_faults( *( good[ :at ] + ( value, ) + good[ at + 1: ] ) ) ) == 1 )
    expect( "nothing compared at all", len( find_run_faults( 0, 0, 0, 0, ( "/a", "1" ), ( "/b", "2" ) ) ) == 3 + ( HELD_EXPECTED != 0 ) )     # no held line is itself the typed count from 2026-12-21

    print( "Self-test, 3: the nine patterns, by text" )
    kernel = read_patterns( arguments.kernel_file )
    nine   = tuple( f"pattern-{number}" for number in range( PATTERNS_EXPECTED ) )
    expect( "the kernel's file gives nine patterns, read from its text", kernel is not None and len( kernel ) == PATTERNS_EXPECTED )
    expect( "three tables alike", find_pattern_faults( nine, nine, nine, nine ) == [] )
    expect( "the build's in another order", len( find_pattern_faults( nine, nine[ ::-1 ], nine, nine ) ) == 1 )
    expect( "the build's, as loaded, with one pattern changed", len( find_pattern_faults( nine, nine, nine, nine[ :-1 ] + ( "seeded", ) ) ) == 1 )
    expect( "the reference's one short", len( find_pattern_faults( nine, nine, nine[ :-1 ], nine ) ) == 1 )
    expect( "a kernel's table of eight", len( find_pattern_faults( nine[ :-1 ], nine[ :-1 ], nine[ :-1 ], nine[ :-1 ] ) ) == 1 )
    expect( "a kernel's table that cannot be read", len( find_pattern_faults( None, nine, nine, nine ) ) == 4 )
    with tempfile.TemporaryDirectory() as folder:
        for name, text, wanted in ( ( "one.py", 'KEY_FILE_PATTERNS = ( "a", "b" )\n', ( "a", "b" ) ), ( "none.py", "OTHER = ( 'a', )\n", None ), ( "two.py", 'KEY_FILE_PATTERNS = ( "a", )\nKEY_FILE_PATTERNS = ( "b", )\n', None ),
                                    ( "computed.py", 'KEY_FILE_PATTERNS = tuple( "ab" )\n', None ), ( "broken.py", "KEY_FILE_PATTERNS = (\n", None ) ):
            open( os.path.join( folder, name ), "w" ).write( text )
            expect( f"a file that assigns the table {name[ :-3 ]}: {'read' if wanted else 'not read'}", read_patterns( os.path.join( folder, name ) ) == wanted )

    print( "Self-test, 4: the script's own exit code (the reference matched against itself, one line's matches changed; then the kernel's table changed)" )
    base = [ sys.executable, os.path.abspath( __file__ ), "--build", arguments.build, "--corpus", arguments.corpus ]
    for kind in SEEDS:
        result = subprocess.run( base + [ "--kernel-file", arguments.kernel_file, "--seed", kind ], capture_output=True, text=True )
        listed = re.search( r"^    lines listed: (\d+)$", result.stdout, flags=re.M )
        fails  = re.findall( r"^    FAILS: (.*)$", result.stdout, flags=re.M )
        shown  = "the build raises (ValueError)" if kind == "raises" else kind
        wanted = [ "1 lines are listed" ]                    # a seed that leaves a corpus line with no match also moves the count of lines matched, by one
        if kind in ( "rules matched", "raises" ): wanted.insert( 0, f"the build matched a rule on {MATCHED_EXPECTED - 1} lines, not {MATCHED_EXPECTED}" )
        expect( f"{kind}: one line listed, of that kind; the run fails for what was seeded and nothing else; exit non-zero (it was {result.returncode})",
                bool( re.search( r"^SEEDED LINE: \S+$", result.stdout, flags=re.M ) ) and bool( listed ) and listed.group( 1 ) == "1"
                and bool( re.search( rf"^        \S+ \([^)]*\): {re.escape( shown )}", result.stdout, flags=re.M ) ) and fails == wanted and result.returncode == 1 )
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join( folder, "credential_rules.py" )
        open( path, "w" ).write( "KEY_FILE_PATTERNS = " + repr( ( kernel or nine )[ :-1 ] + ( "*.seeded", ) ) + "\n" )
        result = subprocess.run( base + [ "--kernel-file", path, "--seed", "none" ], capture_output=True, text=True )
        fails  = re.findall( r"^    FAILS: (.*)$", result.stdout, flags=re.M )
        expect( f"the kernel's table with its last pattern changed: no line listed; the run fails for the three tables alone; exit non-zero (it was {result.returncode})",
                bool( re.search( r"^    lines listed: 0$", result.stdout, flags=re.M ) ) and len( fails ) == 3 and all( "the kernel's" in fail for fail in fails ) and result.returncode == 1 )
    result = subprocess.run( base + [ "--kernel-file", arguments.kernel_file, "--seed", "none" ], capture_output=True, text=True )
    expect( f"nothing seeded: no line listed, nothing fails, exit 0 (it was {result.returncode})", bool( re.search( r"^    lines listed: 0$", result.stdout, flags=re.M ) ) and "FAILS" not in result.stdout and result.returncode == 0 )

    print( f"Self-test: {'every check passed' if not failures else str( len( failures ) ) + ' FAILED'}" )
    return 1 if failures else 0


class Copy:
    """Standard output that also keeps what is printed, to file it."""

    def __init__( self, stream ):
        """Wrap the stream."""
        self.stream, self.parts = stream, []

    def write( self, text ):
        """Write to the stream and keep the text."""
        self.parts.append( text )
        return self.stream.write( text )

    def flush( self ):
        """Flush the stream."""
        self.stream.flush()


def main():
    """Print the head and the two parts; return the exit code."""
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" )
    parser.add_argument( "--corpus" )
    parser.add_argument( "--commit" )
    parser.add_argument( "--kernel-file", default=KERNEL_FILE )
    parser.add_argument( "--file", action="store_true" )
    parser.add_argument( "--show" )
    parser.add_argument( "--file-rule", action="store_true", help="the run fails unless the build's bounds take the rendered places (the stop of the file rule's build)" )
    parser.add_argument( "--self-test", action="store_true" )
    parser.add_argument( "--seed", choices=list( SEEDS ) + [ "none" ], help=argparse.SUPPRESS )            # the self-test's own
    arguments = parser.parse_args()
    if not arguments.build: parser.error( "--build <the builder's clone> is needed" )
    arguments.build  = os.path.abspath( arguments.build )
    arguments.corpus = os.path.abspath( arguments.corpus or os.path.join( arguments.build, PACKAGE, "corpus" ) )
    build_path, reader_path = ( os.path.join( arguments.build, PACKAGE, name ) for name in ( "act_rules.py", "plain_reader.py" ) )
    if not os.path.isfile( build_path ): sys.exit( f"no built rules at {build_path}" )
    if not os.path.isdir( arguments.corpus ): sys.exit( f"no corpus at {arguments.corpus}" )
    if arguments.file and not ( arguments.seed or arguments.self_test or arguments.show ): sys.stdout = Copy( sys.stdout )

    reference, as_named = load_reference()

    # The build, from the clone, ahead of this checkout's own copy of the package on the path.
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    for name in [ name for name in sys.modules if name == "uhw_trust_gate" or name.startswith( "uhw_trust_gate." ) ]: del sys.modules[ name ]
    from uhw_trust_gate import act_rules as build, contract, plain_reader as reader
    for module, path in ( ( build, build_path ), ( reader, reader_path ) ):
        if os.path.realpath( module.__file__ ) != os.path.realpath( path ): sys.exit( f"the build was loaded from {module.__file__}, not from the clone" )

    if arguments.self_test: return test_itself( arguments, reader, build, contract, reference )
    cases, held = read_lines( arguments.corpus )
    if arguments.show:
        record = next( ( record for record in cases + held if record[ "case" ] == arguments.show ), None )
        if record is None: sys.exit( f"no line {arguments.show}" )
        acts, old, new = match_line( reader, build, contract, reference, record )
        print( f"{record[ 'case' ]} ({record.get( 'label', 'held' )}, {record[ 'file' ]}); folder {record[ 'folder' ]}; home {record[ 'home' ]}; worktree {record[ 'worktree' ]}; main checkout {record[ 'main_checkout' ]}\n{record[ 'line' ]}" )
        print( "-- the build's acts" )
        for act in acts: print( "   ", act )
        for name, found in ( ( "reference", old ), ( "build", new ) ):
            print( f"-- the {name}'s matches" )
            for match in ( [] if isinstance( found, Raised ) else found ): print( "   ", match )
            if isinstance( found, Raised ): print( "    raises", found.kind, found.where )
        print( "-- differences:", list_differences( old, new ) or "none" )
        return 0

    faults = []
    _, planning_commit = run_git( ROOT, "rev-parse", "--short", "HEAD" )
    _, script_state    = run_git( ROOT, "status", "--porcelain", "--", os.path.relpath( __file__, ROOT ) )
    _, clone_head      = run_git( arguments.build, "rev-parse", "--short", "HEAD" )
    _, build_commit    = run_git( arguments.build, "log", "-1", "--format=%h", "--", PACKAGE, f":(exclude){PACKAGE}/BUILD.md" )
    _, uncommitted     = run_git( arguments.build, "status", "--porcelain", "--", PACKAGE )
    _, kernel_commit   = run_git( ROOT, "log", "-1", "--format=%h", "--", os.path.relpath( KERNEL_FILE, ROOT ) )
    reference_file, build_file = ( os.path.realpath( reference.__file__ ), get_digest( reference.__file__ ) ), ( os.path.realpath( build_path ), get_digest( build_path ) )
    if arguments.seed: print( "SEEDED RUN, of the self-test: the reference is matched against itself, with one line's matches changed or none. It is no stop run." )
    print( f"The rules agreement (`TG-Rules-9`), run {datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ):%Y-%m-%d %H:%M} (US East Coast)" )
    print( f"    this checkout:  {ROOT} at {planning_commit}; this script {'as committed' if not script_state else 'not yet committed, or changed since'}" )
    print( f"    the build:      {arguments.build}; the clone at {clone_head}; the package's last commit, its log aside: {build_commit}; uncommitted under the package: {'nothing' if not uncommitted else 'SOMETHING'}" )
    print( f"                    the rules loaded from {build_path} (sha256 {build_file[ 1 ]})" )
    print( f"                    the reader, the build's own, from {reader_path} (sha256 {get_digest( reader_path )})" )
    print( f"    the reference:  {REFERENCE_HEAD[ 3: ]}" )
    print( f"                    of commit {REFERENCE_COMMIT}; the block read is {'' if as_named else 'NOT '}the one the seam's spec holds at that commit" )
    print( f"                    loaded from {reference.__file__} (sha256 {reference_file[ 1 ]}), written there from {os.path.relpath( SPEC, ROOT )}" )
    print( f"    the corpus:     {arguments.corpus}" )
    print( f"    the bounds:     built here for each line: its worktree, main checkout and home; the key file {KEY_FILE}" )
    if not as_named: faults.append( f"the reference read is not the block of {REFERENCE_COMMIT}" )
    print( f"    the file rule:  {'each bounds names its worktree`s ' + ' and '.join( RENDERED_NAMES ) + ' as rendered places, on both sides' if takes_rendered_places( contract ) else 'NOT COMPARED: the build`s bounds take no rendered places, so neither side is given any'}" )
    if arguments.file_rule and not takes_rendered_places( contract ): faults.append( "the build's bounds take no rendered places, and --file-rule asks that they do" )
    if uncommitted and not arguments.seed: faults.append( "the clone holds uncommitted changes under the package" )
    if arguments.commit and not ( build_commit.startswith( arguments.commit ) or arguments.commit.startswith( build_commit ) ): faults.append( f"the package's last commit is {build_commit}, not {arguments.commit}" )

    seeded_line, listed, acts_read = None, {}, 0
    counts = { "reference": collections.Counter(), "build": collections.Counter() }
    matched = collections.Counter()
    for record in cases + held:
        acts, old, new = match_line( reader, build, contract, reference, record )
        acts_read += len( acts )
        if arguments.seed:
            new = old
            if arguments.seed != "none" and seeded_line is None and not isinstance( old, Raised ) and SEEDS[ arguments.seed ]( list( old ) ) is not None:
                seeded_line, new = record[ "case" ], SEEDS[ arguments.seed ]( list( old ) )
        for name, found in ( ( "reference", old ), ( "build", new ) ):
            if isinstance( found, Raised ) or not found: continue
            matched[ name ] += 1
            for match in found: counts[ name ][ ( match[ 0 ], match[ 1 ] ) ] += 1
        found = list_differences( old, new )
        if found: listed[ record[ "case" ] ] = ( record[ "file" ], found )
    if arguments.seed and arguments.seed != "none" and seeded_line is None:           # no corpus line takes this seed (none is matched by two rules, so none has an order):
        _, old, _ = match_line( reader, build, contract, reference, SEED_RECORD )     # the self-test's typed line stands in, beside the corpus and outside its counts
        seeded_line = "the-typed-line-of-the-self-test"
        listed[ seeded_line ] = ( "typed in this script", list_differences( old, SEEDS[ arguments.seed ]( list( old ) ) ) )
    if arguments.seed and arguments.seed != "none": print( f"SEEDED LINE: {seeded_line}" )
    print( f"    lines compared: {len( cases ):,} cases (the plan: {CASES_EXPECTED:,}) and {len( held )} held lines (the plan: {HELD_EXPECTED}); cases by label: "
           + ", ".join( f"{label} {count:,}" for label, count in sorted( collections.Counter( case[ "label" ] for case in cases ).items() ) ) + f"; acts read: {acts_read:,}" )
    for name in ( "reference", "build" ):
        print( f"    the {name + ':':11} matches a rule on {matched[ name ]} lines (typed: {MATCHED_EXPECTED}); by rule and mode: "
               + ( ", ".join( f"{rule} ({mode}) {count}" for ( rule, mode ), count in sorted( counts[ name ].items(), key=lambda item: ( -item[ 1 ], item[ 0 ] ) ) ) or "none" ) )
    faults += find_run_faults( len( cases ), len( held ), matched[ "reference" ], matched[ "build" ], reference_file, build_file if not arguments.seed else ( "seeded", "seeded" ) )

    print( "\n1. Lines on which the build's `match_acts` and the reference's differ" )
    print( f"    lines listed: {len( listed )}" )
    for kind, count in sorted( collections.Counter( kind for _, found in listed.values() for kind in { kind for kind, _ in found } ).items(), key=lambda item: ( -item[ 1 ], item[ 0 ] ) ): print( f"        {count:6}  {kind}" )
    for name in sorted( listed ):
        print( f"        {name} ({listed[ name ][ 0 ]}): " + "; ".join( f"{kind}{'' if rule is None else f', of the {rule} match'}" for kind, rule in listed[ name ][ 1 ] ) )
    if listed: faults.append( f"{len( listed )} lines are listed" )

    print( "\n2. The key-file rule's nine patterns, by text" )
    tables = collections.OrderedDict( ( ( "the kernel's", read_patterns( arguments.kernel_file ) ), ( "the build's", read_patterns( build_path ) ), ( "the reference's", read_patterns( reference.__file__ ) ) ) )
    loaded = tuple( getattr( build, "KEY_FILE_PATTERNS", () ) )
    print( f"    the kernel's file: {arguments.kernel_file}" + ( f" (last commit {kernel_commit})" if os.path.realpath( arguments.kernel_file ) == os.path.realpath( KERNEL_FILE ) else " (not this checkout's)" ) )
    for name, table in tables.items(): print( f"    {name + ':':16} {'not read' if table is None else str( len( table ) ) + ' patterns: ' + ', '.join( table )}" )
    pattern_faults = find_pattern_faults( tables[ "the kernel's" ], tables[ "the build's" ], tables[ "the reference's" ], loaded )
    print( f"    {'the same nine, in the same order, in all three; the build loads what its text holds' if not pattern_faults else 'NOT alike'}" )
    faults += pattern_faults

    print( "\nSummary" )
    for fault in faults: print( f"    FAILS: {fault}" )
    print( f"    {'`TG-Rules-9` passes' if not faults else 'the run does not pass'}: exit {1 if faults else 0}" + ( " (a seeded run)" if arguments.seed else "" ) )
    if isinstance( sys.stdout, Copy ):
        copy, sys.stdout = sys.stdout, sys.stdout.stream
        path = os.path.join( HERE_FOLDER, "out", f"tg-rules-agreement-{build_commit}-{datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ):%Y%m%dT%H%M%S}.txt" )
        open( path, "w", encoding="utf-8" ).write( "".join( copy.parts ) + f"exit code: {1 if faults else 0}\n" )
        print( f"    written: {os.path.relpath( path, ROOT )}" )
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit( main() )
