"""
Unit test of the `host_guard` fixture's wiring, written apart from the fix.

The fixture must watch the account registry from the start, or a row a test VM test leaves open goes unseen.
"""
from uhw_kernel.tests.lupin_clone import ACCOUNT_REGISTRY


def test_the_host_guard_fixture_watches_the_account_registry( host_guard ):
    """Verify the fixture's guard holds the account registry path and nothing else."""
    assert host_guard.registry_paths == [ ACCOUNT_REGISTRY ], host_guard.registry_paths
