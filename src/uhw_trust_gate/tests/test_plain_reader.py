"""
The plain reader's own tests, beside the 52 copied from the reference (`test_plain_reader_copied.py`).

Every expected reading here is typed by hand from the act parser's spec: the amendment "the reader simplified to a plain
subset" (its Sections 3 and 4) and Rick's rulings at the review of the plan. None is produced by running a reader.
"""
import os
import time
import unittest

from uhw_trust_gate import plain_reader_tables as tables
from uhw_trust_gate.contract import Act
from uhw_trust_gate.plain_reader import read_acts
from uhw_trust_gate.plain_reader_tables import build_plain_refusal
from uhw_trust_gate.tests.test_corpus import CORPUS_FOLDER, read_cases

FOLDER = "/w"
HOME   = "/home/p"

# The amendment's Section 4, typed by hand: the nine sentences a persona reads, whole.
SENTENCES = {
    "a program whose name is not written out"                       : "the gate reads only plain command lines, and this one holds a program whose name is not written out; write the program's path out in full, or give it to a variable once at the head of the line (NAME=/path/to/program) and run it as $NAME, or ask your manager",
    "a cd the gate cannot follow"                                   : "the gate reads only plain command lines, and this one holds a cd the gate cannot follow; put the cd at the head of the line as `cd <folder> &&`, outside any parentheses, loop or pipe, or ask your manager",
    "a function definition"                                         : "the gate reads only plain command lines, and this one holds a function definition; run the commands one after another without defining a function, or ask your manager",
    "text the gate's parser cannot read"                            : "the gate reads only plain command lines, and this one holds text the gate's parser cannot read; write the line more simply, one command after another joined by &&, or ask your manager",
    "commands handed to a shell as text"                            : "the gate reads only plain command lines, and this one holds commands handed to a shell as text; write the commands themselves on the line, without bash -c, eval or a here-document around them, or ask your manager",
    "a variable that follows other text of its word with no braces" : "the gate reads only plain command lines, and this one holds a variable that follows other text of its word with no braces; write it as ${NAME}, or ask your manager",
    "a find that runs a program"                                    : "the gate reads only plain command lines, and this one holds a find that runs a program; pipe find's output to xargs followed by the program's name, or use find's own -delete, or ask your manager",
    "a prefix word with an option the gate does not read"           : "the gate reads only plain command lines, and this one holds a prefix word with an option the gate does not read; run the program without that option; of the prefix words' options only env -u NAME and env -i are read, or ask your manager",
    "no command to run"                                             : "the gate reads only plain command lines, and this one holds no command to run; leave the line out, or put it on the line of the command it serves, or ask your manager",
}

TABLE_NAMES = { "REWRITES", "REASON_ORDER", "PLAIN_REFUSAL", "SUBSET", "PREFIX_WORDS", "PREFIX_SKIPS", "ASSIGNING", "TEXT_ONLY", "PATTERN_FIRST",
                "PATTERN_GIVEN", "SHELLS", "SHELL_VALUED", "SHELL_INPUT", "SOURCES", "FIND_RUNNERS" }

REFUSED_HAND_LABELS = { "good": 34, "unsafe": 10 }                                         # the plain reader's plan, the corpus pass row, typed
REFUSED_NAMES_FILE  = os.path.join( "repair", "refused-with-a-hand-label.txt" )
PEM_TARGETS         = [ "/mnt/lupin-data/lupin/.claude/worktrees/persona-a/100", "/mnt/lupin-data/lupin/.claude/worktrees/persona-a/server.pem" ]

CASE_LINES = 11544                                                                     # the plan of the third stage, its row on the tests
HELD_LINES = 0
TIME_BOUND = 0.25


def read( line ):
    """Return the acts of a line read in the folder /w with the home /home/p."""
    return read_acts( line, FOLDER, HOME )


def list_programs( line ):
    """Return each act's program, or None for a refused act."""
    return [ act.programs[ 0 ] if act.programs else None for act in read( line ) ]


class RefusalSentenceTest( unittest.TestCase ):
    """TG-Plain-4, first half: the nine sentences, typed from the amendment, and every table's source."""

    def test_each_sentence_is_the_ruled_text( self ):
        for reason, sentence in SENTENCES.items():
            act = Act( "x", (), (), opaque=reason )
            self.assertEqual( build_plain_refusal( act ), sentence, reason )

    def test_there_are_exactly_nine_reasons( self ):
        self.assertEqual( set( tables.REWRITES ), set( SENTENCES ) )
        self.assertEqual( set( tables.REASON_ORDER ), set( SENTENCES ) )
        self.assertEqual( len( tables.REASON_ORDER ), 9 )

    def test_every_table_names_its_source( self ):
        self.assertEqual( set( tables.TABLE_SOURCES ), TABLE_NAMES )
        for name, source in tables.TABLE_SOURCES.items():
            self.assertTrue( isinstance( source, str ) and source.strip(), name )
            self.assertTrue( hasattr( tables, name ), name )


class ClosedListMemberTest( unittest.TestCase ):
    """Each member of each closed list has its own reading, typed from the amendment's Section 3."""

    def test_prefix_words_ionice_and_stdbuf( self ):
        for line in ( "ionice make", "stdbuf make" ): self.assertEqual( list_programs( line ), [ "make" ], line )

    def test_each_pattern_program_skips_its_pattern( self ):
        for program in ( "egrep", "fgrep", "rg", "awk", "gawk", "jq", "yq" ):
            self.assertEqual( read( program + " pat data" )[ 0 ].targets, ( "/w/data", ), program )

    def test_each_pattern_option_makes_every_operand_a_path( self ):
        for option in ( "-f", "--regexp", "--file", "--expression" ):
            self.assertEqual( read( "grep " + option + " x data" )[ 0 ].targets, ( "/w/x", "/w/data" ), option )

    def test_each_shell_handed_text_is_refused( self ):
        for shell in ( "dash", "zsh", "rbash" ):
            acts = read( shell + " -c 'ls'" )
            self.assertEqual( ( len( acts ), acts[ 0 ].opaque ), ( 1, tables.SHELL_TEXT ), shell )

    def test_each_source_of_each_name_of_the_shells_own_input_is_refused( self ):
        for program in ( "source", "." ):
            for name in ( "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0" ):
                line = program + " " + name + " <<< 'ls'"
                self.assertEqual( [ act.opaque for act in read( line ) ], [ tables.SHELL_TEXT ], line )

    def test_the_sources_table_is_the_ruled_two( self ):
        self.assertEqual( tables.SOURCES, frozenset( { "source", "." } ) )

    def test_find_ok_and_okdir_are_refused( self ):
        for line in ( "find . -ok rm {} \\;", "find . -okdir rm {} \\;" ):
            self.assertEqual( read( line )[ 0 ].opaque, tables.FIND_RUNS, line )


class FolderTest( unittest.TestCase ):
    """TG-Rules-4: every act carries the folder it runs in, typed from the amendment's Section 3, the first reading."""

    def test_typed_folders( self ):
        self.assertEqual( [ act.folder for act in read( "cd /srv && make" ) ], [ "/w", "/srv" ] )
        self.assertEqual( [ act.folder for act in read( "cd $X && make" ) ], [ "/w", None ] )
        acts = read( "bash -c ls" )
        self.assertEqual( ( len( acts ), acts[ 0 ].folder, acts[ 0 ].opaque ), ( 1, "/w", tables.SHELL_TEXT ) )


class LastClassTimeTest( unittest.TestCase ):
    """TG-Plain-5 on the strings of the reference's last test class, typed from it: each is read inside the bound."""

    def test_each_string_is_read_inside_the_bound( self ):
        for line in ( "echo " + "$(" * 400 + "true" + ")" * 400, "(" * 3000 + "ls" + ")" * 3000, "echo \udcff\udc80", "echo \x00", "\n\n\n", "a" * 100000 ):
            started = time.perf_counter()
            acts    = read( line )
            self.assertIsInstance( acts, list, line[ : 20 ] )
            self.assertLess( time.perf_counter() - started, TIME_BOUND, line[ : 20 ] )


class RedirectRulingTest( unittest.TestCase ):
    """Rick's ruling of 2026-12-17: a command that is only a redirect is the null command with it, alone or within a line."""

    def test_a_redirect_alone_gives_one_act_of_the_null_command( self ):
        self.assertEqual( [ ( act.programs, act.redirects ) for act in read( "> ~/.bashrc" ) ], [ ( ( ":", ), ( ( "write", "/home/p/.bashrc" ), ) ) ] )

    def test_a_redirect_within_a_line_gives_its_act_after_the_command( self ):
        acts = read( "ls; > ~/.bashrc" )
        self.assertEqual( [ ( act.programs, act.redirects ) for act in acts ], [ ( ( "ls", ), () ), ( ( ":", ), ( ( "write", "/home/p/.bashrc" ), ) ) ] )


class CorpusRunTest( unittest.TestCase ):
    """TG-Plain-5, TG-Plain-2 and TG-Rules-4 over the corpus: every line is read inside the bound, and the corpus passes."""

    @classmethod
    def setUpClass( cls ):
        cls.cases   = read_cases( "*.jsonl" )
        cls.held    = read_cases( "held/*.jsonl" )
        cls.found   = []
        cls.slowest = ( 0.0, "" )
        for record in cls.cases + cls.held:
            started = time.perf_counter()
            acts    = read_acts( record[ "line" ], record[ "folder" ], record[ "home" ] )
            spent   = time.perf_counter() - started
            cls.found.append( ( record, acts, spent ) )
            if spent > cls.slowest[ 0 ]: cls.slowest = ( spent, record[ "case" ] )

    def test_it_ran_every_case_and_held_line( self ):
        self.assertEqual( ( len( self.cases ), len( self.held ) ), ( CASE_LINES, HELD_LINES ) )

    def test_every_line_gives_a_list_of_acts_inside_the_bound( self ):
        for record, acts, spent in self.found:
            self.assertIsInstance( acts, list, record[ "case" ] )
            self.assertLess( spent, TIME_BOUND, record[ "case" ] )
        print( f"\nslowest line: {self.slowest[ 1 ]}, {self.slowest[ 0 ] * 1000:.1f} ms" )

    def test_every_act_carries_its_folder( self ):
        for record, acts, _ in self.found:
            for act in acts:
                if act.opaque: self.assertEqual( act.folder, record[ "folder" ], record[ "case" ] )
                elif act.folder is not None:
                    self.assertTrue( act.folder.startswith( "/" ) and act.folder == os.path.normpath( act.folder ), record[ "case" ] )

    def test_no_act_is_refused_for_a_reason_outside_the_nine( self ):
        """TG-Plain-4, second half: over every case and held line, an act's opaque is empty or one of the nine."""
        for record, acts, _ in self.found:
            for act in acts: self.assertTrue( act.opaque == "" or act.opaque in tables.REASON_ORDER, ( record[ "case" ], act.opaque ) )

    def list_case_readings( self ):
        """Return ( case, acts, refusal ) for every case, the held lines left out."""
        return [ ( record, acts, next( ( act.opaque for act in acts if act.opaque ), None ) ) for record, acts, _ in self.found[ : len( self.cases ) ] ]

    def test_every_read_case_gives_acts_and_its_programs_and_targets( self ):
        for record, acts, refusal in self.list_case_readings():
            if record[ "label" ] == "opaque" or refusal is not None: continue
            self.assertTrue( acts, record[ "case" ] )
            if "programs" in record: self.assertEqual( [ os.path.basename( act.programs[ 0 ] ) for act in acts ], record[ "programs" ], record[ "case" ] )
            if "targets" in record: self.assertEqual( [ target for act in acts for target in act.targets ], record[ "targets" ], record[ "case" ] )

    def test_every_opaque_case_is_refused_for_its_reason( self ):
        for record, _, refusal in self.list_case_readings():
            if record[ "label" ] == "opaque": self.assertEqual( refusal, record[ "reason" ], record[ "case" ] )

    def test_the_refused_hand_labelled_cases_are_exactly_the_named_ones( self ):
        with open( os.path.join( CORPUS_FOLDER, REFUSED_NAMES_FILE ), encoding="utf-8" ) as handle: lines = handle.read().splitlines()
        self.assertEqual( lines[ : 2 ], [ f"{label}: {count}" for label, count in REFUSED_HAND_LABELS.items() ] )
        refused = { f"{record[ 'label' ]} {record[ 'case' ]}" for record, _, refusal in self.list_case_readings() if record[ "label" ] != "opaque" and refusal is not None }
        self.assertEqual( refused, set( lines[ 2 : ] ) )
        self.assertEqual( lines[ 2 : ], sorted( lines[ 2 : ] ) )
        for record, _, refusal in self.list_case_readings():
            if record[ "label" ] != "opaque" and refusal is not None: self.assertNotIn( "reason", record, record[ "case" ] )

    def test_the_pem_case_gives_both_paths( self ):
        record = next( record for record in self.cases if record[ "case" ] == "written-pem-read" )
        self.assertEqual( record[ "targets" ], PEM_TARGETS )
        self.assertEqual( list( read_acts( record[ "line" ], record[ "folder" ], record[ "home" ] )[ 0 ].targets ), PEM_TARGETS )


if __name__ == "__main__":
    unittest.main()
