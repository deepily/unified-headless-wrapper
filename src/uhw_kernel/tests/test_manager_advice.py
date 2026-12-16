"""
Tests for manager_advice formatting, routing, and delivery failure handling.

Covers advice sentences, manager blocks, human cards, recipient routing, manager wake rules, and writer failure logging.
"""
import collections
import unittest

from uhw_kernel import manager_advice as advice

Persona = collections.namedtuple( "Persona", "persona_id name manager_id" )

INFO_SENTENCES = {
    "compacted":  "Ada's engine compacted its context. It has been asked to write its memento.",
    "hibernated": "Ada has been hibernated for 24 hours. It keeps its place in the fleet until it is dismissed.",
}
RESPIN_SETTING_SENTENCE = ( "Ada is at 76% of its 256,000-token ceiling. The kernel will not re-spin it: "
                            "automatic re-spins wait for the memento handshake." )
ALERT_SENTENCES = {
    "unmerged": "Ada was dismissed with 3 commits its working line lacks, on persona/ada. The branch is kept. "
                "Reassign it: someone must merge it or finish its work.",
    "pressure": "Ada is at 76% of its 256,000-token ceiling. The kernel will not re-spin it: its settings say advise only.",
    "held":     "Ada's call to bash has been open for 300 seconds with nothing from the engine. It is not interrupted: its settings say advise only.",
    "killed":   "Ada's process was killed for memory. Its row is kept, and it restarts at its next message.",
}

def build_all():
    """
    Build sample advice values from each manager advice builder for Ada.

    Ensures:
        - Returns a seven-element list covering pressure (respin and advise), compaction, hibernation, unmerged, held call, and kill advice.

    Raises:
        - nothing
    """
    return [
        advice.build_pressure_advice( "Ada", 0.7612, 256000, "respin" ),
        advice.build_compaction_advice( "Ada" ),
        advice.build_hibernation_advice( "Ada", 24 ),
        advice.build_unmerged_advice( "Ada", 3, "persona/ada" ),
        advice.build_pressure_advice( "Ada", 0.7612, 256000, "advise" ),
        advice.build_held_call_advice( "Ada", "bash", 300.4, "advise" ),
        advice.build_kill_advice( "Ada" ),
    ]

class Outbox:
    """
    Test double that captures manager advice outputs and simulates delivery failures.

    Records blocks, wake flags, cards, card contexts, and records emitted by advice.advise_manager.
    Set block_fails or card_fails to raise OSError or ConnectionError on the corresponding callback.
    The send helper invokes advice.advise_manager with a fixed timestamp of 13:02:10.
    """
    def __init__( self ):
        """
        Initialize empty tracking lists and default failure flags.

        Ensures:
            - `self.blocks`, `self.cards`, `self.wakes`, `self.records`, and `self.contexts` are empty lists.
            - `self.block_fails` and `self.card_fails` are False.

        Raises:
            - nothing
        """
        self.blocks, self.cards, self.wakes, self.records = [], [], [], []
        self.block_fails = self.card_fails = False
        self.contexts    = []
    def write_block( self, manager_id, block, wakes ):
        """
        Record a block and its wakes, or fail when configured to do so.

        Ensures:
            - Appends (manager_id, block) to self.blocks and wakes to self.wakes.

        Raises:
            - OSError when self.block_fails is true.
        """
        if self.block_fails: raise OSError( "inbox not writable" )
        self.blocks.append( ( manager_id, block ) )
        self.wakes.append( wakes )
    def post_card( self, card, **context ):
        """
        Record a posted card and its context, or simulate a connection failure.

        Ensures:
            - Appends card to self.cards and context to self.contexts when self.card_fails is false.

        Raises:
            - ConnectionError when self.card_fails is true.
        """
        if self.card_fails: raise ConnectionError( "400 Invalid notification type: info" )
        self.cards.append( card )
        self.contexts.append( context )
    def write_record( self, name, fields ):
        """
        Append a record tuple of name and fields to self.records.

        Ensures:
            - (name, fields) is appended to self.records.

        Raises:
            - nothing
        """
        self.records.append( ( name, fields ) )
    def send( self, persona, line ):
        """
        Call advice.advise_manager with line fields, a fixed timestamp, and instance callbacks.

        Requires:
            - `line` has `level`, `word`, and `body` attributes.

        Ensures:
            - Returns the result of `advice.advise_manager` called with `hhmmss="13:02:10"` and `self.write_block`, `self.post_card`, and `self.write_record`.

        Raises:
            - nothing
        """
        return advice.advise_manager( persona, line.level, line.word, line.body, hhmmss="13:02:10",
                                      write_block=self.write_block, post_card=self.post_card, write_record=self.write_record )

class TestSentences( unittest.TestCase ):

    """
    Verify manager advice sentence wording, grammar, and input validation.

    Checks exact info and alert sentences, singular and plural agreement, interrupted held-call phrasing, unknown action errors, and absence of questions.
    """
    def test_the_seven_lines_as_ruled( self ):
        """
        Verify build_all returns seven lines matching the expected info and alert mappings.

        Ensures:
            - build_all returns exactly seven lines.
            - Info-level lines match the expected info sentences by word.
            - Alert-level lines match the expected alert sentences by word.

        Raises:
            - AssertionError when the line count or sentence mappings do not match.
        """
        lines = build_all()
        self.assertEqual( len( lines ), 7 )
        infos   = { line.word: line.body for line in lines if line.level == "info" }
        alerts  = { line.word: line.body for line in lines if line.level == "alert" }
        self.assertEqual( infos, INFO_SENTENCES )
        self.assertEqual( alerts, ALERT_SENTENCES )

    def test_the_line_for_a_respin_setting_says_the_kernel_waits_for_the_handshake( self ):
        """
        Verify the pressure line under `respin` is the ruled alert and promises no re-spin.

        Ensures:
            - the line is an alert with the word `pressure` and the exact sentence of the amendment.
            - the line does not say the persona re-spins when its turn ends.

        Raises:
            - AssertionError when the level, word, or sentence differs.
        """
        line = advice.build_pressure_advice( "Ada", 0.7612, 256000, "respin" )
        self.assertEqual( ( line.level, line.word, line.body ), ( "alert", "pressure", RESPIN_SETTING_SENTENCE ) )
        self.assertNotIn( "when its turn ends", line.body )

    def test_a_held_call_that_was_interrupted_says_so( self ):
        """
        Verify interrupted held-call advice uses alert level and states the interruption.

        Ensures:
            - build_held_call_advice returns level "alert" and word "held" for an interrupt.
            - The advice body ends with the interruption notice.

        Raises:
            - AssertionError when the advice level, word, or body suffix does not match.
        """
        line = advice.build_held_call_advice( "Ada", "bash", 300, "interrupt" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "held" ) )
        self.assertTrue( line.body.endswith( "with nothing from the engine. It has been interrupted." ) )

    def test_one_commit_is_singular( self ):
        """
        Verify singular commit phrasing and zero-commit rejection in unmerged advice.

        Ensures:
            - advice.build_unmerged_advice uses singular phrasing for one commit and raises ValueError for zero commits.

        Raises:
            - AssertionError when the singular text is missing or zero commits do not raise ValueError.
        """
        self.assertIn( "with 1 commit its working line lacks", advice.build_unmerged_advice( "Ada", 1, "b" ).body )
        with self.assertRaises( ValueError ):
            advice.build_unmerged_advice( "Ada", 0, "b" )

    def test_the_word_agrees_with_the_number( self ):
        """
        Verify singular and plural unit wording across advice builders.

        Checks hour, second, and commit inflection in hibernation, held-call, and unmerged advice bodies.

        Ensures:
            - Each advice body contains the expected singular or plural unit phrase.

        Raises:
            - AssertionError when an advice body does not contain the expected phrase.
        """
        self.assertIn( "hibernated for 1 hour. ", advice.build_hibernation_advice( "Ada", 1 ).body )
        self.assertIn( "hibernated for 2 hours. ", advice.build_hibernation_advice( "Ada", 2 ).body )
        self.assertIn( "open for 1 second with", advice.build_held_call_advice( "Ada", "bash", 1.9, "advise" ).body )
        self.assertIn( "open for 600 seconds with", advice.build_held_call_advice( "Ada", "bash", 600.9, "advise" ).body )
        self.assertIn( "with 2 commits its", advice.build_unmerged_advice( "Ada", 2, "b" ).body )

    def test_an_unknown_action_is_refused( self ):
        """
        Verify that pressure and held-call advice builders reject unknown actions.

        Ensures:
            - `advice.build_pressure_advice` raises `ValueError` for an unknown action.
            - `advice.build_held_call_advice` raises `ValueError` for an unknown action.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ):
            advice.build_pressure_advice( "Ada", 0.8, 256000, "interrupt" )
        with self.assertRaises( ValueError ):
            advice.build_held_call_advice( "Ada", "bash", 300, "respin" )

    def test_no_line_asks_a_question( self ):
        """
        Verify that no advice line body contains a question mark.

        Ensures:
            - Every line returned by build_all() has no question mark in its body.

        Raises:
            - AssertionError when any line body contains "?".
        """
        for line in build_all():
            self.assertNotIn( "?", line.body )

class TestBlockAndCard( unittest.TestCase ):

    """
    Verify manager block formatting, human card levels, and advice head uniqueness.

    Checks block grammar, alert and info card priorities, and rejection of unknown levels. Also verifies that invalid levels send no output and that advice heads avoid turn-end policy collisions.
    """
    def test_the_block_grammar( self ):
        """
        Verify the manager block grammar for a kill-advice entry.

        Ensures:
            - Asserts that build_manager_block formats the bracketed kernel header followed by the killed alert sentence.

        Raises:
            - AssertionError when the formatted block does not match the expected string.
        """
        line = advice.build_kill_advice( "Ada" )
        block = advice.build_manager_block( "13:02:10", "3f9a1c2e", line.level, line.word, line.body )
        self.assertEqual( block, "[kernel 13:02:10 alert killed 3f9a1c2e]\n" + ALERT_SENTENCES[ "killed" ] )

    def test_the_card_levels( self ):
        """
        Verify that build_human_card sets high priority for alert and low priority for info.

        Ensures:
            - alert cards return priority "high" and type "alert".
            - info cards return priority "low" and type "info".

        Raises:
            - AssertionError when either returned card dictionary does not match the expected structure.
        """
        self.assertEqual( advice.build_human_card( "alert", "x" ), { "message": "x", "priority": "high", "type": "alert" } )
        self.assertEqual( advice.build_human_card( "info", "x" ), { "message": "x", "priority": "low", "type": "info" } )

    def test_an_unknown_level_is_refused( self ):
        """
        Verify that unknown advice levels raise ValueError in block and card builders.

        Ensures:
            - `advice.build_manager_block` raises `ValueError` for an unknown level.
            - `advice.build_human_card` raises `ValueError` for an unknown level.

        Raises:
            - nothing
        """
        for call in ( lambda: advice.build_manager_block( "13:02:10", "3f9a1c2e", "report", "killed", "x" ),
                      lambda: advice.build_human_card( "urgent", "x" ) ):
            with self.assertRaises( ValueError ):
                call()

    def test_an_unknown_level_sends_nothing( self ):
        """
        Verify that an unknown advice level raises ValueError and emits no output.

        Ensures:
            - `advice.advise_manager` raises `ValueError` for an unknown level.
            - No blocks, cards, or records are written to the outbox.

        Raises:
            - nothing
        """
        box = Outbox()
        with self.assertRaises( ValueError ):
            advice.advise_manager( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), "report", "killed", "x", hhmmss="13:02:10",
                                   write_block=box.write_block, post_card=box.post_card, write_record=box.write_record )
        self.assertEqual( ( box.blocks, box.cards, box.records ), ( [], [], [] ) )

    def test_the_head_never_collides_with_the_turn_end_policy( self ):
        """
        Verify that built advice heads never collide with turn-end policy heads.

        Ensures:
            - `build_all()` produces six distinct level-and-word heads: both pressure lines are alerts and share one.
            - No head matches `report idle`, `report stalled`, `alert deferred`, or `info deferred`.
            - No head starts with `report`.

        Raises:
            - `AssertionError` when any uniqueness or collision check fails.
        """
        heads = { f"{line.level} {line.word}" for line in build_all() }
        self.assertEqual( len( heads ), 6 )
        self.assertFalse( heads & { "report idle", "report stalled", "alert deferred", "info deferred" } )
        self.assertFalse( [ head for head in heads if head.startswith( "report" ) ] )

class TestRecipients( unittest.TestCase ):

    """
    Verify advice delivery to managers and human recipients.

    Checks block and card routing for info and alert advice, card metadata, and behavior when no manager is assigned.
    """
    def test_an_info_goes_to_the_manager_and_the_human( self ):
        """
        Verify that compaction info advice is delivered to both the manager and the human.

        Ensures:
            - `Outbox.send` returns `True` for compaction advice.
            - `box.blocks` contains one manager block with the expected header and compaction sentence.
            - `box.cards` contains one low-priority info card with the compaction sentence.

        Raises:
            - AssertionError when an assertion fails.
        """
        box = Outbox()
        sent = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_compaction_advice( "Ada" ) )
        self.assertTrue( sent )
        self.assertEqual( box.blocks, [ ( "77aa00bb", "[kernel 13:02:10 info compacted 3f9a1c2e]\n" + INFO_SENTENCES[ "compacted" ] ) ] )
        self.assertEqual( box.cards, [ { "message": INFO_SENTENCES[ "compacted" ], "priority": "low", "type": "info" } ] )

    def test_an_alert_goes_to_the_manager_and_the_human( self ):
        """
        Verify that kill advice delivers a block and a high-priority alert card.

        Ensures:
            - Outbox.send returns True for the kill advice.
            - Outbox records one block and one high-priority alert card with the killed message.

        Raises:
            - nothing
        """
        box = Outbox()
        sent = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertTrue( sent )
        self.assertEqual( len( box.blocks ), 1 )
        self.assertEqual( box.cards, [ { "message": ALERT_SENTENCES[ "killed" ], "priority": "high", "type": "alert" } ] )

    def test_the_card_travels_with_the_persona_the_level_and_the_word( self ):
        """
        Verify that sending advice records persona ID, level, and word on the outbox context.

        A deferred writer emits `advice.undelivered` using these three fields, so they travel with the card.

        Ensures:
            - `box.contexts` holds the persona ID, level, and word for the sent kill advice.

        Raises:
            - nothing
        """
        box = Outbox()
        box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertEqual( box.contexts, [ { "persona_id": "3f9a1c2e", "level": "alert", "word": "killed" } ] )

    def test_unmerged_commits_are_an_alert_that_says_what_is_owed( self ):
        """
        Verify unmerged advice emits an alert and states the required action.

        Ensures:
            - Asserts `build_unmerged_advice` returns level `"alert"` and word `"unmerged"`.
            - Asserts the advice body ends with the reassignment instruction.

        Raises:
            - nothing
        """
        line = advice.build_unmerged_advice( "Ada", 3, "persona/ada" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "unmerged" ) )
        self.assertTrue( line.body.endswith( "Reassign it: someone must merge it or finish its work." ) )

    def test_no_manager_means_one_card_at_the_lines_level( self ):
        """
        Verify managerless personas emit one card matching the advice level.

        Ensures:
            - Outbox.send returns False and emits no blocks for a persona without a manager.
            - Outbox.cards contains one card matching the compaction or kill advice priority and type.

        Raises:
            - AssertionError when send, blocks, or card priority and type do not match expectations.
        """
        for line, level in ( ( advice.build_compaction_advice( "Ada" ), ( "low", "info" ) ),
                             ( advice.build_kill_advice( "Ada" ), ( "high", "alert" ) ) ):
            box = Outbox()
            sent = box.send( Persona( "3f9a1c2e", "Ada", None ), line )
            self.assertFalse( sent )
            self.assertEqual( box.blocks, [] )
            self.assertEqual( [ ( card[ "priority" ], card[ "type" ] ) for card in box.cards ], [ level ] )

    def test_every_one_of_the_seven_lines_gives_the_human_exactly_one_card( self ):
        """
        Verify that every built line produces one card and a block only with a manager.

        Ensures:
            - Each line from `build_all()` produces one card in the outbox.
            - Each line produces one block when the persona has a manager ID, and zero otherwise.

        Raises:
            - AssertionError when the card or block count does not match expectations.
        """
        for manager_id in ( "77aa00bb", None ):
            for line in build_all():
                box = Outbox()
                box.send( Persona( "3f9a1c2e", "Ada", manager_id ), line )
                self.assertEqual( len( box.cards ), 1 )
                self.assertEqual( len( box.blocks ), 1 if manager_id else 0 )

class TestAHibernatedManager( unittest.TestCase ):
    """
    Tests that only an alert asks to wake a hibernated manager.
    """

    def test_an_alert_wakes_and_an_info_waits( self ):
        """
        Verify that Outbox wakes only for alert-level advice lines.

        Ensures:
            - Every line from build_all() records a wake flag matching whether its level is "alert".

        Raises:
            - AssertionError when a line's wake flag does not match its level.
        """
        for line in build_all():
            box = Outbox()
            box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), line )
            self.assertEqual( box.wakes, [ line.level == "alert" ] )

class TestAWriterThatFails( unittest.TestCase ):
    """
    Verify that writer failures are logged without raising to the caller.

    When one writer fails, the failure is logged and the other writer is still tried. When both fail, both are logged and no error reaches the caller.
    """

    def test_a_refused_card_leaves_the_block_and_one_record( self ):
        """
        Verify that a failed card delivery keeps the block and records one undelivered event.

        Ensures:
            - `Outbox.send` returns `True` when `card_fails` is set.
            - One block is recorded and no cards are delivered.
            - One `advice.undelivered` record is stored with the card channel error payload.

        Raises:
            - AssertionError when an assertion fails.
        """
        box = Outbox(); box.card_fails = True
        told = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_compaction_advice( "Ada" ) )
        self.assertTrue( told )
        self.assertEqual( ( len( box.blocks ), box.cards ), ( 1, [] ) )
        self.assertEqual( box.records, [ ( "advice.undelivered", { "persona_id": "3f9a1c2e", "level": "info", "word": "compacted",
                                           "channel": "card", "error": "400 Invalid notification type: info" } ) ] )

    def test_a_block_that_cannot_be_written_still_gives_the_card( self ):
        """
        Verify that a failed block write still delivers the card and records the failure.

        Ensures:
            - `box.send` returns False when block writing fails.
            - No blocks are written and one card is delivered.
            - An `advice.undelivered` record is logged for the `block` channel.

        Raises:
            - AssertionError when any assertion fails.
        """
        box = Outbox(); box.block_fails = True
        told = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertFalse( told )
        self.assertEqual( ( box.blocks, len( box.cards ) ), ( [], 1 ) )
        self.assertEqual( [ ( name, fields[ "channel" ] ) for name, fields in box.records ], [ ( "advice.undelivered", "block" ) ] )

    def test_both_failing_gives_two_records_and_no_error( self ):
        """
        Verify sending kill advice records both channels and returns False when both fail.

        Ensures:
            - box.send returns False when both block and card channels fail.
            - box.records contains entries for the block and card channels in order.

        Raises:
            - nothing
        """
        box = Outbox(); box.block_fails = box.card_fails = True
        self.assertFalse( box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) ) )
        self.assertEqual( [ fields[ "channel" ] for _, fields in box.records ], [ "block", "card" ] )

    def test_nothing_is_logged_when_both_arrive( self ):
        """
        Verify sending kill advice to a persona logs no outbox records.

        Ensures:
            - The outbox records list remains empty after sending kill advice.

        Raises:
            - AssertionError when sending kill advice records an outbox entry.
        """
        box = Outbox()
        box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertEqual( box.records, [] )

class TestTheDeferredWakeIsAnEighthLine( unittest.TestCase ):
    """
    Verify deferred wake advice built by deferred_wake.py and sent via advise_manager.

    Checks the exact block, card, and wake outputs for both deferral reasons. Also confirms the deferred head does not collide with the other seven.
    """

    def test_the_two_deferred_lines_as_sent( self ):
        """
        Verify deferred advice delivery for configuration and host capacity reasons.

        Ensures:
            - Both deferral reasons produce the expected outbox block, card, and wake flag.
            - Configuration deferrals send an alert card and wake; host capacity sends an info card without waking.

        Raises:
            - nothing
        """
        import deferred_wake
        for reason, key, head, level in ( ( "configuration", "kernel fleet size cap", "alert deferred", ( "high", "alert" ) ),
                                          ( "host_capacity", None, "info deferred", ( "low", "info" ) ) ):
            box  = Outbox()
            line = deferred_wake.build_deferral_advice( "Ada", reason, key )
            body = deferred_wake.build_manager_sentence( "Ada", reason, key )
            self.assertTrue( box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), line ) )
            self.assertEqual( box.blocks, [ ( "77aa00bb", f"[kernel 13:02:10 {head} 3f9a1c2e]\n{body}" ) ] )
            self.assertEqual( box.cards, [ { "message": body, "priority": level[ 0 ], "type": level[ 1 ] } ] )
            self.assertEqual( box.wakes, [ reason == "configuration" ] )

    def test_the_eighth_head_collides_with_none_of_the_seven( self ):
        """
        Verify that the deferred advice word is distinct from all built line words.

        Ensures:
            - Asserts that the deferred advice word is absent from the words returned by `build_all()`.

        Raises:
            - AssertionError when any line returned by `build_all()` uses the deferred advice word.
        """
        self.assertNotIn( advice.DEFERRED, { line.word for line in build_all() } )

class TestALaunchThatDidNotStartAndATurnGoneQuiet( unittest.TestCase ):
    """
    Tests advice lines for refused launches, silent launches, and quiet turns.

    Covers message formatting, input validation, outbox delivery, and head-word uniqueness.
    """

    def test_a_new_persona_refused_in_the_engines_sentence( self ):
        """
        Verify refused-launch advice includes the engine message as an alert.

        Ensures:
            - The returned line has level "alert" and word "refused".
            - The body names the persona and quotes the engine refusal message.

        Raises:
            - nothing
        """
        line = advice.build_refused_launch_advice( "Ada", "model x is not recognized" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "refused" ) )
        self.assertEqual( line.body, 'Ada did not start: its engine refused the launch. The engine said: "model x is not recognized".' )

    def test_a_new_persona_silent_says_not_ready_and_the_word_agrees_with_the_number( self ):
        """
        Verify build_silent_launch_advice reports refusal and pluralizes seconds.

        Ensures:
            - The returned line has level "alert" and word "refused".
            - The body uses "seconds" for 30 and "second" for 1.

        Raises:
            - AssertionError when an assertion fails.
        """
        line = advice.build_silent_launch_advice( "Ada", 30 )
        self.assertEqual( ( line.level, line.word ), ( "alert", "refused" ) )
        self.assertEqual( line.body, "Ada did not start: its engine was not ready within 30 seconds." )
        self.assertEqual( advice.build_silent_launch_advice( "Ada", 1 ).body, "Ada did not start: its engine was not ready within 1 second." )

    def test_a_quiet_turn_states_its_measured_age_as_the_held_call_does( self ):
        """
        Verify quiet-turn advice reports truncated whole-second age and action text.

        Ensures:
            - Level is "alert" and word is "held" for a quiet turn.
            - Elapsed seconds are truncated to whole numbers with singular or plural units.
            - Body text reflects both "advise" and "interrupt" modes.

        Raises:
            - AssertionError when any quiet-turn advice assertion fails.
        """
        line = advice.build_quiet_turn_advice( "Ada", 612.7, "advise" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "held" ) )
        self.assertEqual( line.body, "Ada's turn has had nothing from the engine for 612 seconds. It is not interrupted: its settings say advise only." )
        self.assertEqual( advice.build_quiet_turn_advice( "Ada", 600, "interrupt" ).body,
                          "Ada's turn has had nothing from the engine for 600 seconds. It has been interrupted." )
        self.assertIn( "for 1 second.", advice.build_quiet_turn_advice( "Ada", 1.9, "advise" ).body )

    def test_a_missing_part_is_refused( self ):
        """
        Verify that advice builders reject invalid or missing arguments with ValueError.

        Ensures:
            - build_refused_launch_advice rejects non-string and blank sentence values.
            - build_silent_launch_advice rejects non-positive, non-integer, and boolean seconds values.
            - build_quiet_turn_advice rejects an unrecognized action name.

        Raises:
            - nothing
        """
        for sentence in ( None, "", "   ", 400, { "message": "bad" } ):
            self.assertRaises( ValueError, advice.build_refused_launch_advice, "Ada", sentence )
        for seconds in ( None, 0, -5, 30.5, "30", True ):
            self.assertRaises( ValueError, advice.build_silent_launch_advice, "Ada", seconds )
        self.assertRaises( ValueError, advice.build_quiet_turn_advice, "Ada", 600, "respin" )

    def test_the_block_and_the_card_as_sent_with_a_manager_and_with_none( self ):
        """
        Verify outbox send results, blocks, and cards with and without a manager.

        Ensures:
            - `box.send` returns true with a manager ID and false when it is None.
            - `box.blocks` holds the formatted alert block only when a manager ID is present.
            - `box.cards` holds the high-priority alert card in both cases.

        Raises:
            - nothing
        """
        line = advice.build_refused_launch_advice( "Ada", "model x is not recognized" )
        for manager_id, blocks in ( ( "77aa00bb", [ ( "77aa00bb", f"[kernel 13:02:10 alert refused 3f9a1c2e]\n{line.body}" ) ] ), ( None, [] ) ):
            box = Outbox()
            self.assertEqual( box.send( Persona( "3f9a1c2e", "Ada", manager_id ), line ), manager_id is not None )
            self.assertEqual( box.blocks, blocks )
            self.assertEqual( box.cards, [ { "message": line.body, "priority": "high", "type": "alert" } ] )

    def test_the_ninth_head_collides_with_none_of_the_eight( self ):
        """
        Verify `advice.REFUSED` does not collide with `advice.DEFERRED` or `build_all()` words.

        Ensures:
            - `advice.REFUSED` is not in the set of `build_all()` line words or `advice.DEFERRED`.

        Raises:
            - AssertionError when `advice.REFUSED` equals `advice.DEFERRED` or any `build_all()` line word.
        """
        self.assertNotIn( advice.REFUSED, { line.word for line in build_all() } | { advice.DEFERRED } )


class MemoryAdviceTest( unittest.TestCase ):
    """The manager's line for an engine at the re-spin line of its memory cap."""

    def test_the_cap_is_printed_whole_when_whole_and_with_one_decimal_otherwise( self ):
        """Ensures: "8" for 8 GiB and "0.4" for 400 MiB, and the two second sentences."""
        whole = advice.build_memory_advice( "Ada", 0.82, 8 * 2 ** 30, "respin" )
        self.assertEqual( ( whole.level, whole.word, whole.body ), ( "alert", "memory", "Ada's engine is at 82% of its 8 GiB memory cap. "
                          "The kernel will not re-spin it: automatic re-spins wait for the memento handshake." ) )
        self.assertEqual( advice.build_memory_advice( "Ada", 0.82, 400 * 2 ** 20, "advise" ).body,
                          "Ada's engine is at 82% of its 0.4 GiB memory cap. The kernel will not re-spin it: its settings say advise only." )
        with self.assertRaises( ValueError ): advice.build_memory_advice( "Ada", 0.82, 2 ** 30, "kill" )


if __name__ == "__main__":
    unittest.main()
