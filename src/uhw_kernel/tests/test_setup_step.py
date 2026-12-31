"""
The setup step of a spawn and the refusals before it (AK2, AK5). The box is a stand-in.
"""
import json

import pytest

from uhw_kernel import deferred_wake
from uhw_kernel.launch import LaunchRefused
from uhw_kernel.planning_is_prompting import LOCK_PATH, PinError
from uhw_kernel.project_file import ProjectFile, read_project_file
from uhw_kernel.tests.test_persona_host import Kit, run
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
    steps = [ data[ "setup" ] for kind, data in kit.records if kind == "provision.worktree" ]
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
