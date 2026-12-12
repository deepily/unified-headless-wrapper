"""
The tool gate's decision over one call: which rule decides, and what is said and recorded.

Standard library only. Pure: no clock, no file, no store. The route supplies the mapped call, the row, the rules and the ticket's state, and writes what this module returns. The rules themselves, and the texts a persona reads, live in the rules' module.
"""
import secrets
from dataclasses import dataclass

from uhw_kernel.builtin_tools import UNKNOWN_TOOL_RULE
from uhw_kernel.settings_digest import compute_canonical_digest

ENFORCE, ASK, OBSERVE, OFF, ALLOW = "enforce", "ask", "observe", "off", "allow"
MODE_ORDER                        = ( ENFORCE, ASK, OBSERVE )          # rules are read in this order of mode, whatever order they were written in
CONTRACT_RULE                     = "contract"
FIRST_RULES                       = ( CONTRACT_RULE, UNKNOWN_TOOL_RULE )     # read before every other rule, in this order; both enforce
UNPREFIXED                        = frozenset( { CONTRACT_RULE } )     # an enforce rule whose text stands as its spec words it
OPENED, PENDING, APPROVED, REFUSED = "opened", "pending", "approved", "refused"
NO_STORE_REASON                   = "this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it"
GATE_ALLOW, GATE_WOULD_DENY, GATE_DENY, GATE_ASK = "gate.allow", "gate.would_deny", "gate.deny", "gate.ask"
DURABLE_KINDS                     = frozenset( { GATE_DENY, GATE_ASK } )     # synced before the reply leaves
CALL_ID_PREFIX, CALL_ID_DIGITS    = "g-", 12


@dataclass( frozen=True )
class Rule:
    """
    One rule of the gate, and the functions that read a call for it.

    `match( call, row )` returns the reason as a string, or None when the rule does not apply.
    The optional `consult( call, row )` is for an ask rule and returns ( ticket state, ticket, text ).
    The state is `opened`, `pending`, `approved` or `refused`. The store finds and spends the ticket.
    """
    name    : str
    mode    : str                # enforce | ask | observe | off
    match   : object             # match( call, row ) returns the reason (a string) or None
    consult : object = None      # consult( call, row ) returns ( ticket_state, ticket, text ); an ask rule with none has no ticket store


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

    Requires:
        - rules is a list of `Rule` objects, in the order they were written.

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

    Requires:
        - rules, call and row are what `order_rules` and each rule's `match` take.

    Ensures:
        - The first enforce or ask match decides, in `order_rules`' order.
        - An observe match is returned only when no refusing rule matched; the first such.

    Raises:
        - ValueError from `order_rules` for a rule it cannot place.
    """
    for rule in order_rules( rules ):
        reason = rule.match( call, row )
        if reason is not None: return rule, reason
    return None, None


def build_refusal_text( rule, reason ):
    """
    Build the text an engine is given for a refusal.

    Requires:
        - rule is the `Rule` that matched, and reason is the text its `match` returned.

    Ensures:
        - An enforce rule's text is `<rule>: <reason>`.
        - The contract's sentence and the ask texts stand unprefixed.

    Raises:
        - nothing
    """
    if rule.mode == ASK or rule.name in UNPREFIXED: return reason
    return f"{rule.name}: {reason}"


def decide( rules, call, row ):
    """
    Judge one call. Never waits on a person.

    Requires:
        - call and row are whatever the rules' match functions read.
        - An ask rule that has a ticket store has a `consult` function. It returns ( ticket_state, ticket, text ): `opened` (this call opened `ticket`), `pending` (`ticket` was open already), `approved` (`ticket` is answered yes and this repeat spends it) or `refused` (`ticket` is answered no), and the text the tool approvals spec words for that state.

    Ensures:
        - No match: allow, `rule` None, mode "allow", `gate.allow`.
        - Enforce: refuse, `gate.deny`.
        - Ask with no `consult` function: refuses plainly with no ticket (`gate.deny`).
        - Ask with one: `opened` refuses and writes `gate.ask`; `pending` and `refused` refuse with `gate.deny` naming the ticket; `approved` allows with `gate.allow` naming it.
        - Observe: allow, `gate.would_deny` carrying what the refusal would have said.

    Raises:
        - ValueError for an ask match whose consult gives an unknown ticket state or no ticket.
    """
    rule, reason = find_match( rules, call, row )
    if rule is None: return Decision( True, None, ALLOW, None )
    if rule.mode == OBSERVE: return Decision( True, rule.name, OBSERVE, f"{rule.name}: {reason}", kind=GATE_WOULD_DENY )
    if rule.mode == ENFORCE: return Decision( False, rule.name, ENFORCE, build_refusal_text( rule, reason ), kind=GATE_DENY )
    if rule.consult is None: return Decision( False, rule.name, ASK, f"{rule.name}: {NO_STORE_REASON}", kind=GATE_DENY )
    ticket_state, ticket, text = rule.consult( call, row )
    if ticket_state not in ( OPENED, PENDING, APPROVED, REFUSED ) or not ticket: raise ValueError( ( ticket_state, ticket ) )
    if ticket_state == APPROVED: return Decision( True, rule.name, ASK, None, ticket, GATE_ALLOW )
    return Decision( False, rule.name, ASK, text, ticket, GATE_ASK if ticket_state == OPENED else GATE_DENY )


def generate_random_hex( count ):
    """
    Give random hexadecimal digits for a call identifier.

    Requires:
        - count is a positive integer.

    Ensures:
        - Returns exactly `count` lowercase hexadecimal digits from `secrets`.

    Raises:
        - nothing
    """
    return secrets.token_hex( ( count + 1 ) // 2 )[ :count ]


def mint_call_id( random_hex=generate_random_hex ):
    """
    Return `g-` and twelve hex digits.

    Requires:
        - random_hex( count ) returns that many random lowercase hexadecimal digits.

    Ensures:
        - Returns `g-` and twelve lowercase hexadecimal digits.

    Raises:
        - ValueError when what it returns is not that many lowercase hexadecimal digits.
    """
    digits = random_hex( CALL_ID_DIGITS )
    if len( digits ) != CALL_ID_DIGITS or any( digit not in "0123456789abcdef" for digit in digits ): raise ValueError( digits )
    return CALL_ID_PREFIX + digits


def digest_arguments( arguments ):
    """
    Give the SHA-256 over the arguments in the kernel's canonical JSON.

    Requires:
        - arguments is a JSON value, in practice the neutral arguments dict.

    Ensures:
        - Returns `settings_digest.compute_canonical_digest( arguments )`, the kernel's one canonical form.

    Raises:
        - TypeError when the arguments hold something JSON cannot write.
    """
    return compute_canonical_digest( arguments )


def build_reply( decision ):
    """
    Build the body `POST /gate` answers.

    Requires:
        - decision is a `Decision`.

    Ensures:
        - Returns `{ allow, reason, rule, mode }`, and `ticket` when there is one.
        - The reason is None for an allow, so the engine is told nothing of an observe match.

    Raises:
        - nothing
    """
    reply = { "allow": decision.allowed, "reason": None if decision.allowed else decision.reason, "rule": decision.rule, "mode": decision.mode }
    if decision.ticket: reply[ "ticket" ] = decision.ticket
    return reply


def build_unreachable_record( kept_line ):
    """
    Build the fields of one `gate.unreachable` from a line the shim kept and handed over.

    Requires:
        - kept_line is one item of the request's `unreachable` list, of any type.

    Ensures:
        - Returns `decision` and `waited_ms` as the shim kept them, and `decided_at`, the time the shim's policy decided, as the line carries it.
        - `decided_at` is None when the line carries no time or a blank one; the field is always present.
        - Returns None for a line the gate cannot read: not an object, a missing field, a `decision` that is neither allow nor deny, or a `waited_ms` that is not an integer.
        - The record's own time is the time the gate writes it, as for every record.

    Raises:
        - nothing
    """
    if not isinstance( kept_line, dict ): return None
    decision, waited_ms, at = kept_line.get( "decision" ), kept_line.get( "waited_ms" ), kept_line.get( "at" )
    if decision not in ( ALLOW, "deny" ) or isinstance( waited_ms, bool ) or not isinstance( waited_ms, int ): return None
    return { "decision": decision, "waited_ms": waited_ms, "decided_at": at if isinstance( at, str ) and at.strip() else None }


def is_subagent_call( conversation_id, root_conversation_id, parent_conversation_id ):
    """
    Say whether a call is a subagent's.

    Requires:
        - Each identifier is the engine's text, or None when the payload carried none.

    Ensures:
        - Returns True when the call carries a parent conversation (Jetski) or its conversation differs from its root (AGY).
        - Returns False in every other case, including when only one of conversation and root is known.

    Raises:
        - nothing
    """
    return parent_conversation_id is not None or ( root_conversation_id is not None and conversation_id is not None and root_conversation_id != conversation_id )


def build_record( decision, call_id, role, tool, engine_tool, arguments, caller_identity, step=None, conversation_id=None, engine_call_id=None,
                  root_conversation_id=None, parent_conversation_id=None ):
    """
    Return ( kind, fields, durable ): the one record of this call, for the log's envelope.

    Requires:
        - caller_identity is the request's `Caller.identity`: `witnessed`, `asserted` or `declared`.

    Ensures:
        - Fields always: `rule`, `role`, `tool`, `engine_tool`, `call_id`, `args_sha256`, `mode`, `from_subagent`, `caller_identity`.
        - `reason`, `ticket`, `step`, `conversation_id`, `engine_call_id`, `root_conversation_id` and `parent_conversation_id` only where they exist.
        - `from_subagent` is `true` when the call carries a parent conversation (Jetski) or its conversation differs from its root (AGY), and `false` on every other call.
        - `caller_identity` is the word given, unchanged.
        - durable is True for `gate.deny` and `gate.ask`: the route syncs before it replies.

    Raises:
        - ValueError when caller_identity is empty or None.
    """
    if not caller_identity: raise ValueError( f"caller identity: {caller_identity!r}" )
    fields = { "rule": decision.rule, "role": role, "tool": tool, "engine_tool": engine_tool, "call_id": call_id,
               "args_sha256": digest_arguments( arguments ), "mode": decision.mode }
    for name, value in ( ( "reason", decision.reason ), ( "ticket", decision.ticket ), ( "step", step ), ( "conversation_id", conversation_id ),
                         ( "engine_call_id", engine_call_id ), ( "root_conversation_id", root_conversation_id ), ( "parent_conversation_id", parent_conversation_id ) ):
        if value is not None: fields[ name ] = value
    fields[ "from_subagent" ]   = is_subagent_call( conversation_id, root_conversation_id, parent_conversation_id )
    fields[ "caller_identity" ] = caller_identity
    return decision.kind, fields, decision.kind in DURABLE_KINDS
