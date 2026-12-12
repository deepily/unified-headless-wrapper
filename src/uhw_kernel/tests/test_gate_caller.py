"""
Unit tests for who may ask the gate: the caller must be the persona the body names.

Covers a witnessed scope that agrees and disagrees, no scope, an asserted name with and without every safeguard, and the operator.
"""
import pytest

from uhw_kernel.control_api import Caller, KernelError, PeerAddress, require_gate_caller
from uhw_kernel.tests.test_gate_route import BODY, HEADERS, PERSONA_ID, build_harness
from uhw_kernel.tests.test_api import run

SCOPE_OF = lambda persona_id: f"0::/user.slice/lupin-persona-{persona_id}.scope"
NO_SCOPE = "0::/user.slice/some-other.service"


async def ask_gate( harness, peer=None, headers=None, body=BODY ):
    """
    Post to the gate with a peer, as a process the socket named, or with none.

    Requires:
        - peer is a `PeerAddress` or None; headers are the request's own, with none by default.

    Ensures:
        - Returns the response to `POST /gate`.

    Raises:
        - nothing
    """
    async with harness.client( headers if headers is not None else {}, peer=peer ) as client:
        return await client.post( "/gate", json=body )


def build_scoped_harness( tmp_path, **options ):
    """
    Build a harness for a host that makes scopes.

    Requires:
        - options are those of `build_harness`.

    Ensures:
        - Returns a harness whose services say the host can make scopes.

    Raises:
        - nothing
    """
    harness = build_harness( tmp_path, **options )
    harness.services.host_can_scope = True
    return harness


def test_a_scope_that_agrees_with_the_body_is_judged_and_the_record_says_witnessed( tmp_path ):
    """
    Verify a witnessed persona asking about itself.

    Ensures:
        - The reply is 200 and the one record says `caller_identity` is `witnessed`.

    Raises:
        - AssertionError when the status or the word differs.
    """
    harness  = build_scoped_harness( tmp_path )
    response = run( ask_gate( harness, PeerAddress( "1001", 7, SCOPE_OF( PERSONA_ID ) ) ) )
    assert response.status_code == 200
    assert [ fields[ "caller_identity" ] for _, _, fields in harness.persona_records ] == [ "witnessed" ]


def test_a_scope_that_names_another_persona_is_403_and_nothing_is_judged( tmp_path ):
    """
    Verify a persona asking about another.

    Ensures:
        - 403 `not_your_persona` naming both personas, and no record of a call.

    Raises:
        - AssertionError when the status, the code, the sentence or the records differ.
    """
    harness  = build_scoped_harness( tmp_path )
    response = run( ask_gate( harness, PeerAddress( "1001", 7, SCOPE_OF( "bbbbbbbb" ) ) ) )
    error    = response.json()[ "error" ]
    assert ( response.status_code, error[ "code" ], harness.persona_records ) == ( 403, "not_your_persona", [] )
    assert "bbbbbbbb" in error[ "message" ] and PERSONA_ID in error[ "message" ] and "change" not in error[ "message" ]


def test_a_caller_in_no_personas_scope_is_the_operator_and_is_refused_with_declared_recorded( tmp_path ):
    """
    Verify the operator on a host that makes scopes, and on one that cannot.

    Ensures:
        - A caller in no persona's scope is refused 403 with the gate's own sentence.
        - On a host that cannot make scopes, a request with no `Lupin-Persona-Id` header is refused the same way.
        - Each refusal is written to the kernel log as `api.refused` with an actor whose identity is `declared`.

    Raises:
        - AssertionError when a status or record differs.
    """
    scoped   = build_scoped_harness( tmp_path / "a" )
    unscoped = build_harness( tmp_path / "b" )
    first    = run( ask_gate( scoped, PeerAddress( "1001", 7, NO_SCOPE ), { "Lupin-Client": "cli/0.0.1 api=1" } ) )
    second   = run( ask_gate( unscoped, None, { "Lupin-Client": "cli/0.0.1 api=1" } ) )
    assert ( first.status_code, second.status_code ) == ( 403, 403 )
    assert "no persona" in first.json()[ "error" ][ "message" ]
    for harness in ( scoped, unscoped ):
        [ ( kind, data ) ] = harness.kernel_records
        assert ( kind, data[ "code" ], data[ "actor" ][ "identity" ], data[ "actor" ][ "kind" ] ) == ( "api.refused", "not_your_persona", "declared", "operator" )
        assert harness.persona_records == []


def test_an_asserted_name_is_believed_unless_every_safeguard_is_required( tmp_path ):
    """
    Verify an asserted persona on a host that cannot make scopes.

    Ensures:
        - With no safeguard required the call is judged and the record says `asserted`.
        - Where every safeguard is required the request is refused 403 and nothing is written.

    Raises:
        - AssertionError when a status or a word differs.
    """
    relaxed = build_harness( tmp_path / "a" )
    strict  = build_harness( tmp_path / "b" )
    strict.services.every_safeguard_required = True
    assert run( ask_gate( relaxed, None, HEADERS ) ).status_code == 200
    assert [ fields[ "caller_identity" ] for _, _, fields in relaxed.persona_records ] == [ "asserted" ]
    refused = run( ask_gate( strict, None, HEADERS ) )
    assert ( refused.status_code, refused.json()[ "error" ][ "code" ], strict.persona_records ) == ( 403, "not_your_persona", [] )


def test_an_asserted_header_that_differs_from_the_body_is_403( tmp_path ):
    """
    Verify the header against the body on a host that cannot make scopes.

    Ensures:
        - A header naming another persona is refused 403, and nothing is written.

    Raises:
        - AssertionError when the status or the records differ.
    """
    harness  = build_harness( tmp_path )
    response = run( ask_gate( harness, None, { **HEADERS, "Lupin-Persona-Id": "bbbbbbbb" } ) )
    assert ( response.status_code, harness.persona_records ) == ( 403, [] )


@pytest.mark.parametrize( "caller, every_safeguard", [ ( Caller( "persona", "p1", "witnessed" ), False ), ( Caller( "persona", "p1", "witnessed" ), True ),
                                                       ( Caller( "persona", "p1", "asserted" ), False ) ] )
def test_the_check_lets_the_named_persona_through( caller, every_safeguard ):
    """
    Verify require_gate_caller on its own.

    Ensures:
        - A witnessed persona passes on any host, and an asserted one passes where not every safeguard is required.

    Raises:
        - KernelError when a caller that should pass is refused.
    """
    assert require_gate_caller( caller, "p1", every_safeguard ) is None


@pytest.mark.parametrize( "caller, every_safeguard", [ ( Caller( "operator", "cli", "declared" ), False ), ( Caller( "persona", "p2", "witnessed" ), False ),
                                                       ( Caller( "persona", "p1", "asserted" ), True ) ] )
def test_the_check_refuses_the_operator_another_persona_and_an_asserted_one_under_every_safeguard( caller, every_safeguard ):
    """
    Verify require_gate_caller's refusals.

    Ensures:
        - The operator, another persona, and an asserted persona where every safeguard is required are each refused `not_your_persona`.

    Raises:
        - AssertionError when no refusal is raised or its code differs.
    """
    with pytest.raises( KernelError ) as refusal: require_gate_caller( caller, "p1", every_safeguard )
    assert refusal.value.code == "not_your_persona"
