"""
The box holds `~/.gemini/config` and leaves only its `projects` folder writable.

The other Antigravity sessions of the host load that folder, so a boxed persona writes no file there but under
`projects`. The refusal texts are the ones a writable folder and a machine-wide hook file already had.
"""
import os
import shutil
import unittest

from uhw_trust_gate.box_line import build_box_options, build_boxed_line, list_writable_folders
from uhw_trust_gate.contract import BoxFacts, BoxRefused, normalize_path
from uhw_trust_gate.tests import test_box_line
from uhw_trust_gate.tests.test_box_held_names import NamedHost

HOME, OWN, MAIN, STATE = "/home/x", "/w/own", "/srv/main", "/data/engine"
CONFIG                 = "/home/x/.gemini/config"
PROJECTS               = "/home/x/.gemini/config/projects"
HOOKS                  = "/home/x/.gemini/config/hooks.json"
PRESENT                = ( OWN, STATE, "/srv/main/.git", CONFIG, PROJECTS )


def build_facts( **changes ):
    """
    Return facts that name the config folder as the kernel does, some fields changed.

    Requires:
        - changes name fields of `BoxFacts`

    Ensures:
        - a `BoxFacts`; a field not named keeps its value here
    """
    fields = { "worktree": OWN, "main_checkout": MAIN, "engine_state": STATE, "home": HOME, "key_file": "", "other_engine_state": ( CONFIG, ) }
    fields.update( changes )
    return BoxFacts( **fields )


def build_host( files=(), folders=(), links=(), without=() ):
    """
    Return a fake host that holds the accepted folders and what the case adds.

    Requires:
        - each argument is a collection of absolute paths

    Ensures:
        - a fake host; a path in `without` is no folder of it
    """
    return test_box_line.FakeHost( files=files, folders=( set( PRESENT ) | set( folders ) ) - set( without ), links=links )


class WritableListTest( unittest.TestCase ):

    def test_each_field_that_names_the_config_folder_gives_projects_however_written( self ):
        """
        Assert that each field and spelling of the config folder gives `projects`.

        Ensures:
            - returns when no list holds the config folder and each holds `projects`
        """
        spellings = ( CONFIG, CONFIG + "/", "/" + CONFIG, CONFIG + "//", "/home/x/.gemini/./config", CONFIG + "/plugins/.." )
        for spelling in spellings:
            for changes in ( { "worktree": spelling }, { "engine_state": spelling }, { "other_engine_state": ( spelling, ) },
                             { "persona_folder": spelling }, { "shared_folders": ( spelling, ) } ):
                with self.subTest( spelling=spelling, changes=changes ):
                    folders = list_writable_folders( build_facts( **{ "other_engine_state": (), **changes } ) )
                    self.assertIn( PROJECTS, folders )
                    self.assertNotIn( CONFIG, folders )

    def test_a_home_folder_written_another_way_changes_nothing( self ):
        for home in ( HOME + "/", "/" + HOME ):
            with self.subTest( home=home ): self.assertEqual( list_writable_folders( build_facts( home=home ) ), [ OWN, STATE, PROJECTS ] )

    def test_projects_named_beside_the_config_folder_is_listed_once( self ):
        facts = build_facts( other_engine_state=( CONFIG, PROJECTS + "/" ), shared_folders=( CONFIG, ) )
        self.assertEqual( list_writable_folders( facts ), [ OWN, STATE, PROJECTS ] )

    def test_a_box_not_given_the_config_folder_gains_nothing( self ):
        self.assertEqual( list_writable_folders( build_facts( other_engine_state=() ) ), [ OWN, STATE ] )

    def test_another_homes_config_folder_and_a_name_that_only_begins_like_it_are_left( self ):
        for folder in ( "/home/y/.gemini/config", CONFIG + "-old" ):
            with self.subTest( folder=folder ): self.assertEqual( list_writable_folders( build_facts( other_engine_state=( folder, ) ) ), [ OWN, STATE, folder ] )

    def test_the_line_binds_projects_and_neither_the_config_folder_nor_the_hook_file( self ):
        options = build_box_options( build_facts(), build_host( files=( HOOKS, ) ) )
        self.assertIn( PROJECTS, options )
        self.assertNotIn( CONFIG, options )
        self.assertNotIn( HOOKS, options )


class ProjectsRefusalTest( unittest.TestCase ):
    """`projects` missing or a link gives a writable folder's texts. With planning."""

    def assert_refused( self, message, host, **changes ):
        """
        Assert that the launch is refused with exactly this message.

        Ensures:
            - returns when `BoxRefused`'s whole text is the message
        """
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], build_facts( **changes ), host )
        self.assertEqual( str( raised.exception ), message )

    def test_a_missing_projects_folder( self ):
        self.assert_refused( f"a writable folder does not exist: {PROJECTS}", build_host( without=( PROJECTS, ) ) )

    def test_a_missing_config_folder_is_named_by_its_projects_folder( self ):
        self.assert_refused( f"a writable folder does not exist: {PROJECTS}", build_host( without=( CONFIG, PROJECTS ) ) )

    def test_a_linked_projects_folder( self ):
        self.assert_refused( f"a writable folder is a link or lies below one: {PROJECTS}", build_host( links=( PROJECTS, ) ) )

    def test_a_linked_config_folder( self ):
        self.assert_refused( f"a writable folder is a link or lies below one: {CONFIG}", build_host( links=( CONFIG, ) ) )

    def test_a_shared_folder_that_holds_the_config_folder_cannot_hold_the_hook_file( self ):
        """
        Assert that `~/.gemini` given too refuses: the hook file lies too deep in it.

        Ensures:
            - returns when the text is that of a hook file not directly inside a writable folder
        """
        self.assert_refused( f"a machine-wide hook file is not directly inside a writable folder and cannot be held: {HOOKS}",
                             build_host( files=( HOOKS, ), folders=( "/home/x/.gemini", ) ), shared_folders=( "/home/x/.gemini", ) )


LINK_TEXT  = "a protected folder contains a link and cannot be held: "
TWICE_TEXT = "a protected file has a second name and cannot be held: "
UNREAD     = "a protected folder cannot be read and cannot be held: "


def build_named_host( files=(), folders=(), links=(), **held ):
    """
    Return a fake host, as `build_host` does, that can also hold second names and folders not read.

    Requires:
        - arguments as `build_host` and `NamedHost`

    Ensures:
        - a `NamedHost` holding the accepted folders
    """
    return NamedHost( files=files, folders=set( PRESENT ) | set( folders ), links=links, **held )


class ConfigContentTest( unittest.TestCase ):
    """What the box holds read-only inside the config folder is judged as a protected folder is (second part, 1)."""

    def assert_refused( self, message, host, **changes ):
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], build_facts( **changes ), host )
        self.assertEqual( str( raised.exception ), message )

    def test_a_link_at_any_depth_refuses( self ):
        for link in ( CONFIG + "/mcp_config.json", CONFIG + "/plugins", CONFIG + "/plugins/x/deep/link" ):
            with self.subTest( link=link ):
                folders = ( CONFIG + "/plugins", CONFIG + "/plugins/x", CONFIG + "/plugins/x/deep" )
                self.assert_refused( LINK_TEXT + link, build_named_host( folders=folders, links=( link, ) ) )

    def test_a_broken_link_refuses_as_any_other_does( self ):
        self.assert_refused( LINK_TEXT + CONFIG + "/broken", build_named_host( links=( CONFIG + "/broken", ) ) )

    def test_a_file_with_a_second_name_refuses( self ):
        for name in ( CONFIG + "/config.json", CONFIG + "/plugins/x/tool.json" ):
            with self.subTest( name=name ):
                host = build_named_host( files=( name, ), folders=( CONFIG + "/plugins", CONFIG + "/plugins/x" ), twice=( name, ) )
                self.assert_refused( TWICE_TEXT + name, host )

    def test_a_folder_that_cannot_be_read_refuses_with_the_approved_text( self ):
        folder = CONFIG + "/plugins"
        for held in ( { "closed": ( folder, ) }, { "unlisted": ( folder, ) } ):
            with self.subTest( held=held ): self.assert_refused( UNREAD + folder, build_named_host( folders=( folder, ), **held ) )

    def test_the_config_folder_that_cannot_be_read_is_named_itself( self ):
        self.assert_refused( UNREAD + CONFIG, build_named_host( closed=( CONFIG, ) ) )

    def test_projects_is_not_read( self ):
        """
        Assert that a link, a second name and a folder not read, all inside `projects`, launch.

        Ensures:
            - returns when the line is built
        """
        inside = PROJECTS + "/a"
        host   = build_named_host( files=( inside + "/f", ), folders=( inside, ), links=( PROJECTS + "/link", ), twice=( inside + "/f", ), closed=( PROJECTS, inside ), unlisted=( inside, ) )
        self.assertIn( PROJECTS, build_boxed_line( [ "agy" ], build_facts(), host ) )

    def test_a_clean_config_folder_launches( self ):
        host = build_named_host( files=( HOOKS, CONFIG + "/mcp_config.json", CONFIG + "/plugins/x/hooks.json" ), folders=( CONFIG + "/plugins", CONFIG + "/plugins/x" ) )
        self.assertIn( PROJECTS, build_boxed_line( [ "agy" ], build_facts(), host ) )

    def test_the_hook_file_keeps_its_own_text_and_is_judged_before_the_folder( self ):
        self.assert_refused( f"a machine-wide hook file is a link and cannot be held: {HOOKS}", build_named_host( links=( HOOKS, ) ) )
        self.assert_refused( TWICE_TEXT + HOOKS, build_named_host( files=( HOOKS, ), twice=( HOOKS, ) ) )

    def test_a_box_not_given_the_config_folder_is_not_read( self ):
        host = build_named_host( links=( CONFIG + "/mcp_config.json", ) )
        self.assertIsInstance( build_boxed_line( [ "agy" ], build_facts( other_engine_state=() ), host ), list )


class SharedInsideConfigTest( unittest.TestCase ):
    """A writable folder inside the settings folder refuses (second part, 2, and the ruling after it)."""

    def test_a_shared_folder_inside_the_config_folder_refuses( self ):
        for inside in ( CONFIG + "/plugins", CONFIG + "/plugins/x", CONFIG + "/plugins/", CONFIG + "//plugins", CONFIG + "/projects-old", CONFIG + "/x/../plugins", "/" + CONFIG + "/plugins" ):
            with self.subTest( inside=inside ):
                host = build_host( folders=( normalize_path( inside ), ) )
                with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], build_facts( shared_folders=( inside, ) ), host )
                self.assertEqual( str( raised.exception ), f"a shared folder lies inside the engine's settings folder: {normalize_path( inside )}" )

    def test_the_config_folder_and_its_projects_folder_given_as_shared_folders_stay_as_they_are( self ):
        """
        Assert that `config`, `config/projects` and a folder inside `projects` launch as before.

        Ensures:
            - returns when each line is built and binds `projects`, never `config`
        """
        for shared in ( CONFIG, CONFIG + "/", PROJECTS, PROJECTS + "/", PROJECTS + "/a" ):
            with self.subTest( shared=shared ):
                line = build_boxed_line( [ "agy" ], build_facts( shared_folders=( shared, ) ), build_host( folders=( PROJECTS + "/a", ) ) )
                self.assertIn( PROJECTS, line )
                self.assertNotIn( CONFIG, line )

    def test_a_shared_folder_in_another_home_or_beside_the_config_folder_is_left( self ):
        for shared in ( "/home/y/.gemini/config/plugins", CONFIG + "-old", "/home/x/.gemini/other" ):
            with self.subTest( shared=shared ):
                self.assertIn( shared, build_boxed_line( [ "agy" ], build_facts( shared_folders=( shared, ) ), build_host( folders=( shared, ) ) ) )

    def test_every_other_field_that_names_a_folder_inside_the_config_folder_refuses_with_the_same_text( self ):
        """
        Assert the ruling that any folder the box is told to make writable is judged as a shared folder is.

        Ensures:
            - returns when each field refuses a folder inside `config` and launches with one inside `projects`
        """
        for field in ( "worktree", "engine_state", "other_engine_state", "persona_folder", "shared_folders" ):
            for inside in ( CONFIG + "/plugins", CONFIG + "/projects-old", "/" + CONFIG + "/plugins/x/" ):
                with self.subTest( field=field, inside=inside ):
                    value = ( inside, ) if field in ( "other_engine_state", "shared_folders" ) else inside
                    with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], build_facts( **{ field: value } ), build_host( folders=( normalize_path( inside ), ) ) )
                    self.assertEqual( str( raised.exception ), f"a shared folder lies inside the engine's settings folder: {normalize_path( inside )}" )
            if field == "worktree": continue                                                   # inside `projects` another text refuses it: a writable folder holds the worktree
            with self.subTest( field=field, inside="projects" ):
                value = ( PROJECTS + "/a", ) if field in ( "other_engine_state", "shared_folders" ) else PROJECTS + "/a"
                self.assertIn( PROJECTS + "/a", build_boxed_line( [ "agy" ], build_facts( **{ field: value } ), build_host( folders=( PROJECTS, PROJECTS + "/a" ) ) ) )

    def test_a_box_not_given_the_config_folder_judges_a_shared_folder_inside_it_all_the_same( self ):
        with self.assertRaises( BoxRefused ): build_boxed_line( [ "agy" ], build_facts( other_engine_state=(), shared_folders=( CONFIG + "/plugins", ) ), build_host( folders=( CONFIG + "/plugins", ) ) )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class ConfigFolderAgainstBubblewrapTest( unittest.TestCase ):

    run_boxed = test_box_line.TestAgainstBubblewrap.run_boxed
    tearDown  = test_box_line.TestAgainstBubblewrap.tearDown

    def setUp( self ):
        """
        Make the throwaway repository and home, with a config folder as Antigravity leaves one.

        Ensures:
            - `self.facts` name the config folder as the kernel does
        """
        test_box_line.TestAgainstBubblewrap.setUp( self )
        self.config   = os.path.join( self.home, ".gemini", "config" )
        self.projects = os.path.join( self.config, "projects" )
        self.hooks    = os.path.join( self.config, "hooks.json" )
        for folder in ( self.projects, os.path.join( self.config, "plugins", "x" ) ): os.makedirs( folder )
        for path, text in ( ( self.hooks, "{}\n" ), ( os.path.join( self.config, "config.json" ), "host\n" ), ( os.path.join( self.projects, "old.json" ), "old\n" ) ):
            with open( path, "w" ) as file: file.write( text )
        self.facts = BoxFacts( self.own, self.main, self.state, self.home, "~/secrets/kernel.key", other_engine_state=( self.config, ), persona_folder=self.persona )

    def read_config( self ):
        """
        Return every name below the config folder with its text, or None for a folder.

        Ensures:
            - a dictionary by path
        """
        found = {}
        for folder, folders, files in os.walk( self.config ):
            for name in folders: found[ os.path.join( folder, name ) ] = None
            for name in files:
                with open( os.path.join( folder, name ) ) as file: found[ os.path.join( folder, name ) ] = file.read()
        return found

    def test_no_boxed_write_reaches_the_config_folder( self ):
        """
        Assert that no write, make, rename or removal outside `projects` changes the host.

        Ensures:
            - returns when every script fails and the folder reads as before
        """
        config, hooks, before = self.config, self.hooks, self.read_config()
        for script in ( f"echo x > {config}/mcp_config.json", f"echo x > {config}/plugins/x/hooks.json", f"echo x >> {config}/config.json",
                        f"echo x > {config}/new-file", f"mkdir {config}/new-folder", f"mkdir {config}/plugins/y", f"ln -s /tmp {config}/plugins/linked",
                        f"rm -rf {config}/plugins", f"mv {config} {config}-aside", f"mv {config}/projects {config}/aside", f"mv {config}/projects {self.own}/aside-projects && test ! -e {config}/projects",
                        f"mv {os.path.dirname( config )} {self.home}/aside", f"echo x > {self.projects}/moved && mv {self.projects}/moved {config}/mcp_config.json",
                        f"ln {config}/config.json {self.projects}/second-name",
                        f"echo x >> {hooks}", f"rm -f {hooks}", f"mv {hooks} {hooks}.aside", f"echo '{{}}' > /tmp/tg-hooks-$$ && cp /tmp/tg-hooks-$$ {hooks}; s=$?; rm -f /tmp/tg-hooks-$$; exit $s",
                        f"ln -sf /tmp/x {hooks}", f"chmod u+w {hooks} && echo x > {hooks}", f"umount {hooks}", f"python3 -c \"open( '{hooks}', 'w' ).write( 'x' )\"" ):
            with self.subTest( script=script ): self.assertNotEqual( self.run_boxed( script ), 0 )
        after = self.read_config()
        after.pop( os.path.join( self.projects, "moved" ), None )                  # the box's own write inside `projects`
        after.pop( os.path.join( self.projects, "old.json" ), None )               # `mv` of the whole folder empties it before it fails
        before.pop( os.path.join( self.projects, "old.json" ) )
        self.assertEqual( after, before )
        self.assertTrue( os.path.isdir( self.projects ) )

    def test_projects_is_the_boxs_own_to_write( self ):
        projects = self.projects
        for script in ( f"echo x > {projects}/new.json", f"echo y > {projects}/next && mv {projects}/next {projects}/new.json && grep -q y {projects}/new.json",
                        f"mkdir {projects}/folder && rmdir {projects}/folder", f"rm {projects}/old.json", f"cat {self.hooks} {self.config}/config.json > /dev/null" ):
            with self.subTest( script=script ): self.assertEqual( self.run_boxed( script ), 0 )
        self.assertEqual( sorted( os.listdir( projects ) ), [ "new.json" ] )

    def test_an_absent_hook_file_launches_and_no_box_makes_one( self ):
        os.remove( self.hooks )
        self.assertEqual( self.run_boxed( "true" ), 0 )
        self.assertNotEqual( self.run_boxed( f"echo x > {self.hooks}" ), 0 )
        self.assertFalse( os.path.lexists( self.hooks ) )


    def test_a_link_or_a_second_name_in_the_config_folder_refuses_the_launch( self ):
        """
        Assert that, on the real host, a link at depth, a broken one and a hard link each refuse the launch.

        Ensures:
            - returns when each refusal names the path, and a link inside `projects` refuses nothing
        """
        plugin = os.path.join( self.config, "plugins", "x" )
        os.symlink( "/tmp", os.path.join( self.projects, "fine" ) )
        self.assertEqual( self.run_boxed( "true" ), 0 )
        for make, name, text in ( ( os.symlink, "deep-link", LINK_TEXT ), ( os.symlink, "broken", LINK_TEXT ), ( os.link, "second", TWICE_TEXT ) ):
            path = os.path.join( plugin, name )
            with self.subTest( name=name ):
                make( "/nonexistent-target" if name == "broken" else ( os.path.join( self.config, "config.json" ) if make is os.link else "/tmp" ), path )
                with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "true" ], self.facts )
                named = [ path, os.path.join( self.config, "config.json" ) ] if make is os.link else [ path ]   # both names of a hard link are second names
                self.assertIn( str( raised.exception ), [ text + one for one in named ] )
                os.remove( path )
                self.assertEqual( self.run_boxed( "true" ), 0 )


if __name__ == "__main__":
    unittest.main()
