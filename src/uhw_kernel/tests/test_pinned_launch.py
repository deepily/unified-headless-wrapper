"""
A launch that renders from the pinned commit (AL1, AL3, AL5 to AL7).
"""
import asyncio
import hashlib
import json
import os
import subprocess
import types
from dataclasses import replace

import pytest

from uhw_kernel import launch, worktree
from uhw_kernel.launch import LaunchRefused, PinnedSource, build_launch, render_launch_files
from uhw_kernel.planning_is_prompting import CHECKOUT_FOLDER, LOCK_PATH, read_pinned_commit, read_pinned_file
from uhw_kernel.project_file import ProjectFile, read_project_file
from uhw_kernel.skill_files import SKILLS_PARTS, PinError
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row
from uhw_kernel.tests.test_persona_host import Kit, run

PINNED = { "workflow/SKILLS.yaml": "session: { one: one.md }\n", "workflow/one.md": "W\n", "workflow/slash-command-templates/one-template.md": "{{SHORT_PROJECT_PREFIX}} {{WORKING_DIRECTORY}} {{HISTORY_FILE}} {{TODO_FILE}} {{PLANNING_IS_PROMPTING_COMMIT}}\n",
           "global/CLAUDE.md"    : "GLOBAL\n" }


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """Ensures: the engine binary is never judged a snap."""
    monkeypatch.setattr( launch.jetski_family, "refuse_snap_binary", lambda path: None )


def make_source( tmp_path, without=None ):
    """Ensures: returns a source over `PINNED` less `without`."""
    def read( path ):
        """Ensures: the text, or `PinError`."""
        if path == without or path not in PINNED: raise PinError( f"holds no {path}" )
        return PINNED[ path ]
    return PinnedSource( ProjectFile( "[T]", "history.md", "TODO.md" ), "c" * 40, read, str( tmp_path / "mirror" ) + os.sep )


def build( tmp_path, source, render=None ):
    """Ensures: returns ( the row, the launch ) with the source."""
    row     = make_row( tmp_path )
    context = replace( make_context( tmp_path ), source=source, render=render )
    return row, build_launch( make_manifest(), row, context )


def test_the_files_the_mandates_and_the_record_of_a_launch( tmp_path ):
    """Ensures: the launch with the source, and its row."""
    ( tmp_path / "w" ).mkdir()
    row, made = build( tmp_path, make_source( tmp_path ) )
    workspace = row.workspace
    ( launch.Path( workspace ) ).mkdir( parents=True, exist_ok=True )
    ( launch.Path( workspace ) / "CLAUDE.md" ).write_text( "PROJECT\n" )
    ( launch.Path( workspace ) / "CLAUDE.local.md" ).write_text( "LOCAL\n" )
    row, made = build( tmp_path, make_source( tmp_path ) )
    skill     = os.path.join( workspace, *SKILLS_PARTS, "one" )
    assert made.files[ os.path.join( skill, "SKILL.md" ) ] == f"[T] {workspace} history.md TODO.md {'c' * 40}\n" and made.files[ os.path.join( skill, "WORKFLOW.md" ) ] == "W\n"
    record = made.files[ os.path.join( workspace, ".lupin", "mandates.md" ) ]
    assert record == made.files[ os.path.join( workspace, "AGENTS.md" ) ] == "GLOBAL\n\n\nPROJECT\n\n\nLOCAL\n\n"
    render_launch_files( workspace, made.files, ( SKILLS_PARTS, ) )
    assert made.mandates_sha256 == hashlib.sha256( ( launch.Path( workspace ) / ".lupin" / "mandates.md" ).read_bytes() ).hexdigest()
    assert made.planning_is_prompting_commit == "c" * 40


def test_the_environment_gains_the_five_values( tmp_path ):
    """Ensures: the two paths are absolute."""
    row, made = build( tmp_path, make_source( tmp_path ) )
    got       = { name: made.environment[ name ] for name in ( "LUPIN_WORKSPACE", "LUPIN_SKILLS_DIR", "LUPIN_MANDATES_FILE", "LUPIN_MEMENTO_MIRROR", "LUPIN_PLANNING_IS_PROMPTING_COMMIT" ) }
    assert got == { "LUPIN_WORKSPACE"                   : row.workspace, "LUPIN_SKILLS_DIR": os.path.join( row.workspace, ".agents", "skills" ),
                    "LUPIN_MANDATES_FILE"               : os.path.join( row.workspace, ".lupin", "mandates.md" ), "LUPIN_MEMENTO_MIRROR": str( tmp_path / "mirror" ) + os.sep,
                    "LUPIN_PLANNING_IS_PROMPTING_COMMIT": "c" * 40 }
    assert os.path.isabs( got[ "LUPIN_SKILLS_DIR" ] ) and os.path.isabs( got[ "LUPIN_MANDATES_FILE" ] )


def test_a_launch_with_no_source_renders_nothing_of_pip( tmp_path ):
    """Ensures: a vetting trial's launch is as before."""
    _, made = build( tmp_path, None )
    assert made.mandates_sha256 is None and "LUPIN_SKILLS_DIR" not in made.environment
    assert not any( "skills" in path or ".lupin/mandates" in path for path in made.files )


@pytest.mark.parametrize( "absent", sorted( PINNED ) )
def test_an_absent_pinned_file_refuses_before_anything_is_written( tmp_path, absent ):
    """Ensures: the named file, and the render never asked."""
    written = []
    with pytest.raises( LaunchRefused ) as caught: build( tmp_path, make_source( tmp_path, absent ), written.append )
    assert caught.value.reason_word == "configuration" and absent in caught.value.sentence and written == []


def test_a_spawn_records_the_commit_and_the_digest_and_makes_the_mirror( tmp_path ):
    """Ensures: the row, the identity and `session.spawned` carry both; the mirror folder exists."""
    kit      = Kit( tmp_path )
    stand_in = kit.host.build_persona_launch
    seen     = []

    def build_persona( manifest, row, context ):
        """Ensures: the stand-in launch with what a pinned one carries."""
        seen.append( context.source )
        made                                                    = stand_in( manifest, row, context )
        made.planning_is_prompting_commit, made.mandates_sha256 = context.source.commit, "d" * 64
        return made
    kit.host.build_persona_launch = build_persona

    async def go():
        """Ensures: one spawn."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row, identity = kit.registry.get_row( persona_id ), kit.host.sessions[ persona_id ].identity
            await asyncio.sleep( 0.1 )
            await kit.stop_all()
            return row, identity, persona_id
    row, identity, persona_id = run( go() )
    assert ( row.planning_is_prompting_commit, row.mandates_sha256 ) == ( "b" * 40, "d" * 64 ) == ( identity.planning_is_prompting_commit, identity.mandates_sha256 )
    assert seen[ 0 ].mirror == os.path.join( kit.host.home, ".lupin", "mementos", "main", "" ) and os.path.isdir( seen[ 0 ].mirror )
    spawned = [ path for path in launch.Path( kit.host.get_persona_directory( persona_id ), "log" ).glob( "*" ) if "session.spawned" in path.read_text() ]
    assert spawned and f'"planning_is_prompting_commit":"{"b" * 40}"' in spawned[ 0 ].read_text().replace( " ", "" )


def build_repository( folder, files ):
    """Ensures: a git repository at `folder` with `files` in one commit; returns the commit."""
    def git( *words ):
        """Ensures: the output; a failure raises."""
        return subprocess.run( [ "git", "-C", str( folder ), "-c", "user.email=t@example.invalid", "-c", "user.name=t", *words ], capture_output=True, text=True, check=True ).stdout
    for path, text in files.items():
        ( folder / path ).parent.mkdir( parents=True, exist_ok=True )
        ( folder / path ).write_text( text )
    git( "init", "-q" )
    git( "add", "-A" )
    git( "commit", "-q", "-m", "first" )
    return git( "rev-parse", "HEAD" ).strip()


def test_git_status_is_clean_after_a_spawn( tmp_path ):
    """Ensures: a real tree, pin and render; only the engine is the scripted one (AL4)."""
    kit, main, home = Kit( tmp_path ), tmp_path / "repos" / "main", str( tmp_path / "home" )
    build_repository( main, { ".lupin/project.yaml": 'prefix: "[T]"\nhistory_file: history.md\ntodo_file: TODO.md\nskill_groups: [ session ]\n', "CLAUDE.md": "PROJECT\n" } )
    commit = build_repository( launch.Path( home, CHECKOUT_FOLDER ), PINNED )
    lock   = launch.Path( home, LOCK_PATH )
    lock.parent.mkdir( parents=True, exist_ok=True )
    lock.write_text( json.dumps( { "commit": commit } ) )
    stand_in = kit.host.build_persona_launch

    def build_persona( manifest, row, context ):
        """Ensures: the real launch and its render, with the scripted engine's line."""
        made                                                               = build_launch( manifest, row, context )
        scripted                                                           = stand_in( manifest, row, context )
        made.files[ os.path.join( row.workspace, ".agents", "late.txt" ) ] = "late\n"      # a second render, of this one file
        return replace( made, engine_argv=scripted.engine_argv, command=scripted.command, environment={ **made.environment, **scripted.environment } )
    def create_tree( main, root, persona_id ):
        """Ensures: the real tree, holding a skill that is no longer listed."""
        made  = worktree.create_worktree( main, root, persona_id )
        stale = launch.Path( made[ "path" ], ".agents", "skills", "old" )
        stale.mkdir( parents=True )
        ( stale / "SKILL.md" ).write_text( "old\n" )
        return made
    kit.host.create_tree, kit.host.build_persona_launch = create_tree, build_persona
    kit.host.find_main_checkout                         = lambda project: main
    kit.host.read_launch_project                        = lambda workspace: ( read_project_file( workspace ), read_pinned_commit( home ) )
    kit.host.read_pinned_text                           = lambda commit, path: read_pinned_file( home, commit, path )

    async def go():
        """Ensures: one spawn."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            await kit.stop_all()
            return row
    row = run( go() )
    assert row.spawn == { "status": "spawned" } and row.planning_is_prompting_commit == commit
    for written in ( "AGENTS.md", ".lupin/mandates.md", ".agents/skills/one/SKILL.md", ".agents/skills/one/WORKFLOW.md" ):
        assert os.path.isfile( os.path.join( row.workspace, written ) )
    assert not os.path.exists( os.path.join( row.workspace, ".agents", "skills", "old" ) )
    status = subprocess.run( [ "git", "-C", row.workspace, "status", "--porcelain", "--untracked-files=all" ], capture_output=True, text=True, check=True )
    assert status.stdout == ""


def test_a_mirror_folder_that_cannot_be_made_refuses_the_launch( tmp_path ):
    """Ensures: `configuration`, naming the folder."""
    kit = Kit( tmp_path )
    ( tmp_path / "home" / ".lupin" ).mkdir( parents=True, exist_ok=True )
    ( tmp_path / "home" / ".lupin" / "mementos" ).write_text( "a file" )
    row = types.SimpleNamespace( persona_id="0" * 8, project="main" )
    with pytest.raises( LaunchRefused ) as caught: kit.host.build_pinned_source( row, ProjectFile( "[T]", "history.md", "TODO.md" ), "c" * 40 )
    assert caught.value.reason_word == "configuration" and "mementos" in caught.value.sentence
