"""
Lifecycle-9 on the fakes: the start and each launch end a scope no row takes back.

A start ends the scope of every row it does not take back, and a launch frees its scope's name first.

The two service manager commands are injected; no real `systemctl` runs.
The start is the kernel's own `apply_start_plan` on six rows and `end_scopes_not_taken_back`.
`serve_kernel` with a stand-in host then shows the step comes before any adopt.
A start whose first command gives no status runs no other and still reports ready (row 287, detail 3).
The launch is a real spawn on the persona host's test kit, whose scope name is found taken.
"""
import asyncio
import json
import os
import signal
import tempfile
import types

from uhw_kernel.config.configuration_tables import EngineMemory
from uhw_kernel.kernel_service import apply_start_plan, end_scopes_not_taken_back, prepare_service, serve_kernel
from uhw_kernel.lifecycle import build_descriptor_names
from uhw_kernel.log import mapper
from uhw_kernel.registry import Registry
from uhw_kernel.scope_ending import build_scope_name
from uhw_kernel.session_log import is_durable_kind
from uhw_kernel.tests.test_kernel_service import build_fields, build_row, build_state, build_store
from uhw_kernel.tests.test_persona_host import GIBIBYTE, MEBIBYTE, Kit, run
from uhw_kernel.tests.test_scope_ending import FakeServiceManager, SilentServiceManager

ROWS = ( "new00001", "wake0002", "spin0003", "lost0004", "kept0005", "old00006" )


def plant_six_rows( registry ):
    """
    Plant the six rows of Lifecycle-9 on the registry, in its order.

    Ensures:
        - found `provisioning`; found `idle` with no process; found `respinning`; `busy` with a living process and no descriptors;
          `idle` with a living process and its three descriptors, which the plan reattaches; closed earlier

    Raises:
        - nothing
    """
    registry.rows = { "new00001": build_row( "new00001", state="provisioning" ), "wake0002": build_row( "wake0002" ),
                      "spin0003": build_row( "spin0003", state="respinning" ), "lost0004": build_row( "lost0004", state="busy", process_id=991 ),
                      "kept0005": build_row( "kept0005", process_id=992 ), "old00006": build_row( "old00006", state="closed" ) }


def build_living_scopes():
    """
    Build the scopes the service manager holds.

    Ensures:
        - scopes for the first, second, fourth and fifth rows, and one of an identifier the registry does not hold
    """
    return [ build_scope_name( row ) for row in ( "new00001", "wake0002", "lost0004", "kept0005" ) ] + [ "lupin-persona-ffffffff.scope" ]


def build_store_handing_back( persona_id ):
    """Ensures: a stand-in descriptor store that hands back the persona's three descriptors."""
    handed = { name: number for number, name in enumerate( build_descriptor_names( persona_id ), start=900 ) }
    return types.SimpleNamespace( read_inherited=lambda: dict( handed ) )


def test_lifecycle_9_a_start_ends_the_scopes_of_the_rows_it_does_not_take_back_in_the_registry_order( tmp_path ):
    """
    The start's step on the six rows, after the kernel's own reattach plan.

    Ensures:
        - three `session.scope_ended` with `found_at: start`, for the first, second and fourth rows, in order, `state_found` as found
        - no command names the reattached row, the closed row or the unknown identifier, and their scopes live
        - no record for the settled row that has no scope; a host that makes no scopes runs nothing

    Raises:
        - AssertionError when a record, a command or a living scope differs
    """
    registry = Registry( tmp_path / "registry.json" )
    plant_six_rows( registry )
    plan     = apply_start_plan( registry, build_store_handing_back( "kept0005" ), alive=lambda process_id: True, kill=lambda process_id: None )
    assert list( plan[ "reattach" ] ) == [ "kept0005" ]
    manager  = FakeServiceManager( build_living_scopes() )
    records  = end_scopes_not_taken_back( registry, plan, True, manager.run )
    assert [ ( record[ "persona_id" ], record[ "found_at" ], record[ "state_found" ] ) for record in records ] == [
        ( "new00001", "start", "provisioning" ), ( "wake0002", "start", "idle" ), ( "lost0004", "start", "busy" ) ]
    named    = { call[ 0 ][ -1 ] for call in manager.calls }
    assert not named & { build_scope_name( "kept0005" ), build_scope_name( "old00006" ), "lupin-persona-ffffffff.scope" }
    assert manager.living == { build_scope_name( "kept0005" ), "lupin-persona-ffffffff.scope" }
    idle     = FakeServiceManager( build_living_scopes() )
    assert end_scopes_not_taken_back( registry, plan, False, idle.run ) == [] and idle.calls == []


def test_lifecycle_9_serving_ends_the_scopes_and_logs_them_before_any_engine_is_adopted():
    """
    `serve_kernel` runs the step after the plan and before the first adopt.

    It logs each record in the kernel's log.

    Ensures:
        - every scope command runs before the reattached row is adopted
        - one `session.scope_ended` for the settled row whose scope lived, `state_found: provisioning`

    Raises:
        - AssertionError when the order or the record differs
    """
    home    = tempfile.mkdtemp()
    os.makedirs( os.path.join( home, ".lupin", "kernel" ) )
    registry = Registry( os.path.join( home, ".lupin", "kernel", "registry.json" ) )
    registry.rows = { "new00001": build_row( "new00001", state="provisioning" ), "kept0005": build_row( "kept0005", process_id=os.getpid() ) }
    registry.flush()
    store, _ = build_store( { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "3", "LISTEN_FDNAMES": ":".join( build_descriptor_names( "kept0005" ) ) } )
    context  = prepare_service( build_state(), home, store=store )
    assert list( context.plan[ "reattach" ] ) == [ "kept0005" ]
    order    = []
    manager  = FakeServiceManager( [ build_scope_name( "new00001" ) ] )
    def run_scope( argv, seconds ):
        """Ensures: the command recorded in the order, answered by the fake service manager."""
        order.append( ( "scope", argv[ 2 ], argv[ -1 ] ) )
        return manager.run( argv, seconds )
    async def adopt( row, descriptors ):
        """Ensures: the adopt recorded in the order."""
        order.append( ( "adopt", row.persona_id ) )
        return True
    async def wait_for_stop( stop ):
        """Ensures: returns once the kernel's stop is set."""
        await stop.wait()
    async def close_sockets():
        """Ensures: nothing; the stand-in host holds no socket."""
    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={}, use_scope=True, read_settings=lambda: {}, adopt=adopt, stop_for_kernel=unused, write_persona_record=unused,
                                    resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused,
                                    deliver=unused, build_capacity=unused, build_quota=unused, find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=wait_for_stop, close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None,
                                    start_open_sockets=lambda: [], find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] },
                                    count_sockets=lambda: { "connected": 0, "total": 0 } )
    async def scenario():
        """Ensures: the kernel served until ready, then stopped with SIGUSR1."""
        ready = asyncio.Event()
        task  = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=ready.set, host=host, run_scope_command=run_scope ) )
        await asyncio.wait_for( ready.wait(), 10 )
        os.kill( os.getpid(), signal.SIGUSR1 )
        assert await asyncio.wait_for( task, 10 ) == "restart"
    asyncio.run( scenario() )
    adopted = order.index( ( "adopt", "kept0005" ) )
    assert all( entry[ 0 ] == "scope" for entry in order[ :adopted ] ) and len( order[ :adopted ] ) == 2      # new00001 only: kept0005 is reattached
    assert not [ entry for entry in order if entry[ 0 ] == "scope" and entry[ 2 ] == build_scope_name( "kept0005" ) ]
    lines   = [ json.loads( line ) for name in sorted( os.listdir( context.log_directory ) ) if name.endswith( ".jsonl" )
                for line in open( os.path.join( context.log_directory, name ), encoding="utf-8" ).read().splitlines() ]
    ended   = [ line[ "data" ] for line in lines if line[ "kind" ] == "session.scope_ended" ]
    assert ended == [ { "persona_id": "new00001", "scope": build_scope_name( "new00001" ), "found_at": "start", "state_found": "provisioning" } ]


def test_lifecycle_9_a_start_whose_first_scope_command_gives_no_status_runs_no_other_and_reports_ready():
    """
    Row 287, detail 3: a start whose first scope command gives no status.

    The start has three rows it does not take back; the service manager gives no status to the first command.

    Ensures:
        - only the first row's kill command runs
        - no `session.scope_ended` is written in the kernel's log
        - the kernel reports ready

    Raises:
        - AssertionError when a command, a record or the readiness differs
    """
    home     = tempfile.mkdtemp()
    os.makedirs( os.path.join( home, ".lupin", "kernel" ) )
    registry = Registry( os.path.join( home, ".lupin", "kernel", "registry.json" ) )
    rows     = ( "aaaaaaaa", "bbbbbbbb", "cccccccc" )
    registry.rows = { row: build_row( row, state="provisioning" ) for row in rows }
    registry.flush()
    store, _ = build_store()
    context  = prepare_service( build_state(), home, store=store )
    assert list( context.plan[ "reattach" ] ) == []
    manager  = SilentServiceManager( [ build_scope_name( row ) for row in rows ], silent_from=0 )
    async def wait_for_stop( stop ):
        """Ensures: returns once the kernel's stop is set."""
        await stop.wait()
    async def close_sockets():
        """Ensures: nothing; the stand-in host holds no socket."""
    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={}, use_scope=True, read_settings=lambda: {}, adopt=unused, stop_for_kernel=unused, write_persona_record=unused,
                                    resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused,
                                    deliver=unused, build_capacity=unused, build_quota=unused, find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=wait_for_stop, close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None,
                                    start_open_sockets=lambda: [], find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] },
                                    count_sockets=lambda: { "connected": 0, "total": 0 } )
    ready  = []
    async def scenario():
        """Ensures: the kernel served until ready, then stopped with SIGUSR1."""
        signalled = asyncio.Event()
        def mark_ready():
            """Ensures: the readiness recorded and signalled."""
            ready.append( True )
            signalled.set()
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=mark_ready, host=host, run_scope_command=manager.run ) )
        await asyncio.wait_for( signalled.wait(), 10 )
        os.kill( os.getpid(), signal.SIGUSR1 )
        assert await asyncio.wait_for( task, 10 ) == "restart"
    asyncio.run( scenario() )
    assert ready == [ True ]
    assert [ ( call[ 0 ][ 2 ], call[ 0 ][ -1 ] ) for call in manager.calls ] == [ ( "kill", build_scope_name( "aaaaaaaa" ) ) ]
    lines  = [ json.loads( line ) for name in sorted( os.listdir( context.log_directory ) ) if name.endswith( ".jsonl" )
               for line in open( os.path.join( context.log_directory, name ), encoding="utf-8" ).read().splitlines() ]
    assert not [ line for line in lines if line[ "kind" ] == "session.scope_ended" ]


def test_lifecycle_9_a_launch_whose_scope_name_is_taken_frees_it_writes_one_record_and_then_starts( tmp_path ):
    """
    A spawn on a host that makes scopes, its scope's name found taken.

    Ensures:
        - the two commands run before the engine's process exists
        - one `session.scope_ended { found_at: launch, state_found: provisioning }` in the kernel's log, and the persona starts

    Raises:
        - AssertionError when the order, the record or the start differs
    """
    async def go():
        """Ensures: the spawn's records and the row once the launch has decided."""
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        kit.next_name_taken = True
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row     = kit.registry.get_row( persona_id )
            ended   = [ data for kind, data in kit.records if kind == "session.scope_ended" ]
            assert ended == [ { "persona_id": persona_id, "scope": build_scope_name( persona_id ), "found_at": "launch", "state_found": "provisioning" } ]
            assert [ ( call[ 0 ][ 2 ], call[ 1 ] ) for call in kit.scope_calls[ :2 ] ] == [ ( "kill", False ), ( "stop", False ) ]
            assert row.state == "idle" and row.spawn == { "status": "spawned" } and row.process_id is not None
            await kit.stop_all()
    run( go() )


def test_lifecycle_9_a_host_that_makes_no_scopes_runs_no_command_at_a_launch( tmp_path ):
    """
    A spawn on a host that makes no scopes.

    Ensures:
        - no service manager command runs and no `session.scope_ended` is written; the persona starts

    Raises:
        - AssertionError when a command runs or a record is written
    """
    async def go():
        """Ensures: the spawn decided with no command run."""
        kit = Kit( tmp_path )
        kit.next_name_taken = True
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            assert kit.scope_calls == [] and not [ kind for kind, _ in kit.records if kind == "session.scope_ended" ]
            assert kit.registry.get_row( persona_id ).state == "idle"
            await kit.stop_all()
    run( go() )


def test_the_record_is_a_notice_in_the_console_and_durable():
    """
    `session.scope_ended` stands in the console's levels at `notice`, and the writer syncs it.

    Ensures:
        - its level is `notice`; it is a durable kind

    Raises:
        - AssertionError when the level or the durability differs
    """
    assert mapper.get_level( "session.scope_ended", {} ) == mapper.NOTICE and is_durable_kind( "session.scope_ended" )
