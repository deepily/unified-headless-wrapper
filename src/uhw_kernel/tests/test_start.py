"""
The kernel's start, on the fakes (a fake Lupin on the loopback address, a copy of lupin's settings files under the test's own
`LUPIN_ROOT`): Settings-5, Credential-1, `Lupin-request-1`, the settings' mapping (integration review, section C), and the
gates of Kernel-2 that need only a copy of lupin's files (Connection-1's removals, Card-1, Quota-13, Quota-15, Splainer-2 part 2,
Settings-8's copy half). The same gates against the real server on port 8000 are in tests/test_testvm.py behind the `testvm` marker.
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
from uhw_kernel.tests.start_support import ( BLOCK_WORD, OWNER_ADDRESS, SIGN_IN_PASSWORD, LAUNCH_VALUE, build_check_arguments, build_start_root, find_settings_not_yet_in_lupin, read_real_settings,
                                              replace_setting )

def build_account_arguments( outcome=None ):
    """Ensures: the arguments of `main` that keep the engine account on a fake `agy` (a good meter by default) and off the real one."""
    return { "account_run": FakeAgy( [ usage_today() if outcome is None else outcome ] ), "account_sleep": lambda seconds: None }


def start_with( root, **overrides ):
    """Ensures: returns the StartState of a start on the built root, with the fakes' arguments and the changes made."""
    return run_start_checks( root[ "environment" ], root[ "home" ], **{ **build_check_arguments(), **overrides } )


def refusal_of( root, **overrides ):
    """Ensures: returns the sentence a start on the built root is refused with."""
    with pytest.raises( StartRefused ) as caught:
        start_with( root, **overrides )
    return str( caught.value )


# ---- Settings-5: the two variables ----------------------------------------------------------------------------------

def test_settings_5_each_fault_of_the_two_variables_ends_the_start_with_78_and_one_sentence( tmp_path ):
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
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        errors = []
        code   = main( { **root[ "environment" ], "LUPIN_ROOT": "relative" }, root[ "home" ], types.SimpleNamespace( write=errors.append, flush=lambda: None ),
                       bind=lambda budget: False, **build_account_arguments(), **build_check_arguments() )
        assert code == 78 and "".join( errors ).startswith( "LUPIN_ROOT: not a full path: 'relative'" )


def test_a_root_with_no_settings_file_or_no_such_block_is_refused_in_the_readers_sentence( tmp_path ):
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
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        served = []
        assert main( root[ "environment" ], root[ "home" ], serve=lambda state, fields: served.append( fields ), bind=lambda budget: True,
                     **build_account_arguments(), **build_check_arguments() ) == 0
        log    = Path( root[ "home" ] ) / ".lupin/kernel/log"
        lines  = [ json.loads( line ) for path in sorted( log.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        started = [ line for line in lines if line[ "kind" ] == "kernel.started" ]
        assert len( started ) == 1 and started[ 0 ][ "persona_id" ] is None
        kinds = [ line[ "kind" ] for line in lines if line[ "kind" ] != "log.segment" ]
        assert kinds == [ "engine.meter" ] * 6 + [ "engine.login", "kernel.started" ]                  # the first meter read comes first
        data = started[ 0 ][ "data" ]
        assert set( data ) == { "version", "host", "settings_sha256", "settings_block", "persona_account_privileged", "invariants", "slice_bound" }
        assert "config_sha256" not in data and "owner_user_id_present" not in data
        assert data[ "settings_block" ] == "Lupin: Testing" and data[ "slice_bound" ] is True
        assert served == [ data ]


def describe_credential_path( path ):
    """Ensures: returns the mode, the content and (for a file) the modification time: what the start must leave as it found it."""
    status = os.stat( path )
    return ( status.st_mode, path.read_text() if path.is_file() else None, status.st_mtime_ns if path.is_file() else None )


def test_credential_2_the_start_names_the_credential_checks_and_leaves_the_credential_files_as_they_were( tmp_path ):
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
    codes, errors = [], []

    def start_on( work, url, edits=None ):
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
    with FakeLupin( "unauthorized" ) as lupin:
        root = build_start_root( tmp_path, lupin.url )
        main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=lambda text: None, flush=lambda: None ), bind=lambda budget: False,
              **build_account_arguments(), **build_check_arguments() )
        assert len( lupin.requests ) == 1
        assert not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()


@pytest.mark.parametrize( "mode, code", [ ( "forbidden", 78 ), ( "error", 78 ), ( "empty", 78 ), ( "flat", 78 ), ( "cut", 1 ), ( "garbage", 1 ) ] )
def test_a_403_a_500_and_a_200_with_no_map_are_refusals_and_a_cut_or_broken_answer_is_a_failure_that_is_retried( tmp_path, mode, code ):
    with FakeLupin( mode ) as lupin:
        root   = build_start_root( tmp_path, lupin.url )
        output = []
        assert main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=output.append, flush=lambda: None ), bind=lambda budget: False,
                     **build_account_arguments(), **build_check_arguments() ) == code
        assert "".join( output ).startswith( "Lupin at " )


def test_a_service_login_on_lupins_real_shaped_approver_map_refuses_the_start_with_the_credential_sentence( tmp_path ):
    with FakeLupin( approver_accounts={ "service@example.org": "chief_of_staff", "owner@example.org": "owner" } ) as lupin:
        assert refusal_of( build_start_root( tmp_path, lupin.url ) ) == "service login on the approver map: ['service@example.org']"


def test_the_timeout_setting_is_required_and_bounded_and_a_refusal_names_it_with_its_splainer_line( tmp_path ):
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
    privileged = { "run": lambda *arguments, **keywords: types.SimpleNamespace( returncode=0 ), "group_names": [ "users" ] }
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path / "a", lupin.url )
        assert start_with( root, **privileged ).account_privileged is True
        root = build_start_root( tmp_path / "b", lupin.url, edits={ "kernel host class": "production" } )
        assert "passwordless sudo or is in the docker group" in refusal_of( root, **privileged )
        assert start_with( root ).account_privileged is False


def test_the_privilege_check_reads_the_docker_group_and_sudo():
    refused = lambda *arguments, **keywords: types.SimpleNamespace( returncode=1 )
    assert detect_privileged_account( refused, [ "users", "docker" ] ) is True
    assert detect_privileged_account( refused, [ "users" ] ) is False
    assert detect_privileged_account( lambda *arguments, **keywords: types.SimpleNamespace( returncode=0 ), [ "users" ] ) is True

    def absent( *arguments, **keywords ): raise OSError( "no sudo" )

    assert detect_privileged_account( absent, [ "users" ] ) is False


# ---- the mapping from the settings to the modules ----------------------------------------------------------------------

def test_the_start_maps_the_53_settings_to_the_modules_that_are_handed_them( tmp_path ):
    with FakeLupin() as lupin:
        state = start_with( build_start_root( tmp_path, lupin.url ) )
    values, runtime = state.values, state.runtime
    assert len( values ) == len( SETTINGS ) == 53
    assert values[ "kernel lupin post timeout seconds" ] == 10                      # row 222: the starting value
    assert ( runtime.log_settings.segment_max_megabytes, runtime.log_settings.frame_max_kilobytes ) == ( values[ "kernel log segment max megabytes" ], values[ "kernel log frame max kilobytes" ] )
    host, admission = runtime.host_config, state.admission_reader.configuration
    assert ( host.host_class, host.host_pressure_ratio, host.host_pressure_rearm ) == ( values[ "kernel host class" ], values[ "kernel host pressure ratio" ], values[ "kernel host pressure rearm" ] )
    assert ( host.host_reserve_ratio, host.host_reserve_floor_bytes ) == ( admission.settings.host_reserve_ratio, admission.settings.host_reserve_floor_bytes )
    assert ( host.notice_ratio, host.respin_ratio, host.respin_window_hours ) == ( admission.memory_settings.notice_ratio, admission.memory_settings.respin_ratio, admission.memory_settings.respin_window_hours )
    assert ( host.idle_hibernate_minutes, host.idle_hibernate_minutes_under_pressure ) == ( values[ "kernel fleet idle hibernate minutes" ], values[ "kernel host idle hibernate minutes under pressure" ] )
    assert host.total_bytes == read_total_memory_bytes() and host.budget_bytes > 0
    stop, guard = runtime.build_stop_sequence(), runtime.build_crash_guard()
    assert ( stop.drain_seconds, stop.grace_seconds ) == ( values[ "kernel stop drain seconds" ], values[ "kernel stop grace seconds" ] )
    assert ( guard.count, guard.window.total_seconds() ) == ( values[ "kernel crash loop count" ], values[ "kernel crash loop minutes" ] * 60 )
    assert runtime.memento_verify_max_age_hours == values[ "kernel memento verify max age hours" ]
    session = runtime.build_session_settings( "advise", "respin", None, "none" )
    assert ( session.held_turn_seconds, session.interrupt_exit_seconds, session.launch_opening_seconds, session.stderr_lines_per_minute ) == (
        values[ "kernel watch held turn seconds" ], values[ "kernel interrupt exit seconds" ], values[ "kernel launch opening seconds" ], values[ "kernel log stderr lines per minute" ] )
    assert ( session.held_turn_action, session.pressure.action, session.pressure.respin_ratio_override, session.pressure.compaction_action ) == ( "advise", "respin", None, "none" )
    assert session.pressure.context_windows is runtime.context_windows and session.pressure.notice_ratio == runtime.context_pressure.notice_ratio
    assert session.pressure.class_boundary_tokens == runtime.context_pressure.class_boundary_tokens


def test_the_launch_overrides_are_the_words_beyond_the_three():
    assert read_launch_overrides( { "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE } ) is None
    assert read_launch_overrides( { "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE + " kernel_fleet_size_cap=3 other=x" } ) == { "kernel_fleet_size_cap": "3", "other": "x" }


def test_the_memory_total_is_read_from_the_meminfo_file_or_the_start_is_refused( tmp_path ):
    meminfo = tmp_path / "meminfo"
    meminfo.write_text( "MemFree: 5 kB\nMemTotal:       2048 kB\n" )
    assert read_total_memory_bytes( str( meminfo ) ) == 2048 * 1024
    meminfo.write_text( "MemFree: 5 kB\n" )
    with pytest.raises( StartRefused ): read_total_memory_bytes( str( meminfo ) )
    with pytest.raises( StartRefused ): read_total_memory_bytes( str( tmp_path / "nowhere" ) )


# ---- gates of Kernel-2 that need only a copy of lupin's files ---------------------------------------------------------------

@pytest.mark.parametrize( "name", [ "kernel lupin url", "kernel lupin key file" ] )
def test_connection_1_each_lupin_setting_removed_refuses_the_start_and_names_it( tmp_path, name ):
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) )
        assert sentence.startswith( f"{name}: missing: the key is required\n'Splainer says: [{name}] = " )
        assert lupin.requests == []


@pytest.mark.parametrize( "owner_text, fragment", [ ( "no address here", "does not hold one address" ), ( "", "does not hold one address" ) ] )
def test_card_1_an_owner_file_with_no_address_refuses_the_start_with_the_splainer_line( tmp_path, owner_text, fragment ):
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, owner_text=owner_text ) )
        assert sentence.startswith( "kernel lupin owner file: " ) and fragment in sentence and "'Splainer says: [kernel lupin owner file] = " in sentence


def test_card_1_an_absent_owner_setting_and_an_absent_owner_file_refuse_the_start( tmp_path ):
    with FakeLupin() as lupin:
        assert refusal_of( build_start_root( tmp_path / "a", lupin.url, edits={ "kernel lupin owner file": None } ) ).startswith( "kernel lupin owner file: missing: the key is required" )
        root = build_start_root( tmp_path / "b", lupin.url )
        root[ "owner_file" ].unlink()
        sentence = refusal_of( root )
        assert sentence.startswith( "kernel lupin owner file: cannot read " ) and "FileNotFoundError" in sentence


@pytest.mark.parametrize( "name", [ "kernel engine quota spawn floor", "kernel engine quota reserve", "kernel engine quota reserve mode", "kernel engine quota reserve roles" ] )
def test_quota_13_each_quota_key_removed_refuses_the_start( tmp_path, name ):
    with FakeLupin() as lupin:
        assert refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) ).startswith( f"{name}: missing: the key is required" )


@pytest.mark.parametrize( "name", [ "kernel engine meter seconds", "kernel engine meter max age seconds", "kernel engine login remind hours",
                                    "kernel engine quota reopen card min minutes", "kernel engine overage" ] )
def test_quota_15_each_engine_account_key_removed_refuses_the_start( tmp_path, name ):
    with FakeLupin() as lupin:
        assert refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) ).startswith( f"{name}: missing: the key is required" )


def test_splainer_2_every_kernel_setting_the_kernel_reads_has_a_line_in_the_real_splainer_file():
    ini, splainer = read_real_settings()
    import configparser
    parser = configparser.ConfigParser( interpolation=None )
    parser.read_string( splainer )
    lines  = dict( parser.items( "default" ) )
    pending = find_settings_not_yet_in_lupin( lines )                                          # row 222's line, until lupin's deploy
    assert find_unexplained_settings( lines, [ setting.name for setting in SETTINGS if setting.name not in pending ] ) == []


@pytest.mark.parametrize( "name", [ "kernel stop drain seconds", "kernel fleet size cap", "kernel host class", "kernel engine meter seconds" ] )
def test_splainer_2_a_start_refused_for_a_missing_setting_prints_that_settings_real_line( tmp_path, name ):
    with FakeLupin() as lupin:
        sentence = refusal_of( build_start_root( tmp_path, lupin.url, edits={ name: None } ) )
        kernel, splainer = sentence.split( "\n", 1 )
        assert kernel == f"{name}: missing: the key is required"
        assert splainer.startswith( f"'Splainer says: [{name}] = " ) and "no line for" not in splainer


def test_settings_8_the_start_digest_equals_the_checkers_and_four_edits_on_a_copy_are_recorded_as_ruled( tmp_path ):
    with FakeLupin() as lupin:
        root     = build_start_root( tmp_path, lupin.url )
        state    = start_with( root )
        reader   = state.admission_reader
        path     = root[ "settings_path" ]
        original = path.read_text( encoding="utf-8" )
        start    = state.settings_sha256
        assert start == compute_settings_digest( { key: reader.manager.get( key, silent=True ) for key in reader.manager.get_keys() } )

        def write_then_admit( text, moment ):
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
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        assert main( root[ "environment" ], root[ "home" ], prepare=lambda state, home: { "reattached": 2 }, serve=lambda state, fields: None, bind=lambda budget: True,
                     **build_account_arguments(), **build_check_arguments() ) == 0
        log   = Path( root[ "home" ] ) / ".lupin/kernel/log"
        lines = [ json.loads( line ) for path in sorted( log.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        assert [ line for line in lines if line[ "kind" ] == "kernel.started" ][ 0 ][ "data" ][ "reattached" ] == 2

        def refuse( state, home ): raise ServiceRefused( "another kernel is already serving the socket" )
        errors = []
        assert main( root[ "environment" ], root[ "home" ], types.SimpleNamespace( write=errors.append, flush=lambda: None ), prepare=refuse, bind=lambda budget: True,
                     **build_account_arguments(), **build_check_arguments() ) == 78
        assert "another kernel" in "".join( errors )
        assert len( [ line for path in sorted( log.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() if '"kernel.started"' in line ] ) == 1
