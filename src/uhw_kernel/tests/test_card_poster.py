"""
Tests for CardPoster delivery, queueing, and thread handoff using fakes.

A card is posted through the shared sender, and failed delivery writes one `advice.undelivered` record.
Each of the four card sources reaches the post.
Cards queued before serving starts are posted once when it begins, leaving the pending list empty.
A card handed over from a worker thread is posted once on the kernel's event loop.
"""

import asyncio
import threading
import types
from urllib.parse import parse_qsl, urlsplit

from uhw_kernel.capacity import report_oom_kill
from uhw_kernel.card_post import KERNEL_SENDER, KEY_HEADER, NOTIFY_PATH
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.engine_account import EngineAccount
from uhw_kernel.engine_account_host import AccountMonitor
from uhw_kernel.manager_advice import ALERT, UNDELIVERED, advise_manager
from uhw_kernel.persona_host import PersonaHost
from uhw_kernel.log.segment_reader import read_records_newest_first as read_records
from uhw_kernel.tests.test_engine_account_host import FakeAgy
from uhw_kernel.tests.test_session_log import open_log

LUPIN     = "http://lupin.test:8000"
OWNER     = "owner@example.org"
KEY       = "fleet-key"
TIMEOUT   = 7
DELIVERED = ( 200, { "status": "queued", "delivered": True, "notification_id": "n-1" } )
NOT_HERE  = ( 200, { "status": "user_not_available", "delivered": False, "notification_id": "n-2" } )
NO_SUCH   = ( 404, { "detail": "no such user" } )
NO_ANSWER = ( None, None )
CARD      = { "message": "Ada's process was killed for memory.", "priority": "high", "type": "alert" }


class FakeDoor:
    """
    Stand-in for the shared sender that records each request and returns a scripted pair.

    Each recorded request also captures the thread it ran on.
    """

    def __init__( self, answer=DELIVERED ):
        """
        Store the canned answer and initialize an empty request list.

        Ensures:
            - `self.answer` holds the provided answer.
            - `self.requests` is an empty list.

        Raises:
            - nothing
        """
        self.answer, self.requests = answer, []

    async def __call__( self, address, headers, method, timeout_seconds ):
        """
        Record an incoming request and return the configured answer.

        Ensures:
            - Appends the request details and current thread identifier to `self.requests`.
            - Returns `self.answer`.

        Raises:
            - nothing
        """
        self.requests.append( { "address": address, "headers": headers, "method": method, "timeout": timeout_seconds,
                                "thread": threading.get_ident() } )
        return self.answer

    def list_queries( self ):
        """Ensures: the query of each request, as a dict."""
        return [ dict( parse_qsl( urlsplit( request[ "address" ] ).query ) ) for request in self.requests ]


def build_poster( answer=DELIVERED, pending=None ):
    """Ensures: ( poster, door, records ) on a fake door; the poster is not yet serving."""
    door, records = FakeDoor( answer ), []
    poster = CardPoster( LUPIN, OWNER, KEY, [] if pending is None else pending, send=door )
    poster.records = records
    return poster, door, records


def run_serving( poster, body ):
    """
    Run body on an event loop while the poster serves, then wait for all posts.

    Requires:
        - poster provides begin_serving, records, and wait_for_posts
        - body is a callable accepting poster and returning a value or coroutine

    Ensures:
        - poster records each posted (kind, data) tuple while serving
        - body(poster) runs and is awaited if it returns a coroutine
        - every pending post completes before returning
        - the event loop runs with debug mode enabled

    Raises:
        - nothing
    """
    async def scenario():
        """
        Run the test body against the card poster while recording posted cards.

        Ensures:
            - Starts serving with a callback that appends each `(kind, data)` pair to `poster.records`.
            - Calls `body(poster)` and awaits the result when it is a coroutine.
            - Waits for pending posts to finish via `poster.wait_for_posts()`.

        Raises:
            - nothing
        """
        poster.begin_serving( lambda kind, data: poster.records.append( ( kind, data ) ), TIMEOUT )
        result = body( poster )
        if asyncio.iscoroutine( result ): await result
        await poster.wait_for_posts()
    asyncio.run( scenario(), debug=True )                                         # debug mode refuses a loop touched from another thread


def list_undelivered( records ):
    """
    Return the data payloads from records tagged as undelivered.

    Requires:
        - records is an iterable of two-element tuples containing kind and data.

    Ensures:
        - returns a list of data elements whose kind matches the undelivered constant.

    Raises:
        - nothing
    """
    return [ data for kind, data in records if kind == UNDELIVERED ]


# ---------------------------------------------------------------- the post and how it is counted

def test_a_delivered_card_is_one_post_of_the_five_fields_with_the_key_and_no_record():
    """
    Verify that a delivered card sends one POST request and leaves no undelivered record.

    Ensures:
        - Exactly one HTTP POST request is sent with the configured timeout and key header.
        - The request targets the notification path with the card, owner, and sender fields.
        - No undelivered card records remain after delivery.

    Raises:
        - AssertionError when any delivery assertion fails.
    """
    poster, door, records = build_poster()
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert len( door.requests ) == 1
    request = door.requests[ 0 ]
    assert request[ "method" ] == "POST" and request[ "timeout" ] == TIMEOUT and request[ "headers" ] == { KEY_HEADER: KEY }
    assert request[ "address" ].startswith( LUPIN + NOTIFY_PATH + "?" )
    assert door.list_queries() == [ { **CARD, "target_user": OWNER, "sender_id": KERNEL_SENDER } ]
    assert list_undelivered( records ) == []


def test_a_card_lupin_did_not_deliver_is_one_undelivered_record_holding_its_status_word_and_is_not_sent_again():
    """
    Verify an undelivered card is sent once and recorded with its status word.

    Ensures:
        - The poster sends one request and does not retry.
        - The undelivered records hold one card entry with HTTP status 200 and status "user_not_available".

    Raises:
        - nothing
    """
    poster, door, records = build_poster( NOT_HERE )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert len( door.requests ) == 1
    assert list_undelivered( records ) == [ { "persona_id": None, "level": None, "word": None, "channel": "card",
                                              "error": "not delivered: user_not_available", "http_status": 200, "status": "user_not_available" } ]


def test_an_account_the_server_does_not_hold_is_one_undelivered_record_with_the_404():
    """
    Verify posting to an unknown account records one undelivered entry with HTTP 404.

    Ensures:
        - Exactly one undelivered record is written with `http_status` 404 and `status` None.

    Raises:
        - AssertionError when the undelivered record does not match the expected 404 state.
    """
    poster, door, records = build_poster( NO_SUCH )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    ( record, ) = list_undelivered( records )
    assert record[ "http_status" ] == 404 and record[ "status" ] is None


def test_a_door_that_refuses_the_connection_as_a_restart_does_is_one_undelivered_record_and_no_second_send():
    """
    Verify a refused connection records one undelivered entry without retrying.

    Ensures:
        - `door.requests` has one request after posting a card to a door that refuses the connection.
        - `list_undelivered` returns one record with `None` for `http_status` and `status`, and `"no answer"` for `error`.

    Raises:
        - nothing
    """
    poster, door, records = build_poster( NO_ANSWER )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert len( door.requests ) == 1
    ( record, ) = list_undelivered( records )
    assert ( record[ "http_status" ], record[ "status" ], record[ "error" ] ) == ( None, None, "no answer" )


def test_a_card_with_a_fourth_field_is_not_sent_and_is_one_undelivered_record():
    """
    Verify that a card with an extra field is rejected and recorded as undelivered.

    Ensures:
        - No request is sent through the door when a card has a fourth field.
        - One undelivered record is written with an error naming the allowed card fields.

    Raises:
        - nothing
    """
    poster, door, records = build_poster()
    run_serving( poster, lambda poster: poster.post_card( { **CARD, "persona_id": "a1b2c3d4" } ) )
    assert door.requests == []
    ( record, ) = list_undelivered( records )
    assert record[ "error" ].startswith( "a card holds message, priority, type" )


def test_the_record_never_holds_the_cards_message():
    """
    Verify that posting a card omits the card message from the recorded entries.

    Ensures:
        - The card message does not appear in the string representation of records.

    Raises:
        - AssertionError when the card message appears in the recorded entries.
    """
    poster, door, records = build_poster( NOT_HERE )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert CARD[ "message" ] not in repr( records )


# ---------------------------------------------------------------- the backlog (row 216, ruling 12)

def test_cards_queued_before_the_serve_step_are_posted_once_when_it_begins_and_the_list_then_stays_empty():
    """
    Verify queued cards flush in order once serving starts and leave the pending list empty.

    Ensures:
        - Cards posted before serving accumulate in `pending` without sending door requests.
        - Starting the serve step posts queued cards followed by new cards in order.
        - The `pending` list is empty after the serve step finishes.

    Raises:
        - AssertionError when cards are sent early, posted out of order, or remain pending.
    """
    pending = []
    poster, door, records = build_poster( pending=pending )
    first, second = { **CARD, "message": "first" }, { **CARD, "message": "second" }
    poster.post_card( first ); poster.post_card( second )
    assert [ card for card, context in pending ] == [ first, second ] and door.requests == []                  # nothing is sent before the serve step
    later = { **CARD, "message": "later" }
    run_serving( poster, lambda poster: poster.post_card( later ) )
    assert [ query[ "message" ] for query in door.list_queries() ] == [ "first", "second", "later" ]
    assert pending == []


def test_with_no_timeout_named_nothing_posts_and_the_cards_stay_queued():
    """
    Verify that serving without a timeout posts no cards and leaves them queued.

    Ensures:
        - `begin_serving` returns `False` when given `None` as the timeout.
        - No requests reach the door and no records are logged.
        - Cards posted before and after `begin_serving` remain in the pending list.

    Raises:
        - AssertionError when `begin_serving` succeeds, a request is sent, or queued cards change.
    """
    pending = []
    poster, door, records = build_poster( pending=pending )
    poster.post_card( CARD )

    async def scenario():
        """
        Assert begin_serving returns False, post a card, and wait for posts.

        Requires:
            - poster and records are bound in the enclosing scope.

        Ensures:
            - poster.begin_serving returns False for a recorder callback and None.
            - poster.post_card is called and pending posts complete.

        Raises:
            - AssertionError when poster.begin_serving does not return False.
        """
        assert poster.begin_serving( lambda kind, data: records.append( ( kind, data ) ), None ) is False
        poster.post_card( CARD )
        await poster.wait_for_posts()
    asyncio.run( scenario(), debug=True )
    assert door.requests == [] and [ card for card, context in pending ] == [ CARD, CARD ] and records == []


def test_each_card_still_queued_at_the_stop_writes_one_undelivered_record_and_the_list_is_emptied():
    """
    Verify abandon_pending empties the queue and records each queued card as undelivered.

    Ensures:
        - Two queued cards produce a return count of two, an empty pending list, and no door requests.
        - Each undelivered record preserves card metadata and includes the expected error message.

    Raises:
        - nothing
    """
    pending = []
    poster, door, records = build_poster( pending=pending )
    poster.post_card( CARD, persona_id="a1b2c3d4", level="alert", word="held" )
    poster.post_card( CARD )
    assert poster.abandon_pending( lambda kind, data: records.append( ( kind, data ) ) ) == 2
    assert pending == [] and door.requests == []
    first, second = list_undelivered( records )
    assert ( first[ "persona_id" ], first[ "level" ], first[ "word" ], first[ "channel" ] ) == ( "a1b2c3d4", "alert", "held", "card" )
    assert second[ "persona_id" ] is None and "time limit is not named" in second[ "error" ]


def test_g2_the_stops_wait_for_a_post_under_way_is_limited_and_the_post_is_abandoned_with_one_record():
    """
    Verify the stop's card wait is bounded and a post cut short leaves one record.

    A post still under way at the limit is cancelled.

    Ensures:
        - `wait_for_posts( 0.2 )` returns after about 0.2 s while the door holds the post for 5 s
        - `abandon_pending` counts the post, writes one `advice.undelivered` naming the cut-short wait, and the task ends cancelled
        - a post that ended inside the limit writes nothing
    """
    poster, door, records = build_poster()

    async def held_door( address, headers, method, timeout_seconds ):
        """Ensures: holds the post for 5 s, then answers delivered."""
        await asyncio.sleep( 5 )
        return DELIVERED

    async def scenario():
        """Ensures: ( seconds waited, abandoned count, tasks left ) as asserted below."""
        poster.begin_serving( lambda kind, data: records.append( ( kind, data ) ), TIMEOUT )
        poster.post_card( CARD )
        await poster.wait_for_posts()                                    # the first card is answered at once by the fake door
        poster.send = held_door
        poster.post_card( CARD, persona_id="a1b2c3d4", level="alert", word="crashed" )
        began = asyncio.get_running_loop().time()
        await poster.wait_for_posts( 0.2 )
        waited = asyncio.get_running_loop().time() - began
        count  = poster.abandon_pending( lambda kind, data: records.append( ( kind, data ) ) )
        await asyncio.gather( *list( poster.tasks ), return_exceptions=True )      # a cancelled post ends on the loop's next turns
        return waited, count, len( poster.tasks )

    waited, count, left = asyncio.run( scenario() )
    assert 0.2 <= waited < 1.0 and count == 1 and left == 0
    ( record, ) = list_undelivered( records )
    assert ( record[ "persona_id" ], record[ "word" ] ) == ( "a1b2c3d4", "crashed" ) and "wait for its cards ran out" in record[ "error" ]


def test_a_lapse_card_from_the_meters_worker_thread_is_posted_once_on_the_event_loop():
    """
    Verify a lapse card from a worker thread posts once on the event loop.

    Runs `AccountMonitor.poll` in a worker thread via `asyncio.to_thread` while serving a poster.
    Checks that the resulting urgent lapse card is delivered on the event loop thread.

    Ensures:
        - Exactly one request is sent to the fake door on the event loop thread.
        - The posted query has urgent priority and mentions that the account has lapsed.

    Raises:
        - AssertionError when the card count, thread, priority, or message does not match.
    """
    poster, door, records = build_poster()
    monitor = AccountMonitor( EngineAccount(), 300, 6, "lupin-host-test", "tester", lambda kind, data: None, poster.post_card,
                              run=FakeAgy( [ None ] ), clock=lambda: 1000.0, sleep=lambda seconds: None )
    seen = {}

    async def poll_in_a_thread( poster ):
        """
        Poll the monitor in a worker thread and wait for poster activity.

        Records the event loop thread ID in `seen["loop"]`, then runs `monitor.poll` via `asyncio.to_thread` as `run_meter_loop` does.

        Requires:
            - `poster` exposes a `tasks` attribute.

        Ensures:
            - `seen["loop"]` holds the event loop thread ID.
            - `door.requests` or `poster.tasks` is non-empty when the coroutine returns.

        Raises:
            - nothing
        """
        seen[ "loop" ] = threading.get_ident()
        await asyncio.to_thread( monitor.poll )                                  # as `run_meter_loop` polls
        while not door.requests and not poster.tasks: await asyncio.sleep( 0.01 )
    run_serving( poster, poll_in_a_thread )
    assert len( door.requests ) == 1 and door.requests[ 0 ][ "thread" ] == seen[ "loop" ]
    assert "has lapsed" in door.list_queries()[ 0 ][ "message" ] and door.list_queries()[ 0 ][ "priority" ] == "urgent"


# ---------------------------------------------------------------- each of the four card sources reaches the post

def test_source_1_the_manager_advice_reaches_the_post_and_the_block_is_written_in_every_case():
    """
    Verify manager advice posts a card and writes a block across all delivery outcomes.

    Exercises delivered and failed poster responses, checking that undelivered records include the expected metadata, HTTP status, and error text.

    Ensures:
        - One block is written and one card request is posted for each delivery outcome.
        - No undelivered record is written when delivery succeeds, and one is written on each failure.
        - Each undelivered record contains the persona ID, alert level, word, channel, HTTP status, and error string.

    Raises:
        - AssertionError when the block count, posted message, or undelivered record fields do not match.
    """
    for answer, undelivered in ( ( DELIVERED, 0 ), ( NOT_HERE, 1 ), ( NO_SUCH, 1 ), ( NO_ANSWER, 1 ) ):
        poster, door, records = build_poster( answer )
        blocks  = []
        persona = types.SimpleNamespace( persona_id="a1b2c3d4", manager_id="m1m2m3m4", voice_persona="ada", role="implementer" )
        run_serving( poster, lambda poster: advise_manager( persona, ALERT, "held", "Ada's tool call is held.", hhmmss="12:00:00",
                                                             write_block=lambda *block: blocks.append( block ), post_card=poster.post_card,
                                                             write_record=lambda kind, data: records.append( ( kind, data ) ) ) )
        assert len( blocks ) == 1 and len( door.requests ) == 1, answer
        assert door.list_queries()[ 0 ][ "message" ] == "Ada's tool call is held."
        found = list_undelivered( records )
        assert len( found ) == undelivered, answer
        for record in found:                                                      # the ruled shape (row 108, ruling 13), with Lupin's answer beside it
            assert { key: record[ key ] for key in ( "persona_id", "level", "word", "channel" ) } == \
                   { "persona_id": "a1b2c3d4", "level": "alert", "word": "held", "channel": "card" }, answer
            assert record[ "http_status" ] == answer[ 0 ] and isinstance( record[ "error" ], str )


def test_source_2_the_kill_report_reaches_the_human_through_the_advice():
    """
    Verify that an OOM kill report is delivered to the door and recorded.

    Ensures:
        - A `session.oom_killed` persona record is written for the killed persona.
        - One door request is sent with a message mentioning "killed for memory".
        - No kernel records remain undelivered after serving completes.

    Raises:
        - AssertionError when the persona record, door request, or delivery state fails.
    """
    poster, door, records = build_poster()
    persona = types.SimpleNamespace( persona_id="a1b2c3d4", manager_id=None, voice_persona="ada", role="implementer" )
    told    = []
    run_serving( poster, lambda poster: report_oom_kill( persona, { "persona_id": "a1b2c3d4" }, hhmmss="12:00:00", write_block=None,
                                                         post_card=poster.post_card, write_persona_record=lambda *record: told.append( record ),
                                                         write_kernel_record=lambda kind, data: records.append( ( kind, data ) ) ) )
    assert [ record[ 1 ] for record in told ] == [ "session.oom_killed" ]
    assert len( door.requests ) == 1 and "killed for memory" in door.list_queries()[ 0 ][ "message" ]
    assert list_undelivered( records ) == []


def test_source_3_the_persona_hosts_alert_carries_the_three_fields_and_reaches_the_post():
    """
    Verify that PersonaHost.post_alert_of posts a high-priority alert to the door.

    Ensures:
        - The posted query carries the alert message, high priority, alert type, owner, and kernel sender.
        - No undelivered records remain after the poster serves the alert.

    Raises:
        - nothing
    """
    poster, door, records = build_poster()
    host  = types.SimpleNamespace( post_card=poster.post_card )
    row   = types.SimpleNamespace( persona_id="a1b2c3d4" )
    alert = PersonaHost.post_alert_of( host, row )
    run_serving( poster, lambda poster: alert( "Ada's engine process ended during a turn." ) )
    assert door.list_queries() == [ { "message": "Ada's engine process ended during a turn.", "priority": "high", "type": "alert",
                                      "target_user": OWNER, "sender_id": KERNEL_SENDER } ]
    assert list_undelivered( records ) == []


def test_source_3_an_alert_that_is_not_delivered_names_the_persona_in_its_record():
    """
    Verify an undelivered persona alert records the persona ID and alert metadata.

    Ensures:
        - Posting an alert while the user is unavailable creates one undelivered record.
        - The record stores the persona ID, alert level, no word, and user_not_available status.

    Raises:
        - AssertionError when the undelivered record fields do not match the expected values.
    """
    poster, door, records = build_poster( NOT_HERE )
    alert = PersonaHost.post_alert_of( types.SimpleNamespace( post_card=poster.post_card ), types.SimpleNamespace( persona_id="a1b2c3d4" ) )
    run_serving( poster, lambda poster: alert( "Ada's engine process ended during a turn." ) )
    ( record, ) = list_undelivered( records )
    assert ( record[ "persona_id" ], record[ "level" ], record[ "word" ], record[ "status" ] ) == ( "a1b2c3d4", "alert", None, "user_not_available" )


def test_source_3_the_alert_built_by_the_persona_host_holds_no_persona_id():
    """
    Verify PersonaHost.post_alert_of emits an alert card without a persona_id key.

    Ensures:
        - The posted alert card contains only the message, priority, and type keys.

    Raises:
        - AssertionError when the posted card keys do not match the expected set.
    """
    cards = []
    alert = PersonaHost.post_alert_of( types.SimpleNamespace( post_card=lambda card, **context: cards.append( card ) ), types.SimpleNamespace( persona_id="a1b2c3d4" ) )
    alert( "Ada asked for conversation 1 and the engine started 2." )
    assert [ set( card ) for card in cards ] == [ { "message", "priority", "type" } ]


def test_source_4_the_engine_accounts_lapse_card_reaches_the_post():
    """
    Verify that an engine account lapse card reaches the post door.

    Polls an AccountMonitor backed by FakeAgy returning None while serving the poster.

    Ensures:
        - Exactly one request reaches the door with "has lapsed" in its message.
        - No undelivered records remain after polling completes.

    Raises:
        - AssertionError when the request is missing, malformed, or undelivered.
    """
    poster, door, records = build_poster()
    monitor = AccountMonitor( EngineAccount(), 300, 6, "lupin-host-test", "tester", lambda kind, data: None, poster.post_card,
                              run=FakeAgy( [ None ] ), clock=lambda: 1000.0, sleep=lambda seconds: None )
    run_serving( poster, lambda poster: monitor.poll() )
    assert len( door.requests ) == 1 and "has lapsed" in door.list_queries()[ 0 ][ "message" ]
    assert list_undelivered( records ) == []


def test_a_card_handed_over_after_the_kernels_loop_and_log_have_closed_is_dropped_with_one_line_on_standard_error( tmp_path, capsys ):
    """
    Verify a card handed over after the loop and the real log have closed raises nothing.

    Ensures:
        - the call from outside the closed loop returns and sends nothing
        - exactly one line goes to standard error, naming the persona and the closed loop
        - no record reaches the log

    Raises:
        - AssertionError when the call raises, or the standard error holds other than one line, or a record is written
    """
    sent = []
    async def refuse( *arguments, **keywords ):
        """Ensures: the send is placed in `sent`; the answer is none."""
        sent.append( arguments )
        return NO_ANSWER

    poster = CardPoster( LUPIN, OWNER, KEY, [], send=refuse )
    log    = open_log( tmp_path )

    async def serve():
        """Ensures: the poster serves on the real log, which then closes."""
        await log.start()
        poster.begin_serving( log.append, TIMEOUT )
        await log.close()

    asyncio.run( serve() )
    capsys.readouterr()
    poster.post_card( CARD, persona_id="a1b2c3d4", level=ALERT, word="killed" )
    lines = capsys.readouterr().err.splitlines()
    assert sent == [] and len( lines ) == 1
    assert "a1b2c3d4" in lines[ 0 ] and "loop had closed" in lines[ 0 ]
    assert [ record for record in read_records( tmp_path ) if record[ "kind" ] == UNDELIVERED ] == []


def test_a_card_handed_over_with_no_loop_running_and_the_log_still_open_is_dropped_with_one_line_on_standard_error( tmp_path, capsys ):
    """
    Verify a card handed over after the loop ended, the real log still open, raises nothing.

    Ensures:
        - `SessionLog.append` finds no running loop, and the poster drops the card
        - exactly one line goes to standard error, naming the persona
        - nothing is sent

    Raises:
        - AssertionError when the call raises, or the standard error holds other than one line
    """
    sent = []
    async def refuse( *arguments, **keywords ):
        """Ensures: the send is placed in `sent`; the answer is none."""
        sent.append( arguments )
        return NO_ANSWER

    poster = CardPoster( LUPIN, OWNER, KEY, [], send=refuse )
    log    = open_log( tmp_path )

    async def serve():
        """Ensures: the poster serves on the open log; the loop ends, the log stays open."""
        await log.start()
        poster.begin_serving( log.append, TIMEOUT )

    asyncio.run( serve() )
    assert not log.closed
    capsys.readouterr()
    poster.post_card( CARD, persona_id="a1b2c3d4", level=ALERT, word="killed" )
    lines = capsys.readouterr().err.splitlines()
    assert sent == [] and len( lines ) == 1 and "a1b2c3d4" in lines[ 0 ] and "no running event loop" in lines[ 0 ]
