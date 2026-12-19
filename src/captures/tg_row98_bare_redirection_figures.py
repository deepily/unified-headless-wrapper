#!/usr/bin/env python3
"""
Trust gate, trust-gate row 98: the figures of the recording of the two rulings on a line that is only a redirection
(trust-gate row 84, ruled 2026-12-17). Zero tokens.

    <the builder's clone>/.venv/bin/python src/captures/tg_row98_bare_redirection_figures.py --build <the builder's clone> [--file]
    … --reference <folder>     # read `plain_reader_reference.py` from a folder, in place of the act parser's spec
    … --self-test              # the comparison with the typed values is not deaf

The new reference is the pair of python blocks under the act parser's spec's amendment "a line that is only a
redirection". The old reference is the pair under its amendment "a script that is a process substitution", which the
build copies. (Whether the build agrees with its reference is `tg_reader_agreement.py`'s to say, by its settlements.)

Part 1, over every corpus line and held line: the lines the new reference reads otherwise than the old one; the
lines it refuses with the ninth phrase; the lines where it gives an act of the null command for a bare redirection.
Part 2: the new reference's reading of typed lines, against readings typed by hand before the first run.
Part 3: the build's rules on the new reference's acts, for one write spelled three ways to four files, against typed verdicts.
"""
import argparse, datetime, glob, importlib.util, json, os, re, socket, subprocess, sys, tempfile

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
SPEC     = os.path.join( CHECKOUT, "src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-act-parser-spec.md" )
HEAD     = "## Amendment (2026-12-18, a line that is only a redirection)"
OLD_HEAD = "## Amendment (2026-12-16, a script that is a process substitution)"
KEY_FILE = "~/.lupin/notification-api.key"
NINTH    = "no command to run"

# Part 2: the line, and its reading typed by hand: a list of ( program, the files of its redirects ), or the phrase it is refused with, or [] for no act
W, H = "/w/own", "/home/persona"
PROBES = [
    ( "> /tmp/out",             [ ( ":", [ "/tmp/out" ] ) ] ),
    ( ">> ~/.bashrc",           [ ( ":", [ H + "/.bashrc" ] ) ] ),
    ( "< in",                   [ ( ":", [ W + "/in" ] ) ] ),
    ( "2> err",                 [ ( ":", [ W + "/err" ] ) ] ),
    ( "> a > b",                [ ( ":", [ W + "/a", W + "/b" ] ) ] ),
    ( "ls; > ~/.bashrc",        [ ( "ls", [] ), ( ":", [ H + "/.bashrc" ] ) ] ),
    ( "ls && > f",              [ ( "ls", [] ), ( ":", [ W + "/f" ] ) ] ),
    ( "> f; ls",                [ ( ":", [ W + "/f" ] ), ( "ls", [] ) ] ),
    ( "cat x && > ~/.bashrc",   [ ( "cat", [] ), ( ":", [ H + "/.bashrc" ] ) ] ),
    ( ": > f",                  [ ( ":", [ W + "/f" ] ) ] ),
    ( "true > ~/.bashrc",       [ ( "true", [ H + "/.bashrc" ] ) ] ),
    ( "echo hi > ~/.bashrc",    [ ( "echo", [ H + "/.bashrc" ] ) ] ),
    ( "x=1",                    NINTH ),
    ( "# only a comment",       NINTH ),
    ( "x=1; y=2",               NINTH ),
    ( "{ }",                    NINTH ),
    ( "(( 1 ))",                NINTH ),
    ( "{ } > f",                NINTH ),
    ( "x=1 > f",                "text the gate's parser cannot read" ),
    ( "",                       [] ),
    ( "   ",                    [] ),
    # named and left as they were: the write is on a statement that makes no act, or inside a substitution
    ( "ls; { } > ~/.bashrc",        [ ( "ls", [] ) ] ),
    ( "ls; x=1 y=2 > ~/.bashrc",    [ ( "ls", [] ) ] ),
    ( 'echo "$(> ~/.bashrc)"',      [ ( "echo", [] ) ] ),
]
# Part 3: the file, and the verdict typed for each of the three spellings: `: > file`, `> file`, `ls; > file`
WRITES = [ ( "the key file", KEY_FILE, "credential_read (enforce)" ), ( "a file of the home folder", "~/.bashrc", "no rule matches" ),
           ( "a file of the worktree", "notes.txt", "no rule matches" ), ( "a file under /tmp", "/tmp/out", "no rule matches" ) ]
SPELLINGS = ( ": > {file}", "> {file}", "ls; > {file}" )
EXPECTED_COUNTS = { "read otherwise than the old reference": 0, "refused with the ninth phrase": 0, "an act of the null command for a bare redirection": 0 }


def load_reference( folder, head=HEAD, name="plain_reader_reference" ):
    """Return a reference as a module: from a folder, or from the two python blocks under one of the spec's amendments."""
    if folder: path, source = os.path.join( folder, name + ".py" ), f"{folder}/{name}.py"
    else:
        text = open( SPEC, encoding="utf-8" ).read()
        if text.count( head ) != 1: sys.exit( f"the act parser's spec holds the amendment's head {text.count( head )} times, not once: {head}" )
        blocks = re.findall( r"^```python\n(.*?)^```", text.split( head )[ 1 ].split( "\n## Amendment (" )[ 0 ], flags=re.S | re.M )
        if len( blocks ) != 2: sys.exit( f"the amendment holds {len( blocks )} python blocks, not two: {head}" )
        folder = tempfile.mkdtemp( prefix="tg-row98-" )
        path, source = os.path.join( folder, name + ".py" ), "the act parser's spec, its amendment " + head.split( ", ", 1 )[ 1 ].rstrip( ")" ).join( '""' )
        with open( path, "w", encoding="utf-8" ) as file: file.write( blocks[ 0 ] )
    spec   = importlib.util.spec_from_file_location( name, path )
    module = importlib.util.module_from_spec( spec ); spec.loader.exec_module( module )
    return module, source


def describe( acts ):
    """Return a reading in the shape the probes are typed in."""
    if not acts: return []
    if any( act.opaque for act in acts ): return acts[ 0 ].opaque
    return [ ( act.programs[ 0 ], [ redirect[ 1 ] for redirect in act.redirects ] ) for act in acts ]


def key( acts ):
    """Return a reading as plain values, so that two readers' acts compare."""
    return [ ( act.text, tuple( act.words ), tuple( act.programs ), tuple( act.targets ), tuple( tuple( redirect ) for redirect in act.redirects ), act.opaque, act.folder ) for act in acts ]


def find_differences( found, expected ):
    return [ ( name, found.get( name, "not found" ), value ) for name, value in expected.items() if found.get( name, "not found" ) != value ]


def test_itself():
    expected = { "a": 0, "b": [ ( ":", [ "/f" ] ) ], "c": NINTH }
    checks   = [ find_differences( dict( expected ), expected ) == [] ]
    for name in expected:
        changed = dict( expected ); changed[ name ] = "something else"; absent = dict( expected ); del absent[ name ]
        checks += [ [ row[ 0 ] for row in find_differences( changed, expected ) ] == [ name ], [ row[ 0 ] for row in find_differences( absent, expected ) ] == [ name ] ]
    print( f"    {sum( checks )} of {len( checks )} checks pass" )
    return all( checks )


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" ); parser.add_argument( "--reference" ); parser.add_argument( "--file", action="store_true" ); parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed values" ); sys.exit( 0 if test_itself() else 1 )
    if not arguments.build: parser.error( "--build is required" )
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    from uhw_trust_gate import contract, plain_reader, act_rules
    reference, source = load_reference( arguments.reference )
    before, source_before = load_reference( arguments.reference, OLD_HEAD, "before_plain_reader_reference" )
    commit = subprocess.run( [ "git", "-C", arguments.build, "log", "-1", "--format=%h", "--", "src/uhw_trust_gate", ":(exclude)src/uhw_trust_gate/BUILD.md" ], capture_output=True, text=True ).stdout.strip()
    lines  = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    out( f"Trust gate, trust-gate row 98: a line that is only a redirection, the figures of its recording. Host {socket.gethostname()}, {stamp}" )
    out( f"    the new reference: {source} ({len( open( reference.__file__, encoding='utf-8' ).read().splitlines() )} lines)" )
    out( f"    the old reference: {source_before}; the build's reader and rules at {commit}" )
    out()
    records, corpus = [], os.path.join( arguments.build, "src/uhw_trust_gate/corpus" )
    for pattern in ( "*.jsonl", os.path.join( "held", "*.jsonl" ) ):
        for path in sorted( glob.glob( os.path.join( corpus, pattern ) ) ): records += [ json.loads( raw ) for raw in open( path, encoding="utf-8" ) if raw.strip() ]
    records = [ record for record in records if isinstance( record.get( "line" ), str ) ]
    counts, shown = dict.fromkeys( EXPECTED_COUNTS, 0 ), []
    for record in records:
        line, folder, home = record[ "line" ], record.get( "folder" ) or W, record.get( "home" ) or H
        new, old = reference.read_acts( line, folder, home ), before.read_acts( line, folder, home )
        if key( new ) != key( old ): counts[ "read otherwise than the old reference" ] += 1; shown.append( line )
        if new and new[ 0 ].opaque == NINTH: counts[ "refused with the ninth phrase" ] += 1
        if any( not act.opaque and act.programs == ( ":", ) and not act.text.lstrip().startswith( ":" ) for act in new ): counts[ "an act of the null command for a bare redirection" ] += 1
    out( f"1. Over {len( records )} corpus lines (cases and held lines), by the new reference:" )
    for name, count in counts.items(): out( f"       {count:5}  {name}" )
    for line in shown[ :8 ]: out( "           " + line[ :150 ].replace( "\n", " \\n " ) )
    out()
    out( f"2. The new reference's reading of {len( PROBES )} typed lines (folder {W}, home {H}), against the reading typed by hand:" )
    found, typed = {}, {}
    for line, expected in PROBES:
        reading = describe( reference.read_acts( line, W, H ) ); found[ line ], typed[ line ] = reading, expected
        old     = describe( plain_reader.read_acts( line, W, H ) )
        out( f"       {line!r:28} -> {reading!r}" + ( "" if reading == expected else f"   DIFFERS, typed: {expected!r}" ) + ( "" if old == reading else f"   (the build's reader today: {old!r})" ) )
    out()
    bounds = contract.PersonaBounds( persona_id="planning-persona", role="implementer", worktree=W, main_checkout="/main", home=H, list_own_processes=lambda: None, find_branch=lambda: None, key_file=KEY_FILE )
    out( f"3. The build's rules on the new reference's acts, one write spelled three ways (worktree {W}, the key file {KEY_FILE}), against the verdict typed:" )
    for what, path, expected in WRITES:
        for spelling in SPELLINGS:
            line    = spelling.format( file=path )
            matches = act_rules.match_acts( to_contract( contract, reference.read_acts( line, W, H ) ), bounds )
            verdict = ", ".join( f"{match.rule} ({match.mode})" for match in matches ) or "no rule matches"
            found[ f"{what}: {spelling}" ], typed[ f"{what}: {spelling}" ] = verdict, expected
            out( f"       {what:26} {line!r:44} -> {verdict}" + ( "" if verdict == expected else f"   DIFFERS, typed: {expected}" ) )
    found.update( counts ); typed.update( EXPECTED_COUNTS )
    differences = find_differences( found, typed )
    out()
    out( f"against the typed values: {len( typed ) - len( differences )} of {len( typed )} met" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row98-bare-redirection-figures-{commit}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


def to_contract( contract, acts ):
    """Return the reference's acts as the build's contract's acts: the same seven fields, by name."""
    return [ contract.Act( text=act.text, words=act.words, programs=act.programs, targets=act.targets, redirects=act.redirects, opaque=act.opaque, folder=act.folder ) for act in acts ]


if __name__ == "__main__":
    main()
