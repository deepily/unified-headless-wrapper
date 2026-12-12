"""
Unit test for the kernel's wiring of the tool gate into its services.

Covers `build_gate_wiring` and `build_services`, so a served kernel never allows every call by default.
"""
import inspect
from types import SimpleNamespace

from uhw_kernel import gate, kernel_service
from uhw_kernel.api import build_gate_call

ROW = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w" )


def build_wiring():
    """Return the rules and the settle function for a fixed set of settings."""
    state   = SimpleNamespace( pairs={ "kernel lupin url": "http://localhost:8000", "kernel lupin key file": "/home/p/.lupin/k.key" } )
    context = SimpleNamespace( socket_path="/home/p/.lupin/kernel/kernel.sock" )
    host    = SimpleNamespace( begin_respin=lambda *arguments, **keywords: None )
    return kernel_service.build_gate_wiring( state, context, "/home/p", lambda name, fields: None, host, lambda card, **keywords: None )


def test_the_wiring_gives_every_rule_and_a_settle_function():
    """Verify the served rules name every rule of the plan, and settle is callable."""
    rules, settle = build_wiring()
    names = sorted( rule.name for rule in rules )
    assert names == sorted( [ "contract", "unknown_builtin_tool", "no_subagents", "engine_login", "credential_read", "liveness", "database", "history", "kill", "credential_print", "direct_call" ] )
    assert callable( settle )


def test_a_call_the_rules_refuse_is_refused_through_the_wiring():
    """Verify a database command is refused and a plain one is allowed by the served rules."""
    rules, _ = build_wiring()
    read     = lambda command: { "engine_tool": "run_command", "engine_arguments": { "CommandLine": command }, "conversation_id": "c", "root_conversation_id": "c", "parent_conversation_id": None }
    assert gate.decide( rules, build_gate_call( "agy", read( "psql -h x" ), "/w" ), ROW ).rule == "database"
    assert gate.decide( rules, build_gate_call( "agy", read( "ls" ), "/w" ), ROW ).allowed


def test_the_served_kernel_passes_the_wiring_to_its_services():
    """
    Verify `serve_kernel` builds the wiring and hands both parts to `build_services`.

    Ensures:
        - The source of `serve_kernel` calls `build_gate_wiring` and passes `gate_rules` and `settle_gate`.
    """
    source = inspect.getsource( kernel_service.serve_kernel )
    assert "build_gate_wiring(" in source and "gate_rules=rules" in source and "settle_gate=settle_gate" in source
