"""
Three last refusals of the box: a linked main checkout or home folder, a second name of an unheld hook file, and a
linked work folder of the main checkout's `.git`.

The brief of the fourth commit, on Rick's card of 2027-01-01 (task 3fc04bb2). The messages are typed from that card,
never read from the module under test. Rick's yes on a further card added the linked hook file that no box folder holds.
"""
import os
import shutil
import unittest

from uhw_trust_gate.box_line import build_boxed_line
from uhw_trust_gate.contract import BoxFacts
from uhw_trust_gate.tests import test_box_held_names as held, test_box_line

ROOT_LINK = "the main checkout or the home folder is a link or lies below one: "
WORK_LINK = "a work folder of the main checkout's .git is a link: "
DEEPER    = "a machine-wide hook file is not directly inside a writable folder and cannot be held: "
HOOK_LINK = "a machine-wide hook file is a link and cannot be held: "
FOLDERS   = ( "objects", "refs", "logs", "worktrees" )


class LinkedRootTest( held.RefusalCase ):

    def test_a_main_checkout_or_home_folder_that_is_a_link_or_lies_below_one( self ):
        """
        Assert each of the four shapes, with the text naming the link.

        Requires:
            - the fake host holds the accepted folders and the link

        Ensures:
            - returns when each text names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for link in ( held.MAIN, "/srv", held.HOME, "/home" ):
            with self.subTest( link=link ):
                self.assert_refused( ROOT_LINK + link, held.build_facts(), held.build_host( links=( link, ) ) )

    def test_of_several_links_the_main_checkouts_is_named_by_the_one_nearest_the_root( self ):
        """
        Assert which link is named when there are several.

        Requires:
            - the fake host holds the accepted folders and the links

        Ensures:
            - returns when the text names `/srv`

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( ROOT_LINK + "/srv", held.build_facts(), held.build_host( links=( held.MAIN, "/srv", "/home" ) ) )

    def test_a_linked_main_checkout_written_with_a_trailing_slash( self ):
        """
        Assert that a trailing slash does not hide a linked main checkout.

        Requires:
            - the fake host holds the accepted folders and the link

        Ensures:
            - returns when the text names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        facts = BoxFacts( held.OWN, held.MAIN + "/", held.STATE, held.HOME, "" )
        self.assert_refused( ROOT_LINK + held.MAIN, facts, held.build_host( links=( held.MAIN, ) ) )

    def test_of_two_linked_folders_above_one_path_the_upper_is_named( self ):
        """
        Assert that the link nearest the root is the one named.

        Requires:
            - the fake host holds the accepted folders and the links

        Ensures:
            - returns when the text names `/deep`

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        facts = BoxFacts( held.OWN, "/deep/er/main", held.STATE, held.HOME, "" )
        self.assert_refused( ROOT_LINK + "/deep", facts, held.build_host( links=( "/deep", "/deep/er" ) ) )

    def test_the_link_is_refused_before_any_comparison_of_paths( self ):
        """
        Assert that the link is named ahead of the checks that compare paths, and after the writable folders' links.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when each text is the expected link's

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for folder, link in ( ( "/srv", held.MAIN ), ( "/home", held.HOME ) ):   # shared holds it: refused by text without the link
            facts = held.build_facts( shared_folders=( folder, ) )
            self.assert_refused( ROOT_LINK + link, facts, held.build_host( folders=( folder, ), links=( link, ) ) )
        self.assert_refused( held.LINKED + "/w", held.build_facts(), held.build_host( links=( "/w", held.MAIN ) ) )

    def test_a_link_beside_or_inside_them_refuses_nothing( self ):
        """
        Assert the near misses.

        Requires:
            - the fake host holds the accepted folders and the links

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        build_boxed_line( [ "agy" ], held.build_facts(), held.build_host( links=( "/srv/other", "/srv/main/src", "/home/y", "/home/x/notes" ) ) )


class UnheldHookFileTest( held.RefusalCase ):

    def test_a_second_name_where_no_box_folder_holds_the_file( self ):
        """
        Assert that an engine whose state folders do not hold the hook file is refused for its second name.

        Requires:
            - the fake host holds the accepted folders and the hook file

        Ensures:
            - returns when the text names the file

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        host = held.build_host( files=( held.HOOKS, ), twice=( held.HOOKS, ) )
        self.assert_refused( held.TWICE + held.HOOKS, held.build_facts(), host )

    def test_too_deep_is_named_before_the_second_name( self ):
        """
        Assert that a hook file deeper inside a writable folder keeps that text though it has two names.

        Requires:
            - the fake host holds the accepted folders and the hook file

        Ensures:
            - returns when the text is that of a file too deep

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        facts = held.build_facts( shared_folders=( "/home/x/.gemini", ) )
        host  = held.build_host( files=( held.HOOKS, ), folders=( "/home/x/.gemini", ), twice=( held.HOOKS, ) )
        self.assert_refused( DEEPER + held.HOOKS, facts, host )

    def test_a_link_where_no_box_folder_holds_the_file( self ):
        """
        Assert that an unheld hook file that is a link refuses, broken or not, ahead of a second name.

        Requires:
            - the fake host holds the accepted folders and the link

        Ensures:
            - returns when each text is the link's

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for files, twice in ( ( ( held.HOOKS, ), () ), ( (), () ), ( ( held.HOOKS, ), ( held.HOOKS, ) ) ):
            with self.subTest( files=files, twice=twice ):
                host = held.build_host( files=files, twice=twice, links=( held.HOOKS, ) )
                self.assert_refused( HOOK_LINK + held.HOOKS, held.build_facts(), host )

    def test_too_deep_is_named_before_the_link( self ):
        """
        Assert that a linked hook file deeper inside a writable folder keeps the text of a file too deep.

        Requires:
            - the fake host holds the accepted folders and the link

        Ensures:
            - returns when the text is that of a file too deep

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        facts = held.build_facts( shared_folders=( "/home/x/.gemini", ) )
        host  = held.build_host( folders=( "/home/x/.gemini", ), links=( held.HOOKS, ) )
        self.assert_refused( DEEPER + held.HOOKS, facts, host )

    def test_a_link_beside_the_hook_file_refuses_nothing( self ):
        """
        Assert the near miss: another file of the folder is a link.

        Requires:
            - the fake host holds the accepted folders and the link

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        build_boxed_line( [ "agy" ], held.build_facts(), held.build_host( files=( held.HOOKS, ), links=( held.CONFIG + "/other.json", ) ) )

    def test_one_name_or_no_file_still_launches( self ):
        """
        Assert the near misses: a file of one name, and no file.

        Requires:
            - the fake host holds the accepted folders and what the case adds

        Ensures:
            - returns when each line is built and does not name the hook file

        Raises:
            - BoxRefused when the launch is refused
        """
        for host in ( held.build_host( files=( held.HOOKS, ) ), held.build_host( twice=( held.HOOKS, ) ) ):
            self.assertNotIn( held.HOOKS, build_boxed_line( [ "agy" ], held.build_facts(), host ) )


class LinkedWorkFolderTest( held.RefusalCase ):

    def test_each_of_the_four_folders_as_a_link( self ):
        """
        Assert that each work folder that is a link refuses, whether or not it leads to a folder.

        Requires:
            - the fake host holds the accepted folders and the link

        Ensures:
            - returns when each text names the link

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for name in FOLDERS:
            path = f"{held.MAIN}/.git/{name}"
            for folders in ( ( path, ), () ):                    # () is a broken link: a link that is no folder
                with self.subTest( name=name, broken=not folders ):
                    self.assert_refused( WORK_LINK + path, held.build_facts(), held.build_host( folders=folders, links=( path, ) ) )

    def test_a_linked_git_folder_keeps_its_own_text( self ):
        """
        Assert that the check of `.git` itself comes first.

        Requires:
            - the fake host holds the accepted folders and the links

        Ensures:
            - returns when the text is that of `.git`

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        git = held.MAIN + "/.git"
        self.assert_refused( f"the main checkout's .git is not a folder: {git}", held.build_facts(), held.build_host( links=( git, git + "/objects" ) ) )

    def test_a_link_elsewhere_in_the_git_folder_refuses_nothing( self ):
        """
        Assert the near misses: a link inside a work folder, and a link that is none of the four.

        Requires:
            - the fake host holds the accepted folders and the links

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        links = ( "/srv/main/.git/objects/ab", "/srv/main/.git/hooks", "/srv/main/.git/info" )
        build_boxed_line( [ "agy" ], held.build_facts(), held.build_host( links=links ) )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class LinkedRootsAgainstBubblewrapTest( unittest.TestCase ):

    setUp               = test_box_line.TestAgainstBubblewrap.setUp
    tearDown            = test_box_line.TestAgainstBubblewrap.tearDown
    run_boxed           = test_box_line.TestAgainstBubblewrap.run_boxed
    assert_refused_with = held.HeldNamesAgainstBubblewrapTest.assert_refused_with

    def build_named_facts( self, main=None, home=None, shared=None ):
        """
        Return facts that name the checkout and the home folder as the case says.

        Requires:
            - setUp has run

        Ensures:
            - returns a `BoxFacts`; each name not given is the real one
        """
        return BoxFacts( self.own, main or self.main, self.state, home or self.home, "~/secrets/kernel.key",
                         persona_folder=self.persona, shared_folders=( shared or self.shared, ) )

    def test_a_relative_link_with_the_real_folder_shared_is_refused( self ):
        """
        Assert that the checkout or the home named through a link does not get past a share of the real folder.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when each form refuses and the real names launch

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for name, target in ( ( "main-alias", "main" ), ( "home-alias", "home" ), ( "up", "." ) ):
            os.symlink( target, os.path.join( self.root, name ) )
        alias = lambda *names: os.path.join( self.root, *names )
        for link, facts in ( ( alias( "main-alias" ), self.build_named_facts( main=alias( "main-alias" ), shared=self.main ) ),
                             ( alias( "home-alias" ), self.build_named_facts( home=alias( "home-alias" ), shared=self.home ) ),
                             ( alias( "up" ),         self.build_named_facts( main=alias( "up", "main" ), shared=self.main ) ),
                             ( alias( "up" ),         self.build_named_facts( home=alias( "up", "home" ), shared=self.home ) ) ):
            with self.subTest( link=link ):
                self.facts = facts
                self.assert_refused_with( ROOT_LINK + link )
        self.facts = self.build_named_facts()
        self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_a_second_name_of_an_unheld_hook_file_is_refused( self ):
        """
        Assert with real names that an unheld hook file launches absent or single, and refuses with two.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when the three states answer as ruled

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        config = os.path.join( self.home, ".gemini", "config" ); hooks = os.path.join( config, "hooks.json" )
        self.assertEqual( self.run_boxed( "true" ), 0 )
        os.makedirs( config )
        with open( hooks, "w" ) as file: file.write( "{}\\n" )
        self.assertEqual( self.run_boxed( "true" ), 0 )
        os.link( hooks, os.path.join( self.own, "mine" ) )
        self.assert_refused_with( held.TWICE + hooks )

    def test_a_linked_unheld_hook_file_is_refused( self ):
        """
        Assert with a real link into the shared folder, and a broken one, that the box does not launch.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when both links refuse and a plain file launches

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        config = os.path.join( self.home, ".gemini", "config" ); hooks = os.path.join( config, "hooks.json" )
        target = os.path.join( self.shared, "hooks.json" )
        os.makedirs( config )
        with open( target, "w" ) as file: file.write( "{}\n" )
        for word in ( target, os.path.join( self.root, "nowhere" ) ):
            with self.subTest( target=os.path.basename( word ) ):
                os.symlink( word, hooks )
                try:     self.assert_refused_with( HOOK_LINK + hooks )
                finally: os.remove( hooks )
        os.rename( target, hooks )
        self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_each_work_folder_moved_behind_a_link_or_broken_is_refused( self ):
        """
        Assert each of the four real folders as a link to its content and as a broken link.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when each refuses, and the folder put back launches

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        for name in FOLDERS:
            path, aside = os.path.join( self.main, ".git", name ), os.path.join( self.root, "aside-" + name )
            os.makedirs( path, exist_ok=True )
            os.rename( path, aside )
            for target in ( aside, os.path.join( self.root, "nowhere" ) ):
                with self.subTest( name=name, target=os.path.basename( target ) ):
                    os.symlink( target, path )
                    try:     self.assert_refused_with( WORK_LINK + path )
                    finally: os.remove( path )                          # before the folder is put back
            os.rename( aside, path )
            self.assertEqual( self.run_boxed( "true" ), 0 )

    def test_hard_links_inside_objects_still_launch( self ):
        """
        Assert that nothing inside a work folder is read: git makes hard links among its objects.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when the box launches

        Raises:
            - AssertionError when the launch fails
        """
        objects = os.path.join( self.main, ".git", "objects" )
        found   = next( os.path.join( folder, files[ 0 ] ) for folder, _, files in os.walk( objects ) if files )
        os.link( found, os.path.join( objects, "second-name" ) )
        self.assertEqual( self.run_boxed( "true" ), 0 )


if __name__ == "__main__":
    unittest.main()
