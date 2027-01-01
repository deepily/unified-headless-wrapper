"""
A launch held as refused or silent keeps the engine version and a digest of the launch.

Both are kept in memory with the hold, so that the next message can tell whether anything changed.
"""
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from uhw_kernel import launch
from uhw_kernel.launch import Launch, compute_launch_digest
from uhw_kernel.tests.test_session import Harness, finish, run


def build_sample( **changes ):
    """
    Build one launch, with any of its fields replaced.

    Ensures:
        - returns a fresh Launch each call, equal field by field to the last unless `changes` says otherwise
    """
    fields = dict( engine_argv=[ "agy" ], command=[ "bwrap", "--ro-bind", "/", "/", "agy" ], environment={ "A": "1", "B": "2" }, files={ "/w/.lupin/mandates.md": "text" } )
    fields.update( changes )
    return Launch( **fields )


def test_the_same_launch_built_twice_has_one_digest():
    """
    Ensures:
        - the same launch built twice has one digest
    """
    assert compute_launch_digest( build_sample() ) == compute_launch_digest( build_sample( environment={ "B": "2", "A": "1" } ) )


@pytest.mark.parametrize( "changes", [
    { "command"     : [ "bwrap", "--bind", "/", "/", "agy" ] },
    { "environment" : { "A": "1", "B": "3" } },
    { "files"       : { "/w/.lupin/mandates.md": "other text" } },
] )
def test_a_changed_command_environment_or_file_changes_the_digest( changes ):
    """
    Ensures:
        - a changed command environment or file changes the digest
    """
    assert compute_launch_digest( build_sample( **changes ) ) != compute_launch_digest( build_sample() )


def test_the_digest_covers_neither_the_kernels_environment_nor_what_is_not_in_the_launch():
    """
    Ensures:
        - the digest covers neither the kernels environment nor what is not in the launch
    """
    before = compute_launch_digest( build_sample() )
    with mock.patch.dict( os.environ, { "PATH": "/elsewhere", "HOME": "/other" } ):
        assert compute_launch_digest( build_sample() ) == before
    assert compute_launch_digest( build_sample( engine_argv=[ "another" ], box=lambda line: line, planning_is_prompting_commit="abc" ) ) == before


def build_counted( harness ):
    """
    Count the calls of the harness's `build_launch`.

    Ensures:
        - returns the list of conversation ids the session asked a launch for, filled as it asks
    """
    calls, build = [], harness.session.collaborators.build_launch

    def build_launch( conversation ):
        """
        Ensures:
            - gives back what its name says: build launch
        """
        calls.append( conversation )
        return build( conversation )

    harness.session.collaborators.build_launch = build_launch
    return calls


@pytest.mark.parametrize( "script, outcome", [ ( "refuse", "refused" ), ( "silent", "silent" ) ] )
def test_a_held_launch_keeps_the_version_and_the_digest_of_the_launch_as_built( tmp_path, script, outcome ):
    """
    Ensures:
        - a held launch keeps the version and the digest of the launch as built
    """
    async def go():
        """
        Ensures:
            - gives back what its name says: go
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": script }, is_new=False, launch_opening_seconds=1 )
        harness.engine_versions = [ "1.2.3" ]
        calls = build_counted( harness )
        session = harness.session
        assert await session.start() == outcome
        assert session.held_engine_version == "1.2.3"
        assert session.held_launch_digest == compute_launch_digest( harness.build_launch( None ) )
        assert len( calls ) == 1                                                  # kept from the launch itself, never built again at the hold
        await finish( harness )
    run( go() )


def test_lifting_the_hold_forgets_what_was_kept( tmp_path ):
    """
    Ensures:
        - lifting the hold forgets what was kept
    """
    async def go():
        """
        Ensures:
            - gives back what its name says: go
        """
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=False )
        session = harness.session
        assert await session.start() == "refused"
        harness.environment[ "SCRIPT_MODE" ] = "normal"
        assert await session.allow_launch( "refused" ) is True
        assert session.held_engine_version is None and session.held_launch_digest is None
        await finish( harness )
    run( go() )


BUILD_ONCE = """
import sys, time
from pathlib import Path
time.time = lambda: float( sys.argv[ 2 ] )
from uhw_kernel import launch
from uhw_kernel.tests.test_pinned_launch import build, make_source
launch.jetski_family.refuse_snap_binary = lambda path: None
folder = Path( sys.argv[ 1 ] )
_, made = build( folder, make_source( folder ) )
print( launch.compute_launch_digest( made ) )
"""


def test_one_real_launch_built_in_two_processes_at_two_times_has_one_digest( tmp_path ):
    """
    One real launch has one digest.

    Ensures:
        - nothing that varies between builds, such as a set's order or the time, reaches the digest.
    """
    ( tmp_path / "w" ).mkdir()
    package = str( Path( launch.__file__ ).parent.parent )
    digests = [ subprocess.run( [ sys.executable, "-c", BUILD_ONCE, str( tmp_path ), when ], env={ **os.environ, "PYTHONPATH": package, "PYTHONHASHSEED": seed },
                                capture_output=True, text=True, timeout=60, check=True ).stdout.strip() for seed, when in ( ( "1", "1000000" ), ( "2", "2000000000" ) ) ]
    assert len( digests[ 0 ] ) == 64 and digests[ 0 ] == digests[ 1 ]
