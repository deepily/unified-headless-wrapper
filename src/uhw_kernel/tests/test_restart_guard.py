"""
Unit tests for uhw_kernel.restart_guard.

Covers idle checks, stamp and container parsing, deploy detection, wait loops, and post-restart judgement.
"""
import datetime
import unittest
from zoneinfo import ZoneInfo

from uhw_kernel import restart_guard as guard

UTC  = datetime.timezone.utc
ZONE = ZoneInfo( "America/New_York" )


def at( seconds ):
    """Ensures: returns the stamp's moment of the measured deploy plus that many seconds."""
    return datetime.datetime( 2026, 12, 5, 0, 1, 5, tzinfo=UTC ) + datetime.timedelta( seconds=seconds )


STAMP_LINE = "70020141c3d5a09b62a4c913aa3568a1003c58a8 2026-12-05T00:01:05Z push-bundle-reset"


class Asking( unittest.TestCase ):

    """
    Verify how the restart guard builds and interprets the idle check.

    Covers command construction for the external idle probe, exit-code mapping to in-flight jobs, and hold generation for busy or unknown states.
    """
    def test_the_idle_check_is_run_from_lupins_tree_and_not_imported( self ):
        """
        Verify that the idle check command runs from the Lupin repository tree.

        Ensures:
            - The command invokes `cosa.rest.venue_idle` on port 8000 via `python3 -m`.
            - The environment points to the Lupin `src` directory and the working folder is the Lupin root.

        Raises:
            - AssertionError when the returned argv, environment, or folder differs from the expected values.
        """
        argv, environment, folder = guard.build_idle_check_command( "/mnt/lupin-data/lupin" )
        self.assertEqual( argv, [ "python3", "-m", "cosa.rest.venue_idle", "--port", "8000" ] )
        self.assertEqual( environment, { "PYTHONPATH": "/mnt/lupin-data/lupin/src" } )
        self.assertEqual( folder, "/mnt/lupin-data/lupin" )

    def test_only_idle_counts_as_nobody_in_flight( self ):
        """
        Verify that only exit code 0 counts as zero jobs in flight.

        Ensures:
            - `guard.get_jobs_of_others_in_flight(0)` returns 0.
            - Nonzero exit codes (1, 2, 127, -9) and `None` each return 1.

        Raises:
            - AssertionError when `guard.get_jobs_of_others_in_flight` returns an unexpected count.
        """
        self.assertEqual( guard.get_jobs_of_others_in_flight( 0 ), 0 )
        for code in ( 1, 2, 127, -9, None ):
            self.assertEqual( guard.get_jobs_of_others_in_flight( code ), 1, code )

    def test_unknown_holds_the_test_back_as_busy_does( self ):
        """
        Verify that an unknown queue state produces a hold alongside busy states.

        Ensures:
            - Queue state 1 yields the busy hold.
            - Queue states 2 and None yield the unknown-queue hold.
            - Queue state 0 yields no holds when other inputs are quiet.

        Raises:
            - AssertionError when `guard.list_holds` returns an unexpected hold list.
        """
        quiet = ( at( 0 ), at( 86 ), at( 5000 ) )
        self.assertEqual( guard.list_holds( 1, *quiet ), [ guard.HOLD_QUEUE_BUSY ] )
        self.assertEqual( guard.list_holds( 2, *quiet ), [ guard.HOLD_QUEUE_UNKNOWN ] )
        self.assertEqual( guard.list_holds( None, *quiet ), [ guard.HOLD_QUEUE_UNKNOWN ] )
        self.assertEqual( guard.list_holds( 0, *quiet ), [] )


class Readings( unittest.TestCase ):

    """
    Unit tests for restart guard parsing and command construction.

    Verifies stamp parsing, container timestamp parsing, and Docker command builders. Checks that malformed stamp lines and incomplete container readings raise ValueError.
    """
    def test_the_stamp_is_read_as_commit_and_time( self ):
        """
        Verify that `guard.parse_stamp` parses a stamp line into a commit hash and timestamp.

        Ensures:
            - The parsed commit matches the expected hash and the timestamp matches `at( 0 )`.

        Raises:
            - AssertionError when the parsed commit hash or timestamp differs from the expected value.
        """
        commit, stamped = guard.parse_stamp( STAMP_LINE, ZONE )
        self.assertEqual( commit, "70020141c3d5a09b62a4c913aa3568a1003c58a8" )
        self.assertEqual( stamped, at( 0 ) )

    def test_a_stamp_that_is_not_one_is_refused( self ):
        """
        Verify that guard.parse_stamp rejects malformed stamp lines with ValueError.

        Checks empty lines, short hashes, missing fields, invalid timestamps, and naive timestamps.

        Ensures:
            - Each malformed input raises ValueError.

        Raises:
            - nothing
        """
        for line in ( "", "70020141c3 2026-12-05T00:01:05Z x", "70020141c3d5a09b62a4c913aa3568a1003c58a8",
                      "70020141c3d5a09b62a4c913aa3568a1003c58a8 yesterday x",
                      "70020141c3d5a09b62a4c913aa3568a1003c58a8 2026-12-05T00:01:05 x" ):
            with self.assertRaises( ValueError, msg=line ): guard.parse_stamp( line, ZONE )

    def test_dockers_nanoseconds_are_read( self ):
        """
        Verify that parse_container_reading parses nanosecond-precision Docker timestamps.

        Ensures:
            - `started` truncated to whole seconds equals `at( 86 )`.
            - `created` is earlier than `started`.

        Raises:
            - AssertionError when `started` does not match `at( 86 )` or `created` is not before `started`.
        """
        created, started = guard.parse_container_reading( "2026-12-05T00:02:29.873515265Z 2026-12-05T00:02:31.243880321Z", ZONE )
        self.assertEqual( started.replace( microsecond=0 ), at( 86 ) )
        self.assertLess( created, started )

    def test_a_container_line_with_one_instant_is_refused( self ):
        """
        Verify that parse_container_reading rejects a line containing only one timestamp.

        Ensures:
            - parse_container_reading raises ValueError for a single-instant input line.

        Raises:
            - AssertionError when parse_container_reading does not raise ValueError.
        """
        with self.assertRaises( ValueError ): guard.parse_container_reading( "2026-12-05T00:02:29Z", ZONE )

    def test_the_restart_keeps_the_container( self ):
        """
        Verify that restart and reading commands both target the lupin-rest-test container.

        Ensures:
            - guard.build_restart_command() returns ["docker", "restart", "lupin-rest-test"].
            - guard.build_container_reading_command() ends with "lupin-rest-test".

        Raises:
            - AssertionError when either command does not target lupin-rest-test.
        """
        self.assertEqual( guard.build_restart_command(), [ "docker", "restart", "lupin-rest-test" ] )
        self.assertEqual( guard.build_container_reading_command()[ -1 ], "lupin-rest-test" )


class DeployUnderWay( unittest.TestCase ):
    """
    Tests for deploy-under-way detection and restart holds.

    Fixtures use a stamp at 0 seconds, a test server start at 86 seconds, and a check at 172 seconds.
    """

    def test_between_the_stamp_and_the_replacement_a_deploy_is_under_way( self ):
        """
        Verify that a deploy is reported as under way between the stamp and replacement.

        Checks multiple timestamps after the stamp while the prior process is still running.

        Ensures:
            - `is_deploy_under_way` returns true at 1, 37, and 85 seconds after the stamp.
            - `list_holds` returns only the deploy-to-come hold at 37 seconds.

        Raises:
            - AssertionError when any assertion fails.
        """
        old_start = at( -10800 )
        for now in ( 1, 37, 85 ):
            self.assertTrue( guard.is_deploy_under_way( at( 0 ), old_start, at( now ) ), now )
        self.assertEqual( guard.list_holds( 0, at( 0 ), old_start, at( 37 ) ), [ guard.HOLD_DEPLOY_TO_COME ] )

    def test_a_server_started_less_than_300_seconds_ago_is_under_way( self ):
        """
        Verify a deploy is reported under way within 300 seconds of server start.

        Ensures:
            - guard.is_deploy_under_way returns True at 87, 115, 172, and 385 seconds when start is 86.
            - guard.list_holds returns the deploy-settling hold at 172 seconds.

        Raises:
            - AssertionError when a guard check fails.
        """
        for now in ( 87, 115, 172, 385 ):
            self.assertTrue( guard.is_deploy_under_way( at( 0 ), at( 86 ), at( now ) ), now )
        self.assertEqual( guard.list_holds( 0, at( 0 ), at( 86 ), at( 172 ) ), [ guard.HOLD_DEPLOY_SETTLING ] )

    def test_from_300_seconds_after_the_start_no_deploy_is_under_way( self ):
        """
        Verify that no deploy is under way from 300 seconds after the start.

        Ensures:
            - guard.is_deploy_under_way returns False at 300 seconds after start and later.

        Raises:
            - nothing
        """
        self.assertFalse( guard.is_deploy_under_way( at( 0 ), at( 86 ), at( 386 ) ) )
        self.assertFalse( guard.is_deploy_under_way( at( 0 ), at( 86 ), at( 9000 ) ) )

    def test_the_builders_two_signs_would_have_missed_it( self ):
        """
        Verify deploy-under-way detection at two moments during a container rollout.

        Checks an old container at 47 seconds after the stamp, and a newer container at 95 seconds.

        Ensures:
            - guard.is_deploy_under_way returns True for both timestamp combinations.

        Raises:
            - AssertionError when either guard.is_deploy_under_way call returns False.
        """
        # the stamp does not change between two readings at 37 and 47 seconds, and the old container is hours old;
        # at 95 seconds the new container is older than "a few seconds". Both moments are held here.
        self.assertTrue( guard.is_deploy_under_way( at( 0 ), at( -10800 ), at( 47 ) ) )
        self.assertTrue( guard.is_deploy_under_way( at( 0 ), at( 86 ), at( 95 ) ) )

    def test_a_reading_that_failed_never_clears_the_test( self ):
        """
        Verify that a missing reading keeps the deploy guard active and reports a hold.

        Ensures:
            - `guard.is_deploy_under_way` returns True when either timestamp reading is None.
            - `guard.list_holds` reports the unreadable hold when a reading is None.

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertTrue( guard.is_deploy_under_way( None, at( 86 ), at( 9000 ) ) )
        self.assertTrue( guard.is_deploy_under_way( at( 0 ), None, at( 9000 ) ) )
        self.assertEqual( guard.list_holds( 0, None, at( 86 ), at( 9000 ) ), [ guard.HOLD_UNREADABLE ] )

    def test_the_holds_are_empty_exactly_when_the_rule_allows( self ):
        """
        Verify that list_holds is empty if and only if may_restart_test_server allows a restart.

        Checks all combinations of job status codes and deploy timestamp tuples.

        Ensures:
            - Each tested combination produces an empty hold list matching the restart decision.

        Raises:
            - AssertionError when the hold list emptiness disagrees with may_restart_test_server.
        """
        for code in ( 0, 1, 2, None ):
            for stamped, started, now in ( ( at( 0 ), at( 86 ), at( 9000 ) ), ( at( 0 ), at( -5 ), at( 9000 ) ),
                                           ( at( 0 ), at( 86 ), at( 100 ) ), ( None, at( 86 ), at( 9000 ) ) ):
                allowed = guard.may_restart_test_server( guard.get_jobs_of_others_in_flight( code ),
                                                         guard.is_deploy_under_way( stamped, started, now ) )
                self.assertEqual( guard.list_holds( code, stamped, started, now ) == [], allowed )

    def test_no_clock_of_promotion_windows_is_read( self ):
        """
        Verify `guard.list_holds` returns no holds for timestamps inside a promotion window.

        Ensures:
            - `guard.list_holds` returns an empty list when timestamps fall inside a window and before any stamp.

        Raises:
            - AssertionError when `guard.list_holds` returns any hold.
        """
        # 19:00:30 US East Coast, inside a window and before any stamp: nothing here holds the test back.
        self.assertEqual( guard.list_holds( 0, at( -10800 ), at( -10700 ), at( -35 ) ), [] )


class Waiting( unittest.TestCase ):

    """
    Tests polling, sleeping, and timeout behavior in guard.wait_until_clear.

    Uses stubbed hold and sleep callbacks to test immediate clearance, 10-second polling intervals, and the 600-second timeout. Also verifies that waiting outlasts a full deploy sequence.
    """
    def run_wait( self, answers ):
        """
        Run guard.wait_until_clear with scripted answers and recorded sleep calls.

        Each probe returns the next item in answers, repeating the last item once exhausted.

        Requires:
            - answers is a non-empty sequence.

        Ensures:
            - returns a tuple of the wait result, recorded sleep durations, and probe count.

        Raises:
            - nothing
        """
        slept, asked = [], []
        def ask():
            """
            Record a call and return the next scripted answer, clamping at the final entry.

            Requires:
                - `answers` is non-empty.

            Ensures:
                - Appends `1` to `asked`.
                - Returns the answer at the current call index, or the last answer once exhausted.

            Raises:
                - IndexError when `answers` is empty.
            """
            asked.append( 1 )
            return answers[ min( len( asked ) - 1, len( answers ) - 1 ) ]
        result = guard.wait_until_clear( ask, slept.append )
        return result, slept, len( asked )

    def test_a_clear_first_answer_waits_for_nothing( self ):
        """
        Verify that an immediately empty first answer succeeds without sleeping.

        Ensures:
            - The wait helper returns (True, [], 0), records no sleeps, and asks once.

        Raises:
            - AssertionError when the wait result, sleep log, or ask count differs from expected.
        """
        result, slept, asked = self.run_wait( [ [] ] )
        self.assertEqual( ( result, slept, asked ), ( ( True, [], 0 ), [], 1 ) )

    def test_it_asks_every_10_seconds_until_clear( self ):
        """
        Verify the wait loop polls every 10 seconds until the hold queue clears.

        Ensures:
            - The wait loop returns `(True, [], 30)` after three busy polls and one clear poll.
            - Each busy poll triggers a 10-second sleep.

        Raises:
            - AssertionError when the wait result or sleep intervals do not match.
        """
        result, slept, asked = self.run_wait( [ [ guard.HOLD_QUEUE_BUSY ] ] * 3 + [ [] ] )
        self.assertEqual( result, ( True, [], 30 ) )
        self.assertEqual( slept, [ 10, 10, 10 ] )

    def test_after_600_seconds_it_is_not_run_and_says_why( self ):
        """
        Verify that waiting times out after 600 seconds and reports the blocking hold.

        Ensures:
            - The wait returns false with the blocking hold and 600 seconds elapsed.
            - Total sleep time equals 600 seconds and the guard is polled 61 times.

        Raises:
            - AssertionError when the wait result, total sleep time, or poll count differs.
        """
        result, slept, asked = self.run_wait( [ [ guard.HOLD_DEPLOY_TO_COME ] ] )
        self.assertEqual( result, ( False, [ guard.HOLD_DEPLOY_TO_COME ], 600 ) )
        self.assertEqual( sum( slept ), 600 )
        self.assertEqual( asked, 61 )

    def test_one_whole_deploy_as_measured_is_outlasted( self ):
        """
        Verify that waiting outlasts a full deploy sequence of 39 hold polls.

        Feeds 9 deploy-to-come holds, 30 deploy-settling holds, and one clear poll to `run_wait`.

        Ensures:
            - `result` unpacked from `self.run_wait` equals `(True, [], 390)` after the hold sequence clears.

        Raises:
            - nothing
        """
        answers = [ [ guard.HOLD_DEPLOY_TO_COME ] ] * 9 + [ [ guard.HOLD_DEPLOY_SETTLING ] ] * 30 + [ [] ]
        result, slept, asked = self.run_wait( answers )
        self.assertEqual( result, ( True, [], 390 ) )


class Afterwards( unittest.TestCase ):

    """
    Verify guard.judge_restart outcomes after a restart command.

    Tests cover valid restarts, deploys from new containers or changed stamps, missing or early restarts, and unexpected second restarts.
    """
    before   = guard.Reading( created=at( 84 ), started=at( 86 ), stamp=STAMP_LINE )
    restart  = guard.Reading( created=at( 84 ), started=at( 5003 ), stamp=STAMP_LINE )
    command  = at( 5000 )

    def test_its_own_restart_and_no_other_counts( self ):
        """
        Verify judge_restart counts a restart when only the guard's own restart occurred.

        Requires:
            - `self.before`, `self.restart`, and `self.command` are set by the test fixture.

        Ensures:
            - `guard.judge_restart` returns `(True, None, at(5003))` when given `self.restart` for both restart arguments.

        Raises:
            - AssertionError when `guard.judge_restart` returns a different result.
        """
        counted, cause, started = guard.judge_restart( self.before, self.restart, self.restart, self.command )
        self.assertEqual( ( counted, cause, started ), ( True, None, at( 5003 ) ) )

    def test_a_new_container_is_a_deploy( self ):
        """
        Verify that a recreated container is judged as a deploy.

        Checks cases where the new container appears after the restart or as the restart reading.

        Ensures:
            - Both calls to guard.judge_restart return a non-passing deploy verdict.

        Raises:
            - AssertionError when guard.judge_restart returns an unexpected verdict.
        """
        replaced = guard.Reading( created=at( 5090 ), started=at( 5092 ), stamp=STAMP_LINE )
        self.assertEqual( guard.judge_restart( self.before, self.restart, replaced, self.command ), ( False, guard.VOID_DEPLOY, None ) )
        self.assertEqual( guard.judge_restart( self.before, replaced, replaced, self.command ), ( False, guard.VOID_DEPLOY, None ) )

    def test_a_changed_stamp_is_a_deploy_even_before_the_replacement( self ):
        """
        Verify that a changed stamp line marks the restart as a void deploy.

        Ensures:
            - `guard.judge_restart` returns `(False, guard.VOID_DEPLOY, None)` when the stamp changes.

        Raises:
            - AssertionError when the returned tuple does not match the expected result.
        """
        moved = self.restart._replace( stamp=STAMP_LINE.replace( "00:01:05", "01:23:45" ) )
        self.assertEqual( guard.judge_restart( self.before, self.restart, moved, self.command ), ( False, guard.VOID_DEPLOY, None ) )

    def test_a_start_time_that_did_not_move_is_no_restart( self ):
        """
        Verify that an unchanged start time is judged as no restart.

        Ensures:
            - Asserts that `guard.judge_restart` reports no restart with no extra detail when all start times match.

        Raises:
            - AssertionError when the returned tuple does not match the expected no-restart result.
        """
        self.assertEqual( guard.judge_restart( self.before, self.before, self.before, self.command ), ( False, guard.VOID_NO_RESTART, None ) )

    def test_a_start_before_the_command_is_not_the_tests_own( self ):
        """
        Verify that a start timestamp before the command is rejected as no restart.

        Requires:
            - `self.before`, `self.restart`, and `self.command` are initialized by the test fixture.

        Ensures:
            - `guard.judge_restart` returns a false void-no-restart tuple when the start precedes the command.

        Raises:
            - AssertionError when `guard.judge_restart` does not return the expected tuple.
        """
        early = self.restart._replace( started=at( 4990 ) )
        self.assertEqual( guard.judge_restart( self.before, early, early, self.command ), ( False, guard.VOID_NO_RESTART, None ) )

    def test_a_second_restart_in_place_is_someone_elses( self ):
        """
        Verify judge_restart voids a restart when a later start time replaces it.

        Ensures:
            - `judge_restart` returns `(False, guard.VOID_OTHER_RESTART, None)` when the current state has a later start time.

        Raises:
            - AssertionError when the returned tuple does not match the expected void result.
        """
        again = self.restart._replace( started=at( 5040 ) )
        self.assertEqual( guard.judge_restart( self.before, self.restart, again, self.command ), ( False, guard.VOID_OTHER_RESTART, None ) )


class Unreadable( unittest.TestCase ):

    """
    Verify the fourth cause, a reading taken after the restart that could not be read.

    The cases are those of the kernel spec's reference for this cause, on this module's readings.
    """
    before   = guard.Reading( created=at( 84 ), started=at( 86 ), stamp=STAMP_LINE )
    restart  = guard.Reading( created=at( 84 ), started=at( 5003 ), stamp=STAMP_LINE )
    blank    = guard.Reading( created=None, started=None, stamp=None )
    command  = at( 5000 )

    def test_four_causes_each_its_own_sentence( self ):
        """
        Verify there are four causes, each a different sentence, the new one worded as ruled.

        Raises:
            - AssertionError when the causes are not four distinct sentences or the new one's words differ.
        """
        self.assertEqual( len( set( guard.VOID_CAUSES ) ), 4 )
        self.assertEqual( guard.VOID_UNREADABLE, "the stamp or the container could not be read after the restart" )

    def test_an_unreadable_last_or_middle_reading_is_not_a_deploy( self ):
        """
        Verify a blank reading at the end or after the restart is unreadable, not a deploy.

        Raises:
            - AssertionError when either judgement differs from the unreadable cause.
        """
        self.assertEqual( guard.judge_restart( self.before, self.restart, self.blank, self.command ), ( False, guard.VOID_UNREADABLE, None ) )
        self.assertEqual( guard.judge_restart( self.before, self.blank, self.restart, self.command ), ( False, guard.VOID_UNREADABLE, None ) )

    def test_one_missing_field_is_unreadable( self ):
        """
        Verify a reading missing any one of its three values is unreadable, in either place.

        Raises:
            - AssertionError when a partial reading is judged readable or given another cause.
        """
        for field in ( "created", "started", "stamp" ):
            partial = self.restart._replace( **{ field: None } )
            self.assertFalse( guard.is_readable( partial ), field )
            self.assertEqual( guard.judge_restart( self.before, self.restart, partial, self.command )[ 1 ], guard.VOID_UNREADABLE, field )
            self.assertEqual( guard.judge_restart( self.before, partial, self.restart, self.command )[ 1 ], guard.VOID_UNREADABLE, field )

    def test_unreadable_is_said_first_even_beside_a_deploy( self ):
        """
        Verify the unreadable cause is checked before the comparison for a deploy.

        Raises:
            - AssertionError when a deploy is named instead.
        """
        deployed = guard.Reading( created=at( 9500 ), started=at( 9510 ), stamp="b 940" )
        self.assertEqual( guard.judge_restart( self.before, deployed, self.blank, self.command )[ 1 ], guard.VOID_UNREADABLE )

    def test_a_run_not_counted_names_no_start_time( self ):
        """
        Verify a run not counted, for any cause, names no start time.

        Raises:
            - AssertionError when a start time is returned for a run not counted.
        """
        again = self.restart._replace( started=at( 6000 ) )
        for after, end in ( ( self.blank, self.blank ), ( self.before, self.before ), ( self.restart, again ) ):
            self.assertIsNone( guard.judge_restart( self.before, after, end, self.command )[ 2 ] )


if __name__ == "__main__":
    unittest.main()
