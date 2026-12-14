"""
The parser's library is installed and reads a command: `tree_sitter` with the bash grammar finds a command's program.
No reader beyond this (the overnight brief, item 3).
"""
import unittest

import tree_sitter_bash
from tree_sitter import Language, Parser


def find_first_program( line ):
    """
    Return the text of the first command name in a line, as the bash grammar reads it.

    Requires:
        - line is a string

    Ensures:
        - returns None when the line holds no command

    Raises:
        - nothing
    """
    tree    = Parser( Language( tree_sitter_bash.language() ) ).parse( line.encode( "utf-8" ) )
    waiting = [ tree.root_node ]
    while waiting:
        node = waiting.pop( 0 )
        if node.type == "command_name": return node.text.decode( "utf-8" )
        waiting += node.children
    return None


class ParserLibraryTest( unittest.TestCase ):

    def test_the_grammar_finds_the_program( self ):
        self.assertEqual( find_first_program( "/usr/bin/rm -rf ~/foo 'a b' | grep x" ), "/usr/bin/rm" )

    def test_a_quoted_mention_is_not_a_program( self ):
        self.assertEqual( find_first_program( "echo 'rm -rf ~'" ), "echo" )

    def test_an_empty_line_has_no_program( self ):
        self.assertIsNone( find_first_program( "" ) )


if __name__ == "__main__":
    unittest.main()
