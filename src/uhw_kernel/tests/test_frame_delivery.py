"""Frames on a persona's socket, the answer's receipt and the turn's end, on fakes (Phase 4, Section E: E2, E3, E5, E6; Inbox-7, TurnEnd-1, TurnEnd-7).

The host is a stand-in for the pure cases and the real `PersonaHost` on the scripted engine where a turn must run. No network.
"""
import asyncio
import time
import types
from zoneinfo import ZoneInfo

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
ZONE    = ZoneInfo( "America/New_York" )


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
        self.get_zone  = lambda: ZONE
        self.registry  = types.SimpleNamespace( get_row=lambda persona_id: types.SimpleNamespace( persona_id=persona_id ) )
        self.delivered = []
        self.fail      = fail

    async def deliver( self, row, message ):
        if self.fail: raise RuntimeError( "the host is down: frame text SECRET-MARKER" )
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
    fields = build_message_from_frame( "message", make_update( direction="ai_to_ai", sender_id=f"x#{OTHER}" ), PERSONA, NOW, ZONE )
    assert fields[ "thread_id" ] == "n-0001"


def test_a_header_can_be_built_for_every_message_the_frame_makes():
    from uhw_kernel.inbox import build_header
    zone = ZONE
    for frame, kind in ( ( make_update(), "message" ), ( make_update( direction="ai_to_ai", sender_id=f"x#{OTHER}" ), "message" ), ( make_answer_frame(), "answer" ) ):
        assert build_header( InboundMessage( **build_message_from_frame( kind, frame, PERSONA, NOW, ZONE ) ), NOW, zone ).startswith( "[" )


# ---------------------------------------------------------------- E3: answers, live

def test_an_answer_to_the_personas_own_question_is_handed_over_as_an_answer():
    host = FakeHost()
    assert deliver( host, make_answer_frame() ) == "answer"
    message = host.delivered[ 0 ][ 1 ]
    assert ( message.kind, message.notification_id, message.text, message.ticket_id, message.answered_by, message.question ) == \
           ( "answer", ASKED, "yes", "ask-3f2a9c1e", "human", UNSENT_QUESTION )
    assert message.received_at == 1796419800.0                                      # the frame's own timestamp, 2026-12-04T21:30:00Z


def test_an_answer_that_names_no_asker_is_taken_on_the_socket_it_arrived_on():
    """Row 239, ruling 2: Lupin writes no asker into the event, so the socket is the evidence; an empty `job_id` is no asker."""
    frame = make_answer_frame()
    del frame[ "data" ][ "job_id" ]
    for unnamed in ( frame, make_answer_frame( job_id="" ) ):
        host = FakeHost()
        assert deliver( host, unnamed ) == "answer"
        assert ( host.delivered[ 0 ][ 1 ].persona_id, host.delivered[ 0 ][ 1 ].notification_id ) == ( PERSONA, ASKED )


def test_an_answer_whose_asker_is_another_persona_or_that_is_incomplete_is_not_taken():
    host = FakeHost()
    assert deliver( host, make_answer_frame( persona=OTHER ) ) is None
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
    told = capsys.readouterr().err
    assert "RuntimeError" in told and "SECRET-MARKER" not in told                  # the type alone: a frame's text may be in the message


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


def test_the_acknowledgement_waits_for_the_logs_sync_of_the_ledger_write_and_the_engine_write_precedes_it( tmp_path ):
    async def go():
        harness  = Harness( tmp_path )
        pending  = []
        ran      = []
        append   = harness.log.append
        def append_late( kind, data, turn_id=None, durable=False ):               # `inbox.written` syncs late: the future stays open until the test says so
            future = append( kind, data, turn_id, durable )
            if kind != "inbox.written": return future
            late = asyncio.get_running_loop().create_future()
            pending.append( late )
            return late
        harness.log.append = append_late
        async def receipt( messages ): ran.append( ( harness.ledger.has_seen( "a1" ), len( harness.log.of( "engine.stdin" ) ) ) )
        harness.session.collab.send_receipt = receipt
        await harness.session.start()
        delivery = asyncio.ensure_future( harness.session.deliver( InboundMessage( **build_message_from_frame( "answer", make_answer_frame( notification_id="a1" ), PERSONA, FixedClock().time(), ZONE ) ) ) )
        await wait_until( lambda: pending )
        await asyncio.sleep( 0.2 )
        assert ran == [], "the receipt ran before the log synced the ledger write"
        pending[ 0 ].set_result( None )
        await delivery
        assert ran == [ ( True, 1 ) ]                                              # after the engine write and with the ledger holding the id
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
        await harness.session.deliver( InboundMessage( **build_message_from_frame( "answer", make_answer_frame( notification_id="a9" ), PERSONA, NOW, ZONE ) ) )
        assert sender.calls == [] and [ message.notification_id for message in harness.inbox.queue ] == [ "a9" ]
        harness.session.state = session_module.SessionState.idle
        await harness.session.stop()
    run( go() )


# ---------------------------------------------------------------- E5: TurnEnd-1

def test_turn_end_1_a_queued_message_starts_the_next_turn_and_no_verdict_is_taken( tmp_path, monkeypatch ):
    def refuse_verdict( state ): raise AssertionError( "a verdict was taken: TurnEnd-1 takes none, and the idle card is phase 6's" )
    monkeypatch.setattr( turn_end, "decide_turn_end", refuse_verdict )
    async def go():
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.deliver( harness.message( "first" ) )
        await harness.session.deliver( harness.message( "second" ) )                  # during the turn: queued
        await wait_until( lambda: harness.session.state == session_module.SessionState.idle and len( harness.log.of( "voice.result" ) ) == 2 )
        assert len( harness.log.of( "engine.stdin" ) ) == 2 and harness.cards == []   # the second turn began from the first result; no card of any kind
        await harness.session.stop()
    run( go() )


def test_the_session_connects_nothing_of_turn_end_in_phase_4():
    """Pins the phase 4 import only: delete this test when phase 6 connects `turn_end` (row 216, ruling 5)."""
    assert not hasattr( session_module, "turn_end" )


# ---------------------------------------------------------------- the receipt is wired into the session the host builds

def test_the_host_hands_each_session_a_receipt_sender_when_the_sender_has_a_time_limit_and_none_when_it_has_not( tmp_path ):
    async def go():
        for limit in ( 10, None ):
            ( tmp_path / str( limit ) ).mkdir()
            kit = Kit( tmp_path / str( limit ) )
            kit.host.sender_timeout_seconds = limit
            kit.host.state.key, kit.host.state.owner_address = "not-a-real-key", "owner@example.invalid"
            kit.host.start_socket = lambda row: False                                   # the socket is seat 1's: these tests are about the receipt
            async with kit.client() as client:
                persona_id = await kit.spawn( client )
                await kit.finish()
                send_receipt = kit.host.sessions[ persona_id ].collab.send_receipt
                assert callable( send_receipt ) if limit is not None else send_receipt is None
                await kit.stop_all()
    run( go() )


def test_a_sessions_written_answer_is_acknowledged_through_its_receipt( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        kit.host.sender_timeout_seconds = 10
        kit.host.state.key, kit.host.state.owner_address = "not-a-real-key", "owner@example.invalid"
        kit.host.start_socket = lambda row: False                                   # the socket is seat 1's: these tests are about the receipt
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            sender = FakeSender()
            kit.host.sessions[ persona_id ].collab.send_receipt = build_receipt_sender( "http://localhost:8000", "not-a-real-key", 10, send=sender )
            frame = make_answer_frame( persona=persona_id, notification_id="a-host-1" )
            assert await deliver_frame( kit.host, persona_id, frame[ "type" ], frame ) == "answer"
            await wait_until( lambda: sender.calls )
            assert sender.calls[ 0 ][ 3 ] == { "notification_id": "a-host-1" }
            await kit.stop_all()
    run( go() )
