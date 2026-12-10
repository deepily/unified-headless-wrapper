#!/usr/bin/env python3
"""Tests of the kernel settings check: a help line worded otherwise is no fault and a missing one is (row 315); the
check suspended and enforced (row 326). Zero tokens.

    python3 src/captures/test_t15_kernel_settings_for_lupin_files.py
"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import t15_kernel_settings_for_lupin_files as check

SETTINGS = [ "kernel gate retry seconds", "kernel stop grace seconds" ]
LINES    = { "kernel gate retry seconds" : [ ( "2026-12-09", 1, "[default]", "How long the hook keeps trying. Required.", "spec:1" ) ],
             "kernel stop grace seconds" : [ ( "2026-12-09", 2, "[default]", "How long a stop waits. Required.", "spec:2" ) ] }
SETTINGS_TEXT = """[Lupin: Baseline]
kernel gate retry seconds = 30
kernel stop grace seconds = 10

[Lupin: Testing]
inherits = Lupin: Baseline
kernel host class = test
"""


class TheSplainerLines( unittest.TestCase ):

    def find( self, splainer_lines ):
        lupin = pathlib.Path( tempfile.mkdtemp() )
        ( lupin / "src/conf" ).mkdir( parents=True )
        ( lupin / check.SETTINGS_FILE ).write_text( SETTINGS_TEXT, encoding="utf-8" )
        ( lupin / check.SPLAINER_FILE ).write_text( "[default]\n" + "".join( f"{name} = {text}\n" for name, text in splainer_lines.items() ), encoding="utf-8" )
        faults, notes = check.find_faults( lupin, check.TEST_VM_BLOCK, SETTINGS, LINES )
        return [ fault for fault in faults if "splainer" in fault ], notes

    def test_a_line_worded_as_the_record_has_it_is_no_fault( self ):
        faults, notes = self.find( { "kernel gate retry seconds": "How long the hook keeps trying. Required.", "kernel stop grace seconds": "How long a stop waits. Required." } )
        self.assertEqual( faults, [] )
        self.assertTrue( any( "0 worded otherwise" in note for note in notes ), notes )

    def test_a_line_worded_otherwise_is_no_fault_and_is_named_in_a_note( self ):
        faults, notes = self.find( { "kernel gate retry seconds": "Rick's own sentence about the hook.", "kernel stop grace seconds": "How long a stop waits. Required." } )
        self.assertEqual( faults, [] )
        self.assertTrue( any( "1 worded otherwise" in note for note in notes ), notes )
        self.assertIn( "worded otherwise in lupin's splainer: kernel gate retry seconds", notes )

    def test_a_missing_line_stays_a_fault( self ):
        faults, _ = self.find( { "kernel stop grace seconds": "How long a stop waits. Required." } )
        self.assertEqual( faults, [ "no splainer line: kernel gate retry seconds" ] )

    def test_a_kernel_name_the_record_does_not_name_stays_a_fault( self ):
        faults, _ = self.find( { "kernel gate retry seconds": "x", "kernel stop grace seconds": "y", "kernel made up name": "z" } )
        self.assertEqual( faults, [ "the splainer holds a `kernel` name the record does not name: kernel made up name" ] )

    def test_the_two_spellings_of_one_line_that_differ_in_spaces_alone_are_not_counted( self ):
        self.assertEqual( check.find_reworded_lines( { "kernel gate retry seconds": "How  long the hook keeps trying.   Required." }, SETTINGS, LINES ), [] )


class TheSettingForAnUnreachableKernel( unittest.TestCase ):

    def test_the_settings_module_the_check_runs_holds_it_with_its_two_words( self ):
        module, _ = check.load_settings_module()
        found = [ setting for setting in module.SETTINGS if setting.name == "kernel gate unreachable decision" ]
        self.assertEqual( [ ( setting.kind, setting.words ) for setting in found ], [ ( "word", ( "deny", "allow" ) ) ] )

    def find_pair_faults( self, production_value, development_value ):
        lupin = pathlib.Path( tempfile.mkdtemp() )
        ( lupin / "src/conf" ).mkdir( parents=True )
        ( lupin / check.SETTINGS_FILE ).write_text( SETTINGS_TEXT + f"""
[Lupin: Production]
inherits = Lupin: Baseline
kernel host class = production
kernel gate unreachable decision = {production_value}

[Lupin: Development]
inherits = Lupin: Baseline
kernel host class = development
kernel gate unreachable decision = {development_value}
""", encoding="utf-8" )
        ( lupin / check.SPLAINER_FILE ).write_text( "[default]\n", encoding="utf-8" )
        faults, _ = check.find_faults( lupin, check.TEST_VM_BLOCK, SETTINGS, LINES )
        return [ fault for fault in faults if "requires every safeguard" in fault ]

    def test_a_production_block_set_to_allow_is_a_fault_and_a_development_block_is_not( self ):
        self.assertEqual( len( self.find_pair_faults( "allow", "allow" ) ), 1 )
        self.assertIn( "[Lupin: Production]", self.find_pair_faults( "allow", "deny" )[ 0 ] )
        self.assertEqual( self.find_pair_faults( "deny", "allow" ), [] )


class TheSuspendedCheck( unittest.TestCase ):

    FAULTS, NOTES = [ "no splainer line: kernel gate retry seconds", "missing or blank under [Lupin: Testing]: kernel gate retry seconds" ], [ "a note" ]

    def test_the_switch_is_off( self ):
        self.assertIs( check.ENFORCED, False )

    def test_suspended_it_prints_every_finding_marked_and_a_last_line_the_deploy_reads_as_a_pass( self ):
        lines = check.build_check_lines( self.FAULTS, self.NOTES, "/lupin", "Lupin: Testing", False )
        self.assertEqual( lines[ :2 ], [ "suspended: " + fault for fault in self.FAULTS ] )
        self.assertFalse( any( line.startswith( "fault" ) for line in lines ) )
        self.assertIn( "2 would be faults", lines[ -2 ] )
        self.assertRegex( lines[ -1 ], r"^0 faults in /lupin under \[Lupin: Testing\]" )          # the form lupin's `pfv_kernel_check_verdict` reads

    def test_enforced_it_prints_faults_and_their_count( self ):
        lines = check.build_check_lines( self.FAULTS, self.NOTES, "/lupin", "Lupin: Testing", True )
        self.assertEqual( lines[ :2 ], [ "fault: " + fault for fault in self.FAULTS ] )
        self.assertEqual( lines[ -1 ], "2 faults in /lupin under [Lupin: Testing]" )

    def test_with_nothing_found_both_end_in_a_count_of_zero( self ):
        for enforced in ( True, False ): self.assertTrue( check.build_check_lines( [], [], "/lupin", "b", enforced )[ -1 ].startswith( "0 faults in /lupin under [b]" ) )


if __name__ == "__main__":
    unittest.main()
