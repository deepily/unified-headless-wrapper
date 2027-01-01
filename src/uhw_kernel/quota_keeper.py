"""
Connect the engine account to the turns: quota block, sign-in hold, reserve.

`engine_account.py` holds the pure account and `quota_turn.py` the pure acts and words.
A `QuotaKeeper` is the host's one keeper for its one engine account.
A session asks it what an error means and declares an exhausted allowance to it.
It asks it before a turn whether the turn may start.
It tells the human and the managers once for each allowance and block.
The host's pass asks it which held personas are due to return.
"""
import datetime

from uhw_kernel import engine_account, kernel_clock, quota_turn
from uhw_kernel.deferred_wake import DATED_FROM_DAYS, format_reset_time
from uhw_kernel.inbox import format_clock

BLOCKED_STATES = { quota_turn.QUOTA_HOLD: quota_turn.QUOTA_BLOCKED, "login": "login_held" }     # the held launch's cause to the row's state
LOGIN_HOLD     = "login"


class QuotaKeeper:
    """
    Keeps the account's blocks and tells of them.
    """

    def __init__( self, account, registry, clock, zone, read_policy, pool_names, host_name, reopen_card_min_minutes,
                  get_name, post_card, write_block, write_record, confirm_login ):
        """
        Initialise a keeper over one account.

        Requires:
            - account is an `engine_account.EngineAccount`; registry holds the persona rows; clock has `time()`
            - read_policy() returns the `QuotaPolicy` in force
            - pool_names maps pool keys to names in words
            - get_name( row ) returns a persona's display name
            - post_card( card ) posts one card; write_block( persona_id, block, wakes ) queues a manager's block
            - write_record( kind, data ) writes to the kernel's log
            - confirm_login() is awaitable, reads the meter once and returns True when the sign-in is good

        Ensures:
            - no episode of a block is known

        Raises:
            - nothing
        """
        self.account                 = account
        self.registry                = registry
        self.clock                   = clock
        self.zone                    = zone
        self.read_policy             = read_policy
        self.pool_names              = pool_names
        self.host_name               = host_name
        self.reopen_card_min_minutes = reopen_card_min_minutes
        self.get_name                = get_name
        self.post_card               = post_card
        self.write_block             = write_block
        self.write_record            = write_record
        self.confirm_login           = confirm_login
        self.episodes                = {}          # pool -> { since, waiting }
        self.on_block                = None        # () -> None, called when a block is declared: the host's pass shortens its wait

    # ------------------------------------------------------------------ words

    def find_pool( self, model ):
        """
        Find the allowance a model draws on.

        Ensures:
            - returns the pool the engine's lists give, else the model's own name as a pool key

        Raises:
            - nothing
        """
        return self.account.find_pool( model ) or engine_account.get_pool_key( model )

    def get_pool_words( self, pool ):
        """Ensures: the name used before "token buffet" for a pool."""
        return engine_account.get_pool_name( pool, self.account.group_names.get( pool ), self.pool_names )

    def get_moment( self, seconds ):
        """Ensures: epoch seconds as an aware datetime in the application's zone."""
        return kernel_clock.get_now( self.zone, seconds )

    def get_time_words( self, seconds ):
        """
        Write a time ahead or behind in words.

        Ensures:
            - returns "3:42 PM Thursday", with the month and day when the time is six or more days from now, either way

        Raises:
            - nothing
        """
        moment = self.get_moment( seconds )
        far    = abs( seconds - self.clock.time() ) >= DATED_FROM_DAYS * 86400
        return format_reset_time( moment, moment - datetime.timedelta( days=DATED_FROM_DAYS ) if far else moment )

    def get_clock_words( self ):
        """Ensures: the `HH:MM:SS` of a block's head."""
        return format_clock( self.clock.time(), self.zone, False )

    # ------------------------------------------------------------------ errors

    def classify( self, error_text, response="", saw_new_error_step=True ):
        """
        Class an error as the kernel acts on it.

        Ensures:
            - returns `( kind, reset_seconds )` of `engine_account.classify_error`, a reset under 60 seconds read as a rate limit

        Raises:
            - nothing
        """
        return quota_turn.apply_short_reset_rule( *engine_account.classify_error( error_text, response, saw_new_error_step ) )

    async def confirm_lapse( self ):
        """
        Read the meter once after a turn's sign-in error.

        Ensures:
            - returns True when the sign-in is lapsed

        Raises:
            - nothing
        """
        return not await self.confirm_login()

    def note_result( self, persona_id, model, kind ):
        """
        Count a bare 429 at a turn's result, or clear the count at a good turn.

        Requires:
            - kind is the error's class, or None for a successful turn

        Ensures:
            - returns the data of `engine.refused_repeat` at the second bare 429 in a row while the meter shows allowance, else None

        Raises:
            - nothing
        """
        if kind is None:
            self.account.note_good_turn( persona_id )
            return None
        if kind != "refused_429" or not self.account.note_refused_429( persona_id ): return None
        lowest    = self.account.get_lowest_bucket( self.find_pool( model ) )
        remaining = None if lowest is None else lowest.remaining_fraction
        if remaining is not None and remaining <= 0: return None
        return { "persona_id": persona_id, "count": self.account.bare_429_count[ persona_id ], "meter_remaining": remaining }

    # ------------------------------------------------------------------ the block

    def declare_exhaustion( self, persona_id, reset_seconds ):
        """
        Record an exhausted allowance met by one persona, and tell of it once for each block.

        Requires:
            - the persona's row exists; reset_seconds is the stated reset

        Ensures:
            - the account's pool is blocked until the reset, never shortened
            - `engine.quota_exhausted` is written; the first persona of a block also gives `engine.pool_blocked`, the pool's card
              and one line to each manager with a running report on the allowance
            - returns `{ blocked_pool, blocked_until, blocked_since }` for the persona's row

        Raises:
            - KeyError when there is no such row
        """
        now   = self.clock.time()
        row   = self.registry.get_row( persona_id )
        pool  = self.find_pool( row.model )
        fresh = self.account.get_pool_blocked_until( pool, now ) is None
        self.account.note_exhaustion( pool, reset_seconds, now )
        until = self.account.blocked_until[ pool ]
        self.write_record( "engine.quota_exhausted", { "persona_id": persona_id, "pool": pool, "reset_seconds": reset_seconds,
                                                       "reset_at": self.get_moment( now + reset_seconds ).isoformat() } )
        if fresh or pool not in self.episodes:
            self.episodes[ pool ] = { "since": now, "waiting": 1 }
            self.tell_block( pool, until )
        else:
            self.episodes[ pool ][ "waiting" ] += 1
        if self.on_block is not None: self.on_block()
        return { "blocked_pool": pool, "blocked_until": until, "blocked_since": now }

    def list_roster( self ):
        """
        List the registry's rows in the form the quota's words read.

        Ensures:
            - returns `{ name, state, pool, manager }` in roster order, `manager` an id
        """
        return [ { "name": self.get_name( row ), "state": row.state, "pool": self.find_pool( row.model ), "manager": row.manager_id }
                 for row in self.registry.list_rows() ]

    def tell_block( self, pool, until ):
        """
        Write `engine.pool_blocked`, post the pool's card and queue each manager's line.

        Ensures:
            - the card counts every running persona on the allowance; a manager with no such report is sent nothing
            - a failed delivery writes `advice.undelivered` and goes on

        Raises:
            - nothing
        """
        roster, words, reset = self.list_roster(), self.get_pool_words( pool ), self.get_time_words( until )
        self.write_record( "engine.pool_blocked", { "pool": pool, "until": self.get_moment( until ).isoformat(),
                                                    "waiting": self.episodes[ pool ][ "waiting" ], "blocked_seconds": int( until - self.clock.time() ) } )
        self.try_card( quota_turn.build_pool_blocked_card( words, self.host_name, reset, self.zone.key, len( quota_turn.list_waiting( roster, pool ) ) ) )
        for manager_id, names in quota_turn.group_waiting_reports( roster, pool ).items():
            try:
                self.write_block( manager_id, quota_turn.build_manager_quota_block( self.get_clock_words(), words, reset, names ), False )
            except Exception as error:
                self.write_record( "advice.undelivered", { "persona_id": manager_id, "channel": "block", "error": f"{type( error ).__name__}: {error}" } )

    def try_card( self, card ):
        """Ensures: the card is handed to the writer; a failure writes `advice.undelivered`."""
        try:
            self.post_card( card )
        except Exception as error:
            self.write_record( "advice.undelivered", { "channel": "card", "error": f"{type( error ).__name__}: {error}" } )

    def restore_blocks( self ):
        """
        Take back the blocks the registry's rows hold, after a start of the kernel.

        Ensures:
            - each `quota_blocked` row's pool is blocked in the account until its time, and its episode known; nothing is told again

        Raises:
            - nothing
        """
        for row in self.registry.list_rows():
            if row.state != quota_turn.QUOTA_BLOCKED or row.blocked_pool is None: continue
            self.account.blocked_until[ row.blocked_pool ] = max( self.account.blocked_until.get( row.blocked_pool, 0 ), row.blocked_until )
            episode = self.episodes.setdefault( row.blocked_pool, { "since": row.blocked_since, "waiting": 0 } )
            episode[ "waiting" ] += 1
            episode[ "since" ]    = min( episode[ "since" ], row.blocked_since )

    def reopen_due_pools( self ):
        """
        Reopen every pool whose block has ended.

        Ensures:
            - one `engine.pool_reopened` for each, and one low card when the block lasted `reopen card min minutes` or more

        Raises:
            - nothing
        """
        now = self.clock.time()
        for pool, episode in list( self.episodes.items() ):
            until = self.account.blocked_until.get( pool, 0 )
            if not quota_turn.is_quota_hold_due( until, now ): continue
            del self.episodes[ pool ]
            self.account.blocked_until.pop( pool, None )
            blocked = until - episode[ "since" ]
            self.write_record( "engine.pool_reopened", { "pool": pool, "until": self.get_moment( until ).isoformat(), "waiting": episode[ "waiting" ],
                                                        "blocked_seconds": int( blocked ) } )
            if blocked >= self.reopen_card_min_minutes * 60:
                self.try_card( quota_turn.build_pool_reopened_card( self.get_pool_words( pool ), self.host_name, self.get_time_words( episode[ "since" ] ) ) )

    def get_next_reset( self ):
        """Ensures: the epoch seconds of the earliest block's end, or None when none is known."""
        ends = [ self.account.blocked_until[ pool ] for pool in self.episodes if pool in self.account.blocked_until ]
        return min( ends ) if ends else None

    # ------------------------------------------------------------------ before a turn

    def gate( self, role, model ):
        """
        Decide whether a persona of this role and model may start a turn now.

        Ensures:
            - returns `engine_account.gate_turn`'s `( decision, reason )`

        Raises:
            - nothing
        """
        return engine_account.gate_turn( self.account, self.read_policy(), role, model, self.clock.time() )

    # ------------------------------------------------------------------ the lines that reopen a turn

    def build_restored_block( self, state, since, pool, interrupted ):
        """
        Build the block that reopens a held persona's turn.

        Requires:
            - state is the row's held state; since is when the hold began; interrupted is the stopped messages' text, or None

        Ensures:
            - returns the quota's line or the sign-in's, with the stopped message when a turn was cut

        Raises:
            - nothing
        """
        if state == quota_turn.QUOTA_BLOCKED:
            return quota_turn.build_quota_restored_block( self.get_clock_words(), self.get_pool_words( pool ), self.get_time_words( since ), interrupted )
        return quota_turn.build_sign_in_restored_block( self.get_clock_words(), self.get_time_words( since ), interrupted )

    def is_hold_over( self, row ):
        """
        Say whether a held row may return.

        Ensures:
            - a `quota_blocked` row returns at its time, a `login_held` row once the sign-in is good

        Raises:
            - nothing
        """
        if row.state == quota_turn.QUOTA_BLOCKED: return quota_turn.is_quota_hold_due( row.blocked_until or 0, self.clock.time() )
        if row.state == BLOCKED_STATES[ LOGIN_HOLD ]: return self.account.login == "ok"
        return False
