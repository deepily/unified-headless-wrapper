"""
Async WebSocket listener for Lupin's event queue.

Connects to Lupin's WebSocket, signs in, subscribes to events, and dispatches each event to a callback. Reconnects indefinitely with capped, jittered backoff. Holds no address or password; reads credentials on each sign-in, posts through the shared sender, and coordinates refusals through `SignInGate`. Omits sign-in addresses and tokens from log output. Only `lupin_compat.py` imports this module.
"""

import asyncio
import json
import random
from urllib.parse import quote

import websockets

from uhw_kernel.lupin_listener_figures import ( RECONNECT_BACKOFF_FACTOR, RECONNECT_INITIAL_DELAY, RECONNECT_JITTER_FRACTION,
                                                RECONNECT_MAX_DELAY )
from uhw_kernel.socket_sign_in import ACCEPTED, classify_sign_in_answer

EXPONENT_LIMIT = 16        # 2.0 ** 16 is far past RECONNECT_MAX_DELAY / RECONNECT_INITIAL_DELAY: the cap is reached long before


def build_socket_address( url, session_id ):
    """
    Build the WebSocket queue address for a listener session.

    Requires:
        - `url` is `kernel lupin url`, an http or https address
        - `session_id` is the listener's name

    Ensures:
        - returns the WebSocket address of that session's queue: `ws://` for http, `wss://` for https

    Raises:
        - nothing
    """
    base = url.rstrip( "/" )
    base = "wss://" + base[ len( "https://" ): ] if base.startswith( "https://" ) else "ws://" + base[ len( "http://" ): ]
    return f"{base}/ws/queue/{quote( session_id )}"


class BaseWebSocketListener:
    """
    Async WebSocket client that signs in, subscribes to events, and dispatches them.

    Each received event goes to the on_event callback.

    Requires:
        - session_id is a non-empty string
        - on_event is an async callable accepting ( event_type, event_data )
        - subscribed_events is a non-empty list of event type strings
        - url is `kernel lupin url`
        - read_credentials() returns ( ( address, password ), None ) or ( None, sentence ): `socket_sign_in.read_sign_in` on the file
        - send( address, body ) is an awaitable returning ( status, reply ): one POST with a JSON body, never raising
        - gate is the kernel's `SignInGate`

    Ensures:
        - Maintains persistent connection with keep-alive ping/pong
        - Reconnects with exponential backoff on disconnection, for ever
        - Calls on_event for every received WebSocket message
    """

    # Subclass override point: log prefix for all messages
    LOG_PREFIX = "[Listener]"

    def __init__( self, session_id, on_event, subscribed_events, url, read_credentials, send, gate, debug=False, verbose=False,
                  connect=websockets.connect, sleep=asyncio.sleep ):
        """
        Store listener parameters without opening a connection.

        The connect and sleep callables are injectable for tests.

        Ensures:
            - Connection parameters are stored without holding an address or password.
            - No network connection is opened until run() is called.

        Raises:
            - nothing
        """
        self.session_id        = session_id
        self.on_event          = on_event
        self.subscribed_events = subscribed_events
        self.url               = url
        self.read_credentials  = read_credentials
        self.send              = send
        self.gate              = gate
        self.debug             = debug
        self.verbose           = verbose
        self._connect          = connect
        self._sleep            = sleep

        self._socket    = None
        self._running   = False
        self._connected = False
        self._attempt   = 0
        self._user_id   = None
        self._token     = None

    @property
    def is_connected( self ):
        """Whether the WebSocket is currently connected and authenticated."""
        return self._connected

    @property
    def authorization( self ):
        """The `Bearer <jwt>` this listener last signed in with, or None before its first sign-in."""
        return self._token

    async def _on_connected( self ):
        """
        Hook fired once per successful connect, after auth_success and before the receive loop.

        The default does nothing. A subclass overrides it to run catch-up on connect.
        """
        pass

    async def _handle_sign_in_refusal( self, http_status ):
        """
        Hook fired once for a run of refusals when `gate` closes.

        The default implementation does nothing.

        Raises:
            - nothing
        """
        pass

    def _get_next_delay( self ):
        """
        Seconds to wait before the next reconnect attempt.

        Backoff is exponential and capped. Jitter is downward only, so listeners dropped by one bounce do not all retry together
        against /auth/login. Jitter never lengthens a wait, so `RECONNECT_MAX_DELAY` stays a real maximum.

        Requires:
            - self._attempt has already been incremented for this retry

        Ensures:
            - returns a float in ( 0, RECONNECT_MAX_DELAY ]
            - never exceeds RECONNECT_MAX_DELAY, jitter included
            - grows exponentially until it reaches the cap, and stays there for any number of attempts
        """
        base = min( RECONNECT_INITIAL_DELAY * ( RECONNECT_BACKOFF_FACTOR ** min( self._attempt, EXPONENT_LIMIT ) ), RECONNECT_MAX_DELAY )
        return base * random.uniform( 1.0 - RECONNECT_JITTER_FRACTION, 1.0 )

    def _log( self, message ):
        """
        Print one listener line; a subclass overrides it to route lines to a log.

        Requires:
            - message is a string and holds no address, password or token

        Ensures:
            - writes message to stdout; never raises
        """
        print( message, flush=True )

    async def run( self ):
        """
        Start the listener with automatic reconnection.

        Ensures:
            - Connects, authenticates, and enters receive loop
            - Reconnects with exponential backoff on disconnection, with no limit of attempts
            - Returns cleanly when stop() is called
            - Every reconnect decision is emitted through _log
        """
        self._running = True
        self._attempt = 0

        while self._running:
            try:
                await self._connect_and_listen()
                # Clean exit means stop() was called
                if not self._running:
                    break
                # Connection dropped — reset for reconnect
                self._connected = False
                self._attempt += 1
                delay = self._get_next_delay()
                self._log( f"{self.LOG_PREFIX} Connection lost. Reconnecting in {delay:.1f}s (attempt {self._attempt})..." )
                await self._sleep( delay )

            except asyncio.CancelledError:
                break
            except Exception as problem:
                self._connected = False
                self._attempt += 1
                delay = self._get_next_delay()
                self._log( f"{self.LOG_PREFIX} Error: {problem}. Reconnecting in {delay:.1f}s (attempt {self._attempt})..." )
                await self._sleep( delay )

    async def stop( self ):
        """
        Gracefully stop the listener.

        Ensures:
            - Sets running flag to False
            - Closes WebSocket connection if open
        """
        self._running   = False
        self._connected = False
        if self._socket:
            await self._socket.close()

    async def _login( self ):
        """
        Sign in through the kernel's shared sender and return the access token.

        Requires:
            - the credentials file is read here, at each sign-in, and its password is held in no field

        Ensures:
            - returns the token string when Lupin accepts the sign-in
            - returns None when the gate is closed (nothing is sent), the file cannot give a sign-in, or Lupin does not accept it;
              a refusal (401, 403, 429) closes the gate and is told once to `_handle_sign_in_refusal`
            - no line printed or sentence formed holds the address, the password or the token: a status at most
        """
        if not self.gate.may_try(): return None
        credentials, sentence = self.read_credentials()
        if credentials is None:
            print( f"{self.LOG_PREFIX} {sentence}" )
            return None
        address, password = credentials
        status, reply     = await self.send( f"{self.url.rstrip( '/' )}/auth/login", { "email": address, "password": password } )
        del address, password
        tokens  = reply.get( "tokens" ) if isinstance( reply, dict ) else None
        token   = tokens.get( "access_token" ) if isinstance( tokens, dict ) else None
        token   = token if isinstance( token, str ) and token else None
        outcome = classify_sign_in_answer( status, token is not None )
        if self.gate.note_answer( outcome, status ): await self._handle_sign_in_refusal( status )
        if outcome == ACCEPTED: return token
        print( f"{self.LOG_PREFIX} Login failed: {status}" )
        return None

    async def _connect_and_listen( self ):
        """
        Single connection lifecycle: connect, auth, subscribe, receive loop.

        Requires:
            - self._running is True

        Ensures:
            - Signs in to obtain a token (a fresh one at each connect, which handles token expiry)
            - Authenticates the WebSocket with the Bearer token
            - Subscribes to configured events
            - Dispatches events to on_event callback
            - Responds to sys_ping with sys_pong (keep-alive)
            - Returns on disconnection or stop()
        """
        access_token = await self._login()
        if access_token is None:
            print( f"{self.LOG_PREFIX} Authentication failed -- cannot obtain a token" )
            return

        address = build_socket_address( self.url, self.session_id )

        if self.debug: print( f"{self.LOG_PREFIX} Connecting to {address}..." )

        async with self._connect( address ) as socket:
            self._socket = socket

            # Send auth message with the token
            self._token  = f"Bearer {access_token}"
            auth_message = {
                "type"              : "auth_request",
                "token"             : self._token,
                "session_id"        : self.session_id,
                "subscribed_events" : self.subscribed_events
            }
            await socket.send( json.dumps( auth_message ) )

            # Wait for auth response
            auth_response = await asyncio.wait_for( socket.recv(), timeout=10.0 )
            auth_data     = json.loads( auth_response )

            if auth_data.get( "type" ) == "auth_success":
                self._connected = True
                self._attempt   = 0  # Reset backoff on successful connect
                self._user_id   = auth_data.get( "user_id", "unknown" )

                print( "" )
                print( "  " + "-" * 54 )
                print( "  Authenticated" )
                print( "  " + "-" * 54 )
                print( f"  User ID    : {self._user_id}" )
                print( f"  Session ID : {self.session_id}" )
                print( "  " + "-" * 54 )
                print( "" )

                if self.debug and self.verbose:
                    print( f"{self.LOG_PREFIX} Auth response: {json.dumps( auth_data, indent=2 )}" )
            elif auth_data.get( "type" ) == "auth_error":
                print( f"{self.LOG_PREFIX} Authentication failed: {auth_data.get( 'message', 'unknown error' )}" )
                return
            else:
                print( f"{self.LOG_PREFIX} Unexpected auth response: {auth_data}" )
                return

            # Connect hook: fires on EVERY connect edge (a respawn after a bounce IS a first connect)
            await self._on_connected()

            # Receive loop
            async for message in socket:
                if not self._running:
                    break

                try:
                    data       = json.loads( message )
                    event_type = data.get( "type", "unknown" )

                    # Handle ping/pong keep-alive
                    if event_type == "sys_ping":
                        pong = { "type": "sys_pong" }
                        await socket.send( json.dumps( pong ) )
                        if self.verbose: print( f"{self.LOG_PREFIX} Pong sent" )
                        continue

                    # Dispatch to callback
                    await self.on_event( event_type, data )

                except json.JSONDecodeError as problem:
                    print( f"{self.LOG_PREFIX} Invalid JSON received: {problem}" )
                except Exception as problem:
                    self._log( f"{self.LOG_PREFIX} Error handling message: {problem}" )
