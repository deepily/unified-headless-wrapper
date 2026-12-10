"""
Unit tests for model report tracking and source filtering.

Verifies normalization, placeholder handling, and event recording for each launch. Also checks per-engine report source rules and context window lookup integration.
"""
import unittest

from uhw_kernel.config.configuration_tables import get_context_window
from uhw_kernel.context_window_lookup import ContextWindow, build_table, should_narrate_unknown_window
from uhw_kernel.reported_model import LEVELS, MODEL_CHANGED, MODEL_REPORTED, REPORT_SOURCES, SOURCES, begin_launch, is_placeholder_name, is_report, read_report


def read_every_record( names ):
    """
    Read reports for each name and collect the non-None records.

    Requires:
        - names is an iterable of report names.

    Ensures:
        - Returns a tuple of the final launch reading and a list of non-None records.
        - Records appear in the order their names were read.

    Raises:
        - nothing
    """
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
    """
    Read every record reported by the engine from the launch frames.

    Requires:
        - `frames` is a list of `(source, model name)` pairs in the order the engine wrote them.

    Ensures:
        - Only the engine's reports reach the reader.

    Raises:
        - nothing
    """
    return read_every_record( [ name for source, name in frames if is_report( engine, source ) ] )


class ReportedModelTest( unittest.TestCase ):

    """
    Verify model-name tracking, change recording, and report-source validation.

    Tests cover first-report normalization, placeholder filtering, and per-launch model retention. They also check change-event deduplication, log levels, and unknown engine or source rejection.
    """
    def setUp( self ):
        """
        Build a fresh model table before each test method runs.

        Ensures:
            - `self.table` holds the table returned by `build_table()`.

        Raises:
            - nothing
        """
        self.table = build_table()

    def test_nothing_is_held_before_the_first_report( self ):
        """
        Verify that a fresh launch holds no model and suppresses unknown-window narration.

        Ensures:
            - `begin_launch()` returns a reading whose `model` is `None`.
            - `should_narrate_unknown_window()` returns `False` for `"agy"` with no model.

        Raises:
            - nothing
        """
        reading = begin_launch()
        self.assertIsNone( reading.model )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", reading.model ) )

    def test_the_first_report_is_held_normalized( self ):
        """
        Verify that the first report is lowercased and produces no records.

        Ensures:
            - reading.model equals the lowercased input model name.
            - records is an empty list.

        Raises:
            - AssertionError when the model name is not normalized or records is non-empty.
        """
        reading, records = read_reports( [ "FABLE-5.1-HIGH" ] )
        self.assertEqual( reading.model, "fable-5.1-high" )
        self.assertEqual( records, [] )

    def test_a_report_carrying_no_name_changes_nothing( self ):
        """
        Verify that missing or blank reports leave the model unchanged and emit no records.

        Ensures:
            - reading.model matches the single non-blank reported model name.
            - records is empty.

        Raises:
            - AssertionError when an assertion fails.
        """
        reading, records = read_reports( [ None, "", "   ", "opus-5.5-high", None ] )
        self.assertEqual( reading.model, "opus-5.5-high" )
        self.assertEqual( records, [] )

    def test_the_same_name_again_writes_nothing( self ):
        """
        Verify that repeating a model name with different casing produces no records.

        Ensures:
            - The reading keeps the initial model name and emits no records.

        Raises:
            - nothing
        """
        reading, records = read_reports( [ "fable-5.1-high" ] * 116 + [ "Fable-5.1-High" ] )
        self.assertEqual( ( reading.model, records ), ( "fable-5.1-high", [] ) )

    def test_a_later_name_does_not_change_the_row_read_and_is_recorded_once( self ):
        """
        Verify a later model name keeps the initial reading and records one change.

        Simulates a session whose reported model switches mid-stream and checks that the context window lookup still uses the first model.

        Ensures:
            - The reading keeps the initial model name and its context window.
            - The model change event is recorded once with the old and new names.

        Raises:
            - AssertionError when any assertion fails.
        """
        # as Claude Code's transcripts on the test VM show after `/model` typed at the terminal
        reading, records = read_reports( [ "claude-fable-5-1", "claude-fable-5-1", "claude-fable-5-2", "claude-fable-5-2" ] )
        self.assertEqual( reading.model, "claude-fable-5-1" )
        self.assertEqual( records, [ ( MODEL_CHANGED, { "from": "claude-fable-5-1", "to": "claude-fable-5-2" } ) ] )
        self.assertEqual( get_context_window( self.table, "claude", reading.model ), ContextWindow( 1000000, 987000 ) )

    def test_an_unlisted_later_name_narrates_nothing( self ):
        """
        Verify that an unlisted later model name does not trigger unknown-window narration.

        Ensures:
            - read_reports returns one record for the two reported names.
            - should_narrate_unknown_window returns False for the resulting model name.

        Raises:
            - AssertionError when an assertion fails.
        """
        reading, records = read_reports( [ "fable-5.1-high", "fable-5.2-medium" ] )
        self.assertEqual( len( records ), 1 )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", reading.model ) )

    def test_an_unlisted_first_name_stays_unknown_when_a_listed_one_follows( self ):
        """
        Verify an unlisted first model stays unknown when a listed model follows.

        Ensures:
            - reading.model remains "auto" and has no context window in self.table.
            - records contains a single model-change event from "auto" to "fable-5.1-high".

        Raises:
            - nothing
        """
        reading, records = read_reports( [ "auto", "fable-5.1-high" ] )
        self.assertEqual( reading.model, "auto" )
        self.assertIsNone( get_context_window( self.table, "agy", reading.model ) )
        self.assertEqual( records, [ ( MODEL_CHANGED, { "from": "auto", "to": "fable-5.1-high" } ) ] )

    def test_each_other_name_is_recorded_once_and_a_return_to_the_first_is_not( self ):
        """
        Verify each alternate model name is recorded once and returns to the first are ignored.

        Ensures:
            - The reading keeps the first reported model name as its model.
            - Each other distinct model name appears once in the recorded transitions.
            - Returning to the first model name produces no transition record.

        Raises:
            - AssertionError when the reported model or recorded transition targets differ from expectations.
        """
        reading, records = read_reports( [ "a", "b", "a", "b", "c", "b", "c", "a" ] )
        self.assertEqual( reading.model, "a" )
        self.assertEqual( [ data[ "to" ] for _, data in records ], [ "b", "c" ] )

    def test_a_name_in_angle_brackets_is_no_model( self ):
        """
        Verify angle-bracketed names are treated as placeholders and ignored as models.

        Ensures:
            - `is_placeholder_name` accepts `<synthetic>` and rejects normal names and lone `<`.
            - `read_reports` ignores `<synthetic>` when tracking the held model and record count.

        Raises:
            - AssertionError when placeholder detection or report reading diverges from expected values.
        """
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
        """
        Verify a leading placeholder model is replaced by a subsequent real model.

        Ensures:
            - read_reports sets reading.model to the real model and emits no records.

        Raises:
            - nothing
        """
        reading, records = read_reports( [ "<synthetic>", "claude-opus-5-5" ] )
        self.assertEqual( ( reading.model, records ), ( "claude-opus-5-5", [] ) )

    def test_a_respawn_reads_the_name_again( self ):
        """
        Verify that a fresh report read picks up the new model name.

        Ensures:
            - First read returns the initial model name.
            - Second read returns the updated model name with no records.

        Raises:
            - AssertionError when the returned model names or records do not match expected values.
        """
        first, _  = read_reports( [ "fable-5.1-high", "opus-5.5-high" ] )
        second, records = read_reports( [ "opus-5.5-high" ] )
        self.assertEqual( ( first.model, second.model, records ), ( "fable-5.1-high", "opus-5.5-high", [] ) )

    # row 155

    def test_the_first_report_is_recorded_once_for_each_launch( self ):
        """
        Verify that the first valid model report is recorded once per launch.

        Ensures:
            - Non-model entries and duplicate reports within one launch are ignored.
            - The recorded model name is lowercased.
            - A subsequent launch records its first valid model report independently.

        Raises:
            - AssertionError when the recorded events do not match the expected model report.
        """
        reading, records = read_every_record( [ None, "<synthetic>", "Fable-5.1-High", "fable-5.1-high", "fable-5.1-high" ] )
        self.assertEqual( records, [ ( MODEL_REPORTED, { "model": "fable-5.1-high" } ) ] )
        again, records = read_every_record( [ "fable-5.1-high" ] )
        self.assertEqual( records, [ ( MODEL_REPORTED, { "model": "fable-5.1-high" } ) ] )

    def test_a_changed_model_is_a_notice_and_a_first_report_is_info( self ):
        """
        Verify the log levels assigned to reported and changed models.

        Ensures:
            - The level mapping assigns info to a reported model and notice to a changed model.

        Raises:
            - AssertionError when the level mapping does not match the expected values.
        """
        self.assertEqual( LEVELS, { MODEL_REPORTED: "info", MODEL_CHANGED: "notice" } )

    def test_an_opening_frame_is_never_a_report( self ):
        """
        Verify that opening frames are never classified as reports across engines.

        Checks opening_frame, hook_payload, and reply classifications for agy, jetski, and claude.

        Ensures:
            - is_report returns False for opening_frame on agy, jetski, and claude
            - is_report returns True for hook_payload on agy and jetski, and for reply on claude
            - is_report returns False for hook_payload on claude and reply on agy

        Raises:
            - AssertionError when any classification check fails
        """
        for engine in ( "agy", "jetski", "claude" ):
            self.assertFalse( is_report( engine, "opening_frame" ) )
        self.assertTrue( is_report( "agy", "hook_payload" ) and is_report( "jetski", "hook_payload" ) and is_report( "claude", "reply" ) )
        self.assertFalse( is_report( "claude", "hook_payload" ) or is_report( "agy", "reply" ) )

    def test_a_launch_under_a_display_name_holds_the_listed_name( self ):
        """
        Verify that a launch under a display name resolves to the listed model name.

        Checks that an opening frame with a display name leaves the reported model unset and suppresses unknown-window narration. Once hook payloads arrive with the listed name, the reading reports that name and resolves its context window.

        Ensures:
            - Opening frame alone yields no reported model, no records, and no unknown-window narration.
            - Subsequent hook payloads report the listed model name and resolve its context window.

        Raises:
            - AssertionError when any assertion fails.
        """
        # AGY 1.5.20 on the test VM, 2026-11-29: the opening frame echoes the launch's spelling, the hook payload does not
        frames = [ ( "opening_frame", "Claude Fable 5.1 (High)" ), ( "hook_payload", "fable-5.1-high" ), ( "hook_payload", "fable-5.1-high" ) ]
        reading, records = read_launch( "agy", frames[ :1 ] )
        self.assertIsNone( reading.model )
        self.assertEqual( records, [] )
        self.assertFalse( should_narrate_unknown_window( self.table, "agy", reading.model ) )
        reading, records = read_launch( "agy", frames )
        self.assertEqual( reading.model, "fable-5.1-high" )
        self.assertEqual( records, [ ( MODEL_REPORTED, { "model": "fable-5.1-high" } ) ] )
        self.assertEqual( get_context_window( self.table, "agy", reading.model ), ContextWindow( 1000000, 256000 ) )

    def test_the_opening_frame_passed_as_a_report_is_the_mistake_ruled_out( self ):
        """
        Verify that an opening frame passed as a report produces an unknown model reading.

        Ensures:
            - `reading.model` equals `"claude-fable-5.1-(high)"`.
            - `should_narrate_unknown_window` returns True for `"agy"` and `reading.model`.
            - The last record is a `MODEL_CHANGED` event from `"claude-fable-5.1-(high)"` to `"fable-5.1-high"`.

        Raises:
            - AssertionError when an assertion fails.
        """
        reading, records = read_every_record( [ "Claude Fable 5.1 (High)", "fable-5.1-high" ] )
        self.assertEqual( reading.model, "claude-fable-5.1-(high)" )
        self.assertTrue( should_narrate_unknown_window( self.table, "agy", reading.model ) )
        self.assertEqual( records[ -1 ], ( MODEL_CHANGED, { "from": "claude-fable-5.1-(high)", "to": "fable-5.1-high" } ) )

    def test_every_engine_reports_in_one_source_the_reader_knows_and_never_in_the_opening_frame( self ):
        """
        Verify each engine reports in exactly one known source outside the opening frame.

        Ensures:
            - the known sources tuple and engine set match the expected values
            - each engine maps to one known source other than opening_frame
            - is_report returns true for only that source per engine

        Raises:
            - AssertionError when any source mapping or predicate check fails
        """
        self.assertEqual( SOURCES, ( "opening_frame", "hook_payload", "reply" ) )
        self.assertEqual( sorted( REPORT_SOURCES ), [ "agy", "claude", "jetski" ] )
        for engine, source in REPORT_SOURCES.items():
            self.assertIn( source, SOURCES )
            self.assertNotEqual( source, "opening_frame" )
            self.assertEqual( [ word for word in SOURCES if is_report( engine, word ) ], [ source ] )

    def test_a_source_the_reader_does_not_know_is_refused_by_name( self ):
        """
        Verify that is_report rejects unknown source names with ValueError.

        Checks misspelled names, empty strings, and None against the exact error message listing the known sources.

        Ensures:
            - each unknown source raises ValueError with the expected message

        Raises:
            - AssertionError when is_report accepts an unknown source or returns a different message
        """
        for source in ( "hook-payload", "hookpayload", "replies", "init", "", None ):
            with self.assertRaises( ValueError ) as refusal:
                is_report( "agy", source )
            self.assertEqual( str( refusal.exception ), f"unknown source {source!r}: is_report knows opening_frame, hook_payload, reply" )

    def test_an_engine_the_reader_does_not_know_is_refused_by_name_before_its_source_is_read( self ):
        """
        Verify that is_report rejects unknown engine names before inspecting the source.

        Ensures:
            - is_report raises ValueError for unknown, uppercase, empty, or None engine values across valid and invalid sources.
            - The error message names the rejected engine and lists the known engines.

        Raises:
            - nothing
        """
        for engine in ( "AGY", "antigravity", "fake", "", None ):
            for source in ( "hook_payload", "banana", None ):
                with self.assertRaises( ValueError ) as refusal:
                    is_report( engine, source )
                self.assertEqual( str( refusal.exception ), f"unknown engine {engine!r}: is_report knows agy, claude, jetski" )


if __name__ == "__main__":
    unittest.main()
