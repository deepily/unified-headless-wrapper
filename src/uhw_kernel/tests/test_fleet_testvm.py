"""Fleet-2 (the spawn half), Capacity-6 and Capacity-7 on the test VM: the real AGY, started by the kernel's own `PersonaHost` through the control API.

Marked `testvm`: deselected by default (`-m "not testvm"`), run only on the manager's word, with `agy` signed in and `systemd-run --user` working.
Nothing here writes under lupin's checkout: the project is a scratch repository and the trees live under the test's own folder. No GPU is touched.
The host is the unit tests' `Kit` with the two real parts swapped in: `worktree.create_worktree` and `launch.build_launch`.

Capacity-6 is the row 198 restatement (host capacity spec, amendment of 2026-12-02), its proof restated by row 206 the same day: a cap of
384 MiB, the test's own allocator joined to the persona's scope through `systemd-run --user --scope`, the host's sampler and kill watch
running; the proof is the kernel's own `session.oom_killed`, and the test never reads the scope's `memory.events`. The negative control
runs only on a host with swap.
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
    """A Kit whose tree and launch are the real ones, on a scratch repository named `main` with one committed project file."""

    def __init__( self, tmp_path, **kwargs ):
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
        return await read_engine_version( engine )

    def create_tree( self, main, root, persona_id ):
        self.trees.append( persona_id )
        return create_worktree( main, root, persona_id )

    def build_launch( self, manifest, row, context ):
        self.launches += 1
        self.last_context = context
        return launch.build_launch( manifest, row, context )


def run_git( directory, *arguments ):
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
    async def go():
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
    """Ensures: the allocator's exit code in the shell's form: 128 plus the signal for a process ended by a signal (a kill is 137)."""
    code = subprocess.run( command, capture_output=True, text=True ).returncode
    return 128 - code if code < 0 else code


def test_capacity_6_an_allocation_past_the_384_mib_cap_is_killed_counted_and_told_and_the_row_survives( tmp_path ):
    """Rows 198 and 206 (host capacity spec, amendments of 2026-12-02): the cap is the test's, the allocation the test's own process, the sampler
    and the watch the host's; the kernel's `session.oom_killed` with `killer: cgroup`, written after the allocator began, is the proof."""
    assert shape.find_cap_fault( shape.CAP_BYTES ) is None
    async def go():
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
            def find_kill_records(): return [ data for kind, data in records[ began: ] if kind == "session.oom_killed" ]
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
    async def go():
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
