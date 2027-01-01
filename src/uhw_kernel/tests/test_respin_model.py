"""
The model of an operator's re-spin, written only once the re-spin goes ahead.

The route writes nothing. The re-spin writes the manifest, the row and the cache just before the old engine stops.
"""
import asyncio
import io
import os
import signal
import types

import pytest

from uhw_kernel import cli, persona_host
from uhw_kernel.manifest import load_manifest
from uhw_kernel.tests.test_api import Harness as ApiHarness, run as run_api
from uhw_kernel.tests.test_persona_host import Kit, read_persona_records, run
from uhw_kernel.tests.test_respin_handshake import hang, respin
from uhw_kernel.tests.test_session import wait_until

NEW = "fable-5.9-new"


def read_models( kit, persona_id ):
    """
    Read the persona's model in the three places that hold it.

    Ensures:
        - returns ( the row's, the manifest file's, the cached manifest's )
    """
    path = os.path.join( kit.host.get_persona_directory( persona_id ), "manifest.yaml" )
    return kit.registry.get_row( persona_id ).model, load_manifest( path, rendered=True ).model, kit.host.manifests[ persona_id ].model


def read_launches( kit, persona_id ):
    """
    Read what each launch asked for.

    Ensures:
        - returns ( conversation, model ) of each `session.spawned`, oldest first
    """
    datas = [ record.get( "data", record ) for record in read_persona_records( kit, persona_id, "session.spawned" ) ]
    return [ ( data[ "conversation_id_requested" ], data[ "model_requested" ] ) for data in datas ]


def test_the_new_model_is_written_and_launched_only_after_the_wait( tmp_path, monkeypatch ):
    """
    Nothing changes while the memento is asked for.

    Ensures:
        - the three places hold the old model during the ask and the new one after, and the new session launches with it
    """
    hang( monkeypatch )
    seen = {}

    async def during( kit, persona_id, session, client ):
        """
        Ensures:
            - the models are read mid-wait, then the wait is ended
        """
        seen[ "during" ] = read_models( kit, persona_id )
        kit.host.end_handshake( persona_id, "now" )

    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=60, model=NEW )
    assert NEW not in seen[ "during" ] and read_models( kit, found[ "persona_id" ] ) == ( NEW, NEW, NEW )
    assert read_launches( kit, found[ "persona_id" ] )[ -1 ] == ( None, NEW )


def test_a_crash_during_the_wait_relaunches_the_old_conversation_on_the_old_model( tmp_path, monkeypatch ):
    """
    A crash-restart mid-wait does not pair the old conversation with the new model.

    Ensures:
        - every launch that names the new model names no conversation
    """
    hang( monkeypatch )

    async def during( kit, persona_id, session, client ):
        """
        Ensures:
            - the engine is killed while it is asked
        """
        os.killpg( session.process.pid, signal.SIGKILL )
        await asyncio.sleep( 1.0 )
        kit.host.end_handshake( persona_id, "now" )

    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=60, model=NEW )
    launches   = read_launches( kit, found[ "persona_id" ] )
    assert launches[ -1 ] == ( None, NEW ) and all( conversation is None for conversation, model in launches if model == NEW )


@pytest.mark.parametrize( "state", [ "closed", "dismissing", "quota_blocked", "login_held" ] )
def test_a_deferred_respin_leaves_the_model_as_it_was( tmp_path, state ):
    """
    A re-spin that does not go ahead writes nothing.

    Ensures:
        - the row, the file and the cache keep the old model
    """
    async def go():
        """
        Ensures:
            - returns the models before and after
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        before = read_models( kit, persona_id )
        kit.registry.update_row( persona_id, { "state": state } )
        await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator", now=True, model=NEW )
        after = read_models( kit, persona_id )
        await kit.stop_all()
        return before, after
    before, after = run( go() )
    assert after == before and NEW not in after


def test_a_respin_that_waits_for_the_turns_end_keeps_its_model( tmp_path ):
    """
    The model waits with the re-spin.

    Ensures:
        - the release re-spins with it
    """
    async def go():
        """
        Ensures:
            - returns the models after the release
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        kit.host.sessions[ persona_id ].state = persona_host.SessionState.busy
        await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator", wait_for_turn_end=True, model=NEW )
        assert NEW not in read_models( kit, persona_id )
        kit.host.sessions[ persona_id ].state                        = persona_host.SessionState.idle
        kit.host.state.values[ persona_host.RESPIN_TIMEOUT_SETTING ] = 1
        assert kit.host.release_waiting_respin( persona_id ) is True
        await wait_until( lambda: kit.registry.get_row( persona_id ).model == NEW and not kit.host.handshakes )
        await asyncio.gather( *kit.host.tasks, return_exceptions=True )
        models = read_models( kit, persona_id )
        await kit.stop_all()
        return models
    assert run( go() ) == ( NEW, NEW, NEW )


def test_a_manifest_that_cannot_be_written_changes_nothing_and_keeps_the_engine( tmp_path, monkeypatch ):
    """
    The row and the cache never run ahead of the file.

    Ensures:
        - the three places keep the old model and the same engine goes on
    """
    async def go():
        """
        Ensures:
            - returns the models before and after, and whether the session is the same
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        before, session = read_models( kit, persona_id ), kit.host.sessions[ persona_id ]

        def fail( directory, manifest ):
            """
            Ensures:
                - raises as a full disk would
            """
            raise OSError( "no space" )

        monkeypatch.setattr( persona_host, "write_rendered_manifest", fail )
        await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator", now=True, model=NEW )
        after, same = read_models( kit, persona_id ), kit.host.sessions.get( persona_id ) is session
        await kit.stop_all()
        return before, after, same
    before, after, same = run( go() )
    assert after == before and same


def post_respin( tmp_path, body, state="idle", end_wait=None ):
    """
    Send one re-spin to the route.

    Ensures:
        - returns the reply, the keyword arguments each `begin_respin` was given and the row's model afterwards
    """
    async def go():
        """
        Ensures:
            - the clauses of the enclosing function
        """
        harness, given = ApiHarness( tmp_path ), []
        harness.add_row( "aaaa0001", state=state )

        async def begin_respin( row, trigger, **facts ):
            """
            Ensures:
                - keeps what the route handed on
            """
            given.append( facts )

        harness.services.begin_respin, harness.services.end_respin_wait = begin_respin, end_wait
        async with harness.client() as client:
            reply = await client.post( "/personas/aaaa0001/respin", json=body )
            await asyncio.sleep( 0.05 )
        return reply, given, harness.registry.get_row( "aaaa0001" ).model
    return run_api( go() )


def test_the_route_hands_the_model_on_and_writes_nothing_of_it( tmp_path ):
    """
    The route only passes the model.

    Ensures:
        - the re-spin is given it and the row keeps its own
    """
    reply, given, model = post_respin( tmp_path, { "model": NEW } )
    assert reply.status_code == 202 and given == [ { "wait_for_turn_end": False, "model": NEW } ] and model != NEW


@pytest.mark.parametrize( "body, field", [ ( { "engine": "agy" }, "engine" ), ( { "model": "" }, "model" ), ( { "model": "  " }, "model" ),
                                           ( { "model": "a\nb" }, "model" ), ( { "model": "--mode" }, "model" ) ] )
def test_the_route_refuses_an_engine_and_a_model_that_is_no_name( tmp_path, body, field ):
    """
    What cannot be honoured is refused by name.

    Ensures:
        - 422 naming the field, and no re-spin
    """
    reply, given, _ = post_respin( tmp_path, body )
    assert reply.status_code == 422 and reply.json()[ "error" ][ "detail" ][ "field" ] == field and given == []


def test_a_model_sent_to_end_a_wait_is_refused_and_the_wait_goes_on( tmp_path ):
    """
    A re-spin under way takes no new model.

    Ensures:
        - 409, and the wait is not ended
    """
    ended           = []
    reply, given, _ = post_respin( tmp_path, { "model": NEW, "now": True }, state="respinning", end_wait=lambda persona_id: ended.append( persona_id ) or True )
    assert reply.status_code == 409 and ended == [] and given == []


@pytest.mark.parametrize( "words, sent", [ ( [ "aaaa0001", "--model", NEW ], { "trigger": "operator", "now": False, "model": NEW } ),
                                           ( [ "aaaa0001" ], { "trigger": "operator", "now": False } ) ] )
def test_the_command_sends_the_model( monkeypatch, words, sent ):
    """
    `lupin persona respin --model`.

    Ensures:
        - the body carries the model only when one is given
    """
    bodies = []

    def call_kernel( method, path, body=None, key=None ):
        """
        Ensures:
            - keeps the body and answers a waiting re-spin
        """
        bodies.append( body )
        return 202, { "waiting": True, "name": "Cass" }

    monkeypatch.setattr( cli, "call_kernel", call_kernel )
    assert cli.respin_persona( words, io.StringIO(), io.StringIO() ) == cli.EXIT_DONE and bodies == [ sent ]


async def spawn_busy( kit ):
    """Ensures: a spawned persona whose session reads busy; returns its id."""
    async with kit.client() as client:
        persona_id = await kit.spawn( client )
        await kit.finish()
    kit.host.sessions[ persona_id ].state                        = persona_host.SessionState.busy
    kit.host.state.values[ persona_host.RESPIN_TIMEOUT_SETTING ] = 1
    return persona_id


async def ask_respin( kit, persona_id, trigger, model=None ):
    """Ensures: one re-spin request that waits for the turn's end."""
    await kit.host.begin_respin( kit.registry.get_row( persona_id ), trigger, wait_for_turn_end=True, model=model )


async def end_turn( kit, persona_id ):
    """Ensures: the waiting re-spin is released and has run."""
    kit.host.sessions[ persona_id ].state = persona_host.SessionState.idle
    assert kit.host.release_waiting_respin( persona_id ) is True
    await asyncio.gather( *kit.host.tasks, return_exceptions=True )


def test_a_waiting_respin_that_meets_a_hold_still_waits_with_its_model( tmp_path ):
    """Ensures: deferred while held, then run with the model at a later turn's end."""
    async def go():
        """Ensures: a hold at the first release, none at the second."""
        kit        = Kit( tmp_path )
        persona_id = await spawn_busy( kit )
        await ask_respin( kit, persona_id, "operator", NEW )
        kit.host.sessions[ persona_id ].hold_cause = "quota"
        await end_turn( kit, persona_id )
        held                                       = read_models( kit, persona_id )
        kit.host.sessions[ persona_id ].hold_cause = None
        await end_turn( kit, persona_id )
        models = read_models( kit, persona_id )
        await kit.stop_all()
        return held, models
    held, models = run( go() )
    assert NEW not in held and models == ( NEW, NEW, NEW )


@pytest.mark.parametrize( "trigger, kept", [ ( "operator", False ), ( "context_pressure", True ) ] )
def test_the_later_of_two_waiting_requests_wins( tmp_path, trigger, kept ):
    """Ensures: a later operator's request with no model drops it; the kernel's own keeps it."""
    async def go():
        """Ensures: two requests in one turn."""
        kit        = Kit( tmp_path )
        persona_id = await spawn_busy( kit )
        await ask_respin( kit, persona_id, "operator", NEW )
        await ask_respin( kit, persona_id, trigger )
        await end_turn( kit, persona_id )
        models = read_models( kit, persona_id )
        await kit.stop_all()
        return models
    assert ( NEW in run( go() ) ) is kept
