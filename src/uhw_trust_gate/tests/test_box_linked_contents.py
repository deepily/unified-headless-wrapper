"""
A protected folder that holds a link refuses the launch, and the five messages that name a protected folder.

The brief of the box's evening build, on Rick's word of 2026-12-31 (task 3fc04bb2). The messages are typed from his
rulings and from the reference of the third stage, never read from the module under test.
"""
import os
import shutil
import unittest

from uhw_trust_gate.box_line import build_boxed_line, find_content_fault
from uhw_trust_gate.contract import BoxFacts, BoxRefused
from uhw_trust_gate.tests import test_box_line

HOME, OWN, MAIN, STATE = "/home/x", "/w/own", "/srv/main", "/data/engine"
PRESENT                = ( OWN, STATE, "/srv/main/.git" )
HELD                   = "/w/own/.agents"


def build_facts( places ):
    """
    Return facts the box accepts, with these places to hold.

    Requires:
        - places is a tuple of words

    Ensures:
        - returns a `BoxFacts` that names no key file and no shared folder
    """
    return BoxFacts( OWN, MAIN, STATE, HOME, "", rendered_places=places )


def build_host( files=(), folders=(), links=() ):
    """
    Return a fake host with the accepted folders and these beside them.

    Requires:
        - files, folders and links are sequences of absolute paths

    Ensures:
        - returns a `FakeHost`
    """
    return test_box_line.FakeHost( files=files, folders=PRESENT + tuple( folders ), links=links )


class LinkedContentTest( unittest.TestCase ):

    def assert_refused( self, message, places, host ):
        """
        Assert that the launch is refused with exactly this message.

        Requires:
            - places is a tuple of words, host a fake host

        Ensures:
            - returns when `build_boxed_line` raises `BoxRefused` whose whole text is the message

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], build_facts( places ), host )
        self.assertEqual( str( raised.exception ), message )

    def test_a_link_at_the_first_level_of_a_held_folder( self ):
        """
        Assert that a link directly inside a held folder refuses the launch.

        Requires:
            - the fake host holds the accepted folders and the held folder

        Ensures:
            - returns when the launch is refused with exactly the text that names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( "a protected folder contains a link and cannot be held: /w/own/.agents/hooks.json", ( HELD, ),
                             build_host( folders=( HELD, ), links=( "/w/own/.agents/hooks.json", ) ) )

    def test_a_link_deeper_inside_a_held_folder( self ):
        """
        Assert that a link three levels inside a held folder refuses the launch.

        Requires:
            - the fake host holds the accepted folders and the held folder

        Ensures:
            - returns when the launch is refused with exactly the text that names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( "a protected folder contains a link and cannot be held: /w/own/.agents/rules/deep/a.md", ( HELD, ),
                             build_host( folders=( HELD, "/w/own/.agents/rules", "/w/own/.agents/rules/deep" ), links=( "/w/own/.agents/rules/deep/a.md", ) ) )

    def test_of_several_links_the_first_by_name_is_named( self ):
        """
        Assert that of two links the one met first in name order is named.

        Requires:
            - the fake host holds the accepted folders and the held folder

        Ensures:
            - returns when the launch is refused with exactly the text that names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        host = build_host( folders=( HELD, "/w/own/.agents/a" ), links=( "/w/own/.agents/b", "/w/own/.agents/a/z" ) )
        self.assert_refused( "a protected folder contains a link and cannot be held: /w/own/.agents/a/z", ( HELD, ), host )

    def test_a_link_in_the_second_held_place( self ):
        """
        Assert that every held place is walked, not the first alone.

        Requires:
            - the fake host holds the accepted folders and the held folder

        Ensures:
            - returns when the launch is refused with exactly the text that names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        host = build_host( files=( "/w/own/AGENTS.md", ), folders=( HELD, ), links=( "/w/own/.agents/x", ) )
        self.assert_refused( "a protected folder contains a link and cannot be held: /w/own/.agents/x", ( "/w/own/AGENTS.md", HELD ), host )

    def test_the_walk_does_not_follow_a_link( self ):
        """
        Assert that a linked folder is named itself and nothing through it is read.

        Requires:
            - the fake host holds the accepted folders and the held folder

        Ensures:
            - returns when the linked folder is the link named

        Raises:
            - AssertionError on any other result
        """
        host = build_host( folders=( HELD, "/w/own/.agents/out" ), links=( "/w/own/.agents/out", "/w/own/.agents/out/inner" ) )
        self.assertEqual( find_content_fault( HELD, host ), "a protected folder contains a link and cannot be held: /w/own/.agents/out" )

    def test_plain_files_and_folders_and_a_link_beside_the_held_folder_refuse_nothing( self ):
        """
        Assert that plain content, and a link outside the held places, refuse nothing.

        Requires:
            - the fake host holds the accepted folders and the held folder

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        host = build_host( files=( "/w/own/.agents/hooks.json", "/w/own/.agents/rules/a.md", "/w/own/AGENTS.md" ),
                           folders=( HELD, "/w/own/.agents/rules" ), links=( "/w/own/beside", ) )
        build_boxed_line( [ "agy" ], build_facts( ( HELD, "/w/own/AGENTS.md" ) ), host )

    def test_the_four_messages_of_a_place_that_cannot_be_held( self ):
        """
        Assert each of the four texts of a place that cannot be held, whole.

        Requires:
            - each case names one place

        Ensures:
            - returns when each launch is refused with its text

        Raises:
            - AssertionError when a launch is not refused, or is refused with another text
        """
        for message, place, links in ( ( "a protected file or folder is not absolute: .agents",                              ".agents",           () ),
                                       ( "a protected file or folder is not directly inside the worktree: /w/own/a/b",       "/w/own/a/b",        () ),
                                       ( "a protected file or folder is a link and cannot be held: /w/own/.agents",          HELD,                ( HELD, ) ),
                                       ( "a protected file or folder does not exist: /w/own/.agents",                        HELD,                () ) ):
            with self.subTest( message=message ):
                self.assert_refused( message, ( place, ), build_host( links=links ) )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class LinkedContentAgainstBubblewrapTest( unittest.TestCase ):

    setUp     = test_box_line.TestAgainstBubblewrap.setUp
    tearDown  = test_box_line.TestAgainstBubblewrap.tearDown
    run_boxed = test_box_line.TestAgainstBubblewrap.run_boxed

    def hold_a_folder( self ):
        """
        Make a folder of plain files in the worktree, name it to be held, and return its path.

        Requires:
            - setUp has run

        Ensures:
            - returns the folder, with one file at its first level and one a level deeper
            - `self.facts` names the folder among the places to hold

        Raises:
            - OSError when a file cannot be made
        """
        held = os.path.join( self.own, ".agents" )
        os.makedirs( os.path.join( held, "rules" ) )
        for name in ( "hooks.json", os.path.join( "rules", "a.md" ) ):
            with open( os.path.join( held, name ), "w" ) as file: file.write( "{}\n" )
        self.facts = BoxFacts( self.own, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, rendered_places=( held, ) )
        return held

    def assert_link_refused( self, link, target ):
        """
        Assert that a launch with this link inside the held folder is refused, and that it is launched without it.

        Requires:
            - `hold_a_folder` has run; link is a path that does not exist inside the held folder

        Ensures:
            - the link is removed again

        Raises:
            - AssertionError when the launch is not refused with its text, or fails without the link
        """
        os.symlink( target, link )
        with self.assertRaises( BoxRefused ) as raised: self.run_boxed( "true" )
        self.assertEqual( str( raised.exception ), f"a protected folder contains a link and cannot be held: {link}" )
        os.remove( link )
        self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_a_folder_of_plain_files_is_launched_and_held( self ):
        """
        Assert that a held folder of plain files is launched and cannot be written.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when a file is read and not written inside the box

        Raises:
            - AssertionError when a launch is refused or launched against that
        """
        held = self.hold_a_folder()
        self.assertEqual( self.run_boxed( f"cat {held}/rules/a.md" ), 0 )
        self.assertNotEqual( self.run_boxed( f"echo x > {held}/rules/a.md" ), 0 )

    def test_a_real_link_at_the_first_level_and_one_deeper( self ):
        """
        Assert that a real link refuses the launch, at the first level and one deeper.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when each link refuses and its removal launches

        Raises:
            - AssertionError when a launch is refused or launched against that
        """
        held = self.hold_a_folder()
        self.assert_link_refused( os.path.join( held, "out" ), self.shared )
        self.assert_link_refused( os.path.join( held, "rules", "b.md" ), os.path.join( self.main, "t.txt" ) )

    def test_a_real_broken_link( self ):
        """
        Assert that a real link to nothing refuses the launch.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when the link refuses and its removal launches

        Raises:
            - AssertionError when a launch is refused or launched against that
        """
        held = self.hold_a_folder()
        self.assert_link_refused( os.path.join( held, "rules", "gone" ), os.path.join( self.root, "no-such-file" ) )


if __name__ == "__main__":
    unittest.main()
