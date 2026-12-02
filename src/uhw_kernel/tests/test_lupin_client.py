"""
lupin_client.py alone: the one request, its header and its sentences. `Lupin-request-1` (the start's exit codes) is in
tests/test_start.py; here the client is driven with stand-ins for the opener and with the fake Lupin.
"""
import io
import json
import socket
import urllib.error

import pytest

from uhw_kernel.lupin_client import APPROVAL_SETTINGS_PATH, REQUEST_TIMEOUT_SECONDS, LupinRefused, read_approver_accounts
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin

URL = "http://localhost:8000"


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


def test_the_request_is_one_get_with_the_key_in_its_header_and_a_time_limit():
    opener = opener_giving( Reply( 200, json.dumps( { "approver_accounts": { "a@b.c": "chief" } } ).encode() ) )
    assert read_approver_accounts( URL + "/", "secret-key", open_url=opener ) == { "a@b.c": "chief" }
    ( request, timeout ), = opener.seen
    assert ( request.get_method(), request.full_url, request.data ) == ( "GET", URL + APPROVAL_SETTINGS_PATH, None )
    assert request.get_header( "X-api-key" ) == "secret-key" and timeout == REQUEST_TIMEOUT_SECONDS == 10


@pytest.mark.parametrize( "outcome, sentence", [
    ( urllib.error.HTTPError( URL, 401, "no", {}, io.BytesIO( b"" ) ),          "Lupin at http://localhost:8000 answered 401 to GET /api/tasks/approval-settings" ),
    ( urllib.error.HTTPError( URL, 503, "no", {}, io.BytesIO( b"" ) ),          "Lupin at http://localhost:8000 answered 503 to GET /api/tasks/approval-settings" ),
    ( urllib.error.URLError( ConnectionRefusedError() ),                         "Lupin at http://localhost:8000 is unreachable: ConnectionRefusedError" ),
    ( urllib.error.URLError( socket.timeout() ),                                 "Lupin at http://localhost:8000 did not answer within 3 seconds" ),
    ( socket.timeout(),                                                          "Lupin at http://localhost:8000 did not answer within 3 seconds" ),
    ( ConnectionResetError(),                                                    "Lupin at http://localhost:8000 is unreachable: ConnectionResetError" ),
    ( Reply( 204, b"" ),                                                         "Lupin at http://localhost:8000 answered 204 to GET /api/tasks/approval-settings" ),
    ( Reply( 200, b"not json" ),                                                 "Lupin at http://localhost:8000 answered 200 but its reply holds no approver_accounts" ),
    ( Reply( 200, b"{}" ),                                                       "Lupin at http://localhost:8000 answered 200 but its reply holds no approver_accounts" ),
    ( Reply( 200, b'{"approver_accounts": []}' ),                                "Lupin at http://localhost:8000 answered 200 but its approver_accounts is not an object" ),
] )
def test_every_way_lupin_cannot_be_used_is_a_refusal_with_its_own_sentence( outcome, sentence ):
    with pytest.raises( LupinRefused ) as caught:
        read_approver_accounts( URL, "secret-key", timeout_seconds=3, open_url=opener_giving( outcome ) )
    assert str( caught.value ) == sentence and "secret-key" not in str( caught.value )


def test_the_client_is_not_retried_and_asks_once():
    opener = opener_giving( urllib.error.URLError( ConnectionRefusedError() ) )
    with pytest.raises( LupinRefused ): read_approver_accounts( URL, "key", open_url=opener )
    assert len( opener.seen ) == 1


def test_the_client_against_the_fake_over_the_loopback_address():
    with FakeLupin() as lupin:
        assert read_approver_accounts( lupin.url, "k" * 72 ) == { "owner@example.org": "chief_of_staff" }
    with FakeLupin( "unauthorized" ) as lupin, pytest.raises( LupinRefused, match="answered 401" ):
        read_approver_accounts( lupin.url, "k" * 72 )
