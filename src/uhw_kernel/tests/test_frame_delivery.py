"""Frames on a persona's socket, the answer's receipt and the turn's end, on fakes (Phase 4, Section E: E2, E3, E5, E6; Inbox-7, TurnEnd-1, TurnEnd-7).

The host is a stand-in for the pure cases and the real `PersonaHost` on the scripted engine where a turn must run. No network.
"""
import asyncio
import time
import types

import pytest

from uhw_kernel import frame_delivery, session as session_module, turn_end
from uhw_kernel.events import InboundMessage
from uhw_kernel.frame_delivery import UNSENT_QUESTION, build_message_from_frame, build_receipt_sender, deliver_frame
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.tests.test_session import FixedClock, Harness, wait_until

PERSONA = "a1b2c3d4"
OTHER   = "0f0f0f0f"
UPDATE  = "notification_queue_update"
ASKED   = "3f2a9c1e-0000-4000-8000-000000000001"
NOW     = 1796000000.0


def make_update( persona=PERSONA, **changes ):
    notification = { "id": "n-0001", "type": "user_initiated_message", "job_id": persona, "message": "hello there", "priority": "medium" }
    notification.update( changes )
    return { "type": UPDATE, "notification": notification }


def make_answer_frame( persona=PERSONA, **changes ):
    data = { "notification_id": ASKED, "response_value": "yes", "timestamp": "2026-12-04T21:30:00+00:00", "job_id": persona }
    data.update( changes )
    return { "type": "notification_responded", "data": data }


class FakeHost:
    """What `deliver_frame` reads of the host: its clock, its registry's rows and `deliver`."""
    def __init__( self, fail=False ):
        self.clock     = types.SimpleNamespace( time=lambda: NOW )
        self.registry  = types.SimpleNamespace( get_row=lambda persona_id: types.SimpleNamespace( persona_id=persona_id ) )
        self.delivered = []
        self.fail      = fail

    async def deliver( self, row, message ):
        if self.fail: raise RuntimeError( "the host is down" )
        self.delivered.append( ( row.persona_id, message ) )
        return 1


def deliver( host, frame, persona=PERSONA ):
    return run( deliver_frame( host, persona, frame[ "type" ], frame ) )


# ---------------------------------------------------------------- E2: a frame passed over writes nothing

@pytest.mark.parametrize( "frame", [
    make_update( type="task", message="The build is green.", direction="ai_to_human", sender_id=f"agy@lupin.deepily.ai#{PERSONA}" ),   # the persona's own reply
    make_update( persona=OTHER ),                                                  # another persona's message on this socket
    make_update( type="progress" ),
    { "type": "notification_expired", "notification": { "job_id": PERSONA } },
    { "type": UPDATE },
    { "type": UPDATE, "notification": "text" },
    { "type": "sys_ping" },
] )
def test_a_frame_passed_over_is_returned_as_none_and_hands_nothing_to_the_host( frame ):
    host = FakeHost()
    assert deliver( host, frame ) is None and host.delivered == []


def test_an_action_and_a_grade_are_taken_and_have_no_use_yet_so_nothing_is_delivered():
    host = FakeHost()
    assert deliver( host, make_update( title="action:broadcast_received", message="" ) ) == "action" and host.delivered == []
    assert deliver( host, make_update( type="task", payload={ "kind": "dm_grade" } ) ) == "dm_grade" and host.delivered == []


def test_a_blank_message_is_passed_over_with_nothing_written():
    host = FakeHost()
    assert deliver( host, make_update( message="   " ) ) is None and host.delivered == []


def test_a_persona_name_that_is_not_text_is_passed_over():
    assert run( deliver_frame( FakeHost(), None, UPDATE, make_update() ) ) is None


# ---------------------------------------------------------------- E3: a frame taken is routed, as the right kind

def test_a_human_message_is_handed_over_once_as_a_voice_message_on_the_web_channel():
    host = FakeHost()
    assert deliver( host, make_update() ) == "message"
    persona_id, message = host.delivered[ 0 ]
    assert persona_id == PERSONA and message.persona_id == PERSONA
    assert ( message.kind, message.channel, message.text, message.urgent, message.notification_id ) == ( "voice", "web", "hello there", False, "n-0001" )
    assert message.received_at == NOW and message.raw[ "job_id" ] == PERSONA


def test_an_urgent_priority_or_a_bang_makes_a_voice_message_urgent():
    host = FakeHost()
    deliver( host, make_update( priority="urgent" ) )
    deliver( host, make_update( id="n-0002", message="!stop now" ) )
    assert [ message.urgent for _, message in host.delivered ] == [ True, True ] and host.delivered[ 1 ][ 1 ].text == "!stop now"


def test_a_peer_message_is_a_direct_message_with_its_sender_and_thread():
    host = FakeHost()
    frame = make_update( id="7f3e2c90-0000-4000-8000-000000000009", direction="ai_to_ai", sender_id=f"agy@lupin.deepily.ai#{OTHER}", sender_persona="sam",
                         thread_id="9c1d4b77-1111-4000-8000-000000000001", message="status?" )
    assert deliver( host, frame ) == "message"
    message = host.delivered[ 0 ][ 1 ]
    assert ( message.kind, message.sender_name, message.sender_persona_id, message.message_id[ :8 ], message.thread_id[ :8 ], message.urgent ) == \
           ( "dm", "sam", OTHER, "7f3e2c90", "9c1d4b77", False )


def test_a_peer_message_with_no_thread_uses_its_own_id_as_the_thread():
    fields = build_message_from_frame( "message", make_update( direction="ai_to_ai", sender_id=f"x#{OTHER}" ), PERSONA, NOW )
    assert fields[ "thread_id" ] == "n-0001"


def test_a_header_can_be_built_for_every_message_the_frame_makes():
    from uhw_kernel.inbox import build_header
    from zoneinfo import ZoneInfo
    zone = ZoneInfo( "America/New_York" )
    for frame, kind in ( ( make_update(), "message" ), ( make_update( direction="ai_to_ai", sender_id=f"x#{OTHER}" ), "message" ), ( make_answer_frame(), "answer" ) ):
        assert build_header( InboundMessage( **build_message_from_frame( kind, frame, PERSONA, NOW ) ), NOW, zone ).startswith( "[" )


# ---------------------------------------------------------------- E3: answers, live

def test_an_answer_to_the_personas_own_question_is_handed_over_as_an_answer():
    host = FakeHost()
    assert deliver( host, make_answer_frame() ) == "answer"
    message = host.delivered[ 0 ][ 1 ]
    assert ( message.kind, message.notification_id, message.text, message.ticket_id, message.answered_by, message.question ) == \
           ( "answer", ASKED, "yes", "ask-3f2a9c1e", "human", UNSENT_QUESTION )
    assert message.received_at == 1796419800.0                                      # the frame's own timestamp, 2026-12-04T21:30:00Z


def test_an_answer_whose_asker_is_another_persona_or_unnamed_is_not_taken():
    host = FakeHost()
    assert deliver( host, make_answer_frame( persona=OTHER ) ) is None
    assert deliver( host, make_answer_frame( job_id="" ) ) is None
    assert deliver( host, make_answer_frame( notification_id="" ) ) is None
    assert deliver( host, make_answer_frame( response_value=None ) ) is None
    assert host.delivered == []


def test_an_answer_whose_job_id_is_at_the_top_of_the_frame_is_read_as_the_listener_reads_it():
    frame = make_answer_frame( job_id="" )
    frame[ "data" ].pop( "job_id" )
    frame[ "job_id" ] = PERSONA
    host = FakeHost()
    assert deliver( host, frame ) == "answer" and host.delivered[ 0 ][ 1 ].notification_id == ASKED


def test_an_answer_value_that_is_a_dictionary_is_read_by_its_value():
    host = FakeHost()
    deliver( host, make_answer_frame( response_value={ "value": "no", "extra": 1 } ) )
    assert host.delivered[ 0 ][ 1 ].text == "no"


def test_a_host_that_raises_is_told_on_standard_error_and_the_frame_returns_none( capsys ):
    assert deliver( FakeHost( fail=True ), make_update() ) is None
    assert "RuntimeError" in capsys.readouterr().err


# ---------------------------------------------------------------- E3: on the real host, a frame runs as a turn, once

def test_a_frame_taken_is_written_once_to_the_inbox_and_runs_as_a_turn_and_a_repeat_is_dropped( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            frame   = make_update( persona=persona_id, id="n-live-1", message="speak to me" )
            assert await deliver_frame( kit.host, persona_id, UPDATE, frame ) == "message"
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
            assert await deliver_frame( kit.host, persona_id, UPDATE, frame ) == "message"       # a repeat: the ledger stops it
            await asyncio.sleep( 0.2 )
            assert session.turn_id == 1
            assert session.collab.inbox.ledger.has_seen( "n-live-1" ) and session.collab.inbox.queue == []
            await kit.stop_all()
    run( go() )


def test_a_frame_passed_over_adds_nothing_to_the_ledger_and_begins_no_turn( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            before  = session.turn_id
            own     = make_update( persona=persona_id, type="task", message="The build is green.", direction="ai_to_human" )
            assert await deliver_frame( kit.host, persona_id, UPDATE, own ) is None
            await asyncio.sleep( 0.2 )
            assert session.turn_id == before and not session.collab.inbox.ledger.has_seen( "n-0001" )
            assert session.state.value == "idle" and session.collab.inbox.queue == []
            await kit.stop_all()
    run( go() )


# ---------------------------------------------------------------- E3: the answer's acknowledgement

class FakeSender:
    def __init__( self, status=200 ):
        self.calls  = []
        self.status = status

    async def __call__( self, address, headers, method, timeout_seconds, body=None ):
        self.calls.append( ( address, method, timeout_seconds, body, headers ) )
        if self.status == "raise": raise RuntimeError( "boom" )
        return self.status, { "status": "ok" }


def make_message( kind, identifier ):
    return InboundMessage( PERSONA, identifier, kind, "web" if kind == "voice" else None, "text", False, NOW, ticket_id="ask-1" if kind == "answer" else None,
                           answered_by="human" if kind == "answer" else None, question="q" if kind == "answer" else None )


def test_each_answer_is_acknowledged_once_with_its_id_in_a_json_body_and_no_other_kind_is():
    sender  = FakeSender()
    receipt = build_receipt_sender( "http://localhost:8000/", "not-a-real-key", 10, send=sender )
    run( receipt( [ make_message( "voice", "v1" ), make_message( "answer", "a1" ), make_message( "dm", "d1" ), make_message( "answer", "a2" ) ] ) )
    assert [ call[ 3 ] for call in sender.calls ] == [ { "notification_id": "a1" }, { "notification_id": "a2" } ]
    assert all( call[ 0 ] == "http://localhost:8000/api/notifications/answers-owed/ack" and call[ 1 ] == "POST" and call[ 2 ] == 10 for call in sender.calls )
    assert sender.calls[ 0 ][ 4 ][ "X-API-Key" ] == "not-a-real-key"


@pytest.mark.parametrize( "status", [ 404, 500, None, "raise" ] )
def test_a_failed_acknowledgement_raises_nothing_and_is_not_sent_again( status ):
    sender = FakeSender( status )
    run( build_receipt_sender( "http://localhost:8000", "k", 10, send=sender )( [ make_message( "answer", "a1" ) ] ) )
    assert len( sender.calls ) == 1


def test_the_acknowledgement_follows_the_engine_write_and_the_ledger_not_before( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        seen = []
        async def receipt( messages ):
            seen.append( ( [ message.notification_id for message in messages ], harness.ledger.has_seen( "a1" ), len( harness.log.of( "engine.stdin" ) ),
                           [ data[ "notification_id" ] for data in harness.log.of( "inbox.written" ) ] ) )
        harness.session.collab.send_receipt = receipt
        await harness.session.start()
        await harness.session.deliver( InboundMessage( **build_message_from_frame( "answer", make_answer_frame( persona=PERSONA, notification_id="a1" ), PERSONA, FixedClock().time() ) ) )
        await wait_until( lambda: seen )
        assert seen == [ ( [ "a1" ], True, 1, [ "a1" ] ) ]
        await harness.session.stop()
    run( go() )


def test_an_answer_that_was_never_written_is_not_acknowledged( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        sender  = FakeSender()
        harness.session.collab.send_receipt = build_receipt_sender( "http://localhost:8000", "k", 10, send=sender )
        await harness.session.start()
        harness.session.state = session_module.SessionState.busy                      # a turn runs: the answer is queued, not written
        harness.session.process.stdin.close()
        await harness.session.deliver( InboundMessage( **build_message_from_frame( "answer", make_answer_frame( notification_id="a9" ), PERSONA, NOW ) ) )
        assert sender.calls == [] and [ message.notification_id for message in harness.inbox.queue ] == [ "a9" ]
        harness.session.state = session_module.SessionState.idle
        await harness.session.stop()
    run( go() )


# ---------------------------------------------------------------- E5: TurnEnd-1

def test_turn_end_1_a_queued_message_starts_the_next_turn_and_no_verdict_is_taken( tmp_path, monkeypatch ):
    taken = []
    async def go():
        harness = Harness( tmp_path )
        harness.session.collab.is_idle_card_on = lambda: True
        decide = turn_end.decide_turn_end
        def watch_verdict( state ):
            taken.append( ( state.queue_length, len( harness.log.of( "engine.stdin" ) ) ) )
            return decide( state )
        monkeypatch.setattr( turn_end, "decide_turn_end", watch_verdict )
        await harness.session.start()
        await harness.session.deliver( harness.message( "first" ) )
        await harness.session.deliver( harness.message( "second" ) )                  # during the turn: queued
        await wait_until( lambda: harness.session.state == session_module.SessionState.idle and len( harness.log.of( "voice.result" ) ) == 2 )
        assert taken == [ ( 0, 2 ) ]                                                   # one verdict, at the second result: both turns written, queue empty
        await harness.session.stop()
    run( go() )


# ---------------------------------------------------------------- E5: TurnEnd-7

def idle_cards( harness ):
    return [ card for card in harness.cards if card[ "type" ] == "info" ]


def make_peer( harness, text ):
    return InboundMessage( PERSONA, f"7f3e2c90-{len( harness.log.records ):012d}", "dm", None, text, False, FixedClock().time(), sender_name="sam", sender_persona_id=OTHER,
                           message_id=f"7f3e2c90-{len( harness.log.records ):012d}", thread_id="9c1d4b77-0000-4000-8000-000000000001" )


async def turn_of( harness, kind, text, number ):
    await harness.session.deliver( make_peer( harness, text ) if kind == "dm" else harness.message( text, kind=kind ) )
    await wait_until( lambda: harness.session.state == session_module.SessionState.idle and len( harness.log.of( "voice.result" ) ) == number )


def test_turn_end_7_an_idle_persona_with_nothing_owed_posts_one_low_card_when_the_episode_began_with_voice_and_not_again( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.session.collab.is_idle_card_on = lambda: True
        await harness.session.start()
        await turn_of( harness, "voice", "hello", 1 )
        assert len( idle_cards( harness ) ) == 1 and idle_cards( harness )[ 0 ][ "priority" ] == "low"
        assert harness.log.of( "turn_end.idle_card" ) == [ { "outcome": "not_owed" } ]
        await turn_of( harness, "kernel", "tick", 2 )                                  # a repeat idle in the same episode
        assert len( idle_cards( harness ) ) == 1
        await harness.session.stop()
    run( go() )


def test_turn_end_7_an_episode_that_began_otherwise_posts_no_card( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.session.collab.is_idle_card_on = lambda: True
        await harness.session.start()
        await turn_of( harness, "dm", "a peer", 1 )
        assert idle_cards( harness ) == [] and harness.log.of( "turn_end.idle_card" ) == []
        await harness.session.stop()
    run( go() )


def test_turn_end_7_a_new_voice_message_after_an_idle_begins_a_new_episode_with_its_own_card( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.session.collab.is_idle_card_on = lambda: True
        await harness.session.start()
        await turn_of( harness, "voice", "one", 1 )
        await turn_of( harness, "voice", "two", 2 )
        assert len( idle_cards( harness ) ) == 2
        await harness.session.stop()
    run( go() )


def test_turn_end_7_a_voice_message_that_joins_a_running_episode_does_not_change_where_it_began( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.session.collab.is_idle_card_on = lambda: True
        await harness.session.start()
        await harness.session.deliver( make_peer( harness, "peer first" ) )
        await harness.session.deliver( harness.message( "voice joins" ) )             # queued during the turn
        await wait_until( lambda: harness.session.state == session_module.SessionState.idle and len( harness.log.of( "voice.result" ) ) == 2 )
        assert idle_cards( harness ) == []
        await harness.session.stop()
    run( go() )


def test_turn_end_7_the_switch_off_or_unset_posts_no_card( tmp_path ):
    async def go():
        for switch in ( None, lambda: False ):
            harness = Harness( tmp_path )
            harness.session.collab.is_idle_card_on = switch
            await harness.session.start()
            await turn_of( harness, "voice", "hello", 1 )
            assert idle_cards( harness ) == []
            await harness.session.stop()
    run( go() )


def test_turn_end_7_the_host_reads_the_switch_from_the_settings( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        kit.host.state.values[ "kernel turn end idle card" ] = "true"
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            assert session.collab.is_idle_card_on() is True
            kit.host.state.values[ "kernel turn end idle card" ] = "false"
            assert session.collab.is_idle_card_on() is False
            await kit.stop_all()
    run( go() )
