"""
D4 on the fakes: the card's post through the shared sender. A card is posted only when Lupin says it was delivered, otherwise
one `advice.undelivered` (row 175); each of the four card sources reaches the post; the cards queued before the serve step are
posted once when it begins, and the list then stays empty (row 216, ruling 12); a card handed over from a worker thread is
posted once, on the kernel's event loop.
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
from uhw_kernel.tests.test_engine_account_host import FakeAgy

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
    """The shared sender's stand-in: records each request and the thread it ran on, and answers the scripted pair."""

    def __init__( self, answer=DELIVERED ):
        self.answer, self.requests = answer, []

    async def __call__( self, address, headers, method, timeout_seconds ):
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
    """Ensures: runs body( poster ) on an event loop once the poster serves, then waits for every post."""
    async def scenario():
        poster.begin_serving( lambda kind, data: poster.records.append( ( kind, data ) ), TIMEOUT )
        result = body( poster )
        if asyncio.iscoroutine( result ): await result
        await poster.wait_for_posts()
    asyncio.run( scenario(), debug=True )                                         # debug mode refuses a loop touched from another thread


def list_undelivered( records ):
    return [ data for kind, data in records if kind == UNDELIVERED ]


# ---------------------------------------------------------------- the post and how it is counted

def test_a_delivered_card_is_one_post_of_the_five_fields_with_the_key_and_no_record():
    poster, door, records = build_poster()
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert len( door.requests ) == 1
    request = door.requests[ 0 ]
    assert request[ "method" ] == "POST" and request[ "timeout" ] == TIMEOUT and request[ "headers" ] == { KEY_HEADER: KEY }
    assert request[ "address" ].startswith( LUPIN + NOTIFY_PATH + "?" )
    assert door.list_queries() == [ { **CARD, "target_user": OWNER, "sender_id": KERNEL_SENDER } ]
    assert list_undelivered( records ) == []


def test_a_card_lupin_did_not_deliver_is_one_undelivered_record_holding_its_status_word_and_is_not_sent_again():
    poster, door, records = build_poster( NOT_HERE )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert len( door.requests ) == 1
    assert list_undelivered( records ) == [ { "persona_id": None, "level": None, "word": None, "channel": "card",
                                              "error": "not delivered: user_not_available", "http_status": 200, "status": "user_not_available" } ]


def test_an_account_the_server_does_not_hold_is_one_undelivered_record_with_the_404():
    poster, door, records = build_poster( NO_SUCH )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    ( record, ) = list_undelivered( records )
    assert record[ "http_status" ] == 404 and record[ "status" ] is None


def test_a_door_that_refuses_the_connection_as_a_restart_does_is_one_undelivered_record_and_no_second_send():
    poster, door, records = build_poster( NO_ANSWER )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert len( door.requests ) == 1
    ( record, ) = list_undelivered( records )
    assert ( record[ "http_status" ], record[ "status" ], record[ "error" ] ) == ( None, None, "no answer" )


def test_a_card_with_a_fourth_field_is_not_sent_and_is_one_undelivered_record():
    poster, door, records = build_poster()
    run_serving( poster, lambda poster: poster.post_card( { **CARD, "persona_id": "a1b2c3d4" } ) )
    assert door.requests == []
    ( record, ) = list_undelivered( records )
    assert record[ "error" ].startswith( "a card holds message, priority, type" )


def test_the_record_never_holds_the_cards_message():
    poster, door, records = build_poster( NOT_HERE )
    run_serving( poster, lambda poster: poster.post_card( CARD ) )
    assert CARD[ "message" ] not in repr( records )


# ---------------------------------------------------------------- the backlog (row 216, ruling 12)

def test_cards_queued_before_the_serve_step_are_posted_once_when_it_begins_and_the_list_then_stays_empty():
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
    pending = []
    poster, door, records = build_poster( pending=pending )
    poster.post_card( CARD )

    async def scenario():
        assert poster.begin_serving( lambda kind, data: records.append( ( kind, data ) ), None ) is False
        poster.post_card( CARD )
        await poster.wait_for_posts()
    asyncio.run( scenario(), debug=True )
    assert door.requests == [] and [ card for card, context in pending ] == [ CARD, CARD ] and records == []


def test_each_card_still_queued_at_the_stop_writes_one_undelivered_record_and_the_list_is_emptied():
    pending = []
    poster, door, records = build_poster( pending=pending )
    poster.post_card( CARD, persona_id="a1b2c3d4", level="alert", word="held" )
    poster.post_card( CARD )
    assert poster.abandon_pending( lambda kind, data: records.append( ( kind, data ) ) ) == 2
    assert pending == [] and door.requests == []
    first, second = list_undelivered( records )
    assert ( first[ "persona_id" ], first[ "level" ], first[ "word" ], first[ "channel" ] ) == ( "a1b2c3d4", "alert", "held", "card" )
    assert second[ "persona_id" ] is None and "time limit is not named" in second[ "error" ]


def test_a_lapse_card_from_the_meters_worker_thread_is_posted_once_on_the_event_loop():
    poster, door, records = build_poster()
    monitor = AccountMonitor( EngineAccount(), 300, 6, "lupin-host-test", "tester", lambda kind, data: None, poster.post_card,
                              run=FakeAgy( [ None ] ), clock=lambda: 1000.0, sleep=lambda seconds: None )
    seen = {}

    async def poll_in_a_thread( poster ):
        seen[ "loop" ] = threading.get_ident()
        await asyncio.to_thread( monitor.poll )                                  # as `run_meter_loop` polls
        while not door.requests and not poster.tasks: await asyncio.sleep( 0.01 )
    run_serving( poster, poll_in_a_thread )
    assert len( door.requests ) == 1 and door.requests[ 0 ][ "thread" ] == seen[ "loop" ]
    assert "has lapsed" in door.list_queries()[ 0 ][ "message" ] and door.list_queries()[ 0 ][ "priority" ] == "urgent"


# ---------------------------------------------------------------- each of the four card sources reaches the post

def test_source_1_the_manager_advice_reaches_the_post_and_the_block_is_written_in_every_case():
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
    poster, door, records = build_poster()
    host  = types.SimpleNamespace( post_card=poster.post_card )
    row   = types.SimpleNamespace( persona_id="a1b2c3d4" )
    alert = PersonaHost.post_alert_of( host, row )
    run_serving( poster, lambda poster: alert( "Ada's engine process ended during a turn." ) )
    assert door.list_queries() == [ { "message": "Ada's engine process ended during a turn.", "priority": "high", "type": "alert",
                                      "target_user": OWNER, "sender_id": KERNEL_SENDER } ]
    assert list_undelivered( records ) == []


def test_source_3_an_alert_that_is_not_delivered_names_the_persona_in_its_record():
    poster, door, records = build_poster( NOT_HERE )
    alert = PersonaHost.post_alert_of( types.SimpleNamespace( post_card=poster.post_card ), types.SimpleNamespace( persona_id="a1b2c3d4" ) )
    run_serving( poster, lambda poster: alert( "Ada's engine process ended during a turn." ) )
    ( record, ) = list_undelivered( records )
    assert ( record[ "persona_id" ], record[ "level" ], record[ "word" ], record[ "status" ] ) == ( "a1b2c3d4", "alert", None, "user_not_available" )


def test_source_3_the_alert_built_by_the_persona_host_holds_no_persona_id():
    cards = []
    alert = PersonaHost.post_alert_of( types.SimpleNamespace( post_card=lambda card, **context: cards.append( card ) ), types.SimpleNamespace( persona_id="a1b2c3d4" ) )
    alert( "Ada asked for conversation 1 and the engine started 2." )
    assert [ set( card ) for card in cards ] == [ { "message", "priority", "type" } ]


def test_source_4_the_engine_accounts_lapse_card_reaches_the_post():
    poster, door, records = build_poster()
    monitor = AccountMonitor( EngineAccount(), 300, 6, "lupin-host-test", "tester", lambda kind, data: None, poster.post_card,
                              run=FakeAgy( [ None ] ), clock=lambda: 1000.0, sleep=lambda seconds: None )
    run_serving( poster, lambda poster: monitor.poll() )
    assert len( door.requests ) == 1 and "has lapsed" in door.list_queries()[ 0 ][ "message" ]
    assert list_undelivered( records ) == []
