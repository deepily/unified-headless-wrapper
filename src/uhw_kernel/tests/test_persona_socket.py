"""
Tests PersonaSocket and PersonaSockets against fake connections, requests, and waits.

Covers the copied listener's four differences, sign-in and its gate, reconnect records, and catch-up. Also verifies frame hand-off and one socket per spawned and adopted persona. Every connection, request, and wait is a stand-in with no network, engine, or test VM.
"""
import asyncio
import inspect
import json
import re
import time
import types
import unittest.mock
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import lupin_listener, lupin_listener_figures
from uhw_kernel.config.kernel_settings import SIGN_IN_SECTION
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.lupin_compat import LISTENER_PREFIX
from uhw_kernel.persona_socket import PersonaSocket, PersonaSockets, SocketCollaborators
from uhw_kernel.socket_sign_in import SignInGate
from uhw_kernel.tests.test_session import wait_until

ZONE      = ZoneInfo( "America/New_York" )
PERSONA   = "aaaa0001"
PASSWORD  = "made-up-word"
ADDRESS   = "service@example.org"
KEY       = "k" * 72
TOKEN     = "jwt-value"
LOGIN     = "http://lupin.test/auth/login"


def run( coroutine ):
    """
    Execute a coroutine in a new asyncio event loop and return its result.

    Requires:
        - coroutine is a coroutine object.

    Ensures:
        - returns the value produced by coroutine.

    Raises:
        - RuntimeError when called while an event loop is already running in the same thread.
        - any exception raised by coroutine.
    """
    return asyncio.run( coroutine )


class FakeConnection:
    """
    Fake accepted socket that replays frames and ends as configured.

    Replies to the first message with `auth_success` by default and yields its configured frames. Terminates according to `end`: `closed` returns, `error` raises `ConnectionError`, and `hold` waits until closed.
    """

    def __init__( self, frames=(), end="closed", auth="auth_success" ):
        """
        Initialize frame queue, end state, auth value, sent log, and release event.

        Requires:
            - frames is iterable

        Ensures:
            - self.frames holds a list copy of frames
            - self.end and self.auth store the given end and auth values
            - self.sent is an empty list
            - self.released is a new asyncio.Event instance

        Raises:
            - nothing
        """
        self.frames, self.end, self.auth = list( frames ), end, auth
        self.sent, self.released = [], asyncio.Event()

    async def __aenter__( self ):
        """
        Enter the asynchronous context manager and return this instance.

        Ensures:
            - Returns self without performing setup.

        Raises:
            - nothing
        """
        return self
    async def __aexit__( self, *error ):
        """
        Exit the async context manager without suppressing exceptions.

        Ensures:
            - Returns False so any exception raised in the context block propagates.

        Raises:
            - nothing
        """
        return False
    async def send( self, text ):
        """
        Parse a JSON message and record it in self.sent.

        Requires:
            - text is a valid JSON string.

        Ensures:
            - The decoded JSON value is appended to self.sent.

        Raises:
            - json.JSONDecodeError when text is not valid JSON.
        """
        self.sent.append( json.loads( text ) )
    async def recv( self ):
        """
        Return a JSON-encoded auth payload for the stubbed socket.

        Requires:
            - self.auth is set and JSON-serializable.

        Ensures:
            - returns a JSON string containing "type" set to self.auth and "user_id" set to "u-1".

        Raises:
            - nothing
        """
        return json.dumps( { "type": self.auth, "user_id": "u-1" } )
    async def close( self ):
        """
        Signal closure by setting `self.released`.

        Ensures:
            - `self.released` is set.

        Raises:
            - nothing
        """
        self.released.set()

    def __aiter__( self ):
        """
        Return the async iterator produced by `self.iterate()`.

        Ensures:
            - Returns the result of `self.iterate()`.

        Raises:
            - nothing
        """
        return self.iterate()

    async def iterate( self ):
        """
        Yield queued frames as strings and then apply the configured end behavior.

        Ensures:
            - yields each string frame as-is and serializes non-string frames to JSON
            - awaits `self.released.wait()` after all frames when `self.end` is `"hold"`

        Raises:
            - ConnectionError when `self.end` is `"error"` after all frames are yielded
        """
        for frame in self.frames: yield frame if isinstance( frame, str ) else json.dumps( frame )
        if self.end == "hold": await self.released.wait()
        if self.end == "error": raise ConnectionError( "the connection was cut" )


class FakeLupin:
    """
    Test double providing send, connect, and sleep stubs that record their calls.

    `routes` maps each path to a list of `( status, reply )` pairs returned in turn.
    """

    def __init__( self, connections=(), routes=None ):
        """
        Initialise canned connections, route responses, and empty recording lists.

        Requires:
            - `connections` is an iterable of connection objects.
            - `routes` is None or a mapping from path to an iterable of answers.

        Ensures:
            - `self.connections` holds a list copy of `connections`.
            - `self.routes` maps each path to a list copy of its answers.
            - `self.requests`, `self.addresses`, `self.delays`, and `self.opened` start empty.

        Raises:
            - nothing
        """
        self.connections = list( connections )
        self.routes      = { path: list( answers ) for path, answers in ( routes or {} ).items() }
        self.requests    = []                 # ( method, address, body )
        self.addresses   = []                 # the sockets' addresses
        self.delays      = []
        self.opened      = []

    async def send( self, address, headers, method, timeout_seconds, open_url=None, body=None ):
        """
        Record an outgoing request and return the next configured route response.

        Ignores open_url and strips query parameters from address when matching routes.

        Requires:
            - address contains "lupin.test".
            - headers is convertible to a dict.

        Ensures:
            - Appends (method, address, body, dict(headers), timeout_seconds) to self.requests.
            - Returns (None, None) when no responses exist for the matched path.
            - Pops the first response when multiple remain, or repeats the last response.

        Raises:
            - IndexError when address does not contain "lupin.test".
        """
        self.requests.append( ( method, address, body, dict( headers ), timeout_seconds ) )
        path = address.split( "lupin.test", 1 )[ 1 ].split( "?" )[ 0 ]
        answers = self.routes.get( path, [] )
        if not answers: return None, None
        return answers.pop( 0 ) if len( answers ) > 1 else answers[ 0 ]

    def connect( self, address ):
        """
        Record the target address and return the next queued connection.

        Ensures:
            - `address` is appended to `self.addresses` even when connection fails.
            - The first queued connection is removed from `self.connections`, appended to `self.opened`, and returned.

        Raises:
            - OSError when `self.connections` is empty.
        """
        self.addresses.append( address )
        if not self.connections: raise OSError( "refused" )
        connection = self.connections.pop( 0 )
        self.opened.append( connection )
        return connection

    async def sleep( self, seconds ):
        """
        Record the requested delay and yield control briefly.

        Ensures:
            - `seconds` is appended to `self.delays`.
            - Control yields to the event loop for 0.001 seconds.

        Raises:
            - nothing
        """
        self.delays.append( seconds )
        await asyncio.sleep( 0.001 )

    def asked( self, path ):
        """
        Return recorded requests whose second element contains `path`.

        Requires:
            - `self.requests` is iterable and each item supports indexing at index 1.
            - `path` is compatible with membership testing against `request[1]`.

        Ensures:
            - Returns a list of matching items from `self.requests` in their original order.

        Raises:
            - nothing
        """
        return [ request for request in self.requests if path in request[ 1 ] ]


def signed_in():
    """
    Return a stub login route mapping with a 200 status and the test access token.

    Ensures:
        - Returns a dict mapping "/auth/login" to one 200 response with the test access token.

    Raises:
        - nothing
    """
    return { "/auth/login": [ ( 200, { "tokens": { "access_token": TOKEN } } ) ] }


class Harness:
    """
    Test harness for one persona's socket over fakes and a temporary ledger.

    Wires a real Inbox to the socket and captures the records, cards, frames, and pulled messages it produces.
    """

    def __init__( self, tmp_path, lupin, voice_name="mr radio", gate=None, deliver=None, ledger_dm_cursor=None, credentials="ok", clock=None, deliver_pulled=None ):
        """
        Build a PersonaSocket test fixture with in-memory collaborators and a temporary ledger.

        Default callbacks record emitted frames, records, cards, and pulled messages on this instance. Setting credentials to anything other than "ok" simulates missing Lupin credentials.

        Requires:
            - tmp_path is a writable directory path for inbox.json.
            - lupin provides send, sleep, and connect callables.

        Ensures:
            - self.ledger is loaded from tmp_path / "inbox.json", with dm_cursor set when ledger_dm_cursor is truthy.
            - self.inbox, self.collaborators, and self.socket are initialized and wired to self.gate and lupin.
            - self.records, self.cards, self.frames, and self.pulled start as empty lists.

        Raises:
            - nothing
        """
        self.lupin, self.records, self.cards, self.frames, self.pulled = lupin, [], [], [], []
        self.gate   = gate or SignInGate()
        self.ledger = Ledger( str( tmp_path / "inbox.json" ), ZONE, time )
        self.ledger.read_file()
        if ledger_dm_cursor: self.ledger.dm_cursor = ledger_dm_cursor
        self.inbox  = Inbox( PERSONA, self.ledger, lambda kind, data, turn_id=None: self.records.append( ( kind, data ) ), ZONE, time )
        if credentials == "ok": read_credentials = lambda: ( ( ADDRESS, PASSWORD ), None )
        else:                   read_credentials = lambda: ( None, "Section [lupin] of ~/.lupin/config must hold both an email and a password." )

        async def default_deliver( persona_id, event_type, event_data ):
            """
            Append a delivered persona frame tuple to `self.frames`.

            Ensures:
                - Appends `(persona_id, event_type, event_data)` to `self.frames`.

            Raises:
                - nothing
            """
            self.frames.append( ( persona_id, event_type, event_data ) )

        async def default_deliver_pulled( persona_id, message ):                     # the host's delivery reduced to its first step: the inbox receives it
            """
            Record a pulled message and deliver it to the test inbox.

            Ignores persona_id and models only the inbox-receipt step of host delivery.

            Ensures:
                - message is appended to self.pulled.
                - self.inbox.receive is called with message and "pull".

            Raises:
                - nothing
            """
            self.pulled.append( message )
            self.inbox.receive( message, "pull" )

        self.collaborators = SocketCollaborators(
            url="http://lupin.test", key=KEY, timeout_seconds=7, section="lupin", read_credentials=read_credentials, gate=self.gate,
            write_record=lambda persona_id, kind, data: self.records.append( ( kind, data ) ),
            post_card=lambda card, **context: self.cards.append( ( card, context ) ), get_inbox=lambda persona_id: self.inbox,
            deliver=deliver or default_deliver, deliver_pulled=deliver_pulled or default_deliver_pulled, send=lupin.send, sleep=lupin.sleep, connect=lupin.connect, **( { "clock": clock } if clock else {} ) )
        self.socket = PersonaSocket( PERSONA, voice_name, self.collaborators )

    def kinds( self ):
        """
        Return the kind from each recorded entry in order.

        Requires:
            - Each item in self.records is a two-element pair of kind and data.

        Ensures:
            - Returns a list of kinds matching the order of self.records.

        Raises:
            - nothing
        """
        return [ kind for kind, data in self.records ]
    def of( self, kind ):
        """
        Return recorded payloads whose name matches the given kind.

        Requires:
            - `self.records` is an iterable of `(name, data)` pairs.

        Ensures:
            - Returns a list of `data` values for each record where `name == kind`, preserving order.

        Raises:
            - nothing
        """
        return [ data for name, data in self.records if name == kind ]

    async def start( self ):
        """
        Schedule the socket run loop as a background task.

        Ensures:
            - `self.task` is set to the future created for `self.socket.run()`.

        Raises:
            - nothing
        """
        self.task = asyncio.ensure_future( self.socket.run() )

    async def finish( self ):
        """
        Stop the socket and cancel the task.

        Ensures:
            - The socket is stopped.
            - The task is cancelled and awaited, with CancelledError suppressed.

        Raises:
            - nothing
        """
        await self.socket.stop()
        self.task.cancel()
        try: await self.task
        except asyncio.CancelledError: pass


def answer_item( number, asker=PERSONA, answered="2026-12-04T20:00:%02d" ):
    """
    Build a test answered-item dictionary for the given item number.

    Requires:
        - number is an integer.
        - answered is a format string accepting one integer.

    Ensures:
        - returns a dict with keys id, question, response_value, responded_at, and session_hash8.
        - id is formatted as n- followed by the zero-padded four-digit number.
        - responded_at formats answered with number modulo 60.

    Raises:
        - nothing
    """
    return { "id": f"n-{number:04d}", "question": "Which one?", "response_value": "the first", "responded_at": answered % ( number % 60 ), "session_hash8": asker }


def dm_item( number, to=PERSONA, created="2026-12-04T21:00:%02d" ):
    """
    Build a synthetic direct-message payload dictionary for persona socket tests.

    Requires:
        - number is an integer.
        - created is a printf-style format string accepting one integer.

    Ensures:
        - returns a dictionary with message_id, body, created_at, recipient_session_hash8, sender_id, sender_persona, and thread_id.
        - created_at formats the seconds component using number modulo 60.

    Raises:
        - nothing
    """
    return { "message_id": f"m-{number:04d}", "body": f"hello {number}", "created_at": created % ( number % 60 ), "recipient_session_hash8": to,
             "sender_id": "agent@x#bbbb0002", "sender_persona": "maria", "thread_id": "t-1" }


# ---- the copy's four differences (row 217, rulings 1 to 3; row 210, part 4) ---------------------------------------------------------

def test_the_copy_has_no_limit_of_attempts_and_prints_neither_the_token_nor_the_address():
    """
    Verify lupin_listener source omits attempt limits, secrets in logs, and sender imports.

    Ensures:
        - lupin_listener source omits attempt limits, credential fields, requests imports, and sender imports.
        - lupin_listener_figures defines no reconnect attempt limit attribute.
        - Print and log lines in lupin_listener omit self._token and socket addresses.

    Raises:
        - AssertionError when any source or attribute check fails.
    """
    source = inspect.getsource( lupin_listener )
    assert "MAX_ATTEMPTS" not in source and "Giving up" not in source and not hasattr( lupin_listener_figures, "RECONNECT_MAX_ATTEMPTS" )
    assert "self.email" not in source and "self.password" not in source and "import requests" not in source
    for line in source.splitlines():
        if "print(" in line or "_log(" in line:
            assert "self._token" not in line and "address" not in line.replace( "build_socket_address", "" ).replace( "Connecting to {address}", "" ), line
    assert "from uhw_kernel.lupin_sender" not in source                      # the sender is handed in, so the copy stays a listener


def test_the_copys_wait_is_the_lupin_schedule_and_never_passes_ten_seconds_at_any_attempt( ):
    """
    Verify that reconnect delays follow the backoff schedule and stay within ten seconds.

    Tests PersonaSocket._get_next_delay across attempt counts from 1 to 1,000,000.

    Ensures:
        - Every computed delay is strictly positive and at most 10.0 seconds.
        - The first attempt delay falls between 1.0 and 2.0 seconds inclusive.
        - Delays from the fifth attempt onward stay at least 5.0 seconds.

    Raises:
        - AssertionError when any computed delay falls outside its expected bounds.
    """
    listener = PersonaSocket( PERSONA, None, types.SimpleNamespace( url="http://lupin.test", read_credentials=None, gate=None, sleep=None, connect=None ) )
    delays = []
    for attempt in ( 1, 2, 3, 4, 5, 6, 50, 1023, 1024, 5000, 10 ** 6 ):
        listener._attempt = attempt
        delays.append( listener._get_next_delay() )
    assert all( 0 < delay <= 10.0 for delay in delays )
    assert all( delay >= 5.0 for delay in delays[ 4: ] )                      # at the cap the wait is between 5 and 10 seconds
    assert [ 1.0 <= delay <= 2.0 for delay in delays[ :1 ] ] == [ True ]


def test_the_loop_keeps_trying_past_the_originals_ten_attempts( tmp_path ):
    """
    Verify the login retry loop continues past ten attempts on repeated 503 responses.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The harness sends at least 30 requests to /auth/login on HTTP 503 responses.
        - The gate remains open and no records are written after the harness finishes.
        - Every retry delay recorded by FakeLupin is greater than 0 and at most 10.0 seconds.

    Raises:
        - AssertionError when the gate state, records, or retry delays fail validation.
    """
    async def go():
        """
        Verify retry backoff and gate state when login returns HTTP 503.

        Ensures:
            - `/auth/login` receives at least 30 requests before the harness stops.
            - `harness.gate.may_try()` stays true and `harness.records` remains empty.
            - Every recorded delay in `lupin.delays` is greater than 0 and at most 10.0 seconds.

        Raises:
            - AssertionError when the gate state, records, or retry delays fail validation.
        """
        lupin   = FakeLupin( routes={ "/auth/login": [ ( 503, None ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( lupin.asked( "/auth/login" ) ) >= 30 )
        await harness.finish()
        assert harness.gate.may_try() and harness.records == []
        assert all( 0 < delay <= 10.0 for delay in lupin.delays )
    run( go() )


# ---- the sign-in through the sender, and its gate (row 210) -------------------------------------------------------------------------

def test_the_sign_in_is_one_post_through_the_sender_with_the_key_and_the_time_limit_and_the_first_message_has_four_fields( tmp_path ):
    """
    Verify login POST, WebSocket auth frame, and password redaction on socket connection.

    Ensures:
        - The `/auth/login` POST request carries the expected URL, JSON credentials, headers, and timeout.
        - The WebSocket connects to the persona queue address and sends an `auth_request` frame with four fields.
        - The password is absent from `harness.records` and `harness.cards` after shutdown.

    Raises:
        - AssertionError when any login, WebSocket, or password redaction check fails.
    """
    async def go():
        """
        Verify login, WebSocket authentication, and password redaction on socket connection.

        Ensures:
            - The `/auth/login` POST request carries the expected URL, JSON credentials, headers, and timeout.
            - The WebSocket connects to the persona queue address and sends an `auth_request` frame with the bearer token.
            - The password is absent from `harness.records` and `harness.cards` after shutdown.

        Raises:
            - AssertionError when any login, WebSocket, or password redaction check fails.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.connected" ) )
        method, address, body, headers, timeout = lupin.asked( "/auth/login" )[ 0 ]
        assert ( method, address, body, timeout ) == ( "POST", LOGIN, { "email": ADDRESS, "password": PASSWORD }, 7 )
        assert headers[ "X-API-Key" ] == KEY and headers[ "Content-Type" ] == "application/json"
        assert lupin.addresses == [ f"ws://lupin.test/ws/queue/{LISTENER_PREFIX}{PERSONA}" ]
        first = lupin.opened[ 0 ].sent[ 0 ]
        assert sorted( first ) == [ "session_id", "subscribed_events", "token", "type" ]
        assert first[ "type" ] == "auth_request" and first[ "token" ] == f"Bearer {TOKEN}" and first[ "session_id" ] == f"{LISTENER_PREFIX}{PERSONA}"
        await harness.finish()
        assert PASSWORD not in repr( harness.records ) and PASSWORD not in repr( harness.cards )
    run( go() )


@pytest.mark.parametrize( "status", [ 401, 403, 429 ] )
def test_a_refusal_closes_the_gate_tells_the_human_once_and_no_socket_signs_in_again( tmp_path, status ):
    """
    Verify that a login refusal closes the shared gate and alerts once.

    Runs two sockets against a shared SignInGate when /auth/login returns HTTP 401, 403, or 429. Checks that only one login attempt occurs and credentials stay out of alerts and records.

    Requires:
        - `tmp_path` is a writable directory.
        - `status` is one of 401, 403, or 429.

    Ensures:
        - The shared gate blocks further sign-in attempts after the first refusal.
        - Exactly one high-priority alert card and one refusal record are emitted.
        - The alert message excludes the address, and records and cards exclude the password.

    Raises:
        - AssertionError when any refusal, gating, or redaction check fails.
    """
    async def go():
        """
        Verify refused sign-in locks the shared gate and raises one alert.

        Starts two harnesses sharing one sign-in gate against a stub returning the configured HTTP status.

        Ensures:
            - Only one login request is sent across both harnesses.
            - The shared gate blocks further sign-in attempts after refusal.
            - One high-priority alert card is emitted without exposing the address or password.

        Raises:
            - AssertionError when any sign-in refusal, gate, or alert assertion fails.
        """
        lupin   = FakeLupin( routes={ "/auth/login": [ ( status, { "detail": "no" } ) ] } )
        gate    = SignInGate()
        harness = Harness( tmp_path, lupin, gate=gate )
        second  = Harness( tmp_path / "second", lupin, gate=gate ) if ( tmp_path / "second" ).mkdir() is None else None
        await harness.start(); await second.start()
        await wait_until( lambda: harness.of( "socket.sign_in_refused" ) )
        await asyncio.sleep( 0.05 )
        sent = len( lupin.asked( "/auth/login" ) )
        await asyncio.sleep( 0.05 )
        assert len( lupin.asked( "/auth/login" ) ) == sent == 1                                  # nobody asks again: the second socket never asked at all
        assert harness.of( "socket.sign_in_refused" ) == [ { "http_status": status } ] and second.of( "socket.sign_in_refused" ) == []
        assert len( harness.cards ) == 1 and second.cards == [] and not gate.may_try()
        card, context = harness.cards[ 0 ]
        assert card[ "priority" ] == "high" and card[ "type" ] == "alert" and "[lupin]" in card[ "message" ] and f"HTTP {status}" in card[ "message" ]
        assert ADDRESS not in card[ "message" ] and PASSWORD not in repr( harness.records ) + repr( harness.cards )
        assert context == { "persona_id": PERSONA, "level": "alert", "word": "sign_in_refused" }
        await harness.finish(); await second.finish()
    run( go() )


def test_a_server_that_is_away_is_retried_and_never_closes_the_gate( tmp_path ):
    """
    Verify login retries continue and the gate stays open across server error responses.

    Tests four /auth/login responses: no response, HTTP 500, HTTP 200 with empty tokens, and HTTP 404.

    Requires:
        - tmp_path is a writable directory path for the test harness.

    Ensures:
        - Each response case triggers at least four /auth/login requests.
        - The gate remains open, no cards are emitted, and no sign-in refusal events occur.

    Raises:
        - AssertionError when the gate closes, cards are emitted, or refusal events occur.
    """
    async def go():
        """
        Verify failed login responses keep the gate open without refusal cards or events.

        Ensures:
            - Each login failure scenario is retried at least four times.
            - The gate remains open with no cards or sign-in refusal events.

        Raises:
            - AssertionError when the gate closes, cards appear, or refusal events fire.
        """
        for answers in ( [ ( None, None ) ], [ ( 500, None ) ], [ ( 200, { "tokens": {} } ) ], [ ( 404, None ) ] ):
            lupin   = FakeLupin( routes={ "/auth/login": answers } )
            harness = Harness( tmp_path, lupin )
            await harness.start()
            await wait_until( lambda: len( lupin.asked( "/auth/login" ) ) >= 4 )
            await harness.finish()
            assert harness.gate.may_try() and harness.cards == [] and harness.of( "socket.sign_in_refused" ) == []
    run( go() )


def test_a_file_that_gives_no_sign_in_sends_nothing_and_says_the_sentence_without_the_password( tmp_path, capsys ):
    """
    Verify that missing credentials send no requests and print the sign-in message.

    Ensures:
        - FakeLupin records no requests and no addresses.
        - Captured stdout contains "both an email and a password".

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that the harness sends no requests or addresses without credentials.

        Ensures:
            - The fake server receives no requests and no addresses.

        Raises:
            - AssertionError when the fake server records any request or address.
        """
        lupin   = FakeLupin( routes=signed_in() )
        harness = Harness( tmp_path, lupin, credentials="none" )
        await harness.start()
        await asyncio.sleep( 0.05 )
        await harness.finish()
        assert lupin.requests == [] and lupin.addresses == []
    run( go() )
    assert "both an email and a password" in capsys.readouterr().out


def test_a_token_that_is_not_one_is_the_server_away( tmp_path ):
    """
    Verify a non-string access token causes login retries without opening a socket.

    Requires:
        - `tmp_path` is a writable directory.

    Ensures:
        - `/auth/login` is called at least twice when `access_token` is `5`.
        - `lupin.addresses` remains empty after the harness finishes.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that a non-string access token retries login without opening any address.

        Starts the test harness against a fake Lupin server returning an integer access token.
        Waits for at least two login attempts before stopping the harness.

        Ensures:
            - The fake Lupin server records at least two requests to /auth/login.
            - No addresses are opened on the fake Lupin server.

        Raises:
            - AssertionError when lupin.addresses is non-empty.
        """
        lupin   = FakeLupin( routes={ "/auth/login": [ ( 200, { "tokens": { "access_token": 5 } } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( lupin.asked( "/auth/login" ) ) >= 2 )
        await harness.finish()
        assert lupin.addresses == []
    run( go() )


# ---- the reconnect and the records (row 212, ruling 2) -----------------------------------------------------------------------------

def test_the_server_closes_the_socket_and_the_task_reconnects_inside_the_bound_and_pulls_again( tmp_path ):
    """
    Verify socket reconnect, backoff bound, and answers-owed pull after a server close.

    Uses a fake server that closes the first connection and holds the second.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - The harness emits connected, dropped, and reconnected events with timing fields.
        - Reconnect delays stay within the ten-second upper bound.
        - The client polls /api/notifications/answers-owed after reconnecting.

    Raises:
        - AssertionError when event ordering, timing fields, backoff delays, or polling fail.
    """
    async def go():
        """
        Verify reconnect lifecycle, catch-up pull, and backoff delay after a closed socket.

        Ensures:
            - the socket reconnects after a closed connection and reports drop and downtime metrics
            - the answers-owed endpoint is polled after reconnect within the 10-second backoff bound
            - the harness stops cleanly after assertions pass

        Raises:
            - AssertionError when event order, payloads, polling, or backoff delays fail checks
        """
        ticks   = iter( [ 100.0, 100.0, 130.0, 142.5, 142.5, 142.5, 142.5 ] )
        lupin   = FakeLupin( [ FakeConnection( end="closed" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        harness = Harness( tmp_path, lupin, clock=lambda: next( ticks, 142.5 ) )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.connected" ) ) == 2 )
        await wait_until( lambda: len( harness.of( "socket.caught_up" ) ) >= 1 )                  # the first connection ended at once: its catch-up was ended with it
        assert [ kind for kind in harness.kinds() if kind != "socket.caught_up" ][ :3 ] == [ "socket.connected", "socket.dropped", "socket.connected" ]
        first, second = harness.of( "socket.connected" )
        assert first == { "attempt": 1, "down_seconds": None } and second[ "attempt" ] == 2 and second[ "down_seconds" ] is not None
        dropped = harness.of( "socket.dropped" )
        assert len( dropped ) == 1 and dropped[ 0 ][ "reason" ] == "closed" and isinstance( dropped[ 0 ][ "held_seconds" ], float )
        assert len( lupin.asked( "/api/notifications/answers-owed" ) ) >= 1                      # the pull runs again at the connect after the drop
        assert len( lupin.delays ) >= 1 and all( 0 < delay <= 10.0 for delay in lupin.delays )   # inside the bound
        await harness.finish()
    run( go() )


def test_a_connection_cut_in_the_middle_is_a_drop_named_by_the_errors_class( tmp_path ):
    """
    Verify that a mid-stream connection error records a drop named after the error class.

    Uses a fake connection that fails with an error followed by one that stays open.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The harness reconnects and records a socket.dropped event with reason ConnectionError.

    Raises:
        - AssertionError when the recorded drop reason is not ConnectionError.
    """
    async def go():
        """
        Verify socket reconnection after a connection error and check the drop reason.

        Ensures:
            - The harness records two socket.connected events across the reconnect.
            - The first socket.dropped event reports ConnectionError as its reason.
            - The harness finishes cleanly before returning.

        Raises:
            - AssertionError when the first socket.dropped reason is not ConnectionError.
        """
        lupin   = FakeLupin( [ FakeConnection( end="error" ), FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.connected" ) ) == 2 )
        assert harness.of( "socket.dropped" )[ 0 ][ "reason" ] == "ConnectionError"
        await harness.finish()
    run( go() )


def test_a_stop_is_not_a_drop_and_a_rejected_first_message_is_neither_a_connect_nor_a_drop( tmp_path ):
    """
    Verify auth errors and clean stops do not emit socket.dropped or false connects.

    Runs a harness against a connection that fails authentication followed by a held connection.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The first socket.connected event reports attempt 1 after the auth_error connection.
        - No socket.dropped event is emitted after the auth_error or after harness.finish().

    Raises:
        - AssertionError when socket.connected or socket.dropped events do not match expectations.
    """
    async def go():
        """
        Verify socket reconnection after an auth error without emitting drop events.

        Starts a harness whose first connection fails authentication and whose second holds open. Confirms connection succeeds on attempt one and no drop event occurs during or after shutdown.

        Ensures:
            - First socket.connected event records attempt 1.
            - No socket.dropped events are emitted before or after harness shutdown.

        Raises:
            - AssertionError when connection attempt or drop event assertions fail.
        """
        lupin   = FakeLupin( [ FakeConnection( auth="auth_error" ), FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.connected" ) )
        assert harness.of( "socket.connected" )[ 0 ][ "attempt" ] == 1 and harness.of( "socket.dropped" ) == []
        await harness.finish()
        await asyncio.sleep( 0.02 )
        assert harness.of( "socket.dropped" ) == []
    run( go() )


def test_the_back_off_is_one_second_again_once_the_sign_in_is_accepted( tmp_path ):
    """
    Verify reconnect back-off resets to the initial interval after an accepted sign-in.

    Three 503 login responses drive exponential back-off before a 200 response succeeds.
    After the accepted sign-in and a closed socket, the next delay returns to 1 to 2 seconds.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The first three delays grow across [1, 2], [2, 4], and [4, 8] seconds.
        - The delay after the accepted sign-in falls back into [1, 2] seconds.

    Raises:
        - AssertionError when any recorded delay falls outside its expected range.
    """
    async def go():
        """
        Verify that login retry backoff grows on 503 failures and resets after sign-in.

        Ensures:
            - The first three delays fall within 1-2s, 2-4s, and 4-8s during 503 responses.
            - The delay resets to 1-2s after a 200 login response and a closed socket.

        Raises:
            - AssertionError when recorded retry delays fall outside the expected ranges.
        """
        answers = [ ( 503, None ), ( 503, None ), ( 503, None ), ( 200, { "tokens": { "access_token": TOKEN } } ) ]
        lupin   = FakeLupin( [ FakeConnection( end="closed" ) ], { "/auth/login": answers } )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: len( lupin.delays ) >= 5 and harness.of( "socket.dropped" ) )
        await harness.finish()
        before, after = lupin.delays[ :3 ], lupin.delays[ 3 ]
        assert 1.0 <= before[ 0 ] <= 2.0 and 2.0 <= before[ 1 ] <= 4.0 and 4.0 <= before[ 2 ] <= 8.0       # growing while the sign-in fails
        assert 1.0 <= after <= 2.0                                                                         # the first wait again after an accepted sign-in
    run( go() )


def test_the_key_is_in_no_repr_of_the_collaborators( tmp_path ):
    """
    Verify collaborator repr strings omit the key and collaborators repr omits key=.

    Requires:
        - tmp_path is a writable temporary directory path.

    Ensures:
        - Neither collaborator repr contains the key, and harness.collaborators repr omits key=.

    Raises:
        - AssertionError when either repr contains the key or harness.collaborators repr contains key=.
    """
    harness = Harness( tmp_path, FakeLupin() )
    assert KEY not in repr( harness.collaborators ) and KEY not in repr( harness.socket.collaborators ) and "key=" not in repr( harness.collaborators )


def test_every_record_holds_numbers_booleans_null_and_one_word_only( tmp_path ):
    """
    Verify socket records contain only primitives or short tokens and no secrets.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - Every `socket.*` record field is `None`, a number, a boolean, or a short token.
        - Only `reason` and `pull` fields may hold strings, each 1 to 40 non-whitespace characters.
        - The test password, address, and token do not appear in the recorded output.

    Raises:
        - AssertionError when a record field has an invalid value or leaks a secret.
    """
    async def go():
        """
        Verify socket log records contain only bounded scalars and no secrets.

        Runs the harness across a reconnect and catch-up cycle, then inspects all `socket.` records.

        Ensures:
            - Each `socket.` record field is a scalar, None, or a short non-whitespace token.
            - Recorded events exclude the test password, address, and token.

        Raises:
            - AssertionError when any `socket.` record field is invalid or a secret leaks.
        """
        lupin   = FakeLupin( [ FakeConnection( end="closed" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.caught_up" ) ) >= 1 and len( harness.of( "socket.connected" ) ) == 2 )
        await harness.finish()
        for kind, data in harness.records:
            if not kind.startswith( "socket." ): continue
            for name, value in data.items():
                assert value is None or isinstance( value, ( bool, int, float ) ) or ( name in ( "reason", "pull" ) and re.fullmatch( r"\S{1,40}", value ) ), ( kind, name )
        assert PASSWORD not in repr( harness.records ) and ADDRESS not in repr( harness.records ) and TOKEN not in repr( harness.records )
    run( go() )


# ---- every frame goes to one function (E1, item 5) -----------------------------------------------------------------------------------

def test_every_frame_but_the_ping_goes_to_deliver_with_its_persona_and_type_and_the_whole_frame( tmp_path ):
    """
    Verify non-ping JSON frames are delivered with persona, type, and full payload.

    Sends a ping, two notification frames, and invalid JSON over a fake connection.
    Confirms the ping gets a pong reply and invalid JSON is ignored.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Delivered frames match `(PERSONA, frame_type, frame)` for valid non-ping JSON frames.
        - A `sys_pong` reply is sent for `sys_ping`.

    Raises:
        - AssertionError when delivered frames or the pong reply do not match expectations.
    """
    async def go():
        """
        Verify ping replies, notification forwarding, and malformed frame handling.

        Starts a harness against a fake connection holding a ping, two notifications, and invalid JSON.

        Ensures:
            - The harness records only the two notification frames in order.
            - The fake connection receives a `sys_pong` reply.
            - The harness shuts down cleanly via `finish()`.

        Raises:
            - AssertionError when recorded frames or the pong reply do not match expectations.
        """
        frames  = [ { "type": "sys_ping" }, { "type": "notification_queue_update", "target": PERSONA, "n": 1 }, { "type": "notification_responded", "id": "x" }, "not json" ]
        lupin   = FakeLupin( [ FakeConnection( frames, end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: len( harness.frames ) == 2 )
        await asyncio.sleep( 0.02 )
        assert harness.frames == [ ( PERSONA, "notification_queue_update", frames[ 1 ] ), ( PERSONA, "notification_responded", frames[ 2 ] ) ]
        assert { "type": "sys_pong" } in lupin.opened[ 0 ].sent
        await harness.finish()
    run( go() )


def test_a_failure_in_deliver_is_logged_by_its_class_and_the_socket_reads_the_next_frame( tmp_path, capsys ):
    """
    Verify deliver exceptions log only the class name and do not stop frame reading.

    Ensures:
        - Both frames are delivered even when the first raises RuntimeError.
        - Standard output logs the exception class name without the exception message.
        - The socket closes cleanly without emitting a socket.dropped event.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that a delivery error does not stop later events or drop the socket.

        Runs the harness with a callback that raises on the first event and checks that the second event still arrives.

        Ensures:
            - both events are delivered before the harness finishes
            - the socket disconnects cleanly without recording a drop event

        Raises:
            - AssertionError when the socket remains connected or records a drop event
        """
        seen = []

        async def deliver( persona_id, event_type, event_data ):
            """
            Record each delivered event number and fail on event 1.

            Requires:
                - event_data contains key "n".

            Ensures:
                - Appends event_data["n"] to seen.

            Raises:
                - RuntimeError when event_data["n"] equals 1.
            """
            seen.append( event_data[ "n" ] )
            if event_data[ "n" ] == 1: raise RuntimeError( "the frame holds secret words" )

        lupin   = FakeLupin( [ FakeConnection( [ { "type": "x", "n": 1 }, { "type": "x", "n": 2 } ], end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None, deliver=deliver )
        await harness.start()
        await wait_until( lambda: seen == [ 1, 2 ] )
        await harness.finish()
        assert harness.socket.is_connected is False and harness.of( "socket.dropped" ) == []
    run( go() )
    out = capsys.readouterr().out
    assert "frame handler failed: RuntimeError" in out and "secret words" not in out


# ---- the catch-up (row 212) -------------------------------------------------------------------------------------------------------

def test_with_no_session_the_connects_catch_up_is_a_failed_record_and_not_a_silence( tmp_path ):
    """
    Verify catch-up emits a failure event when no inbox session exists on connect.

    Overrides `get_inbox` to return `None` before starting the harness on a held connection.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - A `socket.catch_up_failed` event is recorded with `http_status` set to `None`.
        - No `socket.caught_up` event is recorded.

    Raises:
        - AssertionError when the failure event has an HTTP status or a caught-up event appears.
    """
    async def go():
        """
        Verify catch-up fails without an HTTP status when get_inbox returns None.

        Ensures:
            - A socket.catch_up_failed event is recorded with http_status set to None.
            - No socket.caught_up events are recorded and the harness finishes.

        Raises:
            - AssertionError when the recorded catch-up events do not match expectations.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin )
        harness.collaborators.get_inbox = lambda persona_id: None
        await harness.start()
        await wait_until( lambda: harness.of( "socket.catch_up_failed" ) )
        assert harness.of( "socket.catch_up_failed" )[ 0 ][ "http_status" ] is None and harness.of( "socket.caught_up" ) == []
        await harness.finish()
    run( go() )


def test_a_catch_up_skipped_for_want_of_a_session_runs_once_the_session_is_built( tmp_path ):
    """
    Verify skipped catch-up runs once a wake builds the persona session.

    A persona with no session holds a socket and owes a catch-up. Once a wake builds its session, the owed answer is pulled once.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify resume_catch_up replays a failed catch-up once an inbox session exists.

        Ensures:
            - resume_catch_up returns False before any catch-up has failed.
            - Catch-up fails and marks catch_up_owed when get_inbox returns None.
            - resume_catch_up returns True once an inbox is available and pulls the owed answer.
            - A subsequent resume_catch_up call returns False.

        Raises:
            - AssertionError when any catch-up state or delivery assertion fails.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        session = { "inbox": None }
        harness.collaborators.get_inbox = lambda persona_id: session[ "inbox" ]
        assert harness.socket.resume_catch_up() is False                                      # nothing skipped yet, and not connected
        await harness.start()
        await wait_until( lambda: harness.of( "socket.catch_up_failed" ) )
        assert harness.socket.catch_up_owed
        session[ "inbox" ] = harness.inbox                                                    # the wake built the session
        assert harness.socket.resume_catch_up() is True
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert [ message.notification_id for message in harness.pulled ] == [ "n-0001" ]
        assert harness.socket.resume_catch_up() is False                                      # once: a later wake runs no second catch-up
        await harness.finish()
    run( go() )


def test_a_wake_runs_the_skipped_catch_up_through_the_set( tmp_path ):
    """
    Verify that resume_catch_up runs a skipped catch-up once the inbox is available.

    Requires:
        - tmp_path is a writable directory provided by pytest.

    Ensures:
        - resume_catch_up returns False when no socket is held for the persona.
        - Starting a socket without an inbox leaves catch_up_owed set.
        - Calling resume_catch_up after the inbox appears returns True and emits socket.caught_up.

    Raises:
        - AssertionError when any expectation fails.
    """
    async def go():
        """
        Verify resume_catch_up returns False before start and completes catch-up once ready.

        Ensures:
            - resume_catch_up returns False when no socket is held for the persona.
            - Starting a socket without an inbox marks catch-up as owed.
            - Restoring the inbox lets resume_catch_up return True and emit socket.caught_up.
            - All sockets are closed before returning.

        Raises:
            - AssertionError when a resume_catch_up return value does not match expectations.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        harness = Harness( tmp_path, lupin )
        sockets = PersonaSockets( harness.collaborators )
        assert sockets.resume_catch_up( PERSONA ) is False                                    # no socket held
        harness.collaborators.get_inbox = lambda persona_id: None
        sockets.start( PERSONA, "mr radio" )
        socket = sockets.sockets[ PERSONA ][ 0 ]
        await wait_until( lambda: socket.catch_up_owed )
        harness.collaborators.get_inbox = lambda persona_id: harness.inbox
        assert sockets.resume_catch_up( PERSONA ) is True
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        await sockets.close()
    run( go() )


def test_the_hosts_delivery_asks_for_the_skipped_catch_up_only_when_it_woke_the_persona( tmp_path ):
    """
    Verify that host delivery requests catch-up only when waking a hibernated persona.

    Stubs host sockets and session waking, then delivers two messages to a hibernated persona. The second delivery reuses the held session and skips the catch-up request.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - resume_catch_up is called once for the woken persona across two deliveries.

    Raises:
        - AssertionError when the recorded catch-up requests differ from the single expected persona ID.
    """
    from uhw_kernel.registry import PersonaRow

    async def go():
        """
        Verify that delivering twice to a hibernated persona resumes catch-up only once.

        Stubs session wake-up and catch-up recording, delivers two messages, and checks that the second delivery reuses the held session.

        Ensures:
            - resume_catch_up is recorded exactly once for the hibernated persona.

        Raises:
            - AssertionError when catch-up is not triggered exactly once for the hibernated persona.
        """
        kit   = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        asked = []
        kit.host.sockets = types.SimpleNamespace( resume_catch_up=lambda persona_id: asked.append( persona_id ) )
        built = types.SimpleNamespace( deliver=lambda message, via: asyncio.sleep( 0 ), collaborators=types.SimpleNamespace( inbox=types.SimpleNamespace( queue=[] ) ) )

        async def wake_session( row ):
            """
            Register the built session for the row's persona ID and return it.

            Requires:
                - row has a persona_id attribute.

            Ensures:
                - kit.host.sessions maps row.persona_id to built.
                - Returns built.

            Raises:
                - nothing
            """
            kit.host.sessions[ row.persona_id ] = built
            return built

        async def record_process( persona_id, session ):
            """
            Act as a no-op async stub for recording a process.

            Ensures:
                - Returns None without side effects.

            Raises:
                - nothing
            """
            pass
        kit.host.wake_session, kit.host.record_process = wake_session, record_process
        row = PersonaRow( "aaaa0001", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0001", str( tmp_path ), state="hibernated" )
        kit.registry.rows[ row.persona_id ] = row
        await kit.host.deliver( row, object() )
        await kit.host.deliver( row, object() )                                                 # the session is held now: no wake, no second ask
        assert asked == [ "aaaa0001" ]
    run( go() )


def test_a_wake_that_raises_resumes_no_catch_up( tmp_path ):
    """
    Verify that a wake that raises does not run the owed catch-up.

    Row 250, finding a: the catch-up found no session and wrote one more socket.catch_up_failed.

    Ensures:
        - The wake's fault reaches the caller and resume_catch_up is never asked.

    Raises:
        - AssertionError when the catch-up is asked or the fault is swallowed.
    """
    from uhw_kernel.registry import PersonaRow

    async def go():
        """
        Deliver to a hibernated persona whose wake raises, then check no catch-up was asked.

        Raises:
            - AssertionError when resume_catch_up is called or no RuntimeError reaches the caller.
        """
        kit   = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        asked = []
        kit.host.sockets = types.SimpleNamespace( resume_catch_up=lambda persona_id: asked.append( persona_id ) )

        async def wake_session( row ):
            """Raises: RuntimeError, a wake that fails."""
            raise RuntimeError( "the wake failed" )
        kit.host.wake_session = wake_session
        row = PersonaRow( "aaaa0002", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0002", str( tmp_path ), state="hibernated" )
        kit.registry.rows[ row.persona_id ] = row
        with pytest.raises( RuntimeError ):
            await kit.host.deliver( row, object() )
        assert asked == []
    run( go() )


def test_a_message_that_waits_on_a_dismissal_finds_the_persona_closed_and_wakes_nothing( tmp_path ):
    """
    Verify that a message arriving during dismissal finds the persona closed.

    A dismissal holds the persona's wake lock while stopping the session. A concurrent delivery waits for the lock, raises KernelError, and wakes no session.

    Ensures:
        - Delivery during an in-flight dismissal raises KernelError.
        - The persona row ends in the closed state with no wake call.

    Raises:
        - nothing
    """
    from uhw_kernel.control_api import KernelError
    from uhw_kernel.registry import PersonaRow

    async def go():
        """
        Verify that delivering to a dismissing persona fails without waking it.

        Starts dismissal with a slow stop stub, then delivers a message mid-stop.

        Ensures:
            - Delivering during dismissal raises KernelError.
            - The dismissed persona is never woken and finishes in the closed state.

        Raises:
            - AssertionError when the persona is woken or does not end in the closed state.
        """
        kit  = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        row  = PersonaRow( "aaaa0002", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0002", str( tmp_path ), state="idle" )
        kit.registry.rows[ row.persona_id ] = row
        stopping, woken = asyncio.Event(), []

        async def stop_session( row, by, drain_seconds=0 ):
            """
            Signal that session shutdown has started and pause briefly to simulate a slow stop.

            Ensures:
                - stopping is set before awaiting a 50 ms delay.
                - row, by, and drain_seconds are ignored.

            Raises:
                - nothing
            """
            stopping.set()
            await asyncio.sleep( 0.05 )                                                         # the stop takes a while; a message arrives meanwhile

        async def wake_session( row ):
            """
            Record the persona ID and fail the test because a dismissed persona was woken.

            Requires:
                - row has a persona_id attribute.

            Ensures:
                - appends row.persona_id to woken before raising.

            Raises:
                - AssertionError always, because a dismissed persona must not be woken.
            """
            woken.append( row.persona_id )
            raise AssertionError( "a dismissed persona was woken" )

        kit.host.stop_session, kit.host.wake_session = stop_session, wake_session
        dismissal = asyncio.ensure_future( kit.host.begin_dismissal( row ) )
        await stopping.wait()
        with pytest.raises( KernelError ):
            await kit.host.deliver( row, object() )
        await dismissal
        assert woken == [] and kit.registry.get_row( row.persona_id ).state == "closed"
    run( go() )


def test_a_respin_queued_behind_a_dismissal_launches_nothing_for_the_closed_row( tmp_path ):
    """
    Verify a respin waiting on the wake lock leaves a dismissed persona closed.

    The respin re-reads the row after acquiring the lock and does not wake it.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - wake_session is never called and the registry row stays closed.

    Raises:
        - AssertionError when the dismissed persona is woken or does not stay closed.
    """
    from uhw_kernel.registry import PersonaRow

    async def go():
        """
        Verify that respinning a persona during dismissal does not wake it.

        Starts dismissal for an idle persona, triggers a respin while stop_session is running, and checks the final registry state.

        Ensures:
            - The persona is never passed to wake_session.
            - The persona's registry row ends in the "closed" state.

        Raises:
            - AssertionError when the persona is woken or does not end in the "closed" state.
        """
        kit  = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        row  = PersonaRow( "aaaa0003", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0003", str( tmp_path ), state="idle" )
        kit.registry.rows[ row.persona_id ] = row
        stopping, woken = asyncio.Event(), []

        async def stop_session( row, by, drain_seconds=0 ):
            """
            Signal that session shutdown has started and pause briefly.

            Ensures:
                - `stopping` is set before awaiting a 0.05-second sleep.

            Raises:
                - nothing
            """
            stopping.set()
            await asyncio.sleep( 0.05 )

        async def wake_session( row ):
            """
            Record the woken persona ID and fail the test.

            Requires:
                - row exposes a persona_id attribute.

            Ensures:
                - Appends row.persona_id to woken before raising.

            Raises:
                - AssertionError on every call.
            """
            woken.append( row.persona_id )
            raise AssertionError( "a dismissed persona was respun" )

        kit.host.stop_session, kit.host.wake_session = stop_session, wake_session
        dismissal = asyncio.ensure_future( kit.host.begin_dismissal( row ) )
        await stopping.wait()
        await kit.host.begin_respin( row, "memory" )
        await dismissal
        assert woken == [] and kit.registry.get_row( row.persona_id ).state == "closed"
    run( go() )


def test_a_caught_up_message_goes_through_the_hosts_delivery_and_a_duplicate_does_not( tmp_path ):
    """
    Verify catch-up delivers unseen messages and skips duplicates.

    Requires:
        - `tmp_path` is a writable pytest temporary directory.

    Ensures:
        - Unseen catch-up message `n-0001` is delivered through the host pull path.
        - Seen message `n-0002` is skipped and logged as a pull duplicate.
        - The `socket.caught_up` event reports one queued message.

    Raises:
        - AssertionError when delivery, duplicate logging, or queued count mismatches.
    """
    async def go():
        """
        Verify catch-up pull skips seen notifications and logs duplicates.

        Ensures:
            - Only unseen notification IDs are queued during catch-up.
            - Seen notification IDs are recorded as pull duplicates and excluded from the queued count.
            - The harness is stopped before returning.

        Raises:
            - AssertionError when pulled notifications, queued count, or duplicate events differ from expected values.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ), answer_item( 2 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        harness.ledger.has_seen = lambda notification_id: notification_id == "n-0002"
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert [ message.notification_id for message in harness.pulled ] == [ "n-0001" ]
        assert harness.of( "socket.caught_up" )[ 0 ][ "queued" ] == 1 and harness.of( "inbox.duplicate" ) == [ { "notification_id": "n-0002", "via": "pull" } ]
        await harness.finish()
    run( go() )


def test_a_message_that_fails_to_deliver_is_logged_and_the_rest_still_go_the_answers_first_then_the_direct_messages( tmp_path, capsys ):
    """
    Verify failed delivery logs the error type and still delivers remaining messages.

    Answers are delivered before direct messages, and the exception message is omitted from stdout.

    Ensures:
        - Answers and direct messages are delivered in order despite a RuntimeError on the first item.
        - The caught-up event reports all three queued messages.
        - Standard output includes the exception type without the exception message text.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that a delivery failure does not block remaining catch-up items.

        Starts the harness with two owed answers and one direct message, failing delivery on the first answer.

        Ensures:
            - Answers are delivered before direct messages despite the first failure.
            - The socket.caught_up event reports three queued items.
            - The harness is stopped before returning.

        Raises:
            - AssertionError when the delivery order or queued count is wrong.
        """
        seen = []

        async def deliver_pulled( persona_id, message ):
            """
            Record the notification ID and fail for notification "n-0001".

            Requires:
                - message exposes a notification_id attribute.

            Ensures:
                - message.notification_id is appended to seen.

            Raises:
                - RuntimeError when message.notification_id equals "n-0001".
            """
            seen.append( message.notification_id )
            if message.notification_id == "n-0001": raise RuntimeError( "the persona is closed" )

        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ), answer_item( 2 ) ] } ) ],
                    "/api/dm/list": [ ( 200, { "messages": [ dm_item( 1 ) ] } ) ] }
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00", deliver_pulled=deliver_pulled )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert seen == [ "n-0001", "n-0002", "m-0001" ]                                          # the answers first, and the failure stopped nobody
        assert harness.of( "socket.caught_up" )[ 0 ][ "queued" ] == 3
        await harness.finish()
    run( go() )
    out = capsys.readouterr().out
    assert "was not delivered: RuntimeError" in out and "persona is closed" not in out


def test_a_message_already_waiting_in_the_queue_is_a_duplicate_as_one_the_ledger_has_seen_is( tmp_path ):
    """
    Verify catch-up skips a notification already waiting in the inbox queue.

    Pre-loads answer `n-0001` into the inbox queue before starting the harness.
    During socket catch-up, the same answer arrives from `/api/notifications/answers-owed`.

    Ensures:
        - No message is pulled and `socket.caught_up` reports zero queued items.
        - An `inbox.duplicate` event is recorded for `n-0001` via `pull`.

    Raises:
        - AssertionError when the queued notification is pulled or not logged as a duplicate.
    """
    async def go():
        """
        Verify socket catch-up drops an owed answer already present in the inbox.

        Pre-populates the harness inbox with an owed answer, starts the harness,
        and waits for catch-up to complete.

        Ensures:
            - No messages are pulled and zero catch-up items are queued.
            - An inbox.duplicate event is recorded for notification n-0001 via pull.
            - The harness is stopped after the assertions pass.

        Raises:
            - AssertionError when catch-up queues a duplicate or omits the duplicate event.
        """
        from uhw_kernel.events import InboundMessage
        from uhw_kernel.socket_catch_up import build_answer_message
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        harness.inbox.queue.append( InboundMessage( **build_answer_message( answer_item( 1 ), PERSONA, ZONE ) ) )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert harness.pulled == [] and harness.of( "socket.caught_up" )[ 0 ][ "queued" ] == 0
        assert harness.of( "inbox.duplicate" ) == [ { "notification_id": "n-0001", "via": "pull" } ]
        await harness.finish()
    run( go() )


def test_the_answers_are_asked_for_by_voice_name_and_identifier_and_only_the_personas_own_are_taken( tmp_path ):
    """
    Verify catch-up requests answers for the persona and queues only matching items.

    Checks the query parameters, API key header, and filtering of answers without a response or from another asker.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - The answers-owed request includes persona, session hash, limit, and API key without a since parameter.
        - Only the persona's own items with a response value are queued in the inbox.

    Raises:
        - AssertionError when the request parameters, header, catch-up summary, or queued items differ from expected values.
    """
    async def go():
        """
        Verify initial socket catch-up filters owed answers and queues matching items.

        Ensures:
            - The catch-up request includes persona, session hash, and limit query parameters, plus the API key header.
            - The catch-up request omits the since query parameter.
            - Only matching answers with a response value enter the inbox queue.
            - The harness finishes cleanly after assertions pass.

        Raises:
            - AssertionError when request parameters, headers, events, or queued items mismatch.
        """
        items   = [ answer_item( 1 ), answer_item( 2, asker="bbbb0002" ), answer_item( 3 ), { **answer_item( 4 ), "response_value": None } ]
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": items } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        address = lupin.asked( "/api/notifications/answers-owed" )[ 0 ][ 1 ]
        assert "persona=mr+radio" in address and f"session_hash8={PERSONA}" in address and "limit=100" in address and "since" not in address
        assert harness.of( "socket.caught_up" ) == [ { "answers": 2, "direct_messages": 0, "queued": 2, "cut": False } ]
        assert [ message.notification_id for message in harness.inbox.queue ] == [ "n-0001", "n-0003" ]
        assert lupin.asked( "/api/notifications/answers-owed" )[ 0 ][ 3 ][ "X-API-Key" ] == KEY
        await harness.finish()
    run( go() )


def test_a_full_page_is_followed_by_a_request_from_its_last_time_so_answers_for_others_cannot_hide_the_personas_own( tmp_path ):
    """
    Verify that a full answers page triggers a follow-up request from its last timestamp.

    The first page holds 100 answers for another asker, and the second page holds one answer for the persona. The follow-up request passes the last item's responded_at timestamp as the since query parameter.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Two requests hit /api/notifications/answers-owed, with the second passing the last timestamp from page one.
        - The socket.caught_up event reports one answer for the persona.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify paginated catch-up requests for owed answers and persona filtering.

        Ensures:
            - The first request omits the `since` parameter and the second uses the last timestamp.
            - The caught-up event counts only the answer asked by the persona.

        Raises:
            - AssertionError when pagination requests or the caught-up answer count do not match.
        """
        page_one = [ answer_item( number, asker="bbbb0002" ) for number in range( 1, 101 ) ]
        page_two = [ answer_item( 101, asker=PERSONA ) ]
        lupin    = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": page_one } ), ( 200, { "answers": page_two } ) ] } )
        harness  = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        asked = lupin.asked( "/api/notifications/answers-owed" )
        assert len( asked ) == 2 and "since=" not in asked[ 0 ][ 1 ] and "since=" + page_one[ -1 ][ "responded_at" ].replace( ":", "%3A" ) in asked[ 1 ][ 1 ]
        assert harness.of( "socket.caught_up" )[ 0 ][ "answers" ] == 1
        await harness.finish()
    run( go() )


def test_a_persona_with_no_voice_name_makes_no_request_for_answers( tmp_path ):
    """
    Verify that a persona without a voice name skips requesting owed answers.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - No request is sent to `/api/notifications/answers-owed`.
        - The `socket.caught_up` event reports zero answers.

    Raises:
        - AssertionError when an answers request is made or the answer count is nonzero.
    """
    async def go():
        """
        Verify catch-up skips answers-owed requests when voice_name is None.

        Ensures:
            - The harness starts, waits for socket.caught_up, asserts zero answers and no answers-owed request, and finishes.

        Raises:
            - AssertionError when answers-owed is requested or socket.caught_up reports nonzero answers.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert lupin.asked( "/api/notifications/answers-owed" ) == [] and harness.of( "socket.caught_up" )[ 0 ][ "answers" ] == 0
        await harness.finish()
    run( go() )


def test_with_no_cursor_the_direct_messages_are_not_asked_for_and_the_cursor_is_seeded( tmp_path ):
    """
    Verify that startup without a cursor skips `/api/dm/list` and seeds `dm_cursor`.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - No request is sent to `/api/dm/list` before `socket.caught_up`.
        - `harness.ledger.dm_cursor` is populated once caught up.

    Raises:
        - AssertionError when `/api/dm/list` is requested or `dm_cursor` stays `None`.
    """
    async def go():
        """
        Verify that socket catch-up sets a DM cursor without querying `/api/dm/list`.

        Ensures:
            - The harness starts, waits for `socket.caught_up`, and finishes cleanly.
            - `/api/dm/list` is not requested and `harness.ledger.dm_cursor` is set.

        Raises:
            - AssertionError when `/api/dm/list` is requested or `dm_cursor` is None.
        """
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert lupin.asked( "/api/dm/list" ) == [] and harness.ledger.dm_cursor is not None
        await harness.finish()
    run( go() )


def test_with_a_cursor_the_direct_messages_are_asked_for_once_oldest_first_and_only_the_personas_own_are_queued( tmp_path ):
    """
    Verify cursor-based direct message catch-up fetches once and filters by persona.

    Starts the harness with a ledger cursor and three direct messages, including one for another recipient.

    Ensures:
        - The `/api/dm/list` endpoint is queried once with session, scope, limit, and cursor parameters.
        - Only the persona's messages are queued in oldest-first order.
        - The `socket.caught_up` event reports two direct messages queued and `cut` as `False`.

    Raises:
        - AssertionError when the request parameters, inbox order, or catch-up event differ.
    """
    async def go():
        """
        Verify catch-up fetches direct messages, filters them, and queues them in order.

        Ensures:
            - `/api/dm/list` is requested once with session, scope, limit, and cursor parameters.
            - Only messages addressed to the persona are queued, ordered by notification ID.
            - The `socket.caught_up` event reports two direct messages queued without truncation.
            - The test harness is cleanly finished.

        Raises:
            - AssertionError when the request parameters, queued messages, or catch-up event mismatch.
        """
        items   = [ dm_item( 3 ), dm_item( 1 ), dm_item( 2, to="bbbb0002" ) ]
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ], "/api/dm/list": [ ( 200, { "messages": items } ) ] } )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00" )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        asked = lupin.asked( "/api/dm/list" )
        assert len( asked ) == 1 and f"session_id={PERSONA}" in asked[ 0 ][ 1 ] and "scope=session" in asked[ 0 ][ 1 ] and "limit=200" in asked[ 0 ][ 1 ] and "since=" in asked[ 0 ][ 1 ]
        assert [ message.notification_id for message in harness.inbox.queue ] == [ "m-0001", "m-0003" ]
        assert harness.of( "socket.caught_up" ) == [ { "answers": 0, "direct_messages": 2, "queued": 2, "cut": False } ]
        await harness.finish()
    run( go() )


def test_two_hundred_direct_messages_are_a_cut_list_and_a_notice( tmp_path ):
    """
    Verify that 200 direct messages mark catch-up as cut after one list request.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - The socket.caught_up event sets cut to True.
        - The /api/dm/list endpoint is requested exactly once.

    Raises:
        - AssertionError when the cut flag is not True or the list request count is not one.
    """
    async def go():
        """
        Verify that catching up on 200 DMs sets the cut flag after one list request.

        Ensures:
            - The first socket.caught_up event reports cut as True.
            - The /api/dm/list endpoint is requested once.
            - The harness is finished before returning.

        Raises:
            - AssertionError when the cut flag or request count check fails.
        """
        items   = [ dm_item( number ) for number in range( 200 ) ]
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ], "/api/dm/list": [ ( 200, { "messages": items } ) ] } )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00" )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert harness.of( "socket.caught_up" )[ 0 ][ "cut" ] is True and len( lupin.asked( "/api/dm/list" ) ) == 1
        await harness.finish()
    run( go() )


def test_a_request_that_fails_is_asked_again_each_failure_a_record_and_the_other_pull_is_not_held( tmp_path ):
    """
    Verify failed catch-up pulls retry with backoff without blocking other pulls.

    Fails the answers pull twice with a network error and HTTP 500 before succeeding.
    Checks that each failure records an event and the DM pull runs once.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Each failed attempt emits a `socket.catch_up_failed` event with status and attempt count.
        - Retry delays fall within the expected backoff windows before `socket.caught_up` reports one answer.
        - The `/api/dm/list` endpoint is requested only once.

    Raises:
        - AssertionError when any retry, backoff, event, or request-count assertion fails.
    """
    async def go():
        """
        Verify catch-up retries failed answer pulls with backoff without repeating DM pulls.

        Ensures:
            - `/api/notifications/answers-owed` fails twice before succeeding and emits two `socket.catch_up_failed` events.
            - Retry delays fall between 0.5 and 1.0 seconds, then 1.0 and 2.0 seconds.
            - `/api/dm/list` is requested once and `socket.caught_up` reports one answer.

        Raises:
            - AssertionError when any retry, backoff, or socket event check fails.
        """
        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( None, None ), ( 500, None ), ( 200, { "answers": [ answer_item( 1 ) ] } ) ],
                    "/api/dm/list": [ ( 200, { "messages": [] } ) ] }
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00" )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert harness.of( "socket.catch_up_failed" ) == [ { "pull": "answers", "http_status": None, "attempt": 1 }, { "pull": "answers", "http_status": 500, "attempt": 2 } ]
        retry_waits = [ delay for delay in lupin.delays if delay <= 2.0 ]
        assert len( lupin.asked( "/api/dm/list" ) ) == 1 and 0.5 <= retry_waits[ 0 ] <= 1.0 and 1.0 <= retry_waits[ 1 ] <= 2.0
        assert harness.of( "socket.caught_up" )[ 0 ][ "answers" ] == 1
        await harness.finish()
    run( go() )


def test_a_body_without_the_list_is_a_failed_request_and_the_retrying_ends_when_the_socket_drops( tmp_path ):
    """
    Verify malformed catch-up bodies trigger retries that stop when the socket drops.

    Returns HTTP 200 with a JSON object lacking the expected list key for the answers-owed endpoint. Closes the server connection after three failures.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - At least three socket.catch_up_failed events are recorded before the drop.
        - The catch-up task is absent, done, or cancelled after socket.dropped.

    Raises:
        - AssertionError when the catch-up task remains active after the socket drops.
    """
    async def go():
        """
        Verify that closing the socket stops a failing catch-up task.

        Starts a harness with an invalid answers-owed payload, waits for three catch-up failures, then closes the server connection.

        Ensures:
            - The catch-up task is cleared, done, or cancelled after the socket drops.
            - The test harness is shut down cleanly.

        Raises:
            - AssertionError when the catch-up task remains active after the socket drops.
        """
        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "wrong": [] } ) ] }
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.catch_up_failed" ) ) >= 3 )
        await lupin.opened[ 0 ].close()                                                      # the server closes it
        await wait_until( lambda: harness.of( "socket.dropped" ) )
        task = harness.socket.catch_up_task
        assert task is None or task.done() or task.cancelled()
        await harness.finish()
    run( go() )


def test_the_catch_up_does_not_hold_the_receive_loop( tmp_path ):
    """
    Verify that a failing catch-up request does not block incoming socket frames.

    The catch-up endpoint returns HTTP 500 while the connection delivers a frame.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The harness receives the incoming frame before catch-up succeeds.
        - No socket.caught_up event is recorded.

    Raises:
        - AssertionError when a socket.caught_up event is recorded.
    """
    async def go():
        """
        Verify socket.caught_up is not emitted when answers-owed returns HTTP 500.

        Starts a harness with one held connection that delivers one frame.

        Ensures:
            - No socket.caught_up events are recorded after the frame arrives.
            - The harness finishes cleanly.

        Raises:
            - AssertionError when any socket.caught_up event is emitted.
        """
        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( 500, None ) ] }          # never answers
        lupin   = FakeLupin( [ FakeConnection( [ { "type": "x", "n": 1 } ], end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( harness.frames ) == 1 )
        assert harness.of( "socket.caught_up" ) == []
        await harness.finish()
    run( go() )


# ---- one socket for each persona, held by the host ----------------------------------------------------------------------------------

def test_the_set_holds_one_socket_for_each_persona_and_ends_it_at_a_dismissal( tmp_path ):
    """
    Verify PersonaSockets holds one socket per persona and removes it on end.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Duplicate start calls for the same persona return False.
        - Each persona connects to its prefixed queue URL and is marked held.
        - Ending a persona removes only its socket and returns False if called again.
        - Closing clears all remaining sockets without emitting socket.dropped events.

    Raises:
        - AssertionError when any socket lifecycle or event check fails.
    """
    async def go():
        """
        Verify persona socket start, end, and close lifecycle behavior.

        Ensures:
            - Duplicate starts and duplicate ends return False.
            - Ending one socket leaves other sockets held.
            - Closing clears all sockets without emitting socket.dropped events.

        Raises:
            - AssertionError when a lifecycle or event check fails.
        """
        lupin = FakeLupin( [ FakeConnection( end="hold" ), FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        sockets = PersonaSockets( harness.collaborators )
        assert sockets.start( "aaaa0001", None ) is True and sockets.start( "aaaa0001", None ) is False and sockets.start( "bbbb0002", None ) is True
        await wait_until( lambda: len( lupin.opened ) == 2 )
        assert sockets.is_held( "aaaa0001" ) and sockets.is_held( "bbbb0002" )
        assert sorted( lupin.addresses ) == [ f"ws://lupin.test/ws/queue/{LISTENER_PREFIX}aaaa0001", f"ws://lupin.test/ws/queue/{LISTENER_PREFIX}bbbb0002" ]
        assert await sockets.end( "aaaa0001" ) is True and await sockets.end( "aaaa0001" ) is False
        assert not sockets.is_held( "aaaa0001" ) and sockets.is_held( "bbbb0002" )
        await sockets.close()
        assert not sockets.sockets
        assert harness.of( "socket.dropped" ) == []                                             # ending a socket is not a drop
    run( go() )


def build_kit( tmp_path, lupin ):
    """
    Build a persona host test kit with socket stand-ins enabled.

    Configures a sender timeout, state key, sign-in section, Lupin config file, and socket stand-ins on the host's fakes.

    Ensures:
        - returns a Kit whose host uses lupin's send, sleep, and connect stand-ins
        - writes a Lupin config file under tmp_path/home/.lupin/config

    Raises:
        - nothing
    """
    from uhw_kernel.tests.test_persona_host import Kit
    kit = Kit( tmp_path )
    kit.host.sender_timeout_seconds = 3
    kit.host.state.connection.url   = "http://lupin.test"
    kit.host.state.key              = KEY
    kit.host.state.owner_address    = "owner@example.org"
    kit.host.state.values[ SIGN_IN_SECTION ] = "lupin"
    ( tmp_path / "home" / ".lupin" ).mkdir( parents=True )
    ( tmp_path / "home" / ".lupin" / "config" ).write_text( f"[lupin]\nemail = {ADDRESS}\npassword = {PASSWORD}\n" )
    kit.host.socket_stand_ins       = { "send": lupin.send, "sleep": lupin.sleep, "connect": lupin.connect }
    return kit


def test_a_spawned_row_and_an_adopted_row_each_hold_a_socket_and_a_dismissal_ends_one( tmp_path ):
    """
    Verify spawned and adopted personas each hold a socket and dismissal closes only one.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Both the spawned and adopted personas hold open sockets after setup.
        - Dismissing the spawned persona closes its socket while keeping the adopted socket open.
        - All sockets, child processes, and sessions are cleaned up before returning.

    Raises:
        - AssertionError when any socket state or HTTP status check fails.
    """
    import os
    import subprocess
    import sys
    import yaml
    from uhw_kernel.manifest import fill_template, parse_manifest, write_rendered_manifest
    from uhw_kernel.registry import PersonaRow
    from uhw_kernel.tests.test_persona_host import FIXTURE
    from uhw_kernel.tests.test_session import ENGINE

    async def go():
        """
        Verify socket lifecycle across persona spawn, adoption, and dismissal.

        Ensures:
            - Spawning and adopting each open and hold a persona socket.
            - Dismissing the spawned persona releases only its socket while the adopted socket stays held.
            - Sockets and the engine subprocess are cleaned up before returning.

        Raises:
            - AssertionError when any socket state check or HTTP status assertion fails.
        """
        lupin = FakeLupin( [ FakeConnection( end="hold" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        kit   = build_kit( tmp_path, lupin )
        async with kit.client() as client:
            spawned = await kit.spawn( client )
            await kit.finish()
            assert kit.host.sockets.is_held( spawned )                                         # a spawn, once its row is ready
            adopted   = "aaaa0001"
            directory = tmp_path / "trees" / "main" / adopted
            directory.mkdir( parents=True )
            row = PersonaRow( adopted, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state="idle", conversation_id="c0ffee01" )
            kit.registry.rows[ adopted ] = row
            manifest = fill_template( parse_manifest( FIXTURE.read_text() ), adopted, "default", row.sender_id )
            write_rendered_manifest( kit.host.get_persona_directory( adopted ), manifest )
            engine = subprocess.Popen( [ sys.executable, ENGINE, "--input-format", "stream-json", "--conversation", "c0ffee01" ], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, cwd=str( directory ), start_new_session=True )
            kit.registry.update_row( adopted, { "process_id": engine.pid } )
            names = { f"persona-{adopted}-{end}": os.dup( stream.fileno() ) for end, stream in ( ( "in", engine.stdin ), ( "out", engine.stdout ), ( "err", engine.stderr ) ) }
            try:
                assert await kit.host.adopt( kit.registry.get_row( adopted ), names ) is True
                assert kit.host.sockets.is_held( adopted )                                     # an adoption at serve
                await wait_until( lambda: len( lupin.opened ) == 2 )
                reply = await client.delete( f"/personas/{spawned}" )
                assert reply.status_code == 202
                await kit.finish()
                assert not kit.host.sockets.is_held( spawned ) and kit.host.sockets.is_held( adopted )      # ended at a dismissal, and only that one
            finally:
                await kit.host.close_sockets()
                engine.kill(); engine.wait()
                await kit.host.stop_session( kit.registry.get_row( adopted ), "test" )
                await asyncio.sleep( 0.1 )
    run( go() )


def test_every_row_not_closed_holds_a_socket_once_the_kernel_serves( tmp_path ):
    """
    Verify that non-closed persona rows hold a socket while closed rows hold none.

    Hibernated and idle rows each start one socket and stay idempotent on repeat calls. Closed rows are skipped and refused by name.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Hibernated and idle rows hold one socket each, and closed rows hold none.
        - Calling `start_open_sockets` a second time opens no additional sockets.
        - Calling `start_socket` on a closed row returns False.

    Raises:
        - nothing
    """
    from uhw_kernel.registry import PersonaRow

    async def go():
        """
        Verify open persona sockets start once and closed rows are refused.

        Ensures:
            - Hibernated and idle personas each start and hold a single socket.
            - Closed personas are skipped by bulk startup and refused by direct start.
            - All host sockets are closed before returning.

        Raises:
            - AssertionError when socket startup or connection count checks fail.
        """
        lupin = FakeLupin( [ FakeConnection( end="hold" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        kit   = build_kit( tmp_path, lupin )
        rows  = { "aaaa0001": "hibernated", "aaaa0002": "idle", "aaaa0003": "closed" }
        for persona_id, state in rows.items():
            kit.registry.rows[ persona_id ] = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", f"agy@default.deepily.ai#{persona_id}",
                                                          str( tmp_path ), state=state )
        try:
            assert sorted( kit.host.start_open_sockets() ) == [ "aaaa0001", "aaaa0002" ]
            assert [ persona_id for persona_id in rows if kit.host.sockets.is_held( persona_id ) ] == [ "aaaa0001", "aaaa0002" ]
            assert kit.host.start_open_sockets() == []                                              # held once: a second call starts none
            assert kit.host.start_socket( kit.registry.get_row( "aaaa0003" ) ) is False             # a closed row is refused by name too
            await wait_until( lambda: len( lupin.opened ) == 2 )
        finally:
            await kit.host.close_sockets()
    run( go() )


def test_a_caught_up_direct_message_wakes_an_idle_persona_and_the_engine_runs_the_turn( tmp_path ):
    """
    Verify that a caught-up DM wakes an idle persona and deduplicates repeats.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Catch-up delivers the new DM, runs one engine turn, and records the message ID.
        - Re-delivering the same DM via pull and live paths records inbox.duplicate events.

    Raises:
        - AssertionError when the turn, ledger entry, or duplicate records do not match.
    """
    async def go():
        """
        Verify catch-up DM delivery and duplicate detection on pull and live paths.

        Ensures:
            - Seeds the DM cursor on initial connect and delivers one pulled message on catch-up.
            - Records inbox.duplicate for a repeated message arriving via both pull and live delivery.
            - Closes sockets and stops all persona sessions before returning.

        Raises:
            - AssertionError when the ledger misses the pulled message or duplicate records do not match.
        """
        lupin = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ],
                                                               "/api/dm/list": [ ( 200, { "messages": [] } ) ] } )
        kit   = build_kit( tmp_path, lupin )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            await wait_until( lambda: session.collaborators.inbox.ledger.dm_cursor is not None )           # the first connect seeded the cursor
            lupin.routes[ "/api/dm/list" ] = [ ( 200, { "messages": [ dm_item( 1, to=persona_id ) ] } ) ]
            turns = session.turn_id
            await kit.host.sockets.sockets[ persona_id ][ 0 ].run_catch_up()
            await wait_until( lambda: session.turn_id == turns + 1 and session.state.value == "idle" )
            assert session.collaborators.inbox.ledger.has_seen( "m-0001" )                                     # written to the engine, then recorded
            inbox, seen, write = session.collaborators.inbox, [], session.collaborators.inbox.write_record
            inbox.write_record = lambda kind, data, turn_id=None: ( seen.append( ( kind, data ) ), write( kind, data, turn_id ) )[ 1 ]
            from uhw_kernel.events import InboundMessage
            again = InboundMessage( persona_id, "m-0001", "dm", None, "hello 1", False, time.time() )
            await kit.host.deliver_pulled( persona_id, again )                                       # the same message again, as the catch-up hands it over
            await kit.host.deliver( kit.registry.get_row( persona_id ), again )                      # and as a live one arrives
            assert seen == [ ( "inbox.duplicate", { "notification_id": "m-0001", "via": "pull" } ), ( "inbox.duplicate", { "notification_id": "m-0001", "via": "live" } ) ]
            await kit.host.close_sockets()
            await kit.stop_all()
    run( go() )


def test_a_host_with_no_sender_time_limit_holds_no_socket( tmp_path ):
    """
    Verify that a host without a sender timeout holds no sockets and sends no requests.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - kit.host.sockets remains None after spawning and stopping a persona.
        - FakeLupin receives no requests during the session.

    Raises:
        - AssertionError when sockets are allocated or requests are sent.
    """
    async def go():
        """
        Verify spawning and stopping a persona leaves no sockets or requests.

        Runs a persona lifecycle with sender_timeout_seconds set to None.

        Ensures:
            - kit.host.sockets is None after the client exits
            - lupin.requests is empty after the client exits

        Raises:
            - AssertionError when sockets remain or requests were recorded
        """
        lupin = FakeLupin( [], signed_in() )
        kit   = build_kit( tmp_path, lupin )
        kit.host.sender_timeout_seconds = None
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.stop_all()
        assert kit.host.sockets is None and lupin.requests == []
    run( go() )


def test_the_hosts_frame_method_hands_the_frame_to_the_delivery_module_and_gives_back_its_word( tmp_path, monkeypatch ):
    """
    Verify that the host delegates frame delivery and returns the module's result.

    Requires:
        - `tmp_path` is a writable pytest temporary directory.
        - `monkeypatch` is a pytest fixture.

    Ensures:
        - `kit.host.deliver_frame` forwards arguments to `frame_delivery.deliver_frame` and returns its value.
        - After undoing the monkeypatch, `kit.host.deliver_frame` returns `None`.

    Raises:
        - AssertionError when delegation, return values, or the default placeholder behavior fail.
    """
    async def go():
        """
        Verify that `kit.host.deliver_frame` delegates to `frame_delivery.deliver_frame`.

        Ensures:
            - `kit.host.deliver_frame` returns the stubbed result and forwards all arguments when patched.
            - `kit.host.deliver_frame` returns `None` after the monkeypatch is undone.

        Raises:
            - AssertionError when a delivery result or recorded call does not match expectations.
        """
        from uhw_kernel import frame_delivery
        calls = []

        async def delivered( host, persona_id, event_type, event_data ):
            """
            Record a delivery call and return the "taken" status.

            Ensures:
                - Appends `(host, persona_id, event_type, event_data)` to `calls`.
                - Returns `"taken"`.

            Raises:
                - nothing
            """
            calls.append( ( host, persona_id, event_type, event_data ) )
            return "taken"

        monkeypatch.setattr( frame_delivery, "deliver_frame", delivered )
        kit = build_kit( tmp_path, FakeLupin() )
        assert await kit.host.deliver_frame( PERSONA, "x", { "type": "x" } ) == "taken" and calls == [ ( kit.host, PERSONA, "x", { "type": "x" } ) ]
        monkeypatch.undo()
        assert await kit.host.deliver_frame( PERSONA, "x", { "type": "x" } ) is None             # the placeholder
    run( go() )


# ---- the reader's count for each frame kind (stage 2 E2b) -------------------------------------------------------------------------

def test_a_frame_passed_over_raises_its_kinds_count_by_one( tmp_path ):
    """
    Verify the reader counts each frame under its kind, whether taken or passed over.

    Feeds a persona's own reply (kind `task`, passed over), a second one, and an answer frame to `handle_event`.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - `frame_kinds[ "task" ]` is 1 after the first passed-over frame and 2 after the second
        - `frame_kinds[ "answer" ]` is 1 after the answer frame, whose delivery raised
        - `PersonaSockets.count_sockets` carries the same counts as `frame_kinds`

    Raises:
        - AssertionError when a count differs
    """
    reply  = { "notification": { "job_id": PERSONA, "type": "task", "message": "my own reply" } }

    async def deliver( persona_id, event_type, event_data ):
        """Raise on an answer frame, so the count is shown not to depend on delivery."""
        if event_type == "notification_responded": raise RuntimeError( "fault" )

    async def go():
        """Ensures: the three frames handled, and the counts asserted after each."""
        harness = Harness( tmp_path, FakeLupin( [], signed_in() ), deliver=deliver )
        await harness.socket.handle_event( "notification_queue_update", reply )
        assert harness.socket.frame_kinds == { "task": 1 }
        await harness.socket.handle_event( "notification_queue_update", reply )
        assert harness.socket.frame_kinds == { "task": 2 }
        await harness.socket.handle_event( "notification_responded", { "notification_id": "n1", "response_value": "yes" } )
        assert harness.socket.frame_kinds == { "task": 2, "answer": 1 }
        sockets         = PersonaSockets( harness.collaborators )
        sockets.sockets = { PERSONA: ( harness.socket, None ) }
        assert sockets.count_sockets()[ "frame_kinds" ] == { "task": 2, "answer": 1 }
    run( go() )


def test_the_wait_draws_from_the_reconnect_bounds_and_matches_the_old_schedule_for_attempts_one_to_twelve():
    """
    Verify the reconnect wait keeps the old schedule for attempts 1 to 12.

    Ensures:
        - at the bottom of the draw the delay is the lower bound, at the top the upper bound, each equal to the old formula's
        - the old formula is `min( initial * factor ** min( attempt, 16 ), maximum )` with a downward jitter of half

    Raises:
        - AssertionError when a bound differs from the old schedule for any attempt from 1 to 12
    """
    listener = PersonaSocket( PERSONA, None, types.SimpleNamespace( url="http://lupin.test", read_credentials=None, gate=None, sleep=None, connect=None ) )
    for attempt in range( 1, 13 ):
        old_base = min( 1.0 * 2.0 ** min( attempt, 16 ), 10.0 )
        listener._attempt = attempt
        with unittest.mock.patch( "uhw_kernel.lupin_listener.random.uniform", lambda low, high: low ):
            assert listener._get_next_delay() == old_base * 0.5
        with unittest.mock.patch( "uhw_kernel.lupin_listener.random.uniform", lambda low, high: high ):
            assert listener._get_next_delay() == old_base
