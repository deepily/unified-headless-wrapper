"""
Lifecycle-9 on the test VM, under the unit: the start ends a hand-made scope.

The scope carries the name of a row the start settles.

Marked `testvm` and deselected by default. Run it alone through `bash -ic`, so the test account's variables load.
The test VM runs one kernel per host, so no other test VM test runs meanwhile.

Probe 6 found that the kernel under the unit does not take a home of the test's own.
The unit therefore runs on the account's home.
The test plants one row found `provisioning` in the account's registry, with a fresh `jobs.json` when there is none.
It then makes `lupin-persona-<id>.scope` by hand, running `sleep`, and starts the unit.
When the kernel answers, the hand-made scope is gone and one `session.scope_ended` names it.
At its end the test stops and removes the unit, stops the scope, and removes the planted row and any `jobs.json` it wrote.
Port 8000 is never restarted, no engine is launched, and nothing writes under lupin's checkout.
"""
import os
import secrets
import subprocess
import time

import pytest

from uhw_kernel.kernel_clock import get_now
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.scope_ending import build_scope_name
from uhw_kernel.tests.signed_in_client import build_test_account_root, read_test_account, wait_for_health
from uhw_kernel.tests.test_kernel_testvm import run_command
from uhw_kernel.tests.test_restart_testvm import ( ACCOUNT_HOME, RECORD_SECONDS, START_SECONDS, get_journal_mark, get_present_seconds, install_unit,
                                                   list_persona_scopes, read_journal_tail, wait_for_kernel, wait_for_records, write_fresh_jobs )
from uhw_kernel.tests.test_stop_testvm import LOG_ZONE, UNIT_FILE, UNIT_NAME, run_user_systemctl

pytestmark = pytest.mark.testvm

SCOPE_SECONDS = 30


def is_scope_active( scope ):
    """Ensures: True while the user manager reports the scope `active`."""
    return run_user_systemctl( "is-active", scope, check=False ).stdout.strip() == "active"


def plant_provisioning_row( registry_path, persona_id ):
    """
    Add one row found `provisioning` to the registry, as a killed spawn leaves it.

    Requires:
        - no kernel runs on the registry

    Ensures:
        - the registry holds its rows as before, and one more, `persona_id`, state `provisioning`, no process

    Raises:
        - RegistryError when the registry cannot be read
    """
    registry = Registry( registry_path )
    registry.load()
    registry.rows[ persona_id ] = PersonaRow( persona_id, "implementer", "agy", "m", "uhw", "agy.cli@uhw.deepily.ai", "/nonexistent", state="provisioning" )
    registry.flush()


def remove_row( registry_path, persona_id ):
    """
    Remove the planted row from the registry once no kernel runs on it.

    Ensures:
        - the row is gone; every other row stands; an absent row changes nothing

    Raises:
        - RegistryError when the registry cannot be read
    """
    registry = Registry( registry_path )
    registry.load()
    if registry.rows.pop( persona_id, None ) is not None: registry.flush()


def test_lifecycle_9_a_start_under_the_unit_ends_a_scope_of_a_settled_rows_name_before_it_reports_ready( tmp_path ):
    """
    Lifecycle-9, its test VM clause.

    Requires:
        - no `lupin-kernel.service` installed, no kernel answering, no persona scope
        - the test account's variables set (through `bash -ic`), port 8000 serving

    Ensures:
        - the hand-made scope is active before the start, and gone once the kernel answers
        - exactly one `session.scope_ended { scope, found_at: start, state_found: provisioning }` since the start, naming it
        - in `finally`: the unit stopped, removed and reset; the scope stopped; the planted row and a written `jobs.json` removed

    Raises:
        - AssertionError for a precondition, a clause or a failure of the harness
    """
    email, _ = read_test_account()
    wait_for_health()
    assert not UNIT_FILE.exists(), f"{UNIT_FILE} is already installed: this test never installs over a unit"
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    assert not list_persona_scopes(), f"persona scopes are left from an earlier run: {list_persona_scopes()}"

    built            = build_test_account_root( tmp_path / "copy", email )
    environment      = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment[ "LUPIN_ROOT" ] = built[ "environment" ][ "LUPIN_ROOT" ]
    kernel_directory = ACCOUNT_HOME / ".lupin" / "kernel"
    registry_path    = kernel_directory / "registry.json"
    persona_id       = secrets.token_hex( 4 )
    scope            = build_scope_name( persona_id )
    jobs_written, holder, planted = None, None, False
    try:
        if not ( kernel_directory / "jobs.json" ).exists(): jobs_written = write_fresh_jobs( kernel_directory )
        plant_provisioning_row( registry_path, persona_id )
        planted = True
        holder  = subprocess.Popen( [ "systemd-run", "--user", "--scope", f"--unit={scope.removesuffix( '.scope' )}", "sleep", "600" ],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
        deadline = time.monotonic() + SCOPE_SECONDS
        while not is_scope_active( scope ) and time.monotonic() < deadline: time.sleep( 0.5 )
        assert is_scope_active( scope ), f"the hand-made scope {scope} never became active"

        install_unit( environment, None )
        since, mark = get_present_seconds(), get_journal_mark()
        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        assert wait_for_kernel( RECORD_SECONDS ), f"no kernel answers after the unit's start: {read_journal_tail( mark, 20 )}"
        assert not is_scope_active( scope ), f"{scope} is still active when the kernel answers"
        assert holder.wait( timeout=SCOPE_SECONDS ) is not None
        ended = [ envelope[ "data" ] for envelope in wait_for_records( kernel_directory / "log", "session.scope_ended", since, 10 ) ]
        print( f"\nLifecycle-9 at {get_now( LOG_ZONE ).isoformat()}: {ended}" )
        assert [ record for record in ended if record[ "scope" ] == scope ] == [
            { "persona_id": persona_id, "scope": scope, "found_at": "start", "state_found": "provisioning" } ], ended
    finally:
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        subprocess.run( [ "systemctl", "--user", "stop", scope ], capture_output=True, timeout=60 )
        if holder is not None and holder.poll() is None: holder.kill()
        if UNIT_FILE.exists(): UNIT_FILE.unlink()
        run_user_systemctl( "daemon-reload", check=False )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        if planted: remove_row( registry_path, persona_id )
        if jobs_written and os.path.exists( jobs_written ): os.unlink( jobs_written )
    assert not UNIT_FILE.exists() and not is_scope_active( scope )
