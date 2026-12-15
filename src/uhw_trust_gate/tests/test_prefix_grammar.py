"""
The prefix grammar's tests (the stage-1 plan, B1 to B5, with the rulings of 2026-12-15). Every test gives words, not
a line: a word written `?` stands for a word unknown until run time (None).
"""
import shlex
import unittest

from uhw_trust_gate.path_grammar import read_path_words
from uhw_trust_gate.prefix_grammar import mark_run_time_words, read_prefixes
from uhw_trust_gate.reader_tables import PREFIX_OPTION, PREFIX_UNKNOWN


def split( text ):
    """Return the words of a text, split as the shell would, with each `?` word made None."""
    return [ None if word == "?" else word for word in shlex.split( text ) ]


def find_program( text ):
    """Return the program word a text's prefixes run, or None."""
    words   = split( text )
    reading = read_prefixes( words )
    return None if reading.program_index is None else words[ reading.program_index ]


def list_path_texts( text ):
    """Return the path texts of a text's act, after its prefixes and the words xargs fills are read."""
    words   = split( text )
    reading = read_prefixes( words )
    marked  = mark_run_time_words( words, reading )
    return [ word.text for word in read_path_words( marked, reading.program_index ).words ]


class EachPrefixTest( unittest.TestCase ):
    """TG-Parser-2: each prefix gives exactly its program (the reference's test 17, and `builtin`)."""

    def test_each_prefix_gives_its_program( self ):
        lines = { "sudo -u root rm -rf ~/": "rm", "env FOO=1 rm -rf ~/": "rm", "env -u PYTHONPATH python3 x.py": "python3", "exec rm -rf ~": "rm",
                  "nohup rm -rf ~/": "rm", "time -p make": "make", "command rm -rf ~": "rm", "timeout -s KILL 5 git push -f": "git",
                  "timeout --signal=KILL 5 git push": "git", "nice -n 10 rm x": "rm", "nice -10 rm x": "rm", "ionice -c 3 rm x": "rm",
                  "setsid -f rm x": "rm", "stdbuf -oL python3 x.py": "python3", "xargs -n 1 rm": "rm", "sudo env timeout 5 nice rm x": "rm",
                  "builtin echo hi": "echo", "/usr/bin/sudo rm x": "rm" }
        for line, program in lines.items(): self.assertEqual( find_program( line ), program, line )

    def test_a_word_that_is_no_prefix_is_the_program( self ):
        reading = read_prefixes( split( "rm -rf x" ) )
        self.assertEqual( ( reading.program_index, reading.reason ), ( 0, "" ) )


class OptionFormsTest( unittest.TestCase ):
    """B2, with the fifth decision: every option form, and clusters read to their end."""

    def test_each_form_is_read( self ):
        lines = { "nice -n5 x": "x", "stdbuf -oL cmd": "cmd", "timeout --kill-after=5 10 rm x": "rm", "sudo -- rm x": "rm",
                  "env A=1 B=2 rm x": "rm", "sudo A=1 rm x": "rm", "nice -10 rm x": "rm", "env - rm x": "rm", "xargs -0r rm": "rm" }
        for line, program in lines.items(): self.assertEqual( find_program( line ), program, line )

    def test_a_cluster_is_read_to_its_end( self ):
        self.assertEqual( find_program( "sudo -Eu git ls" ), "ls" )
        self.assertEqual( find_program( "xargs -0rn1 rm" ), "rm" )
        self.assertEqual( find_program( "timeout -vk 5 10 rm x" ), "rm" )
        reading = read_prefixes( split( "xargs -rI{} rm {}" ) )
        self.assertEqual( ( reading.program_index, reading.replacement ), ( 2, "{}" ) )

    def test_a_letter_the_grammar_does_not_hold_stays_opaque( self ):
        reading = read_prefixes( split( "sudo -iu bob ls" ) )
        self.assertEqual( ( reading.program_index, reading.reason ), ( None, PREFIX_OPTION.format( prefix="sudo", option="-iu" ) ) )


class UnknownOptionTest( unittest.TestCase ):
    """B3: an option a prefix does not know, and a program that is None."""

    def test_an_unknown_option_is_opaque( self ):
        self.assertEqual( read_prefixes( split( "sudo -i" ) ).reason, PREFIX_OPTION.format( prefix="sudo", option="-i" ) )
        self.assertEqual( read_prefixes( split( "env -S 'rm -rf /' x" ) ).reason, PREFIX_OPTION.format( prefix="env", option="-S" ) )
        self.assertEqual( read_prefixes( split( "sudo --login ls" ) ).reason, PREFIX_OPTION.format( prefix="sudo", option="--login" ) )

    def test_a_program_unknown_until_run_time_is_opaque( self ):
        reading = read_prefixes( split( "timeout 5 ?" ) )
        self.assertEqual( ( reading.program_index, reading.reason ), ( None, PREFIX_UNKNOWN.format( prefix="timeout" ) ) )
        self.assertEqual( read_prefixes( split( "xargs ?" ) ).reason, PREFIX_UNKNOWN.format( prefix="xargs" ) )

    def test_builtin_takes_no_option( self ):
        self.assertEqual( read_prefixes( split( "builtin -p cd /x" ) ).reason, PREFIX_OPTION.format( prefix="builtin", option="-p" ) )
        self.assertEqual( find_program( "builtin cd /x" ), "cd" )
        self.assertEqual( find_program( "builtin eval ?" ), "eval" )


class NothingToRunTest( unittest.TestCase ):
    """B4: a prefix with nothing to run, `command -v`, nesting, and xargs's unknown last word."""

    def test_a_prefix_with_nothing_to_run_is_its_own_program( self ):
        for line, program in { "env": "env", "env FOO=1": "env", "command -v git": "command", "command -V git": "command", "timeout 5": "timeout" }.items():
            self.assertEqual( find_program( line ), program, line )

    def test_xargs_ends_its_programs_words_with_one_unknown_word( self ):
        words   = split( "xargs rm" )
        reading = read_prefixes( words )
        self.assertEqual( ( words[ reading.program_index ], reading.unknown_tail ), ( "rm", True ) )
        self.assertEqual( mark_run_time_words( words, reading ), [ "xargs", "rm", None ] )
        self.assertEqual( list_path_texts( "xargs rm" ), [] )


class OptionValueTest( unittest.TestCase ):
    """B5: a value of a prefix's option is never the program."""

    def test_a_value_is_never_the_program( self ):
        self.assertEqual( find_program( "timeout -s kill 5 echo hi" ), "echo" )
        self.assertEqual( find_program( "sudo -u git ls" ), "ls" )
        self.assertEqual( find_program( "sudo -u ? ls" ), "ls" )


class ReadingFieldsTest( unittest.TestCase ):
    """B1's tests of `PrefixReading`, with the sixth decision on xargs and sudo."""

    def test_folders( self ):
        reading = read_prefixes( split( "sudo -D ? cat x" ) )
        self.assertEqual( ( reading.folder_unknown, reading.reason, reading.program_index ), ( True, "", 3 ) )
        self.assertEqual( read_prefixes( split( "env --chdir=/etc cat passwd" ) ).folder, "/etc" )
        reading = read_prefixes( split( "env -C /etc cat passwd" ) )
        self.assertEqual( ( reading.program_index, reading.folder ), ( 3, "/etc" ) )
        self.assertEqual( read_path_words( split( "env -C /etc cat passwd" ), 3 ).indexes, ( 4, ) )
        self.assertEqual( read_prefixes( split( "sudo -D /a env -C b cat x" ) ).folder, "/a/b" )
        self.assertIsNone( read_prefixes( split( "rm x" ) ).folder )

    def test_xargs_replacement( self ):
        for line in ( "xargs -I % cp % /tmp/", "xargs -I{} cp {} /tmp/", "xargs -I{} cp {}.bak /tmp/" ):
            self.assertIsNotNone( read_prefixes( split( line ) ).replacement, line )
            self.assertEqual( list_path_texts( line ), [ "/tmp/" ], line )
        self.assertEqual( list_path_texts( "xargs -I % mv % %.old" ), [] )

    def test_xargs_joined_only_replacement( self ):
        reading = read_prefixes( split( "xargs -i cp {} /tmp/" ) )
        self.assertEqual( ( reading.program_index, reading.replacement ), ( 2, "{}" ) )
        self.assertEqual( list_path_texts( "xargs -i cp {} /tmp/" ), [ "/tmp/" ] )
        reading = read_prefixes( split( "xargs --replace=X mv X /tmp" ) )
        self.assertEqual( ( reading.program_index, reading.replacement ), ( 2, "X" ) )
        self.assertEqual( mark_run_time_words( split( "xargs --replace=X mv X /tmp" ), reading )[ 3 ], None )
        self.assertEqual( read_prefixes( split( "xargs -iX mv X /tmp" ) ).replacement, "X" )
        self.assertEqual( find_program( "xargs -i rm" ), "rm" )

    def test_sudos_amended_long_forms_take_a_value( self ):
        self.assertEqual( find_program( "sudo --role r ls" ), "ls" )
        self.assertEqual( find_program( "sudo --other-user=bob ls" ), "ls" )
        self.assertEqual( find_program( "sudo --command-timeout 5 ls" ), "ls" )


if __name__ == "__main__":
    unittest.main()
