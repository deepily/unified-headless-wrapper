"""
Unit tests for memory-kill test shape helpers.

Covers cap validation, allocator command construction, kill-proof evaluation, and swap-based control applicability in uhw_kernel.tests.memory_kill_test_shape.
"""
import unittest

from uhw_kernel.tests.memory_kill_test_shape import ( ALLOCATION_BYTES, CAP_BYTES, MEBIBYTE, build_allocator_command, describe_control_not_applicable,
                                                     find_cap_fault, is_control_applicable, is_kill_proved )

SCOPE = "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/lupin.slice/lupin-personas.slice/lupin-persona-p1.scope"


class TheCap( unittest.TestCase ):

    """
    Tests the memory cap value and its fault-checking bounds.

    Checks that the configured cap passes validation with no fault. Verifies that smaller caps report no room for the engine to start. Verifies that a 512 MiB cap is rejected because the allocation fits under it.
    """
    def test_the_ruled_cap_sits_between_the_engines_start_and_the_allocation( self ):
        """
        Verify the byte cap equals 402653184 and passes the cap fault check.

        Ensures:
            - The byte cap equals 402653184.
            - find_cap_fault returns None for that cap value.

        Raises:
            - AssertionError when the cap value differs or find_cap_fault returns a fault.
        """
        self.assertEqual( CAP_BYTES, 402653184 )
        self.assertIsNone( find_cap_fault( CAP_BYTES ) )

    def test_the_specs_first_cap_and_the_next_leave_the_engine_no_room( self ):
        """
        Verify that 64, 128, and 151 MiB caps report no room to start.

        Ensures:
            - `find_cap_fault` returns a message containing "no room to start" for each tested cap.

        Raises:
            - AssertionError when any tested cap fault message omits "no room to start".
        """
        for cap in ( 64, 128, 151 ):
            self.assertIn( "no room to start", find_cap_fault( cap * MEBIBYTE ) )

    def test_a_cap_the_allocation_fits_under_is_refused( self ):
        """
        Verify that find_cap_fault reports a fault when a 512 MiB allocation fits under the cap.

        Ensures:
            - The fault message for a 512 MiB cap includes "lets the allocation of 512 MiB fit".

        Raises:
            - AssertionError when the fault message lacks the expected substring.
        """
        self.assertIn( "lets the allocation of 512 MiB fit", find_cap_fault( 512 * MEBIBYTE ) )


class TheAllocator( unittest.TestCase ):

    """
    Tests command construction and input validation for build_allocator_command.

    Verifies that the command launches via systemd-run without memory properties and rejects invalid scope paths or zero allocations.
    """
    def test_the_command_starts_through_the_user_manager_and_sets_no_memory_property( self ):
        """
        Verify build_allocator_command uses systemd-run --user --scope without memory limits.

        Ensures:
            - The command starts with `systemd-run`, `--user`, and `--scope`.
            - No command argument contains `MemoryMax` or `--slice`.
            - The command ends with the scope and allocation byte count.

        Raises:
            - AssertionError when any command-shape assertion fails.
        """
        command = build_allocator_command( "capacity-6-allocator", SCOPE )
        self.assertEqual( command[ :3 ], [ "systemd-run", "--user", "--scope" ] )
        self.assertFalse( any( "MemoryMax" in word or "--slice" in word for word in command ) )
        self.assertEqual( command[ -2: ], [ SCOPE, str( ALLOCATION_BYTES ) ] )

    def test_a_path_outside_the_control_group_tree_and_an_empty_allocation_are_refused( self ):
        """
        Verify build_allocator_command rejects invalid scope paths and zero allocations.

        Ensures:
            - build_allocator_command raises ValueError for a path outside the control group tree.
            - build_allocator_command raises ValueError when the allocation size is zero.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ): build_allocator_command( "unit", "/tmp/scope" )
        with self.assertRaises( ValueError ): build_allocator_command( "unit", SCOPE, 0 )


class TheKill( unittest.TestCase ):

    """
    Tests that is_kill_proved requires exit code 137 and a cgroup kill record.

    Checks single and multiple cgroup kill records against exit code 137. Verifies rejection when records are absent, exit code is 0, or another killer acted.
    """
    RECORD = { "last_current_bytes": 398000000, "peak_bytes": 402653184, "cap_bytes": 402653184, "slice_bound": False, "killer": "cgroup" }

    def test_the_kernels_record_of_a_kill_by_the_cap_proves_it( self ):
        """
        Verify that exit code 137 with kernel kill records proves a cap kill.

        Checks both a single record and two records when the engine dies with the allocator.

        Ensures:
            - `is_kill_proved` returns True for exit code 137 with one or two kill records.

        Raises:
            - AssertionError when `is_kill_proved` returns False for either case.
        """
        self.assertTrue( is_kill_proved( 137, [ self.RECORD ] ) )
        self.assertTrue( is_kill_proved( 137, [ self.RECORD, self.RECORD ] ) )      # the engine died with the allocator: measured under 384 MiB

    def test_no_record_a_surviving_allocator_or_another_killer_does_not( self ):
        """
        Verify is_kill_proved returns False without a matching kernel kill record.

        Ensures:
            - `is_kill_proved` returns False for exit code 137 with no records.
            - `is_kill_proved` returns False for exit code 0 with `self.RECORD`.
            - `is_kill_proved` returns False for exit code 137 when `killer` is `"oomd"`.

        Raises:
            - AssertionError when any `is_kill_proved` call returns a truthy value.
        """
        self.assertFalse( is_kill_proved( 137, [] ) )                               # killed, and the kernel never said so: the failure of 12:53
        self.assertFalse( is_kill_proved( 0, [ self.RECORD ] ) )
        self.assertFalse( is_kill_proved( 137, [ dict( self.RECORD, killer="oomd" ) ] ) )


class TheControl( unittest.TestCase ):

    """
    Tests swap-based applicability and reporting for the control.

    Verifies that is_control_applicable requires nonzero swap. Also checks that describe_control_not_applicable includes the SwapTotal value.
    """
    def test_it_applies_only_where_the_host_has_swap( self ):
        """
        Verify that is_control_applicable returns True only when swap size is positive.

        Ensures:
            - Zero swap reports the control as inapplicable.
            - A 4 GiB swap size reports the control as applicable.

        Raises:
            - AssertionError when is_control_applicable returns an unexpected boolean.
        """
        self.assertFalse( is_control_applicable( 0 ) )                  # the test VM
        self.assertTrue( is_control_applicable( 4 * 1024 ** 3 ) )       # the development server

    def test_the_sentence_names_the_swap_figure( self ):
        """
        Verify describe_control_not_applicable(0) includes "SwapTotal is 0".

        Ensures:
            - The returned sentence contains "SwapTotal is 0" when passed 0.

        Raises:
            - AssertionError when the returned sentence omits "SwapTotal is 0".
        """
        self.assertIn( "SwapTotal is 0", describe_control_not_applicable( 0 ) )


if __name__ == "__main__":
    unittest.main()
