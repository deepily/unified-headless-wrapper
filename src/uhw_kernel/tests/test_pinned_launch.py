"""
A launch that renders from the pinned commit (AL1, AL3, AL5 to AL7).
"""
import asyncio
import hashlib
import os
from dataclasses import replace

import pytest

from uhw_kernel import launch
from uhw_kernel.launch import LaunchRefused, PinnedSource, build_launch, render_launch_files
from uhw_kernel.project_file import ProjectFile
from uhw_kernel.skill_files import SKILLS_PARTS, PinError
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row
from uhw_kernel.tests.test_persona_host import Kit, run

PINNED = { "workflow/SKILLS.yaml": "session: { one: one.md }\n", "workflow/one.md": "W\n", "workflow/slash-command-templates/one-template.md": "{{SHORT_PROJECT_PREFIX}} {{WORKING_DIRECTORY}}\n",
           "global/CLAUDE.md": "GLOBAL\n" }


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
    skill = os.path.join( workspace, *SKILLS_PARTS, "one" )
    assert made.files[ os.path.join( skill, "SKILL.md" ) ] == f"[T] {workspace}\n" and made.files[ os.path.join( skill, "WORKFLOW.md" ) ] == "W\n"
    record = made.files[ os.path.join( workspace, ".lupin", "mandates.md" ) ]
    assert record == made.files[ os.path.join( workspace, "AGENTS.md" ) ] == "GLOBAL\n\n\nPROJECT\n\n\nLOCAL\n\n"
    render_launch_files( workspace, made.files, ( SKILLS_PARTS, ) )
    assert made.mandates_sha256 == hashlib.sha256( ( launch.Path( workspace ) / ".lupin" / "mandates.md" ).read_bytes() ).hexdigest()
    assert made.planning_is_prompting_commit == "c" * 40


def test_the_environment_gains_the_five_values( tmp_path ):
    """Ensures: the two paths are absolute."""
    row, made = build( tmp_path, make_source( tmp_path ) )
    got = { name: made.environment[ name ] for name in ( "LUPIN_WORKSPACE", "LUPIN_SKILLS_DIR", "LUPIN_MANDATES_FILE", "LUPIN_MEMENTO_MIRROR", "LUPIN_PLANNING_IS_PROMPTING_COMMIT" ) }
    assert got == { "LUPIN_WORKSPACE": row.workspace, "LUPIN_SKILLS_DIR": os.path.join( row.workspace, ".agents", "skills" ),
                    "LUPIN_MANDATES_FILE": os.path.join( row.workspace, ".lupin", "mandates.md" ), "LUPIN_MEMENTO_MIRROR": str( tmp_path / "mirror" ) + os.sep,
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
    kit = Kit( tmp_path )
    stand_in = kit.host.build_persona_launch
    seen = []

    def build_persona( manifest, row, context ):
        """Ensures: the stand-in launch with what a pinned one carries."""
        seen.append( context.source )
        made = stand_in( manifest, row, context )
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
