"""
A launch held as refused or silent keeps the engine version and a digest of the launch (reviewed plan of build phase 8, AO1).

Both are kept in memory with the hold, so that the next message can tell whether anything changed.
"""
import os
from unittest import mock

import pytest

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
    assert compute_launch_digest( build_sample() ) == compute_launch_digest( build_sample( environment={ "B": "2", "A": "1" } ) )


@pytest.mark.parametrize( "changes", [
    { "command"     : [ "bwrap", "--bind", "/", "/", "agy" ] },
    { "environment" : { "A": "1", "B": "3" } },
    { "files"       : { "/w/.lupin/mandates.md": "other text" } },
] )
def test_a_changed_command_environment_or_file_changes_the_digest( changes ):
    assert compute_launch_digest( build_sample( **changes ) ) != compute_launch_digest( build_sample() )


def test_the_digest_covers_neither_the_kernels_environment_nor_what_is_not_in_the_launch():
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
        calls.append( conversation )
        return build( conversation )

    harness.session.collaborators.build_launch = build_launch
    return calls


@pytest.mark.parametrize( "script, outcome", [ ( "refuse", "refused" ), ( "silent", "silent" ) ] )
def test_a_held_launch_keeps_the_version_and_the_digest_of_the_launch_as_built( tmp_path, script, outcome ):
    async def go():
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
    async def go():
        harness = Harness( tmp_path, environment={ "SCRIPT_MODE": "refuse" }, is_new=False )
        session = harness.session
        assert await session.start() == "refused"
        harness.environment[ "SCRIPT_MODE" ] = "normal"
        assert await session.allow_launch( "refused" ) is True
        assert session.held_engine_version is None and session.held_launch_digest is None
        await finish( harness )
    run( go() )
