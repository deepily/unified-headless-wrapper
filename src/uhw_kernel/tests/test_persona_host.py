"""
Persona host tests covering spawn, send, wake, dismiss, re-spin and adopt on fakes.

Operations run through the control API where it reaches them. Every engine is the scripted one (`fakes/scripted_engine.py`). The working tree, the launch and the notification client are stand-ins. These tests use no network, no `agy` and no test VM.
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
from dataclasses import replace
from pathlib import Path

import httpx
import pytest
import yaml
from zoneinfo import ZoneInfo

from uhw_kernel.log.segment_reader import read_records_newest_first
from uhw_kernel.api import build_application
from uhw_kernel.config.configuration_reread import AdmissionSettings
from uhw_kernel.config.configuration_tables import EngineMemory
from uhw_kernel.control_api import KernelError, identify_caller
from uhw_kernel.events import InboundMessage
from uhw_kernel.frame_delivery import deliver_frame
from uhw_kernel.context_window_lookup import build_table
from uhw_kernel.kernel_service import ServiceContext, build_services
from uhw_kernel.launch import Launch
from uhw_kernel.project_file import ProjectFile
from uhw_kernel.lifecycle import CrashGuard, DescriptorStore
from uhw_kernel.manifest import write_rendered_manifest
from uhw_kernel.memory_kill_watch import read_oom_kill_count
from uhw_kernel.persona_host import KillCounterCalls, PersonaHost
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.session import PressureSettings, SessionSettings
from uhw_kernel.session_log import CATALOGUE, LogSettings
from uhw_kernel.tests.test_api import OPERATOR
from uhw_kernel.tests.test_session import ENGINE, wait_until
from uhw_kernel.tests.project_paths import get_tests_root

FIXTURE = get_tests_root() / "fixtures" / "chief-of-staff.yaml"
ZONE    = ZoneInfo( "America/New_York" )


class FakeReader:
    """
    Stub configuration reader that serves a fixed in-memory configuration for tests.

    Exposes a single configuration namespace with default admission settings and an "agy" memory entry.
    """
    def __init__( self, memory=None ):
        """
        Initialize the test configuration with default admission settings and memory.

        Ensures:
            - `self.configuration` holds default `AdmissionSettings`, `quota=None`, `overage="never"`, and `memory` mapped under `"agy"`.
            - When `memory` is `None`, the `"agy"` entry defaults to a namespace with `reserve_bytes=1`, `cap_bytes=0`, and `heap_mebibytes=None`.

        Raises:
            - nothing
        """
        memory = memory if memory is not None else types.SimpleNamespace( reserve_bytes=1, cap_bytes=0, heap_mebibytes=None )
        self.configuration = types.SimpleNamespace( settings=AdmissionSettings( 14, 30, 5, False, 0.1, 1 ), memory={ "agy": memory }, quota=None, overage="never", box_enabled=False )
        self.engines       = ( "agy", "jetski", "claude" )
    def get_current( self ):
        """
        Return the stored configuration object.

        Ensures:
            - returns self.configuration unchanged

        Raises:
            - nothing
        """
        return self.configuration


def build_session_settings():
    """
    Build default SessionSettings for persona host tests.

    Ensures:
        - Returns a SessionSettings instance with a respin pressure policy and advise held-turn action.
        - Uses build_table() for context windows and sets the class boundary to 500,000 tokens.

    Raises:
        - nothing
    """
    pressure = PressureSettings( context_windows=build_table(), class_boundary_tokens=500000, notice_ratio={ "1m": 0.40, "200k": 0.60 },
                                 respin_ratio={ "1m": 0.50, "200k": 0.75 }, compaction_drop_fraction=0.50, action="respin", respin_ratio_override=None,
                                 compaction_action="none" )
    return SessionSettings( held_turn_seconds=600, held_turn_action="advise", interrupt_exit_seconds=30, launch_opening_seconds=10,
                            stderr_lines_per_minute=600, pressure=pressure )


class FakeKillCounter:
    """
    Fake kill-watch file calls backed by the Kit's stand-in files.

    A descriptor is the scope's path, and the test signals changes via signal_change.
    """

    def __init__( self, files ):
        """
        Initialize counter tracking state and bind kill-counter callbacks.

        Ensures:
            - self.files holds the supplied files object.
            - self.changed is an unset threading.Event.
            - self.opened and self.closed are empty lists.
            - self.calls is a KillCounterCalls instance bound to the instance callbacks.

        Raises:
            - nothing
        """
        self.files   = files
        self.changed = threading.Event()
        self.opened  = []
        self.closed  = []
        self.calls   = KillCounterCalls( self.open_counter, self.wait_for_change, self.read_count, self.closed.append )

    def open_counter( self, scope_path ):
        """
        Record and return scope_path when its memory.events file exists.

        Ensures:
            - Returns None when "{scope_path}/memory.events" is absent from self.files.
            - Appends scope_path to self.opened and returns scope_path otherwise.

        Raises:
            - nothing
        """
        if f"{scope_path}/memory.events" not in self.files: return None
        self.opened.append( scope_path )
        return scope_path

    def wait_for_change( self, descriptor, timeout_milliseconds ):
        """
        Wait for the change event to be set within the given timeout.

        Ignores the descriptor argument.

        Requires:
            - `timeout_milliseconds` is a number.

        Ensures:
            - Returns True and clears the change event if it was set before the timeout.
            - Returns False if the timeout expires before the event is set.

        Raises:
            - nothing
        """
        if not self.changed.wait( timeout_milliseconds / 1000 ): return False
        self.changed.clear()
        return True

    def read_count( self, descriptor ):
        """
        Return the OOM kill count from the descriptor's memory.events file.

        Ensures:
            - Returns None when `<descriptor>/memory.events` is absent from `self.files`.
            - Returns the result of `read_oom_kill_count` on the file text when present.

        Raises:
            - nothing
        """
        text = self.files.get( f"{descriptor}/memory.events" )
        return None if text is None else read_oom_kill_count( text )

    def signal_change( self ):
        """
        Set the changed event.

        Ensures:
            - `self.changed` is set.

        Raises:
            - nothing
        """
        self.changed.set()


class Kit:
    """One host on a registry, with the stand-ins, and an HTTP client on its API."""

    def __init__( self, tmp_path, tree_status="created", engine_environment=None, zone=ZONE, use_scope=False, memory=None, timing=None, living_scopes=(), pairs=None, first_turn=False ):
        """
        Initialize a test harness with a PersonaHost, services, and application.

        Creates a manifests directory under tmp_path and wires in-memory recorders for cards, records, and sent messages. Uses fast default timing when timing is omitted.

        Requires:
            - tmp_path is an existing writable pathlib.Path directory.

        Ensures:
            - With `first_turn` False no first-turn block is queued, so a test of a later message sees that message's turn alone.
            - Creates the manifests subdirectory under tmp_path.
            - Initializes self.registry, self.store, self.host, self.services, and self.application.
            - Sets self.engine_environment to an empty dict when engine_environment is None.

        Raises:
            - OSError when creating the manifests directory fails.
        """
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
        self.living_scopes = set( living_scopes )      # the service manager's scopes, as the two commands of row 264 find them
        self.next_name_taken = False                   # true: the next `kill` finds a scope of whatever name it is given, once
        self.scope_calls   = []
        self.engine_environment = engine_environment or {}
        self.registry      = Registry( tmp_path / "kernel" / "registry.json" )
        self.store         = DescriptorStore( {}, sender=lambda text, descriptors: self.sent.append( text ) )
        context            = ServiceContext( self.registry, str( tmp_path / "kernel" / "kernel.sock" ), str( tmp_path / "kernel" / "log" ), self.store, {}, {}, "2026-12-01T12:00:00-05:00" )
        state              = types.SimpleNamespace(
            root=str( tmp_path / "main" ), values={ "kernel fleet worktree root": str( tmp_path / "trees" ), "kernel host class": "test", "kernel host memory sample seconds": 15, "kernel host memory log minutes": 10, "kernel interrupt hold seconds": 900, "kernel turn end hold max seconds": 14400,
                                                    "kernel idempotency minutes": 10, "kernel gate retry seconds": 30, "kernel gate unreachable decision": "deny", "kernel respin timeout seconds": 5,
                                                    "kernel inbox broadcast result priority": "low" }, pairs=dict( pairs or {} ), monitor=None, pending_cards=self.cards,
            connection=types.SimpleNamespace( url="http://localhost:8000" ), admission_reader=FakeReader( memory ), settings_sha256="0" * 64, account_privileged=False,
            runtime=types.SimpleNamespace( log_settings=LogSettings( 64, 1024 ), host_config=types.SimpleNamespace( total_bytes=1, budget_bytes=10 ** 12, notice_ratio=0.6, respin_ratio=0.8, respin_window_hours=6 ), stop_drain_seconds=1,
                                             stop_grace_seconds=1, crash_loop_count=3, crash_loop_minutes=10, build_crash_guard=lambda: CrashGuard( 3, 10 ), turn_end=None ) )
        ( tmp_path / "manifests" ).mkdir( exist_ok=True )          # a second Kit on the same folder is the kernel started again
        self.host          = PersonaHost( state, context, str( tmp_path / "home" ), lambda kind, data: self.write_record( kind, data ), lambda card, **context: self.cards.append( card ), zone=zone,
                                          create_tree=self.create_tree, build_persona_launch=self.build_launch, manifest_directory=str( tmp_path / "manifests" ),
                                          use_scope=use_scope, run_scope_command=self.run_scope_command, session_settings=build_session_settings(), kernel_version="0.0.1", read_version=self.read_version,
                                          read_cgroup_file=self.cgroup_files.get, kill_counter_calls=self.kill_counter.calls, watch_wait_milliseconds=20,
                                          read_launch_project=lambda workspace: ( ProjectFile( "[T]", "history.md", "TODO.md" ), "b" * 40 ),
                                          read_pinned_text=lambda commit, path: { "workflow/SKILLS.yaml": "{}", "global/CLAUDE.md": "GLOBAL\n" }[ path ],
                                          **( timing or dict( tick_seconds=0.05, stop_term_seconds=0.3, stop_kill_seconds=0.3 ) ) )
        fields             = { "version": "0.0.1", "invariants": [], "previous_run": None, "reattached": 0, "resume_pending": 0, "crash_looping": [], "schema_migrated_from": None,
                               "slice_bound": True, "oomd": { "active": False, "user_service_pressure": None } }
        self.services      = build_services( state, fields, context, lambda kind, data: self.write_record( kind, data ), self.host, state_name="ready" )
        self.application   = build_application( self.services )
        if not first_turn: self.host.queue_first_turn = lambda *facts: None

    async def read_version( self, engine ):
        """
        Record the requested engine and return a fixed fake version string.

        Ensures:
            - Appends `engine` to `self.versions_read`.
            - Returns `"1.5.22-fake"`.

        Raises:
            - nothing
        """
        self.versions_read.append( engine )
        return "1.5.22-fake"

    def write_record( self, kind, data ):
        """
        Append a `(kind, data)` record to `self.records` after validating `kind`.

        Requires:
            - `kind` is a member of `CATALOGUE`.

        Ensures:
            - `(kind, data)` is appended to `self.records`.

        Raises:
            - AssertionError when `kind` is not in `CATALOGUE`.
        """
        assert kind in CATALOGUE, kind
        self.records.append( ( kind, data ) )

    def create_tree( self, main, root, persona_id ):
        """
        Record a persona tree request and create its directory unless refused.

        Appends `persona_id` to `self.trees` before checking `self.tree_status`.
        When `self.tree_status` is `"refused"`, returns a refusal dict without creating a directory.
        Otherwise creates `<root>/main/<persona_id>` and returns a created dict with a stub `base_commit`.

        Ensures:
            - `self.trees` records `persona_id` on every call.
            - Returns a dict with `"status"` set to `"refused"` or `"created"`.

        Raises:
            - nothing
        """
        path = Path( root ) / "main" / persona_id
        self.trees.append( persona_id )
        if self.tree_status == "refused": return { "path": None, "status": "refused", "reason": "path exists and is no tree", "setup": [] }
        path.mkdir( parents=True, exist_ok=True )
        return { "path": str( path ), "status": "created", "base_commit": "a" * 40, "setup": [] }

    def run_scope_command( self, argv, seconds ):
        """
        Answer one service manager command as systemd 249 was measured to.

        No real `systemctl` runs.

        Ensures:
            - the call is recorded with whether the persona's session had a process yet
            - `kill` of a living scope, or of any name once while `next_name_taken`, returns 0 and ends it; else 1
            - `stop` returns 5, "not loaded"
        """
        session = self.host.sessions.get( argv[ -1 ].removeprefix( "lupin-persona-" ).removesuffix( ".scope" ) )
        self.scope_calls.append( ( tuple( argv ), session is not None and session.process is not None ) )
        if argv[ 2 ] != "kill": return 5
        if self.next_name_taken:
            self.next_name_taken = False
            return 0
        if argv[ -1 ] not in self.living_scopes: return 1
        self.living_scopes.discard( argv[ -1 ] )
        return 0

    def build_launch( self, manifest, row, context ):
        """
        Build a Launch for the test engine and increment the launch counter.

        Requires:
            - row exposes a conversation_id attribute.

        Ensures:
            - self.launches is incremented by one.
            - Returns a Launch using the engine command line and a copy of self.engine_environment.
            - Appends --conversation and row.conversation_id when row.conversation_id is truthy.

        Raises:
            - nothing
        """
        self.launches += 1
        line = [ sys.executable, ENGINE, "--input-format", "stream-json" ] + ( [ "--conversation", row.conversation_id ] if row.conversation_id else [] )
        return Launch( line, line, dict( self.engine_environment ) )

    def client( self ):
        """
        Build an async HTTP client bound to the ASGI test application.

        Ensures:
            - Returns an httpx.AsyncClient targeting http://kernel with operator headers.
            - Application exceptions produce HTTP error responses.

        Raises:
            - nothing
        """
        return httpx.AsyncClient( transport=httpx.ASGITransport( app=self.application, raise_app_exceptions=False ), base_url="http://kernel", headers=OPERATOR )

    async def spawn( self, client, **extra ):
        """
        Post a chief_of_staff persona request and return its persona ID.

        Sends the fixture manifest to /personas with any extra fields merged into the JSON body.

        Requires:
            - client is an async HTTP client targeting the persona host.

        Ensures:
            - Returns the persona_id from the first row of the response.

        Raises:
            - AssertionError when the response status code is not 202.
        """
        reply = await client.post( "/personas", json={ "role": "chief_of_staff", "manifest": yaml.safe_load( FIXTURE.read_text() ), **extra } )
        assert reply.status_code == 202, reply.text
        return reply.json()[ "rows" ][ 0 ][ "persona_id" ]

    async def finish( self ):
        """
        Await all pending service tasks to completion.

        Ensures:
            - All tasks in `self.services.tasks` have completed, with exceptions suppressed.

        Raises:
            - nothing
        """
        if self.services.tasks: await asyncio.gather( *self.services.tasks, return_exceptions=True )
        for _ in range( 500 ):                                                        # a first turn's result comes after its spawn's task
            if not any( is_in_first_turn( session ) for session in self.host.sessions.values() ): return
            await asyncio.sleep( 0.01 )

    async def stop_all( self ):
        """
        Stop every active session on the host.

        Requires:
            - Each persona ID in `self.host.sessions` exists in `self.registry`.

        Ensures:
            - Calls `self.host.stop_session` with reason `"test"` for each session present when called.

        Raises:
            - nothing
        """
        for persona_id in list( self.host.sessions ): await self.host.stop_session( self.registry.get_row( persona_id ), "test" )


def is_in_first_turn( session ):
    """Ensures: whether the session is busy with the kernel's first turn alone."""
    return session.state.value == "busy" and bool( session.in_flight ) and all( message.kind == "kernel" and " first turn]\n" in message.text for message in session.in_flight )


def run( coroutine ):
    """
    Execute a coroutine in a new event loop and return its result.

    Requires:
        - coroutine is a coroutine object.

    Ensures:
        - returns the value produced by the coroutine.

    Raises:
        - RuntimeError when called from a running event loop.
        - any exception raised by the coroutine.
    """
    return asyncio.run( coroutine )


def test_spawning_the_chief_of_staff_leaves_an_idle_row_with_an_eight_hex_id_once_the_opening_frame_has_arrived( tmp_path ):
    """
    Verify spawning the chief of staff creates an idle registry row and live session.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The spawned persona ID is an eight-character lowercase hexadecimal string.
        - The registry row is idle with a spawned status, process ID, conversation ID, workspace path, and chief_of_staff role.
        - The persona directory contains manifest.yaml and a created worktree record is logged.
        - The active host session matches the registry process ID before all sessions stop.

    Raises:
        - AssertionError when any spawn, registry, manifest, worktree, or session check fails.
    """
    async def go():
        """
        Verify persona spawn creates a worktree, manifest, session, and registry row.

        Requires:
            - tmp_path is an existing writable directory in the enclosing scope.

        Ensures:
            - The spawned persona ID is an eight-character lowercase hex string.
            - The registry row records idle state, process ID, conversation ID, workspace, and role.
            - The persona directory contains manifest.yaml and a created worktree record exists.
            - All host sessions are stopped before returning.

        Raises:
            - AssertionError when any spawn state, manifest, record, or session check fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            assert re.fullmatch( r"[0-9a-f]{8}", persona_id )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            assert row.state == "idle" and row.spawn == { "status": "spawned" } and row.process_id is not None and row.conversation_id
            assert row.workspace == str( tmp_path / "trees" / "main" / persona_id ) and row.role == "chief_of_staff"
            assert ( Path( kit.host.get_persona_directory( persona_id ) ) / "manifest.yaml" ).is_file()
            assert [ data[ "status" ] for data in read_persona_records( kit, persona_id, "provision.worktree" ) ] == [ "created" ] and persona_id in kit.host.sessions and kit.host.sessions[ persona_id ].process.pid == row.process_id
            await kit.stop_all()
    run( go() )


def test_adapter_rule_2_each_spawn_reads_the_engines_version_into_the_row_and_the_session_log( tmp_path ):
    """
    Verify that spawning a persona records the engine version in the registry and session.

    Requires:
        - `tmp_path` is a writable temporary directory for the test kit.

    Ensures:
        - The registry row and session identity store the engine version `"1.5.22-fake"`.
        - The kit records `"agy"` twice in `versions_read` and stops all sessions.

    Raises:
        - AssertionError when the recorded engine version or version read list does not match.
    """
    async def go():
        """
        Verify that spawning a persona records the fake engine version.

        Ensures:
            - The registry row and host session identity record engine version "1.5.22-fake".
            - Only the "agy" engine version is read, twice (the session built, its launch), and all host sessions are stopped.

        Raises:
            - AssertionError when the registry row, session identity, or read versions do not match.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row     = kit.registry.get_row( persona_id )
            assert row.engine_version == "1.5.22-fake" and kit.versions_read == [ "agy", "agy" ]      # one for the session built, one for its launch
            assert kit.host.sessions[ persona_id ].identity.engine_version == "1.5.22-fake"
            await kit.stop_all()
    run( go() )


def test_the_engine_version_is_read_from_the_binary_and_a_missing_or_failing_binary_reads_none( tmp_path ):
    """
    Verify read_engine_version returns the first stdout line or None on failure.

    Requires:
        - tmp_path is a writable directory where executable shell scripts can run.

    Ensures:
        - A working binary returns its first output line.
        - A failing, missing, or timed-out binary returns None.

    Raises:
        - AssertionError when any version check fails.
    """
    from uhw_kernel.persona_host import read_engine_version
    good = tmp_path / "good-engine"
    good.write_text( "#!/bin/sh\necho '1.5.22'\necho 'more'\n" )
    bad  = tmp_path / "bad-engine"
    bad.write_text( "#!/bin/sh\necho 'oops'\nexit 3\n" )
    slow = tmp_path / "slow-engine"
    slow.write_text( "#!/bin/sh\nsleep 5\n" )
    for path in ( good, bad, slow ): path.chmod( 0o755 )
    async def go():
        """
        Verify `read_engine_version` across valid, invalid, missing, and slow targets.

        Requires:
            - Enclosing scope provides `good`, `bad`, `slow`, and `tmp_path`.

        Ensures:
            - `good` yields `"1.5.22"` and `bad`, absent, and slow targets yield `None`.

        Raises:
            - AssertionError when any `read_engine_version` result differs from the expected value.
        """
        assert await read_engine_version( str( good ) ) == "1.5.22"
        assert await read_engine_version( str( bad ) ) is None
        assert await read_engine_version( str( tmp_path / "absent" ) ) is None
        assert await read_engine_version( str( slow ), seconds=0.2 ) is None
    run( go() )


MEBIBYTE   = 1024 ** 2
GIBIBYTE   = 1024 ** 3
SCOPE_ROOT = "/user.slice/user-1000.slice/user@1000.service/lupin.slice/lupin-personas.slice"


def test_the_scope_path_is_read_from_the_engines_cgroup_line_and_only_a_persona_scope_counts():
    """
    Verify find_scope_path returns only the matching persona scope path from cgroup data.

    Uses an in-memory proc file map to check a matching persona scope, a non-persona cgroup, another persona's scope, and a missing process.

    Ensures:
        - Matching persona cgroup lines resolve to the full `/sys/fs/cgroup` scope path.
        - Non-persona cgroups, other personas' scopes, and missing processes return None.

    Raises:
        - AssertionError when any scope path assertion fails.
    """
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
    """
    Verify memory sampling records scope usage and reports each OOM kill once.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Sampling updates the registry row with current, peak, cap, ratio, and status values.
        - A new `oom_kill` count emits one `session.oom_killed` record and one card.
        - Repeating the same `oom_kill` count does not emit a duplicate kill record.
        - Only one `memory.sample` record is written during the sampling window.

    Raises:
        - AssertionError when any sampled memory value, record, or card check fails.
    """
    async def go():
        """
        Verify cgroup memory sampling and OOM-kill recording for a scoped persona.

        Spawns a persona with a 400 MiB memory cap and a simulated cgroup scope. Checks registry memory metrics, single OOM-kill emission on repeated samples, and sample throttling.

        Ensures:
            - All kit sessions are stopped via `kit.stop_all()` after assertions pass.

        Raises:
            - AssertionError when any memory metric, OOM-kill record, or session state check fails.
        """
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
    """
    Spawn a persona with a memory scope, an active watch, and a record spy.

    Ensures:
        - The persona is spawned and its row has gained its scope with the watch begun.
        - Persona record writes and `session.exited` log entries are captured in `records`.
        - Returns `( persona_id, scope, records )`.

    Raises:
        - nothing
    """
    persona_id = await kit.spawn( client )
    await kit.finish()
    scope = put_scope( kit, persona_id, 100 * MEBIBYTE, 0, peak=150 * MEBIBYTE )
    records, write = [], kit.host.write_persona_record
    kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
    log, append = kit.host.logs[ persona_id ], kit.host.logs[ persona_id ].append
    log.append = lambda kind, data, turn_id=None, durable=False: ( kind == "session.exited" and records.append( ( kind, data ) ), append( kind, data, turn_id, durable ) )[ 1 ]
    await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
    return persona_id, scope, records


def kills_told( records ):
    """
    Extract payloads for session.oom_killed events from a sequence of records.

    Requires:
        - records is an iterable of two-element (kind, data) pairs.

    Ensures:
        - returns a list of data values whose kind equals "session.oom_killed" in input order.

    Raises:
        - nothing
    """
    return [ data for kind, data in records if kind == "session.oom_killed" ]


async def end_engine( kit, persona_id, records ):
    """
    Kill a persona's engine process with SIGKILL and wait for its exit record.

    Requires:
        - `persona_id` is an active session in `kit.host.sessions`.

    Ensures:
        - The persona's engine process is killed with SIGKILL from outside the kernel, as the cap kills it.
        - A `session.exited` event is present in `records`.

    Raises:
        - nothing
    """
    kit.host.sessions[ persona_id ].process.kill()
    await wait_until( lambda: any( kind == "session.exited" for kind, data in records ) )


def test_capacity_3_a_rise_the_watch_reads_is_told_once_and_neither_the_engines_end_nor_the_sampler_tells_it_again( tmp_path ):
    """
    Verify a cgroup kill event is reported once and the watch closes on stop.

    Triggers an oom_kill rise on the scope watch after a memory sample. Checks that ending the engine and sampling again do not emit duplicate kill records.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The kill record reports cgroup as the killer with the last sampled memory values.
        - Neither ending the engine nor sampling memory emits a second kill record or card.
        - Stopping all personas closes the watch on the persona scope.

    Raises:
        - AssertionError when any kill count, payload, persona state, or watch closure check fails.
    """
    async def go():
        """
        Verify cgroup OOM-kill reporting and watch cleanup for a scoped persona.

        Simulates a cgroup OOM kill after sampling memory and checks the reported kill record. Ends the engine, confirms no duplicate kill is reported, and verifies the watch closes on stop.

        Ensures:
            - The cgroup watch opens, reports one kill with sampled memory values, and closes when personas stop.

        Raises:
            - AssertionError when any kill-reporting, state, or watch-cleanup check fails.
        """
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
    """
    Verify an unwatched cgroup kill rise is reported once when the engine ends.

    Writes an oom_kill rise without notifying the watch, then ends the engine. A subsequent memory sample must not emit a duplicate kill record or card.

    Ensures:
        - One cgroup kill record is emitted with null sample bytes and the configured cap.
        - A later memory sample leaves the kill record count and card count at one.

    Raises:
        - AssertionError when the kill record payload or counts do not match.
    """
    async def go():
        """
        Verify cgroup kill reporting when an OOM kill happens without a prior memory sample.

        Writes OOM kill events without signalling the watch, then ends the engine. A subsequent memory sample must emit no duplicate kill or card.

        Ensures:
            - The recorded kill has killer set to cgroup, cap_bytes set to 400 MiB, and missing sample fields set to None.
            - Sampling memory after engine exit keeps the kill count and card count at one.
            - All kit services are stopped before returning.

        Raises:
            - AssertionError when the recorded kill fields, kill count, or card count do not match expectations.
        """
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
    """
    Verify a missing cgroup scope reports a signal exit with no OOM kill.

    Removes the scope memory files before recording the process, then stops the engine.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The registry records the scope path without opening a kill watch.
        - Memory sampling returns an empty list and no cards or kill notices appear.
        - The engine end emits a signal 9 exit record and no OOM kill record.

    Raises:
        - AssertionError when any observed record or state differs from expected.
    """
    async def go():
        """
        Verify missing cgroup memory files skip watches and OOM reporting without faulting.

        Deletes memory.current, memory.stat, and memory.events for a persona scope before recording the process and ending the engine.

        Ensures:
            - The registry stores the scope path and opens no kill-counter watch.
            - Memory sampling returns an empty list and emits no cards or kill notices.
            - The session exits with signal 9 and no OOM-killed record.

        Raises:
            - AssertionError when any host, registry, or record assertion fails.
        """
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
    """
    Verify a respun persona's OOM kill counter resets for its new scope.

    Triggers one OOM kill, respins the persona into a new scope of the same name, and triggers another OOM kill with count 1.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The kill counter reopens the scope after respin and reports the second kill.
        - Two kill records and two cards are recorded.

    Raises:
        - AssertionError when the respun process matches the first or card count differs from two.
    """
    async def go():
        """
        Verify that an OOM kill in a respun scope with the same name is counted again.

        Triggers an OOM kill, respins the persona into a new scope of the same name,
        and triggers another kill of count 1.

        Ensures:
            - The kill counter reopens the scope after respin.
            - Both OOM kills are recorded and produce two cards.
            - All kit resources are stopped before returning.

        Raises:
            - AssertionError when the respun process matches the original or card count is not two.
        """
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records = await build_kill_rig( kit, client )
            kit.cgroup_files[ f"{scope}/memory.events" ] = "oom_kill 1\n"
            kit.kill_counter.signal_change()
            await wait_until( lambda: len( kills_told( records ) ) == 1 )
            first = kit.host.sessions[ persona_id ].process
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "test", now=True )     # a new engine in a new scope of the same name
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


async def build_memory_rig( kit, client, manifest_memory=None ):
    """
    Spawn a persona with a cgroup scope and memory-sampling spies.

    Ensures:
        - The persona has a cgroup scope and recorded process.
        - Spies capture persona records and `begin_respin` calls.
        - Returns `(persona_id, scope, records, respins, sample)`.

    Raises:
        - nothing
    """
    persona_id = await kit.spawn( client )
    await kit.finish()
    scope = put_scope( kit, persona_id, MEMORY_STEPS[ "low" ] * MEBIBYTE, 0 )
    await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
    records, respins, write = [], [], kit.host.write_persona_record
    kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
    async def spy( row, trigger ):
        """
        Record a persona respin event in the enclosing `respins` list.

        Requires:
            - `row` has a `persona_id` attribute.

        Ensures:
            - Appends `(row.persona_id, trigger)` to `respins`.

        Raises:
            - nothing
        """
        respins.append( ( row.persona_id, trigger ) )
    kit.host.begin_respin = spy
    if manifest_memory is not None: kit.host.manifests[ persona_id ] = types.SimpleNamespace( memory=manifest_memory )
    async def sample( step ):
        """
        Write the cgroup memory reading, sample host memory, and await host tasks.

        Requires:
            - `step` is a valid index into the configured memory steps.

        Ensures:
            - The cgroup memory file holds the byte count for `step`.
            - Host memory sampling and all pending host tasks have completed.

        Raises:
            - nothing
        """
        kit.cgroup_files[ f"{scope}/memory.current" ] = str( MEMORY_STEPS[ step ] * MEBIBYTE )
        await kit.host.sample_memory()
        await asyncio.gather( *list( kit.host.tasks ), return_exceptions=True )
    return persona_id, scope, records, respins, sample


def watched( records ):
    """
    Extract data payloads from watch.memory event records.

    Requires:
        - records is an iterable of (kind, data) pairs.

    Ensures:
        - returns a list of data elements whose kind equals "watch.memory", preserving order.

    Raises:
        - nothing
    """
    return [ data for kind, data in records if kind == "watch.memory" ]


def test_memory_notice_is_written_once_per_crossing_and_never_re_spins( tmp_path ):
    """
    Verify that repeated notice samples emit one record with no respin.

    Runs a scoped persona host with a 400 MiB memory cap and samples the notice threshold twice.

    Requires:
        - tmp_path is a writable directory for the test kit.

    Ensures:
        - One notice record is written with action set to none.
        - No persona respin is triggered.
        - All kit services are stopped before returning.

    Raises:
        - AssertionError when the recorded notices or respin list do not match expectations.
    """
    async def go():
        """
        Verify repeated notice samples emit one notice record without respinning.

        Ensures:
            - watched(records) contains one notice entry with action "none" and ratio 0.625.
            - respins remains empty and kit.stop_all() completes.

        Raises:
            - AssertionError when the recorded notice entries or respin list do not match.
        """
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "notice" ); await sample( "notice" )
            assert watched( records ) == [ { "current_bytes": 250 * MEBIBYTE, "cap_bytes": 400 * MEBIBYTE, "ratio": 0.625, "line": "notice", "action": "none" } ]
            assert respins == []
            await kit.stop_all()
    run( go() )


def test_memory_respin_line_is_crossed_once_and_re_spins_nobody_until_the_handshake_is_built( tmp_path ):
    """
    Verify that respin samples emit each line once, notice first, and re-spin nobody.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The first of two respin-level samples records the notice and then the respin line at 330 MiB of 400 MiB.
        - The respin line is recorded with action `advise` at level `alert`, and the persona is never re-spun.

    Raises:
        - AssertionError when recorded lines or respin calls do not match expected values.
    """
    async def go():
        """
        Verify that repeated respin samples emit each memory line and respin once.

        Requires:
            - `tmp_path` is bound in the enclosing test scope.

        Ensures:
            - `watched(records)` records the respin and notice lines once each at 330 MiB.
            - `respins` stays empty and no `respin.requested` record is written.
            - All kit services are stopped before returning.

        Raises:
            - AssertionError when recorded memory lines or respins do not match expectations.
        """
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "respin" )
            first = { "current_bytes": 330 * MEBIBYTE, "cap_bytes": 400 * MEBIBYTE, "ratio": 0.825 }
            assert watched( records ) == [ first | { "line": "notice", "action": "none" }, first | { "line": "respin", "action": "advise", "level": "alert" } ]
            await sample( "respin" )
            assert len( watched( records ) ) == 2                                          # each line once
            assert respins == []
            await kit.stop_all()
    run( go() )


def test_memory_lines_re_arm_below_the_notice_line_and_on_a_respawn( tmp_path ):
    """
    Verify memory lines re-arm below the notice threshold and after a respawn.

    Also checks that jumping past both thresholds records both lines, the notice first.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Dropping below the notice threshold re-arms the notice line.
        - Respawning the engine process re-arms the memory lines.
        - Jumping past both thresholds emits the notice line and then the re-spin line.

    Raises:
        - AssertionError when recorded memory lines do not match expected values.
    """
    async def go():
        """
        Verify memory threshold records across notice, respin, and respawn transitions.

        Samples notice, low, notice, and respin levels on a scoped persona host, then respawns the process and repeats the respin sample.

        Ensures:
            - Each crossing writes its own watched record, a jump past both writing two.
            - A respawned process records both lines again when sampled above the re-spin line.
            - The test kit stops all services before returning.

        Raises:
            - AssertionError when the recorded watched lines do not match the expected sequence.
        """
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            await sample( "notice" ); await sample( "low" ); await sample( "notice" )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice" ]
            await sample( "respin" )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice", "respin" ]
            await PersonaHost.begin_respin( kit.host, kit.registry.get_row( persona_id ), "test" )   # a respawn: a new engine process
            put_scope( kit, persona_id, MEMORY_STEPS[ "respin" ] * MEBIBYTE, 0 )
            await kit.host.record_process( persona_id, kit.host.sessions[ persona_id ] )
            await sample( "respin" )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "notice", "respin", "notice", "respin" ]     # a jump past both writes both
            await kit.stop_all()
    run( go() )


def test_a_delivery_to_the_same_engine_keeps_the_memory_lines_and_the_peak( tmp_path ):
    """
    Verify message delivery to the same engine preserves memory peak and crossing state.

    Ensures:
        - `peak_bytes` stays at 250 MiB after a message delivery on the same process.
        - Dropping to `"low"` re-arms the `"notice"` crossing once.
        - A second delivery while above the `"notice"` line emits no extra crossing.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify memory peak and notice crossing state survive message deliveries.

        Runs a scoped memory rig across two operator turns on the same engine process.
        Checks that peak memory stays at 250 MiB and that notice crossings only re-arm after dropping below the threshold.

        Ensures:
            - The recorded peak memory remains at 250 MiB after a delivery and a low sample.
            - The notice line re-arms after dropping low and does not fire again while staying above the threshold.
            - All kit services are stopped before returning.

        Raises:
            - AssertionError when any response status, process identity, peak value, or notice count mismatches.
        """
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


def test_every_memory_respin_crossing_is_advise_at_alert_level_and_none_re_spins( tmp_path ):
    """
    Verify each respin-line crossing under `respin` advises at alert and re-spins nobody.

    Requires:
        - tmp_path is a writable temporary directory for the test kit.

    Ensures:
        - Three respin crossings record action `advise` each, at level `alert`, and no re-spin occurs.
        - All kit resources are stopped.

    Raises:
        - AssertionError when an action is not advise, an alert is missing, or a re-spin occurs.
    """
    async def go():
        """
        Verify three respin crossings under the `respin` setting all advise at alert level.

        Drives three alternating respin and low memory samples against a scoped memory rig, then stops the kit.

        Ensures:
            - Every respin-line record carries the advise action and the alert level.
            - No re-spin is requested.
            - All kit services are stopped before returning.

        Raises:
            - AssertionError when the recorded actions, respin count, or alerts do not match.
        """
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            for _ in range( 3 ): await sample( "respin" ); await sample( "low" )
            crossings = [ data for data in watched( records ) if data[ "line" ] == "respin" ]
            assert [ data[ "action" ] for data in crossings ] == [ "advise" ] * 3 and [ data.get( "level" ) for data in crossings ] == [ "alert" ] * 3
            assert respins == []
            await kit.stop_all()
    run( go() )


def test_a_manifest_memory_action_of_advise_never_re_spins_and_is_still_an_alert( tmp_path ):
    """
    Verify that the advise memory action skips respins and keeps the alert level.

    Ensures:
        - Each respin sample records an action of advise.
        - No respin is triggered across three respin and low sample cycles.
        - Each re-spin line's record is an `alert`, and the notice's carries no level.

    Raises:
        - AssertionError when a respin occurs, an action differs from advise, or a level differs.
    """
    async def go():
        """
        Verify that the advise memory action records advice without triggering respins.

        Ensures:
            - Each respin sample emits an advise action in watched records.
            - No respins occur, and the level is on the re-spin line's record alone.
            - All kit components are stopped after the assertions pass.

        Raises:
            - AssertionError when recorded actions, respins, or level fields do not match expectations.
        """
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client, manifest_memory={ "action": "advise" } )
            for _ in range( 3 ): await sample( "respin" ); await sample( "low" )
            assert [ data[ "action" ] for data in watched( records ) if data[ "line" ] == "respin" ] == [ "advise" ] * 3
            assert respins == [] and { ( data[ "line" ], data.get( "level" ) ) for data in watched( records ) } == { ( "notice", None ), ( "respin", "alert" ) }
            await kit.stop_all()
    run( go() )


def test_a_vanished_scope_is_skipped_never_read_as_zero_and_an_uncapped_row_is_not_sampled( tmp_path ):
    """
    Verify that memory sampling skips vanished cgroup scopes and uncapped rows.

    Ensures:
        - Deleting `memory.current` causes `sample_memory()` to skip the persona and retain its previous `current_bytes`.
        - Clearing `cgroup_path` on a registry row causes `sample_memory()` to skip the persona.

    Raises:
        - AssertionError when `sample_memory()` returns a skipped persona or overwrites `current_bytes`.
    """
    async def go():
        """
        Verify `sample_memory` skips personas with missing cgroup files or paths.

        Ensures:
            - Sampling returns the persona while its cgroup memory file exists.
            - Sampling skips the persona and preserves `current_bytes` after `memory.current` is removed.
            - Sampling skips the persona when `cgroup_path` is `None`.
            - All spawned personas are stopped before returning.

        Raises:
            - AssertionError when `sample_memory` or the registry memory value differs from expected.
        """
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
    """
    Verify that the memory sampler runs one pass immediately and exits when stopped.

    Replaces `sample_memory` with a counting stub and starts `run_memory_sampler` as a background task. Sets the stop event after 0.05 seconds and waits up to 2 seconds for exit.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The sampler invokes `sample_memory` exactly once before exiting.
        - The sampler task finishes within two seconds after the stop event is set.

    Raises:
        - AssertionError when the recorded pass count is not one.
        - TimeoutError when the sampler task does not finish within two seconds.
    """
    async def go():
        """
        Verify that the memory sampler runs one pass before stopping on the stop event.

        Ensures:
            - `kit.host.sample_memory` is invoked exactly once before `run_memory_sampler` exits.

        Raises:
            - AssertionError when the sampler pass count is not equal to one.
            - asyncio.TimeoutError when the sampler task does not finish within two seconds.
        """
        kit    = Kit( tmp_path )
        passes = []
        async def count_pass():
            """
            Record a pass by appending 1 to passes and return an empty list.

            Ensures:
                - Appends 1 to passes.
                - Returns an empty list.

            Raises:
                - nothing
            """
            passes.append( 1 ); return []
        kit.host.sample_memory = count_pass
        stop = asyncio.Event()
        task = asyncio.create_task( kit.host.run_memory_sampler( stop ) )
        await asyncio.sleep( 0.05 )
        stop.set()
        await asyncio.wait_for( task, 2 )
        assert passes == [ 1 ]
    run( go() )


def test_a_spawn_without_a_template_is_refused_by_name( tmp_path ):
    """
    Verify that spawning a persona without a valid manifest is rejected.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Posting a role without a manifest returns HTTP 400 with error code `malformed_request`.
        - Posting a manifest missing an engine returns HTTP 422 with `engine: required` in the error message.
        - No rows are added to the persona registry.

    Raises:
        - nothing
    """
    async def go():
        """
        Verify that invalid persona creation requests fail without persisting rows.

        Ensures:
            - Posting an unknown role returns HTTP 400 with error code malformed_request.
            - Posting a manifest without an engine returns HTTP 422 with an engine error.
            - The persona registry remains empty after both failed requests.

        Raises:
            - AssertionError when any response status, error payload, or registry check fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            reply = await client.post( "/personas", json={ "role": "nobody" } )
            assert reply.status_code == 400 and reply.json()[ "error" ][ "code" ] == "malformed_request"
            reply = await client.post( "/personas", json={ "role": "chief_of_staff", "manifest": { "role": "chief_of_staff" } } )
            assert reply.status_code == 422 and "engine: required" in reply.json()[ "error" ][ "message" ]
        assert kit.registry.list_rows() == []
    run( go() )


@pytest.mark.parametrize( "role, file_name", [ ( "chief_of_staff", "chief-of-staff.yaml" ), ( "implementer", "implementer.yaml" ) ] )
def test_a_template_in_the_manifest_directory_is_found_by_role( tmp_path, role, file_name ):
    """
    Verify that a role's template file writes each underscore of the role as a hyphen.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Posting a role with a model override returns HTTP 202, the row has that role, and the override is applied.
        - All kit tasks are finished and stopped before returning.

    Raises:
        - AssertionError when the response status is not 202, or the role or the model is wrong.
    """
    async def go():
        """
        Post one persona by its role, with a model override.

        Ensures:
            - POST /personas returns HTTP 202 with the role and the overridden model in the first row.
            - The test kit finishes and stops all resources before returning.

        Raises:
            - AssertionError when the response status, the role or the model does not match.
        """
        kit = Kit( tmp_path )
        ( tmp_path / "manifests" / file_name ).write_text( FIXTURE.read_text().replace( "role: chief_of_staff", f"role: {role}" ) )
        async with kit.client() as client:
            reply = await client.post( "/personas", json={ "role": role, "overrides": { "model": "fable-5.1-high" } } )
            assert reply.status_code == 202, reply.text
            assert ( reply.json()[ "rows" ][ 0 ][ "role" ], reply.json()[ "rows" ][ 0 ][ "model" ] ) == ( role, "fable-5.1-high" )
            await kit.finish()
            await kit.stop_all()
    run( go() )


def test_a_project_name_the_kernel_does_not_know_is_refused_and_default_is_accepted( tmp_path ):
    """
    Verify `default` is the one known project; other names are refused before a row is made.

    Requires:
        - tmp_path is a writable folder

    Ensures:
        - an override and a manifest naming another project answer 422 `invalid_value` with field `project`, and no row exists
        - a manifest naming `default` spawns, with the sender address carrying it

    Raises:
        - AssertionError when another name is accepted or `default` is refused
    """
    async def go():
        """Ensures: two refused spawns, then one accepted."""
        kit      = Kit( tmp_path )
        manifest = yaml.safe_load( FIXTURE.read_text() )
        async with kit.client() as client:
            for name, body in ( ( "lupin", { "role": "chief_of_staff", "manifest": manifest, "overrides": { "project": "lupin" } } ),
                                ( "uhw",   { "role": "chief_of_staff", "manifest": dict( manifest, project="uhw" ) } ) ):
                reply = await client.post( "/personas", json=body )
                assert reply.status_code == 422 and reply.json()[ "error" ][ "code" ] == "invalid_value", reply.json()
                assert reply.json()[ "error" ][ "detail" ] == { "field": "project", "value": name }
            assert not kit.registry.list_rows()
            persona_id = await kit.spawn( client, overrides={ "project": "default" } )
            assert kit.registry.get_row( persona_id ).sender_id.endswith( f"@default.deepily.ai#{persona_id}" )
            await kit.finish()
            await kit.stop_all()
    run( go() )


def test_a_refused_working_tree_fails_that_child_and_starts_no_engine( tmp_path ):
    """
    Verify that a refused working tree fails the spawn and starts no engine.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The registry row is closed with failed spawn status and worktree_refused reason.
        - The registry row records no process ID and the host holds no session for the persona.

    Raises:
        - AssertionError when the spawn state, process ID, or host sessions do not match.
    """
    async def go():
        """
        Verify spawn failure closes the persona row when the worktree is refused.

        Ensures:
            - The registry row is closed with failed spawn status and worktree_refused reason.
            - The registry row has no process ID and the persona is absent from host sessions.

        Raises:
            - AssertionError when the registry row or host sessions do not match expectations.
        """
        kit = Kit( tmp_path, tree_status="refused" )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "worktree_refused" and row.process_id is None
        assert persona_id not in kit.host.sessions
    run( go() )


def test_an_engine_that_refuses_the_launch_is_a_failed_spawn_and_the_manager_card_is_posted( tmp_path ):
    """
    Verify that an engine launch refusal fails the spawn and posts a high-priority card.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The registry row ends in state "closed" with spawn status "failed".
        - The spawn failure reason is recorded as "engine_refused".
        - At least one card is posted with priority "high".

    Raises:
        - AssertionError when the recorded spawn outcome or posted card priority does not match.
    """
    async def go():
        """
        Verify that an engine refusal closes the persona and emits a high-priority card.

        Ensures:
            - The registry row is closed with failed status and engine_refused reason.
            - At least one card is emitted and the first card has high priority.

        Raises:
            - AssertionError when the registry state or emitted card does not match expectations.
        """
        kit = Kit( tmp_path, engine_environment={ "SCRIPT_MODE": "refuse" } )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "engine_refused"
        assert kit.cards and kit.cards[ 0 ][ "priority" ] == "high"
    run( go() )


def test_a_message_reaches_the_engine_and_the_turn_ends_idle( tmp_path ):
    """
    Verify that a posted message runs a turn and returns the session to idle.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The message endpoint returns HTTP 200 with disposition "running".
        - The session completes turn 1 and reaches the "idle" state.
        - All spawned personas are stopped before returning.

    Raises:
        - AssertionError when the response status or disposition does not match.
    """
    async def go():
        """
        Verify that posting a message starts a turn and returns the session to idle.

        Ensures:
            - The message request returns HTTP 200 with disposition "running".
            - The persona session reaches turn 1 and returns to the idle state.
            - All spawned personas are stopped before returning.

        Raises:
            - AssertionError when the HTTP status or disposition does not match.
        """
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
    """
    Verify that a hibernated persona wakes from its manifest file and stored conversation.

    Stops a running session, clears in-memory manifests, and marks the persona idle without a process ID. Posting a message must reload the manifest from disk and resume the prior conversation.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest

    Ensures:
        - Posting a message returns HTTP 200 and starts a new session
        - The woken session completes turn 1, keeps the original conversation ID, and records a process ID

    Raises:
        - AssertionError when the HTTP response, turn completion, conversation ID, or process ID check fails
    """
    async def go():
        """
        Verify that a message wakes a hibernated persona and preserves its conversation.

        Clears in-memory manifests and sets the registry row to an idle hibernated state before posting a message.

        Ensures:
            - The HTTP message post returns status 200.
            - The restarted session completes turn 1 with the original conversation ID and a non-null registry process ID.
            - All kit sessions are stopped before returning.

        Raises:
            - AssertionError when the HTTP status, conversation ID, or process ID check fails.
        """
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
    """
    Verify that posting a message to a closed persona returns HTTP 409.

    Spawns a persona, deletes it via the API, and sends a message to the closed persona.

    Requires:
        - `tmp_path` is a writable temporary directory for the test kit.

    Ensures:
        - The delete request returns HTTP 202.
        - The message request returns HTTP 409 with error code `persona_closed`.

    Raises:
        - AssertionError when any response status code or error code does not match.
    """
    async def go():
        """
        Verify that posting to a deleted persona returns HTTP 409.

        Ensures:
            - Deleting the spawned persona returns HTTP 202.
            - Posting a message after deletion returns HTTP 409 with error code persona_closed.

        Raises:
            - AssertionError when any response status or error code does not match.
        """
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
    """
    Verify dismissing a persona stops its engine, closes its row, and removes descriptors.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Dismissal returns HTTP 202 with state `dismissing` and finishes with a closed row.
        - The persona session is removed and the engine process exits.
        - Three descriptor-removal notifications are sent.

    Raises:
        - AssertionError when any dismissal state, process exit, or notification check fails.
    """
    async def go():
        """
        Verify persona dismissal closes the row, exits the process, and clears stored FDs.

        Requires:
            - `tmp_path` is an existing temporary directory from the enclosing test.

        Ensures:
            - The persona transitions through dismissing to closed with reason dismissed.
            - The session is removed, the OS process exits, and three removal notifications are sent.

        Raises:
            - AssertionError when dismissal state, process exit, or removal notifications fail.
        """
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
    """
    Verify that respinning starts a new conversation on the same persona and workspace.

    Spawns a persona, triggers an operator respin, and compares the registry row before and after.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The respin request returns HTTP 202.
        - The persona returns to idle with the same ID and workspace.
        - The persona has a new process ID and a new non-empty conversation ID.

    Raises:
        - AssertionError when any response status or registry state check fails.
    """
    async def go():
        """
        Verify that respinning a persona replaces its process and conversation.

        Spawns a persona, posts an operator respin request, and compares registry rows before and after.

        Requires:
            - tmp_path is available in the enclosing scope

        Ensures:
            - the respin endpoint returns HTTP 202
            - persona ID and workspace remain unchanged and state returns to idle
            - process ID and conversation ID change to new values
            - all kit processes are stopped before returning

        Raises:
            - AssertionError when any response status or registry row check fails
        """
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
    """
    Verify that an already-running engine process is adopted and handles a new message.

    Spawns an engine subprocess with duplicated stdio descriptors to simulate a surviving
    process, then adopts it and delivers an inbound message.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - kit.host.adopt returns True and registers an idle session for the engine PID.
        - Delivering an inbound message advances turn_id to 1 and returns the session to idle.
        - The spawned engine process is killed and the session is stopped on exit.

    Raises:
        - AssertionError when adoption fails, session state mismatches, or the turn does not complete.
    """
    async def go():
        """
        Verify that adopting a running engine subprocess resumes message delivery.

        Spawns a detached engine process, duplicates its stdio descriptors, and adopts it into a test host.

        Requires:
            - `tmp_path` is a writable temporary directory from the enclosing test.

        Ensures:
            - The adopted session starts idle, matches the engine PID, and completes one delivered turn.
            - The engine subprocess is killed and the session is stopped on exit.

        Raises:
            - AssertionError when adoption returns false or the adopted session state or PID does not match.
        """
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


async def adopt_scoped_engine( kit, tmp_path, kills ):
    """
    Adopt a running scripted engine whose row already names its scope.

    The row is shaped as a kernel's start finds it.

    Requires:
        - kit was built with use_scope=True and a memory configuration; kills is the `oom_kill` count the scope's file holds, or None for no file

    Ensures:
        - returns ( persona_id, scope, records, engine ) once `adopt` has answered True
        - records gathers the persona records written after the adoption began; engine is the `subprocess.Popen` the caller kills

    Raises:
        - AssertionError when the adoption fails
    """
    persona_id = "aaaa0002"
    directory  = tmp_path / "trees" / "main" / persona_id
    directory.mkdir( parents=True )
    scope      = f"/sys/fs/cgroup{SCOPE_ROOT}/lupin-persona-{persona_id}.scope"
    row        = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state="idle", conversation_id="c0ffee02" )
    kit.registry.rows[ persona_id ] = row
    from uhw_kernel.manifest import fill_template, parse_manifest
    manifest = fill_template( parse_manifest( FIXTURE.read_text() ), persona_id, "default", row.sender_id )
    write_rendered_manifest( kit.host.get_persona_directory( persona_id ), manifest )
    engine = subprocess.Popen( [ sys.executable, ENGINE, "--input-format", "stream-json", "--conversation", "c0ffee02" ], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, cwd=str( directory ), start_new_session=True )
    kit.registry.update_row( persona_id, { "process_id": engine.pid, "cgroup_path": scope, "capped": True } )
    kit.cgroup_files.update( { f"{scope}/memory.current": str( 100 * MEBIBYTE ), f"{scope}/memory.stat": f"anon {50 * MEBIBYTE}\nfile 0\n" } )
    if kills is not None: kit.cgroup_files[ f"{scope}/memory.events" ] = f"low 0\noom 0\noom_kill {kills}\n"
    records, write = [], kit.host.write_persona_record
    kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
    ends  = { "in": os.dup( engine.stdin.fileno() ), "out": os.dup( engine.stdout.fileno() ), "err": os.dup( engine.stderr.fileno() ) }
    names = { f"persona-{persona_id}-{end}": descriptor for end, descriptor in ends.items() }
    assert await kit.host.adopt( kit.registry.get_row( persona_id ), names ) is True
    return persona_id, scope, records, engine


async def release_adopted_engine( kit, persona_id, engine ):
    """Ensures: the adopted engine is killed and its session stopped."""
    engine.kill()
    engine.wait()
    await kit.host.stop_session( kit.registry.get_row( persona_id ), "test" )
    await asyncio.sleep( 0.1 )


def test_capacity_3_an_adopted_engine_whose_file_reads_two_tells_nothing_and_a_rise_to_three_tells_one_kill( tmp_path ):
    """
    Capacity-3's clause for an engine taken back at the start.

    The host capacity spec's amendment for row 214 rules that adoption begins the watch, counting from the file.

    Ensures:
        - adoption begins the watch on the row's scope, its told count seeded from the file's reading of 2: nothing is told, by the watch
          or by the sampler
        - the file rising to 3 tells exactly one kill

    Raises:
        - AssertionError when a kill from before the adoption is told, or the rise is not told once
    """
    async def go():
        """Adopt an engine whose scope counts two kills, then raise the count to three."""
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        persona_id, scope, records, engine = await adopt_scoped_engine( kit, tmp_path, 2 )
        try:
            assert kit.kill_counter.opened == [ scope ]                              # adoption began the watch
            await asyncio.sleep( 0.1 )
            assert await kit.host.sample_memory() == [ persona_id ]
            assert kills_told( records ) == [] and kit.cards == []
            kit.cgroup_files[ f"{scope}/memory.events" ] = "low 0\noom 3\noom_kill 3\n"
            kit.kill_counter.signal_change()
            await wait_until( lambda: len( kills_told( records ) ) == 1 )
            await kit.host.sample_memory()
            await asyncio.sleep( 0.1 )
            assert len( kills_told( records ) ) == 1 and len( kit.cards ) == 1
        finally:
            await release_adopted_engine( kit, persona_id, engine )
    run( go() )


def test_capacity_3_an_adopted_engine_whose_file_is_unreadable_at_adoption_counts_from_zero( tmp_path ):
    """
    Capacity-3's clause: an unreadable file at adoption seeds the told count at 0.

    Ensures:
        - no watch opens and nothing is told while the file cannot be read
        - the sampler, once the file reads 1, tells one kill, then no second

    Raises:
        - AssertionError when the count is not seeded at zero
    """
    async def go():
        """Adopt an engine whose scope has no readable file, then let the file appear with one kill."""
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        persona_id, scope, records, engine = await adopt_scoped_engine( kit, tmp_path, None )
        try:
            assert kit.kill_counter.opened == [] and kills_told( records ) == []
            kit.cgroup_files[ f"{scope}/memory.events" ] = "low 0\noom 1\noom_kill 1\n"
            await kit.host.sample_memory()
            await kit.host.sample_memory()
            assert len( kills_told( records ) ) == 1
        finally:
            await release_adopted_engine( kit, persona_id, engine )
    run( go() )


def test_an_adoption_that_cannot_find_its_manifest_leaves_the_row_to_resume( tmp_path ):
    """
    Verify failed manifest lookup during adoption defers the persona row for resume.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - adopt returns False when the manifest is missing.
        - The row clears process_id and sets resume_reason to kernel_restart.
        - A session.resume_deferred record is emitted with reason adopt_failed.

    Raises:
        - AssertionError when any assertion fails.
    """
    async def go():
        """
        Verify that a failed adopt clears the process ID and defers session resume.

        Requires:
            - tmp_path is bound in the enclosing scope as a temporary directory path.

        Ensures:
            - kit.host.adopt returns False for the registered idle persona row.
            - The row's process_id is None and resume_reason is "kernel_restart".
            - The last record in kit.records is "session.resume_deferred" with reason "adopt_failed".

        Raises:
            - AssertionError when any adoption, registry, or record assertion fails.
        """
        kit = Kit( tmp_path )
        row = PersonaRow( "aaaa0002", "chief_of_staff", "agy", "m", "default", "agy.cli@default.deepily.ai", "/w", state="idle", process_id=1 )
        kit.registry.rows[ "aaaa0002" ] = row
        assert await kit.host.adopt( row, { "persona-aaaa0002-in": 0, "persona-aaaa0002-out": 0, "persona-aaaa0002-err": 0 } ) is False
        assert kit.registry.get_row( "aaaa0002" ).process_id is None and kit.registry.get_row( "aaaa0002" ).resume_reason == "kernel_restart"
        assert kit.records[ -1 ][ 0 ] == "session.resume_deferred" and kit.records[ -1 ][ 1 ][ "reason" ] == "adopt_failed"
    run( go() )


def test_each_batch_is_checked_against_its_own_engine_when_two_spawns_of_different_engines_run_at_once( tmp_path ):
    """
    Verify concurrent spawns of different engines are admitted against their own budgets.

    Configures the jetski memory budget to always fail while agy fits. Sends both spawn requests concurrently.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The agy spawn returns HTTP 202 and is recorded in the registry.
        - The jetski spawn returns HTTP 409 with error code `admission_refused`.

    Raises:
        - AssertionError when either response status, error code, or registry state disagrees.
    """
    async def go():
        """
        Verify concurrent persona admission accepts agy and rejects an oversized jetski.

        Configures the jetski memory budget to exceed capacity, posts both manifests
        concurrently to `/personas`, and checks the responses and registry state.

        Ensures:
            - The agy request returns HTTP 202 and is recorded in the registry.
            - The jetski request returns HTTP 409 with error code `admission_refused`.
            - All kit tasks finish and stop before assertions run.

        Raises:
            - AssertionError when response codes, error details, or registry rows differ.
        """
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
    """
    Verify that build_capacity names the request engine and sets the host budget.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - resolve_requests returns two distinct request objects for count=2.
        - build_capacity returns a context with engine "agy" and budget_bytes 10**12.

    Raises:
        - AssertionError when request resolution or capacity context values do not match.
    """
    kit      = Kit( tmp_path )
    body     = types.SimpleNamespace( manifest=yaml.safe_load( FIXTURE.read_text() ), role="chief_of_staff", overrides={}, count=2, voice_persona=None )
    requests = kit.host.resolve_requests( body )
    assert len( requests ) == 2 and requests[ 0 ] is not requests[ 1 ]
    context = kit.host.build_capacity( kit.host.state.admission_reader.get_current(), requests )
    assert context.engine == "agy" and context.host.budget_bytes == 10 ** 12


def build_message( persona_id, text, number=1 ):
    """
    Build a test InboundMessage with voice and web channel defaults.

    Ensures:
        - Returns an InboundMessage with ID n-{number}, voice modality, web channel, and current timestamp.

    Raises:
        - nothing
    """
    from uhw_kernel.events import InboundMessage
    return InboundMessage( persona_id, f"n-{number}", "voice", "web", text, False, time.time() )


def test_a_plain_stop_keeps_every_persona_alive_for_the_next_start_and_a_message_then_wakes_it( tmp_path ):
    """
    Verify that a plain stop preserves a persona and lets a message wake it.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Stopping a persona for the kernel drains it and persists an idle row without a process ID.
        - The start plan marks the stopped persona as pending resume.
        - Posting a message wakes the persona on the same conversation ID and completes a turn.

    Raises:
        - AssertionError when any stop, persistence, start-plan, or wake check fails.
    """
    async def go():
        """
        Verify stopping a persona for the kernel drains, persists state, and resumes cleanly.

        Requires:
            - `tmp_path` is bound in the enclosing scope as a writable temporary directory.

        Ensures:
            - `stop_for_kernel` returns `"drained"` and persists an idle row with the same conversation ID.
            - `apply_start_plan` marks the stopped persona as `resume_pending`.
            - Posting a message resumes the persona on the same conversation ID and completes turn 1.
            - All personas started by the test kit are stopped before returning.

        Raises:
            - AssertionError when any stop, persistence, start-plan, or resume assertion fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            conversation = kit.registry.get_row( persona_id ).conversation_id
            assert await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 ) == "drained"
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
    """
    Verify concurrent deliveries to a stopped persona launch only one engine.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Two concurrent deliveries to a stopped persona trigger exactly one engine launch.

    Raises:
        - AssertionError when the launch count increases by anything other than one.
    """
    async def go():
        """
        Verify concurrent deliveries to a stopped persona trigger only one launch.

        Requires:
            - tmp_path is bound in the enclosing scope.

        Ensures:
            - Spawns a persona, stops it, and delivers two messages concurrently.
            - Asserts the launch count increases by one and stops all host processes.

        Raises:
            - AssertionError when the launch count delta is not one.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
            before = kit.launches
            row    = kit.registry.get_row( persona_id )
            await asyncio.gather( kit.host.deliver( row, build_message( persona_id, "one", 1 ) ), kit.host.deliver( row, build_message( persona_id, "two", 2 ) ) )
            assert kit.launches - before == 1
            await kit.stop_all()
    run( go() )


def test_a_fault_of_any_kind_in_a_spawn_fails_that_child_and_never_leaves_it_provisioning( tmp_path ):
    """
    Verify that a spawn fault closes the persona and removes it from host sessions.

    Configures the kit without an app timezone so the spawn task raises KernelError.

    Ensures:
        - The persona row transitions to the closed state with a failed spawn status.
        - The spawn record has reason engine_refused and mentions KernelError in its detail.
        - The persona ID is absent from host sessions after the kit finishes.

    Raises:
        - AssertionError when the persona row or host sessions do not match the expected failure state.
    """
    async def go():
        """
        Verify that a KernelError during spawn closes the persona and records engine_refused.

        Runs a kit without an app timezone so the spawn task raises a KernelError.

        Requires:
            - `tmp_path` is bound in the enclosing test scope.

        Ensures:
            - The registry row is closed with failed spawn status and `engine_refused` reason.
            - The spawn detail mentions `KernelError` and no session remains in `kit.host.sessions`.

        Raises:
            - AssertionError when the registry row or host sessions do not match expectations.
        """
        kit = Kit( tmp_path, zone=None )                                  # no `app timezone` in force: a KernelError from inside the task
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "engine_refused" and "KernelError" in row.spawn[ "detail" ]
        assert persona_id not in kit.host.sessions
    run( go() )


def test_a_fault_after_the_socket_starts_in_a_spawn_ends_the_socket_it_started( tmp_path ):
    """
    Verify that a spawn fault after the persona's socket starts ends that socket.

    Before the fix, the fault path closed the row and left the socket running with no row behind it.

    Ensures:
        - The socket started for the persona is ended once, and the row is closed as a failed spawn.

    Raises:
        - AssertionError when the socket is not ended or the row is not closed.
    """
    async def go():
        """
        Spawn with record_process raising after the socket started; check the socket ended.

        Ensures:
            - `end_socket` is called with the persona's id, after `start_socket`.

        Raises:
            - AssertionError when the calls or the row do not match.
        """
        kit   = Kit( tmp_path )
        calls = []

        def start_socket( row ):
            """Ensures: records the start and reports a socket started."""
            calls.append( ( "start", row.persona_id ) )
            return True

        async def end_socket( persona_id ):
            """Ensures: records the end and reports a socket held."""
            calls.append( ( "end", persona_id ) )
            return True

        async def record_process( persona_id, session ):
            """Raises: RuntimeError, a fault after the socket has started."""
            raise RuntimeError( "fault after the socket started" )
        kit.host.start_socket, kit.host.end_socket, kit.host.record_process = start_socket, end_socket, record_process
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert calls == [ ( "start", persona_id ), ( "end", persona_id ) ]
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and "RuntimeError" in row.spawn[ "detail" ]
    run( go() )


def test_a_fault_in_a_dismissal_or_a_respin_never_leaves_the_row_dismissing_or_respinning( tmp_path ):
    """
    Verify failed dismissal and respin return the persona row to idle.

    Replaces host.stop_session with a failing coroutine and triggers both a dismissal and an operator respin. Checks that the row returns to idle after each fault and records the failure details.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - A failed dismissal leaves the row idle with failed status and the error text.
        - A failed respin leaves the row idle and records a respin_failed deferral.

    Raises:
        - AssertionError when any response status, row state, or recorded event does not match.
    """
    async def go():
        """
        Verify dismiss and respin behavior when stopping a persona session fails.

        Replaces host.stop_session with a failing stub, then exercises persona dismissal and operator-triggered respin against the test kit.

        Ensures:
            - Dismiss leaves the persona idle with a failed status and recorded error message.
            - Respin leaves the persona idle and logs a deferred-resume record with reason respin_failed.
            - The original stop_session handler is restored and all kit sessions are stopped.

        Raises:
            - AssertionError when any HTTP status, registry state, or event record assertion fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            original = kit.host.stop_session

            async def failing( row, by, drain_seconds=0 ):
                """
                Raise a RuntimeError to simulate a failed stop.

                Raises:
                    - RuntimeError on every call.
                """
                raise RuntimeError( "the stop failed" )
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
    """
    Verify stop_for_kernel resets busy personas to idle while preserving other states.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - A busy persona transitions to idle after stop_for_kernel completes.
        - Personas in awaiting_human or idle state retain their state after stop_for_kernel.

    Raises:
        - AssertionError when the resulting persona states do not match the expected mapping.
    """
    async def go():
        """
        Verify state transitions when stop_for_kernel stops personas in each state.

        Requires:
            - tmp_path is available in the enclosing scope.

        Ensures:
            - Personas in busy and idle states end up idle after stop_for_kernel.
            - Personas in awaiting_human remain awaiting_human after stop_for_kernel.
            - All spawned personas are stopped before returning.

        Raises:
            - AssertionError when any post-stop persona state differs from the expected value.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            kept = {}
            for state in ( "busy", "awaiting_human", "idle" ):
                persona_id = await kit.spawn( client )
                await kit.finish()
                kit.registry.update_row( persona_id, { "state": state } )
                await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
                kept[ state ] = kit.registry.get_row( persona_id ).state
            assert kept == { "busy": "idle", "awaiting_human": "awaiting_human", "idle": "idle" }
            await kit.stop_all()
    run( go() )


def test_the_launch_files_are_written_before_the_engine_starts_on_a_spawn_and_on_a_wake( tmp_path ):
    """
    Verify that launch files are written on both persona spawn and wake.

    Attaches a launch file via a custom builder, spawns a persona, removes the file after stopping, and wakes the persona.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The launch file exists with expected content after spawn and is recreated on wake.

    Raises:
        - AssertionError when the launch file is missing or has unexpected content.
    """
    async def go():
        """
        Verify persona launch files are written on spawn and recreated on wake.

        Attaches a target file to the launch builder, spawns and stops a persona,
        removes the file, and sends a wake message.

        Ensures:
            - The target file contains the persona definition after spawn.
            - The target file exists again after a wake message restarts the persona.
            - All kit personas are stopped before returning.

        Raises:
            - AssertionError when the target file content or presence check fails.
        """
        kit    = Kit( tmp_path )
        target = tmp_path / "agent-files" / "chief_of_staff.md"
        original = kit.build_launch

        def with_files( manifest, row, context ):
            """
            Wrap the original launcher to attach a stub agent definition file for the persona.

            Ensures:
                - returns the launched result from original with str(target) mapped to a stub agent definition

            Raises:
                - nothing
            """
            launched = original( manifest, row, context )
            launched.files[ str( target ) ] = f"agent definition for {row.persona_id}"
            return launched

        kit.host.build_persona_launch = with_files
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            assert target.read_text() == f"agent definition for {persona_id}"
            await kit.host.stop_for_kernel( kit.registry.get_row( persona_id ), 1, 1 )
            target.unlink()
            await client.post( f"/personas/{persona_id}/messages", json={ "text": "wake", "channel": "operator" } )
            assert target.is_file()
            await kit.stop_all()
    run( go() )


def test_a_handed_over_manifest_whose_role_is_not_the_bodys_is_refused_before_anything_changes( tmp_path ):
    """
    Verify manifest role mismatch raises KernelError before changing host state.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - resolve_requests raises KernelError with code invalid_value and role mismatch detail.
        - Registry rows and pending host requests remain empty after the failure.

    Raises:
        - nothing
    """
    kit   = Kit( tmp_path )
    body  = types.SimpleNamespace( manifest=yaml.safe_load( FIXTURE.read_text() ), role="implementer", overrides={}, count=1, voice_persona=None )
    with pytest.raises( KernelError ) as caught: kit.host.resolve_requests( body )
    assert caught.value.code == "invalid_value"
    assert caught.value.detail == { "field": "role", "rule": "manifest_role", "value": "implementer", "manifest_role": "chief_of_staff" }
    assert kit.registry.list_rows() == [] and kit.host.pending == {}


def test_the_scope_flag_follows_the_persona_host_and_a_scoped_host_ignores_an_asserted_persona( tmp_path ):
    """
    Verify host scope flag propagation and caller classification when scoping is enabled.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - kit.services.host_can_scope and describe_status() match use_scope for True and False.
        - identify_caller returns kind "operator" when host_can_scope is True and the cgroup is "0::/user.slice", ignoring asserted_persona_id.

    Raises:
        - AssertionError when any host scope or caller classification check fails.
    """
    for use_scope in ( True, False ):
        ( tmp_path / str( use_scope ) ).mkdir()
        kit = Kit( tmp_path / str( use_scope ), use_scope=use_scope )
        assert kit.services.host_can_scope is use_scope
        assert kit.services.describe_status()[ "host" ][ "can_scope" ] is use_scope
    assert identify_caller( 7, None, asserted_persona_id="a1b2c3d4", host_can_scope=True, read=lambda _: "0::/user.slice\n" ).kind == "operator"


def test_a_spawned_rows_name_is_computed_from_its_voice_and_the_row_stores_none( tmp_path ):
    """
    Verify resolved requests omit name and settings expose the voice persona display name.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Resolving a request for voice persona `maria` omits the `name` key.
        - Writing the persona display name pair makes it readable through `read_settings`.

    Raises:
        - AssertionError when the resolved request contains `name` or `read_settings` returns a different display name.
    """
    kit  = Kit( tmp_path )
    body = types.SimpleNamespace( manifest=yaml.safe_load( FIXTURE.read_text() ), role="chief_of_staff", overrides={}, count=1, voice_persona="maria" )
    requests = kit.host.resolve_requests( body )
    assert "name" not in requests[ 0 ]
    kit.host.state.pairs[ "cc session voice persona maria display name" ] = "María"
    assert kit.host.read_settings()[ "cc session voice persona maria display name" ] == "María"


# ---- decision 28 and decision 30 (Lifecycle-8, on the fakes)

class FakeSockets:
    """A stand-in for the personas' sockets that records which persona was given one."""

    def __init__( self ):
        """Ensures: no socket started."""
        self.started = []

    def start( self, persona_id, voice_persona ):
        """Ensures: the persona is recorded as holding a socket; returns True."""
        self.started.append( persona_id )
        return True

    def resume_catch_up( self, persona_id ):
        """Ensures: no catch-up is run; returns False."""
        return False


def plant_row( kit, persona_id, state, conversation_id=None, manifest=True ):
    """
    Plant a registry row left by a killed kernel, with its tree and, when asked, its manifest.

    Ensures:
        - the row is in `kit.registry` in `state`, with no process; its tree exists; its manifest is beside its log when `manifest`

    Raises:
        - nothing
    """
    from uhw_kernel.manifest import fill_template, parse_manifest
    directory = kit.tmp_path / "trees" / "main" / persona_id
    directory.mkdir( parents=True )
    row = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state=state, conversation_id=conversation_id )
    kit.registry.rows[ persona_id ] = row
    if manifest: write_rendered_manifest( kit.host.get_persona_directory( persona_id ), fill_template( parse_manifest( FIXTURE.read_text() ), persona_id, "default", row.sender_id ) )


def test_lifecycle_8_a_start_settles_the_rows_in_passage_and_the_send_route_on_a_full_host_answers_waking( tmp_path ):
    """
    Lifecycle-8 on the fakes: five rows left in passage, then the send route on a full host.

    Ensures:
        - both `provisioning` rows (with and without a manifest) close as failed spawns, `engine_refused`, the ruled detail
        - the `dismissing` row closes as dismissed; both `respinning` rows are idle with no process
        - five `registry.row_settled` payloads, the two re-spins differing in `conversation_kept`
        - no socket is started for a closed row
        - on a host whose budget is full, the send route answers `waking` for each `respinning` row, and a message wakes each,
          the one that named a conversation into it

    Raises:
        - AssertionError when a row, a payload, a socket or a reply differs
    """
    async def go():
        """Ensures: the scenario of Lifecycle-8, every engine stopped at the end."""
        from uhw_kernel.kernel_service import apply_start_plan
        kit = Kit( tmp_path )
        plant_row( kit, "aaaa0001", "provisioning", manifest=False )
        plant_row( kit, "aaaa0002", "provisioning" )
        plant_row( kit, "aaaa0003", "dismissing", conversation_id="c0ffee03" )
        plant_row( kit, "aaaa0004", "respinning", conversation_id="c0ffee04" )
        plant_row( kit, "aaaa0005", "respinning" )
        plan = apply_start_plan( kit.registry, kit.store, now=kit.host.clock.time() )
        for persona_id in ( "aaaa0001", "aaaa0002" ):
            row = kit.registry.get_row( persona_id )
            assert ( row.state, row.closed_reason ) == ( "closed", "spawn failed: engine_refused" )
            assert row.spawn == { "status": "failed", "reason": "engine_refused", "detail": "kernel stopped during the spawn" }
        assert ( kit.registry.get_row( "aaaa0003" ).state, kit.registry.get_row( "aaaa0003" ).closed_reason ) == ( "closed", "dismissed" )
        assert all( ( kit.registry.get_row( persona_id ).state, kit.registry.get_row( persona_id ).process_id ) == ( "idle", None ) for persona_id in ( "aaaa0004", "aaaa0005" ) )
        assert len( plan[ "settled" ] ) == 5
        assert [ record[ "conversation_kept" ] for record in plan[ "settled" ] if record[ "found" ] == "respinning" ] == [ True, False ]
        sockets = FakeSockets()
        kit.host.sockets, kit.host.sender_timeout_seconds = sockets, 5
        kit.host.get_sockets = lambda: sockets
        assert sorted( kit.host.start_open_sockets() ) == [ "aaaa0004", "aaaa0005" ] and sorted( sockets.started ) == [ "aaaa0004", "aaaa0005" ]
        kit.host.sockets, kit.host.sender_timeout_seconds = None, None
        kit.host.state.runtime.host_config.budget_bytes = 0                     # a full host: no more engine fits
        async with kit.client() as client:
            for persona_id in ( "aaaa0004", "aaaa0005" ):
                reply = await client.post( f"/personas/{persona_id}/messages", json={ "text": "back after the restart", "channel": "operator" } )
                assert reply.status_code == 200 and reply.json()[ "disposition" ] == "waking", reply.text
                session = kit.host.sessions[ persona_id ]
                await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" )
            assert kit.host.sessions[ "aaaa0004" ].conversation_id == "c0ffee04"
            await kit.stop_all()
    run( go() )


def test_has_room_to_wake_asks_the_budget_only_for_a_hibernated_persona( tmp_path ):
    """
    Verify the host's `has_room_to_wake` (was `can_fit_wake`) on a full host.

    Ensures:
        - an idle row with no process has room on a full host; a hibernated one has none, and has room once the budget allows one more

    Raises:
        - AssertionError when an answer differs
    """
    kit = Kit( tmp_path )
    plant_row( kit, "aaaa0001", "idle", manifest=False )
    plant_row( kit, "aaaa0002", "hibernated", manifest=False )
    kit.host.state.runtime.host_config.budget_bytes = 0
    assert kit.host.has_room_to_wake( kit.registry.get_row( "aaaa0001" ) ) is True
    assert kit.host.has_room_to_wake( kit.registry.get_row( "aaaa0002" ) ) is False
    kit.host.state.runtime.host_config.budget_bytes = 10 ** 12
    assert kit.host.has_room_to_wake( kit.registry.get_row( "aaaa0002" ) ) is True


def test_a_settled_row_equals_what_the_built_failed_spawn_and_dismissal_write( tmp_path ):
    """
    Verify the start's settling and the living kernel's closings write one shape each.

    Ensures:
        - a `provisioning` row closed by `fail_provision( row, "engine_refused", <ruled detail> )` equals one the start settles
        - a `dismissing` row closed by `begin_dismissal` with no engine equals one the start settles with no living engine
        - `persona_id` and `closed_at` aside

    Raises:
        - AssertionError when a field differs
    """
    async def go():
        """Ensures: each pair of rows compared."""
        from uhw_kernel.kernel_service import settle_rows_in_passage
        from uhw_kernel.lifecycle import SPAWN_DETAIL
        kit = Kit( tmp_path )
        for persona_id, state in ( ( "aaaa0001", "provisioning" ), ( "aaaa0002", "provisioning" ), ( "aaaa0003", "dismissing" ), ( "aaaa0004", "dismissing" ) ):
            plant_row( kit, persona_id, state, manifest=False )
        await kit.host.fail_provision( kit.registry.get_row( "aaaa0001" ), "engine_refused", SPAWN_DETAIL )
        await kit.host.begin_dismissal( kit.registry.get_row( "aaaa0003" ) )
        settle_rows_in_passage( kit.registry, {}, kit.host.clock.time() )
        shape = lambda persona_id: { key: value for key, value in dataclasses.asdict( kit.registry.get_row( persona_id ) ).items() if key not in ( "persona_id", "closed_at", "updated_at", "workspace" ) }
        assert shape( "aaaa0001" ) == shape( "aaaa0002" ) and shape( "aaaa0001" )[ "state" ] == "closed"
        assert shape( "aaaa0003" ) == shape( "aaaa0004" ) and shape( "aaaa0003" )[ "dismiss" ] == { "status": "done", "stop": None }
    run( go() )


# ---------------------------------------------------------------- the operator's re-spin waits for the turn's end

def read_persona_records( kit, persona_id, kind ):
    """
    Read the records of one kind from a persona's log, oldest first.

    Requires:
        - the persona's row names a `log_dir`.

    Ensures:
        - returns the `data` of each record of `kind` that the persona's logs hold.

    Raises:
        - nothing
    """
    from uhw_kernel.log.segment_reader import read_records_newest_first
    return [ record[ "data" ] for record in reversed( list( read_records_newest_first( Path( kit.registry.get_row( persona_id ).log_dir ) ) ) ) if record[ "kind" ] == kind ]


async def wait_until( condition, seconds=10 ):
    """
    Wait until a condition holds.

    Ensures:
        - returns once `condition()` is true.

    Raises:
        - AssertionError when it is still false after `seconds`.
    """
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, "the condition never held"
        await asyncio.sleep( 0.02 )


def test_the_operators_respin_of_a_busy_persona_waits_for_the_turns_end_and_cuts_nothing( tmp_path ):
    """
    Verify a re-spin without `now` leaves a busy turn running and re-spins when it ends.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the route answers 202 with `waiting: true` and the row stays `busy` with its engine process.
        - no `turn.cut` is written; the turn's reply arrives.
        - once the turn ends the persona is re-spun: a new process and conversation, after the two asks for its memento.

    Raises:
        - AssertionError when the turn is cut, the answer lacks `waiting`, or no re-spin follows.
    """
    async def go():
        """
        Drive a one-second turn, ask for a re-spin in the middle of it, and watch it happen after.

        Ensures:
            - the three clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            before = dataclasses.replace( kit.registry.get_row( persona_id ) )
            await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, "sleep:1", 1 ) )
            await wait_until( lambda: kit.host.sessions[ persona_id ].state.value == "busy" )
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await kit.finish()
            assert reply.status_code == 202 and reply.json()[ "waiting" ] is True and reply.json()[ "state" ] == "busy"
            assert kit.registry.get_row( persona_id ).process_id == before.process_id and persona_id in kit.host.respin_waiting
            await wait_until( lambda: kit.registry.get_row( persona_id ).process_id not in ( None, before.process_id ), seconds=20 )
            await kit.finish()
            after = kit.registry.get_row( persona_id )
            assert after.conversation_id != before.conversation_id and persona_id not in kit.host.respin_waiting
            assert read_persona_records( kit, persona_id, "turn.cut" ) == []
            assert [ ( data[ "trigger" ], data[ "attempt" ] ) for data in read_persona_records( kit, persona_id, "respin.requested" ) ] == [ ( "operator", 1 ), ( "operator", 2 ) ]
            await kit.stop_all()
    run( go() )


def test_a_respin_with_now_cuts_the_busy_turn_and_writes_one_turn_cut_holding_the_messages( tmp_path ):
    """
    Verify `now` cuts a running turn and records the cut with its messages' text.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the route answers 202 without `waiting`.
        - exactly one `turn.cut` is written: `by` is `operator_respin` and `messages` holds the sent message's id, kind, sender and text.
        - the persona is re-spun at once.

    Raises:
        - AssertionError when the record is missing, doubled, or lacks the text.
    """
    async def go():
        """
        Hold a turn open on a tool call, re-spin with `now`, and read the log.

        Ensures:
            - the three clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            before = dataclasses.replace( kit.registry.get_row( persona_id ) )
            await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, "hold-tool please", 7 ) )
            await wait_until( lambda: kit.host.sessions[ persona_id ].state.value == "busy" )
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator", "now": True } )
            await kit.finish()
            assert reply.status_code == 202 and "waiting" not in reply.json()
            cuts = read_persona_records( kit, persona_id, "turn.cut" )
            assert len( cuts ) == 1 and cuts[ 0 ][ "by" ] == "operator_respin"
            assert [ ( message[ "notification_id" ], message[ "kind" ], message[ "sender" ] ) for message in cuts[ 0 ][ "messages" ] ] == [ ( "n-7", "voice", "web" ) ]
            assert "hold-tool please" in cuts[ 0 ][ "messages" ][ 0 ][ "text" ] and cuts[ 0 ][ "level" ] == "alert"
            assert kit.registry.get_row( persona_id ).process_id != before.process_id
            await kit.stop_all()
    run( go() )


def test_a_respin_of_an_idle_persona_writes_no_turn_cut_and_waits_for_nothing( tmp_path ):
    """
    Verify an idle persona is re-spun at once, with no `waiting` and no `turn.cut`.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - the answer is 202 without `waiting`, and the persona has a new process.
        - no `turn.cut` is written.

    Raises:
        - AssertionError when either clause fails.
    """
    async def go():
        """
        Re-spin an idle persona and read its log.

        Ensures:
            - the two clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            before = dataclasses.replace( kit.registry.get_row( persona_id ) )
            reply  = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await kit.finish()
            assert reply.status_code == 202 and "waiting" not in reply.json() and kit.registry.get_row( persona_id ).process_id != before.process_id
            assert read_persona_records( kit, persona_id, "turn.cut" ) == []
            await kit.stop_all()
    run( go() )


def test_a_dismissal_drops_a_respin_that_waits( tmp_path ):
    """
    Verify a waiting re-spin is forgotten when the persona is dismissed.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - after `begin_dismissal` the host's waiting list holds no entry for the persona.

    Raises:
        - AssertionError when the entry survives.
    """
    async def go():
        """
        Register a waiting re-spin, dismiss the persona, and read the waiting list.

        Ensures:
            - the clause of the enclosing test.

        Raises:
            - AssertionError when the entry survives.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            kit.host.respin_waiting[ persona_id ] = "operator"
            await kit.host.begin_dismissal( kit.registry.get_row( persona_id ) )
            assert persona_id not in kit.host.respin_waiting
            await kit.stop_all()
    run( go() )


def test_a_respin_records_the_engine_version_read_at_that_launch_and_updates_the_row( tmp_path ):
    """
    Verify `session.spawned` and the registry row carry the version each launch read.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - after a spawn and a re-spin with the binary's version changed between them, the log holds two `session.spawned` records with the two versions.
        - the registry row holds the newest version.

    Raises:
        - AssertionError when a record holds a version read before its launch.
    """
    async def go():
        """
        Spawn, change the fake version, re-spin, and read the two records.

        Ensures:
            - the clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            versions = iter( f"1.5.{number}" for number in range( 100 ) )

            async def read_next( engine ):
                """Ensures: each read answers a version of its own, so none is stale for the launch after it."""
                return next( versions )
            kit.host.read_version = read_next
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            await kit.finish()
            spawned = [ data[ "engine_version" ] for data in read_persona_records( kit, persona_id, "session.spawned" ) ]
            assert spawned == [ "1.5.1", "1.5.3" ]                                       # reads 0 and 2 built the sessions; reads 1 and 3 belonged to their launches
            assert kit.registry.get_row( persona_id ).engine_version == "1.5.3"
            await kit.stop_all()
    run( go() )


def test_a_respin_that_waited_carries_the_messages_queued_during_the_turn_to_the_new_engine( tmp_path ):
    """
    Verify a message queued during a waited turn is written to the new engine.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - a second message queued while the first turn runs is not written before the re-spin.
        - after the re-spin it is written to the new session as that session's first turn.

    Raises:
        - AssertionError when the queued message is lost or written to the old engine.
    """
    async def go():
        """
        Queue a message in a running turn, wait for the re-spin, and read the log.

        Ensures:
            - the clauses of the enclosing test.

        Raises:
            - AssertionError when a clause fails.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            before = dataclasses.replace( kit.registry.get_row( persona_id ) )
            await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, "sleep:1", 1 ) )
            await wait_until( lambda: kit.host.sessions[ persona_id ].state.value == "busy" )
            await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, "second", 2 ) )
            await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await wait_until( lambda: kit.registry.get_row( persona_id ).process_id not in ( None, before.process_id ), seconds=20 )
            await kit.finish()
            written = [ data[ "notification_id" ] for data in read_persona_records( kit, persona_id, "inbox.written" ) ]
            assert [ name.split( "-" )[ 0 ] for name in written ] == [ "n", "kernel", "kernel", "n" ] and ( written[ 0 ], written[ -1 ] ) == ( "n-1", "n-2" )   # the two asks, then the queue
            await wait_until( lambda: not kit.host.sessions[ persona_id ].collaborators.inbox.queue )
            await kit.stop_all()
    run( go() )


async def build_held_persona( kit, client, texts, mode="refuse", cause="refused" ):
    """
    Spawn a persona, have its re-spin held at the launch, and send it messages.

    Requires:
        - kit and its client are fresh; texts are the messages' texts, ids `n-1` upwards
        - mode is the scripted engine's failing `SCRIPT_MODE`, cause the hold it makes

    Ensures:
        - returns the persona id; the launch is held for `cause`, every message is queued and none written

    Raises:
        - AssertionError when the launch is not held
    """
    persona_id = await kit.spawn( client )
    await kit.finish()
    kit.engine_environment[ "SCRIPT_MODE" ] = mode
    await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator", now=True )     # the held launch is under test, not the ask
    await kit.finish()
    for number, text in enumerate( texts, 1 ):
        await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, text, number ) )
    session = kit.host.sessions[ persona_id ]
    assert session.launch_blocked == { cause } and len( session.collaborators.inbox.queue ) == len( texts )
    assert not read_persona_records( kit, persona_id, "inbox.written" )
    return persona_id


@pytest.mark.parametrize( "mode, cause", [ ( "refuse", "refused" ), ( "silent", "silent" ) ] )
def test_a_respin_after_a_held_launch_keeps_the_held_message_and_writes_it( tmp_path, mode, cause ):
    """
    Verify a message held by a refused or silent launch survives the re-spin lifting it.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - once the engine launches again, the held message is written to it as its first turn.

    Raises:
        - AssertionError when the message is dropped.
    """
    async def go():
        """Ensures: a held launch, one message, one re-spin with the engine repaired."""
        kit = Kit( tmp_path )
        kit.host.session_settings = dataclasses.replace( kit.host.session_settings, launch_opening_seconds=1 )   # a silent engine is judged at 1 s
        async with kit.client() as client:
            persona_id = await build_held_persona( kit, client, [ "held" ], mode, cause )
            del kit.engine_environment[ "SCRIPT_MODE" ]
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            await kit.finish()
            assert [ data[ "notification_id" ] for data in read_persona_records( kit, persona_id, "inbox.written" ) ] == [ "n-1" ]
            await wait_until( lambda: not kit.host.sessions[ persona_id ].collaborators.inbox.queue )
            await kit.stop_all()
    run( go() )


def test_a_respin_refused_again_keeps_every_held_message_queued( tmp_path ):
    """
    Verify a re-spin whose launch is refused too writes nothing and loses nothing.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - after the refused re-spin both messages are still queued and none is written
        - the next re-spin, with the engine repaired, writes both

    Raises:
        - AssertionError when a message is written to a held session or dropped.
    """
    async def go():
        """Ensures: two refused launches, then a repaired one."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await build_held_persona( kit, client, [ "first", "second" ] )
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            assert session.launch_blocked == { "refused" } and len( session.collaborators.inbox.queue ) == 2
            assert not read_persona_records( kit, persona_id, "inbox.written" )
            del kit.engine_environment[ "SCRIPT_MODE" ]
            await kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" )
            await kit.finish()
            await wait_until( lambda: not kit.host.sessions[ persona_id ].collaborators.inbox.queue )
            assert [ data[ "notification_id" ] for data in read_persona_records( kit, persona_id, "inbox.written" ) ] == [ "n-1", "n-2" ]
            await kit.stop_all()
    run( go() )


def test_an_adopted_process_is_running_while_its_process_exists_and_not_after_it_is_reaped():
    """
    Verify AdoptedProcess.is_running answers through is_process_alive.

    Requires:
        - nothing

    Ensures:
        - True for this test's own process id; False for a child already waited on.

    Raises:
        - AssertionError when either answer is wrong.
    """
    from uhw_kernel.persona_host import AdoptedProcess, is_process_alive
    child = subprocess.Popen( [ "true" ] )
    child.wait()
    assert is_process_alive( os.getpid() ) and not is_process_alive( child.pid )
    holder = AdoptedProcess.__new__( AdoptedProcess )
    holder.pid = os.getpid()
    assert holder.is_running()
    holder.pid = child.pid
    assert not holder.is_running()


def test_a_process_this_user_may_not_signal_still_counts_as_alive( monkeypatch ):
    """
    Verify is_process_alive answers True when the signal is refused for lack of permission.

    Requires:
        - nothing

    Ensures:
        - True when os.kill raises PermissionError; False when it raises ProcessLookupError.

    Raises:
        - AssertionError when either answer is wrong.
    """
    from uhw_kernel import persona_host
    def refuse( process_id, signal_number ):
        """Raises: PermissionError, as a process of another user does."""
        raise PermissionError
    def lack( process_id, signal_number ):
        """Raises: ProcessLookupError, as a process that does not exist does."""
        raise ProcessLookupError
    monkeypatch.setattr( persona_host.os, "kill", refuse )
    assert persona_host.is_process_alive( 1 )
    monkeypatch.setattr( persona_host.os, "kill", lack )
    assert not persona_host.is_process_alive( 1 )


def test_the_four_setting_words_come_from_the_nested_blocks_and_never_from_rules():
    """
    Read the setting words from the nested blocks only.

    Ensures:
        - `watch` and `pressure` supply the four words
        - with the blocks absent, or a key null, the baseline words stand
        - a flat key inside `rules` is not read (Contract-9)
    """
    read   = PersonaHost.get_manifest_words
    nested = types.SimpleNamespace( watch={ "held_turn_action": "interrupt" }, rules="default",
                                    pressure={ "action": "advise", "respin_ratio": 0.01, "compaction_action": "interrupt" } )
    assert read( None, nested ) == ( "interrupt", "advise", 0.01, "interrupt" )
    flat = types.SimpleNamespace( watch=None, pressure={ "action": None },
                                  rules={ "held_turn_action": "interrupt", "pressure_action": "advise", "respin_ratio": 0.01, "compaction_action": "interrupt" } )
    assert read( None, flat ) == ( "advise", "respin", None, "none" )


def test_contract_9_the_host_reads_the_row_at_each_use_of_a_built_session( tmp_path ):
    """
    Read the rider, a session setting and the memory action from the row as it stands.

    Ensures:
        - an override written to the row after the session is built is what the session and the memory lines read next
        - cleared, the manifest's value returns, and with none there the default
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 400 * MEBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, sample = await build_memory_rig( kit, client )
            session                         = kit.host.sessions[ persona_id ]
            cards                           = []
            session.collaborators.post_card = lambda card, **context: cards.append( card[ "message" ] )
            written                         = replace( kit.host.manifests[ persona_id ], inbox={ "rider": { "append": "a" } } )
            read                            = lambda: session.get_setting_in_force( "watch.held_turn_action", "advise" )
            assert read() == "advise" and kit.host.read_rider( persona_id, written ) == { "append": "a" }
            kit.host.registry.update_row( persona_id, { "settings": { "watch.held_turn_action": "interrupt", "inbox.rider": False,
                                                                      "memory.action": "advise" } } )
            assert read() == "interrupt" and kit.host.read_rider( persona_id, written ) is None
            assert session.collaborators.get_rider() is None
            await sample( "respin" )
            assert cards[ -1 ].endswith( "its settings say advise only." ), cards
            kit.host.registry.update_row( persona_id, { "settings": {} } )
            assert read() == "advise" and kit.host.read_rider( persona_id, written ) == { "append": "a" }
            await sample( "low" ); await sample( "respin" )
            assert cards[ -1 ].endswith( "a memory line only advises." ), cards
            await kit.stop_all()
    run( go() )


@pytest.mark.parametrize( "action, second", [ ( "respin", "a memory line only advises." ), ( "advise", "its settings say advise only." ) ] )
@pytest.mark.parametrize( "manager_id", [ "77aa00bb", None ] )
def test_capacity_2_the_re_spin_line_tells_the_manager_and_the_human_under_each_action( tmp_path, action, second, manager_id ):
    """
    Tell of the re-spin line once, under the word `memory`.

    Ensures:
        - at 0.65 of an 8 GiB cap the notice's record sends nothing
        - at 0.85 the record carries `action: advise` and `level: alert`, one card is posted, and the manager when there is one gets one block that wakes
        - a later sample on the line sends nothing more
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 8 * GIBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, _ = await build_memory_rig( kit, client, { "action": action } )
            session, blocks, cards                 = kit.host.sessions[ persona_id ], [], []
            session.identity                       = replace( session.identity, manager_id=manager_id )
            session.collaborators.write_block      = lambda to, block, wakes: blocks.append( ( to, block, wakes ) )
            session.collaborators.post_card        = lambda card, **context: cards.append( card )
            async def sample_at( ratio ):
                """Ensures: one sample at `ratio` of the cap."""
                kit.cgroup_files[ f"{scope}/memory.current" ] = str( int( ratio * 8 * GIBIBYTE ) )
                await kit.host.sample_memory()
            await sample_at( 0.65 )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice" ] and blocks == [] and cards == []
            await sample_at( 0.85 ); await sample_at( 0.85 )
            assert [ ( data[ "line" ], data[ "action" ], data.get( "level" ) ) for data in watched( records ) ] == [ ( "notice", "none", None ), ( "respin", "advise", "alert" ) ]
            sentence = f"{session.identity.name}'s engine is at 85% of its 8 GiB memory cap. The kernel will not re-spin it: {second}"
            assert [ ( card[ "message" ], card[ "priority" ], card[ "type" ] ) for card in cards ] == [ ( sentence, "high", "alert" ) ]
            assert [ ( to, wakes ) for to, _, wakes in blocks ] == ( [ ( manager_id, True ) ] if manager_id else [] )
            for _, block, _ in blocks:
                head, body = block.split( "\n", 1 )
                assert re.fullmatch( rf"\[kernel \d\d:\d\d:\d\d alert memory {persona_id[ :8 ]}\]", head ) and body == sentence, block
            await kit.stop_all()
    run( go() )


def test_capacity_2_a_jump_past_both_lines_writes_both_records_at_once_the_notice_first( tmp_path ):
    """
    Write both records in the one sample that jumps past both lines.

    Ensures:
        - samples at 0.55 then 0.85 of the cap: the second writes two records, the notice first
        - a next sample at 0.85, or at 0.70, writes none
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        kit = Kit( tmp_path, use_scope=True, memory=EngineMemory( 2 * GIBIBYTE, 8 * GIBIBYTE ) )
        async with kit.client() as client:
            persona_id, scope, records, respins, _ = await build_memory_rig( kit, client )
            async def sample_at( ratio ):
                """Ensures: one sample at `ratio` of the cap."""
                kit.cgroup_files[ f"{scope}/memory.current" ] = str( int( ratio * 8 * GIBIBYTE ) )
                await kit.host.sample_memory()
            await sample_at( 0.55 )
            assert watched( records ) == []
            await sample_at( 0.85 )
            assert [ data[ "line" ] for data in watched( records ) ] == [ "notice", "respin" ]
            await sample_at( 0.85 ); await sample_at( 0.70 )
            assert len( watched( records ) ) == 2, watched( records )
            await asyncio.gather( *list( kit.host.tasks ), return_exceptions=True )
            await kit.stop_all()
    run( go() )


OPERATOR_HOLD = { "reason": "interrupted by the operator", "until": 4000000000.0, "by": "operator", "covers": "all" }


def build_socket_frame( persona_id, number, direction ):
    """Ensures: a live frame of a typed message, stamped with `direction` when given."""
    notification = { "id": f"n-lift-{number}", "job_id": persona_id, "type": "user_initiated_message", "message": "carry on", "priority": "medium" }
    if direction is not None: notification[ "direction" ] = direction
    return { "notification": notification }


LIFT_CASES = [   # hold's `by`, the message's kind, its channel, its raw direction, whether the hold is gone
    ( "operator", "voice",     "cli",     None,          True  ),
    ( "operator", "voice",     "console", None,          True  ),
    ( "operator", "voice",     "web",     "human_to_ai", True  ),
    ( "operator", "voice",     "web",     "ai_to_human", False ),
    ( "operator", "voice",     "web",     None,          False ),
    ( "operator", "dm",        None,      None,          False ),
    ( "operator", "answer",    None,      "human_to_ai", False ),
    ( "operator", "broadcast", None,      "human_to_ai", False ),
    ( "operator", "kernel",    None,      None,          False ),
    ( "persona",  "voice",     "cli",     None,          False ),
    ( "persona",  "voice",     "web",     "human_to_ai", False ),
]


@pytest.mark.parametrize( "by, kind, channel, direction, lifted", LIFT_CASES )
def test_contract_6_only_a_persons_own_words_lift_the_operators_hold( tmp_path, by, kind, channel, direction, lifted ):
    """Ensures: the host's delivery of each kind on each door lifts or keeps the hold, as ruled."""
    async def go():
        """Ensures: the clause of the enclosing test."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            hold    = { **OPERATOR_HOLD, "by": by }
            raw     = {} if direction is None else { "direction": direction }
            message = InboundMessage( persona_id, "n-1", kind, channel, "carry on", False, 1764608400.0, raw=raw,
                                      sender_name="Ada", sender_persona_id="deadbeef", message_id="n-1",
                                      thread_id="n-1", ticket_id="ask-n1", question="Carry on?", answered_by="human" )
            kit.registry.update_row( persona_id, { "hold": hold } )
            await kit.host.deliver( kit.registry.get_row( persona_id ), message )
            assert kit.registry.get_row( persona_id ).hold == ( None if lifted else hold )
            await kit.stop_all()
    run( go() )


def test_contract_6_the_hold_is_lifted_in_the_hosts_delivery_by_the_route_and_by_the_socket( tmp_path ):
    """
    Lift the operator's hold through both doors and leave it for a frame from an AI.

    Ensures:
        - a message posted to the route clears the hold
        - a socket frame stamped `ai_to_human` leaves it, and one stamped `human_to_ai` clears it
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            hold  = lambda: kit.registry.get_row( persona_id ).hold
            place = lambda: kit.registry.update_row( persona_id, { "hold": dict( OPERATOR_HOLD ) } )
            place()
            assert ( await client.post( f"/personas/{persona_id}/messages", json={ "text": "carry on" } ) ).status_code == 200
            assert hold() is None
            place()
            await deliver_frame( kit.host, persona_id, "notification_queue_update", build_socket_frame( persona_id, 1, "ai_to_human" ) )
            assert hold() == OPERATOR_HOLD
            await deliver_frame( kit.host, persona_id, "notification_queue_update", build_socket_frame( persona_id, 2, "human_to_ai" ) )
            assert hold() is None
            await kit.stop_all()
    run( go() )


def test_kernel_5_an_urgent_message_in_a_turn_of_text_interrupts_and_moves_no_crash_count( tmp_path ):
    """
    Interrupt a turn of text on an engine that exits with code 1, as AGY does.

    Ensures:
        - one `session.interrupt_exit` not forced, a relaunch on the same conversation, and the next envelope opened by the bare block
        - no `session.crashed` is written and the row's crash count stays 0
    """
    async def go():
        """Ensures: the clauses of the enclosing test."""
        kit = Kit( tmp_path, engine_environment={ "SCRIPT_EXIT_CODE": "1" } )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            records = lambda kind: read_persona_records( kit, persona_id, kind )
            await kit.host.deliver( kit.registry.get_row( persona_id ), build_message( persona_id, "busy-text please", 1 ) )
            session = kit.host.sessions[ persona_id ]
            await wait_until( lambda: any( "text_delta" in str( frame ) for frame in records( "engine.frame" ) ) )
            conversation = session.conversation_id
            urgent       = InboundMessage( persona_id, "n-urgent", "voice", "web", "!what's 2+2", True, 1764608500.0 )
            await kit.host.deliver( kit.registry.get_row( persona_id ), urgent )
            await wait_until( lambda: len( records( "engine.stdin" ) ) == 2 and session.state.value == "idle" )
            assert [ data[ "cause" ] for data in records( "session.interrupt" ) ] == [ "urgent" ]
            assert [ data[ "forced" ] for data in records( "session.interrupt_exit" ) ] == [ False ]
            assert [ data[ "conversation_id" ] for data in records( "session.respawn" ) ] == [ conversation ]
            assert "Your previous turn was interrupted by the urgent message below." in records( "engine.stdin" )[ 1 ][ "raw" ][ "message" ][ "content" ]
            assert records( "session.crashed" ) == [] and kit.registry.get_row( persona_id ).crash_count == 0
            await kit.stop_all()
    run( go() )


@pytest.mark.parametrize( "status", [ "created", "refused" ] )
def test_the_worktree_record_is_in_the_personas_own_log( tmp_path, status ):
    """Ensures: one record in the persona's log, before the launch, none in the kernel's."""
    kit = Kit( tmp_path, tree_status=status )

    async def go():
        """Ensures: one spawn, and the kinds of the persona's log."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.stop_all()
            log = read_records_newest_first( Path( kit.registry.get_row( persona_id ).log_dir ) )
            return [ record[ "kind" ] for record in reversed( list( log ) ) ], persona_id in kit.host.logs
    kinds, is_open = run( go() )
    assert kinds.count( "provision.worktree" ) == 1 and not is_open
    assert status == "refused" or kinds.index( "provision.worktree" ) < kinds.index( "session.spawned" )
    assert [ kind for kind, data in kit.records if kind == "provision.worktree" ] == []
