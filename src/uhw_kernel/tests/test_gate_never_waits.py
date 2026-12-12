"""
Unit test that the gate never waits on a person: an ask rule is answered at once.

The ticket store here never answers; the route must refuse the call naming the ticket and return.
"""
import asyncio

from uhw_kernel.gate import ASK, Rule
from uhw_kernel.tests.test_api import run
from uhw_kernel.tests.test_gate_route import build_harness, post_gate


def test_a_gate_that_asks_returns_at_once_without_the_store_being_answered( tmp_path ):
    """
    Verify the gate never waits on a person.

    Ensures:
        - An ask rule whose ticket store never answers is refused at once, naming the ticket.
        - The record is `gate.deny` for a pending ticket.

    Raises:
        - AssertionError when the route waits, or the reply or record differs.
    """
    consult = lambda call, row: ( "pending", "t-1", "history: waiting for the operator" )
    harness = build_harness( tmp_path, rules=[ Rule( "history", ASK, lambda call, row: "push", consult ) ] )
    response = run( asyncio.wait_for( post_gate( harness ), 5 ) )
    assert response.json() == { "allow": False, "reason": "history: waiting for the operator", "rule": "history", "mode": "ask", "ticket": "t-1" }
    assert [ kind for _, kind, _ in harness.persona_records ] == [ "gate.deny" ]
