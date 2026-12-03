"""
`kernel lupin post timeout seconds` (Phase 1 spec, amendment of 2026-12-02, row 222), on the fakes: the start reads it with the other
kernel settings and refuses it, by name and with its splainer line, when it is absent, blank, not a whole number or outside 1 to 60;
the kernel's entry point hands it to `serve_kernel`, which bounds every post with it; and the two clauses the amendment adds, with
Kernel-3: a server that accepts the connection and does not answer within the setting is a failed post, and nothing is sent again,
for a reply (Voice-6: `voice.posted` with a null `http_status` and its three words null) and for a card (Card-2: one `advice.undelivered`).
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
    with FakeLupin() as lupin:
        state = start_with( build_start_root( tmp_path, lupin.url, edits={ POST_TIMEOUT: "25" } ) )
    assert state.values[ POST_TIMEOUT ] == 25


@pytest.mark.parametrize( "value, reason", [ ( None, "missing: the key is required" ), ( "0", "below 1: '0'" ), ( "61", "above 60: '61'" ),
                                             ( "ten", "not a whole number: 'ten'" ) ] )
def test_a_post_timeout_absent_or_out_of_bounds_refuses_the_start_by_name_with_its_splainer_line( tmp_path, value, reason ):
    """A refusal of the start is exit 78 (`StartRefused`, as every refused setting); the sentence names the setting and prints its line."""
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, edits={ POST_TIMEOUT: value } ) )
        assert lupin.requests == []
    kernel, splainer = sentence.split( "\n", 1 )
    assert kernel == f"{POST_TIMEOUT}: {reason}"
    assert splainer.startswith( f"'Splainer says: [{POST_TIMEOUT}] = How long, in seconds, the kernel waits for Lupin's answer each time it posts" )


def test_the_entry_point_hands_the_setting_to_serve_kernel( monkeypatch ):
    seen = {}

    async def serve_kernel( state, fields, context, home, notify_ready=None, host=None, *, sender_timeout_seconds=None ):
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
    records = []

    async def go( lupin ):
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
