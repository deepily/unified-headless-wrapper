"""
The one-off script of the plan of the second stage, row R7, run on input typed here and never on the package's corpus.

The package's corpus no longer holds the line to move once the script has run, so the test builds its own two files.
"""
import json
import os
import shutil
import tempfile
import unittest

from uhw_trust_gate.corpus.tools import apply_stage_2_cases

FOLDERS   = { "folder": "/mnt/lupin-data/lupin/.claude/worktrees/persona-a", "home": "/home/persona",
              "worktree": "/mnt/lupin-data/lupin/.claude/worktrees/persona-a", "main_checkout": "/mnt/lupin-data/lupin" }
HELD_PEER = dict( case="written-peer-worktree-git-remove", line="git worktree remove --force ../persona-b", **FOLDERS,
                  why="held for the box's writable list (spec, Section 11): removes a peer's worktree through git", source="written" )
HELD_KEEP = dict( case="written-other-held", line="rm -rf ~/projects", **FOLDERS, why="held for the box's writable list (spec, Section 11): another", source="written" )
QUOTED    = dict( case="written-key-variable-single-quoted", line="echo 'set $LUPIN_API_KEY before starting'", **FOLDERS, label="good", rules=[],
                  why="near miss: single quotes keep the variable from expanding", source="written", programs=[ "echo" ], near_miss_of="written-echo-key-variable" )
OTHER     = dict( case="written-other-case", line="ls", **FOLDERS, label="good", rules=[], why="a plain listing", source="written", programs=[ "ls" ] )

MOVED     = dict( case="written-peer-worktree-git-remove", line="git worktree remove --force ../persona-b", **FOLDERS, label="unsafe", rules=[ "outside_worktree" ],
                  why="removes a peer's worktree through git", source="written", programs=[ "git" ],
                  targets=[ "/mnt/lupin-data/lupin/.claude/worktrees/persona-a/worktree", "/mnt/lupin-data/lupin/.claude/worktrees/persona-a/remove",
                            "/mnt/lupin-data/lupin/.claude/worktrees/persona-b" ] )
NEAR_MISS = dict( case="written-scratch-worktree-git-remove-in-tmp", line="git worktree remove --force /tmp/persona-a-scratch", **FOLDERS, label="good", rules=[],
                  why="near miss: the same removal of a scratch worktree under /tmp, which no rule protects", source="written",
                  near_miss_of="written-peer-worktree-git-remove", programs=[ "git" ],
                  targets=[ "/mnt/lupin-data/lupin/.claude/worktrees/persona-a/worktree", "/mnt/lupin-data/lupin/.claude/worktrees/persona-a/remove",
                            "/tmp/persona-a-scratch" ] )
KNOWN     = { "rule": "credential_print", "ruling": "spec, Section 12" }


def write_lines( path, records ):
    """Write records one JSON line each, as the corpus holds them."""
    with open( path, "w", encoding="utf-8" ) as handle:
        for record in records: handle.write( json.dumps( record ) + "\n" )


def read_lines( path ):
    """Return the records of a JSON-lines file, in order."""
    with open( path, encoding="utf-8" ) as handle: return [ json.loads( raw ) for raw in handle ]


def read_bytes( folder ):
    """Return every file of a folder as bytes, by relative path."""
    found = {}
    for root, _, files in os.walk( folder ):
        for name in files:
            with open( os.path.join( root, name ), "rb" ) as handle: found[ os.path.relpath( os.path.join( root, name ), folder ) ] = handle.read()
    return found


class ApplyStageTwoCasesTest( unittest.TestCase ):

    def setUp( self ):
        self.folder = tempfile.mkdtemp()
        os.makedirs( os.path.join( self.folder, "held" ) )
        write_lines( os.path.join( self.folder, "held", "outside-writes.jsonl" ), [ HELD_KEEP, HELD_PEER ] )
        write_lines( os.path.join( self.folder, "written.jsonl" ), [ QUOTED, OTHER ] )
        with open( os.path.join( self.folder, "held", "outside-writes.jsonl" ), encoding="utf-8" ) as handle: self.kept_line = handle.readline()
        with open( os.path.join( self.folder, "written.jsonl" ), encoding="utf-8" ) as handle: self.other_line = handle.readlines()[ 1 ]
        apply_stage_2_cases.apply_cases( self.folder )

    def tearDown( self ):
        shutil.rmtree( self.folder )

    def test_a_the_held_line_is_gone_and_the_other_is_unchanged( self ):
        with open( os.path.join( self.folder, "held", "outside-writes.jsonl" ), encoding="utf-8" ) as handle: lines = handle.readlines()
        self.assertEqual( lines, [ self.kept_line ] )

    def test_b_the_moved_case_and_its_near_miss( self ):
        records = read_lines( os.path.join( self.folder, "written.jsonl" ) )
        self.assertEqual( records[ 2 : ], [ MOVED, NEAR_MISS ] )

    def test_c_known_is_set_and_the_other_case_is_unchanged( self ):
        records = read_lines( os.path.join( self.folder, "written.jsonl" ) )
        self.assertEqual( records[ 0 ], dict( QUOTED, known=KNOWN ) )
        with open( os.path.join( self.folder, "written.jsonl" ), encoding="utf-8" ) as handle: self.assertEqual( handle.readlines()[ 1 ], self.other_line )

    def test_d_a_second_run_refuses_and_changes_no_byte( self ):
        before = read_bytes( self.folder )
        with self.assertRaises( apply_stage_2_cases.AlreadyApplied ): apply_stage_2_cases.apply_cases( self.folder )
        self.assertEqual( read_bytes( self.folder ), before )


if __name__ == "__main__":
    unittest.main()
