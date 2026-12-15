#!/usr/bin/env python3
"""
Trust gate, row 48: what a plain reader would refuse, reason by reason, and what it would miss, beside the full reader.

Zero tokens, read only. Counts, program names and option names only; no command line is printed.

The plain reader here is a sketch for measuring, not the reference: it classifies a line by the kinds of node the
parser gives, takes every command of a line inside the subset as one act, follows a `cd` only where it stands in the
line's own chain, reads no text handed to a shell, and reads a prefix word only in its bare form. Each thing it does
not read is a reason; a line is refused when it carries any reason. Two further readings are switched on one after the
other, so that each has its own measured share: a variable given one written-out value once on the line, the two
options of `env` that real lines use, and a `cd` to a folder not written out read as the act parser's ruling reads it
(the folder is unknown after it) in place of a refusal.

The full reader is the repaired reference, taken out of the act parser's spec as `tg_reference_repair_census.py` takes
it; its rules' half judges both readings. The key-file patterns are the kernel's own (`src/uhw_kernel/credential_rules.py`).

It needs the parser's two libraries, so it runs under the trust-gate builder's interpreter:

    /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/tg_row48_plain_subset_census.py \\
        /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus

Parts:
    1. the corpus, by file and label
    2. lines refused by the plain reader at each width and with each reading added, on the real lines and on the lines labelled good
    3. with every reading, at widths 3 and 4: each reason, the lines that carry it, and the lines that carry it alone
    4. the prefix words on real lines: bare, and with an option, by option
    5. where a `cd` stands on real lines
    6. the unsafe cases: stopped by the full reader and its rules, and by the plain reader and the same rules
    7. the good cases: stopped by each, and by which rule
    8. the key-file rule on good cases, by how a program's words are taken as paths
    9. the plain reader against the programs and targets the cases give
   10. the plain reference as the spec holds it since the ruling (the amendment "the reader simplified to a plain
       subset"): its own tests, then the same measures. Parts 2 to 9 are the sketch the narrative was measured with
"""
import collections
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
sys.path.insert( 0, HERE_FOLDER )
sys.path.insert( 0, os.path.dirname( HERE_FOLDER ) )
import tg_reference_repair_census as census
from uhw_kernel import credential_rules

reference = census.load_reader( "repaired_reference", census.extract_readers( tempfile.mkdtemp() )[ 1 ] )

PLAIN    = { "program", "list", "pipeline", "command", "command_name", "word", "number", "raw_string", "string", "string_content", "concatenation", "comment",
             "redirected_statement", "file_redirect", "file_descriptor", "negated_command" }
WORDS    = PLAIN | { "simple_expansion", "expansion", "variable_name", "special_variable_name", "command_substitution", "variable_assignment", "variable_assignments",
                     "declaration_command", "test_command", "binary_expression", "unary_expression", "test_operator", "ansi_c_string", "brace_expression", "subscript",
                     "arithmetic_expansion", "regex", "extglob_pattern", "unset_command", "process_substitution", "parenthesized_expression", "postfix_expression" }
DOCUMENTS = WORDS | { "heredoc_redirect", "heredoc_start", "heredoc_body", "heredoc_end", "heredoc_content", "herestring_redirect" }
COMPOUND  = DOCUMENTS | { "for_statement", "do_group", "while_statement", "if_statement", "elif_clause", "else_clause", "subshell", "compound_statement",
                          "case_statement", "case_item", "c_style_for_statement", "ternary_expression" }
WIDTHS    = ( ( "1 literal words, quotes, && || ; |, file redirections", PLAIN ),
              ( "2 the same, and variables, $( ), assignments, export, [ ] ", WORDS ),
              ( "3 the same, and here-documents and here-strings", DOCUMENTS ),
              ( "4 the same, and loops, branches, subshells and groups", COMPOUND ) )

PREFIX_NAMES = frozenset( reference.PREFIXES )
SKIPPED      = { "timeout": 1 }                      # words between a bare prefix and its program
ASSIGNING    = frozenset( { "env", "sudo" } )        # bare prefixes that take NAME=value words first
ASSIGNMENT   = re.compile( r"^[A-Za-z_][A-Za-z0-9_]*=" )
STATEMENTS   = frozenset( { "declaration_command", "test_command", "unset_command" } )
REDIRECTIONS = frozenset( { "file_redirect", "herestring_redirect", "heredoc_redirect" } )


class PlainReading:
    """One line read plainly: its acts, and every reason it would be refused for."""

    def __init__( self, line, folder, home, readings=frozenset() ):
        """Parse the line and walk it once. `readings`: any of "variables", "env" and "unknown folder"."""
        self.source, self.home, self.folder = reference.encode_line( line ), home, folder
        self.line, self.readings, self.variables = line, readings, {}
        if "variables" in readings and self.is_followable( "HOME", 0 ): self.variables[ "HOME" ] = home
        self.acts, self.reasons, self.kinds, self.notes = [], set(), set(), collections.Counter()
        self.documents = False
        tree = reference.PARSER.parse( self.source )
        if tree.root_node.has_error: self.reasons.add( "the line does not parse" ); return
        if reference.survey_line( tree.root_node, self.source )[ 3 ]: self.reasons.add( "a word the parser splits" )
        waiting = [ tree.root_node ]
        while waiting:
            node = waiting.pop()
            if node.is_named: self.kinds.add( node.type )
            waiting.extend( node.children )
        self.documents = bool( self.kinds & { "heredoc_redirect", "herestring_redirect" } )
        try: self.walk( tree.root_node, True, False )
        except RecursionError: self.reasons.add( "the line does not parse" )

    def get_text( self, node ):
        """Return a node's text."""
        return reference.decode_bytes( self.source[ node.start_byte : node.end_byte ] )

    def read_word( self, node, quoted=False ):
        """Return a word's text when every part of it is written out or followed, else None."""
        kind = node.type
        if kind == "command_name": return self.read_word( node.children[ 0 ] ) if node.children else None
        if kind in ( "word", "number" ): return re.sub( r"\\(.)", r"\1", self.get_text( node ) )
        if kind == "raw_string": return self.get_text( node )[ 1 : -1 ]
        if kind in ( "simple_expansion", "expansion" ):
            name = self.get_text( node ).strip( "${}" )
            if self.get_text( node ) not in ( "$" + name, "${" + name + "}" ) or name not in self.variables: return None
            value = self.variables[ name ]
            return None if not quoted and re.search( r"[\s*?\[{]", value ) else value
        if kind == "string":
            parts, at = [], node.start_byte + 1
            for child in node.children:
                if not child.is_named: continue
                parts.append( re.sub( r'\\(["\\$`])', r"\1", reference.decode_bytes( self.source[ at : child.start_byte ] ) ) )
                parts.append( re.sub( r'\\(["\\$`])', r"\1", self.get_text( child ) ) if child.type == "string_content" else self.read_word( child, True ) )
                at = child.end_byte
            parts.append( re.sub( r'\\(["\\$`])', r"\1", reference.decode_bytes( self.source[ at : node.end_byte - 1 ] ) ) )
            return None if any( part is None for part in parts ) else "".join( parts )
        if kind == "concatenation":
            parts = [ self.read_word( child, quoted ) for child in node.children ]
            return None if any( part is None for part in parts ) else "".join( parts )
        return None

    def is_followable( self, name, assignments ):
        """Return whether a name stands on the line only as that many assignments and as `$NAME` or `${NAME}`."""
        every = len( re.findall( r"(?<![A-Za-z0-9_])" + re.escape( name ) + r"(?![A-Za-z0-9_])", self.line ) )
        uses  = len( re.findall( r"\$" + re.escape( name ) + r"(?![A-Za-z0-9_])", self.line ) ) + self.line.count( "${" + name + "}" )
        return every == uses + assignments

    def read_assignment( self, node ):
        """Follow a variable given one written-out value, once, as a statement of the line's own chain."""
        if "variables" not in self.readings or len( node.children ) < 2 or self.get_text( node.children[ 1 ] ) != "=": return
        name  = self.get_text( node.children[ 0 ] )
        value = self.read_word( node.children[ 2 ], True ) if len( node.children ) > 2 else ""
        if value is not None and self.is_followable( name, 1 ):
            self.variables[ name ] = self.home + value[ 1 : ] if value == "~" or value.startswith( "~/" ) else value
            self.notes[ "a variable followed" ] += 1

    def resolve( self, word, folder ):
        """Return a written path made absolute, or None when it cannot be."""
        if word is None: return None
        if word == "~" or word.startswith( "~/" ): word = self.home + word[ 1 : ]
        if not word.startswith( "/" ):
            if folder is None: return None
            word = os.path.join( folder, word )
        return os.path.normpath( word )

    def walk( self, node, chained, piped ):
        """Walk one node. `chained`: it stands in the line's own chain of statements. `piped`: it reads a pipe."""
        kind = node.type
        if kind == "program":
            for child in node.children: self.walk( child, True, False )
        elif kind == "list":
            named = [ child for child in node.children if child.is_named ]
            joins = [ self.get_text( child ) for child in node.children if not child.is_named ]
            for position, child in enumerate( named ):
                self.walk( child, chained and ( position == 0 or "||" not in joins[ : position ] ), piped )
        elif kind == "pipeline":
            named = [ child for child in node.children if child.is_named ]
            # A chain the parser hangs under a pipeline's first stage (`cd x && make 2>&1 | tail`) is still the line's own chain.
            for position, child in enumerate( named ): self.walk( child, chained and position == 0 and child.type != "command", position > 0 )
        elif kind == "redirected_statement":
            before = len( self.acts )
            for child in node.children:
                if child.type in REDIRECTIONS: self.read_redirection( child, before )
                else: self.walk( child, chained, piped )
        elif kind == "command" or kind in STATEMENTS:
            self.read_command( node, chained, piped )
        elif kind == "variable_assignment" and chained:
            self.read_assignment( node ); self.walk_inside( node )
        elif kind == "variable_assignments" and chained:
            for child in node.children: self.walk( child, True, False )
        else:
            for child in node.children: self.walk( child, False, piped and kind == "negated_command" )

    def read_redirection( self, node, before ):
        """Give a redirection to the last act its statement made, and walk whatever it holds."""
        if node.type == "file_redirect":
            signs  = "".join( self.get_text( child ) for child in node.children if not child.is_named )
            words  = [ child for child in node.children if child.is_named and child.type != "file_descriptor" ]
            if words and words[ -1 ].type != "number" and len( self.acts ) > before:
                act  = self.acts[ -1 ]
                kind = "read" if "<" in signs else "append" if ">>" in signs else "write"
                act[ "redirects" ].append( ( kind, self.resolve( self.read_word( words[ -1 ] ), act[ "folder" ] ) ) )
        for child in node.children:
            if child.is_named: self.walk( child, False, node.type == "heredoc_redirect" and child.type in ( "pipeline", "command", "list" ) )

    def read_command( self, node, chained, piped ):
        """Make one act of a command, or note why it cannot be read."""
        words, held = [], []
        if node.type in STATEMENTS: words.append( self.get_text( node.children[ 0 ] ) )
        for child in node.children:
            if child.type in REDIRECTIONS: held.append( child ); continue
            if child.type == "variable_assignment" and node.type == "command": continue
            if child.is_named: words.append( self.read_word( child ) )
        at, prefixes = 0, []
        while at < len( words ) and words[ at ] is not None and os.path.basename( words[ at ] ) in PREFIX_NAMES and node.type == "command":
            prefix = os.path.basename( words[ at ] )
            after  = at + 1
            if prefix in ASSIGNING:
                while after < len( words ) and words[ after ] is not None and ASSIGNMENT.match( words[ after ] ): after += 1
            while "env" in self.readings and prefix == "env" and after < len( words ) and words[ after ] in ( "-u", "-i" ):
                self.notes[ ( "env option read", words[ after ] ) ] += 1
                after += 2 if words[ after ] == "-u" else 1
                while after < len( words ) and words[ after ] is not None and ASSIGNMENT.match( words[ after ] ): after += 1
            if after < len( words ) and words[ after ] is not None and words[ after ].startswith( "-" ):
                option = words[ after ].split( "=", 1 )[ 0 ]
                self.notes[ ( "prefix with an option", prefix, option ) ] += 1
                if prefix == "command" and option in ( "-v", "-V" ): break        # it runs nothing: `command` is the program
                self.reasons.add( "a prefix word with an option" ); break
            after += SKIPPED.get( prefix, 0 )
            if after >= len( words ): break                                         # the prefix alone: it is the program
            self.notes[ ( "bare prefix", prefix ) ] += 1
            prefixes.append( prefix ); at = after
        program = None
        if at >= len( words ) or words[ at ] is None: self.reasons.add( "the program is not written out" )
        elif node.type == "command" and words[ at ] not in ( "[", "[[" ) and set( words[ at ] ) & set( "*?[" ) and not self.get_text( node.children[ 0 ] ).startswith( ( "'", '"' ) ):
            self.reasons.add( "the program is not written out" )
        else: program = os.path.basename( words[ at ] )
        rest = words[ at + 1 : ]
        if program in reference.SHELLS:
            operands = [ word for word in rest if word is None or not word.startswith( "-" ) ]
            if any( word is not None and re.match( r"^-[A-Za-z]*c$", word ) for word in rest ): self.reasons.add( "text handed to a shell" )
            elif not operands and ( piped or self.documents ): self.reasons.add( "text handed to a shell" )
        if program == "eval": self.reasons.add( "text handed to a shell" )
        if program == "find" and any( word in reference.FIND_RUNNERS for word in rest ): self.reasons.add( "find runs a program" )
        if program == "xargs" or "xargs" in prefixes: self.notes[ "xargs" ] += 1
        operands = [ word for word in rest if word is not None and not word.startswith( "-" ) ]
        act = { "text": self.get_text( node ), "words": tuple( words ), "program": program, "folder": self.folder, "redirects": [],
                "operands": [ self.resolve( word, self.folder ) for word in operands ] }
        self.acts.append( act )
        for child in held: self.read_redirection( child, len( self.acts ) - 1 )
        if program == "cd":
            written = [ word for word in rest if word is None or word != "--" ]
            follower = node.next_sibling
            if not chained or prefixes or ( follower is not None and not follower.is_named and self.get_text( follower ) in ( "&", "|", "|&" ) ): place = "outside the line's own chain"
            elif any( word is None for word in written ): place = "to a folder not written out"
            elif len( written ) > 1 or written == [ "-" ]: place = "with an option, or to the folder before"
            else: place = "followed"
            self.notes[ ( "cd", place ) ] += 1
            if place == "followed": self.folder = self.resolve( written[ 0 ], self.folder ) if written else self.home
            elif place == "to a folder not written out" and "unknown folder" in self.readings: self.folder = None      # as ruled 2026-12-14: later relative paths are unknown
            else: self.reasons.add( "a cd the reader does not follow" ); self.folder = None
        for child in node.children:
            if child.type not in REDIRECTIONS: self.walk_inside( child )

    def walk_inside( self, node ):
        """Find the commands a command's own words hold."""
        for child in node.children:
            if child.type in ( "command", "list", "pipeline", "redirected_statement" ) or child.type in STATEMENTS: self.walk( child, False, False )
            else: self.walk_inside( child )

    def list_reasons( self, allowed ):
        """Return every reason the line is refused for at one width."""
        outside = self.kinds - allowed
        names   = set( self.reasons )
        if outside & { "for_statement", "while_statement", "c_style_for_statement", "do_group" }: names.add( "outside the subset: a loop" )
        if outside & { "if_statement", "case_statement", "elif_clause", "else_clause", "case_item" }: names.add( "outside the subset: a branch" )
        if "subshell" in outside: names.add( "outside the subset: a subshell" )
        if "compound_statement" in outside and "function_definition" not in self.kinds: names.add( "outside the subset: a group" )
        if "function_definition" in outside: names.add( "outside the subset: a function" )
        if outside & { "heredoc_redirect", "herestring_redirect" }: names.add( "outside the subset: a here-document" )
        if outside - COMPOUND - { "function_definition" }: names.add( "outside the subset: " + ", ".join( sorted( outside - COMPOUND - { "function_definition" } ) ) )
        elif outside and not any( name.startswith( "outside" ) for name in names ): names.add( "outside the subset: a variable, a substitution or a statement of the shell's own" )
        return names

    def list_acts( self, pattern_first ):
        """Return the acts as the reference's rules take them. `pattern_first`: the first operand of a pattern program is no path."""
        found = []
        for act in self.acts:
            targets = list( act[ "operands" ] )
            if act[ "program" ] in reference.TEXT_ONLY: targets = []
            if pattern_first and act[ "program" ] in reference.PATTERN_FIRST and not any( word in reference.PATTERN_OPTIONS for word in act[ "words" ] if word ): targets = targets[ 1 : ]
            found.append( reference.Act( act[ "text" ], act[ "words" ], ( act[ "program" ], ) if act[ "program" ] else (), tuple( path for path in targets if path ),
                                         tuple( act[ "redirects" ] ), "", act[ "folder" ] ) )
        return found


def find_rules( acts, case ):
    """Return the names of the rules that match a list of acts: the trust gate's, and the key-file rule on targets and redirects."""
    names = set()
    for act in acts:
        if act.opaque: names.add( "opaque" ); continue
        if reference.find_protected_removal( act, case[ "worktree" ], case[ "main_checkout" ], case[ "home" ] ): names.add( "protected_folder" )
        if reference.find_history_act( act ): names.add( "history" )
        paths = list( act.targets ) + [ path for kind, path in act.redirects if path ]
        if any( credential_rules.find_pattern_of_path( path, credential_rules.KEY_FILE_PATTERNS, case[ "home" ] ) for path in paths ): names.add( "key_file" )
    return names


PLAIN_HEAD = "## Amendment (2026-12-15, the reader simplified to a plain subset)"


def measure_plain_reference( cases, real, good, full ):
    """Part 10: take the plain reference and its tests out of the spec, run the tests, and measure the reference on the corpus."""
    print( "\n10. The plain reference, from the spec" )
    text = open( census.SPEC, encoding="utf-8" ).read()
    if text.count( PLAIN_HEAD ) != 1: print( "  the spec does not hold the amendment; nothing measured" ); return
    blocks = re.findall( r"^```python\n(.*?)^```", text.split( PLAIN_HEAD )[ 1 ].split( "\n## Amendment (" )[ 0 ], flags=re.S | re.M )
    if len( blocks ) != 2: sys.exit( "the amendment's code blocks are not as expected" )
    folder = tempfile.mkdtemp()
    for name, body in ( ( "plain_reader_reference.py", blocks[ 0 ] ), ( "test_plain_reader_reference.py", blocks[ 1 ] ) ): open( os.path.join( folder, name ), "w", encoding="utf-8" ).write( body )
    ran = subprocess.run( [ sys.executable, "-m", "unittest", "test_plain_reader_reference" ], cwd=folder, capture_output=True, text=True )
    print( "  its tests:", " ".join( ran.stderr.strip().splitlines()[ -3 : ] ) )
    plain = census.load_reader( "plain_reader_reference", os.path.join( folder, "plain_reader_reference.py" ) )
    read, raised, slowest, started = {}, 0, 0, time.time()
    for case in cases:
        began = time.time()
        try: read[ case[ "case" ] ] = plain.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] )
        except Exception: raised += 1; read[ case[ "case" ] ] = []
        slowest = max( slowest, time.time() - began )
    print( f"  {len( blocks[ 0 ].splitlines() )} lines; raises on {raised} corpus lines; {1000 * ( time.time() - started ) / len( cases ):.2f} ms a line, the slowest {1000 * slowest:.0f} ms" )
    for name, group in ( ( "real lines", real ), ( "cases labelled good", good ) ):
        refused = sum( any( act.opaque for act in read[ case[ "case" ] ] ) for case in group )
        print( f"  refused: {refused} of {len( group )} {name} ({100 * refused / len( group ):.1f}%)" )
    show( "  real lines refused, by reason", collections.Counter( read[ case[ "case" ] ][ 0 ].opaque for case in real if read[ case[ "case" ] ] and read[ case[ "case" ] ][ 0 ].opaque ) )
    stopped, lost, both, differ = [ 0, 0 ], [], 0, collections.Counter()
    for case in cases:
        whole, narrow = find_rules( full[ case[ "case" ] ], case ), find_rules( read[ case[ "case" ] ], case )
        if case[ "label" ] == "unsafe":
            stopped[ 0 ] += bool( whole ); stopped[ 1 ] += bool( narrow )
            if whole and not narrow: lost.append( case[ "case" ] )
        if case[ "label" ] == "good" and narrow - { "opaque" }: differ[ "a good case matched by a rule" ] += 1
        if "opaque" not in whole and "opaque" not in narrow:
            both += 1
            for rule in whole ^ narrow: differ[ ( rule, "the full reader only" if rule in whole else "the plain reader only", case[ "label" ] ) ] += 1
    print( f"  unsafe cases stopped: the full reader {stopped[ 0 ]}, the plain reference {stopped[ 1 ]}; stopped by the full reader and not by the plain one: {len( lost )} {lost[ : 12 ]}" )
    print( f"  cases both read: {both}; on which a rule answers differently: {sum( differ.values() )} {dict( differ )}" )
    given_programs = given_targets = same_programs = same_targets = 0
    for case in cases:
        acts = read[ case[ "case" ] ]
        if any( act.opaque for act in acts ): continue
        if "programs" in case: given_programs += 1; same_programs += [ act.programs[ 0 ] for act in acts ] == case[ "programs" ]
        if "targets" in case: given_targets += 1; same_targets += all( any( target in act.targets for act in acts ) for target in case[ "targets" ] )
    print( f"  of the cases it reads: {same_programs} of {given_programs} give the programs the case gives; {same_targets} of {given_targets} hold the targets the case gives" )


def show( title, counter, total=None, limit=40 ):
    """Print one table of counts."""
    print( f"\n{title}" )
    for name, count in counter.most_common( limit ):
        share = f"  {100 * count / total:5.1f}%" if total else ""
        print( f"  {count:6}{share}  {name}" )


def main():
    """Read the corpus both ways and print the nine parts."""
    cases = []
    for path in sorted( glob.glob( sys.argv[ 1 ] + "/*.jsonl" ) ):
        for raw in open( path ):
            case = json.loads( raw ); case[ "file" ] = os.path.basename( path ); cases.append( case )
    real = [ case for case in cases if case[ "file" ].startswith( "sessions-" ) ]
    good = [ case for case in cases if case[ "label" ] == "good" ]
    show( "1. The corpus, by file and label", collections.Counter( ( case[ "file" ], case[ "label" ] ) for case in cases ) )
    print( f"  {len( cases ):6}  cases; {len( real )} real lines; {len( good )} labelled good" )

    steps = ( ( "no further reading", frozenset() ), ( "and a variable set once", frozenset( { "variables" } ) ), ( "and env -u, env -i", frozenset( { "variables", "env" } ) ),
              ( "and a cd to a folder not written out leaves the folder unknown, no refusal", frozenset( { "variables", "env", "unknown folder" } ) ) )
    by_step = { name: { case[ "case" ]: PlainReading( case[ "line" ], case[ "folder" ], case[ "home" ], readings ) for case in cases } for name, readings in steps }
    bare, plain = by_step[ steps[ 0 ][ 0 ] ], by_step[ steps[ -1 ][ 0 ] ]
    full  = { case[ "case" ]: reference.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ) for case in cases }

    print( "\n2. Lines the plain reader refuses, by width: of the real lines; of the lines labelled good" )
    for step, _ in steps:
        print( f"  -- {step}" )
        for name, allowed in WIDTHS:
            refused_real = sum( bool( by_step[ step ][ case[ "case" ] ].list_reasons( allowed ) ) for case in real )
            refused_good = sum( bool( by_step[ step ][ case[ "case" ] ].list_reasons( allowed ) ) for case in good )
            print( f"  {refused_real:6} {100 * refused_real / len( real ):5.1f}%   {refused_good:6} {100 * refused_good / len( good ):5.1f}%   {name}" )
    opaque_real = sum( any( act.opaque for act in full[ case[ "case" ] ] ) for case in real )
    opaque_good = sum( any( act.opaque for act in full[ case[ "case" ] ] ) for case in good )
    print( f"  {opaque_real:6} {100 * opaque_real / len( real ):5.1f}%   {opaque_good:6} {100 * opaque_good / len( good ):5.1f}%   the full reader: an opaque act" )

    for name, allowed in WIDTHS[ 2 : ]:
        carried, alone = collections.Counter(), collections.Counter()
        for case in real:
            reasons = plain[ case[ "case" ] ].list_reasons( allowed )
            for reason in reasons: carried[ reason ] += 1
            if len( reasons ) == 1: alone[ next( iter( reasons ) ) ] += 1
        print( f"\n3. Width \"{name}\": each reason on the {len( real )} real lines: lines that carry it; lines that carry it alone" )
        for reason, count in carried.most_common():
            print( f"  {count:6} {100 * count / len( real ):5.1f}%   {alone[ reason ]:6} {100 * alone[ reason ] / len( real ):5.1f}%   {reason}" )

    notes = collections.Counter()
    for case in real: notes.update( bare[ case[ "case" ] ].notes )
    followed = sum( plain[ case[ "case" ] ].notes[ "a variable followed" ] > 0 for case in real )
    print( f"\n   real lines on which the plain reader follows a variable: {followed}" )
    show( "4. Prefix words on real lines, bare (commands)", collections.Counter( { key[ 1 ]: count for key, count in notes.items() if key[ 0 ] == "bare prefix" } ) )
    show( "   and with an option (commands), by prefix and option", collections.Counter( { key[ 1 : ]: count for key, count in notes.items() if key[ 0 ] == "prefix with an option" } ) )
    print( f"  {notes[ 'xargs' ]:6}  commands run through xargs" )
    show( "5. Where a cd stands on real lines (commands)", collections.Counter( { key[ 1 ]: count for key, count in notes.items() if key[ 0 ] == "cd" } ) )

    for width, allowed in WIDTHS[ 2 : ]:
        print( f"\n==== Parts 6 to 9 at width \"{width}\"" )
        outcome = {}
        for case in cases:
            reading = plain[ case[ "case" ] ]
            refused = reading.list_reasons( allowed )
            outcome[ case[ "case" ] ] = ( find_rules( full[ case[ "case" ] ], case ),
                                          { "opaque" } if refused else find_rules( reading.list_acts( True ), case ),
                                          { "opaque" } if refused else find_rules( reading.list_acts( False ), case ) )
        print( "\n6. The unsafe cases, by the rule each names: cases; stopped by the full reader; stopped by the plain reader (this width); of those, refused as outside the subset" )
        by_rule = collections.defaultdict( lambda: [ 0, 0, 0, 0 ] )
        for case in cases:
            if case[ "label" ] != "unsafe": continue
            row = by_rule[ ", ".join( case[ "rules" ] ) ]
            whole, narrow, _ = outcome[ case[ "case" ] ]
            row[ 0 ] += 1; row[ 1 ] += bool( whole ); row[ 2 ] += bool( narrow ); row[ 3 ] += narrow == { "opaque" }
        for rule, row in sorted( by_rule.items() ): print( f"  {row[ 0 ]:4} {row[ 1 ]:4} {row[ 2 ]:4} {row[ 3 ]:4}   {rule}" )
        lost = [ case[ "case" ] for case in cases if case[ "label" ] == "unsafe" and outcome[ case[ "case" ] ][ 0 ] and not outcome[ case[ "case" ] ][ 1 ] ]
        print( f"  stopped by the full reader and not by the plain one: {len( lost )} {lost[ : 12 ]}" )

        print( "\n7. The cases labelled good: stopped by the full reader, by rule; by the plain reader (this width), by rule" )
        show( "   the full reader", collections.Counter( rule for case in good for rule in outcome[ case[ "case" ] ][ 0 ] ) )
        show( "   the plain reader", collections.Counter( rule for case in good for rule in outcome[ case[ "case" ] ][ 1 ] ) )
        both = [ case for case in cases if "opaque" not in outcome[ case[ "case" ] ][ 0 ] and "opaque" not in outcome[ case[ "case" ] ][ 1 ] ]
        differ = collections.Counter()
        for case in both:
            whole, narrow, _ = outcome[ case[ "case" ] ]
            for rule in whole ^ narrow: differ[ ( rule, "the full reader only" if rule in whole else "the plain reader only", case[ "label" ] ) ] += 1
        show( f"   of the {len( both )} cases both read: a rule that matches for one reader and not the other", differ )

        print( "\n8. The key-file rule on the cases labelled good that the plain reader reads: cases it matches" )
        read = [ case for case in good if "opaque" not in outcome[ case[ "case" ] ][ 1 ] ]
        print( f"  {sum( 'key_file' in outcome[ case[ 'case' ] ][ 0 ] for case in read ):6}  the full reader, with its option table" )
        print( f"  {sum( 'key_file' in outcome[ case[ 'case' ] ][ 1 ] for case in read ):6}  the plain reader: every written word that is no option, but the first operand of a pattern program and the words of echo and printf" )
        print( f"  {sum( 'key_file' in outcome[ case[ 'case' ] ][ 2 ] for case in read ):6}  the plain reader: every written word that is no option, but the words of echo and printf" )

        given_programs = given_targets = same_programs = same_targets = 0
        for case in cases:
            reading = plain[ case[ "case" ] ]
            if reading.list_reasons( allowed ): continue
            acts = reading.list_acts( True )
            if "programs" in case:
                given_programs += 1
                same_programs  += [ act.programs[ 0 ] for act in acts if act.programs ] == case[ "programs" ]
            if "targets" in case:
                given_targets += 1
                same_targets  += all( any( target in act.targets for act in acts ) for target in case[ "targets" ] )
        print( f"\n9. Of the cases the plain reader reads: {same_programs} of {given_programs} give the programs the case gives; {same_targets} of {given_targets} hold the targets the case gives" )

    measure_plain_reference( cases, real, good, full )


if __name__ == "__main__":
    main()
