"""
Unit tests for event dataclasses and session state enum in uhw_kernel.events.

Verifies default values, isolated mutable defaults, required field ordering, and the six session state values.
"""
from dataclasses import fields

from uhw_kernel.events import EngineEvent, InboundMessage, ResponsePyramid, SessionState


def test_engine_event_defaults():
    """
    Verify EngineEvent optional fields default to empty values when omitted.

    Ensures:
        - EngineEvent("text") sets text to "", conversation_id and status to None, and raw to {}.

    Raises:
        - AssertionError when any default field value differs from expected.
    """
    event = EngineEvent( "text" )
    assert ( event.text, event.conversation_id, event.status, event.raw ) == ( "", None, None, {} )


def test_engine_event_raw_is_not_shared():
    """
    Verify that two EngineEvent instances do not share their raw dictionary.

    Ensures:
        - Mutating one EngineEvent instance's raw mapping leaves another instance's raw mapping empty.

    Raises:
        - AssertionError when two EngineEvent instances share the same raw dictionary.
    """
    first, second = EngineEvent( "init" ), EngineEvent( "init" )
    first.raw[ "x" ] = 1
    assert second.raw == {}


def test_inbound_message_requires_the_first_seven_fields():
    """
    Verify InboundMessage declares its seven required fields first and defaults the rest.

    Ensures:
        - The first seven dataclass fields match the expected positional order.
        - Optional fields answered_by and raw default to None and an empty dict.

    Raises:
        - AssertionError when field ordering or default values do not match.
    """
    names    = [ field.name for field in fields( InboundMessage ) ]
    message  = InboundMessage( "p", "n", "voice", "web", "hi", False, 1.0 )
    assert names[ :7 ] == [ "persona_id", "notification_id", "kind", "channel", "text", "urgent", "received_at" ]
    assert message.answered_by is None and message.raw == {}


def test_response_pyramid_defaults():
    """
    Verify default field values and independent repair_reasons lists on ResponsePyramid.

    Ensures:
        - Optional fields default to None, flags default to False, and repair_reasons defaults to an empty list.
        - Separate ResponsePyramid instances do not share the same repair_reasons list.

    Raises:
        - AssertionError when a default value or list isolation check fails.
    """
    pyramid = ResponsePyramid( [ "a" ] )
    assert ( pyramid.abstract, pyramid.document, pyramid.document_mode, pyramid.document_path ) == ( None, None, None, None )
    assert ( pyramid.needs_repair, pyramid.abstract_spilled, pyramid.repair_reasons ) == ( False, False, [] )
    assert ResponsePyramid( [ "b" ] ).repair_reasons is not pyramid.repair_reasons


def test_session_state_is_the_closed_set_of_eight():
    """
    Verify that SessionState defines the eight expected string values in order.

    Ensures:
        - SessionState enumerates idle, busy, awaiting_human, quota_blocked, login_held, interrupting, respawning, and closed in order.
        - SessionState.idle compares equal to the string "idle".

    Raises:
        - AssertionError when the enum values, order, or string equality check fails.
    """
    assert [ state.value for state in SessionState ] == [ "idle", "busy", "awaiting_human", "quota_blocked", "login_held", "interrupting", "respawning", "closed" ]
    assert SessionState.idle == "idle"
