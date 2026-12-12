"""
The tool gate's decision over one call: which rule decides, and what is said and recorded.

Standard library only. Pure: no clock, no file, no store. The route supplies the mapped call, the row, the rules and the ticket's state, and writes what this module returns. The rules themselves, and the texts a persona reads, live in the rules' module.
"""
from dataclasses import dataclass

from uhw_kernel.builtin_tools import UNKNOWN_TOOL_RULE

ENFORCE, ASK, OBSERVE, OFF, ALLOW = "enforce", "ask", "observe", "off", "allow"
MODE_ORDER                        = ( ENFORCE, ASK, OBSERVE )          # rules are read in this order of mode, whatever order they were written in
CONTRACT_RULE                     = "contract"
FIRST_RULES                       = ( CONTRACT_RULE, UNKNOWN_TOOL_RULE )     # read before every other rule, in this order; both enforce
UNPREFIXED                        = frozenset( { CONTRACT_RULE } )     # an enforce rule whose text stands as its spec words it
NO_STORE, OPENED, PENDING, APPROVED, REFUSED = "no_store", "opened", "pending", "approved", "refused"
NO_STORE_REASON                   = "this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it"
GATE_ALLOW, GATE_WOULD_DENY, GATE_DENY, GATE_ASK = "gate.allow", "gate.would_deny", "gate.deny", "gate.ask"


@dataclass( frozen=True )
class Rule:
    """
    One rule of the gate: its name, its mode, and the function that finds its reason.

    The `match` function takes the call and the row and returns the reason as a string, or None when the rule does not apply.
    """
    name  : str
    mode  : str                # enforce | ask | observe | off
    match : object             # match( call, row ) returns the reason (a string) or None


@dataclass( frozen=True )
class Decision:
    """
    What the gate decided for one call.

    The `rule` is the rule that decided, or that would have refused; None when no rule matched. The `mode` is the rule's mode, and "allow" when none matched. The `reason` is the refusal's text as the engine is given it, or, for an observe match, what would have been said. The `kind` is the one record the call writes.
    """
    allowed : bool
    rule    : str | None
    mode    : str
    reason  : str | None
    ticket  : str | None = None
    kind    : str        = GATE_ALLOW


def order_rules( rules ):
    """
    Return the rules in the order they are read.

    Ensures:
        - Rules in `off` are left out.
        - The contract's refusal, then the unknown tool, then every other enforce rule, then ask, then observe.
        - Inside one mode the written order is kept.

    Raises:
        - ValueError for a mode no table names, and for a first rule that is not in enforce.
    """
    live = [ rule for rule in rules if rule.mode != OFF ]
    for rule in live:
        if rule.mode not in MODE_ORDER: raise ValueError( f"{rule.name}: {rule.mode}" )
        if rule.name in FIRST_RULES and rule.mode != ENFORCE: raise ValueError( f"{rule.name} is enforce, not {rule.mode}" )
    first = [ rule for name in FIRST_RULES for rule in live if rule.name == name ]
    rest  = [ rule for rule in live if rule.name not in FIRST_RULES ]
    return first + [ rule for mode in MODE_ORDER for rule in rest if rule.mode == mode ]


def find_match( rules, call, row ):
    """
    Return ( rule, reason ) for the rule that decides, or ( None, None ).

    Ensures:
        - The first enforce or ask match decides, in `order_rules`' order.
        - An observe match is returned only when no refusing rule matched; the first such.
    """
    for rule in order_rules( rules ):
        reason = rule.match( call, row )
        if reason is not None: return rule, reason
    return None, None


def build_refusal_text( rule, reason ):
    """
    Build the text an engine is given for a refusal.

    Ensures:
        - An enforce rule's text is `<rule>: <reason>`.
        - The contract's sentence and the ask texts stand unprefixed.
    """
    if rule.mode == ASK or rule.name in UNPREFIXED: return reason
    return f"{rule.name}: {reason}"


def decide( rules, call, row, ticket_state=NO_STORE, ticket=None ):
    """
    Judge one call. Never waits on a person.

    Requires:
        - call and row are whatever the rules' match functions read.
        - ticket_state says what the ticket store holds for this call when an ask rule matches: `no_store`; `opened` (this call opened `ticket`); `pending` (`ticket` was open already); `approved` (`ticket` is answered yes and this repeat spends it); `refused` (`ticket` is answered no). The store, not this module, finds and spends the ticket.
        - For an ask rule with a store, the rule's match returns the text the tool approvals spec words for that state.

    Ensures:
        - No match: allow, `rule` None, mode "allow", `gate.allow`.
        - Enforce: refuse, `gate.deny`.
        - Ask: `no_store` refuses plainly with no ticket (`gate.deny`); `opened` refuses and writes `gate.ask`; `pending` and `refused` refuse with `gate.deny` naming the ticket; `approved` allows with `gate.allow` naming it.
        - Observe: allow, `gate.would_deny` carrying what the refusal would have said.

    Raises:
        - ValueError for an ask match with a store and an unknown ticket state or no ticket.
    """
    rule, reason = find_match( rules, call, row )
    if rule is None: return Decision( True, None, ALLOW, None )
    if rule.mode == OBSERVE: return Decision( True, rule.name, OBSERVE, f"{rule.name}: {reason}", kind=GATE_WOULD_DENY )
    if rule.mode == ENFORCE: return Decision( False, rule.name, ENFORCE, build_refusal_text( rule, reason ), kind=GATE_DENY )
    if ticket_state == NO_STORE: return Decision( False, rule.name, ASK, f"{rule.name}: {NO_STORE_REASON}", kind=GATE_DENY )
    if ticket_state not in ( OPENED, PENDING, APPROVED, REFUSED ) or not ticket: raise ValueError( ( ticket_state, ticket ) )
    if ticket_state == APPROVED: return Decision( True, rule.name, ASK, None, ticket, GATE_ALLOW )
    return Decision( False, rule.name, ASK, reason, ticket, GATE_ASK if ticket_state == OPENED else GATE_DENY )
