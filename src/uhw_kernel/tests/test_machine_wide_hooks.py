"""
The machine-wide hook file, made before a launch (the box's evening amendment).

The box holds `~/.gemini/config/hooks.json` read-only, and an absent file cannot be held.
"""
import asyncio
import os
import pwd
import stat
from dataclasses import replace
from types import SimpleNamespace

import pytest

from uhw_kernel import engine_account_host, launch, rendered_places
from uhw_kernel.tests import vetted_file_guard
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row
from uhw_kernel.tests.test_launch_box import FakeAdmission, make_host
from uhw_kernel.tests.test_persona_host import Kit


def build_path( home ):
    """Ensures: the machine-wide hook file's path under a home."""
    return os.path.join( str( home ), ".gemini", "config", "hooks.json" )


def test_an_absent_file_is_made_holding_an_empty_object( tmp_path ):
    """Ensures: the file, its folders and `projects` are made, with no fault and nothing else."""
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    with open( build_path( tmp_path ), encoding="utf-8" ) as handle: assert handle.read() == "{}"
    assert sorted( os.listdir( os.path.dirname( build_path( tmp_path ) ) ) ) == [ "hooks.json", "projects" ]


def test_a_second_call_leaves_the_projects_folder_and_what_is_in_it( tmp_path ):
    """Ensures: the same folder, and what an engine wrote there stays."""
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    projects = tmp_path / ".gemini" / "config" / "projects"
    ( projects / "one.json" ).write_text( "mine" )
    before = os.lstat( projects )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    assert ( projects / "one.json" ).read_text() == "mine" and ( os.lstat( projects ).st_ino, os.lstat( projects ).st_mode ) == ( before.st_ino, before.st_mode )


@pytest.mark.parametrize( "mask", [ 0o000, 0o077 ] )
def test_an_absent_tmux_folder_is_made_for_the_owner_alone( tmp_path, monkeypatch, mask ):
    """Ensures: `tmux-<user number>` is made `0700`, so the box has it to hide."""
    monkeypatch.setattr( engine_account_host, "TMUX_FOLDER", str( tmp_path / "tmux-{number}" ) )
    before = os.umask( mask )
    try: assert engine_account_host.make_shared_hook_file( str( tmp_path / "home" ) ) is None
    finally: os.umask( before )
    assert stat.S_IMODE( os.lstat( tmp_path / f"tmux-{os.getuid()}" ).st_mode ) == 0o700


@pytest.mark.parametrize( "kind", [ "folder", "link", "file" ] )
def test_whatever_has_the_tmux_name_stays_and_nothing_is_said( tmp_path, monkeypatch, kind ):
    """Ensures: no change of mode, no link followed, and the hook file is made all the same."""
    monkeypatch.setattr( engine_account_host, "TMUX_FOLDER", str( tmp_path / "tmux-{number}" ) )
    folder = tmp_path / f"tmux-{os.getuid()}"
    if kind == "folder":
        folder.mkdir()
        os.chmod( folder, 0o750 )
    elif kind == "link": folder.symlink_to( tmp_path / "gone" )
    else: folder.write_text( "mine" )
    before = os.lstat( folder )
    assert engine_account_host.make_shared_hook_file( str( tmp_path / "home" ) ) is None
    assert ( os.lstat( folder ).st_ino, os.lstat( folder ).st_mode ) == ( before.st_ino, before.st_mode ) and not ( tmp_path / "gone" ).exists()


def test_a_tmux_folder_that_cannot_be_made_stops_nothing( tmp_path, monkeypatch ):
    """Ensures: nothing is raised or said, and the hook file is made."""
    monkeypatch.setattr( engine_account_host, "TMUX_FOLDER", str( tmp_path / "no" / "tmux-{number}" ) )
    assert engine_account_host.make_shared_hook_file( str( tmp_path / "home" ) ) is None
    assert os.path.isfile( build_path( tmp_path / "home" ) )


def test_the_tmux_folder_is_the_one_the_box_hides():
    """Ensures: the kernel's path and the trust gate's are one."""
    box_line = pytest.importorskip( "uhw_trust_gate.box_line" )
    assert engine_account_host.TMUX_FOLDER == box_line.TMUX_FOLDER


def test_a_config_folder_that_stands_keeps_its_mode_and_gains_the_projects_folder( tmp_path ):
    """Ensures: nothing that stands is changed."""
    config = tmp_path / ".gemini" / "config"
    config.mkdir( parents=True )
    os.chmod( config, 0o750 )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    assert stat.S_IMODE( os.lstat( config ).st_mode ) == 0o750 and ( config / "projects" ).is_dir()


@pytest.mark.parametrize( "mask", [ 0o000, 0o077 ] )
def test_a_config_and_projects_made_here_are_the_owners_alone_under_any_umask( tmp_path, mask ):
    """Ensures: both are `0700`."""
    before = os.umask( mask )
    try: assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    finally: os.umask( before )
    config = tmp_path / ".gemini" / "config"
    assert [ stat.S_IMODE( os.lstat( folder ).st_mode ) for folder in ( config, config / "projects" ) ] == [ 0o700, 0o700 ]


@pytest.mark.parametrize( "kind", [ "link", "dangling link", "file" ] )
def test_whatever_has_the_projects_name_stays_and_nothing_is_said( tmp_path, kind ):
    """Ensures: no refusal, no link followed, and the hook file is made all the same."""
    projects, target = tmp_path / ".gemini" / "config" / "projects", tmp_path / "target"
    projects.parent.mkdir( parents=True )
    if kind == "file": projects.write_text( "mine" )
    else:
        if kind == "link": target.mkdir()
        projects.symlink_to( target )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    if kind == "file": assert projects.read_text() == "mine"
    else: assert os.readlink( projects ) == str( target ) and target.exists() == ( kind == "link" )
    assert ( projects.parent / "hooks.json" ).read_text() == "{}"


def test_a_linked_config_folder_gains_nothing_through_the_link( tmp_path ):
    """Ensures: no projects folder is made behind a link; the box refuses that folder itself."""
    target = tmp_path / "target"
    target.mkdir()
    ( tmp_path / ".gemini" ).mkdir()
    ( tmp_path / ".gemini" / "config" ).symlink_to( target )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    assert os.listdir( target ) == [ "hooks.json" ]


def test_a_launch_over_a_linked_projects_folder_goes_on( tmp_path ):
    """Ensures: the host's step before a launch refuses nothing; the box judges the link."""
    host     = make_host( tmp_path, FakeAdmission( False ) )
    projects = os.path.join( host.home, ".gemini", "config", "projects" )
    os.makedirs( os.path.dirname( projects ) )
    os.symlink( tmp_path, projects )
    host.make_hook_file_before_launch()
    assert os.readlink( projects ) == str( tmp_path )


@pytest.mark.parametrize( "text, fault", [ ( "mine", None ), ( "", "it is empty" ) ] )
def test_a_file_that_stands_is_not_touched_and_an_empty_one_is_said( tmp_path, text, fault ):
    """Ensures: the content and the file itself stay."""
    os.makedirs( os.path.dirname( build_path( tmp_path ) ) )
    with open( build_path( tmp_path ), "w", encoding="utf-8" ) as handle: handle.write( text )
    before = os.lstat( build_path( tmp_path ) ).st_ino
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) == fault
    with open( build_path( tmp_path ), encoding="utf-8" ) as handle: assert handle.read() == text
    assert os.lstat( build_path( tmp_path ) ).st_ino == before and sorted( os.listdir( os.path.dirname( build_path( tmp_path ) ) ) ) == [ "hooks.json", "projects" ]


@pytest.mark.parametrize( "kind", [ "link", "dangling link", "folder", "pipe" ] )
def test_something_else_at_the_name_stays_and_is_said( tmp_path, kind ):
    """Ensures: a link, folder or pipe stays, no link is followed, nothing waits on a pipe."""
    path, target = build_path( tmp_path ), tmp_path / "target"
    os.makedirs( os.path.dirname( path ) )
    if kind == "folder": os.mkdir( path )
    elif kind == "pipe": os.mkfifo( path )
    else:
        if kind == "link": target.write_text( "mine" )
        os.symlink( target, path )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) == "something other than a plain file stands at its name"
    if kind == "folder": assert os.path.isdir( path )
    elif kind == "pipe": assert stat.S_ISFIFO( os.lstat( path ).st_mode )
    else: assert os.readlink( path ) == str( target )
    assert target.read_text() == "mine" if kind == "link" else not target.exists()
    assert sorted( os.listdir( os.path.dirname( path ) ) ) == [ "hooks.json", "projects" ]


@pytest.mark.parametrize( "cause", [ "a file at the folder", "a dangling link at the folder", "a folder that cannot be written" ] )
def test_a_file_that_cannot_be_made_is_said_and_raises_nothing( tmp_path, cause ):
    """Ensures: the fault says it could not be made, with the system's words."""
    path = build_path( tmp_path )
    ( tmp_path / ".gemini" ).mkdir()
    if cause == "a file at the folder": ( tmp_path / ".gemini" / "config" ).write_text( "" )
    elif cause == "a dangling link at the folder": os.symlink( tmp_path / "gone", tmp_path / ".gemini" / "config" )
    else: os.mkdir( tmp_path / ".gemini" / "config", 0o500 )
    try: fault = engine_account_host.make_shared_hook_file( str( tmp_path ) )
    finally:
        if cause == "a folder that cannot be written": os.chmod( tmp_path / ".gemini" / "config", 0o700 )
    assert fault.startswith( "it could not be made: " ) and not os.path.lexists( path )


def test_a_launch_that_loses_the_race_keeps_the_others_file( tmp_path, monkeypatch ):
    """Ensures: a file made just before the link stays, and no temporary file is left."""
    path, real = build_path( tmp_path ), os.link

    def link_second( source, target, **folders ):
        """Make the other launch's file, then link."""
        with open( target, "w", encoding="utf-8" ) as handle: handle.write( "the other's" )
        real( source, target, **folders )

    monkeypatch.setattr( rendered_places.os, "link", link_second )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) is None
    with open( path, encoding="utf-8" ) as handle: assert handle.read() == "the other's"
    assert sorted( os.listdir( os.path.dirname( path ) ) ) == [ "hooks.json", "projects" ]


def test_a_write_that_fails_leaves_no_file_at_the_name( tmp_path, monkeypatch ):
    """Ensures: a full disk leaves neither an empty file nor a temporary one."""
    def fail( descriptor ):
        """Refuse the flush to disk."""
        raise OSError( 28, "No space left on device" )

    monkeypatch.setattr( rendered_places.os, "fsync", fail )
    assert engine_account_host.make_shared_hook_file( str( tmp_path ) ) == "it could not be made: No space left on device"
    assert os.listdir( os.path.dirname( build_path( tmp_path ) ) ) == [ "projects" ]


def test_the_host_logs_the_fault_once_and_the_launch_goes_on( tmp_path ):
    """Ensures: two spawns over an empty file give one record, and both personas start."""
    async def run():
        """Spawn two personas."""
        kit = Kit( tmp_path )
        os.makedirs( os.path.dirname( build_path( kit.host.home ) ) )
        with open( build_path( kit.host.home ), "w", encoding="utf-8" ): pass
        async with kit.client() as client:
            first, second = await kit.spawn( client ), await kit.spawn( client )
            await kit.finish()
            assert [ kit.registry.get_row( persona_id ).state for persona_id in ( first, second ) ] == [ "idle", "idle" ]
            assert [ data for kind, data in kit.records if kind == "engine.hook_file_unusable" ] == [ { "path": build_path( kit.host.home ), "reason": "it is empty" } ]
            await kit.stop_all()

    asyncio.run( run() )


def test_a_record_that_cannot_be_written_refuses_no_launch( tmp_path, capsys ):
    """Ensures: a failing kernel log leaves one line on standard error and raises nothing."""
    host = make_host( tmp_path, FakeAdmission( False ) )
    os.makedirs( build_path( host.home ) )

    def fail( kind, data ):
        """Refuse the record."""
        raise RuntimeError( "the log is closed" )

    host.write_kernel_record = fail
    host.make_hook_file_before_launch()
    assert capsys.readouterr().err == "uhw-kernel: the record of the machine-wide hook file's fault was not written: RuntimeError\n"


@pytest.mark.parametrize( "engine", [ "agy", "jetski" ] )
def test_the_file_stands_before_the_boxs_line_is_built( tmp_path, engine ):
    """Ensures: on the host's launch path the file stands before the box's line is built."""
    host, seen = make_host( tmp_path, FakeAdmission( True ) ), []
    row = make_row( tmp_path )
    row = SimpleNamespace( persona_id=row.persona_id, sender_id=row.sender_id, workspace=row.workspace, conversation_id=None, trial=True )      # a trial has no project to read
    host.registry.update_row, host.build_persona_launch = lambda persona_id, fields: None, launch.build_launch
    os.makedirs( host.get_persona_directory( row.persona_id ) )

    def box( line ):
        """Note whether the file stands, and box nothing."""
        seen.append( os.path.isfile( build_path( host.home ) ) )
        return line

    host.build_launch_with_files( make_manifest( engine=engine ), row, replace( make_context( tmp_path ), box=box ) )
    assert seen == [ True ]


def test_a_spawn_makes_the_file_under_the_kernels_home_and_leaves_the_accounts( tmp_path ):
    """Ensures: a spawn makes the file under the host's home, and the account's is unchanged."""
    account = build_path( pwd.getpwuid( os.getuid() ).pw_dir )

    def read_account():
        """Return the account's own file's bytes, or None when nothing has the name."""
        if not os.path.lexists( account ): return None
        with open( account, "rb" ) as handle: return handle.read()

    async def run():
        """Spawn one persona and look."""
        kit = Kit( tmp_path )
        async with kit.client() as client:
            await kit.spawn( client )
            await kit.finish()
            with open( build_path( kit.host.home ), encoding="utf-8" ) as handle: assert handle.read() == "{}"
            await kit.stop_all()

    before = read_account()
    asyncio.run( run() )
    assert read_account() == before


def test_the_guard_trips_on_each_write_into_the_watched_engine_folder( tmp_path, monkeypatch, guard_the_accounts_vetted_file ):
    """
    Verify the autouse guard sees a write into the account's `~/.gemini`, and no read.

    The guard is pointed at a folder in the temporary folder, so the account's own is never touched.
    """
    touched, folder = guard_the_accounts_vetted_file, tmp_path / "home" / ".gemini"
    folder.mkdir( parents=True )
    ( folder / "there" ).write_text( "" )
    ( tmp_path / "outside" ).write_text( "" )
    monkeypatch.setitem( vetted_file_guard.state, "watched_folder", str( folder ) )
    open( folder / "there" ).close()
    os.listdir( folder )
    assert touched == []
    engine_account_host.make_shared_hook_file( str( tmp_path / "home" ) )
    assert { event for event, _ in touched } >= { "os.mkdir", "open", "os.link" }
    touched.clear()
    os.symlink( tmp_path / "outside", folder / "link" )
    os.rename( folder / "link", folder / "moved" )
    os.remove( folder / "moved" )
    open( folder / "there", "a" ).close()
    assert [ event for event, _ in touched ] == [ "os.symlink", "os.rename", "os.rename", "os.remove", "open" ]
    touched.clear()


def test_the_guard_watches_the_real_homes_engine_folder():
    """Ensures: the watched folder is under the home of the password database, never `HOME`."""
    assert vetted_file_guard.state[ "watched_folder" ] == os.path.join( pwd.getpwuid( os.getuid() ).pw_dir, ".gemini" )
