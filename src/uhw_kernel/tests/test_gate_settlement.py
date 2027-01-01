"""
Unit tests for gate_settlement.py: the once of an unknown tool and the waiting re-spin.

Covers the vetted-versions file written whole, one record and one notice per engine version, tool and action, and a restart that changes nothing.
"""
import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from uhw_kernel import gate, gate_rules as rules, gate_settlement as settlement, vetting
from uhw_kernel.file_reading import read_json_object

ROW = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w" )


def build_call( engine, engine_tool, arguments, workspace="/w", from_subagent=False ):
    """Return the call the rules read for one built-in call."""
    return rules.build_gate_call( engine, engine_tool, arguments, workspace, from_subagent )


def build_harness( path ):
    """Return the settle function with lists that collect its records, cards and re-spins."""
    seen = SimpleNamespace( records=[], cards=[], respins=[] )

    async def begin_respin( row, trigger, wait_for_turn_end=False ):
        """Collect one re-spin call."""
        seen.respins.append( ( row.persona_id, trigger, wait_for_turn_end ) )

    def post_card( card, persona_id=None ):
        """Collect one card."""
        seen.cards.append( ( card, persona_id ) )

    settle = settlement.build_settle_gate( path, lambda name, fields: seen.records.append( ( name, fields ) ), post_card, begin_respin )
    return settle, seen


def settle_call( settle, name, arguments=None, row=ROW, engine_version="1.5.27", client_api=1 ):
    """Decide one call under the kernel's rules and settle it."""
    row_used = SimpleNamespace( **{ **vars( row ), "client_api": client_api } )
    call     = build_call( "agy", name, arguments or {}, "/w" )
    decision = gate.decide( rules.build_rules( "/home/persona", "~/.lupin/k.key", "http://localhost:8000", "/s.sock", 1 ), call, row_used )
    asyncio.run( settle( row_used, call, decision, engine_version ) )
    return decision


def test_the_first_refusal_writes_one_record_and_one_low_info_notice(tmp_path):
    """
    Verify the first unknown tool writes a record and a notice; the second writes neither.

    Ensures:
        - The notice is type `info` at priority `low`; the record has the engine, version, tool, action and persona.
    """
    path = vetting.find_vetted_engines_path( str( tmp_path ) )
    settle, seen = build_harness( path )
    settle_call( settle, "swarm" )
    settle_call( settle, "swarm" )
    assert seen.records == [ ( "gate.unknown_tool", { "engine": "agy", "engine_version": "1.5.27", "tool": "swarm", "action": "", "persona_id": "p1" } ) ]
    assert len( seen.cards ) == 1 and seen.cards[ 0 ][ 0 ][ "type" ] == "info" and seen.cards[ 0 ][ 0 ][ "priority" ] == "low" and seen.cards[ 0 ][ 1 ] == "p1"
    assert json.load( open( path ) )[ "agy" ][ "1.5.27" ][ "unknown_tools_seen" ] == [ [ "swarm", "" ] ]


def test_a_restart_between_two_calls_changes_nothing(tmp_path):
    """Verify a new settle function over the same file posts nothing for a tool already seen."""
    path = vetting.find_vetted_engines_path( str( tmp_path ) )
    first, seen_first = build_harness( path )
    settle_call( first, "swarm" )
    second, seen_second = build_harness( path )
    settle_call( second, "swarm" )
    assert len( seen_first.cards ) == 1 and seen_second.cards == [] and seen_second.records == []


def test_each_tool_action_and_version_is_its_own_first(tmp_path):
    """Verify a new tool, action or version each writes once more, and other entries are kept."""
    path = vetting.find_vetted_engines_path( str( tmp_path ) )
    os.makedirs( os.path.dirname( path ) )
    json.dump( { "agy": { "1.5.27": { "vetting": "kept" } } }, open( path, "w" ) )
    settle, seen = build_harness( path )
    settle_call( settle, "swarm" )
    settle_call( settle, "schedule" )
    settle_call( settle, "swarm", engine_version="1.5.28" )
    settle_call( settle, "manage_task", { "Action": "pause", "TaskId": "t" } )
    assert [ fields[ "tool" ] + ":" + fields[ "action" ] for _, fields in seen.records ] == [ "swarm:", "schedule:", "swarm:", "manage_task:pause" ]
    data = json.load( open( path ) )
    assert data[ "agy" ][ "1.5.27" ][ "vetting" ] == "kept" and data[ "agy" ][ "1.5.27" ][ "unknown_tools_seen" ] == [ [ "swarm", "" ], [ "schedule", "" ], [ "manage_task", "pause" ] ]


def test_two_calls_on_one_event_loop_post_one_notice(tmp_path):
    """Verify two concurrent settlements of one tool post a single notice."""
    path = vetting.find_vetted_engines_path( str( tmp_path ) )
    settle, seen = build_harness( path )
    call = build_call( "agy", "swarm", {}, "/w" )
    decision = gate.decide( rules.build_rules( "/h", "~/k.key", "http://localhost:8000", "/s.sock", 1 ), call, ROW )

    async def both():
        """Settle the same call twice together."""
        await asyncio.gather( settle( ROW, call, decision, "1" ), settle( ROW, call, decision, "1" ) )
    asyncio.run( both() )
    assert len( seen.cards ) == 1 and len( seen.records ) == 1


def test_a_damaged_file_is_not_overwritten(tmp_path):
    """Verify a vetted-versions file that is not a JSON object raises and is left as it was."""
    path = Path( vetting.find_vetted_engines_path( str( tmp_path ) ) )
    path.parent.mkdir( parents=True )
    path.write_text( "[1, 2" )
    with pytest.raises( ValueError ): vetting.change_entry( str( path ), "agy", "1", lambda entry: True )
    assert path.read_text() == "[1, 2"


def test_a_path_that_cannot_be_examined_raises_and_the_settlement_records_and_posts_nothing( tmp_path ):
    """
    Verify a path that cannot be examined raises and the settlement writes and posts nothing.

    Ensures:
        - `read_json_object` and `change_entry` raise `OSError`; the settlement of an unknown tool raises with no record and no card.
    """
    blocker = tmp_path / ".lupin"
    blocker.write_text( "" )
    path = vetting.find_vetted_engines_path( str( tmp_path ) )
    with pytest.raises( OSError ): read_json_object( path )
    with pytest.raises( OSError ): vetting.change_entry( path, "agy", "1", lambda entry: True )
    settle, seen = build_harness( path )
    with pytest.raises( OSError ): settle_call( settle, "swarm" )
    assert seen.records == [] and seen.cards == [] and blocker.read_text() == ""


def test_the_contract_starts_one_waiting_respin_until_a_call_is_judged_current(tmp_path):
    """
    Verify an old row's refused calls start one waiting re-spin with trigger `upgrade`.

    Ensures:
        - Later calls of the turn start none; a call from the stamped row clears it, so a later old call asks again.
    """
    settle, seen = build_harness( str( tmp_path / "v.json" ) )
    for client_api in ( None, 0, None ): settle_call( settle, "run_command", { "CommandLine": "ls" }, client_api=client_api )
    assert seen.respins == [ ( "p1", "upgrade", True ) ]
    settle_call( settle, "run_command", { "CommandLine": "ls" }, client_api=1 )
    settle_call( settle, "run_command", { "CommandLine": "ls" }, client_api=None )
    assert len( seen.respins ) == 2
    assert os.path.exists( str( tmp_path / "v.json" ) ) is False


def test_q3_the_gate_allows_the_sleeping_command_for_the_chief_of_staff():
    """Ensures: no rule matches `sleep 120`, so the call the interrupt test needs is allowed."""
    call     = build_call( "agy", "run_command", { "CommandLine": "sleep 120" }, "/w" )
    row      = SimpleNamespace( **{ **vars( ROW ), "role": "chief_of_staff" } )
    decision = gate.decide( rules.build_rules( "/home/persona", "~/.lupin/k.key", "http://localhost:8000", "/s.sock", 1 ), call, row )
    assert ( decision.allowed, decision.rule ) == ( True, None )
