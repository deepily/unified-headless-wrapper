"""
Unit tests for the gate's record: its fields, its digest, and its sync.

Covers each kind's fields and a fixed digest. Covers the canonical form shared with the settings digest. Covers the subagent mark and the caller's identity. Covers the reply held until a refusal is synced.
"""
import asyncio
import hashlib
from types import SimpleNamespace

import pytest

from uhw_kernel import api, gate
from uhw_kernel.gate import Decision
from uhw_kernel.settings_digest import compute_canonical_digest, compute_settings_digest

ARGUMENTS = { "cwd": "/w", "command": "echo café" }
ALLOW     = Decision( True, None, "allow", None )
DENY      = Decision( False, "liveness", "enforce", "liveness: no", None, gate.GATE_DENY )
ASK       = Decision( False, "history", "ask", "history: wait", "t-1", gate.GATE_ASK )
WOULD     = Decision( True, "credential_print", "observe", "credential_print: no", None, gate.GATE_WOULD_DENY )


def build_fields( decision, **extra ):
    """
    Build the record of a fixed call under a decision, with the optional fields as keywords.

    Requires:
        - decision is a `Decision`; extra holds only identifiers `build_record` takes.

    Ensures:
        - Returns what `gate.build_record` returns for a witnessed implementer's shell call.

    Raises:
        - nothing
    """
    return gate.build_record( decision, "g-0a1b2c3d4e5f", "implementer", "shell", "run_command", ARGUMENTS, "witnessed", **extra )


def test_the_call_identifier_has_one_form():
    """
    Verify mint_call_id.

    Ensures:
        - `g-` and twelve lowercase hex digits from the source given, and ValueError for a short, upper-case or non-hex source.
        - The default source gives a new valid identifier each call.

    Raises:
        - AssertionError when a form differs.
    """
    assert gate.mint_call_id( lambda count: "0a1b2c3d4e5f"[ :count ] ) == "g-0a1b2c3d4e5f"
    for bad in ( "0A1B2C3D4E5F", "0a1b2c", "0a1b2c3d4e5g" ):
        with pytest.raises( ValueError ): gate.mint_call_id( lambda count: bad )
    assert gate.mint_call_id() != gate.mint_call_id()
    assert len( gate.generate_random_hex( 12 ) ) == 12 and len( gate.generate_random_hex( 5 ) ) == 5


def test_the_digest_of_a_fixed_call_is_a_fixed_value():
    """
    Verify compute_canonical_digest on a call's arguments.

    Ensures:
        - The digest is the SHA-256 of the sorted, spaceless, unescaped JSON, whatever the key order.
        - The empty arguments give their known digest, and a changed value changes it.

    Raises:
        - AssertionError when a digest differs.
    """
    text = '{"command":"echo café","cwd":"/w"}'
    assert compute_canonical_digest( ARGUMENTS ) == hashlib.sha256( text.encode( "utf-8" ) ).hexdigest()
    assert compute_canonical_digest( ARGUMENTS ) == compute_canonical_digest( dict( reversed( list( ARGUMENTS.items() ) ) ) )
    assert compute_canonical_digest( {} ) == "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
    assert compute_canonical_digest( ARGUMENTS ) != compute_canonical_digest( { **ARGUMENTS, "cwd": "/x" } )


def test_the_settings_digest_is_the_value_it_was_before_the_shared_helper():
    """
    Verify compute_settings_digest did not change.

    Ensures:
        - It equals the SHA-256 of the old text, the kernel settings as sorted, spaceless JSON.

    Raises:
        - AssertionError when the digest differs.
    """
    pairs = { "kernel host class": "test", "app debug": "True", "kernel fleet size cap": "14" }
    text  = '{"kernel fleet size cap":"14","kernel host class":"test"}'
    assert compute_settings_digest( pairs ) == hashlib.sha256( text.encode( "utf-8" ) ).hexdigest()


@pytest.mark.parametrize( "decision, kind, durable", [ ( ALLOW, "gate.allow", False ), ( WOULD, "gate.would_deny", False ),
                                                       ( DENY, "gate.deny", True ), ( ASK, "gate.ask", True ) ] )
def test_each_kind_of_record_has_its_fields( decision, kind, durable ):
    """
    Verify the fields every record carries, for each kind.

    Ensures:
        - The kind and the durable flag follow the decision.
        - The always-present fields are there, the optional ones are not when they do not exist, and `from_subagent` is false.

    Raises:
        - AssertionError when a field differs.
    """
    record_kind, fields, record_durable = build_fields( decision )
    assert ( record_kind, record_durable ) == ( kind, durable )
    assert fields[ "rule" ] == decision.rule and fields[ "mode" ] == decision.mode
    assert ( fields[ "role" ], fields[ "tool" ], fields[ "engine_tool" ], fields[ "call_id" ] ) == ( "implementer", "shell", "run_command", "g-0a1b2c3d4e5f" )
    assert fields[ "args_sha256" ] == compute_canonical_digest( ARGUMENTS )
    assert fields[ "from_subagent" ] is False and fields[ "caller_identity" ] == "witnessed"
    assert ( "reason" in fields ) == ( decision.reason is not None ) and ( "ticket" in fields ) == ( decision.ticket is not None )
    for name in ( "step", "conversation_id", "engine_call_id", "root_conversation_id", "parent_conversation_id" ): assert name not in fields


def test_the_optional_identifiers_are_written_where_they_exist():
    """
    Verify the engine's identifiers reach the record.

    Ensures:
        - Each of the five is written with its value when given.

    Raises:
        - AssertionError when one is missing.
    """
    _, fields, _ = build_fields( ALLOW, step=4, conversation_id="c-2", engine_call_id="toolu_1", root_conversation_id="c-1", parent_conversation_id="c-0" )
    assert ( fields[ "step" ], fields[ "conversation_id" ], fields[ "engine_call_id" ], fields[ "root_conversation_id" ], fields[ "parent_conversation_id" ] ) == ( 4, "c-2", "toolu_1", "c-1", "c-0" )


def test_a_subagents_call_is_marked_and_every_other_call_is_not():
    """
    Verify `from_subagent`.

    Ensures:
        - True when the conversation differs from its root, and true when a parent is given.
        - False when conversation and root agree, when only one of them is known, and when neither is.

    Raises:
        - AssertionError when a mark differs.
    """
    marked = lambda **identifiers: build_fields( ALLOW, **identifiers )[ 1 ][ "from_subagent" ]
    assert marked( conversation_id="c-2", root_conversation_id="c-1" ) is True
    assert marked( conversation_id="c-2", parent_conversation_id="c-1" ) is True
    assert marked( conversation_id="c-1", root_conversation_id="c-1" ) is False
    assert marked( conversation_id="c-1" ) is False and marked( root_conversation_id="c-1" ) is False and marked() is False


@pytest.mark.parametrize( "identity", [ "witnessed", "asserted", "declared" ] )
def test_the_callers_identity_is_written_unchanged( identity ):
    """
    Verify `caller_identity` on a record.

    Ensures:
        - The word given is the word written.

    Raises:
        - AssertionError when the word differs.
    """
    assert gate.build_record( ALLOW, "g-0a1b2c3d4e5f", "r", "shell", "run_command", {}, identity )[ 1 ][ "caller_identity" ] == identity


@pytest.mark.parametrize( "identity", [ None, "", "trusted", "Witnessed" ] )
def test_a_record_with_no_caller_identity_is_refused( identity ):
    """
    Verify the field is never left out and no other word is written.

    Ensures:
        - ValueError for None, an empty word and a word outside `caller_word.IDENTITIES`.

    Raises:
        - AssertionError when no error is raised.
    """
    with pytest.raises( ValueError ): gate.build_record( ALLOW, "g-0a1b2c3d4e5f", "r", "shell", "run_command", {}, identity )


def test_the_reply_holds_the_decisions_fields_and_the_ticket_only_when_there_is_one():
    """
    Verify build_reply.

    Ensures:
        - `{ allow, reason, rule, mode }` for a refusal, the reason None for an allow and for an observe match, and `ticket` only when one exists.

    Raises:
        - AssertionError when a body differs.
    """
    assert gate.build_reply( ALLOW ) == { "allow": True, "reason": None, "rule": None, "mode": "allow" }
    assert gate.build_reply( WOULD ) == { "allow": True, "reason": None, "rule": "credential_print", "mode": "observe" }
    assert gate.build_reply( DENY ) == { "allow": False, "reason": "liveness: no", "rule": "liveness", "mode": "enforce" }
    assert gate.build_reply( ASK )[ "ticket" ] == "t-1"


@pytest.mark.parametrize( "kind, durable, reply_waits", [ ( "gate.deny", True, True ), ( "gate.ask", True, True ), ( "gate.allow", False, False ), ( "gate.would_deny", False, False ) ] )
def test_the_reply_waits_for_the_sync_of_a_refusal_and_not_of_an_allow( kind, durable, reply_waits ):
    """
    Verify write_call_record against a writer whose sync the test holds.

    Ensures:
        - For `gate.deny` and `gate.ask` the call stays pending until the future is resolved.
        - For `gate.allow` and `gate.would_deny` the call returns while the future is still pending.

    Raises:
        - AssertionError when the wait differs.
    """
    async def scenario():
        """
        Hold the write future, call the writer, and see whether the call is done.

        Requires:
            - Runs on the test's own event loop.

        Ensures:
            - Returns ( whether the call was still waiting before the future resolved, what was written ).

        Raises:
            - nothing
        """
        future  = asyncio.get_running_loop().create_future()
        written = []
        services = SimpleNamespace( write_persona_record=lambda persona_id, record_kind, fields: ( written.append( ( persona_id, record_kind, fields ) ), future )[ 1 ] )
        task = asyncio.ensure_future( api.write_call_record( services, "p1", kind, { "a": 1 }, durable ) )
        await asyncio.sleep( 0.05 )
        waiting = not task.done()
        future.set_result( None )
        await task
        return waiting, written
    waiting, written = asyncio.run( scenario() )
    assert waiting is reply_waits
    assert written == [ ( "p1", kind, { "a": 1 } ) ]


def test_every_word_identify_caller_can_return_is_a_known_identity():
    """
    Verify the identity words of `identify_caller` against `caller_word.IDENTITIES`.

    Ensures:
        - The witnessed, asserted and declared paths each give a word in `IDENTITIES`.
        - Together they give every word in `IDENTITIES`, so a word added to one list and not the other is caught.

    Raises:
        - AssertionError when a returned word is unknown or a known word is never returned.
    """
    from uhw_kernel import caller_word
    from uhw_kernel.control_api import identify_caller
    witnessed = identify_caller( 7, "cli/1 api=1", None, True, cgroup_text="0::/user.slice/lupin-persona-aaaaaaaa.scope" )
    asserted  = identify_caller( None, "cli/1 api=1", "aaaaaaaa", False )
    declared  = identify_caller( None, "cli/1 api=1", None, True )
    words     = { witnessed.identity, asserted.identity, declared.identity }
    assert words <= set( caller_word.IDENTITIES ) and words == set( caller_word.IDENTITIES )
