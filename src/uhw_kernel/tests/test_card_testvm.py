"""
Card-2 on the test VM (Kernel-3; context exhaustion spec, line 4979, as the stop of the stage 2 plan reads it at line 443): the kernel's own
card writer, `card_poster.CardPoster`, posting cards built by `manager_advice.build_human_card` through `manager_advice.advise_manager`
to the destructive-test server on port 8000 with the real shared sender, the key and URL the kernel's start reads from lupin's real settings.

The owner address is read by `card_post.read_owner_address` from an owner file of the test's own, holding the test account's address
(row 216, ruling 1); the host's owner file is never touched and no card is addressed to the owner. "The human connected" is the test's
signed-in client (open decision 6, measured by probe 6). A test that finds the test account's variables unset is reported as not run,
never as passed (row 219, point 5). A refused or reset connection to port 8000 is run again once and named (row 216, ruling 2; row 219,
point 4). No GPU is touched; nothing is written under lupin's checkout.
"""
import asyncio
import os
import secrets
import time
import types
import urllib.parse

import pytest

from uhw_kernel import lupin_sender
from uhw_kernel.card_post import KERNEL_SENDER, read_owner_address
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.config.kernel_settings import POST_TIMEOUT
from uhw_kernel.manager_advice import ALERT, INFO, UNDELIVERED, advise_manager
from uhw_kernel.__main__ import run_start_checks
from uhw_kernel.tests.signed_in_client import ServerConnectionLost, SignedInClient, build_test_account_root, read_test_account, run_with_one_rerun

pytestmark = pytest.mark.testvm

FIVE_FIELDS     = { "message", "priority", "type", "target_user", "sender_id" }
ABSENT_ACCOUNT  = "uhw-card-2-absent-{}@example.invalid"


def start_on_a_copy( work, email, edits=None ):
    """
    Requires:
        - work is a folder of the test's own; email the test account's address

    Ensures:
        - returns the kernel's start state (`run_start_checks`, every refusal of the start passed) on a copy of lupin's settings
          whose owner file is a file of the test's own holding the address (row 216, ruling 1), port 8000 and the real key
    """
    work.mkdir( parents=True, exist_ok=True )
    root = build_test_account_root( work, email, edits )
    return run_start_checks( root[ "environment" ], os.path.expanduser( "~" ), reset_singleton=True )


def post_one_card( state, owner_address, level ):
    """
    Requires:
        - state is what the kernel's start returned on lupin's real settings; owner_address what `read_owner_address` returned
        - level is `manager_advice.ALERT` or `manager_advice.INFO` (the notice card)

    Ensures:
        - one advice through `advise_manager` for a persona with a manager, its card posted by a serving `CardPoster` with the real
          shared sender, bounded by `kernel lupin post timeout seconds` as the start read it
        - returns { "sent": [ ( query, status, reply ) ], "blocks": [ ( manager_id, block, wakes ) ], "records": [ ( kind, data ) ],
          "told": whether the manager's block was written }; nothing is raised
    """
    sent, blocks, records = [], [], []

    async def send_and_keep( address, headers, method, timeout_seconds ):
        status, reply = await lupin_sender.send_request_in_thread( address, headers, method, timeout_seconds )
        sent.append( ( dict( urllib.parse.parse_qsl( urllib.parse.urlsplit( address ).query ) ), status, reply ) )
        return status, reply

    async def go():
        write  = lambda kind, data: records.append( ( kind, data ) )
        poster = CardPoster( state.connection.url, owner_address, state.key, [], send=send_and_keep )
        assert poster.begin_serving( write, state.values[ POST_TIMEOUT ] )
        persona = types.SimpleNamespace( persona_id=f"c2{secrets.token_hex( 3 )}", manager_id=f"m2{secrets.token_hex( 3 )}" )
        told    = advise_manager( persona, level, "card2", f"Card-2 test card ({level}) from the kernel's test on port 8000. No answer is needed.",
                                  hhmmss=time.strftime( "%H:%M:%S" ), write_block=lambda *block: blocks.append( block ),
                                  post_card=poster.post_card, write_record=write )
        await poster.wait_for_posts()
        return told

    told = asyncio.run( go() )
    if any( status is None for _, status, _ in sent ): raise ServerConnectionLost( "a card's post had no answer from port 8000" )
    return { "sent": sent, "blocks": blocks, "records": records, "told": told }


def assert_five_fields_and_the_block( outcome, owner_address, level ):
    """Ensures: one post was sent, carrying the five fields and no other, addressed to owner_address; the manager's block was written once."""
    assert len( outcome[ "sent" ] ) == 1, outcome[ "sent" ]
    query = outcome[ "sent" ][ 0 ][ 0 ]
    assert set( query ) == FIVE_FIELDS, sorted( query )
    assert query[ "target_user" ] == owner_address and query[ "sender_id" ] == KERNEL_SENDER
    assert ( query[ "priority" ], query[ "type" ] ) == ( { ALERT: ( "high", "alert" ), INFO: ( "low", "info" ) }[ level ] )
    assert outcome[ "told" ] is True and len( outcome[ "blocks" ] ) == 1, outcome[ "blocks" ]
    assert outcome[ "blocks" ][ 0 ][ 2 ] is ( level == ALERT )                                  # the block wakes a manager only for an alert


def find_undelivered( outcome ):
    return [ data for kind, data in outcome[ "records" ] if kind == UNDELIVERED ]


@run_with_one_rerun
def test_card_2_cards_to_the_test_account_connected_not_connected_and_to_an_account_the_server_does_not_hold( tmp_path ):
    """
    The test VM column of Card-2 (stage 2 plan, "The stop, by name"):
        "connected: 200, `delivered` true, no `advice.undelivered`, for an alert and for a notice; nobody connected: 200, `delivered`
        false, one `advice.undelivered` holding `user_not_available`; an account the server does not hold: 404 and one
        `advice.undelivered`; the manager's block in every case"
    with the spec's own words (context exhaustion spec, line 4979): the card "carries the five fields and no other", and "nothing is
    raised in any case". The notice card is the advice level `info`, the one level beside `alert` (`manager_advice.CARD_LEVELS`).
    """
    email, password = read_test_account()                                  # "not run" when either variable is unset
    work            = tmp_path / secrets.token_hex( 3 )                    # a rerun starts on folders of its own
    state           = start_on_a_copy( work / "held", email )
    owner           = state.owner_address
    assert owner == read_owner_address( str( work / "held" / "kernel-owner-address" ) ) == email

    with SignedInClient( email, password ):                                # the human connected (open decision 6)
        for level in ( ALERT, INFO ):
            outcome = post_one_card( state, owner, level )
            assert_five_fields_and_the_block( outcome, owner, level )
            _, status, reply = outcome[ "sent" ][ 0 ]
            assert status == 200 and reply[ "delivered" ] is True, ( level, status, reply )
            assert reply[ "connection_count" ] == 1, ( level, reply )                # the test's own client is the one session Lupin counted
            assert find_undelivered( outcome ) == [], ( level, outcome[ "records" ] )

    outcome = post_one_card( state, owner, ALERT )                         # the client is closed: nobody connected
    assert_five_fields_and_the_block( outcome, owner, ALERT )
    _, status, reply = outcome[ "sent" ][ 0 ]
    assert status == 200 and reply[ "delivered" ] is False, ( status, reply )
    assert reply[ "connection_count" ] == 0, reply                                  # no other session holds the test account
    undelivered = find_undelivered( outcome )
    assert len( undelivered ) == 1 and undelivered[ 0 ][ "status" ] == "user_not_available", undelivered
    assert undelivered[ 0 ][ "channel" ] == "card" and undelivered[ 0 ][ "http_status" ] == 200

    absent_file = work / "absent-owner-address"
    absent_file.write_text( ABSENT_ACCOUNT.format( secrets.token_hex( 4 ) ) + "\n", encoding="utf-8" )
    absent_state = start_on_a_copy( work / "absent", email, { "kernel lupin owner file": str( absent_file ) } )
    absent       = absent_state.owner_address
    outcome      = post_one_card( absent_state, absent, ALERT )
    assert_five_fields_and_the_block( outcome, absent, ALERT )
    _, status, reply = outcome[ "sent" ][ 0 ]
    assert status == 404, ( status, reply )
    undelivered = find_undelivered( outcome )
    assert len( undelivered ) == 1 and undelivered[ 0 ][ "http_status" ] == 404, undelivered
