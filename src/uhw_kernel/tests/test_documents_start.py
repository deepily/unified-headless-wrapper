"""
The documents start check (Phase 1 spec, amendment of 2026-12-02, row 216, rulings 13 and 14; Voice-2's added clauses):
`kernel voice out documents` is read once at the start, and the folders `io/tmp` and `io/write-ups` under the Lupin root are
checked only for `write` and `auto`. `write` on folders that cannot be written to refuses the start with exit code 78; `auto` on
such folders, and `upload`, run `off` with one `voice.documents_off` record, whose console level is `info`.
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
    raise AssertionError( "the folders were checked" )


def read_log( home ):
    """Ensures: every record of the kernel's log under the home, in order, the segment records left out."""
    folder = Path( home ) / ".lupin/kernel/log"
    lines  = [ json.loads( line ) for path in sorted( folder.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
    return [ line for line in lines if line[ "kind" ] != "log.segment" ]


def start_main( root, errors=None, **checks ):
    """Ensures: returns ( main's exit code, the states served ) for a start on the built root, on the fakes."""
    served = []
    stderr = types.SimpleNamespace( write=( errors if errors is not None else [] ).append, flush=lambda: None )
    code   = main( root[ "environment" ], root[ "home" ], stderr, serve=lambda state, fields: served.append( state ), bind=lambda budget: True,
                   **build_account_arguments(), **{ **build_check_arguments(), **checks } )
    return code, served


# ---- the check, on a stand-in for the folders --------------------------------------------------------------------------

def test_off_checks_nothing_and_writes_no_record():
    documents = resolve_documents_at_start( build_values( "off" ), "/nowhere", SPLAINER_LINES, fail_if_called )
    assert ( documents.mode, documents.record, documents.are_written() ) == ( "off", None, False )


def test_upload_runs_off_with_one_record_and_checks_nothing():
    documents = resolve_documents_at_start( build_values( "upload" ), "/nowhere", SPLAINER_LINES, fail_if_called )
    assert documents.mode == "off" and documents.record == { "configured": "upload", "reason": UPLOAD_UNAVAILABLE }


@pytest.mark.parametrize( "word", [ "write", "auto" ] )
def test_write_and_auto_on_writable_folders_write_documents_with_no_record( word ):
    seen      = []
    documents = resolve_documents_at_start( build_values( word ), "/root-of-lupin", SPLAINER_LINES, lambda root: seen.append( root ) or True )
    assert ( documents.mode, documents.record, documents.are_written(), documents.spill_characters ) == ( "write", None, True, 2000 )
    assert seen == [ "/root-of-lupin" ]                                                            # checked once, under the root


def test_write_on_unwritable_folders_refuses_with_the_settings_splainer_line():
    with pytest.raises( StartRefused ) as caught:
        resolve_documents_at_start( build_values( "write" ), "/root-of-lupin", SPLAINER_LINES, lambda root: False )
    text = str( caught.value )
    assert caught.value.exit_code == 78
    assert text.startswith( "kernel voice out documents: is write" ) and "/root-of-lupin/io/tmp" in text and "/root-of-lupin/io/write-ups" in text
    assert "'Splainer says: [kernel voice out documents] = How a persona's document reaches Lupin." in text


def test_auto_on_unwritable_folders_runs_off_with_one_record():
    documents = resolve_documents_at_start( build_values( "auto" ), "/root-of-lupin", SPLAINER_LINES, lambda root: False )
    assert documents.mode == "off" and documents.record == { "configured": "auto", "reason": FOLDERS_UNWRITABLE }


def test_the_record_is_info_on_the_console():
    for reason in ( UPLOAD_UNAVAILABLE, FOLDERS_UNWRITABLE ):
        block = mapper.map_record( { "timestamp": "2026-12-02T12:00:00.000000Z", "kind": DOCUMENTS_OFF_KIND,
                                     "data": { "configured": "auto", "reason": reason } }, {} )
        assert block[ "name" ] == DOCUMENTS_OFF_KIND and block[ "level" ] == mapper.INFO


# ---- the folders themselves --------------------------------------------------------------------------------------------

def test_the_folders_pass_only_when_both_exist_and_can_be_written( tmp_path ):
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
    ( tmp_path / "io/tmp" ).mkdir( parents=True ); ( tmp_path / "io/write-ups" ).mkdir()
    os.chmod( tmp_path / "io/write-ups", 0o500 )
    try:
        assert check_documents_folders( str( tmp_path ) ) is False
    finally:
        os.chmod( tmp_path / "io/write-ups", 0o700 )


# ---- the whole start, on the fakes (a copy of lupin's settings files, the real setting edited on the copy) ---------------

def test_the_real_settings_start_writes_documents_when_both_folders_are_there( tmp_path ):
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path, lupin.url )
        state = run_start_checks( root[ "environment" ], root[ "home" ], **build_check_arguments() )
        assert state.values[ "kernel voice out documents" ] == "auto"                              # lupin's own value, read 2026-12-02
        assert state.documents.mode == "write" and state.documents.record is None
        assert state.documents.spill_characters == state.values[ "kernel voice out abstract spill characters" ]


def test_write_on_a_missing_folder_exits_78_before_lupin_is_asked_and_writes_nothing( tmp_path ):
    with FakeLupin() as lupin:
        root   = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "write" } )
        shutil.rmtree( root[ "root" ] / "io/write-ups" )
        errors = []
        code, served = start_main( root, errors )
        assert code == 78 and served == []
        assert "kernel voice out documents: is write" in "".join( errors ) and "'Splainer says: [kernel voice out documents]" in "".join( errors )
        assert lupin.requests == [] and not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()


def test_write_on_writable_folders_starts_with_no_record( tmp_path ):
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "write" } )
        code, served = start_main( root )
        assert code == 0 and served[ 0 ].documents.mode == "write"
        assert [ line for line in read_log( root[ "home" ] ) if line[ "kind" ] == DOCUMENTS_OFF_KIND ] == []


def test_auto_on_a_missing_folder_starts_off_with_one_record_before_the_start_record( tmp_path ):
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
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "upload" } )
        code, served = start_main( root, check_folders=fail_if_called )
        assert code == 0 and served[ 0 ].documents.mode == "off"
        off = [ line[ "data" ] for line in read_log( root[ "home" ] ) if line[ "kind" ] == DOCUMENTS_OFF_KIND ]
        assert off == [ { "configured": "upload", "reason": UPLOAD_UNAVAILABLE } ]


def test_off_starts_with_no_record_and_never_looks_at_the_folders( tmp_path ):
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ "kernel voice out documents": "off" } )
        shutil.rmtree( root[ "root" ] / "io" )
        code, served = start_main( root, check_folders=fail_if_called )
        assert code == 0 and served[ 0 ].documents.mode == "off"
        assert [ line for line in read_log( root[ "home" ] ) if line[ "kind" ] == DOCUMENTS_OFF_KIND ] == []


def test_a_start_without_an_app_timezone_exits_78_names_the_setting_and_touches_nothing( tmp_path ):
    from uhw_kernel.kernel_service import prepare_service
    for edit in ( None, "Washington" ):
        with FakeLupin() as lupin:
            root   = build_start_root( tmp_path / str( edit ), lupin.url, edits={ "app timezone": edit } )
            errors = []
            code, served = start_main( root, errors, prepare=prepare_service )
            assert code == 78 and served == []
            assert "app timezone" in "".join( errors ) and "Traceback" not in "".join( errors )
            assert not ( Path( root[ "home" ] ) / ".lupin/kernel" ).exists()
