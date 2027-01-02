"""
A boxed persona writes only its own entry in the main checkout's `.git/worktrees` (second part, 4).

The entry is named in the worktree's `.git` file, which the persona can write. It is believed only where it lies directly inside
this checkout's `.git/worktrees`, is a folder and no link, and its own `gitdir` file names this worktree's `.git` file back.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from uhw_trust_gate.box_line import TEXT_LIMIT, Host, build_box_options, build_boxed_line, find_own_git_entry, list_git_work_folders
from uhw_trust_gate.contract import BoxFacts, BoxRefused, normalize_path
from uhw_trust_gate.tests import test_box_line
from uhw_trust_gate.tests.test_box_line import FakeHost

MAIN, OWN, PEER = "/srv/main", "/w/own", "/w/peer"
ENTRIES         = MAIN + "/.git/worktrees"
OWN_ENTRY       = ENTRIES + "/own"
PEER_ENTRY      = ENTRIES + "/peer"
FACTS           = BoxFacts( OWN, MAIN, "/data/engine", "/home/x", "" )
FOLDERS         = [ OWN, PEER, "/data/engine", MAIN + "/.git", MAIN + "/.git/objects", MAIN + "/.git/refs", MAIN + "/.git/refs/heads", MAIN + "/.git/logs", ENTRIES, OWN_ENTRY, PEER_ENTRY ]
FILES           = [ OWN + "/.git", PEER + "/.git", OWN_ENTRY + "/gitdir", PEER_ENTRY + "/gitdir" ]
TEXTS           = { OWN + "/.git": f"gitdir: {OWN_ENTRY}\n", PEER + "/.git": f"gitdir: {PEER_ENTRY}\n", OWN_ENTRY + "/gitdir": OWN + "/.git\n", PEER_ENTRY + "/gitdir": PEER + "/.git\n" }


def build_host( folders=(), files=(), links=(), without=(), **texts ):
    """
    Return a fake host with a main checkout holding two worktrees' entries, and what the case changes.

    Requires:
        - folders, files, links and without are collections of absolute paths; texts maps a path to its new text

    Ensures:
        - a fake host; a path in `without` is neither a file nor a folder of it
    """
    held = { **TEXTS, **{ path: text for path, text in texts.items() } }
    return FakeHost( files=( set( FILES ) | set( files ) ) - set( without ), folders=( set( FOLDERS ) | set( folders ) ) - set( without ), links=links, texts=held, entry=False )


class OwnEntryTest( unittest.TestCase ):

    def assert_entry_refused( self, facts, host ):
        """
        Assert that the launch is refused, letter for letter, with the worktree as `normalize_path` gives it.

        Ensures:
            - returns when `build_box_options` and `build_boxed_line` both raise `BoxRefused` with that text
        """
        text = f"the worktree's git entry cannot be confirmed: {normalize_path( facts.worktree )}"
        for build in ( lambda: build_box_options( facts, host ), lambda: build_boxed_line( [ "agy" ], facts, host ) ):
            with self.assertRaises( BoxRefused ) as raised: build()
            self.assertEqual( str( raised.exception ), text )

    def test_the_entry_the_worktrees_git_file_names_is_found_and_bound_and_no_other( self ):
        host = build_host()
        self.assertEqual( find_own_git_entry( FACTS, host ), OWN_ENTRY )
        self.assertEqual( list_git_work_folders( FACTS, OWN_ENTRY, host ), [ MAIN + "/.git/objects", MAIN + "/.git/refs", MAIN + "/.git/logs", OWN_ENTRY ] )
        options = build_box_options( FACTS, host )
        binds   = [ options[ index + 1 ] for index, word in enumerate( options ) if word == "--bind" ]
        self.assertIn( OWN_ENTRY, binds )
        for folder in ( ENTRIES, PEER_ENTRY ): self.assertNotIn( folder, binds )
        self.assertLess( options.index( MAIN + "/.git" ), options.index( OWN_ENTRY ) )         # after `.git`, which is read-only: the later option wins

    def test_the_path_is_read_as_the_host_reads_it( self ):
        for spelling in ( OWN_ENTRY + "/", "/" + OWN_ENTRY, ENTRIES + "/x/../own" ):
            with self.subTest( spelling=spelling ): self.assertEqual( find_own_git_entry( FACTS, build_host( **{ OWN + "/.git": f"gitdir: {spelling}\n" } ) ), OWN_ENTRY )

    def test_the_back_file_is_read_as_the_host_reads_it_too( self ):
        for spelling in ( "/" + OWN + "/.git", OWN + "/./.git", OWN + "/x/../.git" ):
            with self.subTest( spelling=spelling ): self.assertEqual( find_own_git_entry( FACTS, build_host( **{ OWN_ENTRY + "/gitdir": spelling + "\n" } ) ), OWN_ENTRY )

    def test_a_persona_cannot_name_another_worktrees_entry( self ):
        """
        Assert that a `.git` file naming a peer's entry gives nothing, whatever the peer's entry says.

        Ensures:
            - returns when no entry is found, and the launch is refused, so that `worktrees` is bound nowhere
        """
        host    = build_host( **{ OWN + "/.git": f"gitdir: {PEER_ENTRY}\n" } )
        self.assertIsNone( find_own_git_entry( FACTS, host ) )
        self.assert_entry_refused( FACTS, host )

    def test_an_entry_that_names_another_worktree_back_is_not_believed( self ):
        for back in ( PEER + "/.git\n", OWN + "/.git.other\n", OWN + "\n", OWN + "/sub/.git\n", "\n", "", OWN + "/.git\n" + OWN + "/.git\n", "relative/.git\n" ):
            with self.subTest( back=back ): self.assertIsNone( find_own_git_entry( FACTS, build_host( **{ OWN_ENTRY + "/gitdir": back } ) ) )

    def test_an_entry_not_directly_inside_the_worktrees_folder_is_not_believed( self ):
        for place in ( ENTRIES, ENTRIES + "/own/deeper", MAIN + "/.git", MAIN + "/.git/refs/own", "/other/.git/worktrees/own", ENTRIES + "/../refs", ENTRIES + "own", "/w/own/.git/worktrees/own" ):
            with self.subTest( place=place ):
                host = build_host( folders=( os.path.normpath( place ), ), files=( place + "/gitdir", ), **{ OWN + "/.git": f"gitdir: {place}\n", place + "/gitdir": OWN + "/.git\n" } )
                self.assertIsNone( find_own_git_entry( FACTS, host ) )

    def test_an_entry_that_is_a_link_or_no_folder_or_has_a_gitdir_that_is_a_link_is_not_believed( self ):
        for host in ( build_host( links=( OWN_ENTRY, ) ), build_host( without=( OWN_ENTRY, ) ), build_host( links=( OWN_ENTRY + "/gitdir", ) ), build_host( without=( OWN_ENTRY + "/gitdir", ) ),
                      build_host( links=( ENTRIES, ) ), build_host( without=( ENTRIES, OWN_ENTRY ) ) ):
            self.assertIsNone( find_own_git_entry( FACTS, host ) )

    def test_a_git_file_that_is_missing_a_link_a_folder_or_not_in_the_form_is_not_believed( self ):
        self.assertIsNone( find_own_git_entry( FACTS, build_host( without=( OWN + "/.git", ) ) ) )
        self.assertIsNone( find_own_git_entry( FACTS, build_host( links=( OWN + "/.git", ) ) ) )
        self.assertIsNone( find_own_git_entry( FACTS, build_host( without=( OWN + "/.git", ), folders=( OWN + "/.git", ) ) ) )
        for text in ( "", f"gitdir:{OWN_ENTRY}\n", f"GITDIR: {OWN_ENTRY}\n", OWN_ENTRY + "\n", f"gitdir: {OWN_ENTRY}\nmore\n", "gitdir: own\n", "gitdir: ../own\n" ):
            with self.subTest( text=text ): self.assertIsNone( find_own_git_entry( FACTS, build_host( **{ OWN + "/.git": text } ) ) )

    def test_each_file_is_read_once_so_the_entry_confirmed_is_the_entry_bound( self ):
        """
        Assert that a git file changed after it was read changes nothing of the launch.

        Ensures:
            - returns when each of the two files is read once, and the entry bound is the one the first reading named
        """
        class Changing( FakeHost ):
            reads = []
            def read_text( self, path ):
                text = super().read_text( path )
                self.reads.append( path )
                self.texts[ OWN + "/.git" ] = f"gitdir: {OWN_ENTRY}1\n"                    # a second entry that names this worktree back
                return text
        second  = { OWN_ENTRY + "1/gitdir": OWN + "/.git\n" }
        host    = Changing( files=FILES + list( second ), folders=FOLDERS + [ OWN_ENTRY + "1" ], texts={ **TEXTS, **second }, entry=False )
        options = build_box_options( FACTS, host )
        self.assertEqual( host.reads, [ OWN + "/.git", OWN_ENTRY + "/gitdir" ] )
        self.assertIn( OWN_ENTRY, options )
        self.assertNotIn( OWN_ENTRY + "1", options )

    def test_a_file_the_host_cannot_read_is_not_believed( self ):
        class Unreadable( FakeHost ):
            def read_text( self, path ): raise OSError( "closed" )
        host = build_host()
        self.assertIsNone( find_own_git_entry( FACTS, Unreadable( files=host.files, folders=host.folders ) ) )

    def test_the_main_checkout_itself_gets_no_entry_and_is_refused( self ):
        facts   = BoxFacts( MAIN, MAIN, "/data/engine", "/home/x", "" )
        host    = build_host( folders=( MAIN, ), files=( MAIN + "/.git", ), **{ MAIN + "/.git": f"gitdir: {OWN_ENTRY}\n", OWN_ENTRY + "/gitdir": MAIN + "/.git\n" } )   # a `.git` file of the main checkout that names a believable entry
        self.assertIsNone( find_own_git_entry( facts, host ) )
        self.assert_entry_refused( facts, host )
        self.assert_entry_refused( BoxFacts( MAIN + "//", MAIN, "/data/engine", "/home/x", "" ), host )      # the text names the worktree as `normalize_path` gives it

    def test_no_worktrees_folder_gives_no_entry_and_is_refused( self ):
        host = build_host( without=( ENTRIES, OWN_ENTRY, PEER_ENTRY ) )
        self.assertIsNone( find_own_git_entry( FACTS, host ) )
        self.assert_entry_refused( FACTS, host )

    def test_every_git_file_that_is_not_believed_is_refused( self ):
        for host in ( build_host( links=( OWN_ENTRY, ) ), build_host( without=( OWN_ENTRY + "/gitdir", ) ), build_host( links=( OWN + "/.git", ) ), build_host( without=( OWN + "/.git", ) ),
                      build_host( **{ OWN + "/.git": "" } ), build_host( **{ OWN_ENTRY + "/gitdir": PEER + "/.git\n" } ) ):
            self.assert_entry_refused( FACTS, host )

    def test_the_refusal_comes_after_every_other_one_of_the_writable_list( self ):
        host = build_host( without=( OWN + "/.git", ), links=( MAIN + "/.git/objects", ) )
        with self.assertRaises( BoxRefused ) as raised: build_box_options( FACTS, host )
        self.assertEqual( str( raised.exception ), f"a work folder of the main checkout's .git is a link: {MAIN}/.git/objects" )

    def test_a_linked_worktrees_folder_is_still_refused_with_the_old_text( self ):
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], FACTS, build_host( links=( ENTRIES, ) ) )
        self.assertEqual( str( raised.exception ), f"a work folder of the main checkout's .git is a link: {ENTRIES}" )

    def test_the_host_reads_a_text_and_refuses_what_is_not_text( self ):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join( folder, "text" )
            with open( path, "w", encoding="utf-8" ) as file: file.write( "gitdir: /é\n" )
            self.assertEqual( Host().read_text( path ), "gitdir: /é\n" )
        with self.assertRaises( OSError ): Host().read_text( "/nonexistent-tg-file" )
        with self.assertRaises( OSError ): Host().read_text( "/bin/sh" )
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join( folder, "bytes" )
            with open( path, "wb" ) as file: file.write( b"\xff\xfe" )                       # short, and not text
            with self.assertRaises( OSError ): Host().read_text( path )

    def test_the_host_reads_no_more_than_the_limit_of_a_file( self ):
        """
        Assert that a file a persona made huge is not read whole at the next launch.

        Ensures:
            - returns when a file of the limit is read, one byte more is refused, and no read asks for more than that
        """
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join( folder, "text" )
            with open( path, "wb" ) as file: file.write( b"a" * TEXT_LIMIT )
            self.assertEqual( len( Host().read_text( path ) ), TEXT_LIMIT )
            with open( path, "ab" ) as file: file.write( b"a" )
            with self.assertRaises( OSError ): Host().read_text( path )
            os.truncate( path, 1 << 20 )                                                    # small on purpose: a broken limit must fail here, not fill the machine's memory
            with self.assertRaisesRegex( OSError, "longer than" ): Host().read_text( path )
        opened = mock.mock_open( read_data=b"a" )
        with mock.patch( "builtins.open", opened ): Host().read_text( "/any" )
        opened().read.assert_called_once_with( TEXT_LIMIT + 1 )

    def test_a_git_file_or_a_back_file_that_is_too_long_is_not_believed( self ):
        """
        Assert on real files that a name that is right but too long gives no entry.

        Ensures:
            - returns when the entry is found with short files, and not once either file is longer than the limit
        """
        with tempfile.TemporaryDirectory( dir=os.path.expanduser( "~/.cache" ) ) as base:
            base                  = os.path.realpath( base )
            main, own             = os.path.join( base, "main" ), os.path.join( base, "own" )
            entry                 = os.path.join( main, ".git", "worktrees", "own" )
            pointer, back         = os.path.join( own, ".git" ), os.path.join( entry, "gitdir" )
            facts                 = BoxFacts( own, main, "/data/engine", "/home/x", "" )
            for path in ( own, entry ): os.makedirs( path )
            for path, text in ( ( pointer, f"gitdir: {entry}\n" ), ( back, pointer + "\n" ) ):
                with open( path, "w", encoding="utf-8" ) as file: file.write( text )
            self.assertEqual( find_own_git_entry( facts, Host() ), entry )
            slashes = "/" * ( 1 << 20 )                                                       # read as one: only the length is wrong
            for path, short, flood in ( ( pointer, f"gitdir: {entry}\n", f"gitdir: {entry}{slashes}\n" ), ( back, pointer + "\n", slashes + pointer + "\n" ) ):
                with self.subTest( path=path ):
                    with open( path, "w", encoding="utf-8" ) as file: file.write( flood )
                    self.assertIsNone( find_own_git_entry( facts, Host() ) )
                    with open( path, "w", encoding="utf-8" ) as file: file.write( short )
                    self.assertEqual( find_own_git_entry( facts, Host() ), entry )


GIT = [ "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid" ]


@unittest.skipUnless( shutil.which( "bwrap" ) and shutil.which( "git" ), "bubblewrap or git is not on this host" )
class GitEntryAgainstBubblewrapTest( unittest.TestCase ):
    """Real bubblewrap and real git, in a throwaway repository."""

    setUp    = test_box_line.TestAgainstBubblewrap.setUp
    tearDown = test_box_line.TestAgainstBubblewrap.tearDown

    def run_boxed( self, script, facts=None ):
        facts = facts or self.facts
        return subprocess.run( build_boxed_line( [ "sh", "-c", script ], facts ), cwd=facts.worktree, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL )

    def run_git( self, *words, cwd=None ):
        return subprocess.run( GIT + list( words ), cwd=cwd or self.main, capture_output=True, text=True )

    def entry_of( self, worktree ):
        with open( os.path.join( worktree, ".git" ) ) as file: return file.read().split( ": ", 1 )[ 1 ].strip()

    def snapshot( self, folder ):
        found = {}
        for where, _, files in os.walk( folder ):
            for name in files:
                with open( os.path.join( where, name ), "rb" ) as file: found[ os.path.join( where, name ) ] = file.read()
        return found

    def test_the_own_entry_is_writable_and_no_other_is( self ):
        own, peer = self.entry_of( self.own ), self.entry_of( self.peer )
        self.assertEqual( find_own_git_entry( self.facts, Host() ), own )
        before = self.snapshot( peer )
        for script in ( f"echo x > {peer}/new", f"echo x >> {peer}/HEAD", f"echo x > {peer}/commondir", f"echo /tmp > {peer}/commondir", f"rm -f {peer}/gitdir", f"mv {peer} {peer}.aside", f"rm -rf {peer}",
                        f"echo x > {os.path.dirname( own )}/new", f"mv {os.path.dirname( own )} {os.path.dirname( own )}.aside", f"mkdir {os.path.dirname( own )}/made", f"mv {own} {own}.aside",
                        f"cp {peer}/HEAD {peer}/HEAD.copy" ):
            with self.subTest( script=script ): self.assertNotEqual( self.run_boxed( script ).returncode, 0 )
        self.assertEqual( self.snapshot( peer ), before )
        self.assertEqual( sorted( os.listdir( os.path.dirname( own ) ) ), [ "own", "peer" ] )
        self.assertEqual( self.run_boxed( f"echo x > {own}/new && rm {own}/new" ).returncode, 0 )

    def test_a_persona_that_edits_its_git_file_or_its_entry_gets_no_other_entry_at_its_next_launch( self ):
        peer = self.entry_of( self.peer )
        git_file = os.path.join( self.own, ".git" )
        with open( git_file, "w" ) as file: file.write( f"gitdir: {peer}\n" )                  # what a persona can write, and the next launch reads
        self.assertIsNone( find_own_git_entry( self.facts, Host() ) )
        with self.assertRaises( BoxRefused ): self.run_boxed( f"echo x > {peer}/new" )          # not believed: the launch is refused, nothing is written
        self.assertFalse( os.path.exists( os.path.join( peer, "new" ) ) )
        own = os.path.join( os.path.dirname( peer ), "own" )                                    # its git file names its own entry again, and that entry then names the peer's worktree
        with open( git_file, "w" ) as file: file.write( f"gitdir: {own}\n" )
        self.assertEqual( find_own_git_entry( self.facts, Host() ), own )
        with open( os.path.join( own, "gitdir" ), "w" ) as file: file.write( os.path.join( self.peer, ".git" ) + "\n" )
        self.assertIsNone( find_own_git_entry( self.facts, Host() ) )

    def test_a_boxed_persona_still_does_what_it_must( self ):
        remote = os.path.join( self.shared, "remote.git" )                                        # a shared folder: the box writes it, as it would reach a remote
        subprocess.run( [ "git", "init", "-q", "--bare", remote ], check=True )
        self.run_git( "remote", "add", "origin", remote )
        self.assertEqual( self.run_git( "push", "-q", "origin", "main" ).returncode, 0 )
        script = ( "git status --porcelain && echo x > new.txt && git add new.txt && git -c user.name=t -c user.email=t@example.invalid commit -q -m two && git log --oneline | wc -l && "
                   "git fetch -q origin && git push -q origin HEAD:refs/heads/from-persona && git stash list && "
                   "git -c user.name=t -c user.email=t@example.invalid merge -q --no-edit origin/main && git -c user.name=t -c user.email=t@example.invalid rebase -q origin/main && "
                   "echo y >> new.txt && git -c user.name=t -c user.email=t@example.invalid stash -q && git stash list && git stash pop -q && git stash list && git gc --auto -q && git worktree prune && git fsck --no-progress" )
        ran = self.run_boxed( script )
        self.assertEqual( ran.returncode, 0, ran.stdout + ran.stderr )
        heads = subprocess.run( [ "git", "-C", remote, "for-each-ref", "--format=%(refname)" ], capture_output=True, text=True ).stdout.split()
        self.assertEqual( sorted( heads ), [ "refs/heads/from-persona", "refs/heads/main" ] )

    def test_a_worktree_cannot_be_made_and_the_housekeeping_leaves_every_other_entry_as_it_is( self ):
        peer    = self.entry_of( self.peer )
        before  = self.snapshot( os.path.dirname( peer ) )
        ran = self.run_boxed( f"git worktree add -q --detach {self.own}/inner" )
        self.assertNotEqual( ran.returncode, 0 )
        self.assertFalse( os.path.exists( os.path.join( self.own, "inner" ) ) )
        for script in ( "git worktree prune -v", "git gc --auto -q", "git gc -q --prune=now", "git worktree list", "git worktree lock ../peer", "git worktree remove ../peer" ):
            self.run_boxed( script )
        subsequent = self.snapshot( os.path.dirname( peer ) )
        subsequent = { path: text for path, text in subsequent.items() if not path.startswith( self.entry_of( self.own ) ) }
        self.assertEqual( subsequent, { path: text for path, text in before.items() if not path.startswith( self.entry_of( self.own ) ) } )
        self.assertEqual( self.run_git( "status", "--porcelain", cwd=self.peer ).returncode, 0 )
        shutil.rmtree( self.peer )                                                              # a stale entry: prune fails to remove it in the box, and the persona's work goes on
        ran = self.run_boxed( "git worktree prune; git commit --allow-empty -qm z" )
        self.assertEqual( ran.returncode, 0 )
        self.assertTrue( os.path.isdir( peer ) )

    def test_a_detached_head_rebase_in_the_worktree_works_and_a_worktree_that_is_the_main_checkout_is_refused( self ):
        facts = BoxFacts( self.main, self.main, self.state, self.home, "~/secrets/kernel.key" )
        self.assertIsNone( find_own_git_entry( facts, Host() ) )
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "sh", "-c", f"echo x > {self.main}/.git/worktrees/peer-own-new" ], facts )
        self.assertEqual( str( raised.exception ), f"the worktree's git entry cannot be confirmed: {self.main}" )
        self.assertFalse( os.path.exists( os.path.join( self.main, ".git", "worktrees", "peer-own-new" ) ) )

    def test_a_worktree_made_by_git_launches_and_the_same_one_with_its_git_file_damaged_is_refused( self ):
        """
        Assert on real git and real bubblewrap that only a worktree whose entry git confirms is launched.

        Ensures:
            - returns when the worktree `git worktree add` made launches, a damaged or missing `.git` file of it is refused with the ruled text, and the repaired file launches again
        """
        text = f"the worktree's git entry cannot be confirmed: {self.own}"
        self.assertEqual( self.run_boxed( "exit 0" ).returncode, 0 )
        git_file = os.path.join( self.own, ".git" )
        with open( git_file, encoding="utf-8" ) as file: good = file.read()
        for damage in ( "", "garbage\n", good + good, good.replace( "gitdir", "gitdor" ), good.replace( "worktrees/own", "worktrees/nothing" ) ):
            with self.subTest( damage=damage ):
                with open( git_file, "w", encoding="utf-8" ) as file: file.write( damage )
                with self.assertRaises( BoxRefused ) as raised: self.run_boxed( "exit 0" )
                self.assertEqual( str( raised.exception ), text )
        os.remove( git_file )
        with self.assertRaises( BoxRefused ) as raised: self.run_boxed( "exit 0" )
        self.assertEqual( str( raised.exception ), text )
        with open( git_file, "w", encoding="utf-8" ) as file: file.write( good )
        self.assertEqual( self.run_boxed( "exit 0" ).returncode, 0 )

    def test_after_git_worktree_move_and_git_worktree_repair_the_worktree_launches( self ):
        """
        Assert that a moved worktree launches where git moved it or repaired it, and is refused in between.

        Ensures:
            - returns when `git worktree move` gives a launching worktree, and a folder moved by hand is refused until `git worktree repair` names it
        """
        moved = os.path.join( os.path.dirname( self.own ), "moved" )
        self.assertEqual( self.run_git( "worktree", "move", self.own, moved ).returncode, 0 )
        facts = BoxFacts( moved, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, shared_folders=( self.shared, ) )
        self.assertEqual( self.run_boxed( "exit 0", facts ).returncode, 0 )
        by_hand = os.path.join( os.path.dirname( self.own ), "by-hand" )
        os.rename( moved, by_hand )
        facts   = BoxFacts( by_hand, self.main, self.state, self.home, "~/secrets/kernel.key", persona_folder=self.persona, shared_folders=( self.shared, ) )
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], facts )
        self.assertEqual( str( raised.exception ), f"the worktree's git entry cannot be confirmed: {by_hand}" )
        self.assertEqual( self.run_git( "worktree", "repair", by_hand ).returncode, 0 )
        self.assertEqual( self.run_boxed( "exit 0", facts ).returncode, 0 )


if __name__ == "__main__":
    unittest.main()
