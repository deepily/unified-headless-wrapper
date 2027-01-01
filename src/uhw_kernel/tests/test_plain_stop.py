"""
The plain stop's one sequencer, its bound and its waits.

`stop_every_session` stops every live session at once through `stop_for_kernel`.
Each gets `kernel stop drain seconds` less the time since the stop began.
`Session.stop` takes the stop's two waits, `kernel stop grace seconds` twice, as arguments.
The sessions are real `Session` objects on the scripted fake engine (`test_session.Harness`).
The host is a stand-in that hands each one its stop.
"""
import asyncio
import time
import types

from uhw_kernel.kernel_service import stop_every_session
from uhw_kernel.tests.test_session import Harness, run


class SessionsHost:
    """
    A persona host stand-in over real sessions.

    Its `stop_for_kernel` calls `Session.stop` by `kernel_stop`, as the host's own does.
    """
    def __init__( self, harnesses ):
        """
        Requires:
            - harnesses maps a persona id to a started `Harness`

        Ensures:
            - `sessions` maps each persona id to its session
            - `given` collects ( persona_id, drain_seconds, grace_seconds ) for each stop
        """
        self.harnesses = harnesses
        self.sessions  = { persona_id: harness.session for persona_id, harness in harnesses.items() }
        self.given     = []

    async def stop_for_kernel( self, row, drain_seconds, grace_seconds ):
        """
        Stop one session as the kernel's stop does.

        Ensures:
            - records what the stop was given and returns the session's own stop outcome, both waits being the grace
        """
        self.given.append( ( row.persona_id, drain_seconds, grace_seconds ) )
        return await self.sessions[ row.persona_id ].stop( by="kernel_stop", drain_seconds=drain_seconds, term_seconds=grace_seconds,
                                                            kill_seconds=grace_seconds )


def build_registry():
    """Ensures: a registry stand-in whose `get_row` returns a row naming the persona id."""
    return types.SimpleNamespace( get_row=lambda persona_id: types.SimpleNamespace( persona_id=persona_id ) )


def build_runtime( drain_seconds, grace_seconds ):
    """Ensures: the two stop settings of a RuntimeSettings."""
    return types.SimpleNamespace( stop_drain_seconds=drain_seconds, stop_grace_seconds=grace_seconds )


async def start_busy( tmp_path, name, environment=None ):
    """
    Start a session on the scripted engine and leave it in a turn that never ends on its own.

    Ensures:
        - returns the harness, its session busy on a `quiet` turn
    """
    folder = tmp_path / name
    folder.mkdir()
    harness = Harness( folder, environment=environment )
    await harness.session.start()
    await harness.session.deliver( harness.message( "quiet" ) )
    return harness


def test_g2_two_busy_engines_are_stopped_inside_one_bound_and_not_two( tmp_path ):
    """
    Verify the plain stop drains every busy session at once, not one after the other.

    Ensures:
        - two sessions held in a turn are both `cut` at a drain of 0.6 s, each closed by its grace of 0.2 s
        - the whole stop takes less than two drains: one bound, not two
    """
    async def go():
        """Ensures: the two outcomes and the stop's length, as asserted above."""
        host  = SessionsHost( { "aaaa0001": await start_busy( tmp_path, "a" ), "aaaa0002": await start_busy( tmp_path, "b" ) } )
        began = time.monotonic()
        outcomes = await stop_every_session( host, build_registry(), build_runtime( 0.6, 0.2 ), began )
        return outcomes, time.monotonic() - began

    outcomes, elapsed = run( go() )
    assert outcomes == [ "cut", "cut" ]
    assert 0.6 <= elapsed < 1.2, elapsed


def test_g2_every_busy_engines_bound_is_counted_from_the_stops_beginning():
    """
    Verify each session is given the drain less the time spent since the stop began.

    The drain left is never below nought, and the grace is passed as set.
    """
    async def go( spent ):
        """Ensures: what each stop was given when the stop began `spent` seconds ago."""
        given = []

        async def stop_for_kernel( row, drain_seconds, grace_seconds ):
            """Ensures: records what the stop was given and drains."""
            given.append( ( row.persona_id, drain_seconds, grace_seconds ) )
            return "drained"
        host = types.SimpleNamespace( sessions={ "aaaa0001": object(), "aaaa0002": object() }, stop_for_kernel=stop_for_kernel )
        assert await stop_every_session( host, build_registry(), build_runtime( 180, 10 ), time.monotonic() - spent ) == [ "drained", "drained" ]
        return given

    given = run( go( 30 ) )
    assert [ ( persona_id, grace ) for persona_id, _, grace in given ] == [ ( "aaaa0001", 10 ), ( "aaaa0002", 10 ) ]
    assert all( 149 <= drain <= 150 for _, drain, _ in given ), given
    assert [ drain for _, drain, _ in run( go( 400 ) ) ] == [ 0.0, 0.0 ]


def test_g2_an_engine_that_outlives_both_waits_is_killed_after_two_graces_and_counted_killed( tmp_path ):
    """
    Verify the kernel's two waits replace `persona stop`'s fixed ones.

    The scripted engine ignores SIGTERM and ends only by SIGKILL; the harness's own `persona stop` waits are 0.3 s each.

    Ensures:
        - the outcome is `killed` and the engine's exit is expected, by signal 9
        - the stop took the drain and two graces of 0.5 s, more than the drain and `persona stop`'s two waits of 0.3 s
        - `session.stopped` is by `kernel_stop`
    """
    async def go():
        """Ensures: ( outcomes, the stop's length, the harness )."""
        harness = await start_busy( tmp_path, "a", environment={ "SCRIPT_IGNORE_TERM": "1" } )
        host    = SessionsHost( { "aaaa0001": harness } )
        began   = time.monotonic()
        outcomes = await stop_every_session( host, build_registry(), build_runtime( 0.2, 0.5 ), began )
        return outcomes, time.monotonic() - began, harness

    outcomes, elapsed, harness = run( go() )
    assert outcomes == [ "killed" ]
    assert elapsed >= 0.2 + 2 * 0.5, elapsed
    exited = harness.log.of( "session.exited" )[ 0 ]
    assert exited[ "expected" ] is True and exited[ "signal" ] == 9
    assert harness.log.of( "session.stopped" )[ 0 ][ "by" ] == "kernel_stop"


def test_g2_persona_stop_keeps_its_own_fixed_waits_when_no_wait_is_passed( tmp_path ):
    """
    Verify `Session.stop` with no waits uses `persona stop`'s fixed numbers.

    They are 0.3 s each on the harness.
    So an engine ignoring SIGTERM is killed well inside the kernel's longer waits.
    """
    async def go():
        """Ensures: ( outcome, the stop's length )."""
        harness = await start_busy( tmp_path, "a", environment={ "SCRIPT_IGNORE_TERM": "1" } )
        began   = time.monotonic()
        outcome = await harness.session.stop( by="cli" )
        return outcome, time.monotonic() - began

    outcome, elapsed = run( go() )
    assert outcome == "killed" and 0.6 <= elapsed < 1.0, elapsed


def test_g2_a_stop_with_no_live_session_stops_nothing():
    """Verify a kernel with no session ends its drain at once with no outcome."""
    host = types.SimpleNamespace( sessions={}, stop_for_kernel=None )
    assert asyncio.run( stop_every_session( host, build_registry(), build_runtime( 180, 10 ), time.monotonic() ) ) == []


async def start_idle( tmp_path, name, environment=None ):
    """
    Start a session on the scripted engine and leave it idle, with no turn begun.

    Ensures:
        - returns the harness, its session idle
    """
    folder = tmp_path / name
    folder.mkdir()
    harness = Harness( folder, environment=environment )
    await harness.session.start()
    return harness


def test_row_291_a_cut_turn_is_stopped_in_turn( tmp_path ):
    """
    Verify a busy engine still in its turn at the drain's end is cut and marked in its turn.

    Ensures:
        - the outcome is `cut` and the session's `stopped_in_turn` is True
    """
    async def go():
        """Ensures: ( outcome, the session's mark )."""
        harness = await start_busy( tmp_path, "a" )
        outcome = await harness.session.stop( by="kernel_stop", drain_seconds=0.2, term_seconds=0.2, kill_seconds=0.2 )
        return outcome, harness.session.stopped_in_turn, harness.log.of( "session.stopped" )[ 0 ][ "stopped_in_turn" ]

    assert run( go() ) == ( "cut", True, True )


def test_row_385_a_busy_engine_cut_with_no_drain_left_is_stopped_in_turn( tmp_path ):
    """
    Verify a busy engine stopped with a drain of nought is cut and marked in its turn.

    Ensures:
        - the outcome is `cut`, and the session's mark and the `session.stopped` record both read True
    """
    async def go():
        """Ensures: ( outcome, the session's mark, the record's mark )."""
        harness = await start_busy( tmp_path, "a" )
        outcome = await harness.session.stop( by="kernel_stop", drain_seconds=0.0, term_seconds=0.2, kill_seconds=0.2 )
        return outcome, harness.session.stopped_in_turn, harness.log.of( "session.stopped" )[ 0 ][ "stopped_in_turn" ]

    assert run( go() ) == ( "cut", True, True )


def test_row_291_a_cut_turn_that_then_needs_the_kill_signal_is_killed_and_still_stopped_in_turn( tmp_path ):
    """
    Verify a cut turn that then needs SIGKILL keeps the mark of a cut turn.

    Ensures:
        - the outcome is `killed` and the session's `stopped_in_turn` is True
    """
    async def go():
        """Ensures: ( outcome, the session's mark )."""
        harness = await start_busy( tmp_path, "a", environment={ "SCRIPT_IGNORE_TERM": "1" } )
        outcome = await harness.session.stop( by="kernel_stop", drain_seconds=0.2, term_seconds=0.2, kill_seconds=0.2 )
        return outcome, harness.session.stopped_in_turn

    assert run( go() ) == ( "killed", True )


def test_row_291_an_idle_engine_that_needs_the_kill_signal_is_killed_and_not_stopped_in_turn( tmp_path ):
    """
    Verify an idle engine that outlives SIGTERM is killed with no mark of a cut turn.

    Ensures:
        - the outcome is `killed`, by signal 9, and the session's `stopped_in_turn` is False
    """
    async def go():
        """Ensures: ( outcome, the session's mark, the harness )."""
        harness = await start_idle( tmp_path, "a", environment={ "SCRIPT_IGNORE_TERM": "1", "SCRIPT_HOLD_AFTER_STDIN": "1" } )
        outcome = await harness.session.stop( by="kernel_stop", drain_seconds=0.2, term_seconds=0.2, kill_seconds=0.2 )
        return outcome, harness.session.stopped_in_turn, harness

    outcome, in_turn, harness = run( go() )
    assert ( outcome, in_turn ) == ( "killed", False )
    assert harness.log.of( "session.exited" )[ 0 ][ "signal" ] == 9


def test_row_291_an_idle_engine_that_closes_on_its_stdin_is_drained_and_not_stopped_in_turn( tmp_path ):
    """Verify an idle engine that ends at stdin's close is drained with no mark of a cut turn."""
    async def go():
        """Ensures: ( outcome, the session's mark )."""
        harness = await start_idle( tmp_path, "a" )
        outcome = await harness.session.stop( by="kernel_stop", drain_seconds=0.2, term_seconds=0.2, kill_seconds=0.2 )
        return outcome, harness.session.stopped_in_turn

    assert run( go() ) == ( "drained", False )


class MarkingSession:
    """A session stand-in whose stop gives a set outcome and a set mark of a cut turn."""
    def __init__( self, outcome, stopped_in_turn ):
        """Ensures: the stop returns `outcome` and then shows the mark, False before it."""
        self.outcome, self.mark, self.stopped_in_turn = outcome, stopped_in_turn, False

    def stop_now( self ):
        """Ensures: the mark is set as the session's own stop sets it, and the outcome is returned."""
        self.stopped_in_turn = self.mark
        return self.outcome


def test_row_291_the_kernel_stop_writes_the_sessions_mark_on_the_row_not_one_read_from_the_outcome():
    """
    Verify the kernel stop writes the session's mark on the row, not the outcome's.

    Ensures:
        - cut: True; cut then killed: True; idle then killed: False; drained: False
    """
    from uhw_kernel.persona_host import PersonaHost

    async def go( outcome, mark ):
        """Ensures: ( returned outcome, the fields written on the row )."""
        written = {}
        session = MarkingSession( outcome, mark )

        async def stop_session( row, by, drain_seconds=0, grace_seconds=None ):
            """Ensures: stops the stand-in session and drops it, as the host's own does."""
            host.sessions.pop( row.persona_id )
            return session.stop_now()
        registry = types.SimpleNamespace( update_row=lambda persona_id, fields: written.update( fields ) )
        host     = types.SimpleNamespace( sessions={ "aaaa0001": session }, stop_session=stop_session, registry=registry,
                                          clock=types.SimpleNamespace( time=lambda: 5.0 ) )
        row      = types.SimpleNamespace( persona_id="aaaa0001", state="busy", resume_reason=None, dismiss=None )
        returned = await PersonaHost.stop_for_kernel( host, row, 1, 1 )
        return returned, written

    for outcome, mark in ( ( "cut", True ), ( "killed", True ), ( "killed", False ), ( "drained", False ) ):
        returned, written = run( go( outcome, mark ) )
        assert returned == outcome and written[ "stopped_in_turn" ] is mark, ( outcome, mark, written )
        assert written[ "state" ] == "idle" and written[ "process_id" ] is None and written[ "resume_reason" ] == "kernel_restart"


def test_row_365_a_stop_of_an_idle_session_records_that_no_turn_was_cut( tmp_path ):
    """Ensures: `session.stopped` carries `stopped_in_turn` False, as the session's own mark is."""
    async def go():
        """Ensures: ( the mark, the record's word )."""
        harness = await start_idle( tmp_path, "a" )
        await harness.session.stop( by="kernel_stop", drain_seconds=0.2, term_seconds=0.2, kill_seconds=0.2 )
        return harness.session.stopped_in_turn, harness.log.of( "session.stopped" )[ 0 ][ "stopped_in_turn" ]

    assert run( go() ) == ( False, False )
