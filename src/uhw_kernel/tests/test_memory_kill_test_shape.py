import unittest

from uhw_kernel.tests.memory_kill_test_shape import ( ALLOCATION_BYTES, CAP_BYTES, MEBIBYTE, build_allocator_command, describe_control_not_applicable,
                                                     find_cap_fault, is_control_applicable, is_kill_proved )

SCOPE = "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/lupin.slice/lupin-personas.slice/lupin-persona-p1.scope"


class TheCap( unittest.TestCase ):

    def test_the_ruled_cap_sits_between_the_engines_start_and_the_allocation( self ):
        self.assertEqual( CAP_BYTES, 402653184 )
        self.assertIsNone( find_cap_fault( CAP_BYTES ) )

    def test_the_specs_first_cap_and_the_next_leave_the_engine_no_room( self ):
        for cap in ( 64, 128, 151 ):
            self.assertIn( "no room to start", find_cap_fault( cap * MEBIBYTE ) )

    def test_a_cap_the_allocation_fits_under_is_refused( self ):
        self.assertIn( "lets the allocation of 512 MiB fit", find_cap_fault( 512 * MEBIBYTE ) )


class TheAllocator( unittest.TestCase ):

    def test_the_command_starts_through_the_user_manager_and_sets_no_memory_property( self ):
        command = build_allocator_command( "capacity-6-allocator", SCOPE )
        self.assertEqual( command[ :3 ], [ "systemd-run", "--user", "--scope" ] )
        self.assertFalse( any( "MemoryMax" in word or "--slice" in word for word in command ) )
        self.assertEqual( command[ -2: ], [ SCOPE, str( ALLOCATION_BYTES ) ] )

    def test_a_path_outside_the_control_group_tree_and_an_empty_allocation_are_refused( self ):
        with self.assertRaises( ValueError ): build_allocator_command( "unit", "/tmp/scope" )
        with self.assertRaises( ValueError ): build_allocator_command( "unit", SCOPE, 0 )


class TheKill( unittest.TestCase ):

    RECORD = { "last_current_bytes": 398000000, "peak_bytes": 402653184, "cap_bytes": 402653184, "slice_bound": False, "killer": "cgroup" }

    def test_the_kernels_record_of_a_kill_by_the_cap_proves_it( self ):
        self.assertTrue( is_kill_proved( 137, [ self.RECORD ] ) )
        self.assertTrue( is_kill_proved( 137, [ self.RECORD, self.RECORD ] ) )      # the engine died with the allocator: measured under 384 MiB

    def test_no_record_a_surviving_allocator_or_another_killer_does_not( self ):
        self.assertFalse( is_kill_proved( 137, [] ) )                               # killed, and the kernel never said so: the failure of 12:53
        self.assertFalse( is_kill_proved( 0, [ self.RECORD ] ) )
        self.assertFalse( is_kill_proved( 137, [ dict( self.RECORD, killer="oomd" ) ] ) )


class TheControl( unittest.TestCase ):

    def test_it_applies_only_where_the_host_has_swap( self ):
        self.assertFalse( is_control_applicable( 0 ) )                  # the test VM
        self.assertTrue( is_control_applicable( 4 * 1024 ** 3 ) )       # the development server

    def test_the_sentence_names_the_swap_figure( self ):
        self.assertIn( "SwapTotal is 0", describe_control_not_applicable( 0 ) )


if __name__ == "__main__":
    unittest.main()
