"""
Capacity-1 to Capacity-5 (host capacity spec, Section 11 and its amendments of 2026-11-21): capacity.py on the
reference fixtures of Section 10, brought under the amendments and the naming rule, and the kill and the deferred wake
told through `manager_advice` with fake writers.
"""

import collections

import pytest

from uhw_kernel.admission import defer_wake
from uhw_kernel.capacity import ( GIBIBYTE, CgroupReader, HostConfig, HostPressure, MemoryLines, build_oom_killed_record,
                                  build_scope_command, build_slice_command, check_capacity, count_fitting,
                                  decide_uncapped_disposition, format_gibibytes, get_memory_status, get_running_rows,
                                  report_oom_kill, sum_committed_bytes )
from uhw_kernel.config.configuration_tables import ConfigurationError, EngineMemory
from uhw_kernel.launch_environment import build_launch_environment
from uhw_kernel.memory_kill_watch import KillCount

Row     = collections.namedtuple( "Row", "engine state" )
Persona = collections.namedtuple( "Persona", "persona_id role manager_id state voice_persona", defaults=( None, ) )

TABLE = {
    "agy"    : EngineMemory( 2 * GIBIBYTE, 8 * GIBIBYTE ),
    "jetski" : EngineMemory( 2 * GIBIBYTE, 8 * GIBIBYTE, 6144 ),
    "claude" : EngineMemory( 2 * GIBIBYTE, 8 * GIBIBYTE ),
}


def build_host( total_bytes, **changes ):
    """Ensures: returns a HostConfig with the spec's reference values, the changes made; the code holds no default."""
    values = { "host_class": "test", "host_reserve_ratio": 0.25, "host_reserve_floor_bytes": 4 * GIBIBYTE,
               "host_pressure_ratio": 0.80, "host_pressure_rearm": 0.70, "notice_ratio": 0.60, "respin_ratio": 0.80,
               "respin_window_hours": 6, "idle_hibernate_minutes": 30, "idle_hibernate_minutes_under_pressure": 5 }
    return HostConfig( total_bytes, **{ **values, **changes } )


class Sink:
    """The three writers `advise_manager` takes, recording what each is given."""

    def __init__( self ):
        self.blocks, self.cards, self.records, self.persona_records = [], [], [], []

    def write_block( self, manager_id, block, wakes ):
        self.blocks.append( ( manager_id, block, wakes ) )

    def post_card( self, card, **context ):
        self.cards.append( card )

    def write_record( self, name, fields ):
        self.records.append( ( name, fields ) )

    def write_persona_record( self, persona_id, name, fields ):
        self.persona_records.append( ( persona_id, name, fields ) )

    def writers( self ):
        """The writers `advise_manager` takes, for the helpers that write no record of their own."""
        return { "write_block": self.write_block, "post_card": self.post_card, "write_record": self.write_record }

    def split_writers( self ):
        """The writers of `defer_wake` and `report_oom_kill`: a persona's own log and the kernel's (seam A4)."""
        return { "write_block": self.write_block, "post_card": self.post_card, "write_persona_record": self.write_persona_record,
                 "write_kernel_record": self.write_record }


def test_capacity_1_a_batch_over_the_budget_is_refused_whole_and_names_the_fit():
    host = build_host( 12 * GIBIBYTE )                                             # budget 8 GiB
    rows = [ Row( "agy", "idle" ), Row( "agy", "busy" ), Row( "agy", "provisioning" ), Row( "agy", "hibernated" ) ]
    assert check_capacity( 2, "agy", rows, host, TABLE ) == (
        "host capacity: budget 8.0 GiB, committed 6.0 GiB by 3 running, 1 more agy fit at 2.0 GiB each, 2 requested" )
    assert check_capacity( 1, "agy", rows, host, TABLE ) is None
    assert ( count_fitting( "agy", rows, host, TABLE ), sum_committed_bytes( rows, TABLE ), len( get_running_rows( rows ) ) ) == ( 1, 6 * GIBIBYTE, 3 )


def test_the_budget_of_the_development_server():
    host = build_host( 251 * GIBIBYTE )
    assert round( host.budget_bytes / GIBIBYTE ) == 188
    assert host.budget_bytes // ( 2 * GIBIBYTE ) == 94


def test_capacity_2_the_notice_line_then_the_respin_line_and_the_rearm():
    host, lines, cap = build_host( 64 * GIBIBYTE ), MemoryLines(), 8 * GIBIBYTE
    assert lines.evaluate( int( 0.50 * cap ), cap, host, now=0 ) == ( None, None )
    assert lines.evaluate( int( 0.65 * cap ), cap, host, now=15 ) == ( "notice", "none" )
    assert lines.evaluate( int( 0.70 * cap ), cap, host, now=30 ) == ( None, None )         # once per crossing
    assert lines.evaluate( int( 0.85 * cap ), cap, host, now=45 ) == ( "respin", "respin" )
    lines.rearm()                                                                            # respawn
    assert lines.evaluate( int( 0.85 * cap ), cap, host, now=3600 ) == ( "respin", "respin" )
    lines.rearm()
    assert lines.evaluate( int( 0.85 * cap ), cap, host, now=7200 ) == ( "respin", "advise" )   # third in 6 h
    assert get_memory_status( int( 0.85 * cap ), cap, True, host ) == "respin"
    assert get_memory_status( int( 0.65 * cap ), cap, True, host ) == "notice"
    assert get_memory_status( int( 0.10 * cap ), cap, True, host ) == "ok"
    assert get_memory_status( 1, None, False, host ) == "uncapped"
    assert get_memory_status( 1, None, True, host ) == "unknown"


def test_the_manifest_may_prefer_advise():
    host, lines, cap = build_host( 64 * GIBIBYTE ), MemoryLines(), 8 * GIBIBYTE
    assert lines.evaluate( int( 0.85 * cap ), cap, host, now=0, action_preference="advise" ) == ( "respin", "advise" )


def test_capacity_4_host_pressure_shortens_idleness_and_never_repeats():
    host, pressure = build_host( 16 * GIBIBYTE ), HostPressure()                           # budget 12 GiB
    assert pressure.get_idle_hibernate_minutes( host ) == 30
    assert pressure.evaluate( int( 0.85 * host.budget_bytes ), 0, host ) is True
    assert pressure.evaluate( int( 0.85 * host.budget_bytes ), 0, host ) is False
    assert pressure.get_idle_hibernate_minutes( host ) == 5
    pressure.evaluate( int( 0.75 * host.budget_bytes ), 0, host )                          # between 0.70 and 0.80: still on
    assert pressure.under_pressure
    pressure.evaluate( int( 0.60 * host.budget_bytes ), 0, host )
    assert not pressure.under_pressure and pressure.get_idle_hibernate_minutes( host ) == 30


def test_the_pressure_stall_reading_alone_can_cross_the_line():
    host, pressure = build_host( 16 * GIBIBYTE ), HostPressure()
    assert pressure.evaluate( 0, 25, host ) is True
    assert pressure.evaluate( 0, 10, host ) is False and not pressure.under_pressure


def test_the_cgroup_reader_keeps_the_peak_reads_the_kill_count_and_skips_a_vanished_scope():
    files  = { "/s/memory.current": "1000", "/s/memory.stat": "anon 900\nfile 100\n", "/s/memory.events": "oom_kill 0\n" }
    reader = CgroupReader( "/s", read=lambda path: files.get( path ) )
    assert reader.sample() == ( 1000, 900, 1000, 0 )
    files[ "/s/memory.current" ] = "700"; files[ "/s/memory.events" ] = "oom_kill 1\n"
    assert reader.sample() == ( 700, 900, 1000, 1 )                                        # peak kept here; the count as read
    assert reader.sample() == ( 700, 900, 1000, 1 )                                        # the launch's KillCount, not the reader, knows it was told
    files[ "/s/memory.events" ] = None
    assert reader.sample() == ( 700, 900, 1000, None )                                     # a count that could not be read is None, never zero
    files[ "/s/memory.current" ] = None
    assert reader.sample() is None                                                         # scope gone: never reported at 0


def test_the_cgroup_reader_prefers_the_kernels_own_peak(tmp_path):
    for name, text in ( ( "memory.current", "5" ), ( "memory.peak", "77" ), ( "memory.stat", "anon 3\n" ), ( "memory.events", "oom_kill 0\n" ) ):
        ( tmp_path / name ).write_text( text )
    assert CgroupReader( str( tmp_path ) ).sample() == ( 5, 3, 77, 0 )                      # the real file reader


def test_launch_composition_names_no_unit_the_kernel_does_not_own():
    command = build_scope_command( "a1b2c3d4", 8 * GIBIBYTE, [ "agy", "--mode", "auto" ] )
    assert "MemoryMax=8589934592" in command and "MemorySwapMax=0" in command and not any( "MemoryHigh" in word for word in command )
    assert command[ -3: ] == [ "agy", "--mode", "auto" ]
    assert not any( "user.slice" in word or "user@" in word for word in command + build_slice_command( 1 ) )
    assert build_launch_environment( "jetski", TABLE[ "jetski" ] ) == { "GEMINI_CLI_NO_RELAUNCH": "true", "NODE_OPTIONS": "--max-old-space-size=6144" }
    assert build_launch_environment( "agy", TABLE[ "agy" ] ) == {}


def test_an_uncappable_host_refuses_on_production_alone():
    assert decide_uncapped_disposition( "production", "no user manager" ) == "refuse"
    assert decide_uncapped_disposition( "test", "no user manager" ) == "start_uncapped"
    assert decide_uncapped_disposition( "development", "no user manager" ) == "start_uncapped"
    with pytest.raises( ConfigurationError ):
        decide_uncapped_disposition( "dev", "no user manager" )


def test_the_host_holds_no_default_for_any_setting():
    with pytest.raises( TypeError ):
        HostConfig( 16 * GIBIBYTE )
    assert format_gibibytes( 3 * GIBIBYTE // 2 ) == "1.5"


def test_capacity_3_a_kill_is_one_record_one_alert_block_and_one_card():
    reader  = CgroupReader( "/s", read={ "/s/memory.current": "8000", "/s/memory.events": "oom_kill 1\n", "/s/memory.stat": "anon 7000\n" }.get )
    current, _, peak, count = reader.sample()
    assert KillCount().find_new_kills( count ) == 1
    sink    = Sink()
    persona = Persona( "a1b2c3d4", "Cass", "e5f6a7b8", "idle" )
    fields  = build_oom_killed_record( current, peak, 8 * GIBIBYTE, slice_bound=False )
    assert report_oom_kill( persona, fields, hhmmss="12:04:05", **sink.split_writers() ) is True
    assert sink.persona_records == [ ( "a1b2c3d4", "session.oom_killed", { "last_current_bytes": 8000, "peak_bytes": 8000, "cap_bytes": 8 * GIBIBYTE,
                                                                            "slice_bound": False, "killer": "cgroup" } ) ]
    assert sink.records == []                                                              # nothing owned by the kernel was written
    body = "Cass's process was killed for memory. Its row is kept, and it restarts at its next message."
    assert sink.blocks == [ ( "e5f6a7b8", f"[kernel 12:04:05 alert killed a1b2c3d4]\n{body}", True ) ]     # an alert asks for the manager's wake
    assert sink.cards  == [ { "message": body, "priority": "high", "type": "alert" } ]


def test_capacity_3_a_persona_with_no_manager_gives_the_human_the_card_alone():
    sink = Sink()
    assert report_oom_kill( Persona( "a1b2c3d4", "Cass", None, "idle" ), build_oom_killed_record( 1, 2, 3, True, "oomd" ), hhmmss="12:00:00", **sink.split_writers() ) is False
    assert sink.blocks == [] and len( sink.cards ) == 1 and sink.persona_records[ 0 ][ 2 ][ "killer" ] == "oomd"


def build_full_fleet():
    """Ensures: returns ( host, rows ) for a host whose budget is held whole by running personas."""
    host = build_host( 12 * GIBIBYTE )                                                     # budget 8 GiB: four agy at 2 GiB
    return host, [ Row( "agy", "idle" ) for _ in range( 4 ) ] + [ Row( "agy", "hibernated" ) ]


def test_capacity_5_a_wake_with_no_room_is_deferred_with_one_record_one_info_block_and_one_card():
    host, rows = build_full_fleet()
    refusal    = check_capacity( 1, "agy", rows, host, TABLE )
    assert refusal is not None and "0 more agy fit" in refusal
    fit        = count_fitting( "agy", rows, host, TABLE )
    sink       = Sink()
    persona    = Persona( "a1b2c3d4", "Cass", "e5f6a7b8", "hibernated" )
    manager    = Persona( "e5f6a7b8", "Mo", None, "idle" )
    deferred   = defer_wake( persona, "host_capacity", { "fit": fit }, { manager.persona_id: manager }, lambda other: None,
                             hhmmss="12:04:05", **sink.split_writers() )
    body = "Cass's wake is deferred: the host has no room for it. Its message is kept, and it wakes when room is freed."
    assert deferred == [ "a1b2c3d4" ]
    assert sink.persona_records == [ ( "a1b2c3d4", "session.resume_deferred", { "reason": "host_capacity", "fit": 0 } ) ]
    assert sink.records == []
    assert sink.blocks  == [ ( "e5f6a7b8", f"[kernel 12:04:05 info deferred a1b2c3d4]\n{body}", False ) ]
    assert sink.cards   == [ { "message": body, "priority": "low", "type": "info" } ]
    assert "waiting for room" not in repr( sink.blocks ) + repr( sink.cards )
    rows[ 0 ] = Row( "agy", "closed" )                                                     # room freed: the next pass admits it
    assert check_capacity( 1, "agy", rows, host, TABLE ) is None


def test_capacity_5_a_hibernated_manager_is_not_woken_by_an_info_line_and_gets_no_deferral_of_its_own():
    host, rows = build_full_fleet()
    sink       = Sink()
    persona    = Persona( "a1b2c3d4", "Cass", "e5f6a7b8", "hibernated" )
    manager    = Persona( "e5f6a7b8", "Mo", "99999999", "hibernated" )
    asked      = []
    deferred   = defer_wake( persona, "host_capacity", { "fit": 0 }, { manager.persona_id: manager }, lambda other: asked.append( other ),
                             hhmmss="12:04:05", **sink.split_writers() )
    assert deferred == [ "a1b2c3d4" ] and asked == []                                       # the manager's wake was never asked for
    assert sink.blocks[ 0 ][ 0 ] == "e5f6a7b8" and sink.blocks[ 0 ][ 2 ] is False          # waits in its inbox for its next wake
    assert [ ( persona_id, name ) for persona_id, name, _ in sink.persona_records ] == [ ( "a1b2c3d4", "session.resume_deferred" ) ]   # none for the manager


@pytest.mark.parametrize( "ratio, line, status", [ ( 0.59, None, "ok" ), ( 0.60, "notice", "notice" ), ( 0.79, "notice", "notice" ),
                                                    ( 0.80, "respin", "respin" ) ] )
def test_a_ratio_exactly_on_a_line_crosses_it( ratio, line, status ):
    host, cap = build_host( 64 * GIBIBYTE ), 100
    assert MemoryLines().evaluate( int( ratio * cap ), cap, host, now=0 )[ 0 ] == line
    assert get_memory_status( int( ratio * cap ), cap, True, host ) == status


def test_the_third_respin_is_advise_only_inside_the_window_and_a_respin_exactly_a_window_old_does_not_count():
    host, cap = build_host( 64 * GIBIBYTE ), 100
    window    = host.respin_window_hours * 3600
    lines     = MemoryLines( respins_at=[ 0, 10 ] )
    assert lines.evaluate( 85, cap, host, now=window - 1 )[ 1 ] == "advise"             # both earlier re-spins are inside the window
    lines     = MemoryLines( respins_at=[ 0, 10 ] )
    assert lines.evaluate( 85, cap, host, now=window )[ 1 ] == "respin"                 # the first is exactly a window old: outside


def build_whole_budget_host():
    """Ensures: returns a host whose budget is exactly 100 bytes, so a slice of N bytes is the ratio N / 100 with no rounding."""
    return build_host( 100, host_reserve_ratio=0.0, host_reserve_floor_bytes=0 )


@pytest.mark.parametrize( "ratio, stall, crosses", [ ( 0.79, 24, False ), ( 0.80, 0, True ), ( 0.0, 25, True ) ] )
def test_host_pressure_exactly_on_its_ratio_or_the_stall_limit_crosses( ratio, stall, crosses ):
    host = build_whole_budget_host()
    assert HostPressure().evaluate( round( ratio * 100 ), stall, host ) is crosses


def test_the_rearm_needs_both_the_ratio_and_the_stall_below_their_lines():
    host, pressure = build_whole_budget_host(), HostPressure( under_pressure=True )
    pressure.evaluate( 60, 25, host )                                                    # the ratio is low, the stall is not
    assert pressure.under_pressure
    pressure.evaluate( 70, 0, host )                                                     # exactly the rearm ratio is not below it
    assert pressure.under_pressure
    pressure.evaluate( 69, 24, host )
    assert not pressure.under_pressure
