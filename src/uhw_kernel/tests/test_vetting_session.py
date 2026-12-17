"""
Tests of the vetting check at the top of `Session.launch`: where it stands, what it answers to each kind of launch and what it leaves alone.

The session is built with the harness of `test_session.py` and a stand-in for `check_vetting`; no trial runs here.
"""
import asyncio

import pytest

from uhw_kernel import vetting
from uhw_kernel.events import SessionState
from uhw_kernel.registry import SPAWN_REASONS
from uhw_kernel.tests.test_session import Harness


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


def find_spawn( harness ):
    """Return the last `spawn` field the session wrote to its row."""
    return [ fields[ "spawn" ] for fields in harness.rows if "spawn" in fields ][ -1 ]


def build_vetted( tmp_path, answer, policy="vet", is_new=True, versions=( "9.9", ), **environment ):
    """
    Build a harness whose session asks a stand-in `check_vetting`, and record the order of what a launch looks at.

    Ensures:
        - `harness.calls` lists, in order, `read`, `check`, `build` and `shim` as the launch reaches them.
    """
    harness = Harness( tmp_path, is_new=is_new, engine_update_policy=policy, environment=environment )
    harness.calls = []
    harness.engine_versions = list( versions )
    collaborators = harness.session.collaborators
    read_version  = collaborators.read_engine_version
    build_launch  = collaborators.build_launch

    async def read():
        harness.calls.append( "read" )
        return await read_version()

    async def check( version ):
        harness.calls.append( "check" )
        harness.checked = version
        return answer

    async def shim( box=None ):
        harness.calls.append( "shim" )

    def build( conversation ):
        harness.calls.append( "build" )
        return build_launch( conversation )
    collaborators.read_engine_version, collaborators.check_vetting, collaborators.build_launch, collaborators.check_shim = read, check, build, shim
    return harness


def test_under_vet_the_check_stands_before_the_box_and_the_hook( tmp_path ):
    """The version is read and judged first; the launch is built and the hook checked after, and the version read is the one recorded."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.LAUNCH, "", "9.9" ), is_new=False )
        await harness.session.start()
        assert harness.calls == [ "read", "check", "build", "shim" ] and harness.checked == "9.9"
        assert harness.log.of( "session.spawned" )[ 0 ][ "engine_version" ] == "9.9"
        await harness.session.stop()
    run( go() )


def test_under_trust_the_order_stays_as_it_was_and_nothing_is_checked( tmp_path ):
    """Under `trust` the launch is built and the hook checked, then the version is read; `check_vetting` is never called."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.REFUSE, "hook_silent", "9.9" ), policy="trust", is_new=False )
        await harness.session.start()
        assert harness.calls == [ "build", "shim", "read" ] and not hasattr( harness, "checked" )
        assert harness.session.state == SessionState.idle and not harness.session.launch_blocked
        await harness.session.stop()
    run( go() )


def test_a_session_given_no_check_runs_none_under_vet( tmp_path ):
    """The trial's own session is built with `check_vetting=None` and passes through the launch unchecked."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.REFUSE, "hook_silent", "9.9" ), is_new=False )
        harness.session.collaborators.check_vetting = None
        await harness.session.start()
        assert harness.calls == [ "build", "shim", "read" ]
        await harness.session.stop()
    run( go() )


def test_a_stored_refusal_closes_a_new_persona_and_starts_nothing( tmp_path ):
    """A new persona on a refused version is closed with `engine_vetting_failed`; the launch is neither built nor probed."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.REFUSE, "hook_silent", "9.9" ) )
        await harness.session.start()
        assert harness.calls == [ "read", "check" ] and harness.session.process is None
        assert harness.session.state == SessionState.closed
        assert find_spawn( harness ) == { "status": "failed", "reason": "engine_vetting_failed" }
        assert harness.log.of( "session.launch_refused" ) and "hook_silent" in harness.log.of( "session.launch_refused" )[ 0 ][ "error" ]
    run( go() )


def test_a_stored_refusal_holds_an_existing_persona_with_its_message_kept( tmp_path ):
    """An existing persona is held with the cause `engine_vetting_failed`; the deferral is recorded and its manager told once."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.REFUSE, "hook_silent", "9.9" ), is_new=False )
        await harness.session.start()
        assert harness.calls == [ "read", "check" ] and harness.session.launch_blocked == { "engine_vetting_failed" }
        assert harness.session.state == SessionState.idle and harness.log.of( "session.resume_deferred" )[ 0 ][ "reason" ] == "engine_vetting_failed"
        assert len( harness.blocks ) == 1 and "9.9" in harness.blocks[ 0 ][ 1 ] and "hook_silent" in harness.blocks[ 0 ][ 1 ]
        assert await harness.session.deliver( harness.message( "hello" ) ) == "deferred"
        assert [ message.text for message in harness.inbox.queue ] == [ "hello" ]
    run( go() )


@pytest.mark.parametrize( "cause", sorted( vetting.UNFINISHED_SPAWN_REASONS ) )
def test_each_cause_that_ends_a_trial_gives_a_new_persona_its_word_on_the_row( tmp_path, cause ):
    """A new persona whose trial could not finish is closed with the word of its cause, one of the eight, and the row says so."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.UNFINISHED, cause, "9.9" ) )
        await harness.session.start()
        word = vetting.UNFINISHED_SPAWN_REASONS[ cause ]
        assert word in SPAWN_REASONS and harness.session.state == SessionState.closed and harness.session.process is None
        assert find_spawn( harness )[ "status" ] == "failed" and find_spawn( harness )[ "reason" ] == word
    run( go() )


def test_an_unfinished_trial_holds_an_existing_persona_as_unfinished( tmp_path ):
    """An existing persona is held as `engine_vetting_unfinished`, its message kept, and nothing is stored by the session."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.UNFINISHED, "time_limit", "9.9" ), is_new=False )
        await harness.session.start()
        assert harness.session.launch_blocked == { "engine_vetting_unfinished" } and harness.session.process is None
        assert harness.log.of( "session.resume_deferred" )[ 0 ][ "reason" ] == "engine_vetting_unfinished"
        assert "could not finish" in harness.blocks[ 0 ][ 1 ]
    run( go() )


def test_a_launch_with_no_version_is_a_trial_that_could_not_finish( tmp_path ):
    """`--version` giving nothing is an unfinished run: a new persona closes with `engine_refused`, an existing one is held, and no check is asked."""
    async def go():
        new = build_vetted( tmp_path / "new", vetting.VettingAnswer( vetting.LAUNCH, "", "" ), versions=() ) if ( tmp_path / "new" ).mkdir() is None else None
        await new.session.start()
        assert new.calls == [ "read" ] and find_spawn( new ) == { "status": "failed", "reason": "engine_refused" }
        ( tmp_path / "old" ).mkdir()
        old = build_vetted( tmp_path / "old", vetting.VettingAnswer( vetting.LAUNCH, "", "" ), is_new=False, versions=() )
        await old.session.start()
        assert old.calls == [ "read" ] and old.session.launch_blocked == { "engine_vetting_unfinished" }
    run( go() )


def test_a_vetting_hold_and_another_hold_lift_alone( tmp_path ):
    """A vetting hold beside a crash-loop hold: lifting one leaves the other, and the engine starts when none is left."""
    async def go():
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.UNFINISHED, "time_limit", "9.9" ), is_new=False )
        await harness.session.start()
        harness.session.launch_blocked.add( "crash_looping" )
        assert await harness.session.allow_launch( "engine_vetting_unfinished" ) is True and harness.session.launch_blocked == { "crash_looping" }
        assert await harness.session.allow_launch( "crash_looping" ) is True and not harness.session.launch_blocked
    run( go() )
