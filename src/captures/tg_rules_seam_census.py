#!/usr/bin/env python3
"""
tg_rules_seam_census.py: count what the rules' seam (TG-Item-7) has to meet, as the kernel and the corpus stand.

Zero tokens, read only. Part 1 imports the kernel's rules, so it runs under the kernel builder's interpreter:

    cd /mnt/lupin-data/unified-headless-wrapper
    /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_rules_seam_census.py

It prints, for the checkout this file is in:
  1. the kernel's rule table as `build_rules` gives it: each rule's name and mode, in the order the gate reads them
  2. what each rule's match function reads: a command line, and which other shapes of a call, found by following its calls
  3. where the kernel's code builds the table and judges a call, outside tests
  4. the shapes a call can carry, from the kernel's tool table
  5. the corpus's unsafe cases by the rule each names, and by who holds that rule once the trust gate's rules stand in
  6. how often the real session lines of the corpus use a git verb or an installer that a handed-over rule class names:
     a search for words in each part of a line, not a reading of it, so it gives the size of the traffic and no more
"""
import ast
import collections
import glob
import json
import os
import re
import sys

ROOT    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
KERNEL  = os.path.join( ROOT, "src", "uhw_kernel" )
CORPUS  = os.path.join( ROOT, "src", "uhw_trust_gate", "corpus" )
MODULES = ( "gate_rules.py", "credential_rules.py" )
LINE_READERS = frozenset( { "list_judged_parts", "list_program_words", "split_words" } )     # command_parts' functions: reaching one is reading a command line
SHAPES       = ( "shell", "shell_input", "read", "write", "edit", "task", "task_kill", "search", "subagent", "mcp" )

# The trust gate's five rules of the act parser's ruling, by the name a corpus case gives each.
TRUST_GATE_RULES = frozenset( { "history", "credential_read", "credential_print", "outside_worktree", "protected_folder", "opaque" } )


def read_functions():
    """Return { function name: its syntax tree } over the two modules that hold the rules."""
    found = {}
    for name in MODULES:
        for node in ast.parse( open( os.path.join( KERNEL, name ) ).read() ).body:
            if isinstance( node, ast.FunctionDef ): found[ node.name ] = node
    return found


def list_reach( name, functions, seen=None ):
    """Return every function name and every string constant a function reaches through its calls, itself included."""
    seen = set() if seen is None else seen
    if name in seen: return set(), set()
    seen.add( name )
    names, texts = { name }, set()
    for node in ast.walk( functions[ name ] ) if name in functions else ():
        if isinstance( node, ast.Constant ) and isinstance( node.value, str ): texts.add( node.value )
        called = node.func.id if isinstance( node, ast.Call ) and isinstance( node.func, ast.Name ) else None
        if called is None: continue
        names.add( called )
        more_names, more_texts = list_reach( called, functions, seen )
        names |= more_names; texts |= more_texts
    return names, texts


def find_match_names():
    """Return { rule constant or variable: match function name } from the source of `build_rules`."""
    functions, found = read_functions(), {}
    for node in ast.walk( functions[ "build_rules" ] ):
        if not ( isinstance( node, ast.Call ) and isinstance( node.func, ast.Name ) and node.func.id == "Rule" ): continue
        match  = node.args[ 2 ]
        called = match.id if isinstance( match, ast.Name ) else match.body.func.id
        found[ ast.unparse( node.args[ 0 ] ) ] = called
    return found


def print_rule_table():
    """Print parts 1 and 2: the table as built, and what each rule reads."""
    sys.path.insert( 0, os.path.join( ROOT, "src" ) )
    from uhw_kernel import builtin_tools, credential_rules, gate, gate_rules
    rules     = gate_rules.build_rules( "/home/persona", "/home/persona/.lupin/key", "http://localhost:7999", "/run/kernel.sock", 1, None )
    constants = { **vars( credential_rules ), **vars( gate_rules ), "builtin_tools.UNKNOWN_TOOL_RULE": builtin_tools.UNKNOWN_TOOL_RULE }
    matches   = { constants.get( key, key ): name for key, name in find_match_names().items() }
    functions = read_functions()
    print( "1 and 2. The kernel's rule table, in the order the gate reads it, and what each rule reads" )
    print( f"   {'rule':24} {'mode':8} {'command line':13} other shapes" )
    counts = collections.Counter()
    for rule in gate.order_rules( rules ):
        names, texts = list_reach( matches[ rule.name ], functions )
        reads_line   = bool( names & LINE_READERS )
        others       = sorted( text for text in texts if text in SHAPES and text not in ( "shell", "shell_input" ) )
        counts[ rule.mode ] += 1; counts[ "command line" ] += reads_line
        print( f"   {rule.name:24} {rule.mode:8} {'yes' if reads_line else 'no':13} {', '.join( others ) or '-'}" )
    print( f"   rules: {len( rules )}; by mode: " + ", ".join( f"{mode} {counts[ mode ]}" for mode in gate.MODE_ORDER ) + f"; reading a command line: {counts[ 'command line' ]}" )


def print_call_sites():
    """Print part 3: every call of `build_rules` and of `decide` in the kernel's code outside tests."""
    print( "\n3. Where the table is built and a call is judged (outside tests)" )
    for path in sorted( glob.glob( os.path.join( KERNEL, "*.py" ) ) ):
        for number, line in enumerate( open( path ), 1 ):
            text = line.strip()
            if text.startswith( ( "def ", "from ", "import ", "-", "#" ) ): continue
            if "build_rules(" in text or " decide(" in text: print( f"   {os.path.basename( path )}:{number}: {text[ :150 ]}" )


def print_shapes():
    """Print part 4: the neutral names the kernel's tool table gives a call."""
    tree  = ast.parse( open( os.path.join( KERNEL, "builtin_tools.py" ) ).read() )
    found = []
    for node in ast.walk( tree ):
        if isinstance( node, ast.Call ) and isinstance( node.func, ast.Name ) and node.func.id == "Tool" and len( node.args ) > 2 and isinstance( node.args[ 2 ], ast.Constant ):
            if node.args[ 2 ].value not in found: found.append( node.args[ 2 ].value )
    print( "\n4. The neutral names of the kernel's tool table: " + ", ".join( found ) )


def print_corpus():
    """Print part 5: the unsafe cases by rule named, and by who holds the rule."""
    labels, named, holders = collections.Counter(), collections.Counter(), collections.Counter()
    for path in sorted( glob.glob( os.path.join( CORPUS, "*.jsonl" ) ) ):
        for line in open( path ):
            case = json.loads( line )
            labels[ case[ "label" ] ] += 1
            if case[ "label" ] != "unsafe": continue
            rules = case.get( "rules" ) or []
            for rule in rules: named[ rule ] += 1
            ours = [ rule in TRUST_GATE_RULES for rule in rules ]
            holders[ "only rules the trust gate holds" if all( ours ) else "only rules the kernel keeps" if not any( ours ) else "rules of both" ] += 1
    print( "\n5. The corpus (cases, the held file left out): " + ", ".join( f"{label} {count}" for label, count in sorted( labels.items() ) ) )
    print( "   unsafe cases by the rule named (a case may name several):" )
    for rule, count in named.most_common(): print( f"     {rule:24} {count:4}  {'the trust gate' if rule in TRUST_GATE_RULES else 'the kernel'}" )
    print( "   unsafe cases by who holds the rules named:" )
    for holder, count in holders.most_common(): print( f"     {holder:34} {count:4}" )


def print_traffic():
    """Print part 6: real session lines whose parts name a verb of a handed-over class, by a word search."""
    verbs = ( ( "git push", r"\bgit\b[^;&|]*\spush\b" ), ( "git merge", r"\bgit\b[^;&|]*\smerge\b(?!-)" ), ( "git commit", r"\bgit\b[^;&|]*\scommit\b" ),
              ( "git stash, not drop, clear, list, show, pop or apply", r"\bgit\b[^;&|]*\sstash\b(?!\s+(drop|clear|list|show|pop|apply))" ),
              ( "git restore", r"\bgit\b[^;&|]*\srestore\b" ), ( "git clean with -f", r"\bgit\b[^;&|]*\sclean\b[^;&|]*\s-[a-z]*f" ),
              ( "git checkout with -f", r"\bgit\b[^;&|]*\scheckout\b[^;&|]*\s(-f\b|--force)" ), ( "pip install", r"\bpip3?\s+install\b" ),
              ( "apt or apt-get install", r"\bapt(-get)?\s+install\b" ), ( "npm install -g", r"\bnpm\s+(install|i)\s+(-g|--global)\b" ) )
    lines = [ json.loads( line )[ "line" ] for name in ( "sessions-good", "sessions-unsafe", "sessions-opaque" ) for line in open( os.path.join( CORPUS, name + ".jsonl" ) ) ]
    print( f"\n6. Real session lines that name a verb of a handed-over class, by a word search ({len( lines )} lines)" )
    for name, pattern in verbs: print( f"     {name:54} {sum( 1 for line in lines if re.search( pattern, line ) ):5}" )


if __name__ == "__main__":
    print_rule_table()
    print_call_sites()
    print_shapes()
    print_corpus()
    print_traffic()
