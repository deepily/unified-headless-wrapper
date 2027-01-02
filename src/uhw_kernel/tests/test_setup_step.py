"""
The setup step of a spawn and the refusals before it (AK2, AK5). The box is a stand-in.
"""
import asyncio
import json
import os
import signal
import time
import types
from pathlib import Path

import pytest

from uhw_kernel import deferred_wake, rendered_places, session as session_module, worktree
from uhw_kernel.launch import LaunchRefused
from uhw_kernel.planning_is_prompting import LOCK_PATH, PinError
from uhw_kernel.project_file import ProjectFile, read_project_file
from uhw_kernel.tests.start_support import build_linked_worktree
from uhw_kernel.tests.test_launch_box import FakeAdmission
from uhw_kernel.tests.test_persona_host import Kit, run, read_persona_records
from uhw_kernel.tests.test_project_file import ODD_DOCUMENTS, build_odd_file
from uhw_kernel.tests.test_session import Harness, finish

GOOD = 'prefix: "[T]"\nhistory_file: history.md\ntodo_file: TODO.md\n'


def build_kit( tmp_path, text=None, commands=(), box=None, pin_fault=None ):
    """
    Ensures: returns a `Kit` whose new tree holds `text`, read by the real reader.

    With no `text` the file names `commands`. `box` is every launch's box.
    `kit.boxes` counts the boxes built and `kit.tree` is the tree's path.
    """
    kit = Kit( tmp_path )
    create = kit.create_tree

    def create_tree( main, root, persona_id ):
        """Ensures: the stand-in tree, with the project file written."""
        tree = create( main, root, persona_id )
        folder = tmp_path / "trees" / "main" / persona_id / ".lupin"
        folder.mkdir()
        if text != "": ( folder / "project.yaml" ).write_text( text if text is not None else GOOD + f"worktree_setup: {json.dumps( list( commands ) )}\n" )
        kit.tree = folder.parent
        return tree

    def read_launch_project( workspace ):
        """Ensures: the real file; the pin is a stand-in."""
        if pin_fault is not None: raise PinError( pin_fault )
        return read_project_file( workspace ), "b" * 40

    def build_box( row, main_checkout ):
        """Ensures: the box, counted."""
        kit.boxes += 1
        return box

    kit.boxes = 0
    kit.host.create_tree, kit.host.read_launch_project, kit.host.build_box = create_tree, read_launch_project, build_box
    return kit


def spawn( kit ):
    """Ensures: returns ( the row after provisioning, the persona id ) and stops the sessions."""
    async def go():
        """Ensures: one spawn."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            await kit.stop_all()
            return row, persona_id
    return run( go() )


def read_setup( kit ):
    """Ensures: the steps of the one `provision.worktree` record."""
    steps = [ data[ "setup" ] for row in kit.registry.list_rows() if row.log_dir for data in read_persona_records( kit, row.persona_id, "provision.worktree" ) ]
    assert len( steps ) == 1
    return steps[ 0 ]


def read_cards( kit ):
    """Ensures: the cards' words."""
    return [ card[ "message" ] for card in kit.cards ]


def wrap( line ):
    """Ensures: a box that runs the command as it stands."""
    return list( line )


# ---------------------------------------------------------------- AK2 at the spawn


@pytest.mark.parametrize( "text, fault", [
    ( "",                                               "missing" ),
    ( "prefix: x\ntodo_file: t\n",                      "history_file: required" ),
    ( GOOD.replace( "history.md", "/a" ),               "history_file: must be relative to the repository, not an absolute path" ),
    ( GOOD.replace( "history.md", "../a" ),             "history_file: must not climb out of the repository with '..'" ),
    ( GOOD + "extra: 1\n",                              "extra: not a key of the project file" ),
    ( GOOD + "skill_groups: [ x ]\n",                   "skill_groups: must be a list of names among session, planning, doing, talking" ),
    ( GOOD + "worktree_setup: x\n",                     "worktree_setup: must be a list of commands, each a non-blank string" ),
] )
def test_each_fault_of_the_file_fails_the_spawn_before_any_process( tmp_path, text, fault ):
    """Ensures: `configuration` with file and fault; nothing launched, no box built."""
    kit = build_kit( tmp_path, text=text )
    row, persona_id = spawn( kit )
    assert row.spawn == { "status": "failed", "reason": "configuration",
                          "detail": f"the launch is refused: {kit.tree}/.lupin/project.yaml: {fault}" }
    assert kit.launches == 0 and kit.boxes == 0 and row.process_id is None and read_setup( kit ) == []


def test_a_fault_of_the_pinned_checkout_fails_the_spawn( tmp_path ):
    """Ensures: `configuration` with what is wrong with the pin."""
    kit = build_kit( tmp_path, pin_fault="no planning-is-prompting lock at /x" )
    row, _ = spawn( kit )
    assert ( row.spawn[ "reason" ], row.spawn[ "detail" ] ) == ( "configuration", "the launch is refused: no planning-is-prompting lock at /x" )
    assert kit.launches == 0


def test_the_hosts_own_reader_needs_the_file_and_the_lock( tmp_path ):
    """Ensures: by default the file is read from the workspace and the lock from the home."""
    kit = Kit( tmp_path )
    from uhw_kernel.persona_host import PersonaHost
    real = PersonaHost( kit.host.state, kit.host.context, kit.host.home, kit.write_record, kit.cards.append, use_scope=False )
    ( tmp_path / "tree" / ".lupin" ).mkdir( parents=True )
    ( tmp_path / "tree" / ".lupin" / "project.yaml" ).write_text( GOOD )
    with pytest.raises( PinError, match=str( LOCK_PATH ) ): real.read_launch_project( str( tmp_path / "tree" ) )


@pytest.mark.parametrize( "trial", [ False, True ] )
def test_a_launch_is_refused_before_anything_is_built_but_a_trial_has_no_project( tmp_path, trial ):
    """Ensures: every launch checks; a vetting trial is not checked."""
    import types
    kit = build_kit( tmp_path, pin_fault="no lock" )
    row = types.SimpleNamespace( trial=trial, workspace="/w" )
    if trial: assert kit.host.check_launch_project( row ) is None
    else:
        with pytest.raises( LaunchRefused ): kit.host.build_launch_with_files( None, row, None )
    assert kit.launches == 0


def test_at_a_later_launch_the_persona_is_advised_left_idle_and_not_held( tmp_path ):
    """Ensures: the deferral with no settings key; the next launch may try again."""
    def refuse( conversation ):
        """Ensures: the project file refuses the launch."""
        raise LaunchRefused( "configuration", "the launch is refused: /w/.lupin/project.yaml: missing" )
    async def go():
        """Ensures: one launch of an existing persona."""
        harness = Harness( tmp_path, is_new=False )
        harness.session.collaborators.build_launch = refuse
        assert await harness.session.start() == "refused"
        assert harness.session.state.value == "idle" and not harness.session.launch_blocked
        assert harness.log.of( "session.resume_deferred" ) == [ { "reason": "configuration" } ]
        advice = deferred_wake.build_project_deferral_advice( harness.session.identity.name, "the launch is refused: /w/.lupin/project.yaml: missing" )
        assert any( advice.body in block for _, block, _ in harness.blocks )
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- AK5


def test_with_the_box_off_the_commands_run_at_the_spawn_in_the_tree( tmp_path ):
    """Ensures: each runs in a shell in the worktree; the record holds every exit code."""
    kit = build_kit( tmp_path, commands=[ "echo a > ran.txt", "exit 3", "touch third" ] )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" }
    assert read_setup( kit ) == [ { "command": "echo a > ran.txt", "exit_code": 0 }, { "command": "exit 3", "exit_code": 3 }, { "command": "touch third", "exit_code": 0 } ]
    assert ( kit.tree / "ran.txt" ).exists() and ( kit.tree / "third" ).exists()


def test_a_failed_step_is_spoken_once_and_the_persona_starts( tmp_path ):
    """Ensures: the ruled sentence, for the failed step alone."""
    kit = build_kit( tmp_path, commands=[ "true", "exit 1" ] )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" }
    spoken = [ words for words in read_cards( kit ) if "worktree setup" in words ]
    assert len( spoken ) == 1 and spoken[ 0 ].endswith( "'s worktree setup failed at step 2 of 2; the persona was started without it." )


def test_the_commands_go_through_the_box_and_one_box_serves_the_spawn( tmp_path ):
    """Ensures: `sh -c` is boxed, only the boxed words run, and one box serves step and launch."""
    boxed = []
    def box( line ):
        """Ensures: the line, with a mark in front that the command can see."""
        boxed.append( list( line ) )
        return [ "env", "BOXED=1", *line ]
    kit = build_kit( tmp_path, commands=[ 'echo "$BOXED" > mark' ], box=box )
    seen = []
    build = kit.host.build_persona_launch
    kit.host.build_persona_launch = lambda manifest, row, context: seen.append( context.box ) or build( manifest, row, context )
    spawn( kit )
    assert boxed == [ [ "sh", "-c", "true" ], [ "sh", "-c", 'echo "$BOXED" > mark' ] ]
    assert ( kit.tree / "mark" ).read_text() == "1\n" and kit.boxes == 1 and seen == [ box ]


def test_a_command_the_box_refuses_is_a_failed_step_and_the_spawn_goes_on( tmp_path ):
    """Ensures: `exit_code` null with the reason, and the command not run (not ruled)."""
    def box( line ):
        """Ensures: refuses the one command."""
        if "forbidden" in line[ -1 ]: raise RuntimeError( "not in\nthe box" )
        return list( line )
    kit = build_kit( tmp_path, commands=[ "touch forbidden", "true" ], box=box )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" } and not ( kit.tree / "forbidden" ).exists()
    assert read_setup( kit ) == [ { "command": "touch forbidden", "exit_code": None, "refused": "not in the box" }, { "command": "true", "exit_code": 0 } ]
    assert any( "failed at step 1 of 2" in words for words in read_cards( kit ) )


def test_a_box_that_cannot_be_built_fails_the_spawn_before_any_command( tmp_path ):
    """Ensures: the box's own word, no command run and nothing launched (not ruled)."""
    def box( line ):
        """Ensures: refuses every line."""
        raise RuntimeError( "no bubblewrap" )
    kit = build_kit( tmp_path, commands=[ "touch ran.txt" ], box=box )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "failed", "reason": "box_refused" }
    assert not ( kit.tree / "ran.txt" ).exists() and read_setup( kit ) == [] and kit.launches == 0


def test_the_commands_run_at_the_spawn_and_not_at_a_later_launch( tmp_path ):
    """Ensures: a second launch of the same persona runs nothing."""
    kit = build_kit( tmp_path, commands=[ "echo x >> count" ] )

    async def go():
        """Ensures: a spawn and one more launch."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.stop_all()
            row = kit.registry.get_row( persona_id )
            session = await kit.host.build_session( row, kit.host.manifests[ persona_id ], is_new=False, conversation_id=row.conversation_id )
            assert await session.start() == "started"
            await kit.stop_all()
    run( go() )
    assert ( kit.tree / "count" ).read_text() == "x\n" and kit.boxes == 2 and len( read_setup( kit ) ) == 1


def test_a_refused_tree_still_writes_its_record( tmp_path ):
    """Ensures: the refused-tree path keeps its own write."""
    kit = Kit( tmp_path, tree_status="refused" )
    row, _ = spawn( kit )
    assert row.spawn[ "reason" ] == "worktree_refused" and read_setup( kit ) == []


# ---------------------------------------------------------------- the five places before the setup box


@pytest.mark.parametrize( "setting", [ True, False ] )
def test_the_five_places_stand_when_the_first_command_runs( tmp_path, setting ):
    """Ensures: one order with the box on and off."""
    kit = build_kit( tmp_path, commands=[ "ls -d .agents AGENTS.md .agent _agents _agent > seen" ], box=wrap if setting else None )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" } and read_setup( kit )[ 0 ][ "exit_code" ] == 0


def test_on_the_real_box_the_setup_line_holds_each_place_read_only( home_folder, monkeypatch ):
    """Ensures: the spawn is not refused and the setup command's line holds the five places."""
    box_line = pytest.importorskip( "uhw_trust_gate.box_line" )
    monkeypatch.setattr( box_line.Host, "find_program", lambda self, name: f"/usr/bin/{name}" )
    kit = build_kit( home_folder, commands=[ "true" ] )
    del kit.host.build_box                                                  # the host's own, on the real `build_boxed_line`
    kit.host.state.admission_reader = FakeAdmission( True )
    ( home_folder / "other" ).mkdir()
    kit.host.state.admission_reader.configuration = Kit( home_folder / "other" ).host.state.admission_reader.configuration
    kit.host.state.connection.key_file            = "~/.lupin/keys/kernel"
    for name in ( "home/.gemini/antigravity-cli", "home/.gemini/config" ): ( home_folder / name ).mkdir( parents=True, exist_ok=True )
    create = kit.host.create_tree

    def create_linked_tree( main, root, persona_id ):
        """Ensures: the tree is a real worktree, whose git entry the box confirms."""
        build_linked_worktree( main, Path( root ) / "main" / persona_id )
        return create( main, root, persona_id )
    kit.host.create_tree = create_linked_tree
    lines, start = [], asyncio.create_subprocess_exec

    async def record( *words, **options ):
        """Ensures: a boxed line is kept and not run; anything else starts as it would."""
        if not any( os.path.basename( word ) == "bwrap" for word in words ): return await start( *words, **options )
        lines.append( list( words ) )
        return await start( "true" )
    monkeypatch.setattr( asyncio, "create_subprocess_exec", record )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" } and read_setup( kit ) == [ { "command": "true", "exit_code": 0 } ]
    assert len( lines ) == 1 and lines[ 0 ][ -3: ] == [ "sh", "-c", "true" ]
    assert ( Path( kit.host.home ) / ".gemini" / "config" / "projects" ).is_dir()          # the kernel made it; no list here does
    for place in rendered_places.list_rendered_places( str( kit.tree ) ):
        assert [ "--ro-bind", place, place ] == lines[ 0 ][ lines[ 0 ].index( place ) - 1 : lines[ 0 ].index( place ) + 2 ], place


def test_a_refused_render_fails_the_spawn_before_any_command( tmp_path ):
    """Ensures: `protected_folder_refused`, no command run, no box asked."""
    kit = build_kit( tmp_path, commands=[ "touch ran.txt" ], box=wrap )
    create = kit.host.create_tree

    def create_tree( main, root, persona_id ):
        """Ensures: the tree's `.agents` is a link."""
        tree = create( main, root, persona_id )
        ( kit.tree / ".agents" ).symlink_to( tmp_path )
        return tree
    kit.host.create_tree = create_tree
    row, _ = spawn( kit )
    assert row.spawn == { "status": "failed", "reason": "protected_folder_refused" }
    assert not ( kit.tree / "ran.txt" ).exists() and kit.boxes == 0 and kit.launches == 0


@pytest.mark.parametrize( "kind", [ "link", "file" ] )
@pytest.mark.parametrize( "setting", [ True, False ] )
def test_a_link_or_a_file_at_the_engines_projects_folder_fails_no_spawn_of_the_kernels( tmp_path, kind, setting ):
    """Ensures: the setup command runs, box on and off; the box judges the name."""
    kit      = build_kit( tmp_path, commands=[ "touch ran.txt" ], box=wrap if setting else None )
    projects = Path( kit.host.home ) / ".gemini" / "config" / "projects"
    projects.parent.mkdir( parents=True, exist_ok=True )
    if kind == "link": projects.symlink_to( tmp_path )
    else: projects.write_text( "" )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" } and ( kit.tree / "ran.txt" ).exists()
    assert projects.is_symlink() == ( kind == "link" )


# ---------------------------------------------------------------- the commands off the event loop


WAIT_FOR_GO = "for i in $(seq 250); do [ -e ../go ] && exit 0; sleep 0.02; done; exit 9"


def test_a_command_that_waits_holds_its_own_spawn_alone( tmp_path ):
    """Ensures: a second persona is spawned while the first's command waits."""
    kit = build_kit( tmp_path, commands=[ WAIT_FOR_GO ] )

    async def go():
        """Ensures: the second spawn ends before the first's command may."""
        async with kit.client() as client:
            first = await kit.spawn( client )
            await asyncio.sleep( 0.1 )
            kit.host.read_launch_project = lambda workspace: ( ProjectFile( "[T]", "h", "t" ), "b" * 40 )
            second = await kit.spawn( client )
            for _ in range( 200 ):
                if kit.registry.get_row( second ).state == "idle": break
                await asyncio.sleep( 0.02 )
            states = ( kit.registry.get_row( first ).state, kit.registry.get_row( second ).state )
            ( tmp_path / "trees" / "main" / "go" ).touch()
            await kit.finish()
            await kit.stop_all()
            return states
    assert run( go() ) == ( "provisioning", "idle" )
    assert [ step[ "exit_code" ] for steps in read_setups( kit ) for step in steps ] == [ 0 ]     # the first alone has a command


def read_setups( kit ):
    """Ensures: the steps of every `provision.worktree` record."""
    return [ data[ "setup" ] for row in kit.registry.list_rows() if row.log_dir for data in read_persona_records( kit, row.persona_id, "provision.worktree" ) ]


def test_a_persona_dismissed_while_its_setup_runs_is_not_launched( tmp_path ):
    """Ensures: the row stays closed and no engine starts."""
    kit = build_kit( tmp_path, commands=[ WAIT_FOR_GO ] )

    async def go():
        """Ensures: a dismissal during the command."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await asyncio.sleep( 0.1 )
            reply = await client.delete( f"/personas/{persona_id}" )
            assert reply.status_code == 202, reply.text
            for _ in range( 200 ):
                if kit.registry.get_row( persona_id ).state == "closed": break
                await asyncio.sleep( 0.02 )
            ( tmp_path / "trees" / "main" / "go" ).touch()
            await kit.finish()
            return kit.registry.get_row( persona_id )
    row = run( go() )
    assert row.state == "closed" and row.process_id is None and kit.launches == 0


def test_a_cancelled_wait_kills_the_command_and_its_children( tmp_path ):
    """Ensures: nothing of the kernel's setup process outlives a cancelled spawn."""
    async def go():
        """Ensures: returns the child's process id after the cancel."""
        task = asyncio.create_task( worktree.run_setup_commands( str( tmp_path ), [ "sleep 30 & echo $! > child; wait" ] ) )
        for _ in range( 200 ):
            if ( tmp_path / "child" ).exists() and ( tmp_path / "child" ).read_text().strip(): break
            await asyncio.sleep( 0.02 )
        task.cancel()
        with pytest.raises( asyncio.CancelledError ): await task
        child = int( ( tmp_path / "child" ).read_text() )
        for _ in range( 200 ):
            try: os.kill( child, 0 )
            except ProcessLookupError: return True
            await asyncio.sleep( 0.02 )
        return False
    assert run( go() )


# ---------------------------------------------------------------- the limit, input, a child left behind, the stop


def read_alive( path ):
    """Ensures: False once the process in `path` is gone or a zombie, True after two seconds."""
    child = int( path.read_text() )
    for _ in range( 100 ):
        try:
            with open( f"/proc/{child}/stat" ) as handle:
                if handle.read().rsplit( ")", 1 )[ 1 ].split()[ 0 ] == "Z": return False
        except ( FileNotFoundError, ProcessLookupError ): return False
        time.sleep( 0.02 )
    return True


def test_a_command_past_the_limit_is_a_failed_step_and_its_group_is_killed( tmp_path ):
    """Ensures: the step records the limit, the spawn goes on and no child lives."""
    kit = build_kit( tmp_path, commands=[ "sleep 30 & echo $! > ../child; wait", "true" ] )
    kit.host.setup_limit_seconds = 0.3
    began    = time.monotonic()
    row, _   = spawn( kit )
    assert row.spawn == { "status": "spawned" } and time.monotonic() - began < 10
    assert read_setup( kit ) == [ { "command": "sleep 30 & echo $! > ../child; wait", "exit_code": None, "limit_seconds": 0.3 }, { "command": "true", "exit_code": 0 } ]
    assert not read_alive( tmp_path / "trees" / "main" / "child" )


def test_the_limit_is_600_seconds_unless_one_is_passed_in( tmp_path ):
    """Ensures: the constant the host and the step use."""
    assert worktree.SETUP_LIMIT_SECONDS == 600 and Kit( tmp_path ).host.setup_limit_seconds == 600


def test_a_command_that_reads_input_ends_at_once( tmp_path ):
    """Ensures: the kernel's own open input is not the command's."""
    reader, writer = os.pipe()                      # an input that never ends, standing where the kernel's own would be
    kept = os.dup( 0 )
    os.dup2( reader, 0 )
    try: steps = run( worktree.run_setup_commands( str( tmp_path ), [ "read x" ], limit=5 ) )
    finally:
        os.dup2( kept, 0 )
        for descriptor in ( kept, reader, writer ): os.close( descriptor )
    assert steps[ 0 ][ "exit_code" ] not in ( 0, None )


def test_a_command_that_leaves_a_child_behind_does_not_hold_the_spawn( tmp_path ):
    """Ensures: the command's end is the step's end, and the child of its group is killed."""
    began = time.monotonic()
    steps = run( worktree.run_setup_commands( str( tmp_path ), [ "sleep 30 & echo $! > child; exit 0" ], limit=20 ) )
    assert steps == [ { "command": "sleep 30 & echo $! > child; exit 0", "exit_code": 0 } ] and time.monotonic() - began < 5
    assert not read_alive( tmp_path / "child" )


def test_the_kernels_stop_kills_a_running_command_without_waiting( tmp_path ):
    """Ensures: the group is gone, the lock is free and the row is left provisioning."""
    kit = build_kit( tmp_path, commands=[ "sleep 30 & echo $! > ../child; wait" ] )

    async def go():
        """Ensures: the stop during the command."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            for _ in range( 200 ):
                if ( tmp_path / "trees" / "main" / "child" ).exists() and ( tmp_path / "trees" / "main" / "child" ).read_text().strip(): break
                await asyncio.sleep( 0.02 )
            await asyncio.wait_for( kit.host.cancel_setups(), 5 )
            await asyncio.wait_for( kit.finish(), 5 )
            return kit.registry.get_row( persona_id ).state, kit.host.get_wake_lock( persona_id ).locked()
    assert run( go() ) == ( "provisioning", False )
    assert not read_alive( tmp_path / "trees" / "main" / "child" ) and kit.launches == 0


def test_a_stopping_kernel_starts_no_setup_command( tmp_path ):
    """Ensures: nothing runs after `cancel_setups`."""
    kit = build_kit( tmp_path, commands=[ "touch ran.txt" ] )
    run( kit.host.cancel_setups() )
    spawn( kit )
    assert not ( kit.tree / "ran.txt" ).exists() and kit.launches == 0


# ---------------------------------------------------------------- the lock, the card, the one read


def test_a_dismissal_during_setup_leaves_no_engine_and_no_live_process( tmp_path ):
    """Ensures: the command is ended, the spawn's end is written and nothing is launched."""
    kit = build_kit( tmp_path, commands=[ "echo $$ > ../shell; " + WAIT_FOR_GO ] )

    async def go():
        """Ensures: a dismissal during a command that would never end."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            for _ in range( 200 ):
                if ( tmp_path / "trees" / "main" / "shell" ).exists(): break
                await asyncio.sleep( 0.02 )
            assert kit.host.get_wake_lock( persona_id ).locked()
            assert ( await client.delete( f"/personas/{persona_id}" ) ).status_code == 202
            await asyncio.wait_for( kit.finish(), 5 )
            return kit.registry.get_row( persona_id ), persona_id
    row, persona_id = run( go() )
    assert row.state == "closed" and row.process_id is None and kit.launches == 0
    assert row.spawn == { "status": "failed", "reason": "dismissed" } and row.dismiss[ "status" ] == "done"
    assert persona_id not in kit.host.sessions and not read_alive( tmp_path / "trees" / "main" / "shell" )


def test_a_dismissal_during_the_start_waits_for_it_and_ends_the_engine( tmp_path ):
    """Ensures: the lock is held through `session.start`, so the row ends closed with no process."""
    kit = build_kit( tmp_path, commands=[ "true" ] )
    held = []
    build = kit.host.build_persona_launch

    def build_launch( manifest, row, context ):
        """Ensures: the lock's state at the launch is kept."""
        held.append( kit.host.get_wake_lock( row.persona_id ).locked() )
        return build( manifest, row, context )
    kit.host.build_persona_launch = build_launch
    spawn( kit )
    assert held == [ True ]


def test_a_persona_that_remains_without_starting_is_told_of_its_failed_steps( tmp_path, monkeypatch ):
    """Ensures: the second ending, which is not yet ruled."""
    async def refuse( self ):
        """Ensures: the launch does not start and the row stands."""
        return "refused"
    monkeypatch.setattr( session_module.Session, "start", refuse )
    kit = build_kit( tmp_path, commands=[ "exit 1" ] )
    spawn( kit )
    assert [ words for words in read_cards( kit ) if "worktree setup" in words ][ 0 ].endswith( "failed at step 1 of 1; the persona is not started yet." )


def test_a_failed_spawn_is_told_of_no_steps( tmp_path ):
    """Ensures: the project fault alone is spoken."""
    kit = build_kit( tmp_path, text="" )
    spawn( kit )
    assert not [ words for words in read_cards( kit ) if "worktree setup" in words ]


def test_the_project_and_the_lock_are_read_once_at_a_spawn( tmp_path ):
    """Ensures: the setup step's read serves the launch, whatever a command writes meanwhile."""
    kit = build_kit( tmp_path, commands=[ "rm .lupin/project.yaml" ] )
    reads = []
    read = kit.host.read_launch_project
    kit.host.read_launch_project = lambda workspace: reads.append( workspace ) or read( workspace )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" } and len( reads ) == 1


@pytest.mark.parametrize( "name", sorted( ODD_DOCUMENTS ) + [ "a command with a nul byte" ] )
@pytest.mark.parametrize( "when", [ "spawn", "respin" ] )
def test_an_odd_file_gives_the_managers_line_and_the_record( tmp_path, name, when ):
    """Ensures: at a spawn and at a re-spin, a refused launch that is recorded and told."""
    text = ODD_DOCUMENTS.get( name, build_odd_file( "worktree_setup", '"a\\0"' ) )
    if when == "spawn":
        kit = build_kit( tmp_path, text=text )
        row, persona_id = spawn( kit )
        assert row.spawn[ "reason" ] == "configuration" and row.spawn[ "detail" ].startswith( "the launch is refused: " )
        assert read_setup( kit ) == [] and any( "did not start" in words for words in read_cards( kit ) )
        return
    tree = tmp_path / "w"
    ( tree / ".lupin" ).mkdir( parents=True )
    ( tree / ".lupin" / "project.yaml" ).write_text( text )
    ( tmp_path / "kit" ).mkdir()
    host = build_kit( tmp_path / "kit" ).host

    async def go():
        """Ensures: one launch of an existing persona."""
        harness = Harness( tmp_path, is_new=False )
        def build_launch( conversation ):
            """Ensures: the host's own check of the tree."""
            host.check_launch_project( types.SimpleNamespace( trial=False, workspace=str( tree ) ) )
        harness.session.collaborators.build_launch = build_launch
        assert await harness.session.start() == "refused"
        assert harness.log.of( "session.launch_refused" ) and harness.log.of( "session.resume_deferred" ) == [ { "reason": "configuration" } ]
        assert any( "wake is deferred" in block for _, block, _ in harness.blocks )
        await finish( harness )
    run( go() )


def test_a_persona_dismissed_before_its_setup_runs_no_command( tmp_path ):
    """Ensures: the row is checked before the setup, and the spawn's end is written."""
    kit    = build_kit( tmp_path, commands=[ "touch ran.txt" ] )
    create = kit.host.create_tree

    def create_tree( main, root, persona_id ):
        """Ensures: the tree, the row already `dismissing`."""
        tree = create( main, root, persona_id )
        kit.registry.update_row( persona_id, { "state": "dismissing" } )
        return tree
    kit.host.create_tree = create_tree
    row, _ = spawn( kit )
    assert not ( kit.tree / "ran.txt" ).exists() and kit.launches == 0 and row.spawn == { "status": "failed", "reason": "dismissed" }
