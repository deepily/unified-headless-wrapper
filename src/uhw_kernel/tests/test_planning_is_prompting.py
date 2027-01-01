"""
The pinned PiP checkout and its lock (AK3, AK4), on a local bare repository, no network.
"""
import io
import json
import subprocess
import types
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import cli, planning_is_prompting as pinned
from uhw_kernel.planning_is_prompting import PinError, pin_commit, read_pinned_commit, read_pinned_file

WHEN = ( 1798675509, ZoneInfo( "America/New_York" ) )      # 2026-12-30 19:05:09 in that zone


def git( directory, *arguments ):
    """Ensures: returns the output of git in `directory`, which must succeed."""
    return subprocess.run( [ "git", "-C", str( directory ), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *arguments ],
                           check=True, capture_output=True, text=True ).stdout.strip()


def commit_file( source, text ):
    """Ensures: `WORKFLOW.md` holds `text` in a new commit pushed to `origin`; returns it."""
    ( source / "WORKFLOW.md" ).write_text( text )
    git( source, "add", "WORKFLOW.md" )
    git( source, "commit", "-q", "-m", "c" )
    git( source, "push", "-q", "origin", "HEAD:main" )
    return git( source, "rev-parse", "HEAD" )


def build_fixture( tmp_path ):
    """Ensures: returns ( home, source ), the home's checkout cloned before the second commit."""
    bare, source, home = tmp_path / "pip.git", tmp_path / "source", tmp_path / "home"
    subprocess.run( [ "git", "init", "-q", "--bare", "-b", "main", str( bare ) ], check=True )
    subprocess.run( [ "git", "clone", "-q", str( bare ), str( source ) ], check=True, capture_output=True )
    commit_file( source, "first\n" )
    ( home / ".lupin" ).mkdir( parents=True )
    subprocess.run( [ "git", "clone", "-q", str( bare ), str( home / ".lupin" / "planning-is-prompting" ) ], check=True )
    return home, source


def read_lock( home ):
    """Ensures: the lock as written."""
    return json.loads( ( home / pinned.LOCK_PATH ).read_text() )


# ---------------------------------------------------------------- AK3


def test_a_missing_lock_is_named( tmp_path ):
    """Ensures: the lock's path is in the refusal."""
    home, _ = build_fixture( tmp_path )
    with pytest.raises( PinError, match="no planning-is-prompting lock at" ): read_pinned_commit( str( home ) )


def test_a_missing_checkout_is_named( tmp_path ):
    """Ensures: a lock with no checkout."""
    ( tmp_path / ".lupin" / "kernel" ).mkdir( parents=True )
    ( tmp_path / pinned.LOCK_PATH ).write_text( json.dumps( { "commit": "a" * 40 } ) )
    with pytest.raises( PinError, match="no planning-is-prompting checkout at" ): read_pinned_commit( str( tmp_path ) )


def test_a_folder_inside_another_repository_is_no_checkout( tmp_path ):
    """Ensures: git finding some parent repository does not count."""
    subprocess.run( [ "git", "init", "-q", str( tmp_path ) ], check=True )
    ( tmp_path / ".lupin" / "planning-is-prompting" ).mkdir( parents=True )
    ( tmp_path / ".lupin" / "kernel" ).mkdir()
    ( tmp_path / pinned.LOCK_PATH ).write_text( json.dumps( { "commit": "a" * 40 } ) )
    with pytest.raises( PinError, match="is not a git checkout" ): read_pinned_commit( str( tmp_path ) )


@pytest.mark.parametrize( "text, fault", [ ( "not json", "cannot be read" ), ( "[]", "cannot be read" ), ( "{}", "cannot be read" ),
                                           ( "[" * 100000, "cannot be read" ),
                                           ( '{ "commit": "main" }', "names no commit" ) ] )
def test_a_broken_lock_is_refused( tmp_path, text, fault ):
    """Ensures: no crash, and nothing of the lock quoted."""
    ( tmp_path / ".lupin" / "kernel" ).mkdir( parents=True )
    ( tmp_path / pinned.LOCK_PATH ).write_text( text )
    with pytest.raises( PinError, match=fault ): read_pinned_commit( str( tmp_path ) )


def test_another_head_is_refused_and_the_files_are_read_by_commit( tmp_path ):
    """Ensures: HEAD other than the lock's refuses; a changed working file is not what is read."""
    home, source = build_fixture( tmp_path )
    first = pin_commit( str( home ), "main", "rick", *WHEN )
    assert read_pinned_commit( str( home ) ) == first
    checkout = home / ".lupin" / "planning-is-prompting"
    ( checkout / "WORKFLOW.md" ).write_text( "edited\n" )
    assert read_pinned_file( str( home ), first, "WORKFLOW.md" ) == "first\n"
    with pytest.raises( PinError, match="holds no global/CLAUDE.md" ): read_pinned_file( str( home ), first, "global/CLAUDE.md" )
    git( checkout, "commit", "-q", "-am", "moved" )
    with pytest.raises( PinError, match=f"is not at the lock's commit {first}" ): read_pinned_commit( str( home ) )


# ---------------------------------------------------------------- AK4


@pytest.mark.parametrize( "name", [ "branch", "short", "full" ] )
def test_a_pin_resolves_the_name_to_the_full_id_after_a_fetch( tmp_path, name ):
    """Ensures: a later commit is fetched, checked out and locked, with time and login."""
    home, source = build_fixture( tmp_path )
    second = commit_file( source, "second\n" )
    argument = { "branch": "main", "short": second[ :8 ], "full": second }[ name ]
    assert pin_commit( str( home ), argument, "rick", *WHEN ) == second
    assert read_lock( home ) == { "commit": second, "pinned_at": "2026-12-30T19:05:09-05:00", "pinned_by": "rick" }
    assert list( read_lock( home ) ) == [ "commit", "pinned_at", "pinned_by" ]
    assert read_pinned_commit( str( home ) ) == second


@pytest.mark.parametrize( "argument", [ "0" * 40, "nothing", "--upload-pack=x" ] )
def test_an_unheld_commit_is_refused_and_no_lock_is_written( tmp_path, argument ):
    """Ensures: nothing is pinned."""
    home, _ = build_fixture( tmp_path )
    with pytest.raises( PinError, match="holds no commit" ): pin_commit( str( home ), argument, "rick", *WHEN )
    assert not ( home / pinned.LOCK_PATH ).exists()


def test_a_modified_checkout_is_refused( tmp_path ):
    """Ensures: an untracked file is a modification too, and nothing is written."""
    home, _ = build_fixture( tmp_path )
    ( home / ".lupin" / "planning-is-prompting" / "note" ).write_text( "x" )
    with pytest.raises( PinError, match="is modified" ): pin_commit( str( home ), "main", "rick", *WHEN )
    assert not ( home / pinned.LOCK_PATH ).exists()


def test_a_failed_fetch_pins_nothing_and_quotes_no_address( tmp_path ):
    """Ensures: the refusal carries none of git's words."""
    home, _ = build_fixture( tmp_path )
    git( home / ".lupin" / "planning-is-prompting", "remote", "set-url", "origin", str( tmp_path / "secretword" ) )
    with pytest.raises( PinError ) as caught: pin_commit( str( home ), "main", "rick", *WHEN )
    assert "fetch" in str( caught.value ) and "secretword" not in str( caught.value )


def test_a_failure_between_the_checkout_and_the_lock_leaves_every_launch_refused( tmp_path, monkeypatch ):
    """Ensures: the lock is written last."""
    home, source = build_fixture( tmp_path )
    pin_commit( str( home ), "main", "rick", *WHEN )
    commit_file( source, "second\n" )
    def fail( files ):
        """Ensures: the lock cannot be written."""
        raise OSError( "disk full" )
    monkeypatch.setattr( pinned, "write_launch_files", fail )
    with pytest.raises( OSError ): pin_commit( str( home ), "main", "rick", *WHEN )
    with pytest.raises( PinError, match="is not at the lock's commit" ): read_pinned_commit( str( home ) )


def test_the_command_pins_for_the_operators_login_and_refuses_with_one_line( tmp_path, monkeypatch ):
    """Ensures: `lupin planning-is-prompting pin` in the operator's shell, with no kernel."""
    home, _ = build_fixture( tmp_path )
    monkeypatch.setenv( "HOME", str( home ) )
    monkeypatch.setattr( cli.getpass, "getuser", lambda: "rick" )
    monkeypatch.setattr( cli, "read_application_zone", lambda environment: WHEN[ 1 ] )
    out, err = io.StringIO(), io.StringIO()
    assert cli.main( [ "planning-is-prompting", "pin", "main" ], out, err ) == 0
    assert out.getvalue() == f"pinned {read_lock( home )[ 'commit' ]}\n" and read_lock( home )[ "pinned_by" ] == "rick"
    assert cli.main( [ "planning-is-prompting", "pin", "nothing" ], out, err ) == 1
    assert err.getvalue().count( "\n" ) == 1 and "holds no commit" in err.getvalue()
    assert cli.main( [ "planning-is-prompting", "pin" ], out, err ) == 2


def test_the_zone_is_the_settings_app_timezone( monkeypatch ):
    """Ensures: the pin's time is written in the zone the settings name, read with no kernel."""
    manager = types.SimpleNamespace( get=lambda key, silent: { "app timezone": "America/New_York" }[ key ] )
    monkeypatch.setattr( cli, "read_lupin_root", lambda environment: "/root" )
    monkeypatch.setattr( cli, "read_launch_words", lambda environment: {} )
    monkeypatch.setattr( cli, "build_settings_reader", lambda environment, root, words: manager )
    assert cli.read_application_zone( {} ) == ZoneInfo( "America/New_York" )


def test_without_the_launch_variables_the_pin_refuses_with_one_line_and_writes_nothing( tmp_path, monkeypatch ):
    """Ensures: no time is written in a guessed zone."""
    home, _ = build_fixture( tmp_path )
    monkeypatch.setenv( "HOME", str( home ) )
    monkeypatch.delenv( "LUPIN_ROOT", raising=False )
    out, err = io.StringIO(), io.StringIO()
    assert cli.main( [ "planning-is-prompting", "pin", "main" ], out, err ) == 1
    assert err.getvalue().count( "\n" ) == 1 and not ( home / pinned.LOCK_PATH ).exists()


def test_a_symbolic_link_in_the_commit_is_refused_by_name( tmp_path ):
    """Ensures: the link's target path is never read as the file's text."""
    home, source = build_fixture( tmp_path )
    ( source / "linked.md" ).symlink_to( "WORKFLOW.md" )
    git( source, "add", "linked.md" )
    git( source, "commit", "-q", "-m", "link" )
    commit   = git( source, "rev-parse", "HEAD" )
    checkout = home / pinned.CHECKOUT_FOLDER
    git( checkout, "fetch", "-q", str( source ), "HEAD" )
    with pytest.raises( PinError, match="linked.md at .* is a symbolic link" ): read_pinned_file( str( home ), commit, "linked.md" )
