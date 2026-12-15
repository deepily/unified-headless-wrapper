"""
The reader's tables: the nine opaque reasons and the lookup that finds which one a reason text fills (the stage-1
plan, Section A), and the grammars of Section B, B8, held against the ruled table typed in from the spec.
"""
import unittest

from uhw_trust_gate.reader_tables import OPAQUE_REASONS, OPTION_GRAMMARS, PREFIX_GRAMMARS, find_opaque_reason

FILLED = {
    "the line does not parse as bash"                                         : "the line does not parse as bash",
    "the program is held in a variable or a substitution"                     : "the program is held in a variable or a substitution",
    "the prefix sudo runs a program held in a variable or a substitution"     : "the prefix {prefix} runs a program held in a variable or a substitution",
    "the prefix timeout is given an option the gate does not know, --frob"    : "the prefix {prefix} is given an option the gate does not know, {option}",
    "a shell is handed text built at run time"                                : "a shell is handed text built at run time",
    "a shell reads its commands from a pipe"                                  : "a shell reads its commands from a pipe",
    "eval is handed text built at run time"                                   : "eval is handed text built at run time",
    "find runs a program held in a variable or a substitution"                : "{program} runs a program held in a variable or a substitution",
    "the program's name is a pattern the shell matches against files at run time" : "the program's name is a pattern the shell matches against files at run time",
}

# Section 9's table, typed in from the spec and its amendment of 2026-12-15, with the long forms the plan's B8 holds.
# Each row: valued, flags, joined-only, folder options, runs-nothing, leading words, number option, skips assignments,
# unknown tail.
RULED_TABLE = {
    "sudo"   : ( "-u -g -h -p -C -D -T -R -U -r -t --user --group --host --prompt --chdir --close-from --command-timeout --chroot --other-user --role --type",
                 "-E -H -n -k -K -b -A -S -P -B --preserve-env --set-home --non-interactive --reset-timestamp --remove-timestamp --background --askpass --stdin --preserve-groups --bell",
                 "", "-D --chdir", "", 0, False, True, False ),
    "env"    : ( "-u --unset -C --chdir", "-i --ignore-environment -", "", "-C --chdir", "", 0, False, True, False ),
    "exec"   : ( "-a", "-c -l", "", "", "", 0, False, False, False ),
    "nohup"  : ( "", "", "", "", "", 0, False, False, False ),
    "time"   : ( "-f --format -o --output", "-p -v --verbose -a --append", "", "", "", 0, False, False, False ),
    "command": ( "", "-p", "", "", "-v -V", 0, False, False, False ),
    "timeout": ( "-s --signal -k --kill-after", "--preserve-status --foreground -v --verbose", "", "", "", 1, False, False, False ),
    "nice"   : ( "-n --adjustment", "", "", "", "", 0, True, False, False ),
    "ionice" : ( "-c --class -n --classdata", "-t --ignore", "", "", "", 0, False, False, False ),
    "setsid" : ( "", "-c --ctty -f --fork -w --wait", "", "", "", 0, False, False, False ),
    "stdbuf" : ( "-i --input -o --output -e --error", "", "", "", "", 0, False, False, False ),
    "xargs"  : ( "-n -I -P -L -d -s -E -a --max-args --max-procs --max-lines --delimiter --max-chars --eof --arg-file",
                 "-0 --null -r --no-run-if-empty -t --verbose -x --exit", "-i --replace", "", "", 0, False, False, True ),
    "builtin": ( "", "", "", "", "", 0, False, False, False ),
}


class OpaqueReasonTest( unittest.TestCase ):

    def test_there_are_nine_reasons_each_with_a_source( self ):
        self.assertEqual( len( OPAQUE_REASONS ), 9 )
        for wording, source in OPAQUE_REASONS[ :8 ]: self.assertTrue( source.startswith( "spec, Section 17: " ), wording )
        self.assertEqual( OPAQUE_REASONS[ 8 ][ 1 ], "spec, amendment of 2026-12-15: PROGRAM_PATTERN" )

    def test_each_reason_filled_with_sample_words_is_found( self ):
        for text, wording in FILLED.items(): self.assertEqual( find_opaque_reason( text ), wording, text )
        self.assertEqual( set( FILLED.values() ), { wording for wording, _ in OPAQUE_REASONS } )

    def test_a_placeholder_matches_exactly_one_word( self ):
        self.assertIsNone( find_opaque_reason( "the prefix sudo env runs a program held in a variable or a substitution" ) )
        self.assertIsNone( find_opaque_reason( "the prefix  runs a program held in a variable or a substitution" ) )

    def test_a_text_matching_no_reason_gives_none( self ):
        for text in ( "", "it looked odd", "the line does not parse as bash!", "The line does not parse as bash" ):
            self.assertIsNone( find_opaque_reason( text ), text )



class GrammarTableTest( unittest.TestCase ):
    """B8: the prefix table is the ruled table, entry for entry, and every entry names its source."""

    def test_the_prefix_tables_keys_are_exactly_the_thirteen( self ):
        self.assertEqual( set( PREFIX_GRAMMARS ), set( RULED_TABLE ) )
        self.assertEqual( len( PREFIX_GRAMMARS ), 13 )

    def test_prefix_table_equals_the_ruled_table( self ):
        for name, row in RULED_TABLE.items():
            grammar  = PREFIX_GRAMMARS[ name ]
            held     = ( set( grammar.valued ), set( grammar.flags ), set( grammar.joined_only ), set( grammar.folder_options ), set( grammar.runs_nothing ),
                         grammar.leading_words, grammar.number_option, grammar.skips_assignments, grammar.unknown_tail )
            expected = tuple( set( entry.split() ) if isinstance( entry, str ) else entry for entry in row )
            self.assertEqual( held, expected, name )

    def test_every_entry_has_a_source( self ):
        for name, grammar in list( PREFIX_GRAMMARS.items() ) + list( OPTION_GRAMMARS.items() ):
            self.assertTrue( grammar.source, name )
            for table in ( value for value in vars( grammar ).values() if isinstance( value, dict ) ):
                for option, source in table.items(): self.assertTrue( isinstance( source, str ) and source, ( name, option ) )

    def test_the_option_table_names_head_tail_and_the_nine_pattern_programs( self ):
        self.assertEqual( set( OPTION_GRAMMARS ), { "head", "tail", "grep", "egrep", "fgrep", "rg", "sed", "awk", "gawk", "jq", "yq" } )
        for name in ( "head", "tail" ): self.assertEqual( set( OPTION_GRAMMARS[ name ].valued ), { "-c", "-n", "--bytes", "--lines" }, name )


if __name__ == "__main__":
    unittest.main()
