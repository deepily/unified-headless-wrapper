"""
Unit tests for `POST /gate`: its answers by state, its body, its record and its exemption.

Runs the application in process over the API test harness, with the persona calling as itself.
"""
import json
from types import SimpleNamespace

import pytest

from uhw_kernel.gate import ASK, ENFORCE, Rule
from uhw_kernel.tests.test_api import Harness, run

PERSONA_ID = "aaaaaaaa"
HEADERS    = { "Lupin-Persona-Id": PERSONA_ID, "Lupin-Client": "shim/0.9.1 api=1" }
PAYLOAD    = { "conversationId": "c-1", "rootConversationId": "c-1", "stepIdx": 3, "hookEventName": "PreToolUse",
               "toolCall": { "id": "toolu_01", "name": "run_command", "args": { "CommandLine": "ls" } } }
BODY       = { "persona_id": PERSONA_ID, "engine": "agy", "payload": PAYLOAD }


def build_harness( tmp_path, state="ready", rules=(), settle=None, session=None ):
    """
    Build a harness with one persona row, the gate's rules and an optional settle function.

    Requires:
        - tmp_path is a writable folder; rules is a sequence of `Rule` objects.

    Ensures:
        - Returns a `Harness` holding the row `aaaaaaaa`, with `gate_rules`, `settle_gate` and the session set as given.

    Raises:
        - nothing
    """
    harness = Harness( tmp_path, state=state )
    harness.add_row( PERSONA_ID, role="implementer", engine_version="1.5.1" )
    harness.services.gate_rules  = list( rules )
    harness.services.settle_gate = settle
    if session is not None: harness.sessions[ PERSONA_ID ] = session
    return harness


async def post_gate( harness, body=BODY, headers=None, content=None ):
    """
    Post to the gate as the persona and return the response.

    Requires:
        - content, when given, is the raw request body, sent as JSON text.

    Ensures:
        - Returns the response to `POST /gate` with the headers given, or the persona's own.

    Raises:
        - nothing
    """
    async with harness.client( headers or HEADERS ) as client:
        return await ( client.post( "/gate", content=content, headers={ "Content-Type": "application/json" } ) if content is not None else client.post( "/gate", json=body ) )


def test_a_call_no_rule_matches_is_allowed_and_recorded( tmp_path ):
    """
    Verify the plain allow.

    Ensures:
        - The reply is 200 `{ allow: true, reason: null, rule: null, mode: allow }`.
        - One `gate.allow` is written to the persona's log with the call's fields and the engine's identifiers.
        - The record says how the caller is known, as the request's identification gave it.

    Raises:
        - AssertionError when the reply or the record differs.
    """
    harness  = build_harness( tmp_path )
    response = run( post_gate( harness ) )
    assert ( response.status_code, response.json() ) == ( 200, { "allow": True, "reason": None, "rule": None, "mode": "allow" } )
    [ ( persona_id, kind, fields ) ] = harness.persona_records
    assert ( persona_id, kind ) == ( PERSONA_ID, "gate.allow" )
    assert ( fields[ "role" ], fields[ "engine_tool" ], fields[ "step" ], fields[ "conversation_id" ], fields[ "engine_call_id" ], fields[ "from_subagent" ] ) == ( "implementer", "run_command", 3, "c-1", "toolu_01", False )
    assert fields[ "call_id" ].startswith( "g-" ) and len( fields[ "args_sha256" ] ) == 64
    assert fields[ "caller_identity" ] == "asserted"                  # the harness's host cannot make scopes, so the persona's name is taken


def test_a_refusing_rule_answers_the_refusal_and_writes_gate_deny( tmp_path ):
    """
    Verify an enforce match.

    Ensures:
        - The reply names the rule, the mode and the reason; one `gate.deny` is written with the same reason.

    Raises:
        - AssertionError when the reply or the record differs.
    """
    harness  = build_harness( tmp_path, rules=[ Rule( "liveness", ENFORCE, lambda call, row: "no stopping" ) ] )
    response = run( post_gate( harness ) )
    assert response.json() == { "allow": False, "reason": "liveness: no stopping", "rule": "liveness", "mode": "enforce" }
    assert [ ( kind, fields[ "reason" ] ) for _, kind, fields in harness.persona_records ] == [ ( "gate.deny", "liveness: no stopping" ) ]


def test_the_rules_read_the_call_as_the_route_builds_it( tmp_path ):
    """
    Verify the call and the row a rule is given.

    Ensures:
        - The call is a `GateCall` with `engine`, `tool`, `engine_tool`, `from_subagent` and `shapes`, and the row is the persona's registry row.
        - A call whose conversation differs from its root has `from_subagent` true, and the record says so.

    Raises:
        - AssertionError when the call, the row or the mark differs.
    """
    seen     = []
    harness  = build_harness( tmp_path, rules=[ Rule( "watch", ENFORCE, lambda call, row: ( seen.append( ( call, row ) ), None )[ 1 ] ) ] )
    run( post_gate( harness, { **BODY, "payload": { **PAYLOAD, "conversationId": "c-2" } } ) )
    [ ( call, row ) ] = seen
    assert ( call.engine, call.engine_tool, call.from_subagent ) == ( "agy", "run_command", True )
    assert call.tool == "shell" and call.shapes[ 0 ][ "shape" ] == "shell" and call.shapes[ 0 ][ "arguments" ][ "cwd" ] == "/w"       # the row's workspace fills a missing folder
    assert row.persona_id == PERSONA_ID and row.role == "implementer"
    assert harness.persona_records[ 0 ][ 2 ][ "from_subagent" ] is True


def test_an_unknown_tool_gives_the_rules_no_shapes( tmp_path ):
    """
    Verify a tool the gate does not know, and a payload with no tool call at all.

    Ensures:
        - The tool is `other` with no shapes, and the call is still decided and answered, not failed.

    Raises:
        - AssertionError when the call differs.
    """
    seen    = []
    harness = build_harness( tmp_path, rules=[ Rule( "watch", ENFORCE, lambda call, row: ( seen.append( call ), None )[ 1 ] ) ] )
    for payload in ( { "toolCall": { "id": "x", "name": "swarm", "args": {} } }, {} ):
        assert run( post_gate( harness, { **BODY, "payload": payload } ) ).status_code == 200
    assert [ ( call.tool, call.shapes ) for call in seen ] == [ ( "other", () ), ( "other", () ) ]


def test_a_header_naming_a_contract_out_of_range_reaches_the_gate_and_no_other_route( tmp_path ):
    """
    Verify the gate's exemption from the contract check.

    Ensures:
        - `api=99` gets 200 here and 426 on `/whoami`.

    Raises:
        - AssertionError when a status differs.
    """
    harness = build_harness( tmp_path )
    headers = { **HEADERS, "Lupin-Client": "shim/0.9.1 api=99" }
    async def both():
        """
        Ask the gate and then `/whoami` with the one header.

        Requires:
            - Runs on the test's own event loop.

        Ensures:
            - Returns the two responses, the gate's first.

        Raises:
            - nothing
        """
        gate = await post_gate( harness, headers=headers )
        async with harness.client( headers ) as client: return gate, await client.get( "/whoami" )
    gate, whoami = run( both() )
    assert ( gate.status_code, whoami.status_code ) == ( 200, 426 )


def test_the_gate_answers_while_stopping_and_refuses_while_starting( tmp_path ):
    """
    Verify the route in each kernel state.

    Ensures:
        - A stopping kernel answers 200, and a starting kernel answers 503 `kernel_starting`.

    Raises:
        - AssertionError when a status or code differs.
    """
    assert run( post_gate( build_harness( tmp_path / "a", state="stopping" ) ) ).status_code == 200
    starting = run( post_gate( build_harness( tmp_path / "b", state="starting" ) ) )
    assert ( starting.status_code, starting.json()[ "error" ][ "code" ] ) == ( 503, "kernel_starting" )


def test_a_persona_no_row_names_is_404( tmp_path ):
    """
    Verify the lookup of the row.

    Ensures:
        - 404 `persona_not_found`, and no record written.

    Raises:
        - AssertionError when the status, the code or the records differ.
    """
    harness  = build_harness( tmp_path )
    response = run( post_gate( harness, { **BODY, "persona_id": "zzzzzzzz" }, headers={ **HEADERS, "Lupin-Persona-Id": "zzzzzzzz" } ) )
    assert ( response.status_code, response.json()[ "error" ][ "code" ], harness.persona_records ) == ( 404, "persona_not_found", [] )


def test_a_body_that_is_not_json_is_400_and_an_unknown_field_is_422( tmp_path ):
    """
    Verify the body's checks.

    Ensures:
        - Text that is not JSON gives 400 `malformed_request`.
        - A body with a field the model does not declare gives 422 `unknown_field`.

    Raises:
        - AssertionError when a status or code differs.
    """
    harness = build_harness( tmp_path )
    broken  = run( post_gate( harness, content="{not json" ) )
    extra   = run( post_gate( harness, { **BODY, "surprise": 1 } ) )
    assert ( broken.status_code, broken.json()[ "error" ][ "code" ] ) == ( 400, "malformed_request" )
    assert ( extra.status_code, extra.json()[ "error" ][ "code" ] ) == ( 422, "unknown_field" )


def test_settle_gate_gets_the_row_the_call_the_decision_and_the_sessions_engine_version( tmp_path ):
    """
    Verify the hook for the rules' side effects.

    Ensures:
        - It is awaited once, with the row, the call, the decision and the engine version of the persona's session.
        - With no session, the row's own engine version is given.

    Raises:
        - AssertionError when an argument differs.
    """
    given = []
    async def settle( row, call, decision, engine_version ):
        """
        Remember what the route gave.

        Requires:
            - The route awaits this with the row, the call, the decision and the engine version.

        Ensures:
            - Appends the persona, the engine tool, the deciding rule and the engine version to `given`.

        Raises:
            - nothing
        """
        given.append( ( row.persona_id, call.engine_tool, decision.rule, engine_version ) )
    session = SimpleNamespace( identity=SimpleNamespace( engine_version="1.5.27" ) )
    run( post_gate( build_harness( tmp_path / "a", rules=[ Rule( "liveness", ENFORCE, lambda call, row: "no" ) ], settle=settle, session=session ) ) )
    run( post_gate( build_harness( tmp_path / "b", settle=settle ) ) )
    assert given == [ ( PERSONA_ID, "run_command", "liveness", "1.5.27" ), ( PERSONA_ID, "run_command", None, "1.5.1" ) ]


async def post_with_lines( harness, lines, headers=None ):
    """
    Post the standard call with kept lines and return the response.

    Requires:
        - lines is the list to send as `unreachable`.

    Ensures:
        - Returns the response to `POST /gate`.

    Raises:
        - nothing
    """
    return await post_gate( harness, { **BODY, "unreachable": lines }, headers )


LINE  = { "decision": "deny", "waited_ms": 30000, "at": "2026-12-10T16:05:11-05:00" }
OTHER = { "decision": "allow", "waited_ms": 0, "at": None }


def test_each_carried_line_is_one_gate_unreachable_written_before_the_call_is_judged( tmp_path ):
    """
    Verify the kept lines the shim hands over.

    Ensures:
        - One line gives one `gate.unreachable`, two give two, and none gives none.
        - The record carries `decision`, `waited_ms` and `decided_at`, and comes before the call's own record.

    Raises:
        - AssertionError when the records differ.
    """
    for lines, expected in ( ( [], 0 ), ( [ LINE ], 1 ), ( [ LINE, OTHER ], 2 ) ):
        harness = build_harness( tmp_path / str( expected ) )
        assert run( post_with_lines( harness, lines ) ).status_code == 200
        kinds = [ kind for _, kind, _ in harness.persona_records ]
        assert kinds == [ "gate.unreachable" ] * expected + [ "gate.allow" ]
    assert harness.persona_records[ 0 ][ 2 ] == { "decision": "deny", "waited_ms": 30000, "decided_at": "2026-12-10T16:05:11-05:00" }
    assert harness.persona_records[ 1 ][ 2 ] == { "decision": "allow", "waited_ms": 0, "decided_at": None }


@pytest.mark.parametrize( "bad", [ { "decision": "deny" }, { "waited_ms": 5 }, { "decision": "deny", "waited_ms": "30000" }, { "decision": "maybe", "waited_ms": 5 },
                                   { "decision": "allow", "waited_ms": True }, { "decision": 1, "waited_ms": 5 }, "text", 7, None, [ 1 ] ] )
def test_a_line_the_gate_cannot_read_is_skipped_and_the_call_is_still_answered( tmp_path, bad ):
    """
    Verify an unreadable line changes no verdict.

    Ensures:
        - A line with a missing field, a field of the wrong type, or no object at all leaves no record.
        - The good line beside it is written, and the call is judged and answered 200.

    Raises:
        - AssertionError when a record is written for the bad line or the call is refused.
    """
    harness  = build_harness( tmp_path )
    response = run( post_with_lines( harness, [ bad, LINE ] ) )
    assert response.status_code == 200
    assert [ kind for _, kind, _ in harness.persona_records ] == [ "gate.unreachable", "gate.allow" ]


def test_a_refused_caller_and_an_unknown_persona_write_no_kept_line( tmp_path ):
    """
    Verify nothing is written before the caller and the row pass.

    Ensures:
        - A 403 (another persona's header) and a 404 (no such row) leave no record, so the shim keeps its lines.

    Raises:
        - AssertionError when a record is written.
    """
    harness = build_harness( tmp_path )
    refused = run( post_with_lines( harness, [ LINE ], { **HEADERS, "Lupin-Persona-Id": "bbbbbbbb" } ) )
    absent  = run( post_gate( harness, { **BODY, "persona_id": "zzzzzzzz", "unreachable": [ LINE ] }, headers={ **HEADERS, "Lupin-Persona-Id": "zzzzzzzz" } ) )
    assert ( refused.status_code, absent.status_code, harness.persona_records ) == ( 403, 404, [] )


def test_a_body_with_kept_lines_and_an_unknown_field_is_422( tmp_path ):
    """
    Verify the house rule `extra=forbid` still holds beside `unreachable`.

    Ensures:
        - 422 `unknown_field`, and nothing written.

    Raises:
        - AssertionError when the status or the records differ.
    """
    harness  = build_harness( tmp_path )
    response = run( post_gate( harness, { **BODY, "unreachable": [ LINE ], "surprise": 1 } ) )
    assert ( response.status_code, response.json()[ "error" ][ "code" ], harness.persona_records ) == ( 422, "unknown_field", [] )


@pytest.mark.parametrize( "at, expected", [ ( "", None ), ( "   ", None ), ( 5, None ), ( [ "t" ], None ), ( None, None ), ( "2026-12-10T16:05:11-05:00", "2026-12-10T16:05:11-05:00" ) ] )
def test_decided_at_is_a_string_or_null_whatever_the_line_carries( tmp_path, at, expected ):
    """
    Verify the kept time is a non-blank string or null on the written record.

    Ensures:
        - A blank, numeric, list or missing `at` gives `decided_at: null`; a real time is written as given.

    Raises:
        - AssertionError when `decided_at` is written raw.
    """
    harness = build_harness( tmp_path )
    run( post_with_lines( harness, [ { "decision": "deny", "waited_ms": 3, "at": at } ] ) )
    assert harness.persona_records[ 0 ][ 2 ][ "decided_at" ] == expected
