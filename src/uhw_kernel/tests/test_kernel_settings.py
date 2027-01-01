"""
Tests for kernel_settings.py and its setting splainer lines.

Covers the fifty-nine settings read by kernel_settings.py and their splainer lines in kernel_settings_lines.ini.
"""
import configparser
import os
import re
import unittest

from uhw_kernel.config.configuration_splainer import build_refusal_text, find_unexplained_settings
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.kernel_settings import ( HOST_CLASS, HOST_CLASSES, MESSAGE_LIMIT_CEILING, SETTINGS, read_kernel_settings,
                                                requires_every_safeguard )
from uhw_kernel.tests.project_paths import get_tests_root

HERE = os.path.join( str( get_tests_root() ), "fixtures" )

def read_section( file_name, section ):
    """As lupin's reader loads a file: one ConfigParser, one section."""
    parser = configparser.ConfigParser()
    parser.read( os.path.join( HERE, file_name ) )
    return dict( parser.items( section ) )

BASELINE = read_section( "kernel_settings_baseline.ini", "Lupin: Baseline" )     # the starting values; no host class
LINES    = read_section( "kernel_settings_lines.ini", "default" )
GRANTS   = ( "kernel grant required", "kernel grant seconds", "kernel grant call seconds",
             "kernel grant per call limit", "kernel grant clock skew seconds" )

def build_pairs( **changes ):
    """
    Build a host block's pairs from baseline values, host class, and test changes.

    Underscores in keyword names become spaces. Passing None for a key removes it from the result.

    Ensures:
        - Returns a new dict with baseline values, host class set to "test", and changes applied.

    Raises:
        - KeyError when a change sets a key to None and that key is absent.
    """
    pairs = { **BASELINE, HOST_CLASS: "test" }
    for name, value in changes.items():
        name = name.replace( "_", " " )
        if value is None: del pairs[ name ]
        else:             pairs[ name ] = value
    return pairs

def get_refusal( pairs ):
    """
    Return the ConfigurationError raised by read_kernel_settings, or None on success.

    Ensures:
        - returns the raised ConfigurationError when read_kernel_settings fails with it
        - returns None when read_kernel_settings succeeds

    Raises:
        - nothing
    """
    try:
        read_kernel_settings( pairs )
    except ConfigurationError as error:
        return error
    return None

class TestRequired( unittest.TestCase ):

    """
    Tests required kernel settings, their defaults, and refusal of missing or invalid keys.

    Checks the 58 setting definitions, typed immutable defaults, and baseline coverage. Verifies that missing or blank keys are refused and that grant settings and old aliases are ignored.
    """
    def test_there_are_fifty_two_settings_each_named_once( self ):
        """
        Verify that the kernel settings contain 59 entries with unique names.

        Ensures:
            - The settings list has length 59 and no duplicate names.

        Raises:
            - AssertionError when the count or unique name count is not 59.
        """
        names = [ setting.name for setting in SETTINGS ]                  # Settings-1: the sign-in section (row 210), then the re-spin's wait (AN2)
        self.assertEqual( len( names ), 59 )
        self.assertEqual( len( set( names ) ), 59 )

    def test_the_post_timeout_is_a_whole_number_from_1_to_60( self ):
        """
        Verify that the post timeout setting accepts only whole numbers from 1 to 60.

        Checks the default value of 10, boundary values 1 and 60, and refusals for invalid inputs.

        Ensures:
            - The default post timeout is 10.
            - Values 1 and 60 parse as integers.
            - Values 0, 61, "ten", and "2.5" produce refusals with expected reasons.

        Raises:
            - AssertionError when any assertion fails.
        """
        name = "kernel lupin post timeout seconds"
        self.assertEqual( read_kernel_settings( build_pairs() )[ name ], 10 )
        for value in ( "1", "60" ):
            self.assertEqual( read_kernel_settings( { **build_pairs(), name: value } )[ name ], int( value ) )
        for value, reason in ( ( "0", "below 1: '0'" ), ( "61", "above 60: '61'" ), ( "ten", "not a whole number: 'ten'" ), ( "2.5", "not a whole number: '2.5'" ) ):
            refusal = get_refusal( { **build_pairs(), name: value } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( name, reason ), value )

    def test_the_sign_in_section_is_a_sections_name_and_nothing_else( self ):
        """
        Verify that the sign-in section setting accepts only valid section names.

        Ensures:
            - The default setting value is "lupin" and "plan-2" is accepted.
            - Uppercase, spaces, leading or trailing hyphens, and double hyphens are refused.
            - Each refusal names the setting key and states it is not a section's name.

        Raises:
            - AssertionError when any assertion fails.
        """
        name = "kernel lupin sign in section"
        self.assertEqual( read_kernel_settings( build_pairs() )[ name ], "lupin" )
        self.assertEqual( read_kernel_settings( { **build_pairs(), name: "plan-2" } )[ name ], "plan-2" )
        for value in ( "Lupin", "lupin app", "-lupin", "lupin--x", "lupin-" ):
            refusal = get_refusal( { **build_pairs(), name: value } )
            self.assertEqual( refusal.key, name, value )
            self.assertIn( "not a section's name", refusal.reason )

    def test_the_starting_values_pass_and_are_typed( self ):
        """
        Verify default kernel settings parse to expected typed values in an immutable mapping.

        Ensures:
            - Each default setting matches its expected typed value and expanded path.
            - Assigning to the returned mapping raises TypeError.

        Raises:
            - AssertionError when any parsed value or mutability check fails.
        """
        values = read_kernel_settings( build_pairs() )
        self.assertEqual( values[ "kernel stop drain seconds" ], 180 )
        self.assertEqual( values[ "kernel host pressure ratio" ], 0.80 )
        self.assertIs(    values[ "kernel turn end pokes" ], True )
        self.assertEqual( values[ "kernel engine update policy" ], "trust" )
        self.assertEqual( values[ "kernel inbox admitted payload kinds" ], ( "dm_grade", ) )
        self.assertEqual( values[ "kernel fleet worktree root" ], os.path.join( os.path.expanduser( "~" ), ".lupin/kernel/worktrees" ) )
        with self.assertRaises( TypeError ):
            values[ "kernel stop drain seconds" ] = 1

    def test_each_setting_absent_is_refused_by_its_own_name( self ):
        """
        Verify that omitting any setting is refused with that setting's name.

        Ensures:
            - Each omitted setting produces a refusal naming that setting and the missing-key reason.

        Raises:
            - AssertionError when any omitted setting is accepted or reported under a different key or reason.
        """
        for setting in SETTINGS:
            pairs = build_pairs()
            del pairs[ setting.name ]
            error = get_refusal( pairs )
            self.assertEqual( ( error.key, error.reason ), ( setting.name, "missing: the key is required" ) )

    def test_each_setting_blank_is_refused_by_its_own_name( self ):
        """
        Verify a whitespace-only value is refused by name; folders alone may be blank.

        Ensures:
            - Every setting but a list of folders, given a whitespace-only value, produces a refusal naming that setting.
            - Each refusal carries the reason "blank: the key is required".

        Raises:
            - AssertionError when a refusal key or reason does not match the expected values.
        """
        for setting in SETTINGS:
            if setting.kind == "folders":
                self.assertEqual( read_kernel_settings( { **build_pairs(), setting.name: "   " } )[ setting.name ], () )
                continue
            error = get_refusal( { **build_pairs(), setting.name: "   " } )
            self.assertEqual( ( error.key, error.reason ), ( setting.name, "blank: the key is required" ) )

    def test_the_baseline_block_states_no_host_class( self ):
        """
        Verify the baseline block omits the host class key and refuses with that key.

        Ensures:
            - The baseline block does not contain the host class key.
            - Calling get_refusal on a copy of the baseline block returns a refusal for the host class key.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertNotIn( HOST_CLASS, BASELINE )
        self.assertEqual( get_refusal( dict( BASELINE ) ).key, HOST_CLASS )

    def test_the_baseline_block_holds_every_other_setting_and_nothing_else( self ):
        """
        Verify that the baseline block contains every setting except the host class.

        Ensures:
            - The sorted baseline names match all setting names excluding the host class.

        Raises:
            - AssertionError when the baseline block misses a setting or includes an extra one.
        """
        self.assertEqual( sorted( BASELINE ), sorted( s.name for s in SETTINGS if s.name != HOST_CLASS ) )

    def test_the_old_name_of_the_grades_switch_is_no_alias( self ):
        """
        Verify that "kernel inbox dm grades" does not alias "kernel inbox grade dms".

        Ensures:
            - Refusal still reports "kernel inbox grade dms" when only the old key is set.

        Raises:
            - AssertionError when the refusal key is not "kernel inbox grade dms".
        """
        pairs = build_pairs( kernel_inbox_grade_dms=None )
        pairs[ "kernel inbox dm grades" ] = "on"
        self.assertEqual( get_refusal( pairs ).key, "kernel inbox grade dms" )

    def test_the_grant_settings_are_not_read( self ):
        """
        Verify that grant settings are ignored by refusal checks and absent from settings.

        Ensures:
            - Refusal checks return None when grant settings are absent.
            - Refusal checks return None when grant settings hold invalid values.
            - No grant setting name appears in the registered settings.

        Raises:
            - AssertionError when any grant setting causes a refusal or appears in settings.
        """
        self.assertIsNone( get_refusal( build_pairs() ) )                                   # absent
        self.assertIsNone( get_refusal( { **build_pairs(), **{ name: "nonsense" for name in GRANTS } } ) )
        self.assertFalse( set( GRANTS ) & { setting.name for setting in SETTINGS } )

class TestBounds( unittest.TestCase ):

    """
    Verify value bounds, type parsing, and cross-setting relations for kernel settings.

    Covers whole numbers, switches, word choices, pressure ratios, paths, and payload kinds.
    Also verifies error ordering so individual setting failures precede cross-setting relation checks.
    """
    def test_every_whole_number_accepts_its_edges_and_refuses_beyond_them( self ):
        """
        Verify whole-number settings accept their bounds and refuse out-of-range values.

        Skips acceptance checks for settings constrained by cross-setting relations.

        Ensures:
            - every non-relational whole-number setting accepts its lower and upper bounds
            - values one below least or one above most produce the expected refusal

        Raises:
            - AssertionError when a bound is refused or an out-of-range value is not refused
        """
        relations = { "kernel log persona max megabytes", "kernel log segment max megabytes",
                      "kernel interrupt hold seconds", "kernel turn end hold max seconds" }
        for setting in SETTINGS:
            if setting.kind != "whole": continue
            if setting.name not in relations:
                self.assertIsNone( get_refusal( { **build_pairs(), setting.name: str( setting.least ) } ), setting.name )
                if setting.most is not None:
                    self.assertIsNone( get_refusal( { **build_pairs(), setting.name: str( setting.most ) } ), setting.name )
            if setting.least > 0:
                error = get_refusal( { **build_pairs(), setting.name: str( setting.least - 1 ) } )
                self.assertEqual( ( error.key, error.reason ), ( setting.name, f"below {setting.least}: '{setting.least - 1}'" ) )
            if setting.most is not None:
                error = get_refusal( { **build_pairs(), setting.name: str( setting.most + 1 ) } )
                self.assertEqual( ( error.key, error.reason ), ( setting.name, f"above {setting.most}: '{setting.most + 1}'" ) )

    def test_a_whole_number_is_digits_and_nothing_else( self ):
        """
        Verify that whole-number settings reject any input containing non-digit characters.

        Checks decimals, signs, scientific notation, words, and spaces for every whole-number setting.

        Ensures:
            - Each invalid value produces a refusal matching the setting name and expected reason.

        Raises:
            - AssertionError when a refusal key or reason differs from the expected value.
        """
        for setting in SETTINGS:
            if setting.kind != "whole": continue
            for text in ( "1.5", "-1", "+1", "1e3", "ten", "1 0" ):
                error = get_refusal( { **build_pairs(), setting.name: text } )
                self.assertEqual( ( error.key, error.reason ), ( setting.name, f"not a whole number: {text!r}" ) )

    def test_zero_is_legal_where_the_record_gives_it_a_meaning( self ):
        """
        Verify that only the expected whole-number settings allow zero as their minimum.

        Ensures:
            - The sorted names of whole-number settings with a minimum of zero match the expected seven kernel settings.

        Raises:
            - AssertionError when the set of zero-allowing whole-number settings differs from the expected list.
        """
        zero_allowed = sorted( s.name for s in SETTINGS if s.kind == "whole" and s.least == 0 )
        self.assertEqual( zero_allowed, [
            "kernel client retry seconds", "kernel fleet idle hibernate minutes", "kernel gate retry seconds",
            "kernel interrupt hold seconds", "kernel stop drain seconds", "kernel turn end verify after seconds",
            "kernel upgrade respin spacing seconds" ] )

    def test_the_interrupt_wait_keeps_its_ruled_bounds( self ):
        """
        Verify that kernel_interrupt_exit_seconds accepts 5 and 180 and refuses 4 and 181.

        Ensures:
            - Values "5" and "180" produce no refusal from get_refusal.
            - Values "4" and "181" produce a refusal from get_refusal.

        Raises:
            - AssertionError when refusal presence does not match the expected boundary result.
        """
        for text, refused in ( ( "4", True ), ( "5", False ), ( "180", False ), ( "181", True ) ):
            self.assertEqual( get_refusal( build_pairs( kernel_interrupt_exit_seconds=text ) ) is not None, refused, text )

    def test_the_message_limit_stops_at_the_logs_bound_on_one_record( self ):
        """
        Verify that kernel message limit validation accepts up to 1,048,576 bytes.

        Ensures:
            - The message limit ceiling equals 1,048,576 bytes.
            - A limit of 1,048,576 bytes produces no refusal.
            - A limit of 1,048,577 bytes returns a refusal keyed on "kernel message limit bytes".

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertEqual( MESSAGE_LIMIT_CEILING, 1024 * 1024 )
        self.assertIsNone( get_refusal( build_pairs( kernel_message_limit_bytes="1048576" ) ) )
        self.assertEqual( get_refusal( build_pairs( kernel_message_limit_bytes="1048577" ) ).key, "kernel message limit bytes" )

    def test_a_switch_is_true_or_false_in_any_case_and_no_other_word( self ):
        """
        Verify switch settings accept case-insensitive true or false and refuse other words.

        Ensures:
            - Seven switch settings are defined.
            - Each switch parses true and false in any case, ignoring surrounding whitespace.
            - Words such as yes, no, on, off, 1, 0, and ture produce a refusal naming the key and value.

        Raises:
            - AssertionError when a switch count, parsed boolean, or refusal does not match.
        """
        switches = [ setting.name for setting in SETTINGS if setting.kind == "switch" ]
        self.assertEqual( len( switches ), 7 )
        for name in switches:
            for text, expected in ( ( "True", True ), ( "true", True ), ( " TRUE ", True ), ( "False", False ), ( "fAlSe", False ) ):
                self.assertIs( read_kernel_settings( { **build_pairs(), name: text } )[ name ], expected )
            for text in ( "yes", "no", "on", "off", "1", "0", "ture" ):
                error = get_refusal( { **build_pairs(), name: text } )
                self.assertEqual( ( error.key, error.reason ), ( name, f"not one of the following values [true, false]: {text!r}" ) )

    def test_a_word_is_read_in_any_case_and_any_other_word_is_refused( self ):
        """
        Verify word settings accept padded uppercase values and refuse unknown words.

        Checks every word setting with each allowed word in uppercase surrounded by
        spaces, then checks refusal of an unlisted value.

        Ensures:
            - Each allowed word parses to its canonical form despite case and padding.
            - An unlisted word is refused with the setting key and allowed-values reason.

        Raises:
            - AssertionError when any word setting fails to parse or refuse as expected.
        """
        for setting in SETTINGS:
            if setting.kind != "word": continue
            for word in setting.words:
                self.assertEqual( read_kernel_settings( { **build_pairs(), setting.name: f" {word.upper()} " } )[ setting.name ], word )
            error = get_refusal( { **build_pairs(), setting.name: "other" } )
            self.assertEqual( ( error.key, error.reason ), ( setting.name, f"not one of the following values [{', '.join( setting.words )}]: 'other'" ) )

    def test_the_two_pressure_ratios( self ):
        """
        Verify validation of host pressure ratio and rearm settings.

        Ensures:
            - Valid and invalid values for both pressure settings produce expected refusal results.
            - A rearm value at or above the ratio is refused with the expected reason.

        Raises:
            - AssertionError when any pressure ratio or rearm validation check fails.
        """
        self.assertIsNone( get_refusal( build_pairs( kernel_host_pressure_ratio="1" ) ) )
        for text in ( "0", "1.01", "-0.5", "most" ):
            self.assertEqual( get_refusal( build_pairs( kernel_host_pressure_ratio=text ) ).key, "kernel host pressure ratio" )
        for text in ( "0", "1", "0.80", "0.90" ):                      # 1 is outside its own range; 0.80 is the ratio
            self.assertEqual( get_refusal( build_pairs( kernel_host_pressure_rearm=text ) ).key, "kernel host pressure rearm" )
        error = get_refusal( build_pairs( kernel_host_pressure_rearm="0.80" ) )
        self.assertEqual( error.reason, "not below `kernel host pressure ratio`" )
        self.assertIsNone( get_refusal( build_pairs( kernel_host_pressure_rearm="0.79" ) ) )

    def test_the_personas_log_cap_is_at_least_twice_a_segment( self ):
        """
        Verify that the persona log cap must be at least twice the segment size.

        Ensures:
            - Accepts a 128 MB persona log cap when the segment size is 64 MB.
            - Refuses a 127 MB cap with an error referencing twice the segment limit.

        Raises:
            - AssertionError when any validation check fails.
        """
        self.assertIsNone( get_refusal( build_pairs( kernel_log_persona_max_megabytes="128" ) ) )      # the segment is 64
        error = get_refusal( build_pairs( kernel_log_persona_max_megabytes="127" ) )
        self.assertEqual( error.key, "kernel log persona max megabytes" )
        self.assertIn( "twice `kernel log segment max megabytes`", error.reason )

    def test_the_interrupts_hold_is_no_longer_than_the_longest_hold( self ):
        """
        Verify that kernel interrupt hold seconds cannot exceed the maximum hold limit.

        Ensures:
            - Values of 0 and 14400 seconds are accepted without refusal.
            - A value of 14401 seconds is refused with the expected key and reason.

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertIsNone( get_refusal( build_pairs( kernel_interrupt_hold_seconds="0" ) ) )
        self.assertIsNone( get_refusal( build_pairs( kernel_interrupt_hold_seconds="14400" ) ) )       # the longest hold
        error = get_refusal( build_pairs( kernel_interrupt_hold_seconds="14401" ) )
        self.assertEqual( ( error.key, error.reason ), ( "kernel interrupt hold seconds", "above `kernel turn end hold max seconds`" ) )

    def test_the_worktree_root_is_a_full_path_once_the_tilde_is_expanded( self ):
        """
        Verify kernel fleet worktree root requires an absolute path after tilde expansion.

        Ensures:
            - Absolute paths and tilde-prefixed paths for the current user are accepted and expanded.
            - Relative paths, unknown user tildes, and unexpanded environment variables are refused.

        Raises:
            - AssertionError when any accepted or refused path assertion fails.
        """
        name, home = "kernel fleet worktree root", os.path.expanduser( "~" )
        for text, expected in ( ( "/srv/trees", "/srv/trees" ), ( "~", home ), ( "~/trees", os.path.join( home, "trees" ) ), ( "/", "/" ) ):
            self.assertEqual( read_kernel_settings( build_pairs( kernel_fleet_worktree_root=text ) )[ name ], expected )
        for text in ( "trees", "./trees", "../trees", "~no_such_account_here/trees", "$HOME/trees" ):
            error = get_refusal( build_pairs( kernel_fleet_worktree_root=text ) )
            self.assertEqual( ( error.key, error.reason ), ( name, f"not a full path once `~` is expanded: {text!r}" ) )

    def test_the_starting_values_write_every_switch_in_lowercase( self ):
        """
        Verify every switch in the baseline is written in lowercase, "true" for all but the box's.

        Ensures:
            - Six switches map to "true" and `kernel gate box enabled` to "false".

        Raises:
            - AssertionError when a switch differs or the count is not seven.
        """
        switches = [ setting.name for setting in SETTINGS if setting.kind == "switch" ]
        self.assertEqual( len( switches ), 7 )
        self.assertEqual( { name: BASELINE[ name ] for name in switches }, { name: "false" if name == "kernel gate box enabled" else "true" for name in switches } )

    def test_the_three_sentences_are_required_whatever_the_goal_lines_switch_says( self ):
        """
        Verify all three role goal line keys are required and single-line.

        Checks the manager, worker, and default keys even when the goal line switch is False.

        Ensures:
            - Deleting each role goal line key produces a refusal for that key.
            - Supplying a multiline value for each role produces a "more than one line" refusal.

        Raises:
            - AssertionError when a refusal key or reason does not match.
        """
        for role in ( "manager", "worker", "default" ):
            name  = f"kernel turn end goal line {role}"
            pairs = build_pairs( kernel_turn_end_goal_line="False" )
            del pairs[ name ]
            self.assertEqual( get_refusal( pairs ).key, name )
            self.assertEqual( get_refusal( { **build_pairs(), name: "one line\nand another" } ).reason, "more than one line" )

    def test_an_admitted_kind_is_one_the_kernel_knows( self ):
        """
        Verify admitted payload kinds are normalized and restricted to known kernel kinds.

        Ensures:
            - mixed-case known payload kind names are normalized to lowercase
            - unknown payload kind names produce a refusal naming the key and offending value

        Raises:
            - AssertionError when an assertion fails
        """
        self.assertEqual( read_kernel_settings( build_pairs( kernel_inbox_admitted_payload_kinds="DM_Grade" ) )[ "kernel inbox admitted payload kinds" ], ( "dm_grade", ) )
        error = get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds="dm_grade, digest" ) )
        self.assertEqual( ( error.key, error.reason ), ( "kernel inbox admitted payload kinds", "not one of the following values [dm_grade]: 'digest'" ) )

    def test_a_kind_written_twice_or_left_empty_is_refused( self ):
        """
        Verify duplicate and empty admitted payload kinds are refused.

        Checks case-insensitive duplicate detection and leading, trailing, or bare comma entries.

        Ensures:
            - Duplicate payload kinds produce a duplicate-kind refusal reason.
            - Empty payload kind entries produce an empty-kind refusal reason.

        Raises:
            - AssertionError when a refusal reason does not match the expected text.
        """
        for text in ( "dm_grade, dm_grade", "dm_grade,DM_Grade" ):
            self.assertEqual( get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds=text ) ).reason, "a kind written twice: 'dm_grade'" )
        for text in ( "dm_grade,", ",dm_grade", "," ):
            self.assertEqual( get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds=text ) ).reason, f"an empty kind in the list: {text!r}" )

    def test_the_first_bad_setting_in_the_tables_order_is_the_one_named( self ):
        """
        Verify refusal names the first invalid setting in table order.

        Passes two invalid settings and checks that the refusal reports the first one in table order.

        Ensures:
            - The refusal key equals "kernel watch held turn seconds".

        Raises:
            - AssertionError when the refusal names a different key.
        """
        error = get_refusal( build_pairs( kernel_stop_drain_seconds="x", kernel_watch_held_turn_seconds="0" ) )
        self.assertEqual( error.key, "kernel watch held turn seconds" )

    def test_a_relation_is_checked_after_every_single_setting( self ):
        """
        Verify single-setting validation runs before cross-setting relation checks.

        Ensures:
            - `get_refusal` reports the `"kernel message limit bytes"` key when given an invalid message limit alongside a rearm setting.

        Raises:
            - AssertionError when `error.key` does not equal `"kernel message limit bytes"`.
        """
        error = get_refusal( build_pairs( kernel_host_pressure_rearm="0.90", kernel_message_limit_bytes="0" ) )
        self.assertEqual( error.key, "kernel message limit bytes" )

class TestHostClass( unittest.TestCase ):

    """
    Verify host class validation and safeguard requirements in kernel settings.

    Checks that only development, test, and production are accepted case-insensitively without abbreviations. Also verifies that requires_every_safeguard returns True only for production and rejects unknown values.
    """
    def test_three_classes_and_no_abbreviation( self ):
        """
        Verify the three valid host classes and rejection of abbreviations.

        Ensures:
            - The allowed host classes are development, test, and production.
            - Title-cased host class names normalize to lowercase when read.
            - The abbreviation "dev" is refused with the expected key and reason.

        Raises:
            - AssertionError when any host class check or refusal check fails.
        """
        self.assertEqual( HOST_CLASSES, ( "development", "test", "production" ) )
        for word in HOST_CLASSES:
            self.assertEqual( read_kernel_settings( { **BASELINE, HOST_CLASS: word.title() } )[ HOST_CLASS ], word )
        error = get_refusal( { **BASELINE, HOST_CLASS: "dev" } )
        self.assertEqual( ( error.key, error.reason ), ( HOST_CLASS, "not one of the following values [development, test, production]: 'dev'" ) )

    def test_only_a_production_host_requires_every_safeguard( self ):
        """
        Verify requires_every_safeguard returns True only for production and rejects bad values.

        Ensures:
            - requires_every_safeguard returns True for "production" and False for "development" and "test".
            - requires_every_safeguard raises ConfigurationError with the expected reason for "dev".

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertIs( requires_every_safeguard( "production" ), True )
        self.assertIs( requires_every_safeguard( "development" ), False )
        self.assertIs( requires_every_safeguard( "test" ), False )
        with self.assertRaises( ConfigurationError ) as caught:
            requires_every_safeguard( "dev" )
        self.assertEqual( caught.exception.reason, "not one of the following values [development, test, production]: 'dev'" )

class TestPayloadKinds( unittest.TestCase ):

    """
    Verify the refusal text for an unknown payload kind in kernel settings.

    Pins the message byte for byte so the shared word check cannot change it.
    """
    def test_an_unknown_kind_is_refused_with_the_word_check_message( self ):
        """
        Verify the unknown-kind refusal names the setting and shows the stripped, lowercased kind.

        Ensures:
            - a known kind is read as a tuple, whatever its case and spacing.
            - an unknown kind is refused with the exact reason and key.
            - the refused kind is shown stripped and lowercased, not as written.

        Raises:
            - AssertionError when the key or the reason differs by a byte.
        """
        name = "kernel inbox admitted payload kinds"
        self.assertEqual( read_kernel_settings( build_pairs( kernel_inbox_admitted_payload_kinds=" DM_Grade " ) )[ name ], ( "dm_grade", ) )
        error = get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds="dm_grade, Bogus " ) )
        self.assertEqual( error.key, name )
        self.assertEqual( error.reason, "not one of the following values [dm_grade]: 'bogus'" )
        self.assertEqual( str( error ), f"{name}: not one of the following values [dm_grade]: 'bogus'" )

class TestSplainerLines( unittest.TestCase ):

    """
    Tests the splainer lines for kernel settings and their refusal output.

    Verifies that every kernel setting has a line with required phrasing and lowercase boolean switches. Also checks start-time phrasing, cross-referenced setting names, and refusal text formatting.
    """
    def test_every_setting_read_here_has_a_line_that_says_required( self ):
        """
        Verify that every setting is documented as required with no default.

        Ensures:
            - Every setting name matches a documented line with no unexplained or extra entries.
            - Each setting line contains "Required", the shared folders' ruled line apart, and omits "Default".

        Raises:
            - AssertionError when any setting is missing, extra, not marked required, or marked default.
        """
        names = [ setting.name for setting in SETTINGS ]
        self.assertEqual( find_unexplained_settings( LINES, names ), [] )
        self.assertEqual( sorted( LINES ), sorted( names ) )
        for name in names:
            if name != "kernel gate box shared writable folders": self.assertIn( "Required", LINES[ name ], name )      # its ruled line has no such word
            self.assertNotIn( "Default", LINES[ name ], name )

    def test_three_lines_say_checked_and_who_uses_the_value( self ):
        """
        Verify three setting lines note startup checks and all others note startup reads.

        Ensures:
            - The three retry and inbox settings include "Checked at the kernel's start; ".
            - Every other setting line ends with "Read at the kernel's start.", the box's two apart, which are read at each launch.

        Raises:
            - AssertionError when the checked setting names or line endings do not match.
        """
        checked = { name: line for name, line in LINES.items() if "Checked at the kernel's start" in line }
        self.assertEqual( sorted( checked ), [ "kernel client retry seconds", "kernel gate retry seconds", "kernel inbox grade dms" ] )
        for line in checked.values():
            self.assertIn( "Checked at the kernel's start; ", line )
        launch = { "kernel gate box enabled": "Read at each launch.", "kernel gate box shared writable folders": "Read at each launch, with kernel gate box enabled." }
        for name, ending in launch.items():
            self.assertTrue( LINES[ name ].endswith( ending ), name )
        for name, line in LINES.items():
            if name not in checked and name not in launch:
                self.assertTrue( line.endswith( "Read at the kernel's start." ), name )

    def test_no_line_writes_a_switch_with_a_capital( self ):
        """
        Verify no setting line contains capitalized boolean literals.

        Ensures:
            - Each setting line contains neither "True" nor "False".

        Raises:
            - AssertionError when any setting line contains "True" or "False".
        """
        for name, line in LINES.items():
            self.assertNotIn( "True", line, name )
            self.assertNotIn( "False", line, name )

    def test_a_refusal_carries_the_settings_line( self ):
        """
        Verify that refusal text includes the settings line for every missing setting.

        Ensures:
            - Each missing setting produces the expected refusal text and settings line.

        Raises:
            - AssertionError when refusal text does not match the expected format.
        """
        for setting in SETTINGS:
            pairs = build_pairs()
            del pairs[ setting.name ]
            text = build_refusal_text( get_refusal( pairs ), LINES )
            self.assertEqual( text, f"{setting.name}: missing: the key is required\n'Splainer says: [{setting.name}] = {LINES[ setting.name ]}" )

    def test_a_line_names_only_settings_read_here_or_ruled_elsewhere( self ):
        """
        Verify that backtick-quoted kernel settings in every line exist in the known settings.

        Ensures:
            - every backtick-quoted kernel setting name in each line matches a known setting

        Raises:
            - AssertionError when a line references an unknown kernel setting
        """
        known = { setting.name for setting in SETTINGS }
        for name, line in LINES.items():
            for other in re.findall( r"`(kernel [a-z0-9 ]+)`", line ):
                self.assertIn( other, known, f"{name} names {other}" )

if __name__ == "__main__":
    unittest.main()
