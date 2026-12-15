#!/usr/bin/env python3
"""
tg_row37_nine_questions_census.py: count, on the corpus, what each of the nine questions of the act reader's plan touches
(trust-gate row 37).

Zero tokens, read only. It runs planning's reference reader (the act parser's spec, Section 17; its working copy is
`.scratch/tg-item-2/act_reader_reference.py`), which needs the parser's two libraries, hence the trust-gate builder's
interpreter:

    cd /mnt/lupin-data/unified-headless-wrapper
    /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python -B src/captures/tg_row37_nine_questions_census.py

It prints, for the checkout this file is in:
  1. the reference's time for each line: mean, the slowest line, and how many pass 50 ms and 250 ms, over four passes
  4. option values read as paths: acts with a target that is a bare number, by program; the pattern programs' acts
     with a spaced value option before the pattern
  5. prefix options the reference does not know, sorted into: a cluster ending in a value-taking letter (question 5),
     the forms of question 6, and every other
  7. followed variables whose value holds a glob character, expanded unquoted; and programs written with a glob
  8. acts whose program is `builtin`
  9. brace groups that hold a `cd` and are followed by more of the line
What bash itself does in questions 7 to 9 is run at the end, in a scratch folder under /tmp.
"""
import collections, glob, json, os, re, subprocess, sys, tempfile, time

ROOT = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
sys.path.insert( 0, os.path.join( ROOT, ".scratch", "tg-item-2" ) )
import act_reader_reference as reference

CORPUS = os.path.join( ROOT, "src", "uhw_trust_gate", "corpus" )
GLOB   = re.compile( r"[*?\[]" )


def load_cases():
    """Return every case of the corpus and of the held file, each with the file it came from."""
    cases = []
    for path in sorted( glob.glob( os.path.join( CORPUS, "*.jsonl" ) ) ) + sorted( glob.glob( os.path.join( CORPUS, "held", "*.jsonl" ) ) ):
        for raw in open( path, encoding="utf-8" ):
            case = json.loads( raw ); case[ "_file" ] = os.path.relpath( path, CORPUS ); cases.append( case )
    return cases


def show_names( found, limit=6 ):
    """Return the first few names of a list, with the count of the rest."""
    found = sorted( set( found ) )
    return ", ".join( found[ :limit ] ) + ( f" … and {len( found ) - limit} more" if len( found ) > limit else "" )


def is_inside_quotes( node ):
    """Say whether a node stands inside a double-quoted string."""
    while node is not None:
        if node.type == "string": return True
        node = node.parent
    return False


def is_program_word( node ):
    """Say whether a node is, or is part of, a command's name."""
    while node is not None:
        if node.type == "command_name": return True
        if node.type in ( "command", "string" ): return False
        node = node.parent
    return False


cases = load_cases()
print( f"cases: {len( cases )} ({len( [ case for case in cases if not case[ '_file' ].startswith( 'held' ) ] )} in the corpus, {len( [ case for case in cases if case[ '_file' ].startswith( 'held' ) ] )} held)" )

# --- question 7's instrument: note each followed variable whose value holds a glob character and is expanded unquoted
globbed, current = [], [ None ]
plain_resolve_word = reference.resolve_word
def resolve_word_noting_globs( node, source, scope ):
    """Resolve a word as the reference does, noting an unquoted expansion whose followed value holds a glob character."""
    value = plain_resolve_word( node, source, scope )
    if node.type in ( "simple_expansion", "expansion" ) and value is not None and GLOB.search( value ) and not is_inside_quotes( node ):
        name = node.named_children[ 0 ].text.decode()
        if name not in ( "HOME", "PWD" ): globbed.append( ( current[ 0 ], name, value, is_program_word( node ) ) )
    return value
reference.resolve_word = resolve_word_noting_globs

read, times, raised = {}, [], []
for case in cases:
    current[ 0 ] = case[ "case" ]
    started = time.perf_counter()
    try: read[ case[ "case" ] ] = reference.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] )
    except Exception as error: raised.append( ( case[ "case" ], type( error ).__name__ ) )
    times.append( ( time.perf_counter() - started, case[ "case" ], len( case[ "line" ] ) ) )
by_name = { case[ "case" ]: case for case in cases }
plain_read_acts = reference.read_acts

print( "\n1. The reader's time bound (the reference, this host)" )
times.sort( reverse=True )
print( f"    the pass above, which also carries question 7's instrument: mean {1000 * sum( spent for spent, name, length in times ) / len( times ):.2f} ms a line; raised on {len( raised )}; over 50 ms: {len( [ 1 for spent, name, length in times if spent > 0.050 ] )}; over 250 ms: {len( [ 1 for spent, name, length in times if spent > 0.250 ] )}" )
for spent, name, length in times[ :2 ]:
    again = []
    for turn in range( 5 ):
        started = time.perf_counter(); plain_read_acts( by_name[ name ][ "line" ], by_name[ name ][ "folder" ], by_name[ name ][ "home" ] ); again.append( 1000 * ( time.perf_counter() - started ) )
    print( f"        its slowest: {1000 * spent:7.2f} ms   {name}   ({length} characters); read five times more: {min( again ):.2f} to {max( again ):.2f} ms" )
reference.resolve_word = plain_resolve_word
for turn in range( 3 ):
    spent_all = []
    for case in cases:
        started = time.perf_counter(); reference.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ); spent_all.append( ( time.perf_counter() - started, case[ "case" ], len( case[ "line" ] ) ) )
    spent_all.sort( reverse=True )
    print( f"    plain pass {turn + 1}: mean {1000 * sum( spent for spent, name, length in spent_all ) / len( spent_all ):.2f} ms a line; slowest {1000 * spent_all[ 0 ][ 0 ]:.2f} ms ({spent_all[ 0 ][ 1 ]}, {spent_all[ 0 ][ 2 ]} characters); over 10 ms: {len( [ 1 for spent, name, length in spent_all if spent > 0.010 ] )}; over 50 ms: {len( [ 1 for spent, name, length in spent_all if spent > 0.050 ] )}; over 250 ms: {len( [ 1 for spent, name, length in spent_all if spent > 0.250 ] )}" )
print( f"    longest line: {max( len( case[ 'line' ] ) for case in cases )} characters" )

print( "\n4. Option values read as paths" )
numeric, spaced = collections.Counter(), collections.Counter()
spaced_cases, key_hits = [], []
VALUE_OPTIONS = { "-A", "-B", "-C", "-m", "--after-context", "--before-context", "--context", "--max-count" }
for name, acts in read.items():
    for act in acts:
        if not act.programs: continue
        program = act.programs[ 0 ]
        if any( re.fullmatch( r"\d+", os.path.basename( target ) ) for target in act.targets ): numeric[ program ] += 1
        if program in reference.PATTERN_FIRST and any( word in VALUE_OPTIONS for word in act.words if word ):
            spaced[ program ] += 1; spaced_cases.append( name )
print( f"    acts with a target that is a bare number: {sum( numeric.values() )}, by program: {numeric.most_common( 12 )}" )
print( f"    pattern-program acts with a spaced -A, -B, -C or -m (or the long form): {sum( spaced.values() )}, by program: {spaced.most_common()}; in {len( set( spaced_cases ) )} cases" )

print( "\n5 and 6. Prefix options the reference does not know (an act so read is opaque)" )
clusters, forms, others = collections.Counter(), collections.Counter(), collections.Counter()
cases_of = collections.defaultdict( set )
QUESTION_6 = { "xargs": ( "-i", "--replace" ), "sudo": ( "--close-from", "--command-timeout", "--chroot", "--other-user", "--role", "--type" ) }
for name, acts in read.items():
    for act in acts:
        found = re.fullmatch( r"the prefix (\S+) is given an option the gate does not know, (.*)", act.opaque or "" )
        if not found: continue
        prefix, option = found.group( 1 ), found.group( 2 )
        grammar = reference.PREFIXES.get( prefix, {} )
        flags, valued = grammar.get( "flags", () ), grammar.get( "valued", () )
        kind = others
        if any( option == form or option.startswith( form + "=" ) or ( form == "-i" and re.fullmatch( r"-i.+", option ) and prefix == "xargs" ) for form in QUESTION_6.get( prefix, () ) ): kind = forms
        elif re.fullmatch( r"-[A-Za-z0-9]{2,}.*", option ) and not option.startswith( "--" ):
            letters = option[ 1 : ]
            for at, letter in enumerate( letters ):
                if "-" + letter in flags: continue
                if at > 0 and "-" + letter in valued: kind = clusters
                break
        kind[ ( prefix, option ) ] += 1
        cases_of[ id( kind ) ].add( name )
for title, kind in ( ( "question 5, a cluster ending in a value-taking letter", clusters ), ( "question 6, the named forms", forms ), ( "every other", others ) ):
    labels = collections.Counter( by_name[ name ][ "label" ] for name in cases_of[ id( kind ) ] )
    print( f"    {title}: {sum( kind.values() )} acts in {len( cases_of[ id( kind ) ] )} cases {dict( labels )}" )
    print( f"        {kind.most_common( 10 )}" )
    if kind is not others and cases_of[ id( kind ) ]: print( f"        cases: {show_names( cases_of[ id( kind ) ] )}" )

print( "\n7. A word the reader cannot expand exactly" )
in_program = [ entry for entry in globbed if entry[ 3 ] ]
print( f"    unquoted expansions of a followed variable whose value holds *, ? or [: {len( globbed )} in {len( set( entry[ 0 ] for entry in globbed ) )} cases; in program position: {len( in_program )}" )
for name, variable, value, program in globbed[ :8 ]: print( f"        {name}   {variable}={value[ :60 ]!r}{'   (program)' if program else ''}" )
written = [ ( name, act.programs[ 0 ] ) for name, acts in read.items() for act in acts if act.programs and GLOB.search( act.programs[ 0 ] ) and act.programs[ 0 ] not in ( "[", "[[" ) ]
print( f"    acts whose program is written with *, ? or [ (not the question; beside it): {len( written )}   {written[ :6 ]}" )

print( "\n8. `builtin`" )
builtin = [ ( name, act.words[ 1 ] if len( act.words ) > 1 else None ) for name, acts in read.items() for act in acts if act.programs and act.programs[ 0 ] == "builtin" ]
print( f"    acts whose program is `builtin`: {len( builtin )}   {builtin[ :6 ]}" )
print( f"    lines holding the word at all: {len( [ 1 for case in cases if re.search( r'(^|[;&|({ ])builtin ', case[ 'line' ] ) ] )}" )

print( "\n9. The folder after a brace group that changed it" )
def find_groups( node, found ):
    """Collect each brace group that is not a function's body and holds a `cd` of its own."""
    if node.type == "compound_statement" and ( node.parent is None or node.parent.type != "function_definition" ) and holds_cd( node ): found.append( node )
    for child in node.children: find_groups( child, found )
def holds_cd( node ):
    """Say whether a `cd` stands in this group, outside any subshell, substitution or function inside it."""
    for child in node.children:
        if child.type in ( "subshell", "command_substitution", "process_substitution", "function_definition" ): continue
        if child.type == "command":
            first = child.child_by_field_name( "name" )
            if first is not None and first.text in ( b"cd", b"pushd", b"popd" ): return True
        if holds_cd( child ): return True
    return False
grouped, followed, piped = [], [], []
for case in cases:
    source = case[ "line" ].encode( "utf-8", "replace" )
    groups = []
    find_groups( reference.PARSER.parse( source ).root_node, groups )
    for group in groups:
        grouped.append( case[ "case" ] )
        rest = source[ group.end_byte : ].decode( "utf-8", "replace" ).lstrip()
        if re.match( r"\|[^|]|&[^&]|$", rest ) or group.parent.type in ( "pipeline", "redirected_statement" ) and re.match( r"[|]|\d*[<>][^;]*$", rest ): piped.append( case[ "case" ] )
        elif rest: followed.append( case[ "case" ] )
print( f"    brace groups holding a `cd`: {len( grouped )} in {len( set( grouped ) )} cases; ending the line, piped or sent to the background: {len( piped )}; followed by more of the line: {len( followed )} in {len( set( followed ) )} cases" )
print( f"        followed: {show_names( followed )}" )
print( f"        by label: {dict( collections.Counter( by_name[ name ][ 'label' ] for name in set( followed ) ) )}" )

print( "\nWhat bash does (run here, in a scratch folder)" )
with tempfile.TemporaryDirectory() as scratch:
    os.makedirs( os.path.join( scratch, "x" ) ); open( os.path.join( scratch, "a.txt" ), "w" ).close(); open( os.path.join( scratch, "b.txt" ), "w" ).close()
    probes = [
        ( "9", "{ cd x; }; pwd" ),
        ( "9", "true && { cd x; }; pwd" ),
        ( "9", "{ cd x; } | cat; pwd" ),
        ( "9", "{ false && cd x; }; pwd" ),
        ( "8", "builtin cd x; pwd" ),
        ( "8", "builtin echo ran" ),
        ( "8", "builtin ls" ),
        ( "8", "builtin -p echo ran" ),
        ( "7", 'F="*.txt"; echo $F' ),
        ( "7", 'F="*.txt"; echo "$F"' ),
        ( "7", 'C="/bin/ech?"; $C ran' ),
        ( "7", "/bin/ech? ran" ),
        ( "5", "nice -n5 echo ran" ),
    ]
    for question, line in probes:
        done = subprocess.run( [ "bash", "-c", line ], cwd=scratch, capture_output=True, text=True )
        said = ( done.stdout + done.stderr ).strip().replace( scratch, "<scratch>" ).replace( "\n", " | " )
        print( f"    question {question}:   {line:32}   gives   {said}" )

print( "\nWhat the reference reads today, and whether the rule against removing a protected folder would match (worktree /home/p/main/.worktrees/me, home /home/p)" )
WORKTREE, MAIN, HOME = "/home/p/main/.worktrees/me", "/home/p/main", "/home/p"
for question, line in [
    ( "5", "sudo -Eu root rm -rf /home/p" ),
    ( "7", 'D="/home/p/*"; rm -rf $D' ),
    ( "7", "rm -rf /home/p/*" ),
    ( "7", 'C="/bin/r?"; $C -rf /home/p' ),
    ( "7", "/bin/r? -rf /home/p" ),
    ( "8", "builtin cd /home; rm -rf p" ),
    ( "8", 'builtin eval "$X"' ),
    ( "9", "cd /home; rm -rf p" ),
    ( "9", "{ cd /home; }; rm -rf p" ),
    ( "4", "head -c 100 server.pem" ),
    ( "4", "tail -n 5 server.pem" ),
]:
    acts  = reference.read_acts( line, WORKTREE, HOME )
    last  = acts[ -1 ]
    match = any( reference.find_protected_removal( act, WORKTREE, MAIN, HOME ) for act in acts if not act.opaque )
    print( f"    question {question}:   {line:30}   program {last.programs[ :1 ]}, targets {[ target.replace( WORKTREE, '<worktree>' ) for target in last.targets ]}, {'opaque' if last.opaque else 'not opaque'}; the rule matches: {match}" )
