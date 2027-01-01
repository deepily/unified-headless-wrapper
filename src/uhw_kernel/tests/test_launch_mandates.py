"""
The two mandates files of a worktree: read only as plain files, and refused otherwise.

The ruling is Rick's: the kernel is not boxed, so it must not follow what a persona put at either name.
"""
import os
import stat

import pytest

from uhw_kernel import rendered_places
from uhw_kernel.launch import LaunchRefused, build_mandates
from uhw_kernel.tests.test_persona_host import Kit, run as run_steps
from uhw_kernel.tests.test_persona_host_shim_launch import install_real_launch, set_settings
from uhw_kernel.tests.test_rendered_places import no_snap, read_refused_respin

SECRET = "made-up-secret-7f3a9c"
NAMES  = ( "CLAUDE.md", "CLAUDE.local.md" )
CASES  = ( "link", "dangling link", "pipe", "socket", "device", "folder", "unreadable", "not UTF-8" )


def build_sentence( path, found ):
    """Ensures: the refusal's sentence, written out here so that a changed one is seen."""
    return ( f"the launch is refused: the kernel cannot take the persona's instructions from {path} ({found}); "
             "put a plain text file there or remove it, then launch again" )


def put_entry( tree, name, case, outside, monkeypatch ):
    """
    Put one thing the kernel must not read at a mandates name.

    Requires:
        - tree is the worktree; outside is a folder outside it, made already; case is one of `CASES`.

    Ensures:
        - returns the words the refusal says it found; a secret is in each file that holds content
    """
    path = os.path.join( tree, name )
    if case == "link":
        ( outside / "key" ).write_text( SECRET )
        os.symlink( outside / "key", path )
        return "a link"
    if case == "dangling link":
        os.symlink( outside / "absent", path )
        return "a link"
    if case == "pipe":
        os.mkfifo( path )
        return "a pipe"
    if case == "socket":
        os.mknod( path, stat.S_IFSOCK | 0o600 )
        return "a socket"
    if case == "device":                                    # only root makes a device node: the open of the name is given a real one
        real = os.open

        def open_device( target, flags, *arguments, **keywords ):
            """Open the null device where the mandates name is opened."""
            if target == name and flags == rendered_places.MANDATE_FLAGS: return real( os.devnull, flags )
            return real( target, flags, *arguments, **keywords )

        monkeypatch.setattr( rendered_places.os, "open", open_device )
        return "a device"
    if case == "folder":
        os.mkdir( path )
        with open( os.path.join( path, "inner" ), "w" ) as handle: handle.write( SECRET )
        return "a folder"
    if case == "unreadable":
        with open( path, "w" ) as handle: handle.write( SECRET )
        os.chmod( path, 0o000 )
        return "Permission denied"
    with open( path, "wb" ) as handle: handle.write( SECRET.encode() + b"\xff\xfe" )
    return "not UTF-8 text"


def find_secret_holders( folder, planted ):
    """Ensures: the plain files under `folder`, outside `planted`, that hold the secret."""
    found = []
    for root, folders, names in os.walk( folder ):
        for name in names:
            path = os.path.join( root, name )
            if path in planted or not stat.S_ISREG( os.lstat( path ).st_mode ): continue
            with open( path, "rb" ) as handle:
                if SECRET.encode() in handle.read(): found.append( path )
    return found


@pytest.mark.parametrize( "case", CASES )
@pytest.mark.parametrize( "name", NAMES )
def test_a_mandates_name_that_is_no_plain_text_file_refuses_the_launch( tmp_path, monkeypatch, name, case ):
    """Ensures: the refusal is recorded and told, nothing is written and no content leaks."""
    if case == "unreadable" and os.geteuid() == 0: pytest.skip( "root reads any file" )
    outside, seen = tmp_path / "elsewhere", {}
    outside.mkdir()

    def plant( tree ):
        """Take the rendered mandates copy away, so a write shows, and plant the entry."""
        os.unlink( os.path.join( tree, "AGENTS.md" ) )
        seen[ "found" ] = put_entry( tree, name, case, outside, monkeypatch )

    tree, errors, reasons, advised, state, launches = read_refused_respin( tmp_path, monkeypatch, False, plant )
    sentence = build_sentence( os.path.join( tree, name ), seen[ "found" ] )
    assert errors == [ sentence ] and reasons == [ "protected_folder_refused" ]
    assert len( advised ) == 1 and sentence in advised[ 0 ].body and SECRET not in str( advised[ 0 ] )
    assert state == "idle" and launches == 1 and not os.path.lexists( os.path.join( tree, "AGENTS.md" ) )
    planted = { os.path.join( tree, name ), os.path.join( tree, name, "inner" ), str( outside / "key" ) }
    assert find_secret_holders( tmp_path, planted ) == []


@pytest.mark.skipif( os.geteuid() == 0, reason="root opens any folder" )
def test_a_worktree_that_cannot_be_read_refuses_and_is_told( tmp_path, monkeypatch ):
    """Ensures: the accepted sentence of a worktree that cannot be opened."""
    seen = {}

    def lock( tree ):
        """Take every permission from the worktree."""
        seen[ "tree" ] = tree
        os.chmod( tree, 0o000 )

    try:
        tree, errors, reasons, advised, state, launches = read_refused_respin( tmp_path, monkeypatch, False, lock )
    finally:
        os.chmod( seen[ "tree" ], 0o755 )
    assert errors == [ rendered_places.GONE_SENTENCE.format( path=tree ) ] and reasons == [ "protected_folder_refused" ]
    assert len( advised ) == 1 and state == "idle" and launches == 1


@pytest.mark.parametrize( "name", NAMES )
def test_a_spawn_with_a_link_at_a_mandates_name_fails_with_the_word( tmp_path, name ):
    """Ensures: the spawn fails with the word, renders nothing and starts no engine."""
    async def go():
        """Run the test's steps."""
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        create = kit.host.create_tree

        def create_linked( main, root, persona_id ):
            """Make the tree with a link already at the name."""
            tree = create( main, root, persona_id )
            os.symlink( "/etc/hostname", os.path.join( tree[ "path" ], name ) )
            return tree

        kit.host.create_tree = create_linked
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "protected_folder_refused" and row.state == "closed"
        assert captured == [] and not os.path.exists( os.path.join( row.workspace, ".agents" ) )
        assert not os.path.exists( os.path.join( row.workspace, "AGENTS.md" ) )
        await kit.stop_all()
    run_steps( go() )


def test_plain_files_are_read_as_before_and_missing_ones_are_allowed( tmp_path ):
    """Ensures: empty without them; universal newlines; `CLAUDE.md` first."""
    assert build_mandates( tmp_path ) == ""
    ( tmp_path / "CLAUDE.local.md" ).write_bytes( b"two\r\n" )
    assert build_mandates( tmp_path ) == "two\n\n"
    ( tmp_path / "CLAUDE.md" ).write_bytes( "one é".encode() )
    assert build_mandates( tmp_path ) == "one é\n\ntwo\n\n"


def test_a_missing_worktree_is_refused_with_its_own_sentence( tmp_path ):
    """Ensures: the accepted sentence, not an empty copy of the mandates."""
    with pytest.raises( LaunchRefused ) as caught: build_mandates( tmp_path / "gone" )
    assert caught.value.sentence == rendered_places.GONE_SENTENCE.format( path=tmp_path / "gone" )


def test_a_read_that_fails_after_the_open_refuses( tmp_path, monkeypatch ):
    """Ensures: the system's words, and the descriptor closed."""
    ( tmp_path / "CLAUDE.md" ).write_text( SECRET )
    closed = []
    real_close = os.close

    def fail( *arguments, **keywords ):
        """Fail as a bad disk does."""
        raise OSError( 5, "Input/output error" )

    monkeypatch.setattr( rendered_places, "open", fail, raising=False )
    monkeypatch.setattr( rendered_places.os, "close", lambda descriptor: closed.append( descriptor ) or real_close( descriptor ) )
    with pytest.raises( LaunchRefused ) as caught: build_mandates( tmp_path )
    assert caught.value.sentence == build_sentence( tmp_path / "CLAUDE.md", "Input/output error" ) and len( closed ) == 2


def refuse_any_read( *arguments, **keywords ):
    """Raises: AssertionError, if the file is read."""
    raise AssertionError( "the file was read" )


@pytest.mark.parametrize( "name", NAMES )
def test_a_mandates_file_over_one_mebibyte_refuses_before_any_of_it_is_read( tmp_path, monkeypatch, name ):
    """Ensures: detail 468; a sparse file is enough, and the size is the open file's."""
    ( tmp_path / name ).touch()
    os.truncate( tmp_path / name, 1_048_577 )
    monkeypatch.setattr( rendered_places, "open", refuse_any_read, raising=False )
    with pytest.raises( LaunchRefused ) as caught: build_mandates( tmp_path )
    assert caught.value.sentence == build_sentence( tmp_path / name, "larger than 1 MiB" )


def test_a_mandates_file_of_exactly_one_mebibyte_is_read( tmp_path ):
    """Ensures: the limit itself is allowed."""
    ( tmp_path / "CLAUDE.md" ).write_bytes( b"a" * 1_048_576 )
    assert build_mandates( tmp_path ) == "a" * 1_048_576 + "\n"


def test_a_mandates_file_that_grows_after_its_size_was_read_is_refused( tmp_path, monkeypatch ):
    """Ensures: the read is bounded too."""
    ( tmp_path / "CLAUDE.md" ).write_text( "small" )

    def open_grown( descriptor, *arguments, **keywords ):
        """Ensures: the file grows between the check and the read."""
        os.truncate( tmp_path / "CLAUDE.md", 1_048_577 )
        return open( descriptor, *arguments, **keywords )

    monkeypatch.setattr( rendered_places, "open", open_grown, raising=False )
    with pytest.raises( LaunchRefused ) as caught: build_mandates( tmp_path )
    assert caught.value.sentence == build_sentence( tmp_path / "CLAUDE.md", "larger than 1 MiB" )


@pytest.mark.parametrize( "name", NAMES )
def test_a_mandates_file_with_a_second_name_refuses_before_any_of_it_is_read( tmp_path, monkeypatch, name ):
    """Ensures: Rick's ruling, part 2; a hard link is a plain file, and is refused all the same."""
    ( tmp_path / "key" ).write_text( SECRET )
    os.link( tmp_path / "key", tmp_path / name )
    monkeypatch.setattr( rendered_places, "open", refuse_any_read, raising=False )
    with pytest.raises( LaunchRefused ) as caught: build_mandates( tmp_path )
    assert caught.value.sentence == build_sentence( tmp_path / name, "a file with a second name" )
    assert SECRET not in caught.value.sentence
