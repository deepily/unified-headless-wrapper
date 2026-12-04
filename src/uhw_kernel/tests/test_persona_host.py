"""The personas of a kernel on fakes: spawn into a session, send, wake, dismiss, re-spin and adopt, through the control API where it reaches them.

Every engine is the scripted one (`fakes/scripted_engine.py`); the working tree, the launch and the notification client are stand-ins. No network,
no `agy`, no test VM.
"""
import asyncio
import dataclasses
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

import httpx
import pytest
import yaml
from zoneinfo import ZoneInfo

from uhw_kernel.api import build_application
from uhw_kernel.config.configuration_reread import AdmissionSettings
from uhw_kernel.config.configuration_tables import EngineMemory
from uhw_kernel.control_api import KernelError, identify_caller
from uhw_kernel.context_window_lookup import build_table
from uhw_kernel.kernel_service import ServiceContext, build_services
from uhw_kernel.launch import Launch
from uhw_kernel.lifecycle import DescriptorStore
from uhw_kernel.manifest import write_rendered_manifest
from uhw_kernel.memory_kill_watch import read_oom_kill_count
from uhw_kernel.persona_host import KillCounterCalls, PersonaHost
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.session import PressureSettings, SessionSettings
from uhw_kernel.session_log import CATALOGUE, LogSettings
from uhw_kernel.tests.test_api import OPERATOR
from uhw_kernel.tests.test_session import ENGINE, wait_until

FIXTURE = Path( __file__ ).parent / "fixtures" / "chief-of-staff.yaml"
ZONE    = ZoneInfo( "America/New_York" )


class FakeReader:
    def __init__( self, memory=None ):
        memory = memory if memory is not None else types.SimpleNamespace( reserve_bytes=1, cap_bytes=0, heap_mebibytes=None )
        self.configuration = types.SimpleNamespace( settings=AdmissionSettings( 14, 30, 5, False, 0.1, 1 ), memory={ "agy": memory }, quota=None, overage="never" )
    def get_current( self ): return self.configuration


def build_session_settings():
    pressure = PressureSettings( context_windows=build_table(), class_boundary_tokens=500000, notice_ratio={ "1m": 0.40, "200k": 0.60 },
                                 respin_ratio={ "1m": 0.50, "200k": 0.75 }, compaction_drop_fraction=0.50, action="respin", respin_ratio_override=None,
                                 compaction_action="none" )
    return SessionSettings( held_turn_seconds=600, held_turn_action="advise", interrupt_exit_seconds=30, launch_opening_seconds=10,
                            stderr_lines_per_minute=600, pressure=pressure )


class FakeKillCounter:
    """The kill watch's file calls on the Kit's stand-in files: a descriptor is the scope's path, and a change is signalled by the test."""

    def __init__( self, files ):
        self.files   = files
        self.changed = threading.Event()
        self.opened  = []
        self.closed  = []
        self.calls   = KillCounterCalls( self.open_counter, self.wait_for_change, self.read_count, self.closed.append )

    def open_counter( self, scope_path ):
        if f"{scope_path}/memory.events" not in self.files: return None
        self.opened.append( scope_path )
        return scope_path

    def wait_for_change( self, descriptor, timeout_milliseconds ):
        if not self.changed.wait( timeout_milliseconds / 1000 ): return False
        self.changed.clear()
        return True

    def read_count( self, descriptor ):
        text = self.files.get( f"{descriptor}/memory.events" )
        return None if text is None else read_oom_kill_count( text )

    def signal_change( self ):
        self.changed.set()


class Kit:
    """One host on a registry, with the stand-ins, and an HTTP client on its API."""

    def __init__( self, tmp_path, tree_status="created", engine_environment=None, zone=ZONE, use_scope=False, memory=None, timing=None ):
        self.tmp_path      = tmp_path
        self.records       = []
        self.versions_read = []
        self.cgroup_files  = {}
        self.kill_counter  = FakeKillCounter( self.cgroup_files )
        self.cards         = []
        self.sent          = []
        self.trees         = []
        self.tree_status   = tree_status
        self.launches      = 0
        self.engine_environment = engine_environment or {}
        self.registry      = Registry( tmp_path / "kernel" / "registry.json" )
        self.store         = DescriptorStore( {}, sender=lambda text, descriptors: self.sent.append( text ) )
        context            = ServiceContext( self.registry, str( tmp_path / "kernel" / "kernel.sock" ), str( tmp_path / "kernel" / "log" ), self.store, {}, {}, "2026-12-01T12:00:00-05:00" )
        state              = types.SimpleNamespace(
            root=str( tmp_path / "main" ), values={ "kernel fleet worktree root": str( tmp_path / "trees" ), "kernel host class": "test", "kernel host memory sample seconds": 15, "kernel host memory log minutes": 10, "kernel interrupt hold seconds": 900,
                                                    "kernel idempotency minutes": 10 }, pairs={}, monitor=None, pending_cards=self.cards,
            connection=types.SimpleNamespace( url="http://localhost:8000" ), admission_reader=FakeReader( memory ), settings_sha256="0" * 64, account_privileged=False,
            runtime=types.SimpleNamespace( log_settings=LogSettings( 64, 1024 ), host_config=types.SimpleNamespace( total_bytes=1, budget_bytes=10 ** 12, notice_ratio=0.6, respin_ratio=0.8, respin_window_hours=6 ), stop_drain_seconds=1 ) )
        ( tmp_path / "manifests" ).mkdir()
        self.host          = PersonaHost( state, context, str( tmp_path / "home" ), lambda kind, data: self.write_record( kind, data ), lambda card, **context: self.cards.append( card ), zone=zone,
                                          create_tree=self.create_tree, build_persona_launch=self.build_launch, manifest_directory=str( tmp_path / "manifests" ),
                                          use_scope=use_scope, session_settings=build_session_settings(), kernel_version="0.0.1", read_version=self.read_version,
                                          read_cgroup_file=self.cgroup_files.get, kill_counter_calls=self.kill_counter.calls, watch_wait_milliseconds=20,
                                          **( timing or dict( tick_seconds=0.05, stop_term_seconds=0.3, stop_kill_seconds=0.3 ) ) )
        fields             = { "version": "0.0.1", "invariants": [], "previous_run": None, "reattached": 0, "resume_pending": 0, "crash_looping": [], "schema_migrated_from": None,
                               "slice_bound": True }
        self.services      = build_services( state, fields, context, lambda kind, data: self.write_record( kind, data ), self.host, state_name="ready" )
        self.application   = build_application( self.services )

    async def read_version( self, engine ):
        self.versions_read.append( engine )
        return "1.5.22-fake"

    def write_record( self, kind, data ):
        assert kind in CATALOGUE, kind
        self.records.append( ( kind, data ) )

    def create_tree( self, main, root, persona_id ):
        path = Path( root ) / "main" / persona_id
        self.trees.append( persona_id )
        if self.tree_status == "refused": return { "path": None, "status": "refused", "reason": "path exists and is no tree", "setup": [] }
        path.mkdir( parents=True, exist_ok=True )
        return { "path": str( path ), "status": "created", "base_commit": "a" * 40, "setup": [] }

    def build_launch( self, manifest, row, context ):
        self.launches += 1
        line = [ sys.executable, ENGINE, "--input-format", "stream-json" ] + ( [ "--conversation", row.conversation_id ] if row.conversation_id else [] )
        return Launch( line, line, dict( self.engine_environment ) )

    def client( self ):
        return httpx.AsyncClient( transport=httpx.ASGITransport( app=self.application, raise_app_exceptions=False ), base_url="http://kernel", headers=OPERATOR )

    async def spawn( self, client, **extra ):
        reply = await client.post( "/personas", json={ "role": "chief_of_staff", "manifest": yaml.safe_load( FIXTURE.read_text() ), **extra } )
        assert reply.status_code == 202, reply.text
        return reply.json()[ "rows" ][ 0 ][ "persona_id" ]

    async def finish( self ):
        if self.services.tasks: await asyncio.gather( *self.services.tasks, return_exceptions=True )

    async def stop_all( self ):
        for persona_id in list( self.host.sessions ): await self.host.stop_session( self.registry.get_row( persona_id ), "test" )


def run( coroutine ): return asyncio.run( coroutine )


def test_spawning_the_chief_of_staff_leaves_an_idle_row_with_an_eight_hex_id_once_the_opening_frame_has_arrived( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            assert re.fullmatch( r"[0-9a-f]{8}", persona_id )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            assert row.state == "idle" and row.spawn == { "status": "spawned" } and row.process_id is not None and row.conversation_id
            assert row.workspace == str( tmp_path / "trees" / "main" / persona_id ) and row.role == "chief_of_staff"
            assert ( Path( kit.host.get_persona_directory( persona_id ) ) / "manifest.yaml" ).is_file()
            assert [ data[ "status" ] for kind, data in kit.records if kind == "provision.worktree" ] == [ "created" ] and persona_id in kit.host.sessions and kit.host.sessions[ persona_id ].process.pid == row.process_id
            await kit.stop_all()
    run( go() )


def test_adapter_rule_2_each_spawn_reads_the_engines_version_into_the_row_and_the_session_log( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row     = kit.registry.get_row( persona_id )
            assert row.engine_version == "1.5.22-fake" and kit.versions_read == [ "agy" ]
            assert kit.host.sessions[ persona_id ].identity.engine_version == "1.5.22-fake"
            await kit.stop_all()
    run( go() )


def test_the_engine_version_is_read_from_the_binary_and_a_missing_or_failing_binary_reads_none( tmp_path ):
    from uhw_kernel.persona_host import read_engine_version
    good = tmp_path / "good-engine"
    good.write_text( "#!/bin/sh\necho '1.5.22'\necho 'more'\n" )
    bad  = tmp_path / "bad-engine"
    bad.write_text( "#!/bin/sh\necho 'oops'\nexit 3\n" )
    slow = tmp_path / "slow-engine"
    slow.write_text( "#!/bin/sh\nsleep 5\n" )
    for path in ( good, bad, slow ): path.chmod( 0o755 )
    async def go():
        assert await read_engine_version( str( good ) ) == "1.5.22"
        assert await read_engine_version( str( bad ) ) is None
        assert await read_engine_version( str( tmp_path / "absent" ) ) is None
        assert await read_engine_version( str( slow ), seconds=0.2 ) is None
    run( go() )


MEBIBYTE   = 1024 ** 2
GIBIBYTE   = 1024 ** 3
SCOPE_ROOT = "/user.slice/user-1000.slice/user@1000.service/lupin.slice/lupin-personas.slice"


def test_the_scope_path_is_read_from_the_engines_cgroup_line_and_only_a_persona_scope_counts():
    from uhw_kernel.persona_host import find_scope_path
    files = { "/proc/41/cgroup": f"0::{SCOPE_ROOT}/lupin-persona-a1b2c3d4.scope\n", "/proc/42/cgroup": "0::/user.slice/session-3.scope\n" }
    assert find_scope_path( "a1b2c3d4", 41, files.get ) == f"/sys/fs/cgroup{SCOPE_ROOT}/lupin-persona-a1b2c3d4.scope"
    assert find_scope_path( "a1b2c3d4", 42, files.get ) is None                  # an uncapped start: the kernel's own cgroup
    assert find_scope_path( "ffff0000", 41, files.get ) is None                  # another persona's scope is not this one's
    assert find_scope_path( "a1b2c3d4", 43, files.get ) is None                  # no such process


def put_scope( kit, persona_id, current, kills, peak=None ):
    """Writes the stand-in files of the persona's scope and its engine's cgroup line."""
    pid   = kit.registry.get_row( persona_id ).process_id
    scope = f"/sys/fs/cgroup{SCOPE_ROOT}/lupin-persona-{persona_id}.scope"
    kit.cgroup_files.update( { f"/proc/{pid}/cgroup": f"0::{SCOPE_ROOT}/lupin-persona-{persona_id}.scope\n", f"{scope}/memory.current": str( current ),
                               f"{scope}/memory.stat": f"anon {current // 2}\nfile 0\n", f"{scope}/memory.events": f"low 0\noom 0\noom_kill {kills}\n" } )
    if peak is not None: kit.cgroup_files[ f"{scope}/memory.peak" ] = str( peak )
    return scope


def test_capacity_6_the_sampler_reads_each_running_scope_logs_a_sample_and_tells_a_new_kill_once( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            scope = put_scope( kit, persona_id, 100 * MEBIBYTE, 0, peak=150 * MEBIBYTE )
            records, write = [], kit.host.write_persona_record
            kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
            await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
            row = kit.registry.get_row( persona_id )
            assert row.cgroup_path == scope and row.capped is True
            assert await kit.host.sample_memory() == [ persona_id ]
            memory = kit.registry.get_row( persona_id ).memory
            assert memory[ "current_bytes" ] == 100 * MEBIBYTE and memory[ "peak_bytes" ] == 150 * MEBIBYTE and memory[ "cap_bytes" ] == 400 * MEBIBYTE
            assert memory[ "ratio" ] == 0.25 and memory[ "status" ] == "ok"
            kit.cgroup_files[ f"{scope}/memory.events" ] = "oom_kill 2\n"            # the engine died with the allocator: two kills
            await kit.host.sample_memory()
            await kit.host.sample_memory()                                           # the same count again is no new kill
            assert [ kind for kind, data in records if kind == "session.oom_killed" ] == [ "session.oom_killed" ]
            killed = [ data for kind, data in records if kind == "session.oom_killed" ][ 0 ]
            assert killed == { "last_current_bytes": 100 * MEBIBYTE, "peak_bytes": 150 * MEBIBYTE, "cap_bytes": 400 * MEBIBYTE, "slice_bound": False, "killer": "cgroup" }
            assert len( [ kind for kind, data in records if kind == "memory.sample" ] ) == 1          # one per `kernel host memory log minutes`
            assert len( kit.cards ) == 1 and kit.registry.get_row( persona_id ).state != "closed"
            await kit.stop_all()
    run( go() )


async def build_kill_rig( kit, client ):
    """Ensures: a spawned persona whose row has gained its scope (the watch begun) and a spy on the persona's records; returns ( persona_id, scope, records )."""
    persona_id = await kit.spawn( client )
    await kit.finish()
    scope = put_scope( kit, persona_id, 100 * MEBIBYTE, 0, peak=150 * MEBIBYTE )
    records, write = [], kit.host.write_persona_record
    kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
    log, append = kit.host.logs[ persona_id ], kit.host.logs[ persona_id ].append
    log.append = lambda kind, data, turn_id=None, durable=False: ( kind == "session.exited" and records.append( ( kind, data ) ), append( kind, data, turn_id, durable ) )[ 1 ]
    await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
    return persona_id, scope, records


def kills_told( records ): return [ data for kind, data in records if kind == "session.oom_killed" ]


async def end_engine( kit, persona_id, records ):
    """Ensures: the persona's engine is killed by SIGKILL from outside the kernel, as the cap kills it, and its end is recorded."""
    kit.host.sessions[ persona_id ].process.kill()
    await wait_until( lambda: any( kind == "session.exited" for kind, data in records ) )


def test_capacity_3_a_rise_the_watch_reads_is_told_once_and_neither_the_engines_end_nor_the_sampler_tells_it_again( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records = await build_kill_rig( kit, client )
            assert kit.kill_counter.opened == [ scope ]
            assert await kit.host.sample_memory() == [ persona_id ]                  # the last sample before the kill
            kit.cgroup_files[ f"{scope}/memory.events" ] = "oom 1\noom_kill 1\n"
            kit.kill_counter.signal_change()
            await wait_until( lambda: len( kills_told( records ) ) == 1 )
            assert kills_told( records ) == [ { "last_current_bytes": 100 * MEBIBYTE, "peak_bytes": 150 * MEBIBYTE, "cap_bytes": 400 * MEBIBYTE,
                                                "slice_bound": False, "killer": "cgroup" } ]
            await end_engine( kit, persona_id, records )
            await kit.host.sample_memory()
            assert len( kills_told( records ) ) == 1 and len( kit.cards ) == 1 and kit.registry.get_row( persona_id ).state != "closed"
            await kit.stop_all()
            await wait_until( lambda: kit.kill_counter.closed == [ scope ] )      # a stopped persona's watch ends and lets the file go
    run( go() )


def test_capacity_3_a_rise_first_read_at_the_engines_end_is_told( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records = await build_kill_rig( kit, client )
            kit.cgroup_files[ f"{scope}/memory.events" ] = "oom 1\noom_kill 1\n"   # no change signalled: the watch never reads it
            await end_engine( kit, persona_id, records )
            assert kills_told( records ) == [ { "last_current_bytes": None, "peak_bytes": None, "cap_bytes": 400 * MEBIBYTE,
                                                "slice_bound": False, "killer": "cgroup" } ]         # no sample came before the kill
            await kit.host.sample_memory()
            assert len( kills_told( records ) ) == 1 and len( kit.cards ) == 1
            await kit.stop_all()
    run( go() )


def test_capacity_3_a_scope_gone_before_any_reading_tells_no_kill_and_the_engines_end_is_an_exit_by_its_signal( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            scope = put_scope( kit, persona_id, 100 * MEBIBYTE, 0 )
            for name in ( "memory.current", "memory.stat", "memory.events" ): del kit.cgroup_files[ f"{scope}/{name}" ]
            records, write = [], kit.host.write_persona_record
            kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
            log, append = kit.host.logs[ persona_id ], kit.host.logs[ persona_id ].append
            log.append = lambda kind, data, turn_id=None, durable=False: ( records.append( ( kind, data ) ), append( kind, data, turn_id, durable ) )[ 1 ]
            await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
            assert kit.registry.get_row( persona_id ).cgroup_path == scope and kit.kill_counter.opened == []   # a file it cannot open: no watch, no fault
            await end_engine( kit, persona_id, records )
            assert await kit.host.sample_memory() == []
            assert kills_told( records ) == [] and kit.cards == []
            assert [ data for kind, data in records if kind == "session.exited" ] == [ { "code": None, "signal": 9, "expected": False } ]
            assert not any( kind == "session.oom_killed" for kind, data in kit.records )
            await kit.stop_all()
    run( go() )


def test_capacity_3_a_second_launch_of_the_same_persona_counts_its_kills_from_zero( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records = await build_kill_rig( kit, client )
            kit.cgroup_files[ f"{scope}/memory.events" ] = "oom_kill 1\n"
            kit.kill_counter.signal_change()
            await wait_until( lambda: len( kills_told( records ) ) == 1 )
            first = kit.host.sessions[ persona_id ].process
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "test" )               # a new engine in a new scope of the same name
            assert kit.host.sessions[ persona_id ].process is not first
            put_scope( kit, persona_id, 100 * MEBIBYTE, 0 )
            await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
            await wait_until( lambda: kit.kill_counter.opened == [ scope, scope ] )
            kit.cgroup_files[ f"{scope}/memory.events" ] = "oom_kill 1\n"                      # the new scope's first kill: 1, as the first scope's was
            kit.kill_counter.signal_change()
            await wait_until( lambda: len( kills_told( records ) ) == 2 )
            assert len( kit.cards ) == 2
            await kit.stop_all()
    run( go() )


MEMORY_STEPS = { "low": 100, "notice": 250, "respin": 330 }          # mebibytes against a cap of 400: ratios 0.25, 0.625, 0.825


async def build_memory_rig( kit, client, manifest_rules=None ):
    """Ensures: a spawned persona with a scope, a spy for the records and one for `begin_respin`; returns ( persona_id, scope, records, respins, set_current )."""
    persona_id = await kit.spawn( client )
    await kit.finish()
    scope = put_scope( kit, persona_id, MEMORY_STEPS[ "low" ] * MEBIBYTE, 0 )
    await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
    records, respins, write = [], [], kit.host.write_persona_record
    kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
    async def spy( row, trigger ): respins.append( ( row.persona_id, trigger ) )
    kit.host.begin_respin = spy
    if manifest_rules is not None: kit.host.manifests[ persona_id ] = types.SimpleNamespace( rules=manifest_rules )
    async def sample( step ):
        kit.cgroup_files[ f"{scope}/memory.current" ] = str( MEMORY_STEPS[ step ] * MEBIBYTE )
        await kit.host.sample_memory()
        await asyncio.gather( *list( kit.host.tasks ), return_exceptions=True )
    return persona_id, scope, records, respins, sample


def watched( records ): return [ data for kind, data in records if kind == "watch.memory" ]


def test_memory_notice_is_written_once_per_crossing_and_never_re_spins( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "notice" ); await sample( "notice" )
            assert watched( records ) == [ { "current_bytes": 250 * MEBIBYTE, "cap_bytes": 400 * MEBIBYTE, "ratio": 0.625, "line": "notice", "action": "none" } ]
            assert respins == []
            await kit.stop_all()
    run( go() )


def test_memory_respin_line_is_crossed_once_and_re_spins_the_persona_with_trigger_memory( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "respin" ); await sample( "respin" )
            first = { "current_bytes": 330 * MEBIBYTE, "cap_bytes": 400 * MEBIBYTE, "ratio": 0.825 }
            assert watched( records ) == [ first | { "line": "respin", "action": "respin" }, first | { "line": "notice", "action": "none" } ]   # each line once, whatever the order
            assert respins == [ ( persona_id, "memory" ) ]
            await kit.stop_all()
    run( go() )


def test_memory_lines_re_arm_below_the_notice_line_and_on_a_respawn( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "notice" ); await sample( "low" ); await sample( "notice" )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice" ]
            await sample( "respin" )                                                       # a jump past both lines writes the re-spin line alone
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice", "respin" ]
            await PersonaHost.begin_respin( kit.host, kit.registry.get_row( persona_id ), "test" )   # a respawn: a new engine process
            put_scope( kit, persona_id, MEMORY_STEPS[ "respin" ] * MEBIBYTE, 0 )
            await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
            await sample( "respin" )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice", "respin", "respin" ]     # one jump past both lines is the re-spin line alone
            await kit.stop_all()
    run( go() )


def test_a_delivery_to_the_same_engine_keeps_the_memory_lines_and_the_peak( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "notice" )                                                       # the peak is 250 MiB, read by the reader (no memory.peak)
            process = kit.host.sessions[ persona_id ].process
            reply   = await client.post( f"/personas/{persona_id}/messages", json={ "text": "hello", "channel": "operator" } )
            assert reply.status_code == 200
            await wait_until( lambda: kit.host.sessions[ persona_id ].turn_id == 1 and kit.host.sessions[ persona_id ].state.value == "idle" )
            assert kit.host.sessions[ persona_id ].process is process                     # the same engine: `record_process` ran after the delivery
            await sample( "low" )
            assert kit.registry.get_row( persona_id ).memory[ "peak_bytes" ] == 250 * MEBIBYTE   # the peak was kept
            await sample( "notice" ); await sample( "notice" )                             # below the notice line re-arms it once, as before
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice" ]
            kit.cgroup_files[ f"{scope}/memory.current" ] = str( MEMORY_STEPS[ "notice" ] * MEBIBYTE )
            await client.post( f"/personas/{persona_id}/messages", json={ "text": "again", "channel": "operator" } )
            await wait_until( lambda: kit.host.sessions[ persona_id ].turn_id == 2 and kit.host.sessions[ persona_id ].state.value == "idle" )
            await sample( "notice" )                                                       # still above the line after a delivery: no second crossing
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice" ]
            await kit.stop_all()
    run( go() )


def test_the_third_memory_respin_inside_the_window_is_advise_at_alert_level_and_does_not_re_spin( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            for _ in range( 3 ): await sample( "respin" ); await sample( "low" )
            actions = [ data[ "action" ] for data in watched( records ) if data[ "line" ] == "respin" ]
            assert actions == [ "respin", "respin", "advise" ] and len( respins ) == 2
            alerts = [ data for data in watched( records ) if data.get( "level" ) == "alert" ]
            assert len( alerts ) == 1 and alerts[ 0 ][ "action" ] == "advise"
            await kit.stop_all()
    run( go() )


def test_a_manifest_memory_action_of_advise_never_re_spins_and_is_not_an_alert( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client, manifest_rules={ "memory_action": "advise" } )
            for _ in range( 3 ): await sample( "respin" ); await sample( "low" )
            assert [ data[ "action" ] for data in watched( records ) if data[ "line" ] == "respin" ] == [ "advise" ] * 3
            assert respins == [] and not any( "level" in data for data in watched( records ) )
            await kit.stop_all()
    run( go() )


def test_a_vanished_scope_is_skipped_never_read_as_zero_and_an_uncapped_row_is_not_sampled( tmp_path ):
    async def go():
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            scope = put_scope( kit, persona_id, 100 * MEBIBYTE, 0 )
            await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
            assert await kit.host.sample_memory() == [ persona_id ]
            del kit.cgroup_files[ f"{scope}/memory.current" ]
            assert await kit.host.sample_memory() == [] and kit.registry.get_row( persona_id ).memory[ "current_bytes" ] == 100 * MEBIBYTE
            kit.registry.update_row( persona_id, { "cgroup_path": None } )
            assert await kit.host.sample_memory() == []
            await kit.stop_all()
    run( go() )


def test_the_sampler_task_runs_a_pass_at_once_and_ends_when_the_stop_is_set( tmp_path ):
    async def go():
        kit    = Kit( tmp_path )
        passes = []
        async def count_pass(): passes.append( 1 ); return []
        kit.host.sample_memory = count_pass
        stop = asyncio.Event()
        task = asyncio.create_task( kit.host.run_memory_sampler( stop ) )
        await asyncio.sleep( 0.05 )
        stop.set()
        await asyncio.wait_for( task, 2 )
        assert passes == [ 1 ]
    run( go() )


def test_a_spawn_without_a_template_is_refused_by_name( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            reply = await client.post( "/personas", json={ "role": "nobody" } )
            assert reply.status_code == 400 and reply.json()[ "error" ][ "code" ] == "malformed_request"
            reply = await client.post( "/personas", json={ "role": "chief_of_staff", "manifest": { "role": "chief_of_staff" } } )
            assert reply.status_code == 422 and "engine: required" in reply.json()[ "error" ][ "message" ]
        assert kit.registry.list_rows() == []
    run( go() )


def test_a_template_in_the_manifest_directory_is_found_by_role( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        ( tmp_path / "manifests" / "chief_of_staff.yaml" ).write_text( FIXTURE.read_text() )
        async with kit.client() as client:
            reply = await client.post( "/personas", json={ "role": "chief_of_staff", "overrides": { "model": "fable-5.1-high" } } )
            assert reply.status_code == 202 and reply.json()[ "rows" ][ 0 ][ "model" ] == "fable-5.1-high"
            await kit.finish()
            await kit.stop_all()
    run( go() )


def test_a_refused_working_tree_fails_that_child_and_starts_no_engine( tmp_path ):
    async def go():
        kit = Kit( tmp_path, tree_status="refused" )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "worktree_refused" and row.process_id is None
        assert persona_id not in kit.host.sessions
    run( go() )


def test_an_engine_that_refuses_the_launch_is_a_failed_spawn_and_the_manager_card_is_posted( tmp_path ):
    async def go():
        kit = Kit( tmp_path, engine_environment={ "SCRIPT_MODE": "refuse" } )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "engine_refused"
        assert kit.cards and kit.cards[ 0 ][ "priority" ] == "high"
    run( go() )


def test_a_message_reaches_the_engine_and_the_turn_ends_idle( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "hello", "channel": "operator" } )
            assert reply.status_code == 200 and reply.json()[ "disposition" ] == "running"
            session = kit.host.sessions[ persona_id ]
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
            await kit.stop_all()
    run( go() )


def test_a_persona_with_no_session_is_woken_from_its_rendered_manifest_and_its_stored_conversation( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            first = dataclasses.replace( kit.registry.get_row( persona_id ) )
            await kit.host.stop_session( first, "hibernation" )
            kit.manifests = kit.host.manifests.clear()                                    # nothing in memory: the file is read
            kit.registry.update_row( persona_id, { "process_id": None, "state": "idle" } )          # what a hibernation leaves
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "wake up", "channel": "operator" } )
            assert reply.status_code == 200
            session = kit.host.sessions[ persona_id ]
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
            assert session.conversation_id == first.conversation_id and kit.registry.get_row( persona_id ).process_id is not None
            await kit.stop_all()
    run( go() )


def test_a_message_to_a_closed_persona_is_refused( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            assert ( await client.delete( f"/personas/{persona_id}" ) ).status_code == 202
            await kit.finish()
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "hi", "channel": "operator" } )
            assert reply.status_code == 409 and reply.json()[ "error" ][ "code" ] == "persona_closed"
    run( go() )


def test_a_dismissal_stops_the_engine_and_closes_the_row_and_removes_the_three_descriptor_names( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            pid = kit.registry.get_row( persona_id ).process_id
            reply = await client.delete( f"/personas/{persona_id}" )
            assert reply.status_code == 202 and reply.json()[ "state" ] == "dismissing"
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.closed_reason == "dismissed" and row.process_id is None and row.dismiss[ "status" ] == "done" and row.closed_at is not None
        assert persona_id not in kit.host.sessions
        await wait_until( lambda: not Path( f"/proc/{pid}" ).exists() or "Z" in Path( f"/proc/{pid}/stat" ).read_text().split( ")" )[ -1 ][ :3 ] )
        assert len( [ text for text in kit.sent if text.startswith( "FDSTOREREMOVE=1" ) ] ) == 3
    run( go() )


def test_a_respin_starts_a_new_conversation_on_the_same_persona_and_tree( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            before = dataclasses.replace( kit.registry.get_row( persona_id ) )                # the registry hands out its own row, which changes in place
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            assert reply.status_code == 202
            await kit.finish()
        after = kit.registry.get_row( persona_id )
        assert after.state == "idle" and after.persona_id == before.persona_id and after.workspace == before.workspace
        assert after.process_id != before.process_id and after.conversation_id and after.conversation_id != before.conversation_id
        await kit.stop_all()
    run( go() )


def test_an_engine_that_outlived_the_kernel_is_adopted_and_answers_the_next_message( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        persona_id = "aaaa0001"
        directory  = tmp_path / "trees" / "main" / persona_id
        directory.mkdir( parents=True )
        row = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state="idle", conversation_id="c0ffee01" )
        kit.registry.rows[ persona_id ] = row
        from uhw_kernel.manifest import fill_template, parse_manifest
        manifest = fill_template( parse_manifest( FIXTURE.read_text() ), persona_id, "default", row.sender_id )
        write_rendered_manifest( kit.host.get_persona_directory( persona_id ), manifest )
        engine = subprocess.Popen( [ sys.executable, ENGINE, "--input-format", "stream-json", "--conversation", "c0ffee01" ], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, cwd=str( directory ), start_new_session=True )
        kit.registry.update_row( persona_id, { "process_id": engine.pid } )
        row = kit.registry.get_row( persona_id )
        ends = { "in": os.dup( engine.stdin.fileno() ), "out": os.dup( engine.stdout.fileno() ), "err": os.dup( engine.stderr.fileno() ) }
        names = { f"persona-{persona_id}-{end}": descriptor for end, descriptor in ends.items() }
        try:
            assert await kit.host.adopt( row, names ) is True
            session = kit.host.sessions[ persona_id ]
            assert session.state.value == "idle" and session.process.pid == engine.pid
            from uhw_kernel.events import InboundMessage
            await session.deliver( InboundMessage( persona_id, "n-1", "voice", "web", "hello again", False, time.time() ) )
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
        finally:
            engine.kill()
            engine.wait()
            await kit.host.stop_session( kit.registry.get_row( persona_id ), "test" )
            await asyncio.sleep( 0.1 )
    run( go() )


def test_an_adoption_that_cannot_find_its_manifest_leaves_the_row_to_resume( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        row = PersonaRow( "aaaa0002", "chief_of_staff", "agy", "m", "default", "agy.cli@default.deepily.ai", "/w", state="idle", process_id=1 )
        kit.registry.rows[ "aaaa0002" ] = row
        assert await kit.host.adopt( row, { "persona-aaaa0002-in": 0, "persona-aaaa0002-out": 0, "persona-aaaa0002-err": 0 } ) is False
        assert kit.registry.get_row( "aaaa0002" ).process_id is None and kit.registry.get_row( "aaaa0002" ).resume_reason == "kernel_restart"
        assert kit.records[ -1 ][ 0 ] == "session.resume_deferred" and kit.records[ -1 ][ 1 ][ "reason" ] == "adopt_failed"
    run( go() )


def test_each_batch_is_checked_against_its_own_engine_when_two_spawns_of_different_engines_run_at_once( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        memory = kit.host.state.admission_reader.configuration.memory
        memory[ "jetski" ] = types.SimpleNamespace( reserve_bytes=10 ** 13, cap_bytes=0, heap_mebibytes=None )          # a Jetski never fits the budget; an AGY always does
        agy    = yaml.safe_load( FIXTURE.read_text() )
        jetski = { **agy, "engine": "jetski", "model": "gemini-3.5-flash", "mode": "auto" }
        async with kit.client() as client:
            first, second = await asyncio.gather( client.post( "/personas", json={ "role": "chief_of_staff", "manifest": agy } ),
                                                  client.post( "/personas", json={ "role": "chief_of_staff", "manifest": jetski } ) )
            await kit.finish()
            await kit.stop_all()
        assert first.status_code == 202 and second.status_code == 409 and second.json()[ "error" ][ "code" ] == "admission_refused"
        assert [ row.engine for row in kit.registry.list_rows() ] == [ "agy" ]
    run( go() )


def test_the_capacity_context_names_the_engine_of_the_requests_it_is_given( tmp_path ):
    kit      = Kit( tmp_path )
    body     = types.SimpleNamespace( manifest=yaml.safe_load( FIXTURE.read_text() ), role="chief_of_staff", overrides={}, count=2, voice_persona=None )
    requests = kit.host.resolve_requests( body )
    assert len( requests ) == 2 and requests[ 0 ] is not requests[ 1 ]
    context = kit.host.build_capacity( kit.host.state.admission_reader.get_current(), requests )
    assert context.engine == "agy" and context.host.budget_bytes == 10 ** 12


def build_message( persona_id, text, number=1 ):
    from uhw_kernel.events import InboundMessage
    return InboundMessage( persona_id, f"n-{number}", "voice", "web", text, False, time.time() )


def test_a_plain_stop_keeps_every_persona_alive_for_the_next_start_and_a_message_then_wakes_it( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            conversation = kit.registry.get_row( persona_id ).conversation_id
            assert await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1 ) == "drained"
            stored = Registry( tmp_path / "kernel" / "registry.json" )
            stored.load()
            row = stored.get_row( persona_id )
            assert row.state == "idle" and row.process_id is None and row.stopped_at is not None and row.stopped_in_turn is False and row.conversation_id == conversation
            from uhw_kernel.kernel_service import apply_start_plan
            assert apply_start_plan( stored, kit.store )[ "resume_pending" ] == [ persona_id ]
            reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "back again", "channel": "operator" } )
            assert reply.status_code == 200
            session = kit.host.sessions[ persona_id ]
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
            assert session.conversation_id == conversation
            await kit.stop_all()
    run( go() )


def test_two_messages_at_once_to_a_persona_with_no_session_launch_one_engine( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1 )
            before = kit.launches
            row    = kit.registry.get_row( persona_id )
            await asyncio.gather( kit.host.deliver( row, build_message( persona_id, "one", 1 ) ), kit.host.deliver( row, build_message( persona_id, "two", 2 ) ) )
            assert kit.launches - before == 1
            await kit.stop_all()
    run( go() )


def test_a_fault_of_any_kind_in_a_spawn_fails_that_child_and_never_leaves_it_provisioning( tmp_path ):
    async def go():
        kit = Kit( tmp_path, zone=None )                                  # no `app timezone` in force: a KernelError from inside the task
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "engine_refused" and "KernelError" in row.spawn[ "detail" ]
        assert persona_id not in kit.host.sessions
    run( go() )


def test_a_fault_in_a_dismissal_or_a_respin_never_leaves_the_row_dismissing_or_respinning( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            original = kit.host.stop_session

            async def failing( row, by, drain_seconds=0 ): raise RuntimeError( "the stop failed" )
            kit.host.stop_session = failing
            assert ( await client.delete( f"/personas/{persona_id}" ) ).status_code == 202
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            assert row.state == "idle" and row.dismiss[ "status" ] == "failed" and "the stop failed" in row.dismiss[ "error" ]
            assert ( await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } ) ).status_code == 202
            await kit.finish()
            assert kit.registry.get_row( persona_id ).state == "idle"
            assert [ data[ "reason" ] for kind, data in kit.records if kind == "session.resume_deferred" ] == [ "respin_failed" ]
            kit.host.stop_session = original
            await kit.stop_all()
    run( go() )


def test_a_plain_stop_rewrites_only_a_busy_row_and_leaves_an_awaiting_human_row_as_it_was( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            kept = {}
            for state in ( "busy", "awaiting_human", "idle" ):
                persona_id = await kit.spawn( client )
                await kit.finish()
                kit.registry.update_row( persona_id, { "state": state } )
                await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1 )
                kept[ state ] = kit.registry.get_row( persona_id ).state
            assert kept == { "busy": "idle", "awaiting_human": "awaiting_human", "idle": "idle" }
            await kit.stop_all()
    run( go() )


def test_the_launch_files_are_written_before_the_engine_starts_on_a_spawn_and_on_a_wake( tmp_path ):
    async def go():
        kit    = Kit( tmp_path )
        target = tmp_path / "agent-files" / "chief_of_staff.md"
        original = kit.build_launch

        def with_files( manifest, row, context ):
            launched = original( manifest, row, context )
            launched.files[ str( target ) ] = f"agent definition for {row.persona_id}"
            return launched

        kit.host.build_persona_launch = with_files
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            assert target.read_text() == f"agent definition for {persona_id}"
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1 )
            target.unlink()
            await client.post( f"/personas/{persona_id}/messages", json={ "text": "wake", "channel": "operator" } )
            assert target.is_file()
            await kit.stop_all()
    run( go() )


def test_a_handed_over_manifest_whose_role_is_not_the_bodys_is_refused_before_anything_changes( tmp_path ):
    kit   = Kit( tmp_path )
    body  = types.SimpleNamespace( manifest=yaml.safe_load( FIXTURE.read_text() ), role="implementer", overrides={}, count=1, voice_persona=None )
    with pytest.raises( KernelError ) as caught: kit.host.resolve_requests( body )
    assert caught.value.code == "invalid_value"
    assert caught.value.detail == { "field": "role", "rule": "manifest_role", "value": "implementer", "manifest_role": "chief_of_staff" }
    assert kit.registry.list_rows() == [] and kit.host.pending == {}


def test_the_scope_flag_follows_the_persona_host_and_a_scoped_host_ignores_an_asserted_persona( tmp_path ):
    for use_scope in ( True, False ):
        ( tmp_path / str( use_scope ) ).mkdir()
        kit = Kit( tmp_path / str( use_scope ), use_scope=use_scope )
        assert kit.services.host_can_scope is use_scope
        assert kit.services.describe_status()[ "host" ][ "can_scope" ] is use_scope
    assert identify_caller( 7, None, asserted_persona_id="a1b2c3d4", host_can_scope=True, read=lambda _: "0::/user.slice\n" ).kind == "operator"


def test_a_spawned_rows_name_is_computed_from_its_voice_and_the_row_stores_none( tmp_path ):
    kit  = Kit( tmp_path )
    body = types.SimpleNamespace( manifest=yaml.safe_load( FIXTURE.read_text() ), role="chief_of_staff", overrides={}, count=1, voice_persona="maria" )
    requests = kit.host.resolve_requests( body )
    assert "name" not in requests[ 0 ]
    kit.host.state.pairs[ "cc session voice persona maria display name" ] = "María"
    assert kit.host.read_settings()[ "cc session voice persona maria display name" ] == "María"
