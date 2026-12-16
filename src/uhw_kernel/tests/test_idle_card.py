"""
The idle card's four functions: the reference module's ten tests.
"""
import pytest

from uhw_kernel.turn_end import HONORED, NOT_OWED, decide_idle_card, is_person_message, mark_idle_card_due, render_idle_card


def test_only_a_voice_message_counts():
    """
    Verify no other kind is a person's.

    Ensures:
        - a `voice` message stamped as a person's counts and no other kind does

    Raises:
        - AssertionError when it does not
    """
    assert is_person_message( "voice", "web", "human_to_ai" )
    for kind in ( "dm", "answer", "kernel", "broadcast" ):
        assert not is_person_message( kind, "web", "human_to_ai" )


def test_a_message_through_the_route_is_a_persons():
    """
    Verify both of the operator route's channels count.

    Ensures:
        - a `voice` message on either route channel counts

    Raises:
        - AssertionError when it does not
    """
    assert all( is_person_message( "voice", channel ) for channel in ( "cli", "console" ) )


def test_a_socket_frame_counts_only_when_stamped_as_a_persons():
    """
    Verify Lupin's default stamp, no stamp and an AI's stamp do not count.

    Ensures:
        - only the direction `human_to_ai` counts on the socket

    Raises:
        - AssertionError when it does not
    """
    assert is_person_message( "voice", "web", "human_to_ai" )
    for direction in ( "ai_to_human", None, "", "ai_to_ai" ):
        assert not is_person_message( "voice", "web", direction )


def test_a_persons_message_anywhere_in_the_envelope_marks_the_card_due():
    """
    Verify the envelope's order decides nothing.

    Ensures:
        - a person's message marks the card due wherever it stands

    Raises:
        - AssertionError when it does not
    """
    person, peer, unstamped = ( "voice", "web", "human_to_ai" ), ( "dm", None, "ai_to_ai" ), ( "voice", "web", "ai_to_human" )
    assert mark_idle_card_due( False, [ peer, person ] ) and mark_idle_card_due( False, [ person, peer ] )
    assert not mark_idle_card_due( False, [ peer, unstamped, ( "kernel", None, None ), ( "broadcast", None, None ), ( "answer", None, None ) ] )


def test_a_later_turn_without_a_person_keeps_the_debt():
    """
    Verify a poke or a peer after the person's turn keeps the card due.

    Ensures:
        - a card already due stays due

    Raises:
        - AssertionError when it does not
    """
    assert mark_idle_card_due( True, [ ( "kernel", None, None ) ] ) and mark_idle_card_due( True, [ ( "dm", None, "ai_to_ai" ) ] )


def test_turn_end_7_one_card_after_voice_and_none_otherwise():
    """
    Verify a settled verdict posts when due and clears.

    Ensures:
        - a settled verdict posts only a card that is due, and clears the debt

    Raises:
        - AssertionError when it does not
    """
    for outcome in ( NOT_OWED, HONORED ):
        due, none = decide_idle_card( outcome, True ), decide_idle_card( outcome, False )
        assert ( due.post, due.idle_card_due, none.post, none.idle_card_due ) == ( True, False, False, False )


def test_a_repeat_idle_posts_nothing():
    """
    Verify the next tick posts nothing.

    Ensures:
        - the second settled verdict posts nothing

    Raises:
        - AssertionError when it does not
    """
    first  = decide_idle_card( NOT_OWED, True )
    second = decide_idle_card( NOT_OWED, first.idle_card_due )
    assert ( first.post, second.post ) == ( True, False )


def test_an_unsettled_verdict_keeps_the_debt_and_posts_nothing():
    """
    Verify four unsettled outcomes leave the debt.

    Ensures:
        - an unsettled outcome posts nothing and leaves the debt

    Raises:
        - AssertionError when it does not
    """
    for outcome in ( "unknown", "cap_reached", "poke", "start_queued" ):
        kept = decide_idle_card( outcome, True )
        assert ( kept.post, kept.idle_card_due ) == ( False, True )


def test_the_switch_off_posts_nothing_and_clears_the_debt():
    """
    Verify the switch off drops the card.

    Ensures:
        - with the switch off nothing is posted and the debt is cleared

    Raises:
        - AssertionError when it does not
    """
    off = decide_idle_card( NOT_OWED, True, idle_card_enabled=False )
    assert ( off.post, off.idle_card_due ) == ( False, False )


def test_the_card_is_low_and_says_what_is_true():
    """
    Verify both sentences and the refusal of another outcome.

    Ensures:
        - both sentences are low `info` cards and another outcome raises

    Raises:
        - AssertionError when it does not
    """
    assert render_idle_card( "Ada", NOT_OWED ) == { "message": "Ada is idle. Nothing is owed.", "priority": "low", "type": "info" }
    assert render_idle_card( "Ada", HONORED, 1, "waiting on the review" )[ "message" ] == "Ada is idle. 1 owed item waits under its hold: waiting on the review"
    assert render_idle_card( "Ada", HONORED, 3, "waiting on the review" )[ "message" ] == "Ada is idle. 3 owed items wait under its hold: waiting on the review"
    with pytest.raises( ValueError ):
        render_idle_card( "Ada", "unknown" )
