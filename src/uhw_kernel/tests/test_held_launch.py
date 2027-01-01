"""
A launch held as refused or silent keeps the engine version and a digest of the launch.

Both are kept in memory with the hold, so that the next message can tell whether anything changed.
"""
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from unittest import mock

import pytest

from uhw_kernel import launch
from uhw_kernel.launch import Launch, compute_launch_digest
from uhw_kernel.session import DISPOSITION_DEFERRED, DISPOSITION_WRITTEN
from uhw_kernel.tests.test_session import FixedClock, Harness, finish, run, sent, wait_until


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


class SteppedClock( FixedClock ):
    """A clock whose monotonic time moves only when a test moves it."""
    now = 1000.0

    def monotonic( self ):
        """
        Read the stepped time.

        Ensures:
            - returns the value the test last set
        """
        return self.now


async def hold( tmp_path, script="refuse" ):
    """
    Build a persona held by one refused launch.

    Ensures:
        - returns the harness, the list of launches built since the hold and the stepped clock
    """
    harness                 = Harness( tmp_path, environment={ "SCRIPT_MODE": script }, is_new=False, launch_opening_seconds=1 )
    harness.engine_versions = [ "1.0" ] * 40
    assert await harness.session.start() in ( "refused", "silent" )
    calls, clock                        = build_counted( harness ), SteppedClock()
    harness.session.collaborators.clock = clock
    return harness, calls, clock


def count_spawns( harness ):
    """
    Count the engine processes started.

    Ensures:
        - returns the number of `session.spawned` records
    """
    return len( harness.log.of( "session.spawned" ) )


def test_with_nothing_changed_messages_queue_and_one_compare_serves_them_all( tmp_path ):
    """
    An unchanged launch is compared once and then kept.

    Ensures:
        - twenty messages queue in order, no engine starts and one launch is built for the compare
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing test
        """
        harness, calls, _ = await hold( tmp_path )
        session           = harness.session
        assert session.is_launch_deferred() is False                          # not yet compared: the next message will
        for number in range( 20 ): assert await session.deliver( harness.message( f"m{number}" ) ) == DISPOSITION_DEFERRED
        assert len( calls ) == 1 and count_spawns( harness ) == 1
        assert [ message.text for message in harness.inbox.queue ] == [ f"m{number}" for number in range( 20 ) ]
        assert session.is_launch_deferred() is True
        await finish( harness )
    run( go() )


@pytest.mark.parametrize( "change", [ "version", "environment" ] )
def test_a_changed_version_or_launch_lifts_the_hold_and_launches_once( tmp_path, change ):
    """
    A change frees a held persona at its next message.

    Ensures:
        - exactly one engine starts and the message is written to it
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing test
        """
        harness, calls, _                    = await hold( tmp_path )
        session                              = harness.session
        harness.environment[ "SCRIPT_MODE" ] = "normal"
        if change == "version": harness.engine_versions = [ "2.0" ] * 5
        else:
            session.collaborators.build_launch = lambda conversation: replace( harness.build_launch( conversation ), environment={ "ADDED": "1" } )
        assert await session.deliver( harness.message( "freed" ) ) == DISPOSITION_WRITTEN
        assert count_spawns( harness ) == 2 and session.launch_blocked == set() and session.held_launch_digest is None
        await wait_until( lambda: len( harness.log.of( "engine.stdin" ) ) == 1 )
        assert sent( harness, 0 ).endswith( "\nfreed" )
        await finish( harness )
    run( go() )


def test_refused_again_it_is_held_again_with_one_line_and_does_not_loop( tmp_path ):
    """
    A retry that fails holds the persona on what it just tried.

    Ensures:
        - one more engine start, one more line to the manager, and the next message starts none
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing test
        """
        harness, _, _           = await hold( tmp_path )
        session, lines          = harness.session, len( harness.blocks )
        harness.engine_versions = [ "2.0" ] * 5
        assert await session.deliver( harness.message( "one" ) ) == DISPOSITION_DEFERRED
        assert count_spawns( harness ) == 2 and len( harness.blocks ) == lines + 1 and session.held_engine_version == "2.0"
        assert await session.deliver( harness.message( "two" ) ) == DISPOSITION_DEFERRED
        assert count_spawns( harness ) == 2 and len( harness.blocks ) == lines + 1
        await finish( harness )
    run( go() )


def test_a_kept_compare_is_run_again_past_its_time_or_after_a_settings_change( tmp_path ):
    """
    The kept result lasts fifteen minutes and no longer than the settings.

    Ensures:
        - inside the time no launch is built; at the time, and after a settings change, one is
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing test
        """
        harness, calls, clock                     = await hold( tmp_path )
        session, settings                         = harness.session, [ "first" ]
        session.collaborators.read_settings_stamp = lambda: settings[ -1 ]
        await session.deliver( harness.message( "a" ) )
        clock.now += 899
        await session.deliver( harness.message( "b" ) )
        assert len( calls ) == 1 and session.is_launch_deferred() is True
        clock.now += 1
        assert session.is_launch_deferred() is False
        await session.deliver( harness.message( "c" ) )
        assert len( calls ) == 2
        settings.append( "second" )
        assert session.is_launch_deferred() is False
        await session.deliver( harness.message( "d" ) )
        assert len( calls ) == 3 and count_spawns( harness ) == 1
        await finish( harness )
    run( go() )


def test_a_compare_that_fails_leaves_the_persona_held_and_says_so_once( tmp_path ):
    """
    A launch that cannot be built is not a change.

    Ensures:
        - the message queues, delivery does not raise, one record names the error and the next message does not try again
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing test
        """
        harness, _, _  = await hold( tmp_path )
        session, tries = harness.session, []

        def fail( conversation ):
            """
            Ensures:
                - counts the try and raises
            """
            tries.append( conversation )
            raise OSError( "no such checkout" )

        session.collaborators.build_launch = fail
        for name in ( "a", "b" ): assert await session.deliver( harness.message( name ) ) == DISPOSITION_DEFERRED
        assert len( tries ) == 1 and count_spawns( harness ) == 1 and session.launch_blocked == { "refused" }
        assert [ data for data in harness.log.of( "session.resume_deferred" ) if data[ "reason" ] == "compare_failed" ] == [ { "reason": "compare_failed", "error": "OSError: no such checkout" } ]
        await finish( harness )
    run( go() )


@pytest.mark.parametrize( "causes", [ { "refused", "crash_looping" }, { "silent", "quota" }, { "refused", "login" }, { "refused", "engine_vetting_failed" } ] )
def test_a_hold_with_another_cause_is_not_compared( tmp_path, causes ):
    """
    A compare never frees a persona held for something else.

    Ensures:
        - no launch is built and the causes stand
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing test
        """
        harness, calls, _              = await hold( tmp_path )
        harness.session.launch_blocked = set( causes )
        harness.engine_versions        = [ "9.0" ] * 5
        assert await harness.session.deliver( harness.message( "a" ) ) == DISPOSITION_DEFERRED
        assert calls == [] and harness.session.launch_blocked == causes
        await finish( harness )
    run( go() )


def test_a_stopping_session_makes_no_compare( tmp_path ):
    """
    Ensures:
        - a message to a session being stopped builds no launch and starts no engine
    """
    async def go():
        """Ensures: one message while stopping."""
        harness, calls, _        = await hold( tmp_path )
        harness.session.stopping = True
        assert await harness.session.deliver( harness.message( "m" ) ) == DISPOSITION_DEFERRED
        assert calls == [] and count_spawns( harness ) == 1
        harness.session.stopping = False
        await finish( harness )
    run( go() )


@pytest.mark.parametrize( "fault", [ "build", "version" ] )
def test_a_compare_that_cannot_be_made_writes_a_line_only_for_a_new_cause( tmp_path, fault ):
    """
    Ensures:
        - two such compares hold with one line, and a different cause writes its own
    """
    async def go():
        """Ensures: two compares with one cause, then one with another."""
        harness, _, clock = await hold( tmp_path )
        session           = harness.session

        def refuse( text ):
            """Ensures: a builder that raises the given words."""
            def build( conversation ):
                """Ensures: the raise."""
                raise OSError( text )
            return build

        if fault == "build": session.collaborators.build_launch = refuse( "first" )
        else:                harness.engine_versions = []
        for name in ( "a", "b" ):
            assert await session.deliver( harness.message( name ) ) == DISPOSITION_DEFERRED
            clock.now += 900
        lines = lambda: [ data for data in harness.log.of( "session.resume_deferred" ) if data[ "reason" ] == "compare_failed" ]
        assert len( lines() ) == 1 and session.launch_blocked == { "refused" } and count_spawns( harness ) == 1
        session.collaborators.build_launch = refuse( "second" )
        harness.engine_versions            = [ "1.0" ]
        await session.deliver( harness.message( "c" ) )
        assert len( lines() ) == 2
        await finish( harness )
    run( go() )
