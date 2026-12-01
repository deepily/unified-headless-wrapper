# tests/test_launch_mode.py
import unittest

from uhw_kernel import launch_mode

MEASURED_UNATTENDED = { "event": "init", "conversation_id": "e1fa106d", "init": { "model": "gemini-3.5-flash-lite", "permission_mode": "always-proceed" } }
MEASURED_STRICT     = { "event": "init", "conversation_id": "62c8d18f", "init": { "model": "gemini-3.5-flash-lite", "permission_mode": "strict" } }
MEASURED_REVIEW     = { "event": "init", "conversation_id": "5b870dc1", "init": { "model": "gemini-3.5-flash-lite", "permission_mode": "request-review" } }


class TestModeWord( unittest.TestCase ):

    def test_agy_is_given_accept_edits( self ):
        self.assertEqual( launch_mode.get_engine_mode_word( "agy", "auto" ), "accept-edits" )
        self.assertEqual( launch_mode.build_mode_arguments( "agy", "auto" ), [ "--mode", "accept-edits" ] )

    def test_jetski_keeps_auto( self ):
        self.assertEqual( launch_mode.build_mode_arguments( "jetski", "auto" ), [ "--mode", "auto" ] )

    def test_claude_has_no_mode_flag( self ):
        self.assertIsNone( launch_mode.get_engine_mode_word( "claude", "auto" ) )
        self.assertEqual( launch_mode.build_mode_arguments( "claude", "auto" ), [] )

    def test_every_engine_has_a_word_for_every_manifest_mode( self ):
        for engine, words in launch_mode.ENGINE_MODE_WORDS.items():
            self.assertEqual( sorted( words ), sorted( launch_mode.MANIFEST_MODES ), engine )

    def test_no_engine_is_given_the_word_the_account_refuses_but_jetski( self ):
        given = { engine: words[ "auto" ] for engine, words in launch_mode.ENGINE_MODE_WORDS.items() }
        self.assertEqual( [ engine for engine, word in given.items() if word == "auto" ], [ "jetski" ] )

    def test_unknown_engine_is_refused_in_one_sentence( self ):
        with self.assertRaises( ValueError ) as caught: launch_mode.get_engine_mode_word( "gemini", "auto" )
        self.assertEqual( str( caught.exception ), "unknown engine 'gemini': get_engine_mode_word knows agy, claude, jetski" )

    def test_a_mode_no_manifest_carries_is_refused( self ):
        for mode in ( "accept-edits", "plan", "bestn", "default", "", None, "AUTO" ):
            with self.assertRaises( ValueError ) as caught: launch_mode.build_mode_arguments( "agy", mode )
            self.assertEqual( str( caught.exception ), f"unknown mode {mode!r}: a manifest's mode is auto" )

    def test_the_engine_is_checked_before_the_mode( self ):
        with self.assertRaises( ValueError ) as caught: launch_mode.get_engine_mode_word( "gemini", "plan" )
        self.assertIn( "unknown engine", str( caught.exception ) )


class TestPermissionWord( unittest.TestCase ):

    def test_reads_the_measured_frames( self ):
        self.assertEqual( launch_mode.read_permission_word( MEASURED_UNATTENDED ), "always-proceed" )
        self.assertEqual( launch_mode.read_permission_word( MEASURED_STRICT ), "strict" )
        self.assertEqual( launch_mode.read_permission_word( MEASURED_REVIEW ), "request-review" )

    def test_the_unattended_frame_is_not_refused( self ):
        self.assertFalse( launch_mode.is_refused_for_permission( MEASURED_UNATTENDED ) )

    def test_any_other_word_is_refused( self ):
        for frame in ( MEASURED_STRICT, MEASURED_REVIEW, { "init": { "permission_mode": "Always-Proceed" } }, { "init": { "permission_mode": "auto" } } ):
            self.assertTrue( launch_mode.is_refused_for_permission( frame ), frame )

    def test_whitespace_around_the_word_is_trimmed_before_it_is_compared( self ):
        for word in ( "always-proceed ", " always-proceed", "always-proceed\n", "\talways-proceed \r\n" ):
            frame = { "init": { "permission_mode": word } }
            self.assertEqual( launch_mode.read_permission_word( frame ), "always-proceed", repr( word ) )
            self.assertFalse( launch_mode.is_refused_for_permission( frame ), repr( word ) )
            with self.assertRaises( ValueError ): launch_mode.build_permission_sentence( frame )
        self.assertEqual( launch_mode.read_permission_word( { "init": { "permission_mode": " strict\n" } } ), "strict" )
        self.assertTrue( launch_mode.is_refused_for_permission( { "init": { "permission_mode": " strict\n" } } ) )

    def test_no_sentence_names_the_same_word_twice( self ):
        for word in ( " Always-Proceed ", "always-proceed.", "always proceed", "always-proceed " + "x" * 60, " strict " ):
            sentence = launch_mode.build_permission_sentence( { "init": { "permission_mode": word } } )
            named = sentence[ len( "the engine started in permission mode '" ) : sentence.index( "', not '" ) ]
            self.assertNotEqual( named, launch_mode.UNATTENDED, repr( word ) )
        self.assertEqual( launch_mode.build_permission_sentence( { "init": { "permission_mode": " Always-Proceed " } } ),
                          "the engine started in permission mode 'Always-Proceed', not 'always-proceed'" )

    def test_a_frame_that_names_no_word_is_not_refused( self ):
        for frame in ( {}, { "init": {} }, { "init": None }, { "init": { "model": "x" } }, { "init": { "permission_mode": None } },
                       { "init": { "permission_mode": "" } }, { "init": { "permission_mode": "  " } }, { "init": { "permission_mode": 7 } },
                       { "init": { "permission_mode": True } }, { "init": { "permission_mode": [ "strict" ] } },
                       { "type": "system", "subtype": "init", "permissionMode": "bypassPermissions" }, None, "init", [] ):
            self.assertIsNone( launch_mode.read_permission_word( frame ), frame )
            self.assertFalse( launch_mode.is_refused_for_permission( frame ), frame )

    def test_the_sentence_names_both_words( self ):
        self.assertEqual( launch_mode.build_permission_sentence( MEASURED_STRICT ), "the engine started in permission mode 'strict', not 'always-proceed'" )
        self.assertEqual( launch_mode.build_permission_sentence( MEASURED_REVIEW ), "the engine started in permission mode 'request-review', not 'always-proceed'" )

    def test_the_sentence_is_one_line_with_no_double_quote_and_fits( self ):
        sentence = launch_mode.build_permission_sentence( { "init": { "permission_mode": 'a "b"\n c' + "x" * 300 } } )
        self.assertNotIn( '"', sentence ); self.assertNotIn( "\n", sentence )
        self.assertLessEqual( len( sentence ), 200 )
        self.assertTrue( sentence.startswith( "the engine started in permission mode 'a 'b' c" ) )

    def test_no_sentence_for_a_frame_that_is_not_refused( self ):
        for frame in ( MEASURED_UNATTENDED, {}, None ):
            with self.assertRaises( ValueError ): launch_mode.build_permission_sentence( frame )


if __name__ == "__main__":
    unittest.main()
