"""
Fleet-1 and Quota-4 (admission.py, with engine_account.py for the second), and Reread-6 (a wake met by a bad settings
key, told level by level) composed of the reader, the deferral and the manager's advice with fake writers.
"""

import collections

from uhw_kernel.admission import CapacityContext, QuotaContext, admit, build_resume_deferred_record, defer_wake
from uhw_kernel.capacity import GIBIBYTE
from uhw_kernel.config.configuration_reread import AdmissionSettings, build_deferred_wake_record
from uhw_kernel.config.configuration_tables import ConfigurationError, EngineMemory
from uhw_kernel.tests.test_capacity import Persona, Sink, build_host
from uhw_kernel.tests.test_configuration_reread import BASE, Fixture
from uhw_kernel.tests.test_engine_account import account, build_policy

Row = collections.namedtuple( "Row", "state role engine" )


def build_settings( skeleton_crew=False ):
    """Ensures: returns the fleet spec's fixture dials: fleet 14 of at most 18, a batch of 8."""
    return AdmissionSettings( 14, 18, 8, skeleton_crew, 0.25, 4 * GIBIBYTE )


def build_rows( live_managers, live_workers, closed=0 ):
    """Ensures: returns that many rows in states a census counts, and `closed` that it does not."""
    return ( [ Row( "idle", "manager", "agy" ) for _ in range( live_managers ) ]
             + [ Row( "hibernated", "implementer", "agy" ) for _ in range( live_workers ) ]
             + [ Row( "closed", "implementer", "agy" ) for _ in range( closed ) ] )


def test_fleet_1_three_refusals_with_their_numbers_and_one_admission():
    rows = build_rows( 2, 11, closed=3 )                                             # 13 live of 14
    assert admit( 9, [], build_settings( skeleton_crew=True ) ) == "skeleton crew is on: no spawns; a re-spin is still allowed"
    assert admit( 9, [], build_settings() ) == "9 requested, per-call cap is 8"
    assert admit( 2, rows, build_settings() ) == "fleet cap 14: 13 live (2 managers, 11 workers), 1 fit, 2 requested"
    assert admit( 1, rows, build_settings() ) is None


def test_fleet_1_the_edges_a_batch_exactly_at_the_cap_and_exactly_in_the_room_is_admitted():
    assert admit( 8, [], build_settings() ) is None                                  # exactly the per-call cap of 8
    assert admit( 2, build_rows( 2, 10 ), build_settings() ) is None                 # 12 live of 14: exactly 2 fit


def test_the_checks_run_in_order_and_the_first_refusal_is_the_one_given():
    assert admit( 9, build_rows( 2, 12 ), build_settings( skeleton_crew=True ) ).startswith( "skeleton crew" )   # before the cap
    assert admit( 9, build_rows( 2, 12 ), build_settings() ).startswith( "9 requested" )                           # before the fleet's room


def test_check_4_host_capacity_follows_the_fleet_cap():
    table    = { "agy": EngineMemory( 2 * GIBIBYTE, 8 * GIBIBYTE ) }
    host     = build_host( 12 * GIBIBYTE )                                           # budget 8 GiB
    full     = [ Row( "idle", "implementer", "agy" ) for _ in range( 4 ) ]
    context  = CapacityContext( "agy", host, table )
    assert admit( 1, full, build_settings(), capacity=context ).startswith( "host capacity: budget 8.0 GiB" )
    assert admit( 1, full[ :3 ], build_settings(), capacity=context ) is None
    assert admit( 1, [ Row( "idle", "implementer", "agy" ) for _ in range( 14 ) ], build_settings(), capacity=context ).startswith( "fleet cap" )


def test_quota_4_a_pool_under_its_floor_refuses_a_spawn_and_admits_a_wake():
    state  = account( third_party_models=0.10 )
    policy = build_policy()
    spawn  = admit( 1, [], build_settings(), quota=QuotaContext( state, policy, "opus-5.5-high", 1000.0 ) )
    assert ( spawn[ "check" ], spawn[ "pool" ], spawn[ "reason" ], spawn[ "window" ] ) == ( "engine_quota", "third_party_models", "low", "20h" )
    assert admit( 1, [], build_settings(), quota=QuotaContext( state, policy, "opus-5.5-high", 1000.0, is_wake=True ) ) is None
    assert admit( 1, [], build_settings(), quota=QuotaContext( account( third_party_models=0.50 ), policy, "opus-5.5-high", 1000.0 ) ) is None


def test_quota_4_a_blocked_pool_defers_a_wake_and_a_lapsed_sign_in_refuses_both():
    state = account( third_party_models=0.90 )
    state.note_exhaustion( "third_party_models", 60, now=1000.0 )
    wake  = admit( 1, [], build_settings(), quota=QuotaContext( state, build_policy(), "opus-5.5-high", 1001.0, is_wake=True ) )
    assert ( wake[ "check" ], wake[ "reason" ] ) == ( "engine_quota", "exhausted" )
    lapsed = account( third_party_models=0.90 )
    lapsed.login = "lapsed"
    for is_wake in ( False, True ):
        assert admit( 1, [], build_settings(), quota=QuotaContext( lapsed, build_policy(), "opus-5.5-high", 1000.0, is_wake ) )[ "check" ] == "engine_login"


def test_the_checks_before_the_fifth_are_not_given_a_quota_that_the_first_refusal_hides():
    state = account( third_party_models=0.10 )
    assert admit( 9, [], build_settings(), quota=QuotaContext( state, build_policy(), "opus-5.5-high", 1000.0 ) ) == "9 requested, per-call cap is 8"


def test_a_resume_deferred_record_carries_its_cause_and_a_cause_that_is_not_ruled_is_refused():
    assert build_resume_deferred_record( "host_capacity", fit=0 ) == { "reason": "host_capacity", "fit": 0 }
    assert build_resume_deferred_record( "configuration", key="kernel fleet batch cap" ) == { "reason": "configuration", "key": "kernel fleet batch cap" }
    try:
        build_resume_deferred_record( "boredom" )
    except ValueError:
        pass
    else:
        raise AssertionError( "an unruled cause was accepted" )


class TestReread6( Fixture ):
    """
    Reread-6: a hibernated persona; an admission key no wake reads made bad on disk; a message sent to the persona;
    several sampler passes; then the file corrected (turn-end policy spec, amendments of 2026-11-18 to 2026-11-21).
    """

    KEY = "kernel fleet batch cap"

    def run_passes( self, reader, personas, first, sink, passes=5 ):
        """
        Ensures:
            - plays the sampler's passes against a refused file: each pass asks the reader, and the persona's wake is
              deferred once, on the first pass, as the persona's own `deferred` flag keeps (phase 3's row field)
            - returns ( the persona ids whose wake was deferred, the spoken lines )
        """
        deferred, spoken = [], []
        for _ in range( passes ):
            try:
                reader.get_current()
            except ConfigurationError as error:
                line = reader.announce()
                if line is not None: spoken.append( line )
                if deferred: continue
                fields = build_deferred_wake_record( error )

                def find_cause( other ):
                    return ( "configuration", { "key": error.key }, { "key": error.key } )

                deferred = defer_wake( first, "configuration", { "key": error.key }, personas, find_cause,
                                       hhmmss="12:04:05", key=error.key, **sink.split_writers() )
                assert fields == { "reason": "configuration", "key": error.key }
        return deferred, spoken

    def test_the_wake_is_deferred_once_the_human_hears_one_line_and_the_wake_goes_through_after_the_correction( self ):
        reader  = self.reader()
        persona = Persona( "a1b2c3d4", "Cass", "e5f6a7b8", "hibernated" )
        manager = Persona( "e5f6a7b8", "Mo", None, "idle" )
        sink    = Sink()
        self.write( { **BASE, self.KEY: "0" } )
        deferred, spoken = self.run_passes( reader, { manager.persona_id: manager }, persona, sink )
        body = "Cass's wake is deferred: the kernel's settings file has a bad key, kernel fleet batch cap. Its message is kept, and it wakes when the file is corrected."
        assert deferred == [ "a1b2c3d4" ]
        assert sink.persona_records == [ ( "a1b2c3d4", "session.resume_deferred", { "reason": "configuration", "key": self.KEY } ) ]
        assert sink.blocks  == [ ( "e5f6a7b8", f"[kernel 12:04:05 alert deferred a1b2c3d4]\n{body}", True ) ]
        assert sink.cards   == [ { "message": body, "priority": "high", "type": "alert" } ]
        assert spoken == [ "The kernel's settings file has a bad key, kernel fleet batch cap. Nothing is admitted until it is corrected." ]
        assert reader.reads == 1                                                         # the refused file is read once, however many passes
        self.write( BASE )
        assert reader.get_current().settings.batch_cap == 8                              # the first pass after the correction admits the wake

    def test_a_manager_that_is_itself_hibernated_is_told_level_by_level_and_both_wake_after_the_correction( self ):
        reader  = self.reader()
        persona = Persona( "a1b2c3d4", "Cass", "e5f6a7b8", "hibernated" )
        manager = Persona( "e5f6a7b8", "Mo", "99999999", "hibernated" )
        chief   = Persona( "99999999", "Chief", None, "idle" )
        sink    = Sink()
        self.write( { **BASE, self.KEY: "0" } )
        deferred, spoken = self.run_passes( reader, { manager.persona_id: manager, chief.persona_id: chief }, persona, sink )
        assert deferred == [ "a1b2c3d4", "e5f6a7b8" ]
        assert [ ( persona_id, fields ) for persona_id, _, fields in sink.persona_records ] == [
            ( "a1b2c3d4", { "reason": "configuration", "key": self.KEY } ), ( "e5f6a7b8", { "reason": "configuration", "key": self.KEY } ) ]   # each in its own persona's log
        assert [ ( manager_id, block.splitlines()[ 0 ] ) for manager_id, block, _ in sink.blocks ] == [
            ( "e5f6a7b8", "[kernel 12:04:05 alert deferred a1b2c3d4]" ), ( "99999999", "[kernel 12:04:05 alert deferred e5f6a7b8]" ) ]
        assert [ ( card[ "priority" ], card[ "type" ] ) for card in sink.cards ] == [ ( "high", "alert" ) ] * 2
        assert len( spoken ) == 1
        self.write( BASE )
        assert reader.get_current().settings.size_cap == 14                              # the file is good: both wakes are admitted
