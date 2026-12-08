"""
The twenty-one tests of the reference module for rows 264 and 287.

They are Lifecycle-9's first part, copied with docstrings added and no assertion changed. The fake service manager answers the
two commands as systemd 249 was measured to answer them on the test VM.
"""
import subprocess
import types
import unittest

from uhw_kernel.capacity import build_scope_command
from uhw_kernel.scope_ending import ( COMMAND_SECONDS, FOUND_AT_LAUNCH, FOUND_AT_START, build_end_commands, build_scope_ended_record,
                                      build_scope_name, end_scopes_at_start, find_rows_not_taken_back, free_scope_before_launch, free_scope_name,
                                      run_scope_command )


class FakeServiceManager:
    """Holds the scopes that live; answers the two commands as systemd 249 was measured to."""

    def __init__( self, living=(), unreachable=False ):
        """
        Hold the living scopes.

        Ensures:
            - the living scopes are `living`; no call is recorded; `unreachable` answers every command with None
        """
        self.living, self.calls, self.unreachable = set( living ), [], unreachable

    def run( self, argv, seconds ):
        """
        Answer one command as the service manager does.

        Ensures:
            - `kill` of a living scope ends it and returns 0; of a name with no scope returns 1
            - `stop` returns 5, "not loaded", since a killed scope is already collected
            - an unreachable manager returns None
        """
        self.calls.append( ( tuple( argv ), seconds ) )
        if self.unreachable: return None
        name = argv[ -1 ]
        if argv[ 2 ] == "kill":
            if name not in self.living: return 1
            self.living.discard( name )
            return 0
        return 5


class TestNames( unittest.TestCase ):
    """The scope's name and the two commands."""

    def test_scope_name_is_the_launch_name( self ):
        """Ensures: the name carries the prefix, the identifier and `.scope`."""
        self.assertEqual( build_scope_name( "0a1b2c3d" ), "lupin-persona-0a1b2c3d.scope" )

    def test_kill_then_stop_and_no_listing( self ):
        """Ensures: the kill command, then the stop command; neither lists units or names a pattern."""
        kill, stop = build_end_commands( "0a1b2c3d" )
        self.assertEqual( kill, [ "systemctl", "--user", "kill", "--signal=KILL", "lupin-persona-0a1b2c3d.scope" ] )
        self.assertEqual( stop, [ "systemctl", "--user", "stop", "lupin-persona-0a1b2c3d.scope" ] )
        self.assertFalse( any( "*" in word or word == "list-units" for word in kill + stop ) )


class TestFreeScopeName( unittest.TestCase ):
    """Freeing one scope's name."""

    def test_living_scope_is_found_and_ended( self ):
        """Ensures: a living scope is found, ended, by kill then stop, each given the five seconds."""
        manager = FakeServiceManager( [ "lupin-persona-aaaaaaaa.scope" ] )
        self.assertTrue( free_scope_name( "aaaaaaaa", manager.run ) )
        self.assertEqual( manager.living, set() )
        self.assertEqual( [ call[ 0 ][ 2 ] for call in manager.calls ], [ "kill", "stop" ] )
        self.assertTrue( all( call[ 1 ] == COMMAND_SECONDS for call in manager.calls ) )

    def test_no_scope_is_not_found_and_both_commands_still_run( self ):
        """Ensures: a name with no scope is not found, and both commands run."""
        manager = FakeServiceManager()
        self.assertFalse( free_scope_name( "aaaaaaaa", manager.run ) )
        self.assertEqual( len( manager.calls ), 2 )

    def test_unreachable_service_manager_is_not_found_and_raises_nothing( self ):
        """Ensures: a manager that answers nothing is not found and raises nothing."""
        manager = FakeServiceManager( [ "lupin-persona-aaaaaaaa.scope" ], unreachable=True )
        self.assertFalse( free_scope_name( "aaaaaaaa", manager.run ) )


class TestRowsNotTakenBack( unittest.TestCase ):
    """The rows a start does not take back."""

    def test_settled_and_pending_in_registry_order_each_once( self ):
        """Ensures: settled and pending rows, each once, in the registry's order."""
        rows = [ "a", "b", "c", "d", "e" ]
        self.assertEqual( find_rows_not_taken_back( rows, [ "d", "a" ], [ "c", "a" ] ), [ "a", "c", "d" ] )

    def test_reattached_and_long_closed_rows_are_left( self ):
        """Ensures: a reattached row and a row closed earlier are not returned."""
        self.assertEqual( find_rows_not_taken_back( [ "reattached", "closed-last-week" ], [], [] ), [] )


class TestStart( unittest.TestCase ):
    """The start's step on six rows and one scope of another kernel."""

    def setUp( self ):
        """
        Plant the six rows.

        Ensures:
            - six rows, their states as found, and the living scopes, one of an identifier no row holds
        """
        self.rows   = [ "new00001", "wake0002", "spin0003", "lost0004", "kept0005", "old00006" ]
        self.states = { "new00001": "provisioning", "wake0002": "idle", "spin0003": "respinning", "lost0004": "busy", "kept0005": "idle", "old00006": "closed" }
        self.living = [ build_scope_name( row ) for row in ( "new00001", "wake0002", "lost0004", "kept0005" ) ] + [ "lupin-persona-ffffffff.scope" ]

    def end( self, manager, makes_scopes=True ):
        """Ensures: the start's step run with two settled rows and two pending rows."""
        return end_scopes_at_start( self.rows, [ "new00001", "spin0003" ], [ "wake0002", "lost0004" ], self.states, makes_scopes, manager.run )

    def test_three_windows_and_lost_pipes_are_ended( self ):
        """
        The three windows and the lost pipes.

        Ensures:
            - three records, in the registry's order, with the states as found and `found_at: start`
        """
        manager = FakeServiceManager( self.living )
        records = self.end( manager )
        self.assertEqual( [ record[ "persona_id" ] for record in records ], [ "new00001", "wake0002", "lost0004" ] )
        self.assertEqual( [ record[ "state_found" ] for record in records ], [ "provisioning", "idle", "busy" ] )
        self.assertTrue( all( record[ "found_at" ] == FOUND_AT_START for record in records ) )

    def test_row_with_no_scope_writes_nothing( self ):
        """Ensures: a row with no scope leaves no record."""
        records = self.end( FakeServiceManager( self.living ) )
        self.assertNotIn( "spin0003", [ record[ "persona_id" ] for record in records ] )

    def test_reattached_engine_and_another_kernels_engine_are_untouched( self ):
        """
        What the start leaves alone.

        Ensures:
            - the reattached row's scope and another kernel's scope live; neither is named, nor the closed row
        """
        manager = FakeServiceManager( self.living )
        self.end( manager )
        self.assertEqual( manager.living, { "lupin-persona-kept0005.scope", "lupin-persona-ffffffff.scope" } )
        named = { call[ 0 ][ -1 ] for call in manager.calls }
        self.assertNotIn( "lupin-persona-kept0005.scope", named )
        self.assertNotIn( "lupin-persona-old00006.scope", named )

    def test_host_without_scopes_runs_nothing( self ):
        """Ensures: on a host that makes no scopes, no command and no record."""
        manager = FakeServiceManager( self.living )
        self.assertEqual( self.end( manager, makes_scopes=False ), [] )
        self.assertEqual( manager.calls, [] )


class TestLaunch( unittest.TestCase ):
    """Freeing the name before a launch."""

    def test_name_taken_is_freed_and_recorded( self ):
        """Ensures: a taken name is freed and one record with `found_at: launch` is returned."""
        manager = FakeServiceManager( [ "lupin-persona-spin0003.scope" ] )
        record  = free_scope_before_launch( "spin0003", "respinning", True, manager.run )
        self.assertEqual( record, { "persona_id": "spin0003", "scope": "lupin-persona-spin0003.scope", "found_at": FOUND_AT_LAUNCH, "state_found": "respinning" } )
        self.assertEqual( manager.living, set() )

    def test_name_free_writes_nothing( self ):
        """Ensures: a free name returns no record."""
        self.assertIsNone( free_scope_before_launch( "spin0003", "idle", True, FakeServiceManager().run ) )

    def test_host_without_scopes_runs_nothing( self ):
        """Ensures: on a host that makes no scopes, no command and no record."""
        manager = FakeServiceManager( [ "lupin-persona-spin0003.scope" ] )
        self.assertIsNone( free_scope_before_launch( "spin0003", "idle", False, manager.run ) )
        self.assertEqual( manager.calls, [] )


class TestRecord( unittest.TestCase ):
    """The record's payload."""

    def test_persona_first_and_closed_words( self ):
        """Ensures: `persona_id` first; a word other than the two is refused."""
        self.assertEqual( list( build_scope_ended_record( "a", FOUND_AT_START, "idle" ) )[ 0 ], "persona_id" )
        with self.assertRaises( ValueError ): build_scope_ended_record( "a", "sweep", "idle" )


class SilentServiceManager( FakeServiceManager ):
    """
    Answers as the fake does, but gives no status from one call on.

    The first silent call is numbered `silent_from`, counting from 0.
    """

    def __init__( self, living=(), silent_from=0 ):
        """
        Hold the living scopes and the first call left unanswered.

        Ensures:
            - as the fake service manager, and every call from the one numbered `silent_from` on returns None
        """
        super().__init__( living )
        self.silent_from = silent_from

    def run( self, argv, seconds ):
        """
        Answer one command, or give no status.

        Ensures:
            - the call is recorded; from the call numbered `silent_from` on it returns None, before that the fake's answer
        """
        if len( self.calls ) >= self.silent_from:
            self.calls.append( ( tuple( argv ), seconds ) )
            return None
        return super().run( argv, seconds )


class TestStartEndsAtFirstCommandWithNoStatus( unittest.TestCase ):
    """Row 287, detail 3: at a start, nothing runs after a command with no status."""

    ROWS = [ "aaaaaaaa", "bbbbbbbb", "cccccccc" ]

    def end( self, manager, rows=None ):
        """Ensures: the start's step run with every row settled, found `provisioning`."""
        rows = self.ROWS if rows is None else rows
        return end_scopes_at_start( rows, rows, [], { row: "provisioning" for row in rows }, True, manager.run )

    def test_silent_first_command_ends_the_step( self ):
        """Ensures: a first command with no status is the only command run, and no record is written."""
        manager = SilentServiceManager( [ build_scope_name( row ) for row in self.ROWS ], silent_from=0 )
        self.assertEqual( self.end( manager ), [] )
        self.assertEqual( [ call[ 0 ][ 2 ] for call in manager.calls ], [ "kill" ] )

    def test_rows_before_the_silence_are_ended_and_recorded( self ):
        """Ensures: the rows before the silent command are ended and recorded."""
        manager = SilentServiceManager( [ build_scope_name( row ) for row in self.ROWS ], silent_from=2 )
        self.assertEqual( [ record[ "persona_id" ] for record in self.end( manager ) ], [ "aaaaaaaa" ] )
        self.assertEqual( [ ( call[ 0 ][ 2 ], call[ 0 ][ -1 ] ) for call in manager.calls ],
                          [ ( "kill", "lupin-persona-aaaaaaaa.scope" ), ( "stop", "lupin-persona-aaaaaaaa.scope" ), ( "kill", "lupin-persona-bbbbbbbb.scope" ) ] )

    def test_silent_stop_keeps_its_record_and_ends_the_step( self ):
        """Ensures: a stop with no status keeps the record its kill earned, and ends the step."""
        manager = SilentServiceManager( [ build_scope_name( row ) for row in self.ROWS ], silent_from=1 )
        self.assertEqual( [ record[ "persona_id" ] for record in self.end( manager ) ], [ "aaaaaaaa" ] )
        self.assertEqual( len( manager.calls ), 2 )

    def test_exit_status_that_is_not_zero_is_an_answer( self ):
        """Ensures: exit statuses 1 and 5 are answers, and the step goes on to the last row."""
        manager = FakeServiceManager( [ "lupin-persona-cccccccc.scope" ] )                # the first two names have no scope: 1 and 5
        self.assertEqual( [ record[ "persona_id" ] for record in self.end( manager ) ], [ "cccccccc" ] )
        self.assertEqual( len( manager.calls ), 6 )

    def test_fleet_at_its_largest_cap_waits_once( self ):
        """Ensures: eighteen rows and a silent service manager hold a start COMMAND_SECONDS at most."""
        rows    = [ f"{number:08x}" for number in range( 18 ) ]
        manager = SilentServiceManager( silent_from=0 )
        self.end( manager, rows )
        self.assertEqual( sum( seconds for _, seconds in manager.calls ), COMMAND_SECONDS )

    def test_launch_still_runs_both_commands( self ):
        """Ensures: at a launch both commands run whatever the first returned."""
        manager = SilentServiceManager( [ "lupin-persona-aaaaaaaa.scope" ], silent_from=0 )
        self.assertIsNone( free_scope_before_launch( "aaaaaaaa", "idle", True, manager.run ) )
        self.assertEqual( [ call[ 0 ][ 2 ] for call in manager.calls ], [ "kill", "stop" ] )


def test_the_scope_ended_is_the_scope_a_launch_makes():
    """
    The name the start and the launch end is the unit `build_scope_command` launches under.

    Ensures:
        - `--unit=<name less .scope>` is in the launch command for the same persona

    Raises:
        - AssertionError when the two names differ
    """
    command = build_scope_command( "0a1b2c3d", 1024, [ "agy" ] )
    assert "--unit=" + build_scope_name( "0a1b2c3d" ).removesuffix( ".scope" ) in command


def test_the_real_runner_gives_the_exit_status_and_none_when_the_command_cannot_finish():
    """
    `run_scope_command` runs one command with its time limit.

    Ensures:
        - the command's exit status; None for a command that cannot be run or does not finish in time

    Raises:
        - AssertionError when an answer differs
    """
    seen = []
    def answer( argv, **options ):
        """Ensures: exit status 1, the time limit recorded."""
        seen.append( options[ "timeout" ] )
        return types.SimpleNamespace( returncode=1 )
    assert run_scope_command( [ "systemctl" ], 5, answer ) == 1 and seen == [ 5 ]
    def missing( argv, **options ):
        """Raises: OSError, as for a missing `systemctl`."""
        raise OSError( "no systemctl" )
    def slow( argv, **options ):
        """Raises: a timeout."""
        raise subprocess.TimeoutExpired( argv, 5 )
    assert run_scope_command( [ "systemctl" ], 5, missing ) is None and run_scope_command( [ "systemctl" ], 5, slow ) is None
