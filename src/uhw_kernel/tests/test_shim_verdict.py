"""
Unit tests for the shim's verdict text: both pairs of keys in one object.

Covers an allow, a refusal with a reason, and a refusal with none, each compared with the exact text the engine reads.
"""
import json

from uhw_kernel.shim import jetski_family_hook as shim

ALLOW_TEXT = '{"decision": "allow", "allow_tool": true}'


def test_an_allow_prints_both_pairs_byte_for_byte():
    """
    Verify the allow text.

    Ensures:
        - build_verdict( True ) is exactly `{"decision": "allow", "allow_tool": true}`.
        - build_policy_verdict( "allow" ) is the same text.

    Raises:
        - AssertionError when the text differs by a byte.
    """
    assert shim.build_verdict( True ) == ALLOW_TEXT
    assert shim.build_policy_verdict( shim.ALLOW ) == ALLOW_TEXT


def test_a_refusal_prints_both_pairs_with_the_reason_twice_byte_for_byte():
    """
    Verify the refusal text.

    Ensures:
        - The text is exactly `decision`, `reason`, `allow_tool` and `deny_reason`, in that order, keys at the top level.
        - The two reasons are the one string, and a non-ASCII character is written unescaped.

    Raises:
        - AssertionError when the text differs by a byte.
    """
    assert shim.build_verdict( False, "database: no" ) == '{"decision": "deny", "reason": "database: no", "allow_tool": false, "deny_reason": "database: no"}'
    assert shim.build_verdict( False, "é" ) == '{"decision": "deny", "reason": "é", "allow_tool": false, "deny_reason": "é"}'


def test_a_refusal_never_has_an_empty_reason():
    """
    Verify the shim's own reason stands in for a missing or blank one.

    Ensures:
        - None, an empty string, blank text and a non-string each give the no-reason sentence in both reason keys.

    Raises:
        - AssertionError when a reason is empty or differs.
    """
    for reason in ( None, "", "   ", 7 ):
        printed = json.loads( shim.build_verdict( False, reason ) )
        assert printed[ "reason" ] == printed[ "deny_reason" ] == shim.NO_REASON_GIVEN != ""


def test_the_policy_refusal_carries_the_shims_own_reason_in_both_keys():
    """
    Verify the verdict printed when the kernel gave none and the policy says deny.

    Ensures:
        - Any decision but exactly `allow` gives a refusal whose two reasons are the unreachable sentence, naming rule `kernel_unreachable`.

    Raises:
        - AssertionError when the text differs.
    """
    expected = ( "kernel_unreachable: no tool may run while the kernel cannot be reached; end your turn and say so in your reply" )
    for decision in ( "deny", "ALLOW", "", None ):
        printed = json.loads( shim.build_policy_verdict( decision ) )
        assert printed == { "decision": "deny", "reason": expected, "allow_tool": False, "deny_reason": expected }


def test_a_gates_refusal_is_printed_with_its_reason_in_both_pairs():
    """
    Verify `run` turns a gate's `{ allow: false, reason }` into the doubled refusal.

    Ensures:
        - The printed text equals `build_verdict( False, reason )`.
        - A gate's allow prints the allow text.

    Raises:
        - AssertionError when the printed text differs.
    """
    environment = { shim.PERSONA_VARIABLE: "p1", shim.ENGINE_VARIABLE: "agy", shim.RETRY_SECONDS_VARIABLE: "0", shim.DECISION_VARIABLE: "deny" }
    answer = lambda allow, reason: lambda headers, body, seconds: ( 200, { "allow": allow, "reason": reason } )
    for send, expected in ( ( answer( False, "liveness: no" ), shim.build_verdict( False, "liveness: no" ) ), ( answer( True, None ), ALLOW_TEXT ) ):
        assert shim.run( "{}", environment, "/nonexistent-home", send, lambda: 0.0, lambda seconds: None, lambda: None ) == expected
