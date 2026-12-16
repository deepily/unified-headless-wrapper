"""
The turn-end policy's connection: one judge for each persona.

The persona's session and the host's pass share it. `turn_end.py` holds the pure rule. A `TurnEndJudge` reads the owed set,
the row's hold and the switches. It writes the record, sends the poke and posts the idle card. It also keeps the persona's
episode: the tick's cap, the unproductive pokes and the last decision. It outlives a session, so a woken persona keeps its cap.
"""
import asyncio
import hashlib
import inspect
import uuid
from collections import Counter
from dataclasses import dataclass

from uhw_kernel import kernel_clock, manager_advice, turn_end
from uhw_kernel.events import InboundMessage

MANAGER_ROLES = ( "chief_of_staff", "manager" )
WORKER_ROLES  = ( "author", "implementer", "reviewer", "tester" )
HELD_STATES   = ( "quota_blocked", "login_held" )


@dataclass( frozen=True )
class TurnEndSettings:
    """
    The kernel's `kernel turn end …` settings, one field for each key.
    """
    pokes_enabled        : bool
    poke_cap             : int
    recheck_seconds      : int
    stalled_after_pokes  : int
    verify_after_seconds : int
    hold_maximum_seconds : int
    idle_card_enabled    : bool
    goal_line_enabled    : bool
    goal_line_manager    : str
    goal_line_worker     : str
    goal_line_default    : str


def build_turn_end_settings( values ):
    """
    Build the turn-end settings from the kernel's settings values.

    Requires:
        - values is what `read_kernel_settings` returned

    Ensures:
        - returns a TurnEndSettings holding the eleven `kernel turn end …` values

    Raises:
        - KeyError when a key is missing
    """
    return TurnEndSettings( *( values[ f"kernel turn end {words}" ] for words in (
        "pokes", "poke cap", "recheck seconds", "stalled after pokes", "verify after seconds", "hold max seconds",
        "idle card", "goal line", "goal line manager", "goal line worker", "goal line default" ) ) )


def select_goal_line( settings, role ):
    """
    Select the goal line that ends a poke to a persona of a role.

    Ensures:
        - returns `( line, version )`: the manager's, worker's or default line and the first eight hex characters of its SHA-256
        - returns `( "", None )` when `kernel turn end goal line` is off

    Raises:
        - nothing
    """
    if not settings.goal_line_enabled: return "", None
    if role in MANAGER_ROLES: line = settings.goal_line_manager
    elif role in WORKER_ROLES: line = settings.goal_line_worker
    else: line = settings.goal_line_default
    return line, hashlib.sha256( line.encode( "utf-8" ) ).hexdigest()[ :8 ]


class TurnEndJudge:
    """
    The turn-end policy of one persona, connected to the kernel.
    """

    def __init__( self, persona_id, settings, clock, zone, read_row, write_row, read_owed_rows, read_setting, get_name,
                  post_card, write_block, write_record ):
        """
        Initialise a judge with an empty episode.

        Requires:
            - settings is a TurnEndSettings; clock has `time()`; zone is the application's ZoneInfo
            - read_row() returns the persona's registry row; write_row( fields ) updates it
            - read_owed_rows( persona_key ) is awaitable and returns the owed rows, or None when the store gave none
            - read_setting( key, default ) returns the persona's setting in force
            - get_name() returns the persona's display name
            - post_card, write_block and write_record are the writers `manager_advice` takes

        Ensures:
            - no tick has been decided and no poke sent

        Raises:
            - nothing
        """
        self.persona_id     = persona_id
        self.settings       = settings
        self.clock          = clock
        self.zone           = zone
        self.read_row       = read_row
        self.write_row      = write_row
        self.read_owed_rows = read_owed_rows
        self.read_setting   = read_setting
        self.get_name       = get_name
        self.post_card      = post_card
        self.write_block    = write_block
        self.write_record   = write_record
        self.lock           = asyncio.Lock()
        self.decided_at     = None
        self.reset_episode()

    def reset_episode( self ):
        """
        Forget the episode's pokes, at a real message or a changed store.

        Ensures:
            - the tick's cap, the run of unproductive pokes and the awaited progress check are cleared

        Raises:
            - nothing
        """
        self.tick_began_at   = None
        self.pokes_this_tick = 0
        self.poke_history    = []
        self.poked_signature = None
        self.progress_owed   = False

    def is_recheck_due( self ):
        """
        Say whether `kernel turn end recheck seconds` have passed since the last decision.

        Ensures:
            - the first look of a persona never judged starts the clock and returns False

        Raises:
            - nothing
        """
        now = self.clock.time()
        if self.decided_at is None:
            self.decided_at = now
            return False
        return now - self.decided_at >= self.settings.recheck_seconds

    async def judge_turn_end( self, record, send_poke, is_still_idle ):
        """
        Judge the persona once and act on the outcome.

        Requires:
            - record( kind, data ) writes one record of the persona, and may be awaitable
            - send_poke( message ) is awaitable, delivers the poke to the persona, and returns False when it dropped it
            - is_still_idle() is True while the persona is idle with an empty queue

        Ensures:
            - nothing happens unless the persona is still idle before and after the store is read: a message arriving meanwhile drops the poke
            - a poke writes `turn_end.poke`, the tick's cap `turn_end.cap_reached`, pokes off `turn_end.poke_suppressed`,
              and every other outcome `turn_end.verdict`
            - a settled outcome posts the idle card when the row owes one, and clears the debt

        Raises:
            - whatever send_poke or record raises
        """
        async with self.lock:
            if not is_still_idle(): return
            task_rows = await self.read_owed_rows( self.read_row().voice_persona )
            if not is_still_idle(): return
            row  = self.read_row()
            if row.state in HELD_STATES: return                                  # a held persona is not poked
            now  = self.clock.time()
            self.decided_at = now
            await self.assess_progress( row, task_rows, record )
            row     = self.read_row()
            verdict = turn_end.evaluate_owed( task_rows, [], [], None, now, self.settings.verify_after_seconds )   # Phase 1: no reports, tickets or look-in
            hold    = turn_end.read_hold( row.hold )
            if self.tick_began_at is None or now - self.tick_began_at >= self.settings.recheck_seconds:
                self.tick_began_at, self.pokes_this_tick = None, 0
            state = turn_end.TurnEndState( queue_length=0, verdict=verdict, hold=hold, pokes_this_tick=self.pokes_this_tick, now=now,
                                           pokes_enabled=bool( self.read_setting( "turn_end.pokes", self.settings.pokes_enabled ) ),
                                           poke_cap=self.settings.poke_cap )
            decision = turn_end.decide_turn_end( state )
            kinds    = sorted( { item.kind for item in decision.uncovered } )
            if decision.outcome == turn_end.POKE:
                await self.send( decision, row, hold, now, task_rows, kinds, record, send_poke )
                return
            if decision.outcome == turn_end.CAP_REACHED:
                self.write_row( { "owed": len( decision.uncovered ) } )
                if "suppressed" in decision.log:
                    await write( record, "turn_end.poke_suppressed", { "owed": len( decision.uncovered ), "kinds": kinds, "reason": decision.log[ "suppressed" ] } )
                else:
                    await write( record, "turn_end.cap_reached", { "owed": len( decision.uncovered ), "kinds": kinds } )
                return
            if decision.outcome != turn_end.UNKNOWN: self.write_row( { "owed": 0 } )
            await write( record, "turn_end.verdict", { "outcome": decision.outcome, "counts": dict( Counter( item.kind for item in verdict.items ) ),
                                                       "unknown": verdict.unknown, "hold": hold.reason if turn_end.is_hold_live( hold, now ) else None } )
            await self.settle( decision.outcome, verdict, hold, record )

    async def send( self, decision, row, hold, now, task_rows, kinds, record, send_poke ):
        """
        Send one poke block as the persona's next turn and count it.

        Ensures:
            - one `kernel` message holding the block is delivered, and `turn_end.poke` written
            - the tick's count, the row's `pokes_this_episode` and `owed` move
            - a dropped poke counts for nothing, writes no record, and is judged again at the next look

        Raises:
            - whatever send_poke raises
        """
        live          = turn_end.is_hold_live( hold, now )
        line, version = select_goal_line( self.settings, row.role )
        clock_words   = kernel_clock.get_now( self.zone, now ).strftime( "%H:%M:%S" )
        block         = turn_end.render_poke_block( clock_words, decision.uncovered, goal_line=line, hold=hold if live else None )
        before        = ( self.tick_began_at, self.pokes_this_tick, self.poked_signature, self.progress_owed )
        if self.tick_began_at is None: self.tick_began_at = now
        self.pokes_this_tick += 1
        self.poked_signature  = build_signature( task_rows )
        self.progress_owed    = True
        episode               = row.pokes_this_episode + 1
        self.write_row( { "owed": len( decision.uncovered ), "pokes_this_episode": episode } )
        message = InboundMessage( self.persona_id, f"kernel-{uuid.uuid4().hex[ :8 ]}", "kernel", None, block, False, now )
        if await send_poke( message ) is False:
            self.tick_began_at, self.pokes_this_tick, self.poked_signature, self.progress_owed = before
            self.write_row( { "pokes_this_episode": episode - 1 } )
            self.decided_at = now - self.settings.recheck_seconds
            return
        await write( record, "turn_end.poke", { "owed": len( decision.uncovered ), "kinds": kinds, "hold_overridden": live,
                                                "goal_line_version": version, "tick": episode } )

    async def assess_progress( self, row, task_rows, record ):
        """
        Compare the owed set with the one the last poke named, and mark or clear `stalled`.

        Ensures:
            - a changed owed set clears `stalled` and the run of pokes
            - an unchanged one counts the last poke as unproductive, once; `kernel turn end stalled after pokes` of them in a row
              set the row's `stalled`, write `turn_end.stalled` and tell the manager once, or the human when there is no manager
            - a store that gave nothing changes nothing

        Raises:
            - nothing
        """
        if task_rows is None or self.poked_signature is None: return
        if build_signature( task_rows ) != self.poked_signature:
            self.poke_history, self.poked_signature, self.progress_owed = [], None, False
            if row.stalled: self.write_row( { "stalled": False } )
            return
        if not self.progress_owed: return
        self.progress_owed = False
        self.poke_history.append( { "progress": False } )
        if row.stalled or not turn_end.is_stalled( self.poke_history, self.settings.stalled_after_pokes ): return
        self.write_row( { "stalled": True } )
        await write( record, "turn_end.stalled", { "owed": len( task_rows ), "pokes": len( self.poke_history ) } )
        self.tell_stalled( row, len( task_rows ) )

    def tell_stalled( self, row, owed ):
        """
        Tell the manager, or the human when there is none, that a persona is stalled.

        Ensures:
            - a persona with a manager queues the report block for it without waking it
            - one with none posts one low card
            - a failed delivery writes `advice.undelivered` and nothing more

        Raises:
            - nothing
        """
        clock_words = kernel_clock.get_now( self.zone, self.clock.time() ).strftime( "%H:%M:%S" )
        try:
            if row.manager_id is not None:
                self.write_block( row.manager_id, turn_end.render_idle_report_block( clock_words, self.persona_id, owed, stalled=True ), False )
                return
            message = f"{self.get_name()} is stalled: {self.settings.stalled_after_pokes} pokes with no change in the task store."
            self.post_card( { "message": message, "priority": turn_end.CARD_PRIORITY, "type": turn_end.CARD_TYPE },
                            persona_id=self.persona_id, level=manager_advice.INFO, word="stalled" )
        except Exception as error:                                           # a line that cannot be told never stops the judging
            self.write_record( manager_advice.UNDELIVERED,
                               manager_advice.build_undelivered_fields( self.persona_id, manager_advice.INFO, "stalled", "block" if row.manager_id else "card", error ) )

    async def settle( self, outcome, verdict, hold, record ):
        """
        Post the idle card a person is owed, once, when the persona settles.

        Ensures:
            - `turn_end.idle_card { outcome }` is written for each card posted
            - the row's `idle_card_due` is cleared at a settled outcome, whether or not the post succeeds

        Raises:
            - nothing
        """
        due      = self.read_row().idle_card_due
        decision = turn_end.decide_idle_card( outcome, due, self.settings.idle_card_enabled )
        if decision.idle_card_due == due: return
        self.write_row( { "idle_card_due": decision.idle_card_due } )
        if not decision.post: return
        card = turn_end.render_idle_card( self.get_name(), outcome, len( verdict.items ), hold.reason if hold is not None else "" )
        try:
            self.post_card( card, persona_id=self.persona_id, level=manager_advice.INFO, word="idle" )
        except Exception as error:
            self.write_record( manager_advice.UNDELIVERED,
                               manager_advice.build_undelivered_fields( self.persona_id, manager_advice.INFO, "idle", "card", error ) )
        await write( record, "turn_end.idle_card", { "outcome": outcome } )


def build_signature( task_rows ):
    """
    Build what a change of the task store is told by.

    Ensures:
        - returns the sorted `( id, status )` pairs of the owed rows

    Raises:
        - KeyError when a row has no id
    """
    return tuple( sorted( ( row[ "id" ], row.get( "status", "" ) ) for row in task_rows ) )


async def write( record, kind, data ):
    """
    Write one record through a writer that may or may not be awaitable.

    Ensures:
        - record( kind, data ) is called, and its result awaited when it is awaitable

    Raises:
        - whatever record raises
    """
    result = record( kind, data )
    if inspect.isawaitable( result ): await result
