"""
persona_socket.py: a persona's one WebSocket to Lupin, and the set of them the persona host holds (the plan of stage 2, Section E,
E1 and E4; the Phase 1 spec's amendments for rows 217, 210 and 212).

One `PersonaSocket` for each persona, all tasks of the kernel's one event loop: the listener name Lupin routes a persona's
messages to is `lupin_compat.LISTENER_PREFIX` and the persona's id. It is lupin's listener class, copied, with the kernel's sign-in:

  at each connect   the sign-in (`socket_sign_in`) through the shared sender; one `SignInGate` for every socket; a refusal closes the
                    gate, writes `socket.sign_in_refused` and posts one card to the human
  reconnect         the copied class's schedule, for ever; `socket.connected` at each accepted connect (`attempt`, `down_seconds`),
                    `socket.dropped` when a connection that was accepted ends (`reason`, `held_seconds`)
  catch-up          from the connect hook, as a task beside the receive loop, ended when the socket drops: the owed answers
                    (paged, the persona's own taken), the direct messages (asked for once), each request retried on
                    `get_retry_wait` until it answers, one `socket.catch_up_failed` for each failure, then `Inbox.catch_up`
                    and one `socket.caught_up`
  every frame       handed to `deliver( persona_id, event_type, event_data )`, whose failure is caught and written as one word

`PersonaSockets` holds them: `start` for a row the host adopts at serve and for a spawn once it is ready, `end` at a dismissal,
`close` at the kernel's stop. No record, line or card holds an address, a password, a token or a message's content.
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
from uhw_kernel.socket_sign_in import SUBSCRIBED_EVENTS, build_refusal_card

REFUSED_WORD = "sign_in_refused"          # the word of the refusal's card, as `post_card` takes it


@dataclass
class SocketCollaborators:
    """
    What every persona's socket is given, once, by the persona host.

    url, key              `kernel lupin url` and the fleet key; the key goes in a header and into no sentence
    timeout_seconds       `kernel lupin post timeout seconds`: bounds every request, the sign-in included
    section               `kernel lupin sign in section`, named in the refusal's card
    read_credentials()    `socket_sign_in.read_sign_in` on the file as it is now: ( ( address, password ), None ) or ( None, sentence )
    gate                  the kernel's one `SignInGate`
    write_record( persona_id, kind, data )   one record to the persona's log
    post_card( card, *, persona_id, level, word )   one card to the human
    get_inbox( persona_id )   the persona's `Inbox` as it is now, or None when it has no session
    deliver( persona_id, event_type, event_data )   awaitable: the frame's hand-off (`PersonaHost.deliver_frame`)
    deliver_pulled( persona_id, message )   awaitable: a caught-up message through the host's own delivery, as a live one goes (María, 2026-12-04)
    send                  awaitable( address, headers, method, timeout_seconds, body=None ) -> ( status, reply ); the shared sender's
    clock                 a monotonic clock: `time.monotonic()`; sleep awaitable( seconds ); both for tests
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
    """One persona's socket. Requires: voice_name is the persona's voice name, or None for a persona with no voice."""

    LOG_PREFIX = "[Socket]"

    def __init__( self, persona_id, voice_name, collaborators ):
        self.persona_id    = persona_id
        self.voice_name    = voice_name
        self.collab        = collaborators
        self.connects      = 0              # accepted connects of the kernel's run: the next `socket.connected`'s `attempt` less one
        self.dropped_at    = None           # when the last accepted connection ended, until the next one is accepted
        self.connected_at  = None           # when the current connection was accepted
        self.catch_up_task = None
        self.catch_up_owed = False          # this connect's catch-up found no session: it runs when one is built (`resume_catch_up`)
        options = {} if collaborators.connect is None else { "connect": collaborators.connect }
        super().__init__( LISTENER_PREFIX + persona_id, self.handle_event, list( SUBSCRIBED_EVENTS ), collaborators.url,
                          collaborators.read_credentials, self.send_sign_in, collaborators.gate, sleep=collaborators.sleep, **options )

    # ---------------------------------------------------------------- the copied class's seams

    async def send_sign_in( self, address, body ):
        """Ensures: one POST with a JSON body through the shared sender, bounded by the post timeout; ( status, reply ), never raising."""
        headers = { KEY_HEADER: self.collab.key, "Content-Type": "application/json" }
        return await self.collab.send( address, headers, "POST", self.collab.timeout_seconds, body=body )

    def write_socket_record( self, kind, **fields ):
        """Ensures: the record of a socket's life, its fields checked, goes to this persona's log; a failure to write it is not raised."""
        try:
            self.collab.write_record( self.persona_id, kind, build_socket_record( kind, **fields ) )
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: cannot write {kind}: {type( problem ).__name__}" )

    async def _handle_sign_in_refusal( self, http_status ):
        """Ensures: one `socket.sign_in_refused` and one card to the human (priority high, type alert); the card holds no address."""
        self.write_socket_record( "socket.sign_in_refused", http_status=http_status )
        try:
            self.collab.post_card( build_human_card( ALERT, build_refusal_card( self.collab.section, http_status ) ),
                                   persona_id=self.persona_id, level=ALERT, word=REFUSED_WORD )
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: cannot post the refusal's card: {type( problem ).__name__}" )

    async def handle_event( self, event_type, event_data ):
        """Ensures: the frame goes to `deliver`; anything it raises is logged as its class's name and the socket carries on."""
        try:
            await self.collab.deliver( self.persona_id, event_type, event_data )
        except Exception as problem:
            self._log( f"{self.LOG_PREFIX} {self.persona_id}: frame handler failed: {type( problem ).__name__}" )

    # ---------------------------------------------------------------- a connection's life

    async def _connect_and_listen( self ):
        """
        Ensures:
            - what the copied class does, then, whichever way the connection ends: its catch-up is ended, and when the connection had
              been accepted and the socket was not stopped, `socket.dropped` is written with `reason` (the exception's class name,
              or `closed`) and `held_seconds`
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
                held = self.collab.clock() - self.connected_at
                self.connected_at = None
                if self._running:
                    self.dropped_at = self.collab.clock()
                    self.write_socket_record( "socket.dropped", reason=reason, held_seconds=round( held, 1 ) )

    async def _on_connected( self ):
        """Ensures: `socket.connected` is written, and the catch-up begins as a task beside the receive loop."""
        now                = self.collab.clock()
        down               = None if self.dropped_at is None else round( now - self.dropped_at, 1 )
        self.connects     += 1
        self.connected_at  = now
        self.dropped_at    = None
        self.write_socket_record( "socket.connected", attempt=self.connects, down_seconds=down )
        self.catch_up_task = asyncio.ensure_future( self.run_catch_up() )

    def resume_catch_up( self ):
        """
        Requires: called on the kernel's event loop, once the persona has a session again
        Ensures : when this connect's catch-up was skipped for want of a session and the socket is connected, the catch-up is run
                  now, as a task; True when it was started. A persona woken after the kernel's start is thus caught up once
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
        Ensures:
            - the answers owed to this persona's voice name are fetched a page at a time and its own taken; the direct messages are asked
              for once unless the ledger holds no cursor; the two requests run together, each retried until it answers
            - each caught-up message goes through the host's delivery as a live one does (it wakes an idle persona, or queues behind a busy
              turn; the ledger stops a duplicate), the answers first; then one `socket.caught_up { answers, direct_messages, queued, cut }`
              where `queued` counts the messages that were new
            - a fault outside the requests is logged by its class's name and ends the catch-up; nothing is raised
        """
        try:
            inbox = self.collab.get_inbox( self.persona_id )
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
        Ensures:
            - each message the inbox has not seen and does not hold is handed to `deliver_pulled`; one that fails is logged by its class's
              name and the rest still go
            - returns how many were new
        """
        new = 0
        for message in messages:
            if inbox.ledger.has_seen( message.notification_id ) or any( held.notification_id == message.notification_id for held in inbox.queue ):
                with contextlib.suppress( Exception ): inbox.write_record( "inbox.duplicate", { "notification_id": message.notification_id, "via": "pull" } )
                continue
            new += 1
            try:
                await self.collab.deliver_pulled( self.persona_id, message )
            except Exception as problem:
                self._log( f"{self.LOG_PREFIX} {self.persona_id}: a caught-up message was not delivered: {type( problem ).__name__}" )
        return new

    async def ask( self, pull, build_request, read ):
        """
        Requires:
            - pull is `answers` or `direct_messages`; build_request() returns ( address, headers ); read( status, reply ) returns the
              result or None for a request that failed

        Ensures:
            - the request is sent until it answers; each failure writes one `socket.catch_up_failed` and waits `get_retry_wait`,
              shortened at random by up to half as the copied class's waits are
        """
        attempt = 0
        while True:
            attempt        += 1
            address, headers = build_request()
            status, reply   = await self.collab.send( address, headers, "GET", self.collab.timeout_seconds )
            result          = read( status, reply )
            if result is not None: return result
            self.write_socket_record( "socket.catch_up_failed", pull=pull, http_status=status, attempt=attempt )
            await self.collab.sleep( get_retry_wait( attempt ) * random.uniform( 1.0 - RECONNECT_JITTER_FRACTION, 1.0 ) )

    async def pull_answers( self, inbox ):
        """
        Ensures:
            - the persona's own answers as `InboundMessage`s; a persona with no voice name asks nothing; a page that is full is followed
              by the page after its last item's time, until a short page; an item that cannot be read is left
        """
        if not self.voice_name: return []
        taken, since = [], inbox.ledger.answers_cursor
        while True:
            items = await self.ask( "answers", lambda: build_answers_request( self.collab.url, self.voice_name, self.persona_id, since, self.collab.key ),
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
        Ensures:
            - returns ( the persona's direct messages as `InboundMessage`s, cut ), asked for once; with no ledger cursor nothing is
              asked ( [], False ), since `Inbox.catch_up` seeds the cursor
        """
        since = inbox.ledger.dm_cursor
        if since is None: return [], False
        items, cut = await self.ask( "direct_messages", lambda: build_direct_messages_request( self.collab.url, self.persona_id, since, self.collab.key ),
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
        self.collaborators = collaborators
        self.sockets       = {}             # persona_id -> ( PersonaSocket, its task )

    def is_held( self, persona_id ):
        """Ensures: True when the persona has a socket."""
        return persona_id in self.sockets

    def start( self, persona_id, voice_name ):
        """
        Requires: called on the kernel's event loop
        Ensures : the persona's socket runs as a task, for ever, until `end`; True when it was started, False when it was held already
        """
        if persona_id in self.sockets: return False
        socket = PersonaSocket( persona_id, voice_name, self.collaborators )
        self.sockets[ persona_id ] = ( socket, asyncio.ensure_future( socket.run() ) )
        return True

    def resume_catch_up( self, persona_id ):
        """Ensures: the persona's socket, if held, runs a catch-up it skipped for want of a session (`PersonaSocket.resume_catch_up`); True when one started."""
        held = self.sockets.get( persona_id )
        return held is not None and held[ 0 ].resume_catch_up()

    async def end( self, persona_id ):
        """Ensures: the persona's socket is closed and its task ended; True when it was held. Raises nothing."""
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
