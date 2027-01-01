"""
A test VM kernel finds the stand-in checkout and the project file, with no engine.
"""
import ast
import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uhw_kernel import launch, persona_host, planning_is_prompting, worktree
from uhw_kernel.launch import build_launch
from uhw_kernel.project_file import read_project_file
from uhw_kernel.tests import pip_stand_in, signed_in_client, test_kernel_testvm
from uhw_kernel.tests.project_paths import get_source_root
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.tests.test_quota_connected import read_envelopes


def build_project( folder ):
    """Ensures: a git checkout standing for the test's copy of the project."""
    folder.mkdir( parents=True )
    ( folder / "CLAUDE.md" ).write_text( "PROJECT\n" )
    pip_stand_in.run_git( folder, "init", "-q" )
    pip_stand_in.run_git( folder, "add", "-A" )
    pip_stand_in.run_git( folder, "commit", "-q", "-m", "first" )
    return folder


def run_prelude( tmp_path, prelude, program ):
    """Ensures: the prelude and `program` in a fresh process whose home is an empty folder."""
    ( tmp_path / "home" ).mkdir( exist_ok=True )
    environment = { **os.environ, **pip_stand_in.build_stand_in( tmp_path ), "PYTHONPATH": str( get_source_root() ), "HOME": str( tmp_path / "home" ) }
    return subprocess.run( [ sys.executable, "-c", prelude + program ], env=environment, capture_output=True, text=True, timeout=60 )


def test_the_prelude_points_a_kernel_process_at_the_stand_in( tmp_path ):
    """Ensures: the tier's own launch text reads the stand-in and no home path."""
    program = ( "import os\n"
                "home = os.path.expanduser( '~' )\n"
                "commit = planning_is_prompting.read_pinned_commit( home )\n"
                "print( planning_is_prompting.read_pinned_file( home, commit, 'global/CLAUDE.md' ), end='' )\n"
                "print( os.path.join( home, persona_host.MEMENTO_ROOT ) )\n"
                "print( os.path.join( home, persona_host.CHECKOUT_FOLDER ) )" )
    done = run_prelude( tmp_path, pip_stand_in.PRELUDE, program )
    assert done.returncode == 0, done.stderr
    assert done.stdout == pip_stand_in.PINNED_FILES[ "global/CLAUDE.md" ] + str( tmp_path / pip_stand_in.FOLDER_NAME / "mementos" ) + "\n" + str( tmp_path / pip_stand_in.FOLDER_NAME / "checkout" ) + "\n"
    assert pip_stand_in.PRELUDE in signed_in_client.KERNEL_LAUNCH and os.listdir( tmp_path / "home" ) == []


@pytest.mark.parametrize( "name", [ "CHECKOUT_FOLDER", "LOCK_PATH", "MEMENTO_ROOT" ] )
def test_a_patched_name_that_is_gone_fails_the_start( tmp_path, name ):
    """Ensures: a rename cannot leave a kernel on the home's own paths."""
    remove = f"from uhw_kernel import persona_host, planning_is_prompting\ndel {'persona_host' if name == 'MEMENTO_ROOT' else 'planning_is_prompting'}.{name}\n"
    done   = run_prelude( tmp_path, remove + pip_stand_in.PRELUDE, "" )
    assert done.returncode != 0 and f"{name}: the name is gone" in done.stderr


def test_the_project_file_is_committed_once( tmp_path ):
    """Ensures: a restart adds no commit, and the origin can no longer be pushed to."""
    project = build_project( tmp_path / "project" )
    pip_stand_in.run_git( project, "remote", "add", "origin", str( tmp_path / "origin" ) )
    for _ in range( 2 ): pip_stand_in.commit_project_file( project )
    assert pip_stand_in.run_git( project, "remote", "get-url", "--push", "origin" ) == os.devnull
    assert pip_stand_in.run_git( project, "rev-list", "--count", "HEAD" ) == "2"
    assert pip_stand_in.run_git( project, "show", "HEAD:.lupin/project.yaml" ) == pip_stand_in.PROJECT_FILE.strip()


def test_a_spawn_reads_both_and_its_first_turn_is_the_stand_ins( tmp_path, monkeypatch ):
    """Ensures: the real reader, pin, tree and render, with the scripted engine."""
    monkeypatch.setattr( launch.jetski_family, "refuse_snap_binary", lambda path: None )
    variables = pip_stand_in.build_stand_in( tmp_path )
    monkeypatch.setattr( planning_is_prompting, "CHECKOUT_FOLDER", variables[ pip_stand_in.CHECKOUT_VARIABLE ] )
    monkeypatch.setattr( planning_is_prompting, "LOCK_PATH", variables[ pip_stand_in.LOCK_VARIABLE ] )
    monkeypatch.setattr( persona_host, "MEMENTO_ROOT", variables[ pip_stand_in.MEMENTO_VARIABLE ] )
    project = build_project( tmp_path / "repos" / "project" )
    pip_stand_in.commit_project_file( project )
    kit      = Kit( tmp_path, first_turn=True )
    stand_in = kit.host.build_persona_launch

    def build_persona( manifest, row, context ):
        """Ensures: the real launch and its render, with the scripted engine's line."""
        made, scripted = build_launch( manifest, row, context ), stand_in( manifest, row, context )
        made.engine_argv, made.command, made.environment = scripted.engine_argv, scripted.command, { **made.environment, **scripted.environment }
        return made
    kit.host.create_tree, kit.host.build_persona_launch = worktree.create_worktree, build_persona
    kit.host.find_main_checkout  = lambda name: project
    kit.host.read_launch_project = lambda workspace: ( read_project_file( workspace ), planning_is_prompting.read_pinned_commit( kit.host.home ) )
    kit.host.read_pinned_text    = lambda commit, path: planning_is_prompting.read_pinned_file( kit.host.home, commit, path )

    async def go():
        """Ensures: one spawn."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row, written = kit.registry.get_row( persona_id ), read_envelopes( kit, persona_id )
            await kit.stop_all()
            return row, written
    row, written = run( go() )
    assert row.spawn == { "status": "spawned" } and len( written ) == 1 and pip_stand_in.READY_SENTENCE in written[ 0 ]
    assert row.planning_is_prompting_commit == pip_stand_in.read_lock_commit( tmp_path )


@pytest.mark.parametrize( "commit, is_stand_in, is_refused", [ ( "stand-in", True, False ), ( "another", True, True ), ( "another", False, False ) ] )
def test_a_spawn_helper_refuses_a_row_that_did_not_read_the_stand_in( monkeypatch, tmp_path, commit, is_stand_in, is_refused ):
    """
    Verify the engine tests' shared helper checks the commit the launch recorded.

    Ensures:
        - the commit of a stand-in built in another folder passes, another commit fails, and neither is read with `is_stand_in` False

    Raises:
        - AssertionError when the helper accepts or refuses the wrong row
    """
    if commit == "stand-in": commit = pip_stand_in.read_lock_commit( tmp_path )
    row = { "persona_id": "aaaa0001", "spawn": { "status": "spawned" }, "log_dir": str( tmp_path ), "state": "idle", "planning_is_prompting_commit": commit }
    monkeypatch.setattr( test_kernel_testvm, "read_envelopes", lambda folder: [ { "kind": "engine.frame", "data": { "event_kind": "result" } } ] )
    monkeypatch.setattr( test_kernel_testvm, "run_command", lambda *words: ( 0, json.dumps( { "rows": [ row ] } ), "" ) )
    with pytest.raises( AssertionError, match="did not read the stand-in" ) if is_refused else contextlib.nullcontext():
        assert test_kernel_testvm.wait_for_first_turn( row, is_stand_in=is_stand_in ) == row


def list_unit_spawns():
    """Ensures: ( file, line, says no stand-in ) of each spawn helper call under the unit."""
    found = []
    for path in sorted( Path( __file__ ).parent.glob( "test_*_testvm.py" ) ):
        for function in ast.parse( path.read_text( encoding="utf-8" ) ).body:
            if not isinstance( function, ast.FunctionDef ): continue
            calls = [ node for node in ast.walk( function ) if isinstance( node, ast.Call ) and isinstance( node.func, ast.Name ) ]
            if not any( call.func.id in ( "run_kernel_under_its_unit", "install_unit" ) for call in calls ): continue
            for call in calls:
                if call.func.id not in ( "spawn_the_chief_of_staff", "wait_for_first_turn" ): continue
                said = any( word.arg == "is_stand_in" and isinstance( word.value, ast.Constant ) and word.value.value is False for word in call.keywords )
                found.append( ( path.name, call.lineno, said ) )
    return found


def test_no_spawn_under_the_kernels_unit_expects_the_stand_in():
    """Ensures: a unit kernel cannot be handed the stand-in, so each such spawn says so."""
    found = list_unit_spawns()
    assert found and [ ( name, line ) for name, line, said in found if not said ] == []
