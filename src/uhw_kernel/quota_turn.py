"""
A turn that meets an exhausted quota: what the kernel does, and the words it writes.

Pure; standard library only; reads no file and no clock. The session and the host call these and do the writing.
The classifier (`engine_account.classify_error`), the pool's name in words (`get_pool_name`) and the time's words
(`deferred_wake.format_reset_time`) are built; every time here arrives already in words.
"""
from dataclasses import dataclass

QUOTA_EXHAUSTED            = "quota_exhausted"   # the classifier's kind, the interrupt's cause, and the head of `engine.quota_exhausted`
LOGIN_LAPSED               = "login_lapsed"
RATE_LIMITED               = "rate_limited"
SHORT_RESET_SECONDS        = 60                  # a stated reset under this is the engine's own to retry
ERROR_EXIT_WAIT_SECONDS    = 2                   # after an error result, nothing is written to the engine until it has stayed this long
QUOTA_HOLD                 = "quota"             # the held launch's cause, beside refused, silent and crash-looping
QUOTA_BLOCKED              = "quota_blocked"     # the row's state through the block
NOT_RUNNING                = ( "hibernated", "closed" )

WAIT, ERROR_EXIT, CARRY_ON = "wait", "error_exit", "carry_on"

MESSAGE_REPEATED           = " The message it was answering is repeated below; decide what still needs doing."      # the crash line's second sentence, word for word
SIGN_IN_MESSAGE_REPEATED   = " The message your previous turn was answering is repeated below; decide what still needs doing."
POOL_BLOCKED_CARD_LEVEL    = ( "high", "alert" )
POOL_REOPENED_CARD_LEVEL   = ( "low", "info" )
MANAGER_LINE_LEVEL         = "info"              # time ends it; a sleeping manager is not woken to be told to wait


@dataclass( frozen=True )
class QuotaActs:
    """
    What the kernel does for one turn that met an exhausted quota.

    Both branches are the same but for `interrupt`.
    """
    interrupt        : bool          # True: the engine is still in its turn and is interrupted, cause `quota_exhausted`
    state            : str  = QUOTA_BLOCKED
    launch_hold      : str  = QUOTA_HOLD
    keeps_message    : bool = True   # the message the turn was answering stays at the head of the queue
    counts_as_crash  : bool = False
    relaunches       : bool = False  # no engine through the block; it starts on the same conversation after the reset


def apply_short_reset_rule( kind, reset_seconds ):
    """
    Read an exhausted quota with a very short reset as a rate limit.

    Ensures:
        - an exhausted quota whose stated reset is under 60 seconds is returned as `( rate_limited, None )`: the engine's own retry outwaits it
        - every other pair is returned unchanged
    """
    if kind == QUOTA_EXHAUSTED and reset_seconds is not None and reset_seconds < SHORT_RESET_SECONDS:
        return ( RATE_LIMITED, None )
    return ( kind, reset_seconds )


def decide_quota_acts( engine_in_turn ):
    """
    Say what the kernel does for a turn that met an exhausted quota.

    Called at the first error classed as an exhausted quota, wherever it was read.
    That is an error result, an error step with text, or a line of standard error.

    Requires:
        - engine_in_turn is True when the engine's process is alive and its turn has not ended

    Ensures:
        - a living engine in its turn is interrupted; one that has ended, or ends in the wait after its error result, is not
        - everything else is the same in both branches: the block is declared, the row is `quota_blocked`, the message is kept, no crash is counted, nothing is launched
    """
    return QuotaActs( interrupt=bool( engine_in_turn ) )


def decide_after_error_result( seconds_since_result, exited ):
    """
    Say what follows an error result: wait, the engine's exit, or carry on.

    Called after an error result of any kind, until it returns something other than `wait`.

    Ensures:
        - `error_exit` when the engine has ended: `session.exited`, not a crash, no count, no crash line, the row idle with no process
        - `wait` while the engine is alive and fewer than 2 seconds have passed: nothing is written to it
        - `carry_on` once it has stayed 2 seconds: the next queued message is written
    """
    if exited: return ERROR_EXIT
    return WAIT if seconds_since_result < ERROR_EXIT_WAIT_SECONDS else CARRY_ON


def is_result_posted( status, kind=None ):
    """
    Say whether a turn's result is posted as the persona's reply.

    Ensures:
        - a success is posted as the persona's reply; an interrupted result is not
        - an error result is posted unless it is classed as an exhausted quota or a lapsed sign-in, for which the card and the kernel's line speak
    """
    if status == "success": return True
    if status != "error": return False
    return kind not in ( QUOTA_EXHAUSTED, LOGIN_LAPSED )


def is_quota_hold_due( blocked_until, now ):
    """
    Say whether the stated reset has come.

    Ensures: True once the stated reset has come; the hold's cause lifts and the engine starts on the same conversation.
    """
    return now >= blocked_until


def build_own_turn_block( hhmmss, head_words, sentence, interrupted=None, repeated=MESSAGE_REPEATED ):
    """
    Build a kernel block about the persona's own turn.

    The form built for a crash and a restart: a short head with no level, identifier or comma, then a sentence.

    Ensures:
        - `[kernel HH:MM:SS <head words>]`, a newline, the sentence
        - when a message was cut: the sentence that says it is repeated, a blank line, and that message's header and text
    """
    if "," in head_words: raise ValueError( f"a head carries no comma: {head_words!r}" )
    body = sentence
    if interrupted: body += repeated + "\n\n" + interrupted
    return f"[kernel {hhmmss} {head_words}]\n{body}"


def build_quota_restored_block( hhmmss, pool_name, stopped_at_words, interrupted=None ):
    """
    Build the line that reopens a turn stopped at the limit.

    Ensures: the block that reopens a turn stopped at the limit; it names the buffet in words and no pool key.
    """
    sentence = f"Your previous turn was stopped at {stopped_at_words} because the {pool_name} token buffet was exhausted; it has refilled."
    return build_own_turn_block( hhmmss, "quota restored", sentence, interrupted )


def build_sign_in_restored_block( hhmmss, lapsed_at_words, interrupted=None ):
    """
    Build the line for a restored sign-in.

    Ensures: the block a persona held through a lapsed sign-in reads at its next turn; the message is repeated only when a turn was cut.
    """
    sentence = f"Your engine's sign-in lapsed at {lapsed_at_words} and has been restored."
    return build_own_turn_block( hhmmss, "sign-in restored", sentence, interrupted, SIGN_IN_MESSAGE_REPEATED )


def is_running( row ):
    """
    Say whether a persona is running.

    Ensures: True for a persona that is neither hibernated nor closed.
    """
    return row[ "state" ] not in NOT_RUNNING


def list_waiting( rows, pool ):
    """
    List the running personas on one allowance.

    Requires:
        - rows are the roster's, in roster order, each with `name`, `state`, `pool` (the allowance its model draws on) and `manager` (a name, or None)

    Ensures:
        - returns every running persona whose model draws on the allowance, in roster order: what the pool's card counts
    """
    return [ row for row in rows if row[ "pool" ] == pool and is_running( row ) ]


def group_waiting_reports( rows, pool ):
    """
    Group the waiting personas by their manager.

    Ensures:
        - returns `{ manager's name: [ its waiting reports' names, in roster order ] }`
        - a manager with no running report on the allowance has no entry and is sent no line; a persona with no manager is in no list
    """
    groups = {}
    for row in list_waiting( rows, pool ):
        if row.get( "manager" ): groups.setdefault( row[ "manager" ], [] ).append( row[ "name" ] )
    return groups


def build_manager_quota_block( hhmmss, pool_name, reset_time_words, report_names ):
    """
    Build a manager's line about an exhausted allowance.

    One block for each manager and each block of the pool. Its head has no last field: the line is about an allowance, not a persona.

    Raises:
        - ValueError when the manager has no waiting report: it is sent no line
    """
    if not report_names: raise ValueError( "a manager with no waiting report is sent no line" )
    body = ( f"The {pool_name} token buffet is exhausted until {reset_time_words}. Waiting on it among your reports: {', '.join( report_names )}. "
             "Their messages are kept, and their turns start again when the buffet refills." )
    return f"[kernel {hhmmss} {MANAGER_LINE_LEVEL} quota]\n{body}"


def build_pool_blocked_card( pool_name, host, reset_time_words, zone, waiting_count ):
    """
    Build the card of an exhausted pool.

    Ensures: the one card for a pool and a block, `priority: high`, `type: alert`; the count is every running persona on the allowance.
    """
    waiting = "1 persona is waiting" if waiting_count == 1 else f"{waiting_count} personas are waiting"
    message = f"the {pool_name} token buffet on {host} is exhausted until {reset_time_words} ({zone}); {waiting}"
    return { "message": message, "priority": POOL_BLOCKED_CARD_LEVEL[ 0 ], "type": POOL_BLOCKED_CARD_LEVEL[ 1 ] }


def build_pool_reopened_card( pool_name, host, blocked_from_words ):
    """
    Build the card of a reopened pool.

    Ensures: the one card when the pool reopens, `priority: low`, `type: info`.
    """
    message = f"the {pool_name} token buffet on {host} has refilled; it was exhausted from {blocked_from_words}"
    return { "message": message, "priority": POOL_REOPENED_CARD_LEVEL[ 0 ], "type": POOL_REOPENED_CARD_LEVEL[ 1 ] }
