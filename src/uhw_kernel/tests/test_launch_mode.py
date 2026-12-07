"""
Unit tests for engine launch mode mapping and permission checks.

Covers mode word lookup, CLI argument building, and permission refusal checks in
uhw_kernel.launch_mode.
"""
# tests/test_launch_mode.py
import unittest

from uhw_kernel import launch_mode

MEASURED_UNATTENDED = { "event": "init", "conversation_id": "e1fa106d", "init": { "model": "gemini-3.5-flash-lite", "permission_mode": "always-proceed" } }
MEASURED_STRICT     = { "event": "init", "conversation_id": "62c8d18f", "init": { "model": "gemini-3.5-flash-lite", "permission_mode": "strict" } }
MEASURED_REVIEW     = { "event": "init", "conversation_id": "5b870dc1", "init": { "model": "gemini-3.5-flash-lite", "permission_mode": "request-review" } }


class TestModeWord( unittest.TestCase ):

    """
    Verify engine mode-word lookup and command-line argument building in launch_mode.

    Checks per-engine mode mappings, coverage of all manifest modes, and error handling for unknown engines or modes.
    """
    def test_agy_is_given_accept_edits( self ):
        """
        Verify that the agy engine maps auto mode to accept-edits.

        Ensures:
            - get_engine_mode_word returns "accept-edits" for engine "agy" in "auto" mode.
            - build_mode_arguments returns ["--mode", "accept-edits"] for engine "agy" in "auto" mode.

        Raises:
            - AssertionError when either launch_mode call returns an unexpected value.
        """
        self.assertEqual( launch_mode.get_engine_mode_word( "agy", "auto" ), "accept-edits" )
        self.assertEqual( launch_mode.build_mode_arguments( "agy", "auto" ), [ "--mode", "accept-edits" ] )

    def test_jetski_keeps_auto( self ):
        """
        Verify that build_mode_arguments preserves the auto mode for jetski.

        Ensures:
            - Asserts build_mode_arguments("jetski", "auto") returns ["--mode", "auto"].

        Raises:
            - AssertionError when the returned arguments do not match ["--mode", "auto"].
        """
        self.assertEqual( launch_mode.build_mode_arguments( "jetski", "auto" ), [ "--mode", "auto" ] )

    def test_claude_has_no_mode_flag( self ):
        """
        Verify that the claude engine produces no mode word or arguments for auto mode.

        Ensures:
            - `get_engine_mode_word` returns None for engine "claude" and mode "auto".
            - `build_mode_arguments` returns an empty list for engine "claude" and mode "auto".

        Raises:
            - AssertionError when the claude engine returns a mode word or non-empty arguments.
        """
        self.assertIsNone( launch_mode.get_engine_mode_word( "claude", "auto" ) )
        self.assertEqual( launch_mode.build_mode_arguments( "claude", "auto" ), [] )

    def test_every_engine_has_a_word_for_every_manifest_mode( self ):
        """
        Verify that each engine defines a word for every manifest mode.

        Ensures:
            - Every engine in launch_mode.ENGINE_MODE_WORDS matches launch_mode.MANIFEST_MODES.

        Raises:
            - AssertionError when any engine's mode words differ from launch_mode.MANIFEST_MODES.
        """
        for engine, words in launch_mode.ENGINE_MODE_WORDS.items():
            self.assertEqual( sorted( words ), sorted( launch_mode.MANIFEST_MODES ), engine )

    def test_no_engine_is_given_the_word_the_account_refuses_but_jetski( self ):
        """
        Verify that jetski is the only engine mapped to the auto word.

        Ensures:
            - launch_mode.ENGINE_MODE_WORDS maps "auto" to "auto" only for "jetski".

        Raises:
            - AssertionError when another engine maps "auto" to "auto" or "jetski" does not.
        """
        given = { engine: words[ "auto" ] for engine, words in launch_mode.ENGINE_MODE_WORDS.items() }
        self.assertEqual( [ engine for engine, word in given.items() if word == "auto" ], [ "jetski" ] )

    def test_unknown_engine_is_refused_in_one_sentence( self ):
        """
        Verify get_engine_mode_word rejects an unknown engine with a ValueError.

        Ensures:
            - `get_engine_mode_word( "gemini", "auto" )` raises `ValueError` naming the unknown engine and listing `agy`, `claude`, and `jetski`.

        Raises:
            - AssertionError when the exception type or message differs from the expected value.
        """
        with self.assertRaises( ValueError ) as caught: launch_mode.get_engine_mode_word( "gemini", "auto" )
        self.assertEqual( str( caught.exception ), "unknown engine 'gemini': get_engine_mode_word knows agy, claude, jetski" )

    def test_a_mode_no_manifest_carries_is_refused( self ):
        """
        Verify that build_mode_arguments rejects modes not carried by a manifest.

        Ensures:
            - Each unsupported mode raises ValueError with the expected message.

        Raises:
            - nothing
        """
        for mode in ( "accept-edits", "plan", "bestn", "default", "", None, "AUTO" ):
            with self.assertRaises( ValueError ) as caught: launch_mode.build_mode_arguments( "agy", mode )
            self.assertEqual( str( caught.exception ), f"unknown mode {mode!r}: a manifest's mode is auto" )

    def test_the_engine_is_checked_before_the_mode( self ):
        """
        Verify that get_engine_mode_word validates the engine before the mode.

        Ensures:
            - Calling get_engine_mode_word with an unknown engine raises ValueError containing "unknown engine".

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ) as caught: launch_mode.get_engine_mode_word( "gemini", "plan" )
        self.assertIn( "unknown engine", str( caught.exception ) )


class TestPermissionWord( unittest.TestCase ):

    """
    Tests permission word extraction, refusal checks, and refusal sentence formatting.

    Covers reading permission words from init frames, trimming whitespace, and refusing modes other than always-proceed. Verifies that missing or invalid fields are not refused and that refusal sentences stay single-line and bounded.
    """
    def test_reads_the_measured_frames( self ):
        """
        Verify read_permission_word parses the measured unattended, strict, and review frames.

        Ensures:
            - Unattended, strict, and review measured frames return always-proceed, strict, and request-review respectively.

        Raises:
            - AssertionError when any measured frame returns an unexpected permission word.
        """
        self.assertEqual( launch_mode.read_permission_word( MEASURED_UNATTENDED ), "always-proceed" )
        self.assertEqual( launch_mode.read_permission_word( MEASURED_STRICT ), "strict" )
        self.assertEqual( launch_mode.read_permission_word( MEASURED_REVIEW ), "request-review" )

    def test_the_unattended_frame_is_not_refused( self ):
        """
        Verify that the unattended frame is not refused for permission.

        Ensures:
            - `launch_mode.is_refused_for_permission` returns `False` for the unattended frame.

        Raises:
            - AssertionError when the unattended frame is refused for permission.
        """
        self.assertFalse( launch_mode.is_refused_for_permission( MEASURED_UNATTENDED ) )

    def test_any_other_word_is_refused( self ):
        """
        Verify that non-matching permission modes are refused.

        Ensures:
            - `launch_mode.is_refused_for_permission` returns true for strict, review, mixed-case, and auto modes.

        Raises:
            - AssertionError when any tested frame is not refused.
        """
        for frame in ( MEASURED_STRICT, MEASURED_REVIEW, { "init": { "permission_mode": "Always-Proceed" } }, { "init": { "permission_mode": "auto" } } ):
            self.assertTrue( launch_mode.is_refused_for_permission( frame ), frame )

    def test_whitespace_around_the_word_is_trimmed_before_it_is_compared( self ):
        """
        Verify that leading and trailing whitespace is stripped from permission_mode.

        Ensures:
            - read_permission_word strips spaces, tabs, and newlines from always-proceed and strict.
            - is_refused_for_permission evaluates the trimmed permission word.
            - build_permission_sentence raises ValueError when the trimmed word is always-proceed.

        Raises:
            - nothing
        """
        for word in ( "always-proceed ", " always-proceed", "always-proceed\n", "\talways-proceed \r\n" ):
            frame = { "init": { "permission_mode": word } }
            self.assertEqual( launch_mode.read_permission_word( frame ), "always-proceed", repr( word ) )
            self.assertFalse( launch_mode.is_refused_for_permission( frame ), repr( word ) )
            with self.assertRaises( ValueError ): launch_mode.build_permission_sentence( frame )
        self.assertEqual( launch_mode.read_permission_word( { "init": { "permission_mode": " strict\n" } } ), "strict" )
        self.assertTrue( launch_mode.is_refused_for_permission( { "init": { "permission_mode": " strict\n" } } ) )

    def test_no_sentence_names_the_same_word_twice( self ):
        """
        Verify that built permission sentences never repeat the unattended mode word.

        Ensures:
            - Each tested non-unattended mode input yields a reported name distinct from the unattended mode value.
            - A mixed-case padded input formats with trimmed case preserved against 'always-proceed'.

        Raises:
            - AssertionError when a permission sentence repeats the unattended mode word or formats unexpectedly.
        """
        for word in ( " Always-Proceed ", "always-proceed.", "always proceed", "always-proceed " + "x" * 60, " strict " ):
            sentence = launch_mode.build_permission_sentence( { "init": { "permission_mode": word } } )
            named = sentence[ len( "the engine started in permission mode '" ) : sentence.index( "', not '" ) ]
            self.assertNotEqual( named, launch_mode.UNATTENDED, repr( word ) )
        self.assertEqual( launch_mode.build_permission_sentence( { "init": { "permission_mode": " Always-Proceed " } } ),
                          "the engine started in permission mode 'Always-Proceed', not 'always-proceed'" )

    def test_a_frame_that_names_no_word_is_not_refused( self ):
        """
        Verify frames without a valid permission word are neither parsed nor refused.

        Checks empty dicts, missing or blank fields, non-string values, unrelated keys, and non-dict frames.

        Ensures:
            - read_permission_word returns None for each tested frame.
            - is_refused_for_permission returns False for each tested frame.

        Raises:
            - nothing
        """
        for frame in ( {}, { "init": {} }, { "init": None }, { "init": { "model": "x" } }, { "init": { "permission_mode": None } },
                       { "init": { "permission_mode": "" } }, { "init": { "permission_mode": "  " } }, { "init": { "permission_mode": 7 } },
                       { "init": { "permission_mode": True } }, { "init": { "permission_mode": [ "strict" ] } },
                       { "type": "system", "subtype": "init", "permissionMode": "bypassPermissions" }, None, "init", [] ):
            self.assertIsNone( launch_mode.read_permission_word( frame ), frame )
            self.assertFalse( launch_mode.is_refused_for_permission( frame ), frame )

    def test_the_sentence_names_both_words( self ):
        """
        Verify that build_permission_sentence names both the active and expected modes.

        Ensures:
            - build_permission_sentence returns the exact expected phrasing for strict and request-review modes.

        Raises:
            - AssertionError when either formatted sentence differs from the expected text.
        """
        self.assertEqual( launch_mode.build_permission_sentence( MEASURED_STRICT ), "the engine started in permission mode 'strict', not 'always-proceed'" )
        self.assertEqual( launch_mode.build_permission_sentence( MEASURED_REVIEW ), "the engine started in permission mode 'request-review', not 'always-proceed'" )

    def test_the_sentence_is_one_line_with_no_double_quote_and_fits( self ):
        """
        Verify build_permission_sentence sanitizes and bounds long permission mode text.

        Ensures:
            - Asserts the returned sentence contains no double quotes or newlines.
            - Asserts the returned sentence length is at most 200 characters.
            - Asserts the sentence begins with the expected normalized permission mode prefix.

        Raises:
            - AssertionError when any assertion fails.
        """
        sentence = launch_mode.build_permission_sentence( { "init": { "permission_mode": 'a "b"\n c' + "x" * 300 } } )
        self.assertNotIn( '"', sentence ); self.assertNotIn( "\n", sentence )
        self.assertLessEqual( len( sentence ), 200 )
        self.assertTrue( sentence.startswith( "the engine started in permission mode 'a 'b' c" ) )

    def test_no_sentence_for_a_frame_that_is_not_refused( self ):
        """
        Verify build_permission_sentence rejects non-refused frames with ValueError.

        Ensures:
            - ValueError is raised for an unattended frame, an empty dict, and None.

        Raises:
            - nothing
        """
        for frame in ( MEASURED_UNATTENDED, {}, None ):
            with self.assertRaises( ValueError ): launch_mode.build_permission_sentence( frame )


if __name__ == "__main__":
    unittest.main()
