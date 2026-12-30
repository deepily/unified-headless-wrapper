"""
The builder's own tests of the rules' module, beyond the reference's copied tests (the plan of the second stage, rows R2 to R6).

Every expected value here is typed by hand from the reference's text or the seam's spec, never read from the module.
"""
import os
import unittest

import uhw_trust_gate.contract as contract
import uhw_trust_gate.plain_reader_tables as tables
import uhw_trust_gate.reader_tables as reader_tables
from uhw_trust_gate import act_rules
from uhw_trust_gate.corpus.tools import relabel
from uhw_trust_gate.tests import test_import_census as census
from uhw_trust_gate.contract import Act, PersonaBounds

PACKAGE_FOLDER = os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) )
OLD_COPY       = "uhw_trust_gate.corpus.tools.reference_rules"
HOME           = "/home/persona"
MAIN           = "/mnt/lupin-data/lupin"
WORKTREE       = MAIN + "/.claude/worktrees/persona-a"
BOUNDS         = PersonaBounds( "persona-a", "implementer", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/notification-api.key" )

KEY_FILE_SENTENCE     = "a persona may not read key files or credentials; use the tools on your list, or ask your manager"   # the reference's text
PRINT_SENTENCE        = "this command prints the environment or a variable that holds a key"                                  # the reference's text
MODES                 = { "opaque": "enforce", "protected_folder": "enforce", "credential_read": "enforce", "kernel_owned_file": "enforce", "history": "ask", "credential_print": "observe" }   # the seam, Section 4
DROPPED_FROM_CONTRACT = ( "Act", "PersonaBounds", "RuleMatch" )
DROPPED_FROM_TABLES   = ( "PROGRAM_UNWRITTEN", "CD_UNFOLLOWED", "FUNCTION", "UNREADABLE", "SHELL_TEXT", "SPLIT_WORD", "FIND_RUNS", "PREFIX_OPTION", "REWRITES", "PLAIN_REFUSAL" )


def build_act( text, targets=(), redirects=() ):
    """Return an act for a one-command line run in the worktree."""
    words = tuple( text.split() )
    return Act( text, words, ( words[ 0 ], ), tuple( targets ), tuple( redirects ), "", WORKTREE )


class DroppedDefinitionsTest( unittest.TestCase ):
    """Row R2: the copy drops the reference's own definitions and takes the package's in their place."""

    def test_each_record_is_the_contracts_own( self ):
        for name in DROPPED_FROM_CONTRACT: self.assertIs( getattr( act_rules, name ), getattr( contract, name ), name )

    def test_each_reason_and_the_sentence_are_the_plain_tables_own( self ):
        for name in DROPPED_FROM_TABLES: self.assertIs( getattr( act_rules, name ), getattr( tables, name ), name )

    def test_the_git_lists_typed_in_the_module_equal_the_kept_tables( self ):
        self.assertEqual( act_rules.GIT_FLAGS, frozenset( reader_tables.GIT_FLAGS ) )
        self.assertEqual( act_rules.GIT_VALUED, frozenset( reader_tables.GIT_VALUED ) )


class TypedSentenceTest( unittest.TestCase ):
    """Rows R3 and R4: the two sentences, typed from the reference's text, against the rules' own output."""

    def test_the_key_file_sentence_with_its_pattern( self ):
        text, key = act_rules.match_credential_read( build_act( "cat " + HOME + "/.ssh/id_rsa", targets=[ HOME + "/.ssh/id_rsa" ] ), BOUNDS )
        self.assertEqual( ( text, key ), ( KEY_FILE_SENTENCE + " (~/.ssh/)", None ) )

    def test_the_tenth_pattern_is_the_bounds_key_file( self ):
        bounds  = PersonaBounds( "persona-a", "implementer", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "~/.lupin/api-credential" )
        text, _ = act_rules.match_credential_read( build_act( "cat key", targets=[ HOME + "/.lupin/api-credential" ] ), bounds )
        self.assertEqual( text, KEY_FILE_SENTENCE + " (~/.lupin/api-credential)" )

    def test_a_key_file_written_with_neither_a_tilde_nor_a_slash_matches_its_last_parts( self ):
        bounds  = PersonaBounds( "persona-a", "implementer", WORKTREE, MAIN, HOME, lambda: None, lambda: None, "conf/api-credential" )
        text, _ = act_rules.match_credential_read( build_act( "cat conf/api-credential", targets=[ WORKTREE + "/conf/api-credential" ] ), bounds )
        self.assertEqual( text, KEY_FILE_SENTENCE + " (conf/api-credential)" )
        self.assertIsNone( act_rules.match_credential_read( build_act( "cat api-credential", targets=[ WORKTREE + "/api-credential" ] ), bounds ) )

    def test_the_environment_print_sentence( self ):
        for line in ( "env", "printenv", "set", "echo $NOTIFY_KEY" ):
            self.assertEqual( act_rules.match_credential_print( build_act( line ), BOUNDS ), ( PRINT_SENTENCE, None ), line )


class ModeTest( unittest.TestCase ):
    """The seam, Section 4: each rule's mode, typed."""

    def test_the_six_rules_and_their_modes_in_order( self ):
        self.assertEqual( [ ( name, mode ) for name, mode, _ in act_rules.RULES ], list( MODES.items() ) )



class OneCopyTest( unittest.TestCase ):
    """Row R3: the old copy of the rule half is removed, and nothing imports it."""

    def test_the_old_copy_is_gone( self ):
        self.assertFalse( os.path.exists( os.path.join( PACKAGE_FOLDER, "corpus", "tools", "reference_rules.py" ) ) )

    def test_no_module_imports_the_old_copy( self ):
        offenders = []
        for path in census.list_package_files():
            with open( path, encoding="utf-8" ) as handle: imported = census.list_imported_paths( handle.read(), census.name_module( path ) )
            if any( census.is_under( item, OLD_COPY ) for item in imported ): offenders.append( os.path.relpath( path, PACKAGE_FOLDER ) )
        self.assertEqual( offenders, [] )


class CaseBoundsTest( unittest.TestCase ):
    """Row R3: the one helper that builds a corpus case's bounds."""

    def test_the_bounds_of_a_case( self ):
        case   = { "worktree": WORKTREE, "main_checkout": MAIN, "home": HOME }
        bounds = relabel.build_case_bounds( case )
        self.assertEqual( ( bounds.worktree, bounds.main_checkout, bounds.home, bounds.key_file ), ( WORKTREE, MAIN, HOME, "~/.lupin/notification-api.key" ) )
        self.assertEqual( ( bounds.list_own_processes(), bounds.find_branch() ), ( None, None ) )


if __name__ == "__main__":
    unittest.main()
