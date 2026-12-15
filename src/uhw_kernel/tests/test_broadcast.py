"""
Broadcasts at a kernel persona: frame, block, acknowledgement, result and topic.

The frame is the one Lupin's door sends (`routers/commons.py`, `perform_fanout`): type `user_initiated_message`, title
`action:broadcast_received`, an empty message and `payload { broadcast_id, body, sender_user_id }`. A list of recipients
and `from` are not sent by the door today, so the frames that carry them are made by hand. No network calls are made.
"""
import pytest

from uhw_kernel.frame_delivery import deliver_frame
from uhw_kernel.tests.test_frame_delivery import OTHER, PERSONA, UPDATE, FakeHost, deliver
from uhw_kernel.tests.test_persona_host import Kit, read_persona_records, run
from uhw_kernel.tests.test_session import wait_until

BROADCAST_ID = "8b1e77c2-9c1d-4b77-a1b2-000000000001"


def make_broadcast( persona=PERSONA, notification=None, **payload ):
    """
    Build the door's frame, with payload keys added or replaced.

    Ensures:
        - returns a queue update whose notification carries `notification`'s changes over the door's own fields.

    Raises:
        - nothing
    """
    fields = { "id": "n-9001", "type": "user_initiated_message", "title": "action:broadcast_received", "job_id": persona, "message": "",
               "priority": "medium", "payload": { "broadcast_id": BROADCAST_ID, "body": "restart at five", "sender_user_id": "u-1", **payload } }
    fields.update( notification or {} )
    return { "type": UPDATE, "notification": fields }


def deliver_to_session( tmp_path, frames, checks, busy_text=None ):
    """
    Spawn a persona, end its first turn, give it the frames and check its session.

    Requires:
        - `frames` takes the persona's id and returns the frames; `checks` is a coroutine function of ( kit, session, results ).

    Ensures:
        - with `busy_text`, a message holding that turn open is delivered before the frames.
        - every session is stopped before returning.

    Raises:
        - AssertionError when a check fails.
    """
    async def go():
        """Ensures: the persona is spawned, given the frames, checked and stopped."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            if busy_text is not None:
                await deliver_frame( kit.host, persona_id, UPDATE, { "type": UPDATE, "notification":
                    { "id": "n-busy", "type": "user_initiated_message", "job_id": persona_id, "message": busy_text } } )
                await wait_until( lambda: session.state.value == "busy" )
            results = [ await deliver_frame( kit.host, persona_id, UPDATE, frame ) for frame in frames( persona_id ) ]
            await checks( kit, session, results )
            await kit.stop_all()
    run( go() )


# ---------------------------------------------------------------- R1: the frame becomes one message

@pytest.mark.parametrize( "recipients", [ None, [], [ PERSONA ], [ OTHER, PERSONA ] ] )
def test_a_broadcast_to_all_or_to_a_list_naming_the_persona_becomes_one_message( recipients ):
    """A broadcast to all, or to a list naming the persona, becomes one `broadcast` message."""
    host  = FakeHost()
    extra = {} if recipients is None else { "recipients": recipients }
    assert deliver( host, make_broadcast( **extra ) ) == "action"
    [ ( _, message ) ] = host.delivered
    assert ( message.kind, message.channel, message.urgent, message.text ) == ( "broadcast", None, False, "restart at five" )
    assert ( message.notification_id, message.broadcast_id, message.broadcast_from ) == ( BROADCAST_ID, "8b1e77c2", "human" )
    assert message.broadcast_to == tuple( recipients or () )


@pytest.mark.parametrize( "payload", [ { "recipients": [ OTHER ] }, { "recipients": "all" }, { "body": "  " }, { "broadcast_id": None } ] )
def test_a_broadcast_not_addressed_to_the_persona_or_incomplete_writes_nothing( payload ):
    """An incomplete payload, or a list without the persona, hands nothing to the host."""
    host = FakeHost()
    assert deliver( host, make_broadcast( **payload ) ) == "action"
    assert host.delivered == []


def test_a_broadcast_lupin_authored_says_so():
    """A payload saying `from: lupin` is headed as Lupin's own."""
    host = FakeHost()
    deliver( host, make_broadcast( **{ "from": "lupin" } ) )
    assert host.delivered[ 0 ][ 1 ].broadcast_from == "lupin"


@pytest.mark.parametrize( "title", [ "action:dm_grade", "action:disable_speakerphone", "action:something_else" ] )
def test_another_action_starts_no_turn( title ):
    """No action frame but the broadcast hands a message to the host."""
    host = FakeHost()
    assert deliver( host, make_broadcast( notification={ "title": title } ) ) == "action"
    assert host.delivered == []


def test_a_broadcast_runs_as_a_turn_under_its_header( tmp_path ):
    """The engine is written the block under its `broadcast` header."""
    async def checks( kit, session, results ):
        """Ensures: the case's assertions on the session hold."""
        await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
        written = read_persona_records( kit, session.identity.persona_id, "engine.stdin" )[ -1 ]
        text = written[ "raw" ][ "message" ][ "content" ]
        assert text.startswith( "[broadcast " ) and " from human id 8b1e77c2 to all]\nrestart at five" in text
    deliver_to_session( tmp_path, lambda persona: [ make_broadcast( persona ) ], checks )


def test_a_broadcast_leaves_the_operators_hold_in_force( tmp_path ):
    """A broadcast starts its turn and the operator's hold stays on the row."""
    hold = { "by": "operator", "reason": "stop here", "expires_at": 4000000000 }

    async def go():
        """Ensures: the persona is spawned, given the frames, checked and stopped."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            kit.registry.update_row( persona_id, { "hold": hold } )
            await deliver_frame( kit.host, persona_id, UPDATE, make_broadcast( persona_id ) )
            await wait_until( lambda: kit.host.sessions[ persona_id ].turn_id == 1 )
            assert kit.registry.get_row( persona_id ).hold == hold
            await kit.stop_all()
    run( go() )


def test_an_urgent_broadcast_with_a_bang_waits_for_the_turn_and_interrupts_nothing( tmp_path ):
    """A broadcast marked urgent, starting with `!`, is queued behind a busy turn."""
    async def checks( kit, session, results ):
        """Ensures: the case's assertions on the session hold."""
        assert [ message.kind for message in session.collaborators.inbox.queue ] == [ "broadcast" ]
        assert session.state.value == "busy"
        assert read_persona_records( kit, session.identity.persona_id, "session.interrupt" ) == []
    deliver_to_session( tmp_path, lambda persona: [ make_broadcast( persona, notification={ "priority": "urgent" }, body="!stop now" ) ], checks, busy_text="hold-tool" )
