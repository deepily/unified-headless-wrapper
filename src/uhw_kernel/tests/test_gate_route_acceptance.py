"""
Acceptance tests for `POST /gate`, its caller check, its records and the kept lines.

Written from the plan's cells alone, apart from the code.
The route's own tests cover the states, the exemption from the contract check, the body and who is calling.
They cover the record of each call, the rule that the gate never waits on a person, and the body's `unreachable` list.
The table and the decision are in `test_builtin_tool_table_acceptance.py` and `test_gate_acceptance.py`.
The start's reading of kept lines is in `test_gate_start_acceptance.py`.

Names these tests guess, each one edit at the merge:
- the route's path `/gate`
- the harness's `services.post_card` and `services.host_class`, listed in `gate_route_support`
- the persona log writer, which returns a future for each record
- the error words `not_your_persona`, `persona_not_found`, `kernel_starting`, `malformed_request` and `unknown_field`
"""
import asyncio

from uhw_kernel.tests.fakes.hook_support import build_hook_payload
from uhw_kernel.tests.gate_route_support import ( CALL_ID_FORM, PERSONA_ID, GateHarness, build_headers,
                                                  build_shell_payload, build_stranger, build_witness )
from uhw_kernel.tests.test_api import run

REFUSED_COMMAND = "systemctl stop lupin-kernel"        # `N7`'s liveness rule refuses it, whoever asks


def error_code( response ):
    """Return the code of an error body."""
    return response.json()[ "error" ][ "code" ]


# ---------------------------------------------------------------- `M1`: the route

def test_m1_an_allowed_call_is_answered_with_the_four_fields_and_one_allow_record( tmp_path ):
    """
    Verify `POST /gate` answers an allowed call and writes one `gate.allow` with no rule.

    Ensures:
        - the answer is 200 with `allow` true, `reason` null, `rule` null and `mode` allow
        - the persona's log holds exactly one gate record, a `gate.allow` with `rule` null and `mode` allow
    """
    async def go():
        """Post one harmless call."""
        harness  = GateHarness( tmp_path )
        response = await harness.post_gate( build_shell_payload( "ls" ) )
        await harness.finish()
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 200
    assert { key: response.json()[ key ] for key in ( "allow", "reason", "rule", "mode" ) } == { "allow": True, "reason": None, "rule": None, "mode": "allow" }
    assert [ kind for kind, data in records ] == [ "gate.allow" ]
    assert records[ 0 ][ 1 ][ "rule" ] is None and records[ 0 ][ 1 ][ "mode" ] == "allow"


def test_m1_the_route_answers_503_while_the_kernel_is_starting( tmp_path ):
    """Verify a call during the start gets 503 `kernel_starting` and writes no record."""
    async def go():
        """Post while the state is `starting`."""
        harness  = GateHarness( tmp_path, state="starting" )
        response = await harness.post_gate( build_shell_payload( "ls" ) )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 503 and error_code( response ) == "kernel_starting"
    assert records == []


def test_m1_the_route_is_answered_while_the_kernel_is_stopping( tmp_path ):
    """
    Verify a call while the kernel stops is judged and answered.

    Where another route that changes the fleet is refused.
    """
    async def go():
        """Post to `/gate` and to a refused route while the state is `stopping`."""
        harness  = GateHarness( tmp_path, state="stopping" )
        gate     = await harness.post_gate( build_shell_payload( "ls" ) )
        async with harness.client( headers=build_headers( None, "cli/0.0.1 api=1" ) ) as client:
            other = await client.post( f"/personas/{PERSONA_ID}/respin", json={} )
        return gate, other
    gate, other = run( go() )
    assert gate.status_code == 200 and gate.json()[ "allow" ] is True
    assert other.status_code == 503


def test_m1_a_persona_no_row_names_gets_404_and_nothing_is_written( tmp_path ):
    """
    Verify a body naming a persona with no row gets 404 `persona_not_found`.

    With no gate record.
    """
    async def go():
        """Post for the persona `ffffffff`, naming it in the header too."""
        harness  = GateHarness( tmp_path )
        response = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( "ffffffff" ), persona_id="ffffffff" )
        return response, harness.of_kind(), harness.kernel_of_kind( "gate." )
    response, persona_records, kernel_records = run( go() )
    assert response.status_code == 404 and error_code( response ) == "persona_not_found"
    assert persona_records == [] and kernel_records == []


def test_m1_a_contract_out_of_range_reaches_the_gate_and_is_refused_on_every_other_route( tmp_path ):
    """
    Verify the route is exempt from the contract check.

    Ensures:
        - a header naming contract 99 and one naming contract 0 get 200 from `/gate`
        - the same header gets 426 on `GET /personas`
    """
    async def go():
        """Post to `/gate` and `/personas` with out-of-range contract numbers."""
        harness = GateHarness( tmp_path )
        seen    = []
        for number in ( 99, 0 ):
            gate = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( PERSONA_ID, f"shim/0.0.1 api={number}" ) )
            async with harness.client( headers=build_headers( PERSONA_ID, f"shim/0.0.1 api={number}" ) ) as client:
                other = await client.get( "/personas" )
            seen.append( ( gate.status_code, other.status_code ) )
        return seen
    assert run( go() ) == [ ( 200, 426 ), ( 200, 426 ) ]


def test_m1_a_body_that_is_not_json_gets_400_and_an_unknown_field_gets_422( tmp_path ):
    """
    Verify the body's two refusals: not JSON gives `malformed_request`.

    An unknown field gives `unknown_field`.
    """
    async def go():
        """Post a text body and a body with a field of no name the route knows."""
        harness = GateHarness( tmp_path )
        async with harness.client( headers=build_headers() ) as client:
            text    = await client.post( "/gate", content=b"not json", headers={ "Content-Type": "application/json" } )
            unknown = await client.post( "/gate", json={ "persona_id": PERSONA_ID, "engine": "agy", "payload": build_shell_payload( "ls" ), "colour": "red" } )
        return text, unknown, harness.of_kind()
    text, unknown, records = run( go() )
    assert text.status_code == 400 and error_code( text ) == "malformed_request"
    assert unknown.status_code == 422 and error_code( unknown ) == "unknown_field"
    assert records == []


def test_m1_an_unknown_tool_record_carries_the_engine_version_of_the_session_not_the_payloads( tmp_path, monkeypatch ):
    """
    Verify `gate.unknown_tool`'s `engine_version` is the session identity's.

    Ensures:
        - the kernel's log holds one `gate.unknown_tool` whose `engine_version` equals the session's
        - a version the payload tries to carry is not used
    """
    monkeypatch.setenv( "HOME", str( tmp_path / "home" ) )
    async def go():
        """Post a call of a tool in no row, with a payload that names another version."""
        harness = GateHarness( tmp_path, engine_version="9.9.9-session" )
        payload = build_hook_payload( "teleport", { "Where": "home" } )
        payload[ "engineVersion" ] = "0.0.0-payload"
        response = await harness.post_gate( payload )
        await harness.finish()
        return response, harness.kernel_of_kind( "gate.unknown_tool" )
    response, records = run( go() )
    assert response.status_code == 200 and response.json()[ "allow" ] is False and response.json()[ "rule" ] == "unknown_builtin_tool"
    assert len( records ) == 1 and records[ 0 ][ 1 ][ "engine_version" ] == "9.9.9-session"


# ---------------------------------------------------------------- `M2`: who is calling

def test_m2_a_witnessed_caller_who_is_the_persona_the_body_names_is_judged_and_marked_witnessed( tmp_path ):
    """
    Verify scope and body agree on a host that makes scopes: judged.

    With `caller_identity` witnessed on the record.
    """
    async def go():
        """Post from a process in the persona's own scope."""
        harness  = GateHarness( tmp_path, host_can_scope=True )
        response = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( None ), peer=build_witness() )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 200 and records[ 0 ][ 1 ][ "caller_identity" ] == "witnessed"


def test_m2_a_witnessed_caller_in_another_persona_scope_is_refused_403_and_nothing_is_judged( tmp_path ):
    """
    Verify scope and body disagree: 403 `not_your_persona`, no gate record.

    And the sentence is about a tool call, not about changing a persona.
    """
    async def go():
        """Post from a process in another persona's scope."""
        harness  = GateHarness( tmp_path, host_can_scope=True )
        response = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( None ), peer=build_witness( "99999999" ) )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 403 and error_code( response ) == "not_your_persona"
    assert "cannot change persona" not in response.json()[ "error" ][ "message" ]
    assert records == []


def test_m2_a_caller_in_no_persona_scope_on_a_host_that_makes_scopes_is_refused_403_and_the_refusal_is_recorded_declared( tmp_path ):
    """
    Verify the operator is refused on every host.

    Ensures:
        - a process in no persona's scope gets 403 and no gate record is written
        - the kernel's log holds the control API's refusal record carrying the actor with `identity` declared
    """
    async def go():
        """Post from a stranger process, with the persona's name in the body."""
        harness  = GateHarness( tmp_path, host_can_scope=True )
        response = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( None ), peer=build_stranger() )
        return response, harness.of_kind(), harness.kernel_of_kind( "api.refused" )
    response, records, refusals = run( go() )
    assert response.status_code == 403 and records == []
    assert len( refusals ) == 1 and refusals[ 0 ][ 1 ][ "actor" ][ "identity" ] == "declared" and refusals[ 0 ][ 1 ][ "route" ] == "POST /gate"


def test_m2_an_asserted_name_on_a_host_that_cannot_make_scopes_is_believed_and_marked_asserted( tmp_path ):
    """
    Verify the header naming the body's persona is believed where scopes cannot be made.

    And the record says `asserted`.
    """
    async def go():
        """Post with the header and no peer."""
        harness  = GateHarness( tmp_path, host_can_scope=False, host_class="development" )
        response = await harness.post_gate( build_shell_payload( "ls" ) )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 200 and records[ 0 ][ 1 ][ "caller_identity" ] == "asserted"


def test_m2_an_asserted_name_where_every_safeguard_is_required_is_refused( tmp_path ):
    """Verify a production host refuses an asserted name with 403 and judges nothing."""
    async def go():
        """Post the same call to a production host."""
        harness  = GateHarness( tmp_path, host_can_scope=False, host_class="production" )
        response = await harness.post_gate( build_shell_payload( "ls" ) )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 403 and records == []


def test_m2_an_asserted_header_that_differs_from_the_body_is_refused_403( tmp_path ):
    """
    Verify a header naming one persona.

    A body naming another is refused 403 `not_your_persona`, with no gate record.
    """
    async def go():
        """Post a body for the persona with another persona's header."""
        harness  = GateHarness( tmp_path, host_can_scope=False )
        response = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( "99999999" ) )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 403 and error_code( response ) == "not_your_persona" and records == []


def test_m2_a_request_with_no_header_on_a_host_that_cannot_make_scopes_is_refused_403( tmp_path ):
    """
    Verify the last line of `identify_caller`: no `Lupin-Persona-Id` gives the operator.

    And the operator is refused on the gate.
    """
    async def go():
        """Post with no persona header."""
        harness  = GateHarness( tmp_path, host_can_scope=False )
        response = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( None ) )
        return response, harness.of_kind()
    response, records = run( go() )
    assert response.status_code == 403 and records == []


def test_m2_the_existing_function_and_message_stay_for_the_routes_that_change_a_persona( tmp_path ):
    """Verify a route that changes a persona still says "cannot change persona"."""
    async def go():
        """Patch another persona's topic as a persona."""
        harness = GateHarness( tmp_path, host_can_scope=False )
        harness.add_row( "99999999", role="implementer", state="idle" )
        async with harness.client( headers=build_headers( PERSONA_ID ) ) as client:
            return await client.patch( "/personas/99999999", json={ "topic": "x" } )
    response = run( go() )
    assert response.status_code == 403 and "cannot change persona" in response.json()[ "error" ][ "message" ]


# ---------------------------------------------------------------- `M5`: one record for each call

def test_m5_a_refusal_record_carries_every_field_the_plan_names( tmp_path ):
    """
    Verify each field of a `gate.deny`.

    Ensures:
        - `rule`, `role`, `tool`, `engine_tool`, `call_id`, `args_sha256`, `mode`, `reason`, `step`, `conversation_id`, `engine_call_id`,
          `root_conversation_id`, `from_subagent` and `caller_identity` are present with their values
        - `call_id` is `g-` and twelve lowercase hex digits; `tool` is the neutral name and `engine_tool` the engine's
        - `parent_conversation_id` is absent where the engine sent none
    """
    async def go():
        """Post a refused call."""
        harness  = GateHarness( tmp_path )
        response = await harness.post_gate( build_shell_payload( REFUSED_COMMAND, step=7, conversation_id="c-9", root_conversation_id="c-9", call_id="toolu_77" ) )
        return response, harness.of_kind()
    response, records = run( go() )
    ( kind, data ), = records
    assert kind == "gate.deny" and response.json()[ "allow" ] is False
    assert CALL_ID_FORM.match( data[ "call_id" ] ) and len( data[ "args_sha256" ] ) == 64
    assert { key: data[ key ] for key in ( "rule", "role", "tool", "engine_tool", "mode", "step", "conversation_id", "engine_call_id", "root_conversation_id", "from_subagent", "caller_identity" ) } == {
        "rule": "liveness", "role": "implementer", "tool": "shell", "engine_tool": "run_command", "mode": "enforce", "step": 7, "conversation_id": "c-9",
        "engine_call_id": "toolu_77", "root_conversation_id": "c-9", "from_subagent": False, "caller_identity": "asserted" }
    assert data[ "reason" ] == response.json()[ "reason" ] and "parent_conversation_id" not in data


def test_m5_an_allow_that_matched_no_rule_is_written_and_each_call_gets_a_new_call_id( tmp_path ):
    """
    Verify two allowed calls leave two `gate.allow` lines with rule null, mode allow.

    And different identifiers.
    """
    async def go():
        """Post two harmless calls."""
        harness = GateHarness( tmp_path )
        await harness.post_gate( build_shell_payload( "ls" ) )
        await harness.post_gate( build_shell_payload( "ls" ) )
        return harness.of_kind()
    records = run( go() )
    assert [ kind for kind, data in records ] == [ "gate.allow", "gate.allow" ]
    assert all( data[ "rule" ] is None and data[ "mode" ] == "allow" and "reason" not in data for kind, data in records )
    assert records[ 0 ][ 1 ][ "call_id" ] != records[ 1 ][ 1 ][ "call_id" ]


def test_m5_a_call_whose_conversation_differs_from_its_root_and_one_with_a_parent_are_a_subagents( tmp_path ):
    """
    Verify `from_subagent` is true for a conversation that differs from its root.

    And for a parent conversation, and the parent is kept.
    """
    async def go():
        """Post one call of each kind, and one of the persona's own."""
        harness = GateHarness( tmp_path )
        await harness.post_gate( build_shell_payload( "ls", conversation_id="c-2", root_conversation_id="c-1" ) )
        await harness.post_gate( build_shell_payload( "ls", conversation_id="c-3", root_conversation_id="c-3", parent_conversation_id="c-1" ) )
        await harness.post_gate( build_shell_payload( "ls", conversation_id="c-1", root_conversation_id="c-1" ) )
        return [ data for kind, data in harness.of_kind() ]
    root_differs, parented, own = run( go() )
    assert root_differs[ "from_subagent" ] is True and root_differs[ "root_conversation_id" ] == "c-1"
    assert parented[ "from_subagent" ] is True and parented[ "parent_conversation_id" ] == "c-1"
    assert own[ "from_subagent" ] is False


def test_m5_the_reply_to_a_refusal_waits_for_its_record_and_the_reply_to_an_allow_does_not( tmp_path ):
    """
    Verify the sync before the reply.

    Ensures:
        - with the writer's future held, the reply to a `gate.deny` stays pending until the future is resolved
        - with the same hold, the reply to a `gate.allow` is not waited for
    """
    async def go():
        """Hold the future of a durable record, post a refusal, then an allow."""
        harness = GateHarness( tmp_path )
        harness.hold_durable = True
        refused = asyncio.ensure_future( harness.post_gate( build_shell_payload( REFUSED_COMMAND ) ) )
        await asyncio.sleep( 0.3 )
        pending_while_held = not refused.done() and len( harness.held ) == 1
        allowed = await asyncio.wait_for( harness.post_gate( build_shell_payload( "ls" ) ), timeout=2 )
        harness.held[ 0 ].set_result( None )
        done = await asyncio.wait_for( refused, timeout=2 )
        return pending_while_held, allowed, done
    pending_while_held, allowed, done = run( go() )
    assert pending_while_held, "the refusal was answered before its record was synced"
    assert allowed.status_code == 200 and allowed.json()[ "allow" ] is True
    assert done.status_code == 200 and done.json()[ "allow" ] is False


# ---------------------------------------------------------------- `M6`: the gate never waits on a person

def test_m6_an_ask_rule_returns_at_once_with_the_plain_refusal_where_there_is_no_store( tmp_path ):
    """
    Verify a `kill` call (an `ask` rule) is answered inside a second, with no ticket.

    The no-store words.
    """
    async def go():
        """Post a kill and time it."""
        harness = GateHarness( tmp_path )
        started = asyncio.get_running_loop().time()
        response = await asyncio.wait_for( harness.post_gate( build_shell_payload( "kill -9 1234" ) ), timeout=3 )
        return response, asyncio.get_running_loop().time() - started, harness.of_kind()
    response, seconds, records = run( go() )
    assert seconds < 1.0 and response.json()[ "allow" ] is False and "ticket" not in response.json()
    assert response.json()[ "reason" ] == "kill: this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it"
    assert [ kind for kind, data in records ] == [ "gate.deny" ]


# ---------------------------------------------------------------- `M7`: the body and the kept unreachable lines

KEPT = { "decision": "deny", "waited_ms": 30000, "at": "2026-12-10T16:40:11-05:00" }


def test_m7_one_carried_line_gives_one_record_two_give_two_none_gives_none( tmp_path ):
    """
    Verify the count of `gate.unreachable` records equals the count of lines, each.

    `decision`, `waited_ms` and `decided_at`.
    """
    async def go():
        """Post with zero, one and two kept lines."""
        counts = []
        for lines in ( [], [ KEPT ], [ KEPT, { "decision": "allow", "waited_ms": 1500, "at": None } ] ):
            harness = GateHarness( tmp_path / f"n{len( lines )}" )
            await harness.post_gate( build_shell_payload( "ls" ), unreachable=lines )
            counts.append( [ data for kind, data in harness.of_kind( "gate.unreachable" ) ] )
        return counts
    none, one, two = run( go() )
    assert none == []
    assert one == [ { "decision": "deny", "waited_ms": 30000, "decided_at": "2026-12-10T16:40:11-05:00" } ]
    assert two[ 1 ] == { "decision": "allow", "waited_ms": 1500, "decided_at": None }


def test_m7_the_records_are_written_after_the_identity_check_and_before_the_call_is_judged( tmp_path ):
    """
    Verify the order in the persona's log: `gate.unreachable` first.

    Then the call's own record.
    """
    async def go():
        """Post one kept line with a refused call."""
        harness = GateHarness( tmp_path )
        await harness.post_gate( build_shell_payload( REFUSED_COMMAND ), unreachable=[ KEPT ] )
        return [ kind for kind, data in harness.of_kind() ]
    assert run( go() ) == [ "gate.unreachable", "gate.deny" ]


def test_m7_a_line_the_gate_cannot_read_is_skipped_and_the_call_is_still_answered( tmp_path ):
    """
    Verify a line missing a field, one with `waited_ms` as text, one.

    A decision that is neither allow nor deny, and one that is no object are skipped.
    """
    bad = [ { "decision": "deny", "at": None }, { "waited_ms": 5, "at": None }, { "decision": "deny", "waited_ms": "slow", "at": None },
            { "decision": "maybe", "waited_ms": 5, "at": None }, "not an object", 7, None ]
    async def go():
        """Post the bad lines beside one good one."""
        harness  = GateHarness( tmp_path )
        response = await harness.post_gate( build_shell_payload( "ls" ), unreachable=[ *bad, KEPT ] )
        return response, [ data for kind, data in harness.of_kind( "gate.unreachable" ) ], [ kind for kind, data in harness.of_kind() ]
    response, records, kinds = run( go() )
    assert response.status_code == 200 and response.json()[ "allow" ] is True
    assert records == [ { "decision": "deny", "waited_ms": 30000, "decided_at": "2026-12-10T16:40:11-05:00" } ]
    assert kinds[ -1 ] == "gate.allow"


def test_m7_a_403_and_a_404_write_no_unreachable_record( tmp_path ):
    """
    Verify the lines are not recorded.

    The caller check fails or no row names the persona; the shim keeps them for a later call.
    """
    async def go():
        """Post a line with a wrong header and with an unknown persona."""
        harness   = GateHarness( tmp_path, host_can_scope=False )
        forbidden = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( "99999999" ), unreachable=[ KEPT ] )
        missing   = await harness.post_gate( build_shell_payload( "ls" ), headers=build_headers( "ffffffff" ), persona_id="ffffffff", unreachable=[ KEPT ] )
        return forbidden, missing, harness.of_kind(), harness.kernel_of_kind( "gate." )
    forbidden, missing, persona_records, kernel_records = run( go() )
    assert forbidden.status_code == 403 and missing.status_code == 404
    assert persona_records == [] and kernel_records == []


def test_m7_a_body_with_unreachable_and_an_unknown_field_gets_422( tmp_path ):
    """
    Verify the house rule `extra="forbid"` still refuses another field.

    `unreachable` is declared.
    """
    async def go():
        """Post both."""
        harness = GateHarness( tmp_path )
        async with harness.client( headers=build_headers() ) as client:
            return await client.post( "/gate", json={ "persona_id": PERSONA_ID, "engine": "agy", "payload": build_shell_payload( "ls" ), "unreachable": [ KEPT ], "colour": "red" } )
    response = run( go() )
    assert response.status_code == 422 and error_code( response ) == "unknown_field"

