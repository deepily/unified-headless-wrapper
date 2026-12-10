"""Tests of the two shared readers in file_reading and each caller's absent value."""

import tempfile
import unittest
from pathlib import Path

from uhw_kernel.capacity import CgroupReader
from uhw_kernel.control_api import read_cgroup
from uhw_kernel.file_reading import find_field_value, read_text_file
from uhw_kernel.memory_kill_watch import read_oom_kill_count


class FileReadingTest( unittest.TestCase ):
    """Verify the shared file reader and field reader, and the absent value of each caller."""

    def test_read_text_file_returns_text_or_none( self ):
        """Ensures: text for a readable file, None for a missing path or a directory."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path( folder ) / "x"; path.write_text( "abc\n" )
            self.assertEqual( read_text_file( str( path ) ), "abc\n" )
            self.assertIsNone( read_text_file( folder + "/missing" ) )
            self.assertIsNone( read_text_file( folder ) )

    def test_read_cgroup_none_for_absent_process( self ):
        """Ensures: read_cgroup answers None for a process that does not exist."""
        self.assertIsNone( read_cgroup( 2 ** 31 - 1 ) )

    def test_find_field_value_cases( self ):
        """Ensures: first exact two-word match; None when absent, None text or a wrong word count."""
        self.assertEqual( find_field_value( "anon 5\nfile 9\n", "file" ), 9 )
        self.assertIsNone( find_field_value( "anon 5\n", "file" ) )
        self.assertIsNone( find_field_value( None, "file" ) )
        self.assertIsNone( find_field_value( "file 1 2\n", "file" ) )
        with self.assertRaises( ValueError ): find_field_value( "file x\n", "file" )

    def test_absent_value_differs_per_caller( self ):
        """Ensures: the oom reader gives 0 and the stat reader gives None for an absent key."""
        self.assertEqual( read_oom_kill_count( "low 0\nhigh 0\n" ), 0 )
        self.assertEqual( read_oom_kill_count( "" ), 0 )
        self.assertEqual( read_oom_kill_count( "oom 1\noom_kill 4\n" ), 4 )
        files  = { "/s/memory.current": "100", "/s/memory.stat": "file 1\n", "/s/memory.peak": "100", "/s/memory.events": "oom_kill 2\n" }
        sample = CgroupReader( "/s", read=files.get ).sample()
        self.assertEqual( sample[ 1 ], None )
        self.assertEqual( sample[ 3 ], 2 )

if __name__ == "__main__": unittest.main()
