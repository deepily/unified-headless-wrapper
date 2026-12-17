"""
Unit test for the kernel's wiring of the tool gate into its services.

Covers `build_gate_wiring` and `build_services`, so a served kernel never allows every call by default.
"""
import inspect
from types import SimpleNamespace

from uhw_kernel import gate, gate_rules, kernel_service

ROW = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w" )


def build_wiring( reader="strings" ):
    """Return the rules, the settle function and the reading for a fixed set of settings."""
    state   = SimpleNamespace( pairs={ "kernel lupin url": "http://localhost:8000", "kernel lupin key file": "/home/p/.lupin/k.key" },
                               values={ "kernel gate reader": reader, "kernel gate command line maximum bytes": 65536 }, trust_gate=None )
    context = SimpleNamespace( socket_path="/home/p/.lupin/kernel/kernel.sock" )
    host    = SimpleNamespace( begin_respin=lambda *arguments, **keywords: None, find_main_checkout_of=lambda row: "/main", write_persona_record=lambda *arguments: None )
    return kernel_service.build_gate_wiring( state, context, "/home/p", lambda name, fields: None, host, lambda card, **keywords: None )


def test_the_wiring_gives_every_rule_and_a_settle_function():
    """Verify the served rules name every rule of the plan, and settle is callable."""
    rules, settle, reading = build_wiring()
    assert reading is None
    names = sorted( rule.name for rule in rules )
    assert names == sorted( [ "contract", "unknown_builtin_tool", "no_subagents", "engine_login", "credential_read", "liveness", "database", "history", "kill", "credential_print", "direct_call" ] )
    assert callable( settle )


def test_a_call_the_rules_refuse_is_refused_through_the_wiring():
    """Verify a database command is refused and a plain one is allowed by the served rules."""
    rules, _, _ = build_wiring()
    build    = lambda command: gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": command }, "/w" )
    assert gate.decide( rules, build( "psql -h x" ), ROW ).rule == "database"
    assert gate.decide( rules, build( "ls" ), ROW ).allowed


def test_the_served_kernel_passes_the_wiring_to_its_services():
    """
    Verify `serve_kernel` builds the wiring and hands both parts to `build_services`.

    Ensures:
        - The source of `serve_kernel` calls `build_gate_wiring` and passes `gate_rules`, `settle_gate` and `gate_reading`.
    """
    source = inspect.getsource( kernel_service.serve_kernel )
    assert "build_gate_wiring(" in source and "gate_rules=rules" in source and "settle_gate=settle_gate" in source and "gate_reading=reading" in source


def test_under_observe_the_strings_table_decides_and_the_witness_holds_the_acts_table():
    """The deciding table is the eleven rules; the witness's lacks `history`."""
    rules, _, reading = build_wiring( "observe" )
    assert len( rules ) == 11 and reading.decides == "strings" and "history" not in [ rule.name for rule in reading.witness_rules ]


def test_under_acts_the_acts_table_decides_and_the_witness_holds_the_strings_table():
    """The deciding table lacks the two stood-in rules; the witness's is the eleven."""
    rules, _, reading = build_wiring( "acts" )
    assert "history" not in [ rule.name for rule in rules ] and reading.decides == "acts" and len( reading.witness_rules ) == 11
