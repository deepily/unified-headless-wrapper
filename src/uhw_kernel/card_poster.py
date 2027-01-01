"""
Post kernel cards to Lupin and record undelivered outcomes.

`CardPoster.post_card` is the single writer for all human-facing cards from manager advice, persona alerts, and account lapse notices. It builds requests with `card_post.build_card_request`, sends them via `lupin_sender.send_request_in_thread`, and checks replies with `card_post.is_posted`. A card succeeds only when Lupin returns HTTP 200 to 299 with `delivered` true. Any other outcome writes one `advice.undelivered` record with `http_status` and `status` fields, and never retries. Cards received before `begin_serving` wait in `pending` until serving starts. If `timeout_seconds` is None, serving never starts and `abandon_pending` logs each held card as undelivered at shutdown. `post_card` never raises or blocks, and schedules delivery on the kernel event loop from any thread. This module imports nothing from `lupin`.
"""

import asyncio
import sys

from uhw_kernel.card_post import build_card_request, is_posted
from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.manager_advice import UNDELIVERED, build_undelivered_fields

POST_METHOD       = "POST"
CARD_CHANNEL      = "card"
NOT_POSTED_ERROR  = "not posted before the kernel stopped: the shared sender's time limit is not named"
LOOP_CLOSED_ERROR = "not posted: the kernel's event loop had closed"
CUT_SHORT_ERROR   = "not posted before the kernel stopped: the stop's wait for its cards ran out"


class CardPoster:
    """
    The one card writer of a kernel.

    `pending` holds `( card, context )` for each card handed over before `begin_serving`.
    """

    def __init__( self, lupin_url, owner_address, key, pending, send=send_request_in_thread ):
        """
        Initialize a card poster that holds cards until `begin_serving` is called.

        Requires:
            - `lupin_url` is the kernel lupin URL.
            - `owner_address` is the value returned by `card_post.read_owner_address`.
            - `key` is the fleet key.
            - `pending` is the `state.pending_cards` list from startup.
            - `send` is `lupin_sender.send_request_in_thread` or a callable accepting `(address, headers, method, timeout_seconds)`.

        Ensures:
            - Every card is held on `pending` until `begin_serving` is called.

        Raises:
            - nothing
        """
        self.lupin_url       = lupin_url
        self.owner_address   = owner_address
        self.key             = key
        self.pending         = pending
        self.send            = send
        self.timeout_seconds = None
        self.write_record    = None
        self.loop            = None
        self.tasks           = set()
        self.contexts        = {}           # task -> the context of the card it posts, for a post the stop abandons

    @property
    def serving( self ):
        """
        Ensures:
            - returns True once `begin_serving` has run: cards go straight to the post
        """
        return self.loop is not None

    def post_card( self, card, *, persona_id=None, level=None, word=None, on_posted=None ):
        """
        Hand one card to the human. The writer each card source is given.

        Requires:
            - card is what `manager_advice.build_human_card` returns, or a card of the same three fields
            - persona_id, level and word are what the source knows of the card (the advice's three; None where it has none)
            - on_posted, when given, takes no argument

        Ensures:
            - on_posted is called once Lupin has accepted the card, and never otherwise
            - before `begin_serving`: ( card, context ) is appended to `pending` and nothing is sent
            - once serving: one post of the card is scheduled on the kernel's event loop, from that loop or from any other thread
            - once serving, a card handed over after the kernel's loop has closed is not sent: one `advice.undelivered` is written, or, where the log is closed too, one line on standard error
            - raises nothing and waits for nothing
        """
        context = { "persona_id": persona_id, "level": level, "word": word }
        if on_posted is not None: context[ "on_posted" ] = on_posted
        if not self.serving:
            self.pending.append( ( card, context ) )
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self.loop: self.schedule_post( card, context )
        else:
            try:
                self.loop.call_soon_threadsafe( self.schedule_post, card, context )
            except RuntimeError:                                          # `Event loop is closed`: the kernel has stopped
                self.write_undelivered( self.write_record, context, None, None, LOOP_CLOSED_ERROR )

    def begin_serving( self, write_record, timeout_seconds ):
        """
        Start serving pending and future cards from the kernel's event loop.

        Requires:
            - Called from the kernel's running event loop.
            - write_record(kind, data) writes to the kernel's log.
            - timeout_seconds is a positive number for the shared sender's time limit, or None when unset.

        Ensures:
            - When timeout_seconds is None, cards stay on pending, nothing posts, and returns False.
            - Otherwise, posts every pending card once in order, clears pending, and returns True.
            - After returning True, every later card is posted immediately.

        Raises:
            - nothing
        """
        if timeout_seconds is None: return False
        self.write_record    = write_record
        self.timeout_seconds = timeout_seconds
        self.loop            = asyncio.get_running_loop()
        held = list( self.pending )
        self.pending.clear()
        for card, context in held: self.schedule_post( card, context )
        return True

    def schedule_post( self, card, context ):
        """
        Requires:
            - called on the kernel's event loop, once serving

        Ensures:
            - one task posts the card; it is held in `tasks` until it ends
        """
        task = self.loop.create_task( self.deliver( card, context ) )
        self.tasks.add( task )
        self.contexts[ task ] = context
        task.add_done_callback( self.forget_task )

    def forget_task( self, task ):
        """
        Ensures:
            - the ended task is dropped from `tasks` and `contexts`
        """
        self.tasks.discard( task )
        self.contexts.pop( task, None )

    async def deliver( self, card, context ):
        """
        Post one card and count it.

        Requires:
            - serving; context holds the source's persona_id, level and word

        Ensures:
            - a card the request cannot be built for (a field missing, blank or extra) is not sent
            - returns True when Lupin answered from 200 to 299 with `delivered` true; otherwise writes one `advice.undelivered` and
              returns False
            - raises nothing; the card is never sent again
        """
        try:
            address, headers = build_card_request( self.lupin_url, card, self.owner_address, self.key )
        except ValueError as error:
            self.write_undelivered( self.write_record, context, None, None, str( error ) )
            return False
        try:
            status, reply = await self.send( address, headers, POST_METHOD, self.timeout_seconds )
        except Exception as error:                                        # the sender never raises; a stand-in might
            self.write_undelivered( self.write_record, context, None, None, f"{type( error ).__name__}: {error}" )
            return False
        if is_posted( status, reply ):
            try:
                if "on_posted" in context: context[ "on_posted" ]()
            except OSError as error:                                      # the card was said; what follows it failed
                print( f"card posted, what follows it failed: persona {context[ 'persona_id' ]}, {type( error ).__name__}", file=sys.stderr )
            return True
        word = reply.get( "status" ) if isinstance( reply, dict ) else None
        self.write_undelivered( self.write_record, context, status, word, "no answer" if status is None else f"not delivered: {word or status}" )
        return False

    def write_undelivered( self, write_record, context, http_status, status, error ):
        """
        Write one advice.undelivered record for a card to the kernel log.

        Requires:
            - write_record(kind, data) writes to the kernel log.
            - context holds persona_id, level, and word.
            - http_status is Lupin's status code or None.
            - status is Lupin's status word or None.

        Ensures:
            - Writes one `advice.undelivered` record with persona_id, level, word, channel set to "card", error, http_status, and status.
            - The card's message is never written.
            - Where the log can no longer be written (`write_record` raises `RuntimeError`: the log is closed, or no loop is running), the card is dropped with one line on standard error.

        Raises:
            - nothing
        """
        fields = build_undelivered_fields( context[ "persona_id" ], context[ "level" ], context[ "word" ], CARD_CHANNEL, error )
        try:
            write_record( UNDELIVERED, { **fields, "http_status": http_status, "status": status } )
        except RuntimeError as refusal:
            print( f"card dropped, the log cannot be written ({refusal}): persona {context[ 'persona_id' ]}, level {context[ 'level' ]}, word {context[ 'word' ]}, {error}", file=sys.stderr )

    def abandon_pending( self, write_record ):
        """
        Abandon every card not yet posted; the kernel's stop calls it after its bounded wait.

        Requires:
            - write_record( kind, data ) writes to the kernel's log, still open

        Ensures:
            - each card still on `pending` (none once serving; every card while the time limit is not named) writes one
              `advice.undelivered`, and `pending` is emptied
            - each post still under way (the stop's wait ran out) writes one `advice.undelivered` and is cancelled; it is never sent again
            - returns how many cards were abandoned, of both kinds
        """
        held = list( self.pending )
        self.pending.clear()
        for card, context in held: self.write_undelivered( write_record, context, None, None, NOT_POSTED_ERROR )
        under_way = [ task for task in list( self.tasks ) if not task.done() ]
        for task in under_way:
            self.write_undelivered( write_record, self.contexts[ task ], None, None, CUT_SHORT_ERROR )
            task.cancel()
        return len( held ) + len( under_way )

    async def wait_for_posts( self, limit_seconds=None ):
        """
        Wait until every scheduled post has ended, or until the limit.

        Requires:
            - limit_seconds is None (no limit: in tests) or the seconds the kernel's stop may wait, `get_stop_card_wait_seconds`

        Ensures:
            - with no limit, returns once every post scheduled so far has ended
            - with a limit, returns once they have ended or the limit has passed, whichever is first; a post still under way is left
              for `abandon_pending`

        Raises:
            - nothing
        """
        if limit_seconds is None:
            while self.tasks: await asyncio.gather( *list( self.tasks ), return_exceptions=True )
            return
        deadline = self.loop.time() + limit_seconds if self.loop is not None else None
        while self.tasks and deadline is not None:
            left = deadline - self.loop.time()
            if left <= 0: return
            await asyncio.wait( list( self.tasks ), timeout=left )
