"""
Tests for `kernel lupin post timeout seconds` using fake Lupin servers.

Startup reads the setting and refuses it with its splainer line when absent, blank, not a whole number, or outside 1 to 60.
The entry point passes the value to `serve_kernel`, which bounds every post.
When a server accepts a connection without answering in time, the post fails without retry.
Replies log `voice.posted` with a null `http_status` and null fields, and cards record one `advice.undelivered`.
"""

import asyncio
import time
import types

import pytest

from uhw_kernel import kernel_service
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.config.kernel_settings import POST_TIMEOUT
from uhw_kernel.manager_advice import UNDELIVERED
from uhw_kernel.notifications import build_reply_poster
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_lupin_sender import LoopbackLupin
from uhw_kernel.tests.test_notifications import NULLS, OWNER, PERSONA, QUEUED, SENDER, build_harness, end_turn
from uhw_kernel.tests.test_start import refusal_of, start_with

LIMIT_SECONDS  = 1                  # the setting's least value: the shortest a test can wait
HELD_SECONDS   = 3                  # the silent server holds each request this long, past the limit
CARD           = { "message": "Ada's process was killed for memory.", "priority": "high", "type": "alert" }


# ---------------------------------------------------------------- the start

def test_the_start_reads_the_post_timeout_with_the_kernel_settings( tmp_path ):
    """
    Verify that startup reads the configured post timeout as an integer.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Startup parses the string post timeout setting into an integer value in state.

    Raises:
        - AssertionError when the parsed post timeout does not equal 25.
    """
    with FakeLupin() as lupin:
        state = start_with( build_start_root( tmp_path, lupin.url, edits={ POST_TIMEOUT: "25" } ) )
    assert state.values[ POST_TIMEOUT ] == 25


@pytest.mark.parametrize( "value, reason", [ ( None, "missing: the key is required" ), ( "0", "below 1: '0'" ), ( "61", "above 60: '61'" ),
                                             ( "ten", "not a whole number: 'ten'" ) ] )
def test_a_post_timeout_absent_or_out_of_bounds_refuses_the_start_by_name_with_its_splainer_line( tmp_path, value, reason ):
    """
    Verify that an absent or invalid post timeout refuses startup with its splainer line.

    A refused start exits with code 78 (`StartRefused`), matching every other refused setting.

    Ensures:
        - No HTTP requests reach the fake Lupin server.
        - The refusal sentence names the setting, states the reason, and prints its splainer line.

    Raises:
        - AssertionError when the refusal sentence or request list does not match.
    """
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, edits={ POST_TIMEOUT: value } ) )
        assert lupin.requests == []
    kernel, splainer = sentence.split( "\n", 1 )
    assert kernel == f"{POST_TIMEOUT}: {reason}"
    assert splainer.startswith( f"'Splainer says: [{POST_TIMEOUT}] = How long, in seconds, the kernel waits for Lupin's answer each time it posts" )


def test_the_entry_point_hands_the_setting_to_serve_kernel( monkeypatch ):
    """
    Verify that the serve entry point forwards the post-timeout setting to serve_kernel.

    Replaces prepare_service and serve_kernel with stubs, builds the entry points, and runs them with a configured state.

    Requires:
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - serve_kernel receives sender_timeout_seconds matching the value in state.values.

    Raises:
        - AssertionError when serve_kernel does not receive the configured timeout value.
    """
    seen = {}

    async def serve_kernel( state, fields, context, home, notify_ready=None, host=None, *, sender_timeout_seconds=None ):
        """
        Record the sender_timeout_seconds argument in the seen mapping.

        Ensures:
            - seen["sender_timeout_seconds"] is set to sender_timeout_seconds.

        Raises:
            - nothing
        """
        seen[ "sender_timeout_seconds" ] = sender_timeout_seconds

    monkeypatch.setattr( kernel_service, "prepare_service", lambda state, home: types.SimpleNamespace( later_fields={} ) )
    monkeypatch.setattr( kernel_service, "serve_kernel", serve_kernel )
    prepare, serve = kernel_service.build_entry_points( "/home/kernel" )
    state = types.SimpleNamespace( values={ POST_TIMEOUT: 12 } )
    prepare( state, "/home/kernel" )
    serve( state, {} )
    assert seen == { "sender_timeout_seconds": 12 }


# ---------------------------------------------------------------- a server that accepts the connection and does not answer

def test_voice_6_a_reply_the_server_does_not_answer_within_the_setting_is_a_failed_post_and_is_not_sent_again( tmp_path ):
    """
    Verify that a timed-out reply post fails without retrying.

    Posts a reply to a loopback server that holds responses past the configured timeout. Waits past the server hold to confirm no second request arrives.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The harness logs one `voice.posted` entry with all fields in `NULLS` matching `NULLS`.
        - Exactly one request reaches the server.
        - The turn completes after `LIMIT_SECONDS` and before `HELD_SECONDS`.

    Raises:
        - AssertionError when the post retries, finishes outside the timeout window, or logs unexpected fields.
    """
    with LoopbackLupin( "slow", 200, QUEUED, slow_seconds=HELD_SECONDS ) as lupin:
        harness = build_harness( tmp_path, build_reply_poster( lupin.url, "secret-key", OWNER, PERSONA, SENDER, LIMIT_SECONDS ) )
        started = time.monotonic()
        end_turn( harness, "The build is green." )
        elapsed = time.monotonic() - started
        time.sleep( HELD_SECONDS - LIMIT_SECONDS + 0.5 )                         # past the server's hold: a second post would have arrived
        requests = len( lupin.requests )
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == NULLS
    assert requests == 1 and LIMIT_SECONDS <= elapsed < HELD_SECONDS


def test_card_2_a_card_the_server_does_not_answer_within_the_setting_is_one_advice_undelivered_and_is_not_sent_again():
    """
    Verify a timed-out card post emits one undelivered advice and does not retry.

    Posts a card to a slow loopback server that holds responses beyond the timeout limit.

    Ensures:
        - Exactly one undelivered advice is recorded with no HTTP status, error "no answer", and matching persona ID.
        - The server receives only one request and wait_for_posts returns between the timeout limit and server hold time.

    Raises:
        - AssertionError when any timeout, advice record, or request count check fails.
    """
    records = []

    async def go( lupin ):
        """
        Post a card with a timeout limit and return the wait duration in seconds.

        Records emitted events into the enclosing records list and sleeps past the server hold duration after posts finish.

        Requires:
            - `lupin` exposes a reachable server `url` attribute.

        Ensures:
            - Returns elapsed seconds from posting the card until `wait_for_posts` completes.
            - Appends poster callback `(kind, data)` tuples to the enclosing `records` list.

        Raises:
            - AssertionError when `poster.begin_serving` returns a falsy value.
        """
        poster = CardPoster( lupin.url, OWNER, "secret-key", [] )
        assert poster.begin_serving( lambda kind, data: records.append( ( kind, data ) ), LIMIT_SECONDS )
        started = time.monotonic()
        poster.post_card( CARD, persona_id=PERSONA, level=None, word=None )
        await poster.wait_for_posts()
        elapsed = time.monotonic() - started
        await asyncio.sleep( HELD_SECONDS - LIMIT_SECONDS + 0.5 )
        return elapsed

    with LoopbackLupin( "slow", 200, { "status": "queued", "delivered": True }, slow_seconds=HELD_SECONDS ) as lupin:
        elapsed  = asyncio.run( go( lupin ) )
        requests = len( lupin.requests )
    assert [ kind for kind, _ in records ] == [ UNDELIVERED ]
    assert ( records[ 0 ][ 1 ][ "http_status" ], records[ 0 ][ 1 ][ "error" ], records[ 0 ][ 1 ][ "persona_id" ] ) == ( None, "no answer", PERSONA )
    assert requests == 1 and LIMIT_SECONDS <= elapsed < HELD_SECONDS
