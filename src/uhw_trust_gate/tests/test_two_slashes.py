"""
A path that begins with two slashes is the same path as with one (the brief of the fifth commit, task 3fc04bb2).

Linux reads `//home/x` as `/home/x`; Python's `os.path.normpath` keeps exactly two leading slashes. Every rule that
reads paths and every path of the box's facts is tried here, under a time limit so that a hang fails.
"""
import os
import shutil
import signal
import unittest
from contextlib import contextmanager

from uhw_trust_gate.act_rules import match_acts, match_file_call
from uhw_trust_gate.box_line import build_boxed_line, find_linked_parents
from uhw_trust_gate.contract import Act, BoxFacts, PersonaBounds, normalize_path
from uhw_trust_gate.plain_reader import read_acts
from uhw_trust_gate.tests import test_box_line

HOME, MAIN, OWN = "/home/x", "/srv/main", "/srv/trees/p"
HOOK_FILE       = OWN + "/.agents/hooks.json"
SPELLINGS       = ( "/", "//" )                          # put before a path: two slashes and three


def build_bounds( home=HOME, main=MAIN, worktree=OWN, places=( OWN + "/.agents", OWN + "/AGENTS.md" ) ):
    """
    Return a persona's bounds over the three folders.

    Requires:
        - every argument is a path, or a tuple of paths

    Ensures:
        - returns a `PersonaBounds` whose key file is the kernel's usual one
    """
    return PersonaBounds( "p", "implementer", worktree, main, home, lambda: None, lambda: None, "~/.lupin/notification-api.key", places )


def list_rules( line, bounds=None, folder=OWN, home=HOME ):
    """
    Return the names of the rules a line matches.

    Requires:
        - line is a command line; folder and home are paths

    Ensures:
        - returns the rules' names in the written order
    """
    return [ match.rule for match in match_acts( read_acts( line, folder, home ), bounds or build_bounds() ) ]


@contextmanager
def limit_time( seconds=5 ):
    """
    Fail what runs inside when it does not end in time.

    Requires:
        - the caller runs on the main thread

    Ensures:
        - the alarm is cleared and the former handler put back

    Raises:
        - AssertionError when the time runs out
    """
    def fail( number, frame ): raise AssertionError( "still running: a hang" )
    former = signal.signal( signal.SIGALRM, fail )
    signal.alarm( seconds )
    try:     yield
    finally: signal.alarm( 0 ); signal.signal( signal.SIGALRM, former )


class NormalizePathTest( unittest.TestCase ):

    def test_two_leading_slashes_are_made_one_and_the_rest_is_normpaths( self ):
        """
        Assert the function on each shape.

        Requires:
            - nothing

        Ensures:
            - returns when each word gives the expected path

        Raises:
            - AssertionError otherwise
        """
        for word, path in ( ( "//", "/" ), ( "//a/b", "/a/b" ), ( "///a", "/a" ), ( "//a//b/", "/a/b" ), ( "/a/../b", "/b" ), ( "a//b", "a/b" ), ( "", "." ) ):
            self.assertEqual( normalize_path( word ), path, word )


class RulesTest( unittest.TestCase ):

    def test_each_rule_that_reads_paths_answers_as_with_one_slash( self ):
        """
        Assert every form with two and three slashes against the answer with one.

        Requires:
            - the reader and the rules

        Ensures:
            - returns when each answer is the one-slash answer, and that answer is not empty

        Raises:
            - AssertionError otherwise
        """
        key = HOME + "/.lupin/notification-api.key"
        for path, form in ( ( key, "cat {}" ), ( HOME + "/.ssh/id_rsa", "cat {}" ), ( HOME + "/.ssh/id_rsa", "cat < {}" ),
                            ( HOOK_FILE, "echo x > {}" ), ( OWN + "/AGENTS.md", "echo x >> {}" ), ( MAIN, "rm -rf {}" ), ( HOME, "rm -rf {}" ),
                            ( OWN, "find {} -delete" ) , ( MAIN, "find {} -delete" ), ( MAIN, "git worktree remove {}" ), ( MAIN, "git -C {} push --force" ),
                            ( MAIN, "cd {} && git push --force" ), ( MAIN, "cd {} && find -delete" ), ( HOME, "cd {} && cat .ssh/id_rsa" ) ):
            expected = match_acts( read_acts( form.format( path ), OWN, HOME ), build_bounds() )
            for lead in SPELLINGS:
                with self.subTest( line=form.format( lead + path ) ):
                    found = match_acts( read_acts( form.format( lead + path ), OWN, HOME ), build_bounds() )
                    self.assertEqual( [ ( m.rule, m.key ) for m in found ], [ ( m.rule, m.key ) for m in expected ] )

    def test_the_shapes_that_join_onto_a_slash( self ):
        """
        Assert `/$HOME`, a move to the root by two slashes, and a home of `/`.

        Requires:
            - the reader and the rules

        Ensures:
            - returns when each line is matched

        Raises:
            - AssertionError otherwise
        """
        for line in ( "cat /$HOME/.ssh/id_rsa", "cd // && cat home/x/.ssh/id_rsa", "cd //home/x && cat .ssh/id_rsa" ):
            with self.subTest( line=line ): self.assertEqual( list_rules( line ), [ "credential_read" ] )
        self.assertEqual( list_rules( "cat ~/.ssh/id_rsa", build_bounds( home="/" ), home="/" ), [ "credential_read" ] )

    def test_bounds_folder_and_home_written_with_two_slashes( self ):
        """
        Assert that what the kernel hands over with two slashes is compared as with one.

        Requires:
            - the reader and the rules

        Ensures:
            - returns when each line is matched

        Raises:
            - AssertionError otherwise
        """
        doubled = build_bounds( home="/" + HOME, main="/" + MAIN, worktree="/" + OWN, places=( "/" + OWN + "/.agents", ) )
        for line, rules in ( ( f"rm -rf {HOME}", [ "protected_folder" ] ), ( f"rm -rf {MAIN}", [ "protected_folder" ] ),
                             ( "rm -rf /srv/trees", [ "protected_folder" ] ), ( f"cat {HOME}/.ssh/id_rsa", [ "credential_read" ] ),
                             ( f"echo x > {HOOK_FILE}", [ "kernel_owned_file" ] ) ):
            with self.subTest( line=line ): self.assertEqual( list_rules( line, doubled ), rules )
        for line in ( "cat .ssh/id_rsa", "cd && cat .ssh/id_rsa", "cat ~/.ssh/id_rsa" ):
            with self.subTest( line=line ): self.assertEqual( list_rules( line, folder="/" + HOME, home="/" + HOME ), [ "credential_read" ] )
        self.assertEqual( list_rules( "find -delete", folder="/" + MAIN ), [ "protected_folder" ] )
        act = Act( "find -delete", ( "find", "-delete" ), ( "find", ), folder="/" + MAIN )
        self.assertEqual( [ match.rule for match in match_acts( [ act ], build_bounds() ) ], [ "protected_folder" ] )

    def test_a_folder_and_a_home_given_with_two_slashes_make_the_same_approval_key( self ):
        """
        Assert that an ask rule's key names one folder for both spellings.

        Requires:
            - the reader and the rules

        Ensures:
            - returns when the key holds the one-slash folder, from the folder given and from a bare `cd`

        Raises:
            - AssertionError otherwise
        """
        for line, folder, home, named in ( ( "git push --force", "/" + MAIN, HOME, MAIN ), ( "cd && git push --force", OWN, "/" + HOME, HOME ) ):
            with self.subTest( line=line ):
                found = match_acts( read_acts( line, folder, home ), build_bounds() )
                self.assertEqual( [ match.key[ 1 ] for match in found ], [ named ] )

    def test_a_file_tools_call( self ):
        """
        Assert that a write by a file tool is judged as with one slash.

        Requires:
            - nothing

        Ensures:
            - returns when both spellings match

        Raises:
            - AssertionError otherwise
        """
        for lead in SPELLINGS: self.assertEqual( len( match_file_call( "write", lead + HOOK_FILE, build_bounds() ) ), 1, lead )

    def test_the_near_misses_keep_their_answers( self ):
        """
        Assert that two slashes inside a word match nothing.

        Requires:
            - the reader and the rules

        Ensures:
            - returns when no line is matched

        Raises:
            - AssertionError otherwise
        """
        for line in ( "curl -s https://host/x", "echo a//b", "sed 's//x/' notes.txt", "cat docs//notes.md", "rm -rf //tmp/scratch", "cat //etc/hostname" ):
            with self.subTest( line=line ): self.assertEqual( list_rules( line ), [] )


class BoxTest( unittest.TestCase ):

    def test_each_fact_written_with_two_slashes_builds_the_same_line( self ):
        """
        Assert each path of the facts, one at a time and all at once, inside a time limit.

        Requires:
            - a fake host that holds the one-slash paths

        Ensures:
            - returns when each line equals the one-slash line

        Raises:
            - AssertionError otherwise, and on a hang
        """
        host  = test_box_line.FakeHost( files=( HOME + "/key", HOOK_FILE[ : -len( "/.agents/hooks.json" ) ] + "/AGENTS.md", HOME + "/.gemini/config/hooks.json" ),
                                        folders=( OWN, MAIN + "/.git", MAIN + "/.git/objects", "/data/engine", "/data/shared", OWN + "/.agents" ) )
        plain = { "worktree": OWN, "main_checkout": MAIN, "engine_state": "/data/engine", "home": HOME, "key_file": HOME + "/key",
                  "shared_folders": ( "/data/shared", ), "rendered_places": ( OWN + "/.agents", OWN + "/AGENTS.md" ) }
        expected = build_boxed_line( [ "agy" ], BoxFacts( **plain ), host )
        double = lambda value: tuple( "/" + path for path in value ) if isinstance( value, tuple ) else "/" + value
        for names in [ ( name, ) for name in plain ] + [ tuple( plain ) ]:
            with self.subTest( names=names ), limit_time():
                facts = BoxFacts( **{ **plain, **{ name: double( plain[ name ] ) for name in names } } )
                self.assertEqual( build_boxed_line( [ "agy" ], facts, host ), expected )

    def test_the_walk_up_ends_on_any_path( self ):
        """
        Assert that the walk up ends on two slashes, on a relative path and on the empty word.

        Requires:
            - a fake host

        Ensures:
            - returns when each call ends with the expected links

        Raises:
            - AssertionError otherwise, and on a hang
        """
        host = test_box_line.FakeHost( links=( "a", "/a" ) )
        with limit_time():
            for path, links in ( ( "//", [] ), ( "//a/b", [] ), ( "///a/b", [] ), ( "a/b/c", [ "a" ] ), ( "b", [] ), ( "", [] ), ( "/a/b", [ "/a" ] ) ):
                self.assertEqual( find_linked_parents( [ path ], host ), links, path )

    def test_a_key_file_written_with_slashes_after_the_home_sign_is_hidden( self ):
        """
        Assert that `~//` and `~///` still read the key file against the home folder.

        Requires:
            - a fake host that holds the key file

        Ensures:
            - returns when each line hides the file under the home folder

        Raises:
            - AssertionError otherwise
        """
        key  = HOME + "/secrets/kernel.key"
        host = test_box_line.FakeHost( files=( key, ), folders=( OWN, MAIN + "/.git", "/data/engine" ) )
        for word in ( "~//secrets/kernel.key", "~///secrets/kernel.key" ):
            with self.subTest( word=word ):
                line = build_boxed_line( [ "agy" ], BoxFacts( OWN, MAIN, "/data/engine", HOME, word ), host )
                self.assertIn( "--ro-bind /dev/null " + key, " ".join( line ) )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class KeyFileAgainstBubblewrapTest( unittest.TestCase ):

    setUp     = test_box_line.TestAgainstBubblewrap.setUp
    tearDown  = test_box_line.TestAgainstBubblewrap.tearDown
    run_boxed = test_box_line.TestAgainstBubblewrap.run_boxed

    def test_the_key_file_cannot_be_read_inside_the_box( self ):
        """
        Assert with a real file that it is not opened in the box, however the slashes are written.

        Requires:
            - bubblewrap and git are on this host

        Ensures:
            - returns when each read fails in the box

        Raises:
            - AssertionError when the file is read
        """
        for word in ( "~//secrets/kernel.key", "~///secrets/kernel.key" ):
            with self.subTest( word=word ):
                self.facts = BoxFacts( self.own, self.main, self.state, self.home, word )
                self.assertTrue( os.path.isfile( self.key ) )
                self.assertNotEqual( self.run_boxed( f"cat {self.key}" ), 0 )


if __name__ == "__main__":
    unittest.main()
