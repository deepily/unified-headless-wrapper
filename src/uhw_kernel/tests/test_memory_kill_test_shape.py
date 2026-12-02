import unittest

from uhw_kernel.tests.memory_kill_test_shape import ( ALLOCATION_BYTES, CAP_BYTES, MEBIBYTE, build_allocator_command, describe_control_not_applicable,
                                     find_cap_fault, is_control_applicable, is_kill_proved, read_oom_kill_count )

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

    def test_the_count_is_read_from_memory_events( self ):
        self.assertEqual( read_oom_kill_count( "low 0\nhigh 0\nmax 41\noom 2\noom_kill 2\noom_group_kill 0\n" ), 2 )
        self.assertEqual( read_oom_kill_count( "low 0\n" ), 0 )

    def test_one_kill_or_two_proves_it_and_a_surviving_allocator_does_not( self ):
        self.assertTrue( is_kill_proved( 137, 0, 1 ) )
        self.assertTrue( is_kill_proved( 137, 0, 2 ) )      # the engine died with the allocator: measured under 384 MiB
        self.assertFalse( is_kill_proved( 0, 0, 0 ) )
        self.assertFalse( is_kill_proved( 137, 1, 1 ) )     # a kill, but not one the scope counted after the allocator began


class TheControl( unittest.TestCase ):

    def test_it_applies_only_where_the_host_has_swap( self ):
        self.assertFalse( is_control_applicable( 0 ) )                  # the test VM
        self.assertTrue( is_control_applicable( 4 * 1024 ** 3 ) )       # the development server

    def test_the_sentence_names_the_swap_figure( self ):
        self.assertIn( "SwapTotal is 0", describe_control_not_applicable( 0 ) )


if __name__ == "__main__":
    unittest.main()
