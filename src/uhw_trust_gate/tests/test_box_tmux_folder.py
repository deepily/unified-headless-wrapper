"""
The box hides the tmux folder, `/tmp/tmux-<user number>`, so a persona cannot type into the host's terminals (second part, 3).

The folder is hidden as `/run/user/<number>` is: seen empty, after `/tmp` is bound. Only a folder that exists at launch is hidden:
bubblewrap 0.6.1 makes an absent one on the host with mode 755, which tmux refuses. The real-host test uses a made-up user number,
so no test reads or touches the folder of a real tmux server.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from uhw_trust_gate.box_line import Host, build_box_options, build_boxed_line, list_hidden_paths
from uhw_trust_gate.contract import BoxFacts, BoxRefused
from uhw_trust_gate.tests import test_box_line
from uhw_trust_gate.tests.test_box_line import FULL, FACTS, FakeHost

TMUX = "/tmp/tmux-1001"


class TmuxFolderListTest( unittest.TestCase ):

    def test_an_existing_tmux_folder_is_hidden_with_the_other_hidden_folders( self ):
        host = FakeHost( files=FULL.files, folders=FULL.folders | { TMUX } )
        self.assertIn( TMUX, list_hidden_paths( FACTS, host )[ 1 ] )

    def test_it_is_hidden_after_tmp_is_bound_and_as_the_last_option_pair_but_none( self ):
        host    = FakeHost( files=FULL.files, folders=FULL.folders | { TMUX } )
        options = build_box_options( FACTS, host )
        self.assertLess( options.index( "/tmp" ), len( options ) - 1 - options[ ::-1 ].index( TMUX ) )
        self.assertEqual( options[ -2: ], [ "--tmpfs", TMUX ] )
        self.assertEqual( options.count( TMUX ), 1 )

    def test_an_absent_tmux_folder_gets_no_option_and_none_is_made( self ):
        host = FakeHost( files=FULL.files, folders=FULL.folders )
        self.assertNotIn( TMUX, list_hidden_paths( FACTS, host )[ 1 ] )
        self.assertNotIn( TMUX, build_box_options( FACTS, host ) )

    def test_the_folder_is_named_by_the_hosts_user_number( self ):
        host = FakeHost( files=FULL.files, folders=FULL.folders | { "/tmp/tmux-1001", "/tmp/tmux-1002" }, number=1002 )
        hidden = list_hidden_paths( FACTS, host )[ 1 ]
        self.assertIn( "/tmp/tmux-1002", hidden )
        self.assertNotIn( "/tmp/tmux-1001", hidden )

    def test_a_linked_tmux_folder_refuses_as_any_hidden_folder_does( self ):
        host = FakeHost( files=FULL.files, folders=FULL.folders | { TMUX }, links={ TMUX } )
        with self.assertRaises( BoxRefused ) as raised: build_boxed_line( [ "agy" ], FACTS, host )
        self.assertEqual( str( raised.exception ), f"a name to hide is a link, which cannot be hidden: {TMUX}" )


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class TmuxFolderAgainstBubblewrapTest( unittest.TestCase ):
    """A made-up user number, so that the folder is one this test makes and removes: never a real tmux server's."""

    NUMBER = 3999000 + os.getpid() % 1000

    class NumberedHost( Host ):
        def get_user_number( self ): return TmuxFolderAgainstBubblewrapTest.NUMBER

    def setUp( self ):
        test_box_line.TestAgainstBubblewrap.setUp( self )
        self.folder = f"/tmp/tmux-{self.NUMBER}"
        os.mkdir( self.folder, 0o700 )
        with open( os.path.join( self.folder, "default" ), "w" ) as file: file.write( "a socket stands here\n" )

    def tearDown( self ):
        shutil.rmtree( self.folder, ignore_errors=True )
        test_box_line.TestAgainstBubblewrap.tearDown( self )

    def run_boxed( self, script ):
        line = build_boxed_line( [ "sh", "-c", script ], self.facts, self.NumberedHost() )
        return subprocess.run( line, cwd=self.own, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )

    def test_the_folder_is_seen_empty_and_the_host_is_unchanged( self ):
        ran = self.run_boxed( f"ls -A {self.folder} | wc -l; test ! -e {self.folder}/default" )
        self.assertEqual( ( ran.returncode, ran.stdout.strip() ), ( 0, "0" ) )
        self.assertEqual( os.listdir( self.folder ), [ "default" ] )

    def test_a_persona_cannot_move_it_aside_or_undo_it( self ):
        aside = f"{self.folder}.aside"
        for script in ( f"mv {self.folder} {aside}", f"umount {self.folder}", f"umount -l {self.folder}", f"rmdir {self.folder}", f"rm -rf {self.folder}",
                        f"mv /tmp {self.home}/tmp-aside", f"python3 -c \"import os; os.rename( '{self.folder}', '{aside}' )\"",
                        f"mount --bind /tmp {self.folder}", f"mount -t tmpfs none /tmp" ):
            with self.subTest( script=script ): self.assertNotEqual( self.run_boxed( script ).returncode, 0 )
        self.assertFalse( os.path.lexists( aside ) )
        self.assertEqual( os.listdir( self.folder ), [ "default" ] )

    def test_what_a_persona_writes_there_stays_in_the_box_and_the_rest_of_tmp_is_writable( self ):
        self.assertEqual( self.run_boxed( f"echo x > {self.folder}/own && echo y > /tmp/tg-tmux-test-$$ && rm /tmp/tg-tmux-test-$$" ).returncode, 0 )
        self.assertEqual( os.listdir( self.folder ), [ "default" ] )

    def test_an_absent_folder_is_not_made_on_the_host( self ):
        shutil.rmtree( self.folder )
        self.assertEqual( self.run_boxed( "true" ).returncode, 0 )
        self.assertFalse( os.path.lexists( self.folder ) )


if __name__ == "__main__":
    unittest.main()
