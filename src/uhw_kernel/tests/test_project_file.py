"""
The project file a launch reads (AK1, AK2): its fields and faults, and no link followed.
"""
import os

import pytest

from uhw_kernel.project_file import SKILL_GROUPS, ProjectFile, ProjectFileError, read_project_file

GOOD = 'prefix: "[T]"\nhistory_file: history.md\ntodo_file: TODO.md\n'


def write( tmp_path, text ):
    """Ensures: returns a worktree folder under `tmp_path` whose project file holds `text`."""
    tree = tmp_path / "tree"
    ( tree / ".lupin" ).mkdir( parents=True, exist_ok=True )
    ( tree / ".lupin" / "project.yaml" ).write_text( text, encoding="utf-8" )
    return tree


def read_fault( tree ):
    """Ensures: returns the refusal's words, which begin with the file's full path."""
    with pytest.raises( ProjectFileError ) as caught: read_project_file( str( tree ) )
    words = str( caught.value )
    assert words.startswith( f"{tree}/.lupin/project.yaml: " )
    return words.split( "project.yaml: ", 1 )[ 1 ]


def test_the_three_required_fields_give_all_four_groups_and_no_setup( tmp_path ):
    """Ensures: AK1's defaults."""
    assert read_project_file( str( write( tmp_path, GOOD ) ) ) == ProjectFile( "[T]", "history.md", "TODO.md", SKILL_GROUPS, () )


def test_every_field_is_read( tmp_path ):
    """Ensures: the two optional fields are taken as written."""
    tree = write( tmp_path, GOOD + "skill_groups: [ doing, talking ]\nworktree_setup: [ 'make a', 'make b' ]\n" )
    found = read_project_file( str( tree ) )
    assert ( found.skill_groups, found.worktree_setup ) == ( ( "doing", "talking" ), ( "make a", "make b" ) )


def test_a_missing_file_is_named( tmp_path ):
    """Ensures: the first of AK2's causes."""
    ( tmp_path / "tree" ).mkdir()
    assert read_fault( tmp_path / "tree" ) == "missing"


@pytest.mark.parametrize( "text, fault", [
    ( "prefix: x\ntodo_file: TODO.md\n",                          "history_file: required" ),
    ( GOOD.replace( "history.md", "/etc/passwd" ),                "history_file: must be relative to the repository, not an absolute path" ),
    ( GOOD.replace( "TODO.md", "docs/../../secrets" ),            "todo_file: must not climb out of the repository with '..'" ),
    ( GOOD + "kit_groups: [ doing ]\n",                           "kit_groups: not a key of the project file" ),
    ( GOOD + "skill_groups: [ doing, secretword ]\n",             "skill_groups: must be a list of names among session, planning, doing, talking" ),
    ( GOOD + "worktree_setup: secretword\n",                      "worktree_setup: must be a list of commands, each a non-blank string" ),
    ( GOOD + "worktree_setup: [ 'ok', 3 ]\n",                     "worktree_setup: must be a list of commands, each a non-blank string" ),
    ( GOOD.replace( '"[T]"', "''" ),                              "prefix: must be a non-blank string" ),
    ( "- secretword\n",                                           "not a mapping of keys to values" ),
    ( "prefix: [secretword\n",                                    "not valid YAML, line 2" ),
    ( GOOD + "skill_groups: 2026-13-45\n",                        "not valid YAML" ),
] )
def test_each_fault_is_named_and_no_value_is_quoted( tmp_path, text, fault ):
    """Ensures: AK2's causes, each by its own sentence."""
    words = read_fault( write( tmp_path, text ) )
    assert words == fault and "secretword" not in words and "passwd" not in words


@pytest.mark.parametrize( "text, first", [
    ( "kit_groups: x\nprefix: x\nhistory_file: /a\n",            "todo_file: required" ),          # required before unknown before values
    ( GOOD.replace( "history.md", "/a" ) + "extra: 1\n",         "extra: not a key of the project file" ),
    ( "todo_file: t\n",                                           "prefix: required" ),             # the order the fields are listed
    ( GOOD.replace( "history.md", "/a" ).replace( "TODO.md", "/b" ), "history_file: must be relative to the repository, not an absolute path" ),
] )
def test_of_two_faults_the_first_in_order_is_reported( tmp_path, text, first ):
    """Ensures: AK2's order."""
    assert read_fault( write( tmp_path, text ) ) == first


@pytest.mark.parametrize( "name", [ "project.yaml", ".lupin" ] )
def test_a_link_at_the_file_or_its_folder_is_refused_and_not_read( tmp_path, name ):
    """Ensures: a file the persona points the kernel at is not read, and none of it is quoted."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    ( elsewhere / "project.yaml" ).write_text( "secretword: 1\n" )
    tree = tmp_path / "tree"
    tree.mkdir()
    if name == ".lupin": ( tree / ".lupin" ).symlink_to( elsewhere )
    else:
        ( tree / ".lupin" ).mkdir()
        ( tree / ".lupin" / "project.yaml" ).symlink_to( elsewhere / "project.yaml" )
    assert read_fault( tree ) == f"{name} is a link, and the kernel follows none here"


@pytest.mark.parametrize( "make", [ os.mkfifo, os.mkdir ] )
def test_a_pipe_or_a_folder_is_refused_without_waiting( tmp_path, make ):
    """Ensures: no special file is read."""
    ( tmp_path / "tree" / ".lupin" ).mkdir( parents=True )
    make( tmp_path / "tree" / ".lupin" / "project.yaml" )
    assert read_fault( tmp_path / "tree" ) == "not a regular file"


def test_bytes_that_are_not_text_are_refused( tmp_path ):
    """Ensures: not UTF-8 is a fault, not a crash."""
    tree = write( tmp_path, GOOD )
    ( tree / ".lupin" / "project.yaml" ).write_bytes( b"\xff\xfe" )
    assert read_fault( tree ) == "not UTF-8 text"
