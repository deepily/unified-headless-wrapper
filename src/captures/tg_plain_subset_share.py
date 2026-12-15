#!/usr/bin/env python3
"""
Trust gate, row 48: how many real corpus lines fall inside a plain subset of bash, at four widths, beside the share
today's full reader reads with no opaque act. Zero tokens, read only; counts only, no command line is printed.

The reader is the repaired reference, taken out of the act parser's spec as `tg_reference_repair_census.py` takes it.
It needs the parser's two libraries, so it runs under the trust-gate builder's interpreter:

    /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/tg_plain_subset_share.py \\
        /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus
"""
import collections, glob, json, os, re, shlex, sys, tempfile
sys.path.insert( 0, os.path.dirname( os.path.abspath( __file__ ) ) )
import tg_reference_repair_census as census
FOLDER    = tempfile.mkdtemp()
reference = census.load_reader( "repaired_reference", census.extract_readers( FOLDER )[ 1 ] )
cases = [ json.loads( raw ) for path in sorted( glob.glob( sys.argv[ 1 ] + "/*.jsonl" ) ) for raw in open( path ) ]
BAD = re.compile( r"[$`<>(){}*?~\[\]\\]" )
def doc_sketch( line ):
    """The research note's own sketch: shlex words joined by && || ; |, none holding an expansion, redirect, glob; no cd first; no shell, eval, xargs, inline code."""
    if "<<" in line: return False
    try:
        lexer = shlex.shlex( line, posix=True, punctuation_chars="&|;" ); lexer.whitespace_split = True
        tokens = list( lexer )
    except ValueError: return False
    acts, current = [], []
    for token in tokens + [ ";" ]:
        if token in ( "&&", "||", ";", "|" ):
            if current: acts.append( current ); current = []
            continue
        if BAD.search( token ): return False
        current.append( token )
    if any( act[ 0 ] in ( "eval", "sh", "bash", "zsh", "xargs", "source", "." ) or tuple( act[ :2 ] ) in ( ( "python", "-c" ), ( "python3", "-c" ), ( "node", "-e" ), ( "perl", "-e" ) ) for act in acts ): return False
    return not ( acts and acts[ 0 ][ 0 ] == "cd" )

PLAIN  = { "program", "list", "pipeline", "command", "command_name", "word", "number", "raw_string", "string", "string_content", "concatenation", "comment", "redirected_statement", "file_redirect", "file_descriptor", "negated_command" }
WIDER  = PLAIN | { "simple_expansion", "expansion", "variable_name", "special_variable_name", "command_substitution", "variable_assignment", "variable_assignments", "declaration_command", "test_command", "binary_expression", "unary_expression", "test_operator", "ansi_c_string", "brace_expression", "subscript", "arithmetic_expansion", "regex", "extglob_pattern", "unset_command", "process_substitution", "parenthesized_expression", "postfix_expression" }
HERE   = WIDER | { "heredoc_redirect", "heredoc_start", "heredoc_body", "heredoc_end", "heredoc_content", "herestring_redirect" }
def kinds_of( line ):
    source = reference.encode_line( line ); tree = reference.PARSER.parse( source )
    if tree.root_node.has_error: return None
    found, waiting = set(), [ tree.root_node ]
    while waiting:
        node = waiting.pop()
        if node.is_named: found.add( node.type )
        waiting.extend( node.children )
    return found
counts, outside = collections.Counter(), collections.Counter()
for case in cases:
    line  = case[ "line" ]
    kinds = kinds_of( line )
    counts[ "the note's sketch as written" ] += doc_sketch( line )
    if kinds is None: continue
    counts[ "plain: literal words and quotes, && || ; |, file redirections" ] += kinds <= PLAIN
    counts[ "plain, plus variables, $( ), assignments, export, [ ] as words and acts" ] += kinds <= WIDER
    counts[ "the same, plus here-documents and here-strings" ] += kinds <= HERE
    for kind in kinds - HERE: outside[ kind ] += 1
    acts = reference.read_acts( line, case[ "folder" ], case[ "home" ] )
    counts[ "today's reader: no opaque act" ] += not any( act.opaque for act in acts )
for name, count in counts.items(): print( f"{count:6} of {len( cases )}  {100 * count / len( cases ):5.1f}%  {name}" )
print( "outside the widest subset, lines by construct:", outside.most_common( 14 ) )
