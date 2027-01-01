"""
The project file a launch reads (AK1, AK2): its fields and faults, and no link followed.
"""
import os

import pytest

from uhw_kernel import project_file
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
    assert read_fault( tmp_path / "tree" ) == f"project.yaml cannot be taken: {'a pipe' if make is os.mkfifo else 'a folder'}"


def test_bytes_that_are_not_text_are_refused( tmp_path ):
    """Ensures: not UTF-8 is a fault, not a crash."""
    tree = write( tmp_path, GOOD )
    ( tree / ".lupin" / "project.yaml" ).write_bytes( b"\xff\xfe" )
    assert read_fault( tree ) == "not UTF-8 text"


# ---------------------------------------------------------------- odd files, made by a small generator


ODD_STRINGS = { "nul": "a\\0b", "newline": "a\\nb", "escape": "a\\x1bb", "delete": "a\\x7fb", "next line": "a\\x85b", "surrogate": "a\\ud800b" }
FIELDS      = { "prefix": "prefix: {}", "history_file": "history_file: {}", "todo_file": "todo_file: {}", "worktree_setup": "worktree_setup: [ {} ]" }


def build_odd_file( field, value ):
    """Ensures: the good file with `field` replaced by the line holding `value`."""
    lines = [ line for line in GOOD.splitlines() if not line.startswith( field + ":" ) ]
    return "\n".join( lines + [ FIELDS[ field ].format( value ) ] ) + "\n"


SEPARATORS_AND_MARKS = ( 0x2028, 0x2029, 0x061C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
                         0x2066, 0x2067, 0x2068, 0x2069 )
ODD_STRINGS.update( { f"U+{number:04X}": f"a\\u{number:04x}b" for number in SEPARATORS_AND_MARKS } )
ODD_STRINGS.update( { "tab": "a\\tb", "carriage return": "a\\rb" } )
REFUSED_STRINGS = [ ( field, kind ) for field in sorted( FIELDS ) for kind in sorted( ODD_STRINGS )
                    if not ( field == "worktree_setup" and kind in ( "tab", "newline" ) ) ]


@pytest.mark.parametrize( "field, kind", REFUSED_STRINGS )
def test_no_string_of_the_file_may_hold_a_control_character_or_unwritable_text( tmp_path, field, kind ):
    """Ensures: every string field refuses such a character."""
    tree = write( tmp_path, build_odd_file( field, f'"{ODD_STRINGS[ kind ]}"' ) )
    assert read_fault( tree ) == f"{field}: holds a control character or text that cannot be encoded"


@pytest.mark.parametrize( "kind", ( "tab", "newline" ) )
def test_a_setup_command_may_hold_a_tab_and_a_newline( tmp_path, kind ):
    """Ensures: detail 479, for `worktree_setup` alone."""
    tree = write( tmp_path, build_odd_file( "worktree_setup", f'"{ODD_STRINGS[ kind ]}"' ) )
    assert read_project_file( tree ).worktree_setup == ( ODD_STRINGS[ kind ].encode().decode( "unicode_escape" ), )


def test_a_setup_command_written_as_a_block_is_accepted( tmp_path ):
    """Ensures: detail 479's reason, a YAML block."""
    lines = [ line for line in GOOD.splitlines() if not line.startswith( "worktree_setup:" ) ]
    tree  = write( tmp_path, "\n".join( lines + [ "worktree_setup:", "  - |", "    make one", "    \tmake two" ] ) + "\n" )
    assert read_project_file( tree ).worktree_setup == ( "make one\n\tmake two\n", )


@pytest.mark.parametrize( "kind", ( "U+2028", "U+202E" ) )
def test_a_key_with_a_separator_or_a_mark_is_refused_for_the_character( tmp_path, kind ):
    """Ensures: detail 481 holds for a key too."""
    tree = write( tmp_path, GOOD + f'"{ODD_STRINGS[ kind ]}": 1\n' )
    assert read_fault( tree ) == "a key: holds a control character or text that cannot be encoded"


ODD_DOCUMENTS = {
    "a huge number as a key"     : GOOD + "? 0x" + "f" * 6000 + "\n: 1\n",     # the long form: a short key stops at 1024 characters
    "a huge number as a value"   : build_odd_file( "prefix", "0x" + "f" * 6000 ),
    "a huge number as a command" : build_odd_file( "worktree_setup", "0x" + "f" * 6000 ),
    "a deep nest"                : GOOD + "skill_groups: " + "[" * 3000 + "]" * 3000 + "\n",
    "a list as a key"            : GOOD + "? [ 1, 2 ]\n: 3\n",
    "a key with a surrogate"     : GOOD + '"a\\ud800": 1\n',
    "a key written twice"        : GOOD + "prefix: again\n",
    "a nested key written twice" : GOOD + "skill_groups: { a: 1, a: 2 }\n",
    "a tag"                      : GOOD + "extra: !!python/object/apply:os.system [ x ]\n",
    "a self-referring alias"     : GOOD + "extra: &a [ *a ]\n",
    "nothing but an alias"       : "*a\n",
}


@pytest.mark.parametrize( "name", sorted( ODD_DOCUMENTS ) )
def test_nothing_a_file_holds_leaves_the_reader_as_anything_but_its_refusal( tmp_path, name ):
    """Ensures: `read_fault` accepts a `ProjectFileError` alone."""
    assert read_fault( write( tmp_path, ODD_DOCUMENTS[ name ] ) )


def test_a_key_written_twice_is_refused_and_not_won_by_the_last( tmp_path ):
    """Ensures: the sentence."""
    assert read_fault( write( tmp_path, ODD_DOCUMENTS[ "a key written twice" ] ) ) == "a key is written twice"


def test_a_number_used_as_a_key_is_named_as_such( tmp_path ):
    """Ensures: the number is not written out."""
    assert read_fault( write( tmp_path, ODD_DOCUMENTS[ "a huge number as a key" ] ) ) == "a key that is not a string: not a key of the project file"


def test_a_check_that_raises_anything_else_is_still_the_readers_refusal( tmp_path, monkeypatch ):
    """Ensures: nothing else leaves the reader."""
    def fail( *arguments ):
        """Fail as an unforeseen value would."""
        raise KeyError( "secretword" )
    monkeypatch.setattr( project_file, "check_relative_path", fail )
    assert read_fault( write( tmp_path, GOOD ) ) == "cannot be checked"
