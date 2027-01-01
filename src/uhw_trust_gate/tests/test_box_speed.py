"""
The plan of the third stage, its row on speed: one call of `build_boxed_line` on this host's own home folder, under 50 ms.
"""
import os
import shutil
import tempfile
import time
import unittest

from uhw_trust_gate.box_line import build_boxed_line
from uhw_trust_gate.contract import BoxFacts

TIME_BOUND = 0.050     # seconds, the plan's


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class BoxSpeedTest( unittest.TestCase ):

    def setUp( self ):
        self.root = tempfile.mkdtemp( prefix="tg-box-speed-", dir=os.path.expanduser( "~/.cache" ) )
        self.addCleanup( shutil.rmtree, self.root )
        for name in ( "own", "main/.git/objects", "main/.git/refs/heads", "main/.git/logs", "main/.git/worktrees", "state", "persona" ): os.makedirs( os.path.join( self.root, name ) )

    def test_one_call_returns_a_line_inside_the_bound( self ):
        join    = lambda name: os.path.join( self.root, name )
        entry   = join( "main/.git/worktrees/own" )                                     # the worktree's git entry, which the box now confirms
        os.makedirs( entry )
        with open( join( "own/.git" ), "w", encoding="utf-8" ) as file: file.write( f"gitdir: {entry}\n" )
        with open( entry + "/gitdir", "w", encoding="utf-8" ) as file: file.write( join( "own/.git" ) + "\n" )
        facts   = BoxFacts( join( "own" ), join( "main" ), join( "state" ), os.path.expanduser( "~" ), "~/.lupin/notification-api.key", persona_folder=join( "persona" ) )
        started = time.perf_counter()
        line    = build_boxed_line( [ "agy", "--agent", "a b" ], facts )
        spent   = time.perf_counter() - started
        self.assertEqual( line[ : 3 ], [ "env", "--ignore-signal=INT,TERM", "bwrap" ] )
        self.assertEqual( line[ -3 : ], [ "agy", "--agent", "a b" ] )
        self.assertLess( spent, TIME_BOUND )
        print( f"\nbuild_boxed_line: {spent * 1000:.2f} ms" )


if __name__ == "__main__":
    unittest.main()
