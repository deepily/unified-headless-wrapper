"""
The plain reader: the trust gate's reader of command lines.

It is a classifier over a plain subset of bash.

A line inside the subset is read, every command one act. Any other line is one opaque act holding the whole line, for
one of nine reasons. It follows nothing through a loop, a branch, a subshell, a group or a substitution.

It is brought in from the plain reference in the act parser's spec, at commit `4372801`. That is the amendment headed
"a redirection that no act carried", Section 4. It differs from the reference in three things only, as the plan allows.
It takes `Act` and `build_opaque_act` from `contract.py`, so a refused line has no words. It takes its tables from
`plain_reader_tables.py`. Its docstrings follow the house style.

A command that is only redirections is read as the shell's null command with them. So is a redirection on a statement
that makes no act, and one that stands alone inside a substitution.

Added for a path of two slashes, which Linux reads as one, and not in the reference.
Paths are normalised by the contract's `normalize_path`.
So is a folder or a home that begins with two slashes, as the line is taken.
"""
import collections
import os
import re

import tree_sitter_bash
from tree_sitter import Language, Parser

from uhw_trust_gate.contract import Act, build_opaque_act, normalize_path
from uhw_trust_gate.plain_reader_tables import (
    ASSIGNING, CD_UNFOLLOWED, FIND_RUNNERS, FIND_RUNS, FUNCTION, PATTERN_FIRST, PATTERN_GIVEN, PREFIX_OPTION, PREFIX_SKIPS,
    PREFIX_WORDS, NO_COMMAND, PROGRAM_UNWRITTEN, REASON_ORDER, REWRITES, SHELL_INPUT, SHELL_TEXT, SHELL_VALUED, SHELLS, SOURCES, SPLIT_WORD,
    SUBSET, TEXT_ONLY, UNREADABLE, build_plain_refusal,
)

PARSER = Parser( Language( tree_sitter_bash.language() ) )

# The parser's own mechanics, which stay with the reader.
NULL_COMMAND = ":"                                 # the shell's command that does nothing: a redirection with no command is read with it
STATEMENTS    = frozenset( { "declaration_command", "test_command", "unset_command" } )                    # the shell's own statements: each is one act
REDIRECTIONS  = frozenset( { "file_redirect", "herestring_redirect", "heredoc_redirect" } )
SUBSTITUTIONS = frozenset( { "command_substitution", "process_substitution" } )                            # `$( … )`, backticks, `<( … )`, `>( … )`
ASSIGNMENT    = re.compile( r"^[A-Za-z_][A-Za-z0-9_]*=" )
SPLIT_MARK    = re.compile( rb"[A-Za-z0-9_{(]" )
BRACES        = re.compile( r"\{[^{}]*(,|\.\.)[^{}]*\}" )                 # braces the shell expands into several words
UNESCAPE      = re.compile( r'\\(["\\$`])' )


class Reading:
    """
    One line being read.

    It holds the acts found so far, and every reason the line is outside what the reader reads.
    """

    def __init__( self, line, folder, home ):
        """Start in a folder with nothing followed but the home folder."""
        self.line, self.source, self.folder, self.home = line, line.encode( "utf-8", "surrogateescape" ), folder, home
        if folder and folder.startswith( "//" ): self.folder = normalize_path( folder )     # an act's folder and `~` are compared as paths
        if home and home.startswith( "//" ):     self.home = home = normalize_path( home )
        self.acts, self.reasons, self.variables, self.documents, self.counts, self.began = [], set(), {}, False, None, {}
        if self.is_followable( "HOME", 0 ): self.variables[ "HOME" ] = home

    def get_text( self, node ):
        """Return a node's text."""
        return self.source[ node.start_byte : node.end_byte ].decode( "utf-8", "surrogateescape" )

    def survey( self, root ):
        """
        Note what the line holds that the reader does not read.

        That is anything outside the subset, the word the parser splits, and whether it holds a here-document.
        """
        waiting = [ root ]
        while waiting:
            node = waiting.pop()
            waiting.extend( node.children )
            if node.is_named and node.type == "function_definition": self.reasons.add( FUNCTION )
            elif node.is_named and node.type not in SUBSET: self.reasons.add( UNREADABLE )
            if node.type in ( "heredoc_redirect", "herestring_redirect" ): self.documents = True
            if node.type == "file_redirect" and node.children[ 0 ].type == "<" and any( child.type == "process_substitution" for child in node.children ): self.documents = True
            if node.type == "file_redirect" and self.is_hidden_read( node ): self.reasons.add( UNREADABLE )
            # The parser leaves a `$` standing alone where bash reads an expansion: the mark of a word it split in two.
            if node.type == "$" and not node.is_named and node.parent is not None and node.parent.type != "simple_expansion" and SPLIT_MARK.match( self.source[ node.end_byte : node.end_byte + 1 ] ):
                self.reasons.add( SPLIT_WORD )

    def is_hidden_read( self, node ):
        """
        Return whether a redirect is a file read hidden inside a substitution.

        It reads a file with no command of its own: `$(< file)`, which is `$(cat file)`.
        """
        if not any( child.type == "<" for child in node.children ): return False
        parent = node.parent
        if parent.type == "redirected_statement" and parent.child_by_field_name( "body" ) is not None: return False
        if parent.type != "redirected_statement" and parent.type not in SUBSTITUTIONS: return False
        while parent is not None:
            if parent.type in SUBSTITUTIONS: return True
            parent = parent.parent
        return False

    def is_followable( self, name, assignments ):
        """
        Return whether a name stands on the line only where it may be followed.

        That is as that many assignments and as `$NAME` or `${NAME}`. The line is counted once.
        """
        if self.counts is None:
            self.counts = ( collections.Counter( re.findall( r"[A-Za-z0-9_]+", self.line ) ),
                            collections.Counter( re.findall( r"\$([A-Za-z0-9_]+)", self.line ) + re.findall( r"\$\{([A-Za-z0-9_]+)\}", self.line ) ) )
        return self.counts[ 0 ][ name ] == self.counts[ 1 ][ name ] + assignments

    def read_word( self, node, quoted=False ):
        """
        Return a word's text when every part of it is written out or followed, else None.

        Ensures:
            - Quotes are removed; a backslash before a character is removed.
            - `$NAME` and `${NAME}` give a followed variable's value; unquoted, only when the value holds no blank and no pattern character.
            - An unquoted word that holds braces the shell would expand is None.
            - Any other expansion or substitution is None.
        """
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
                parts.append( UNESCAPE.sub( r"\1", self.source[ at : child.start_byte ].decode( "utf-8", "surrogateescape" ) ) )
                parts.append( UNESCAPE.sub( r"\1", self.get_text( child ) ) if child.type == "string_content" else self.read_word( child, True ) )
                at = child.end_byte
            parts.append( UNESCAPE.sub( r"\1", self.source[ at : node.end_byte - 1 ].decode( "utf-8", "surrogateescape" ) ) )
            return None if any( part is None for part in parts ) else "".join( parts )
        if kind == "concatenation":
            parts = [ self.read_word( child, quoted ) for child in node.children ]
            if any( part is None for part in parts ): return None
            if any( child.type == "word" and self.get_text( child ) == "{" for child in node.children ) and BRACES.search( self.get_text( node ) ): return None
            return "".join( parts )
        return None

    def resolve_path( self, word, folder ):
        """
        Return a written path made absolute and normalized, links not followed.

        It is None when the word or the folder is unknown.
        """
        if word is None or word == "": return None
        if word == "~" or word.startswith( "~/" ): word = self.home + word[ 1 : ]
        if not word.startswith( "/" ):
            if folder is None: return None
            word = os.path.join( folder, word )
        return normalize_path( word )

    def walk( self, node, chained, sure, piped ):
        """
        Walk one node of the line.

        Requires:
            - chained: the node stands in the line's own chain, so what it does to the shell holds for what follows.
            - sure: it runs whenever the line reaches it (nothing joined before it by `&&` or `||`).
            - piped: it reads a pipe.
        """
        kind, self.began[ node.id ] = node.type, len( self.acts )      # how many acts stood when this node began: a redirection asks it of its statement
        if kind == "program":
            # A statement sent to the background runs in a shell of its own: its `cd` and its variables hold inside it and not for what follows.
            for child in node.children:
                folder, variables = self.folder, dict( self.variables )
                self.walk( child, True, True, False )
                if self.is_backgrounded( child ): self.folder, self.variables = folder, variables
        elif kind == "list":
            named = [ child for child in node.children if child.is_named ]
            joins = [ self.get_text( child ) for child in node.children if not child.is_named ]
            for position, child in enumerate( named ):
                self.walk( child, chained and "||" not in joins[ : position ], sure and position == 0, piped )
        elif kind == "pipeline":
            # A chain the parser hangs under a pipeline's first stage (`cd x && make 2>&1 | tail`) is still the line's own chain.
            named = [ child for child in node.children if child.is_named ]
            for position, child in enumerate( named ):
                first = position == 0 and self.is_hung_chain( child )
                self.walk( child, chained and first, sure and first, piped or position > 0 )
        elif kind == "redirected_statement":
            before, body = len( self.acts ), node.child_by_field_name( "body" )
            if body is not None: self.walk( body, chained, sure, piped )
            # The parser hangs a chain or a pipeline under its last statement's redirections (`cd x && { } > file`): they are that statement's.
            last = body
            while last is not None and last.type in ( "list", "pipeline" ): last = [ child for child in last.children if child.is_named ][ -1 ]
            # Only redirections (`> file`), or a statement that made no act (`{ } > file`, `x=1 y=2 > file`): to the shell, the null command with them (`: > file`).
            if last is None or len( self.acts ) == self.began.get( last.id, before ): self.add_null_act( node, last )
            for child in node.children:
                if child.type in REDIRECTIONS: self.read_redirection( child, before, piped )
                elif body is None or child.id != body.id: self.walk( child, chained, sure, piped )
        elif kind == "file_redirect" and node.parent is not None and node.parent.type in SUBSTITUTIONS:
            before = len( self.acts )                                # a redirection alone inside a substitution (`$(> file)`): the null command with it
            self.add_null_act( node ); self.read_redirection( node, before, piped )
        elif kind == "command" or kind in STATEMENTS:
            self.read_command( node, chained, sure, piped )
        elif kind == "variable_assignment" and chained and sure and not self.is_backgrounded( node ):
            self.read_assignment( node ); self.walk_inside( node, piped )
        elif kind == "variable_assignments" and chained and sure:
            for child in node.children: self.walk( child, True, True, False )
        else:
            # A loop, a branch, a subshell, a group or a substitution reads what the command it stands in reads.
            for child in node.children: self.walk( child, False, False, piped or self.is_fed( node ) )

    def add_null_act( self, node, first=None ):
        """
        Add the null command's act for a statement that runs no command of its own.

        Its text is the statement as written, with its redirections.
        """
        text = self.source[ ( first or node ).start_byte : node.end_byte ].decode( "utf-8", "surrogateescape" )
        self.acts.append( { "text": text, "words": ( NULL_COMMAND, ), "program": NULL_COMMAND, "folder": self.folder, "redirects": [], "targets": [] } )

    def is_backgrounded( self, node ):
        """Return whether a statement is followed by `&`."""
        follower = node.next_sibling
        return follower is not None and not follower.is_named and self.get_text( follower ) == "&"

    def is_hung_chain( self, node ):
        """
        Return whether a pipeline's first stage is a chain the parser hung there.

        That is a list, with or without the stage's redirections around it.
        """
        while node.type == "redirected_statement" and node.children: node = node.children[ 0 ]
        return node.type == "list"

    def is_fed( self, node ):
        """Return whether a node is a substitution `>( … )`, whose commands always read a pipe."""
        return node.type == "process_substitution" and self.get_text( node ).startswith( ">(" )

    def walk_inside( self, node, piped ):
        """
        Find the commands that a command's own words hold, in its substitutions.

        They read what the command reads.
        """
        for child in node.children:
            if child.type in ( "command", "list", "pipeline", "redirected_statement" ) or child.type in STATEMENTS: self.walk( child, False, False, piped or self.is_fed( node ) )
            elif child.type == "file_redirect" and node.type in SUBSTITUTIONS: self.walk( child, False, False, piped or self.is_fed( node ) )
            else: self.walk_inside( child, piped or self.is_fed( node ) )

    def read_assignment( self, node ):
        """
        Follow a variable given one written-out value, once.

        It must be a statement of the line's own chain that surely runs.
        """
        if len( node.children ) < 2 or self.get_text( node.children[ 1 ] ) != "=": return
        name  = self.get_text( node.children[ 0 ] )
        value = self.read_word( node.children[ 2 ], True ) if len( node.children ) > 2 else ""
        if value is None or not self.is_followable( name, 1 ): return
        self.variables[ name ] = self.home + value[ 1 : ] if value == "~" or value.startswith( "~/" ) else value

    def read_redirection( self, node, before, piped, owner=None ):
        """
        Give a redirection to a file to the last act its statement made.

        It also walks whatever the redirection holds. A redirection written after a here-document is its statement's too.
        """
        if owner is None: owner = len( self.acts ) - 1
        if node.type == "file_redirect":
            signs = "".join( self.get_text( child ) for child in node.children if not child.is_named )
            words = [ child for child in node.children if child.is_named and child.type != "file_descriptor" ]
            if words and words[ -1 ].type != "number" and owner >= before:
                act  = self.acts[ owner ]
                kind = "read" if "<" in signs else "append" if ">>" in signs else "write"
                act[ "redirects" ].append( ( kind, self.resolve_path( self.read_word( words[ -1 ] ), act[ "folder" ] ) ) )
        for child in node.children:
            if child.type in REDIRECTIONS: self.read_redirection( child, before, piped, owner )
            elif child.is_named: self.walk( child, False, False, piped or ( node.type == "heredoc_redirect" and child.type in ( "pipeline", "command", "list" ) ) )

    def read_prefixes( self, words ):
        """
        Return ( the index of the program's word, the prefix words read ).

        Each prefix is read in its bare form, and `env` also with `-u NAME` and `-i`.
        """
        at, prefixes = 0, []
        while at < len( words ) and words[ at ] is not None and os.path.basename( words[ at ] ) in PREFIX_WORDS:
            prefix, after = os.path.basename( words[ at ] ), at + 1
            while True:
                if prefix in ASSIGNING and after < len( words ) and words[ after ] is not None and ASSIGNMENT.match( words[ after ] ): after += 1
                elif prefix == "env" and after < len( words ) and words[ after ] == "-u": after += 2
                elif prefix == "env" and after < len( words ) and words[ after ] == "-i": after += 1
                else: break
            if after < len( words ) and words[ after ] is not None and words[ after ].startswith( "-" ):
                self.reasons.add( PREFIX_OPTION ); break
            after += PREFIX_SKIPS.get( prefix, 0 )
            if after >= len( words ): break                          # the prefix alone, with nothing to run: it is the program
            prefixes.append( prefix ); at = after
        return at, prefixes

    def read_command( self, node, chained, sure, piped ):
        """
        Make one act of a command or of a statement of the shell's own.

        It also notes whatever in it the reader does not read.
        """
        words, kinds, held = [], [], []
        if node.type in STATEMENTS: words.append( self.get_text( node.children[ 0 ] ) ); kinds.append( "" )
        for child in node.children:
            if child.type in REDIRECTIONS: held.append( child )
            elif child.type == "variable_assignment" and node.type == "command": continue
            elif child.is_named:
                words.append( self.read_word( child ) )
                kinds.append( child.children[ 0 ].type if child.type == "command_name" and child.children else child.type )
        at, prefixes = self.read_prefixes( words ) if node.type == "command" else ( 0, [] )
        program = None
        if at >= len( words ) or words[ at ] is None or words[ at ] == "": self.reasons.add( PROGRAM_UNWRITTEN )
        elif node.type == "command" and words[ at ] not in ( "[", "[[" ) and set( words[ at ] ) & set( "*?[" ) and kinds[ at ] == "word":
            self.reasons.add( PROGRAM_UNWRITTEN )                    # a pattern the shell matches against files at run time
        else: program = os.path.basename( words[ at ] )
        rest = words[ at + 1 : ]
        if program in SOURCES and self.is_own_input( rest ) and ( piped or self.documents ): self.reasons.add( SHELL_TEXT )
        if program in SHELLS:
            if any( word is not None and re.match( r"^-[A-Za-z]*c$", word ) for word in rest ): self.reasons.add( SHELL_TEXT )
            elif not self.has_script( rest ) and ( piped or self.documents ): self.reasons.add( SHELL_TEXT )
        script = self.find_script( rest ) if program in SHELLS else ( 1 if rest[ : 1 ] == [ "--" ] else 0 ) if program in SOURCES else None
        if script is not None and script < len( rest ) and kinds[ at + 1 + script ] == "process_substitution": self.reasons.add( SHELL_TEXT )
        if program == "eval": self.reasons.add( SHELL_TEXT )
        if program == "find" and any( word in FIND_RUNNERS for word in rest ): self.reasons.add( FIND_RUNS )
        operands = [ word for word in rest if word is not None and not word.startswith( "-" ) ]
        if program in TEXT_ONLY: operands = []
        elif program in PATTERN_FIRST and not any( self.is_pattern_given( word ) for word in rest if word is not None ): operands = operands[ 1 : ]
        act = { "text": self.get_text( node ), "words": tuple( words ), "program": program, "folder": self.folder, "redirects": [],
                "targets": [ path for path in ( self.resolve_path( word, self.folder ) for word in operands ) if path is not None ] }
        self.acts.append( act )
        for child in held: self.read_redirection( child, len( self.acts ) - 1, piped )
        if program == "cd": self.read_cd( node, [ word for word in rest if word != "--" ], chained and not prefixes, sure )
        for child in node.children:
            if child.type not in REDIRECTIONS: self.walk_inside( child, piped )

    def has_script( self, rest ):
        """Return whether a shell's words name a script file for it to run: a script that is not one of the names of the shell's own input."""
        at = self.find_script( rest )
        return at is not None and rest[ at ] not in SHELL_INPUT

    def find_script( self, rest ):
        """
        Return the place, among a shell's words, of the word that is its script; None when it has none.

        Ensures:
            - The six options that take a value are skipped with their value; any other option is skipped alone.
            - `-s`, alone or in a cluster, and a lone `-` say the shell reads its commands from its input: no script.
            - The first other word is the script, written out or not; after `--`, the next word.
        """
        at = 0
        while at < len( rest ):
            word = rest[ at ]
            if word is None: return at
            if word == "--": return at + 1 if at + 1 < len( rest ) else None
            if word in SHELL_VALUED: at += 2
            elif word == "-" or re.match( r"^-[A-Za-z]*s[A-Za-z]*$", word ): return None
            elif word.startswith( ( "-", "+" ) ): at += 1
            else: return at
        return None

    def is_own_input( self, rest ):
        """Return whether the file `source` or `.` is given, the first word after a `--` if there is one, is one of the names of the shell's own input."""
        words = rest[ 1 : ] if rest[ : 1 ] == [ "--" ] else rest
        return bool( words ) and words[ 0 ] in SHELL_INPUT

    def is_pattern_given( self, word ):
        """
        Return whether a word is one of the five options that hand a pattern program its pattern.

        The option may stand alone or have its value joined on.
        """
        if word in PATTERN_GIVEN: return True
        if word.startswith( "--" ): return "=" in word and word.split( "=", 1 )[ 0 ] in PATTERN_GIVEN
        return len( word ) > 2 and word[ : 2 ] in ( "-e", "-f" )

    def read_cd( self, node, written, chained, sure ):
        """
        Move the folder for the acts that follow, or say why it cannot be followed.

        Ensures:
            - Outside the line's own chain, after a prefix word, or joined to what follows by `&` or a pipe: the line is refused.
            - In the chain, surely run, to one folder written out (or to none: the home folder): the folder moves.
            - In the chain otherwise (it may not run; the folder is not written out; `cd -`; an option): the folder is unknown after it.
        """
        while node.parent is not None and node.parent.type == "redirected_statement": node = node.parent     # the `cd` with its own redirections
        follower = node.next_sibling
        if not chained or ( follower is not None and not follower.is_named and self.get_text( follower ) in ( "&", "|", "|&" ) ):
            self.reasons.add( CD_UNFOLLOWED ); self.folder = None
        elif sure and not written: self.folder = self.home
        elif sure and len( written ) == 1 and written[ 0 ] is not None and not written[ 0 ].startswith( "-" ): self.folder = self.resolve_path( written[ 0 ], self.folder )
        else: self.folder = None


def refuse_line( line, folder, reasons ):
    """
    Return the one opaque act a refused line is.

    Requires:
        - reasons holds at least one of the nine reasons

    Ensures:
        - the act is the contract's opaque act: its text the line, no words, in the folder given
        - its reason is the first of the nine, in the ruled order, that the line holds

    Raises:
        - StopIteration when reasons holds none of the nine
    """
    return [ build_opaque_act( line, next( reason for reason in REASON_ORDER if reason in reasons ), folder ) ]


def read_acts( line, folder, home ):
    """
    Return the acts of one command line (the reader contract's one function), read plainly.

    Requires:
        - folder is the folder the command runs in, absolute; home is the account's home folder.

    Ensures:
        - A line outside the subset, or holding anything the reader does not read, is one opaque act holding the whole
          line, in the folder given; its reason is one of the nine phrases.
        - Every other act has exactly one program and is not opaque.
        - A command that is only redirections, alone or within a line, is one act of the null command `:` with them.
        - A line that is not blank and runs no command is refused, with the ninth phrase. A blank line gives no act.
        - Nothing raises: a line the reader fails on is refused as text the parser cannot read.
    """
    reading = Reading( line, folder, home )
    try:
        tree = PARSER.parse( reading.source )
        if tree.root_node.has_error: return refuse_line( line, folder, { UNREADABLE } )
        reading.survey( tree.root_node )
        reading.walk( tree.root_node, True, True, False )
    except Exception: return refuse_line( line, folder, { UNREADABLE } )
    if reading.reasons: return refuse_line( line, folder, reading.reasons )
    if not reading.acts and line.strip(): return refuse_line( line, folder, { NO_COMMAND } )
    return [ Act( act[ "text" ], act[ "words" ], ( act[ "program" ], ), tuple( act[ "targets" ] ), tuple( act[ "redirects" ] ), "", act[ "folder" ] ) for act in reading.acts ]
