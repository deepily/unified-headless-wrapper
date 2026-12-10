"""
WebSocket client for each persona's Lupin connection and the host's socket collection.

Each persona runs one `PersonaSocket` on the kernel's event loop, using `lupin_compat.LISTENER_PREFIX` plus its ID as the listener name.
Connections sign in through a shared `SignInGate`, log `socket.connected` and `socket.dropped`, and run a background catch-up task for answers and direct messages.
A sign-in refusal closes the gate, writes `socket.sign_in_refused`, and posts an alert card to the human.
Incoming frames are passed to `deliver`, and handler failures are caught and logged without stopping the socket.
`PersonaSockets` starts sockets for adopted or spawned personas, ends them on dismissal, and closes them at shutdown.
No record, log line, or card ever contains an address, password, token, or message content.
"""
import asyncio
import contextlib
import random
import time
from dataclasses import dataclass, field

from uhw_kernel.card_post import KEY_HEADER
from uhw_kernel.events import InboundMessage
from uhw_kernel.lupin_compat import LISTENER_PREFIX, RECONNECT_JITTER_FRACTION, BaseWebSocketListener
from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.manager_advice import ALERT, build_human_card
from uhw_kernel.socket_catch_up import ( build_answer_message, build_answers_request, build_direct_message, build_direct_messages_request,
                                         build_socket_record, get_next_cursor, get_retry_wait, read_answers, read_direct_messages,
                                         takes_answer )
from uhw_kernel.socket_frames import name_frame_kind
from uhw_kernel.socket_sign_in import SUBSCRIBED_EVENTS, build_refusal_card

REFUSED_WORD = "sign_in_refused"          # the word of the refusal's card, as `post_card` takes it


@dataclass
class SocketCollaborators:
    """
    Collaborators passed once to each persona socket by the persona host.

    `url` and `key` hold the Lupin URL and fleet key, which is sent only in headers.
    `timeout_seconds` bounds every request, including sign-in, and `section` names the sign-in section for refusal cards.
    `gate` is the kernel's `SignInGate`.
    `read_credentials()` returns `((address, password), None)` or `(None, sentence)`.
    `write_record(persona_id, kind, data)` logs a persona record, and `post_card(card, *, persona_id, level, word)` posts a card.
    `get_inbox(persona_id)` returns the persona's `Inbox` or `None` when it has no session.
    `deliver(persona_id, event_type, event_data)` and `deliver_pulled(persona_id, message)` are awaitables that hand live frames and caught-up messages to host delivery.
    `send(address, headers, method, timeout_seconds, body=None)` is an awaitable returning `(status, reply)`.
    `send`, `clock`, and `sleep` default to the shared sender, `time.monotonic`, and `asyncio.sleep`, and can be overridden in tests.
    """
    url              : str
    key              : str = field( repr=False )                # the fleet key: never in a repr, a traceback or an assertion's explanation
    timeout_seconds  : int
    section          : str
    read_credentials : object
    gate             : object
    write_record     : object
    post_card        : object
    get_inbox        : object
    deliver          : object
    deliver_pulled   : object
    send             : object = send_request_in_thread
    clock            : object = time.monotonic
    sleep            : object = asyncio.sleep
    connect          : object = None


class PersonaSocket( BaseWebSocketListener ):
    """
    Manage one persona's WebSocket connection, event delivery, and catch-up.

    Pass the persona's voice name as voice_name, or None when the persona has no voice.
    """

    LOG_PREFIX = "[Socket]"

    def __init__( self, persona_id, voice_name, collaborators ):
        """
        Initialize the persona socket and configure its base listener.

        Requires:
            - `collaborators` provides `url`, `read_credentials`, `gate`, `sleep`, and `connect`.

        Ensures:
            - Stores `persona_id`, `voice_name`, and `collaborators` on the instance.
            - Resets connection counters, timestamps, and catch-up state to their initial values.
            - Passes `LISTENER_PREFIX + persona_id`, `SUBSCRIBED_EVENTS`, and `collaborators.connect` when set to `super().__init__`.

        Raises:
            - nothing
        """
        self.persona_id    = persona_id
        self.voice_name    = voice_name
        self.collaborators = collaborators
        self.connects      = 0      # accepted connects of the kernel's run: the next `socket.connected`'s `attempt` less one
        self.dropped_at    = None   # when the last accepted connection ended, until the next one is accepted
        self.connected_at  = None   # when the current connection was accepted
        self.catch_up_task = None
        self.frame_kinds   = {}     # frames the reader has seen on this socket, by kind (`name_frame_kind`): taken or passed over
        self.catch_up_owed = False  # this connect's catch-up found no session: it runs when one is built (`resume_catch_up`)
        options = {} if collaborators.connect is None else { "connect": collaborators.connect }
        super().__init__( LISTENER_PREFIX + persona_id, self.handle_event, list( SUBSCRIBED_EVENTS ), collaborators.url,
                          collaborators.read_credentials, self.send_sign_in, collaborators.gate, sleep=collaborators.sleep, **options )

    # ---------------------------------------------------------------- the copied class's seams

    async def send_sign_in( self, address, body ):
        """
        Send a sign-in JSON POST through the shared sender.

        Ensures:
            - Sends one POST request with a JSON body, bounded by the post timeout.
            - Returns a (status, reply) pair.

        Raises:
            - nothing
        """
        headers = { KEY_HEADER: self.collaborators.key, "Content-Type": "application/json" }
        return await self.collaborators.send( address, headers, "POST", self.collaborators.timeout_seconds, body=body )

    def write_socket_record( self, kind, **fields ):
        """
        Build and write a socket lifecycle record to this persona's log.

        Ensures:
            - Validates fields via `build_socket_record` and writes the record to `self.collaborators`.
            - Logs any write or validation error instead of propagating it.

        Raises:
            - nothing
        """
        try:
            self.collaborators.write_record( self.persona_id, kind, build_socket_record( kind, **fields ) )
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: cannot write {kind}: {type( problem ).__name__}" )

    async def _handle_sign_in_refusal( self, http_status ):
        """
        Record a sign-in refusal and alert the human.

        Ensures:
            - Writes one `socket.sign_in_refused` record with the HTTP status.
            - Posts one high-priority alert card to the human without an address.
            - Logs the error type if posting the card fails.

        Raises:
            - nothing
        """
        self.write_socket_record( "socket.sign_in_refused", http_status=http_status )
        try:
            self.collaborators.post_card( build_human_card( ALERT, build_refusal_card( self.collaborators.section, http_status ) ),
                                   persona_id=self.persona_id, level=ALERT, word=REFUSED_WORD )
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: cannot post the refusal's card: {type( problem ).__name__}" )

    async def handle_event( self, event_type, event_data ):
        """
        Count an event frame under its kind, then forward it to `self.collaborators.deliver`.

        Ensures:
            - `self.frame_kinds` for the frame's kind (`name_frame_kind`) rises by one, whether the frame is taken or passed over.
            - The event is passed to `self.collaborators.deliver` with `self.persona_id`.
            - Any raised exception is logged by its class name without stopping the socket.

        Raises:
            - nothing
        """
        try:
            kind = name_frame_kind( event_type, event_data, [ self.persona_id ] )
            self.frame_kinds[ kind ] = self.frame_kinds.get( kind, 0 ) + 1
            await self.collaborators.deliver( self.persona_id, event_type, event_data )
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: frame handler failed: {type( problem ).__name__}" )

    # ---------------------------------------------------------------- a connection's life

    async def _connect_and_listen( self ):
        """
        Connect and listen via the parent class, recording drop telemetry on exit.

        Ensures:
            - Calls `self.end_catch_up()` when the connection ends for any reason.
            - Clears `self.connected_at` if a connection had been accepted.
            - Writes a `socket.dropped` record with `reason` and `held_seconds` if accepted and still running.
            - Uses the exception class name (or `closed`) as `reason`.

        Raises:
            - `asyncio.CancelledError` when the task is cancelled.
            - `Exception` when the parent connection loop fails.
        """
        reason = "closed"
        try:
            await super()._connect_and_listen()
        except asyncio.CancelledError:
            raise
        except Exception as problem:
            reason = type( problem ).__name__[ :40 ] or "error"
            raise
        finally:
            self.end_catch_up()
            if self.connected_at is not None:
                held = self.collaborators.clock() - self.connected_at
                self.connected_at = None
                if self._running:
                    self.dropped_at = self.collaborators.clock()
                    self.write_socket_record( "socket.dropped", reason=reason, held_seconds=round( held, 1 ) )

    async def _on_connected( self ):
        """
        Record a new connection and start the catch-up task.

        Ensures:
            - `self.connects` is incremented, `self.connected_at` is updated, and `self.dropped_at` is cleared.
            - A `socket.connected` record is written with the attempt count and downtime.
            - `self.catch_up_task` starts `self.run_catch_up()` beside the receive loop.

        Raises:
            - nothing
        """
        now                = self.collaborators.clock()
        down               = None if self.dropped_at is None else round( now - self.dropped_at, 1 )
        self.connects     += 1
        self.connected_at  = now
        self.dropped_at    = None
        self.write_socket_record( "socket.connected", attempt=self.connects, down_seconds=down )
        self.catch_up_task = asyncio.ensure_future( self.run_catch_up() )

    def resume_catch_up( self ):
        """
        Start a deferred catch-up task once the persona has a session again.

        A persona woken after the kernel starts is caught up once.

        Requires:
            - Called on the kernel's event loop.
            - The persona has an active session again.

        Ensures:
            - Schedules `run_catch_up` as a task if catch-up is owed and the socket is connected.
            - Clears `catch_up_owed` and returns True when the task is started.
            - Returns False if no catch-up is owed, the socket is disconnected, or a task is running.

        Raises:
            - nothing
        """
        if not self.catch_up_owed or self.connected_at is None: return False
        if self.catch_up_task is not None and not self.catch_up_task.done(): return False
        self.catch_up_owed = False
        self.catch_up_task = asyncio.ensure_future( self.run_catch_up() )
        return True

    def end_catch_up( self ):
        """Ensures: a catch-up still going is cancelled (the retrying ends when the socket drops)."""
        if self.catch_up_task is not None and not self.catch_up_task.done(): self.catch_up_task.cancel()
        self.catch_up_task = None

    # ---------------------------------------------------------------- the catch-up (row 212)

    async def run_catch_up( self ):
        """
        Pull and deliver missed answers and direct messages for this persona.

        Ensures:
            - If no inbox exists, sets `catch_up_owed`, records `socket.catch_up_failed`, and returns.
            - Answers and direct messages are fetched concurrently, with each request retried until it answers.
            - Seeds the ledger direct-message cursor when it is absent.
            - Caught-up messages are delivered through host delivery, answers first, deduplicated by the ledger.
            - Records one `socket.caught_up` event with counts of answers, direct messages, new queued messages, and cut status.
            - Non-cancellation exceptions are logged by class name and end the catch-up.

        Raises:
            - asyncio.CancelledError when the task is cancelled.
        """
        try:
            inbox = self.collaborators.get_inbox( self.persona_id )
            if inbox is None:                                              # no session yet (hibernated, a take-over that failed, a session being replaced): owed until one is built
                self.catch_up_owed = True
                self.write_socket_record( "socket.catch_up_failed", pull="answers", http_status=None, attempt=1 )
                return
            self.catch_up_owed = False
            ( answers, ( direct_messages, cut ) ) = await asyncio.gather( self.pull_answers( inbox ), self.pull_direct_messages( inbox ) )
            if inbox.ledger.dm_cursor is None: inbox.ledger.seed_dm_cursor()       # what `Inbox.catch_up` does first: nothing older is surfaced
            queued = await self.deliver_caught_up( inbox, answers + direct_messages )
            self.write_socket_record( "socket.caught_up", answers=len( answers ), direct_messages=len( direct_messages ), queued=queued, cut=cut )
        except asyncio.CancelledError:
            raise
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: catch-up failed: {type( problem ).__name__}" )

    async def deliver_caught_up( self, inbox, messages ):
        """
        Deliver unseen caught-up messages via the collaborator and return how many were new.

        Ensures:
            - Each message not seen or held by `inbox` is handed to `deliver_pulled`.
            - A delivery failure is logged by exception class name without stopping remaining messages.
            - Duplicate messages are recorded as `inbox.duplicate` with failures suppressed.
            - Returns the count of new messages.

        Raises:
            - nothing
        """
        new = 0
        for message in messages:
            if inbox.ledger.has_seen( message.notification_id ) or any( held.notification_id == message.notification_id for held in inbox.queue ):
                with contextlib.suppress( Exception ): inbox.write_record( "inbox.duplicate", { "notification_id": message.notification_id, "via": "pull" } )
                continue
            new += 1
            try:
                await self.collaborators.deliver_pulled( self.persona_id, message )
            except Exception as problem:
                self._log( f"{self.LOG_PREFIX} {self.persona_id}: a caught-up message was not delivered: {type( problem ).__name__}" )
        return new

    async def ask( self, pull, build_request, read ):
        """
        Send a GET request and retry with jittered backoff until it succeeds.

        Requires:
            - `pull` is `answers` or `direct_messages`.
            - `build_request()` returns `(address, headers)`.
            - `read(status, reply)` returns the result, or `None` when the request failed.

        Ensures:
            - Repeats the request until `read` returns a non-`None` result.
            - Each failed attempt writes one `socket.catch_up_failed` record.
            - Each failed attempt sleeps for `get_retry_wait(attempt)`, randomly shortened by up to `RECONNECT_JITTER_FRACTION`.

        Raises:
            - nothing
        """
        attempt = 0
        while True:
            attempt        += 1
            address, headers = build_request()
            status, reply   = await self.collaborators.send( address, headers, "GET", self.collaborators.timeout_seconds )
            result          = read( status, reply )
            if result is not None: return result
            self.write_socket_record( "socket.catch_up_failed", pull=pull, http_status=status, attempt=attempt )
            await self.collaborators.sleep( get_retry_wait( attempt ) * random.uniform( 1.0 - RECONNECT_JITTER_FRACTION, 1.0 ) )

    async def pull_answers( self, inbox ):
        """
        Fetch the persona's own answers as `InboundMessage` items.

        Ensures:
            - returns the persona's own answers as `InboundMessage` instances
            - returns an empty list without querying when the persona has no voice name
            - follows full pages using the next cursor until a short page or repeated cursor
            - skips any item that cannot be read

        Raises:
            - nothing
        """
        if not self.voice_name: return []
        taken, since = [], inbox.ledger.answers_cursor
        while True:
            items = await self.ask( "answers", lambda: build_answers_request( self.collaborators.url, self.voice_name, self.persona_id, since, self.collaborators.key ),
                                    read_answers )
            for item in items:
                if not takes_answer( item, self.persona_id ): continue
                try:
                    taken.append( InboundMessage( **build_answer_message( item, self.persona_id, inbox.zone ) ) )
                except ( ValueError, KeyError, TypeError ):
                    continue
            following = get_next_cursor( items )
            if following is None or following == since: return taken
            since = following

    async def pull_direct_messages( self, inbox ):
        """
        Fetch direct messages for the persona since the inbox cursor.

        Ensures:
            - queries once and returns `(messages, cut)` with `InboundMessage` items
            - returns `([], False)` without querying when the cursor is `None`, since `Inbox.catch_up` seeds it
            - skips malformed items that fail message construction

        Raises:
            - nothing
        """
        since = inbox.ledger.dm_cursor
        if since is None: return [], False
        items, cut = await self.ask( "direct_messages", lambda: build_direct_messages_request( self.collaborators.url, self.persona_id, since, self.collaborators.key ),
                                     lambda status, reply: read_direct_messages( status, reply, self.persona_id, inbox.zone ) )
        messages = []
        for item in items:
            try:
                messages.append( InboundMessage( **build_direct_message( item, self.persona_id, inbox.zone ) ) )
            except ( ValueError, KeyError, TypeError ):
                continue
        return messages, cut


class PersonaSockets:
    """The sockets of one kernel, one for each persona, held by the persona host."""

    def __init__( self, collaborators ):
        """
        Initialize the instance with collaborators and an empty socket map.

        Ensures:
            - `self.collaborators` holds the provided `collaborators`.
            - `self.sockets` is an empty dict mapping `persona_id` to `(PersonaSocket, task)` tuples.

        Raises:
            - nothing
        """
        self.collaborators = collaborators
        self.sockets       = {}             # persona_id -> ( PersonaSocket, its task )

    def is_held( self, persona_id ):
        """Ensures: True when the persona has a socket."""
        return persona_id in self.sockets

    def start( self, persona_id, voice_name ):
        """
        Start a persona's socket as a background task on the event loop.

        Requires:
            - Called on the kernel's event loop.

        Ensures:
            - The persona's socket runs as a task until `end` is called.
            - Returns True when started, or False when already held.

        Raises:
            - nothing
        """
        if persona_id in self.sockets: return False
        socket = PersonaSocket( persona_id, voice_name, self.collaborators )
        self.sockets[ persona_id ] = ( socket, asyncio.ensure_future( socket.run() ) )
        return True

    def count_sockets( self ):
        """
        Count this kernel's persona sockets for `/status`.

        Ensures:
            - returns `{ connected, total, frame_kinds }`: `total` the sockets held, `connected` those whose current connection was
              accepted (`connected_at` set), `frame_kinds` the sum over the sockets of the frames each reader has seen, by kind

        Raises:
            - nothing
        """
        connected = sum( 1 for socket, _ in self.sockets.values() if socket.connected_at is not None )
        kinds     = {}
        for socket, _ in self.sockets.values():
            for kind, count in socket.frame_kinds.items(): kinds[ kind ] = kinds.get( kind, 0 ) + count
        return { "connected": connected, "total": len( self.sockets ), "frame_kinds": kinds }

    def resume_catch_up( self, persona_id ):
        """
        Resume a skipped catch-up on the held socket for a persona.

        Ensures:
            - If a socket is held for `persona_id`, calls `PersonaSocket.resume_catch_up` to run a catch-up skipped for want of a session.
            - Returns True when a catch-up started, and False otherwise.

        Raises:
            - nothing
        """
        held = self.sockets.get( persona_id )
        return held is not None and held[ 0 ].resume_catch_up()

    async def end( self, persona_id ):
        """
        Close the persona's socket and end its task.

        Ensures:
            - The persona's socket is stopped and its catch-up is ended.
            - The persona's task is cancelled and awaited.
            - Returns True when the persona was held, and False otherwise.

        Raises:
            - nothing
        """
        held = self.sockets.pop( persona_id, None )
        if held is None: return False
        socket, task = held
        with contextlib.suppress( Exception ): await socket.stop()
        socket.end_catch_up()
        task.cancel()
        with contextlib.suppress( asyncio.CancelledError, Exception ): await task
        return True

    async def close( self ):
        """Ensures: every socket is ended (the kernel's stop)."""
        for persona_id in list( self.sockets ): await self.end( persona_id )
