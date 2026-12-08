"""
Unit tests for cgroup OOM kill counting and watching in uhw_kernel.memory_kill_watch.

Covers memory.events parsing, kill deduplication across readers, watch loop lifecycle, engine-end checks, and file descriptor counter reads.
"""
import os
import tempfile
import unittest

from uhw_kernel.memory_kill_watch import ( GONE, STOPPED, KillCount, find_kills_at_engine_end, get_seeded_kill_count, open_kill_counter, read_counter,
                                                read_oom_kill_count, watch_kill_count )

SCOPE = "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/lupin.slice/lupin-personas.slice/lupin-persona-p1.scope"


def run_watch( kill_count, readings, stop_after_waits=None ):
    """
    Drive watch_kill_count over a sequence of synthetic readings.

    Each reading is a kill count or None when the file is gone. When stop_after_waits is None, every wait reports a change. Otherwise waits time out and the watch stops after that many waits.

    Requires:
        - readings is an iterable with enough entries for the watch to finish

    Ensures:
        - returns a tuple of the watch outcome and the list of reported values

    Raises:
        - nothing
    """
    told, waits, remaining = [], [ 0 ], list( readings )
    def wait_for_change():
        """
        Record a wait call and report whether waiting should continue.

        Ensures:
            - Increments `waits[0]` by 1.
            - Returns True when `stop_after_waits` is None, otherwise False.

        Raises:
            - nothing
        """
        waits[ 0 ] += 1
        return stop_after_waits is None
    outcome = watch_kill_count( kill_count, wait_for_change, lambda: remaining.pop( 0 ), told.append,
                                lambda: stop_after_waits is not None and waits[ 0 ] >= stop_after_waits )
    return outcome, told


class TheSeededCount( unittest.TestCase ):

    """
    The count an engine taken back at the kernel's start begins from.

    The host capacity spec's amendment for row 214 rules it.
    """

    def test_a_kill_from_before_the_restart_is_not_told_again( self ):
        """Ensures: a count seeded from a reading of 2 tells nothing for 2."""
        self.assertEqual( KillCount( get_seeded_kill_count( 2 ) ).find_new_kills( 2 ), 0 )

    def test_a_kill_after_the_restart_is_told_once( self ):
        """Ensures: a count seeded from 2 tells one kill for 3, and none for 3 again."""
        count = KillCount( get_seeded_kill_count( 2 ) )
        self.assertEqual( ( count.find_new_kills( 3 ), count.told ), ( 1, 3 ) )
        self.assertEqual( count.find_new_kills( 3 ), 0 )

    def test_an_unreadable_file_seeds_zero( self ):
        """Ensures: no reading seeds 0, and an unreadable file later tells nothing."""
        self.assertEqual( get_seeded_kill_count( None ), 0 )
        self.assertEqual( KillCount( get_seeded_kill_count( None ) ).find_new_kills( None ), 0 )


class TheCount( unittest.TestCase ):

    """
    Tests OOM kill count parsing and deduplicated increase tracking.

    Covers reading oom_kill totals from memory events text and reporting each rise once across readers. Verifies missing or lower counts preserve state and new instances start at zero.
    """
    def test_the_count_is_read_from_memory_events( self ):
        """
        Verify read_oom_kill_count parses the oom_kill key and defaults to zero.

        Ensures:
            - read_oom_kill_count returns 2 for input containing oom_kill 2.
            - read_oom_kill_count returns 0 when the oom_kill key is absent.

        Raises:
            - AssertionError when a returned count does not match the expected value.
        """
        self.assertEqual( read_oom_kill_count( "low 0\nhigh 0\nmax 41\noom 2\noom_kill 2\noom_group_kill 0\n" ), 2 )
        self.assertEqual( read_oom_kill_count( "low 0\n" ), 0 )

    def test_a_rise_is_told_once_whichever_reader_brings_it( self ):
        """
        Verify KillCount reports a new kill only once across repeated readings.

        Simulates consecutive readings from the watch, engine end, and sampler for the same kill.

        Ensures:
            - The first reading of a higher kill count returns the increase.
            - Subsequent readings of the same kill count return zero.

        Raises:
            - AssertionError when any assertion fails.
        """
        kills = KillCount()
        self.assertEqual( kills.find_new_kills( 0 ), 0 )
        self.assertEqual( kills.find_new_kills( 1 ), 1 )        # the watch
        self.assertEqual( kills.find_new_kills( 1 ), 0 )        # the engine's end, the same kill
        self.assertEqual( kills.find_new_kills( 1 ), 0 )        # the sampler, the same kill

    def test_two_kills_read_together_are_two_and_a_later_one_is_one_more( self ):
        """
        Verify that KillCount reports two initial kills and one subsequent kill.

        Ensures:
            - find_new_kills(2) returns 2 on a fresh KillCount.
            - A subsequent find_new_kills(3) returns 1.

        Raises:
            - AssertionError when find_new_kills returns an unexpected delta.
        """
        kills = KillCount()
        self.assertEqual( kills.find_new_kills( 2 ), 2 )        # the allocator and the engine: measured under 384 MiB
        self.assertEqual( kills.find_new_kills( 3 ), 1 )

    def test_a_file_that_is_gone_tells_nothing_and_forgets_nothing( self ):
        """
        Verify that a missing kill count reports zero new kills and keeps the prior total.

        Ensures:
            - Passing None or 0 after a recorded kill returns 0 new kills.
            - The recorded total in kills.told remains 1.

        Raises:
            - AssertionError when any assertion fails.
        """
        kills = KillCount()
        kills.find_new_kills( 1 )
        self.assertEqual( kills.find_new_kills( None ), 0 )
        self.assertEqual( kills.find_new_kills( 0 ), 0 )
        self.assertEqual( kills.told, 1 )

    def test_a_new_launch_counts_from_zero( self ):
        """
        Verify that a new KillCount instance starts counting from zero independently.

        Ensures:
            - Updating one KillCount instance does not affect a separate instance.
            - The new instance reports one new kill when given a count of one.

        Raises:
            - nothing
        """
        first, second = KillCount(), KillCount()
        first.find_new_kills( 2 )
        self.assertEqual( second.find_new_kills( 1 ), 1 )


class TheWatch( unittest.TestCase ):

    """
    Tests for memory-kill watch outcomes and kill reporting.

    Covers new kills, pre-existing kills, unchanged counts, and deduplication with prior sampler readings. Also verifies termination when the scope disappears or the watch stops.
    """
    def test_a_change_is_read_at_once_and_told_and_the_watch_ends_when_the_scope_goes( self ):
        """
        Verify that a count change is reported and the watch ends when the scope disappears.

        Ensures:
            - The watch reports the updated count when the kill count changes from zero to one.
            - The watch ends with the gone outcome once the scope yields None.

        Raises:
            - AssertionError when the outcome or reported counts do not match the expected values.
        """
        outcome, told = run_watch( KillCount(), [ 0, 1, None ] )
        self.assertEqual( ( outcome, told ), ( GONE, [ 1 ] ) )

    def test_a_kill_from_before_the_watch_began_is_told_at_its_first_reading( self ):
        """
        Verify that a preexisting kill count is reported on the first reading.

        Ensures:
            - `run_watch` reports `[1]` and returns `GONE` for readings `[1, None]`.

        Raises:
            - `AssertionError` when the watch outcome or reported counts do not match.
        """
        outcome, told = run_watch( KillCount(), [ 1, None ] )
        self.assertEqual( ( outcome, told ), ( GONE, [ 1 ] ) )

    def test_a_change_that_is_not_a_kill_tells_nothing( self ):
        """
        Verify that zero kill counts before exit produce no notifications.

        Feeds repeated zero kill counts followed by exit into the watch loop.

        Ensures:
            - The watch returns the gone outcome and an empty notification list.

        Raises:
            - AssertionError when the outcome or notifications do not match.
        """
        outcome, told = run_watch( KillCount(), [ 0, 0, 0, None ] )     # `max` or `high` rose, `oom_kill` did not
        self.assertEqual( ( outcome, told ), ( GONE, [] ) )

    def test_a_kill_the_sampler_told_first_is_not_told_again_by_the_watch( self ):
        """
        Verify the watch does not re-report a kill already recorded by the sampler.

        Ensures:
            - `run_watch` reports no kills when the kill count was already observed.

        Raises:
            - AssertionError when `run_watch` reports any kill.
        """
        kills = KillCount()
        kills.find_new_kills( 1 )
        outcome, told = run_watch( kills, [ 1, None ] )
        self.assertEqual( told, [] )

    def test_a_scope_gone_before_any_reading_tells_no_kill( self ):
        """
        Verify that a scope gone before any reading reports no kills.

        Ensures:
            - The watch outcome is gone and no kill notifications are emitted.

        Raises:
            - AssertionError when the watch outcome or notifications differ from expectations.
        """
        outcome, told = run_watch( KillCount(), [ None ] )
        self.assertEqual( ( outcome, told ), ( GONE, [] ) )

    def test_a_stopped_watch_ends_between_waits( self ):
        """
        Verify that a stopped watch ends between waits with no notifications.

        Ensures:
            - The watch returns the stopped outcome and an empty notification list after three waits.

        Raises:
            - nothing
        """
        outcome, told = run_watch( KillCount(), [ 0 ], stop_after_waits=3 )
        self.assertEqual( ( outcome, told ), ( STOPPED, [] ) )


class TheEnginesEnd( unittest.TestCase ):

    """
    Tests find_kills_at_engine_end across present, duplicate, and missing scope cases.

    Covers reading memory.events for a new kill, skipping kills already recorded in KillCount, and returning zero when the scope file is missing.
    """
    def test_the_file_still_there_at_the_end_gives_the_kill( self ):
        """
        Verify find_kills_at_engine_end reads memory.events and returns its kill count.

        Ensures:
            - find_kills_at_engine_end returns 1 for an oom_kill count of 1.
            - read_text is called once with the scope memory.events path.

        Raises:
            - nothing
        """
        paths = []
        def read_text( path ):
            """
            Record the requested path and return canned memory-kill event text.

            Ensures:
                - Appends `path` to `paths`.
                - Returns `"oom 1\noom_kill 1\n"`.

            Raises:
                - nothing
            """
            paths.append( path )
            return "oom 1\noom_kill 1\n"
        self.assertEqual( find_kills_at_engine_end( KillCount(), read_text, SCOPE ), 1 )
        self.assertEqual( paths, [ SCOPE + "/memory.events" ] )

    def test_a_kill_the_watch_already_told_is_not_told_again( self ):
        """
        Verify find_kills_at_engine_end returns zero for an already-recorded OOM kill.

        Ensures:
            - find_kills_at_engine_end returns 0 when the reported count matches the recorded count

        Raises:
            - AssertionError when find_kills_at_engine_end returns a non-zero count
        """
        kills = KillCount()
        kills.find_new_kills( 1 )
        self.assertEqual( find_kills_at_engine_end( kills, lambda path: "oom_kill 1\n", SCOPE ), 0 )

    def test_a_scope_already_gone_infers_no_kill( self ):
        """
        Verify that a missing scope yields zero kills at engine end.

        Ensures:
            - find_kills_at_engine_end returns 0 when the reader returns None.

        Raises:
            - AssertionError when the returned kill count is not 0.
        """
        self.assertEqual( find_kills_at_engine_end( KillCount(), lambda path: None, SCOPE ), 0 )


class TheFileCalls( unittest.TestCase ):

    """
    Tests opening and reading the memory.events kill counter file.

    Verifies that reads start from the beginning of the file after updates, missing scopes return None, and closed descriptors return None.
    """
    def test_the_counter_is_opened_and_read_from_its_start_each_time( self ):
        """
        Verify that read_counter reads memory.events from the start on repeated calls.

        Ensures:
            - open_kill_counter opens memory.events in a temporary directory.
            - read_counter returns the updated oom_kill count after the file is rewritten.
            - The file descriptor is closed after the assertions pass.

        Raises:
            - AssertionError when a read count does not match the expected value.
        """
        with tempfile.TemporaryDirectory() as folder:
            with open( os.path.join( folder, "memory.events" ), "w" ) as handle: handle.write( "oom_kill 0\n" )
            descriptor = open_kill_counter( folder )
            self.assertEqual( read_counter( descriptor ), 0 )
            with open( os.path.join( folder, "memory.events" ), "w" ) as handle: handle.write( "oom_kill 2\n" )
            self.assertEqual( read_counter( descriptor ), 2 )
            os.close( descriptor )

    def test_a_scope_that_is_not_there_opens_nothing_and_a_closed_file_reads_none( self ):
        """
        Verify missing scopes and closed descriptors return None.

        Ensures:
            - `open_kill_counter` returns None for a nonexistent scope path.
            - `read_counter` returns None for a closed file descriptor.

        Raises:
            - AssertionError when either call does not return None.
        """
        self.assertIsNone( open_kill_counter( "/nonexistent/scope" ) )
        with tempfile.TemporaryDirectory() as folder:
            with open( os.path.join( folder, "memory.events" ), "w" ) as handle: handle.write( "oom_kill 0\n" )
            descriptor = open_kill_counter( folder )
            os.close( descriptor )
            self.assertIsNone( read_counter( descriptor ) )


if __name__ == "__main__":
    unittest.main()
