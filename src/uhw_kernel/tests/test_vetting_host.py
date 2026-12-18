"""
Tests of the host's vetting: the cache at a launch.

The one `--version` of a spawn, the engine's lock and the damaged file.
A whole spawn runs on the harness of `test_persona_host.py` with the policy set to `vet`.
A program file installed on `PATH` and a stand-in for the trial.
Which section Z builds.
Each kernel has its own file under its own home.
"""
import asyncio
import json
from dataclasses import replace
from pathlib import Path

import pytest

from uhw_kernel import vetting
from uhw_kernel.tests.fakes.program_support import install_program, read_program_key, replace_program
from uhw_kernel.tests.test_persona_host import Kit

VERSION = "1.5.22-fake"
PASS    = vetting.TrialOutcome( vetting.PASSED, tools={ "granted": [], "reported": [], "not_delivered": [], "unexpected": [] } )


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


class Vetted:
    """
    A kit under `vet`, with an `agy` program file on `PATH`.

    And a counted stand-in for the trial.
    """

    def __init__( self, tmp_path, monkeypatch, outcome=PASS ):
        """Build the kit, install the program, and point the host's trial at `run_trial`."""
        self.programs = tmp_path / "bin"
        self.programs.mkdir()
        install_program( self.programs, "agy", VERSION, 1_000_000 )
        monkeypatch.setenv( "PATH", str( self.programs ) )
        self.kit = Kit( tmp_path )
        self.kit.host.session_settings = replace( self.kit.host.session_settings, engine_update_policy="vet" )
        self.kit.host.run_trial = self.run_trial
        self.trials, self.outcome, self.gate = [], outcome, None
        self.path = vetting.find_vetted_engines_path( self.kit.host.home )

    async def run_trial( self, engine, version, key, model=None ):
        """
        Count the trial, wait on `gate` when a test set one.

        And return the outcome the test set.
        """
        self.trials.append( ( engine, version ) )
        if self.gate is not None: await self.gate.wait()
        return self.outcome

    def write_entry( self, entry, version=VERSION ):
        """Write a vetted-versions file holding one entry for `agy`."""
        Path( self.path ).parent.mkdir( parents=True, exist_ok=True )
        Path( self.path ).write_text( json.dumps( { "agy": { version: entry } } ), encoding="utf-8" )

    def read_entry( self, version=VERSION ):
        """Return the stored entry of a version."""
        return json.loads( Path( self.path ).read_text( encoding="utf-8" ) )[ "agy" ][ version ]


def test_vetting_1_an_unchanged_program_file_runs_no_version_and_no_trial( tmp_path, monkeypatch ):
    """
    A whole spawn on a judged entry with the file's key reads no `--version`.

    And runs no trial.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.write_entry( { "verdict": "passed", **read_program_key( vetted.programs, "agy" ) } )
        async with vetted.kit.client() as client:
            persona_id = await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert vetted.kit.versions_read == [] and vetted.trials == []
            assert vetted.kit.registry.get_row( persona_id ).spawn == { "status": "spawned" }
            await vetted.kit.stop_all()
    run( go() )


def test_vetting_2_an_unseen_version_runs_one_version_read_and_one_trial_through_a_whole_spawn( tmp_path, monkeypatch ):
    """
    The spawn reads `--version` exactly once, runs one trial.

    Stores its verdict with the program's key and starts the engine.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            persona_id = await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert vetted.kit.versions_read == [ "agy" ] and vetted.trials == [ ( "agy", VERSION ) ]
            entry = vetted.read_entry()
            assert entry[ "verdict" ] == "passed" and entry[ "program_path" ] == read_program_key( vetted.programs, "agy" )[ "program_path" ]
            assert vetted.kit.registry.get_row( persona_id ).spawn == { "status": "spawned" }
            await vetted.kit.stop_all()
    run( go() )


def test_vetting_3_a_refused_version_is_stored_and_a_second_start_runs_no_second_trial( tmp_path, monkeypatch ):
    """
    A refusal closes the new persona with `engine_vetting_failed`.

    The next spawn is refused from the entry, with no trial and no `--version`.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( vetting.REFUSED, "hook_silent", "the tool gate was not asked" ) )
        async with vetted.kit.client() as client:
            first = await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert vetted.kit.registry.get_row( first ).spawn[ "reason" ] == "engine_vetting_failed" and vetted.read_entry()[ "cause" ] == "hook_silent"
            versions_before = len( vetted.kit.versions_read )
            second = await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert vetted.kit.registry.get_row( second ).spawn[ "reason" ] == "engine_vetting_failed"
            assert len( vetted.trials ) == 1 and len( vetted.kit.versions_read ) == versions_before
    run( go() )


def test_a_changed_program_file_reporting_a_judged_version_keeps_its_verdict( tmp_path, monkeypatch ):
    """
    The carried clause of the entry's layout: the verdict stays.

    The key is rewritten, no trial runs, and the next launch reads no `--version`.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.write_entry( { "verdict": "refused", "cause": "hook_silent", **read_program_key( vetted.programs, "agy" ) } )
        async with vetted.kit.client() as client:
            persona_id = await vetted.kit.spawn( client )               # a spawn on the old key, closed on the refusal; it makes the row the reads below name
            await vetted.kit.finish()
            vetted.kit.versions_read.clear()
            replace_program( vetted.programs, "agy", VERSION, 2_000_000 )
            new_key = read_program_key( vetted.programs, "agy" )
            assert await vetted.kit.host.read_launch_engine_version( persona_id, "agy" ) == VERSION
            entry = vetted.read_entry()
            assert vetted.kit.versions_read == [ "agy" ] and vetted.trials == []
            assert entry[ "verdict" ] == "refused" and entry[ "cause" ] == "hook_silent"
            assert ( entry[ "program_inode" ], entry[ "program_modified_time" ] ) == ( new_key[ "program_inode" ], new_key[ "program_modified_time" ] )
            assert await vetted.kit.host.read_launch_engine_version( persona_id, "agy" ) == VERSION
            assert vetted.kit.versions_read == [ "agy" ]                  # the next launch is answered from the entry
    run( go() )


def test_a_trial_that_gave_no_verdict_stores_nothing_and_the_next_launch_tries_again( tmp_path, monkeypatch ):
    """
    Nothing is stored for an unfinished trial.

    A new persona is closed with the cause's word, and a later spawn runs a new trial.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( None, "no_shell_call" ) )
        async with vetted.kit.client() as client:
            first = await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert vetted.kit.registry.get_row( first ).spawn[ "reason" ] == "engine_refused" and not Path( vetted.path ).exists()
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert len( vetted.trials ) == 2
    run( go() )


def test_a_hung_trial_gives_no_verdict_at_its_limit_and_stores_nothing( tmp_path, monkeypatch ):
    """
    The limit is a parameter a test sets; a trial that never ends is cut at it.

    Answers `time_limit` and stores nothing.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.gate = asyncio.Event()
        vetted.kit.host.trial_limit_seconds = 0.05
        answer = await vetted.kit.host.check_vetting( "agy", VERSION )
        assert ( answer.answer, answer.cause ) == ( "unfinished", "time_limit" ) and not Path( vetted.path ).exists()
    run( go() )


def test_two_launches_at_once_on_an_unseen_version_run_one_trial_and_both_read_its_entry( tmp_path, monkeypatch ):
    """The engine's lock lets one trial run; the waiter reads the entry the first run wrote."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.gate = asyncio.Event()
        first  = asyncio.ensure_future( vetted.kit.host.check_vetting( "agy", VERSION ) )
        second = asyncio.ensure_future( vetted.kit.host.check_vetting( "agy", VERSION ) )
        await asyncio.sleep( 0.05 )
        assert len( vetted.trials ) == 1
        vetted.gate.set()
        answers = await asyncio.gather( first, second )
        assert [ answer.answer for answer in answers ] == [ "launch", "launch" ] and len( vetted.trials ) == 1
    run( go() )


def test_waiters_behind_a_trial_with_no_verdict_take_its_answer_and_a_later_launch_runs_a_new_one( tmp_path, monkeypatch ):
    """
    N waiters cause one trial and take its unfinished answer.

    A launch arriving after the trial has ended runs a new trial.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( None, "time_limit" ) )
        vetted.gate = asyncio.Event()
        launches = [ asyncio.ensure_future( vetted.kit.host.check_vetting( "agy", VERSION ) ) for _ in range( 4 ) ]
        await asyncio.sleep( 0.05 )
        vetted.gate.set()
        answers = await asyncio.gather( *launches )
        assert len( vetted.trials ) == 1 and [ ( answer.answer, answer.cause ) for answer in answers ] == [ ( "unfinished", "time_limit" ) ] * 4
        await vetted.kit.host.check_vetting( "agy", VERSION )
        assert len( vetted.trials ) == 2
    run( go() )


def test_an_engine_with_a_trial_running_does_not_hold_another_engine_back( tmp_path, monkeypatch ):
    """One lock for each engine name: a trial of one engine leaves a launch of another free."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.gate = asyncio.Event()
        slow = asyncio.ensure_future( vetted.kit.host.check_vetting( "agy", VERSION ) )
        await asyncio.sleep( 0.05 )
        assert "agy" in vetted.kit.host.engine_locks and vetted.kit.host.engine_locks[ "agy" ].locked()
        assert vetted.kit.host.engine_locks.setdefault( "jetski", asyncio.Lock() ).locked() is False
        vetted.gate.set()
        await slow
    run( go() )


def test_a_waiter_reads_the_entry_before_it_takes_the_lock( tmp_path, monkeypatch ):
    """
    A launch on a version whose verdict is stored needs nothing from the lock.

    Though another trial holds it.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.write_entry( { "verdict": "passed" } )
        async with vetted.kit.host.engine_locks.setdefault( "agy", asyncio.Lock() ):
            answer = await asyncio.wait_for( vetted.kit.host.check_vetting( "agy", VERSION ), timeout=1 )
        assert answer.answer == "launch" and vetted.trials == []
    run( go() )


def test_a_version_needing_a_trial_with_no_trial_built_fails_loudly( tmp_path, monkeypatch ):
    """
    A host given no trial raises for an unseen version.

    And never takes silence for a pass.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        vetted.kit.host.run_trial = None
        with pytest.raises( RuntimeError ): await vetted.kit.host.check_vetting( "agy", VERSION )
    run( go() )


def test_a_damaged_file_is_a_run_that_could_not_finish_and_writes_nothing( tmp_path, monkeypatch ):
    """
    A file that is not a JSON object answers unfinished (`record_unreadable`).

    Is left as it is, and runs no trial.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        Path( vetted.path ).parent.mkdir( parents=True )
        Path( vetted.path ).write_text( "[1, 2", encoding="utf-8" )
        answer = await vetted.kit.host.check_vetting( "agy", VERSION )
        assert ( answer.answer, answer.cause ) == ( "unfinished", "record_unreadable" ) and vetted.trials == []
        assert Path( vetted.path ).read_text( encoding="utf-8" ) == "[1, 2"
    run( go() )


def test_the_damaged_file_gets_one_card_for_each_state_and_the_ruled_sentence( tmp_path, monkeypatch ):
    """
    Two launches that meet one damaged state post one card.

    A new damage (another modified time) posts another; the sentence is the ruled one.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        Path( vetted.path ).parent.mkdir( parents=True )
        Path( vetted.path ).write_text( "[1, 2", encoding="utf-8" )
        host = vetted.kit.host
        await host.check_vetting( "agy", VERSION )
        await host.check_vetting( "agy", VERSION )
        assert len( vetted.kit.cards ) == 1
        assert vetted.kit.cards[ 0 ][ "message" ] == ( f"The record of vetted engine versions cannot be read: {vetted.path}. No engine starts until it is repaired or moved aside; "
                                                       "a held persona tries again at its next message." )
        assert vetted.kit.cards[ 0 ][ "priority" ] == "high"
        Path( vetted.path ).write_text( "{", encoding="utf-8" )
        import os; os.utime( vetted.path, ( 3_000_000, 3_000_000 ) )
        await host.check_vetting( "agy", VERSION )
        assert len( vetted.kit.cards ) == 2
    run( go() )


def test_a_path_that_cannot_be_examined_is_a_run_that_could_not_finish( tmp_path, monkeypatch ):
    """
    A parent of the file that is a plain file makes the path unexaminable.

    The answer is unfinished and nothing is written.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        Path( vetted.path ).parent.parent.mkdir( parents=True )
        Path( vetted.path ).parent.write_text( "not a folder", encoding="utf-8" )
        answer = await vetted.kit.host.check_vetting( "agy", VERSION )
        assert ( answer.answer, answer.cause ) == ( "unfinished", "record_unreadable" ) and vetted.trials == []
    run( go() )


def test_a_damaged_file_is_not_read_under_trust_and_a_repaired_file_answers( tmp_path, monkeypatch ):
    """
    Under `trust` a spawn never reads the file.

    After a repair under `vet` the same check answers from the entry.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        Path( vetted.path ).parent.mkdir( parents=True )
        Path( vetted.path ).write_text( "[1, 2", encoding="utf-8" )
        vetted.kit.host.session_settings = replace( vetted.kit.host.session_settings, engine_update_policy="trust" )
        async with vetted.kit.client() as client:
            persona_id = await vetted.kit.spawn( client )
            await vetted.kit.finish()
            assert vetted.kit.registry.get_row( persona_id ).spawn == { "status": "spawned" } and vetted.kit.cards == [] and vetted.trials == []
            await vetted.kit.stop_all()
        vetted.write_entry( { "verdict": "passed" } )
        assert ( await vetted.kit.host.check_vetting( "agy", VERSION ) ).answer == "launch"
    run( go() )
