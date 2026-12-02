"""Fleet-2 (the spawn half), Capacity-6 and Capacity-7 on the test VM: the real AGY, started by the kernel's own `PersonaHost` through the control API.

Marked `testvm`: deselected by default (`-m "not testvm"`), run only on the manager's word, with `agy` signed in and `systemd-run --user` working.
Nothing here writes under lupin's checkout: the project is a scratch repository and the trees live under the test's own folder. No GPU is touched.
The host is the unit tests' `Kit` with the two real parts swapped in: `worktree.create_worktree` and `launch.build_launch`.

Not here, and why (reported to the manager):
  - Fleet-2's failing setup step and occupied path are the tree half, proved on scratch repositories in `test_worktree.py`; the host passes no setup commands yet.
  - Capacity-6's last clause (a 512 MB allocation in a tool call ends in `memory.events oom_kill 1`, `session.oom_killed`, the row surviving) needs two things this
    phase lacks: a tool call (the gate's shim is phase 5; the plan says no tool call before it) and the memory sampler wired into the host
    (`capacity.MemorySampler` and `report_oom_kill` exist, nothing calls them). What is proved here is the part that is ours: the engine runs inside a scope whose
    cap is 64 MiB with swap bound to zero.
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
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.persona_host import read_engine_version
from uhw_kernel.worktree import create_worktree

pytestmark = pytest.mark.testvm

CAP_BYTES       = 64 * 1024 ** 2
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


def test_capacity_6_the_engine_runs_in_a_scope_capped_at_64_mib_with_swap_bound_to_zero( tmp_path ):
    async def go():
        kit = RealKit( tmp_path, use_scope=True, memory=EngineMemory( 2 * 1024 ** 3, CAP_BYTES ) )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            spawned = [ data for kind, data in kit.session_records( persona_id ) if kind == "session.spawned" ][ 0 ]
            argv    = spawned[ "argv" ]
            assert argv[ :3 ] == [ "systemd-run", "--user", "--scope" ] and f"MemoryMax={CAP_BYTES}" in argv and "MemorySwapMax=0" in argv
            assert f"--unit=lupin-persona-{persona_id}" in argv and "--slice=lupin-personas.slice" in argv
            shown = subprocess.run( [ "systemctl", "--user", "show", f"lupin-persona-{persona_id}.scope", "-p", "MemoryMax", "-p", "MemorySwapMax" ],
                                    capture_output=True, text=True ).stdout
            assert f"MemoryMax={CAP_BYTES}" in shown and "MemorySwapMax=0" in shown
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
