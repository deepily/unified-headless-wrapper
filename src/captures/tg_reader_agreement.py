#!/usr/bin/env python3
"""
tg_reader_agreement.py: the built plain reader against planning's plain reference, on every corpus line (trust-gate row 25).

Zero tokens. It reads the builder's clone and writes nothing there. It proves `TG-Plain-3`, row P7 of the plan
`src/rnd/v0.0.1/trust-gate/plans/2026.12.15-plan-stage-1-the-plain-reader.md`, and runs planning's two checks of its row P8.
It prints counts, case names and kinds of difference; a command line is printed only by `--show`.

The readers need the parser's two libraries, so it runs under the trust-gate builder's interpreter, from this checkout's root:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_reader_agreement.py --build $B --file

    --build <clone>       the builder's clone; the build is `src/uhw_trust_gate/plain_reader.py` there, as the files stand
    --corpus <folder>     another corpus folder; without it, the clone's `src/uhw_trust_gate/corpus`
    --commit <sha>        the commit the builder named; the run fails unless the package's last commit is that one
    --settlements <file>  another settlements file; without it, `<corpus>/agreement/settlements.jsonl`
    --gate-python <path>  the interpreter part 2 runs the kernel's gate under (it needs pytest and the kernel's libraries, which
                          the builder's interpreter does not hold); without it, the kernel builder's, read only
    --no-gate             leave part 2 out (it takes a few minutes)
    --file                also write what is printed under `src/captures/out/`, the build's commit in the file's name
    --all-names           print every case name of part 2's groups; without it or `--file`, the first twelve of each and a count
    --show <case>         print one case's line and both readings, and stop
    --self-test           seed one difference of each kind and check that it is listed; then run this script four times on one
                          seeded difference and check its exit code: no settlement and `build` non-zero, `reference` and `label` zero

Parts:
    head  this checkout's commit; the build's commit and file; the reference's heading, commit and file; the cases compared
    1.    each case on which the two readers differ: in whether the line is refused, in the reason, in an act's words,
          program, targets, redirects or folder, or in the number of acts. Acts are matched by position. Each is judged by
          the settlements file: `case`, `fault` (`build`, `reference` or `label`), `commit`, `note`
    2.    the kernel's whole gate, act by act, over the cases labelled good, and the rule half over the same cases. What it
          lists goes under "Owed to planning", by case and rule; it is reported, never judged
    3.    the kept code: the six files against `1a4fe5f` in the clone, and the full reference's 61 tests, run from the spec

The exit code is 0 only when all of these hold: 11,562 cases were compared; the two readers were loaded from files that
differ; the reference is the one the plan's reader row names; the clone has no uncommitted change under the package (and
its commit is `--commit`'s, when given); every listed difference has a settlement that says `reference` or `label`; and
part 3's two checks pass. Part 2 never changes it.
"""
import argparse
import collections
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zoneinfo

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
ROOT        = os.path.dirname( os.path.dirname( HERE_FOLDER ) )

CASES_EXPECTED    = 11562                     # 2027-01-01 (trust-gate row 129): six new written cases of two leading slashes; 11,556 until then: the plan of 2026-12-30 (the file rule): twelve new written cases; 11,544 until then: the plan of 2026-12-21 (the hold and the three forms): seven new written cases (trust-gate row 113);
                                              # 11,537 at the stop of the bare redirection (the plan of 2026-12-18: nine new written cases, and the one held line a good case);
                                              # 11,527 at the box's stop (its plan, rows B6 and B9: the 139 lines once held for the box are cases; 11,388 at the rules' stop,
                                              # 11,386 at the plain reader's): the run counts only at this number
REFERENCE_COMMIT  = "936fbf4"                 # the amendment of 2027-01-01, a path with two leading slashes (trust-gate row 129); `4372801` until then: the commit that holds the reference the build copies: the amendment "a redirection that no act carried"
                                              # (trust-gate rows 105 and 113; `dc051dc` and "a line that is only a redirection" at the stop of the bare redirection;
                                              # trust-gate rows 98 and 106; `73ab111` and "a script that is a process substitution" at the rules' stop and the box's,
                                              # trust-gate rows 62 and 68; `b8b4dc9` and "a file read hidden inside a substitution" at the plain reader's stop)
KEPT_COMMIT       = "1a4fe5f"                 # the plan, row P8
KEPT_FILES        = ( "reader_tables.py", "prefix_grammar.py", "path_grammar.py",
                      "tests/test_reader_tables.py", "tests/test_prefix_grammar.py", "tests/test_path_grammar.py" )
FULL_TESTS        = 61                        # the plan, row P8: the full reference's tests
FAULTS            = ( "build", "reference", "label" )
SETTLED_FAULTS    = ( "reference", "label" )
SETTLEMENT_FIELDS = { "case", "fault", "commit", "note" }
GATE_PYTHON       = "/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python"
PACKAGE           = os.path.join( "src", "uhw_trust_gate" )
JUDGED_FIELDS     = ( ( "words", "words" ), ( "programs", "program" ), ( "targets", "targets" ), ( "redirects", "redirects" ), ( "folder", "folder" ) )


class Raised:
    """What stands for a reading when the reader raised on the line."""

    def __init__( self, error ):
        """Keep the error's kind."""
        self.kind = type( error ).__name__


def run_git( folder, *words ):
    """Return ( exit code, output ) of one read-only git command in a folder."""
    result = subprocess.run( ( "git", "-C", folder ) + words, capture_output=True, text=True )
    return result.returncode, result.stdout.strip()


def get_digest( path ):
    """Return the first twelve characters of a file's SHA-256."""
    return hashlib.sha256( open( path, "rb" ).read() ).hexdigest()[ :12 ]


def read_cases( corpus ):
    """Return the corpus's cases, from `*.jsonl` of the folder only, each with the file it stands in."""
    cases = []
    for path in sorted( glob.glob( os.path.join( corpus, "*.jsonl" ) ) ):
        for raw in open( path, encoding="utf-8" ):
            case = json.loads( raw ); case[ "file" ] = os.path.basename( path ); cases.append( case )
    return cases


def read_line( module, case ):
    """Return a reader's acts for one case, or what stands for them when it raises."""
    try: return list( module.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ) )
    except Exception as error: return Raised( error )


def list_differences( reference, build ):
    """Return the kinds of difference between two readings of one line, each `( kind, act's position or None )`; empty when they agree."""
    if isinstance( reference, Raised ) or isinstance( build, Raised ):
        return [ ( f"the {name} raises ({reading.kind})", None ) for name, reading in ( ( "reference", reference ), ( "build", build ) ) if isinstance( reading, Raised ) ]
    if len( reference ) != len( build ): return [ ( "different number of acts", None ) ]
    found = []
    for at, ( old, new ) in enumerate( zip( reference, build ) ):
        if bool( old.opaque ) != bool( new.opaque ): found.append( ( "refused or not", at ) ); continue
        if old.opaque != new.opaque: found.append( ( "reason", at ) )
        for field, name in JUDGED_FIELDS:
            if field == "words" and old.opaque: continue            # the plan, row P2 (2): no comparison reads a refused line's words
            same = old.folder == new.folder if field == "folder" else tuple( getattr( old, field ) or () ) == tuple( getattr( new, field ) or () )
            if not same: found.append( ( name, at ) )
    return found


def list_text_differences( reference, build ):
    """Return the positions at which two readings of equal length differ in an act's text, which the plan's list does not hold."""
    if isinstance( reference, Raised ) or isinstance( build, Raised ) or len( reference ) != len( build ): return []
    return [ at for at, ( old, new ) in enumerate( zip( reference, build ) ) if old.text != new.text ]


def read_settlements( path ):
    """Return ( settlements by case, the faults of the file's own form ); a file that is absent holds none."""
    records, faults = {}, []
    if not os.path.isfile( path ): return records, faults
    for number, raw in enumerate( open( path, encoding="utf-8" ), 1 ):
        if not raw.strip(): continue
        try: record = json.loads( raw )
        except ValueError: faults.append( f"line {number}: not a record" ); continue
        if not isinstance( record, dict ) or set( record ) != SETTLEMENT_FIELDS: faults.append( f"line {number}: its fields are not case, fault, commit, note" ); continue
        if record[ "fault" ] not in FAULTS: faults.append( f"line {number}: fault {record[ 'fault' ]!r} is none of {', '.join( FAULTS )}" ); continue
        if record[ "case" ] in records: faults.append( f"line {number}: a second record for {record[ 'case' ]}" ); continue
        records[ record[ "case" ] ] = record
    return records, faults


def judge_differences( listed, settlements ):
    """Return ( cases with no settlement, cases settled as the build's fault, cases settled as the reference's or the label's )."""
    unsettled = sorted( case for case in listed if case not in settlements )
    builds    = sorted( case for case in listed if case in settlements and settlements[ case ][ "fault" ] not in SETTLED_FAULTS )
    settled   = sorted( case for case in listed if case in settlements and settlements[ case ][ "fault" ] in SETTLED_FAULTS )
    return unsettled, builds, settled


def find_run_faults( compared, reference_digest, build_digest ):
    """Return the reasons a run does not count, whatever the readers say: the count of cases, and two readers that are one file."""
    faults = []
    if compared != CASES_EXPECTED: faults.append( f"{compared} cases were compared, not {CASES_EXPECTED:,}" )
    if reference_digest == build_digest: faults.append( "the two readers were loaded from files that do not differ" )
    return faults


# ---- the seeded differences of the self-test: each takes the build's acts for a line and returns them with one fault ----

def replace_act( acts, **changes ):
    """Return the acts with the first one's fields changed."""
    first = acts[ 0 ]
    values = { name: getattr( first, name ) for name in ( "text", "words", "programs", "targets", "redirects", "opaque", "folder" ) }
    values.update( changes )
    return [ type( first )( **values ) ] + list( acts[ 1: ] )


SEEDS = collections.OrderedDict( (
    ( "refused or not",           lambda acts: replace_act( acts, opaque="a function definition", words=(), programs=() ) ),
    ( "words",                    lambda acts: replace_act( acts, words=tuple( acts[ 0 ].words ) + ( "seeded", ) ) ),
    ( "program",                  lambda acts: replace_act( acts, programs=( "seeded", ) ) ),
    ( "targets",                  lambda acts: replace_act( acts, targets=tuple( acts[ 0 ].targets ) + ( "/seeded", ) ) ),
    ( "redirects",                lambda acts: replace_act( acts, redirects=tuple( acts[ 0 ].redirects ) + ( ( "write", "/seeded" ), ) ) ),
    ( "folder",                   lambda acts: replace_act( acts, folder="/seeded" ) ),
    ( "different number of acts", lambda acts: list( acts ) + [ acts[ 0 ] ] ),
) )
SEED_LINE    = "cd /tmp && cat < a.txt > b.txt notes.md"          # read by both readers: two acts, with words, targets and redirects
REFUSED_LINE = "f() { x; }"                                       # refused by both, for the seeded reason


def test_itself( arguments, reference, build ):
    """Seed each kind of difference, then run the script on one seeded difference under each settlement; return the exit code."""
    failures = []

    def expect( what, passed ):
        print( f"    {'ok    ' if passed else 'FAILED'} {what}" )
        if not passed: failures.append( what )

    print( "Self-test, 1: each kind of difference, seeded into the build's reading of one typed line, is listed and nothing else is" )
    old, new = reference.read_acts( SEED_LINE, "/w", "/home/p" ), build.read_acts( SEED_LINE, "/w", "/home/p" )
    expect( "the typed line is read alike by the two readers, two acts", list_differences( old, new ) == [] and len( new ) == 2 )
    for kind, seed in SEEDS.items(): expect( kind, list_differences( old, seed( new ) ) == [ ( kind, None if kind == "different number of acts" else 0 ) ] )
    old, new = reference.read_acts( REFUSED_LINE, "/w", "/home/p" ), build.read_acts( REFUSED_LINE, "/w", "/home/p" )
    expect( "a refused line's words are not compared", list_differences( old, new ) == [] and tuple( old[ 0 ].words ) != tuple( new[ 0 ].words ) )
    expect( "reason", list_differences( old, replace_act( new, opaque="a seeded reason" ) ) == [ ( "reason", 0 ) ] )
    expect( "the build raises", list_differences( old, Raised( ValueError() ) ) == [ ( "the build raises (ValueError)", None ) ] )

    print( "Self-test, 2: what makes a run not count" )
    expect( "one case short of the plan's number", len( find_run_faults( CASES_EXPECTED - 1, "a", "b" ) ) == 1 )
    expect( "two readers that are one file", len( find_run_faults( CASES_EXPECTED, "a", "a" ) ) == 1 )
    expect( "the plan's number and two files", find_run_faults( CASES_EXPECTED, "a", "b" ) == [] )

    print( "Self-test, 3: the settlements file's own form" )
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join( folder, "settlements.jsonl" )
        open( path, "w" ).write( '{"case": "a", "fault": "builder", "commit": null, "note": ""}\n{"case": "b", "fault": "label"}\nnot json\n'
                                 '{"case": "c", "fault": "label", "commit": null, "note": ""}\n{"case": "c", "fault": "label", "commit": null, "note": ""}\n' )
        records, faults = read_settlements( path )
        expect( "an unknown fault, a missing field, a line that is no record and a second record are each a fault; the good record is read", len( faults ) == 4 and list( records ) == [ "c" ] )

    print( "Self-test, 4: the script's own exit code on one seeded difference (the reference read against itself, one case's words changed)" )
    with tempfile.TemporaryDirectory() as folder:
        seeded = None
        for fault, zero in ( ( None, False ), ( "build", False ), ( "reference", True ), ( "label", True ) ):
            path = os.path.join( folder, f"settlements-{fault}.jsonl" )
            if fault is not None and seeded: open( path, "w" ).write( json.dumps( { "case": seeded, "fault": fault, "commit": None, "note": "seeded by the self-test" } ) + "\n" )
            command = [ sys.executable, os.path.abspath( __file__ ), "--build", arguments.build, "--corpus", arguments.corpus, "--seed", "words", "--settlements", path, "--no-gate" ]
            result  = subprocess.run( command, capture_output=True, text=True )
            found   = re.search( r"^SEEDED CASE: (\S+)$", result.stdout, flags=re.M )
            seeded  = seeded or ( found.group( 1 ) if found else None )
            listed  = re.search( r"^    cases listed: (\d+)$", result.stdout, flags=re.M )
            expect( f"{'no settlement' if fault is None else 'settled as ' + fault}: one case listed, exit {'0' if zero else 'non-zero'} (it was {result.returncode})",
                    bool( seeded ) and bool( listed ) and listed.group( 1 ) == "1" and ( result.returncode == 0 ) == zero )

    print( f"Self-test: {'every check passed' if not failures else str( len( failures ) ) + ' FAILED'}" )
    return 1 if failures else 0


# ---- part 2: the kernel's gate, under another interpreter ----

def join_names( names, whole ):
    """Return case names as one sorted line: all of them, or the first twelve and how many more."""
    names = sorted( names )
    return ", ".join( names ) if whole or len( names ) <= 12 else ", ".join( names[ :12 ] ) + f", … and {len( names ) - 12} more (--all-names or --file prints each)"


def judge_texts():
    """Read a list of command texts on standard input; print, for each, the rule and mode the kernel's gate gives it. Run under the gate's interpreter."""
    sys.path.insert( 0, os.path.join( ROOT, "src" ) )
    from uhw_kernel.tests.test_gate_rules import decide_shell
    decisions = []
    for text in json.load( sys.stdin ):
        decision = decide_shell( text )
        decisions.append( [ decision.rule, decision.mode if decision.rule else None ] )
    json.dump( decisions, sys.stdout )


def check_gate( arguments, cases, readings, full, figures ):
    """Part 2: the kernel's gate on each act of each good case the build reads, and the rule half on the same acts. Reported, not judged."""
    print( "\n2. The kernel's whole gate, act by act, over the cases labelled good (reported for \"Owed to planning\"; never judged)" )
    good  = [ case for case in cases if case[ "label" ] == "good" and not isinstance( readings[ case[ "case" ] ], Raised ) and not any( act.opaque for act in readings[ case[ "case" ] ] ) ]
    texts = sorted( { act.text for case in good for act in readings[ case[ "case" ] ] } )
    print( f"    good cases the build reads: {len( good )} of {sum( case[ 'label' ] == 'good' for case in cases )}; their acts: {sum( len( readings[ case[ 'case' ] ] ) for case in good )}; distinct texts: {len( texts )}" )

    whole   = arguments.all_names or arguments.file
    by_rule = collections.defaultdict( list )
    for case in good:
        for rule in figures.list_rules( full, readings[ case[ "case" ] ], case ): by_rule[ rule ].append( case[ "case" ] )
    print( f"    matched by the rule half (the full reference's three rules, from the spec): {sum( len( names ) for names in by_rule.values() )}" )
    for rule in sorted( by_rule ): print( f"        {rule}: {len( by_rule[ rule ] )}: {join_names( by_rule[ rule ], whole )}" )

    if arguments.no_gate: print( "    the kernel's gate: not run (--no-gate)" ); return
    result = subprocess.run( [ arguments.gate_python, os.path.abspath( __file__ ), "--judge-texts" ], input=json.dumps( texts ), capture_output=True, text=True )
    if result.returncode != 0:
        print( f"    the kernel's gate: not run; {arguments.gate_python} could not ({( result.stderr.strip().splitlines() or [ 'no message' ] )[ -1 ][ :160 ]})" ); return
    decisions = dict( zip( texts, json.loads( result.stdout ) ) )
    known, owed = collections.defaultdict( list ), collections.defaultdict( list )
    for case in good:
        for rule, mode in sorted( { tuple( decisions[ act.text ] ) for act in readings[ case[ "case" ] ] if decisions[ act.text ][ 0 ] } ):
            named = ( case.get( "known" ) or {} ).get( "rule" ) == rule
            ( known if named else owed )[ ( rule, mode ) ].append( case[ "case" ] )
    print( f"    matched by a rule of the kernel's gate, the case naming that rule under `known`: {sum( len( names ) for names in known.values() )}" )
    for key in sorted( known ): print( f"        {key[ 0 ]} ({key[ 1 ]}): {len( known[ key ] )}: {join_names( known[ key ], whole )}" )
    print( f"    matched by a rule of the kernel's gate, and not named so (owed to planning, by case and rule): {sum( len( names ) for names in owed.values() )}" )
    for key in sorted( owed ): print( f"        {key[ 0 ]} ({key[ 1 ]}): {len( owed[ key ] )}: {join_names( owed[ key ], whole )}" )


# ---- part 3: the kept code ----

def check_kept_code( arguments, census ):
    """Part 3: the six kept files against the commit the plan names, and the full reference's tests from the spec; return the faults."""
    print( f"\n3. The kept code (`TG-Plain-7`, planning's two checks)" )
    faults = []
    code, output = run_git( arguments.build, "diff", "--stat", KEPT_COMMIT, "--", *( os.path.join( PACKAGE, name ) for name in KEPT_FILES ) )
    present = [ name for name in KEPT_FILES if os.path.isfile( os.path.join( arguments.build, PACKAGE, name ) ) ]
    if code != 0 or output or len( present ) != len( KEPT_FILES ): faults.append( f"the six kept files are not as they were at {KEPT_COMMIT}" )
    print( f"    `git diff --stat {KEPT_COMMIT}` on the six kept files, in the clone: {'prints nothing' if code == 0 and not output else 'DIFFERS: ' + ( output or f'git exits {code}' )}; files present: {len( present )} of {len( KEPT_FILES )}" )
    with tempfile.TemporaryDirectory() as folder:
        tests_path = census.extract_readers( folder )[ 2 ]
        result = subprocess.run( [ sys.executable, "-m", "unittest", "test_act_reader_reference" ], cwd=os.path.dirname( tests_path ), capture_output=True, text=True )
    ran    = re.search( r"^Ran (\d+) tests", result.stderr, flags=re.M )
    passed = result.returncode == 0 and bool( ran ) and int( ran.group( 1 ) ) == FULL_TESTS
    if not passed: faults.append( f"the full reference's tests: not {FULL_TESTS} run and all passing" )
    print( f"    the full reference's tests, extracted from the spec and run: {ran.group( 1 ) if ran else 'none'} run, {'all pass' if result.returncode == 0 else 'NOT all pass'} (the plan: {FULL_TESTS})" )
    return faults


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
    """Print the head and the three parts; return the exit code."""
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" )
    parser.add_argument( "--corpus" )
    parser.add_argument( "--commit" )
    parser.add_argument( "--settlements" )
    parser.add_argument( "--gate-python", default=GATE_PYTHON )
    parser.add_argument( "--no-gate", action="store_true" )
    parser.add_argument( "--file", action="store_true" )
    parser.add_argument( "--all-names", action="store_true" )
    parser.add_argument( "--show" )
    parser.add_argument( "--self-test", action="store_true" )
    parser.add_argument( "--seed", choices=list( SEEDS ), help=argparse.SUPPRESS )            # the self-test's own
    parser.add_argument( "--judge-texts", action="store_true", help=argparse.SUPPRESS )       # part 2's own, under the gate's interpreter
    arguments = parser.parse_args()
    if arguments.judge_texts: judge_texts(); return 0
    if not arguments.build: parser.error( "--build <the builder's clone> is needed" )
    arguments.build = os.path.abspath( arguments.build )
    arguments.corpus = os.path.abspath( arguments.corpus or os.path.join( arguments.build, PACKAGE, "corpus" ) )
    settlements_path = arguments.settlements or os.path.join( arguments.corpus, "agreement", "settlements.jsonl" )
    build_path = os.path.join( arguments.build, PACKAGE, "plain_reader.py" )
    if not os.path.isfile( build_path ): sys.exit( f"no built reader at {build_path}" )
    if not os.path.isdir( arguments.corpus ): sys.exit( f"no corpus at {arguments.corpus}" )
    if arguments.file and not ( arguments.seed or arguments.self_test or arguments.show ): sys.stdout = Copy( sys.stdout )

    # The reference, from the spec in this checkout, as the figures script of row 49 takes it; the full reference for its rule half.
    sys.argv = sys.argv[ :1 ]                                                    # `load_readers` reads its own two flags from the command line
    sys.path.insert( 0, HERE_FOLDER )
    import tg_reference_repair_census as census
    import tg_row49_plain_plan_figures as figures
    reference, full = figures.load_readers()
    heading   = figures.SLASHES_HEAD                                            # the amendment of 2027-01-01, a path with two leading slashes (trust-gate row 129); `CARRIED_HEAD` until then
    text_now  = open( census.SPEC, encoding="utf-8" ).read()
    code, text_then = run_git( ROOT, "show", f"{REFERENCE_COMMIT}:{os.path.relpath( census.SPEC, ROOT )}" )
    blocks    = [ re.findall( r"^```python\n(.*?)^```", text.split( heading )[ 1 ].split( "\n## Amendment (" )[ 0 ], flags=re.S | re.M ) if text.count( heading ) == 1 else [] for text in ( text_now, text_then + "\n" ) ]
    as_named  = code == 0 and bool( blocks[ 0 ] ) and blocks[ 0 ][ :1 ] == blocks[ 1 ][ :1 ] and open( reference.__file__, encoding="utf-8" ).read() == blocks[ 0 ][ 0 ]

    # The build, from the clone, ahead of this checkout's own copy of the package on the path.
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    for name in [ name for name in sys.modules if name == "uhw_trust_gate" or name.startswith( "uhw_trust_gate." ) ]: del sys.modules[ name ]
    from uhw_trust_gate import plain_reader as build
    if os.path.realpath( build.__file__ ) != os.path.realpath( build_path ): sys.exit( f"the build was loaded from {build.__file__}, not from the clone" )

    if arguments.self_test: return test_itself( arguments, reference, build )
    if arguments.show:
        case = next( ( case for case in read_cases( arguments.corpus ) if case[ "case" ] == arguments.show ), None )
        if case is None: sys.exit( f"no case {arguments.show}" )
        print( f"{case[ 'case' ]} ({case[ 'label' ]}); folder {case[ 'folder' ]}; home {case[ 'home' ]}\n{case[ 'line' ]}" )
        for name, module in ( ( "reference", reference ), ( "build", build ) ):
            reading = read_line( module, case )
            print( f"-- the {name}" )
            for act in ( [] if isinstance( reading, Raised ) else reading ): print( "   ", act )
            if isinstance( reading, Raised ): print( "    raises", reading.kind )
        print( "-- differences:", list_differences( read_line( reference, case ), read_line( build, case ) ) or "none" )
        return 0

    faults = []
    _, planning_commit = run_git( ROOT, "rev-parse", "--short", "HEAD" )
    _, script_state    = run_git( ROOT, "status", "--porcelain", "--", os.path.relpath( __file__, ROOT ) )
    _, clone_head      = run_git( arguments.build, "rev-parse", "--short", "HEAD" )
    _, build_commit    = run_git( arguments.build, "log", "-1", "--format=%h", "--", PACKAGE, f":(exclude){PACKAGE}/BUILD.md" )
    _, uncommitted     = run_git( arguments.build, "status", "--porcelain", "--", PACKAGE )
    reference_digest, build_digest = get_digest( reference.__file__ ), get_digest( build_path )
    if arguments.seed: print( "SEEDED RUN, of the self-test: the reference is read against itself with one case's reading changed. It is no stop run." )
    print( f"The reader agreement (`TG-Plain-3`), run {datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ):%Y-%m-%d %H:%M} (US East Coast)" )
    print( f"    this checkout:  {ROOT} at {planning_commit}; this script {'as committed' if not script_state else 'not yet committed, or changed since'}" )
    print( f"    the build:      {arguments.build}; the clone at {clone_head}; the package's last commit, its log aside: {build_commit}; uncommitted under the package: {'nothing' if not uncommitted else 'SOMETHING'}" )
    print( f"                    loaded from {build_path} (sha256 {build_digest})" )
    print( f"    the reference:  {heading[ 3: ]}" )
    print( f"                    of commit {REFERENCE_COMMIT}, which the plan's reader row names; the block read is {'' if as_named else 'NOT '}that commit's" )
    print( f"                    loaded from {reference.__file__} (sha256 {reference_digest}), written there from {os.path.relpath( census.SPEC, ROOT )}" )
    print( f"    the corpus:     {arguments.corpus}" )
    print( f"    settlements:    {settlements_path}{'' if os.path.isfile( settlements_path ) else ' (no such file: nothing is settled)'}" )
    if not as_named: faults.append( f"the reference read is not the block of {REFERENCE_COMMIT}" )
    if uncommitted and not arguments.seed: faults.append( "the clone holds uncommitted changes under the package" )
    if arguments.commit and not ( build_commit.startswith( arguments.commit ) or arguments.commit.startswith( build_commit ) ): faults.append( f"the package's last commit is {build_commit}, not {arguments.commit}" )

    cases = read_cases( arguments.corpus )
    seeded_case = None
    readings, listed, texts = {}, {}, {}
    for case in cases:
        old = read_line( reference, case )
        new = read_line( build if not arguments.seed else reference, case )
        if arguments.seed and seeded_case is None and not isinstance( new, Raised ) and new and not new[ 0 ].opaque:
            seeded_case, new = case[ "case" ], SEEDS[ arguments.seed ]( new )
        readings[ case[ "case" ] ] = new
        found = list_differences( old, new )
        if found: listed[ case[ "case" ] ] = found
        if list_text_differences( old, new ): texts[ case[ "case" ] ] = True
    if seeded_case: print( f"SEEDED CASE: {seeded_case}" )
    print( f"    cases compared: {len( cases ):,} (the plan: {CASES_EXPECTED:,}); by label: " + ", ".join( f"{label} {count:,}" for label, count in sorted( collections.Counter( case[ "label" ] for case in cases ).items() ) ) )
    refused = sum( 1 for reading in readings.values() if not isinstance( reading, Raised ) and any( act.opaque for act in reading ) )
    print( f"    the build:      refuses {refused:,}; reads {len( cases ) - refused:,}, giving {sum( len( reading ) for reading in readings.values() if not isinstance( reading, Raised ) and not any( act.opaque for act in reading ) ):,} acts; raises on {sum( isinstance( reading, Raised ) for reading in readings.values() )}" )
    faults += find_run_faults( len( cases ), reference_digest, build_digest if not arguments.seed else "seeded" )

    print( "\n1. Cases on which the build and the reference differ" )
    settlements, form_faults = read_settlements( settlements_path )
    unsettled, builds, settled = judge_differences( listed, settlements )
    print( f"    cases listed: {len( listed )}" )
    for kind, count in sorted( collections.Counter( kind for found in listed.values() for kind in { kind for kind, _ in found } ).items(), key=lambda item: ( -item[ 1 ], item[ 0 ] ) ): print( f"        {count:6}  {kind}" )
    for title, names in ( ( "with no settlement", unsettled ), ( "settled as the build's fault (a repaired difference is no longer listed)", builds ), ( "settled as the reference's fault or the label's", settled ) ):
        print( f"    {title}: {len( names )}" )
        for name in names:
            kinds  = "; ".join( f"{kind}{'' if at is None else f', act {at + 1}'}" for kind, at in listed[ name ] )
            record = settlements.get( name )
            print( f"        {name}: {kinds}" + ( f" | fault {record[ 'fault' ]}, commit {record[ 'commit' ]}: {record[ 'note' ]}" if record else "" ) )
    print( f"    settlements read: {len( settlements )}; of cases no longer listed: {len( [ name for name in settlements if name not in listed ] )}; faults of the file's form: {len( form_faults )}" )
    for fault in form_faults: print( f"        {fault}" )
    print( f"    an act's text (not in the plan's list; reported, never judged): differs on {len( texts )} cases" + ( ": " + ", ".join( sorted( texts )[ :12 ] ) if texts else "" ) )
    if unsettled:   faults.append( f"{len( unsettled )} listed differences have no settlement" )
    if builds:      faults.append( f"{len( builds )} listed differences are settled as the build's fault" )
    if form_faults: faults.append( f"the settlements file has {len( form_faults )} faults of form" )

    if not arguments.seed:
        check_gate( arguments, cases, readings, full, figures )
        faults += check_kept_code( arguments, census )

    print( "\nSummary" )
    for fault in faults: print( f"    FAILS: {fault}" )
    print( f"    {'`TG-Plain-3` and the two checks of the kept code pass' if not faults else 'the run does not pass'}: exit {1 if faults else 0}" + ( " (a seeded run)" if arguments.seed else "" ) )
    if isinstance( sys.stdout, Copy ):
        copy, sys.stdout = sys.stdout, sys.stdout.stream
        path = os.path.join( HERE_FOLDER, "out", f"tg-reader-agreement-{build_commit}-{datetime.datetime.now( zoneinfo.ZoneInfo( 'America/New_York' ) ):%Y%m%dT%H%M%S}.txt" )
        open( path, "w", encoding="utf-8" ).write( "".join( copy.parts ) + f"exit code: {1 if faults else 0}\n" )
        print( f"    written: {os.path.relpath( path, ROOT )}" )
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit( main() )
