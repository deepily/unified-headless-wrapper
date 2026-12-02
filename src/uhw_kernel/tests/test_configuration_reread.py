"""Tests for configuration_reread.py (rows 60, 71 and 104 of "Outstanding actions", ruled 2026-11-16, 2026-11-18 and 2026-11-20)."""
import configparser
import os
import tempfile
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError, load_context_windows, load_memory, load_memory_settings
from uhw_kernel.config.engine_account_settings import METER_SECONDS, OVERAGE, load_account_settings
from uhw_kernel.config.quota_settings import QUOTA_KEYS, RESERVE, RESERVE_MODE, RESERVE_ROLES, SPAWN_FLOOR
from uhw_kernel.config.configuration_reread import ( AdmissionConfigurationReader, AdmissionSettings, build_deferred_wake_record, load_admission_settings,
                                    build_refusal_detail, build_refusal_message, build_refused_census, build_spoken_line )

ENGINES = ( "agy", "jetski", "claude" )
ROLES   = ( "chief_of_staff", "manager", "implementer", "reviewer" )

QUOTA   = { SPAWN_FLOOR: "0.15", RESERVE: "0.25", RESERVE_MODE: "observe", RESERVE_ROLES: "chief_of_staff, manager" }
TIMINGS = { METER_SECONDS: "300", "kernel engine meter max age seconds": "900", "kernel engine login remind hours": "6", "kernel engine quota reopen card min minutes": "15" }

BASE = {
    "kernel fleet size cap"               : "14",
    "kernel fleet size cap maximum"       : "18",
    "kernel fleet batch cap"              : "8",
    "kernel fleet skeleton crew"          : "false",
    "kernel host reserve ratio"           : "0.25",
    "kernel host reserve floor bytes"     : "4294967296",
    "kernel memory agy reserve bytes"     : "2147483648",
    "kernel memory agy cap bytes"         : "8589934592",
    "kernel memory notice ratio"          : "0.80",
    "kernel memory respin ratio"          : "0.92",
    "kernel memory respin window hours"   : "6",
    **QUOTA,
    OVERAGE                               : "never",
    **TIMINGS,
}

def change( pairs, **changes ):
    """
    Ensures:
        - returns a copy of pairs with each named key replaced, or removed when its new value is None
    """
    result = dict( pairs )
    for key, value in changes.items():
        result.pop( key, None ) if value is None else result.__setitem__( key, value )
    return result

class StandInManager:
    """The four things the reader uses of lupin's ConfigurationManager: one block, launch overrides applied after the read."""
    def __init__( self, config_path, cli_args=None ):
        self.config_path, self.init_calls = config_path, [ ]
        self._read( cli_args )
    def _read( self, cli_args ):
        parser = configparser.ConfigParser(); parser.read( self.config_path )
        self.pairs = dict( parser.items( "block" ) )
        self.pairs.update( cli_args or { } )
    def init( self, silent=False, cli_args=None ):
        self.init_calls.append( ( silent, cli_args ) ); self._read( cli_args )
    def get_keys( self ): return list( self.pairs )
    def get( self, key ): return self.pairs[ key ]

class Fixture( unittest.TestCase ):

    def setUp( self ):
        self.folder = tempfile.TemporaryDirectory()
        self.path   = os.path.join( self.folder.name, "app.ini" )
        self.stamp  = 1_000_000_000
        self.write( BASE )

    def tearDown( self ): self.folder.cleanup()

    def write( self, pairs, in_place=False ):
        """An atomic replacement (a new inode), or an edit in place with the clock moved on."""
        text = "[block]\n" + "".join( f"{key} = {value}\n" for key, value in pairs.items() )
        if in_place:
            before = os.stat( self.path )
            with open( self.path, "w" ) as handle: handle.write( text )
            # Stands in for a new clock tick: the reader's identity is inode, size and mtime, so a same-size write inside one tick
            # (with a reused inode) is missed by the reader itself; the fixture gives each write a tick of its own.
            os.utime( self.path, ns=( before.st_atime_ns, before.st_mtime_ns + 1_000_000 ) )
        else:
            with open( self.path + ".new", "w" ) as handle: handle.write( text )
            os.replace( self.path + ".new", self.path )
            self.stamp += 10
            # Stands in for a new clock tick: the reader's identity is inode, size and mtime, so a same-size write inside one tick
            # (with a reused inode) is missed by the reader itself; the fixture gives each write a tick of its own.
            os.utime( self.path, ( self.stamp, self.stamp ) )

    def reader( self, overrides=None ):
        self.manager = StandInManager( self.path, overrides )
        return AdmissionConfigurationReader( self.manager, ENGINES, ROLES, overrides )

class TheFileIsReadOnlyWhenItHasChanged( Fixture ):

    def test_an_unchanged_file_is_not_read_again( self ):
        reader = self.reader()
        first  = reader.get_current()
        self.assertIs( reader.get_current(), first )
        self.assertEqual( self.manager.init_calls, [ ] )

    def test_a_replaced_file_moves_the_dial_with_no_restart( self ):
        reader = self.reader()
        self.assertEqual( reader.get_current().settings.size_cap, 14 )
        self.write( { **BASE, "kernel fleet size cap": "10" } )
        self.assertEqual( reader.get_current().settings.size_cap, 10 )
        self.assertEqual( reader.reads, 1 )
        reader.get_current()
        self.assertEqual( reader.reads, 1 )

    def test_an_edit_in_place_of_the_same_size_is_seen( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "12" }, in_place=True )
        self.assertEqual( reader.get_current().settings.size_cap, 12 )

    def test_the_memory_table_moves_too( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel memory agy reserve bytes": "1073741824" } )
        self.assertEqual( reader.get_current().memory[ "agy" ].reserve_bytes, 1073741824 )

class TheCallIsQuietAndKeepsItsLaunchOverrides( Fixture ):

    def test_init_is_called_silent_with_the_launch_overrides( self ):
        overrides = { "kernel fleet size cap": "3" }
        reader    = self.reader( overrides )
        self.assertEqual( reader.get_current().settings.size_cap, 3 )
        self.write( { **BASE, "kernel fleet batch cap": "4" } )
        configuration = reader.get_current()
        self.assertEqual( self.manager.init_calls, [ ( True, overrides ) ] )
        self.assertEqual( ( configuration.settings.size_cap, configuration.settings.batch_cap ), ( 3, 4 ) )

class OtherConsumersKeepTheirStartValues( Fixture ):

    def test_a_record_taken_at_the_start_is_frozen( self ):
        reader = self.reader()
        start  = reader.get_current()
        self.write( { **BASE, "kernel fleet size cap": "10" } )
        reader.get_current()
        self.assertEqual( start.settings.size_cap, 14 )
        with self.assertRaises( Exception ): start.settings.size_cap = 1

class ABadKeyRefusesTheAdmissionUntilTheFileChanges( Fixture ):
    """Tables-4, restated by row 71: the refused file is read once."""

    def test_refused_with_the_key_named_then_admitted_after_the_repair( self ):
        reader = self.reader()
        good   = reader.get_current()
        self.write( { **BASE, "kernel memory agy cap bytes": "eight gigabytes" } )
        for _ in range( 2 ):                                                # the file is unchanged between the two; it is read once
            with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
            self.assertEqual( refused.exception.key, "kernel memory agy cap bytes" )
        self.assertEqual( reader.reads, 1 )
        self.assertIs( reader.configuration, good )                         # what was in hand is still the last that passed
        self.write( BASE )
        self.assertEqual( reader.get_current().memory[ "agy" ].cap_bytes, 8589934592 )

    def test_a_bad_key_at_the_start_stops_the_start( self ):
        self.write( { key: value for key, value in BASE.items() if key != "kernel fleet batch cap" } )
        with self.assertRaises( ConfigurationError ) as refused: self.reader()
        self.assertEqual( refused.exception.key, "kernel fleet batch cap" )

class ARefusedFileIsReadOnce( Fixture ):
    """Row 71, ruling 6."""

    def test_twenty_passes_on_a_refused_file_make_one_read( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        for _ in range( 20 ):
            with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
            self.assertEqual( ( refused.exception.key, refused.exception.reason ), ( "kernel fleet size cap", "above its maximum of 18: 20" ) )
        self.assertEqual( len( self.manager.init_calls ), 1 )
        self.assertEqual( reader.configuration.settings.size_cap, 14 )

    def test_a_second_bad_edit_is_read_and_refused_for_its_own_key( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        with self.assertRaises( ConfigurationError ): reader.get_current()
        self.write( { **BASE, "kernel fleet batch cap": "none" } )
        with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
        self.assertEqual( refused.exception.key, "kernel fleet batch cap" )
        self.assertEqual( reader.reads, 2 )

    def test_the_repair_is_seen_at_the_next_admission( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        with self.assertRaises( ConfigurationError ): reader.get_current()
        self.write( { **BASE, "kernel fleet size cap": "16" } )
        self.assertEqual( reader.get_current().settings.size_cap, 16 )
        self.assertEqual( ( reader.reads, reader.refused_error ), ( 2, None ) )

class AWakeIsDeferredForAnyBadAdmissionKey( Fixture ):
    """Row 71, rulings 3 and 4: the reader gives one record or one error, so a key no wake reads defers a wake."""

    def test_a_fleet_key_stops_the_record_a_wake_asks_for( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel fleet batch cap": "0" } )
        with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
        self.assertEqual( build_deferred_wake_record( refused.exception ), { "reason": "configuration", "key": "kernel fleet batch cap" } )

class TheHumanHearsOneLineForEachRefusedFile( Fixture ):
    """Row 71, ruling 5."""

    def attempt( self, reader ):
        with self.assertRaises( ConfigurationError ): reader.get_current()
        return reader.announce()

    def test_eight_wakes_and_a_spawn_speak_once( self ):
        reader = self.reader()
        self.assertIsNone( reader.announce() )
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        lines = [ self.attempt( reader ) for _ in range( 9 ) ]
        self.assertEqual( lines[ 0 ], "The kernel's settings file has a bad key, kernel fleet size cap. Nothing is admitted until it is corrected." )
        self.assertEqual( lines[ 1: ], [ None ] * 8 )

    def test_a_new_bad_state_speaks_again_and_a_repair_does_not( self ):
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        self.attempt( reader )
        self.write( { **BASE, "kernel fleet size cap": "19" } )
        self.assertIn( "kernel fleet size cap", self.attempt( reader ) )
        self.assertIsNone( self.attempt( reader ) )
        self.write( BASE )
        reader.get_current()
        self.assertIsNone( reader.announce() )

class TheRefusalIsOneSentenceWithItsKeyAndReason( unittest.TestCase ):
    """Row 71, rulings 1 and 2."""

    BAD = [ ( load_admission_settings, { "kernel fleet size cap": "20" } ),
            ( load_admission_settings, { "kernel fleet size cap": None } ),
            ( load_admission_settings, { "kernel fleet skeleton crew": "maybe" } ),
            ( load_admission_settings, { "kernel host reserve ratio": "1.0" } ),
            ( load_admission_settings, { "kernel host reserve floor bytes": "4 GiB" } ),
            ( lambda pairs: load_memory( pairs, ENGINES ), { "kernel memory agy reserve bytes": "17179869184" } ),
            ( lambda pairs: load_memory( pairs, ENGINES ), { "kernel memory agy cap bytes": None } ),
            ( lambda pairs: load_memory( pairs, ENGINES ), { "kernel memory vim cap bytes": "1" } ),
            ( lambda pairs: load_memory( pairs, ENGINES ), { "kernel memory agy claude cap bytes": "1" } ),
            ( load_memory_settings, { "kernel memory notice ratio": "0.95" } ),
            ( lambda pairs: load_context_windows( pairs, ENGINES ), { "kernel context windows agy some model window tokens": "10",
                                                                     "kernel context windows agy some model ceiling tokens": "20" } ) ]

    def errors( self ):
        for load, changes in self.BAD:
            pairs = { key: value for key, value in { **BASE, **changes }.items() if value is not None }
            with self.assertRaises( ConfigurationError ) as refused: load( pairs )
            yield refused.exception

    def test_the_message_is_one_sentence_for_every_kind_of_reason( self ):
        for error in self.errors():
            message = build_refusal_message( error )
            self.assertEqual( message, f'The settings file cannot be used, so nothing is admitted until the key "{error.key}" is corrected ({error.reason}).' )
            self.assertEqual( message.count( ". " ), 0, message )

    def test_the_two_examples_of_the_ruling( self ):
        examples = [ build_refusal_message( error ) for error in self.errors() ]
        self.assertEqual( examples[ 0 ], 'The settings file cannot be used, so nothing is admitted until the key "kernel fleet size cap" is corrected (above its maximum of 18: 20).' )
        self.assertEqual( examples[ 5 ], 'The settings file cannot be used, so nothing is admitted until the key "kernel memory agy reserve bytes" is corrected (the reserve is above the cap).' )

    def test_the_detail_carries_the_check_the_key_and_the_reason( self ):
        error = next( self.errors() )
        self.assertEqual( build_refusal_detail( error ), { "check": "configuration", "key": "kernel fleet size cap", "reason": "above its maximum of 18: 20" } )
        self.assertIn( error.key, build_spoken_line( error ) )

class TheSixAdmissionKeysAreRequiredAndBounded( unittest.TestCase ):

    def refused( self, key, value ):
        pairs = dict( BASE )
        if value is None: del pairs[ key ]
        else:             pairs[ key ] = value
        with self.assertRaises( ConfigurationError ) as refused: load_admission_settings( pairs )
        self.assertEqual( refused.exception.key, key )

    def test_the_specs_values_load( self ):
        self.assertEqual( load_admission_settings( BASE ), AdmissionSettings( 14, 18, 8, False, 0.25, 4294967296 ) )

    def test_each_key_is_required( self ):
        for key in list( BASE )[ :6 ]: self.refused( key, None )

    def test_the_limits_are_positive_whole_numbers( self ):
        for key in ( "kernel fleet size cap", "kernel fleet size cap maximum", "kernel fleet batch cap" ):
            for value in ( "0", "fourteen", "6.5", "-1" ): self.refused( key, value )

    def test_the_fleet_limit_is_at_most_its_maximum( self ):
        self.refused( "kernel fleet size cap", "19" )
        self.assertEqual( load_admission_settings( { **BASE, "kernel fleet size cap": "18" } ).size_cap, 18 )

    def test_the_switch_is_true_or_false( self ):
        for value in ( "yes", "1", "" ): self.refused( "kernel fleet skeleton crew", value )
        self.assertTrue( load_admission_settings( { **BASE, "kernel fleet skeleton crew": "True" } ).skeleton_crew )

    def test_the_ratio_is_from_zero_to_below_one( self ):
        for value in ( "1", "1.5", "-0.1", "a quarter" ): self.refused( "kernel host reserve ratio", value )
        self.assertEqual( load_admission_settings( { **BASE, "kernel host reserve ratio": "0" } ).host_reserve_ratio, 0.0 )

    def test_the_floor_is_a_whole_number_of_bytes_zero_allowed( self ):
        for value in ( "4 GiB", "-1", "1.5" ): self.refused( "kernel host reserve floor bytes", value )
        self.assertEqual( load_admission_settings( { **BASE, "kernel host reserve floor bytes": "0" } ).host_reserve_floor_bytes, 0 )

class ARefusedSpawnsRecordShowsNoLimits( Fixture ):
    """Ruled 2026-11-20 (row 104, ruling 1)."""

    def test_the_three_limits_are_empty_and_the_counts_are_kept( self ):
        self.write( BASE ); reader = self.reader()
        self.write( dict( BASE, **{ "kernel fleet size cap": "13", "kernel memory notice ratio": "2" } ) )
        with self.assertRaises( ConfigurationError ) as caught: reader.get_current()
        self.assertEqual( reader.configuration.settings.size_cap, 14 )          # in hand, and not what the file says
        record = build_refused_census( requested=1, live=5, managers=2, actor="human", error=caught.exception )
        self.assertEqual( ( record[ "size_cap" ], record[ "batch_cap" ], record[ "skeleton_crew" ] ), ( None, None, None ) )
        self.assertEqual( ( record[ "requested" ], record[ "live" ], record[ "managers" ], record[ "actor" ] ), ( 1, 5, 2, "human" ) )
        self.assertEqual( record[ "refusal" ][ "key" ], "kernel memory notice ratio" )
        self.assertEqual( sorted( record ), [ "actor", "batch_cap", "live", "managers", "refusal", "requested", "size_cap", "skeleton_crew" ] )

class TheQuotaKeysAreReadWithTheAdmissionKeys( Fixture ):
    """Quota-12: the four keys required and bounded, read where the six admission keys are (sign-in and quota spec, rows 122 and 22)."""

    def test_a_bad_quota_key_stops_the_start( self ):
        for key in QUOTA_KEYS:
            self.write( change( BASE, **{ key: None } ) )
            with self.assertRaises( ConfigurationError ) as caught: self.reader()
            self.assertEqual( caught.exception.key, key )

    def test_a_withdrawn_heap_key_stops_the_start( self ):
        self.write( change( BASE, **{ "kernel memory agy heap mebibytes": "6144" } ) )
        with self.assertRaises( ConfigurationError ) as caught: self.reader()
        self.assertEqual( caught.exception.key, "kernel memory agy heap mebibytes" )

    def test_a_changed_number_is_in_force_at_the_next_admission_without_a_restart( self ):
        reader = self.reader()
        self.assertEqual( reader.get_current().quota.reserve_mode, "observe" )
        self.write( change( BASE, **{ RESERVE_MODE: "enforce", SPAWN_FLOOR: "0.2" } ) )
        quota = reader.get_current().quota
        self.assertEqual( ( quota.reserve_mode, quota.spawn_floor, reader.reads ), ( "enforce", 0.2, 1 ) )

    def test_a_bad_key_on_a_re_read_refuses_the_spawn_defers_the_wake_and_keeps_the_last_good_values_for_a_turn( self ):
        reader = self.reader()
        self.write( change( BASE, **{ RESERVE: "1.0" } ) )
        with self.assertRaises( ConfigurationError ) as caught: reader.get_current()
        self.assertEqual( build_refusal_detail( caught.exception )[ "check" ], "configuration" )
        self.assertEqual( build_refusal_detail( caught.exception )[ "key" ], RESERVE )
        self.assertEqual( build_deferred_wake_record( caught.exception ), { "reason": "configuration", "key": RESERVE } )
        self.assertEqual( reader.configuration.quota.reserve, 0.25 )           # what a turn's check reads: no file, the last record that passed
        self.assertIn( RESERVE, reader.announce() )
        self.assertIsNone( reader.announce() )
        with self.assertRaises( ConfigurationError ): reader.get_current()
        self.assertEqual( reader.reads, 1 )                                    # the refused file is read once
        self.write( BASE )
        self.assertEqual( reader.get_current().quota.reserve, 0.25 )

class TheOverageSwitchJoinsTheAdmissionsReadingAndTheTimingsDoNot( Fixture ):

    def test_a_missing_overage_key_stops_the_start( self ):
        self.write( change( BASE, **{ OVERAGE: None } ) )
        with self.assertRaises( ConfigurationError ) as caught: self.reader()
        self.assertEqual( caught.exception.key, OVERAGE )

    def test_allow_is_in_force_at_the_next_admission_without_a_restart( self ):
        reader = self.reader()
        self.assertEqual( reader.get_current().overage, "never" )
        self.write( change( BASE, **{ OVERAGE: "allow" } ) )
        self.assertEqual( ( reader.get_current().overage, reader.reads ), ( "allow", 1 ) )

    def test_a_bad_word_on_a_re_read_refuses_the_spawn_defers_the_wake_and_keeps_the_last_good_word( self ):
        reader = self.reader()
        self.write( change( BASE, **{ OVERAGE: "sometimes" } ) )
        with self.assertRaises( ConfigurationError ) as caught: reader.get_current()
        self.assertEqual( ( build_refusal_detail( caught.exception )[ "check" ], build_refusal_detail( caught.exception )[ "key" ] ), ( "configuration", OVERAGE ) )
        self.assertEqual( build_deferred_wake_record( caught.exception ), { "reason": "configuration", "key": OVERAGE } )
        self.assertEqual( reader.configuration.overage, "never" )
        self.assertIn( OVERAGE, reader.announce() )

    def test_a_bad_timing_key_on_disk_refuses_no_admission_and_stops_the_next_start( self ):
        reader   = self.reader()
        settings = load_account_settings( self.manager.pairs )                  # the kernel's start
        self.write( change( BASE, **{ METER_SECONDS: "5" } ) )
        self.assertEqual( reader.get_current().overage, "never" )               # the admission is not refused
        self.assertEqual( settings.timings.meter_seconds, 300 )                 # the running kernel keeps its start value
        with self.assertRaises( ConfigurationError ) as caught: load_account_settings( StandInManager( self.path ).pairs )
        self.assertEqual( caught.exception.key, METER_SECONDS )

if __name__ == "__main__":
    unittest.main()
