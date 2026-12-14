"""
Tests for the host-state guard, the reversed order and the not-run readings.

The guard reads the checkout, the open registry rows, the persona scopes and the stray files, and names each that changed. A server restart between two readings reports a test not run. An absent decision setting reports its row by name. These tests run on the unit tier: no scope command, no server, no GPU.
"""
import configparser
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests import restart_support as support
from uhw_kernel.tests.conftest import reverse_items
from uhw_kernel.tests.lupin_clone import ( HostGuard, UNREACHABLE_SETTING, describe_host_change, read_host_state, read_open_rows, read_preconditions, read_scope_names,
                                           read_stray_files, require_host_unchanged )
from uhw_kernel.tests.project_paths import get_source_root

ZONE = ZoneInfo( "America/New_York" )


def make_checkout( tmp_path ):
    """
    Make a tiny git checkout with one committed file.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - returns the checkout's path; `git status` there is clean
    """
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    for command in ( [ "init", "-q" ], [ "config", "user.email", "t@example.org" ], [ "config", "user.name", "t" ], [ "config", "commit.gpgsign", "false" ] ):
        subprocess.run( [ "git", "-C", str( checkout ) ] + command, check=True )
    ( checkout / "a.txt" ).write_text( "a\n" )
    subprocess.run( [ "git", "-C", str( checkout ), "add", "a.txt" ], check=True )
    subprocess.run( [ "git", "-C", str( checkout ), "commit", "-q", "-m", "one" ], check=True )
    return checkout


def write_registry( path, *rows ):
    """
    Write a registry file holding rows of the given ( persona id, state ).

    Ensures:
        - the file exists at `path` and holds one row for each pair
    """
    registry = Registry( str( path ) )
    for persona_id, state in rows:
        registry.rows[ persona_id ] = PersonaRow( persona_id, "worker", "agy", "fable-5.1-high", "uhw", f"agy.cli@uhw.deepily.ai#{persona_id}", "/w", state=state )
    registry.flush()


SCOPES = ( 0, "lupin-persona-aaaa0001.scope loaded active running a scope\nsession-1.scope loaded active running Session 1\n"
           "lupin-persona-bbbb0002.scope loaded inactive dead another\n" )


def test_the_scope_list_keeps_only_persona_scopes_and_an_absent_service_manager_holds_none():
    """
    Verify `read_scope_names` reads the persona scopes from the service manager's list.

    Ensures:
        - only names with the persona prefix and the `.scope` suffix are returned, sorted
        - a command that fails gives an empty list

    Raises:
        - AssertionError when another unit is listed or a failed command reports a scope
    """
    assert read_scope_names( lambda argv: SCOPES ) == [ "lupin-persona-aaaa0001.scope", "lupin-persona-bbbb0002.scope" ]
    assert read_scope_names( lambda argv: ( 1, SCOPES[ 1 ] ) ) == []


def test_open_rows_are_the_rows_that_are_not_closed_in_each_registry_file( tmp_path ):
    """
    Verify `read_open_rows` lists live rows only and tolerates a missing file.

    Ensures:
        - an idle row and a busy row are listed, a closed row is not, a path with no file adds none

    Raises:
        - AssertionError when a closed row is listed or a missing file fails
    """
    write_registry( tmp_path / "one.json", ( "aaaa0001", "idle" ), ( "bbbb0002", "closed" ) )
    write_registry( tmp_path / "two.json", ( "cccc0003", "busy" ) )
    assert read_open_rows( [ tmp_path / "one.json", tmp_path / "two.json", tmp_path / "none.json" ] ) == [ "aaaa0001", "cccc0003" ]


def test_stray_files_are_the_files_under_watched_folders_outside_the_allowed_ones( tmp_path ):
    """
    Verify a file inside an allowed folder does not count and one outside it does.

    Ensures:
        - the clone's file and the temporary folder's file are skipped; a file beside them is listed

    Raises:
        - AssertionError when an allowed file is listed or a stray one is missed
    """
    ( tmp_path / "clone" ).mkdir(); ( tmp_path / "scratch" ).mkdir(); ( tmp_path / "clone" / "x" ).write_text( "x" ); ( tmp_path / "scratch" / "y" ).write_text( "y" )
    ( tmp_path / "stray" ).write_text( "z" )
    assert read_stray_files( [ tmp_path ], [ tmp_path / "clone", tmp_path / "scratch" ] ) == [ str( tmp_path / "stray" ) ]


def test_the_guard_names_an_open_row_a_scope_and_a_stray_file( tmp_path ):
    """
    Verify `require_host_unchanged` fails naming each thing a test left.

    Requires:
        - a block that opens a row, makes a scope appear and writes a file under a watched folder

    Ensures:
        - the AssertionError names the row, the scope and the file with their `row +`, `scope +` and `file +` lines

    Raises:
        - AssertionError when a leftover is not named
    """
    checkout, scopes, registry = make_checkout( tmp_path ), [ ( 0, "" ) ], tmp_path / "registry.json"
    watched = tmp_path / "watched"
    watched.mkdir()
    with pytest.raises( AssertionError ) as failure:
        with require_host_unchanged( checkout, [ registry ], [ watched ], [], run=lambda argv: scopes[ 0 ] ):
            write_registry( registry, ( "aaaa0001", "idle" ) )
            scopes[ 0 ] = ( 0, "lupin-persona-aaaa0001.scope loaded active running x\n" )
            ( watched / "left-behind.txt" ).write_text( "x" )
    text = str( failure.value )
    assert "row + aaaa0001" in text and "scope + lupin-persona-aaaa0001.scope" in text and f"file + {watched / 'left-behind.txt'}" in text


def test_the_guard_names_a_changed_checkout_too( tmp_path ):
    """
    Verify a file written into the checkout is named.

    Raises:
        - AssertionError when the checkout's change is not named
    """
    checkout = make_checkout( tmp_path )
    with pytest.raises( AssertionError ) as failure:
        with require_host_unchanged( checkout, run=lambda argv: ( 0, "" ) ):
            ( checkout / "new.txt" ).write_text( "n" )
    assert "status + ?? new.txt" in str( failure.value )


def test_a_clean_run_passes_and_a_closed_row_is_not_a_leftover( tmp_path ):
    """
    Verify a clean run passes, and a row closed at the end is no leftover.

    Raises:
        - AssertionError when the guard fails a clean run
    """
    checkout, registry = make_checkout( tmp_path ), tmp_path / "registry.json"
    with require_host_unchanged( checkout, [ registry ], [], [], run=lambda argv: ( 0, "" ) ):
        write_registry( registry, ( "aaaa0001", "closed" ) )
    assert describe_host_change( read_host_state( checkout, [ registry ], run=lambda argv: ( 0, "" ) ), read_host_state( checkout, [ registry ], run=lambda argv: ( 0, "" ) ) ) == ""


def test_the_host_guard_fixture_object_counts_a_registry_made_during_the_test_as_a_leftover_only_when_open( tmp_path ):
    """
    Verify `HostGuard` watches files the test names as it goes.

    Ensures:
        - a watched registry created later with an open row fails `check`; with only a closed row it passes

    Raises:
        - AssertionError when the verdict is the other way round
    """
    checkout, registry = make_checkout( tmp_path ), tmp_path / "registry.json"
    guard = HostGuard( checkout, run=lambda argv: ( 0, "" ) )
    guard.registry_paths.append( registry )
    write_registry( registry, ( "aaaa0001", "closed" ) )
    guard.check()
    write_registry( registry, ( "aaaa0001", "idle" ) )
    with pytest.raises( AssertionError, match="row \\+ aaaa0001" ):
        guard.check()


def make_reading( started ):
    """Ensures: returns a reading with the given container start time and nothing else read."""
    return { "created": started, "started": started, "idle_exit_code": 0, "stamp_line": None, "stamped": None, "now": started }


def test_two_readings_with_different_container_start_times_report_not_run():
    """
    Verify a restart between two readings gives the not-run sentence, naming both, and a skip.

    Ensures:
        - different start times give a sentence starting `not run: port 8000 restarted mid-turn, readings`; equal or unreadable ones give None
        - `skip_if_restarted` skips with that sentence

    Raises:
        - AssertionError when a restart goes unreported or an unchanged server is reported
    """
    first, second = datetime( 2026, 12, 11, 9, 0, 0, tzinfo=ZONE ), datetime( 2026, 12, 11, 9, 5, 0, tzinfo=ZONE )
    sentence = support.find_restart_between( make_reading( first ), make_reading( second ) )
    assert sentence.startswith( "not run: port 8000 restarted mid-turn, readings " ) and first.isoformat() in sentence and second.isoformat() in sentence
    assert support.find_restart_between( make_reading( first ), make_reading( first ) ) is None
    assert support.find_restart_between( make_reading( None ), make_reading( second ) ) is None
    with pytest.raises( pytest.skip.Exception, match="not run: port 8000 restarted mid-turn" ):
        support.skip_if_restarted( make_reading( first ), make_reading( second ) )


def test_an_absent_decision_setting_is_reported_by_its_row_and_a_present_one_is_read():
    """
    Verify the precondition names row 320 when the setting's line is absent.

    Ensures:
        - an absent setting skips with `not run: row 320, kernel gate unreachable decision absent`
        - a present one returns its word

    Raises:
        - AssertionError when the skip's text differs or a present setting is not read
    """
    with pytest.raises( pytest.skip.Exception ) as skipped:
        read_preconditions( { "kernel host class": "test" } )
    assert str( skipped.value ) == f"not run: row 320, {UNREACHABLE_SETTING} absent"
    assert read_preconditions( { UNREACHABLE_SETTING: "deny" } ) == { UNREACHABLE_SETTING: "deny" }


def test_the_reversed_order_is_the_collected_order_last_to_first():
    """
    Verify `reverse_items` returns a reversed copy and leaves its argument alone.

    Raises:
        - AssertionError when the order or the argument changes wrongly
    """
    items = [ 1, 2, 3 ]
    assert reverse_items( items ) == [ 3, 2, 1 ] and items == [ 1, 2, 3 ]


def test_the_reverse_order_option_runs_the_tests_last_to_first( tmp_path ):
    """
    Verify `--reverse-order` reverses a real collection.

    Requires:
        - a folder with a tiny test file and a `conftest.py` that loads this package's option hooks

    Ensures:
        - with the option the three tests run in reverse of their file order; without it, in file order

    Raises:
        - AssertionError when the order differs
    """
    folder = tmp_path / "t"
    folder.mkdir()
    ( folder / "conftest.py" ).write_text( "from uhw_kernel.tests.conftest import pytest_addoption, pytest_collection_modifyitems\n" )
    ( folder / "test_order.py" ).write_text( "def test_a(): pass\ndef test_b(): pass\ndef test_c(): pass\n" )
    def order( *extra ):
        """Ensures: the names of the tests in the order pytest ran them."""
        done = subprocess.run( [ sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", *extra, str( folder ) ], capture_output=True, text=True, cwd=folder,
                               env={ "PATH": os.environ[ "PATH" ], "PYTHONPATH": str( get_source_root() ) } )
        return [ line.split( "::" )[ 1 ].split()[ 0 ] for line in done.stdout.splitlines() if "::test_" in line and "PASSED" in line ]
    assert order() == [ "test_a", "test_b", "test_c" ]
    assert order( "--reverse-order" ) == [ "test_c", "test_b", "test_a" ]


def test_a_restart_during_the_block_reports_the_test_not_run_even_when_the_block_failed():
    """
    Verify `require_server_unrestarted` turns a restart into a skip, and no other outcome.

    Ensures:
        - two readings with different start times skip, whether the block ended well or raised
        - equal readings let the block's own exception through

    Raises:
        - AssertionError when a restart is reported as a pass or a failure, or hides an exception when none happened
    """
    first, second = datetime( 2026, 12, 11, 9, 0, 0, tzinfo=ZONE ), datetime( 2026, 12, 11, 9, 5, 0, tzinfo=ZONE )
    def readings( *times ):
        """Ensures: returns a `take` that gives the readings of these start times in turn."""
        queue = [ make_reading( moment ) for moment in times ]
        return lambda: queue.pop( 0 )
    with pytest.raises( pytest.skip.Exception, match="restarted mid-turn" ):
        with support.require_server_unrestarted( readings( first, second ) ): pass
    with pytest.raises( pytest.skip.Exception, match="restarted mid-turn" ):
        with support.require_server_unrestarted( readings( first, second ) ): raise RuntimeError( "the restart broke it" )
    with pytest.raises( RuntimeError, match="its own" ):
        with support.require_server_unrestarted( readings( first, first ) ): raise RuntimeError( "its own" )
    with support.require_server_unrestarted( readings( first, first ) ): pass


def write_settings( checkout, text ):
    """Ensures: writes `text` as the settings file of the checkout."""
    folder = checkout / "src" / "conf"
    folder.mkdir( parents=True )
    ( folder / "lupin-app.ini" ).write_text( text )


def test_the_test_servers_settings_follow_the_inherits_chain( tmp_path ):
    """
    Verify `read_test_server_settings` reads the testing block over every block it inherits.

    Ensures:
        - a setting only in the farthest block is read
        - one the middle block sets wins over the farthest block's value
        - one the testing block sets wins over both
        - a `[default]` setting wins over all, and an `@_` name outside `[default]` is not read

    Raises:
        - AssertionError when a value is from the wrong block
    """
    from uhw_kernel.tests.lupin_clone import read_test_server_settings
    write_settings( tmp_path,
        "[default]\nfoo = bar\n\n"
        "[Lupin: Development]\ninherits = Lupin: Baseline\nkernel gate unreachable decision = allow\nkernel host class = development\n\n"
        "[Lupin: Testing]\ninherits = Lupin: Development\nkernel host class = test\n@_private = no\n\n"
        "[Lupin: Baseline]\napp timezone = America/New_York\nkernel gate unreachable decision = deny\nkernel host class = production\nfoo = baz\n" )
    assert read_test_server_settings( tmp_path ) == {
        "inherits"                         : "Lupin: Development",
        "app timezone"                     : "America/New_York",
        "kernel gate unreachable decision" : "allow",
        "kernel host class"                : "test",
        "foo"                              : "bar",
    }


@pytest.mark.parametrize( "text, error, message", [
    ( "[Lupin: Baseline]\n", configparser.NoSectionError, "Lupin: Testing" ),
    ( "[Lupin: Testing]\ninherits = Lupin: Gone\n", configparser.NoSectionError, "Lupin: Gone" ),
    ( "[Lupin: Testing]\ninherits = Other\n\n[Other]\ninherits = Lupin: Testing\n", ValueError, "returns to" ),
] )
def test_the_test_servers_settings_refuse_a_broken_inherits_chain( tmp_path, text, error, message ):
    """
    Verify `read_test_server_settings` fails loudly on a missing block or a loop.

    Ensures:
        - an absent testing or parent block, and a chain that returns to itself, raise

    Raises:
        - AssertionError when nothing is raised
    """
    from uhw_kernel.tests.lupin_clone import read_test_server_settings
    write_settings( tmp_path, text )
    with pytest.raises( error, match=message ): read_test_server_settings( tmp_path )


def test_the_host_guard_fails_a_row_left_dismissing_in_the_account_registry_and_ignores_one_open_before( tmp_path ):
    """
    Verify a guard given a registry counts only the rows the test leaves open.

    Ensures:
        - a row open before the guard was made does not fail `check`; a row that is `dismissing` afterwards does

    Raises:
        - AssertionError when the verdict is the other way round
    """
    checkout, registry = make_checkout( tmp_path ), tmp_path / "registry.json"
    write_registry( registry, ( "aaaa0001", "idle" ) )
    guard = HostGuard( checkout, run=lambda argv: ( 0, "" ), registry=registry )
    guard.check()
    write_registry( registry, ( "aaaa0001", "idle" ), ( "bbbb0002", "dismissing" ) )
    with pytest.raises( AssertionError, match="row \\+ bbbb0002" ):
        guard.check()


def test_the_host_guard_fails_a_registry_row_the_test_removed( tmp_path ):
    """
    Verify a guard reports a row that was open at the start and is gone or closed.

    Ensures:
        - a row dropped from the registry fails `check` with `row - <id>`; so does a row left `closed`

    Raises:
        - AssertionError when either removal passes
    """
    checkout, registry = make_checkout( tmp_path ), tmp_path / "registry.json"
    write_registry( registry, ( "aaaa0001", "idle" ), ( "bbbb0002", "idle" ) )
    guard = HostGuard( checkout, run=lambda argv: ( 0, "" ), registry=registry )
    write_registry( registry, ( "aaaa0001", "idle" ), ( "bbbb0002", "closed" ) )
    with pytest.raises( AssertionError, match="row - bbbb0002" ):
        guard.check()
    write_registry( registry, ( "aaaa0001", "idle" ) )
    with pytest.raises( AssertionError, match="row - bbbb0002" ):
        guard.check()


def test_the_host_guard_fails_a_scope_the_test_removed( tmp_path ):
    """
    Verify a guard reports a persona scope that existed at the start and is gone.

    Ensures:
        - the scope's name follows `scope -` in the failure

    Raises:
        - AssertionError when the removal passes
    """
    scopes = [ SCOPES[ 1 ] ]
    guard  = HostGuard( make_checkout( tmp_path ), run=lambda argv: ( 0, scopes[ 0 ] ) )
    guard.check()
    scopes[ 0 ] = "session-1.scope loaded active running Session 1\n"
    with pytest.raises( AssertionError, match="scope - lupin-persona-aaaa0001.scope" ):
        guard.check()
