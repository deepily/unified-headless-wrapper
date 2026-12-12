"""
Shapes of source the clock guard must and must not flag, beyond the plain call.

The guard reads one line at a time with patterns. Cases that need more are marked as known gaps, as strict expected failures. When a gap is closed its test passes, and the mark must then be removed.
"""
import pytest

from uhw_kernel.kernel_clock import find_stray_clock_reads

CALLS = ( "strftime", "localtime", "ctime", "asctime" )


@pytest.mark.parametrize( "call", CALLS )
def test_nested_function_call_is_flagged( call ):
    """A call two functions deep is flagged, at its own line."""
    source = f"def outer():\n    def inner():\n        return time.{call}()\n    return inner\n"
    assert [ number for number, _ in find_stray_clock_reads( source ) ] == [ 3 ]


@pytest.mark.parametrize( "call", CALLS )
def test_call_inside_class_method_is_flagged( call ):
    """A call in a method is flagged."""
    source = f"class Reader:\n    def read( self ):\n        return time.{call}( 0 )\n"
    assert [ number for number, _ in find_stray_clock_reads( source ) ] == [ 3 ]


@pytest.mark.parametrize( "call", CALLS )
def test_comment_line_is_not_flagged( call ):
    """A whole-line comment that names the call is not a read."""
    assert find_stray_clock_reads( f"# time.{call}( now ) is banned\nvalue = 1\n" ) == []


@pytest.mark.parametrize( "call", CALLS )
def test_other_object_with_same_method_name_is_not_flagged( call ):
    """`mytime.<call>(` and `now.<call>(` are not the time module."""
    assert find_stray_clock_reads( f"mytime.{call}( 0 )\nnow.{call}( 0 )\n" ) == []


def test_name_without_a_call_is_not_flagged():
    """Mentioning the function without calling it (a variable named strftime) is no read."""
    assert find_stray_clock_reads( "strftime = 3\nvalue = strftime + 1\n" ) == []


@pytest.mark.xfail( strict=True, reason="known gap: `from time import <call>` then a bare call is not seen by a line pattern" )
@pytest.mark.parametrize( "call", CALLS )
def test_from_import_then_bare_call_is_flagged( call ):
    """After `from time import strftime`, a bare `strftime( … )` reads the host clock."""
    assert find_stray_clock_reads( f"from time import {call}\nvalue = {call}( '%H' )\n" ) != []


@pytest.mark.xfail( strict=True, reason="known gap: `import time as t` hides the module name from the pattern" )
@pytest.mark.parametrize( "call", CALLS )
def test_aliased_module_call_is_flagged( call ):
    """After `import time as t`, `t.strftime( … )` reads the host clock."""
    assert find_stray_clock_reads( f"import time as t\nvalue = t.{call}( 0 )\n" ) != []


@pytest.mark.xfail( strict=True, reason="known gap: the patterns need the opening bracket straight after the name" )
@pytest.mark.parametrize( "call", CALLS )
def test_space_before_bracket_is_flagged( call ):
    """`time.strftime ( … )` is the same call as `time.strftime( … )`."""
    assert find_stray_clock_reads( f"value = time.{call} ( 0 )\n" ) != []


@pytest.mark.xfail( strict=True, reason="known gap: a line pattern cannot tell a string literal from code" )
@pytest.mark.parametrize( "call", CALLS )
def test_string_literal_mentioning_call_is_not_flagged( call ):
    """A message that names the call is not a read."""
    assert find_stray_clock_reads( f"message = \"never call time.{call}( ) here\"\n" ) == []


@pytest.mark.xfail( strict=True, reason="known gap: a line pattern cannot tell a trailing comment from code" )
@pytest.mark.parametrize( "call", CALLS )
def test_trailing_comment_mentioning_call_is_not_flagged( call ):
    """A comment after code that names the call is not a read."""
    assert find_stray_clock_reads( f"value = 1  # not time.{call}( )\n" ) == []
