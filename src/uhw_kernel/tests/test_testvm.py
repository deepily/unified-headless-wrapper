"""
Tests that run on the test VM against real Lupin settings, port 8000, and `agy`.

Every test carries the `testvm` marker and is deselected by default (`-m "not testvm"`).
Prerequisites: the destructive-test server answers on port 8000, `agy` is signed in, and
`LUPIN_ROOT` names Lupin's checkout. The three Lupin settings must be present in
`[Lupin: Testing]`. Nothing here writes under `/mnt/lupin-data/lupin`. Tests that alter
settings or sign-in state use an isolated copy or an empty home folder.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uhw_kernel.__main__ import main, run_start_checks
from uhw_kernel.engine_account import EngineAccount
from uhw_kernel.engine_account_host import AccountMonitor, run_process
from uhw_kernel.settings_digest import compute_settings_digest
from uhw_kernel.tests.start_support import BLOCK_WORD, LAUNCH_VALUE, LUPIN_CHECKOUT
from uhw_kernel.tests.project_paths import get_project_root, get_source_root

pytestmark = pytest.mark.testvm

REAL_ENVIRONMENT = { "LUPIN_ROOT": LUPIN_CHECKOUT, "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }
CAPTURES         = get_project_root() / "src" / "captures"


def require_lupin_row_190_deployed():
    """
    Fail the test if lupin's deployed settings lack the start request timeout key.

    Requires:
        - `LUPIN_CHECKOUT` points to a checkout containing `src/conf/lupin-app.ini`.

    Ensures:
        - Returns normally when `kernel lupin start request timeout seconds` appears in `src/conf/lupin-app.ini`.

    Raises:
        - `AssertionError` with a reason message when the setting is missing, failing instead of skipping.
        - `OSError` when `src/conf/lupin-app.ini` cannot be read.
    """
    settings = ( Path( LUPIN_CHECKOUT ) / "src/conf/lupin-app.ini" ).read_text( encoding="utf-8" )
    assert "kernel lupin start request timeout seconds" in settings, "refuses until lupin row 190 is deployed: the setting is not in lupin's settings file yet"


def start_on_the_real_files():
    """
    Run start checks on Lupin's real settings, real key, and port 8000.

    Ensures:
        - Returns the resulting StartState without modifying files on disk.

    Raises:
        - nothing
    """
    require_lupin_row_190_deployed()
    return run_start_checks( REAL_ENVIRONMENT, os.path.expanduser( "~" ), reset_singleton=True )


def test_connection_1_the_first_request_to_port_8000_is_admitted():
    """
    Verify that startup connects to port 8000 and loads email-formatted approver logins.

    Ensures:
        - `state.connection.url` equals `http://localhost:8000`.
        - `state.approver_accounts` is a dict whose keys all contain `@`, matching Lupin's login format.

    Raises:
        - AssertionError when the connection URL or approver account keys do not match expectations.
    """
    state = start_on_the_real_files()
    assert state.connection.url == "http://localhost:8000" and isinstance( state.approver_accounts, dict )
    assert all( "@" in login for login in state.approver_accounts )                         # the keys are logins, as Lupin's real answer has them


def test_settings_4_the_kernel_starts_on_lupins_real_settings_under_the_testing_block():
    """
    Verify the kernel starts on Lupin's real settings under the Testing block.

    Startup reads `kernel lupin start request timeout seconds`. The test fails until that setting is deployed.

    Ensures:
        - The active settings block is `Lupin: Testing` and `kernel host class` is `test`.
        - The `t15_kernel_settings_for_lupin_files.py` capture check exits with code 0.

    Raises:
        - AssertionError when the settings state or capture check fails.
    """
    state = start_on_the_real_files()
    assert state.settings_block == "Lupin: Testing" and state.values[ "kernel host class" ] == "test"
    check = CAPTURES / "t15_kernel_settings_for_lupin_files.py"
    assert subprocess.run( [ "python3", str( check ), "--check" ], capture_output=True, text=True, cwd=str( CAPTURES.parent.parent ) ).returncode == 0


def test_settings_6_the_copied_reader_holds_a_splainer_line_for_every_kernel_setting_on_the_real_file():
    """
    Verify every real kernel setting has a non-empty splainer line.

    Ensures:
        - Every setting in `state.values` maps to a non-empty entry in `state.splainer_lines`.

    Raises:
        - AssertionError when any setting lacks a non-empty splainer line.
    """
    state = start_on_the_real_files()
    assert all( state.splainer_lines.get( setting ) for setting in state.values )


def test_settings_8_the_start_digest_is_the_checkers_over_the_real_settings():
    """
    Verify that the startup settings digest matches the computed digest of real settings.

    Ensures:
        - `state.settings_sha256` equals `compute_settings_digest` over all keys from `state.manager`.

    Raises:
        - AssertionError when the startup digest differs from the computed settings digest.
    """
    state = start_on_the_real_files()
    assert state.settings_sha256 == compute_settings_digest( { key: state.manager.get( key, silent=True ) for key in state.manager.get_keys() } )


def test_credential_2_a_clean_start_names_the_credential_checks_and_leaves_the_credential_files_alone():
    """
    Verify clean startup checks credentials without modifying credential files.

    Snapshots modes and contents of ~/.lupin and ~/.lupin/config, runs start_on_the_real_files(), and confirms both paths remain unchanged.

    Requires:
        - ~/.lupin and ~/.lupin/config exist in the current user's home directory.

    Ensures:
        - state.account_privileged is True or False.
        - Modes and contents of ~/.lupin and ~/.lupin/config are unchanged after startup.

    Raises:
        - AssertionError when state.account_privileged is not a boolean or either path changes.
        - FileNotFoundError when ~/.lupin or ~/.lupin/config is missing.
    """
    home   = Path( os.path.expanduser( "~" ) )
    paths  = [ home / ".lupin", home / ".lupin/config" ]
    before = [ ( os.stat( path ).st_mode, path.read_text() if path.is_file() else None ) for path in paths ]
    state  = start_on_the_real_files()
    assert state.account_privileged in ( True, False )
    assert before == [ ( os.stat( path ).st_mode, path.read_text() if path.is_file() else None ) for path in paths ]


def test_quota_3_the_meter_is_read_from_a_process_with_no_terminal_and_matches_a_second_read():
    """
    Verify that polling an account monitor yields consistent bucket keys across two reads.

    Ensures:
        - The first poll succeeds, populates buckets, and emits only meter or login events.
        - A second poll on a fresh monitor produces the same pool and window keys.

    Raises:
        - AssertionError when polling fails, emits unexpected events, or returns mismatched bucket keys.
    """
    sink    = []
    account = EngineAccount()
    monitor = AccountMonitor( account, 300, 6, "host", "account", lambda kind, data: sink.append( ( kind, data ) ), lambda card: None )
    assert monitor.poll() is True
    first = { ( bucket.pool, bucket.window ): bucket.remaining_fraction for bucket in account.buckets }
    assert first and all( kind in ( "engine.meter", "engine.login" ) for kind, _ in sink )
    again = AccountMonitor( EngineAccount(), 300, 6, "host", "account", lambda kind, data: None, lambda card: None )
    again.poll()
    assert { ( bucket.pool, bucket.window ) for bucket in again.account.buckets } == set( first )


def test_quota_2_an_account_with_no_sign_in_lapses_inside_one_read_and_the_start_would_go_on(tmp_path):
    """
    Verify that polling with an empty home directory lapses the account in one poll.

    Creates an empty directory as the process home and polls an `AccountMonitor` once.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - `monitor.poll()` returns `False`, sets `monitor.account.login` to `"lapsed"`, and appends one card.

    Raises:
        - `AssertionError` when the poll result, login state, or card count does not match.
    """
    empty   = tmp_path / "empty-home"
    empty.mkdir()
    runner  = lambda command, timeout_seconds: run_process( command, timeout_seconds, { "HOME": str( empty ) } )
    cards   = []
    monitor = AccountMonitor( EngineAccount(), 300, 6, "host", "account", lambda kind, data: None, cards.append, run=runner, sleep=lambda seconds: None )
    assert monitor.poll() is False and monitor.account.login == "lapsed" and len( cards ) == 1


def test_lifecycle_7_a_refused_start_exits_78_once_and_is_not_retried_by_the_unit(tmp_path):
    """
    Verify `uhw_kernel` exits 78 when `LUPIN_ROOT` does not exist.

    Runs `uhw_kernel` as a subprocess with `LUPIN_ROOT` pointing to a missing path under `tmp_path`.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Subprocess exits with code 78.
        - Standard error begins with `"LUPIN_ROOT: not a folder on this host"`.

    Raises:
        - AssertionError when the exit code or stderr prefix does not match.
    """
    environment = { **os.environ, "LUPIN_ROOT": str( tmp_path / "nowhere" ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }
    run = subprocess.run( [ sys.executable, "-m", "uhw_kernel" ], capture_output=True, text=True, env=environment, cwd=str( get_source_root() ) )
    assert run.returncode == 78 and run.stderr.startswith( "LUPIN_ROOT: not a folder on this host" )
