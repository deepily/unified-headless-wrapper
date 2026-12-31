"""
The test support reads the host's registry and never rewrites it.

`Registry.load` migrates an older file and writes it back. A tree with a newer schema would then change the account's
registry for every other tree. These tests hold two places of the test support that reach it. One is the host guard's
`read_open_rows`. The other is the test VM kernel's launch script, whose start reads the kept lines of every row.
"""
import json
import os
import subprocess
import sys

from uhw_kernel.tests.lupin_clone import read_open_rows
from uhw_kernel.tests.pip_stand_in import build_stand_in
from uhw_kernel.tests.project_paths import get_package_root
from uhw_kernel.tests.signed_in_client import KERNEL_LAUNCH

START_LINE = "from uhw_kernel.cli import main\n"


def write_older_registry( path, rows ):
    """Ensures: a schema 1 registry file at `path` holding the rows, and its bytes returned."""
    path.parent.mkdir( parents=True, exist_ok=True )
    path.write_text( json.dumps( { "schema_version": 1, "rows": rows } ), encoding="utf-8" )
    return path.read_bytes()


def test_the_host_guards_open_rows_leave_an_older_registry_file_as_it_stands( tmp_path ):
    """
    Verify `read_open_rows` names the open rows of an older file without migrating it.

    Ensures:
        - the rows not closed are returned, the file's bytes are unchanged and no copy of it appears beside it

    Raises:
        - AssertionError when the file is rewritten
    """
    path   = tmp_path / "kernel" / "registry.json"
    before = write_older_registry( path, [ { "persona_id": "bbbb0002", "state": "idle" }, { "persona_id": "aaaa0001", "state": "closed" },
                                           { "persona_id": "aaaa0003", "state": "busy" } ] )
    assert read_open_rows( [ str( path ) ] ) == [ "aaaa0003", "bbbb0002" ]
    assert path.read_bytes() == before and [ item.name for item in path.parent.iterdir() ] == [ "registry.json" ]


def test_the_test_vm_kernels_start_reads_the_kept_lines_of_the_tests_own_home_never_the_hosts( tmp_path ):
    """
    Verify the launch script's redirect reaches the start's kept lines.

    The script's own lines run up to its start of the kernel. In place of the start, the kept lines are read with the host's home.

    Ensures:
        - the host's registry file is unchanged, and the test home's is the one loaded

    Raises:
        - AssertionError when the host's file is rewritten
    """
    host, own = tmp_path / "host", tmp_path / "own"
    before    = write_older_registry( host / ".lupin" / "kernel" / "registry.json", [] )
    write_older_registry( own / ".lupin" / "kernel" / "registry.json", [] )
    script = KERNEL_LAUNCH.split( START_LINE )[ 0 ] + f"start.collect_records_at_start( {str( host )!r} )\n"
    done   = subprocess.run( [ sys.executable, "-c", script, str( tmp_path / "frames" ), str( own ) ], capture_output=True, text=True, timeout=60,
                             env={ "PATH": os.environ[ "PATH" ], "HOME": str( host ), "PYTHONPATH": str( get_package_root().parent ), **build_stand_in( tmp_path ) } )
    assert done.returncode == 0, done.stderr
    assert ( host / ".lupin" / "kernel" / "registry.json" ).read_bytes() == before
    assert ( own / ".lupin" / "kernel" / "registry.json.v1" ).exists()
