"""
Tests of how long a trial may take and what it does not hold up.

A spawn's reply never waits for vetting, two spawns at once share one trial, and a launch goes on once the verdict is stored.
The limit of the trial is an argument of the host: these tests set it above two hundred seconds and move a faked clock.
"""
import asyncio
import time

from uhw_kernel import kernel_clock
from uhw_kernel.tests.test_vetting_host import Vetted
from uhw_kernel.tests.test_vetting_trial import Trialled

START = 1_800_000_000.0


class FakeClock:
    """
    A clock a test moves.

    `time` and `monotonic` start together and advance by what the test says.
    """

    def __init__( self, seconds=START ):
        """Start at `seconds`."""
        self.seconds = seconds

    def time( self ):
        """Return the faked time."""
        return self.seconds

    def monotonic( self ):
        """Return the faked monotonic reading, the same figure."""
        return self.seconds

    def advance( self, seconds ):
        """Move the clock on."""
        self.seconds += seconds


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


def test_contract_8_a_spawn_whose_vetting_takes_two_hundred_seconds_replies_at_once( tmp_path, monkeypatch ):
    """
    The reply to the spawn comes inside two seconds while the trial runs on a faked clock.

    The limit is set above two hundred seconds; the row stays provisioning and then starts when the verdict is stored.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        clock  = FakeClock()
        vetted.kit.host.clock               = clock
        vetted.kit.host.trial_limit_seconds = 300
        vetted.gate                         = asyncio.Event()
        async with vetted.kit.client() as client:
            began      = time.monotonic()
            persona_id = await vetted.kit.spawn( client )
            assert time.monotonic() - began < 2
            while not vetted.trials: await asyncio.sleep( 0.01 )
            assert vetted.kit.registry.get_row( persona_id ).state == "provisioning"
            clock.advance( 200 )
            vetted.gate.set()
            await vetted.kit.finish()
            assert vetted.kit.registry.get_row( persona_id ).spawn == { "status": "spawned" }
            assert vetted.read_entry()[ "vetted_at" ] == kernel_clock.format_time( START + 200, vetted.kit.host.get_zone() )
            await vetted.kit.stop_all()
    run( go() )


def test_vetting_5_two_spawns_at_once_on_an_unseen_version_run_one_trial_and_both_reply_in_two_seconds( tmp_path, monkeypatch ):
    """Both replies come inside two seconds and the second spawn takes the first one's entry."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.gate = asyncio.Event()
        async with vetted.kit.client() as client:
            began = time.monotonic()
            first, second = await asyncio.gather( vetted.kit.spawn( client ), vetted.kit.spawn( client ) )
            assert time.monotonic() - began < 2
            await asyncio.sleep( 0.2 )
            assert len( vetted.trials ) == 1
            vetted.gate.set()
            await vetted.kit.finish()
            assert [ vetted.kit.registry.get_row( persona_id ).spawn for persona_id in ( first, second ) ] == [ { "status": "spawned" } ] * 2
            assert len( vetted.trials ) == 1
            await vetted.kit.stop_all()
    run( go() )


def test_a_spawn_goes_on_when_the_verdict_is_stored_while_the_probe_still_runs( tmp_path, monkeypatch ):
    """The persona starts before the probe ends: only the engine's lock is held by the probe."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "IGNORED" } )
        trialled.kit.host.probe_limit_seconds = 2.0
        gate = asyncio.ensure_future( trialled.watch_gate() )
        async with trialled.kit.client() as client:
            persona_id = await trialled.kit.spawn( client )
            while trialled.kit.registry.get_row( persona_id ).spawn != { "status": "spawned" }: await asyncio.sleep( 0.02 )
            assert trialled.kit.host.engine_locks[ "agy" ].locked()
            await trialled.finish()
            await trialled.kit.stop_all()
        gate.cancel()
        assert trialled.read_entry()[ "protocol_interrupt" ] == "ignored"
    run( go() )
