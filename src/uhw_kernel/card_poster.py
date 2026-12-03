"""
card_poster.py: the card's post (D4 of the plan of stage 2, phase 4, Section D).

Every card the kernel hands the human goes through `CardPoster.post_card( card )`, the one writer the four card sources are
handed: the manager advice (`manager_advice.advise_manager`, and the kill report that reaches the human through it), the
persona host's alerts (`persona_host.post_alert_of`) and the engine account's lapse card (`engine_account_host.AccountMonitor`).
The request is built by `card_post.build_card_request`, sent by the shared sender (D7, `lupin_sender.send_request_in_thread`)
and read by `card_post.is_posted`: a card counts as posted only when Lupin answers from 200 to 299 and says `delivered` is true
(row 175, ruling 1). Any other outcome, no answer included, writes one `advice.undelivered` and nothing is sent again.

The backlog (row 216, ruling 12): a card handed over before the kernel serves is held on `pending`, the start's
`state.pending_cards`; `begin_serving` posts each of them once, and from then the list stays empty, every card going straight to
the post. While the shared sender's time limit is not named (`sender_timeout_seconds` None, the plan's "Lupin's side", row 5),
the kernel does not begin serving cards and nothing posts.

`post_card` never raises and never blocks: it schedules the post on the kernel's event loop, from that loop or from a worker
thread (the meter's poll runs in one). A manager's block is written by `advise_manager` before the card is handed over, so a card
that fails takes nothing from the block.

Nothing from lupin is imported.
"""

import asyncio

from uhw_kernel.card_post import build_card_request, is_posted
from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.manager_advice import UNDELIVERED

POST_METHOD = "POST"
CARD_CHANNEL = "card"


class CardPoster:
    """The one card writer of a kernel. `pending` holds the cards handed over before `begin_serving`."""

    def __init__( self, lupin_url, owner_address, key, pending, send=send_request_in_thread ):
        """
        Requires:
            - lupin_url is `kernel lupin url`; owner_address what `card_post.read_owner_address` returned; key the fleet key
            - pending is the start's `state.pending_cards`, a list the start's own writers may already hold cards on
            - send is `lupin_sender.send_request_in_thread` or a stand-in with its arguments ( address, headers, method, timeout_seconds )

        Ensures:
            - a poster that holds every card on `pending` until `begin_serving` is called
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

    @property
    def serving( self ):
        """
        Ensures:
            - returns True once `begin_serving` has run: cards go straight to the post
        """
        return self.loop is not None

    def post_card( self, card ):
        """
        Hand one card to the human. The writer each card source is given.

        Requires:
            - card is what `manager_advice.build_human_card` returns, or a card of the same three fields

        Ensures:
            - before `begin_serving`: the card is appended to `pending` and nothing is sent
            - once serving: one post of the card is scheduled on the kernel's event loop, from that loop or from any other thread
            - raises nothing and waits for nothing
        """
        if not self.serving:
            self.pending.append( card )
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self.loop: self.schedule_post( card )
        else: self.loop.call_soon_threadsafe( self.schedule_post, card )

    def begin_serving( self, write_record, timeout_seconds ):
        """
        The serve step begins (row 216, ruling 12). Called from the kernel's event loop.

        Requires:
            - write_record( kind, data ) writes to the kernel's log
            - timeout_seconds is the shared sender's time limit, a positive number, or None while its setting is not named

        Ensures:
            - with timeout_seconds None: nothing changes, the cards stay on `pending` and nothing posts; returns False
            - otherwise every card on `pending` is posted once, in order, `pending` is emptied, and every later card goes straight
              to the post; returns True
        """
        if timeout_seconds is None: return False
        self.write_record    = write_record
        self.timeout_seconds = timeout_seconds
        self.loop            = asyncio.get_running_loop()
        held = list( self.pending )
        self.pending.clear()
        for card in held: self.schedule_post( card )
        return True

    def schedule_post( self, card ):
        """
        Requires:
            - called on the kernel's event loop, once serving

        Ensures:
            - one task posts the card; it is held in `tasks` until it ends
        """
        task = self.loop.create_task( self.deliver( card ) )
        self.tasks.add( task )
        task.add_done_callback( self.tasks.discard )

    async def deliver( self, card ):
        """
        Post one card and count it.

        Requires:
            - serving

        Ensures:
            - a card the request cannot be built for (a field missing, blank or extra) is not sent
            - returns True when Lupin answered from 200 to 299 with `delivered` true; otherwise writes one `advice.undelivered`
              { channel, type, priority, http_status, status, error } and returns False
            - raises nothing; the card is never sent again
        """
        try:
            address, headers = build_card_request( self.lupin_url, card, self.owner_address, self.key )
        except ValueError as error:
            self.write_undelivered( card, None, None, str( error ) )
            return False
        try:
            status, reply = await self.send( address, headers, POST_METHOD, self.timeout_seconds )
        except Exception as error:                                        # the sender never raises; a stand-in might
            self.write_undelivered( card, None, None, f"{type( error ).__name__}: {error}" )
            return False
        if is_posted( status, reply ): return True
        word = reply.get( "status" ) if isinstance( reply, dict ) else None
        self.write_undelivered( card, status, word, "no answer" if status is None else f"not delivered: {word or status}" )
        return False

    def write_undelivered( self, card, http_status, status, error ):
        """
        Requires:
            - card is the card that was not posted; http_status Lupin's status code or None; status Lupin's `status` word or None

        Ensures:
            - writes one `advice.undelivered` record holding the card's type and priority (never its message), the answer and the error
        """
        fields = card if isinstance( card, dict ) else {}
        self.write_record( UNDELIVERED, { "channel": CARD_CHANNEL, "type": fields.get( "type" ), "priority": fields.get( "priority" ),
                                          "http_status": http_status, "status": status, "error": error } )

    async def wait_for_posts( self ):
        """
        Ensures:
            - returns once every post scheduled so far has ended (the kernel's stop, and tests)
        """
        while self.tasks: await asyncio.gather( *list( self.tasks ), return_exceptions=True )
