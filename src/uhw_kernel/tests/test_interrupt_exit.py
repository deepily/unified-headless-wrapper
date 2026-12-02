import unittest
from uhw_kernel.interrupt_exit import *


class TheBound( unittest.TestCase ):

    def test_default_is_thirty( self ):
        self.assertEqual( INTERRUPT_EXIT_SECONDS, 30 )

    def test_waits_inside_the_limit( self ):
        self.assertEqual( decide_interrupting_step( 6.0, exited=False ), WAIT )
        self.assertEqual( decide_interrupting_step( 29.9, exited=False ), WAIT )

    def test_exit_respawns_whenever_it_comes( self ):
        self.assertEqual( decide_interrupting_step( 0.1, exited=True ), RESPAWN )
        self.assertEqual( decide_interrupting_step( 45.0, exited=True ), RESPAWN )

    def test_kills_at_the_limit( self ):
        self.assertEqual( decide_interrupting_step( 30.0, exited=False ), KILL_THEN_RESPAWN )
        self.assertEqual( decide_interrupting_step( 2.0, exited=False, limit=2 ), KILL_THEN_RESPAWN )

    def test_never_waits_forever( self ):
        self.assertTrue( all( decide_interrupting_step( t, False ) != WAIT for t in ( 30, 31, 600, 86400 ) ) )

    def test_record_carries_seconds_and_whether_forced( self ):
        self.assertEqual( build_interrupt_exit_record( 100.0, 106.04, False, "call-7" ),
                          { "seconds": 6.04, "forced": False, "open_call_id": "call-7" } )
        self.assertEqual( build_interrupt_exit_record( 100.0, 130.0, True ),
                          { "seconds": 30.0, "forced": True, "open_call_id": None } )

    def test_record_refuses_a_backward_clock( self ):
        with self.assertRaises( ValueError ):
            build_interrupt_exit_record( 10.0, 9.0, False )

    def test_forced_exit_is_not_a_crash( self ):
        self.assertFalse( counts_as_crash( True ) )
        self.assertFalse( counts_as_crash( False ) )

    def test_limit_validation( self ):
        self.assertEqual( validate_limit( "30" ), 30 )
        self.assertEqual( validate_limit( " 10 " ), 10 )
        for bad in ( "0", "4", "181", "thirty", "" ):
            with self.assertRaises( ValueError ):
                validate_limit( bad )


class TheProbe( unittest.TestCase ):

    AGY_159 = 'stream input message event "control_request" is not supported yet'

    def test_agy_1_5_9_is_refused( self ):
        self.assertEqual( classify_protocol_interrupt( self.AGY_159, has_result=True ), REFUSED )

    def test_unknown_message_is_ignored( self ):
        self.assertEqual( classify_protocol_interrupt( None, False, 'warning: ignoring unsupported stream input message event "interrupt"' ), IGNORED )
        self.assertEqual( classify_protocol_interrupt( 'stream input message is missing the "event" field', True ), IGNORED )

    def test_a_clean_result_is_accepted( self ):
        self.assertEqual( classify_protocol_interrupt( None, has_result=True ), ACCEPTED )
        self.assertEqual( classify_protocol_interrupt( None, has_result=False, standard_error="" ), ACCEPTED )

    def test_anything_else_is_unreadable( self ):
        self.assertEqual( classify_protocol_interrupt( "authentication required", True ), UNREADABLE )
        self.assertEqual( classify_protocol_interrupt( None, False, "panic: nil map" ), UNREADABLE )

    def test_no_notice_while_the_answer_holds( self ):
        self.assertIsNone( build_capability_notice( "agy", "1.5.9", None, REFUSED ) )
        self.assertIsNone( build_capability_notice( "agy", "1.6.0", REFUSED, REFUSED ) )

    def test_one_notice_on_a_change( self ):
        notice = build_capability_notice( "agy", "1.6.0", REFUSED, ACCEPTED )
        self.assertIn( "agy 1.6.0", notice )
        self.assertIn( "'accepted'", notice )
        self.assertIn( "still interrupts by signal", notice )

    def test_first_reading_that_is_not_a_refusal_is_a_notice( self ):
        self.assertIn( "never read", build_capability_notice( "jetski", "2026.11.1", None, ACCEPTED ) )

    def test_probe_never_refuses_a_version( self ):
        self.assertTrue( all( vetting_passes( a ) for a in ( REFUSED, IGNORED, ACCEPTED, UNREADABLE ) ) )

    def test_probe_never_changes_the_route( self ):
        self.assertEqual( get_interrupt_mode_after_probe( "signal", ACCEPTED ), "signal" )
        self.assertEqual( get_interrupt_mode_after_probe( "control", REFUSED ), "control" )


if __name__ == "__main__":
    unittest.main()
