"""
Pure turn-end policy for owed-work checks, holds, decisions, and poke rendering.

Uses only the standard library and never reads files. The kernel wires these functions to
the queue, registry row, task and ticket stores, engine stdin, log, and scheduler. The
rule runs when a turn ends with an empty queue, and every `recheck_seconds` while the
persona is idle.
"""

from dataclasses import dataclass, field
from typing import Optional

# The outcomes (the adapter routes side effects off these).
START_QUEUED = "start_queued"    # a message is waiting: it starts the next turn; no verdict is taken
POKE         = "poke"            # owed, not covered, under the tick cap: one kernel block as the next turn
HONORED      = "honored"         # every owed item is covered by a live hold: idle, hibernation clock runs
NOT_OWED     = "not_owed"        # nothing owed: idle, hibernation clock runs
UNKNOWN      = "unknown"         # a store could not be read: idle, no hibernation, retry next tick
CAP_REACHED  = "cap_reached"     # owed, not covered, the tick's one poke already sent: wait for the next tick


# Owed work.
@dataclass
class OwedItem:
    """
    Record of a single item owed at turn end.

    The kind field is one of task, report, ticket, or verification. The id field holds the store row id, persona_id, ticket id, or the report's persona_id. The text field holds one line for the poke body.
    """
    kind : str          # task | report | ticket | verification
    id   : str          # store row id, persona_id, ticket id, or the report's persona_id
    text : str = ""     # one line for the poke body


@dataclass
class OwedVerdict:
    """
    Turn-end verdict for owed items and open sweep state.

    When `unknown` is True, a source failed and the verdict must not be read as nothing owed. When `sweep` is set, it holds a `(reviewed, total)` pair for an open sweep.
    """
    items   : list            = field( default_factory=list )
    unknown : bool            = False   # a source failed; never read as "nothing owed"
    sweep   : Optional[tuple] = None    # ( reviewed, total ) when the store says a sweep is open

    @property
    def owed( self ):
        """
        Ensures:
            - returns True when the verdict holds at least one item
        """
        return bool( self.items )


def evaluate_owed( task_rows, reports, tickets, last_look_in, now, verify_after_seconds=600, sweep=None ):
    """
    The four signals (decision 2). Each argument is the result of one query.

    Requires:
        - task_rows is a list of { id, status, title } in an owed status, or None when the store failed
        - reports is a list of persona ids whose manager_id is this persona and whose state is not closed
        - tickets is a list of { id, kind, due } this persona raised (re-ask due) or must approve, or None when it failed
        - last_look_in is the epoch seconds of the last `turn_end.looked_in` record, or None
        - now is the kernel clock, epoch seconds

    Ensures:
        - returns an OwedVerdict; `unknown` is True when task_rows or tickets is None
        - a ticket is owed only once it is due; live reports with no look-in for verify_after_seconds add one verification item
    """
    verdict = OwedVerdict( sweep=sweep )
    if task_rows is None or tickets is None:
        verdict.unknown = True
    for row in ( task_rows or [] ):
        verdict.items.append( OwedItem( "task", row[ "id" ], f"task {row[ 'id' ]} {row.get( 'status', '' )}: {row.get( 'title', '' )}".rstrip() ) )
    for persona_id in reports:
        verdict.items.append( OwedItem( "report", persona_id, f"report {persona_id} is live" ) )
    for ticket in ( tickets or [] ):
        if ticket.get( "due", 0 ) <= now:
            verdict.items.append( OwedItem( "ticket", ticket[ "id" ], f"ticket {ticket[ 'id' ]} {ticket.get( 'kind', '' )} is due" ) )
    if reports and ( last_look_in is None or now - last_look_in >= verify_after_seconds ):
        verdict.items.append( OwedItem( "verification", "reports", f"no look-in on {len( reports )} report(s) for {verify_after_seconds}s" ) )
    return verdict


# The hold (decision 3).
@dataclass
class Hold:
    """
    Record of a turn-end hold and its expiry time.

    `until` uses the kernel clock in epoch seconds. `covers` holds `(kind, id)` pairs populated by the kernel at declaration. An empty `covers` set covers nothing.
    """
    reason   : str
    until    : float                    # kernel clock, epoch seconds
    awaiting : str       = "none"
    covers   : frozenset = frozenset()  # ( kind, id ) pairs; empty means nothing (the kernel fills it at declaration)


def declare_hold( reason, ttl_seconds, now, owed_now, covers=None, awaiting="none", maximum_seconds=14400 ):
    """
    Create a Hold through the gate and stamp `until` from the kernel clock.

    Requires:
        - reason is a non-blank string
        - ttl_seconds is a positive number
        - owed_now is the OwedVerdict as it stands at declaration

    Ensures:
        - returns a Hold whose `until` is now plus ttl_seconds, capped at maximum_seconds
        - `covers` defaults to the owed set as it stands at declaration

    Raises:
        - ValueError when reason is blank or ttl_seconds is not a positive number
    """
    if not ( reason and reason.strip() ):
        raise ValueError( "a hold needs a reason" )
    if not isinstance( ttl_seconds, ( int, float ) ) or isinstance( ttl_seconds, bool ) or ttl_seconds <= 0:
        raise ValueError( "ttl_seconds must be a positive number" )
    lifetime = min( ttl_seconds, maximum_seconds )
    covered  = frozenset( covers ) if covers else frozenset( ( item.kind, item.id ) for item in owed_now.items )
    return Hold( reason=reason.strip(), until=now + lifetime, awaiting=awaiting, covers=covered )


def is_hold_live( hold, now ):
    """
    Requires:
        - hold is a Hold or None; now is the kernel clock

    Ensures:
        - returns True when there is a hold and its `until` lies after now
    """
    return hold is not None and now < hold.until


def does_hold_cover( hold, item ):
    """
    Return whether a hold covers an owed item.

    Due tickets and verification debt poke through any hold under the obligation override.

    Requires:
        - hold is a Hold; item is an OwedItem

    Ensures:
        - returns False for a ticket or verification item; otherwise True when (item.kind, item.id) is in hold.covers

    Raises:
        - nothing
    """
    if item.kind in ( "ticket", "verification" ):
        return False
    return ( item.kind, item.id ) in hold.covers


# The decision (decisions 1, 4, 7, 8).
@dataclass
class TurnEndState:
    """
    State snapshot at the end of a turn.
    """
    queue_length    : int
    verdict         : OwedVerdict
    hold            : Optional[Hold]
    pokes_this_tick : int
    now             : float
    pokes_enabled   : bool = True
    poke_cap        : int  = 1


@dataclass
class Decision:
    """
    Turn-end decision holding the outcome, uncovered items, and log data.
    """
    outcome   : str
    uncovered : list = field( default_factory=list )
    log       : dict = field( default_factory=dict )


def decide_turn_end( state ):
    """
    Decide the next action at turn end or on an idle tick.

    Evaluates one pure rule against the queue, verdict, hold, and poke limits.

    Requires:
        - state is a TurnEndState

    Ensures:
        - returns a start-queued decision while a message waits, whatever is owed
        - returns an unknown decision when a store failed and nothing is known to be owed
        - returns a not-owed decision when nothing is owed
        - returns an honored decision when a live hold covers every owed item
        - returns a cap-reached decision when pokes are off or the tick's cap is spent
        - otherwise returns a poke decision with the uncovered owed items

    Raises:
        - nothing
    """
    if state.queue_length > 0:
        return Decision( START_QUEUED )
    if state.verdict.unknown and not state.verdict.items:
        return Decision( UNKNOWN, log={ "reason": "store unreachable" } )
    live      = is_hold_live( state.hold, state.now )
    uncovered = [ item for item in state.verdict.items if not ( live and does_hold_cover( state.hold, item ) ) ]
    if not state.verdict.items:
        return Decision( NOT_OWED )
    if not uncovered:
        return Decision( HONORED, log={ "hold_reason": state.hold.reason, "covered": len( state.verdict.items ) } )
    if not state.pokes_enabled:
        return Decision( CAP_REACHED, uncovered, log={ "suppressed": "pokes off" } )
    if state.pokes_this_tick >= state.poke_cap:
        return Decision( CAP_REACHED, uncovered )
    return Decision( POKE, uncovered, log={ "owed": len( uncovered ), "hold_overridden": live } )


def is_stalled( poke_history, stalled_after=3 ):
    """
    Three consecutive pokes with no store change mark the row stalled (decision 8).

    Requires:
        - poke_history is a newest-last list of { progress: bool }, one for each poke in this owed episode

    Ensures:
        - returns True when the last stalled_after pokes exist and none of them made progress
    """
    tail = poke_history[ -stalled_after: ]
    return len( tail ) >= stalled_after and not any( poke[ "progress" ] for poke in tail )


def is_hibernation_allowed( decision ):
    """
    Return whether hibernation is allowed for a turn-end decision.

    Hibernation is allowed only when nothing uncovered is owed.

    Requires:
        - decision is a Decision

    Ensures:
        - returns True only when the outcome is not owed or honored

    Raises:
        - nothing
    """
    return decision.outcome in ( NOT_OWED, HONORED )


# The blocks (decisions 1, 6).
def render_poke_block( clock_time, uncovered, goal_line="", sweep=None, hold=None ):
    """
    Render a kernel poke block listing uncovered owed items.

    Starts with a `[kernel HH:MM:SS poke owed N]` header, then lists each owed item.
    Includes the board sweep count, the bypassed hold reason, and the role's goal line when provided.

    Requires:
        - clock_time is the kernel clock as HH:MM:SS
        - uncovered is a list of OwedItem

    Ensures:
        - returns the block text with one line per uncovered item
        - indents any line that would parse as a header

    Raises:
        - nothing
    """
    lines  = [ f"[kernel {clock_time} poke owed {len( uncovered )}]", "Do not stop yet. You still owe:" ]
    lines += [ f"- {item.text}" for item in uncovered ]
    if sweep:
        reviewed, total = sweep
        lines.append( f"Board sweep: {reviewed} of {total} rows reviewed." )
    if hold is not None:
        lines.append( f"Your hold ({hold.reason}) covers none of these." )
    if goal_line:
        lines += [ "", goal_line ]
    return "\n".join( _make_forgery_safe( line ) for line in lines )


def render_idle_report_block( clock_time, persona_id, owed, stalled=False ):
    """
    To the manager, once, when a report is marked stalled (decision 8).

    Requires:
        - clock_time is the kernel clock as HH:MM:SS; persona_id names the report; owed counts its owed items

    Ensures:
        - returns the block's text, its header saying `stalled` when stalled is True and `idle` otherwise
    """
    state = "stalled" if stalled else "idle"
    head  = f"[kernel {clock_time} report {state} {persona_id} owed {owed}]"
    return head + f"\nYour report {persona_id} has been poked three times with no change in the store."


def _make_forgery_safe( line ):
    """
    Requires:
        - line is a string

    Ensures:
        - returns the line indented by one space when it opens with `[` and is not a kernel header; otherwise unchanged
    """
    return " " + line if ( line.startswith( "[" ) and not line.startswith( "[kernel " ) ) else line
