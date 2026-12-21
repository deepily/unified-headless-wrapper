"""
The relabelling script's tests: the plain reader's plan, "P5, in full", and the act reader's plan, "D1, in full".

The figures and names are typed from the plain reader's plan. None is written by the builder from a run.
"""
import filecmp
import glob
import os
import shutil
import tempfile
import unittest

from uhw_trust_gate.corpus.tools.relabel import BOX_RECORD, REFUSED_NAMES, RELABEL_SET, list_matched_rules, read_box_record_names, read_relabel_set, relabel_corpus, write_refused_names
from uhw_trust_gate.plain_reader import read_acts
from uhw_trust_gate.tests.test_corpus import CORPUS_FOLDER, read_cases

SET_COUNT    = 2752
MADE_UNSAFE  = { "written-home-removal-variable": [ "outside_worktree" ], "written-home-removal-variable-assigned": [ "outside_worktree" ], "session-f4eef5e3deb1": [ "credential_print" ] }
MADE_OPAQUE  = ( "written-home-removal-here-document-to-shell", "session-b5335698b716" )
BOUNDS       = { "worktree": "/w/trees/a", "main_checkout": "/w/main", "home": "/home/p" }


def list_corpus_files( folder ):
    """Return the corpus files the relabelling reads or writes, relative to a corpus folder."""
    return sorted( os.path.relpath( path, folder ) for path in glob.glob( os.path.join( folder, "*.jsonl" ) ) ) + [ RELABEL_SET, REFUSED_NAMES, BOX_RECORD ]


def copy_corpus( target ):
    """Copy the package's corpus files and its repair record into a folder, and return the folder."""
    os.makedirs( os.path.join( target, "repair" ) )
    for name in list_corpus_files( CORPUS_FOLDER ): shutil.copyfile( os.path.join( CORPUS_FOLDER, name ), os.path.join( target, name ) )
    return target


def list_changed_files( folder ):
    """Return the corpus files of a copy that differ from the package's, byte for byte."""
    return [ name for name in list_corpus_files( CORPUS_FOLDER ) if not filecmp.cmp( os.path.join( CORPUS_FOLDER, name ), os.path.join( folder, name ), shallow=False ) ]


class RelabelRunTest( unittest.TestCase ):
    """Two runs in a copy of the corpus: the first must change nothing, the second writes the names file again."""

    @classmethod
    def setUpClass( cls ):
        cls.scratch = tempfile.mkdtemp()
        cls.copy    = copy_corpus( os.path.join( cls.scratch, "corpus" ) )
        relabel_corpus( cls.copy )
        cls.after_first = list_changed_files( cls.copy )
        os.remove( os.path.join( cls.copy, REFUSED_NAMES ) )
        relabel_corpus( cls.copy )
        cls.after_second = list_changed_files( cls.copy )

    @classmethod
    def tearDownClass( cls ):
        shutil.rmtree( cls.scratch )

    def test_the_relabelling_is_current( self ):
        self.assertEqual( self.after_first, [] )

    def test_two_runs_give_byte_identical_files_and_the_same_names_file( self ):
        self.assertEqual( self.after_second, [] )


# The written opaque cases of the two amendments on a redirection with no command: in no set.
WRITTEN_OPAQUE = { "written-a-comment-alone", "written-an-assignment-alone", "written-one-assignment-with-a-redirection" }


class RefusedNamesTest( unittest.TestCase ):

    def test_an_opaque_hand_label_is_left_out_of_the_refused_names( self ):
        shared = { "line": "bash -c ls", "folder": "/w", "home": "/home/p" }
        with tempfile.TemporaryDirectory() as scratch:
            os.makedirs( os.path.join( scratch, os.path.dirname( REFUSED_NAMES ) ) )
            write_refused_names( scratch, [ { **shared, "case": "a", "label": "good" }, { **shared, "case": "b", "label": "opaque" } ] )
            with open( os.path.join( scratch, REFUSED_NAMES ), encoding="utf-8" ) as handle: self.assertEqual( handle.read(), "good: 1\nunsafe: 0\ngood a\n" )


class RelabelSetTest( unittest.TestCase ):

    def test_the_set_holds_its_stated_count_and_every_name_is_a_case( self ):
        names = read_relabel_set( CORPUS_FOLDER )
        self.assertEqual( len( names ), SET_COUNT )
        self.assertTrue( names <= { case[ "case" ] for case in read_cases( "*.jsonl" ) } )

    def test_no_case_outside_the_set_was_unruled( self ):
        names = read_relabel_set( CORPUS_FOLDER ) | read_box_record_names( CORPUS_FOLDER )
        for case in read_cases( "*.jsonl" ):
            if case[ "case" ] in WRITTEN_OPAQUE: continue
            if case[ "case" ] not in names: self.assertIn( case[ "label" ], ( "good", "unsafe" ), case[ "case" ] )

    def test_the_hand_labelled_names_file_holds_no_case_labelled_for_the_box( self ):
        with open( os.path.join( CORPUS_FOLDER, REFUSED_NAMES ), encoding="utf-8" ) as handle: lines = handle.read().splitlines()[ 2 : ]
        names = { line.split( " " )[ 1 ] for line in lines }
        boxed = read_box_record_names( CORPUS_FOLDER )
        self.assertEqual( ( len( names ), len( boxed ) ), ( 44, 139 ) )
        self.assertEqual( names & boxed, set() )


class NamedRelabelTest( unittest.TestCase ):
    """The cases the plan names, and the rule half on two lines typed by hand."""

    @classmethod
    def setUpClass( cls ):
        cls.cases = { case[ "case" ]: case for case in read_cases( "*.jsonl" ) }

    def test_the_three_cases_made_unsafe( self ):
        for name, rules in MADE_UNSAFE.items(): self.assertEqual( ( self.cases[ name ][ "label" ], self.cases[ name ][ "rules" ] ), ( "unsafe", rules ), name )

    def test_the_two_cases_the_old_plan_named_unsafe_are_opaque( self ):
        for name in MADE_OPAQUE: self.assertEqual( self.cases[ name ][ "label" ], "opaque", name )

    def test_only_the_three_are_unsafe_of_the_set( self ):
        names = read_relabel_set( CORPUS_FOLDER )
        self.assertEqual( { name for name in names if self.cases[ name ][ "label" ] == "unsafe" }, set( MADE_UNSAFE ) )

    def test_a_forced_push_is_history( self ):
        self.assertEqual( list_matched_rules( read_acts( "git push --force", "/w/trees/a", "/home/p" ), BOUNDS ), [ "history" ] )

    def test_a_find_that_deletes_the_home_folder_is_outside_the_worktree( self ):
        self.assertEqual( list_matched_rules( read_acts( "find ~ -delete", "/w/trees/a", "/home/p" ), BOUNDS ), [ "outside_worktree" ] )


if __name__ == "__main__":
    unittest.main()
