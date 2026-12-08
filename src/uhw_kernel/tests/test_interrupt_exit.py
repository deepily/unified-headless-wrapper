"""
Unit tests for interrupt exit bounds and protocol interrupt probing.

Covers timeout step decisions, exit record validation, crash accounting, and limit parsing in `uhw_kernel.interrupt_exit`. Also verifies protocol interrupt classification, capability notices, vetting, and mode preservation.
"""
import unittest
from uhw_kernel.interrupt_exit import *


class TheBound( unittest.TestCase ):

    """
    Tests interrupt-exit timing bounds, exit records, and limit validation.

    Covers step decisions before and at the timeout, record fields and clock checks, crash accounting, and limit parsing.
    """
    def test_the_limit_has_no_default_in_code( self ):
        """
        Verify that the limit is the setting's alone (row 201 item 4): no constant, no default argument.

        Ensures:
            - the module holds no `INTERRUPT_EXIT_SECONDS`.
            - `decide_interrupting_step` called without `limit` raises TypeError.

        Raises:
            - AssertionError when the constant or the default is back.
        """
        import uhw_kernel.interrupt_exit as module
        self.assertFalse( hasattr( module, "INTERRUPT_EXIT_SECONDS" ) )
        with self.assertRaises( TypeError ):
            decide_interrupting_step( 6.0, exited=False )

    def test_waits_inside_the_limit( self ):
        """
        Verify that interrupting waits while elapsed time stays below the limit.

        Ensures:
            - `decide_interrupting_step` returns wait at 6.0 and 29.9 seconds when not exited.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertEqual( decide_interrupting_step( 6.0, exited=False, limit=30 ), WAIT )
        self.assertEqual( decide_interrupting_step( 29.9, exited=False, limit=30 ), WAIT )

    def test_exit_respawns_whenever_it_comes( self ):
        """
        Verify that an exited process always triggers a respawn decision.

        Ensures:
            - decide_interrupting_step returns respawn when exited is true at 0.1 and 45.0.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertEqual( decide_interrupting_step( 0.1, exited=True, limit=30 ), RESPAWN )
        self.assertEqual( decide_interrupting_step( 45.0, exited=True, limit=30 ), RESPAWN )

    def test_kills_at_the_limit( self ):
        """
        Verify that reaching the time limit without exiting triggers a kill and respawn.

        Ensures:
            - The setting's usual 30 and a custom limit both select killing and respawning when the process has not exited.

        Raises:
            - AssertionError when the returned step does not match the expected kill-then-respawn action.
        """
        self.assertEqual( decide_interrupting_step( 30.0, exited=False, limit=30 ), KILL_THEN_RESPAWN )
        self.assertEqual( decide_interrupting_step( 2.0, exited=False, limit=2 ), KILL_THEN_RESPAWN )

    def test_never_waits_forever( self ):
        """
        Verify that decide_interrupting_step never returns a wait step for sampled durations.

        Ensures:
            - Asserts that `decide_interrupting_step` avoids a wait step for durations 30, 31, 600, and 86400 when the flag is False.

        Raises:
            - AssertionError when any tested duration produces a wait step.
        """
        self.assertTrue( all( decide_interrupting_step( t, False, 30 ) != WAIT for t in ( 30, 31, 600, 86400 ) ) )

    def test_record_carries_seconds_and_whether_forced( self ):
        """
        Verify interrupt exit records include elapsed seconds, forced status, and open call ID.

        Ensures:
            - `build_interrupt_exit_record` returns elapsed seconds, the forced flag, and the open call ID.
            - `open_call_id` defaults to `None` when omitted.

        Raises:
            - AssertionError when any returned record differs from the expected dictionary.
        """
        self.assertEqual( build_interrupt_exit_record( 100.0, 106.04, False, "call-7" ),
                          { "seconds": 6.04, "forced": False, "open_call_id": "call-7" } )
        self.assertEqual( build_interrupt_exit_record( 100.0, 130.0, True ),
                          { "seconds": 30.0, "forced": True, "open_call_id": None } )

    def test_record_refuses_a_backward_clock( self ):
        """
        Verify that build_interrupt_exit_record rejects a backward clock with ValueError.

        Ensures:
            - Calling build_interrupt_exit_record with 10.0 and 9.0 raises ValueError.

        Raises:
            - AssertionError when build_interrupt_exit_record does not raise ValueError.
        """
        with self.assertRaises( ValueError ):
            build_interrupt_exit_record( 10.0, 9.0, False )

    def test_forced_exit_is_not_a_crash( self ):
        """
        Verify that counts_as_crash returns False for both True and False inputs.

        Ensures:
            - counts_as_crash(True) and counts_as_crash(False) both evaluate to False.

        Raises:
            - AssertionError when counts_as_crash returns a truthy value for either input.
        """
        self.assertFalse( counts_as_crash( True ) )
        self.assertFalse( counts_as_crash( False ) )

    def test_limit_validation( self ):
        """
        Verify that validate_limit accepts valid integer strings and rejects invalid inputs.

        Ensures:
            - Valid strings such as "30" and " 10 " return their integer values.
            - Out-of-range, non-numeric, and empty strings raise ValueError.

        Raises:
            - nothing
        """
        self.assertEqual( validate_limit( "30" ), 30 )
        self.assertEqual( validate_limit( " 10 " ), 10 )
        for bad in ( "0", "4", "181", "thirty", "" ):
            with self.assertRaises( ValueError ):
                validate_limit( bad )


class TheProbe( unittest.TestCase ):

    """
    Tests protocol interrupt probe classification, capability notices, vetting, and routing.

    Verifies that classify_protocol_interrupt maps responses to expected outcomes and build_capability_notice emits notices only on changes. Also checks that probe results never fail vetting or alter the interrupt mode.
    """
    AGY_159 = 'stream input message event "control_request" is not supported yet'

    def test_agy_1_5_9_is_refused( self ):
        """
        Verify that classify_protocol_interrupt classifies self.AGY_159 as refused.

        Ensures:
            - Calling `classify_protocol_interrupt` with `self.AGY_159` and `has_result=True` returns `REFUSED`.

        Raises:
            - nothing
        """
        self.assertEqual( classify_protocol_interrupt( self.AGY_159, has_result=True ), REFUSED )

    def test_unknown_message_is_ignored( self ):
        """
        Verify that unrecognized protocol messages are classified as ignored.

        Ensures:
            - Unsupported stream input event warnings are classified as ignored.
            - Stream input messages missing the event field are classified as ignored.

        Raises:
            - AssertionError when either message is not classified as ignored.
        """
        self.assertEqual( classify_protocol_interrupt( None, False, 'warning: ignoring unsupported stream input message event "interrupt"' ), IGNORED )
        self.assertEqual( classify_protocol_interrupt( 'stream input message is missing the "event" field', True ), IGNORED )

    def test_a_clean_result_is_accepted( self ):
        """
        Verify that a clean protocol exit is classified as accepted.

        Ensures:
            - Both a clean result and an empty standard error stream yield the accepted classification.

        Raises:
            - AssertionError when either assertion fails.
        """
        self.assertEqual( classify_protocol_interrupt( None, has_result=True ), ACCEPTED )
        self.assertEqual( classify_protocol_interrupt( None, has_result=False, standard_error="" ), ACCEPTED )

    def test_anything_else_is_unreadable( self ):
        """
        Verify that unrecognized protocol interrupt inputs classify as unreadable.

        Ensures:
            - Both an unrecognized message and a stderr panic classify as unreadable.

        Raises:
            - AssertionError when either classification result is not unreadable.
        """
        self.assertEqual( classify_protocol_interrupt( "authentication required", True ), UNREADABLE )
        self.assertEqual( classify_protocol_interrupt( None, False, "panic: nil map" ), UNREADABLE )

    def test_no_notice_while_the_answer_holds( self ):
        """
        Verify that build_capability_notice returns None when the refused answer holds.

        Ensures:
            - build_capability_notice returns None when transitioning from None to refused.
            - build_capability_notice returns None when the refused status repeats.

        Raises:
            - nothing
        """
        self.assertIsNone( build_capability_notice( "agy", "1.5.9", None, REFUSED ) )
        self.assertIsNone( build_capability_notice( "agy", "1.6.0", REFUSED, REFUSED ) )

    def test_one_notice_on_a_change( self ):
        """
        Verify that build_capability_notice reports the agent, new state, and signal behavior.

        Ensures:
            - The notice for a refused-to-accepted transition includes the agent name and version.
            - The notice mentions the accepted state and that interruption still uses a signal.

        Raises:
            - AssertionError when the notice omits any expected substring.
        """
        notice = build_capability_notice( "agy", "1.6.0", REFUSED, ACCEPTED )
        self.assertIn( "agy 1.6.0", notice )
        self.assertIn( "'accepted'", notice )
        self.assertIn( "still interrupts by signal", notice )

    def test_first_reading_that_is_not_a_refusal_is_a_notice( self ):
        """
        Verify that a first accepted reading produces a notice containing "never read".

        Ensures:
            - `build_capability_notice` returns a string containing "never read" when given no prior reading and an accepted status.

        Raises:
            - AssertionError when the returned notice does not contain "never read".
        """
        self.assertIn( "never read", build_capability_notice( "jetski", "2026.11.1", None, ACCEPTED ) )

    def test_probe_never_refuses_a_version( self ):
        """
        Verify that vetting passes for every probe outcome.

        Ensures:
            - Assertion succeeds when vetting accepts refused, ignored, accepted, and unreadable outcomes.

        Raises:
            - AssertionError when vetting rejects any of the four outcomes.
        """
        self.assertTrue( all( vetting_passes( a ) for a in ( REFUSED, IGNORED, ACCEPTED, UNREADABLE ) ) )

    def test_probe_never_changes_the_route( self ):
        """
        Verify that probing preserves the interrupt mode for accepted and refused outcomes.

        Ensures:
            - Signal mode remains unchanged after an accepted probe outcome.
            - Control mode remains unchanged after a refused probe outcome.

        Raises:
            - AssertionError when `get_interrupt_mode_after_probe` returns a different mode.
        """
        self.assertEqual( get_interrupt_mode_after_probe( "signal", ACCEPTED ), "signal" )
        self.assertEqual( get_interrupt_mode_after_probe( "control", REFUSED ), "control" )


if __name__ == "__main__":
    unittest.main()
