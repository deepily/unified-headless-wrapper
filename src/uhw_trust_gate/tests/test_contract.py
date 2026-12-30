"""
The trust gate's side of the reader contract against the contract file (TG-Reader-1; at revision 2, TG-Rules-1), and the
default approval key (TG-Reader-5). Numbered as the reference tests of the contract's spec, Section 10, that they are
taken from; the revision-2 tests are numbered 15 on.
"""
import json
import os
import unittest

from uhw_trust_gate.contract import REVISION, Act, BoxFacts, BoxRefused, PersonaBounds, RuleMatch, build_general_key, build_opaque_act, list_contract_differences

CONTRACT_PATH_PARTS = ( "src", "rnd", "v0.0.1", "trust-gate", "trust-gate.contract-1.json" )


def find_contract_file():
    """
    Return the contract file's path: the environment's `TRUST_GATE_CONTRACT`, or the first found above this file.

    Raises:
        - FileNotFoundError when neither names a file
    """
    if os.environ.get( "TRUST_GATE_CONTRACT" ): return os.environ[ "TRUST_GATE_CONTRACT" ]
    folder = os.path.dirname( os.path.abspath( __file__ ) )
    while folder != os.path.dirname( folder ):
        path = os.path.join( folder, *CONTRACT_PATH_PARTS )
        if os.path.exists( path ): return path
        folder = os.path.dirname( folder )
    raise FileNotFoundError( "trust-gate.contract-1.json" )


def read_contract():
    """Return the contract file, parsed."""
    with open( find_contract_file(), encoding="utf-8" ) as handle: return json.load( handle )


class ContractFileTest( unittest.TestCase ):

    def test_contract_1_this_side_agrees_with_the_file( self ):
        self.assertEqual( list_contract_differences( read_contract() ), [] )

    def test_contract_2_a_changed_field_is_found( self ):
        document = read_contract()
        document[ "records" ][ "Act" ][ "fields" ].pop()
        document[ "settings" ][ "kernel gate box enabled" ][ "default" ] = "true"
        self.assertEqual( list_contract_differences( document ), [ "fields of Act", "kernel gate box enabled" ] )

    def test_contract_2b_each_other_difference_is_found( self ):
        changes = [
            ( "contract or revision", lambda document: document.update( revision=REVISION + 1 ) ),
            ( "fields of RuleMatch",  lambda document: document[ "records" ][ "RuleMatch" ][ "fields" ].pop() ),
            ( "types of Act",         lambda document: document[ "records" ][ "Act" ][ "fields" ][ 6 ].update( type="str" ) ),
            ( "types of RuleMatch",   lambda document: document[ "records" ][ "RuleMatch" ][ "fields" ][ 3 ].update( type="tuple" ) ),
            ( "fields of BoxFacts",   lambda document: document[ "records" ][ "BoxFacts" ][ "fields" ].reverse() ),
            ( "kernel gate reader",   lambda document: document[ "settings" ][ "kernel gate reader" ].update( default="acts" ) ),
            ( "reader modes",         lambda document: document[ "settings" ][ "kernel gate reader" ][ "modes" ][ "acts" ].update( witness=None ) ),
            ( "functions",            lambda document: document[ "functions" ].pop( "build_boxed_line" ) ),
            ( "functions",            lambda document: document[ "functions" ].pop( "match_acts" ) ),
            ( "inputs of read_acts",  lambda document: document[ "functions" ][ "read_acts" ].update( inputs=[ "line", "folder" ] ) ),
            ( "kernel gate box shared writable folders", lambda document: document[ "settings" ][ "kernel gate box shared writable folders" ].update( default="/tmp" ) ),
            ( "kernel gate box shared writable folders", lambda document: document[ "settings" ].pop( "kernel gate box shared writable folders" ) ),
            ( "types of BoxFacts",    lambda document: document[ "records" ][ "BoxFacts" ][ "fields" ][ 5 ].update( type="str" ) ),
        ]
        for expected, change in changes:
            document = read_contract(); change( document )
            self.assertEqual( list_contract_differences( document ), [ expected ], expected )

    def test_contract_2c_the_records_build_and_the_refusal_is_an_exception( self ):
        bounds = PersonaBounds( "p", "builder", "/work/tree", "/main", "/home/persona", lambda: None, lambda: None, "~/.lupin/notification-api.key" )
        facts  = BoxFacts( "/work/tree", "/main", "/state", "/home/persona", "/main/src/conf/keys/k" )
        self.assertEqual( ( bounds.list_own_processes(), bounds.key_file, facts.key_file ), ( None, "~/.lupin/notification-api.key", "/main/src/conf/keys/k" ) )
        with self.assertRaises( BoxRefused ): raise BoxRefused( "bubblewrap is not installed" )

    def test_contract_2d_the_box_facts_of_revision_4_default_to_empty( self ):
        facts = BoxFacts( "/work/tree", "/main", "/state", "/home/persona", "/main/src/conf/keys/k" )
        self.assertEqual( ( facts.other_engine_state, facts.persona_folder, facts.shared_folders ), ( (), "", () ) )
        given = BoxFacts( "/work/tree", "/main", "/state", "/home/persona", "/main/src/conf/keys/k", ( "/state-b", ), "/kernel/persona-a", ( "/shared", ) )
        self.assertEqual( ( given.other_engine_state, given.persona_folder, given.shared_folders ), ( ( "/state-b", ), "/kernel/persona-a", ( "/shared", ) ) )

    def test_contract_2e_the_rendered_places_of_revision_5_default_to_empty_on_both_records( self ):
        places = ( "/work/tree/.agents", "/work/tree/AGENTS.md" )
        bounds = ( "p", "builder", "/work/tree", "/main", "/home/persona", lambda: None, lambda: None, "~/.lupin/notification-api.key" )
        facts  = ( "/work/tree", "/main", "/state", "/home/persona", "/main/src/conf/keys/k" )
        self.assertEqual( ( PersonaBounds( *bounds ).rendered_places, BoxFacts( *facts ).rendered_places ), ( (), () ) )
        self.assertEqual( ( PersonaBounds( *bounds, places ).rendered_places, BoxFacts( *facts, rendered_places=places ).rendered_places ), ( places, places ) )


class OpaqueActTest( unittest.TestCase ):

    def test_contract_7_an_opaque_act_always_says_why( self ):
        self.assertTrue( build_opaque_act( "x", "" ).opaque )
        self.assertIsNone( build_opaque_act( "x", "" ).folder )
        self.assertEqual( build_opaque_act( "rm -rf ~; ls", "the reader raised RuntimeError", "/work/tree" ).programs, () )

    def test_contract_15_a_whole_line_opaque_act_carries_the_folder_it_was_given( self ):
        self.assertEqual( build_opaque_act( "if; then", "the line does not parse", "/work/tree" ).folder, "/work/tree" )


class GeneralKeyTest( unittest.TestCase ):

    def test_contract_11_three_spellings_of_one_removal_share_a_key( self ):
        targets = ( "/work/tree/tests", "/home/x" )
        spelled = [ Act( "rm -rf tests/ ~/", ( "rm", "-rf", "tests/", "~/" ), ( "rm", ), targets ),
                    Act( "rm -r -f tests ~/", ( "rm", "-r", "-f", "tests", "~/" ), ( "rm", ), targets ),
                    Act( "rm -fr ./tests/ ~", ( "rm", "-fr", "./tests/", "~" ), ( "rm", ), targets ) ]
        self.assertEqual( len( { build_general_key( act ) for act in spelled } ), 1 )

    def test_contract_12_the_general_key_knows_no_synonyms( self ):
        short = Act( "git push -f", ( "git", "push", "-f" ), ( "git", ) )
        long_ = Act( "git push --force", ( "git", "push", "--force" ), ( "git", ) )
        self.assertNotEqual( build_general_key( short ), build_general_key( long_ ) )

    def test_contract_13_another_target_is_another_key( self ):
        here  = Act( "rm -rf x", ( "rm", "-rf", "x" ), ( "rm", ), ( "/work/tree/x", ) )
        there = Act( "rm -rf x", ( "rm", "-rf", "x" ), ( "rm", ), ( "/home/x/x", ) )
        self.assertNotEqual( build_general_key( here ), build_general_key( there ) )

    def test_contract_14_an_opaque_act_is_keyed_on_its_text( self ):
        self.assertEqual( build_general_key( build_opaque_act( "$X y", "dynamic program", "/w" ) ), ( "opaque", "$X y" ) )
        self.assertNotEqual( build_general_key( build_opaque_act( "$X  y", "dynamic program", "/w" ) ), ( "opaque", "$X y" ) )

    def test_contract_16_the_folder_is_not_part_of_the_general_key( self ):
        here  = Act( "rm -rf x", ( "rm", "-rf", "x" ), ( "rm", ), ( "/w/x", ), folder="/w" )
        there = Act( "rm -rf x", ( "rm", "-rf", "x" ), ( "rm", ), ( "/w/x", ), folder="/elsewhere" )
        self.assertEqual( build_general_key( here ), build_general_key( there ) )


class RevisionTwoRecordsTest( unittest.TestCase ):

    def test_contract_17_an_act_given_no_folder_has_none( self ):
        self.assertIsNone( Act( "ls", ( "ls", ), ( "ls", ) ).folder )

    def test_contract_18_a_rule_match_has_no_key_unless_it_asks( self ):
        refused = RuleMatch( "protected_folder", "enforce", "removes a protected folder" )
        asked   = RuleMatch( "history", "ask", "rewrites history", ( "history", "/w", "main" ) )
        self.assertEqual( ( refused.key, asked.key[ 0 ] ), ( None, "history" ) )


if __name__ == "__main__":
    unittest.main()
