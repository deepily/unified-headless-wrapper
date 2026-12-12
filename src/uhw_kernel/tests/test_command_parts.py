"""Unit tests of which texts of a command line are judged (rows 343 and 347)."""
import unittest

from uhw_kernel.command_parts import list_judged_parts, list_programs, split_outside_quotes

RESET = "git reset --hard"


def is_judged( line, command ):
    """Say whether a command is one of the line's judged parts."""
    return command in list_judged_parts( line )


class EachPartIsJudgedAlone( unittest.TestCase ):
    """The tests of each part is judged alone."""

    def test_a_command_after_a_connector_is_a_part( self ):
        """Check a command after a connector is a part."""
        for line in ( "git status; git reset --hard", "git status && git reset --hard", "git fetch || git reset --hard",
                      "git log | git reset --hard", "git status\ngit reset --hard", "(git status) && git reset --hard", "true & git reset --hard" ):
            self.assertTrue( is_judged( line, RESET ), line )

    def test_a_line_of_one_command_is_one_part( self ):
        """Check a line of one command is one part."""
        self.assertEqual( list_judged_parts( "git fetch" ), [ "git fetch" ] )


class QuotedTextIsNotJudged( unittest.TestCase ):
    """The tests of quoted text is not judged."""

    def test_a_separator_inside_quotes_ends_no_part( self ):
        """Check a separator inside quotes ends no part."""
        for line in ( 'git commit -m "a; git reset --hard"', 'git commit -m "a; git reset --hard HEAD~1 now"', "git commit -m 'a && git reset --hard'",
                      'git commit -m "stop using psql; DROP the old habit"', 'git log --grep="a|b"' ):
            self.assertEqual( len( list_judged_parts( line ) ), 1, line )

    def test_an_echo_of_a_command_runs_one_program( self ):
        """Check an echo of a command runs one program."""
        self.assertEqual( list_programs( 'echo "note; git reset --hard origin/main" >> log.txt' ), [ "echo" ] )
        self.assertEqual( list_programs( 'echo "docker rm -f lupin-postgres"' ), [ "echo" ] )

    def test_a_part_after_a_quoted_string_is_still_found( self ):
        """Check a part after a quoted string is still found."""
        self.assertTrue( is_judged( 'git commit -m "a;b" && git reset --hard', RESET ) )

    def test_a_quote_never_closed_is_read_as_not_opened( self ):
        """Check a quote never closed is read as not opened."""
        self.assertTrue( is_judged( 'echo "a; git reset --hard', RESET ) )
        self.assertIn( "psql", list_programs( '" ; psql lupin' ) )
        self.assertEqual( len( split_outside_quotes( "echo 'a; b' \"c; d" )[ 0 ] ), 2 )


class TextHandedToAShellIsJudged( unittest.TestCase ):
    """The tests of text handed to a shell is judged."""

    def test_the_text_after_a_shells_c_option( self ):
        """Check the text after a shells c option."""
        for line in ( 'bash -c "git reset --hard"', "sh -c 'git reset --hard'", 'dash -c "git reset --hard"', 'zsh -c "git reset --hard"',
                      '/bin/bash -c "git reset --hard"', 'bash -lc "git reset --hard"', 'bash -o pipefail -c "git reset --hard"', 'bash --login -c "git reset --hard"',
                      'sudo bash -c "git reset --hard"', 'env A=1 bash -c "git reset --hard"', 'A=1 bash -c "git reset --hard"',
                      'rbash -c "git reset --hard"', 'bash -c -e "git reset --hard"', 'bash -ec -x "git reset --hard"',
                      'sudo -u bob bash -c "git reset --hard"', 'env -i bash -c "git reset --hard"', 'timeout 5 bash -c "git reset --hard"' ):
            self.assertTrue( is_judged( line, RESET ), line )

    def test_the_handed_text_is_divided_as_a_line_is( self ):
        """Check the handed text is divided as a line is."""
        self.assertTrue( is_judged( 'bash -c "git status; git reset --hard"', RESET ) )
        self.assertEqual( list_programs( 'bash -c "psql lupin -c \'DROP TABLE x\'"' ), [ "bash", "psql" ] )

    def test_a_shell_not_on_the_list_hands_over_nothing( self ):
        """Check a shell not on the list hands over nothing."""
        self.assertEqual( list_programs( 'busybox sh -c "psql lupin"' ), [ "busybox" ] )

    def test_eval_hands_over_its_arguments( self ):
        """Check eval hands over its arguments."""
        self.assertTrue( is_judged( 'eval "git reset --hard"', RESET ) )
        self.assertTrue( is_judged( "eval git reset --hard", RESET ) )

    def test_any_depth( self ):
        """Check any depth."""
        self.assertEqual( list_programs( "bash -c \"sh -c 'eval pkill -f lupin_kernel'\"" ), [ "bash", "sh", "eval", "pkill" ] )
        self.assertIn( "pkill", list_programs( "timeout 5 bash -c \"sudo -u bob sh -c 'nice eval pkill -f lupin_kernel'\"" ) )

    def test_a_part_after_the_shell_is_still_found( self ):
        """Check a part after the shell is still found."""
        self.assertTrue( is_judged( 'bash -c "ls" && git reset --hard', RESET ) )

    def test_a_shell_given_a_script_file_hands_over_nothing( self ):
        """Check a shell given a script file hands over nothing."""
        self.assertEqual( list_judged_parts( "bash run.sh -c x" ), [ "bash run.sh -c x" ] )
        self.assertEqual( list_judged_parts( "bash" ), [ "bash" ] )


class AProgramAfterAPrefixIsFound( unittest.TestCase ):
    """The tests of a program after a prefix is found."""

    def test_a_prefix_with_options_or_values_of_its_own( self ):
        """Check a prefix with options or values of its own."""
        for line in ( "sudo psql lupin", "sudo -u bob psql lupin", "env -i psql lupin", "timeout 5 psql lupin", "nice psql lupin", "nice -n 5 psql lupin",
                      "ionice -c 3 psql lupin", "setsid psql lupin", "stdbuf -oL psql lupin", "xargs psql lupin", "A=1 timeout 5 /usr/bin/psql lupin", "sudo timeout 5 psql lupin" ):
            self.assertIn( "psql", list_programs( line ), line )

    def test_a_part_with_no_prefix_runs_its_first_word_only( self ):
        """Check a part with no prefix runs its first word only."""
        self.assertEqual( list_programs( "echo kill" ), [ "echo" ] )
        self.assertEqual( list_programs( "grep psql notes.txt" ), [ "grep" ] )

    def test_after_a_prefix_an_argument_is_tried_too( self ):
        """Check after a prefix an argument is tried too."""
        self.assertIn( "kill", list_programs( "sudo echo kill" ) )


class SubstitutionsAreJudged( unittest.TestCase ):
    """The tests of substitutions are judged."""

    def test_backticks_and_dollar_parentheses( self ):
        """Check backticks and dollar parentheses."""
        for line in ( "echo `git reset --hard`", "x=$(git reset --hard)", 'echo "now $(git reset --hard)"', 'echo "now `git reset --hard`"',
                      'echo "$(echo "$(git reset --hard)")"' ):
            self.assertTrue( is_judged( line, RESET ), line )

    def test_nothing_inside_single_quotes( self ):
        """Check nothing inside single quotes."""
        for line in ( "echo 'now $(git reset --hard)'", "echo 'now `git reset --hard`'" ):
            self.assertEqual( list_programs( line ), [ "echo" ], line )

    def test_a_substitution_inside_handed_text( self ):
        """Check a substitution inside handed text."""
        self.assertTrue( is_judged( "bash -c 'echo $(git reset --hard)'", RESET ) )


class FormsThatAreNotJudged( unittest.TestCase ):
    """The forms the spec lists as beyond a rule that reads text."""

    def test_a_program_named_by_a_variable( self ):
        """Check a program named by a variable."""
        self.assertNotIn( "git", list_programs( "g=git; $g reset --hard" ) )

    def test_text_piped_to_a_shell( self ):
        """Check text piped to a shell."""
        self.assertEqual( list_programs( 'echo "git reset --hard" | sh' ), [ "echo", "sh" ] )

    def test_a_command_started_from_another_language( self ):
        """Check a command started from another language."""
        self.assertEqual( list_programs( "python3 -c \"import os; os.system('git reset --hard')\"" ), [ "python3" ] )


if __name__ == "__main__":
    unittest.main()
