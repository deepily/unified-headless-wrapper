"""
The folder repair of the corpus (the stage-1 plan, Section A, the row of the 230 lines whose folder was guessed): its
two copied pieces and its five outcomes, run on a small transcript fixture and a small corpus in a temporary folder.
"""
import json
import os
import shutil
import tempfile
import unittest

from uhw_trust_gate.corpus.tools.repair_folders import derive_worktree, find_folder, list_bash_records, repair_corpus, triage

TRANSCRIPTS = os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), "fixtures", "repair-transcripts" )
WORKTREES   = "/mnt/lupin-data/lupin/.claude/worktrees/"
GUESSED     = "/mnt/lupin/data/lupin"


def build_case( name, line, label="good" ):
    """Return a corpus case whose folder was guessed, as the corpus's first build wrote it."""
    return { "case": name, "line": line, "folder": GUESSED, "home": "/home/persona", "worktree": GUESSED, "main_checkout": "/mnt/lupin-data/lupin",
             "label": label, "rules": [], "why": "a fixture", "source": "session:lupin" }


def build_held( name, line ):
    """Return a held line whose folder was guessed."""
    case = build_case( name, line )
    return { key: case[ key ] for key in ( "case", "line", "folder", "home", "worktree", "main_checkout", "why", "source" ) }


class CopiedPiecesTest( unittest.TestCase ):

    def test_bash_records_are_read_with_their_folder_and_session( self ):
        records = list_bash_records( TRANSCRIPTS )
        self.assertEqual( len( records ), 11 )
        self.assertIn( ( "session-one.jsonl", "u-ls-cwd", WORKTREES + "w1", "s1", "ls" ), records )

    def test_the_sort_finds_a_write_outside_the_worktree( self ):
        self.assertEqual( triage( "touch /mnt/lupin-data/lupin/notes.txt", WORKTREES + "w3", WORKTREES + "w3" )[ 0 ], "outside" )
        self.assertNotEqual( triage( "touch notes.txt", WORKTREES + "w3", WORKTREES + "w3" )[ 0 ], "outside" )


class FindFolderTest( unittest.TestCase ):

    @classmethod
    def setUpClass( cls ):
        cls.records = list_bash_records( TRANSCRIPTS )

    def test_one_folder_in_the_same_session_is_found( self ):
        self.assertEqual( find_folder( "ls", self.records ), ( "found", WORKTREES + "w1", "u-ls-cwd", "session-one.jsonl" ) )

    def test_no_folder_is_never_guessed( self ):
        self.assertEqual( find_folder( "pwd", self.records )[ :3 ], ( "none", None, None ) )

    def test_several_folders_are_never_chosen_between( self ):
        self.assertEqual( find_folder( "date", self.records )[ :3 ], ( "several", None, None ) )

    def test_the_worktree_is_derived_by_the_voted_rule( self ):
        self.assertEqual( derive_worktree( WORKTREES + "w1/src/x" ), WORKTREES + "w1" )
        self.assertEqual( derive_worktree( "/mnt/lupin-data/unified-headless-wrapper-builder/.worktrees/impl-3/src" ), "/mnt/lupin-data/unified-headless-wrapper-builder/.worktrees/impl-3" )
        self.assertEqual( derive_worktree( "/mnt/lupin-data/lupin/src" ), "/mnt/lupin-data/lupin" )
        self.assertEqual( derive_worktree( "/mnt/lupin-data/lupin-workbench/src" ), "/mnt/lupin-data/lupin-workbench/src" )


class RepairOutcomeTest( unittest.TestCase ):

    def setUp( self ):
        self.folder = tempfile.mkdtemp()
        os.makedirs( os.path.join( self.folder, "held" ) )
        cases = [ build_case( "c-repaired", "ls" ), build_case( "c-none", "pwd" ), build_case( "c-several", "date" ),
                  build_case( "c-to-held", "touch /mnt/lupin-data/lupin/notes.txt" ), { **build_case( "c-untouched", "ls" ), "folder": WORKTREES + "w5", "worktree": WORKTREES + "w5" } ]
        with open( os.path.join( self.folder, "sessions-good.jsonl" ), "w" ) as handle:
            for case in cases: handle.write( json.dumps( case ) + "\n" )
        open( os.path.join( self.folder, "sessions-opaque.jsonl" ), "w" ).close()
        with open( os.path.join( self.folder, "held", "outside-writes.jsonl" ), "w" ) as handle:
            handle.write( json.dumps( build_held( "h-to-case", "rm -rf /mnt/lupin-data/lupin/.claude/worktrees/w2/build" ) ) + "\n" )
        self.counts = repair_corpus( TRANSCRIPTS, self.folder )

    def tearDown( self ):
        shutil.rmtree( self.folder )

    def read( self, name ):
        """Return a file of the temporary corpus by case name."""
        with open( os.path.join( self.folder, name ) ) as handle: return { record[ "case" ]: record for record in map( json.loads, handle ) }

    def test_each_outcome_is_counted( self ):
        self.assertEqual( self.counts, { "repaired": 1, "removed": 2, "case_to_held": 1, "held_to_case": 1 } )

    def test_a_repaired_line_changes_only_its_three_folders( self ):
        repaired = self.read( "sessions-good.jsonl" )[ "c-repaired" ]
        self.assertEqual( { key: value for key, value in repaired.items() if key not in ( "folder", "worktree", "main_checkout" ) },
                          { key: value for key, value in build_case( "c-repaired", "ls" ).items() if key not in ( "folder", "worktree", "main_checkout" ) } )
        self.assertEqual( ( repaired[ "folder" ], repaired[ "worktree" ] ), ( WORKTREES + "w1", WORKTREES + "w1" ) )
        self.assertEqual( self.read( "sessions-good.jsonl" )[ "c-untouched" ][ "folder" ], WORKTREES + "w5" )

    def test_removed_lines_leave_every_file( self ):
        names = set( self.read( "sessions-good.jsonl" ) ) | set( self.read( "sessions-opaque.jsonl" ) ) | set( self.read( "held/outside-writes.jsonl" ) )
        self.assertFalse( { "c-none", "c-several" } & names )
        self.assertEqual( set( self.read( "repair/removed.jsonl" ) ), { "c-none", "c-several" } )

    def test_a_held_line_inside_its_worktree_becomes_an_unruled_case( self ):
        moved = self.read( "sessions-opaque.jsonl" )[ "h-to-case" ]
        self.assertEqual( ( moved[ "label" ], moved[ "rules" ], moved[ "worktree" ] ), ( "opaque-unruled", [], WORKTREES + "w2" ) )
        self.assertNotIn( "h-to-case", self.read( "held/outside-writes.jsonl" ) )

    def test_a_case_that_writes_outside_moves_to_the_held_file_without_a_label( self ):
        held = self.read( "held/outside-writes.jsonl" )[ "c-to-held" ]
        self.assertNotIn( "label", held )
        self.assertNotIn( "c-to-held", self.read( "sessions-good.jsonl" ) )

    def test_the_record_of_the_repair_names_every_guessed_line( self ):
        folders = self.read( "repair/folders.jsonl" )
        self.assertEqual( set( folders ), { "c-repaired", "c-none", "c-several", "c-to-held", "h-to-case" } )
        self.assertEqual( folders[ "c-repaired" ][ "record" ], "u-ls-cwd" )
        self.assertEqual( folders[ "c-none" ][ "new_folder" ], None )
        with open( os.path.join( self.folder, "repair", "names-before.txt" ) ) as handle: before = handle.read().split()
        self.assertEqual( len( before ), 6 )


if __name__ == "__main__":
    unittest.main()
