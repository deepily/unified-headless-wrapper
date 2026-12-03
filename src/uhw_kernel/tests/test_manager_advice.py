"""Tests for manager_advice.py (rows 107, 108, 156 and 163 of "Outstanding actions", ruled 2026-11-20, 2026-11-21 and 2026-11-29)."""
import collections
import unittest

from uhw_kernel import manager_advice as advice

Persona = collections.namedtuple( "Persona", "persona_id name manager_id" )

INFO_SENTENCES = {
    "pressure":   "Ada is at 76% of its 256,000-token ceiling. It re-spins when its turn ends.",
    "compacted":  "Ada's engine compacted its context. It has been asked to write its memento.",
    "hibernated": "Ada has been hibernated for 24 hours. It keeps its place in the fleet until it is dismissed.",
}
ALERT_SENTENCES = {
    "unmerged": "Ada was dismissed with 3 commits its working line lacks, on persona/ada. The branch is kept. "
                "Reassign it: someone must merge it or finish its work.",
    "pressure": "Ada is at 76% of its 256,000-token ceiling. Nothing re-spins it: its settings say advise only.",
    "held":     "Ada's call to bash has been open for 300 seconds with nothing from the engine. It is not interrupted: its settings say advise only.",
    "killed":   "Ada's process was killed for memory. Its row is kept, and it restarts at its next message.",
}

def build_all():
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
    def __init__( self ):
        self.blocks, self.cards, self.wakes, self.records = [], [], [], []
        self.block_fails = self.card_fails = False
        self.contexts    = []
    def write_block( self, manager_id, block, wakes ):
        if self.block_fails: raise OSError( "inbox not writable" )
        self.blocks.append( ( manager_id, block ) )
        self.wakes.append( wakes )
    def post_card( self, card, **context ):
        if self.card_fails: raise ConnectionError( "400 Invalid notification type: info" )
        self.cards.append( card )
        self.contexts.append( context )
    def write_record( self, name, fields ):
        self.records.append( ( name, fields ) )
    def send( self, persona, line ):
        return advice.advise_manager( persona, line.level, line.word, line.body, hhmmss="13:02:10",
                                      write_block=self.write_block, post_card=self.post_card, write_record=self.write_record )

class TestSentences( unittest.TestCase ):

    def test_the_seven_lines_as_ruled( self ):
        lines = build_all()
        self.assertEqual( len( lines ), 7 )
        infos   = { line.word: line.body for line in lines if line.level == "info" }
        alerts  = { line.word: line.body for line in lines if line.level == "alert" }
        self.assertEqual( infos, INFO_SENTENCES )
        self.assertEqual( alerts, ALERT_SENTENCES )

    def test_a_held_call_that_was_interrupted_says_so( self ):
        line = advice.build_held_call_advice( "Ada", "bash", 300, "interrupt" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "held" ) )
        self.assertTrue( line.body.endswith( "with nothing from the engine. It has been interrupted." ) )

    def test_one_commit_is_singular( self ):
        self.assertIn( "with 1 commit its working line lacks", advice.build_unmerged_advice( "Ada", 1, "b" ).body )
        with self.assertRaises( ValueError ):
            advice.build_unmerged_advice( "Ada", 0, "b" )

    def test_the_word_agrees_with_the_number( self ):
        self.assertIn( "hibernated for 1 hour. ", advice.build_hibernation_advice( "Ada", 1 ).body )
        self.assertIn( "hibernated for 2 hours. ", advice.build_hibernation_advice( "Ada", 2 ).body )
        self.assertIn( "open for 1 second with", advice.build_held_call_advice( "Ada", "bash", 1.9, "advise" ).body )
        self.assertIn( "open for 600 seconds with", advice.build_held_call_advice( "Ada", "bash", 600.9, "advise" ).body )
        self.assertIn( "with 2 commits its", advice.build_unmerged_advice( "Ada", 2, "b" ).body )

    def test_an_unknown_action_is_refused( self ):
        with self.assertRaises( ValueError ):
            advice.build_pressure_advice( "Ada", 0.8, 256000, "interrupt" )
        with self.assertRaises( ValueError ):
            advice.build_held_call_advice( "Ada", "bash", 300, "respin" )

    def test_no_line_asks_a_question( self ):
        for line in build_all():
            self.assertNotIn( "?", line.body )

class TestBlockAndCard( unittest.TestCase ):

    def test_the_block_grammar( self ):
        line = advice.build_kill_advice( "Ada" )
        block = advice.build_manager_block( "13:02:10", "3f9a1c2e", line.level, line.word, line.body )
        self.assertEqual( block, "[kernel 13:02:10 alert killed 3f9a1c2e]\n" + ALERT_SENTENCES[ "killed" ] )

    def test_the_card_levels( self ):
        self.assertEqual( advice.build_human_card( "alert", "x" ), { "message": "x", "priority": "high", "type": "alert" } )
        self.assertEqual( advice.build_human_card( "info", "x" ), { "message": "x", "priority": "low", "type": "info" } )

    def test_an_unknown_level_is_refused( self ):
        for call in ( lambda: advice.build_manager_block( "13:02:10", "3f9a1c2e", "report", "killed", "x" ),
                      lambda: advice.build_human_card( "urgent", "x" ) ):
            with self.assertRaises( ValueError ):
                call()

    def test_an_unknown_level_sends_nothing( self ):
        box = Outbox()
        with self.assertRaises( ValueError ):
            advice.advise_manager( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), "report", "killed", "x", hhmmss="13:02:10",
                                   write_block=box.write_block, post_card=box.post_card, write_record=box.write_record )
        self.assertEqual( ( box.blocks, box.cards, box.records ), ( [], [], [] ) )

    def test_the_head_never_collides_with_the_turn_end_policy( self ):
        heads = { f"{line.level} {line.word}" for line in build_all() }
        self.assertEqual( len( heads ), 7 )
        self.assertFalse( heads & { "report idle", "report stalled", "alert deferred", "info deferred" } )
        self.assertFalse( [ head for head in heads if head.startswith( "report" ) ] )

class TestRecipients( unittest.TestCase ):

    def test_an_info_goes_to_the_manager_and_the_human( self ):
        box = Outbox()
        sent = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_compaction_advice( "Ada" ) )
        self.assertTrue( sent )
        self.assertEqual( box.blocks, [ ( "77aa00bb", "[kernel 13:02:10 info compacted 3f9a1c2e]\n" + INFO_SENTENCES[ "compacted" ] ) ] )
        self.assertEqual( box.cards, [ { "message": INFO_SENTENCES[ "compacted" ], "priority": "low", "type": "info" } ] )

    def test_an_alert_goes_to_the_manager_and_the_human( self ):
        box = Outbox()
        sent = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertTrue( sent )
        self.assertEqual( len( box.blocks ), 1 )
        self.assertEqual( box.cards, [ { "message": ALERT_SENTENCES[ "killed" ], "priority": "high", "type": "alert" } ] )

    def test_the_card_travels_with_the_persona_the_level_and_the_word( self ):
        """D4: a writer that posts later writes `advice.undelivered` in the ruled shape, so the three travel with the card."""
        box = Outbox()
        box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertEqual( box.contexts, [ { "persona_id": "3f9a1c2e", "level": "alert", "word": "killed" } ] )

    def test_unmerged_commits_are_an_alert_that_says_what_is_owed( self ):
        line = advice.build_unmerged_advice( "Ada", 3, "persona/ada" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "unmerged" ) )
        self.assertTrue( line.body.endswith( "Reassign it: someone must merge it or finish its work." ) )

    def test_no_manager_means_one_card_at_the_lines_level( self ):
        for line, level in ( ( advice.build_compaction_advice( "Ada" ), ( "low", "info" ) ),
                             ( advice.build_kill_advice( "Ada" ), ( "high", "alert" ) ) ):
            box = Outbox()
            sent = box.send( Persona( "3f9a1c2e", "Ada", None ), line )
            self.assertFalse( sent )
            self.assertEqual( box.blocks, [] )
            self.assertEqual( [ ( card[ "priority" ], card[ "type" ] ) for card in box.cards ], [ level ] )

    def test_every_one_of_the_seven_lines_gives_the_human_exactly_one_card( self ):
        for manager_id in ( "77aa00bb", None ):
            for line in build_all():
                box = Outbox()
                box.send( Persona( "3f9a1c2e", "Ada", manager_id ), line )
                self.assertEqual( len( box.cards ), 1 )
                self.assertEqual( len( box.blocks ), 1 if manager_id else 0 )

class TestAHibernatedManager( unittest.TestCase ):
    """Row 108, ruling 10: only an alert asks for the wake of a manager that is itself hibernated."""

    def test_an_alert_wakes_and_an_info_waits( self ):
        for line in build_all():
            box = Outbox()
            box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), line )
            self.assertEqual( box.wakes, [ line.level == "alert" ] )

class TestAWriterThatFails( unittest.TestCase ):
    """Row 108, ruling 6: neither failure reaches the caller; each is logged; the other writer is still tried."""

    def test_a_refused_card_leaves_the_block_and_one_record( self ):
        box = Outbox(); box.card_fails = True
        told = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_compaction_advice( "Ada" ) )
        self.assertTrue( told )
        self.assertEqual( ( len( box.blocks ), box.cards ), ( 1, [] ) )
        self.assertEqual( box.records, [ ( "advice.undelivered", { "persona_id": "3f9a1c2e", "level": "info", "word": "compacted",
                                           "channel": "card", "error": "400 Invalid notification type: info" } ) ] )

    def test_a_block_that_cannot_be_written_still_gives_the_card( self ):
        box = Outbox(); box.block_fails = True
        told = box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertFalse( told )
        self.assertEqual( ( box.blocks, len( box.cards ) ), ( [], 1 ) )
        self.assertEqual( [ ( name, fields[ "channel" ] ) for name, fields in box.records ], [ ( "advice.undelivered", "block" ) ] )

    def test_both_failing_gives_two_records_and_no_error( self ):
        box = Outbox(); box.block_fails = box.card_fails = True
        self.assertFalse( box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) ) )
        self.assertEqual( [ fields[ "channel" ] for _, fields in box.records ], [ "block", "card" ] )

    def test_nothing_is_logged_when_both_arrive( self ):
        box = Outbox()
        box.send( Persona( "3f9a1c2e", "Ada", "77aa00bb" ), advice.build_kill_advice( "Ada" ) )
        self.assertEqual( box.records, [] )

class TestTheDeferredWakeIsAnEighthLine( unittest.TestCase ):
    """Row 108, ruling 1: the deferred wake is built by deferred_wake.py and sent by `advise_manager`, byte for byte as ruled."""

    def test_the_two_deferred_lines_as_sent( self ):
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
        self.assertNotIn( advice.DEFERRED, { line.word for line in build_all() } )

class TestALaunchThatDidNotStartAndATurnGoneQuiet( unittest.TestCase ):
    """Rows 156 and 163: the three lines of a launch that did not start and a quiet turn are built here, as the other seven are."""

    def test_a_new_persona_refused_in_the_engines_sentence( self ):
        line = advice.build_refused_launch_advice( "Ada", "model x is not recognized" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "refused" ) )
        self.assertEqual( line.body, 'Ada did not start: its engine refused the launch. The engine said: "model x is not recognized".' )

    def test_a_new_persona_silent_says_not_ready_and_the_word_agrees_with_the_number( self ):
        line = advice.build_silent_launch_advice( "Ada", 30 )
        self.assertEqual( ( line.level, line.word ), ( "alert", "refused" ) )
        self.assertEqual( line.body, "Ada did not start: its engine was not ready within 30 seconds." )
        self.assertEqual( advice.build_silent_launch_advice( "Ada", 1 ).body, "Ada did not start: its engine was not ready within 1 second." )

    def test_a_quiet_turn_states_its_measured_age_as_the_held_call_does( self ):
        line = advice.build_quiet_turn_advice( "Ada", 612.7, "advise" )
        self.assertEqual( ( line.level, line.word ), ( "alert", "held" ) )
        self.assertEqual( line.body, "Ada's turn has had nothing from the engine for 612 seconds. It is not interrupted: its settings say advise only." )
        self.assertEqual( advice.build_quiet_turn_advice( "Ada", 600, "interrupt" ).body,
                          "Ada's turn has had nothing from the engine for 600 seconds. It has been interrupted." )
        self.assertIn( "for 1 second.", advice.build_quiet_turn_advice( "Ada", 1.9, "advise" ).body )

    def test_a_missing_part_is_refused( self ):
        for sentence in ( None, "", "   ", 400, { "message": "bad" } ):
            self.assertRaises( ValueError, advice.build_refused_launch_advice, "Ada", sentence )
        for seconds in ( None, 0, -5, 30.5, "30", True ):
            self.assertRaises( ValueError, advice.build_silent_launch_advice, "Ada", seconds )
        self.assertRaises( ValueError, advice.build_quiet_turn_advice, "Ada", 600, "respin" )

    def test_the_block_and_the_card_as_sent_with_a_manager_and_with_none( self ):
        line = advice.build_refused_launch_advice( "Ada", "model x is not recognized" )
        for manager_id, blocks in ( ( "77aa00bb", [ ( "77aa00bb", f"[kernel 13:02:10 alert refused 3f9a1c2e]\n{line.body}" ) ] ), ( None, [] ) ):
            box = Outbox()
            self.assertEqual( box.send( Persona( "3f9a1c2e", "Ada", manager_id ), line ), manager_id is not None )
            self.assertEqual( box.blocks, blocks )
            self.assertEqual( box.cards, [ { "message": line.body, "priority": "high", "type": "alert" } ] )

    def test_the_ninth_head_collides_with_none_of_the_eight( self ):
        self.assertNotIn( advice.REFUSED, { line.word for line in build_all() } | { advice.DEFERRED } )

if __name__ == "__main__":
    unittest.main()
