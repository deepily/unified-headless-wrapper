"""
Test VM suite for posting advice cards through CardPoster to port 8000.

Cards built by `manager_advice.advise_manager` are posted with `CardPoster` using the real
shared sender, key, and URL from Lupin settings. The owner address comes from a test-owned
file holding the test account, leaving the host owner file untouched. A signed-in test
client represents the connected human. Missing test account variables skip the test rather
than passing it. Refused or reset connections to port 8000 are retried once. No GPU is
used and nothing is written under Lupin's checkout.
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
    Run kernel start checks on an isolated copy of lupin's settings.

    Requires:
        - work is a directory owned by the test.
        - email is the test account's address.

    Ensures:
        - Returns the kernel start state from run_start_checks with the singleton reset.
        - Uses a copy of lupin's settings with a test owner file holding email, port 8000, and the real key.

    Raises:
        - nothing
    """
    work.mkdir( parents=True, exist_ok=True )
    root = build_test_account_root( work, email, edits )
    return run_start_checks( root[ "environment" ], os.path.expanduser( "~" ), reset_singleton=True )


def post_one_card( state, owner_address, level ):
    """
    Post one advice card through CardPoster and return the recorded results.

    Requires:
        - `state` is the start result from real lupin settings.
        - `owner_address` is the value returned by `read_owner_address`.
        - `level` is `manager_advice.ALERT` or `manager_advice.INFO`.

    Ensures:
        - Runs `advise_manager` for a synthetic persona with a manager.
        - Posts the card through a serving `CardPoster` using the shared sender.
        - Bounds the post by `POST_TIMEOUT` from `state.values`.
        - Returns a dict with `sent` as `(query, status, reply)` tuples and `blocks` as `(manager_id, block, wakes)` tuples.
        - Includes `records` as `(kind, data)` tuples and `told` as whether the manager's block was written.

    Raises:
        - `ServerConnectionLost` when any card post receives no reply.
    """
    sent, blocks, records = [], [], []

    async def send_and_keep( address, headers, method, timeout_seconds ):
        """
        Send a request via lupin_sender and record the parsed query and response.

        Ensures:
            - Appends a tuple of the parsed URL query dict, status, and reply to `sent`.
            - Returns the `(status, reply)` tuple from `lupin_sender.send_request_in_thread`.

        Raises:
            - Any exception propagated from `lupin_sender.send_request_in_thread`.
        """
        status, reply = await lupin_sender.send_request_in_thread( address, headers, method, timeout_seconds )
        sent.append( ( dict( urllib.parse.parse_qsl( urllib.parse.urlsplit( address ).query ) ), status, reply ) )
        return status, reply

    async def go():
        """
        Post a test card through CardPoster and return the advise_manager result.

        Starts a CardPoster using the enclosing test state, generates a random persona,
        calls advise_manager, and waits for pending posts to complete.

        Ensures:
            - Appends emitted records to the enclosing records list.
            - Appends emitted blocks to the enclosing blocks list.
            - Returns the value produced by advise_manager.

        Raises:
            - AssertionError when poster.begin_serving returns a falsy value.
        """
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
    """
    Assert that one post with the five fields and one manager block were recorded.

    Ensures:
        - One post was sent to owner_address with the five fields and no other.
        - The manager's block was written once and wakes a manager only for an alert.

    Raises:
        - AssertionError when any post or block check fails.
    """
    assert len( outcome[ "sent" ] ) == 1, outcome[ "sent" ]
    query = outcome[ "sent" ][ 0 ][ 0 ]
    assert set( query ) == FIVE_FIELDS, sorted( query )
    assert query[ "target_user" ] == owner_address and query[ "sender_id" ] == KERNEL_SENDER
    assert ( query[ "priority" ], query[ "type" ] ) == ( { ALERT: ( "high", "alert" ), INFO: ( "low", "info" ) }[ level ] )
    assert outcome[ "told" ] is True and len( outcome[ "blocks" ] ) == 1, outcome[ "blocks" ]
    assert outcome[ "blocks" ][ 0 ][ 2 ] is ( level == ALERT )                                  # the block wakes a manager only for an alert


def find_undelivered( outcome ):
    """
    Return payloads of all undelivered records from a test outcome.

    Requires:
        - outcome contains a "records" key mapping to (kind, data) pairs.

    Ensures:
        - Returns a list of data items for records marked undelivered, preserving order.

    Raises:
        - KeyError when outcome has no "records" key.
    """
    return [ data for kind, data in outcome[ "records" ] if kind == UNDELIVERED ]


@run_with_one_rerun
def test_card_2_cards_to_the_test_account_connected_not_connected_and_to_an_account_the_server_does_not_hold( tmp_path ):
    """
    Verify card delivery across connected, disconnected, and absent test VM accounts.

    Posts alert and info cards while connected, then alert cards when disconnected and for an absent account.
    Every card carries the five required fields and produces the manager block without raising.

    Requires:
        - tmp_path is a writable temporary directory.
        - Test account credentials are set in the environment.

    Ensures:
        - Connected alert and info cards return HTTP 200 with delivered true and no undelivered record.
        - Disconnected alert cards return HTTP 200 with delivered false and one user_not_available undelivered record.
        - Absent account alert cards return HTTP 404 with one undelivered record.

    Raises:
        - nothing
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
