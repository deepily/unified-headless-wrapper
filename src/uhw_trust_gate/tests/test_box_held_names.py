"""
Three more refusals of the box: a linked writable folder, a protected file with a second name, a folder that cannot be read.

The brief of the third commit, on Rick's card of 2027-01-01 (task 3fc04bb2). The messages are typed from that card,
never read from the module under test.
"""
import os
import shutil
import unittest

from uhw_trust_gate.box_line import Host, build_boxed_line
from uhw_trust_gate.contract import BoxFacts, BoxRefused
from uhw_trust_gate.tests import test_box_line

HOME, OWN, MAIN, STATE = "/home/x", "/w/own", "/srv/main", "/data/engine"
PRESENT                = ( OWN, STATE, "/srv/main/.git" )
HELD                   = "/w/own/.agents"
CONFIG                 = "/home/x/.gemini/config"
HOOKS                  = "/home/x/.gemini/config/hooks.json"
LINKED                 = "a writable folder is a link or lies below one: "
TWICE                  = "a protected file has a second name and cannot be held: "
UNREAD                 = "a protected folder cannot be read and cannot be held: "


class NamedHost( test_box_line.FakeHost ):
    """A fake host where some files have two names and some folders cannot be listed or entered."""
    def __init__( self, twice=(), unlisted=(), closed=(), **held ):
        """
        Hold which files have two names and which folders cannot be listed or entered.

        Requires:
            - twice, unlisted and closed are sequences of paths; held names arguments of `FakeHost`

        Ensures:
            - each is kept as a set
        """
        super().__init__( **held )
        self.twice, self.unlisted, self.closed = set( twice ), set( unlisted ), set( closed )
    def count_names( self, path ):
        """
        Return how many names the fake file has.

        Requires:
            - path is a word

        Ensures:
            - 2 for a file named in `twice`, else 1
        """
        return 2 if path in self.twice else 1
    def can_enter( self, folder ):
        """
        Return whether the fake folder can be entered.

        Requires:
            - folder is a word

        Ensures:
            - False for a folder named in `closed`
        """
        return folder not in self.closed
    def list_names( self, folder ):
        """
        Return the names the fake folder holds.

        Requires:
            - folder is a word

        Ensures:
            - returns the names, as `FakeHost` does

        Raises:
            - PermissionError for a folder named in `unlisted`
        """
        if folder in self.unlisted: raise PermissionError( 13, "Permission denied", folder )
        return super().list_names( folder )


def build_host( files=(), folders=(), **other ):
    """
    Return a fake host with the accepted folders and these beside them.

    Requires:
        - files and folders are sequences of absolute paths; other names arguments of `NamedHost`

    Ensures:
        - returns a `NamedHost`
    """
    return NamedHost( files=files, folders=PRESENT + tuple( folders ), **other )


def build_facts( places=(), worktree=OWN, **other ):
    """
    Return facts the box accepts, with these places to hold.

    Requires:
        - places is a tuple of words; other names fields of `BoxFacts`

    Ensures:
        - returns a `BoxFacts` that names no key file
    """
    return BoxFacts( worktree, MAIN, STATE, HOME, "", rendered_places=places, **other )


class RefusalCase( unittest.TestCase ):
    """A case that states a refusal whole."""

    def assert_refused( self, message, facts, host ):
        """
        Assert that the launch is refused with exactly this message.

        Requires:
            - facts is a `BoxFacts`, host a fake host

        Ensures:
            - returns when `build_boxed_line` raises `BoxRefused` whose whole text is the message

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], facts, host )
        self.assertEqual( str( raised.exception ), message )


class LinkedWritableTest( RefusalCase ):

    def test_a_writable_folder_that_is_a_link( self ):
        """
        Assert that a shared folder that is a link refuses the launch.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the text names the folder

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( LINKED + "/data/shared", build_facts( shared_folders=( "/data/shared", ) ),
                             build_host( folders=( "/data/shared", ), links=( "/data/shared", ) ) )

    def test_a_worktree_below_a_link_is_refused_and_the_link_nearest_the_root_is_named( self ):
        """
        Assert that of two links above and at the worktree the upper one is named.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the text names `/w`

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( LINKED + "/w", build_facts(), build_host( links=( "/w", OWN ) ) )

    def test_a_link_is_refused_before_any_comparison_of_paths( self ):
        """
        Assert that a link is refused ahead of the checks that compare paths.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when each text is the link's

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        facts = build_facts( shared_folders=( "/srv/alias", ), worktree="/srv/alias/own" )
        self.assert_refused( LINKED + "/srv/alias", facts, build_host( folders=( "/srv/alias", "/srv/alias/own" ), links=( "/srv/alias", ) ) )
        self.assert_refused( LINKED + HOME, build_facts( shared_folders=( HOME, ) ), build_host( folders=( HOME, ), links=( HOME, ) ) )

    def test_a_folder_that_is_not_absolute_is_still_named_first( self ):
        """
        Assert that a folder that is not absolute is refused ahead of a link.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the text names the folder

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( "a writable folder is not absolute: relative", build_facts( shared_folders=( "relative", ) ), build_host( links=( "/w", ) ) )

    def test_a_link_beside_a_writable_folder_refuses_nothing( self ):
        """
        Assert that a link beside or inside the worktree, not above it, refuses nothing.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        build_boxed_line( [ "agy" ], build_facts(), build_host( links=( "/w/beside", "/w/own/inside" ) ) )


class SecondNameTest( RefusalCase ):

    def test_a_file_at_any_depth_of_a_protected_folder( self ):
        """
        Assert that a second name refuses, at the first level and one deeper.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when each text names the file

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for path in ( "/w/own/.agents/a.json", "/w/own/.agents/rules/deep.md" ):
            with self.subTest( path=path ):
                host = build_host( files=( path, ), folders=( HELD, "/w/own/.agents/rules" ), twice=( path, ) )
                self.assert_refused( TWICE + path, build_facts( ( HELD, ) ), host )

    def test_a_protected_file_itself( self ):
        """
        Assert that a protected file with a second name refuses the launch.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the text names the file

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        host = build_host( files=( "/w/own/AGENTS.md", ), twice=( "/w/own/AGENTS.md", ) )
        self.assert_refused( TWICE + "/w/own/AGENTS.md", build_facts( ( "/w/own/AGENTS.md", ) ), host )

    def test_the_machine_wide_hook_file( self ):
        """
        Assert that a hook file with a second name refuses the launch.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the text names the file

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        host = build_host( files=( HOOKS, ), folders=( CONFIG, CONFIG + "/projects" ), twice=( HOOKS, ) )
        self.assert_refused( TWICE + HOOKS, build_facts( other_engine_state=( CONFIG, ) ), host )

    def test_files_of_one_name_and_folders_of_several_refuse_nothing( self ):
        """
        Assert that a folder's link count refuses nothing.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        host = build_host( files=( HOOKS, "/w/own/.agents/a.json" ), folders=( CONFIG, CONFIG + "/projects", HELD, "/w/own/.agents/rules" ), twice=( HELD, "/w/own/.agents/rules" ) )
        build_boxed_line( [ "agy" ], build_facts( ( HELD, ), other_engine_state=( CONFIG, ) ), host )


class UnreadFolderTest( RefusalCase ):

    def test_a_protected_folder_that_cannot_be_listed_or_entered( self ):
        """
        Assert that a folder that cannot be listed or entered refuses the launch.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when each text names the folder

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for folder in ( HELD, "/w/own/.agents/rules" ):
            for kind in ( "unlisted", "closed" ):
                with self.subTest( folder=folder, kind=kind ):
                    host = build_host( folders=( HELD, "/w/own/.agents/rules" ), **{ kind: ( folder, ) } )
                    self.assert_refused( UNREAD + folder, build_facts( ( HELD, ) ), host )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class HeldNamesAgainstBubblewrapTest( unittest.TestCase ):

    setUp     = test_box_line.TestAgainstBubblewrap.setUp
    tearDown  = test_box_line.TestAgainstBubblewrap.tearDown
    run_boxed = test_box_line.TestAgainstBubblewrap.run_boxed

    def build_real_facts( self, worktree=None, **other ):
        """
        Return facts of the throwaway repository.

        Requires:
            - setUp has run

        Ensures:
            - returns a `BoxFacts`; the worktree is `self.own` unless another is given
        """
        return BoxFacts( worktree or self.own, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, **other )

    def assert_refused_with( self, message ):
        """
        Assert that the launch of `self.facts` is refused with exactly this message.

        Requires:
            - `self.facts` is set

        Ensures:
            - returns when the refusal's whole text is the message

        Raises:
            - AssertionError otherwise
        """
        with self.assertRaises( BoxRefused ) as raised: self.run_boxed( "true" )
        self.assertEqual( str( raised.exception ), message )

    def hold( self ):
        """
        Make the protected folder and file, name both in `self.facts`, and return them.

        Requires:
            - setUp has run

        Ensures:
            - returns the folder, with a folder inside it, and the file

        Raises:
            - OSError when a file cannot be made
        """
        held, mandates = os.path.join( self.own, ".agents" ), os.path.join( self.own, "AGENTS.md" )
        os.makedirs( os.path.join( held, "rules" ) )
        for path in ( os.path.join( held, "hooks.json" ), os.path.join( held, "rules", "a.md" ), mandates ):
            with open( path, "w" ) as file: file.write( "{}\n" )
        self.facts = self.build_real_facts( rendered_places=( held, mandates ) )
        return held, mandates

    def test_a_folder_named_through_a_relative_link_is_refused( self ):
        """
        Assert that a relative link gets past neither form of the worktree refusal.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when both refuse and plain facts launch

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        alias, above = os.path.join( self.root, "alias" ), os.path.dirname( self.own )
        os.symlink( "w", alias )
        for facts in ( self.build_real_facts( shared_folders=( alias, ) ), self.build_real_facts( os.path.join( alias, "own" ), shared_folders=( above, ) ) ):
            self.facts = facts
            self.assert_refused_with( LINKED + alias )
        self.facts = self.build_real_facts( shared_folders=( self.shared, ) )
        self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_a_second_name_of_a_protected_file_is_refused( self ):
        """
        Assert that a real second name refuses, and its removal launches.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when each file refuses and then launches

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        held, mandates = self.hold()
        self.assertEqual( self.run_boxed( "true" ), 0 )
        for path in ( os.path.join( held, "hooks.json" ), os.path.join( held, "rules", "a.md" ), mandates ):
            with self.subTest( path=path ):
                other = os.path.join( self.root, "other-name" )
                os.link( path, other )
                self.assert_refused_with( TWICE + path )
                os.remove( other )
                self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_a_second_name_of_the_machine_wide_hook_file_is_refused( self ):
        """
        Assert that a real second name of the hook file refuses the launch.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when it launches before the name and refuses after

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        config = os.path.join( self.home, ".gemini", "config" ); hooks = os.path.join( config, "hooks.json" )
        os.makedirs( os.path.join( config, "projects" ) )
        with open( hooks, "w" ) as file: file.write( "{}\n" )
        self.facts = self.build_real_facts( other_engine_state=( config, ) )
        self.assertEqual( self.run_boxed( "true" ), 0 )
        os.link( hooks, os.path.join( self.own, "mine" ) )
        self.assert_refused_with( TWICE + hooks )

    @unittest.skipIf( os.getuid() == 0, "root reads every folder" )
    def test_a_folder_that_cannot_be_read_is_refused( self ):
        """
        Assert that a real folder of mode 0400, 0100 or 0000 refuses the launch.

        Requires:
            - bubblewrap and git are on this host; the user is not root

        Ensures:
            - returns when each mode refuses; the mode is put back

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        held, _ = self.hold()
        inside  = os.path.join( held, "rules" )
        for mode in ( 0o400, 0o100, 0o000 ):
            with self.subTest( mode=oct( mode ) ):
                os.chmod( inside, mode )
                try:     self.assert_refused_with( UNREAD + inside )
                finally: os.chmod( inside, 0o755 )     # before tearDown, which removes the tree
                self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_the_real_host_counts_names_and_answers_for_entry( self ):
        """
        Assert the real host's two new reads.

        Requires:
            - setUp has run

        Ensures:
            - returns when a file has one name and an absent folder is not entered

        Raises:
            - AssertionError on any other answer
        """
        self.assertEqual( Host().count_names( self.key ), 1 )
        self.assertTrue( Host().can_enter( self.own ) )
        self.assertFalse( Host().can_enter( os.path.join( self.root, "absent" ) ) )


if __name__ == "__main__":
    unittest.main()
