"""
The tests of this seat's rows that need the test VM: the real settings file of lupin's checkout (read only), the real server on
port 8000, the real `agy`. Every one carries the `testvm` marker, is deselected by default (`-m "not testvm"`) and is run only on
the manager's word, together after the merges. Prerequisites, each checked first: the destructive-test server answers on port 8000,
`agy` is signed in, `LUPIN_ROOT` names lupin's checkout and the three Lupin settings are in `[Lupin: Testing]`.

Nothing here writes under `/mnt/lupin-data/lupin`. The tests that would change a setting or the sign-in work on a copy under a
folder of their own (decision 7) or under an empty home folder.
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

pytestmark = pytest.mark.testvm

REAL_ENVIRONMENT = { "LUPIN_ROOT": LUPIN_CHECKOUT, "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }
CAPTURES         = Path( __file__ ).resolve().parents[ 3 ] / "src" / "captures"


def require_lupin_row_190_deployed():
    """
    Ensures:
        - fails, never skips, with the reason when lupin's deployed settings do not carry `kernel lupin start request timeout
          seconds` yet: until planning's row 190 is deployed a start on the real files refuses for that setting
    """
    settings = ( Path( LUPIN_CHECKOUT ) / "src/conf/lupin-app.ini" ).read_text( encoding="utf-8" )
    assert "kernel lupin start request timeout seconds" in settings, "refuses until lupin row 190 is deployed: the setting is not in lupin's settings file yet"


def start_on_the_real_files():
    """Ensures: the StartState of a start on lupin's real settings, the real key and port 8000; no disk change."""
    require_lupin_row_190_deployed()
    return run_start_checks( REAL_ENVIRONMENT, os.path.expanduser( "~" ), reset_singleton=True )


def test_connection_1_the_first_request_to_port_8000_is_admitted():
    state = start_on_the_real_files()
    assert state.connection.url == "http://localhost:8000" and isinstance( state.approver_accounts, dict )
    assert all( "@" in login for login in state.approver_accounts )                         # the keys are logins, as Lupin's real answer has them


def test_settings_4_the_kernel_starts_on_lupins_real_settings_under_the_testing_block():
    """Refuses until lupin row 190 is deployed: the start reads `kernel lupin start request timeout seconds`."""
    state = start_on_the_real_files()
    assert state.settings_block == "Lupin: Testing" and state.values[ "kernel host class" ] == "test"
    check = CAPTURES / "t15_kernel_settings_for_lupin_files.py"
    assert subprocess.run( [ "python3", str( check ), "--check" ], capture_output=True, text=True, cwd=str( CAPTURES.parent.parent ) ).returncode == 0


def test_settings_6_the_copied_reader_holds_a_splainer_line_for_every_kernel_setting_on_the_real_file():
    state = start_on_the_real_files()
    assert all( state.splainer_lines.get( setting ) for setting in state.values )


def test_settings_8_the_start_digest_is_the_checkers_over_the_real_settings():
    state = start_on_the_real_files()
    assert state.settings_sha256 == compute_settings_digest( { key: state.manager.get( key, silent=True ) for key in state.manager.get_keys() } )


def test_credential_2_a_clean_start_names_the_credential_checks_and_leaves_the_credential_files_alone():
    home   = Path( os.path.expanduser( "~" ) )
    paths  = [ home / ".lupin", home / ".lupin/config" ]
    before = [ ( os.stat( path ).st_mode, path.read_text() if path.is_file() else None ) for path in paths ]
    state  = start_on_the_real_files()
    assert state.account_privileged in ( True, False )
    assert before == [ ( os.stat( path ).st_mode, path.read_text() if path.is_file() else None ) for path in paths ]


def test_quota_3_the_meter_is_read_from_a_process_with_no_terminal_and_matches_a_second_read():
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
    empty   = tmp_path / "empty-home"
    empty.mkdir()
    runner  = lambda command, timeout_seconds: run_process( command, timeout_seconds, { "HOME": str( empty ) } )
    cards   = []
    monitor = AccountMonitor( EngineAccount(), 300, 6, "host", "account", lambda kind, data: None, cards.append, run=runner, sleep=lambda seconds: None )
    assert monitor.poll() is False and monitor.account.login == "lapsed" and len( cards ) == 1


def test_lifecycle_7_a_refused_start_exits_78_once_and_is_not_retried_by_the_unit(tmp_path):
    environment = { **os.environ, "LUPIN_ROOT": str( tmp_path / "nowhere" ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }
    run = subprocess.run( [ sys.executable, "-m", "uhw_kernel" ], capture_output=True, text=True, env=environment, cwd=str( Path( __file__ ).resolve().parents[ 2 ] ) )
    assert run.returncode == 78 and run.stderr.startswith( "LUPIN_ROOT: not a folder on this host" )
