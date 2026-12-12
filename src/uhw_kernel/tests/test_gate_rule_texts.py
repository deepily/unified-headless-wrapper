"""
Unit test for the texts a persona reads from the gate, each compared byte for byte.

The expected strings are copied here from the plan's table of those texts. The four ticket texts come from the tool approvals spec, section 4.3. A test does not read the plan.
"""
from types import SimpleNamespace

from uhw_kernel import builtin_tools, gate, gate_rules as rules

ROW = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w" )

# Copied from the plan's table "The texts a persona reads": the refusal, whole.
REFUSALS = {
    "database"     : "database: a persona may not run commands against Lupin's database directly; use Lupin's API, or ask your manager",
    "liveness"     : "liveness: a persona may not stop the kernel, Lupin or its database; ask your manager",
    "no_subagents" : "no_subagents: this role may not start in-process subagents; ask your manager for another persona",
    "engine_login" : "engine_login: a persona may not sign the engine in or out, or edit its sign-in files; the sign-in is the operator's, so ask your manager",
}
UNKNOWN_TOOL = "unknown_builtin_tool: the tool <name> is not one a persona may use on this engine; <instead>"
NO_STORE     = "<rule>: this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it"
CONTRACT     = "The kernel was upgraded and this persona's tools are too old; every tool call is refused until this turn ends, and the persona then restarts. Finish your turn."
# Copied from the tool approvals spec, section 4.3, with a fixed ticket `ask-1` and the answerer `human`.
TICKET_TEXTS = {
    "opened"  : "needs approval · ticket ask-1 · call ask_wait( \"ask-1\" ); when it returns answered:yes, repeat this exact call",
    "pending" : "approval pending · ticket ask-1 · call ask_wait( \"ask-1\" )",
    "refused" : "refused by human: not now",
    "no_reason" : "refused by human: no reason given",
    "used"    : "approval ask-1 already used; ask again",
}


def test_each_enforce_refusal_reads_as_the_table_words_it():
    """
    Verify the four enforce refusals, with `gate`'s prefix, match the table byte for byte.

    Ensures:
        - The reason constants and the prefix `gate` adds give the whole refusal.
    """
    for name, expected in REFUSALS.items():
        rule = gate.Rule( name, gate.ENFORCE, lambda call, row: None )
        assert gate.build_refusal_text( rule, rules.REASONS[ name ] ) == expected, name
    assert rules.REASONS == { "database": rules.DATABASE_REASON, "liveness": rules.LIVENESS_REASON, "no_subagents": rules.NO_SUBAGENTS_REASON, "engine_login": rules.ENGINE_LOGIN_REASON }


def test_the_contracts_sentence_stands_unprefixed():
    """Verify the contract's sentence is the table's and `gate` adds no prefix to it."""
    assert rules.CONTRACT_SENTENCE == CONTRACT
    assert gate.build_refusal_text( gate.Rule( "contract", gate.ENFORCE, lambda call, row: None ), rules.CONTRACT_SENTENCE ) == CONTRACT


def test_the_unknown_tool_refusal_with_its_placeholders_filled():
    """
    Verify the unknown-tool refusal reads as the table words it, placeholders filled.

    Ensures:
        - A tool with an entry ends in its plain words; a tool with none ends in the default words.
    """
    rule  = gate.Rule( "unknown_builtin_tool", gate.ENFORCE, lambda call, row: None )
    entry = builtin_tools.find_instead_entry( "swarm" )
    text  = gate.build_refusal_text( rule, rules.build_unknown_tool_reason( "swarm", entry ) )
    assert text == UNKNOWN_TOOL.replace( "<name>", "swarm" ).replace( "<instead>", "ask your manager for another persona" )
    text  = gate.build_refusal_text( rule, rules.build_unknown_tool_reason( "teleport" ) )
    assert text == UNKNOWN_TOOL.replace( "<name>", "teleport" ).replace( "<instead>", "use the tools on your list, or ask your manager" )


def test_an_ask_rule_with_no_store_reads_as_the_table_words_it():
    """Verify an ask rule's plain refusal on a host with no store matches the table."""
    ask = rules.build_rules( "/home/p", "~/.lupin/k.key", "http://localhost:8000", "/s.sock", 1 )
    for name, command in ( ( "history", "git push --force origin main" ), ( "kill", "kill 1" ) ):
        call     = build_call( command )
        decision = gate.decide( ask, call, ROW )
        assert decision.reason == NO_STORE.replace( "<rule>", name ), name


def build_call( command ):
    """Return the route's call for one `run_command` line."""
    from uhw_kernel.api import build_gate_call
    return build_gate_call( "agy", { "engine_tool": "run_command", "engine_arguments": { "CommandLine": command }, "conversation_id": "c", "root_conversation_id": "c", "parent_conversation_id": None }, "/w" )


def test_the_four_ticket_texts_match_the_spec_byte_for_byte():
    """
    Verify the four ticket texts, filled with a fixed ticket, match the tool approvals spec.

    Ensures:
        - Opened, pending, refused with and without a message, and used.
    """
    ticket = rules.Ticket( "ask-1", "answered", "no", "human", "not now" )
    assert rules.build_ticket_text( "opened", ticket ) == TICKET_TEXTS[ "opened" ]
    assert rules.build_ticket_text( "pending", ticket ) == TICKET_TEXTS[ "pending" ]
    assert rules.build_ticket_text( "refused", ticket ) == TICKET_TEXTS[ "refused" ]
    ticket.message = None
    assert rules.build_ticket_text( "refused", ticket ) == TICKET_TEXTS[ "no_reason" ]
    assert rules.build_ticket_text( "refused", ticket, used=True ) == TICKET_TEXTS[ "used" ]
