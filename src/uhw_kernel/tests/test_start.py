"""
Tests for kernel startup against a fake Lupin server and copied settings.

Runs against a fake Lupin on loopback and a temporary copy of settings under `LUPIN_ROOT`.
Covers environment variables, settings loading, credential and sign-in checks, and startup state.
The same checks against the real server on port 8000 are in tests/test_testvm.py behind the `testvm` marker.
"""
import json
import os
import types
from pathlib import Path

import pytest

from uhw_kernel.__main__ import ( StartRefused, detect_privileged_account, main, read_launch_overrides, read_total_memory_bytes,
                                  run_start_checks )
from uhw_kernel.config.configuration_splainer import find_unexplained_settings
from uhw_kernel.config.kernel_settings import SETTINGS
from uhw_kernel.kernel_service import ServiceRefused
from uhw_kernel.settings_digest import compute_settings_digest
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.test_engine_account import usage_today
from uhw_kernel.tests.test_engine_account_host import FakeAgy
from uhw_kernel.tests.start_support import ( BLOCK_WORD, OWNER_ADDRESS, SIGN_IN_PASSWORD, LAUNCH_VALUE, build_check_arguments, build_start_root, find_settings_not_yet_in_lupin, read_committed_settings,
                                              replace_setting )

def build_account_arguments( outcome=None ):
    """
    Build `main` arguments that keep the engine account on a fake `agy`.

    Ensures:
        - Returns a dict with `account_run` set to a `FakeAgy` using `outcome`, or a good meter from `usage_today()` by default.
        - Sets `account_sleep` to a no-op callable.

    Raises:
        - nothing
    """
    return { "account_run": FakeAgy( [ usage_today() if outcome is None else outcome ] ), "account_sleep": lambda seconds: None }


def start_with( root, **overrides ):
    """
    Run start checks on the built root with fake arguments and overrides.

    Requires:
        - root contains "environment" and "home" keys.

    Ensures:
        - Returns the StartState from running start checks with the merged arguments.

    Raises:
        - nothing
    """
    return run_start_checks( root[ "environment" ], root[ "home" ], **{ **build_check_arguments(), **overrides } )


def refusal_of( root, **overrides ):
    """Ensures: returns the sentence a start on the built root is refused with."""
    with pytest.raises( StartRefused ) as caught:
        start_with( root, **overrides )
    return str( caught.value )


# ---- Settings-5: the two variables ----------------------------------------------------------------------------------

def test_settings_5_each_fault_of_the_two_variables_ends_the_start_with_78_and_one_sentence( tmp_path ):
    """
    Verify that each environment variable fault refuses startup with a clear error.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Each invalid or missing environment variable raises StartRefused with the expected message.
        - No requests reach FakeLupin during any fault case.
        - No .lupin/kernel directory is created under the test home directory.

    Raises:
        - nothing
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        first  = dict( root[ "environment" ] )
        faults = [
            ( { "LUPIN_ROOT": None },                                  "LUPIN_ROOT: missing: the variable is required" ),
            ( { "LUPIN_ROOT": "   " },                                 "LUPIN_ROOT: blank: the variable is required" ),
            ( { "LUPIN_ROOT": "lupin" },                               "LUPIN_ROOT: not a full path: 'lupin'" ),
            ( { "LUPIN_ROOT": str( tmp_path / "nowhere" ) },           f"LUPIN_ROOT: not a folder on this host: {str( tmp_path / 'nowhere' )!r}" ),
            ( { "LUPIN_CONFIG_MGR_CLI_ARGS": None },                   "LUPIN_CONFIG_MGR_CLI_ARGS: missing: the variable is required" ),
            ( { "LUPIN_CONFIG_MGR_CLI_ARGS": "" },                     "LUPIN_CONFIG_MGR_CLI_ARGS: blank: the variable is required" ),
            ( { "LUPIN_CONFIG_MGR_CLI_ARGS": "config_path=/a splainer_path=/b" }, "LUPIN_CONFIG_MGR_CLI_ARGS: no word `config_block_id=`" ),
            ( { "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE.replace( BLOCK_WORD, "" ) }, "LUPIN_CONFIG_MGR_CLI_ARGS: empty word `config_block_id=`: nothing follows its `=`" ),
        ]
        for change, sentence in faults:
            environment = { **first, **change }
            environment = { name: value for name, value in environment.items() if value is not None }
            with pytest.raises( StartRefused ) as caught:
                run_start_checks( environment, root[ "home" ], **build_check_arguments() )
            assert str( caught.value ).startswith( sentence ), sentence
            assert "Set it where the kernel is launched" in str( caught.value )
        assert lupin.requests == []                                                         # none of them reached Lupin
        assert not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()                     # nothing on disk changed


def test_settings_5_the_exit_code_is_78_and_the_sentence_goes_to_standard_error( tmp_path ):
    """
    Verify main exits with code 78 and reports a relative LUPIN_ROOT on standard error.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - `main` returns 78 when `LUPIN_ROOT` is set to a relative path.
        - The captured standard error output starts with the invalid path message.

    Raises:
        - AssertionError when the exit code or standard error output does not match.
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        errors = []
        code   = main( { **root[ "environment" ], "LUPIN_ROOT": "relative" }, root[ "home" ], types.SimpleNamespace( write=errors.append, flush=lambda: None ),
                       bind=lambda budget: False, **build_account_arguments(), **build_check_arguments() )
        assert code == 78 and "".join( errors ).startswith( "LUPIN_ROOT: not a full path: 'relative'" )


def test_a_root_with_no_settings_file_or_no_such_block_is_refused_in_the_readers_sentence( tmp_path ):
    """
    Verify that missing settings files or blocks fail with the reader-build refusal prefix.

    Ensures:
        - Deleting the settings file causes start checks to refuse with the reader-build prefix.
        - Selecting a nonexistent config block raises StartRefused with the same prefix.

    Raises:
        - AssertionError when either refusal message does not start with the expected prefix.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        root[ "settings_path" ].unlink()
        assert refusal_of( root ).startswith( "the settings reader cannot be built: " )
        root = build_start_root( tmp_path / "second", lupin.url )
        wrong = { **root[ "environment" ], "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE.replace( BLOCK_WORD, "Lupin:+Nowhere" ) }
        with pytest.raises( StartRefused ) as caught:
            run_start_checks( wrong, root[ "home" ], **build_check_arguments() )
        assert str( caught.value ).startswith( "the settings reader cannot be built: " )


# ---- the start that passes -------------------------------------------------------------------------------------------

def test_a_start_that_passes_leaves_the_state_the_kernel_runs_on( tmp_path ):
    """
    Verify that a passing start returns the runtime state and hides the API key.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - `start_with` populates settings, connection, owner, approver, digest, and host fields.
        - `FakeLupin` receives one GET request to `/api/tasks/approval-settings` with the API key.
        - The API key does not appear in `repr(state)`.

    Raises:
        - AssertionError when any state field, request check, or key redaction check fails.
    """
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path, lupin.url )
        state = start_with( root )
        assert state.settings_block == "Lupin: Testing" and state.connection.url == lupin.url
        assert state.owner_address == "owner@example.org" and state.approver_accounts == { "owner@example.org": "chief_of_staff" }
        assert state.settings_sha256 == compute_settings_digest( state.pairs ) and len( state.settings_sha256 ) == 64
        assert state.values[ "kernel host class" ] == "test" and state.account_privileged is False
        assert len( lupin.requests ) == 1
        method, path, headers = lupin.requests[ 0 ]
        assert ( method, path ) == ( "GET", "/api/tasks/approval-settings" ) and { name.lower(): value for name, value in headers.items() }[ "x-api-key" ] == "k" * 72
        assert "k" * 72 not in repr( state )                                                  # the key is never printed


def test_the_start_record_is_written_once_with_its_fields_and_nothing_else_is_written( tmp_path ):
    """
    Verify main writes one kernel.started record with expected fields and log order.

    Requires:
        - `tmp_path` is a writable temporary directory for the test root.

    Ensures:
        - `main` exits with 0 and passes the start record data to `serve`.
        - Exactly one `kernel.started` record is logged with `persona_id` set to `None`.
        - Non-segment log entries are six `engine.meter` records, `engine.login`, then `kernel.started`.
        - The start record data contains only the expected keys and values.

    Raises:
        - AssertionError when any exit code, log order, or start record check fails.
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        served = []
        oomd   = { "active": True, "user_service_pressure": "kill" }
        assert main( root[ "environment" ], root[ "home" ], serve=lambda state, fields: served.append( fields ), bind=lambda budget: True,
                     read_oomd=lambda: oomd, **build_account_arguments(), **build_check_arguments() ) == 0
        log    = Path( root[ "home" ] ) / ".lupin/kernel/log"
        lines  = [ json.loads( line ) for path in sorted( log.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        started = [ line for line in lines if line[ "kind" ] == "kernel.started" ]
        assert len( started ) == 1 and started[ 0 ][ "persona_id" ] is None
        kinds = [ line[ "kind" ] for line in lines if line[ "kind" ] != "log.segment" ]
        assert kinds == [ "engine.meter" ] * 6 + [ "engine.login", "kernel.started" ]                  # the first meter read comes first
        data = started[ 0 ][ "data" ]
        assert set( data ) == { "version", "host", "settings_sha256", "settings_block", "persona_account_privileged", "invariants", "gate_reader", "slice_bound", "oomd" }
        assert data[ "oomd" ] == oomd                                                                 # read once at the start, beside slice_bound (plan row K1)
        assert "config_sha256" not in data and "owner_user_id_present" not in data
        assert data[ "settings_block" ] == "Lupin: Testing" and data[ "slice_bound" ] is True
        assert served == [ data ]


def describe_credential_path( path ):
    """
    Snapshot a credential path's mode, content, and modification time.

    Records the attributes that start must leave unchanged.

    Ensures:
        - returns `(st_mode, content, st_mtime_ns)`, with `content` and `st_mtime_ns` set to `None` for non-files.

    Raises:
        - OSError when `path` cannot be inspected or read.
    """
    status = os.stat( path )
    return ( status.st_mode, path.read_text() if path.is_file() else None, status.st_mtime_ns if path.is_file() else None )


def test_credential_2_the_start_names_the_credential_checks_and_leaves_the_credential_files_as_they_were( tmp_path ):
    """
    Verify kernel startup logs credential invariants without altering credential files.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - The last kernel log entry has kind "kernel.started" and lists all four credential invariants.
        - Credential directory, config file, and key file metadata remain unchanged after startup.

    Raises:
        - AssertionError when startup omits a credential invariant or modifies credential files.
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        paths  = [ Path( root[ "home" ] ) / ".lupin", Path( root[ "home" ] ) / ".lupin/config", root[ "key_file" ] ]
        before = [ describe_credential_path( path ) for path in paths ]
        main( root[ "environment" ], root[ "home" ], bind=lambda budget: False, **build_account_arguments(), **build_check_arguments() )
        started = json.loads( next( ( Path( root[ "home" ] ) / ".lupin/kernel/log" ).glob( "*.jsonl" ) ).read_text().splitlines()[ -1 ] )
        assert started[ "kind" ] == "kernel.started" and { "credential.owner_section", "credential.approver_map", "credential.modes", "credential.sign_in" } <= set( started[ "data" ][ "invariants" ] )
        assert before == [ describe_credential_path( path ) for path in paths ]


# ---- Credential-1 --------------------------------------------------------------------------------------------------

def test_credential_1_each_credential_fault_stops_the_start_with_its_sentence( tmp_path ):
    """
    Verify each credential fault stops startup with its expected refusal message.

    Checks a clean start, an [owner] config section, and a service login on the approver map.
    Also checks world-readable permissions on the credential directory, config file, and key file.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Startup succeeds before faults are introduced and after they are cleared.
        - Each injected credential fault produces its expected refusal text.

    Raises:
        - AssertionError when any startup or refusal check fails.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        start_with( root )                                                                     # none of the faults: the start passes
        home = Path( root[ "home" ] )
        ( home / ".lupin/config" ).write_text( f"[lupin]\nemail = service@example.org\npassword = {SIGN_IN_PASSWORD}\n[owner]\nemail = o@example.org\n" )
        assert refusal_of( root ) == "[owner] section in ~/.lupin/config: remove it"
        ( home / ".lupin/config" ).write_text( "[lupin]\nemail = Owner@Example.org\n" )
        assert refusal_of( root ).startswith( "service login on the approver map: ['owner@example.org']" )
        ( home / ".lupin/config" ).write_text( f"[lupin]\nemail = service@example.org\npassword = {SIGN_IN_PASSWORD}\n" )
        for path, mode in ( ( home / ".lupin", 0o755 ), ( home / ".lupin/config", 0o644 ), ( root[ "key_file" ], 0o644 ) ):
            was = os.stat( path ).st_mode & 0o777
            os.chmod( path, mode )
            assert refusal_of( root ) == f"{path} is readable by other accounts: files 640, directories 750"
            os.chmod( path, was )
        start_with( root )


# ---- the sign-in's four checks at the start (row 210, part 3) ---------------------------------------------------------

def test_the_four_sign_in_checks_each_refuse_the_start_with_exit_78_and_a_sentence_that_never_holds_the_password( tmp_path ):
    """
    Verify that all four sign-in checks refuse startup without leaking the password.

    Tests missing sections, missing passwords, owner addresses, invalid section settings, and approver-map addresses.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Each invalid sign-in configuration produces a refusal matching the expected reason.
        - No refusal message contains the sign-in password.

    Raises:
        - AssertionError when a refusal message is missing, wrong, or leaks the password.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        home = Path( root[ "home" ] )
        config = home / ".lupin/config"
        good = config.read_text()
        for text, fragment in ( ( "[plan]\nemail = a@example.org\npassword = " + SIGN_IN_PASSWORD + "\n", "has no section [lupin]" ),                       # a: the section
                                ( "[lupin]\nemail = service@example.org\n", "both an email and a password" ),                                              # a: the password
                                ( f"[lupin]\nemail = {OWNER_ADDRESS.upper()}\npassword = {SIGN_IN_PASSWORD}\n", "owner" ) ):                              # b: the owner's address
            config.write_text( text )
            sentence = refusal_of( root )
            assert fragment in sentence, text
            assert SIGN_IN_PASSWORD not in sentence
        config.write_text( good )
        edited = build_start_root( tmp_path / "second", lupin.url, edits={ "kernel lupin sign in section": "Nowhere" } )
        assert "kernel lupin sign in section" in refusal_of( edited )
        edited = build_start_root( tmp_path / "third", lupin.url, edits={ "kernel lupin sign in section": None } )
        assert "kernel lupin sign in section" in refusal_of( edited )
    with FakeLupin( approver_accounts={ "owner@example.org": "owner", "second@example.org": "chief_of_staff" } ) as lupin:       # c: the approver map
        root = build_start_root( tmp_path / "fourth", lupin.url )
        ( Path( root[ "home" ] ) / ".lupin/config" ).write_text( f"[lupin]\nemail = other@example.org\npassword = {SIGN_IN_PASSWORD}\n[plan]\nemail = second@example.org\npassword = x\n" )
        assert refusal_of( root ).startswith( "service login on the approver map" )                 # Credential-1's check of the whole file stands beside it
        ( Path( root[ "home" ] ) / ".lupin/config" ).write_text( f"[lupin]\nemail = second@example.org\npassword = {SIGN_IN_PASSWORD}\n" )
        assert SIGN_IN_PASSWORD not in refusal_of( root )


def test_a_refused_sign_in_check_is_exit_78_through_main( tmp_path ):
    """
    Verify that a sign-in check without a password exits with code 78 through main.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - `main` returns 78 when `.lupin/config` has an email without a password.
        - Error output mentions that both an email and a password are required.
        - The `.lupin/kernel` path is not created.

    Raises:
        - nothing
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        ( Path( root[ "home" ] ) / ".lupin/config" ).write_text( "[lupin]\nemail = service@example.org\n" )
        errors = []
        code   = main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=errors.append, flush=lambda: None ), bind=lambda budget: False,
                       **build_account_arguments(), **build_check_arguments() )
        assert code == 78 and "both an email and a password" in "".join( errors )
        assert not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()


# ---- Lupin-request-1 ------------------------------------------------------------------------------------------------

def test_lupin_request_1_a_fake_lupin_answers_200_then_401_then_a_closed_port_then_no_answer_in_time_and_the_start_exits_0_78_1_1( tmp_path ):
    """
    Verify start exit codes and error messages across four Lupin server outcomes.

    Runs start against 200, 401, closed-port, and timeout responses from FakeLupin. Checks that the key value is absent from all error messages.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - Exit codes are 0, 78, 1, and 1 for 200, 401, closed port, and timeout.
        - Error messages match the expected text and omit the 72-character key.

    Raises:
        - AssertionError when any exit code or error message differs from expected.
    """
    codes, errors = [], []

    def start_on( work, url, edits=None ):
        """
        Run `main` on a built start root and record its exit code and output.

        Ensures:
            - Appends the `main` return value to `codes`.
            - Appends the stripped captured output to `errors`.
            - Passes a `bind` callback returning `False` to `main`.
            - Returns the `root` mapping produced by `build_start_root`.

        Raises:
            - nothing
        """
        root   = build_start_root( work, url, edits=edits )
        output = []
        codes.append( main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=output.append, flush=lambda: None ),
                            bind=lambda budget: False, **build_account_arguments(), **build_check_arguments() ) )
        errors.append( "".join( output ).strip() )
        return root

    with FakeLupin( "ok" ) as lupin:
        start_on( tmp_path / "a", lupin.url )
    with FakeLupin( "unauthorized" ) as lupin:
        root = start_on( tmp_path / "b", lupin.url )
        url  = lupin.url
    with FakeLupin( "ok" ) as lupin:
        closed = lupin.url
    start_on( tmp_path / "c", closed )                                                      # the port is closed once the server is gone
    with FakeLupin( "slow", slow_seconds=2.5 ) as lupin:
        start_on( tmp_path / "d", lupin.url, edits={ "kernel lupin start request timeout seconds": "1" } )
        slow = lupin.url
    assert codes == [ 0, 78, 1, 1 ]
    assert errors[ 0 ] == ""
    assert errors[ 1 ] == f"Lupin at {url} answered 401 to GET /api/tasks/approval-settings: the key in {root[ 'key_file' ]} is not admitted"
    assert errors[ 2 ] == f"Lupin at {closed} is unreachable: ConnectionRefusedError"
    assert errors[ 3 ] == f"Lupin at {slow} did not answer within 1 seconds"
    assert "k" * 72 not in "".join( errors )


def test_lupin_request_1_nothing_is_written_when_the_start_fails_and_the_request_is_not_repeated( tmp_path ):
    """
    Verify a failed unauthorized start sends one request and writes no kernel directory.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Exactly one request reaches the unauthorized fake Lupin server.
        - The `.lupin/kernel` path under the test home directory does not exist.

    Raises:
        - AssertionError when the request count is not one or `.lupin/kernel` exists.
    """
    with FakeLupin( "unauthorized" ) as lupin:
        root = build_start_root( tmp_path, lupin.url )
        main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=lambda text: None, flush=lambda: None ), bind=lambda budget: False,
              **build_account_arguments(), **build_check_arguments() )
        assert len( lupin.requests ) == 1
        assert not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()


@pytest.mark.parametrize( "mode, code", [ ( "forbidden", 78 ), ( "error", 78 ), ( "empty", 78 ), ( "flat", 78 ), ( "cut", 1 ), ( "garbage", 1 ) ] )
def test_a_403_a_500_and_a_200_with_no_map_are_refusals_and_a_cut_or_broken_answer_is_a_failure_that_is_retried( tmp_path, mode, code ):
    """
    Verify main returns exit code 78 for refusal modes and 1 for broken responses.

    Ensures:
        - main returns 78 for forbidden, error, empty, and flat Lupin modes.
        - main returns 1 for cut and garbage Lupin modes.
        - Captured output starts with "Lupin at ".

    Raises:
        - AssertionError when the exit code or output prefix does not match.
    """
    with FakeLupin( mode ) as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        output = []
        assert main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=output.append, flush=lambda: None ), bind=lambda budget: False,
                     **build_account_arguments(), **build_check_arguments() ) == code
        assert "".join( output ).startswith( "Lupin at " )


def test_a_service_login_on_lupins_real_shaped_approver_map_refuses_the_start_with_the_credential_sentence( tmp_path ):
    """
    Verify that a service login on the approver map causes start refusal.

    Ensures:
        - Start root building refuses with the credential sentence naming the service login.

    Raises:
        - AssertionError when the refusal message does not match the expected sentence.
    """
    with FakeLupin( approver_accounts={ "service@example.org": "chief_of_staff", "owner@example.org": "owner" } ) as lupin:
        assert refusal_of( build_start_root( tmp_path, lupin.url ) ) == "service login on the approver map: ['service@example.org']"


def test_the_timeout_setting_is_required_and_bounded_and_a_refusal_names_it_with_its_splainer_line( tmp_path ):
    """
    Verify invalid timeout settings are refused with a Splainer line and no requests.

    Checks missing, zero, above-60, and non-integer values for the start request timeout.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Each invalid timeout value produces a refusal naming the key, reason, and Splainer line.
        - FakeLupin receives no requests across all invalid cases.

    Raises:
        - AssertionError when a refusal message or request count check fails.
    """
    with FakeLupin() as lupin:
        for edits, reason in ( ( { "kernel lupin start request timeout seconds": None }, "missing: the key is required" ),
                               ( { "kernel lupin start request timeout seconds": "0" }, "below 1: '0'" ),
                               ( { "kernel lupin start request timeout seconds": "61" }, "above 60: '61'" ),
                               ( { "kernel lupin start request timeout seconds": "ten" }, "not a whole number: 'ten'" ) ):
            sentence = refusal_of( build_start_root( tmp_path / reason[ :4 ], lupin.url, edits=edits ) )
            assert sentence.startswith( f"kernel lupin start request timeout seconds: {reason}\n'Splainer says: [kernel lupin start request timeout seconds] = " )
        assert lupin.requests == []


# ---- the account's privilege ------------------------------------------------------------------------------------------

def test_a_privileged_account_is_recorded_on_a_test_host_and_refuses_a_production_host( tmp_path ):
    """
    Verify privileged accounts are recorded on test hosts and refused on production hosts.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - A test host records `account_privileged` as `True` for a privileged runner.
        - A production host refuses startup for a privileged runner with a privilege message.
        - A production host records `account_privileged` as `False` without privileges.

    Raises:
        - AssertionError when any privilege expectation fails.
    """
    privileged = { "run": lambda *arguments, **keywords: types.SimpleNamespace( returncode=0 ), "group_names": [ "users" ] }
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path / "a", lupin.url )
        assert start_with( root, **privileged ).account_privileged is True
        root = build_start_root( tmp_path / "b", lupin.url, edits={ "kernel host class": "production" } )
        assert "passwordless sudo or is in the docker group" in refusal_of( root, **privileged )
        assert start_with( root ).account_privileged is False


def test_the_privilege_check_reads_the_docker_group_and_sudo():
    """
    Verify detect_privileged_account checks docker group membership and sudo status.

    Ensures:
        - Membership in the docker group yields True even when sudo returns 1.
        - Refused or missing sudo without the docker group yields False.
        - A zero sudo exit code yields True without the docker group.

    Raises:
        - AssertionError when detect_privileged_account returns an unexpected result.
    """
    refused = lambda *arguments, **keywords: types.SimpleNamespace( returncode=1 )
    assert detect_privileged_account( refused, [ "users", "docker" ] ) is True
    assert detect_privileged_account( refused, [ "users" ] ) is False
    assert detect_privileged_account( lambda *arguments, **keywords: types.SimpleNamespace( returncode=0 ), [ "users" ] ) is True

    def absent( *arguments, **keywords ):
        """
        Raise OSError to simulate a missing sudo executable.

        Raises:
            - OSError when called, with the message "no sudo".
        """
        raise OSError( "no sudo" )

    assert detect_privileged_account( absent, [ "users" ] ) is False


# ---- the mapping from the settings to the modules ----------------------------------------------------------------------

def test_the_start_maps_the_53_settings_to_the_modules_that_are_handed_them( tmp_path ):
    """
    Verify that startup maps all 58 settings into the runtime and admission components.

    Starts the kernel against a fake Lupin server in a temporary directory. Checks log, host, stop, crash guard, memento, and session settings against loaded values.

    Requires:
        - tmp_path is a writable directory for building the start root.

    Ensures:
        - All 58 settings load and propagate to runtime and admission configurations.

    Raises:
        - AssertionError when any setting count, default, or mapped value does not match.
    """
    with FakeLupin() as lupin:
        state = start_with( build_start_root( tmp_path, lupin.url ) )
    values, runtime = state.values, state.runtime
    assert len( values ) == len( SETTINGS ) == 58
    assert values[ "kernel lupin post timeout seconds" ] == 10                      # row 222: the starting value
    assert ( runtime.log_settings.segment_max_megabytes, runtime.log_settings.frame_max_kilobytes ) == ( values[ "kernel log segment max megabytes" ], values[ "kernel log frame max kilobytes" ] )
    host, admission = runtime.host_config, state.admission_reader.configuration
    assert ( host.host_class, host.host_pressure_ratio, host.host_pressure_rearm ) == ( values[ "kernel host class" ], values[ "kernel host pressure ratio" ], values[ "kernel host pressure rearm" ] )
    assert ( host.host_reserve_ratio, host.host_reserve_floor_bytes ) == ( admission.settings.host_reserve_ratio, admission.settings.host_reserve_floor_bytes )
    assert ( host.notice_ratio, host.respin_ratio, host.respin_window_hours ) == ( admission.memory_settings.notice_ratio, admission.memory_settings.respin_ratio, admission.memory_settings.respin_window_hours )
    assert ( host.idle_hibernate_minutes, host.idle_hibernate_minutes_under_pressure ) == ( values[ "kernel fleet idle hibernate minutes" ], values[ "kernel host idle hibernate minutes under pressure" ] )
    assert host.total_bytes == read_total_memory_bytes() and host.budget_bytes > 0
    guard = runtime.build_crash_guard()
    assert ( runtime.stop_drain_seconds, runtime.stop_grace_seconds ) == ( values[ "kernel stop drain seconds" ], values[ "kernel stop grace seconds" ] )
    assert ( guard.count, guard.window.total_seconds() ) == ( values[ "kernel crash loop count" ], values[ "kernel crash loop minutes" ] * 60 )
    assert runtime.memento_verify_max_age_hours == values[ "kernel memento verify max age hours" ]
    session = runtime.build_session_settings( "advise", "respin", None, "none" )
    assert ( session.held_turn_seconds, session.interrupt_exit_seconds, session.launch_opening_seconds, session.stderr_lines_per_minute ) == (
        values[ "kernel watch held turn seconds" ], values[ "kernel interrupt exit seconds" ], values[ "kernel launch opening seconds" ], values[ "kernel log stderr lines per minute" ] )
    assert session.engine_update_policy == values[ "kernel engine update policy" ] == runtime.engine_update_policy       # read once at the start, carried as one field
    assert ( session.held_turn_action, session.pressure.action, session.pressure.respin_ratio_override, session.pressure.compaction_action ) == ( "advise", "respin", None, "none" )
    assert session.pressure.context_windows is runtime.context_windows and session.pressure.notice_ratio == runtime.context_pressure.notice_ratio
    assert session.pressure.class_boundary_tokens == runtime.context_pressure.class_boundary_tokens


def test_the_launch_overrides_are_the_words_beyond_the_three():
    """
    Verify read_launch_overrides extracts key-value pairs beyond the base launch value.

    Ensures:
        - read_launch_overrides returns None when only the base launch value is present.
        - read_launch_overrides returns a dict of parsed pairs when extra arguments follow.

    Raises:
        - AssertionError when read_launch_overrides does not match the expected output.
    """
    assert read_launch_overrides( { "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE } ) is None
    assert read_launch_overrides( { "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE + " kernel_fleet_size_cap=3 other=x" } ) == { "kernel_fleet_size_cap": "3", "other": "x" }


def test_the_memory_total_is_read_from_the_meminfo_file_or_the_start_is_refused( tmp_path ):
    """
    Verify read_total_memory_bytes parses MemTotal or raises StartRefused.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - A valid MemTotal entry returns the total memory in bytes.
        - A missing MemTotal entry or missing file raises StartRefused.

    Raises:
        - AssertionError when read_total_memory_bytes returns an unexpected value or does not raise StartRefused.
    """
    meminfo = tmp_path / "meminfo"
    meminfo.write_text( "MemFree: 5 kB\nMemTotal:       2048 kB\n" )
    assert read_total_memory_bytes( str( meminfo ) ) == 2048 * 1024
    meminfo.write_text( "MemFree: 5 kB\n" )
    with pytest.raises( StartRefused ): read_total_memory_bytes( str( meminfo ) )
    with pytest.raises( StartRefused ): read_total_memory_bytes( str( tmp_path / "nowhere" ) )


# ---- gates of Kernel-2 that need only a copy of lupin's files ---------------------------------------------------------------

@pytest.mark.parametrize( "name", [ "kernel lupin url", "kernel lupin key file" ] )
def test_connection_1_each_lupin_setting_removed_refuses_the_start_and_names_it( tmp_path, name ):
    """
    Verify that removing a required Lupin setting refuses startup and names the key.

    Requires:
        - tmp_path is a writable temporary directory.
        - name is a parametrized Lupin configuration key.

    Ensures:
        - The refusal message names the missing key with the expected prefix.
        - FakeLupin receives no requests during the refused start.

    Raises:
        - AssertionError when the refusal message mismatches or FakeLupin receives a request.
    """
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) )
        assert sentence.startswith( f"{name}: missing: the key is required\n'Splainer says: [{name}] = " )
        assert lupin.requests == []


@pytest.mark.parametrize( "owner_text, fragment", [ ( "no address here", "does not hold one address" ), ( "", "does not hold one address" ) ] )
def test_card_1_an_owner_file_with_no_address_refuses_the_start_with_the_splainer_line( tmp_path, owner_text, fragment ):
    """
    Verify startup refuses an owner file with no address and includes the splainer line.

    Requires:
        - tmp_path is a temporary directory provided by pytest.
        - owner_text is text without an address and fragment is the expected message substring.

    Ensures:
        - The refusal message starts with the owner file prefix, contains fragment, and includes the splainer line.

    Raises:
        - AssertionError when the refusal message lacks the expected prefix, fragment, or splainer line.
    """
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, owner_text=owner_text ) )
        assert sentence.startswith( "kernel lupin owner file: " ) and fragment in sentence and "'Splainer says: [kernel lupin owner file] = " in sentence


def test_card_1_an_absent_owner_setting_and_an_absent_owner_file_refuse_the_start( tmp_path ):
    """
    Verify startup refuses a missing owner-file setting or an unreadable owner file.

    Requires:
        - `tmp_path` is a writable directory.

    Ensures:
        - Omitting `kernel lupin owner file` produces a missing-key refusal message.
        - Removing the configured owner file produces an unreadable-file refusal naming `FileNotFoundError`.

    Raises:
        - AssertionError when either startup refusal message does not match the expected text.
    """
    with FakeLupin() as lupin:
        assert refusal_of( build_start_root( tmp_path / "a", lupin.url, edits={ "kernel lupin owner file": None } ) ).startswith( "kernel lupin owner file: missing: the key is required" )
        root = build_start_root( tmp_path / "b", lupin.url )
        root[ "owner_file" ].unlink()
        sentence = refusal_of( root )
        assert sentence.startswith( "kernel lupin owner file: cannot read " ) and "FileNotFoundError" in sentence


@pytest.mark.parametrize( "name", [ "kernel engine quota spawn floor", "kernel engine quota reserve", "kernel engine quota reserve mode", "kernel engine quota reserve roles" ] )
def test_quota_13_each_quota_key_removed_refuses_the_start( tmp_path, name ):
    """
    Verify that removing any required quota key causes start to refuse.

    Requires:
        - tmp_path is a writable temporary directory.
        - name is one of the four parametrized quota configuration keys.

    Ensures:
        - Asserts that the start refusal begins with "<name>: missing: the key is required".

    Raises:
        - AssertionError when the refusal message does not start with the expected prefix.
    """
    with FakeLupin() as lupin:
        assert refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) ).startswith( f"{name}: missing: the key is required" )


@pytest.mark.parametrize( "name", [ "kernel engine meter seconds", "kernel engine meter max age seconds", "kernel engine login remind hours",
                                    "kernel engine quota reopen card min minutes", "kernel engine overage" ] )
def test_quota_15_each_engine_account_key_removed_refuses_the_start( tmp_path, name ):
    """
    Verify that removing any required engine-account key refuses startup.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.
        - `name` is a parametrized engine-account configuration key.

    Ensures:
        - Startup is refused with a missing-key message naming `name`.

    Raises:
        - AssertionError when the refusal does not start with the expected missing-key message.
    """
    with FakeLupin() as lupin:
        assert refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) ).startswith( f"{name}: missing: the key is required" )


def test_splainer_2_every_kernel_setting_the_kernel_reads_has_a_line_in_the_real_splainer_file():
    """
    Verify that every deployed kernel setting has an entry in the real splainer file.

    Reads the real splainer file under the default section and excludes settings not yet deployed to lupin.

    Ensures:
        - All non-pending kernel settings appear in the default section of the real splainer file.

    Raises:
        - AssertionError when any non-pending kernel setting is missing from the splainer file.
    """
    ini, splainer = read_committed_settings()
    import configparser
    parser = configparser.ConfigParser( interpolation=None )
    parser.read_string( splainer )
    lines  = dict( parser.items( "default" ) )
    pending = find_settings_not_yet_in_lupin( lines )                                          # row 222's line, until lupin's deploy
    assert find_unexplained_settings( lines, [ setting.name for setting in SETTINGS if setting.name not in pending ] ) == []


def test_a_bad_table_row_and_a_bad_scalar_together_name_the_table_row( tmp_path ):
    """
    Verify the start reads the tables' loaders before the scalar settings (row 142).

    Ensures:
        - with one misspelled context window row and one bad scalar setting, the refusal names the table row
        - with the table row mended, the same start names the scalar

    Raises:
        - AssertionError when the scalar is named first
    """
    table_row = "kernel context windows agy fable-5.1-high ceiling tokens"
    scalar    = "kernel stop drain seconds"
    with FakeLupin() as lupin:
        both   = refusal_of( build_start_root( tmp_path / "both", lupin.url, edits={ table_row: "many", scalar: "ten" } ) )
        scalar_only = refusal_of( build_start_root( tmp_path / "scalar", lupin.url, edits={ scalar: "ten" } ) )
    assert both.startswith( f"{table_row}:" )
    assert scalar_only.startswith( f"{scalar}:" )


@pytest.mark.parametrize( "drain, grace, refused", [ ( "180", "10", False ), ( "190", "10", False ), ( "191", "10", True ), ( "180", "16", True ) ] )
def test_g2_a_start_refuses_settings_under_which_a_stop_could_outlast_the_units_limit( tmp_path, drain, grace, refused ):
    """
    Verify the start checks the plain stop's budget.

    Requires:
        - drain and grace are the words of `kernel stop drain seconds` and `kernel stop grace seconds` on the copy.

    Ensures:
        - a drain plus twice the grace plus 20 above 230 is refused with exit 78's sentence, naming the drain setting and its splainer line
        - a sum of exactly 230 or less starts, with both values as read
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel stop drain seconds": drain, "kernel stop grace seconds": grace } )
        if refused:
            kernel, splainer = refusal_of( root ).split( "\n", 1 )
            assert kernel.startswith( f"kernel stop drain seconds: kernel stop drain seconds ({drain}) plus twice kernel stop grace seconds ({grace})" )
            assert kernel.endswith( "more than the unit's 230" ) and splainer.startswith( "'Splainer says: [kernel stop drain seconds] = " )
        else:
            runtime = start_with( root ).runtime
            assert ( runtime.stop_drain_seconds, runtime.stop_grace_seconds ) == ( int( drain ), int( grace ) )


@pytest.mark.parametrize( "name", [ "kernel stop drain seconds", "kernel fleet size cap", "kernel host class", "kernel engine meter seconds" ] )
def test_splainer_2_a_start_refused_for_a_missing_setting_prints_that_settings_real_line( tmp_path, name ):
    """
    Verify a missing required setting refusal prints the setting's splainer line.

    Requires:
        - tmp_path is a writable pytest temporary directory.
        - name is a required kernel setting key removed via edits.

    Ensures:
        - The refusal reports the missing key on the first line.
        - The second line starts with the setting's splainer entry without a missing-line fallback.

    Raises:
        - AssertionError when the refusal text or splainer line does not match.
    """
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) )
        kernel, splainer = sentence.split( "\n", 1 )
        assert kernel == f"{name}: missing: the key is required"
        assert splainer.startswith( f"'Splainer says: [{name}] = " ) and "no line for" not in splainer


def test_settings_8_the_start_digest_equals_the_checkers_and_four_edits_on_a_copy_are_recorded_as_ruled( tmp_path ):
    """
    Verify the start settings digest and how four edits to the settings file are recorded.

    Checks that the initial digest matches the computed settings digest. Then applies a comment, a non-kernel edit, a kernel edit, and a revert.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Comment and non-kernel edits produce no recorded changes and leave the changed flag false.
        - A kernel setting edit records one change with updated digest and pairs, and sets the changed flag true.
        - Restoring the original file records a change back to the start digest and clears the changed flag.

    Raises:
        - AssertionError when any digest, recorded change, pair value, or changed flag check fails.
    """
    with FakeLupin() as lupin:
        root     = build_start_root( tmp_path, lupin.url )
        state    = start_with( root )
        reader   = state.admission_reader
        path     = root[ "settings_path" ]
        original = path.read_text( encoding="utf-8" )
        start    = state.settings_sha256
        assert start == compute_settings_digest( { key: reader.manager.get( key, silent=True ) for key in reader.manager.get_keys() } )

        def write_then_admit( text, moment ):
            """
            Write text to the test file, set its timestamps, and trigger a reader refresh.

            Requires:
                - text is a string and moment is a numeric timestamp.

            Ensures:
                - The file at path contains text encoded as UTF-8.
                - Both access and modification times of path equal moment.
                - reader.get_current() has been called once.

            Raises:
                - nothing
            """
            path.write_text( text, encoding="utf-8" )
            os.utime( path, ( moment, moment ) )
            reader.get_current()

        write_then_admit( original + "\n; a comment added to the copy\n", 1_000_000_010 )                        # a comment
        assert reader.take_settings_changes() == [] and reader.has_changed_since_start() is False
        write_then_admit( replace_setting( original, "app timezone", "America/Chicago" ), 1_000_000_020 )          # a setting of lupin's own
        assert reader.take_settings_changes() == [] and reader.has_changed_since_start() is False
        write_then_admit( replace_setting( original, "kernel fleet size cap", "13" ), 1_000_000_030 )              # a kernel setting
        changes = reader.take_settings_changes()
        assert len( changes ) == 1 and changes[ 0 ][ "names" ] == [ "kernel fleet size cap" ]
        assert changes[ 0 ][ "previous_sha256" ] == start and reader.has_changed_since_start() is True
        assert changes[ 0 ][ "settings_sha256" ] == compute_settings_digest( { key: reader.manager.get( key, silent=True ) for key in reader.manager.get_keys() } )
        assert reader.start_pairs[ "kernel fleet size cap" ] == "14" and reader.pairs[ "kernel fleet size cap" ] == "13"
        write_then_admit( original, 1_000_000_040 )                                                                # put back
        second = reader.take_settings_changes()
        assert len( second ) == 1 and second[ 0 ][ "settings_sha256" ] == start and reader.has_changed_since_start() is False


def test_quota_7_a_start_turns_both_credit_switches_off_on_the_copy_and_records_what_it_found( tmp_path ):
    """
    Verify main disables both credit switches in settings.json and logs the change.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - main exits with zero when both credit switches start enabled.
        - settings.json sets useG1Credits and useAiCredits to false while keeping model unchanged.
        - The kernel log records an engine.overage entry with the found and set switch values.

    Raises:
        - AssertionError when exit code, settings.json content, or engine.overage log differs.
    """
    with FakeLupin() as lupin:
        root     = build_start_root( tmp_path, lupin.url )
        settings = Path( root[ "home" ] ) / ".gemini/antigravity-cli/settings.json"
        settings.parent.mkdir( parents=True )
        settings.write_text( json.dumps( { "model": "x", "useG1Credits": True, "useAiCredits": True } ) )
        assert main( root[ "environment" ], root[ "home" ], bind=lambda budget: False, **build_account_arguments(), **build_check_arguments() ) == 0
        written = json.loads( settings.read_text() )
        assert ( written[ "useG1Credits" ], written[ "useAiCredits" ], written[ "model" ] ) == ( False, False, "x" )
        lines   = [ json.loads( line ) for path in sorted( ( Path( root[ "home" ] ) / ".lupin/kernel/log" ).glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        overage = [ line[ "data" ] for line in lines if line[ "kind" ] == "engine.overage" ]
        assert overage == [ { "found": { "useG1Credits": True, "useAiCredits": True }, "set": { "useG1Credits": False, "useAiCredits": False } } ]


def test_quota_2_a_lapsed_sign_in_at_the_start_is_recorded_and_its_card_waits_to_be_posted_and_the_start_goes_on( tmp_path ):
    """
    Verify startup records a lapsed sign-in, queues an urgent card, and continues.

    Requires:
        - `tmp_path` is a writable temporary directory for the test root.

    Ensures:
        - `main` returns 0 when the account runner reports a lapsed sign-in.
        - `state.monitor.account.login` is `"lapsed"` and one urgent card is queued in `state.pending_cards`.
        - `state.monitor.post_card` points to `state.card_poster.post_card`.
        - The kernel JSONL log contains an `engine.login` entry with state `"lapsed"`.

    Raises:
        - AssertionError when any startup state, pending card, hook, or log check fails.
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        seen   = []
        assert main( root[ "environment" ], root[ "home" ], serve=lambda state, fields: seen.append( state ), bind=lambda budget: False,
                     account_run=FakeAgy( [ None ] ), account_sleep=lambda seconds: None, **build_check_arguments() ) == 0
        state  = seen[ 0 ]
        assert state.monitor.account.login == "lapsed" and len( state.pending_cards ) == 1
        card, context = state.pending_cards[ 0 ]
        assert card[ "priority" ] == "urgent" and "has lapsed" in card[ "message" ] and context == { "persona_id": None, "level": None, "word": None }
        assert state.monitor.post_card == state.card_poster.post_card            # D4: the start's hook is the card's post (row 216, ruling 12)
        lines  = [ json.loads( line ) for path in sorted( ( Path( root[ "home" ] ) / ".lupin/kernel/log" ).glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        assert [ line[ "data" ][ "state" ] for line in lines if line[ "kind" ] == "engine.login" ] == [ "lapsed" ]


def test_the_prepare_step_adds_the_later_fields_and_a_refusal_of_it_exits_78_before_the_record( tmp_path ):
    """
    Verify prepare fields appear in kernel.started and a refusal exits 78 before logging.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Fields returned by prepare are recorded in the kernel.started log entry.
        - A ServiceRefused error from prepare exits with status 78 and writes to stderr.
        - No kernel.started log entry is written when prepare raises ServiceRefused.

    Raises:
        - AssertionError when any exit code, stderr message, or log check fails.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        assert main( root[ "environment" ], root[ "home" ], prepare=lambda state, home: { "reattached": 2 }, serve=lambda state, fields: None, bind=lambda budget: True,
                     **build_account_arguments(), **build_check_arguments() ) == 0
        log   = Path( root[ "home" ] ) / ".lupin/kernel/log"
        lines = [ json.loads( line ) for path in sorted( log.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        assert [ line for line in lines if line[ "kind" ] == "kernel.started" ][ 0 ][ "data" ][ "reattached" ] == 2

        def refuse( state, home ):
            """
            Raise ServiceRefused indicating another kernel serves the socket.

            Raises:
                - ServiceRefused on every call.
            """
            raise ServiceRefused( "another kernel is already serving the socket" )
        errors = []
        assert main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=errors.append, flush=lambda: None ), prepare=refuse, bind=lambda budget: True,
                     **build_account_arguments(), **build_check_arguments() ) == 78
        assert "another kernel" in "".join( errors )
        assert len( [ line for path in sorted( log.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() if '"kernel.started"' in line ] ) == 1
