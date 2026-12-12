"""
Say plainly that a caller's word is taken.

Holds the one sentence, the start lines and record, the mark on a record, and the refused pair of settings. Standard library only, and pure: no clock, no file. The kernel's start, its status command and every writer of a record of a call use these functions and hold no text of their own. Copied function for function from the reference module of row 312.
"""
SENTENCE = ( "This host cannot make scopes (`systemd-run` is not installed), so the kernel cannot see which process is calling it: "
             "it takes each caller's word for which persona it is, and engines run with no memory cap." )
RECORD_KIND, RECORD_LEVEL     = "kernel.callers_asserted", "notice"
REASON_NO_SCOPES              = "systemd_run_absent"
WITNESSED, ASSERTED, DECLARED = "witnessed", "asserted", "declared"
IDENTITIES                    = ( WITNESSED, ASSERTED, DECLARED )
IDENTITY_FIELD                = "caller_identity"
UNREACHABLE_SETTING           = "kernel gate unreachable decision"
HOST_CLASS_SETTING            = "kernel host class"
ALLOW                         = "allow"


def build_start_lines( host_can_scope ):
    """
    Build the lines printed at a start and first by the status command.

    Requires:
        - host_can_scope is a bool: whether the host makes scopes

    Ensures:
        - returns a list holding the one sentence on a host that cannot make scopes
        - returns an empty list on a host that makes scopes

    Raises:
        - nothing
    """
    return [] if host_can_scope else [ SENTENCE ]


def build_start_record( host_can_scope ):
    """
    Build the record written at a start on a host that cannot make scopes.

    Requires:
        - host_can_scope is a bool: whether the host makes scopes

    Ensures:
        - returns None on a host that makes scopes
        - otherwise returns ( kind, fields ): `kernel.callers_asserted` with `reason`, `message` (the one sentence) and `level`

    Raises:
        - nothing
    """
    if host_can_scope: return None
    return RECORD_KIND, { "reason": REASON_NO_SCOPES, "message": SENTENCE, "level": RECORD_LEVEL }


def mark_record( fields, identity ):
    """
    Return the fields of a record of one call with how its caller is known, always.

    Requires:
        - fields is a dict
        - identity is the caller's `identity` as `identify_caller` gave it

    Ensures:
        - returns a new dict: the fields given, and `caller_identity` set to `witnessed`, `asserted` or `declared`
        - the fields given are not changed
        - the field is never left out: a record without it predates the ruling and says nothing either way

    Raises:
        - ValueError for any other word, and for none
    """
    if identity not in IDENTITIES: raise ValueError( f"caller identity: {identity!r}" )
    return { **fields, IDENTITY_FIELD: identity }


def find_refused_pair( every_safeguard_required, unreachable_decision ):
    """
    Find the refused pair: every safeguard required and the gate set to allow.

    Requires:
        - every_safeguard_required is a bool, as `requires_every_safeguard` gives it
        - unreachable_decision is the value of `kernel gate unreachable decision`

    Ensures:
        - returns None when the pair may stand
        - otherwise returns ( setting, reason ) for the kernel's refusal of its start, the reason naming both settings

    Raises:
        - nothing
    """
    if not ( every_safeguard_required and unreachable_decision == ALLOW ): return None
    return UNREACHABLE_SETTING, ( f"A production host may not let tools run while the kernel cannot be reached, and this host is set to do so. "
                                  f"Set `{UNREACHABLE_SETTING} = deny`, or correct `{HOST_CLASS_SETTING}` if this is not a production host." )
