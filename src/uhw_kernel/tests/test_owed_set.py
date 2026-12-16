"""
The reader of the owed set: its eight reference tests, and one on the fake Lupin.
"""
import asyncio
import io
import json
import socket
import types
import urllib.error
import urllib.parse

import pytest

from uhw_kernel import turn_end
from uhw_kernel.lupin_client import LupinRefused, LupinUnreachable
from uhw_kernel.owed_set import build_owed_address, read_owed_rows, read_owed_set, read_owed_set_or_none
from uhw_kernel.persona_host import PersonaHost
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin

URL  = "http://localhost:7999"
OWED = { "tasks": [ { "id": "a1b2c3d4", "title": "Fix the watch", "status": "in_progress", "priority": 2 }, { "id": "e5f6a7b8", "title": "Read the log", "status": "queued" } ], "count": 2 }


class FakeResponse:
    """
    One canned HTTP response.

    Ensures:
        - answers `read()` with the body and works as a context manager
    """

    def __init__( self, status, body ):
        """Ensures: holds the status and body."""
        self.status, self.body = status, body

    def read( self ):
        """Ensures: returns the body."""
        return self.body

    def __enter__( self ):
        """Ensures: returns self."""
        return self

    def __exit__( self, *unused ):
        """Ensures: lets exceptions through."""
        return False


def answer_with( status, document, seen=None ):
    """Ensures: a stand-in for `urlopen` that records the request and answers once."""
    def open_url( request, timeout ):
        """Ensures: the canned response."""
        if seen is not None: seen.append( ( request, timeout ) )
        return FakeResponse( status, document if isinstance( document, bytes ) else json.dumps( document ).encode() )
    return open_url


def fail_with( error ):
    """Ensures: a stand-in for `urlopen` that raises the error."""
    def open_url( request, timeout ):
        """Raises: the error."""
        raise error
    return open_url


def test_the_address_asks_for_one_personas_owed_rows():
    """
    Verify the path and query of the one GET.

    Ensures:
        - the address names the task route, the one owner and the four parameters

    Raises:
        - AssertionError when it does not
    """
    parts = urllib.parse.urlsplit( build_owed_address( URL + "/", "maria" ) )
    assert ( parts.netloc, parts.path ) == ( "localhost:7999", "/api/tasks" )
    assert urllib.parse.parse_qs( parts.query ) == { "owner_persona": [ "maria" ], "owed_only": [ "true" ], "terse": [ "true" ], "limit": [ "500" ] }


def test_a_blank_key_is_refused_before_anything_is_sent():
    """
    Verify a blank owner sends nothing: Lupin would answer with every persona's rows.

    Ensures:
        - a blank owner raises, gives None to the policy and sends no request

    Raises:
        - AssertionError when it does not
    """
    for key in ( "", "   ", None ):
        with pytest.raises( ValueError ):
            build_owed_address( URL, key )
    seen = []
    assert read_owed_set_or_none( URL, "k", "", 5, answer_with( 200, OWED, seen ) ) is None and seen == []


def test_one_get_with_the_kernels_key_and_no_body():
    """
    Verify the request's method, key, body and timeout, and the rows kept.

    Ensures:
        - exactly one GET carries the key, and each row keeps `id`, `status` and `title`

    Raises:
        - AssertionError when it does not
    """
    seen = []
    rows, has_more = read_owed_set( URL, "the-key", "maria", 5, answer_with( 200, OWED, seen ) )
    request, timeout = seen[ 0 ]
    assert len( seen ) == 1 and ( request.get_method(), request.data, request.get_header( "X-api-key" ), timeout ) == ( "GET", None, "the-key", 5 )
    assert rows == [ { "id": "a1b2c3d4", "status": "in_progress", "title": "Fix the watch" }, { "id": "e5f6a7b8", "status": "queued", "title": "Read the log" } ]
    assert not has_more


def test_a_persona_that_owes_nothing_is_an_empty_list_not_unknown():
    """
    Verify an empty task list stays an empty list.

    Ensures:
        - an empty answer is an empty list, never None

    Raises:
        - AssertionError when it does not
    """
    assert read_owed_set_or_none( URL, "k", "maria", 5, answer_with( 200, { "tasks": [], "count": 0 } ) ) == []


def test_a_set_cut_short_is_returned_and_marked():
    """
    Verify `has_more` is passed back.

    Ensures:
        - the rows are returned with `has_more` True

    Raises:
        - AssertionError when it does not
    """
    rows, has_more = read_owed_rows( json.dumps( { "tasks": OWED[ "tasks" ], "has_more": True } ).encode() )
    assert ( len( rows ), has_more ) == ( 2, True )


def test_an_outage_is_unknown():
    """
    Verify timeouts and refused connections give None.

    Ensures:
        - each failure of the connection is `LupinUnreachable`, and None to the policy

    Raises:
        - AssertionError when it does not
    """
    for error in ( socket.timeout(), TimeoutError(), urllib.error.URLError( "refused" ), ConnectionRefusedError() ):
        with pytest.raises( LupinUnreachable ):
            read_owed_set( URL, "k", "maria", 5, fail_with( error ) )
        assert read_owed_set_or_none( URL, "k", "maria", 5, fail_with( error ) ) is None


def test_a_refusal_is_unknown():
    """
    Verify every status but 200 gives None.

    Ensures:
        - each status but 200 is `LupinRefused`, and None to the policy

    Raises:
        - AssertionError when it does not
    """
    for status in ( 401, 403, 422, 500 ):
        error = urllib.error.HTTPError( URL, status, "no", None, io.BytesIO( b"" ) )
        with pytest.raises( LupinRefused ):
            read_owed_set( URL, "k", "maria", 5, fail_with( error ) )
        assert read_owed_set_or_none( URL, "k", "maria", 5, fail_with( error ) ) is None
    with pytest.raises( LupinRefused ):
        read_owed_set( URL, "k", "maria", 5, answer_with( 204, b"" ) )


def test_a_body_that_is_not_the_owed_set_is_a_refusal():
    """
    Verify a malformed body gives None.

    Ensures:
        - each malformed body is `LupinRefused`, and None to the policy

    Raises:
        - AssertionError when it does not
    """
    for body in ( b"<html>", b"[]", b'{"count": 0}', b'{"tasks": {}}', b'{"tasks": [{"title": "no id"}]}', b'{"tasks": ["x"]}' ):
        with pytest.raises( LupinRefused ):
            read_owed_rows( body )
        assert read_owed_set_or_none( URL, "k", "maria", 5, answer_with( 200, body ) ) is None


def test_s1_the_hosts_reader_reads_the_route_on_the_fake_lupin_and_an_outage_is_unknown_to_the_policy():
    """
    Verify TurnEnd-5: the reader sends the kernel's key, and an outage is `unknown`.

    Ensures:
        - the fake's task route answers the persona's rows; the request names the owner and carries the key
        - a refusing fake gives None, and the verdict built from it is `unknown`: no poke

    Raises:
        - AssertionError when the reader or the verdict differs
    """
    with FakeLupin() as lupin:
        lupin.owed_tasks = OWED[ "tasks" ]
        host = types.SimpleNamespace( state=types.SimpleNamespace( connection=types.SimpleNamespace( url=lupin.url ), key="the-key" ), sender_timeout_seconds=5 )
        rows = asyncio.run( PersonaHost.read_owed_rows_from_lupin( host, "maria" ) )
        assert [ row[ "id" ] for row in rows ] == [ "a1b2c3d4", "e5f6a7b8" ]
        method, path, headers = lupin.requests[ -1 ]
        assert method == "GET" and "owner_persona=maria" in path and headers[ "X-Api-Key" ] == "the-key"
        lupin.mode = "error"
        rows = asyncio.run( PersonaHost.read_owed_rows_from_lupin( host, "maria" ) )
    verdict = turn_end.evaluate_owed( rows, [], [], None, 1000.0, 600 )
    state   = turn_end.TurnEndState( 0, verdict, None, 0, 1000.0, True, 1 )
    assert rows is None and turn_end.decide_turn_end( state ).outcome == turn_end.UNKNOWN
