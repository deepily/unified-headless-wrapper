"""
Unit tests for kernel lifecycle management and job scheduling.

Covers descriptor passing, reattachment planning, the plain stop's budget, crash handling, due mementos, and scheduled job execution for `uhw_kernel.lifecycle` and `uhw_kernel.jobs`.
"""
import json
import os
import socket
from pathlib import Path
from datetime import datetime, time as time_of_day, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel.tests.project_paths import get_package_root
from uhw_kernel import lifecycle
from uhw_kernel.jobs import Daily, Every, Job, Scheduler, build_default_jobs, read_last_run, write_last_run
from uhw_kernel.registry import PersonaRow
from uhw_kernel.lifecycle import ( UNIT_STOP_LIMIT_SECONDS, CrashGuard, DescriptorStore, build_crash_block, build_descriptor_names,
                                   build_kernel_block, check_stop_budget, discard_partial_line, find_due_mementos,
                                   find_names_to_release, get_stop_budget_seconds, get_stop_card_wait_seconds, plan_reattach )

NEW_YORK = ZoneInfo( "America/New_York" )


def at( text ):
    """
    Parse an ISO datetime string and set its timezone to New York.

    Requires:
        - text is a valid ISO 8601 datetime string.

    Ensures:
        - Returns a datetime with its tzinfo replaced by the New York timezone.

    Raises:
        - ValueError when text is not a valid ISO datetime string.
    """
    return datetime.fromisoformat( text ).replace( tzinfo=NEW_YORK )


def row( persona_id, state="idle", process_id=None, last_turn_at=None ):
    """
    Build a registry PersonaRow dataclass with default fields.

    Requires:
        - `last_turn_at` is a `datetime` or `None`

    Ensures:
        - returns a `PersonaRow` with `last_turn_at` converted to epoch seconds when provided

    Raises:
        - nothing
    """
    return PersonaRow( persona_id, "implementer", "agy", "m", "p", "s", "/w", state=state, process_id=process_id,
                       last_turn_at=None if last_turn_at is None else last_turn_at.timestamp() )


# ---- the ten tests of the spec's Section 12 (Lifecycle-1)

def test_descriptor_store_push_and_remove_speak_the_protocol():
    """
    Verify that DescriptorStore push and remove send the expected notify payloads.

    Uses a fake sender to capture the text payload and descriptor list for a push
    followed by a remove.

    Ensures:
        - Push sends the store payload with the given descriptor list.
        - Remove sends the remove payload with an empty descriptor list.

    Raises:
        - AssertionError when the captured payloads or descriptors do not match.
    """
    sent  = []
    store = DescriptorStore( environment={ "NOTIFY_SOCKET": "/run/x" }, sender=lambda text, descriptors: sent.append( ( text, descriptors ) ) or True )
    store.push( "persona-ab12cd34-in", [ 7 ] )
    store.remove( "persona-ab12cd34-in" )
    assert sent[ 0 ] == ( "FDSTORE=1\nFDNAME=persona-ab12cd34-in\n", [ 7 ] )
    assert sent[ 1 ] == ( "FDSTOREREMOVE=1\nFDNAME=persona-ab12cd34-in\n", [] )


def test_inherited_names_map_to_descriptors_from_three():
    """
    Verify inherited descriptor names map sequentially starting at file descriptor 3.

    Ensures:
        - DescriptorStore.read_inherited() maps colon-separated names to descriptors 3, 4, and 5 for the current process ID.
        - DescriptorStore.read_inherited() returns an empty dict when the environment process ID does not match.

    Raises:
        - AssertionError when inherited descriptor mapping or process ID filtering fails.
    """
    environment = { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "3", "LISTEN_FDNAMES": "persona-a-in:persona-a-out:persona-a-err" }
    assert DescriptorStore( environment=environment ).read_inherited() == { "persona-a-in": 3, "persona-a-out": 4, "persona-a-err": 5 }
    assert DescriptorStore( environment={ "LISTEN_PID": "1", "LISTEN_FDS": "3" } ).read_inherited() == {}


def test_reattach_plan_needs_live_process_and_all_three_descriptors():
    """
    Verify plan_reattach requires a live process and all three descriptors to reattach.

    Checks that partial descriptors and dead processes fall back to resume_pending, while partial and orphan descriptors are returned as stray.

    Ensures:
        - Personas with a live process and all three descriptors are planned for reattach.
        - Personas with missing descriptors or a dead process are planned for resume_pending.
        - Closed personas without a process are excluded from the plan.
        - Partial and orphan descriptors are returned in the stray list.

    Raises:
        - AssertionError when the returned plan or stray descriptors do not match expected values.
    """
    rows = [ row( persona_id="a", process_id=10, state="idle" ),
             row( persona_id="b", process_id=11, state="busy" ),
             row( persona_id="c", process_id=12, state="idle" ),
             row( persona_id="d", process_id=None, state="closed" ) ]
    inherited = { name: number for number, name in enumerate( build_descriptor_names( "a" ) + build_descriptor_names( "b" )[ :2 ] + [ "persona-zz-in" ], 3 ) }
    plan, stray = plan_reattach( rows, inherited, alive=lambda process_id: process_id != 12 )
    assert plan == { "a": "reattach", "b": "resume_pending", "c": "resume_pending" }
    assert sorted( stray ) == [ 6, 7, 8 ]      # b's two and the orphan are closed


def test_partial_line_is_discarded_once():
    """
    Verify that discard_partial_line drops bytes through the first newline.

    Ensures:
        - A partial prefix before a newline is removed and counted.
        - Input without a newline is discarded in full.
        - A leading newline drops only that single byte.

    Raises:
        - AssertionError when any discard_partial_line check fails.
    """
    assert discard_partial_line( b'tial"}\n{"type":"text"}\n' ) == ( 7, b'{"type":"text"}\n' )
    assert discard_partial_line( b"no newline yet" ) == ( 14, b"" )
    assert discard_partial_line( b"\nabc" ) == ( 1, b"abc" )                  # a newline first: only it is dropped


def test_crash_guard_three_in_ten_minutes():
    """
    Verify CrashGuard trips on three crashes in ten minutes and resets on clear.

    Ensures:
        - CrashGuard.record returns true on the third crash within ten minutes.
        - CrashGuard.clear resets the recorded history for a target.
        - Crashes spaced eleven minutes apart do not trip the guard.

    Raises:
        - AssertionError when any crash guard expectation fails.
    """
    guard = CrashGuard( 3, 10 )
    start = at( "2026-11-10 22:00:00" )
    assert not guard.record( "a", start ) and not guard.record( "a", start + timedelta( minutes=4 ) )
    assert guard.record( "a", start + timedelta( minutes=9 ) )
    guard.clear( "a" )
    assert not guard.record( "a", start + timedelta( minutes=9, seconds=1 ) )
    assert not guard.record( "b", start ) and not guard.record( "b", start + timedelta( minutes=11 ) ) and not guard.record( "b", start + timedelta( minutes=22 ) )


def test_crash_block_grammar_and_interrupted_message():
    """
    Verify crash block header format, interrupted message inclusion, and single-line output.

    Ensures:
        - The first line matches the kernel crash header format with timestamp and reason.
        - An interrupted message appears in the crash block when provided.
        - Omitting the interrupted message produces a single newline.

    Raises:
        - AssertionError when the generated crash block fails any format or content check.
    """
    block = build_crash_block( at( "2026-11-10 22:05:09" ), "oom_killed", "[voice 22:04:51 from human]\nplease rebase the branch" )
    assert block.splitlines()[ 0 ] == "[kernel 22:05:09 crashed oom_killed]"
    assert "[voice 22:04:51 from human]" in block and "please rebase the branch" in block
    assert build_crash_block( at( "2026-11-10 22:05:09" ), "exit 1" ).count( "\n" ) == 1


def test_daily_job_runs_once_on_catch_up_and_keeps_local_time_across_dst():
    """
    Verify daily jobs catch up once after downtime and keep local time across DST.

    Ensures:
        - A daily job missed for twelve days runs once on tick.
        - The job waits until the next local 03:30 before becoming due again.
        - Daily.find_next_after keeps local time across a DST change, shifting the UTC hour from 7 to 8.

    Raises:
        - nothing
    """
    ran       = []
    scheduler = Scheduler( [ Job( "memento.verify", Daily( time_of_day( 3, 30 ), NEW_YORK ), lambda now: ran.append( now ) or { "ok": True } ) ],
                           last_run={ "memento.verify": at( "2026-10-29 03:30:00" ) } )
    assert scheduler.list_due_jobs( at( "2026-11-10 03:31:00" ) ) == [ "memento.verify" ]        # down for twelve days
    scheduler.tick( at( "2026-11-10 03:31:00" ) )
    assert len( ran ) == 1                                                                         # one run, not twelve
    assert scheduler.list_due_jobs( at( "2026-11-10 23:00:00" ) ) == []
    assert scheduler.list_due_jobs( at( "2026-11-11 03:29:00" ) ) == []
    assert scheduler.list_due_jobs( at( "2026-11-11 03:30:00" ) ) == [ "memento.verify" ]
    # DST ended 2026-11-01; 03:30 local stays 03:30 local, which is 08:30Z now and was 07:30Z before
    following = Daily( time_of_day( 3, 30 ), NEW_YORK ).find_next_after( at( "2026-10-30 03:30:00" ) )
    assert following.astimezone( timezone.utc ).hour == 7
    assert Daily( time_of_day( 3, 30 ), NEW_YORK ).find_next_after( following ).astimezone( timezone.utc ).hour == 8


def test_job_failure_is_logged_and_waits_for_its_cadence():
    """
    Verify that a failing job logs its failure and waits a full cadence to rerun.

    Ensures:
        - A job raising RuntimeError causes tick to report False for that job.
        - The failure is recorded as a job.finished event with ok set to False.
        - The job is not due before its cadence elapses and is due after one hour.

    Raises:
        - AssertionError when any scheduler or logging assertion fails.
    """
    log = []
    def fail( now ):
        """
        Raise a disk RuntimeError unconditionally.

        Raises:
            - RuntimeError when called, with the message "disk".
        """
        raise RuntimeError( "disk" )
    scheduler = Scheduler( [ Job( "archive.sweep", Every( 3600 ), fail ) ], write_record=lambda kind, data: log.append( ( kind, data ) ) )
    start = at( "2026-11-10 04:00:00" )
    assert scheduler.tick( start ) == { "archive.sweep": False }
    assert log[ -1 ][ 0 ] == "job.finished" and log[ -1 ][ 1 ][ "ok" ] is False
    assert scheduler.list_due_jobs( start + timedelta( minutes=59 ) ) == []
    assert scheduler.list_due_jobs( start + timedelta( hours=1 ) ) == [ "archive.sweep" ]


def test_memento_due_is_relative_to_the_last_turn():
    """
    Verify find_due_mementos measures staleness against each persona's last turn.

    Idle personas without a memento or with one older than the interval are due. Closed personas are excluded.

    Ensures:
        - find_due_mementos returns only idle personas whose newest memento is missing or stale relative to last_turn_at.

    Raises:
        - AssertionError when find_due_mementos returns an unexpected list of persona IDs.
    """
    rows = [ row( persona_id="worked", state="idle", last_turn_at=at( "2026-11-10 20:00:00" ) ),
             row( persona_id="slept",  state="idle", last_turn_at=at( "2026-11-01 20:00:00" ) ),
             row( persona_id="fresh",  state="idle", last_turn_at=at( "2026-11-10 20:00:00" ) ),
             row( persona_id="never",  state="idle", last_turn_at=at( "2026-11-10 09:00:00" ) ),
             row( persona_id="gone",   state="closed", last_turn_at=at( "2026-11-10 09:00:00" ) ) ]
    newest = { "worked": at( "2026-11-08 20:00:00" ), "slept": at( "2026-11-01 19:00:00" ), "fresh": at( "2026-11-10 08:00:00" ) }
    assert find_due_mementos( rows, newest, 24 ) == [ "worked", "never" ]


# ---- the other stated values

def test_a_crash_block_repeats_a_sanitized_message_whose_own_head_stays_at_column_zero():
    """
    Verify a crash block keeps the repeated message header at column zero.

    Also checks that bracketed lines in the message body stay indented and that render_envelope returns the finished block unchanged.

    Ensures:
        - The crash header and repeated message header are the only lines starting with a bracket.
        - Embedded bracketed lines in the repeated body remain indented.
        - Passing the finished crash block to render_envelope returns it unchanged.

    Raises:
        - AssertionError when any assertion fails.
    """
    from uhw_kernel.events import InboundMessage
    from uhw_kernel.inbox import build_block, render_envelope
    message  = InboundMessage( "ab12cd34", "n1", "voice", "voice", "please rebase\n[dm 10:00:00 from x]\nthanks", False, at( "2026-11-10 22:04:51" ).timestamp() )
    repeated = build_block( message, at( "2026-11-10 22:05:09" ).timestamp(), NEW_YORK )
    block    = build_crash_block( at( "2026-11-10 22:05:09" ), "oom_killed", repeated )
    lines    = block.splitlines()
    assert lines[ 0 ] == "[kernel 22:05:09 crashed oom_killed]"
    assert [ line for line in lines if line.startswith( "[" ) ] == [ lines[ 0 ], lines[ 3 ] ] and lines[ 3 ].startswith( "[voice" )
    assert " [dm 10:00:00 from x]" in lines
    crash = InboundMessage( "ab12cd34", "k1", "kernel", None, block, False, 0.0 )
    assert render_envelope( [ crash ], zone=NEW_YORK, now=0.0 ) == block                      # the inbox adds nothing to a finished block


def test_the_exit_code_a_refused_configuration_is_78():
    """
    Verify that `lifecycle.EXIT_CONFIGURATION_REFUSED` equals 78.

    Ensures:
        - `lifecycle.EXIT_CONFIGURATION_REFUSED` is 78.

    Raises:
        - AssertionError when `lifecycle.EXIT_CONFIGURATION_REFUSED` does not equal 78.
    """
    assert lifecycle.EXIT_CONFIGURATION_REFUSED == 78


def test_the_three_descriptor_names_of_a_persona():
    """
    Verify build_descriptor_names returns the three persona stream names in order.

    Ensures:
        - build_descriptor_names returns the in, out, and err names for a persona identifier.

    Raises:
        - AssertionError when the returned descriptor names do not match.
    """
    assert build_descriptor_names( "ab12cd34" ) == [ "persona-ab12cd34-in", "persona-ab12cd34-out", "persona-ab12cd34-err" ]


def test_inherited_names_fall_back_to_the_descriptor_number_and_none_means_empty():
    """
    Verify fallback naming and empty results for inherited descriptors.

    Ensures:
        - Missing names fall back to the fd-prefixed descriptor number.
        - Zero or absent inherited descriptor counts return an empty mapping.

    Raises:
        - AssertionError when read_inherited returns an unexpected mapping.
    """
    environment = { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "2", "LISTEN_FDNAMES": "only" }
    assert DescriptorStore( environment=environment ).read_inherited() == { "only": 3, "fd4": 4 }
    assert DescriptorStore( environment={ "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "0" } ).read_inherited() == {}
    assert DescriptorStore( environment={ "LISTEN_PID": str( os.getpid() ) } ).read_inherited() == {}


def test_the_notification_reaches_a_datagram_socket_with_the_descriptors( tmp_path ):
    """
    Verify DescriptorStore sends store and remove datagrams with descriptors.

    Binds a temporary Unix datagram socket to receive systemd notification messages.

    Requires:
        - `tmp_path` is a writable temporary directory path.

    Ensures:
        - Pushing a pipe descriptor sends a store message with ancillary rights.
        - Removing the descriptor name sends a store-remove notification message.
        - The pipe descriptors and server socket are closed after the check.

    Raises:
        - AssertionError when any return value, payload, or ancillary check fails.
    """
    path   = str( tmp_path / "notify.sock" )
    server = socket.socket( socket.AF_UNIX, socket.SOCK_DGRAM )
    server.bind( path )
    try:
        reader, writer = os.pipe()
        store = DescriptorStore( environment={ "NOTIFY_SOCKET": path } )
        assert store.push( "persona-a-in", [ writer ] ) is True
        data, ancillary, _, _ = server.recvmsg( 1024, socket.CMSG_LEN( 4 ) )
        assert data == b"FDSTORE=1\nFDNAME=persona-a-in\n"
        assert ancillary[ 0 ][ :2 ] == ( socket.SOL_SOCKET, socket.SCM_RIGHTS )
        assert store.remove( "persona-a-in" ) is True
        assert server.recv( 1024 ) == b"FDSTOREREMOVE=1\nFDNAME=persona-a-in\n"
        os.close( reader )
        os.close( writer )
    finally:
        server.close()


def test_with_no_notify_socket_nothing_is_sent():
    """
    Verify DescriptorStore.push returns False when the environment has no notify socket.

    Ensures:
        - Calling push on a DescriptorStore with an empty environment returns False.

    Raises:
        - AssertionError when push does not return False.
    """
    assert DescriptorStore( environment={} ).push( "x", [ 1 ] ) is False


def test_a_row_that_is_closed_or_has_no_process_never_reattaches_and_a_closed_row_is_not_planned():
    """
    Verify plan_reattach omits closed rows and marks rows without a process.

    Ensures:
        - An idle row with no process is planned as resume_pending.
        - A closed row is omitted from the plan even if its process is alive.
        - Inherited descriptors for both rows are returned as stray.

    Raises:
        - AssertionError when the plan or stray descriptors differ from expected values.
    """
    rows = [ row( persona_id="a", process_id=None, state="idle" ), row( persona_id="b", process_id=5, state="closed" ) ]
    inherited = { name: number for number, name in enumerate( build_descriptor_names( "a" ) + build_descriptor_names( "b" ), 3 ) }
    plan, stray = plan_reattach( rows, inherited, alive=lambda process_id: True )
    assert plan == { "a": "resume_pending" } and sorted( stray ) == [ 3, 4, 5, 6, 7, 8 ]


def test_the_crash_guard_counts_only_inside_the_window_and_a_count_of_one_fires_at_once():
    """
    Verify CrashGuard window expiration and immediate firing when the threshold is one.

    Events expire at the exact window boundary, so only events inside the window count toward the limit.

    Ensures:
        - An event at the exact window boundary expires the prior event.
        - A second event inside the window triggers the guard.
        - A guard with a threshold of one triggers on the first event.

    Raises:
        - AssertionError when any assertion fails.
    """
    guard = CrashGuard( 2, 10 )
    start = at( "2026-11-10 22:00:00" )
    assert not guard.record( "a", start )
    assert not guard.record( "a", start + timedelta( minutes=10 ) )        # the first has aged out at exactly ten minutes
    assert guard.record( "a", start + timedelta( minutes=11 ) )
    assert CrashGuard( 1, 10 ).record( "z", start ) is True


def test_the_kernel_block_and_the_time_it_carries():
    """
    Verify kernel and crash block formatting with timestamps.

    Ensures:
        - build_kernel_block includes hours, minutes, and seconds in the header.
        - build_crash_block includes seconds in the header and omits seconds in the body.

    Raises:
        - AssertionError when either formatted block does not match the expected text.
    """
    assert build_kernel_block( at( "2026-11-10 22:05:09" ), "restarted", "The kernel restarted." ) == "[kernel 22:05:09 restarted]\nThe kernel restarted."
    assert build_crash_block( at( "2026-11-10 22:05:09" ), "exit 1" ) == "[kernel 22:05:09 crashed exit 1]\nYour previous turn ended without a result at 22:05."


def test_a_memento_is_not_due_at_exactly_the_limit_and_a_row_with_no_turn_is_skipped():
    """
    Verify find_due_mementos excludes exact-limit rows and rows without a turn.

    Checks idle personas at the 24-hour limit, without a last turn, and one second past the limit.

    Ensures:
        - Only the persona past the 24-hour threshold is returned as due.

    Raises:
        - AssertionError when find_due_mementos includes boundary or turnless rows.
    """
    rows   = [ row( persona_id="edge", state="idle", last_turn_at=at( "2026-11-10 20:00:00" ) ),
               row( persona_id="idle", state="idle", last_turn_at=None ),
               row( persona_id="over", state="idle", last_turn_at=at( "2026-11-10 20:00:01" ) ) ]
    newest = { "edge": at( "2026-11-09 20:00:00" ), "over": at( "2026-11-09 20:00:00" ) }
    assert find_due_mementos( rows, newest, 24 ) == [ "over" ]


# ---- the job table

def make_scheduler( jobs, last_run=None ):
    """
    Build a test Scheduler wired to in-memory capture lists and a fake clock.

    The monotonic clock alternates between 10.0 and 10.25 for up to 40 reads.

    Ensures:
        - Returns a (scheduler, log, saved) tuple.
        - log collects (kind, data) pairs passed to write_record.
        - saved collects dict copies of tables passed to save_last_run.

    Raises:
        - nothing
    """
    log, saved = [], []
    ticks      = iter( [ 10.0, 10.25 ] * 20 )
    scheduler  = Scheduler( jobs, last_run, write_record=lambda kind, data: log.append( ( kind, data ) ),
                            save_last_run=lambda table: saved.append( dict( table ) ), monotonic=lambda: next( ticks ) )
    return scheduler, log, saved


def test_a_run_writes_started_then_finished_with_the_duration_and_persists_the_last_run():
    """
    Verify that a job run logs start and finish events and saves the run timestamp.

    Ensures:
        - `scheduler.tick` returns True for the executed job.
        - The log records `job.started` followed by `job.finished` with duration and detail.
        - The persistence store records the job name mapped to the run timestamp.

    Raises:
        - AssertionError when the tick result, event log, or saved timestamps do not match.
    """
    start = at( "2026-11-10 04:00:00" )
    scheduler, log, saved = make_scheduler( [ Job( "log.sweep", Every( 3600 ), lambda now: { "removed": 2 } ) ] )
    assert scheduler.tick( start ) == { "log.sweep": True }
    assert log == [ ( "job.started", { "name": "log.sweep" } ),
                    ( "job.finished", { "name": "log.sweep", "ok": True, "duration_ms": 250, "detail": { "removed": 2 } } ) ]
    assert saved == [ { "log.sweep": start } ]


def test_a_detail_with_ok_false_is_a_failed_run_and_a_raise_carries_the_error_text():
    """
    Verify failed job runs and error details in the scheduler log.

    Ensures:
        - A job returning ok=False is reported as failed with its detail preserved.
        - A job raising an exception is reported as failed with its error text logged.

    Raises:
        - nothing
    """
    scheduler, log, _ = make_scheduler( [ Job( "memento.verify", Every( 60 ), lambda now: { "ok": False, "due": [ "a" ] } ),
                                          Job( "tree.sweep", Every( 60 ), lambda now: 1 / 0 ) ] )
    assert scheduler.tick( at( "2026-11-10 04:00:00" ) ) == { "memento.verify": False, "tree.sweep": False }
    finished = { data[ "name" ]: data for kind, data in log if kind == "job.finished" }
    assert finished[ "memento.verify" ][ "detail" ] == { "ok": False, "due": [ "a" ] }
    assert finished[ "tree.sweep" ][ "detail" ] == { "error": "ZeroDivisionError('division by zero')" }


def test_a_job_that_returns_nothing_is_ok_with_an_empty_detail():
    """
    Verify a job returning None succeeds and logs an empty detail dictionary.

    Ensures:
        - The job ticks as successful and its log entry has an empty detail mapping.

    Raises:
        - AssertionError when the tick result or logged detail differs from expectations.
    """
    scheduler, log, _ = make_scheduler( [ Job( "log.sweep", Every( 60 ), lambda now: None ) ] )
    assert scheduler.tick( at( "2026-11-10 04:00:00" ) ) == { "log.sweep": True }
    assert log[ -1 ][ 1 ][ "detail" ] == {}


def test_a_forced_run_says_so_and_does_not_wait_for_the_cadence():
    """
    Verify forced runs execute outside cadence, log forced=True, and update last_run.

    Ensures:
        - A daily job not yet due is excluded from list_due_jobs.
        - Calling force runs the job immediately and returns True.
        - The job.started log entry records forced=True and last_run updates to the run time.

    Raises:
        - AssertionError when any scheduler or log assertion fails.
    """
    start = at( "2026-11-10 04:00:00" )
    scheduler, log, _ = make_scheduler( [ Job( "archive.sweep", Daily( time_of_day( 4, 0 ), NEW_YORK ), lambda now: {} ) ], { "archive.sweep": start } )
    assert scheduler.list_due_jobs( start + timedelta( hours=1 ) ) == []
    assert scheduler.force( "archive.sweep", start + timedelta( hours=1 ), forced=True ) is True
    assert log[ 0 ] == ( "job.started", { "name": "archive.sweep", "forced": True } )
    assert scheduler.last_run[ "archive.sweep" ] == start + timedelta( hours=1 )


def test_a_job_that_is_running_is_skipped_never_overlapped_and_is_not_listed_due():
    """
    Verify that a running job is skipped on reentry and omitted from due jobs.

    Ensures:
        - `list_due_jobs` excludes the running job during its callback.
        - `force` returns `None` and logs a `job.skipped` event with reason `running`.
        - The job is removed from `scheduler.running` once the callback completes.

    Raises:
        - nothing
    """
    start = at( "2026-11-10 04:00:00" )
    holder = {}
    def reenter( now ):
        """
        Record due jobs and a forced log.sweep run on the held scheduler.

        Requires:
            - holder contains a "scheduler" entry with list_due_jobs and force methods.

        Ensures:
            - holder["listed"] stores the return value of list_due_jobs(now).
            - holder["skipped"] stores the return value of force("log.sweep", now).
            - returns an empty dictionary.

        Raises:
            - nothing
        """
        holder[ "listed" ]  = holder[ "scheduler" ].list_due_jobs( now )
        holder[ "skipped" ] = holder[ "scheduler" ].force( "log.sweep", now )
        return {}
    scheduler, log, _ = make_scheduler( [ Job( "log.sweep", Every( 60 ), reenter ) ] )
    holder[ "scheduler" ] = scheduler
    scheduler.tick( start )
    assert holder == { "scheduler": scheduler, "listed": [], "skipped": None }
    assert ( "job.skipped", { "name": "log.sweep", "reason": "running" } ) in log
    assert "log.sweep" not in scheduler.running


def test_a_disabled_job_is_never_due():
    """
    Verify that a disabled job is excluded from due jobs.

    Ensures:
        - `list_due_jobs` returns an empty list when the only registered job is disabled.

    Raises:
        - AssertionError when a disabled job is returned as due.
    """
    scheduler, _, _ = make_scheduler( [ Job( "archive.sweep", Every( 60 ), lambda now: {}, enabled=False ) ] )
    assert scheduler.list_due_jobs( at( "2026-11-10 04:00:00" ) ) == []


def test_a_job_that_has_never_run_is_due_at_once():
    """
    Verify that a job with no prior run is immediately due.

    Ensures:
        - scheduler.list_due_jobs returns the unrun job on the first check.

    Raises:
        - AssertionError when the unrun job is not reported as due.
    """
    scheduler, _, _ = make_scheduler( [ Job( "log.sweep", Every( 3600 ), lambda now: {} ) ] )
    assert scheduler.list_due_jobs( at( "2026-11-10 04:00:00" ) ) == [ "log.sweep" ]


def test_every_is_due_exactly_at_its_interval():
    """
    Verify that Every.find_next_after returns the start time plus its interval.

    Ensures:
        - Asserts that a 3600-second interval advances the timestamp by one hour.

    Raises:
        - AssertionError when the next timestamp does not equal start plus one hour.
    """
    start = at( "2026-11-10 04:00:00" )
    assert Every( 3600 ).find_next_after( start ) == start + timedelta( hours=1 )


def test_daily_in_a_winter_and_a_summer_zone_reads_the_same_wall_clock():
    """
    Verify Daily returns the expected wall-clock time across local and UTC inputs.

    Ensures:
        - Exact boundary, one-second-before, and UTC inputs resolve to the expected next 03:30 New York occurrence.

    Raises:
        - AssertionError when any next-occurrence check fails.
    """
    daily = Daily( time_of_day( 3, 30 ), NEW_YORK )
    assert daily.find_next_after( at( "2026-07-01 03:30:00" ) ) == at( "2026-07-02 03:30:00" )
    assert daily.find_next_after( at( "2026-07-01 03:29:59" ) ) == at( "2026-07-01 03:30:00" )
    assert daily.find_next_after( datetime( 2026, 7, 1, 12, 0, tzinfo=timezone.utc ) ) == at( "2026-07-02 03:30:00" )


def test_the_default_table_is_the_five_jobs_at_their_cadences_in_the_application_zone():
    """
    Verify build_default_jobs creates the five default jobs with expected cadences.

    Checks job names, daily time-zone cadences, hourly intervals, enabled flags, and missing-runner errors.

    Ensures:
        - All assertions on default job definitions and KeyError handling pass.

    Raises:
        - AssertionError when any default job assertion fails.
    """
    names = [ "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" ]
    jobs  = build_default_jobs( NEW_YORK, { name: ( lambda now: {} ) for name in names }, True, False )
    assert [ job.name for job in jobs ] == names
    cadence = { job.name: job.cadence for job in jobs }
    assert cadence[ "memento.verify" ] == Daily( time_of_day( 3, 30 ), NEW_YORK )
    assert cadence[ "archive.sweep" ]  == Daily( time_of_day( 4, 0 ), NEW_YORK )
    assert cadence[ "usage.rollup" ]   == Daily( time_of_day( 0, 10 ), NEW_YORK )
    assert cadence[ "log.sweep" ] == Every( 3600 ) and cadence[ "tree.sweep" ] == Every( 3600 )
    assert [ job.enabled for job in jobs ] == [ True, False, True, True, True ]
    with pytest.raises( KeyError ): build_default_jobs( NEW_YORK, {}, True, True )


def test_the_last_run_table_round_trips_with_offsets_and_a_missing_file_is_a_first_run( tmp_path ):
    """
    Verify last-run table persistence with timezone offsets and missing-file handling.

    Checks that a missing file returns an empty dict, timestamps serialize with offsets, and no temporary files remain in the directory.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - All assertions on read_last_run, write_last_run, and directory contents pass.

    Raises:
        - AssertionError when any persistence or formatting check fails.
    """
    path = str( tmp_path / "kernel" / "jobs.json" )
    assert read_last_run( path, NEW_YORK ) == {}
    table = { "memento.verify": at( "2026-11-10 03:31:00" ), "log.sweep": datetime( 2026, 11, 10, 9, 0, tzinfo=timezone.utc ) }
    write_last_run( path, table, NEW_YORK )
    assert read_last_run( path, NEW_YORK ) == table
    assert json.load( open( path ) )[ "memento.verify" ] == "2026-11-10T03:31:00.000000-05:00"
    assert json.load( open( path ) )[ "log.sweep" ] == "2026-11-10T04:00:00.000000-05:00"          # a UTC time is written as local time
    assert os.listdir( os.path.dirname( path ) ) == [ "jobs.json" ]


@pytest.mark.parametrize( "content", [ "not json", "[1]" ] )
def test_a_corrupt_last_run_table_is_refused_not_read_as_a_first_run( tmp_path, content ):
    """
    Verify that read_last_run rejects corrupt or non-object JSON files with ValueError.

    Requires:
        - `tmp_path` is a writable temporary directory.
        - `content` is a malformed JSON string or a JSON value that is not an object.

    Ensures:
        - `read_last_run` raises `ValueError` when reading `jobs.json` containing `content`.

    Raises:
        - nothing
    """
    path = tmp_path / "jobs.json"
    path.write_text( content )
    with pytest.raises( ValueError ): read_last_run( str( path ), NEW_YORK )


def test_a_kernel_down_for_twelve_days_runs_each_due_job_once_from_the_persisted_table( tmp_path ):
    """
    Verify that a twelve-day outage runs each due default job once and updates the table.

    Requires:
        - tmp_path is a writable directory for the persisted last-run file

    Ensures:
        - all five default jobs run once on the first tick after the outage
        - a second tick thirty seconds later runs no jobs
        - the persisted last-run file records the new timestamp for archive.sweep

    Raises:
        - AssertionError when any scheduler result or persisted timestamp does not match
    """
    path   = str( tmp_path / "jobs.json" )
    write_last_run( path, { "memento.verify": at( "2026-10-29 03:30:00" ), "archive.sweep": at( "2026-10-29 04:00:00" ) }, NEW_YORK )
    ran    = []
    names  = [ "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" ]
    jobs   = build_default_jobs( NEW_YORK, { name: ( lambda now, name=name: ran.append( name ) or {} ) for name in names }, True, True )
    scheduler = Scheduler( jobs, read_last_run( path, NEW_YORK ), save_last_run=lambda table: write_last_run( path, table, NEW_YORK ) )
    now    = at( "2026-11-10 05:00:00" )
    assert sorted( scheduler.tick( now ) ) == sorted( names )
    assert sorted( ran ) == sorted( names )
    assert scheduler.tick( now + timedelta( seconds=30 ) ) == {}
    assert read_last_run( path, NEW_YORK )[ "archive.sweep" ] == now


def test_the_stop_budget_fits_the_defaults_and_refuses_one_second_more():
    """
    Verify the plain stop's budget as the lifecycle spec's reference tests have it.

    Ensures:
        - the defaults, 180 and 10, take 220 of the unit's 230 seconds and pass
        - 190 and 10 is the limit itself and passes; 191 and 10, or 180 and 16, is refused
    """
    assert get_stop_budget_seconds( 180, 10 ) == 220
    check_stop_budget( 180, 10 )
    check_stop_budget( 190, 10 )
    with pytest.raises( ValueError, match="kernel stop drain seconds \\(191\\)" ):
        check_stop_budget( 191, 10 )
    with pytest.raises( ValueError ):
        check_stop_budget( 180, 16 )


def test_the_card_wait_at_the_stop_is_what_is_left_of_the_units_limit():
    """
    Verify the stop's card wait shrinks to what is left before the margin.

    It never goes below nought.
    """
    assert [ get_stop_card_wait_seconds( elapsed ) for elapsed in ( 0, 210, 215, 225, 400 ) ] == [ 10, 10, 5, 0, 0 ]


def test_the_units_stop_limit_is_the_templates_timeout_stop_sec():
    """
    Verify UNIT_STOP_LIMIT_SECONDS repeats the unit template's `TimeoutStopSec`.

    So the budget is checked against the unit's own number.
    """
    template = ( get_package_root() / "lupin-kernel.service" ).read_text()
    assert f"TimeoutStopSec={UNIT_STOP_LIMIT_SECONDS}\n" in template


def test_find_names_to_release_names_every_inherited_name_no_reattached_row_uses_in_name_order():
    """
    Verify the names a start takes out of the descriptor store (row 284, question 4).

    Ensures:
        - every inherited name a reattached row does not use is named, sorted; a reattached row's names are not
        - a reattached name the store did not hand back adds nothing; no inherited name gives an empty list

    Raises:
        - AssertionError when the list differs
    """
    kept     = build_descriptor_names( "aaaa0001" )
    killed   = build_descriptor_names( "aaaa0002" )
    released = find_names_to_release( { name: 3 for name in kept + killed + [ "fd9" ] }, kept + [ "persona-gone-in" ] )
    assert released == sorted( killed + [ "fd9" ] )
    assert find_names_to_release( {}, kept ) == []


# ---------------------------------------------------------------- the stop's outcome and Voice-5's count (rows 291 and 282)

def test_row_291_an_engine_that_finished_is_drained_and_in_no_turn():
    """Verify an engine that finished in the drain is drained, with no mark of a cut turn."""
    assert lifecycle.decide_stop_outcome( False, False ) == ( "drained", False )


def test_row_291_a_turn_that_was_cut_is_cut_and_in_its_turn():
    """Verify a turn still running when the drain ran out is cut, and marked in its turn."""
    assert lifecycle.decide_stop_outcome( True, False ) == ( "cut", True )


def test_row_291_a_cut_turn_whose_engine_had_to_be_killed_is_killed_and_in_its_turn():
    """Verify a cut turn whose engine needed SIGKILL is killed and keeps the mark."""
    assert lifecycle.decide_stop_outcome( True, True ) == ( "killed", True )


def test_row_291_an_idle_engine_that_had_to_be_killed_was_in_no_turn():
    """Verify an idle engine that needed SIGKILL is killed with no mark of a cut turn."""
    assert lifecycle.decide_stop_outcome( False, True ) == ( "killed", False )


def test_row_282_every_result_has_a_record():
    """Verify a folder with nothing left out expects one record per result frame."""
    assert lifecycle.count_expected_voice_results( 4, 0, 0 ) == 4


def test_row_282_an_interrupted_turn_and_a_refused_launch_are_left_out():
    """Verify an interrupted turn and a refused launch each take one from the count."""
    assert lifecycle.count_expected_voice_results( 5, 1, 1 ) == 3


def test_row_282_a_folder_holding_only_a_refused_launch_expects_none():
    """Verify a folder holding only a refused launch expects no record."""
    assert lifecycle.count_expected_voice_results( 1, 0, 1 ) == 0


def test_row_282_more_left_out_than_read_is_refused():
    """Verify a count that would fall below nought raises ValueError."""
    with pytest.raises( ValueError ): lifecycle.count_expected_voice_results( 1, 1, 1 )
