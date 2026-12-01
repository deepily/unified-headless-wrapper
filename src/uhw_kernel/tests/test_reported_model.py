import unittest

from uhw_kernel.context_window_lookup import ContextWindow, build_table, find_context_window, should_narrate_unknown_window
from uhw_kernel.reported_model import LEVELS, MODEL_CHANGED, MODEL_REPORTED, REPORT_SOURCES, SOURCES, begin_launch, is_placeholder_name, is_report, read_report


def read_every_record( names ):
    reading, records = begin_launch(), []
    for name in names:
        reading, record = read_report( reading, name )
        if record is not None:
            records.append( record )
    return reading, records


def read_reports( names ):
    """Ensures: ( reading, the records of a changed model ), as the row 153 tests read them."""
    reading, records = read_every_record( names )
    return reading, [ record for record in records if record[ 0 ] == MODEL_CHANGED ]


def read_launch( engine, frames ):
    """Requires: frames is a list of ( source, model name ) in the order the engine wrote them.
    Ensures: only the engine's reports reach the reader."""
    return read_every_record( [ name for source, name in frames if is_report( engine, source ) ] )


class ReportedModelTest( unittest.TestCase ):

    def setUp( self ):
        self.table = build_table()

    def test_nothing_is_held_before_the_first_report( self ):
        reading = begin_launch()
        self.assertIsNone( reading.model )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", reading.model ) )

    def test_the_first_report_is_held_normalized( self ):
        reading, records = read_reports( [ "FABLE-5.1-HIGH" ] )
        self.assertEqual( reading.model, "fable-5.1-high" )
        self.assertEqual( records, [] )

    def test_a_report_carrying_no_name_changes_nothing( self ):
        reading, records = read_reports( [ None, "", "   ", "opus-5.5-high", None ] )
        self.assertEqual( reading.model, "opus-5.5-high" )
        self.assertEqual( records, [] )

    def test_the_same_name_again_writes_nothing( self ):
        reading, records = read_reports( [ "fable-5.1-high" ] * 116 + [ "Fable-5.1-High" ] )
        self.assertEqual( ( reading.model, records ), ( "fable-5.1-high", [] ) )

    def test_a_later_name_does_not_change_the_row_read_and_is_recorded_once( self ):
        # as Claude Code's transcripts on the test VM show after `/model` typed at the terminal
        reading, records = read_reports( [ "claude-fable-5-1", "claude-fable-5-1", "claude-fable-5-2", "claude-fable-5-2" ] )
        self.assertEqual( reading.model, "claude-fable-5-1" )
        self.assertEqual( records, [ ( MODEL_CHANGED, { "from": "claude-fable-5-1", "to": "claude-fable-5-2" } ) ] )
        self.assertEqual( find_context_window( self.table, "claude", reading.model ), ContextWindow( 1000000, 987000 ) )

    def test_an_unlisted_later_name_narrates_nothing( self ):
        reading, records = read_reports( [ "fable-5.1-high", "fable-5.2-medium" ] )
        self.assertEqual( len( records ), 1 )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", reading.model ) )

    def test_an_unlisted_first_name_stays_unknown_when_a_listed_one_follows( self ):
        reading, records = read_reports( [ "auto", "fable-5.1-high" ] )
        self.assertEqual( reading.model, "auto" )
        self.assertIsNone( find_context_window( self.table, "agy", reading.model ) )
        self.assertEqual( records, [ ( MODEL_CHANGED, { "from": "auto", "to": "fable-5.1-high" } ) ] )

    def test_each_other_name_is_recorded_once_and_a_return_to_the_first_is_not( self ):
        reading, records = read_reports( [ "a", "b", "a", "b", "c", "b", "c", "a" ] )
        self.assertEqual( reading.model, "a" )
        self.assertEqual( [ data[ "to" ] for _, data in records ], [ "b", "c" ] )

    def test_a_name_in_angle_brackets_is_no_model( self ):
        self.assertTrue( is_placeholder_name( "<synthetic>" ) )
        self.assertFalse( is_placeholder_name( "claude-opus-5-5[1m]" ) )
        self.assertFalse( is_placeholder_name( "<" ) )
        # the three shapes Claude Code wrote on the test VM
        for names, held, written in (
            ( [ "claude-fable-5-2", "<synthetic>", "claude-opus-5-5" ], "claude-fable-5-2", 1 ),
            ( [ "claude-fable-5-1", "claude-fable-5-2", "<synthetic>" ], "claude-fable-5-1", 1 ),
            ( [ "claude-fable-5-1", "<synthetic>" ],                     "claude-fable-5-1", 0 ),
        ):
            reading, records = read_reports( names )
            self.assertEqual( ( reading.model, len( records ) ), ( held, written ) )

    def test_a_placeholder_first_is_not_held( self ):
        reading, records = read_reports( [ "<synthetic>", "claude-opus-5-5" ] )
        self.assertEqual( ( reading.model, records ), ( "claude-opus-5-5", [] ) )

    def test_a_respawn_reads_the_name_again( self ):
        first, _  = read_reports( [ "fable-5.1-high", "opus-5.5-high" ] )
        second, records = read_reports( [ "opus-5.5-high" ] )
        self.assertEqual( ( first.model, second.model, records ), ( "fable-5.1-high", "opus-5.5-high", [] ) )

    # row 155

    def test_the_first_report_is_recorded_once_for_each_launch( self ):
        reading, records = read_every_record( [ None, "<synthetic>", "Fable-5.1-High", "fable-5.1-high", "fable-5.1-high" ] )
        self.assertEqual( records, [ ( MODEL_REPORTED, { "model": "fable-5.1-high" } ) ] )
        again, records = read_every_record( [ "fable-5.1-high" ] )
        self.assertEqual( records, [ ( MODEL_REPORTED, { "model": "fable-5.1-high" } ) ] )

    def test_a_changed_model_is_a_notice_and_a_first_report_is_info( self ):
        self.assertEqual( LEVELS, { MODEL_REPORTED: "info", MODEL_CHANGED: "notice" } )

    def test_an_opening_frame_is_never_a_report( self ):
        for engine in ( "agy", "jetski", "claude" ):
            self.assertFalse( is_report( engine, "opening_frame" ) )
        self.assertTrue( is_report( "agy", "hook_payload" ) and is_report( "jetski", "hook_payload" ) and is_report( "claude", "reply" ) )
        self.assertFalse( is_report( "claude", "hook_payload" ) or is_report( "agy", "reply" ) )

    def test_a_launch_under_a_display_name_holds_the_listed_name( self ):
        # AGY 1.5.20 on the test VM, 2026-11-29: the opening frame echoes the launch's spelling, the hook payload does not
        frames = [ ( "opening_frame", "Claude Fable 5.1 (High)" ), ( "hook_payload", "fable-5.1-high" ), ( "hook_payload", "fable-5.1-high" ) ]
        reading, records = read_launch( "agy", frames[ :1 ] )
        self.assertIsNone( reading.model )
        self.assertEqual( records, [] )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", reading.model ) )
        reading, records = read_launch( "agy", frames )
        self.assertEqual( reading.model, "fable-5.1-high" )
        self.assertEqual( records, [ ( MODEL_REPORTED, { "model": "fable-5.1-high" } ) ] )
        self.assertEqual( find_context_window( self.table, "agy", reading.model ), ContextWindow( 1000000, 256000 ) )

    def test_the_opening_frame_passed_as_a_report_is_the_mistake_ruled_out( self ):
        reading, records = read_every_record( [ "Claude Fable 5.1 (High)", "fable-5.1-high" ] )
        self.assertEqual( reading.model, "claude-fable-5.1-(high)" )
        self.assertTrue( should_narrate_unknown_window( self.table, "agy", reading.model ) )
        self.assertEqual( records[ -1 ], ( MODEL_CHANGED, { "from": "claude-fable-5.1-(high)", "to": "fable-5.1-high" } ) )

    def test_every_engine_reports_in_one_source_the_reader_knows_and_never_in_the_opening_frame( self ):
        self.assertEqual( SOURCES, ( "opening_frame", "hook_payload", "reply" ) )
        self.assertEqual( sorted( REPORT_SOURCES ), [ "agy", "claude", "jetski" ] )
        for engine, source in REPORT_SOURCES.items():
            self.assertIn( source, SOURCES )
            self.assertNotEqual( source, "opening_frame" )
            self.assertEqual( [ word for word in SOURCES if is_report( engine, word ) ], [ source ] )

    def test_a_source_the_reader_does_not_know_is_refused_by_name( self ):
        for source in ( "hook-payload", "hookpayload", "replies", "init", "", None ):
            with self.assertRaises( ValueError ) as refusal:
                is_report( "agy", source )
            self.assertEqual( str( refusal.exception ), f"unknown source {source!r}: is_report knows opening_frame, hook_payload, reply" )

    def test_an_engine_the_reader_does_not_know_is_refused_by_name_before_its_source_is_read( self ):
        for engine in ( "AGY", "antigravity", "fake", "", None ):
            for source in ( "hook_payload", "banana", None ):
                with self.assertRaises( ValueError ) as refusal:
                    is_report( engine, source )
                self.assertEqual( str( refusal.exception ), f"unknown engine {engine!r}: is_report knows agy, claude, jetski" )


if __name__ == "__main__":
    unittest.main()
