"""
Acceptance tests for Kernel-6: a launch refuses a shim that is absent or fails.

Written from the plan's acceptance cells alone, apart from the code they test. The persona host launches through the real `build_launch` with the shim file swapped for a test file, on each class of host. A refused launch is a failed spawn of an engine the kernel refused, with the cause named. The self-test is the file run with `--self-test`, and a good answer is `{ "self_test": "ok" }` with exit 0.
"""
import os
import shutil
import stat

import pytest

from uhw_kernel import launch, persona_host
from uhw_kernel.tests.test_persona_host import Kit, run
from uhw_kernel.tests.test_persona_host_shim_launch import install_real_launch, set_settings
from uhw_kernel.tests.test_shim_request_policy_acceptance import SHIM_FILE

GOOD_TEXT  = SHIM_FILE.read_text( encoding="utf-8" ) if SHIM_FILE.is_file() else ""
BAD_FILES  = { "exit_code"    : ( "import sys\nsys.exit( 1 )\n", "exit" ),
               "wrong_answer" : ( "print( '{\"self_test\": \"no\"}' )\n", "wrong answer" ),
               "not_json"     : ( "print( 'hello' )\n", "wrong answer" ),
               "hangs"        : ( "import time\ntime.sleep( 60 )\n", "timed out" ) }


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """No engine binary resolves to a snap install."""
    monkeypatch.setattr( shutil, "which", lambda name: f"/usr/local/bin/{name}" )


def find_bound_name():
    """
    Find the named constant that bounds the self-test, in `launch` or `persona_host`.

    Ensures:
        - returns ( module, name ) of a module-level number whose name holds `SELF_TEST` and `SECONDS`

    Raises:
        - AssertionError when no module holds one: the plan requires a named constant, as `VERSION_SECONDS` is one
    """
    for module in ( launch, persona_host ):
        for name in dir( module ):
            if "SELF_TEST" in name and "SECONDS" in name and isinstance( getattr( module, name ), ( int, float ) ): return module, name
    raise AssertionError( "no named bound for the self-test (a constant with SELF_TEST and SECONDS in its name)" )


def point_shim_at( monkeypatch, path ):
    """
    Make the launch use the file at `path` as the shim file.

    Ensures:
        - `launch.SHIM_FILE` is `path` for the rest of the test

    Raises:
        - AssertionError when `launch` has no `SHIM_FILE`
    """
    assert hasattr( launch, "SHIM_FILE" ), "launch names the shim file SHIM_FILE (L1); rename here if it moved"
    monkeypatch.setattr( launch, "SHIM_FILE", path )


def write_shim( tmp_path, name, text, mode=0o644 ):
    """
    Write a stand-in shim file and return its path.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - the file holds `text` with the given mode
    """
    ( tmp_path / "shims" ).mkdir( exist_ok=True )
    path = tmp_path / "shims" / f"{name}.py"
    path.write_text( text, encoding="utf-8" )
    os.chmod( path, mode )
    return path


def read_refusal( kit, persona_id ):
    """
    Return everything the kernel said about a refused spawn, as one lower-case text.

    Ensures:
        - holds the row's spawn reason and detail and every record the kit wrote
    """
    row = kit.registry.get_row( persona_id )
    return ( str( row.spawn ) + " " + str( kit.records ) ).lower()


@pytest.mark.parametrize( "host_class", [ "production", "development", "test" ] )
@pytest.mark.parametrize( "case", [ "absent", "unreadable", *sorted( BAD_FILES ) ] )
def test_a_shim_that_is_absent_unreadable_or_fails_its_self_test_refuses_the_spawn_naming_the_cause( tmp_path, monkeypatch, host_class, case ):
    """
    Verify each fault refuses the launch, on each class of host, with the cause named.

    Requires:
        - the hung file is cut by the self-test's named bound, which the test sets to a fraction of a second

    Ensures:
        - the row ends closed, its spawn failed with reason `engine_refused`, and no engine process is recorded
        - the kernel's words name the cause: absent, unreadable, exit code, wrong answer or timed out

    Raises:
        - AssertionError when the spawn goes ahead or the cause is not named
    """
    if case == "unreadable" and os.geteuid() == 0: pytest.skip( "root reads every file" )
    if case == "hangs":
        module, name = find_bound_name()
        monkeypatch.setattr( module, name, 0.5 )
    if case == "absent":       path, cause = tmp_path / "shims" / "missing.py", "absent"
    elif case == "unreadable": path, cause = write_shim( tmp_path, "locked", GOOD_TEXT, 0 ), "unreadable"
    else:                      path, cause = write_shim( tmp_path, case, BAD_FILES[ case ][ 0 ] ), BAD_FILES[ case ][ 1 ]
    point_shim_at( monkeypatch, path )

    async def go():
        """Spawn under the broken file and read the row."""
        kit, captured = Kit( tmp_path ), []
        set_settings( kit, 0, "deny", host_class )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "closed" and row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "engine_refused", row.spawn
        assert row.process_id is None
        assert cause in read_refusal( kit, persona_id ), read_refusal( kit, persona_id )
        await kit.stop_all()
    run( go() )


def test_a_good_shim_launches_and_the_self_test_ran_before_the_engine_started( tmp_path, monkeypatch ):
    """
    Verify a file that answers `{ "self_test": "ok" }` with exit 0 launches the persona.

    Requires:
        - a copy of the real shim, with a line appended to the self-test's branch that records each run

    Ensures:
        - the spawn leaves the row idle with a process, and the file was run with `--self-test` at least once

    Raises:
        - AssertionError when the spawn is refused or the self-test never ran
    """
    marker = tmp_path / "ran-self-test.flag"
    probe  = "import os, sys\nif '--self-test' in sys.argv: open( " + repr( str( marker ) ) + ", 'a' ).close()\n"
    point_shim_at( monkeypatch, write_shim( tmp_path, "good", probe + GOOD_TEXT ) )

    async def go():
        """Spawn under the good file."""
        kit, captured = Kit( tmp_path ), []
        set_settings( kit, 0, "deny", "test" )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.state == "idle" and row.process_id is not None, row.spawn
        assert marker.exists(), "the launch did not run the shim's self-test"
        await kit.stop_all()
    run( go() )


def test_a_respin_runs_the_self_test_too_and_a_fault_found_then_refuses_it( tmp_path, monkeypatch ):
    """
    Verify a re-spin runs the self-test and refuses a file gone bad.

    Ensures:
        - after a good spawn, the shim file is replaced by one that exits 1; the re-spin writes `session.resume_deferred` with the cause and leaves the row idle without a process
        - with the good file back, a second re-spin launches again

    Raises:
        - AssertionError when the re-spin goes ahead on the bad file
    """
    good = write_shim( tmp_path, "good", GOOD_TEXT )
    bad  = write_shim( tmp_path, "bad", BAD_FILES[ "exit_code" ][ 0 ] )
    point_shim_at( monkeypatch, good )

    async def go():
        """Spawn, break the file, re-spin, mend it, re-spin."""
        kit, captured = Kit( tmp_path ), []
        set_settings( kit, 0, "deny", "test" )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            assert kit.registry.get_row( persona_id ).state == "idle"
            monkeypatch.setattr( launch, "SHIM_FILE", bad )
            assert ( await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } ) ).status_code == 202
            await kit.finish()
            deferred = [ data for kind, data in kit.records if kind == "session.resume_deferred" ]
            assert deferred and deferred[ -1 ][ "reason" ] == "respin_failed" and "exit" in str( deferred[ -1 ][ "error" ] ).lower(), deferred
            assert kit.registry.get_row( persona_id ).process_id is None
            monkeypatch.setattr( launch, "SHIM_FILE", good )
            assert ( await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } ) ).status_code == 202
            await kit.finish()
        assert kit.registry.get_row( persona_id ).state == "idle" and kit.registry.get_row( persona_id ).process_id is not None
        await kit.stop_all()
    run( go() )


def test_the_unreadable_file_stays_unreadable_for_the_test_user( tmp_path ):
    """
    Verify the stand-in for an unreadable file is mode 0 and unreadable.

    Ensures:
        - `os.access` finds no read permission on it, unless the test runs as root

    Raises:
        - AssertionError when the stand-in is readable
    """
    if os.geteuid() == 0: pytest.skip( "root reads every file" )
    path = write_shim( tmp_path, "locked", "x", 0 )
    assert not os.access( path, os.R_OK ) and stat.S_IMODE( path.stat().st_mode ) == 0
