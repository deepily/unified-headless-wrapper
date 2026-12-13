"""
Acceptance tests for Kernel-6: the model's name from the hook, and the watch.

Written from the plan's acceptance cells alone, apart from the code they test. They call `POST /gate` as the plan gives it: a body of `persona_id`, `engine` and `payload`, and a `Lupin-Persona-Id` header. The Kit's host cannot make scopes, so the header is an asserted caller. The real-engine clause for a refused call is a test VM test, and so is Pressure-6's equality. Here the watch is shown a log shaped as the gate writes it.
"""
import io
import json
import shutil
from pathlib import Path

import httpx
import pytest

from uhw_kernel import watch
from uhw_kernel.log import mapper
from uhw_kernel.tests.fakes.hook_support import build_hook_payload
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.tests.test_persona_host_shim_launch import set_settings
from uhw_kernel.tests.test_persona_host import read_persona_records
from uhw_kernel.log.segment_reader import read_records_newest_first

MODEL_KINDS = ( "session.model_reported", "session.model_changed" )
UNKNOWN_A   = "no-such-model-alpha"
UNKNOWN_B   = "no-such-model-beta"


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """No engine binary resolves to a snap install."""
    monkeypatch.setattr( shutil, "which", lambda name: f"/usr/local/bin/{name}" )


def build_body( persona_id, model, tool="view_file", args=None ):
    """
    Build the body of one `POST /gate`.

    Ensures:
        - returns `{ persona_id, engine, payload }`, `model` as the payload's `modelName`, from the fakes' builder when it exists
    """
    payload = build_hook_payload( tool, args or { "AbsolutePath": "/w/a.txt" }, "conv-1", "conv-1", model )
    return { "persona_id": persona_id, "engine": "agy", "payload": payload }


def persona_client( kit, persona_id ):
    """
    Build a client that calls the kernel as the persona's own hook does.

    Ensures:
        - the header `Lupin-Persona-Id` names the persona, and the client header names contract 1
    """
    return httpx.AsyncClient( transport=httpx.ASGITransport( app=kit.application, raise_app_exceptions=False ), base_url="http://kernel",
                              headers={ "Lupin-Persona-Id": persona_id, "Lupin-Client": "shim/0.0.1 api=1" } )


def read_all_records( kit, persona_id ):
    """
    Read the persona's whole log, oldest first.

    Ensures:
        - returns every record's `( kind, data )` in the order written
    """
    folder = Path( kit.registry.get_row( persona_id ).log_dir )
    return [ ( record[ "kind" ], record[ "data" ] ) for record in reversed( list( read_records_newest_first( folder ) ) ) ]


async def spawn_and_gate( kit, models ):
    """
    Spawn a persona and send one gate call for each model name, in order.

    Requires:
        - kit is a Kit, with the settings set

    Ensures:
        - returns the persona id and the list of the answers

    Raises:
        - AssertionError when a call is not answered 200
    """
    async with kit.client() as client:
        persona_id = await kit.spawn( client )
        await kit.finish()
    answers = []
    async with persona_client( kit, persona_id ) as caller:
        for model in models:
            answer = await caller.post( "/gate", json=build_body( persona_id, model ) )
            assert answer.status_code == 200, answer.text
            answers.append( answer.json() )
    return persona_id, answers


def test_o1_a_first_name_writes_model_reported_before_the_calls_own_gate_record( tmp_path ):
    """
    Verify the first `modelName` is reported and recorded before the call is judged.

    Ensures:
        - the call is answered 200 with an `allow`
        - the persona's log holds one `session.model_reported` and it comes before the call's `gate.allow`
        - the row's `reported_model` is the name

    Raises:
        - AssertionError when the record is absent, late or doubled
    """
    async def go():
        """Spawn, call once with a known name, read the log."""
        kit = Kit( tmp_path )
        set_settings( kit )
        persona_id, answers = await spawn_and_gate( kit, [ "fable-5.2-high" ] )
        assert answers[ 0 ][ "allow" ] is True
        kinds = [ kind for kind, _ in read_all_records( kit, persona_id ) ]
        assert kinds.count( "session.model_reported" ) == 1
        assert kinds.index( "session.model_reported" ) < kinds.index( "gate.allow" )
        assert kit.registry.get_row( persona_id ).reported_model == "fable-5.2-high"
        await kit.stop_all()
    run( go() )


def test_o1_a_later_different_name_writes_model_changed( tmp_path ):
    """
    Verify a second, different name writes `session.model_changed` and the same name nothing.

    Ensures:
        - after names A, A, B the log holds one `session.model_reported` and one `session.model_changed` whose data names B

    Raises:
        - AssertionError when the counts or the data differ
    """
    async def go():
        """Spawn, call with A, A, B."""
        kit = Kit( tmp_path )
        set_settings( kit )
        persona_id, _ = await spawn_and_gate( kit, [ "fable-5.2-high", "fable-5.2-high", "opus-5.5-high" ] )
        kinds = [ kind for kind, _ in read_all_records( kit, persona_id ) ]
        assert kinds.count( "session.model_reported" ) == 1 and kinds.count( "session.model_changed" ) == 1
        assert "opus-5.5-high" in json.dumps( read_persona_records( kit, persona_id, "session.model_changed" ) )
        await kit.stop_all()
    run( go() )


def test_o1_an_empty_model_name_reports_nothing_and_the_call_is_still_judged( tmp_path ):
    """
    Verify an empty `modelName` writes no model record.

    Ensures:
        - the call is answered 200 and the log holds a `gate.allow` and neither model kind

    Raises:
        - AssertionError when a model record is written or the call is not judged
    """
    async def go():
        """Spawn, call with an empty name."""
        kit = Kit( tmp_path )
        set_settings( kit )
        persona_id, answers = await spawn_and_gate( kit, [ "" ] )
        kinds = [ kind for kind, _ in read_all_records( kit, persona_id ) ]
        assert answers[ 0 ][ "allow" ] is True and "gate.allow" in kinds
        assert not any( kind in kinds for kind in MODEL_KINDS )
        await kit.stop_all()
    run( go() )


def test_o1_a_name_with_no_context_window_row_writes_window_unknown_once( tmp_path ):
    """
    Verify `pressure.window_unknown` is written for the first such name only.

    Ensures:
        - after two different names that have no context-window row, the log holds exactly one `pressure.window_unknown`

    Raises:
        - AssertionError when it is absent or doubled
    """
    async def go():
        """Spawn, call with two unknown names."""
        kit = Kit( tmp_path )
        set_settings( kit )
        persona_id, _ = await spawn_and_gate( kit, [ UNKNOWN_A, UNKNOWN_B ] )
        kinds = [ kind for kind, _ in read_all_records( kit, persona_id ) ]
        assert kinds.count( "pressure.window_unknown" ) == 1, kinds
        await kit.stop_all()
    run( go() )


def test_o1_a_call_for_a_row_with_no_session_is_judged_and_recorded_in_the_kernels_log_with_the_persona( tmp_path ):
    """
    Verify a gate call for a persona with no session reports no model and is judged.

    Ensures:
        - the session is dropped from the host, as after an adoption that failed; the call is answered 200
        - the kernel's records hold a `gate.allow` that names the persona, and no model record is written for it

    Raises:
        - AssertionError when the call is refused, or no kernel record names the persona
    """
    async def go():
        """Spawn, remove the session, call."""
        kit = Kit( tmp_path )
        set_settings( kit )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        await kit.stop_all()
        kit.host.sessions.pop( persona_id, None )
        kit.host.logs.pop( persona_id, None )
        before = len( kit.records )
        async with persona_client( kit, persona_id ) as caller:
            answer = await caller.post( "/gate", json=build_body( persona_id, "fable-5.2-high" ) )
        assert answer.status_code == 200 and answer.json()[ "allow" ] is True, answer.text
        written = kit.records[ before: ]
        allows  = [ data for kind, data in written if kind == "gate.allow" ]
        assert len( allows ) == 1 and persona_id in json.dumps( allows[ 0 ] ), written
        assert not any( kind in MODEL_KINDS for kind, _ in written )
    run( go() )


# ---- O2: the gate's records in the watch, in their place

def make_line( clock, kind, data ):
    """Ensures: returns one log line stamped with local time `clock`."""
    return json.dumps( { "timestamp": f"2026-12-11T{clock}.000000-05:00", "kind": kind, "data": data } ) + "\n"


def test_o2_the_watch_prints_the_tool_call_the_refusal_the_result_and_the_text_in_that_order( tmp_path ):
    """
    Verify a refused call reads in order in every view that holds it.

    Requires:
        - a log shaped as the gate writes it: the tool call's frame, then `gate.deny { rule: history, mode: ask }`, then the result, then the text

    Ensures:
        - in the everything view the rows run envelope, tool call, `gate.deny` naming the rule, result, text
        - the work and conversation views show the `gate.deny` row too

    Raises:
        - AssertionError when a row is missing or out of order
    """
    ( tmp_path / "segment-000001.jsonl" ).write_text( "".join( [
        make_line( "12:04:00", "log.segment", { "reason": "start" } ),
        make_line( "12:04:01", "engine.stdin", { "raw": { "message": { "content": "[voice 12:04] reset it" } }, "text_at": [ "message", "content" ] } ),
        make_line( "12:04:02", "engine.frame", { "event_kind": "tool_start", "call_id": "g-1", "tool": "shell",
                                                 "raw": { "step_update": { "tool_info": { "command": "git reset --hard" } } },
                                                 "text_at": [ "step_update", "tool_info", "command" ] } ),
        make_line( "12:04:02", "gate.deny", { "rule": "history", "mode": "ask", "tool": "shell", "call_id": "g-1" } ),
        make_line( "12:04:03", "engine.frame", { "event_kind": "tool_end", "call_id": "g-1", "raw": { "output": "refused" }, "text_at": [ "output" ] } ),
        make_line( "12:04:04", "engine.frame", { "event_kind": "result", "raw": [ { "text": "That was refused." } ], "text_at": [ 0, "text" ] } ) ] ) )

    def rows_of( view ):
        """Ensures: the printed rows of one view."""
        out = io.StringIO()
        watch.watch( tmp_path, view=view, follow=False, out=out )
        return out.getvalue().splitlines()

    everything = rows_of( "everything" )
    order      = [ next( index for index, row in enumerate( everything ) if needle in row ) for needle in ( "you:", "git reset --hard", "gate.deny", "refused", "said:" ) ]
    assert order == sorted( order ) and len( set( order ) ) == 5, everything
    assert "rule=history" in everything[ order[ 2 ] ]
    for view in ( "work", "conversation" ):
        assert any( "gate.deny" in row for row in rows_of( view ) ), view


def test_o2_the_console_maps_the_tool_call_its_result_and_gate_deny_kinds():
    """
    Verify every kind the plan names for a refused call has a console row.

    Ensures:
        - `gate.deny` maps to a block whose level is `alert`
        - the tool call and its result map to rows

    Raises:
        - AssertionError when a kind is unmapped or at another level
    """
    stamp = "2026-12-11T12:00:00.000000Z"
    deny  = mapper.map_record( { "timestamp": stamp, "kind": "gate.deny", "data": { "rule": "history", "mode": "ask", "tool": "shell", "call_id": "g-1" } }, {} )
    start = mapper.map_record( { "timestamp": stamp, "kind": "engine.frame", "data": { "event_kind": "tool_start", "call_id": "g-1", "tool": "shell", "raw": {}, "text_at": None } }, {} )
    end   = mapper.map_record( { "timestamp": stamp, "kind": "engine.frame", "data": { "event_kind": "tool_end", "call_id": "g-1", "raw": {}, "text_at": None } }, {} )
    assert deny is not None and deny[ "level" ] == mapper.ALERT
    assert start is not None and end is not None
