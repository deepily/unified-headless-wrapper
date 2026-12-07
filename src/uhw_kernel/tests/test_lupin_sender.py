"""
Tests for `lupin_sender.py` covering HTTP responses, failures, and timeouts.

Any HTTP response returns a `(status, reply)` tuple, reading non-2xx bodies from `HTTPError`. Missing responses from refusals, timeouts, or mid-read resets return `(None, None)` without raising. A timed-out request does not block another session's turn. Tests use opener stand-ins and a local loopback server.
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
    """
    Stub `urllib` response with a status, a body, and context-manager support.

    Calling `read()` returns the body, or raises it if it is a `BaseException`.
    """

    def __init__( self, status, body ):
        """
        Store the status and body on the instance.

        Ensures:
            - self.status is set to status.
            - self.body is set to body.

        Raises:
            - nothing
        """
        self.status, self.body = status, body

    def read( self ):
        """
        Return the stored body or raise it if it is an exception.

        Ensures:
            - returns `self.body` when it is not a `BaseException` instance

        Raises:
            - BaseException when `self.body` is a `BaseException` instance
        """
        if isinstance( self.body, BaseException ): raise self.body
        return self.body

    def __enter__( self ):
        """
        Enter the context manager and return this instance.

        Ensures:
            - Returns self.

        Raises:
            - nothing
        """
        return self
    def __exit__( self, *arguments ):
        """
        Exit the context manager without suppressing exceptions.

        Ensures:
            - Returns `False` so any exception raised in the `with` block propagates.

        Raises:
            - nothing
        """
        return False


def opener_giving( outcome ):
    """
    Return an opener that records each call and returns or raises outcome.

    Ensures:
        - returned callable appends (request, timeout) to its seen attribute on each call
        - returned callable raises outcome if it is a BaseException, otherwise returns it

    Raises:
        - nothing
    """
    seen = []

    def open_url( request, timeout ):
        """
        Record the call arguments and return or raise the configured outcome.

        Ensures:
            - Appends `(request, timeout)` to `seen`.
            - Returns `outcome` when `outcome` is not a `BaseException`.

        Raises:
            - BaseException when `outcome` is an instance of `BaseException`.
        """
        seen.append( ( request, timeout ) )
        if isinstance( outcome, BaseException ): raise outcome
        return outcome

    open_url.seen = seen
    return open_url


def build_http_error( status, body ):
    """Ensures: an `HTTPError` as `urllib` raises one for a non-2xx answer, carrying the body."""
    return urllib.error.HTTPError( ADDRESS, status, "status", {}, io.BytesIO( body ) )


class LoopbackLupin:
    """
    A loopback HTTP server answering every GET and POST according to its mode.

    Use as a context manager.
    """

    def __init__( self, mode, status=200, answer=None, slow_seconds=2.0 ):
        """
        Create a local HTTP test server bound to an ephemeral loopback port.

        In `answer` mode the server returns `status` and `answer` as JSON. In `slow` mode it waits `slow_seconds` first. In `cut` mode it closes the connection after five bytes.

        Requires:
            - mode is `answer`, `slow`, or `cut`

        Ensures:
            - self.server is bound to 127.0.0.1 with daemon threads enabled
            - self.requests is an empty list ready to record incoming requests

        Raises:
            - nothing
        """
        self.mode, self.status, self.answer, self.slow_seconds = mode, status, answer, slow_seconds
        self.requests = []
        fake          = self

        class Handler( http.server.BaseHTTPRequestHandler ):

            """
            Record incoming HTTP requests and return scripted JSON responses for the fake server.

            Handles GET and POST requests while suppressing default request logging. Delays responses in slow mode, or truncates the body and shuts down the socket in cut mode.
            """
            def respond( self ):
                """
                Record the incoming HTTP request and write the configured fake JSON response.

                In slow mode, sleeps for fake.slow_seconds before writing. In cut mode, advertises a larger Content-Length, writes five bytes, and shuts down the connection.

                Requires:
                    - fake is bound in the enclosing scope with requests, mode, slow_seconds, answer, and status.

                Ensures:
                    - Appends (command, path, headers, body) to fake.requests.
                    - Writes the JSON response status, headers, and body to self.wfile.

                Raises:
                    - nothing
                """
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
                """
                Ignore log messages and do nothing.

                Ensures:
                    - No output is produced and no state is changed.

                Raises:
                    - nothing
                """
                pass

        self.server = http.server.ThreadingHTTPServer( ( "127.0.0.1", 0 ), Handler )
        self.server.daemon_threads = True

    @property
    def url( self ):
        """
        Return the base HTTP URL for the local test server.

        Requires:
            - `self.server` is bound and exposes `server_address` with a port at index 1.

        Ensures:
            - Returns `"http://127.0.0.1:<port>"` using the server's bound port.

        Raises:
            - nothing
        """
        return f"http://127.0.0.1:{self.server.server_address[ 1 ]}"

    def __enter__( self ):
        """
        Start the server in a background daemon thread and enter the context.

        Requires:
            - `self.server` is initialized and exposes `serve_forever`.

        Ensures:
            - `self.server.serve_forever` runs in a daemon thread.
            - Returns `self`.

        Raises:
            - nothing
        """
        threading.Thread( target=self.server.serve_forever, daemon=True ).start()
        return self

    def __exit__( self, *arguments ):
        """
        Stop and close the server when exiting the context manager.

        Ensures:
            - self.server.shutdown() and self.server.server_close() have been called.
            - Returns None so any exception raised inside the with-block propagates.

        Raises:
            - nothing
        """
        self.server.shutdown()
        self.server.server_close()


def find_closed_port():
    """Ensures: a loopback port nothing listens on, so that a connection to it is refused."""
    with socket.socket() as probe:
        probe.bind( ( "127.0.0.1", 0 ) )
        return probe.getsockname()[ 1 ]


# The request

def test_a_post_is_sent_once_with_no_body_the_key_in_its_header_and_the_given_time_limit():
    """
    Verify send_request sends a single POST request with headers, no body, and the timeout.

    Ensures:
        - send_request returns status code 200 and the decoded JSON reply.
        - The opener receives one POST request to the target address with no body.
        - The request includes the X-api-key header and uses timeout 7.

    Raises:
        - AssertionError when any check on the reply or captured request fails.
    """
    opener = opener_giving( Reply( 200, json.dumps( QUEUED ).encode() ) )
    assert send_request( ADDRESS, HEADERS, "POST", 7, open_url=opener ) == ( 200, QUEUED )
    ( request, timeout ), = opener.seen
    assert ( request.get_method(), request.full_url, request.data ) == ( "POST", ADDRESS, None )
    assert request.get_header( "X-api-key" ) == "secret-key" and timeout == 7


def test_a_get_is_sent_once_with_no_body():
    """
    Verify that send_request sends one GET request with no body.

    Ensures:
        - send_request returns the 200 status and decoded empty list.
        - The opener records one GET request with data set to None.

    Raises:
        - AssertionError when the returned value or recorded request does not match.
    """
    opener = opener_giving( Reply( 200, b"[]" ) )
    assert send_request( ADDRESS, HEADERS, "GET", 3, open_url=opener ) == ( 200, [] )
    ( request, _ ), = opener.seen
    assert ( request.get_method(), request.data ) == ( "GET", None )


def test_a_method_that_is_neither_get_nor_post_or_headers_without_the_key_are_refused_before_sending():
    """
    Verify send_request rejects invalid HTTP methods and missing headers before sending.

    Ensures:
        - `send_request` raises `ValueError` for a `PUT` method.
        - `send_request` raises `ValueError` when headers are empty.
        - The URL opener receives no requests during either call.

    Raises:
        - nothing
    """
    opener = opener_giving( Reply( 200, b"{}" ) )
    with pytest.raises( ValueError ): send_request( ADDRESS, HEADERS, "PUT", 3, open_url=opener )
    with pytest.raises( ValueError ): send_request( ADDRESS, {}, "POST", 3, open_url=opener )
    assert opener.seen == []


# Any HTTP answer gives ( status, reply )

def test_a_200_gives_its_status_and_its_reply():
    """
    Verify that a 200 response returns the status code and decoded JSON body.

    Ensures:
        - send_request returns the 200 status and parsed JSON payload from the stubbed opener.

    Raises:
        - AssertionError when the returned status or payload does not match.
    """
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( Reply( 200, json.dumps( QUEUED ).encode() ) ) ) == ( 200, QUEUED )


def test_a_404_gives_its_status_and_its_reply_read_from_the_http_error():
    """
    Verify send_request returns status 404 and the parsed JSON body from an HTTP error.

    Ensures:
        - send_request returns the 404 status and parsed JSON reply from the raised HTTP error.

    Raises:
        - AssertionError when send_request does not return the expected status and parsed reply.
    """
    error = build_http_error( 404, b'{"detail": "user not found"}' )
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( error ) ) == ( 404, { "detail": "user not found" } )


def test_every_non_2xx_status_survives():
    """
    Verify that send_request returns each non-2xx HTTP status and parsed body.

    Ensures:
        - Asserts send_request returns (status, {}) for statuses 400, 401, 403, 422, 429, 500, and 503.

    Raises:
        - AssertionError when send_request does not return the expected status and empty dict.
    """
    for status in ( 400, 401, 403, 422, 429, 500, 503 ):
        assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( build_http_error( status, b"{}" ) ) ) == ( status, {} )


def test_an_answer_whose_body_is_not_json_keeps_its_status_and_gives_no_reply():
    """
    Verify send_request returns status and None when the response body is not valid JSON.

    Tests empty, plain-text, invalid-UTF-8, and missing 200 bodies, plus an HTML 500 HTTP error.

    Ensures:
        - Each non-JSON 200 response returns (200, None).
        - The HTML 500 HTTP error returns (500, None).

    Raises:
        - AssertionError when any returned status or reply differs from the expected tuple.
    """
    for body in ( b"", b"not json", b"\xff\xfe", None ):
        assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( Reply( 200, body ) ) ) == ( 200, None )
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( build_http_error( 500, b"<html>" ) ) ) == ( 500, None )


class UnreadableBody( io.RawIOBase ):
    """A body whose read raises, as one cut or reset mid-read does."""

    def __init__( self, failure ):
        """
        Store the configured failure value on the instance.

        Ensures:
            - self.failure is set to the supplied failure value.

        Raises:
            - nothing
        """
        self.failure = failure

    def readable( self ):
        """
        Report that this stream is readable.

        Ensures:
            - Always returns True.

        Raises:
            - nothing
        """
        return True

    def read( self, *arguments ):
        """
        Raise the configured failure exception.

        Raises:
            - BaseException when called, raising `self.failure`.
        """
        raise self.failure

    readinto = read


@pytest.mark.parametrize( "failure", [ http.client.IncompleteRead( b"{" ), ConnectionResetError() ] )
def test_a_non_2xx_whose_body_cannot_be_read_keeps_its_status( failure ):
    """
    Verify send_request preserves the HTTP status when reading an error body fails.

    Requires:
        - failure is an exception raised when reading the error response body.

    Ensures:
        - send_request returns (502, None) for an HTTP 502 error with an unreadable body.

    Raises:
        - AssertionError when send_request does not return (502, None).
    """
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
    """
    Verify send_request returns NO_ANSWER on transport failures without raising.

    Requires:
        - failure is an exception instance raised by the mocked URL opener.

    Ensures:
        - send_request returns NO_ANSWER for each parametrized network or HTTP failure.

    Raises:
        - AssertionError when send_request returns a value other than NO_ANSWER.
    """
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( failure ) ) == NO_ANSWER


@pytest.mark.parametrize( "failure", [ ConnectionResetError(), http.client.IncompleteRead( b"{" ), socket.timeout( "timed out" ) ] )
def test_a_connection_reset_or_cut_mid_read_gives_none_none( failure ):
    """
    Verify send_request returns NO_ANSWER when reading a 200 reply fails.

    Requires:
        - failure is an exception raised while reading the simulated HTTP 200 response body.

    Ensures:
        - send_request returns NO_ANSWER for the simulated read failure.

    Raises:
        - AssertionError when send_request does not return NO_ANSWER.
    """
    assert send_request( ADDRESS, HEADERS, "POST", 3, open_url=opener_giving( Reply( 200, failure ) ) ) == NO_ANSWER


# On the wire, against a loopback server

def test_on_the_wire_a_200_and_a_404_each_give_status_and_reply():
    """
    Verify send_request returns status and reply payload for 200 and 404 HTTP responses.

    Sends POST requests to a loopback server for both status codes. Also checks the recorded method, path, empty body, and `x-api-key` header on the 200 request.

    Ensures:
        - `send_request` returns the matching status code and reply payload for both 200 and 404 responses.
        - The loopback server records the POST method, `/api/notify?x=1` path, empty body, and `secret-key` header.

    Raises:
        - AssertionError when any response tuple or recorded request field differs from expected values.
    """
    with LoopbackLupin( "answer", 200, QUEUED ) as lupin:
        assert send_request( lupin.url + "/api/notify?x=1", HEADERS, "POST", 3 ) == ( 200, QUEUED )
        ( method, path, headers, body ), = lupin.requests
        assert ( method, path, body, { name.lower(): value for name, value in headers.items() }[ "x-api-key" ] ) == ( "POST", "/api/notify?x=1", b"", "secret-key" )
    with LoopbackLupin( "answer", 404, { "detail": "no such user" } ) as lupin:
        assert send_request( lupin.url + "/api/notify", HEADERS, "POST", 3 ) == ( 404, { "detail": "no such user" } )


def test_on_the_wire_a_refused_connection_gives_none_none():
    """
    Verify that a refused HTTP connection returns the no-answer sentinel.

    Ensures:
        - Sending a request to a closed localhost port returns the no-answer sentinel.

    Raises:
        - AssertionError when the returned value does not match the no-answer sentinel.
    """
    assert send_request( f"http://127.0.0.1:{find_closed_port()}/api/notify", HEADERS, "POST", 3 ) == NO_ANSWER


def test_on_the_wire_no_answer_within_the_time_limit_gives_none_none():
    """
    Verify send_request returns NO_ANSWER when a slow loopback server exceeds the timeout.

    Ensures:
        - send_request returns NO_ANSWER against a loopback server delayed by 2.0 seconds.
        - The request completes in under 1.5 seconds with a 0.3 second timeout.

    Raises:
        - nothing
    """
    with LoopbackLupin( "slow", 200, QUEUED, slow_seconds=2.0 ) as lupin:
        started = time.monotonic()
        assert send_request( lupin.url + "/api/notify", HEADERS, "POST", 0.3 ) == NO_ANSWER
        assert time.monotonic() - started < 1.5


def test_on_the_wire_a_connection_cut_mid_read_gives_none_none():
    """
    Verify that a mid-read connection drop makes send_request return no answer.

    Ensures:
        - send_request returns the no-answer sentinel when the server drops the connection mid-read.

    Raises:
        - nothing
    """
    with LoopbackLupin( "cut", 200, QUEUED ) as lupin:
        assert send_request( lupin.url + "/api/notify", HEADERS, "POST", 3 ) == NO_ANSWER


# Off the event loop

def test_awaited_in_a_thread_it_gives_what_the_function_gives():
    """
    Verify that send_request_in_thread returns the HTTP status and body tuple.

    Ensures:
        - Awaiting send_request_in_thread against LoopbackLupin returns the expected status and body.

    Raises:
        - AssertionError when the returned tuple does not match the expected response.
    """
    with LoopbackLupin( "answer", 200, QUEUED ) as lupin:
        assert asyncio.run( send_request_in_thread( lupin.url + "/api/notify", HEADERS, "POST", 3 ) ) == ( 200, QUEUED )


def test_a_post_held_at_its_time_limit_does_not_block_another_sessions_turn():
    """
    Verify a stalled post does not block another task on the same event loop.

    Ensures:
        - another task finishes its turn while the post waits on a slow server
        - the stalled post times out without an answer and the other task finishes within 0.5 seconds

    Raises:
        - nothing
    """

    async def scenario( lupin ):
        """
        Run a background POST to /api/notify while a concurrent turn records five ticks.

        Requires:
            - lupin exposes a base URL on its url attribute.

        Ensures:
            - Returns a tuple of the turn result, the completed POST result, and five monotonic timestamps.

        Raises:
            - AssertionError when the POST task finishes before the five-tick turn ends.
        """
        post  = asyncio.create_task( send_request_in_thread( lupin.url + "/api/notify", HEADERS, "POST", 1.0 ) )
        ticks = []

        async def turn():
            """
            Record five monotonic timestamps with short sleeps and return a completion string.

            Ensures:
                - Appends five `time.monotonic()` values to `ticks`, sleeping 0.02 seconds after each.
                - Returns `"turn ended"`.

            Raises:
                - nothing
            """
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
    """
    Verify acknowledgement POST sends a JSON body and GET with a body is rejected.

    Ensures:
        - `send_request` sends the acknowledgement JSON payload with an `application/json` content type for POST.
        - `send_request` raises `ValueError` for GET with a body without invoking the opener.

    Raises:
        - nothing
    """
    address, headers, body = build_acknowledgement_request( "http://localhost:8000/", "n-0001", "secret-key" )
    opener = opener_giving( Reply( 200, json.dumps( { "acknowledged": True } ).encode() ) )
    assert send_request( address, headers, "POST", 5, open_url=opener, body=body ) == ( 200, { "acknowledged": True } )
    ( request, _ ), = opener.seen
    assert json.loads( request.data ) == { "notification_id": "n-0001" } and request.get_header( "Content-type" ) == "application/json"
    with pytest.raises( ValueError ): send_request( address, headers, "GET", 5, open_url=opener, body=body )
    assert len( opener.seen ) == 1
