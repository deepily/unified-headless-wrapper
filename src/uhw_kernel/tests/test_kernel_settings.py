"""Tests for kernel_settings.py, and for the splainer lines of the fifty-three settings it reads (kernel_settings_lines.ini)."""
import configparser
import os
import re
import unittest

from uhw_kernel.config.configuration_splainer import build_refusal_text, find_unexplained_settings
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.kernel_settings import ( HOST_CLASS, HOST_CLASSES, MESSAGE_LIMIT_CEILING, SETTINGS, read_kernel_settings,
                                                requires_every_safeguard )

HERE = os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), "fixtures" )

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
    """A host block's view: the baseline's values, the host's own class, then the test's changes by name."""
    pairs = { **BASELINE, HOST_CLASS: "test" }
    for name, value in changes.items():
        name = name.replace( "_", " " )
        if value is None: del pairs[ name ]
        else:             pairs[ name ] = value
    return pairs

def get_refusal( pairs ):
    try:
        read_kernel_settings( pairs )
    except ConfigurationError as error:
        return error
    return None

class TestRequired( unittest.TestCase ):

    def test_there_are_fifty_two_settings_each_named_once( self ):
        names = [ setting.name for setting in SETTINGS ]                  # Settings-1: one more, the sign-in section (row 210)
        self.assertEqual( len( names ), 53 )
        self.assertEqual( len( set( names ) ), 53 )

    def test_the_post_timeout_is_a_whole_number_from_1_to_60( self ):
        name = "kernel lupin post timeout seconds"
        self.assertEqual( read_kernel_settings( build_pairs() )[ name ], 10 )
        for value in ( "1", "60" ):
            self.assertEqual( read_kernel_settings( { **build_pairs(), name: value } )[ name ], int( value ) )
        for value, reason in ( ( "0", "below 1: '0'" ), ( "61", "above 60: '61'" ), ( "ten", "not a whole number: 'ten'" ), ( "2.5", "not a whole number: '2.5'" ) ):
            refusal = get_refusal( { **build_pairs(), name: value } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( name, reason ), value )

    def test_the_sign_in_section_is_a_sections_name_and_nothing_else( self ):
        name = "kernel lupin sign in section"
        self.assertEqual( read_kernel_settings( build_pairs() )[ name ], "lupin" )
        self.assertEqual( read_kernel_settings( { **build_pairs(), name: "plan-2" } )[ name ], "plan-2" )
        for value in ( "Lupin", "lupin app", "-lupin", "lupin--x", "lupin-" ):
            refusal = get_refusal( { **build_pairs(), name: value } )
            self.assertEqual( refusal.key, name, value )
            self.assertIn( "not a section's name", refusal.reason )

    def test_the_starting_values_pass_and_are_typed( self ):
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
        for setting in SETTINGS:
            pairs = build_pairs()
            del pairs[ setting.name ]
            error = get_refusal( pairs )
            self.assertEqual( ( error.key, error.reason ), ( setting.name, "missing: the key is required" ) )

    def test_each_setting_blank_is_refused_by_its_own_name( self ):
        for setting in SETTINGS:
            error = get_refusal( { **build_pairs(), setting.name: "   " } )
            self.assertEqual( ( error.key, error.reason ), ( setting.name, "blank: the key is required" ) )

    def test_the_baseline_block_states_no_host_class( self ):
        self.assertNotIn( HOST_CLASS, BASELINE )
        self.assertEqual( get_refusal( dict( BASELINE ) ).key, HOST_CLASS )

    def test_the_baseline_block_holds_every_other_setting_and_nothing_else( self ):
        self.assertEqual( sorted( BASELINE ), sorted( s.name for s in SETTINGS if s.name != HOST_CLASS ) )

    def test_the_old_name_of_the_grades_switch_is_no_alias( self ):
        pairs = build_pairs( kernel_inbox_grade_dms=None )
        pairs[ "kernel inbox dm grades" ] = "on"
        self.assertEqual( get_refusal( pairs ).key, "kernel inbox grade dms" )

    def test_the_grant_settings_are_not_read( self ):
        self.assertIsNone( get_refusal( build_pairs() ) )                                   # absent
        self.assertIsNone( get_refusal( { **build_pairs(), **{ name: "nonsense" for name in GRANTS } } ) )
        self.assertFalse( set( GRANTS ) & { setting.name for setting in SETTINGS } )

class TestBounds( unittest.TestCase ):

    def test_every_whole_number_accepts_its_edges_and_refuses_beyond_them( self ):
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
        for setting in SETTINGS:
            if setting.kind != "whole": continue
            for text in ( "1.5", "-1", "+1", "1e3", "ten", "1 0" ):
                error = get_refusal( { **build_pairs(), setting.name: text } )
                self.assertEqual( ( error.key, error.reason ), ( setting.name, f"not a whole number: {text!r}" ) )

    def test_zero_is_legal_where_the_record_gives_it_a_meaning( self ):
        zero_allowed = sorted( s.name for s in SETTINGS if s.kind == "whole" and s.least == 0 )
        self.assertEqual( zero_allowed, [
            "kernel client retry seconds", "kernel fleet idle hibernate minutes", "kernel gate retry seconds",
            "kernel interrupt hold seconds", "kernel stop drain seconds", "kernel turn end verify after seconds",
            "kernel upgrade respin spacing seconds" ] )

    def test_the_interrupt_wait_keeps_its_ruled_bounds( self ):
        for text, refused in ( ( "4", True ), ( "5", False ), ( "180", False ), ( "181", True ) ):
            self.assertEqual( get_refusal( build_pairs( kernel_interrupt_exit_seconds=text ) ) is not None, refused, text )

    def test_the_message_limit_stops_at_the_logs_bound_on_one_record( self ):
        self.assertEqual( MESSAGE_LIMIT_CEILING, 1024 * 1024 )
        self.assertIsNone( get_refusal( build_pairs( kernel_message_limit_bytes="1048576" ) ) )
        self.assertEqual( get_refusal( build_pairs( kernel_message_limit_bytes="1048577" ) ).key, "kernel message limit bytes" )

    def test_a_switch_is_true_or_false_in_any_case_and_no_other_word( self ):
        switches = [ setting.name for setting in SETTINGS if setting.kind == "switch" ]
        self.assertEqual( len( switches ), 6 )
        for name in switches:
            for text, expected in ( ( "True", True ), ( "true", True ), ( " TRUE ", True ), ( "False", False ), ( "fAlSe", False ) ):
                self.assertIs( read_kernel_settings( { **build_pairs(), name: text } )[ name ], expected )
            for text in ( "yes", "no", "on", "off", "1", "0", "ture" ):
                error = get_refusal( { **build_pairs(), name: text } )
                self.assertEqual( ( error.key, error.reason ), ( name, f"not one of the following values [true, false]: {text!r}" ) )

    def test_a_word_is_read_in_any_case_and_any_other_word_is_refused( self ):
        for setting in SETTINGS:
            if setting.kind != "word": continue
            for word in setting.words:
                self.assertEqual( read_kernel_settings( { **build_pairs(), setting.name: f" {word.upper()} " } )[ setting.name ], word )
            error = get_refusal( { **build_pairs(), setting.name: "other" } )
            self.assertEqual( ( error.key, error.reason ), ( setting.name, f"not one of the following values [{', '.join( setting.words )}]: 'other'" ) )

    def test_the_two_pressure_ratios( self ):
        self.assertIsNone( get_refusal( build_pairs( kernel_host_pressure_ratio="1" ) ) )
        for text in ( "0", "1.01", "-0.5", "most" ):
            self.assertEqual( get_refusal( build_pairs( kernel_host_pressure_ratio=text ) ).key, "kernel host pressure ratio" )
        for text in ( "0", "1", "0.80", "0.90" ):                      # 1 is outside its own range; 0.80 is the ratio
            self.assertEqual( get_refusal( build_pairs( kernel_host_pressure_rearm=text ) ).key, "kernel host pressure rearm" )
        error = get_refusal( build_pairs( kernel_host_pressure_rearm="0.80" ) )
        self.assertEqual( error.reason, "not below `kernel host pressure ratio`" )
        self.assertIsNone( get_refusal( build_pairs( kernel_host_pressure_rearm="0.79" ) ) )

    def test_the_personas_log_cap_is_at_least_twice_a_segment( self ):
        self.assertIsNone( get_refusal( build_pairs( kernel_log_persona_max_megabytes="128" ) ) )      # the segment is 64
        error = get_refusal( build_pairs( kernel_log_persona_max_megabytes="127" ) )
        self.assertEqual( error.key, "kernel log persona max megabytes" )
        self.assertIn( "twice `kernel log segment max megabytes`", error.reason )

    def test_the_interrupts_hold_is_no_longer_than_the_longest_hold( self ):
        self.assertIsNone( get_refusal( build_pairs( kernel_interrupt_hold_seconds="0" ) ) )
        self.assertIsNone( get_refusal( build_pairs( kernel_interrupt_hold_seconds="14400" ) ) )       # the longest hold
        error = get_refusal( build_pairs( kernel_interrupt_hold_seconds="14401" ) )
        self.assertEqual( ( error.key, error.reason ), ( "kernel interrupt hold seconds", "above `kernel turn end hold max seconds`" ) )

    def test_the_worktree_root_is_a_full_path_once_the_tilde_is_expanded( self ):
        name, home = "kernel fleet worktree root", os.path.expanduser( "~" )
        for text, expected in ( ( "/srv/trees", "/srv/trees" ), ( "~", home ), ( "~/trees", os.path.join( home, "trees" ) ), ( "/", "/" ) ):
            self.assertEqual( read_kernel_settings( build_pairs( kernel_fleet_worktree_root=text ) )[ name ], expected )
        for text in ( "trees", "./trees", "../trees", "~no_such_account_here/trees", "$HOME/trees" ):
            error = get_refusal( build_pairs( kernel_fleet_worktree_root=text ) )
            self.assertEqual( ( error.key, error.reason ), ( name, f"not a full path once `~` is expanded: {text!r}" ) )

    def test_the_starting_values_write_every_switch_in_lowercase( self ):
        switches = [ setting.name for setting in SETTINGS if setting.kind == "switch" ]
        self.assertEqual( [ BASELINE[ name ] for name in switches ], [ "true" ] * 6 )

    def test_the_three_sentences_are_required_whatever_the_goal_lines_switch_says( self ):
        for role in ( "manager", "worker", "default" ):
            name  = f"kernel turn end goal line {role}"
            pairs = build_pairs( kernel_turn_end_goal_line="False" )
            del pairs[ name ]
            self.assertEqual( get_refusal( pairs ).key, name )
            self.assertEqual( get_refusal( { **build_pairs(), name: "one line\nand another" } ).reason, "more than one line" )

    def test_an_admitted_kind_is_one_the_kernel_knows( self ):
        self.assertEqual( read_kernel_settings( build_pairs( kernel_inbox_admitted_payload_kinds="DM_Grade" ) )[ "kernel inbox admitted payload kinds" ], ( "dm_grade", ) )
        error = get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds="dm_grade, digest" ) )
        self.assertEqual( ( error.key, error.reason ), ( "kernel inbox admitted payload kinds", "not one of the following values [dm_grade]: 'digest'" ) )

    def test_a_kind_written_twice_or_left_empty_is_refused( self ):
        for text in ( "dm_grade, dm_grade", "dm_grade,DM_Grade" ):
            self.assertEqual( get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds=text ) ).reason, "a kind written twice: 'dm_grade'" )
        for text in ( "dm_grade,", ",dm_grade", "," ):
            self.assertEqual( get_refusal( build_pairs( kernel_inbox_admitted_payload_kinds=text ) ).reason, f"an empty kind in the list: {text!r}" )

    def test_the_first_bad_setting_in_the_tables_order_is_the_one_named( self ):
        error = get_refusal( build_pairs( kernel_stop_drain_seconds="x", kernel_watch_held_turn_seconds="0" ) )
        self.assertEqual( error.key, "kernel watch held turn seconds" )

    def test_a_relation_is_checked_after_every_single_setting( self ):
        error = get_refusal( build_pairs( kernel_host_pressure_rearm="0.90", kernel_message_limit_bytes="0" ) )
        self.assertEqual( error.key, "kernel message limit bytes" )

class TestHostClass( unittest.TestCase ):

    def test_three_classes_and_no_abbreviation( self ):
        self.assertEqual( HOST_CLASSES, ( "development", "test", "production" ) )
        for word in HOST_CLASSES:
            self.assertEqual( read_kernel_settings( { **BASELINE, HOST_CLASS: word.title() } )[ HOST_CLASS ], word )
        error = get_refusal( { **BASELINE, HOST_CLASS: "dev" } )
        self.assertEqual( ( error.key, error.reason ), ( HOST_CLASS, "not one of the following values [development, test, production]: 'dev'" ) )

    def test_only_a_production_host_requires_every_safeguard( self ):
        self.assertIs( requires_every_safeguard( "production" ), True )
        self.assertIs( requires_every_safeguard( "development" ), False )
        self.assertIs( requires_every_safeguard( "test" ), False )
        with self.assertRaises( ConfigurationError ) as caught:
            requires_every_safeguard( "dev" )
        self.assertEqual( caught.exception.reason, "not one of the following values [development, test, production]: 'dev'" )

class TestSplainerLines( unittest.TestCase ):

    def test_every_setting_read_here_has_a_line_that_says_required( self ):
        names = [ setting.name for setting in SETTINGS ]
        self.assertEqual( find_unexplained_settings( LINES, names ), [] )
        self.assertEqual( sorted( LINES ), sorted( names ) )
        for name in names:
            self.assertIn( "Required", LINES[ name ], name )
            self.assertNotIn( "Default", LINES[ name ], name )

    def test_three_lines_say_checked_and_who_uses_the_value( self ):
        checked = { name: line for name, line in LINES.items() if "Checked at the kernel's start" in line }
        self.assertEqual( sorted( checked ), [ "kernel client retry seconds", "kernel gate retry seconds", "kernel inbox grade dms" ] )
        for line in checked.values():
            self.assertIn( "Checked at the kernel's start; ", line )
        for name, line in LINES.items():
            if name not in checked:
                self.assertTrue( line.endswith( "Read at the kernel's start." ), name )

    def test_no_line_writes_a_switch_with_a_capital( self ):
        for name, line in LINES.items():
            self.assertNotIn( "True", line, name )
            self.assertNotIn( "False", line, name )

    def test_a_refusal_carries_the_settings_line( self ):
        for setting in SETTINGS:
            pairs = build_pairs()
            del pairs[ setting.name ]
            text = build_refusal_text( get_refusal( pairs ), LINES )
            self.assertEqual( text, f"{setting.name}: missing: the key is required\n'Splainer says: [{setting.name}] = {LINES[ setting.name ]}" )

    def test_a_line_names_only_settings_read_here_or_ruled_elsewhere( self ):
        known = { setting.name for setting in SETTINGS }
        for name, line in LINES.items():
            for other in re.findall( r"`(kernel [a-z0-9 ]+)`", line ):
                self.assertIn( other, known, f"{name} names {other}" )

if __name__ == "__main__":
    unittest.main()
