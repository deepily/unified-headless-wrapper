"""
Tests for configuration_reread.py.
"""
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
    "kernel gate box enabled"             : "false",
    "kernel gate box shared writable folders" : "",
    **QUOTA,
    OVERAGE                               : "never",
    **TIMINGS,
}

def change( pairs, **changes ):
    """
    Return a copy of pairs with named keys updated or removed.

    Ensures:
        - returns a copy of pairs with each named key replaced by its new value
        - removes a key when its new value is None

    Raises:
        - nothing
    """
    result = dict( pairs )
    for key, value in changes.items():
        result.pop( key, None ) if value is None else result.__setitem__( key, value )
    return result

class StandInManager:
    """
    Stand-in for the four operations the reader uses on lupin's ConfigurationManager.

    Reads one block from the config file and applies launch overrides after the read.
    """
    def __init__( self, config_path, cli_args=None ):
        """
        Store the configuration path, reset recorded calls, and run the initial read.

        Ensures:
            - `self.config_path` is set to `config_path`.
            - `self.init_calls` is initialized to an empty list.
            - `self._read` is called with `cli_args`.

        Raises:
            - nothing
        """
        self.config_path, self.init_calls = config_path, [ ]
        self._read( cli_args )
    def _read( self, cli_args ):
        """
        Load configuration pairs from the "block" section and apply CLI overrides.

        Requires:
            - self.config_path points to an INI file with a "block" section.
            - cli_args is a mapping of override pairs or None.

        Ensures:
            - self.pairs holds the "block" section entries updated with cli_args.

        Raises:
            - configparser.NoSectionError when the "block" section is missing.
        """
        parser = configparser.ConfigParser(); parser.read( self.config_path )
        self.pairs = dict( parser.items( "block" ) )
        self.pairs.update( cli_args or { } )
    def init( self, silent=False, cli_args=None ):
        """
        Record the initialization arguments and read configuration from `cli_args`.

        Ensures:
            - `(silent, cli_args)` is appended to `self.init_calls`.
            - `self._read(cli_args)` has been called.

        Raises:
            - nothing
        """
        self.init_calls.append( ( silent, cli_args ) ); self._read( cli_args )
    def get_keys( self ):
        """
        Return a list of keys from `self.pairs`.

        Ensures:
            - Returns a new list containing the keys in `self.pairs`.

        Raises:
            - nothing
        """
        return list( self.pairs )
    def get( self, key ):
        """
        Return the value stored for key in self.pairs.

        Ensures:
            - returns the value mapped to key in self.pairs

        Raises:
            - KeyError when key is not in self.pairs
        """
        return self.pairs[ key ]

class Fixture( unittest.TestCase ):

    """
    Base test case providing a temporary INI file and configuration reader.

    Creates a temporary directory with an initial app.ini file for each test. Provides helpers to rewrite the file with advancing timestamps and to build an AdmissionConfigurationReader.
    """
    def setUp( self ):
        """
        Create a temporary directory and write the initial configuration file.

        Ensures:
            - `self.folder` holds a new `TemporaryDirectory`.
            - `self.path` points to `app.ini` inside `self.folder`.
            - `self.stamp` is initialized to 1_000_000_000.
            - The base configuration is written to `self.path`.

        Raises:
            - OSError when creating the temporary directory or writing the file fails.
        """
        self.folder = tempfile.TemporaryDirectory()
        self.path   = os.path.join( self.folder.name, "app.ini" )
        self.stamp  = 1_000_000_000
        self.write( BASE )

    def tearDown( self ):
        """
        Clean up the test folder after a test case finishes.

        Requires:
            - self.folder is initialized and provides a cleanup method.

        Ensures:
            - self.folder.cleanup() has been called.

        Raises:
            - nothing
        """
        self.folder.cleanup()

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
        """
        Build a test configuration reader backed by a stand-in manager.

        Ensures:
            - Stores the new `StandInManager` on `self.manager`.
            - Returns an `AdmissionConfigurationReader` configured with the manager, test engines, test roles, and `overrides`.

        Raises:
            - nothing
        """
        self.manager = StandInManager( self.path, overrides )
        return AdmissionConfigurationReader( self.manager, ENGINES, ROLES, overrides )

class TheFileIsReadOnlyWhenItHasChanged( Fixture ):

    """
    Verify that the configuration reader rereads the file only after changes.

    Covers unchanged files, file replacements, same-size in-place edits, and memory table updates.
    """
    def test_an_unchanged_file_is_not_read_again( self ):
        """
        Verify that an unchanged configuration file is not re-read.

        Ensures:
            - A second `get_current()` call returns the same object as the first.
            - `self.manager.init_calls` remains empty.

        Raises:
            - AssertionError when the returned object differs or `init_calls` is non-empty.
        """
        reader = self.reader()
        first  = reader.get_current()
        self.assertIs( reader.get_current(), first )
        self.assertEqual( self.manager.init_calls, [ ] )

    def test_a_replaced_file_moves_the_dial_with_no_restart( self ):
        """
        Verify that replacing the config file updates settings without a restart.

        Ensures:
            - `size_cap` changes from 14 to 10 after rewriting the file.
            - The reader rereads the file once and reuses the result on the next call.

        Raises:
            - AssertionError when the setting does not update or the read count differs from 1.
        """
        reader = self.reader()
        self.assertEqual( reader.get_current().settings.size_cap, 14 )
        self.write( { **BASE, "kernel fleet size cap": "10" } )
        self.assertEqual( reader.get_current().settings.size_cap, 10 )
        self.assertEqual( reader.reads, 1 )
        reader.get_current()
        self.assertEqual( reader.reads, 1 )

    def test_an_edit_in_place_of_the_same_size_is_seen( self ):
        """
        Verify that an in-place edit of the same size is observed by the reader.

        Ensures:
            - The reader returns the updated size cap after an in-place write.

        Raises:
            - AssertionError when the reader does not return the updated size cap.
        """
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "12" }, in_place=True )
        self.assertEqual( reader.get_current().settings.size_cap, 12 )

    def test_the_memory_table_moves_too( self ):
        """
        Verify that rereading configuration updates the memory table.

        Ensures:
            - Writing an updated memory reserve value updates the agy entry returned by get_current.

        Raises:
            - AssertionError when the reread agy reserve bytes value does not equal 1073741824.
        """
        reader = self.reader()
        self.write( { **BASE, "kernel memory agy reserve bytes": "1073741824" } )
        self.assertEqual( reader.get_current().memory[ "agy" ].reserve_bytes, 1073741824 )

class TheCallIsQuietAndKeepsItsLaunchOverrides( Fixture ):

    """
    Verify that rereading configuration calls init silently and preserves launch overrides.

    Updated values from the file are applied while launch overrides stay in effect.
    """
    def test_init_is_called_silent_with_the_launch_overrides( self ):
        """
        Verify rereading calls silent init with the original launch overrides.

        Ensures:
            - The manager records one silent init call with the launch overrides.
            - The reread configuration keeps the launch override and applies the new file value.

        Raises:
            - AssertionError when the init call arguments or reread settings differ from expected values.
        """
        overrides = { "kernel fleet size cap": "3" }
        reader    = self.reader( overrides )
        self.assertEqual( reader.get_current().settings.size_cap, 3 )
        self.write( { **BASE, "kernel fleet batch cap": "4" } )
        configuration = reader.get_current()
        self.assertEqual( self.manager.init_calls, [ ( True, overrides ) ] )
        self.assertEqual( ( configuration.settings.size_cap, configuration.settings.batch_cap ), ( 3, 4 ) )

class OtherConsumersKeepTheirStartValues( Fixture ):

    """
    Tests that a configuration record taken at start stays frozen after rereads.

    Verifies that updating the configuration file and calling get_current again leaves an earlier record unchanged and immutable.
    """
    def test_a_record_taken_at_the_start_is_frozen( self ):
        """
        Verify that a configuration record taken before a reread stays unchanged and immutable.

        Ensures:
            - The initial record keeps its original size cap after a newer configuration is read.
            - Mutating a field on the initial record's settings raises an exception.

        Raises:
            - nothing
        """
        reader = self.reader()
        start  = reader.get_current()
        self.write( { **BASE, "kernel fleet size cap": "10" } )
        reader.get_current()
        self.assertEqual( start.settings.size_cap, 14 )
        with self.assertRaises( Exception ): start.settings.size_cap = 1

class ABadKeyRefusesTheAdmissionUntilTheFileChanges( Fixture ):
    """Tables-4, restated by row 71: the refused file is read once."""

    def test_refused_with_the_key_named_then_admitted_after_the_repair( self ):
        """
        Verify an invalid reread names the bad key, keeps the last valid config, and recovers.

        Ensures:
            - Repeated reads of the unchanged invalid file raise ConfigurationError naming the bad key.
            - The invalid file is read once and the previous valid configuration remains active.
            - Restoring valid data admits the updated configuration on the next read.

        Raises:
            - AssertionError when any assertion fails.
        """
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
        """
        Verify that a missing required key raises ConfigurationError on initial read.

        Ensures:
            - self.reader() raises ConfigurationError when "kernel fleet batch cap" is absent.
            - The raised exception's key attribute names "kernel fleet batch cap".

        Raises:
            - nothing
        """
        self.write( { key: value for key, value in BASE.items() if key != "kernel fleet batch cap" } )
        with self.assertRaises( ConfigurationError ) as refused: self.reader()
        self.assertEqual( refused.exception.key, "kernel fleet batch cap" )

class ARefusedFileIsReadOnce( Fixture ):
    """
    Tests that a refused configuration file is read once until edited again.

    Repeated reads of an unchanged invalid file re-raise the cached error without re-reading. A new invalid edit is read and refused for its own key. A valid edit is read on the next call and clears the refused state.
    """

    def test_twenty_passes_on_a_refused_file_make_one_read( self ):
        """
        Verify twenty calls on an invalid file raise the same error and read only once.

        Ensures:
            - Each of the twenty get_current calls raises ConfigurationError for the cap violation.
            - The configuration manager records only one initialization call across all twenty passes.
            - The reader retains the prior size_cap value of 14.

        Raises:
            - nothing
        """
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        for _ in range( 20 ):
            with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
            self.assertEqual( ( refused.exception.key, refused.exception.reason ), ( "kernel fleet size cap", "above its maximum of 18: 20" ) )
        self.assertEqual( len( self.manager.init_calls ), 1 )
        self.assertEqual( reader.configuration.settings.size_cap, 14 )

    def test_a_second_bad_edit_is_read_and_refused_for_its_own_key( self ):
        """
        Verify a second invalid edit is reread and rejected for its own key.

        Ensures:
            - Both invalid writes raise ConfigurationError on get_current().
            - The second error reports "kernel fleet batch cap" as its key.
            - The reader performs two reads.

        Raises:
            - nothing
        """
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        with self.assertRaises( ConfigurationError ): reader.get_current()
        self.write( { **BASE, "kernel fleet batch cap": "none" } )
        with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
        self.assertEqual( refused.exception.key, "kernel fleet batch cap" )
        self.assertEqual( reader.reads, 2 )

    def test_the_repair_is_seen_at_the_next_admission( self ):
        """
        Verify that a repaired configuration is accepted on the next read.

        Ensures:
            - A valid write after a failed read loads the new size cap, increments reads, and clears refused_error.

        Raises:
            - nothing
        """
        reader = self.reader()
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        with self.assertRaises( ConfigurationError ): reader.get_current()
        self.write( { **BASE, "kernel fleet size cap": "16" } )
        self.assertEqual( reader.get_current().settings.size_cap, 16 )
        self.assertEqual( ( reader.reads, reader.refused_error ), ( 2, None ) )

class AWakeIsDeferredForAnyBadAdmissionKey( Fixture ):
    """
    Verify that any bad admission key defers a wake.

    The reader returns either one record or one error. An invalid key defers a wake even if no wake reads that key.
    """

    def test_a_fleet_key_stops_the_record_a_wake_asks_for( self ):
        """
        Verify an invalid fleet key produces a configuration deferred wake record.

        Ensures:
            - `reader.get_current()` raises `ConfigurationError` when `kernel fleet batch cap` is `"0"`.
            - `build_deferred_wake_record` returns the reason `"configuration"` and key `"kernel fleet batch cap"`.

        Raises:
            - nothing
        """
        reader = self.reader()
        self.write( { **BASE, "kernel fleet batch cap": "0" } )
        with self.assertRaises( ConfigurationError ) as refused: reader.get_current()
        self.assertEqual( build_deferred_wake_record( refused.exception ), { "reason": "configuration", "key": "kernel fleet batch cap" } )

class TheHumanHearsOneLineForEachRefusedFile( Fixture ):
    """
    Tests that each distinct refused configuration file is announced once.

    Repeated reads of the same bad file stay silent. A new bad file announces again, and a repaired file stays silent.
    """

    def attempt( self, reader ):
        """
        Assert `get_current()` raises `ConfigurationError` and return `announce()`.

        Requires:
            - `reader` provides `get_current()` and `announce()` methods.

        Ensures:
            - Returns the result of `reader.announce()`.

        Raises:
            - `AssertionError` when `reader.get_current()` does not raise `ConfigurationError`.
        """
        with self.assertRaises( ConfigurationError ): reader.get_current()
        return reader.announce()

    def test_eight_wakes_and_a_spawn_speak_once( self ):
        """
        Verify that a bad settings key is announced once across nine consecutive attempts.

        Ensures:
            - The initial reader state produces no announcement.
            - Writing an unknown settings key triggers the bad-key message on the first attempt.
            - Eight subsequent attempts return None without repeating the announcement.

        Raises:
            - AssertionError when any announcement assertion fails.
        """
        reader = self.reader()
        self.assertIsNone( reader.announce() )
        self.write( { **BASE, "kernel fleet size cap": "20" } )
        lines = [ self.attempt( reader ) for _ in range( 9 ) ]
        self.assertEqual( lines[ 0 ], "The kernel's settings file has a bad key, kernel fleet size cap. Nothing is admitted until it is corrected." )
        self.assertEqual( lines[ 1: ], [ None ] * 8 )

    def test_a_new_bad_state_speaks_again_and_a_repair_does_not( self ):
        """
        Verify that a new invalid state announces again and a repair stays silent.

        Ensures:
            - A second distinct invalid value produces a new announcement naming the field.
            - Repeating the same invalid state produces no announcement.
            - Restoring valid configuration produces no announcement on reread.

        Raises:
            - nothing
        """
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
        """
        Yield the ConfigurationError raised by each invalid configuration case.

        Each case merges its overrides onto the base configuration and drops keys mapped to None before calling the loader.

        Ensures:
            - yields one ConfigurationError instance per invalid configuration case

        Raises:
            - AssertionError when a case loader does not raise ConfigurationError
        """
        for load, changes in self.BAD:
            pairs = { key: value for key, value in { **BASE, **changes }.items() if value is not None }
            with self.assertRaises( ConfigurationError ) as refused: load( pairs )
            yield refused.exception

    def test_the_message_is_one_sentence_for_every_kind_of_reason( self ):
        """
        Verify build_refusal_message formats each error as a single expected sentence.

        Ensures:
            - Every error from self.errors() produces the exact refusal sentence with its key and reason.
            - No produced message contains a period followed by a space.

        Raises:
            - AssertionError when a formatted message differs from the expected text or contains multiple sentences.
        """
        for error in self.errors():
            message = build_refusal_message( error )
            self.assertEqual( message, f'The settings file cannot be used, so nothing is admitted until the key "{error.key}" is corrected ({error.reason}).' )
            self.assertEqual( message.count( ". " ), 0, message )

    def test_the_two_examples_of_the_ruling( self ):
        """
        Verify exact refusal messages for the fleet size cap and memory reserve errors.

        Ensures:
            - The first and sixth refusal messages match the expected plain-text wording.

        Raises:
            - AssertionError when either formatted refusal message differs from the expected text.
        """
        examples = [ build_refusal_message( error ) for error in self.errors() ]
        self.assertEqual( examples[ 0 ], 'The settings file cannot be used, so nothing is admitted until the key "kernel fleet size cap" is corrected (above its maximum of 18: 20).' )
        self.assertEqual( examples[ 5 ], 'The settings file cannot be used, so nothing is admitted until the key "kernel memory agy reserve bytes" is corrected (the reserve is above the cap).' )

    def test_the_detail_carries_the_check_the_key_and_the_reason( self ):
        """
        Verify refusal detail fields and spoken line key for a configuration error.

        Requires:
            - `self.errors()` yields at least one error.

        Ensures:
            - `build_refusal_detail` returns the expected check, key, and reason mapping.
            - `build_spoken_line` includes the error key.

        Raises:
            - AssertionError when the refusal detail or spoken line check fails.
            - StopIteration when `self.errors()` yields no error.
        """
        error = next( self.errors() )
        self.assertEqual( build_refusal_detail( error ), { "check": "configuration", "key": "kernel fleet size cap", "reason": "above its maximum of 18: 20" } )
        self.assertIn( error.key, build_spoken_line( error ) )

class TheSixAdmissionKeysAreRequiredAndBounded( unittest.TestCase ):

    """
    Verify that load_admission_settings requires and validates all six admission keys.

    Checks missing keys, type and range bounds, and the fleet size cap ceiling. Every invalid or missing key must raise ConfigurationError naming the offending key.
    """
    def refused( self, key, value ):
        """
        Assert that a modified or missing base setting raises ConfigurationError for that key.

        Starts from a copy of the base settings, removing key when value is None or overriding it otherwise.

        Requires:
            - key exists in the base settings when value is None.

        Ensures:
            - load_admission_settings raises ConfigurationError with .key equal to key.

        Raises:
            - AssertionError when loading succeeds or reports a different key.
            - KeyError when value is None and key is absent from the base settings.
        """
        pairs = dict( BASE )
        if value is None: del pairs[ key ]
        else:             pairs[ key ] = value
        with self.assertRaises( ConfigurationError ) as refused: load_admission_settings( pairs )
        self.assertEqual( refused.exception.key, key )

    def test_the_specs_values_load( self ):
        """
        Verify that loading the base configuration returns the expected admission settings.

        Ensures:
            - The loaded admission settings match the expected field values.

        Raises:
            - AssertionError when the loaded settings differ from the expected values.
        """
        self.assertEqual( load_admission_settings( BASE ), AdmissionSettings( 14, 18, 8, False, 0.25, 4294967296 ) )

    def test_each_key_is_required( self ):
        """
        Verify that each of the first six base configuration keys is refused when None.

        Ensures:
            - Each of the first six base configuration keys is checked for refusal when None.

        Raises:
            - nothing
        """
        for key in list( BASE )[ :6 ]: self.refused( key, None )

    def test_the_limits_are_positive_whole_numbers( self ):
        """
        Verify that fleet limit settings reject non-positive and non-integer values.

        Ensures:
            - Each fleet limit key refuses "0", "fourteen", "6.5", and "-1".

        Raises:
            - nothing
        """
        for key in ( "kernel fleet size cap", "kernel fleet size cap maximum", "kernel fleet batch cap" ):
            for value in ( "0", "fourteen", "6.5", "-1" ): self.refused( key, value )

    def test_the_fleet_limit_is_at_most_its_maximum( self ):
        """
        Verify that the fleet size cap rejects 19 and accepts 18.

        Ensures:
            - A fleet size cap of 19 is refused.
            - A fleet size cap of 18 loads with size_cap equal to 18.

        Raises:
            - AssertionError when the refusal or loaded cap check fails.
        """
        self.refused( "kernel fleet size cap", "19" )
        self.assertEqual( load_admission_settings( { **BASE, "kernel fleet size cap": "18" } ).size_cap, 18 )

    def test_the_switch_is_true_or_false( self ):
        """
        Verify that the skeleton crew switch rejects non-boolean strings and accepts "True".

        Ensures:
            - "yes", "1", and "" are refused for "kernel fleet skeleton crew".
            - "True" sets skeleton_crew to True via load_admission_settings.

        Raises:
            - nothing
        """
        for value in ( "yes", "1", "" ): self.refused( "kernel fleet skeleton crew", value )
        self.assertTrue( load_admission_settings( { **BASE, "kernel fleet skeleton crew": "True" } ).skeleton_crew )

    def test_the_ratio_is_from_zero_to_below_one( self ):
        """
        Verify kernel host reserve ratio accepts zero and rejects out-of-range values.

        Ensures:
            - Values at or above one, negative values, and non-numeric strings are refused.
            - Zero loads as a host reserve ratio of 0.0.

        Raises:
            - AssertionError when an invalid ratio is accepted or zero does not load as 0.0.
        """
        for value in ( "1", "1.5", "-0.1", "a quarter" ): self.refused( "kernel host reserve ratio", value )
        self.assertEqual( load_admission_settings( { **BASE, "kernel host reserve ratio": "0" } ).host_reserve_ratio, 0.0 )

    def test_the_floor_is_a_whole_number_of_bytes_zero_allowed( self ):
        """
        Verify the host reserve floor setting accepts zero and rejects invalid byte counts.

        Ensures:
            - Unit-suffixed, negative, and fractional values for `kernel host reserve floor bytes` are refused.
            - A value of `"0"` parses to a `host_reserve_floor_bytes` of `0`.

        Raises:
            - AssertionError when an invalid value is accepted or `"0"` does not parse to `0`.
        """
        for value in ( "4 GiB", "-1", "1.5" ): self.refused( "kernel host reserve floor bytes", value )
        self.assertEqual( load_admission_settings( { **BASE, "kernel host reserve floor bytes": "0" } ).host_reserve_floor_bytes, 0 )

class ARefusedSpawnsRecordShowsNoLimits( Fixture ):
    """
    Verify that a refused census record clears limit fields while keeping counts.
    """

    def test_the_three_limits_are_empty_and_the_counts_are_kept( self ):
        """
        Verify refused census clears limit fields while preserving counts and refusal details.

        Ensures:
            - Reader retains the previous `size_cap` when rereading an invalid configuration fails.
            - `build_refused_census` sets `size_cap`, `batch_cap`, and `skeleton_crew` to `None`.
            - `build_refused_census` keeps `requested`, `live`, `managers`, `actor`, and the failing key.

        Raises:
            - AssertionError when any census field, key set, or retained setting differs from expected values.
        """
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
    """
    Tests that the four quota keys are required, bounded, and read with the admission keys.
    """

    def test_a_bad_quota_key_stops_the_start( self ):
        """
        Verify that a None value for any quota key raises ConfigurationError on start.

        Ensures:
            - Each quota key set to None causes self.reader() to raise ConfigurationError.
            - The raised exception records the offending key in its key attribute.

        Raises:
            - nothing
        """
        for key in QUOTA_KEYS:
            self.write( change( BASE, **{ key: None } ) )
            with self.assertRaises( ConfigurationError ) as caught: self.reader()
            self.assertEqual( caught.exception.key, key )

    def test_a_withdrawn_heap_key_stops_the_start( self ):
        """
        Verify that the withdrawn heap key raises ConfigurationError on read.

        Ensures:
            - Reading configuration with "kernel memory agy heap mebibytes" raises ConfigurationError naming that key.

        Raises:
            - AssertionError when the reader accepts the key or reports a different key.
        """
        self.write( change( BASE, **{ "kernel memory agy heap mebibytes": "6144" } ) )
        with self.assertRaises( ConfigurationError ) as caught: self.reader()
        self.assertEqual( caught.exception.key, "kernel memory agy heap mebibytes" )

    def test_a_changed_number_is_in_force_at_the_next_admission_without_a_restart( self ):
        """
        Verify updated quota settings take effect on the next read without restart.

        Ensures:
            - Confirms the initial reserve mode is "observe".
            - Confirms updated reserve mode, spawn floor, and read count after rewriting configuration.

        Raises:
            - AssertionError when any observed quota value or read count differs from expected.
        """
        reader = self.reader()
        self.assertEqual( reader.get_current().quota.reserve_mode, "observe" )
        self.write( change( BASE, **{ RESERVE_MODE: "enforce", SPAWN_FLOOR: "0.2" } ) )
        quota = reader.get_current().quota
        self.assertEqual( ( quota.reserve_mode, quota.spawn_floor, reader.reads ), ( "enforce", 0.2, 1 ) )

    def test_a_bad_key_on_a_re_read_refuses_the_spawn_defers_the_wake_and_keeps_the_last_good_values_for_a_turn( self ):
        """
        Verify that an invalid key on re-read fails safely and retains the last valid config.

        Checks that a bad reserve value raises ConfigurationError with refusal and deferred-wake details. Also verifies single-read caching, one-time announcement, and recovery when valid configuration returns.

        Ensures:
            - `reader.get_current()` raises `ConfigurationError` with matching refusal and deferred-wake payloads.
            - `reader.configuration` retains the last valid value and announces the bad key once.
            - Repeated `get_current()` calls reuse the cached failure without re-reading the file.
            - Writing valid configuration restores normal `get_current()` behaviour.

        Raises:
            - nothing
        """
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

    """
    Verify overage reloads on admission while timing settings only load at startup.

    Checks that a missing overage key prevents startup and valid changes apply on the next read. Invalid overage values fail the read, keep the last valid value, and report the key. Invalid timing keys on disk leave running admissions unaffected and fail the next startup.
    """
    def test_a_missing_overage_key_stops_the_start( self ):
        """
        Verify that omitting the overage key raises ConfigurationError naming that key.

        Ensures:
            - Reader raises ConfigurationError with the overage key when that key is omitted.

        Raises:
            - nothing
        """
        self.write( change( BASE, **{ OVERAGE: None } ) )
        with self.assertRaises( ConfigurationError ) as caught: self.reader()
        self.assertEqual( caught.exception.key, OVERAGE )

    def test_allow_is_in_force_at_the_next_admission_without_a_restart( self ):
        """
        Verify that changing overage to allow takes effect on the next read without a restart.

        Ensures:
            - The initial overage setting is never.
            - Writing an allow overage updates the next get_current result to allow after one read.

        Raises:
            - AssertionError when the initial or updated overage value or read count does not match.
        """
        reader = self.reader()
        self.assertEqual( reader.get_current().overage, "never" )
        self.write( change( BASE, **{ OVERAGE: "allow" } ) )
        self.assertEqual( ( reader.get_current().overage, reader.reads ), ( "allow", 1 ) )

    def test_a_bad_word_on_a_re_read_refuses_the_spawn_defers_the_wake_and_keeps_the_last_good_word( self ):
        """
        Verify that an invalid overage value on re-read raises and retains the prior value.

        Ensures:
            - `reader.get_current()` raises `ConfigurationError` after writing an invalid overage value.
            - Refusal detail and deferred wake record identify the configuration check and overage key.
            - The reader retains the prior overage value and announces the overage key.

        Raises:
            - AssertionError when any assertion fails.
        """
        reader = self.reader()
        self.write( change( BASE, **{ OVERAGE: "sometimes" } ) )
        with self.assertRaises( ConfigurationError ) as caught: reader.get_current()
        self.assertEqual( ( build_refusal_detail( caught.exception )[ "check" ], build_refusal_detail( caught.exception )[ "key" ] ), ( "configuration", OVERAGE ) )
        self.assertEqual( build_deferred_wake_record( caught.exception ), { "reason": "configuration", "key": OVERAGE } )
        self.assertEqual( reader.configuration.overage, "never" )
        self.assertIn( OVERAGE, reader.announce() )

    def test_a_bad_timing_key_on_disk_refuses_no_admission_and_stops_the_next_start( self ):
        """
        Verify a bad timing key on disk leaves admission running and blocks the next start.

        Writes an invalid meter_seconds value to disk after loading initial account settings.

        Ensures:
            - Active admission still returns the configured overage and keeps the initial 300-second timing.
            - A fresh call to load_account_settings raises ConfigurationError for the meter_seconds key.

        Raises:
            - AssertionError when any assertion fails.
        """
        reader   = self.reader()
        settings = load_account_settings( self.manager.pairs )                  # the kernel's start
        self.write( change( BASE, **{ METER_SECONDS: "5" } ) )
        self.assertEqual( reader.get_current().overage, "never" )               # the admission is not refused
        self.assertEqual( settings.timings.meter_seconds, 300 )                 # the running kernel keeps its start value
        with self.assertRaises( ConfigurationError ) as caught: load_account_settings( StandInManager( self.path ).pairs )
        self.assertEqual( caught.exception.key, METER_SECONDS )

class TheBoxsSharedFoldersAreReadWithTheAdmissionKeys( Fixture ):

    """
    Test cases for `kernel gate box shared writable folders`, which is read with the box's switch at each launch (row 406).
    """
    KEY = "kernel gate box shared writable folders"

    def test_the_folders_are_read_in_the_order_written_and_blank_is_none( self ):
        """
        Verify the folders reach `box_shared_folders` as a tuple, and a blank value is the empty tuple.

        Ensures:
            - the base value, blank, gives the empty tuple
            - a changed value is in force at the next read, `~` expanded, in the order written

        Raises:
            - AssertionError when a value differs.
        """
        reader = self.reader()
        self.assertEqual( reader.get_current().box_shared_folders, () )
        self.write( change( BASE, **{ self.KEY: "/mnt/b, /mnt/a" } ) )
        self.assertEqual( reader.get_current().box_shared_folders, ( "/mnt/b", "/mnt/a" ) )

    def test_a_missing_or_relative_folder_refuses_with_the_key_named( self ):
        """
        Verify an absent key, and a folder that is not a full path, are refused naming the setting.

        Ensures:
            - the reader raises `ConfigurationError` with the shared folders key in both cases

        Raises:
            - AssertionError when the key differs or nothing is raised.
        """
        for value in ( None, "relative/folder" ):
            self.write( change( BASE, **{ self.KEY: value } ) )
            with self.assertRaises( ConfigurationError ) as caught: self.reader()
            self.assertEqual( caught.exception.key, self.KEY )


if __name__ == "__main__":
    unittest.main()
