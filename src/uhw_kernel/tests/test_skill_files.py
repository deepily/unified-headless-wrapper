"""
The rendered skills, the pruning of the skills folder and the byte-exact read (AL1, AL2).
"""
import hashlib
import os
import subprocess

import pytest

from uhw_kernel import rendered_places
from uhw_kernel.planning_is_prompting import PinError, read_pinned_file
from uhw_kernel.settings_digest import compute_text_digest
from uhw_kernel.skill_files import SKILLS_LIST_PATH, build_skill_files, render_template

VALUES  = { "SHORT_PROJECT_PREFIX"        : "[T]", "WORKING_DIRECTORY": "/w", "HISTORY_FILE": "h.md", "TODO_FILE": "t.md",
            "PLANNING_IS_PROMPTING_COMMIT": "c" * 40 }
SKILLS  = ( ".agents", "skills" )


def build_reader( **changes ):
    """Ensures: returns a reader of a small PiP commit; a change of None removes a file."""
    held = { SKILLS_LIST_PATH                                  : "session: { one: one.md }\ndoing: { two: two.md }\n", "workflow/one.md": "ONE {{TODO_FILE}}\n",
             "workflow/two.md"                                 : "TWO\n", "workflow/slash-command-templates/one-template.md": "{{SHORT_PROJECT_PREFIX}} {{OTHER}}\n",
             "workflow/slash-command-templates/two-template.md": "two\n" }
    held.update( changes )

    def read( path ):
        """Ensures: the text, or `PinError`."""
        if held.get( path ) is None: raise PinError( f"holds no {path}" )
        return held[ path ]
    return read


@pytest.mark.parametrize( "name", sorted( VALUES ) )
def test_each_of_the_five_tokens_is_replaced( name ):
    """Ensures: AL1's five."""
    assert render_template( f"a {{{{{name}}}}} b", VALUES ) == f"a {VALUES[ name ]} b"


def test_an_unlisted_token_stays_and_a_value_is_not_replaced_again():
    """Ensures: one pass over the text."""
    assert render_template( "{{PROJECT_NAME}} $$ {{A}}", { "A": "{{B}}", "B": "no" } ) == "{{PROJECT_NAME}} $$ {{B}}"


def test_the_projects_groups_give_a_rendered_skill_and_the_workflow_as_it_is():
    """Ensures: two files per skill; a token in a workflow is not replaced."""
    assert build_skill_files( build_reader(), ( "session", ), VALUES ) == { "one/SKILL.md": "[T] {{OTHER}}\n", "one/WORKFLOW.md": "ONE {{TODO_FILE}}\n" }
    assert sorted( build_skill_files( build_reader(), ( "session", "doing", "talking" ), VALUES ) ) == [ "one/SKILL.md", "one/WORKFLOW.md", "two/SKILL.md", "two/WORKFLOW.md" ]


@pytest.mark.parametrize( "path", [ SKILLS_LIST_PATH, "workflow/one.md", "workflow/slash-command-templates/one-template.md" ] )
def test_an_absent_file_is_named( path ):
    """Ensures: AL7's refusals of the renderer."""
    with pytest.raises( PinError, match=path ): build_skill_files( build_reader( **{ path: None } ), ( "session", ), VALUES )


@pytest.mark.parametrize( "text", [ "- a\n", "session: [ one ]\n", "session: { ../x: one.md }\n", "session: { one: ../../secret }\n", "session: { /x: one.md }\n", "session: { \"one\\n\": one.md }\n", "a: [" ] )
def test_a_list_that_could_leave_the_folder_or_is_no_list_is_refused( text ):
    """Ensures: no name is a path of more than one part."""
    with pytest.raises( PinError, match="SKILLS.yaml" ): build_skill_files( build_reader( **{ SKILLS_LIST_PATH: text } ), ( "session", ), VALUES )


def test_the_digest_is_of_the_bytes():
    """Ensures: the sha-256 of the UTF-8 bytes."""
    assert compute_text_digest( "é\n" ) == hashlib.sha256( b"\xc3\xa9\n" ).hexdigest()


def test_a_pinned_file_is_read_byte_for_byte( tmp_path ):
    """Ensures: a carriage return stays; bytes that are not text are refused."""
    home     = tmp_path / "home"
    checkout = home / ".lupin" / "planning-is-prompting"
    checkout.mkdir( parents=True )
    ( checkout / "crlf" ).write_bytes( b"a\r\nb\r" )
    ( checkout / "binary" ).write_bytes( b"\xff" )
    for arguments in ( ( "init", "-q" ), ( "config", "core.autocrlf", "false" ), ( "add", "." ), ( "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "c" ) ):
        subprocess.run( [ "git", "-C", str( checkout ), *arguments ], check=True )
    commit = subprocess.run( [ "git", "-C", str( checkout ), "rev-parse", "HEAD" ], check=True, capture_output=True, text=True ).stdout.strip()
    assert read_pinned_file( str( home ), commit, "crlf" ) == "a\r\nb\r"
    with pytest.raises( PinError, match="not UTF-8" ): read_pinned_file( str( home ), commit, "binary" )


# ---------------------------------------------------------------- AL2, the delete


def render( tree, names, owned=( SKILLS, ) ):
    """Ensures: the skills `names` are rendered into `tree`, the skills folder owned."""
    files                                                         = { os.path.join( str( tree ), *SKILLS, name, "SKILL.md" ): f"{name}\n" for name in names }
    files[ os.path.join( str( tree ), ".agents", "hooks.json" ) ] = "{}"
    rendered_places.render_worktree( str( tree ), files, owned=owned )


def test_a_dropped_skill_and_anything_else_under_skills_is_removed( tmp_path ):
    """Ensures: a dropped skill and an emptied folder go; an edited skill is rewritten."""
    render( tmp_path, [ "keep", "drop" ] )
    ( tmp_path / ".agents" / "skills" / "own" / "deep" ).mkdir( parents=True )
    ( tmp_path / ".agents" / "skills" / "own" / "deep" / "f" ).write_text( "x" )
    ( tmp_path / ".agents" / "skills" / "keep" / "extra" ).write_text( "x" )
    ( tmp_path / ".agents" / "skills" / "keep" / "SKILL.md" ).write_text( "edited" )
    ( tmp_path / ".agents" / "beside" ).write_text( "x" )
    render( tmp_path, [ "keep" ] )
    skills = tmp_path / ".agents" / "skills"
    assert sorted( str( path.relative_to( skills ) ) for path in skills.rglob( "*" ) ) == [ "keep", "keep/SKILL.md" ]
    assert ( skills / "keep" / "SKILL.md" ).read_text() == "keep\n" and ( tmp_path / ".agents" / "beside" ).exists()


def test_a_link_under_skills_is_removed_and_nothing_behind_it( tmp_path ):
    """Ensures: the delete follows no link."""
    ( tmp_path / "outside" ).mkdir()
    ( tmp_path / "outside" / "f" ).write_text( "x" )
    tree = tmp_path / "tree"
    tree.mkdir()
    render( tree, [ "keep" ] )
    ( tree / ".agents" / "skills" / "folder" ).symlink_to( tmp_path / "outside" )
    ( tree / ".agents" / "skills" / "file" ).symlink_to( tmp_path / "outside" / "f" )
    render( tree, [ "keep" ] )
    assert sorted( os.listdir( tree / ".agents" / "skills" ) ) == [ "keep" ] and ( tmp_path / "outside" / "f" ).read_text() == "x"


@pytest.mark.parametrize( "names", [ [ "keep" ], [] ] )
def test_a_skills_folder_that_is_a_link_refuses_and_removes_nothing( tmp_path, names ):
    """Ensures: also with no skill to write."""
    ( tmp_path / "outside" ).mkdir()
    ( tmp_path / "outside" / "f" ).write_text( "x" )
    ( tmp_path / "tree" / ".agents" ).mkdir( parents=True )
    ( tmp_path / "tree" / ".agents" / "skills" ).symlink_to( tmp_path / "outside" )
    with pytest.raises( rendered_places.RenderRefused ): render( tmp_path / "tree", names )
    assert ( tmp_path / "outside" / "f" ).exists()


def test_a_failed_write_leaves_the_old_set( tmp_path, monkeypatch ):
    """Ensures: the delete runs after every write."""
    render( tmp_path, [ "old" ] )

    def fail( *arguments, **keywords ):
        """Raises: OSError, as a write that fails does."""
        raise OSError( "disk full" )
    monkeypatch.setattr( rendered_places, "write_whole_file", fail )
    with pytest.raises( rendered_places.RenderRefused ): render( tmp_path, [ "new" ] )
    assert ( tmp_path / ".agents" / "skills" / "old" / "SKILL.md" ).exists()


def test_a_render_that_owns_nothing_removes_nothing( tmp_path ):
    """Ensures: a launch with no pinned source touches no skills."""
    render( tmp_path, [ "old" ] )
    render( tmp_path, [], () )
    assert ( tmp_path / ".agents" / "skills" / "old" / "SKILL.md" ).exists()
    assert ( tmp_path / ".lupin" ).is_dir()


def test_folders_too_deep_to_walk_refuse_the_launch( tmp_path, monkeypatch ):
    """Ensures: the refusal of a failed write, not an unhandled error."""
    def too_deep( *arguments, **keywords ):
        """Raises: as `os.fwalk` does some thousand folders down."""
        raise RecursionError()
    monkeypatch.setattr( os, "fwalk", too_deep )
    with pytest.raises( rendered_places.RenderRefused, match="RecursionError" ): render( tmp_path, [ "keep" ] )


@pytest.mark.parametrize( "text, cause", [ ( "!!bool x", "KeyError" ), ( "!!int ''", "IndexError" ), ( "!!timestamp x", "AttributeError" ), ( "!!timestamp {=: 1}", "TypeError" ), ( "a: 1" + ":1" * 200 + ".0", "OverflowError" ) ] )
def test_a_list_that_breaks_the_parser_is_refused_and_says_why( text, cause ):
    """Ensures: a refusal naming the file and the parser's fault, not a crash."""
    with pytest.raises( PinError, match=f"SKILLS.yaml.*{cause}" ): build_skill_files( build_reader( **{ SKILLS_LIST_PATH: text } ), ( "session", ), VALUES )
