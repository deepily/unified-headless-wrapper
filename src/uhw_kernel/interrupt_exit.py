"""
Bound on an interrupted engine's exit and the protocol-interrupt probe.

Dependency-free. After an interrupt signal, an engine has `kernel interrupt exit seconds`
to exit; the value stands in lupin's settings only. Past that limit, the kernel kills its process group and restarts it on the
same conversation. Either way, one `session.interrupt_exit` record carries the seconds
from signal to exit. On each new engine version, a probe sends one protocol-interrupt
message with no turn in flight and classifies the answer. A changed answer emits one
notice. The adapter's interrupt route never changes because of it.
"""

LIMIT_FLOOR, LIMIT_CEILING = 5, 180             # refused outside: under 5 kills a healthy exit, 180 is the stop's drain

WAIT, RESPAWN, KILL_THEN_RESPAWN = "wait", "respawn", "kill_then_respawn"
REFUSED, IGNORED, ACCEPTED, UNREADABLE = "refused", "ignored", "accepted", "unreadable"


def validate_limit( value ):
    """The configured limit as an integer, or ValueError naming the key."""
    try:
        seconds = int( str( value ).strip() )
    except ValueError:
        raise ValueError( f"kernel interrupt exit seconds: not an integer: {value!r}" )
    if not LIMIT_FLOOR <= seconds <= LIMIT_CEILING:
        raise ValueError( f"kernel interrupt exit seconds: {seconds} is outside {LIMIT_FLOOR} to {LIMIT_CEILING}" )
    return seconds


def decide_interrupting_step( seconds_since_signal, exited, limit ):
    """
    Decide what the session task does on each tick while a persona is `interrupting`.

    Requires:
        - limit is the value of `kernel interrupt exit seconds`; it has no default in code.

    Ensures:
        - returns respawn once the engine has exited, kill then respawn at the limit, wait before it.
    """
    if exited:
        return RESPAWN
    if seconds_since_signal >= limit:
        return KILL_THEN_RESPAWN
    return WAIT


def build_interrupt_exit_record( signal_at, exit_at, forced, open_call_id = None ):
    """The data of `session.interrupt_exit`. Clocks are monotonic seconds."""
    if exit_at < signal_at:
        raise ValueError( "exit before signal" )
    return { "seconds": round( exit_at - signal_at, 2 ), "forced": bool( forced ), "open_call_id": open_call_id }


def counts_as_crash( forced ):
    """
    Report that an interrupt exit never increments the crash-loop count.

    A forced exit after an interrupt is the kernel's own act.

    Ensures:
        - Always returns False regardless of whether the exit was forced.

    Raises:
        - nothing
    """
    return False


def classify_protocol_interrupt( result_error = None, has_result = False, standard_error = "" ):
    """The engine's answer to one protocol-interrupt message sent with no turn in flight."""
    error  = ( result_error or "" ).lower()
    standard_error = ( standard_error or "" ).lower()
    if "not supported yet" in error or "not supported yet" in standard_error:
        return REFUSED
    if "ignoring unsupported" in standard_error or "missing the" in error:
        return IGNORED
    if has_result and not error:
        return ACCEPTED
    if not has_result and not standard_error.strip():
        return ACCEPTED                         # the message was taken and nothing was owed in reply
    return UNREADABLE


def vetting_passes( answer ):
    """The probe informs; it never refuses a version."""
    return True


def build_capability_notice( binary, version, previous, current ):
    """
    Build a one-line operator notice when the interrupt answer changes.

    Ensures:
        - returns None when current matches previous
        - returns None on a first reading when current is the expected refusal
        - returns a notice string naming binary, version, previous, and current otherwise

    Raises:
        - nothing
    """
    if previous == current or ( previous is None and current == REFUSED ):
        return None
    return ( f"{binary} {version} answers the protocol interrupt as '{current}' (was '{previous or 'never read'}'). "
             f"The adapter still interrupts by signal; changing that is a decision, not an automatic switch." )


def get_interrupt_mode_after_probe( adapter_mode, answer ):
    """The adapter's route is a constant of the adapter; the probe cannot change it."""
    return adapter_mode
