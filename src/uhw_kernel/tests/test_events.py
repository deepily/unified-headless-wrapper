from dataclasses import fields

from uhw_kernel.events import EngineEvent, InboundMessage, ResponsePyramid, SessionState


def test_engine_event_defaults():
    event = EngineEvent( "text" )
    assert ( event.text, event.conversation_id, event.status, event.raw ) == ( "", None, None, {} )


def test_engine_event_raw_is_not_shared():
    first, second = EngineEvent( "init" ), EngineEvent( "init" )
    first.raw[ "x" ] = 1
    assert second.raw == {}


def test_inbound_message_requires_the_first_seven_fields():
    names    = [ field.name for field in fields( InboundMessage ) ]
    message  = InboundMessage( "p", "n", "voice", "web", "hi", False, 1.0 )
    assert names[ :7 ] == [ "persona_id", "notification_id", "kind", "channel", "text", "urgent", "received_at" ]
    assert message.answered_by is None and message.raw == {}


def test_response_pyramid_defaults():
    pyramid = ResponsePyramid( [ "a" ] )
    assert ( pyramid.abstract, pyramid.document, pyramid.document_mode, pyramid.document_path ) == ( None, None, None, None )
    assert ( pyramid.needs_repair, pyramid.abstract_spilled, pyramid.repair_reasons ) == ( False, False, [] )
    assert ResponsePyramid( [ "b" ] ).repair_reasons is not pyramid.repair_reasons


def test_session_state_is_the_closed_set_of_six():
    assert [ state.value for state in SessionState ] == [ "idle", "busy", "awaiting_human", "interrupting", "respawning", "closed" ]
    assert SessionState.idle == "idle"
