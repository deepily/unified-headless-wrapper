"""
Tests persona socket frames, answer receipts, and turn endings on fakes.

Pure cases use a stand-in host, and turn tests use `PersonaHost` on a scripted engine. No network calls are made.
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
    """
    Build a notification update payload with default fields and optional overrides.

    Ensures:
        - Returns a dict with keys "type" and "notification".
        - Sets default notification fields with "job_id" set to persona.
        - Applies any keyword overrides from changes onto the notification dict.

    Raises:
        - nothing
    """
    notification = { "id": "n-0001", "type": "user_initiated_message", "job_id": persona, "message": "hello there", "priority": "medium" }
    notification.update( changes )
    return { "type": UPDATE, "notification": notification }


def make_answer_frame( persona=PERSONA, **changes ):
    """
    Build a notification_responded frame with default answer fields.

    Ensures:
        - returns a dict with type notification_responded and a data dict
        - data includes the default notification ID, response_value yes, job_id set to persona, and a fixed timestamp
        - keyword arguments in changes override or add keys in data

    Raises:
        - nothing
    """
    data = { "notification_id": ASKED, "response_value": "yes", "timestamp": "2026-12-04T21:30:00+00:00", "job_id": persona }
    data.update( changes )
    return { "type": "notification_responded", "data": data }


class FakeHost:
    """What `deliver_frame` reads of the host: its clock, its registry's rows and `deliver`."""
    def __init__( self, fail=False ):
        """
        Initialize the test stub with fixed clock, zone, and registry doubles.

        Ensures:
            - `self.clock` exposes a `time` callable returning the module test timestamp.
            - `self.get_zone` returns the module test zone.
            - `self.registry` exposes a `get_row` callable returning a namespace with the given `persona_id`.
            - `self.delivered` is an empty list and `self.fail` stores the `fail` flag.

        Raises:
            - nothing
        """
        self.clock     = types.SimpleNamespace( time=lambda: NOW )
        self.get_zone  = lambda: ZONE
        self.registry  = types.SimpleNamespace( get_row=lambda persona_id: types.SimpleNamespace( persona_id=persona_id ) )
        self.delivered = []
        self.fail      = fail

    async def deliver( self, row, message ):
        """
        Record a delivered message for the row's persona and return a count of one.

        Requires:
            - row has a persona_id attribute.

        Ensures:
            - Appends (row.persona_id, message) to self.delivered.
            - Returns 1.

        Raises:
            - RuntimeError when self.fail is truthy.
        """
        if self.fail: raise RuntimeError( "the host is down: frame text SECRET-MARKER" )
        self.delivered.append( ( row.persona_id, message ) )
        return 1


def deliver( host, frame, persona=PERSONA ):
    """
    Deliver a frame to a host using its type field.

    Requires:
        - `frame` contains a `"type"` key.

    Ensures:
        - Returns the result of running `deliver_frame` with `host`, `persona`, `frame["type"]`, and `frame`.

    Raises:
        - KeyError when `frame` has no `"type"` key.
    """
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
    """
    Verify that ignored frames return None and deliver nothing to the host.

    Covers persona self-replies, other-persona frames, progress updates, expired notifications, malformed updates, and system pings.

    Requires:
        - frame is a parametrized frame dict expected to be passed over by deliver.

    Ensures:
        - deliver returns None and leaves host.delivered empty.

    Raises:
        - nothing
    """
    host = FakeHost()
    assert deliver( host, frame ) is None and host.delivered == []


def test_an_action_and_a_grade_are_taken_and_have_no_use_yet_so_nothing_is_delivered():
    """
    Verify that action and dm_grade updates are accepted without delivering frames.

    Ensures:
        - `deliver` returns `"action"` for an action update and leaves `host.delivered` empty.
        - `deliver` returns `"dm_grade"` for a dm_grade task update and leaves `host.delivered` empty.

    Raises:
        - AssertionError when a return value or delivered list does not match expectations.
    """
    host = FakeHost()
    assert deliver( host, make_update( title="action:broadcast_received", message="" ) ) == "action" and host.delivered == []
    assert deliver( host, make_update( type="task", payload={ "kind": "dm_grade" } ) ) == "dm_grade" and host.delivered == []


def test_a_blank_message_is_passed_over_with_nothing_written():
    """
    Verify that a whitespace-only message is skipped with nothing delivered.

    Ensures:
        - `deliver` returns None for a whitespace-only message and leaves `host.delivered` empty.

    Raises:
        - AssertionError when `deliver` returns a value or records a delivered frame.
    """
    host = FakeHost()
    assert deliver( host, make_update( message="   " ) ) is None and host.delivered == []


def test_a_persona_name_that_is_not_text_is_passed_over():
    """
    Verify deliver_frame returns None when the persona name is not text.

    Ensures:
        - deliver_frame returns None when called with None as the persona name.

    Raises:
        - AssertionError when deliver_frame returns a value other than None.
    """
    assert run( deliver_frame( FakeHost(), None, UPDATE, make_update() ) ) is None


# ---------------------------------------------------------------- E3: a frame taken is routed, as the right kind

def test_a_human_message_is_handed_over_once_as_a_voice_message_on_the_web_channel():
    """
    Verify that delivering a human update hands over a single web voice message.

    Ensures:
        - `deliver` returns `"message"` for a default human update.
        - `host.delivered` records a web voice message with matching persona, text, timestamp, notification ID, and raw job ID.

    Raises:
        - AssertionError when any delivery assertion fails.
    """
    host = FakeHost()
    assert deliver( host, make_update() ) == "message"
    persona_id, message = host.delivered[ 0 ]
    assert persona_id == PERSONA and message.persona_id == PERSONA
    assert ( message.kind, message.channel, message.text, message.urgent, message.notification_id ) == ( "voice", "web", "hello there", False, "n-0001" )
    assert message.received_at == NOW and message.raw[ "job_id" ] == PERSONA


def test_an_urgent_priority_or_a_bang_makes_a_voice_message_urgent():
    """
    Verify that urgent priority or a leading bang marks a voice message urgent.

    Ensures:
        - Both delivered messages have urgent set to True.
        - The bang-prefixed message keeps its leading exclamation mark in text.

    Raises:
        - AssertionError when the delivered urgency flags or message text do not match.
    """
    host = FakeHost()
    deliver( host, make_update( priority="urgent" ) )
    deliver( host, make_update( id="n-0002", message="!stop now" ) )
    assert [ message.urgent for _, message in host.delivered ] == [ True, True ] and host.delivered[ 1 ][ 1 ].text == "!stop now"


def test_a_peer_message_is_a_direct_message_with_its_sender_and_thread():
    """
    Verify that an ai_to_ai peer frame delivers as a non-urgent direct message.

    Ensures:
        - deliver returns "message" and records one message on FakeHost.
        - The delivered message has kind "dm", sender name, persona ID, message ID, thread ID, and urgent set to False.

    Raises:
        - nothing
    """
    host = FakeHost()
    frame = make_update( id="7f3e2c90-0000-4000-8000-000000000009", direction="ai_to_ai", sender_id=f"agy@lupin.deepily.ai#{OTHER}", sender_persona="sam",
                         thread_id="9c1d4b77-1111-4000-8000-000000000001", message="status?" )
    assert deliver( host, frame ) == "message"
    message = host.delivered[ 0 ][ 1 ]
    assert ( message.kind, message.sender_name, message.sender_persona_id, message.message_id[ :8 ], message.thread_id[ :8 ], message.urgent ) == \
           ( "dm", "sam", OTHER, "7f3e2c90", "9c1d4b77", False )


def test_a_peer_message_with_no_thread_uses_its_own_id_as_the_thread():
    """
    Verify that a peer message without a thread uses its own ID as the thread ID.

    Ensures:
        - The built message sets thread_id to the frame message ID.

    Raises:
        - AssertionError when thread_id does not equal "n-0001".
    """
    fields = build_message_from_frame( "message", make_update( direction="ai_to_ai", sender_id=f"x#{OTHER}" ), PERSONA, NOW, ZONE )
    assert fields[ "thread_id" ] == "n-0001"


def test_a_header_can_be_built_for_every_message_the_frame_makes():
    """
    Verify that build_header formats a header for each message built from a frame.

    Checks update messages, AI-to-AI update messages, and answer frames.

    Ensures:
        - Each built InboundMessage produces a header string starting with "[".

    Raises:
        - AssertionError when any generated header does not start with "[".
    """
    from uhw_kernel.inbox import build_header
    zone = ZONE
    for frame, kind in ( ( make_update(), "message" ), ( make_update( direction="ai_to_ai", sender_id=f"x#{OTHER}" ), "message" ), ( make_answer_frame(), "answer" ) ):
        assert build_header( InboundMessage( **build_message_from_frame( kind, frame, PERSONA, NOW, ZONE ) ), NOW, zone ).startswith( "[" )


# ---------------------------------------------------------------- E3: answers, live

def test_an_answer_to_the_personas_own_question_is_handed_over_as_an_answer():
    """
    Verify an answer frame for the persona's own question delivers an answer message.

    Ensures:
        - `deliver` returns `"answer"` for the answer frame.
        - The delivered message carries the expected fields and the frame's timestamp.

    Raises:
        - AssertionError when the return value or delivered message fields do not match.
    """
    host = FakeHost()
    assert deliver( host, make_answer_frame() ) == "answer"
    message = host.delivered[ 0 ][ 1 ]
    assert ( message.kind, message.notification_id, message.text, message.ticket_id, message.answered_by, message.question ) == \
           ( "answer", ASKED, "yes", "ask-3f2a9c1e", "human", UNSENT_QUESTION )
    assert message.received_at == 1796419800.0                                      # the frame's own timestamp, 2026-12-04T21:30:00Z


def test_an_answer_that_names_no_asker_is_taken_on_the_socket_it_arrived_on():
    """
    Verify answers without an asker are accepted on the socket they arrived on.

    Lupin writes no asker into the event, so the arriving socket is the evidence. Both a missing `job_id` and an empty `job_id` count as no asker.

    Ensures:
        - Delivery succeeds as an answer when `job_id` is missing or empty.

    Raises:
        - AssertionError when delivery fails or targets the wrong persona or notification.
    """
    frame = make_answer_frame()
    del frame[ "data" ][ "job_id" ]
    for unnamed in ( frame, make_answer_frame( job_id="" ) ):
        host = FakeHost()
        assert deliver( host, unnamed ) == "answer"
        assert ( host.delivered[ 0 ][ 1 ].persona_id, host.delivered[ 0 ][ 1 ].notification_id ) == ( PERSONA, ASKED )


def test_an_answer_whose_asker_is_another_persona_or_that_is_incomplete_is_not_taken():
    """
    Verify deliver ignores answer frames for another persona or with missing fields.

    Ensures:
        - deliver returns None when the answer frame targets another persona.
        - deliver returns None when notification_id is empty or response_value is None.
        - The fake host records no delivered frames.

    Raises:
        - nothing
    """
    host = FakeHost()
    assert deliver( host, make_answer_frame( persona=OTHER ) ) is None
    assert deliver( host, make_answer_frame( notification_id="" ) ) is None
    assert deliver( host, make_answer_frame( response_value=None ) ) is None
    assert host.delivered == []


def test_an_answer_whose_job_id_is_at_the_top_of_the_frame_is_read_as_the_listener_reads_it():
    """
    Verify deliver accepts an answer frame with job_id at the top level.

    Ensures:
        - `deliver` returns `"answer"` when `job_id` is placed on the top-level frame.
        - The delivered notification carries the expected `notification_id`.

    Raises:
        - `AssertionError` when `deliver` returns another kind or records the wrong `notification_id`.
    """
    frame = make_answer_frame( job_id="" )
    frame[ "data" ].pop( "job_id" )
    frame[ "job_id" ] = PERSONA
    host = FakeHost()
    assert deliver( host, frame ) == "answer" and host.delivered[ 0 ][ 1 ].notification_id == ASKED


def test_an_answer_value_that_is_a_dictionary_is_read_by_its_value():
    """
    Verify that a dictionary answer value is delivered using its value field.

    Ensures:
        - The delivered text equals the "value" entry of the response_value dictionary.
        - Extra keys in the response_value dictionary are ignored.

    Raises:
        - nothing
    """
    host = FakeHost()
    deliver( host, make_answer_frame( response_value={ "value": "no", "extra": 1 } ) )
    assert host.delivered[ 0 ][ 1 ].text == "no"


def test_a_host_that_raises_is_told_on_standard_error_and_the_frame_returns_none( capsys ):
    """
    Verify deliver returns None and logs only the exception type when a host raises.

    Standard error must omit the exception message because it may contain frame text.

    Ensures:
        - deliver returns None when the host raises.
        - Standard error includes the exception type name and omits the exception message.

    Raises:
        - AssertionError when any assertion fails.
    """
    assert deliver( FakeHost( fail=True ), make_update() ) is None
    told = capsys.readouterr().err
    assert "RuntimeError" in told and "SECRET-MARKER" not in told                  # the type alone: a frame's text may be in the message


# ---------------------------------------------------------------- E3: on the real host, a frame runs as a turn, once

def test_a_frame_taken_is_written_once_to_the_inbox_and_runs_as_a_turn_and_a_repeat_is_dropped( tmp_path ):
    """
    Verify that a delivered frame runs one turn and a duplicate frame is dropped.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The first delivered frame runs one turn and is recorded in the inbox ledger.
        - Delivering the same frame again leaves the turn count at one and the inbox queue empty.

    Raises:
        - AssertionError when frame delivery, turn execution, or deduplication checks fail.
    """
    async def go():
        """
        Verify that a duplicate update frame does not trigger a second turn.

        Spawns a persona, delivers an update frame twice, and checks that the inbox ledger drops the repeat.

        Ensures:
            - The first delivery completes turn 1 and leaves the session idle.
            - The duplicate delivery leaves turn_id at 1, marks the frame ID as seen, and leaves the inbox queue empty.
            - All kit sessions stop before returning.

        Raises:
            - AssertionError when a delivery result, turn count, ledger entry, or queue state check fails.
        """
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
    """
    Verify that a skipped update frame leaves the ledger, queue, and turn unchanged.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - `deliver_frame` returns `None` for an `ai_to_human` task update.
        - The session turn ID, idle state, inbox ledger, and inbox queue remain unchanged.

    Raises:
        - AssertionError when the frame alters the ledger, queue, state, or turn.
    """
    async def go():
        """
        Verify that an ai_to_human update frame is ignored for its own persona.

        Ensures:
            - deliver_frame returns None for an ai_to_human update frame.
            - The session turn_id, idle state, inbox ledger, and inbox queue remain unchanged.
            - All kit sessions are stopped before returning.

        Raises:
            - AssertionError when the frame is delivered or alters session state.
        """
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
    """
    Test double that records delivery calls and returns a fixed status.

    Each call appends `(address, method, timeout_seconds, body, headers)` to `calls`. Passing `status="raise"` raises `RuntimeError` instead of returning a response tuple.
    """
    def __init__( self, status=200 ):
        """
        Initialize the test stub with an empty call log and a response status code.

        Ensures:
            - self.calls is initialized to an empty list.
            - self.status is set to status.

        Raises:
            - nothing
        """
        self.calls  = []
        self.status = status

    async def __call__( self, address, headers, method, timeout_seconds, body=None ):
        """
        Record the call arguments and return the configured status with a stub payload.

        Ensures:
            - Appends `(address, method, timeout_seconds, body, headers)` to `self.calls`.
            - Returns `(self.status, {"status": "ok"})` when `self.status` is not `"raise"`.

        Raises:
            - RuntimeError when `self.status` equals `"raise"`.
        """
        self.calls.append( ( address, method, timeout_seconds, body, headers ) )
        if self.status == "raise": raise RuntimeError( "boom" )
        return self.status, { "status": "ok" }


def make_message( kind, identifier ):
    """
    Build an InboundMessage test fixture for the given kind and identifier.

    Requires:
        - kind is a message kind string such as "voice" or "answer"
        - identifier is a message identifier string

    Ensures:
        - returns an InboundMessage with body "text" and the fixed test persona and timestamp
        - sets the fourth positional argument to "web" when kind is "voice", and None otherwise
        - populates ticket_id, answered_by, and question when kind is "answer", and None otherwise

    Raises:
        - nothing
    """
    return InboundMessage( PERSONA, identifier, kind, "web" if kind == "voice" else None, "text", False, NOW, ticket_id="ask-1" if kind == "answer" else None,
                           answered_by="human" if kind == "answer" else None, question="q" if kind == "answer" else None )


def test_each_answer_is_acknowledged_once_with_its_id_in_a_json_body_and_no_other_kind_is():
    """
    Verify that receipt delivery acknowledges only answer messages via POST.

    Ensures:
        - Each answer message produces one POST with its notification_id in the JSON body.
        - Non-answer messages (voice and dm) are ignored by the receipt sender.
        - Every request targets the answers-owed ack endpoint with timeout 10 and the X-API-Key header.

    Raises:
        - AssertionError when any receipt call or payload check fails.
    """
    sender  = FakeSender()
    receipt = build_receipt_sender( "http://localhost:8000/", "not-a-real-key", 10, send=sender )
    run( receipt( [ make_message( "voice", "v1" ), make_message( "answer", "a1" ), make_message( "dm", "d1" ), make_message( "answer", "a2" ) ] ) )
    assert [ call[ 3 ] for call in sender.calls ] == [ { "notification_id": "a1" }, { "notification_id": "a2" } ]
    assert all( call[ 0 ] == "http://localhost:8000/api/notifications/answers-owed/ack" and call[ 1 ] == "POST" and call[ 2 ] == 10 for call in sender.calls )
    assert sender.calls[ 0 ][ 4 ][ "X-API-Key" ] == "not-a-real-key"


@pytest.mark.parametrize( "status", [ 404, 500, None, "raise" ] )
def test_a_failed_acknowledgement_raises_nothing_and_is_not_sent_again( status ):
    """
    Verify failed receipt acknowledgements swallow errors and are not retried.

    Requires:
        - status is one of the parametrized failure outcomes (404, 500, None, or "raise").

    Ensures:
        - The receipt sender completes without raising an exception.
        - The underlying send callable is invoked exactly once.

    Raises:
        - nothing
    """
    sender = FakeSender( status )
    run( build_receipt_sender( "http://localhost:8000", "k", 10, send=sender )( [ make_message( "answer", "a1" ) ] ) )
    assert len( sender.calls ) == 1


def test_the_acknowledgement_waits_for_the_logs_sync_of_the_ledger_write_and_the_engine_write_precedes_it( tmp_path ):
    """
    Verify that the receipt waits for the inbox write sync and follows the engine write.

    Holds the inbox.written log future open to confirm send_receipt blocks until it resolves.
    Checks that the ledger records the notification ID and engine.stdin has one entry when the receipt runs.

    Requires:
        - tmp_path is a writable directory for the test harness.

    Ensures:
        - send_receipt does not run while the inbox.written future is pending.
        - send_receipt runs after the future resolves, with the ledger and engine write recorded.

    Raises:
        - AssertionError when the receipt runs early or observes unexpected ledger or engine state.
    """
    async def go():
        """
        Verify that the delivery receipt waits for the inbox log sync to complete.

        Holds the `inbox.written` log future open during answer frame delivery. Asserts the receipt runs only after the future resolves, with the ledger and engine updated.

        Ensures:
            - The session is started and stopped.
            - The receipt runs once after `inbox.written` resolves, with `"a1"` in the ledger and one `engine.stdin` entry.

        Raises:
            - AssertionError when the receipt runs before `inbox.written` resolves or observes unexpected ledger or engine state.
        """
        harness  = Harness( tmp_path )
        pending  = []
        ran      = []
        append   = harness.log.append
        def append_late( kind, data, turn_id=None, durable=False ):               # `inbox.written` syncs late: the future stays open until the test says so
            """
            Append an event and hold `inbox.written` futures open until the test resolves them.

            Requires:
                - An active asyncio event loop when `kind` is `"inbox.written"`.

            Ensures:
                - Calls `append` with the given arguments for every event kind.
                - Returns the underlying future when `kind` is not `"inbox.written"`.
                - Appends a new unresolved future to `pending` and returns it for `"inbox.written"`.

            Raises:
                - RuntimeError when `kind` is `"inbox.written"` and no event loop is running.
            """
            future = append( kind, data, turn_id, durable )
            if kind != "inbox.written": return future
            late = asyncio.get_running_loop().create_future()
            pending.append( late )
            return late
        harness.log.append = append_late
        async def receipt( messages ):
            """
            Record ledger and stdin log state into ran when a receipt arrives.

            Ensures:
                - Appends a tuple of harness.ledger.has_seen("a1") and the engine.stdin log count to ran.

            Raises:
                - nothing
            """
            ran.append( ( harness.ledger.has_seen( "a1" ), len( harness.log.of( "engine.stdin" ) ) ) )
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
    """
    Verify that delivering an answer to a busy session sends no receipt.

    Sets the session state to busy and closes process stdin before delivering an answer frame.

    Ensures:
        - No receipt is sent when an answer is queued instead of written.
        - The delivered answer remains in the inbox queue.

    Raises:
        - AssertionError when a receipt is sent or the answer is missing from the queue.
    """
    async def go():
        """
        Verify that a busy session queues an answer frame without sending a receipt.

        Ensures:
            - The answer message with notification ID "a9" is queued in the inbox.
            - No receipt is sent through the fake sender.
            - The session returns to idle and stops cleanly.

        Raises:
            - AssertionError when a receipt is sent or the answer is not queued.
        """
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
    """
    Verify that a queued message starts the next turn without taking a turn-end verdict.

    Replaces `turn_end.decide_turn_end` with a stub that raises on call. Delivers two
    messages in sequence so the second queues during the first turn. Waits for the
    session to become idle with two voice results.

    Ensures:
        - Both messages are written to `engine.stdin`.
        - No cards are emitted and `turn_end.decide_turn_end` is never called.

    Raises:
        - AssertionError when `turn_end.decide_turn_end` is called or an assertion fails.
    """
    def refuse_verdict( state ):
        """
        Fail the test when a verdict is unexpectedly taken.

        Raises:
            - AssertionError when called.
        """
        raise AssertionError( "a verdict was taken: TurnEnd-1 takes none, and the idle card is phase 6's" )
    monkeypatch.setattr( turn_end, "decide_turn_end", refuse_verdict )
    async def go():
        """
        Verify that a message delivered during an active turn is queued and run next.

        Requires:
            - `tmp_path` from the enclosing test scope is a writable directory.

        Ensures:
            - Both delivered messages complete and return the session to idle.
            - Two engine stdin entries are logged and no cards are emitted.
            - The session is stopped before returning.

        Raises:
            - AssertionError when the logged stdin count is not two or any card is emitted.
        """
        harness = Harness( tmp_path )
        await harness.session.start()
        await harness.session.deliver( harness.message( "first" ) )
        await harness.session.deliver( harness.message( "second" ) )                  # during the turn: queued
        await wait_until( lambda: harness.session.state == session_module.SessionState.idle and len( harness.log.of( "voice.result" ) ) == 2 )
        assert len( harness.log.of( "engine.stdin" ) ) == 2 and harness.cards == []   # the second turn began from the first result; no card of any kind
        await harness.session.stop()
    run( go() )


def test_the_session_connects_nothing_of_turn_end_in_phase_4():
    """
    Verify that session_module does not expose turn_end.

    Delete this test once turn_end is connected to the session module.

    Ensures:
        - session_module has no turn_end attribute.

    Raises:
        - AssertionError when session_module defines turn_end.
    """
    assert not hasattr( session_module, "turn_end" )


# ---------------------------------------------------------------- the receipt is wired into the session the host builds

def test_the_host_hands_each_session_a_receipt_sender_when_the_sender_has_a_time_limit_and_none_when_it_has_not( tmp_path ):
    """
    Verify session receipt sender presence depends on host sender timeout.

    Spawns a session with a numeric timeout and with None, stubbing socket startup.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - `collab.send_receipt` is callable when `sender_timeout_seconds` is set.
        - `collab.send_receipt` is `None` when `sender_timeout_seconds` is `None`.

    Raises:
        - AssertionError when `collab.send_receipt` does not match the timeout setting.
    """
    async def go():
        """
        Verify send_receipt presence matches whether sender_timeout_seconds is configured.

        Runs with sender_timeout_seconds set to 10 and to None while stubbing start_socket to return False.

        Ensures:
            - collab.send_receipt is callable when sender_timeout_seconds is 10 and None when it is None.
            - All sessions are stopped via kit.stop_all() after each case.

        Raises:
            - AssertionError when send_receipt does not match the expected state.
        """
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
    """
    Verify that delivering an answer frame sends a receipt with its notification ID.

    Disables socket startup and attaches a fake receipt sender to the spawned session.

    Ensures:
        - `deliver_frame` returns `"answer"` for the delivered answer frame.
        - The fake sender receives a receipt payload matching the frame's notification ID.

    Raises:
        - AssertionError when the delivery result or receipt payload does not match.
    """
    async def go():
        """
        Verify that delivering an answer frame sends a receipt with the notification ID.

        Disables socket startup on the test host and attaches a fake receipt sender to the spawned persona.

        Ensures:
            - `deliver_frame` returns `"answer"` for the answer frame.
            - The fake sender receives a payload containing `"notification_id": "a-host-1"`.
            - All kit sessions are stopped before returning.

        Raises:
            - AssertionError when the delivery result or receipt payload does not match.
        """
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
