"""
Tests for the reason the kernel's start names, and the unit's `stop-result` file.

The kernel lifecycle spec's amendments for rows 277 and 278 set the rules (`src/rnd/v0.0.1/specs/2026.11.10-t08-kernel-lifecycle-spec.md`).
The first seven tests are the reference module's `StartReasonTests`, copied from `kernel_7_review_rulings.py`.
The rest cover the previous run read from the log, the unit's word, the boot identifier, `prepare_service` and the unit template.
"""
import json
import pathlib
import re

import pytest

from uhw_kernel.kernel_service import ( START_REASONS, STOP_RESULT_NAME, ServiceRefused, decide_start_reason, get_kernel_directory,
                                        prepare_service, read_boot_id, read_previous_start, read_stop_result )
from uhw_kernel.tests.test_kernel_service import build_state, build_store
from uhw_kernel.tests.project_paths import get_package_root

PACKAGE  = get_package_root()
TEMPLATE = PACKAGE / "lupin-kernel.service"


def run_of( stopping_reason, boot_id="a" ):
    """
    Build a previous run as `read_previous_start` returns it.

    Ensures:
        - returns a dict with `stopping_reason` and `boot_id`
    """
    return { "stopping_reason": stopping_reason, "boot_id": boot_id }


def write_log( directory, name, records ):
    """
    Write kernel log records into one segment.

    Requires:
        - records is a list of ( kind, data ) pairs

    Ensures:
        - writes them, one compact JSON line each as `SessionLog` writes them, to `<directory>/<name>.jsonl`
    """
    directory = pathlib.Path( directory )
    directory.mkdir( parents=True, exist_ok=True )
    lines = [ json.dumps( { "timestamp": "2026-12-07T10:00:00.000000-05:00", "kind": kind, "data": data }, separators=( ",", ":" ) ) for kind, data in records ]
    ( directory / f"{name}.jsonl" ).write_text( "".join( line + "\n" for line in lines ) )


def write_boot_id( tmp_path, value ):
    """
    Write a stand-in for the host's boot identifier file.

    Ensures:
        - returns the path, as text, of a file holding value and a newline
    """
    path = tmp_path / "boot_id"
    path.write_text( value + "\n" )
    return str( path )


# The reference module's tests

def test_first_start_has_no_reason():
    """Verify that a first start names no reason."""
    assert decide_start_reason( None, "a", None ) is None


def test_restart_and_stop_are_read_from_the_previous_run():
    """Verify that `restart` and `stop` come from the previous run's stopping record."""
    assert decide_start_reason( run_of( "restart" ), "a", None ) == "restart"
    assert decide_start_reason( run_of( "stop" ), "a", None ) == "stop"


def test_changed_boot_identifier_wins():
    """Verify that a changed boot identifier names `boot` over every other fact."""
    assert decide_start_reason( run_of( "stop" ), "b", None ) == "boot"
    assert decide_start_reason( run_of( None ), "b", "watchdog" ) == "boot"


def test_run_without_a_boot_identifier_is_never_boot():
    """Verify that a previous run with no boot identifier is never `boot`."""
    assert decide_start_reason( run_of( "stop", None ), "b", None ) == "stop"


def test_watchdog_needs_the_units_word_and_no_stopping_record():
    """Verify that `watchdog` needs the unit's word and no stopping record."""
    assert decide_start_reason( run_of( None ), "a", "watchdog" ) == "watchdog"
    assert decide_start_reason( run_of( "restart" ), "a", "watchdog" ) == "restart"


def test_everything_else_is_a_crash():
    """Verify that a run with no stopping record and any other word is a `crash`."""
    for word in ( None, "signal", "core-dump", "exit-code", "" ):
        assert decide_start_reason( run_of( None ), "a", word ) == "crash"


def test_every_answer_is_in_the_set():
    """Verify that every answer is one of the five reasons."""
    for run in ( run_of( "restart" ), run_of( "stop" ), run_of( None ), run_of( None, None ) ):
        for boot in ( "a", "b" ):
            for word in ( None, "watchdog" ):
                assert decide_start_reason( run, boot, word ) in START_REASONS


# The previous run, read from the log

def test_a_log_with_no_started_record_is_a_first_start( tmp_path ):
    """
    Verify that a log with no `kernel.started` reads as a first start.

    Ensures:
        - an empty folder, and a folder holding only a `kernel.stopping`, read as no previous run
    """
    assert read_previous_start( tmp_path ) is None
    write_log( tmp_path, "2026.12.07-100000", [ ( "kernel.stopping", { "reason": "stop" } ) ] )
    assert read_previous_start( tmp_path ) is None


def test_a_stop_of_an_older_run_is_not_the_previous_runs_stop( tmp_path ):
    """
    Verify that an older run's clean stop is not read for the run that crashed after it.

    Ensures:
        - the previous run's `stopping_reason` is None and its `boot_id` is the newer `kernel.started`'s
    """
    write_log( tmp_path, "2026.12.07-100000", [ ( "kernel.started", { "boot_id": "a" } ), ( "kernel.stopping", { "reason": "stop" } ),
                                                ( "kernel.started", { "boot_id": "b" } ), ( "job.started", { "name": "x" } ) ] )
    assert read_previous_start( tmp_path ) == { "stopping_reason": None, "boot_id": "b" }


def test_the_newest_stopping_after_the_started_record_counts_across_segments( tmp_path ):
    """
    Verify that the previous run's newest stopping record counts, in a newer segment too.

    Ensures:
        - a `kernel.stopping` in a newer segment than the previous run's `kernel.started` is that run's stop
        - a `kernel.started` with no `boot_id` reads as `boot_id: None`
        - a line that is not JSON is skipped
    """
    write_log( tmp_path, "2026.12.06-090000", [ ( "kernel.started", { "boot_id": "a" } ), ( "kernel.stopping", { "reason": "restart" } ) ] )
    write_log( tmp_path, "2026.12.07-090000", [ ( "kernel.started", {} ), ( "kernel.stopping", { "reason": "restart" } ) ] )
    write_log( tmp_path, "2026.12.07-120000", [ ( "kernel.stopping", { "reason": "restart" } ), ( "kernel.stopping", { "reason": "stop" } ) ] )
    with ( tmp_path / "2026.12.07-120000.jsonl" ).open( "a" ) as handle: handle.write( '{"kind":"kernel.stopping" not json\n' )
    assert read_previous_start( tmp_path ) == { "stopping_reason": "stop", "boot_id": None }


def test_a_reason_other_than_stop_or_restart_is_no_clean_stop( tmp_path ):
    """
    Verify that a stopping reason other than `stop` or `restart` reads as no clean stop.

    Row 278, sentence 2.

    Ensures:
        - `kernel.stopping { reason: crashed }` after the previous run's start reads as `stopping_reason: None`
        - the start then says `crash`, or `watchdog` when the unit says so
    """
    write_log( tmp_path, "2026.12.07-100000", [ ( "kernel.started", { "boot_id": "a" } ), ( "kernel.stopping", { "reason": "crashed" } ) ] )
    previous = read_previous_start( tmp_path )
    assert previous == { "stopping_reason": None, "boot_id": "a" }
    assert decide_start_reason( previous, "a", "exit-code" ) == "crash"
    assert decide_start_reason( previous, "a", "watchdog" ) == "watchdog"


# The unit's word and the boot identifier

def test_the_stop_result_is_read_once_and_removed( tmp_path ):
    """
    Verify that the unit's word is read once and its file removed.

    Ensures:
        - the word is the file's first line, stripped, and the file is gone after the read
        - a second read finds nothing
    """
    ( tmp_path / STOP_RESULT_NAME ).write_text( "watchdog\n" )
    assert read_stop_result( tmp_path ) == "watchdog"
    assert not ( tmp_path / STOP_RESULT_NAME ).exists()
    assert read_stop_result( tmp_path ) is None


def test_an_empty_or_unreadable_stop_result_is_none_and_is_removed( tmp_path ):
    """
    Verify that an empty or unreadable `stop-result` reads as None and is removed.

    Ensures:
        - an empty file and a file that is not UTF-8 both read as None, and both are removed
    """
    for content in ( b"", b"\xff\xfe\n" ):
        ( tmp_path / STOP_RESULT_NAME ).write_bytes( content )
        assert read_stop_result( tmp_path ) is None
        assert not ( tmp_path / STOP_RESULT_NAME ).exists()


def test_the_boot_identifier_is_read_stripped_and_a_missing_file_is_none( tmp_path ):
    """Verify that the boot identifier is read stripped, and a missing file gives None."""
    assert read_boot_id( write_boot_id( tmp_path, "0b5e-77" ) ) == "0b5e-77"
    assert read_boot_id( str( tmp_path / "absent" ) ) is None


# What prepare_service hands to kernel.started

def prepare( tmp_path, boot_id="a", stop_result=None, log_records=None ):
    """
    Run `prepare_service` on a home with a given log, unit word and boot identifier.

    Requires:
        - log_records is None or the ( kind, data ) pairs of the previous runs' kernel log

    Ensures:
        - returns ( the later fields, the kernel's folder )
    """
    home      = tmp_path / "home"
    directory = pathlib.Path( get_kernel_directory( str( home ) ) )
    directory.mkdir( parents=True )
    if log_records is not None: write_log( directory / "log", "2026.12.07-100000", log_records )
    if stop_result is not None: ( directory / STOP_RESULT_NAME ).write_text( stop_result + "\n" )
    store, _ = build_store()
    context  = prepare_service( build_state(), str( home ), store=store, boot_id_path=write_boot_id( tmp_path, boot_id ) )
    return context.later_fields, directory


def test_a_first_start_carries_the_boot_identifier_and_no_reason( tmp_path ):
    """Verify that a first start carries its boot identifier and no reason."""
    later, _ = prepare( tmp_path, boot_id="a" )
    assert ( later[ "boot_id" ], later[ "start_reason" ] ) == ( "a", None )


@pytest.mark.parametrize( "records, boot_id, word, reason", [
    ( [ ( "kernel.started", { "boot_id": "a" } ), ( "kernel.stopping", { "reason": "stop" } ) ],    "a", "success",   "stop" ),
    ( [ ( "kernel.started", { "boot_id": "a" } ), ( "kernel.stopping", { "reason": "restart" } ) ], "a", "success",   "restart" ),
    ( [ ( "kernel.started", { "boot_id": "a" } ) ],                                                 "a", "watchdog",  "watchdog" ),
    ( [ ( "kernel.started", { "boot_id": "a" } ) ],                                                 "a", "signal",    "crash" ),
    ( [ ( "kernel.started", { "boot_id": "a" } ) ],                                                 "a", None,        "crash" ),
    ( [ ( "kernel.started", { "boot_id": "a" } ), ( "kernel.stopping", { "reason": "stop" } ) ],    "b", "success",   "boot" ),
] )
def test_the_start_names_its_reason_from_the_log_the_unit_and_the_boot( tmp_path, records, boot_id, word, reason ):
    """
    Verify that the start names each of the five reasons from its fact.

    Ensures:
        - `start_reason` is the reason the case's facts give, `crash` when the unit left no word
        - the unit's `stop-result` is removed by the start
    """
    later, directory = prepare( tmp_path, boot_id=boot_id, stop_result=word, log_records=records )
    assert later[ "start_reason" ] == reason
    assert not ( directory / STOP_RESULT_NAME ).exists()


def test_a_refused_start_leaves_the_stop_result_in_place( tmp_path ):
    """
    Verify that a refused start leaves the unit's word for the next start.

    Ensures:
        - a registry newer than the kernel refuses the start, and `stop-result` is still there
    """
    directory = pathlib.Path( get_kernel_directory( str( tmp_path ) ) )
    directory.mkdir( parents=True )
    ( directory / "registry.json" ).write_text( json.dumps( { "schema_version": 99, "rows": [] } ) )
    ( directory / STOP_RESULT_NAME ).write_text( "watchdog\n" )
    store, _ = build_store()
    with pytest.raises( ServiceRefused ): prepare_service( build_state(), str( tmp_path ), store=store, boot_id_path=write_boot_id( tmp_path, "a" ) )
    assert ( directory / STOP_RESULT_NAME ).read_text() == "watchdog\n"


# The unit template

def test_the_unit_writes_service_result_to_the_file_the_start_reads():
    """
    Verify that the unit's `ExecStopPost=` line writes its word where the start reads it.

    Ensures:
        - the template holds one `ExecStopPost=` line, its failure ignored, that writes `SERVICE_RESULT`
        - with systemd's `$$` read as `$`, it writes `<$HOME>/.lupin/kernel/stop-result`, the start's own path
        - the line holds no systemd specifier
    """
    lines = [ line for line in TEMPLATE.read_text().splitlines() if line.startswith( "ExecStopPost=" ) ]
    assert len( lines ) == 1
    command = lines[ 0 ].replace( "$$", "$" )
    assert command.startswith( "ExecStopPost=-/bin/sh -c '" )
    assert "${SERVICE_RESULT}" in command
    written = re.search( r'> "([^"]+)"', command ).group( 1 )
    assert written == get_kernel_directory( "${HOME}" ) + "/" + STOP_RESULT_NAME
    assert "%" not in lines[ 0 ]
