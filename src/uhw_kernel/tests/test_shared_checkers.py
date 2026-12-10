"""Tests of the shared checkers: one fraction, one allowed word, one held-turn advice."""
import asyncio
import threading
import types

import pytest

from uhw_kernel.config.configuration_tables import ConfigurationError, _parse_fraction, check_fraction, check_word
from uhw_kernel.config.quota_settings import RESERVE_MODE, parse_open_fraction, parse_reserve_mode
from uhw_kernel.manager_advice import ADVISE, INTERRUPT, build_held_advice, build_held_call_advice, build_quiet_turn_advice
from uhw_kernel.persona_host import PersonaHost


def test_check_fraction_keeps_the_open_and_the_closed_bound():
    """
    Verify the fraction checker keeps both bounds.

    Ensures:
        - 1 passes when closed and fails when open; 0 fails both; text that is no number fails naming the setting
    """
    assert check_fraction( "k", "1", True ) == 1.0
    with pytest.raises( ConfigurationError ): check_fraction( "k", "1", False )
    with pytest.raises( ConfigurationError ): check_fraction( "k", "0", True )
    with pytest.raises( ConfigurationError ) as caught: check_fraction( "k", "x", True )
    assert "not a number" in str( caught.value )


def test_check_word_lowercases_strips_and_shows_the_given_value():
    """
    Verify the word checker normalizes and shows the right value.

    Ensures:
        - returns the stripped lowercase word; the error shows `shown` when given, else the raw value
    """
    assert check_word( "k", " Never ", ( "never", "allow" ) ) == "never"
    with pytest.raises( ConfigurationError ) as raw: check_word( "k", " Maybe ", ( "never", "allow" ) )
    assert "' Maybe '" in str( raw.value )
    with pytest.raises( ConfigurationError ) as shown: check_word( "k", " Maybe ", ( "never", "allow" ), shown="maybe" )
    assert "'maybe'" in str( shown.value ) and "' Maybe '" not in str( shown.value )


def test_the_held_call_and_the_quiet_turn_share_one_action_check_and_one_suffix():
    """
    Verify both held-turn advices share one action check and suffix.

    Ensures:
        - both refuse an unknown action with the same words and end in the same suffix for each action
    """
    for build in ( lambda action: build_held_call_advice( "Ann", "Bash", 5, action ), lambda action: build_quiet_turn_advice( "Ann", 5, action ), lambda action: build_held_advice( "x.", action ) ):
        with pytest.raises( ValueError ): build( "ignore" )
        assert build( INTERRUPT ).body.endswith( " It has been interrupted." )
        assert build( ADVISE ).body.endswith( " It is not interrupted: its settings say advise only." )


def test_the_range_words_follow_the_closed_flag_at_every_caller():
    """
    Verify each caller's closed flag reaches the checker and the error words follow.

    Ensures:
        - a closed range says "at most 1" and an open range says "below 1"
        - `parse_open_fraction` and the pairs wrapper refuse 1 when open; the wrapper accepts 1 when closed
    """
    with pytest.raises( ConfigurationError ) as closed: check_fraction( "k", "2", True )
    assert "at most 1" in str( closed.value )
    with pytest.raises( ConfigurationError ) as opened: check_fraction( "k", "1", False )
    assert "below 1" in str( opened.value )
    with pytest.raises( ConfigurationError ): parse_open_fraction( { "k": "1" }, "k" )
    with pytest.raises( ConfigurationError ): _parse_fraction( { "k": "1" }, "k", False )
    assert _parse_fraction( { "k": "1" }, "k", True ) == 1.0


def test_the_reserve_mode_error_shows_the_stripped_lowercase_word():
    """
    Verify the reserve mode refusal shows the stripped lowercase word.

    Ensures:
        - the refusal shows 'maybe' for ' Maybe '
    """
    with pytest.raises( ConfigurationError ) as caught: parse_reserve_mode( { RESERVE_MODE: " Maybe " } )
    assert "'maybe'" in str( caught.value ) and "' Maybe '" not in str( caught.value )


def test_the_host_hands_a_function_to_the_loop_unless_it_is_on_a_loop_already():
    """
    Verify run_on_loop hops to the kernel loop only for an off-loop caller.

    Ensures:
        - a plain thread's function runs on the loop's thread and its result comes back
        - a function called from inside another running loop runs in the calling thread, without a hop
    """
    loop    = asyncio.new_event_loop()
    thread  = threading.Thread( target=loop.run_forever, daemon=True )
    thread.start()
    try:
        host = types.SimpleNamespace( loop=loop )
        assert PersonaHost.run_on_loop( host, threading.get_ident ) == thread.ident
        other = asyncio.new_event_loop()
        async def inside():
            """Ensures: whether the function ran in this thread."""
            return PersonaHost.run_on_loop( host, threading.get_ident ) == threading.get_ident()
        assert other.run_until_complete( inside() )
        other.close()
    finally:
        loop.call_soon_threadsafe( loop.stop )
        thread.join( 5 )
        loop.close()
