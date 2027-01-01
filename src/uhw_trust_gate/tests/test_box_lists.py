"""
The builder's own tests of the box's launch line: the frame, the hidden names, what is absent, and what the module loads.

The plan of the third stage, its rows on the module, the frame and the lists, and "B4's acceptance tests, in full". Every
expected name is typed here from the spec of the box's writable and hidden lists, never read from the module under test.

One host here holds the machine-wide hook file, as the reference's tests do: a box that writes its folder refuses without it.
"""
import itertools
import os
import subprocess
import sys
import unittest

from uhw_trust_gate import box_line, contract
from uhw_trust_gate.box_line import build_box_options, build_boxed_line, list_hidden_paths, list_writable_folders
from uhw_trust_gate.contract import BoxFacts
from uhw_trust_gate.tests.test_box_line import FULL, WRITABLE, FakeHost

SOURCE_FOLDER = os.path.dirname( os.path.dirname( os.path.abspath( contract.__file__ ) ) )
ANTIGRAVITY   = "/home/x/.gemini/antigravity-cli"
HIDDEN_LUPIN  = ( "/home/x/.lupin/config", "/home/x/.lupin/a.env", "/home/x/.lupin/notification-api.key", "/home/x/.lupin/other.key",
                  "/home/x/.lupin/cosa-voice-registration-1.json" )                                                                       # the lists' spec, Section 3
CLAUDE_SIGN   = "/home/x/.claude/.credentials.json"
GEMINI_SIGN   = "/home/x/.gemini/antigravity-cli/antigravity-oauth-token"
NEVER_HIDDEN  = ( "/home/x/.lupin/kernel-owner-address", "/home/x/.lupin/config.bak", "/home/x/.git-credentials" )
WORK_FOLDERS  = ( "/srv/main/.git/objects", "/srv/main/.git/refs", "/srv/main/.git/logs" )                                                 # the amendment of 2026-12-17, Section 1, less `worktrees` (second part, 4)
FACTS         = BoxFacts( "/w/own", "/srv/main", ANTIGRAVITY, "/home/x", "/home/x/.lupin/notification-api.key" )


def list_bound( options, option ):
    """
    Return the ( source, target ) pairs one of bubblewrap's two-word options names, in order.

    Requires:
        - options is a list of words; option takes two words after it

    Ensures:
        - returns one pair for each time the option stands in the list

    Raises:
        - IndexError when the option stands last with fewer than two words after it
    """
    return [ ( options[ index + 1 ], options[ index + 2 ] ) for index, word in enumerate( options ) if word == option ]


class ModuleTest( unittest.TestCase ):
    """The plan's row on the module: the contract's own records, and nothing of the reader loaded."""

    def test_the_records_are_the_contracts( self ):
        self.assertIs( box_line.BoxFacts, contract.BoxFacts )
        self.assertIs( box_line.BoxRefused, contract.BoxRefused )

    def test_importing_the_box_loads_neither_the_parser_nor_the_reader( self ):
        script = "import sys; import uhw_trust_gate.box_line; print( sorted( { 'tree_sitter', 'uhw_trust_gate.plain_reader', 'uhw_trust_gate.box_line' } & set( sys.modules ) ) )"
        done   = subprocess.run( [ sys.executable, "-c", script ], capture_output=True, text=True, timeout=60, env={ "PYTHONPATH": SOURCE_FOLDER } )
        self.assertEqual( ( done.returncode, done.stdout.strip() ), ( 0, "['uhw_trust_gate.box_line']" ), done.stderr )


class ForbiddenOptionsTest( unittest.TestCase ):
    """TG-Box-2: no line the function returns holds either option, whatever the facts' optional fields."""

    def test_no_line_holds_either_option_over_every_combination_of_the_optional_fields( self ):
        bare  = FakeHost( files=[ "/home/x/.gemini/config/hooks.json" ], folders=WRITABLE + [ "/main/.git" ] )
        count = 0
        for host in ( FULL, bare ):
            for other, persona, shared, key in itertools.product( ( (), ( "/home/x/.gemini/config", ) ), ( "", "/home/x/.lupin/kernel/personas/own" ),
                                                                  ( (), ( "/data/reviews", ) ), ( "", "/home/x/.lupin/notification-api.key" ) ):
                facts = BoxFacts( "/w/own", "/main", ANTIGRAVITY, "/home/x", key, other_engine_state=other, persona_folder=persona, shared_folders=shared )
                line  = build_boxed_line( [ "agy", "--agent", "a b" ], facts, host )
                self.assertNotIn( "--die-with-parent", line ); self.assertNotIn( "--new-session", line )
                self.assertEqual( line[ -3 : ], [ "agy", "--agent", "a b" ] )
                count += 1
        self.assertEqual( count, 32 )


class HiddenNamesTest( unittest.TestCase ):
    """Each secret name of the lists' spec, Section 3, is hidden, and each name beside it is not."""

    def setUp( self ):
        self.host = FakeHost( files=HIDDEN_LUPIN + ( CLAUDE_SIGN, GEMINI_SIGN ) + NEVER_HIDDEN )

    def test_each_secret_is_hidden_and_no_other_name_is( self ):
        facts    = BoxFacts( "/w/own", "/srv/main", "/data/engine", "/home/x", "/home/x/.lupin/notification-api.key" )
        files, _ = list_hidden_paths( facts, self.host )
        self.assertEqual( sorted( files ), sorted( HIDDEN_LUPIN + ( CLAUDE_SIGN, GEMINI_SIGN ) ) )
        for name in NEVER_HIDDEN: self.assertNotIn( name, files )

    def test_the_personas_own_sign_in_is_left_and_the_other_engines_is_hidden( self ):
        files, _ = list_hidden_paths( FACTS, self.host )
        self.assertNotIn( GEMINI_SIGN, files )
        self.assertIn( CLAUDE_SIGN, files )


class AbsentTest( unittest.TestCase ):
    """What does not exist on the host, or is named twice, and what the options then hold."""

    def test_a_work_folder_of_git_that_is_absent_is_not_bound_and_git_is_read_only_all_the_same( self ):
        for absent in WORK_FOLDERS:
            present = [ folder for folder in WORK_FOLDERS if folder != absent ]
            options = build_box_options( FACTS, FakeHost( folders=[ "/w/own", ANTIGRAVITY, "/srv/main/.git", "/srv/main/.git/refs/heads" ] + present ) )
            bound   = list_bound( options, "--bind" )
            self.assertNotIn( ( absent, absent ), bound, absent )
            for folder in present: self.assertIn( ( folder, folder ), bound, folder )
            self.assertIn( ( "/srv/main/.git", "/srv/main/.git" ), list_bound( options, "--ro-bind" ), absent )

    def test_a_folder_named_twice_is_listed_once_in_its_first_place( self ):
        facts = BoxFacts( "/w/own", "/srv/main", ANTIGRAVITY, "/home/x", "", persona_folder="/w/own", shared_folders=( "/data/reviews/", "/data/other", "/data/reviews" ) )
        self.assertEqual( list_writable_folders( facts ), [ "/w/own", ANTIGRAVITY, "/data/reviews", "/data/other" ] )

    def test_a_hidden_name_that_does_not_exist_is_not_in_the_options( self ):
        options = build_box_options( FACTS, FakeHost( folders=[ "/w/own", ANTIGRAVITY, "/srv/main/.git" ] ) )
        self.assertNotIn( "/dev/null", options ); self.assertNotIn( "--tmpfs", options )
        self.assertNotIn( "/home/x/.lupin/notification-api.key", options ); self.assertNotIn( "/home/x/.docker", options )

    def test_the_ssh_folder_is_hidden_only_where_gits_own_file_is_a_file( self ):
        ssh, git = "/home/x/.ssh", "/home/x/.git-credentials"
        self.assertIn( ssh, list_hidden_paths( FACTS, FakeHost( files=[ git ], folders=[ ssh ] ) )[ 1 ] )
        self.assertNotIn( ssh, list_hidden_paths( FACTS, FakeHost( folders=[ ssh ] ) )[ 1 ] )
        self.assertNotIn( ssh, list_hidden_paths( FACTS, FakeHost( folders=[ ssh, git ] ) )[ 1 ] )


if __name__ == "__main__":
    unittest.main()
