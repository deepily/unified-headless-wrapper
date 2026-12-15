"""
The reader's tables: the eight opaque reasons and the lookup that finds which one a reason text fills
(the stage-1 plan, Section A, the row that creates `reader_tables.py`).
"""
import unittest

from uhw_trust_gate.reader_tables import OPAQUE_REASONS, find_opaque_reason

FILLED = {
    "the line does not parse as bash"                                         : "the line does not parse as bash",
    "the program is held in a variable or a substitution"                     : "the program is held in a variable or a substitution",
    "the prefix sudo runs a program held in a variable or a substitution"     : "the prefix {prefix} runs a program held in a variable or a substitution",
    "the prefix timeout is given an option the gate does not know, --frob"    : "the prefix {prefix} is given an option the gate does not know, {option}",
    "a shell is handed text built at run time"                                : "a shell is handed text built at run time",
    "a shell reads its commands from a pipe"                                  : "a shell reads its commands from a pipe",
    "eval is handed text built at run time"                                   : "eval is handed text built at run time",
    "find runs a program held in a variable or a substitution"                : "{program} runs a program held in a variable or a substitution",
}


class OpaqueReasonTest( unittest.TestCase ):

    def test_there_are_eight_reasons_each_with_a_source( self ):
        self.assertEqual( len( OPAQUE_REASONS ), 8 )
        for wording, source in OPAQUE_REASONS: self.assertTrue( source.startswith( "spec, Section 17: " ), wording )

    def test_each_reason_filled_with_sample_words_is_found( self ):
        for text, wording in FILLED.items(): self.assertEqual( find_opaque_reason( text ), wording, text )
        self.assertEqual( set( FILLED.values() ), { wording for wording, _ in OPAQUE_REASONS } )

    def test_a_placeholder_matches_exactly_one_word( self ):
        self.assertIsNone( find_opaque_reason( "the prefix sudo env runs a program held in a variable or a substitution" ) )
        self.assertIsNone( find_opaque_reason( "the prefix  runs a program held in a variable or a substitution" ) )

    def test_a_text_matching_no_reason_gives_none( self ):
        for text in ( "", "it looked odd", "the line does not parse as bash!", "The line does not parse as bash" ):
            self.assertIsNone( find_opaque_reason( text ), text )


if __name__ == "__main__":
    unittest.main()
