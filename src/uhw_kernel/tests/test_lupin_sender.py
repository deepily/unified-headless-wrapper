"""
lupin_sender.py alone (D7 of the plan of stage 2, phase 4, Section D): any HTTP answer gives ( status, reply ), a non-2xx read from
`HTTPError`; no answer (refused, too slow, reset mid-read) gives ( None, None ); none raises; a request held at its time limit does
not block another session's turn. Driven with stand-ins for the opener and with a loopback server of this file's own.
"""
import asyncio
import http.client
import http.server
import io
import json
import socket
import threading
import time
import urllib.error

import pytest

from uhw_kernel.socket_catch_up import build_acknowledgement_request
from uhw_kernel.lupin_sender import NO_ANSWER, send_request, send_request_in_thread

ADDRESS = "http://localhost:8000/api/notify?message=hi"
HEADERS = { "X-API-Key": "secret-key" }
QUEUED  = { "status": "queued", "delivered": True, "delivery_path": "queue", "notification_id": "0b5c1d0e" }


class Reply:
    """A response as `urllib` gives one: a status, a body and a context manager; read() may raise instead."""

    def __init__( self, status, body ):
        self.status, self.body = status, body

    def read( self ):
        if isinstance( self.body, BaseException ): raise self.body
        return self.body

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


def build_http_error( status, body ):
    """Ensures: an `HTTPError` as `urllib` raises one for a non-2xx answer, carrying the body."""
    return urllib.error.HTTPError( ADDRESS, status, "status", {}, io.BytesIO( body ) )


class LoopbackLupin:
    """A loopback HTTP server answering every GET and POST as its mode says. Use as a context manager."""

    def __init__( self, mode, status=200, answer=None, slow_seconds=2.0 ):
        """
        Requires:
            - mode is `answer` (the status and the answer as JSON), `slow` (waits slow_seconds, then answers) or `cut` (promises
              a body and closes the connection after a few bytes)
        """
        self.mode, self.status, self.answer, self.slow_seconds = mode, status, answer, slow_seconds
        self.requests = []
        fake          = self

        class Handler( http.server.BaseHTTPRequestHandler ):

            def respond( self ):
                length = int( self.headers.get( "Content-Length" ) or 0 )
                fake.requests.append( ( self.command, self.path, dict( self.headers ), self.rfile.read( length ) if length else b"" ) )
                if fake.mode == "slow": time.sleep( fake.slow_seconds )
                body = json.dumps( fake.answer ).encode()
                self.send_response( fake.status )
                self.send_header( "Content-Type", "application/json" )
                self.send_header( "Content-Length", str( len( body ) + ( 500 if fake.mode == "cut" else 0 ) ) )
                self.end_headers()
                self.wfile.write( body[ :5 ] if fake.mode == "cut" else body )
                self.wfile.flush()
                if fake.mode == "cut": self.connection.shutdown( socket.SHUT_RDWR )

            do_GET  = respond
            do_POST = respond

            def log_message( self, *arguments ):
                pass

        self.server = http.server.ThreadingHTTPServer( ( "127.0.0.1", 0 ), Handler )
        self.server.daemon_threads = True

    @property
    def url( self ):
        return f"http://127.0.0.1:{self.server.server_address[ 1 ]}"

    def __enter__( self ):
        threading.Thread( target=self.server.serve_forever, daemon=True ).start()
        return self

    def __exit__( self, *arguments ):
        self.server.shutdown()
        self.server.server_close()


def find_closed_port():
    """Ensures: a loopback port nothing listens on, so that a connection to it is refused."""
    with socket.socket() as probe:
        probe.bind( ( "127.0.0.1", 0 ) )
        return probe.getsockname()[ 1 ]


# The request

def test_a_post_is_sent_once_with_no_body_the_key_in_its_header_and_the_given_time_limit():
    opener = opener_giving( Reply( 200, json.dumps( QUEUED ).encode() ) )
    assert send_request( ADDRESS, HEADERS, "POST", 7, open_url=opener ) == ( 200, QUEUED )
    ( request, timeout ), = opener.seen
    assert ( request.get_method(), request.full_url, request.data ) == ( "POST", ADDRESS, None )
    assert request.get_header( "X-api-key" ) == "secret-key" and timeout == 7


def test_a_get_is_sent_once_with_no_body():
    opener = opener_giving( Reply( 200, b"[]" ) )
    assert send_request( ADDRESS, HEADERS, "GET", 3, open_url=opener ) == ( 200, [] )
    ( request, _ ), = opener.seen
    assert ( request.get_method(), request.data ) == ( "GET", None )


def test_a_method_that_is_neither_get_nor_post_or_headers_without_the_key_are_refused_before_sending():
    opener = opener_giving( Reply( 200, b"{}" ) )
    with pytest.raises( ValueError ): send_request( ADDRESS, HEADERS, "PUT", 3, open_url=opener )
    with pytest.raises( ValueError ): send_request( ADDRESS, {}, "POST", 3, open_url=opener )
    assert opener.seen == []


# Any HTTP answer gives ( status, reply )

def test_a_200_gives_its_status_and_its_reply():
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( Reply( 200, json.dumps( QUEUED ).encode() ) ) ) == ( 200, QUEUED )


def test_a_404_gives_its_status_and_its_reply_read_from_the_http_error():
    error = build_http_error( 404, b'{"detail": "user not found"}' )
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( error ) ) == ( 404, { "detail": "user not found" } )


def test_every_non_2xx_status_survives():
    for status in ( 400, 401, 403, 422, 429, 500, 503 ):
        assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( build_http_error( status, b"{}" ) ) ) == ( status, {} )


def test_an_answer_whose_body_is_not_json_keeps_its_status_and_gives_no_reply():
    for body in ( b"", b"not json", b"\xff\xfe", None ):
        assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( Reply( 200, body ) ) ) == ( 200, None )
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( build_http_error( 500, b"<html>" ) ) ) == ( 500, None )


class UnreadableBody( io.RawIOBase ):
    """A body whose read raises, as one cut or reset mid-read does."""

    def __init__( self, failure ):
        self.failure = failure

    def readable( self ): return True

    def read( self, *arguments ):
        raise self.failure

    readinto = read


@pytest.mark.parametrize( "failure", [ http.client.IncompleteRead( b"{" ), ConnectionResetError() ] )
def test_a_non_2xx_whose_body_cannot_be_read_keeps_its_status( failure ):
    error = urllib.error.HTTPError( ADDRESS, 502, "bad gateway", {}, UnreadableBody( failure ) )
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( error ) ) == ( 502, None )


# No answer gives ( None, None )

@pytest.mark.parametrize( "failure", [
    urllib.error.URLError( ConnectionRefusedError( 111, "refused" ) ),
    urllib.error.URLError( socket.timeout( "timed out" ) ),
    urllib.error.URLError( socket.gaierror( "no such host" ) ),
    socket.timeout( "timed out" ),
    TimeoutError(),
    ConnectionResetError(),
    http.client.RemoteDisconnected( "closed" ),
    http.client.BadStatusLine( "garbage" ),
] )
def test_no_answer_gives_none_none_and_raises_nothing( failure ):
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( failure ) ) == NO_ANSWER


@pytest.mark.parametrize( "failure", [ ConnectionResetError(), http.client.IncompleteRead( b"{" ), socket.timeout( "timed out" ) ] )
def test_a_connection_reset_or_cut_mid_read_gives_none_none( failure ):
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( Reply( 200, failure ) ) ) == NO_ANSWER


# On the wire, against a loopback server

def test_on_the_wire_a_200_and_a_404_each_give_status_and_reply():
    with LoopbackLupin( "answer", 200, QUEUED ) as lupin:
        assert send_request( lupin.url + "/api/notify?x=1", HEADERS, "POST", 3 ) == ( 200, QUEUED )
        ( method, path, headers, body ), = lupin.requests
        assert ( method, path, body, { name.lower(): value for name, value in headers.items() }[ "x-api-key" ] ) == ( "POST", "/api/notify?x=1", b"", "secret-key" )
    with LoopbackLupin( "answer", 404, { "detail": "no such user" } ) as lupin:
        assert send_request( lupin.url + "/api/notify", HEADERS, "POST", 3 ) == ( 404, { "detail": "no such user" } )


def test_on_the_wire_a_refused_connection_gives_none_none():
    assert send_request( f"http://127.0.0.1:{find_closed_port()}/api/notify", HEADERS, "POST", 3 ) == NO_ANSWER


def test_on_the_wire_no_answer_within_the_time_limit_gives_none_none():
    with LoopbackLupin( "slow", 200, QUEUED, slow_seconds=2.0 ) as lupin:
        started = time.monotonic()
        assert send_request( lupin.url + "/api/notify", HEADERS, "POST", 0.3 ) == NO_ANSWER
        assert time.monotonic() - started < 1.5


def test_on_the_wire_a_connection_cut_mid_read_gives_none_none():
    with LoopbackLupin( "cut", 200, QUEUED ) as lupin:
        assert send_request( lupin.url + "/api/notify", HEADERS, "POST", 3 ) == NO_ANSWER


# Off the event loop

def test_awaited_in_a_thread_it_gives_what_the_function_gives():
    with LoopbackLupin( "answer", 200, QUEUED ) as lupin:
        assert asyncio.run( send_request_in_thread( lupin.url + "/api/notify", HEADERS, "POST", 3 ) ) == ( 200, QUEUED )


def test_a_post_held_at_its_time_limit_does_not_block_another_sessions_turn():
    """While one post waits on a server that does not answer, another task on the same loop runs its turn to the end."""

    async def scenario( lupin ):
        post  = asyncio.create_task( send_request_in_thread( lupin.url + "/api/notify", HEADERS, "POST", 1.0 ) )
        ticks = []

        async def turn():
            for _ in range( 5 ):
                ticks.append( time.monotonic() )
                await asyncio.sleep( 0.02 )
            return "turn ended"

        ended = await turn()
        assert not post.done(), "the post is still held at its time limit while the other turn ends"
        return ended, await post, ticks

    with LoopbackLupin( "slow", 200, QUEUED, slow_seconds=3.0 ) as lupin:
        started              = time.monotonic()
        ended, answer, ticks = asyncio.run( asyncio.wait_for( scenario( lupin ), timeout=10 ) )
    assert ended == "turn ended" and answer == NO_ANSWER
    assert ticks[ -1 ] - started < 0.5


def test_the_acknowledgement_is_the_one_post_with_a_json_body_and_a_get_with_a_body_is_refused():
    address, headers, body = build_acknowledgement_request( "http://localhost:8000/", "n-0001", "secret-key" )
    opener = opener_giving( Reply( 200, json.dumps( { "acknowledged": True } ).encode() ) )
    assert send_request( address, headers, "POST", 5, open_url=opener, body=body ) == ( 200, { "acknowledged": True } )
    ( request, _ ), = opener.seen
    assert json.loads( request.data ) == { "notification_id": "n-0001" } and request.get_header( "Content-type" ) == "application/json"
    with pytest.raises( ValueError ): send_request( address, headers, "GET", 5, open_url=opener, body=body )
    assert len( opener.seen ) == 1
