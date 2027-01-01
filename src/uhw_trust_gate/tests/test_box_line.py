"""
Tests of the box's launch line: the lists on a fake host, then the built line against bubblewrap itself.

Copied from the tests of planning's reference, in the spec of the box's writable and hidden lists. One line differs: the
import names `uhw_trust_gate.box_line` where the reference names `box_lists_reference`.

`FakeHost` also holds a believable git entry for each worktree and main checkout of its `ENTRY_PAIRS`, where the main checkout's
`.git` is a folder of it, because the box now refuses a worktree whose entry cannot be confirmed (task b222955d);
`entry=False` leaves it out.

Two lines are added to `FakeHost`, for the two reads the third commit gave `Host` (Rick's card of 2027-01-01): every
file of the fake host has one name, and every folder can be entered.

Two tests of a linked folder above a hidden name call `list_hidden_paths` where the reference calls `build_boxed_line`.
Their fake hosts link folders above writable folders too, which the box now refuses first (the same card).

The box writes only `projects` inside `~/.gemini/config` (task b222955d, Rick, 2027-01-01), so the writable list names
that folder and no line holds the machine-wide hook file on its own.
"""
import os
import shutil
import subprocess
import tempfile
import time
import unittest

from uhw_trust_gate.box_line import ( BoxFacts, BoxRefused, Host, build_box_options, build_boxed_line, find_forbidden_options, find_git_holds, find_linked_parents,
                                  find_machine_wide_holds, find_rendered_holds, frame_boxed_line, list_git_work_folders, list_hidden_paths, list_writable_folders )

HOME  = "/home/x"
FACTS = BoxFacts( "/w/own", "/main", "/home/x/.gemini/antigravity-cli", HOME, "/home/x/.lupin/notification-api.key",
                  other_engine_state=( "/home/x/.gemini/config", ), persona_folder="/home/x/.lupin/kernel/personas/own", shared_folders=( "/data/reviews", ) )


class FakeHost( Host ):
    """A host that holds the files and folders it is given."""
    ENTRY_PAIRS = ( ( "/w/own", "/main" ), ( "/w/own", "/srv/main" ), ( "/srv/trees/p", "/srv/main" ) )   # ( worktree, main checkout ) of the tests' facts

    def __init__( self, files=(), folders=(), programs=( "bwrap", ), number=1001, links=(), texts=None, entry=True ):
        self.files, self.folders, self.programs, self.number, self.links = set( files ), set( folders ), set( programs ), number, set( links )
        self.texts = dict( texts or {} )
        if entry: self.add_git_entries()
    def add_git_entries( self ):
        """Give each worktree of `ENTRY_PAIRS` whose main checkout has a `.git` folder a believable entry in it: the one place the box's fake hosts get one (task b222955d)."""
        for worktree, main in self.ENTRY_PAIRS:
            if main + "/.git" not in self.folders: continue
            entry = f"{main}/.git/worktrees/{os.path.basename( worktree )}"
            self.folders |= { main + "/.git/worktrees", entry }
            self.files   |= { worktree + "/.git", entry + "/gitdir" }
            self.texts.update( { worktree + "/.git": f"gitdir: {entry}\n", entry + "/gitdir": worktree + "/.git\n" } )
    def is_file( self, path ):       return path in self.files
    def is_folder( self, path ):     return path in self.folders
    def is_link( self, path ):       return path in self.links
    def exists( self, path ):        return path in self.files or path in self.folders
    def list_names( self, folder ):  return sorted( os.path.basename( path ) for path in self.files | self.folders | self.links if os.path.dirname( path ) == folder )
    def find_program( self, name ):  return f"/usr/bin/{name}" if name in self.programs else None
    def get_user_number( self ):     return self.number
    def count_names( self, path ):   return 1
    def can_enter( self, folder ):   return True
    def read_text( self, path ):
        if path not in self.texts: raise OSError( f"no text: {path}" )
        return self.texts[ path ]


WRITABLE = [ "/w/own", "/home/x/.gemini/antigravity-cli", "/home/x/.gemini/config/projects", "/home/x/.lupin/kernel/personas/own", "/data/reviews" ]
GIT      = [ "/main/.git", "/main/.git/objects", "/main/.git/refs", "/main/.git/logs" ]                 # `worktrees` is read-only but for the persona's own entry
OWN_ENTRY = "/main/.git/worktrees/own"                                                                   # the entry the fake host holds for `/w/own`
HEADS    = "/main/.git/refs/heads"
REPLACE  = "/main/.git/refs/replace"
HOLDS    = [ "--ro-bind", HEADS, HEADS, "--tmpfs", REPLACE, "--remount-ro", REPLACE ]
HOOKS    = "/home/x/.gemini/config/hooks.json"                             # the machine-wide hook file, which the read-only root holds
HOOKS_HELD = [ "--ro-bind", HOOKS, HOOKS ]
FULL = FakeHost(
    files=[ "/home/x/.lupin/notification-api.key", "/home/x/.lupin/config", "/home/x/.lupin/cron.env", "/home/x/.lupin/cosa-voice-registration-1.json",
            "/home/x/.lupin/kernel-owner-address", "/home/x/.git-credentials", "/home/x/.claude/.credentials.json",
            "/home/x/.gemini/antigravity-cli/antigravity-oauth-token", "/run/docker.sock", "/home/x/.gemini/config/hooks.json" ],
    folders=WRITABLE + GIT + [ HEADS, "/main/.git/hooks", "/main/src/conf/keys", "/home/x/.ssh", "/home/x/.config/gcloud", "/home/x/.docker", "/run/user/1001",
                         "/home/x/.lupin", "/home/x/.lupin/kernel" ] )


class TestLists( unittest.TestCase ):

    def test_writable_list_is_the_ruled_four_and_the_shared_folders( self ):
        self.assertEqual( list_writable_folders( FACTS ), WRITABLE )

    def test_inside_git_only_the_three_work_folders_that_exist_are_writable( self ):
        self.assertEqual( list_git_work_folders( FACTS, OWN_ENTRY, FULL ), GIT[ 1: ] + [ OWN_ENTRY ] )                  # meaning widened: the fake host's own entry is listed after them
        young = FakeHost( folders=WRITABLE + [ "/main/.git", "/main/.git/objects", "/main/.git/refs", "/main/.git/hooks", "/main/.git/info" ] )
        self.assertEqual( list_git_work_folders( FACTS, OWN_ENTRY, young ), [ "/main/.git/objects", "/main/.git/refs", OWN_ENTRY ] )

    def test_a_worktree_that_is_the_main_checkout_is_listed_once_and_is_refused( self ):     # meaning changed: it launched before
        facts = BoxFacts( "/main", "/main", "/s", HOME, "" )
        self.assertEqual( list_writable_folders( facts ), [ "/main", "/s" ] )
        with self.assertRaises( BoxRefused ) as raised: build_box_options( facts, FakeHost( folders=[ "/main", "/s", HEADS ] + GIT ) )
        self.assertEqual( str( raised.exception ), "the worktree's git entry cannot be confirmed: /main" )

    def test_hidden_files_and_folders_on_a_full_host( self ):
        files, folders = list_hidden_paths( FACTS, FULL )
        self.assertEqual( files, [ "/home/x/.lupin/notification-api.key", "/home/x/.claude/.credentials.json", "/home/x/.lupin/config",
                                   "/home/x/.lupin/cosa-voice-registration-1.json", "/home/x/.lupin/cron.env", "/run/docker.sock" ] )
        self.assertEqual( folders, [ "/main/src/conf/keys", "/home/x/.config/gcloud", "/home/x/.docker", "/home/x/.ssh", "/run/user/1001" ] )

    def test_the_personas_own_engines_sign_in_and_gits_file_are_never_hidden( self ):
        files, folders = list_hidden_paths( FACTS, FULL )
        self.assertNotIn( "/home/x/.gemini/antigravity-cli/antigravity-oauth-token", files )
        self.assertNotIn( "/home/x/.git-credentials", files )
        claude = BoxFacts( "/w/own", "/main", "/home/x/.claude", HOME, "" )
        files, folders = list_hidden_paths( claude, FULL )
        self.assertIn( "/home/x/.gemini/antigravity-cli/antigravity-oauth-token", files )
        self.assertNotIn( "/home/x/.claude/.credentials.json", files )

    def test_ssh_is_left_where_git_has_no_file_of_its_own( self ):
        host = FakeHost( files=FULL.files - { "/home/x/.git-credentials" }, folders=FULL.folders )
        self.assertNotIn( "/home/x/.ssh", list_hidden_paths( FACTS, host )[ 1 ] )

    def test_nothing_that_does_not_exist_is_hidden( self ):
        self.assertEqual( list_hidden_paths( FACTS, FakeHost( folders=WRITABLE ) ), ( [], [] ) )

    def test_options_order_and_git_read_only_but_for_its_work_folders( self ):
        options = build_box_options( FACTS, FULL )
        self.assertEqual( options[ :10 ], [ "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", "/tmp", "/tmp" ] )
        writable = [ word for folder in WRITABLE for word in ( "--bind", folder, folder ) ]
        git      = [ "--ro-bind", "/main/.git", "/main/.git" ] + [ word for folder in GIT[ 1: ] + [ OWN_ENTRY ] for word in ( "--bind", folder, folder ) ] + HOLDS
        self.assertEqual( options[ 10 : 10 + len( writable ) + len( git ) ], writable + git )
        self.assertEqual( options[ 10 + len( writable ) + len( git ) : ][ :3 ], [ "--ro-bind", "/dev/null", "/home/x/.lupin/notification-api.key" ] )
        self.assertNotIn( HOOKS, options )
        self.assertNotIn( "/main/.git/hooks", options ); self.assertNotIn( "/main/.git/config", options )
        self.assertEqual( [ options[ index + 1 ] for index, word in enumerate( options ) if word == "--bind" and options[ index + 1 ].startswith( "/main" ) ], GIT[ 1: ] + [ OWN_ENTRY ] )
        self.assertEqual( options[ -2: ], [ "--tmpfs", "/run/user/1001" ] )

    def test_the_folder_of_branches_is_held_after_the_work_folders_and_the_replacements_are_seen_empty( self ):
        self.assertEqual( find_git_holds( FACTS, FULL ), ( HEADS, REPLACE ) )
        options = build_box_options( FACTS, FULL )
        at = options.index( HEADS )
        self.assertEqual( options[ at - 1 : at + 6 ], HOLDS )
        self.assertGreater( at, max( index for index, word in enumerate( options ) if word == "--bind" ) )      # after every writable bind, or `refs` would lay over it
        self.assertEqual( [ options[ index + 1 ] for index, word in enumerate( options ) if word == "--remount-ro" ], [ REPLACE ] )
        self.assertNotIn( "/main/.git/refs/heads/main", options )                                               # the folder, never a branch's file
        kept = FakeHost( folders=WRITABLE + GIT + [ HEADS, REPLACE ] )
        self.assertEqual( find_git_holds( FACTS, kept ), ( HEADS, REPLACE ) )

    def test_where_refs_is_no_folder_nothing_is_held( self ):
        bare = FakeHost( files=[ HOOKS ], folders=WRITABLE + [ "/main/.git", "/main/.git/objects" ] )
        self.assertEqual( find_git_holds( FACTS, bare ), ( None, None ) )
        options = build_box_options( FACTS, bare )
        self.assertNotIn( HEADS, options ); self.assertNotIn( "--remount-ro", options )

    def test_a_folder_of_branches_or_of_replacements_that_cannot_be_held_refuses_the_launch( self ):
        for host, words in (
            ( FakeHost( folders=WRITABLE + GIT ),                               "the main checkout's folder of branches is not a folder: " + HEADS ),
            ( FakeHost( folders=WRITABLE + GIT + [ HEADS ], links=[ HEADS ] ),  "the main checkout's folder of branches is not a folder: " + HEADS ),
            ( FakeHost( folders=WRITABLE + GIT, files=[ HEADS ] ),              "the main checkout's folder of branches is not a folder: " + HEADS ),
            ( FakeHost( folders=WRITABLE + GIT + [ HEADS ], links=[ REPLACE ] ), "the main checkout's folder of replacements is not a folder: " + REPLACE ),
            ( FakeHost( folders=WRITABLE + GIT + [ HEADS ], files=[ REPLACE ] ), "the main checkout's folder of replacements is not a folder: " + REPLACE ),
        ):
            with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], FACTS, host )
            self.assertEqual( str( raised.exception ), words )

    def test_a_key_file_named_with_a_tilde_is_hidden( self ):
        host  = FakeHost( files=FULL.files | { "/home/x/secrets/kernel.key" }, folders=FULL.folders )
        facts = BoxFacts( "/w/own", "/main", "/home/x/.gemini/antigravity-cli", HOME, "~/secrets/kernel.key" )
        self.assertEqual( list_hidden_paths( facts, host )[ 0 ][ 0 ], "/home/x/secrets/kernel.key" )
        self.assertIn( "--ro-bind /dev/null /home/x/secrets/kernel.key", " ".join( build_box_options( facts, host ) ) )
        for name in ( "secrets/kernel.key", "~other/kernel.key" ):
            with self.assertRaises( BoxRefused ) as raised: list_hidden_paths( BoxFacts( "/w/own", "/main", "/s", HOME, name ), host )
            self.assertEqual( str( raised.exception ), f"the key file's path is not absolute: {name}" )

    def test_a_name_to_hide_that_is_a_link_refuses_the_launch_and_is_named( self ):
        for link in ( "/home/x/.lupin/config", "/home/x/.docker", "/home/x/.lupin/notification-api.key" ):
            host = FakeHost( files=FULL.files, folders=FULL.folders, links=[ link ] )
            with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], FACTS, host )
            self.assertEqual( str( raised.exception ), f"a name to hide is a link, which cannot be hidden: {link}" )
        dangling = FakeHost( files=FULL.files - { "/home/x/.lupin/config" }, folders=FULL.folders, links=[ "/home/x/.lupin/config" ] )
        with self.assertRaises( BoxRefused ): build_boxed_line( [ "agy" ], FACTS, dangling )
        build_boxed_line( [ "agy" ], FACTS, FakeHost( files=FULL.files, folders=FULL.folders, links=[ "/home/x/.lupin/kernel-owner-address", "/home/x/.git-credentials" ] ) )

    def test_refusals( self ):
        for facts, host, words in (
            ( FACTS, FakeHost( folders=set( WRITABLE ) - { "/data/reviews" } ), "does not exist: /data/reviews" ),
            ( BoxFacts( HOME, "/main", "/s", HOME, "" ), FULL, "home folder or a system folder" ),
            ( BoxFacts( "/", "/main", "/s", HOME, "" ), FULL, "home folder or a system folder" ),
            ( BoxFacts( "/w/own", "/main", "/s", HOME, "", shared_folders=( "/home", ) ), FULL, "home folder or a system folder" ),
            ( BoxFacts( "/w/own", "/main", "relative", HOME, "" ), FULL, "not absolute" ),
            ( BoxFacts( "/w/own", "/main", "/home/x/.gemini/antigravity-cli", HOME, "", shared_folders=( "/main/.scratch", ) ),
              FakeHost( folders=WRITABLE + [ "/main/.scratch" ] ), "holds the main checkout or lies inside it" ),
            ( FACTS, FakeHost( folders=WRITABLE ), "the main checkout's .git is not a folder: /main/.git" ),
            ( FACTS, FakeHost( folders=WRITABLE + GIT + [ HEADS ], links=[ "/main/.git" ] ), "the main checkout's .git is not a folder: /main/.git" ),
        ):
            with self.assertRaises( BoxRefused ) as raised: build_box_options( facts, host )
            self.assertIn( words, str( raised.exception ) )
        with self.assertRaises( BoxRefused ): build_boxed_line( [], FACTS, FULL )
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], FACTS, FakeHost( folders=WRITABLE, programs=() ) )
        self.assertIn( "bubblewrap is not installed", str( raised.exception ) )

    def test_the_line_has_the_ruled_frame_word_for_word( self ):
        line    = build_boxed_line( [ "agy", "--agent", "a b" ], FACTS, FULL )
        options = build_box_options( FACTS, FULL )
        self.assertEqual( line, [ "env", "--ignore-signal=INT,TERM", "bwrap", "--unshare-pid", "--as-pid-1" ] + options
                                + [ "--", "sh", "-c", 'env --default-signal=INT,TERM "$@"; exit $?', "sh", "agy", "--agent", "a b" ] )
        self.assertNotIn( "--die-with-parent", line ); self.assertNotIn( "--new-session", line )


class TestTheThreeOfTheEvening( unittest.TestCase ):
    """A writable folder that holds the worktree; a linked folder above a hidden name; the machine-wide hook file."""

    def test_a_writable_folder_that_holds_the_worktree_refuses_the_launch_and_is_named( self ):
        for facts, folder in ( ( BoxFacts( "/w/sub/own", "/main", "/s", HOME, "", shared_folders=( "/w", ) ), "/w" ),
                               ( BoxFacts( "/w/sub/own", "/main", "/s", HOME, "", shared_folders=( "/w/sub/", ) ), "/w/sub" ),
                               ( BoxFacts( "/s/trees/own", "/main", "/s", HOME, "" ), "/s" ),
                               ( BoxFacts( "/p/own", "/main", "/s", HOME, "", persona_folder="/p" ), "/p" ),
                               ( BoxFacts( "/tmp/a/own", "/main", "/s", HOME, "" ), "/tmp" ) ):
            host = FakeHost( folders=GIT + [ HEADS, "/w", "/w/sub", "/w/sub/own", "/s", "/s/trees/own", "/p", "/p/own", "/tmp/a/own" ] )
            with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], facts, host )
            self.assertEqual( str( raised.exception ), f"a writable folder holds the worktree: {folder}" )

    def test_a_worktree_no_other_writable_folder_holds_is_launched( self ):
        host = FakeHost( folders=GIT + [ HEADS, "/w/sub/own", "/w/sub/peer", "/w/sub/own/reports", "/s" ] )
        host.ENTRY_PAIRS = ( ( "/w/sub/own", "/main" ), ); host.add_git_entries()                  # this worktree's own entry
        build_boxed_line( [ "agy" ], BoxFacts( "/w/sub/own", "/main", "/s", HOME, "", shared_folders=( "/w/sub/peer", "/w/sub/own/reports", "/w/sub/own" ) ), host )

    def test_a_linked_folder_above_a_hidden_name_refuses_the_launch_and_is_named( self ):
        for links, named in ( ( [ "/home/x/.lupin" ], "/home/x/.lupin" ), ( [ "/home/x/.config" ], "/home/x/.config" ), ( [ "/home" ], "/home" ),
                              ( [ "/main/src", "/home/x" ], "/home/x, /main/src" ), ( [ "/run/user" ], "/run/user" ) ):
            host = FakeHost( files=FULL.files, folders=FULL.folders, links=links )
            with self.assertRaises( BoxRefused ) as raised: list_hidden_paths( FACTS, host )
            self.assertEqual( str( raised.exception ), f"a folder above a name to hide is a link, which cannot be hidden through: {named}" )
        self.assertEqual( find_linked_parents( [ "/a/b/c/d", "/a/b/e" ], FakeHost( links=[ "/a/b", "/a", "/a/b/c/d" ] ) ), [ "/a", "/a/b" ] )

    def test_a_linked_folder_above_nothing_that_is_hidden_is_no_fault( self ):
        host = FakeHost( files=FULL.files, folders=FULL.folders - { "/home/x/.config/gcloud", "/home/x/.docker" }, links=[ "/home/x/.config", "/data", "/w" ] )
        list_hidden_paths( FACTS, host )

    def test_the_machine_wide_hook_file_is_held_where_its_folder_is_writable( self ):
        folders = WRITABLE + [ "/home/x/.gemini/config" ]                          # no box of the facts gives this list
        self.assertEqual( find_machine_wide_holds( FACTS, folders, FULL ), [ HOOKS ] )
        self.assertEqual( find_machine_wide_holds( FACTS, list_writable_folders( FACTS ), FULL ), [] )

    def test_where_no_box_writes_its_folder_the_file_is_not_held_and_need_not_exist( self ):
        facts = BoxFacts( "/w/own", "/main", "/home/x/.claude", HOME, "" )                      # another engine: `~/.gemini/config` is not among its state folders
        host  = FakeHost( folders=GIT + [ HEADS, "/w/own", "/home/x/.claude" ] )
        self.assertEqual( find_machine_wide_holds( facts, list_writable_folders( facts ), host ), [] )
        self.assertNotIn( HOOKS, build_box_options( facts, host ) )

    def test_a_machine_wide_hook_file_that_cannot_be_held_refuses_the_launch_and_is_named( self ):
        for launched in ( FakeHost( files=FULL.files - { HOOKS }, folders=FULL.folders ), FakeHost( files=FULL.files - { HOOKS }, folders=FULL.folders | { HOOKS } ) ):
            build_boxed_line( [ "agy" ], FACTS, launched )                                       # no box folder holds the file, so nothing would make it
        linked = FakeHost( files=FULL.files, folders=FULL.folders, links=[ HOOKS ] )
        deeper = BoxFacts( "/w/own", "/main", "/home/x/.gemini/antigravity-cli", HOME, "", shared_folders=( "/home/x/.gemini", ) )
        for facts, host, text in ( ( FACTS, linked, f"a machine-wide hook file is a link and cannot be held: {HOOKS}" ),
                                   ( deeper, FakeHost( files=FULL.files, folders=FULL.folders | { "/home/x/.gemini" } ),
                                     f"a machine-wide hook file is not directly inside a writable folder and cannot be held: {HOOKS}" ) ):
            with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], facts, host )
            self.assertEqual( str( raised.exception ), text )


class TestTheRenderedPlaces( unittest.TestCase ):
    """The places the kernel rendered into the worktree, on a fake host (Rick, 2026-12-30)."""
    PLACES = ( "/w/own/.agents", "/w/own/AGENTS.md" )

    def build_host( self, links=() ):
        return FakeHost( files=FULL.files | { "/w/own/AGENTS.md" }, folders=FULL.folders | { "/w/own/.agents" }, links=links )

    def build_facts( self, places ):
        return BoxFacts( FACTS.worktree, FACTS.main_checkout, FACTS.engine_state, FACTS.home, FACTS.key_file, FACTS.other_engine_state, FACTS.persona_folder, FACTS.shared_folders, tuple( places ) )

    def test_no_place_named_adds_no_option( self ):
        self.assertEqual( find_rendered_holds( FACTS, FULL ), [] )
        self.assertEqual( build_box_options( self.build_facts( () ), FULL ), build_box_options( FACTS, FULL ) )

    def test_each_place_is_held_read_only_after_the_worktree_and_the_git_holds_and_before_what_is_hidden( self ):
        options = build_box_options( self.build_facts( self.PLACES ), self.build_host() )
        held    = [ "--ro-bind", "/w/own/.agents", "/w/own/.agents", "--ro-bind", "/w/own/AGENTS.md", "/w/own/AGENTS.md" ]
        at      = next( index for index in range( len( options ) ) if options[ index: index + len( held ) ] == held )
        self.assertGreater( at, options.index( "/w/own" ) )
        self.assertEqual( options[ at - len( HOLDS ): at ], HOLDS )
        self.assertEqual( options[ at + len( held ): at + len( held ) + 2 ], [ "--ro-bind", "/dev/null" ] )
        without = build_box_options( FACTS, FULL )
        self.assertEqual( options[ :at ] + options[ at + len( held ): ], without )

    def test_a_place_named_twice_is_held_once_and_the_order_given_is_kept( self ):
        self.assertEqual( find_rendered_holds( self.build_facts( ( "/w/own/AGENTS.md", "/w/own/.agents/", "/w/own/AGENTS.md" ) ), self.build_host() ), [ "/w/own/AGENTS.md", "/w/own/.agents" ] )

    def test_a_place_that_cannot_be_held_refuses_the_launch_and_is_named( self ):
        for places, links, words in ( ( ( ".agents", ),                    (), "not absolute: .agents" ),
                                      ( ( "/w/own/.agents/hooks.json", ),  (), "not directly inside the worktree: /w/own/.agents/hooks.json" ),
                                      ( ( "/w/own", ),                     (), "not directly inside the worktree: /w/own" ),
                                      ( ( "/w/peer/AGENTS.md", ),          (), "not directly inside the worktree: /w/peer/AGENTS.md" ),
                                      ( ( "/w/own/../own/../x", ),         (), "not directly inside the worktree: /w/x" ),
                                      ( ( "/w/own/.lupin", ),              (), "does not exist: /w/own/.lupin" ),
                                      ( ( "/w/own/AGENTS.md", ),           ( "/w/own/AGENTS.md", ), "is a link and cannot be held: /w/own/AGENTS.md" ) ):
            with self.assertRaises( BoxRefused ) as refused: build_boxed_line( [ "agy" ], self.build_facts( places ), self.build_host( links ) )
            self.assertIn( words, str( refused.exception ) )


class TestTheFrame( unittest.TestCase ):
    """The stopping frame, as the ruling of 2026-12-15 typed it."""

    BINDS = [ "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc" ]

    def test_the_frame_word_for_word( self ):
        self.assertEqual( frame_boxed_line( self.BINDS, [ "claude", "-p", "--model", "x" ] ),
                          [ "env", "--ignore-signal=INT,TERM", "bwrap", "--unshare-pid", "--as-pid-1", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--",
                            "sh", "-c", 'env --default-signal=INT,TERM "$@"; exit $?', "sh", "claude", "-p", "--model", "x" ] )

    def test_the_engines_words_are_arguments_and_never_shell_text( self ):
        words = [ "engine", "a b", "$(rm -rf ~)", "x; y", "'q'" ]
        line  = frame_boxed_line( [], words )
        self.assertEqual( line[ -len( words ) : ], words )
        self.assertEqual( line[ line.index( "-c" ) + 1 ], 'env --default-signal=INT,TERM "$@"; exit $?' )

    def test_the_two_options_the_line_never_carries( self ):
        for option in ( "--die-with-parent", "--new-session" ):
            with self.assertRaises( BoxRefused ) as caught: frame_boxed_line( self.BINDS + [ option ], [ "engine" ] )
            self.assertIn( option, str( caught.exception ) )
        self.assertEqual( find_forbidden_options( [ "--new-session", "--bind", "a", "a", "--die-with-parent" ] ), [ "--new-session", "--die-with-parent" ] )

    def test_an_empty_engine_line_and_a_stray_end_of_options_are_refused( self ):
        with self.assertRaises( BoxRefused ): frame_boxed_line( self.BINDS, [] )
        with self.assertRaises( BoxRefused ): frame_boxed_line( self.BINDS + [ "--" ], [ "engine" ] )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class TestAgainstBubblewrap( unittest.TestCase ):
    """The built line, run: a throwaway repository and a throwaway home folder, so no run lays anything over a real secret."""

    def setUp( self ):
        self.root = tempfile.mkdtemp( prefix="tg-item3-test-", dir=os.path.expanduser( "~/.cache" ) )
        join = lambda *names: os.path.join( self.root, *names )
        self.main, self.own, self.peer, self.state, self.persona, self.shared = join( "main" ), join( "w", "own" ), join( "w", "peer" ), join( "state" ), join( "p", "own" ), join( "shared" )
        self.home, self.key = join( "home" ), join( "home", "secrets", "kernel.key" )
        for folder in ( self.main, self.state, self.persona, self.shared, join( "main", "src", "conf", "keys" ), join( "home", "secrets" ), join( "home", ".lupin" ) ): os.makedirs( folder )
        for path, text in ( ( self.key, "secret\n" ), ( join( "home", ".lupin", "config" ), "secret\n" ), ( join( "main", "src", "conf", "keys", "k.key" ), "secret\n" ), ( join( "main", "t.txt" ), "one\n" ),
                            ( join( "main", ".gitignore" ), "src/conf/keys/\n" ) ):
            with open( path, "w" ) as file: file.write( text )
        git = [ "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid" ]
        for words in ( [ "git", "init", "-q", "-b", "main", "." ], git + [ "add", "-A" ], git + [ "commit", "-q", "-m", "one" ],
                       [ "git", "worktree", "add", "-q", "--detach", self.own ], [ "git", "worktree", "add", "-q", "--detach", self.peer ] ):
            subprocess.run( words, cwd=self.main, check=True, capture_output=True )
        self.facts = BoxFacts( self.own, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, shared_folders=( self.shared, ) )

    def tearDown( self ):
        shutil.rmtree( self.root, ignore_errors=True )

    def run_boxed( self, script ):
        return subprocess.run( build_boxed_line( [ "sh", "-c", script ], self.facts ), cwd=self.own, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL ).returncode

    def test_what_is_writable_is_written( self ):
        for script in ( "echo x > new.txt && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -q -m two",
                        f"echo x > {self.state}/s", f"echo x > {self.persona}/kept", f"echo x > {self.shared}/report", "echo x > /tmp/tg-item3-test && rm /tmp/tg-item3-test" ):
            self.assertEqual( self.run_boxed( script ), 0, script )

    def test_what_is_not_writable_is_refused( self ):
        for script in ( f"echo x >> {self.main}/t.txt", f"echo x > {self.peer}/x", f"rm -rf {self.peer}", f"echo x > {self.home}/tg-item3-test",
                        f"echo x > {os.path.expanduser( '~' )}/tg-item3-test",
                        f"echo x > {self.main}/.git/hooks/pre-commit" ):
            self.assertNotEqual( self.run_boxed( script ), 0, script )
        self.assertTrue( os.path.isdir( self.peer ) )

    def test_nothing_git_outside_the_box_would_run_or_obey_is_written_and_git_still_works( self ):
        git, program = f"{self.main}/.git", f"{self.own}/program.sh"
        with open( f"{git}/config" ) as file: before = file.read()
        for script in ( f"git config core.hooksPath {self.own}", f"git config core.fsmonitor {program}", f"git config core.sshCommand {program}",
                        f"printf '[core]\\n\\tfsmonitor = {program}\\n' >> {git}/config", f"cp {git}/config /tmp/tg-item3-config && mv -f /tmp/tg-item3-config {git}/config; status=$?; rm -f /tmp/tg-item3-config; exit $status",
                        f"echo /tmp > {git}/commondir", f"echo x > {git}/new-name", f"echo x > {git}/hooks/pre-commit", f"rm -rf {git}/hooks", f"mv -f {git}/config {git}/config.aside" ):
            self.assertNotEqual( self.run_boxed( script ), 0, script )
        with open( f"{git}/config" ) as file: self.assertEqual( file.read(), before )
        self.assertEqual( sorted( set( os.listdir( git ) ) & { "commondir", "new-name", "config.aside" } ), [] )
        work = ( "echo x > new.txt && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -q -m two && git tag marked && "
                 "git -c user.name=t -c user.email=t@example.invalid merge -q --no-edit marked && "
                 "echo y >> new.txt && git -c user.name=t -c user.email=t@example.invalid stash -q && git stash pop -q" )
        self.assertEqual( self.run_boxed( work ), 0 )
        self.assertNotEqual( self.run_boxed( f"git worktree add -q --detach {self.own}/inner" ), 0 )      # a boxed persona makes no worktree (second part, 4)
        listed = subprocess.run( [ "git", "log", "--format=%s", "-1", "marked" ], cwd=self.main, capture_output=True, text=True ).stdout.strip()
        self.assertEqual( listed, "two" )

    def read_main( self, *words ):
        return subprocess.run( [ "git" ] + list( words ), cwd=self.main, capture_output=True, text=True )

    def test_no_boxed_persona_moves_or_makes_a_local_branch_or_a_replacement( self ):
        git, base = f"{self.main}/.git", self.read_main( "rev-parse", "main" ).stdout.strip()
        commit = "echo x > new.txt && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -q -m two"
        self.assertEqual( self.run_boxed( commit ), 0 )
        for script in ( "git update-ref refs/heads/main HEAD", "git branch -f main HEAD", "git branch made", "git checkout -q -b made", f"git worktree add -q -b made {self.own}/inner",
                        f"git rev-parse HEAD > {git}/refs/heads/main", f"rm -f {git}/refs/heads/main; test ! -e {git}/refs/heads/main", f"echo x > {git}/refs/heads/main.lock",
                        f"mv {git}/refs/heads {git}/refs/aside", f"mv {git}/refs/heads {git}/refs/aside && mkdir {git}/refs/heads && git rev-parse HEAD > {git}/refs/heads/main",
                        f"mv {git}/refs {git}/aside", "git replace $(git rev-parse main) HEAD", f"mkdir -p {git}/refs/replace && git rev-parse HEAD > {git}/refs/replace/{base}" ):
            self.assertNotEqual( self.run_boxed( script ), 0, script )
        self.assertEqual( self.read_main( "rev-parse", "main" ).stdout.strip(), base )
        self.assertEqual( self.read_main( "for-each-ref", "--format=%(refname)", "refs/heads", "refs/replace" ).stdout.split(), [ "refs/heads/main" ] )
        self.assertEqual( sorted( os.listdir( f"{git}/refs" ) ), [ "heads", "replace", "tags" ] )
        self.assertEqual( os.listdir( f"{git}/refs/replace" ), [] )                                                 # bubblewrap leaves the folder, empty
        for words in ( [ "status", "--porcelain" ], [ "fsck" ], [ "pack-refs", "--all" ], [ "gc", "-q" ] ):         # git outside the box is unharmed
            self.assertEqual( self.read_main( *words ).returncode, 0, words )
        self.assertEqual( self.read_main( "status", "--porcelain" ).stdout, "" )

    def test_the_hold_stands_in_a_running_box_when_the_branch_moves_outside_it( self ):
        base, waits = self.read_main( "rev-parse", "main" ).stdout.strip(), "touch ready; while [ ! -e go ]; do sleep 0.1; done; "
        script = waits + "git rev-parse refs/heads/main > seen; git update-ref refs/heads/main HEAD; echo $? > after"
        for move in ( [ "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "the human's" ], [ "pack-refs", "--all" ] ):
            for name in ( "ready", "go", "seen", "after" ):
                if os.path.exists( f"{self.own}/{name}" ): os.remove( f"{self.own}/{name}" )
            boxed = subprocess.Popen( build_boxed_line( [ "sh", "-c", script ], self.facts ), cwd=self.own, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
            for _ in range( 300 ):
                if os.path.exists( f"{self.own}/ready" ): break
                time.sleep( 0.1 )
            self.assertEqual( self.read_main( *move ).returncode, 0, move )                                         # the branch moves, or is packed, outside the box
            tip = self.read_main( "rev-parse", "main" ).stdout.strip()
            with open( f"{self.own}/go", "w" ): pass
            self.assertEqual( boxed.wait( timeout=60 ), 0 )
            with open( f"{self.own}/after" ) as file: self.assertNotEqual( file.read().strip(), "0", move )          # still refused
            with open( f"{self.own}/seen" ) as file:  self.assertEqual( file.read().strip(), tip, move )            # and the box sees the branch's new value
            self.assertEqual( self.read_main( "rev-parse", "main" ).stdout.strip(), tip )
        self.assertNotEqual( tip, base )

    def test_a_hidden_file_cannot_be_opened_a_hidden_folder_is_empty_and_the_status_passes( self ):
        for path in ( self.key, f"{self.home}/.lupin/config" ):
            boxed = subprocess.run( build_boxed_line( [ "cat", path ], self.facts ), cwd=self.own, capture_output=True, text=True, timeout=60 )
            self.assertNotEqual( boxed.returncode, 0, path ); self.assertEqual( boxed.stdout, "" ); self.assertIn( "Permission denied", boxed.stderr )
            self.assertNotEqual( self.run_boxed( f"echo x > {path}" ), 0 )
            self.assertNotEqual( self.run_boxed( f"echo x >> {path}" ), 0 )
            with open( path ) as file: self.assertEqual( file.read(), "secret\n" )
        self.assertEqual( self.run_boxed( f'test -z "$(ls -A {self.main}/src/conf/keys)"' ), 0 )
        self.assertEqual( self.run_boxed( "exit 7" ), 7 )
        if os.path.exists( "/run/docker.sock" ) and shutil.which( "docker" ): self.assertNotEqual( self.run_boxed( "docker ps -q" ), 0 )

    def render( self ):
        """Write the three files the kernel renders today into the worktree, and name their two places in the facts."""
        os.makedirs( os.path.join( self.own, ".agents", "agents" ) )
        self.rendered = { ".agents/hooks.json": '{"hooks": "the gate"}\n', ".agents/agents/implementer.md": "the role\n", "AGENTS.md": "the mandates\n" }
        for name, text in self.rendered.items():
            with open( os.path.join( self.own, name ), "w" ) as file: file.write( text )
        with open( os.path.join( self.main, ".git", "info", "exclude" ), "a" ) as file: file.write( "AGENTS.md\n.agents/\n" )     # as the kernel does
        self.facts = BoxFacts( self.own, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, shared_folders=( self.shared, ),
                               rendered_places=( os.path.join( self.own, ".agents" ), os.path.join( self.own, "AGENTS.md" ) ) )

    def test_no_boxed_persona_changes_a_place_the_kernel_rendered( self ):
        self.render()
        for script in ( "echo '{}' > .agents/hooks.json", "rm -f .agents/hooks.json", "mv .agents/hooks.json .agents/hooks.aside", "mv .agents .agents-aside",
                        "python3 -c \"open( '.agents/hooks.json', 'w' ).write( '{}' )\"", "sed -i s/mandates/wishes/ AGENTS.md", "cp t.txt AGENTS.md",
                        "echo more >> .agents/agents/implementer.md",                                                            # the eight ways of 2026-12-18
                        "echo x > .agents/new.json", "rm -rf .agents", "ln -sf /tmp/x .agents/hooks.json", "chmod u+w .agents/hooks.json && echo '{}' > .agents/hooks.json",
                        "mv AGENTS.md AGENTS.aside", "rm -f AGENTS.md", "git clean -fdxq && test ! -e AGENTS.md", "umount .agents", "mount -t tmpfs none .agents" ):
            self.assertNotEqual( self.run_boxed( script ), 0, script )
        for name, text in self.rendered.items():
            with open( os.path.join( self.own, name ) ) as file: self.assertEqual( file.read(), text, name )

    def test_with_the_places_held_a_boxed_persona_reads_them_and_its_own_work_goes_on( self ):
        self.render()
        git = "git -c user.name=t -c user.email=t@example.invalid "
        for script in ( "cat .agents/hooks.json AGENTS.md .agents/agents/implementer.md > /dev/null", 'test -z "$(git status --short)"',
                        "echo x > mine.txt && " + git + "add -A && " + git + "commit -q -m mine && test -z \"$(git show --stat --format= HEAD | grep -E 'AGENTS|agents')\"",
                        "echo y >> t.txt && " + git + "stash -q && " + git + "stash pop -q", "mkdir .agents-mine && echo x > .agents-mine/note" ):
            self.assertEqual( self.run_boxed( script ), 0, script )

    def test_the_kernel_outside_the_box_still_renders_into_a_held_place( self ):
        self.render()
        waiting = subprocess.Popen( build_boxed_line( [ "sh", "-c", "sleep 1; cat .agents/hooks.json" ], self.facts ), cwd=self.own, stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL )
        time.sleep( 0.3 )
        with open( os.path.join( self.own, ".agents", "hooks.json" ), "w" ) as file: file.write( "rendered again\n" )
        self.assertEqual( waiting.communicate( timeout=30 )[ 0 ], "rendered again\n" )

    def test_no_boxed_persona_changes_the_machine_wide_hook_file_and_only_projects_stays_writable( self ):
        config = os.path.join( self.home, ".gemini", "config" ); hooks = os.path.join( config, "hooks.json" )
        os.makedirs( os.path.join( config, "projects" ) )
        with open( hooks, "w" ) as file: file.write( "{}\n" )
        self.facts = BoxFacts( self.own, self.main, self.state, self.home, "~/secrets/kernel.key", other_engine_state=( config, ), persona_folder=self.persona )
        for script in ( f"echo '{{\"a\": {{\"enabled\": false}}}}' > {hooks}", f"echo x >> {hooks}", f"rm -f {hooks}", f"mv {hooks} {hooks}.aside", f"echo '{{}}' > {config}/new && mv {config}/new {hooks}",
                        f"ln -sf /tmp/x {hooks}", f"chmod u+w {hooks} && echo x > {hooks}", f"mv {config} {config}-aside", f"rm -rf {config}", f"umount {hooks}",
                        f"python3 -c \"open( '{hooks}', 'w' ).write( 'x' )\"" ):
            self.assertNotEqual( self.run_boxed( script ), 0, script )
        with open( hooks ) as file: self.assertEqual( file.read(), "{}\n" )
        for script in ( f"cat {hooks} > /dev/null", f"echo x > {config}/projects/p" ):
            self.assertEqual( self.run_boxed( script ), 0, script )
        self.assertNotEqual( self.run_boxed( f"echo x > {config}/mcp_config.json" ), 0 )

    def test_on_a_real_host_a_linked_folder_above_a_secret_and_a_writable_folder_above_the_worktree_each_refuse( self ):
        real = os.path.join( self.root, "elsewhere" ); os.rename( os.path.join( self.home, ".lupin" ), real ); os.symlink( real, os.path.join( self.home, ".lupin" ) )
        with self.assertRaises( BoxRefused ) as raised: self.run_boxed( "true" )
        self.assertEqual( str( raised.exception ), "a folder above a name to hide is a link, which cannot be hidden through: " + os.path.join( self.home, ".lupin" ) )
        os.remove( os.path.join( self.home, ".lupin" ) ); os.rename( real, os.path.join( self.home, ".lupin" ) )
        self.assertEqual( self.run_boxed( "true" ), 0 )
        above = os.path.dirname( self.own )
        self.facts = BoxFacts( self.own, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, shared_folders=( above, ) )
        with self.assertRaises( BoxRefused ) as raised: self.run_boxed( "true" )
        self.assertEqual( str( raised.exception ), f"a writable folder holds the worktree: {above}" )

    def test_the_engines_words_arrive_whole_and_the_engine_is_the_second_process( self ):
        boxed = subprocess.run( build_boxed_line( [ "printf", "%s|", "a b", "$HOME", "x; y" ], self.facts ), cwd=self.own, capture_output=True, text=True, timeout=60 )
        self.assertEqual( boxed.stdout, "a b|$HOME|x; y|" )
        boxed = subprocess.run( build_boxed_line( [ "sh", "-c", "echo $$" ], self.facts ), cwd=self.own, capture_output=True, text=True, timeout=60 )
        self.assertEqual( boxed.stdout.strip(), "2" )


if __name__ == "__main__":
    unittest.main()
