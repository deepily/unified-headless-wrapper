"""Tests of the shared checkers: one fraction, one allowed word, one held-turn advice."""
import pytest

from uhw_kernel.config.configuration_tables import ConfigurationError, check_fraction, check_word
from uhw_kernel.manager_advice import ADVISE, INTERRUPT, build_held_advice, build_held_call_advice, build_quiet_turn_advice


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
