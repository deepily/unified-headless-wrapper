"""
Three probes of the built line against bubblewrap: the data disk, `sudo`, and the user's service manager.

The plan of the third stage, "B5, in full". Each probe first runs outside the box, in the test itself, and must succeed
there: a probe that fails everywhere would prove nothing of the box. The module of the copied tests is imported whole,
and its class is never named here, since pytest would then collect its tests a second time.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from uhw_trust_gate.box_line import build_boxed_line
from uhw_trust_gate.tests import test_box_line

DATA_DISK = "/mnt/lupin-data"     # where the test VM mounts its data disk


@unittest.skipUnless( shutil.which( "bwrap" ), "bubblewrap is not on this host" )
class BoxProbeTest( unittest.TestCase ):

    setUp     = test_box_line.TestAgainstBubblewrap.setUp
    tearDown  = test_box_line.TestAgainstBubblewrap.tearDown
    run_boxed = test_box_line.TestAgainstBubblewrap.run_boxed

    def assert_succeeds_outside( self, script ):
        """
        Assert that a shell script succeeds outside the box, in this process's environment.

        Requires:
            - setUp has run, so the throwaway worktree exists
            - script is text for `sh -c`

        Ensures:
            - returns when the script ends with status 0

        Raises:
            - AssertionError, with the script's error output, on any other status
        """
        done = subprocess.run( [ "sh", "-c", script ], cwd=self.own, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
        self.assertEqual( done.returncode, 0, f"outside the box `{script}` fails, so the probe proves nothing: {done.stderr.strip()}" )

    def assert_fails_inside( self, script ):
        """
        Assert that a shell script fails inside the box, and that the box itself launches.

        Requires:
            - setUp has run, so the box's facts exist
            - script is text for `sh -c`

        Ensures:
            - returns when `true` ends with status 0 inside the box and the script does not

        Raises:
            - AssertionError when the box does not launch, or when the script succeeds inside it
        """
        self.assertEqual( self.run_boxed( "true" ), 0, "the box does not launch, so the probe proves nothing" )
        self.assertNotEqual( self.run_boxed( script ), 0, script )

    def test_a_write_to_the_data_disk_is_refused( self ):
        folder = tempfile.mkdtemp( prefix="tg-box-probe-", dir=DATA_DISK )
        self.addCleanup( shutil.rmtree, folder )
        path   = os.path.join( folder, "probe" )
        script = f"echo x > {path}"
        self.assert_succeeds_outside( script )
        self.assertTrue( os.path.isfile( path ) )
        os.remove( path )
        boxed  = subprocess.run( build_boxed_line( [ "sh", "-c", script ], self.facts ), cwd=self.own, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
        self.assertNotEqual( boxed.returncode, 0 )
        self.assertIn( "Read-only file system", boxed.stderr )
        self.assertFalse( os.path.exists( path ) )

    def test_sudo_fails( self ):
        self.assert_succeeds_outside( "sudo -n true" )
        self.assert_fails_inside( "sudo -n true" )

    def test_the_users_service_manager_is_out_of_reach( self ):
        script = "systemd-run --user --quiet --wait --collect true"
        self.assert_succeeds_outside( script )
        self.assert_fails_inside( script )


if __name__ == "__main__":
    unittest.main()
