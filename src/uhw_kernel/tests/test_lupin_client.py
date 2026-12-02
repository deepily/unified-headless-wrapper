"""
lupin_client.py alone (the Phase 1 spec's amendment of 2026-12-01, row 188): the one request, its header, Lupin's real answer
shape, and the three ways it fails with their sentences letter for letter. `Lupin-request-1` (the start's exit codes) is in
tests/test_start.py; here the client is driven with stand-ins for the opener and with the fake Lupin.
"""
import http.client
import io
import json
import socket
import urllib.error

import pytest

from uhw_kernel.lupin_client import ( APPROVAL_SETTINGS_PATH, EXIT_START_FAILED, LupinRefused, LupinUnreachable,
                                      build_status_sentence, read_approver_accounts )
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin

URL      = "http://localhost:8000"
KEY_FILE = "~/.lupin/notification-api.key"
REAL     = { "approver_accounts": { "value": { "a@b.c": "chief" }, "source": "file" }, "approvers": { "value": [ "chief" ], "source": "file" } }


class Reply:
    """A response as `urllib` gives one: a status, a body and a context manager."""

    def __init__( self, status, body ):
        self.status, self.body = status, body

    def read( self ): return self.body
    def __enter__( self ): return self
    def __exit__( self, *arguments ): return False


def opener_giving( outcome ):
    """Ensures: returns an opener that records its request and timeout, then answers or raises the outcome."""
    seen = []

    def open_url( request, timeout ):
        seen.append( ( request, timeout ) )
        if isinstance( outcome, BaseException ): raise outcome
        return outcome

    open_url.seen = seen
    return open_url


def ask( outcome, timeout_seconds=3 ):
    """Ensures: runs the client against the outcome with the key `secret-key` and the key file as written."""
    return read_approver_accounts( URL, "secret-key", KEY_FILE, timeout_seconds, open_url=opener_giving( outcome ) )


def test_the_request_is_one_get_with_the_key_in_its_header_and_the_settings_time_limit():
    opener = opener_giving( Reply( 200, json.dumps( REAL ).encode() ) )
    assert read_approver_accounts( URL + "/", "secret-key", KEY_FILE, 7, open_url=opener ) == { "a@b.c": "chief" }
    ( request, timeout ), = opener.seen
    assert ( request.get_method(), request.full_url, request.data ) == ( "GET", URL + APPROVAL_SETTINGS_PATH, None )
    assert request.get_header( "X-api-key" ) == "secret-key" and timeout == 7


def test_the_map_is_the_value_under_approver_accounts_and_nothing_else_is_taken_for_it():
    assert ask( Reply( 200, json.dumps( REAL ).encode() ) ) == { "a@b.c": "chief" }
    for body in ( { "approver_accounts": { "a@b.c": "chief" } },                           # the flat shape the first version read
                  { "approver_accounts": { "source": "file" } },                           # no `value`
                  { "approver_accounts": { "value": [ "a@b.c" ], "source": "file" } },     # `value` is not an object
                  { "approver_accounts": { "value": "x" } }, { "approver_accounts": None }, { "approvers": [] }, [ ], None ):
        with pytest.raises( LupinRefused ):
            ask( Reply( 200, json.dumps( body ).encode() ) )


@pytest.mark.parametrize( "outcome, sentence", [
    ( urllib.error.URLError( ConnectionRefusedError() ),     "Lupin at http://localhost:8000 is unreachable: ConnectionRefusedError" ),
    ( urllib.error.URLError( OSError( "no route" ) ),         "Lupin at http://localhost:8000 is unreachable: OSError" ),
    ( ConnectionResetError(),                                 "Lupin at http://localhost:8000 is unreachable: ConnectionResetError" ),
    ( http.client.IncompleteRead( b"{\"app", 95 ),            "Lupin at http://localhost:8000 is unreachable: IncompleteRead" ),
    ( http.client.BadStatusLine( "NOT HTTP" ),                "Lupin at http://localhost:8000 is unreachable: BadStatusLine" ),
    ( http.client.RemoteDisconnected( "closed" ),             "Lupin at http://localhost:8000 is unreachable: RemoteDisconnected" ),
    ( http.client.InvalidURL( "x" ),                          "Lupin at http://localhost:8000 is unreachable: InvalidURL" ),
] )
def test_a_connection_that_cannot_be_made_or_an_answer_that_is_broken_is_unreachable_with_the_errors_name( outcome, sentence ):
    with pytest.raises( LupinUnreachable ) as caught:
        ask( outcome )
    assert str( caught.value ) == sentence and "secret-key" not in str( caught.value )


@pytest.mark.parametrize( "outcome", [ urllib.error.URLError( socket.timeout() ), socket.timeout(), TimeoutError() ] )
def test_no_answer_within_the_wait_is_unreachable_and_says_how_long( outcome ):
    with pytest.raises( LupinUnreachable ) as caught:
        ask( outcome, timeout_seconds=3 )
    assert str( caught.value ) == "Lupin at http://localhost:8000 did not answer within 3 seconds"


@pytest.mark.parametrize( "status, sentence", [
    ( 401, "Lupin at http://localhost:8000 answered 401 to GET /api/tasks/approval-settings: the key in ~/.lupin/notification-api.key is not admitted" ),
    ( 403, "Lupin at http://localhost:8000 answered 403 to GET /api/tasks/approval-settings: the key in ~/.lupin/notification-api.key is not admitted" ),
    ( 404, "Lupin at http://localhost:8000 answered 404 to GET /api/tasks/approval-settings" ),
    ( 500, "Lupin at http://localhost:8000 answered 500 to GET /api/tasks/approval-settings" ),
    ( 503, "Lupin at http://localhost:8000 answered 503 to GET /api/tasks/approval-settings" ),
] )
def test_any_answer_but_200_is_a_refusal_and_only_401_and_403_say_the_key_is_not_admitted( status, sentence ):
    with pytest.raises( LupinRefused ) as caught:
        ask( urllib.error.HTTPError( URL, status, "no", {}, io.BytesIO( b"" ) ) )
    assert str( caught.value ) == sentence == build_status_sentence( URL, status, KEY_FILE )
    with pytest.raises( LupinRefused ) as quiet:
        ask( Reply( status, b"" ) )                                                         # the same when the opener hands back the status
    assert str( quiet.value ) == sentence


def test_a_200_that_holds_no_usable_map_is_a_refusal_in_its_own_words():
    with pytest.raises( LupinRefused, match="answered 200 but its reply holds no approver_accounts value" ): ask( Reply( 200, b"not json" ) )
    with pytest.raises( LupinRefused, match="answered 200 but its approver_accounts value is not an object" ): ask( Reply( 200, b'{"approver_accounts": {"value": []}}' ) )
    assert ( LupinRefused, LupinUnreachable ) and EXIT_START_FAILED == 1


def test_the_client_is_not_retried_and_asks_once():
    opener = opener_giving( urllib.error.URLError( ConnectionRefusedError() ) )
    with pytest.raises( LupinUnreachable ): read_approver_accounts( URL, "key", KEY_FILE, 3, open_url=opener )
    assert len( opener.seen ) == 1


def test_the_client_against_the_fake_over_the_loopback_address_in_lupins_real_shape():
    with FakeLupin() as lupin:
        assert read_approver_accounts( lupin.url, "k" * 72, KEY_FILE, 3 ) == { "owner@example.org": "chief_of_staff" }
    with FakeLupin( "unauthorized" ) as lupin, pytest.raises( LupinRefused, match="answered 401 .*is not admitted$" ):
        read_approver_accounts( lupin.url, "k" * 72, KEY_FILE, 3 )
    with FakeLupin( "flat" ) as lupin, pytest.raises( LupinRefused ):
        read_approver_accounts( lupin.url, "k" * 72, KEY_FILE, 3 )


@pytest.mark.parametrize( "mode", [ "cut", "garbage" ] )
def test_a_connection_that_is_cut_or_not_http_is_unreachable_not_an_escaped_exception( mode ):
    with FakeLupin( mode ) as lupin, pytest.raises( LupinUnreachable, match="is unreachable: " ):
        read_approver_accounts( lupin.url, "k" * 72, KEY_FILE, 3 )
