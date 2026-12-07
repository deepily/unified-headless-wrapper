"""
Tests for the older lines to a manager that row 167 worded.

They cover the crash-loop notice, the single crash, the word one crash event sends, and the memento still owed.
They follow the reference tests in the kernel lifecycle spec's amendment for row 167.
"""
import unittest

from uhw_kernel.manager_advice import ( ALERT, CRASHED, DEFERRED, HELD, HIBERNATED, KILLED, LOOPING, OVERDUE, PRESSURE, REFUSED, UNMERGED, COMPACTED,
                                        build_count, build_crash_advice, build_crash_loop_advice, build_overdue_memento_advice, choose_crash_word )


class OlderManagerLines( unittest.TestCase ):
    """The three new lines and the choice of word for one crash."""

    def test_crash_loop_line( self ):
        """Ensures: the `alert looping` line carries the guard's two numbers."""
        advice = build_crash_loop_advice( "Maya", 3, 10 )
        self.assertEqual( ( advice.level, advice.word ), ( ALERT, LOOPING ) )
        self.assertEqual( advice.body, "Maya's engine ended in the middle of a turn 3 times in 10 minutes. It is not started again, and its messages are kept. "
                                       "Re-spin it to start it, or dismiss it." )

    def test_crash_loop_line_counts_in_the_singular( self ):
        """Ensures: one in one minute is singular; a number below 1 raises ValueError."""
        self.assertIn( "1 time in 1 minute.", build_crash_loop_advice( "Maya", 1, 1 ).body )
        with self.assertRaises( ValueError ): build_crash_loop_advice( "Maya", 0, 10 )
        with self.assertRaises( ValueError ): build_crash_loop_advice( "Maya", 3, 0 )

    def test_crash_line( self ):
        """Ensures: the `alert crashed` line carries the ruled sentence."""
        advice = build_crash_advice( "Maya" )
        self.assertEqual( ( advice.level, advice.word ), ( ALERT, CRASHED ) )
        self.assertEqual( advice.body, "Maya's engine ended in the middle of a turn. Its row is kept, and it starts again at its next message, which repeats the text it was answering." )

    def test_one_event_sends_one_line( self ):
        """Ensures: the guard's crash sends `looping` even when its memory kill was told."""
        self.assertEqual( choose_crash_word( guard_fired=False, kill_told=False ), CRASHED )
        self.assertIsNone( choose_crash_word( guard_fired=False, kill_told=True ) )
        self.assertEqual( choose_crash_word( guard_fired=True, kill_told=False ), LOOPING )
        self.assertEqual( choose_crash_word( guard_fired=True, kill_told=True ), LOOPING )

    def test_overdue_memento_line( self ):
        """Ensures: the `alert overdue` line carries the ruled sentence."""
        advice = build_overdue_memento_advice( "Maya" )
        self.assertEqual( ( advice.level, advice.word ), ( ALERT, OVERDUE ) )
        self.assertEqual( advice.body, "Maya has done work with no memento: it was asked for one a day ago and has not written it. Ask it again." )

    def test_no_line_asks_a_question( self ):
        """Ensures: each of the three new sentences ends with a period and asks nothing."""
        bodies = [ build_crash_loop_advice( "Maya", 3, 10 ).body, build_crash_advice( "Maya" ).body, build_overdue_memento_advice( "Maya" ).body ]
        self.assertFalse( [ body for body in bodies if "?" in body or not body.endswith( "." ) ] )

    def test_the_new_words_collide_with_none_of_the_older( self ):
        """Ensures: the three new words are distinct from each other and from every older word."""
        older = { PRESSURE, COMPACTED, HIBERNATED, UNMERGED, HELD, KILLED, DEFERRED, REFUSED }
        self.assertEqual( len( { LOOPING, CRASHED, OVERDUE } ), 3 )
        self.assertFalse( { LOOPING, CRASHED, OVERDUE } & older )

    def test_count_is_the_shared_builder( self ):
        """Ensures: the crash-loop line counts with the module's one `build_count`."""
        self.assertEqual( ( build_count( 1, "time" ), build_count( 3, "time" ) ), ( "1 time", "3 times" ) )


if __name__ == "__main__":
    unittest.main()
