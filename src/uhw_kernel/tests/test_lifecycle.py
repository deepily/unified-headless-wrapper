"""Lifecycle-1 (kernel lifecycle spec, Section 15): the ten unit tests of Section 12 for `lifecycle.py` and `jobs.py`, renamed
under the naming rule, then the unit tests of every other stated value."""
import json
import os
import socket
from datetime import datetime, time as time_of_day, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import lifecycle
from uhw_kernel.jobs import Daily, Every, Job, Scheduler, build_default_jobs, read_last_run, write_last_run
from uhw_kernel.registry import PersonaRow
from uhw_kernel.lifecycle import ( CrashGuard, DescriptorStore, StopSequence, build_crash_block, build_descriptor_names,
                                   build_kernel_block, discard_partial_line, find_due_mementos, plan_reattach )

NEW_YORK = ZoneInfo( "America/New_York" )


def at( text ):
    return datetime.fromisoformat( text ).replace( tzinfo=NEW_YORK )


def row( persona_id, state="idle", process_id=None, last_turn_at=None ):
    """A registry row, the one shape every module reads (a dataclass); `last_turn_at` is given as a datetime and stored as epoch seconds."""
    return PersonaRow( persona_id, "implementer", "agy", "m", "p", "s", "/w", state=state, process_id=process_id,
                       last_turn_at=None if last_turn_at is None else last_turn_at.timestamp() )


# ---- the ten tests of the spec's Section 12 (Lifecycle-1)

def test_descriptor_store_push_and_remove_speak_the_protocol():
    sent  = []
    store = DescriptorStore( environment={ "NOTIFY_SOCKET": "/run/x" }, sender=lambda text, descriptors: sent.append( ( text, descriptors ) ) or True )
    store.push( "persona-ab12cd34-in", [ 7 ] )
    store.remove( "persona-ab12cd34-in" )
    assert sent[ 0 ] == ( "FDSTORE=1\nFDNAME=persona-ab12cd34-in\n", [ 7 ] )
    assert sent[ 1 ] == ( "FDSTOREREMOVE=1\nFDNAME=persona-ab12cd34-in\n", [] )


def test_inherited_names_map_to_descriptors_from_three():
    environment = { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "3", "LISTEN_FDNAMES": "persona-a-in:persona-a-out:persona-a-err" }
    assert DescriptorStore( environment=environment ).read_inherited() == { "persona-a-in": 3, "persona-a-out": 4, "persona-a-err": 5 }
    assert DescriptorStore( environment={ "LISTEN_PID": "1", "LISTEN_FDS": "3" } ).read_inherited() == {}


def test_reattach_plan_needs_live_process_and_all_three_descriptors():
    rows = [ row( persona_id="a", process_id=10, state="idle" ),
             row( persona_id="b", process_id=11, state="busy" ),
             row( persona_id="c", process_id=12, state="idle" ),
             row( persona_id="d", process_id=None, state="closed" ) ]
    inherited = { name: number for number, name in enumerate( build_descriptor_names( "a" ) + build_descriptor_names( "b" )[ :2 ] + [ "persona-zz-in" ], 3 ) }
    plan, stray = plan_reattach( rows, inherited, alive=lambda process_id: process_id != 12 )
    assert plan == { "a": "reattach", "b": "resume_pending", "c": "resume_pending" }
    assert sorted( stray ) == [ 6, 7, 8 ]      # b's two and the orphan are closed


def test_partial_line_is_discarded_once():
    assert discard_partial_line( b'tial"}\n{"type":"text"}\n' ) == ( 7, b'{"type":"text"}\n' )
    assert discard_partial_line( b"no newline yet" ) == ( 14, b"" )
    assert discard_partial_line( b"\nabc" ) == ( 1, b"abc" )                  # a newline first: only it is dropped


def test_stop_sequence_idle_closed_busy_drained_or_cut_then_term_then_kill():
    sequence = StopSequence( drain_seconds=180, grace_seconds=10 )
    start    = at( "2026-11-10 22:00:00" )
    rows     = [ row( persona_id="idle1", state="idle" ), row( persona_id="busyA", state="busy" ), row( persona_id="busyB", state="busy" ) ]
    assert sequence.begin( rows, start ) == [ ( "close", "idle1" ) ]
    assert sequence.handle_result( "busyA", start + timedelta( seconds=30 ) ) == [ ( "close", "busyA" ) ]
    sequence.handle_exit( "idle1" )
    sequence.handle_exit( "busyA" )
    assert sequence.list_due_actions( start + timedelta( seconds=179 ) ) == []
    assert sequence.list_due_actions( start + timedelta( seconds=180 ) ) == [ ( "close", "busyB" ) ]
    assert sequence.list_due_actions( start + timedelta( seconds=190 ) ) == [ ( "term", "busyB" ) ]
    assert sequence.list_due_actions( start + timedelta( seconds=200 ) ) == [ ( "kill", "busyB" ) ]
    assert sequence.is_finished() and sequence.summarize() == { "drained": 2, "cut": 0, "killed": 1 }


def test_crash_guard_three_in_ten_minutes():
    guard = CrashGuard( 3, 10 )
    start = at( "2026-11-10 22:00:00" )
    assert not guard.record( "a", start ) and not guard.record( "a", start + timedelta( minutes=4 ) )
    assert guard.record( "a", start + timedelta( minutes=9 ) )
    guard.clear( "a" )
    assert not guard.record( "a", start + timedelta( minutes=9, seconds=1 ) )
    assert not guard.record( "b", start ) and not guard.record( "b", start + timedelta( minutes=11 ) ) and not guard.record( "b", start + timedelta( minutes=22 ) )


def test_crash_block_grammar_and_interrupted_message():
    block = build_crash_block( at( "2026-11-10 22:05:09" ), "oom_killed", "[voice 22:04:51 from human]\nplease rebase the branch" )
    assert block.splitlines()[ 0 ] == "[kernel 22:05:09 crashed oom_killed]"
    assert "[voice 22:04:51 from human]" in block and "please rebase the branch" in block
    assert build_crash_block( at( "2026-11-10 22:05:09" ), "exit 1" ).count( "\n" ) == 1


def test_daily_job_runs_once_on_catch_up_and_keeps_local_time_across_dst():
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
    log = []
    def fail( now ): raise RuntimeError( "disk" )
    scheduler = Scheduler( [ Job( "archive.sweep", Every( 3600 ), fail ) ], write_record=lambda kind, data: log.append( ( kind, data ) ) )
    start = at( "2026-11-10 04:00:00" )
    assert scheduler.tick( start ) == { "archive.sweep": False }
    assert log[ -1 ][ 0 ] == "job.finished" and log[ -1 ][ 1 ][ "ok" ] is False
    assert scheduler.list_due_jobs( start + timedelta( minutes=59 ) ) == []
    assert scheduler.list_due_jobs( start + timedelta( hours=1 ) ) == [ "archive.sweep" ]


def test_memento_due_is_relative_to_the_last_turn():
    rows = [ row( persona_id="worked", state="idle", last_turn_at=at( "2026-11-10 20:00:00" ) ),
             row( persona_id="slept",  state="idle", last_turn_at=at( "2026-11-01 20:00:00" ) ),
             row( persona_id="fresh",  state="idle", last_turn_at=at( "2026-11-10 20:00:00" ) ),
             row( persona_id="never",  state="idle", last_turn_at=at( "2026-11-10 09:00:00" ) ),
             row( persona_id="gone",   state="closed", last_turn_at=at( "2026-11-10 09:00:00" ) ) ]
    newest = { "worked": at( "2026-11-08 20:00:00" ), "slept": at( "2026-11-01 19:00:00" ), "fresh": at( "2026-11-10 08:00:00" ) }
    assert find_due_mementos( rows, newest, 24 ) == [ "worked", "never" ]


# ---- the other stated values

def test_a_crash_block_repeats_a_sanitized_message_whose_own_head_stays_at_column_zero():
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
    assert lifecycle.EXIT_CONFIGURATION_REFUSED == 78


def test_the_three_descriptor_names_of_a_persona():
    assert build_descriptor_names( "ab12cd34" ) == [ "persona-ab12cd34-in", "persona-ab12cd34-out", "persona-ab12cd34-err" ]


def test_inherited_names_fall_back_to_the_descriptor_number_and_none_means_empty():
    environment = { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "2", "LISTEN_FDNAMES": "only" }
    assert DescriptorStore( environment=environment ).read_inherited() == { "only": 3, "fd4": 4 }
    assert DescriptorStore( environment={ "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "0" } ).read_inherited() == {}
    assert DescriptorStore( environment={ "LISTEN_PID": str( os.getpid() ) } ).read_inherited() == {}


def test_the_notification_reaches_a_datagram_socket_with_the_descriptors( tmp_path ):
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
    assert DescriptorStore( environment={} ).push( "x", [ 1 ] ) is False


def test_a_row_that_is_closed_or_has_no_process_never_reattaches_and_a_closed_row_is_not_planned():
    rows = [ row( persona_id="a", process_id=None, state="idle" ), row( persona_id="b", process_id=5, state="closed" ) ]
    inherited = { name: number for number, name in enumerate( build_descriptor_names( "a" ) + build_descriptor_names( "b" ), 3 ) }
    plan, stray = plan_reattach( rows, inherited, alive=lambda process_id: True )
    assert plan == { "a": "resume_pending" } and sorted( stray ) == [ 3, 4, 5, 6, 7, 8 ]


def test_a_stop_closes_an_awaiting_human_engine_at_once_and_a_cut_outcome_stands_after_the_exit():
    sequence = StopSequence( drain_seconds=5, grace_seconds=2 )
    start    = at( "2026-11-10 22:00:00" )
    assert sequence.begin( [ row( persona_id="w", state="awaiting_human" ), row( persona_id="b", state="busy" ) ], start ) == [ ( "close", "w" ) ]
    assert sequence.handle_result( "w", start ) == []                     # not draining: a result changes nothing
    assert sequence.list_due_actions( start + timedelta( seconds=2 ) ) == [ ( "term", "w" ) ]
    assert sequence.list_due_actions( start + timedelta( seconds=5 ) ) == [ ( "kill", "w" ), ( "close", "b" ) ]
    sequence.handle_exit( "b" )
    assert sequence.outcome[ "b" ] == "cut"


def test_a_stop_with_a_zero_drain_closes_a_busy_engine_without_waiting():
    sequence = StopSequence( drain_seconds=0, grace_seconds=10 )
    start    = at( "2026-11-10 22:00:00" )
    sequence.begin( [ row( persona_id="b", state="busy" ) ], start )
    assert sequence.list_due_actions( start ) == [ ( "close", "b" ) ]
    assert sequence.outcome == { "b": "cut" }


def test_the_summary_counts_cut_and_killed_apart():
    sequence = StopSequence( drain_seconds=1, grace_seconds=1 )
    start    = at( "2026-11-10 22:00:00" )
    sequence.begin( [ row( persona_id="x", state="busy" ), row( persona_id="y", state="busy" ) ], start )
    sequence.handle_result( "x", start )
    sequence.handle_exit( "x" )
    sequence.list_due_actions( start + timedelta( seconds=1 ) )
    sequence.handle_exit( "y" )
    assert sequence.summarize() == { "drained": 1, "cut": 1, "killed": 0 }


def test_the_crash_guard_counts_only_inside_the_window_and_a_count_of_one_fires_at_once():
    guard = CrashGuard( 2, 10 )
    start = at( "2026-11-10 22:00:00" )
    assert not guard.record( "a", start )
    assert not guard.record( "a", start + timedelta( minutes=10 ) )        # the first has aged out at exactly ten minutes
    assert guard.record( "a", start + timedelta( minutes=11 ) )
    assert CrashGuard( 1, 10 ).record( "z", start ) is True


def test_the_kernel_block_and_the_time_it_carries():
    assert build_kernel_block( at( "2026-11-10 22:05:09" ), "restarted", "The kernel restarted." ) == "[kernel 22:05:09 restarted]\nThe kernel restarted."
    assert build_crash_block( at( "2026-11-10 22:05:09" ), "exit 1" ) == "[kernel 22:05:09 crashed exit 1]\nYour previous turn ended without a result at 22:05."


def test_a_memento_is_not_due_at_exactly_the_limit_and_a_row_with_no_turn_is_skipped():
    rows   = [ row( persona_id="edge", state="idle", last_turn_at=at( "2026-11-10 20:00:00" ) ),
               row( persona_id="idle", state="idle", last_turn_at=None ),
               row( persona_id="over", state="idle", last_turn_at=at( "2026-11-10 20:00:01" ) ) ]
    newest = { "edge": at( "2026-11-09 20:00:00" ), "over": at( "2026-11-09 20:00:00" ) }
    assert find_due_mementos( rows, newest, 24 ) == [ "over" ]


# ---- the job table

def make_scheduler( jobs, last_run=None ):
    log, saved = [], []
    ticks      = iter( [ 10.0, 10.25 ] * 20 )
    scheduler  = Scheduler( jobs, last_run, write_record=lambda kind, data: log.append( ( kind, data ) ),
                            save_last_run=lambda table: saved.append( dict( table ) ), monotonic=lambda: next( ticks ) )
    return scheduler, log, saved


def test_a_run_writes_started_then_finished_with_the_duration_and_persists_the_last_run():
    start = at( "2026-11-10 04:00:00" )
    scheduler, log, saved = make_scheduler( [ Job( "log.sweep", Every( 3600 ), lambda now: { "removed": 2 } ) ] )
    assert scheduler.tick( start ) == { "log.sweep": True }
    assert log == [ ( "job.started", { "name": "log.sweep" } ),
                    ( "job.finished", { "name": "log.sweep", "ok": True, "duration_ms": 250, "detail": { "removed": 2 } } ) ]
    assert saved == [ { "log.sweep": start } ]


def test_a_detail_with_ok_false_is_a_failed_run_and_a_raise_carries_the_error_text():
    scheduler, log, _ = make_scheduler( [ Job( "memento.verify", Every( 60 ), lambda now: { "ok": False, "due": [ "a" ] } ),
                                          Job( "tree.sweep", Every( 60 ), lambda now: 1 / 0 ) ] )
    assert scheduler.tick( at( "2026-11-10 04:00:00" ) ) == { "memento.verify": False, "tree.sweep": False }
    finished = { data[ "name" ]: data for kind, data in log if kind == "job.finished" }
    assert finished[ "memento.verify" ][ "detail" ] == { "ok": False, "due": [ "a" ] }
    assert finished[ "tree.sweep" ][ "detail" ] == { "error": "ZeroDivisionError('division by zero')" }


def test_a_job_that_returns_nothing_is_ok_with_an_empty_detail():
    scheduler, log, _ = make_scheduler( [ Job( "log.sweep", Every( 60 ), lambda now: None ) ] )
    assert scheduler.tick( at( "2026-11-10 04:00:00" ) ) == { "log.sweep": True }
    assert log[ -1 ][ 1 ][ "detail" ] == {}


def test_a_forced_run_says_so_and_does_not_wait_for_the_cadence():
    start = at( "2026-11-10 04:00:00" )
    scheduler, log, _ = make_scheduler( [ Job( "archive.sweep", Daily( time_of_day( 4, 0 ), NEW_YORK ), lambda now: {} ) ], { "archive.sweep": start } )
    assert scheduler.list_due_jobs( start + timedelta( hours=1 ) ) == []
    assert scheduler.force( "archive.sweep", start + timedelta( hours=1 ), forced=True ) is True
    assert log[ 0 ] == ( "job.started", { "name": "archive.sweep", "forced": True } )
    assert scheduler.last_run[ "archive.sweep" ] == start + timedelta( hours=1 )


def test_a_job_that_is_running_is_skipped_never_overlapped_and_is_not_listed_due():
    start = at( "2026-11-10 04:00:00" )
    holder = {}
    def reenter( now ):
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
    scheduler, _, _ = make_scheduler( [ Job( "archive.sweep", Every( 60 ), lambda now: {}, enabled=False ) ] )
    assert scheduler.list_due_jobs( at( "2026-11-10 04:00:00" ) ) == []


def test_a_job_that_has_never_run_is_due_at_once():
    scheduler, _, _ = make_scheduler( [ Job( "log.sweep", Every( 3600 ), lambda now: {} ) ] )
    assert scheduler.list_due_jobs( at( "2026-11-10 04:00:00" ) ) == [ "log.sweep" ]


def test_every_is_due_exactly_at_its_interval():
    start = at( "2026-11-10 04:00:00" )
    assert Every( 3600 ).find_next_after( start ) == start + timedelta( hours=1 )


def test_daily_in_a_winter_and_a_summer_zone_reads_the_same_wall_clock():
    daily = Daily( time_of_day( 3, 30 ), NEW_YORK )
    assert daily.find_next_after( at( "2026-07-01 03:30:00" ) ) == at( "2026-07-02 03:30:00" )
    assert daily.find_next_after( at( "2026-07-01 03:29:59" ) ) == at( "2026-07-01 03:30:00" )
    assert daily.find_next_after( datetime( 2026, 7, 1, 12, 0, tzinfo=timezone.utc ) ) == at( "2026-07-02 03:30:00" )


def test_the_default_table_is_the_five_jobs_at_their_cadences_in_the_application_zone():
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
    path = str( tmp_path / "kernel" / "jobs.json" )
    assert read_last_run( path, NEW_YORK ) == {}
    table = { "memento.verify": at( "2026-11-10 03:31:00" ), "log.sweep": datetime( 2026, 11, 10, 9, 0, tzinfo=timezone.utc ) }
    write_last_run( path, table )
    assert read_last_run( path, NEW_YORK ) == table
    assert json.load( open( path ) )[ "memento.verify" ] == "2026-11-10T03:31:00-05:00"
    assert os.listdir( os.path.dirname( path ) ) == [ "jobs.json" ]


@pytest.mark.parametrize( "content", [ "not json", "[1]" ] )
def test_a_corrupt_last_run_table_is_refused_not_read_as_a_first_run( tmp_path, content ):
    path = tmp_path / "jobs.json"
    path.write_text( content )
    with pytest.raises( ValueError ): read_last_run( str( path ), NEW_YORK )


def test_a_kernel_down_for_twelve_days_runs_each_due_job_once_from_the_persisted_table( tmp_path ):
    path   = str( tmp_path / "jobs.json" )
    write_last_run( path, { "memento.verify": at( "2026-10-29 03:30:00" ), "archive.sweep": at( "2026-10-29 04:00:00" ) } )
    ran    = []
    names  = [ "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" ]
    jobs   = build_default_jobs( NEW_YORK, { name: ( lambda now, name=name: ran.append( name ) or {} ) for name in names }, True, True )
    scheduler = Scheduler( jobs, read_last_run( path, NEW_YORK ), save_last_run=lambda table: write_last_run( path, table ) )
    now    = at( "2026-11-10 05:00:00" )
    assert sorted( scheduler.tick( now ) ) == sorted( names )
    assert sorted( ran ) == sorted( names )
    assert scheduler.tick( now + timedelta( seconds=30 ) ) == {}
    assert read_last_run( path, NEW_YORK )[ "archive.sweep" ] == now
