"""
Test-VM integration tests for kernel scope, systemd unit, owner file, and splainer.

Tests are marked `testvm` and deselected by default (`-m "not testvm"`).
Run them one at a time when no kernel answers on `~/.lupin/kernel/kernel.sock`.
Lupin's checkout is only read, and no GPU is touched.
The unit test installs `lupin-kernel.service` only when absent and removes it afterwards.
"""
import json
import os
import secrets
import subprocess
import sys
import time
from zoneinfo import ZoneInfo
from pathlib import Path

import pytest

from uhw_kernel.cli import call_kernel
from uhw_kernel.config.configuration_splainer import find_unexplained_settings
from uhw_kernel.config.kernel_settings import SETTINGS
from uhw_kernel.kernel_clock import get_now, read_seconds
from uhw_kernel.card_post import LUPIN_OWNER_FILE
from uhw_kernel.tests.lupin_clone import build_clone_environment, clone_lupin_checkout, describe_state_change, read_checkout_state
from uhw_kernel.tests.start_support import LUPIN_CHECKOUT
from uhw_kernel.tests.test_configuration_manager import build_manager, read_pairs
from uhw_kernel.tests.test_kernel_testvm import KERNEL_HOME, kernel, read_envelopes, run_command   # noqa: F401 (kernel is a fixture)
from uhw_kernel.tests.test_testvm import start_on_the_real_files
from uhw_kernel.tests.project_paths import get_package_root

pytestmark = pytest.mark.testvm

PACKAGE_FOLDER  = get_package_root()
INSTALLER       = PACKAGE_FOLDER / "install-lupin-kernel.sh"
UNIT_NAME       = "lupin-kernel.service"
UNIT_FILE       = Path( os.environ.get( "XDG_CONFIG_HOME", os.path.expanduser( "~/.config" ) ) ) / "systemd" / "user" / UNIT_NAME
KERNEL_LOG      = KERNEL_HOME / "log"
LOG_ZONE        = ZoneInfo( "America/New_York" )         # the test VM's `app timezone`; every log line carries its own offset
SOCKET_PATH     = KERNEL_HOME / "kernel.sock"
RECORD_SECONDS  = 30
START_SECONDS   = 120
SETTINGS_FILE   = f"{LUPIN_CHECKOUT}/src/conf/lupin-app.ini"
SPLAINER_FILE   = f"{LUPIN_CHECKOUT}/src/conf/lupin-app-splainer.ini"

# Run inside the scope and from the shell alike: one request on the kernel's socket with no Lupin header (Host only, which HTTP/1.1
# requires), printing the status and the body as one JSON line.
BARE_CALL = """
import http.client, json, socket, sys
class Connection( http.client.HTTPConnection ):
    def connect( self ):
        self.sock = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
        self.sock.connect( sys.argv[ 1 ] )
connection = Connection( "localhost" )
connection.putrequest( sys.argv[ 2 ], sys.argv[ 3 ], skip_accept_encoding=True )
connection.endheaders()
response = connection.getresponse()
print( json.dumps( { "status": response.status, "body": json.loads( response.read() or b"null" ) } ) )
"""


def get_present_seconds():
    """
    Return the present instant as epoch seconds, to compare with a log line's time.

    Ensures:
        - returns the instant of the kernel clock's present time in the log zone

    Raises:
        - nothing
    """
    return get_now( LOG_ZONE ).timestamp()


def find_kernel_records_since( kind, since ):
    """
    Return kernel log record payloads of `kind` stamped at or after the instant `since`.

    Each line's time is read as the instant it names, whatever its offset.
    So a local line and an older `Z` line compare correctly, and never as text.

    Ensures:
        - Returns the `data` of each matching record from the kernel log, oldest first.

    Raises:
        - nothing
    """
    return [ envelope[ "data" ] for envelope in read_envelopes( KERNEL_LOG )
             if envelope[ "kind" ] == kind and read_seconds( envelope[ "timestamp" ], LOG_ZONE ) >= since ]


def wait_for_kernel_records( kind, since, accept, seconds ):
    """
    Poll for matching kernel records until one appears or the timeout expires.

    Polls every 0.5 seconds.

    Ensures:
        - Returns the records from `find_kernel_records_since(kind, since)` that `accept` takes, as soon as one appears.
        - Returns an empty list if no matching record appears within `seconds`.

    Raises:
        - nothing
    """
    deadline = time.monotonic() + seconds
    while True:
        found = [ data for data in find_kernel_records_since( kind, since ) if accept( data ) ]
        if found or time.monotonic() > deadline: return found
        time.sleep( 0.5 )


def call_bare( method, path, scope_unit=None ):
    """
    Send one header-less request to the kernel socket and return its status and body.

    Runs inside a fresh `systemd-run --user --scope --unit=<scope_unit>` when `scope_unit` is given. Otherwise runs directly from this shell.

    Requires:
        - A kernel answers on `SOCKET_PATH`.

    Ensures:
        - Returns `(status, body)` from the kernel response.

    Raises:
        - AssertionError when the subprocess exits with a non-zero status.
        - subprocess.TimeoutExpired when the subprocess exceeds 60 seconds.
    """
    command = [ "python3", "-I", "-c", BARE_CALL, str( SOCKET_PATH ), method, path ]
    if scope_unit is not None: command = [ "systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={scope_unit}", "--" ] + command
    run = subprocess.run( command, capture_output=True, text=True, timeout=60 )
    assert run.returncode == 0, run.stderr
    answer = json.loads( run.stdout.strip().splitlines()[ -1 ] )
    return answer[ "status" ], answer[ "body" ]


def run_user_systemctl( *arguments, check=True, timeout=60 ):
    """Ensures: the finished `systemctl --user <arguments>`; asserts exit 0 when check is set."""
    run = subprocess.run( [ "systemctl", "--user", *arguments ], capture_output=True, text=True, timeout=timeout )
    if check: assert run.returncode == 0, f"systemctl --user {' '.join( arguments )}: {run.stderr}"
    return run


def test_contract_5_a_real_scope_calling_an_operator_only_route_with_no_headers_is_refused_and_witnessed( kernel ):
    """
    Verify a persona scope calling an operator-only route without headers is refused.

    Ensures:
        - GET /status from `lupin-persona-<id>` returns 403 `operator_only` with no headers.
        - The kernel logs an `api.refused` record for `GET /status` with witnessed persona actor metadata.
        - GET /whoami from the same scope returns 200 with the witnessed persona identity.
        - GET /status from the shell returns 200.
        - GET /whoami from the shell returns 200 with declared operator identity.

    Raises:
        - nothing
    """
    persona_id = secrets.token_hex( 4 )
    scope_unit = f"lupin-persona-{persona_id}"
    since      = get_present_seconds()

    status, body = call_bare( "GET", "/status", scope_unit )
    assert status == 403 and body[ "error" ][ "code" ] == "operator_only", ( status, body )
    witnessed = { "kind": "persona", "name": persona_id, "identity": "witnessed" }
    refusals  = wait_for_kernel_records( "api.refused", since, lambda data: data[ "actor" ] == witnessed, RECORD_SECONDS )
    assert refusals and refusals[ 0 ][ "route" ] == "GET /status" and refusals[ 0 ][ "code" ] == "operator_only", find_kernel_records_since( "api.refused", since )
    assert call_bare( "GET", "/whoami", scope_unit ) == ( 200, witnessed )

    status, body = call_bare( "GET", "/status" )
    assert status == 200, ( status, body )
    status, body = call_bare( "GET", "/whoami" )
    assert status == 200 and body[ "kind" ] == "operator" and body[ "identity" ] == "declared", body


def test_settings_7_the_kernel_started_under_the_installed_unit_writes_kernel_started_with_its_settings_block( tmp_path ):
    """
    Verify the installed unit starts a kernel that logs its settings block.

    Installs the unit rendered by `install-lupin-kernel.sh` for `Lupin: Testing`.
    The installer runs with `LUPIN_ROOT` naming a local clone of lupin's checkout under tmp_path (open decision 12).
    Checks that `kernel.started` records `settings_block` as `Lupin: Testing`.

    Requires:
        - No `lupin-kernel.service` is installed or loaded in the user manager.
        - No kernel is currently answering on the socket.

    Ensures:
        - The unit is installed, started, stopped, and removed.
        - The user manager is reloaded, leaving the host as it was, and lupin's checkout has the status and worktrees it had.

    Raises:
        - AssertionError when a precondition, startup, or cleanup check fails.
    """
    start_on_the_real_files()
    assert not UNIT_FILE.exists(), f"{UNIT_FILE} is already installed: this test never installs over a unit"
    loaded = run_user_systemctl( "show", UNIT_NAME, "-p", "LoadState", "-p", "ActiveState", "--value", check=False ).stdout.split()
    assert loaded[ :2 ] in ( [ "not-found", "inactive" ], [] ), f"{UNIT_NAME} is known to the user manager: {loaded}"
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"

    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment[ "LUPIN_ROOT" ] = build_clone_environment( clone_lupin_checkout( tmp_path ) )[ "LUPIN_ROOT" ]
    checkout_before = read_checkout_state( LUPIN_CHECKOUT )
    try:
        installed = subprocess.run( [ "bash", str( INSTALLER ), "Lupin: Testing", sys.executable ], capture_output=True, text=True, env=environment, timeout=60 )
        assert installed.returncode == 0, installed.stderr
        assert 'config_block_id=Lupin:+Testing"' in UNIT_FILE.read_text( encoding="utf-8" )
        since = get_present_seconds()
        run_user_systemctl( "start", UNIT_NAME, timeout=START_SECONDS )
        started = wait_for_kernel_records( "kernel.started", since, lambda data: True, RECORD_SECONDS )
        assert started, f"no kernel.started since {since}: {run_user_systemctl( 'status', UNIT_NAME, '--no-pager', check=False ).stdout[ -2000: ]}"
        assert started[ -1 ][ "settings_block" ] == "Lupin: Testing", started[ -1 ]
        assert run_user_systemctl( "is-active", UNIT_NAME, check=False ).stdout.strip() == "active"
    finally:
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        if UNIT_FILE.exists(): UNIT_FILE.unlink()
        run_user_systemctl( "daemon-reload", check=False )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
    assert not UNIT_FILE.exists()
    assert run_user_systemctl( "show", UNIT_NAME, "-p", "LoadState", "--value", check=False ).stdout.strip() == "not-found"
    change = describe_state_change( checkout_before, read_checkout_state( LUPIN_CHECKOUT ) )
    assert not change, f"the run changed {LUPIN_CHECKOUT}:\n{change}"


def test_card_1_with_the_owner_file_as_it_stands_the_kernel_starts( kernel ):
    """
    Verify the kernel starts with the existing owner file and answers /health.

    Ensures:
        - lupin's real settings name an existing owner file that holds an address
        - /health returns 200 with state ready and the fixture kernel's process ID

    Raises:
        - nothing
    """
    state      = start_on_the_real_files()
    owner_path = os.path.expanduser( state.pairs[ LUPIN_OWNER_FILE ] )
    assert os.path.isfile( owner_path ) and "@" in state.owner_address, owner_path
    status, health = call_kernel( "GET", "/health" )
    assert status == 200 and health[ "state" ] == "ready" and health[ "process_id" ] == kernel.pid, health


def test_splainer_2_part_1_every_kernel_setting_the_kernel_reads_has_a_line_in_lupins_real_splainer_file( monkeypatch ):
    """
    Verify every kernel setting has a line in lupin's real splainer file.

    Reads lupin's real settings and splainer files without modifying them. Fails instead of skipping when lupin's checkout is absent.

    Requires:
        - `SETTINGS_FILE` and `SPLAINER_FILE` exist in lupin's checkout

    Ensures:
        - `find_unexplained_settings` returns an empty list for all `SETTINGS` names
        - every `kernel ` key under `Lupin: Testing` has a splainer entry

    Raises:
        - AssertionError when lupin's files are absent or any checked setting is unexplained
    """
    assert os.path.isfile( SETTINGS_FILE ), f"lupin's settings file is absent: {SETTINGS_FILE}"
    assert os.path.isfile( SPLAINER_FILE ), f"lupin's splainer file is absent: {SPLAINER_FILE}"
    monkeypatch.setenv( "LUPIN_ROOT", LUPIN_CHECKOUT )
    manager = build_manager( SETTINGS_FILE, SPLAINER_FILE, "Lupin: Testing" )
    keys    = [ setting.name for setting in SETTINGS ]
    keys   += [ key for key in read_pairs( manager ) if key.startswith( "kernel " ) and key not in keys ]
    lines   = dict( manager.splainer.items( "default" ) )
    assert len( keys ) > len( SETTINGS )
    assert find_unexplained_settings( lines, keys ) == []
