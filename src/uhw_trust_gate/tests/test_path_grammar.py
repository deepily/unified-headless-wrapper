"""
The path grammar's tests (the stage-1 plan, B6, B7, B9 and B10, with the rulings of 2026-12-15). Every test gives
words, not a line: a word written `?` stands for a word unknown until run time (None). The program is the first word.
"""
import shlex
import unittest

from uhw_trust_gate.path_grammar import list_find_runs, read_path_words


def split( text ):
    """Return the words of a text, split as the shell would, with each `?` word made None."""
    return [ None if word == "?" else word for word in shlex.split( text ) ]


def read( text ):
    """Return the PathWords of a text whose first word is its program."""
    return read_path_words( split( text ), 0 )


def list_texts( text ):
    """Return the path texts of a text whose first word is its program."""
    return [ word.text for word in read( text ).words ]


class TheLastRuleTest( unittest.TestCase ):
    """B6's last rule and B7: any other program, named by a table or not."""

    def test_every_word_that_is_not_an_option( self ):
        self.assertEqual( list_texts( "cp -r src /tmp/dst" ), [ "src", "/tmp/dst" ] )
        self.assertEqual( list_texts( "mystery-tool ~/.ssh/id_rsa" ), [ "~/.ssh/id_rsa" ] )
        self.assertEqual( list_texts( "cat - x" ), [ "x" ] )

    def test_the_value_side_of_name_equals_value( self ):
        found = read( "cp x --from=~/.ssh/id" ).words
        self.assertEqual( [ ( word.text, word.expands_home ) for word in found ], [ ( "x", False ), ( "~/.ssh/id", False ) ] )
        found = read( "make DEST=~/out" ).words
        self.assertEqual( [ ( word.text, word.expands_home ) for word in found ], [ ( "~/out", True ) ] )

    def test_an_unknown_word_gives_no_path( self ):
        self.assertEqual( list_texts( "rm ? x" ), [ "x" ] )
        self.assertEqual( read_path_words( [ None, "x" ], 0 ).words, () )

    def test_text_programs_give_none( self ):
        self.assertEqual( list_texts( "echo ~/.ssh/id_rsa" ), [] )
        self.assertEqual( list_texts( "printf %s ~/.ssh/id_rsa" ), [] )


class PatternProgramTest( unittest.TestCase ):
    """B6 and B9: the pattern programs and the option table (the fourth decision, with `tail`)."""

    def test_the_first_operand_is_the_pattern( self ):
        self.assertEqual( list_texts( "grep -n 'self.state.key' src/persona_host.py" ), [ "src/persona_host.py" ] )
        self.assertEqual( list_texts( "sed -n '/id_rsa/p' notes.md" ), [ "notes.md" ] )

    def test_head_and_tail_values_are_not_paths( self ):
        for line in ( "head -c 100 server.pem", "head -c100 server.pem", "head --bytes=100 server.pem", "head -n 5 server.pem",
                      "tail -n 5 server.pem", "tail -c 100 server.pem", "tail --lines=5 server.pem" ):
            self.assertEqual( list_texts( line ), [ "server.pem" ], line )

    def test_pattern_program_values_are_not_paths( self ):
        self.assertEqual( list_texts( "grep -A 3 secret.pem src" ), [ "src" ] )
        self.assertEqual( list_texts( "grep -m 1 '.ssh/' notes.txt" ), [ "notes.txt" ] )
        self.assertEqual( list_texts( "grep -rA 3 key src" ), [ "src" ] )

    def test_a_pattern_option_makes_every_operand_a_path( self ):
        self.assertEqual( list_texts( "grep -e x a.txt" ), [ "a.txt" ] )
        self.assertEqual( list_texts( "grep -f pats.txt a.txt" ), [ "pats.txt", "a.txt" ] )
        self.assertEqual( list_texts( "grep -e secret ~/.lupin/config" ), [ "~/.lupin/config" ] )
        self.assertEqual( list_texts( "sed -f script.sed a.txt" ), [ "script.sed", "a.txt" ] )

    def test_jq_options_that_take_two_values( self ):
        self.assertEqual( list_texts( "jq --arg name value .a f.json" ), [ "f.json" ] )


class PositionTest( unittest.TestCase ):
    """B10: an unknown word holds its place."""

    def test_an_unknown_word_holds_its_place( self ):
        self.assertEqual( list_texts( "grep ? /home/p/.ssh/id_rsa" ), [ "/home/p/.ssh/id_rsa" ] )
        self.assertEqual( list_texts( "sed ? a.txt b.txt" ), [ "a.txt", "b.txt" ] )
        found = read( "git -C ? log -- src/a.py" )
        self.assertEqual( ( found.base_unknown, found.words ), ( True, () ) )


class GitTest( unittest.TestCase ):
    """B6, git: `-C`'s value and the words after `--`."""

    def test_git( self ):
        found = read( "git log -- a.py" )
        self.assertEqual( ( found.base, found.base_unknown, list_texts( "git log -- a.py" ) ), ( None, False, [ "a.py" ] ) )
        self.assertEqual( list_texts( "git commit -m 'cat ~/.lupin/notification-api.key'" ), [] )
        found = read( "git -C /w/sub status -- x" )
        self.assertEqual( ( found.base, [ word.text for word in found.words ] ), ( "/w/sub", [ "/w/sub", "x" ] ) )
        self.assertEqual( list_texts( "git -C ? log -- /etc/passwd" ), [ "/etc/passwd" ] )
        self.assertEqual( list_texts( "git -c core.pager=cat log main" ), [] )


class FindTest( unittest.TestCase ):
    """B6, find: its starting points, its own options and its runners."""

    def test_starting_points( self ):
        self.assertEqual( list_texts( "find -L ~/.ssh -type f" ), [ "~/.ssh" ] )
        self.assertEqual( read( "find -delete" ).implied_start, "." )
        self.assertEqual( list_texts( "find -L /home/persona -delete" ), [ "/home/persona" ] )
        self.assertEqual( list_texts( "find -O3 -D tree a b -name x" ), [ "a", "b" ] )
        self.assertIsNone( read( "find ? -name x" ).implied_start )

    def test_runners( self ):
        words = split( "find . -name '*.log' -exec rm -f {} + -print" )
        self.assertEqual( list_find_runs( words, 0 ), ( ( 5, 8 ), ) )
        self.assertEqual( list_find_runs( split( "find . -exec rm {} ;" ), 0 ), ( ( 3, 5 ), ) )


class TestProgramTest( unittest.TestCase ):
    """B6, `[`, `[[` and `test`."""

    def test_test_programs( self ):
        self.assertEqual( list_texts( "[[ ? == *.pem ]]" ), [] )
        self.assertEqual( list_texts( "[ ? = secret.pem ]" ), [] )
        self.assertEqual( list_texts( "[ -f /home/p/.ssh/id_rsa ]" ), [ "/home/p/.ssh/id_rsa" ] )
        self.assertEqual( list_texts( "test a.txt -nt b.txt" ), [ "a.txt", "b.txt" ] )
        self.assertEqual( list_texts( "[ -f a -a -d b ]" ), [ "a", "b" ] )
        self.assertEqual( list_texts( "[ x -a -f y ]" ), [ "y" ] )
        self.assertEqual( list_texts( "[ ! -e lock ]" ), [ "lock" ] )
        self.assertEqual( list_texts( "[ -n x.pem ]" ), [] )


if __name__ == "__main__":
    unittest.main()
