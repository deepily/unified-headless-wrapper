"""The serving half of the start on fakes: the registry, the one-kernel check, the reattach plan, the socket, READY=1 and the two stops."""
import asyncio
import json
import os
import signal
import socket
import tempfile
import threading
import types
from pathlib import Path

import httpx
import pytest

from uhw_kernel import kernel_service
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.kernel_service import ( ServiceRefused, apply_start_plan, claim_socket, prepare_service, probe_kernel, read_previous_run,
                                        serve_kernel )
from uhw_kernel.lifecycle import DescriptorStore
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.session_log import LogSettings
from uhw_kernel.tests.test_api import FakeReader


def build_state():
    runtime = types.SimpleNamespace( log_settings=LogSettings( 64, 1024 ), host_config=types.SimpleNamespace( total_bytes=1 ), stop_drain_seconds=1 )
    pending = []
    return types.SimpleNamespace( card_poster=CardPoster( "http://lupin.test", "owner@example.org", "key", pending ), runtime=runtime, settings_sha256="0" * 64, values={ "kernel host class": "test", "kernel interrupt hold seconds": 900, "kernel idempotency minutes": 10,
                                                                                  "kernel host memory sample seconds": 15, "kernel host memory log minutes": 10 },
                                  account_privileged=False, admission_reader=FakeReader(), monitor=None, pending_cards=pending, pairs={ "app timezone": "America/New_York" }, root="/lupin" )


def build_fields():
    return { "version": "0.0.1", "invariants": [], "previous_run": None, "reattached": 0, "resume_pending": 0, "crash_looping": [],
             "schema_migrated_from": None, "slice_bound": True }


def build_row( persona_id, **changes ):
    return PersonaRow( persona_id, "implementer", "agy", "m", "uhw", "agy.cli@uhw.deepily.ai", "/w", state="idle", **changes )


def build_store( environment=None ):
    sent = []
    return DescriptorStore( environment or {}, sender=lambda text, descriptors: sent.append( ( text, descriptors ) ) ), sent


def build_socket_directory():
    return tempfile.mkdtemp()      # a socket path must stay short


def test_a_dead_socket_file_is_removed_and_a_missing_one_is_left_alone():
    path = os.path.join( build_socket_directory(), "kernel.sock" )
    claim_socket( path )
    Path( path ).write_text( "" )
    claim_socket( path, probe=lambda given: None )
    assert not os.path.exists( path )


def test_a_live_kernel_on_the_socket_is_a_refusal_naming_its_process():
    path = os.path.join( build_socket_directory(), "kernel.sock" )
    Path( path ).write_text( "" )
    with pytest.raises( ServiceRefused, match="process 4121" ): claim_socket( path, probe=lambda given: 4121 )
    assert os.path.exists( path )


def test_probe_kernel_reads_nothing_from_a_path_nobody_listens_on():
    assert probe_kernel( os.path.join( build_socket_directory(), "none.sock" ) ) is None


def test_the_previous_run_is_the_newest_stopping_record( tmp_path ):
    assert read_previous_run( tmp_path ) is None
    ( tmp_path / "a.jsonl" ).write_text( json.dumps( { "timestamp": "t1", "kind": "kernel.stopping", "data": { "reason": "stop" } }, separators=( ",", ":" ) ) + "\n" )
    ( tmp_path / "b.jsonl" ).write_text( json.dumps( { "timestamp": "t2", "kind": "kernel.stopping", "data": { "reason": "restart" } }, separators=( ",", ":" ) ) + "\n" )
    assert read_previous_run( tmp_path ) == { "stopped_at": "t2", "reason": "restart" }


def test_a_row_with_a_process_and_no_descriptors_resumes_and_loses_its_process( tmp_path ):
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", process_id=999 ), "aaaa0002": build_row( "aaaa0002" ), "aaaa0003": build_row( "aaaa0003", crash_looping=True ) }
    store, _ = build_store()
    result = apply_start_plan( registry, store, alive=lambda process_id: True )
    assert result[ "reattach" ] == {} and sorted( result[ "resume_pending" ] ) == [ "aaaa0001", "aaaa0002", "aaaa0003" ] and result[ "crash_looping" ] == [ "aaaa0003" ]
    assert registry.get_row( "aaaa0001" ).process_id is None and registry.get_row( "aaaa0001" ).resume_reason == "kernel_restart"
    assert registry.get_row( "aaaa0002" ).resume_reason is None


def test_a_row_with_a_live_process_and_its_three_descriptors_is_left_for_serving_to_adopt( tmp_path ):
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", process_id=999 ) }
    environment = { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "3", "LISTEN_FDNAMES": "persona-aaaa0001-in:persona-aaaa0001-out:persona-aaaa0001-err" }
    store, _ = build_store( environment )
    result = apply_start_plan( registry, store, alive=lambda process_id: True )
    assert result[ "resume_pending" ] == [] and registry.get_row( "aaaa0001" ).process_id == 999
    assert result[ "reattach" ] == { "aaaa0001": { "persona-aaaa0001-in": 3, "persona-aaaa0001-out": 4, "persona-aaaa0001-err": 5 } }


def test_a_registry_newer_than_the_kernel_is_a_refusal( tmp_path ):
    directory = tmp_path / ".lupin" / "kernel"
    directory.mkdir( parents=True )
    ( directory / "registry.json" ).write_text( json.dumps( { "schema_version": 99, "rows": [] } ) )
    store, _ = build_store()
    with pytest.raises( ServiceRefused, match="newer than the kernel" ): prepare_service( build_state(), str( tmp_path ), store=store )


def test_prepare_gives_the_later_fields_of_the_started_record( tmp_path ):
    store, _ = build_store()
    context = prepare_service( build_state(), str( tmp_path ), store=store )
    assert context.later_fields == { "previous_run": None, "reattached": 0, "resume_pending": 0, "crash_looping": [], "schema_migrated_from": None }


def test_serving_binds_the_socket_at_0600_answers_ready_and_a_restart_stop_removes_it( tmp_path ):
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    seen = {}

    async def scenario():
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home ) )
        while not os.path.exists( context.socket_path ) or not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        seen[ "mode" ] = os.stat( context.socket_path ).st_mode & 0o777
        transport = httpx.AsyncHTTPTransport( uds=context.socket_path )
        async with httpx.AsyncClient( transport=transport, base_url="http://kernel" ) as client:
            seen[ "health" ] = ( await client.get( "/health" ) ).json()
        os.kill( os.getpid(), signal.SIGUSR1 )
        seen[ "reason" ] = await asyncio.wait_for( task, 10 )

    asyncio.run( scenario() )
    assert seen[ "mode" ] == 0o600 and seen[ "health" ][ "state" ] == "ready" and seen[ "reason" ] == "restart"
    assert not os.path.exists( context.socket_path )
    assert read_previous_run( context.log_directory )[ "reason" ] == "restart"


def test_a_stop_writes_kernel_stopped_and_a_second_start_sees_the_previous_run():
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )

    async def scenario():
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    log_text = "".join( path.read_text() for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) )
    assert '"kind":"kernel.stopping"' in log_text and '"kind":"kernel.stopped"' in log_text
    again = prepare_service( build_state(), home, store=store )
    assert again.later_fields[ "previous_run" ][ "reason" ] == "stop"


def test_the_kernel_directory_is_private_so_the_socket_is_unreachable_before_its_own_mode_is_set( tmp_path ):
    directory = tmp_path / ".lupin" / "kernel"
    directory.mkdir( parents=True, mode=0o755 )
    os.chmod( directory, 0o755 )
    store, _ = build_store()
    prepare_service( build_state(), str( tmp_path ), store=store )
    assert ( directory.stat().st_mode & 0o777 ) == 0o700
    fresh = tmp_path / "other"
    prepare_service( build_state(), str( fresh ), store=store )
    assert ( ( fresh / ".lupin" / "kernel" ).stat().st_mode & 0o777 ) == 0o700


def test_an_api_server_that_dies_ends_the_kernel_with_its_error_and_leaves_no_socket( monkeypatch ):
    import uvicorn
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )

    async def dying_serve( self, sockets=None ):
        Path( self.config.uds ).write_text( "" )
        self.started = True
        await asyncio.sleep( 0.3 )
        raise RuntimeError( "the server died" )

    monkeypatch.setattr( uvicorn.Server, "serve", dying_serve )
    with pytest.raises( RuntimeError, match="the server died" ):
        asyncio.run( asyncio.wait_for( serve_kernel( build_state(), build_fields(), context, home ), 10 ) )
    assert not os.path.exists( context.socket_path )
    log_text = "".join( path.read_text() for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) )
    assert '"kind":"kernel.stopping"' in log_text and '"reason":"crashed"' in log_text and '"kind":"kernel.stopped"' not in log_text


def test_serving_adopts_each_reattach_row_before_ready_and_a_plain_stop_stops_every_session_and_counts_the_outcomes():
    home    = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    context.registry.rows[ "aaaa0001" ] = build_row( "aaaa0001", process_id=999 )
    context.plan[ "reattach" ] = { "aaaa0001": { "persona-aaaa0001-in": 3, "persona-aaaa0001-out": 4, "persona-aaaa0001-err": 5 } }
    order, stopped, closed = [], [], []

    async def adopt( row, descriptors ):
        order.append( ( "adopt", row.persona_id, sorted( descriptors ) ) )
        return True

    async def stop_for_kernel( row, drain_seconds ):
        stopped.append( ( row.persona_id, "kernel_stop", drain_seconds ) )
        return "cut"

    async def run_memory_sampler( stop ):
        order.append( "sampler" )
        await stop.wait()

    async def close_sockets():
        closed.append( "sockets" )

    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={ "aaaa0001": object() }, use_scope=False, read_settings=lambda: {}, adopt=adopt, stop_for_kernel=stop_for_kernel, write_persona_record=unused, resolve_requests=unused, provision=unused,
                                    begin_dismissal=unused, begin_respin=unused, can_fit_wake=unused, deliver=unused, build_capacity=unused, build_quota=unused,
                                    run_memory_sampler=run_memory_sampler, close_sockets=close_sockets,
                                    start_open_sockets=lambda: order.append( "sockets" ) )

    async def scenario():
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=lambda: order.append( "ready" ), host=host ) )
        while "ready" not in order: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    assert order[ 0 ][ :2 ] == ( "adopt", "aaaa0001" ) and order[ 1: 3 ] == [ "sockets", "ready" ] and order[ 3: ] == [ "sampler" ] and stopped == [ ( "aaaa0001", "kernel_stop", 1 ) ]
    assert closed == [ "sockets" ]                                              # the sockets are closed once, at the stop
    log_text = "".join( path.read_text() for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) )
    assert '"cut":1' in log_text and '"drained":0' in log_text



def read_kernel_log( context ):
    """Ensures: every record of the kernel's log under the context's folder, in order."""
    return [ json.loads( line ) for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]


def serve_with_cards( monkeypatch, timeout_seconds, answer=( 200, { "status": "queued", "delivered": True } ), door_seconds=0.0 ):
    """
    Ensures:
        - serves a kernel on the fakes with one card queued before the serve step, the persona host built by `serve_kernel` itself
          (its card writer captured), fires one alert through that host after READY, then stops with SIGUSR1
        - returns ( state, context, the posts the door received, the card writer the persona host was handed )
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    state = build_state()
    posted, handed = [], {}

    async def door( address, headers, method, timeout ):
        await asyncio.sleep( door_seconds )
        posted.append( ( method, timeout ) )
        return answer
    state.card_poster.send = door
    state.card_poster.post_card( { "message": "AGY's sign-in has lapsed.", "priority": "urgent", "type": "alert" } )
    real_host = kernel_service.PersonaHost

    def build_host( state_given, context_given, home_given, write, post_card, **options ):
        handed[ "post_card" ] = post_card
        handed[ "host" ]      = real_host( state_given, context_given, home_given, write, post_card, **options )
        return handed[ "host" ]
    monkeypatch.setattr( kernel_service, "PersonaHost", build_host )
    context = prepare_service( state, home, store=store )

    async def scenario():
        task = asyncio.create_task( serve_kernel( state, build_fields(), context, home, sender_timeout_seconds=timeout_seconds ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        handed[ "host" ].post_alert_of( build_row( "a1b2c3d4" ) )( "a1b2c3d4's engine process ended during a turn." )
        os.kill( os.getpid(), signal.SIGUSR1 )
        await asyncio.wait_for( task, 10 )

    asyncio.run( scenario() )
    return state, context, posted, handed[ "post_card" ]


def test_the_serve_step_posts_the_queued_card_once_and_hands_the_persona_host_the_cards_post( monkeypatch ):
    """Card-2 on the fakes (row 216, ruling 12): the queued card is posted as the serve step begins, the list then stays empty,
    and the persona host's hook is the card's post: its alert reaches the door too."""
    state, context, posted, handed = serve_with_cards( monkeypatch, 5 )
    assert handed == state.card_poster.post_card
    assert posted == [ ( "POST", 5 ), ( "POST", 5 ) ] and state.pending_cards == []
    assert [ line for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ] == []


def test_with_no_time_limit_named_nothing_posts_and_each_queued_card_leaves_one_record_at_the_stop( monkeypatch ):
    state, context, posted, handed = serve_with_cards( monkeypatch, None )
    assert posted == [] and state.pending_cards == []
    records = [ line[ "data" ] for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ]
    assert [ ( record[ "persona_id" ], record[ "channel" ] ) for record in records ] == [ ( None, "card" ), ( "a1b2c3d4", "card" ) ]


def test_the_stop_waits_for_a_post_under_way_and_its_record_reaches_the_log( monkeypatch ):
    state, context, posted, handed = serve_with_cards( monkeypatch, 5, answer=( 200, { "status": "user_not_available", "delivered": False } ),
                                                       door_seconds=0.3 )
    assert len( posted ) == 2
    records = [ line[ "data" ] for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ]
    assert sorted( ( record[ "persona_id" ] or "" ) for record in records ) == [ "", "a1b2c3d4" ]
    assert all( record[ "status" ] == "user_not_available" for record in records )
