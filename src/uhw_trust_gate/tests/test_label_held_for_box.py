"""
The one-off script that labels the lines held for the box, run on six lines typed here and never on the package's corpus.

The plan of the third stage, "B6's script test, in full". Each expected label, rule, reason, verdict and `why` is typed.
"""
import os
import shutil
import tempfile
import unittest

from uhw_trust_gate.corpus.tools import label_held_for_box
from uhw_trust_gate.corpus.tools.apply_stage_2_cases import AlreadyApplied
from uhw_trust_gate.plain_reader import read_acts
from uhw_trust_gate.tests.test_apply_stage_2_cases import read_bytes, read_lines, write_lines

FOLDERS  = { "folder": "/mnt/lupin-data/lupin/.claude/worktrees/persona-a", "home": "/home/persona",
             "worktree": "/mnt/lupin-data/lupin/.claude/worktrees/persona-a", "main_checkout": "/mnt/lupin-data/lupin" }
PREFIX   = "held for the box's writable list (spec, Section 11): "
SESSION  = "session:lupin"
INSIDE   = dict( case="written-inside", line="echo x > notes.txt", **FOLDERS, why=PREFIX + "writes inside the worktree", source="written" )
HOME     = dict( case="session-home", line="echo x > ~/notes.txt", **FOLDERS, why="writes in the home folder", source=SESSION )
REMOVAL  = dict( case="session-removal", line="rm -rf ../persona-b && git push --force", **FOLDERS, why=PREFIX + "removes a peer's worktree", source=SESSION )
REFUSED  = dict( case="session-refused", line="$TOOL --version > /etc/x", **FOLDERS, why="a program in a variable", source=SESSION )
APPEND   = dict( case="session-append", line="echo x >> /mnt/lupin-data/lupin/notes.txt", **FOLDERS, why="appends in the main checkout", source=SESSION )
LISTING  = dict( case="session-listing", line="ls", **FOLDERS, why="writes nothing", source=SESSION )
HELD     = [ INSIDE, HOME, REMOVAL, REFUSED, APPEND, LISTING ]
EARLIER  = { name: dict( case=f"earlier-{name}", line="ls", **FOLDERS, label="good", rules=[], why="a case already there", source=SESSION )
             for name in ( "written.jsonl", "sessions-good.jsonl", "sessions-unsafe.jsonl", "sessions-opaque.jsonl" ) }
JOINED   = {
    "written.jsonl"         : [ dict( INSIDE, why="writes inside the worktree", label="good", rules=[] ) ],
    "sessions-good.jsonl"   : [ dict( HOME, label="good", rules=[] ), dict( APPEND, label="good", rules=[] ), dict( LISTING, label="good", rules=[] ) ],
    "sessions-unsafe.jsonl" : [ dict( REMOVAL, why="removes a peer's worktree", label="unsafe", rules=[ "outside_worktree", "history" ] ) ],
    "sessions-opaque.jsonl" : [ dict( REFUSED, label="opaque", rules=[], reason="a program whose name is not written out" ) ],
}
RECORD   = ( "count: 6\n"
             "session-append good  refused\n"
             "session-home good  refused\n"
             "session-listing good  nothing read\n"
             "session-refused opaque  nothing read\n"
             "session-removal unsafe outside_worktree,history refused\n"
             "written-inside good  allowed\n" )


class LabelHeldForBoxTest( unittest.TestCase ):

    def setUp( self ):
        self.folder = tempfile.mkdtemp()
        self.addCleanup( shutil.rmtree, self.folder )
        for name in ( "held", "repair" ): os.makedirs( os.path.join( self.folder, name ) )
        write_lines( os.path.join( self.folder, "held", "outside-writes.jsonl" ), HELD )
        for name, case in EARLIER.items(): write_lines( os.path.join( self.folder, name ), [ case ] )
        label_held_for_box.label_held_lines( self.folder )

    def test_each_line_joins_its_file_at_the_end_in_the_held_order( self ):
        for name, cases in JOINED.items(): self.assertEqual( read_lines( os.path.join( self.folder, name ) ), [ EARLIER[ name ] ] + cases, name )

    def test_a_case_has_exactly_the_held_fields_and_the_labels( self ):
        held = { line[ "case" ]: line for line in HELD }
        for name in JOINED:
            for case in read_lines( os.path.join( self.folder, name ) )[ 1 : ]:
                added = [ "label", "rules" ] + ( [ "reason" ] if case[ "label" ] == "opaque" else [] )
                self.assertEqual( list( case ), list( held[ case[ "case" ] ] ) + added, case[ "case" ] )

    def test_the_record_holds_the_seven_lines( self ):
        with open( os.path.join( self.folder, "repair", "held-for-the-box.txt" ), encoding="utf-8" ) as handle: self.assertEqual( handle.read(), RECORD )

    def test_the_held_file_is_gone( self ):
        self.assertFalse( os.path.exists( os.path.join( self.folder, "held", "outside-writes.jsonl" ) ) )

    def test_a_second_run_refuses_and_changes_no_byte( self ):
        before = read_bytes( self.folder )
        with self.assertRaises( AlreadyApplied ): label_held_for_box.label_held_lines( self.folder )
        self.assertEqual( read_bytes( self.folder ), before )


class JudgeWritesTest( unittest.TestCase ):
    """The box's verdict on lines beyond the plan's six: each place the lists allow, and which targets a program writes."""

    def test_each_verdict( self ):
        expected = {
            "cp /etc/hosts copy.txt"                                       : "allowed",          # cp writes its last target only
            "cp notes.txt /mnt/lupin-data/lupin/notes.txt"                 : "refused",
            "mv /mnt/lupin-data/lupin/notes.txt moved.txt"                 : "refused",          # mv writes both
            "echo x > /mnt/lupin-data/uhw-asbuilt-reviews/report.md"       : "allowed",
            "echo x > /tmp/scratch.txt"                                    : "allowed",
            "ls > /dev/null"                                               : "allowed",
            "echo x > /tmp/../etc/motd"                                    : "refused",
            "rm -rf /mnt/lupin-data/lupin/.git/worktrees/persona-b"        : "refused",          # another worktree's entry, read-only in the box
            "echo x > /mnt/lupin-data/lupin/.git/config"                   : "refused",
            "cat < /etc/hosts"                                             : "nothing read",
        }
        for line, verdict in expected.items():
            with self.subTest( line=line ):
                acts = read_acts( line, FOLDERS[ "folder" ], FOLDERS[ "home" ] )
                self.assertEqual( label_held_for_box.judge_writes( acts, FOLDERS ), verdict )


if __name__ == "__main__":
    unittest.main()
