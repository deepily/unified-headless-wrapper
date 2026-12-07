"""
Test VM integration tests for real AGY spawn, memory-cap kills, and dismissal.

Tests are marked `testvm` (deselected by default) and require a signed-in `agy` binary and working `systemd-run --user`. They run `Kit` with real `worktree.create_worktree` and `launch.build_launch` on a scratch repository. Nothing writes under lupin's checkout or touches a GPU. The memory-cap test joins an allocator to a 384 MiB scope via `systemd-run --user --scope` and verifies `session.oom_killed` without reading `memory.events`. Its negative control runs only on a host with swap.
"""
import asyncio
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from uhw_kernel import launch
from uhw_kernel.config.configuration_tables import EngineMemory
from uhw_kernel.tests import memory_kill_test_shape as shape
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.persona_host import REAL_KILL_COUNTER_CALLS, read_engine_version
from uhw_kernel.worktree import create_worktree

pytestmark = pytest.mark.testvm

PRODUCTION_STOP = dict( tick_seconds=0.5, stop_term_seconds=10, stop_kill_seconds=5 )
ENGINE_WORDS    = ( "agy", "jetski", "antigravity", "gemini" )


class RealKit( Kit ):
    """
    Kit using real worktree creation and launch on a scratch git repository.

    Initializes a scratch repository named `main` with one committed `project.yaml` file.
    """

    def __init__( self, tmp_path, **kwargs ):
        """
        Initialize the test harness with a git repository and real host cgroup access.

        Requires:
            - The `agy` executable is available on the test VM path.
            - `tmp_path` is a writable directory without an existing `main` entry.

        Ensures:
            - A git repository exists at `tmp_path / "main"` with an initial `project.yaml` commit.
            - The superclass is initialized with `PRODUCTION_STOP` timing.
            - The host reads real `/proc` and `/sys/fs/cgroup` files and watches real `memory.events`.

        Raises:
            - AssertionError when `agy` is not found on the test VM path.
            - subprocess.CalledProcessError when a git command fails.
        """
        assert shutil.which( "agy" ) is not None, "agy is not on the path of the test VM"
        main = tmp_path / "main"
        main.mkdir()
        for command in ( [ "init", "-q" ], [ "config", "user.email", "uhw@example.org" ], [ "config", "user.name", "uhw" ] ):
            subprocess.run( [ "git", "-C", str( main ), *command ], check=True )
        ( main / "project.yaml" ).write_text( "name: scratch\n" )
        subprocess.run( [ "git", "-C", str( main ), "add", "project.yaml" ], check=True )
        subprocess.run( [ "git", "-C", str( main ), "commit", "-q", "-m", "project file" ], check=True )
        super().__init__( tmp_path, timing=PRODUCTION_STOP, **kwargs )
        self.host.read_cgroup_file   = None                                # the real files under /proc and /sys/fs/cgroup
        self.host.kill_counter_calls = REAL_KILL_COUNTER_CALLS             # and the kill watch on the real `memory.events`

    def session_records( self, persona_id ):
        """Ensures: ( kind, data ) of every record in the persona's own log so far, oldest first."""
        records = []
        for segment in sorted( ( Path( self.host.get_persona_directory( persona_id ) ) / "log" ).glob( "*.jsonl" ) ):
            for line in segment.read_text( encoding="utf-8" ).splitlines():
                envelope = json.loads( line )
                records.append( ( envelope[ "kind" ], envelope[ "data" ] ) )
        return records

    async def read_version( self, engine ):
        """
        Return the version reported by the given engine.

        Requires:
            - engine is an engine object accepted by read_engine_version.

        Ensures:
            - returns the value returned by read_engine_version(engine).

        Raises:
            - propagates any exception raised by read_engine_version.
        """
        return await read_engine_version( engine )

    def create_tree( self, main, root, persona_id ):
        """
        Record a persona ID and create its worktree.

        Ensures:
            - appends `persona_id` to `self.trees`
            - returns the result of `create_worktree(main, root, persona_id)`

        Raises:
            - nothing
        """
        self.trees.append( persona_id )
        return create_worktree( main, root, persona_id )

    def build_launch( self, manifest, row, context ):
        """
        Record the launch call and delegate to launch.build_launch.

        Ensures:
            - Increments self.launches by one.
            - Stores context in self.last_context.
            - Returns the result of launch.build_launch(manifest, row, context).

        Raises:
            - nothing
        """
        self.launches += 1
        self.last_context = context
        return launch.build_launch( manifest, row, context )


def run_git( directory, *arguments ):
    """
    Run a git command in the given directory and return its standard output.

    Requires:
        - directory points to an existing directory for git -C.
        - git is available on the executable search path.

    Ensures:
        - Returns the decoded standard output of the command as a string.

    Raises:
        - subprocess.CalledProcessError when the git command exits with a non-zero status.
        - OSError when the git executable cannot be started.
    """
    return subprocess.run( [ "git", "-C", str( directory ), *arguments ], capture_output=True, text=True, check=True ).stdout


def list_descendants( process_id ):
    """Ensures: ( pid, command line ) of every process below the one given, from `ps`."""
    table    = [ line.split( None, 2 ) for line in subprocess.run( [ "ps", "-eo", "pid=,ppid=,args=" ], capture_output=True, text=True ).stdout.splitlines() ]
    children = {}
    for pid, parent, command in table: children.setdefault( int( parent ), [] ).append( ( int( pid ), command ) )
    found, queue = [], [ process_id ]
    while queue:
        for pid, command in children.get( queue.pop(), [] ):
            found.append( ( pid, command ) )
            queue.append( pid )
    return found


def test_fleet_2_a_spawn_makes_a_detached_locked_tree_leaves_the_main_checkout_alone_and_ends_idle_on_the_real_engine( tmp_path ):
    """
    Verify real-engine spawn creates a detached locked worktree and leaves main untouched.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - The spawned persona ends idle with status spawned and a resolved workspace path.
        - The worktree is detached, locked with the persona ID, and contains project.yaml.
        - The main checkout status and HEAD remain unchanged, and all personas stop.

    Raises:
        - AssertionError when any registry, worktree, or main checkout check fails.
    """
    async def go():
        """
        Spawn a persona and verify its detached, locked git worktree.

        Requires:
            - tmp_path contains a main git repository.

        Ensures:
            - Registry row records idle state, spawned status, and resolved worktree path.
            - Worktree is detached, locked to the persona, and contains project.yaml.
            - Main repository status and HEAD remain unchanged, and all personas are stopped.

        Raises:
            - AssertionError when any registry, worktree, or repository check fails.
        """
        kit    = RealKit( tmp_path )
        before = ( run_git( tmp_path / "main", "status", "--porcelain" ), run_git( tmp_path / "main", "rev-parse", "HEAD" ) )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row  = kit.registry.get_row( persona_id )
            tree = tmp_path / "trees" / "main" / persona_id
            assert row.state == "idle" and row.spawn == { "status": "spawned" } and row.workspace == str( tree.resolve() ) and tree.is_dir()
            listing = run_git( tmp_path / "main", "worktree", "list", "--porcelain" )
            block   = [ part for part in listing.split( "\n\n" ) if f"worktree {tree.resolve()}" in part ][ 0 ]
            assert "detached" in block and f"locked lupin-persona:{persona_id}" in block
            assert before == ( run_git( tmp_path / "main", "status", "--porcelain" ), run_git( tmp_path / "main", "rev-parse", "HEAD" ) )
            assert ( tree / "project.yaml" ).is_file()
            await kit.stop_all()
    run( go() )


def read_swap_total_bytes():
    """Ensures: the host's SwapTotal from /proc/meminfo, in bytes."""
    for line in Path( "/proc/meminfo" ).read_text().splitlines():
        if line.startswith( "SwapTotal:" ): return int( line.split()[ 1 ] ) * 1024
    return 0


def run_allocator( command ):
    """
    Run the allocator command and return its shell-style exit code.

    Ensures:
        - Returns 128 plus the signal number when ended by a signal, such as 137 for a kill.
        - Returns the process exit code otherwise.

    Raises:
        - nothing
    """
    code = subprocess.run( command, capture_output=True, text=True ).returncode
    return 128 - code if code < 0 else code


def test_capacity_6_an_allocation_past_the_384_mib_cap_is_killed_counted_and_told_and_the_row_survives( tmp_path ):
    """
    Verify that exceeding a persona's memory cap triggers a cgroup OOM kill and record.

    The test sets the memory cap and runs its own allocator process inside the persona scope. The host runs the memory sampler and watch. A `session.oom_killed` record with `killer: cgroup`, written after the allocator starts, proves the kill.

    Requires:
        - `tmp_path` is a writable temporary directory for the test kit.
        - The host supports `systemd-run --user --scope` and passes `shape.find_cap_fault`.

    Ensures:
        - The persona scope enforces `MemoryMax` and `MemorySwapMax=0`.
        - The allocator is killed, a `session.oom_killed` record is written, and the registry row survives.
        - On hosts with swap, an unbounded-swap control allocation completes with exit code 0.

    Raises:
        - AssertionError when any scope, kill-record, registry, or negative-control check fails.
    """
    assert shape.find_cap_fault( shape.CAP_BYTES ) is None
    async def go():
        """
        Verify cgroup memory cap, OOM kill recording, and swap control on a scoped persona.

        Spawns a scoped persona, allocates past its memory cap, and waits for an OOM kill record. Runs an uncapped-swap negative control when host swap allows.

        Requires:
            - `tmp_path` and `shape` are bound in the enclosing scope.
            - `systemd` user scopes are available on the host.

        Ensures:
            - The persona scope enforces `MemoryMax` and `MemorySwapMax=0`.
            - The memory sampler records a `session.oom_killed` event after the allocator exceeds the cap.
            - All kit resources are stopped before returning.

        Raises:
            - AssertionError when scope limits, OOM kill proof, registry state, or the negative control fails.
        """
        kit = RealKit( tmp_path, use_scope=True, memory=EngineMemory( 2 * 1024 ** 3, shape.CAP_BYTES ) )
        records, write = [], kit.host.write_persona_record
        kit.host.write_persona_record = lambda pid, kind, data: ( records.append( ( kind, data ) ), write( pid, kind, data ) )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row     = kit.registry.get_row( persona_id )
            spawned = [ data for kind, data in kit.session_records( persona_id ) if kind == "session.spawned" ][ 0 ]
            assert row.state == "idle" and row.capped is True and row.cgroup_path.endswith( f"/lupin-persona-{persona_id}.scope" ), row
            assert f"MemoryMax={shape.CAP_BYTES}" in spawned[ "argv" ] and "MemorySwapMax=0" in spawned[ "argv" ]
            shown = subprocess.run( [ "systemctl", "--user", "show", f"lupin-persona-{persona_id}.scope", "-p", "MemoryMax", "-p", "MemorySwapMax" ],
                                    capture_output=True, text=True ).stdout
            assert f"MemoryMax={shape.CAP_BYTES}" in shown and "MemorySwapMax=0" in shown
            stop    = asyncio.Event()
            sampler = asyncio.create_task( kit.host.run_memory_sampler( stop ) )
            await asyncio.sleep( 1 )                                              # the first pass has read the scope before the allocation
            began     = len( records )                                            # the records written after the allocator began
            started   = time.monotonic()
            exit_code = await asyncio.to_thread( run_allocator, shape.build_allocator_command( f"capacity-6-allocator-{persona_id}", row.cgroup_path ) )
            seconds   = kit.host.state.values[ "kernel host memory sample seconds" ]
            deadline  = started + shape.RECORD_WAIT_PASSES * seconds
            def find_kill_records():
                """
                Return payloads of `session.oom_killed` records captured since `began`.

                Ensures:
                    - Returns a list of `data` elements from `records[began:]` whose `kind` is `"session.oom_killed"`.

                Raises:
                    - nothing
                """
                return [ data for kind, data in records[ began: ] if kind == "session.oom_killed" ]
            while time.monotonic() < deadline and not find_kill_records(): await asyncio.sleep( 0.1 )
            told_after = time.monotonic() - started
            stop.set()
            await sampler
            kill_records = find_kill_records()
            print( f"allocator exit {exit_code}; session.oom_killed records {kill_records}; first within {told_after:.2f} s of the allocator's start" )
            assert shape.is_kill_proved( exit_code, kill_records ), ( exit_code, kill_records, f"none within {shape.RECORD_WAIT_PASSES} sampler passes" )
            assert kit.registry.get_row( persona_id ) is not None
            swap = read_swap_total_bytes()
            if shape.is_control_applicable( swap ):
                control = [ "systemd-run", "--user", "--scope", "--quiet", "--collect", "-p", f"MemoryMax={shape.CAP_BYTES}", "--", "python3", "-c",
                            "import sys\nblock = bytearray( int( sys.argv[ 1 ] ) )\nfor offset in range( 0, len( block ), 4096 ): block[ offset ] = 1", str( shape.ALLOCATION_BYTES ) ]
                assert run_allocator( control ) == 0, "the negative control: with no swap bound the allocation should survive on a host with swap"
            else:
                print( shape.describe_control_not_applicable( swap ) )
            await kit.stop_all()
    run( go() )


def test_capacity_7_the_engine_has_no_engine_like_child_and_a_dismissal_stops_it_within_the_stop_grace( tmp_path ):
    """
    Verify a spawned engine has no engine-like children and stops within the stop grace.

    Spawns a persona with RealKit, waits two seconds, and checks descendant processes. Then deletes the persona and verifies closure timing and process exit.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - No descendant process of the engine matches `ENGINE_WORDS`.
        - Deleting the persona closes it within the configured stop grace plus two seconds.
        - The engine process exits or enters the zombie state after dismissal.

    Raises:
        - AssertionError when any check fails.
    """
    async def go():
        """
        Spawn a persona, verify no engine-like child processes exist, and verify clean shutdown.

        Uses RealKit against tmp_path to spawn a persona and wait two seconds for any relaunch children. Deletes the persona and checks that it closes within the production stop budget.

        Requires:
            - tmp_path is a writable directory available in the enclosing scope.

        Ensures:
            - The spawned persona has a live PID with no engine-like descendant processes.
            - Deleting the persona returns HTTP 202 and transitions its registry state to closed.
            - The process exits or becomes a zombie within the production stop timeout plus two seconds.

        Raises:
            - AssertionError when any process, state, HTTP status, or timing check fails.
        """
        kit = RealKit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            pid = kit.registry.get_row( persona_id ).process_id
            assert pid is not None
            await asyncio.sleep( 2.0 )                                           # a relaunch child, if the engine makes one, is there by now
            engine_like = [ ( child, command ) for child, command in list_descendants( pid ) if any( word in command.lower() for word in ENGINE_WORDS ) ]
            assert engine_like == [], f"the engine has engine-like children: {engine_like}"
            began = time.monotonic()
            assert ( await client.delete( f"/personas/{persona_id}" ) ).status_code == 202
            await kit.finish()
            elapsed = time.monotonic() - began
            assert kit.registry.get_row( persona_id ).state == "closed"
            assert elapsed < PRODUCTION_STOP[ "stop_term_seconds" ] + PRODUCTION_STOP[ "stop_kill_seconds" ] + 2
            assert not Path( f"/proc/{pid}" ).exists() or "Z" in Path( f"/proc/{pid}/stat" ).read_text().split( ")" )[ -1 ][ :3 ]
    run( go() )
