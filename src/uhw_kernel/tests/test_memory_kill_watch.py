import os
import tempfile
import unittest

from uhw_kernel.memory_kill_watch import ( GONE, STOPPED, KillCount, find_kills_at_engine_end, open_kill_counter, read_counter, read_oom_kill_count,
                                                watch_kill_count )

SCOPE = "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/lupin.slice/lupin-personas.slice/lupin-persona-p1.scope"


def run_watch( kill_count, readings, stop_after_waits=None ):
    """Drives the watch over a list of readings (a count, or None for a file that is gone); every wait reports a change
    unless stop_after_waits is given, in which case waits run out and the watch is stopped after that many."""
    told, waits, remaining = [], [ 0 ], list( readings )
    def wait_for_change():
        waits[ 0 ] += 1
        return stop_after_waits is None
    outcome = watch_kill_count( kill_count, wait_for_change, lambda: remaining.pop( 0 ), told.append,
                                lambda: stop_after_waits is not None and waits[ 0 ] >= stop_after_waits )
    return outcome, told


class TheCount( unittest.TestCase ):

    def test_the_count_is_read_from_memory_events( self ):
        self.assertEqual( read_oom_kill_count( "low 0\nhigh 0\nmax 41\noom 2\noom_kill 2\noom_group_kill 0\n" ), 2 )
        self.assertEqual( read_oom_kill_count( "low 0\n" ), 0 )

    def test_a_rise_is_told_once_whichever_reader_brings_it( self ):
        kills = KillCount()
        self.assertEqual( kills.find_new_kills( 0 ), 0 )
        self.assertEqual( kills.find_new_kills( 1 ), 1 )        # the watch
        self.assertEqual( kills.find_new_kills( 1 ), 0 )        # the engine's end, the same kill
        self.assertEqual( kills.find_new_kills( 1 ), 0 )        # the sampler, the same kill

    def test_two_kills_read_together_are_two_and_a_later_one_is_one_more( self ):
        kills = KillCount()
        self.assertEqual( kills.find_new_kills( 2 ), 2 )        # the allocator and the engine: measured under 384 MiB
        self.assertEqual( kills.find_new_kills( 3 ), 1 )

    def test_a_file_that_is_gone_tells_nothing_and_forgets_nothing( self ):
        kills = KillCount()
        kills.find_new_kills( 1 )
        self.assertEqual( kills.find_new_kills( None ), 0 )
        self.assertEqual( kills.find_new_kills( 0 ), 0 )
        self.assertEqual( kills.told, 1 )

    def test_a_new_launch_counts_from_zero( self ):
        first, second = KillCount(), KillCount()
        first.find_new_kills( 2 )
        self.assertEqual( second.find_new_kills( 1 ), 1 )


class TheWatch( unittest.TestCase ):

    def test_a_change_is_read_at_once_and_told_and_the_watch_ends_when_the_scope_goes( self ):
        outcome, told = run_watch( KillCount(), [ 0, 1, None ] )
        self.assertEqual( ( outcome, told ), ( GONE, [ 1 ] ) )

    def test_a_kill_from_before_the_watch_began_is_told_at_its_first_reading( self ):
        outcome, told = run_watch( KillCount(), [ 1, None ] )
        self.assertEqual( ( outcome, told ), ( GONE, [ 1 ] ) )

    def test_a_change_that_is_not_a_kill_tells_nothing( self ):
        outcome, told = run_watch( KillCount(), [ 0, 0, 0, None ] )     # `max` or `high` rose, `oom_kill` did not
        self.assertEqual( ( outcome, told ), ( GONE, [] ) )

    def test_a_kill_the_sampler_told_first_is_not_told_again_by_the_watch( self ):
        kills = KillCount()
        kills.find_new_kills( 1 )
        outcome, told = run_watch( kills, [ 1, None ] )
        self.assertEqual( told, [] )

    def test_a_scope_gone_before_any_reading_tells_no_kill( self ):
        outcome, told = run_watch( KillCount(), [ None ] )
        self.assertEqual( ( outcome, told ), ( GONE, [] ) )

    def test_a_stopped_watch_ends_between_waits( self ):
        outcome, told = run_watch( KillCount(), [ 0 ], stop_after_waits=3 )
        self.assertEqual( ( outcome, told ), ( STOPPED, [] ) )


class TheEnginesEnd( unittest.TestCase ):

    def test_the_file_still_there_at_the_end_gives_the_kill( self ):
        paths = []
        def read_text( path ):
            paths.append( path )
            return "oom 1\noom_kill 1\n"
        self.assertEqual( find_kills_at_engine_end( KillCount(), read_text, SCOPE ), 1 )
        self.assertEqual( paths, [ SCOPE + "/memory.events" ] )

    def test_a_kill_the_watch_already_told_is_not_told_again( self ):
        kills = KillCount()
        kills.find_new_kills( 1 )
        self.assertEqual( find_kills_at_engine_end( kills, lambda path: "oom_kill 1\n", SCOPE ), 0 )

    def test_a_scope_already_gone_infers_no_kill( self ):
        self.assertEqual( find_kills_at_engine_end( KillCount(), lambda path: None, SCOPE ), 0 )


class TheFileCalls( unittest.TestCase ):

    def test_the_counter_is_opened_and_read_from_its_start_each_time( self ):
        with tempfile.TemporaryDirectory() as folder:
            with open( os.path.join( folder, "memory.events" ), "w" ) as handle: handle.write( "oom_kill 0\n" )
            descriptor = open_kill_counter( folder )
            self.assertEqual( read_counter( descriptor ), 0 )
            with open( os.path.join( folder, "memory.events" ), "w" ) as handle: handle.write( "oom_kill 2\n" )
            self.assertEqual( read_counter( descriptor ), 2 )
            os.close( descriptor )

    def test_a_scope_that_is_not_there_opens_nothing_and_a_closed_file_reads_none( self ):
        self.assertIsNone( open_kill_counter( "/nonexistent/scope" ) )
        with tempfile.TemporaryDirectory() as folder:
            with open( os.path.join( folder, "memory.events" ), "w" ) as handle: handle.write( "oom_kill 0\n" )
            descriptor = open_kill_counter( folder )
            os.close( descriptor )
            self.assertIsNone( read_counter( descriptor ) )


if __name__ == "__main__":
    unittest.main()
