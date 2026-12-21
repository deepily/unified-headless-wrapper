"""
Tests of section AB3: the two engine routes and the two commands.

`GET /engines` and `lupin kernel engines` list the vetted-versions file.
`POST /engines/{binary}/vet` and `lupin kernel vet <engine>` force a trial.
The routes run on a whole host with the stand-in trial of `test_vetting_host.py`; the commands on the served test harness of `test_cli.py`.
"""
import asyncio
import json
from pathlib import Path

import pytest

from uhw_kernel import vetting
from uhw_kernel.tests.fakes.program_support import read_program_key
from uhw_kernel.tests.test_cli import kernel, lupin       # the fixture `kernel` is this module's too
from uhw_kernel.tests.test_vetting_host import PASS, VERSION, Vetted
from uhw_kernel.tests.test_vetting_telling import TOOLS, find_vetting_cards

PERSONA_HEADERS = { "Lupin-Persona-Id": "bbbbbbbb", "Lupin-Client": "tool-server/0.0.1 api=1" }


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


def refusal_of( cause="hook_silent" ):
    """Return a refused outcome of a trial."""
    return vetting.TrialOutcome( vetting.REFUSED, cause, "the tool gate was not asked about the trial's tool call", tools=TOOLS )


async def finish( vetted ):
    """Wait for every task of a forced run, its probe included."""
    while vetted.kit.host.trial_tasks: await asyncio.gather( *list( vetted.kit.host.trial_tasks ), return_exceptions=True )


async def post_vet( client, binary="agy", body=None ):
    """Post a forced run and return the response."""
    return await client.post( f"/engines/{binary}/vet", json=body if body is not None else {} )


def seed_manifest( vetted ):
    """Give the operator's chief of staff manifest a forced run with no model reads."""
    manifests = Path( vetted.kit.host.manifest_directory )
    manifests.mkdir( parents=True, exist_ok=True )
    ( manifests / "chief_of_staff.yaml" ).write_text( "role: chief_of_staff\nengine: agy\nmodel: fable-5.2-high\nmode: auto\nworkspace: /w\ninstructions: x\n", encoding="utf-8" )


# ---------------------------------------------------------------- the routes


def test_vetting_8_get_engines_lists_each_entry_and_an_entry_with_no_verdict_reads_none( tmp_path, monkeypatch ):
    """The file's entries, version by version; the tool gate's own entry has `verdict: none`."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        Path( vetted.path ).parent.mkdir( parents=True, exist_ok=True )
        Path( vetted.path ).write_text( json.dumps( { "agy": { "1.5.20": { "verdict": "passed", "cause": "", "vetted_at": "2026-12-01T10:00:00-05:00" },
                                                              "1.5.21": { "unknown_tools_seen": [ "mystery" ] } },
                                                     "claude": { "2.0": { "verdict": "refused", "cause": "hook_silent" } } } ), encoding="utf-8" )
        async with vetted.kit.client() as client:
            response = await client.get( "/engines" )
        assert response.status_code == 200
        listed = [ ( entry[ "engine" ], entry[ "version" ], entry[ "verdict" ], entry[ "running" ] ) for entry in response.json()[ "engines" ] ]
        assert listed == [ ( "agy", "1.5.20", "passed", False ), ( "agy", "1.5.21", "none", False ), ( "claude", "2.0", "refused", False ) ]
        assert response.json()[ "engines" ][ 0 ][ "cause" ] == "" and response.json()[ "engines" ][ 1 ][ "unknown_tools_seen" ] == [ "mystery" ]
    run( go() )


def test_get_engines_of_an_absent_file_is_an_empty_list( tmp_path, monkeypatch ):
    """No file is no entry."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client: response = await client.get( "/engines" )
        assert response.status_code == 200 and response.json() == { "engines": [] }
    run( go() )


def test_get_engines_of_a_damaged_file_is_a_state_conflict_that_names_the_path( tmp_path, monkeypatch ):
    """A damaged file is not read as an empty one."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        Path( vetted.path ).parent.mkdir( parents=True, exist_ok=True )
        Path( vetted.path ).write_text( "[1, 2", encoding="utf-8" )
        async with vetted.kit.client() as client: response = await client.get( "/engines" )
        assert response.status_code == 409 and response.json()[ "error" ][ "code" ] == "state_conflict" and vetted.path in response.json()[ "error" ][ "message" ]
    run( go() )


def test_a_persona_is_refused_by_both_routes_as_every_operator_route_refuses_it( tmp_path, monkeypatch ):
    """A caller who is not the operator gets 403 `operator_only`, and nothing starts."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client:
            listed  = await client.get( "/engines", headers=PERSONA_HEADERS )
            started = await client.post( "/engines/agy/vet", json={}, headers=PERSONA_HEADERS )
        for response in ( listed, started ): assert response.status_code == 403 and response.json()[ "error" ][ "code" ] == "operator_only"
        await finish( vetted )
        assert vetted.trials == []
    run( go() )


def test_an_engine_the_host_does_not_know_answers_422_on_the_field_binary_and_lists_the_engines( tmp_path, monkeypatch ):
    """P15: an unknown engine answers 422 `invalid_value` on the field `binary`.

    The message lists the host's engines, and nothing starts.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client: response = await post_vet( client, "mystery" )
        error = response.json()[ "error" ]
        assert response.status_code == 422 and error[ "code" ] == "invalid_value" and error[ "detail" ][ "field" ] == "binary"
        assert error[ "message" ] == "'mystery' is not an engine of this host; its engines are: agy, claude, jetski."
        await finish( vetted )
        assert vetted.trials == []
    run( go() )


def test_vetting_8_a_forced_run_answers_202_at_once_and_runs_a_trial_of_a_judged_version( tmp_path, monkeypatch ):
    """The cache is bypassed: a version with a stored pass is tried again.

    The entry is rewritten.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        seed_manifest( vetted )
        vetted.write_entry( { "verdict": "passed", "cause": "", "vetted_at": "2026-12-01T10:00:00-05:00", **read_program_key( vetted.programs, "agy" ) } )
        async with vetted.kit.client() as client: response = await post_vet( client )
        assert response.status_code == 202 and response.json() == { "engine": "agy", "started": True }
        await finish( vetted )
        assert vetted.trials == [ ( "agy", VERSION ) ] and vetted.read_entry()[ "vetted_at" ] != "2026-12-01T10:00:00-05:00"
    run( go() )


def test_a_forced_refusal_replaces_a_stored_pass_and_tells_rick_once_and_lifts_nothing( tmp_path, monkeypatch ):
    """The pass is replaced; one high card; no lift starts, and no engine is stopped."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, refusal_of() )
        seed_manifest( vetted )
        lifts = []
        vetted.kit.host.start_lift = lifts.append
        vetted.write_entry( { "verdict": "passed", "cause": "", **read_program_key( vetted.programs, "agy" ) } )
        async with vetted.kit.client() as client: await post_vet( client )
        await finish( vetted )
        assert vetted.read_entry()[ "verdict" ] == "refused" and vetted.read_entry()[ "cause" ] == "hook_silent" and lifts == []
        assert [ card[ "priority" ] for card in find_vetting_cards( vetted.kit ) ] == [ "high" ]
    run( go() )


def test_a_forced_pass_replaces_a_stored_refusal_and_starts_the_lift_of_the_held_personas( tmp_path, monkeypatch ):
    """Carried from AA: a forced run that passes calls `start_lift( engine )`."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        seed_manifest( vetted )
        lifts = []
        vetted.kit.host.start_lift = lifts.append
        vetted.write_entry( { "verdict": "refused", "cause": "hook_silent", **read_program_key( vetted.programs, "agy" ) } )
        async with vetted.kit.client() as client: await post_vet( client )
        await finish( vetted )
        assert vetted.read_entry()[ "verdict" ] == "passed" and lifts == [ "agy" ]
    run( go() )


def test_a_forced_run_takes_the_model_it_is_given_and_else_the_operators_manifest( tmp_path, monkeypatch ):
    """The optional model reaches the trial; with none the manifest's model does."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        seed_manifest( vetted )
        models = []
        async def trial( engine, version, key, model=None ):
            """Note the model and pass."""
            models.append( model )
            return PASS
        vetted.kit.host.run_trial = trial
        async with vetted.kit.client() as client:
            await post_vet( client, body={ "model": "fable-5.1-high" } )
            await finish( vetted )
            await post_vet( client )
            await finish( vetted )
        assert models == [ "fable-5.1-high", "fable-5.2-high" ]
    run( go() )


def test_a_forced_run_with_no_model_and_no_manifest_answers_422_on_the_field_model( tmp_path, monkeypatch ):
    """Nothing starts when the model cannot be found."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        async with vetted.kit.client() as client: response = await post_vet( client )
        assert response.status_code == 422 and response.json()[ "error" ][ "detail" ][ "field" ] == "model"
        await finish( vetted )
        assert vetted.trials == []
    run( go() )


def test_a_second_forced_run_while_a_trial_runs_answers_202_and_waits_on_the_same_lock( tmp_path, monkeypatch ):
    """No 409: the second run is a second trial, begun when the first has ended.

    `running` shows between the two.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        seed_manifest( vetted )
        vetted.write_entry( { "verdict": "passed", "cause": "", **read_program_key( vetted.programs, "agy" ) } )
        vetted.gate = asyncio.Event()
        async with vetted.kit.client() as client:
            first  = await post_vet( client )
            while not vetted.trials: await asyncio.sleep( 0.01 )
            second = await post_vet( client )
            during = ( await client.get( "/engines" ) ).json()[ "engines" ][ 0 ]
            await asyncio.sleep( 0.1 )
            assert ( first.status_code, second.status_code ) == ( 202, 202 ) and len( vetted.trials ) == 1 and during[ "running" ] is True
            vetted.gate.set()
            await finish( vetted )
            after = ( await client.get( "/engines" ) ).json()[ "engines" ][ 0 ]
        assert len( vetted.trials ) == 2 and after[ "running" ] is False
    run( go() )


def test_a_forced_run_on_an_engine_that_is_not_installed_ends_as_unfinished_with_its_card( tmp_path, monkeypatch ):
    """No `--version` is a run that could not finish: the record, the card, and nothing stored."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch )
        seed_manifest( vetted )
        async def none( engine ):
            """Answer that `--version` printed nothing."""
            return None
        vetted.kit.host.read_version = none
        async with vetted.kit.client() as client: response = await post_vet( client )
        await finish( vetted )
        assert response.status_code == 202 and vetted.trials == [] and not Path( vetted.path ).exists()
        assert [ data for kind, data in vetted.kit.records if kind == "vetting.unfinished" ] == [ { "engine": "agy", "version": None, "cause": "no_version" } ]
        assert vetted.kit.cards == [ { "message": "The vetting of agy could not finish: no_version. Nothing is stored. \"lupin kernel vet agy\" tries it again.",
                                       "priority": "high", "type": "alert" } ]
    run( go() )


def test_a_forced_run_whose_trial_gave_no_verdict_ends_as_unfinished_with_its_card( tmp_path, monkeypatch ):
    """A trial that could not finish stores nothing and tells Rick."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( None, "no_shell_call" ) )
        seed_manifest( vetted )
        async with vetted.kit.client() as client: await post_vet( client )
        await finish( vetted )
        assert not Path( vetted.path ).exists()
        assert [ card[ "message" ] for card in vetted.kit.cards ] == [ f"The vetting of agy {VERSION} could not finish: no_shell_call. Nothing is stored. \"lupin kernel vet agy\" tries it again." ]
    run( go() )


def test_a_forced_run_runs_under_the_trust_policy_too( tmp_path, monkeypatch ):
    """Under `trust` nothing runs unless a person forces it; the person's run runs."""
    async def go():
        """Run the test's steps."""
        from dataclasses import replace
        vetted = Vetted( tmp_path, monkeypatch )
        seed_manifest( vetted )
        vetted.kit.host.session_settings = replace( vetted.kit.host.session_settings, engine_update_policy="trust" )
        async with vetted.kit.client() as client: response = await post_vet( client )
        await finish( vetted )
        assert response.status_code == 202 and vetted.trials == [ ( "agy", VERSION ) ]
    run( go() )


# ---------------------------------------------------------------- the commands


def test_the_engines_command_prints_one_line_for_each_entry_and_the_raw_list_with_json( kernel ):
    """`lupin kernel engines` prints a line for each version; `--json` the route's own document."""
    entries = [ { "engine": "agy", "version": "1.5.22", "verdict": "passed", "cause": "", "vetted_at": "2026-12-01T10:00:00-05:00", "running": False },
                { "engine": "agy", "version": "1.5.23", "verdict": "none", "running": True } ]
    kernel.harness.services.list_engines = lambda: entries
    code, out, err = lupin( "kernel", "engines" )
    assert code == 0 and err == ""
    lines = out.splitlines()
    assert len( lines ) == 2 and lines[ 0 ].split()[ :4 ] == [ "agy", "1.5.22", "passed", "-" ] and "vetted 2026-12-01T10:00:00-05:00" in lines[ 0 ]
    assert lines[ 1 ].split()[ :3 ] == [ "agy", "1.5.23", "none" ] and lines[ 1 ].endswith( "running" )
    assert json.loads( lupin( "kernel", "engines", "--json" )[ 1 ] ) == { "engines": entries }


def test_the_vet_command_returns_at_the_202_and_prints_the_one_line_whole_and_exits_0( kernel ):
    """OW-31: the line and the status."""
    asked = []
    kernel.harness.services.force_vetting = lambda binary, model: asked.append( ( binary, model ) )
    code, out, err = lupin( "kernel", "vet", "agy" )
    assert out == "Trial of agy started. Read the answer with: lupin kernel engines\n" and code == 0 and err == ""
    assert lupin( "kernel", "vet", "agy", "--model", "fable-5.1-high" )[ 0 ] == 0
    assert asked == [ ( "agy", None ), ( "agy", "fable-5.1-high" ) ]


def test_the_vet_command_prints_an_unknown_engine_as_a_usage_error_and_exits_2( kernel ):
    """P15: the route's 422 on `binary` is a usage error, as for a job."""
    kernel.harness.services.force_vetting = lambda binary, model: None
    code, out, err = lupin( "kernel", "vet", "mystery" )
    assert code == 2 and out == "" and "'mystery' is not an engine of this host; its engines are: agy, claude, jetski." in err and "usage:" in err


def test_the_vet_command_takes_exactly_one_engine( kernel ):
    """No engine and two engines are usage errors."""
    assert lupin( "kernel", "vet" )[ 0 ] == 2 and lupin( "kernel", "vet", "agy", "claude" )[ 0 ] == 2
    assert lupin( "kernel", "engines", "agy" )[ 0 ] == 2


def test_the_unfinished_card_body_carries_the_refusals_sentence_after_the_cause():
    """The refusal's sentence follows the cause in brackets; with none, nothing is added."""
    from uhw_kernel.manager_advice import build_vetting_unfinished_card_body
    assert build_vetting_unfinished_card_body( "agy", "1.2", "box_refused" ) == "The vetting of agy 1.2 could not finish: box_refused. Nothing is stored. \"lupin kernel vet agy\" tries it again."
    assert build_vetting_unfinished_card_body( "agy", "1.2", "box_refused", "" ) == build_vetting_unfinished_card_body( "agy", "1.2", "box_refused" )
    assert build_vetting_unfinished_card_body( "agy", None, "box_refused", "the box cannot be built: x" ) == \
        "The vetting of agy could not finish: box_refused (the box cannot be built: x). Nothing is stored. \"lupin kernel vet agy\" tries it again."
