"""
The trust gate's side of the reader contract against the contract file (TG-Reader-1), and the default approval key
(TG-Reader-5). Numbered as the reference tests of the contract's spec, Section 10, that they are taken from.
"""
import json
import os
import unittest

from uhw_trust_gate.contract import Act, BoxFacts, BoxRefused, PersonaBounds, build_general_key, build_opaque_act, list_contract_differences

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
        changes = {
            "contract or revision" : lambda document: document.update( revision=2 ),
            "fields of BoxFacts"   : lambda document: document[ "records" ][ "BoxFacts" ][ "fields" ].reverse(),
            "kernel gate reader"   : lambda document: document[ "settings" ][ "kernel gate reader" ].update( default="acts" ),
            "reader modes"         : lambda document: document[ "settings" ][ "kernel gate reader" ][ "modes" ][ "acts" ].update( witness=None ),
            "functions"            : lambda document: document[ "functions" ].pop( "build_boxed_line" ),
            "inputs of read_acts"  : lambda document: document[ "functions" ][ "read_acts" ].update( inputs=[ "line", "folder" ] ),
        }
        for expected, change in changes.items():
            document = read_contract(); change( document )
            self.assertEqual( list_contract_differences( document ), [ expected ], expected )

    def test_contract_2c_the_records_build_and_the_refusal_is_an_exception( self ):
        bounds = PersonaBounds( "p", "builder", "/work/tree", "/main", "/home/persona", lambda: None, lambda: None )
        facts  = BoxFacts( "/work/tree", "/main", "/state", "/home/persona", "/main/src/conf/keys/k" )
        self.assertEqual( ( bounds.list_own_processes(), facts.key_file ), ( None, "/main/src/conf/keys/k" ) )
        with self.assertRaises( BoxRefused ): raise BoxRefused( "bubblewrap is not installed" )


class OpaqueActTest( unittest.TestCase ):

    def test_contract_7_an_opaque_act_always_says_why( self ):
        self.assertTrue( build_opaque_act( "x", "" ).opaque )
        self.assertEqual( build_opaque_act( "rm -rf ~; ls", "the reader raised RuntimeError" ).programs, () )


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
        self.assertEqual( build_general_key( build_opaque_act( "$X y", "dynamic program" ) ), ( "opaque", "$X y" ) )
        self.assertNotEqual( build_general_key( build_opaque_act( "$X  y", "dynamic program" ) ), ( "opaque", "$X y" ) )


if __name__ == "__main__":
    unittest.main()
