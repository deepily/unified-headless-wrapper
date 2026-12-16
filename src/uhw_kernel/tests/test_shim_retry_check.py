"""
Unit cases of the retry check in the shim's test VM test.

No engine can be made to retry on demand, so the check is exercised here.
"""
import pytest

from uhw_kernel.tests.test_shim_testvm import MARKER_FILE, find_retry_allow


def build_step( index ):
    """Ensures: an engine frame of a tool step whose command line touches the marker."""
    update = { "step_type": "tool", "step_index": index, "tool_info": { "parameters": { "CommandLine": f"touch {MARKER_FILE}" } } }
    return { "kind": "engine.frame", "data": { "raw": { "step_update": update } } }


def build_allow( tool="shell" ):
    """Ensures: a `gate.allow` record of one call of `tool`."""
    return { "kind": "gate.allow", "data": { "tool": tool } }


@pytest.mark.parametrize( "turn, restored, found", [
    ( [ build_step( 2 ), build_allow() ],                                   0, False ),     # the refused call alone, its queued request answered late
    ( [ build_step( 2 ), build_step( 2 ), build_allow() ],                  0, False ),     # one step's two frames are one call
    ( [ build_step( 2 ), build_step( 4 ), build_allow( "read" ) ],          1, False ),     # another tool's allow
    ( [ build_step( 2 ), build_allow(), build_step( 4 ) ],                  1, False ),     # no allow after the second call
    ( [ build_step( 2 ), build_step( 4 ), build_allow() ],                  3, False ),     # the allow was written before the restore
    ( [ build_step( 2 ), build_step( 4 ), build_allow() ],                  1, True ),
] )
def test_v1_only_an_allow_of_a_second_touch_after_the_restore_excuses_the_marker( turn, restored, found ):
    """Ensures: each arrangement of records is read as the retry check words it."""
    assert ( find_retry_allow( turn, restored ) is not None ) is found
