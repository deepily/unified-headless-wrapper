"""
One case for each refusal of the box, its whole message typed: the plan of the third stage, "B4's acceptance tests, in full".

The messages come from the spec of the box's writable and hidden lists (Sections 2 and 6), its amendment of 2026-12-17
(Sections 4 and 5) and the reference's text. None is read from the module under test.
"""
import unittest

from uhw_trust_gate.box_line import build_boxed_line, frame_boxed_line
from uhw_trust_gate.contract import BoxFacts, BoxRefused
from uhw_trust_gate.tests.test_box_line import FakeHost

HOME, OWN, MAIN, STATE = "/home/x", "/w/own", "/srv/main", "/data/engine"
PRESENT                = ( OWN, STATE, "/srv/main/.git" )
SYSTEM_FOLDERS         = ( "/", "/home", "/mnt", "/usr", "/etc", "/var", "/run" )


def build_facts( **changes ):
    """
    Return facts every field of which the box accepts, with the fields named changed.

    Requires:
        - changes name fields of `BoxFacts`

    Ensures:
        - returns a `BoxFacts`; a field not named keeps its accepted value

    Raises:
        - TypeError when a name is no field of `BoxFacts`
    """
    fields = { "worktree": OWN, "main_checkout": MAIN, "engine_state": STATE, "home": HOME, "key_file": "" }
    fields.update( changes )
    return BoxFacts( **fields )


class BoxRefusalTest( unittest.TestCase ):

    def assert_refused( self, message, facts, host, engine_line=( "agy", ) ):
        """
        Assert that the launch is refused with exactly this message.

        Requires:
            - facts is a `BoxFacts`, host a fake host, engine_line a tuple of words

        Ensures:
            - returns when `build_boxed_line` raises `BoxRefused` whose whole text is the message

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( list( engine_line ), facts, host )
        self.assertEqual( str( raised.exception ), message )

    def test_the_accepted_facts_build_a_line( self ):
        self.assertEqual( build_boxed_line( [ "agy" ], build_facts(), FakeHost( folders=PRESENT ) )[ -1 ], "agy" )

    def test_a_folder_that_is_not_absolute( self ):
        self.assert_refused( "a writable folder is not absolute: relative", build_facts( engine_state="relative" ), FakeHost( folders=PRESENT ) )

    def test_the_home_folder( self ):
        self.assert_refused( "a writable folder is the home folder or a system folder: /home/x", build_facts( worktree=HOME ), FakeHost( folders=PRESENT + ( HOME, ) ) )

    def test_each_system_folder( self ):
        for folder in SYSTEM_FOLDERS:
            with self.subTest( folder=folder ):
                self.assert_refused( f"a writable folder is the home folder or a system folder: {folder}", build_facts( shared_folders=( folder, ) ), FakeHost( folders=PRESENT + ( folder, ) ) )

    def test_a_folder_that_holds_the_home_folder( self ):
        self.assert_refused( "a writable folder holds the home folder: /data/people", build_facts( home="/data/people/x", shared_folders=( "/data/people", ) ),
                             FakeHost( folders=PRESENT + ( "/data/people", ) ) )

    def test_a_shared_folder_that_holds_the_main_checkout( self ):
        self.assert_refused( "a shared folder holds the main checkout or lies inside it: /srv", build_facts( shared_folders=( "/srv", ) ), FakeHost( folders=PRESENT + ( "/srv", ) ) )

    def test_a_shared_folder_inside_the_main_checkout( self ):
        self.assert_refused( "a shared folder holds the main checkout or lies inside it: /srv/main/.scratch", build_facts( shared_folders=( "/srv/main/.scratch", ) ),
                             FakeHost( folders=PRESENT + ( "/srv/main/.scratch", ) ) )

    def test_a_machine_wide_hook_file_deeper_inside_tmp( self ):
        """
        Assert that `/tmp`, writable by the base options, counts for a hook file that lies deeper inside it.

        Requires:
            - no writable folder of the facts holds the home folder's `.gemini/config`

        Ensures:
            - returns when the launch is refused with the text for a file not directly inside a writable folder

        Raises:
            - AssertionError when the launch is not refused, or is refused with another text
        """
        self.assert_refused( "a machine-wide hook file is not directly inside a writable folder and cannot be held: /tmp/h/.gemini/config/hooks.json",
                             build_facts( home="/tmp/h" ), FakeHost( folders=PRESENT ) )

    def test_a_folder_whose_name_only_begins_like_the_worktrees_is_launched( self ):
        """
        Assert that a writable folder holds the worktree by its path's parts, never by its first letters.

        Requires:
            - the shared folder's name is the first letters of the worktree's name

        Ensures:
            - returns when the line is built

        Raises:
            - BoxRefused when the launch is refused
        """
        line = build_boxed_line( [ "agy" ], build_facts( shared_folders=( "/w/ow", ) ), FakeHost( folders=PRESENT + ( "/w/ow", ) ) )
        self.assertEqual( line[ -1 ], "agy" )

    def test_a_folder_that_does_not_exist( self ):
        self.assert_refused( "a writable folder does not exist: /data/reviews", build_facts( shared_folders=( "/data/reviews", ) ), FakeHost( folders=PRESENT ) )

    def test_a_main_checkout_with_no_git_folder( self ):
        self.assert_refused( "the main checkout's .git is not a folder: /srv/main/.git", build_facts(), FakeHost( folders=( OWN, STATE ) ) )

    def test_a_main_checkout_whose_git_folder_is_a_link( self ):
        self.assert_refused( "the main checkout's .git is not a folder: /srv/main/.git", build_facts(), FakeHost( folders=PRESENT, links=( "/srv/main/.git", ) ) )

    def test_a_key_file_that_is_not_absolute( self ):
        for name in ( "secrets/kernel.key", "~other/kernel.key" ):
            with self.subTest( name=name ):
                self.assert_refused( f"the key file's path is not absolute: {name}", build_facts( key_file=name ), FakeHost( folders=PRESENT ) )

    def test_a_name_to_hide_that_is_a_link( self ):
        self.assert_refused( "a name to hide is a link, which cannot be hidden: /home/x/.lupin/config", build_facts(), FakeHost( folders=PRESENT, links=( "/home/x/.lupin/config", ) ) )

    def test_an_empty_engine_line( self ):
        self.assert_refused( "the engine's line is empty", build_facts(), FakeHost( folders=PRESENT ), engine_line=() )

    def test_a_host_without_bubblewrap( self ):
        self.assert_refused( "bubblewrap is not installed on this host", build_facts(), FakeHost( folders=PRESENT, programs=() ) )


class FrameRefusalTest( unittest.TestCase ):

    def test_each_option_the_frame_never_carries( self ):
        messages = { "--die-with-parent" : "the box's options hold --die-with-parent, which the launch line never carries",
                     "--new-session"     : "the box's options hold --new-session, which the launch line never carries",
                     "--"                : "the box's options hold --, which ends bubblewrap's options" }
        for option, message in messages.items():
            with self.subTest( option=option ):
                with self.assertRaises( BoxRefused ) as raised: frame_boxed_line( [ "--ro-bind", "/", "/", option ], [ "agy" ] )
                self.assertEqual( str( raised.exception ), message )


if __name__ == "__main__":
    unittest.main()
