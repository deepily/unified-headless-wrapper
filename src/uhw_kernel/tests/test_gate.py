"""
Unit tests for gate.py: the order the rules are read in, and the decision for one call.

Covers refusing rules before observing ones, the unprefixed contract sentence, and an ask rule in each state of its ticket. Rules here are stand-ins that read a call and a row.
"""
import pytest

from uhw_kernel import gate
from uhw_kernel.gate import ASK, ENFORCE, OBSERVE, OFF, Decision, Rule
from uhw_kernel.gate_rules import GateCall

CONTRACT_SENTENCE = "This persona was launched under an older contract; it is being re-spun."
ROW               = { "role": "implementer", "client_api": 1 }
OLD_ROW           = { "role": "implementer", "client_api": None }


def match_shell( word, reason ):
    """
    Give a match function that finds `word` in the command of a call's shell shape.

    Requires:
        - word and reason are strings.

    Ensures:
        - Returns a function of ( call, row ) that gives `reason` when a shape's command holds `word`, and None otherwise.

    Raises:
        - nothing
    """
    return lambda call, row: reason if any( shape.get( "command" ) and word in shape[ "command" ] for shape in call.shapes ) else None


def match_tool( tool, reason ):
    """
    Give a match function that finds a call of one neutral tool.

    Requires:
        - tool and reason are strings.

    Ensures:
        - Returns a function of ( call, row ) that gives `reason` when the call's neutral tool is `tool`, and None otherwise.

    Raises:
        - nothing
    """
    return lambda call, row: reason if call.tool == tool else None


def build_call( command="ls", tool="shell" ):
    """
    Build a call as the route gives it to a rule.

    Requires:
        - command and tool are strings.

    Ensures:
        - Returns a `GateCall` for engine agy whose one shape carries the command and the working folder `/w`.

    Raises:
        - nothing
    """
    return GateCall( "agy", tool, "run_command", False, ( { "shape": tool, "tool": "run_command", "arguments": { "command": command, "cwd": "/w" }, "command": command }, ) )


CONTRACT = Rule( "contract", ENFORCE, lambda call, row: CONTRACT_SENTENCE if row[ "client_api" ] is None else None )
UNKNOWN  = Rule( "unknown_builtin_tool", ENFORCE, lambda call, row: "built-in tool not in the agy table: swarm" if call.tool == "other" else None )
SUBAGENT = Rule( "no_subagents", ENFORCE, match_tool( "subagent", "this role does not delegate to in-process subagents; ask your manager for a persona" ) )
LIVENESS = Rule( "liveness", ENFORCE, match_shell( "systemctl stop", "this would stop the kernel or Lupin" ) )
HISTORY  = Rule( "history", ASK, match_shell( "push --force", "ASK-TEXT-FROM-THE-SPEC" ) )


def build_consulted( state, ticket="t-17" ):
    """
    Build the history rule with a ticket store that always answers in one state.

    Requires:
        - state is a ticket state, and ticket is the ticket the store names or None.

    Ensures:
        - Returns an ask rule whose consult gives ( state, ticket, `ASK-TEXT-FOR-<state>` ).

    Raises:
        - nothing
    """
    return Rule( "history", ASK, HISTORY.match, lambda call, row: ( state, ticket, "ASK-TEXT-FOR-" + state ) )


PRINTING = Rule( "credential_print", OBSERVE, match_shell( "printenv", "this prints a credential" ) )
WRITTEN  = [ PRINTING, HISTORY, LIVENESS, SUBAGENT, UNKNOWN, CONTRACT ]          # written backwards, on purpose


def test_refusing_rules_are_read_first_whatever_the_written_order():
    """
    Verify order_rules reads the contract, the unknown tool, enforce, ask, then observe.

    Ensures:
        - The names come out in the order the plan gives.

    Raises:
        - AssertionError when the order differs.
    """
    names = [ rule.name for rule in gate.order_rules( WRITTEN ) ]
    assert names == [ "contract", "unknown_builtin_tool", "liveness", "no_subagents", "history", "credential_print" ]


def test_a_rule_in_off_is_not_read():
    """
    Verify an `off` rule is left out and never called.

    Ensures:
        - The rule is absent from the order, and a decision over it alone allows without calling it.

    Raises:
        - AssertionError when the rule is read.
    """
    raised = Rule( "never", OFF, lambda call, row: 1 / 0 )
    assert "never" not in [ rule.name for rule in gate.order_rules( WRITTEN + [ raised ] ) ]
    assert gate.decide( [ raised ], build_call(), ROW ).allowed


def test_an_observe_rule_never_shadows_a_refusal():
    """
    Verify an observe match is used only when no refusing rule matched.

    Ensures:
        - A call that matches an observe rule and an ask rule is decided by the ask rule, whichever was written first.
        - A call that matches an observe rule and an enforce rule is refused by the enforce rule.

    Raises:
        - AssertionError when the observing rule decides.
    """
    decision = gate.decide( [ PRINTING, HISTORY ], build_call( "printenv && git push --force" ), ROW )
    assert ( decision.allowed, decision.rule, decision.kind ) == ( False, "history", gate.GATE_DENY )
    decision = gate.decide( [ PRINTING, LIVENESS ], build_call( "printenv; systemctl stop lupin" ), ROW )
    assert ( decision.allowed, decision.rule ) == ( False, "liveness" )


def test_enforce_is_read_before_ask_and_the_contract_before_all():
    """
    Verify the first rules and the mode order decide a call that matches several.

    Ensures:
        - Enforce wins over ask, the contract wins over enforce, and the contract wins over the unknown tool.

    Raises:
        - AssertionError when a different rule decides.
    """
    assert gate.decide( WRITTEN, build_call( "git push --force; systemctl stop x" ), ROW ).rule == "liveness"
    assert gate.decide( WRITTEN, build_call( "systemctl stop x" ), OLD_ROW ).rule == "contract"
    assert gate.decide( WRITTEN, build_call( tool="other" ), OLD_ROW ).rule == "contract"


def test_a_mode_no_table_names_and_a_first_rule_not_in_enforce_are_errors():
    """
    Verify order_rules refuses a rule it cannot place.

    Ensures:
        - An unknown mode raises ValueError.
        - The contract rule in any mode but enforce raises ValueError.

    Raises:
        - AssertionError when no error is raised.
    """
    with pytest.raises( ValueError ): gate.order_rules( [ Rule( "x", "warn", None ) ] )
    with pytest.raises( ValueError ): gate.order_rules( [ Rule( "contract", OBSERVE, None ) ] )


def test_no_match_allows_with_no_rule():
    """
    Verify the decision when no rule matches.

    Ensures:
        - The decision is an allow with no rule, mode "allow", no reason and the `gate.allow` record.

    Raises:
        - AssertionError when a field differs.
    """
    assert gate.decide( WRITTEN, build_call(), ROW ) == Decision( True, None, "allow", None, None, gate.GATE_ALLOW )


def test_enforce_refuses_with_the_rule_named():
    """
    Verify an enforce refusal's text.

    Ensures:
        - The reason is `<rule>: <reason>`, the mode is enforce, and the record is `gate.deny`.
        - An unknown tool is refused the same way.

    Raises:
        - AssertionError when a field differs.
    """
    decision = gate.decide( WRITTEN, build_call( tool="subagent" ), ROW )
    assert ( decision.allowed, decision.rule, decision.mode, decision.kind ) == ( False, "no_subagents", "enforce", gate.GATE_DENY )
    assert decision.reason == "no_subagents: this role does not delegate to in-process subagents; ask your manager for a persona"
    assert gate.decide( WRITTEN, build_call( tool="other" ), ROW ).reason == "unknown_builtin_tool: built-in tool not in the agy table: swarm"


def test_the_contract_sentence_stands_unprefixed():
    """
    Verify the contract's refusal carries no rule prefix.

    Ensures:
        - The reason is the sentence the rule gave.

    Raises:
        - AssertionError when the reason differs.
    """
    assert gate.decide( WRITTEN, build_call(), OLD_ROW ).reason == CONTRACT_SENTENCE


def test_observe_allows_and_says_what_would_have_been_refused():
    """
    Verify an observe match.

    Ensures:
        - The call is allowed, with mode observe, the `gate.would_deny` record and the prefixed reason.

    Raises:
        - AssertionError when a field differs.
    """
    decision = gate.decide( WRITTEN, build_call( "printenv" ), ROW )
    assert ( decision.allowed, decision.rule, decision.mode, decision.kind ) == ( True, "credential_print", "observe", gate.GATE_WOULD_DENY )
    assert decision.reason == "credential_print: this prints a credential"


def test_ask_with_no_store_refuses_plainly():
    """
    Verify an ask rule on a host with no ticket store.

    Ensures:
        - The call is refused with the rule named and the no-store words, and written as `gate.deny` with no ticket.

    Raises:
        - AssertionError when a field differs.
    """
    decision = gate.decide( WRITTEN, build_call( "git push --force" ), ROW )
    assert ( decision.allowed, decision.rule, decision.mode, decision.ticket, decision.kind ) == ( False, "history", "ask", None, gate.GATE_DENY )
    assert decision.reason == "history: this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it"


@pytest.mark.parametrize( "state, allowed, kind", [ ( gate.OPENED, False, gate.GATE_ASK ), ( gate.PENDING, False, gate.GATE_DENY ),
                                                    ( gate.REFUSED, False, gate.GATE_DENY ), ( gate.APPROVED, True, gate.GATE_ALLOW ) ] )
def test_ask_in_each_state_of_the_ticket_and_never_waits( state, allowed, kind ):
    """
    Verify an ask rule with a store, in each ticket state.

    Ensures:
        - The ticket is named on the decision, the record is the state's kind, and the reason is the rule's own text unless the call is allowed.

    Raises:
        - AssertionError when a field differs.
    """
    decision = gate.decide( [ build_consulted( state ), LIVENESS ], build_call( "git push --force" ), ROW )
    assert ( decision.allowed, decision.kind, decision.ticket, decision.mode ) == ( allowed, kind, "t-17", "ask" )
    assert decision.reason == ( None if allowed else "ASK-TEXT-FOR-" + state )


def test_an_ask_match_with_a_store_and_no_ticket_is_an_error():
    """
    Verify a consult that gives no ticket, or a state no table names, is refused.

    Ensures:
        - ValueError is raised for an opened state with no ticket and for an unknown state.

    Raises:
        - AssertionError when no error is raised.
    """
    with pytest.raises( ValueError ): gate.decide( [ build_consulted( gate.OPENED, None ) ], build_call( "git push --force" ), ROW )
    with pytest.raises( ValueError ): gate.decide( [ build_consulted( "weird", "t-1" ) ], build_call( "git push --force" ), ROW )


def test_an_ask_rule_returns_without_the_store_being_answered():
    """
    Verify the gate never waits on a person.

    Ensures:
        - Deciding over an ask rule with a pending ticket returns at once, a refusal naming the ticket.
        - The rule's consult function is called once for a matching call and not for a call the rule does not match.

    Raises:
        - AssertionError when the decision is not a refusal naming the ticket.
    """
    calls    = []
    consult  = lambda call, row: ( calls.append( call ), ( gate.PENDING, "t-9", "waiting" ) )[ 1 ]
    decision = gate.decide( [ Rule( "history", ASK, HISTORY.match, consult ) ], build_call( "git push --force" ), ROW )
    assert ( decision.allowed, decision.ticket, decision.reason, len( calls ) ) == ( False, "t-9", "waiting", 1 )
    gate.decide( [ Rule( "history", ASK, HISTORY.match, consult ) ], build_call( "ls" ), ROW )
    assert len( calls ) == 1                                    # a call the rule does not match consults no store


def test_the_refusal_text_is_prefixed_for_enforce_and_bare_for_ask_and_the_contract():
    """
    Verify build_refusal_text on each kind of rule.

    Ensures:
        - An enforce rule's text carries its name, and an ask rule's and the contract's do not.

    Raises:
        - AssertionError when a text differs.
    """
    assert gate.build_refusal_text( LIVENESS, "r" ) == "liveness: r"
    assert gate.build_refusal_text( HISTORY, "r" ) == "r"
    assert gate.build_refusal_text( CONTRACT, "r" ) == "r"


def test_the_written_order_is_kept_inside_one_mode():
    """
    Verify rules of one mode are read in the order they were written, not by name.

    Ensures:
        - Two enforce rules written `no_subagents` then `liveness` come out in that order.
        - When both match, the first written decides.

    Raises:
        - AssertionError when the order is sorted or the later rule decides.
    """
    first, second = Rule( "no_subagents", ENFORCE, lambda call, row: "a" ), Rule( "liveness", ENFORCE, lambda call, row: "b" )
    assert [ rule.name for rule in gate.order_rules( [ first, second ] ) ] == [ "no_subagents", "liveness" ]
    assert gate.decide( [ first, second ], build_call(), ROW ).rule == "no_subagents"
    assert gate.decide( [ second, first ], build_call(), ROW ).rule == "liveness"
