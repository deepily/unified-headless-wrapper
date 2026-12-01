"""D73 reference: the bound on an interrupted engine's exit, and the protocol-interrupt probe.

Dependency-free. Two rules:
  1. After the interrupt signal, an engine has `kernel interrupt exit seconds` (30) to exit. Past that the
     kernel kills its process group and starts it again on the same conversation. Either way one
     `session.interrupt_exit` record carries the seconds from signal to exit.
  2. The check on each new engine version sends one protocol-interrupt message with no turn in flight and
     classifies the answer. A change of answer is one notice. The adapter's interrupt route never changes
     because of it.
"""

INTERRUPT_EXIT_SECONDS = 30                     # kernel interrupt exit seconds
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


def decide_interrupting_step( seconds_since_signal, exited, limit = INTERRUPT_EXIT_SECONDS ):
    """What the session task does on each tick while a persona is `interrupting`."""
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
    """A forced exit after an interrupt is the kernel's own act: it never moves the crash-loop count."""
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
    """One line for the operator when the answer differs from the last vetted version's, else None.
    A first reading (previous None) is a notice only when it is not the refusal the design assumes."""
    if previous == current or ( previous is None and current == REFUSED ):
        return None
    return ( f"{binary} {version} answers the protocol interrupt as '{current}' (was '{previous or 'never read'}'). "
             f"The adapter still interrupts by signal; changing that is a decision, not an automatic switch." )


def get_interrupt_mode_after_probe( adapter_mode, answer ):
    """The adapter's route is a constant of the adapter; the probe cannot change it."""
    return adapter_mode
