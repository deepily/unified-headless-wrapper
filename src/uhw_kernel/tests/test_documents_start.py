"""
Tests for the documents start check.

The setting `kernel voice out documents` is read once at start. Folders `io/tmp` and `io/write-ups` under the Lupin root are checked only for `write` and `auto`. Mode `write` on unwritable folders refuses the start with exit code 78. Mode `auto` on unwritable folders, and `upload`, run `off` with one `voice.documents_off` record at console level `info`.
"""
import json
import os
import shutil
import types
from pathlib import Path

import pytest

from uhw_kernel.__main__ import ( DOCUMENTS_OFF_KIND, StartRefused, check_documents_folders, main, resolve_documents_at_start,
                                  run_start_checks )
from uhw_kernel.log import mapper
from uhw_kernel.outbound_rules import FOLDERS_UNWRITABLE, UPLOAD_UNAVAILABLE
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_check_arguments, build_start_root
from uhw_kernel.tests.test_start import build_account_arguments

SPLAINER_LINES = { "kernel voice out documents": "How a persona's document reaches Lupin." }


def build_values( word ):
    """Ensures: the two settings the check reads, as `read_kernel_settings` would hand them."""
    return { "kernel voice out documents": word, "kernel voice out abstract spill characters": 2000 }


def fail_if_called( root ):
    """
    Raise an AssertionError whenever called.

    Raises:
        - AssertionError when called, with the message "the folders were checked".
    """
    raise AssertionError( "the folders were checked" )


def read_log( home ):
    """
    Read all kernel log records under home in order, excluding segment records.

    Ensures:
        - returns parsed JSON objects from `.lupin/kernel/log/*.jsonl` in sorted file order
        - omits records whose kind is `log.segment`

    Raises:
        - nothing
    """
    folder = Path( home ) / ".lupin/kernel/log"
    lines  = [ json.loads( line ) for path in sorted( folder.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
    return [ line for line in lines if line[ "kind" ] != "log.segment" ]


def start_main( root, errors=None, **checks ):
    """
    Run main on a built root with fake serve and bind callbacks.

    Requires:
        - `root` is a mapping containing `"environment"` and `"home"`.
        - `errors`, if given, is a list that receives stderr writes.

    Ensures:
        - Returns `(code, served)` with `main`'s exit code and the served states.

    Raises:
        - nothing
    """
    served = []
    stderr = types.SimpleNamespace( write=( errors if errors is not None else [] ).append, flush=lambda: None )
    code   = main( root[ "environment" ], root[ "home" ], stderr, serve=lambda state, fields: served.append( state ), bind=lambda budget: True,
                   **build_account_arguments(), **{ **build_check_arguments(), **checks } )
    return code, served


# ---- the check, on a stand-in for the folders --------------------------------------------------------------------------

def test_off_checks_nothing_and_writes_no_record():
    """
    Verify that off mode skips document checks and writes no record.

    Ensures:
        - resolve_documents_at_start does not invoke the check callback in off mode.
        - The returned object has mode "off", no record, and are_written() is False.

    Raises:
        - AssertionError when the returned mode, record, or written state does not match.
    """
    documents = resolve_documents_at_start( build_values( "off" ), "/nowhere", SPLAINER_LINES, fail_if_called )
    assert ( documents.mode, documents.record, documents.are_written() ) == ( "off", None, False )


def test_upload_runs_off_with_one_record_and_checks_nothing():
    """
    Verify that upload mode falls back to off without invoking the check callback.

    Ensures:
        - The resolved mode is off.
        - The record reports upload configuration with the upload-unavailable reason.
        - The check callback is never invoked.

    Raises:
        - AssertionError when the resolved mode or record does not match expected values.
    """
    documents = resolve_documents_at_start( build_values( "upload" ), "/nowhere", SPLAINER_LINES, fail_if_called )
    assert documents.mode == "off" and documents.record == { "configured": "upload", "reason": UPLOAD_UNAVAILABLE }


@pytest.mark.parametrize( "word", [ "write", "auto" ] )
def test_write_and_auto_on_writable_folders_write_documents_with_no_record( word ):
    """
    Verify that write and auto modes resolve to write mode on writable folders.

    Requires:
        - word is "write" or "auto".

    Ensures:
        - Resolved documents have mode "write", no record, written status, and 2000 spill characters.
        - The writability probe runs once for "/root-of-lupin".

    Raises:
        - nothing
    """
    seen      = []
    documents = resolve_documents_at_start( build_values( word ), "/root-of-lupin", SPLAINER_LINES, lambda root: seen.append( root ) or True )
    assert ( documents.mode, documents.record, documents.are_written(), documents.spill_characters ) == ( "write", None, True, 2000 )
    assert seen == [ "/root-of-lupin" ]                                                            # checked once, under the root


def test_write_on_unwritable_folders_refuses_with_the_settings_splainer_line():
    """
    Verify write mode refuses unwritable folders with exit code 78 and the splainer line.

    Ensures:
        - `resolve_documents_at_start` raises `StartRefused` with exit code 78 when folders are unwritable.
        - The refusal message names `/root-of-lupin/io/tmp`, `/root-of-lupin/io/write-ups`, and the splainer line.

    Raises:
        - nothing
    """
    with pytest.raises( StartRefused ) as caught:
        resolve_documents_at_start( build_values( "write" ), "/root-of-lupin", SPLAINER_LINES, lambda root: False )
    text = str( caught.value )
    assert caught.value.exit_code == 78
    assert text.startswith( "kernel voice out documents: is write" ) and "/root-of-lupin/io/tmp" in text and "/root-of-lupin/io/write-ups" in text
    assert "'Splainer says: [kernel voice out documents] = How a persona's document reaches Lupin." in text


def test_auto_on_unwritable_folders_runs_off_with_one_record():
    """
    Verify that auto mode falls back to off when folders are unwritable.

    Ensures:
        - The resolved documents mode is off.
        - The single record reports configured mode auto and an unwritable-folders reason.

    Raises:
        - AssertionError when the resolved mode or record does not match the expected fallback.
    """
    documents = resolve_documents_at_start( build_values( "auto" ), "/root-of-lupin", SPLAINER_LINES, lambda root: False )
    assert documents.mode == "off" and documents.record == { "configured": "auto", "reason": FOLDERS_UNWRITABLE }


def test_the_record_is_info_on_the_console():
    """
    Verify that documents-off records map to info level on the console.

    Ensures:
        - Each documents-off reason maps to a block with the documents-off name and info level.

    Raises:
        - AssertionError when the mapped block name or level does not match.
    """
    for reason in ( UPLOAD_UNAVAILABLE, FOLDERS_UNWRITABLE ):
        block = mapper.map_record( { "timestamp": "2026-12-02T12:00:00.000000Z", "kind": DOCUMENTS_OFF_KIND,
                                     "data": { "configured": "auto", "reason": reason } }, {} )
        assert block[ "name" ] == DOCUMENTS_OFF_KIND and block[ "level" ] == mapper.INFO


# ---- the folders themselves --------------------------------------------------------------------------------------------

def test_the_folders_pass_only_when_both_exist_and_can_be_written( tmp_path ):
    """
    Verify check_documents_folders requires both folders to exist and be writable.

    Requires:
        - `tmp_path` is an empty temporary directory provided by pytest.

    Ensures:
        - `check_documents_folders` returns False when either `io/tmp` or `io/write-ups` is missing.
        - `check_documents_folders` returns False when `io/write-ups` is a file instead of a directory.
        - `check_documents_folders` returns True when both directories exist and pass access checks.
        - `check_documents_folders` checks `os.W_OK | os.X_OK` on `io/write-ups` and returns False on failure.

    Raises:
        - AssertionError when any folder or permission check returns an unexpected result.
    """
    assert check_documents_folders( str( tmp_path ) ) is False                                     # neither exists
    ( tmp_path / "io/tmp" ).mkdir( parents=True )
    assert check_documents_folders( str( tmp_path ) ) is False                                     # io/write-ups missing
    ( tmp_path / "io/write-ups" ).write_text( "a file, not a folder" )
    os.chmod( tmp_path / "io/write-ups", 0o755 )                                            # writable and searchable: only the folder test refuses it
    assert check_documents_folders( str( tmp_path ) ) is False
    ( tmp_path / "io/write-ups" ).unlink(); ( tmp_path / "io/write-ups" ).mkdir()
    assert check_documents_folders( str( tmp_path ) ) is True
    asked = []
    assert check_documents_folders( str( tmp_path ), lambda path, mode: asked.append( ( path, mode ) ) or not path.endswith( "write-ups" ) ) is False
    assert asked[ -1 ] == ( os.path.join( str( tmp_path ), "io/write-ups" ), os.W_OK | os.X_OK )


@pytest.mark.skipif( os.geteuid() == 0, reason="root writes into any folder" )
def test_a_folder_without_write_permission_does_not_pass( tmp_path ):
    """
    Verify check_documents_folders returns False when io/write-ups lacks write permission.

    Skipped when running as root because root can write to read-only directories. Restores write permission in a finally block for cleanup.

    Requires:
        - tmp_path is a writable pytest temporary directory.
        - Effective user ID is not 0.

    Ensures:
        - check_documents_folders returns False for a read-only io/write-ups folder.
        - io/write-ups permissions are restored to 0o700 after the check.

    Raises:
        - nothing
    """
    ( tmp_path / "io/tmp" ).mkdir( parents=True ); ( tmp_path / "io/write-ups" ).mkdir()
    os.chmod( tmp_path / "io/write-ups", 0o500 )
    try:
        assert check_documents_folders( str( tmp_path ) ) is False
    finally:
        os.chmod( tmp_path / "io/write-ups", 0o700 )


# ---- the whole start, on the fakes (a copy of lupin's settings files, the real setting edited on the copy) ---------------

def test_the_real_settings_start_writes_documents_when_both_folders_are_there( tmp_path ):
    """
    Verify startup enables document writing when both folders exist.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Startup checks resolve `kernel voice out documents` to `auto`.
        - `state.documents.mode` is `write` and `state.documents.record` is `None`.
        - `state.documents.spill_characters` matches `kernel voice out abstract spill characters`.

    Raises:
        - `AssertionError` when any startup state assertion fails.
    """
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path, lupin.url )
        state = run_start_checks( root[ "environment" ], root[ "home" ], **build_check_arguments() )
        assert state.values[ "kernel voice out documents" ] == "auto"                              # lupin's own value, read 2026-12-02
        assert state.documents.mode == "write" and state.documents.record is None
        assert state.documents.spill_characters == state.values[ "kernel voice out abstract spill characters" ]


def test_write_on_a_missing_folder_exits_78_before_lupin_is_asked_and_writes_nothing( tmp_path ):
    """
    Verify start_main exits 78 when the write-ups folder is missing in write mode.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - start_main returns exit code 78 and an empty served list.
        - Error output reports the invalid setting and the explainer message.
        - FakeLupin receives no requests and no .lupin/kernel directory is created.

    Raises:
        - AssertionError when any exit code, output, request, or filesystem check fails.
    """
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "write" } )
        shutil.rmtree( root[ "root" ] / "io/write-ups" )
        errors = []
        code, served = start_main( root, errors )
        assert code == 78 and served == []
        assert "kernel voice out documents: is write" in "".join( errors ) and "'Splainer says: [kernel voice out documents]" in "".join( errors )
        assert lupin.requests == [] and not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()


def test_write_on_writable_folders_starts_with_no_record( tmp_path ):
    """
    Verify that write mode on writable folders starts cleanly with no documents-off record.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - start_main exits with code 0 and serves documents in write mode.
        - No documents-off entry is written to the home log.

    Raises:
        - AssertionError when startup fails, document mode is not write, or a documents-off record is logged.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "write" } )
        code, served = start_main( root )
        assert code == 0 and served[ 0 ].documents.mode == "write"
        assert [ line for line in read_log( root[ "home" ] ) if line[ "kind" ] == DOCUMENTS_OFF_KIND ] == []


def test_auto_on_a_missing_folder_starts_off_with_one_record_before_the_start_record( tmp_path ):
    """
    Verify auto mode falls back to off when io/tmp is missing.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Startup succeeds with documents mode set to off.
        - The log contains one documents-off record with the unwritable folders reason and no persona.
        - The documents-off record appears before the kernel started record.

    Raises:
        - AssertionError when any check fails.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "auto" } )
        shutil.rmtree( root[ "root" ] / "io/tmp" )
        code, served = start_main( root )
        assert code == 0 and served[ 0 ].documents.mode == "off"
        lines = read_log( root[ "home" ] )
        off   = [ line for line in lines if line[ "kind" ] == DOCUMENTS_OFF_KIND ]
        assert len( off ) == 1 and off[ 0 ][ "data" ] == { "configured": "auto", "reason": FOLDERS_UNWRITABLE } and off[ 0 ][ "persona_id" ] is None
        kinds = [ line[ "kind" ] for line in lines ]
        assert kinds.index( DOCUMENTS_OFF_KIND ) < kinds.index( "kernel.started" )


def test_upload_starts_off_with_one_record_and_never_looks_at_the_folders( tmp_path ):
    """
    Verify upload mode starts off, logs one off record, and skips folder checks.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Startup exits with code 0 and sets documents mode to off.
        - The folder check callback is never invoked.
        - The log contains one documents-off record for configured upload and unavailable reason.

    Raises:
        - AssertionError when any startup, mode, folder check, or log assertion fails.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "upload" } )
        code, served = start_main( root, check_folders=fail_if_called )
        assert code == 0 and served[ 0 ].documents.mode == "off"
        off = [ line[ "data" ] for line in read_log( root[ "home" ] ) if line[ "kind" ] == DOCUMENTS_OFF_KIND ]
        assert off == [ { "configured": "upload", "reason": UPLOAD_UNAVAILABLE } ]


def test_off_starts_with_no_record_and_never_looks_at_the_folders( tmp_path ):
    """
    Verify off mode starts without checking folders or logging an off record.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Startup succeeds with `documents.mode` set to `"off"` even when `io` is removed.
        - `check_folders` is never called during startup.
        - No `DOCUMENTS_OFF_KIND` entry appears in the home log.

    Raises:
        - AssertionError when startup fails, mode differs, folders are checked, or a record is logged.
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "off" } )
        shutil.rmtree( root[ "root" ] / "io" )
        code, served = start_main( root, check_folders=fail_if_called )
        assert code == 0 and served[ 0 ].documents.mode == "off"
        assert [ line for line in read_log( root[ "home" ] ) if line[ "kind" ] == DOCUMENTS_OFF_KIND ] == []


def test_a_start_without_an_app_timezone_exits_78_names_the_setting_and_touches_nothing( tmp_path ):
    """
    Verify start_main exits 78 and writes nothing when app timezone is missing or invalid.

    Requires:
        - `tmp_path` is a writable pytest temporary directory.

    Ensures:
        - Exit code is 78 and no services are served for `None` or `"Washington"`.
        - Error output names `app timezone` and contains no traceback.
        - The `.lupin/kernel` directory is not created under the test home directory.

    Raises:
        - AssertionError when any assertion fails.
    """
    from uhw_kernel.kernel_service import prepare_service
    for edit in ( None, "Washington" ):
        with FakeLupin() as lupin:
            root   = build_start_root( tmp_path / str( edit ), lupin.url, edits={ "app timezone": edit } )
            errors = []
            code, served = start_main( root, errors, prepare=prepare_service )
            assert code == 78 and served == []
            assert "app timezone" in "".join( errors ) and "Traceback" not in "".join( errors )
            assert not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()
