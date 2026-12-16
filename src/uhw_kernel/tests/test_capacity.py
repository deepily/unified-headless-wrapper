"""
Tests for host capacity budgeting, memory monitoring, and manager advice notifications.

Exercises capacity.py on reference fixtures for budgets, memory lines, host pressure, and cgroup sampling. Verifies OOM kill reports and deferred wakes using fake writers.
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
    """
    Build a HostConfig from reference test values and caller overrides.

    Production code holds no default values for HostConfig fields.

    Ensures:
        - Returns a HostConfig populated with reference test values and any overrides in changes.

    Raises:
        - nothing
    """
    values = { "host_class": "test", "host_reserve_ratio": 0.25, "host_reserve_floor_bytes": 4 * GIBIBYTE,
               "host_pressure_ratio": 0.80, "host_pressure_rearm": 0.70, "notice_ratio": 0.60, "respin_ratio": 0.80,
               "respin_window_hours": 6, "idle_hibernate_minutes": 30, "idle_hibernate_minutes_under_pressure": 5 }
    return HostConfig( total_bytes, **{ **values, **changes } )


class Sink:
    """The three writers `advise_manager` takes, recording what each is given."""

    def __init__( self ):
        """
        Initialize empty storage lists for blocks, cards, records, and persona records.

        Ensures:
            - `self.blocks`, `self.cards`, `self.records`, and `self.persona_records` are empty lists.

        Raises:
            - nothing
        """
        self.blocks, self.cards, self.records, self.persona_records = [], [], [], []

    def write_block( self, manager_id, block, wakes ):
        """
        Append a manager, block, and wakes tuple to self.blocks.

        Ensures:
            - `(manager_id, block, wakes)` is appended to `self.blocks`.

        Raises:
            - nothing
        """
        self.blocks.append( ( manager_id, block, wakes ) )

    def post_card( self, card, **context ):
        """
        Record a posted card in `self.cards`.

        Ignores any extra keyword arguments passed in `context`.

        Ensures:
            - `card` is appended to `self.cards`.

        Raises:
            - nothing
        """
        self.cards.append( card )

    def write_record( self, name, fields ):
        """
        Append a record tuple to the in-memory records list.

        Ensures:
            - `(name, fields)` is appended to `self.records`.

        Raises:
            - nothing
        """
        self.records.append( ( name, fields ) )

    def write_persona_record( self, persona_id, name, fields ):
        """
        Append a persona record tuple to self.persona_records.

        Ensures:
            - (persona_id, name, fields) is appended to self.persona_records.

        Raises:
            - nothing
        """
        self.persona_records.append( ( persona_id, name, fields ) )

    def writers( self ):
        """The writers `advise_manager` takes, for the helpers that write no record of their own."""
        return { "write_block": self.write_block, "post_card": self.post_card, "write_record": self.write_record }

    def split_writers( self ):
        """
        Return the writer callables for `defer_wake` and `report_oom_kill`.

        Separates writes to a persona's own log from writes to the kernel log.

        Ensures:
            - Returns a mapping with `write_block`, `post_card`, `write_persona_record`, and `write_kernel_record`.

        Raises:
            - nothing
        """
        return { "write_block": self.write_block, "post_card": self.post_card, "write_persona_record": self.write_persona_record,
                 "write_kernel_record": self.write_record }


def test_capacity_1_a_batch_over_the_budget_is_refused_whole_and_names_the_fit():
    """
    Verify that an over-budget batch is refused whole and reports the fitting count.

    Ensures:
        - `check_capacity` refuses a batch of 2 `agy` instances and reports 1 fitting slot.
        - `check_capacity` returns None for a batch of 1 `agy` instance.
        - `count_fitting`, `sum_committed_bytes`, and `get_running_rows` exclude the hibernated row and report 1 fitting, 6 GiB committed, and 3 running.

    Raises:
        - AssertionError when any capacity check or helper assertion fails.
    """
    host = build_host( 12 * GIBIBYTE )                                             # budget 8 GiB
    rows = [ Row( "agy", "idle" ), Row( "agy", "busy" ), Row( "agy", "provisioning" ), Row( "agy", "hibernated" ) ]
    assert check_capacity( 2, "agy", rows, host, TABLE ) == (
        "host capacity: budget 8.0 GiB, committed 6.0 GiB by 3 running, 1 more agy fit at 2.0 GiB each, 2 requested" )
    assert check_capacity( 1, "agy", rows, host, TABLE ) is None
    assert ( count_fitting( "agy", rows, host, TABLE ), sum_committed_bytes( rows, TABLE ), len( get_running_rows( rows ) ) ) == ( 1, 6 * GIBIBYTE, 3 )


def test_the_budget_of_the_development_server():
    """
    Verify the budget calculation for a 251-gibibyte host.

    Ensures:
        - A 251-gibibyte host rounds its budget to 188 gibibytes.
        - The budget divides into 94 chunks of 2 gibibytes.

    Raises:
        - AssertionError when either budget assertion fails.
    """
    host = build_host( 251 * GIBIBYTE )
    assert round( host.budget_bytes / GIBIBYTE ) == 188
    assert host.budget_bytes // ( 2 * GIBIBYTE ) == 94


def test_capacity_2_the_notice_line_then_the_respin_line_and_the_rearm():
    """
    Verify notice and respin memory lines, rearm escalation, and status reporting.

    Checks that the notice line fires once per crossing. Also checks that a third
    respin within six hours after rearming returns advise. Verifies status labels
    for respin, notice, ok, uncapped, and unknown states.

    Ensures:
        - MemoryLines.find_crossings returns expected line and action lists across crossings.
        - MemoryLines.rearm permits later respin triggers, and the third re-spin is ('respin', 'advise').
        - get_memory_status returns respin, notice, ok, uncapped, and unknown as expected.

    Raises:
        - AssertionError when any memory line evaluation or status check fails.
    """
    host, lines, cap = build_host( 64 * GIBIBYTE ), MemoryLines(), 8 * GIBIBYTE
    assert lines.find_crossings( int( 0.50 * cap ), cap, host, now=0 ) == []
    assert lines.find_crossings( int( 0.65 * cap ), cap, host, now=15 ) == [ ( "notice", "none" ) ]
    assert lines.find_crossings( int( 0.70 * cap ), cap, host, now=30 ) == []         # once per crossing
    assert lines.find_crossings( int( 0.85 * cap ), cap, host, now=45 ) == [ ( "respin", "respin" ) ]
    lines.rearm()                                                                            # respawn
    assert lines.find_crossings( int( 0.85 * cap ), cap, host, now=3600 ) == [ ( "notice", "none" ), ( "respin", "respin" ) ]      # a jump past both lines
    lines.rearm()
    assert lines.find_crossings( int( 0.85 * cap ), cap, host, now=7200 ) == [ ( "notice", "none" ), ( "respin", "advise" ) ]   # third in 6 h
    assert get_memory_status( int( 0.85 * cap ), cap, True, host ) == "respin"
    assert get_memory_status( int( 0.65 * cap ), cap, True, host ) == "notice"
    assert get_memory_status( int( 0.10 * cap ), cap, True, host ) == "ok"
    assert get_memory_status( 1, None, False, host ) == "uncapped"
    assert get_memory_status( 1, None, True, host ) == "unknown"


def test_the_manifest_may_prefer_advise():
    """
    Verify that find_crossings honours the advise preference at 85% of the cap.

    Ensures:
        - MemoryLines.find_crossings returns both lines at 85% of an 8 GiB cap, the re-spin line as `advise`.

    Raises:
        - AssertionError when the returned list differs.
    """
    host, lines, cap = build_host( 64 * GIBIBYTE ), MemoryLines(), 8 * GIBIBYTE
    assert lines.find_crossings( int( 0.85 * cap ), cap, host, now=0, action_preference="advise" ) == [ ( "notice", "none" ), ( "respin", "advise" ) ]


def test_capacity_4_host_pressure_shortens_idleness_and_never_repeats():
    """
    Verify that host pressure shortens idle hibernation and triggers only once per entry.

    Ensures:
        - Idle hibernation starts at 30 minutes and drops to 5 minutes under pressure.
        - Repeated high-usage evaluations return False after pressure is already active.
        - Pressure stays active at 75 percent budget usage and clears at 60 percent, restoring 30 minutes.

    Raises:
        - AssertionError when pressure transitions or idle hibernation minutes do not match expected values.
    """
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
    """
    Verify that a pressure stall reading alone can trigger and clear host pressure.

    Ensures:
        - `HostPressure.evaluate(0, 25, host)` returns `True` on a 16 GiB host.
        - `HostPressure.evaluate(0, 10, host)` returns `False` and clears `under_pressure`.

    Raises:
        - AssertionError when any pressure assertion fails.
    """
    host, pressure = build_host( 16 * GIBIBYTE ), HostPressure()
    assert pressure.evaluate( 0, 25, host ) is True
    assert pressure.evaluate( 0, 10, host ) is False and not pressure.under_pressure


def test_the_cgroup_reader_keeps_the_peak_reads_the_kill_count_and_skips_a_vanished_scope():
    """
    Verify CgroupReader peak tracking, kill counts, and vanished scope handling.

    Ensures:
        - CgroupReader.sample retains the peak memory value when current memory drops.
        - Repeated samples return the raw oom_kill count from memory.events.
        - Missing memory.events yields None for the kill count.
        - Missing memory.current causes sample to return None.

    Raises:
        - AssertionError when a sampled result does not match the expected value.
    """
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
    """
    Verify that CgroupReader.sample returns the kernel peak value from memory.peak.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - CgroupReader.sample reads memory.current, memory.stat, memory.peak, and memory.events and returns (5, 3, 77, 0).

    Raises:
        - AssertionError when CgroupReader.sample does not return (5, 3, 77, 0).
    """
    for name, text in ( ( "memory.current", "5" ), ( "memory.peak", "77" ), ( "memory.stat", "anon 3\n" ), ( "memory.events", "oom_kill 0\n" ) ):
        ( tmp_path / name ).write_text( text )
    assert CgroupReader( str( tmp_path ) ).sample() == ( 5, 3, 77, 0 )                      # the real file reader


def test_launch_composition_names_no_unit_the_kernel_does_not_own():
    """
    Verify launch commands and environments match memory limits and omit external units.

    Ensures:
        - `build_scope_command` sets memory and swap limits, omits `MemoryHigh`, and preserves trailing arguments.
        - Scope and slice commands exclude `user.slice` and `user@` unit names.
        - `build_launch_environment` returns the expected environment variables for `jetski` and an empty mapping for `agy`.

    Raises:
        - AssertionError when any launch command or environment check fails.
    """
    command = build_scope_command( "a1b2c3d4", 8 * GIBIBYTE, [ "agy", "--mode", "auto" ] )
    assert "MemoryMax=8589934592" in command and "MemorySwapMax=0" in command and not any( "MemoryHigh" in word for word in command )
    assert command[ -3: ] == [ "agy", "--mode", "auto" ]
    assert not any( "user.slice" in word or "user@" in word for word in command + build_slice_command( 1 ) )
    assert build_launch_environment( "jetski", TABLE[ "jetski" ] ) == { "GEMINI_CLI_NO_RELAUNCH": "true", "NODE_OPTIONS": "--max-old-space-size=6144" }
    assert build_launch_environment( "agy", TABLE[ "agy" ] ) == {}


def test_an_uncappable_host_refuses_on_production_alone():
    """
    Verify uncapped disposition refuses in production and rejects unknown environments.

    Ensures:
        - Production returns "refuse" when the host cannot be capped.
        - Test and development return "start_uncapped" when the host cannot be capped.
        - An unrecognized environment name raises ConfigurationError.

    Raises:
        - AssertionError when any disposition check fails.
    """
    assert decide_uncapped_disposition( "production", "no user manager" ) == "refuse"
    assert decide_uncapped_disposition( "test", "no user manager" ) == "start_uncapped"
    assert decide_uncapped_disposition( "development", "no user manager" ) == "start_uncapped"
    with pytest.raises( ConfigurationError ):
        decide_uncapped_disposition( "dev", "no user manager" )


def test_the_host_holds_no_default_for_any_setting():
    """
    Verify HostConfig rejects missing arguments and format_gibibytes formats fractions.

    Ensures:
        - Constructing HostConfig with only one argument raises TypeError.
        - format_gibibytes formats 1.5 gibibytes as "1.5".

    Raises:
        - nothing
    """
    with pytest.raises( TypeError ):
        HostConfig( 16 * GIBIBYTE )
    assert format_gibibytes( 3 * GIBIBYTE // 2 ) == "1.5"


def test_capacity_3_a_kill_is_one_record_one_alert_block_and_one_card():
    """
    Verify an OOM kill emits one persona record, one alert block, and one alert card.

    Ensures:
        - `KillCount.find_new_kills` detects the single cgroup OOM kill.
        - `report_oom_kill` returns True and writes one `session.oom_killed` persona record with no kernel records.
        - One manager alert block requesting wake and one high-priority alert card are emitted.

    Raises:
        - AssertionError when any expected kill count, record, block, or card check fails.
    """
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
    """
    Verify OOM kill reporting for a managerless persona emits only a card.

    Ensures:
        - report_oom_kill returns False when the persona has no manager.
        - No blocks are written and one card is emitted to the sink.
        - The recorded persona entry stores "oomd" as the killer.

    Raises:
        - AssertionError when the return value or sink outputs do not match expectations.
    """
    sink = Sink()
    assert report_oom_kill( Persona( "a1b2c3d4", "Cass", None, "idle" ), build_oom_killed_record( 1, 2, 3, True, "oomd" ), hhmmss="12:00:00", **sink.split_writers() ) is False
    assert sink.blocks == [] and len( sink.cards ) == 1 and sink.persona_records[ 0 ][ 2 ][ "killer" ] == "oomd"


def build_full_fleet():
    """Ensures: returns ( host, rows ) for a host whose budget is held whole by running personas."""
    host = build_host( 12 * GIBIBYTE )                                                     # budget 8 GiB: four agy at 2 GiB
    return host, [ Row( "agy", "idle" ) for _ in range( 4 ) ] + [ Row( "agy", "hibernated" ) ]


def test_capacity_5_a_wake_with_no_room_is_deferred_with_one_record_one_info_block_and_one_card():
    """
    Verify that a wake with no host room is deferred with one record, info block, and card.

    Checks that closing one row frees capacity so the next check admits the wake.

    Ensures:
        - A full host refuses the wake and records one session.resume_deferred event.
        - The manager receives one low-priority info block and one matching info card.
        - Closing a running row clears the capacity refusal on the next check.

    Raises:
        - nothing
    """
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
    """
    Verify a hibernated manager is not woken or deferred by a deferral info line.

    Ensures:
        - The wake callback is never called for the hibernated manager.
        - The info line waits in the manager inbox without waking it.
        - Only the deferred persona receives a session.resume_deferred record.

    Raises:
        - nothing
    """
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
    """
    Verify that a memory ratio on a threshold boundary crosses into that band.

    Ensures:
        - MemoryLines.find_crossings returns the expected band last at each boundary ratio.
        - get_memory_status returns the matching status for the same ratio.

    Raises:
        - AssertionError when the evaluated line or status differs from the expected value.
    """
    host, cap = build_host( 64 * GIBIBYTE ), 100
    crossings = MemoryLines().find_crossings( int( ratio * cap ), cap, host, now=0 )
    assert [ crossed for crossed, _ in crossings ][ -1: ] == ( [ line ] if line else [] )
    assert get_memory_status( int( ratio * cap ), cap, True, host ) == status


def test_the_third_respin_is_advise_only_inside_the_window_and_a_respin_exactly_a_window_old_does_not_count():
    """
    Verify respin window boundary excludes respins that are exactly one window old.

    Ensures:
        - the re-spin line's action is `"advise"` when two prior respins fall inside the window.
        - the re-spin line's action is `"respin"` when the oldest respin is exactly one window old.

    Raises:
        - nothing
    """
    host, cap = build_host( 64 * GIBIBYTE ), 100
    window    = host.respin_window_hours * 3600
    lines     = MemoryLines( respins_at=[ 0, 10 ] )
    assert lines.find_crossings( 85, cap, host, now=window - 1 )[ -1 ][ 1 ] == "advise"             # both earlier re-spins are inside the window
    lines     = MemoryLines( respins_at=[ 0, 10 ] )
    assert lines.find_crossings( 85, cap, host, now=window )[ -1 ][ 1 ] == "respin"                 # the first is exactly a window old: outside


def build_whole_budget_host():
    """
    Build a test host with an exact 100-byte budget and no reserve.

    Ensures:
        - Returns a host with a 100-byte budget, so a slice of n bytes equals n / 100 without rounding.

    Raises:
        - nothing
    """
    return build_host( 100, host_reserve_ratio=0.0, host_reserve_floor_bytes=0 )


@pytest.mark.parametrize( "ratio, stall, crosses", [ ( 0.79, 24, False ), ( 0.80, 0, True ), ( 0.0, 25, True ) ] )
def test_host_pressure_exactly_on_its_ratio_or_the_stall_limit_crosses( ratio, stall, crosses ):
    """
    Verify that HostPressure crosses at the 0.80 ratio or 25 stall boundary.

    Requires:
        - ratio is a float, stall is an int, and crosses is a bool.

    Ensures:
        - HostPressure.evaluate returns crosses for the rounded percentage usage and stall on a whole-budget host.

    Raises:
        - AssertionError when HostPressure.evaluate does not return the expected crosses boolean.
    """
    host = build_whole_budget_host()
    assert HostPressure().evaluate( round( ratio * 100 ), stall, host ) is crosses


def test_the_rearm_needs_both_the_ratio_and_the_stall_below_their_lines():
    """
    Verify host pressure clears only when ratio and stall are both below their rearm lines.

    Ensures:
        - Pressure stays active when the stall is at its threshold despite a low ratio.
        - Pressure stays active when the ratio is at its rearm threshold despite zero stall.
        - Pressure clears when both the ratio and the stall are strictly below their thresholds.

    Raises:
        - AssertionError when any pressure state assertion fails.
    """
    host, pressure = build_whole_budget_host(), HostPressure( under_pressure=True )
    pressure.evaluate( 60, 25, host )                                                    # the ratio is low, the stall is not
    assert pressure.under_pressure
    pressure.evaluate( 70, 0, host )                                                     # exactly the rearm ratio is not below it
    assert pressure.under_pressure
    pressure.evaluate( 69, 24, host )
    assert not pressure.under_pressure
