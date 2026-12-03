"""
D2 on the fakes (Voice-2 and Voice-3, the clauses on the fakes; the plan of stage 2, phase 4, Section D): at a result the session
writes a document, a `<<<document` block or an abstract over the spill setting, after `redact()`, through `pyramid.finalize_pyramid`,
under `io/tmp` or `io/write-ups` of the Lupin root, with the ruled name; the link line is appended to the posted abstract; the kernel
never deletes a document. The documents settings reach every persona from the start check, through `SessionSettings.voice_out`.
"""
import asyncio
import dataclasses
import datetime
import shutil

from uhw_kernel import pyramid
from uhw_kernel.events import SessionState
from uhw_kernel.session import VoiceOutSettings
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_check_arguments, build_start_root
from uhw_kernel.tests.test_notifications import Poster, build_harness, end_turn
from uhw_kernel.tests.test_session import Harness, wait_until
from uhw_kernel.__main__ import run_start_checks

PERSONA = "a1b2c3d4"
TODAY   = datetime.date( 2026, 12, 1 )                       # the harness's fixed clock
SECRET  = "sk-ant-" + "Q" * 40


def build_root( tmp_path ):
    """Ensures: a Lupin root under tmp_path holding both documents folders; returns its path."""
    root = tmp_path / "lupin"
    ( root / "io/tmp" ).mkdir( parents=True ); ( root / "io/write-ups" ).mkdir()
    return root


def build_documents_harness( tmp_path, enabled=True, spill=2000 ):
    """Ensures: ( a session harness whose voice_out writes under a root of its own, its poster, the root )."""
    root    = build_root( tmp_path )
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    harness.session.settings = dataclasses.replace( harness.session.settings, voice_out=VoiceOutSettings( str( root ), enabled, spill ) )
    return harness, poster, root


def list_documents( root ):
    """Ensures: every file under the two documents folders, as paths relative to root, sorted."""
    return sorted( str( path.relative_to( root ) ) for folder in ( "io/tmp", "io/write-ups" ) for path in ( root / folder ).iterdir() )


def list_documents_present( root ):
    """Ensures: every file under whichever of the two documents folders exist, as paths relative to root, sorted."""
    return sorted( str( path.relative_to( root ) ) for folder in ( "io/tmp", "io/write-ups" ) if ( root / folder ).is_dir()
                   for path in ( root / folder ).iterdir() )


def expect_name( first_line ):
    """Ensures: the ruled name of today's document of the persona whose first spoken line is first_line."""
    return pyramid.build_document_name( TODAY, PERSONA, pyramid.build_document_slug( first_line ) )


# ---- a document block ------------------------------------------------------------------------------------------------------

def test_a_transient_document_is_written_under_io_tmp_with_the_ruled_name_and_the_link_line_is_posted( tmp_path ):
    harness, poster, root = build_documents_harness( tmp_path )
    end_turn( harness, "The report is ready.\n<<<abstract\nThree findings.\n<<<document transient\n# Report\nThe body." )
    name = expect_name( "The report is ready." )
    assert list_documents( root ) == [ f"io/tmp/{name}" ]
    assert ( root / "io/tmp" / name ).read_text() == "# Report\nThe body."
    assert poster.calls == [ ( "The report is ready.", f"Three findings.\n\n{pyramid.build_link_line( 'transient', name )}" ) ]
    result, = harness.log.of( "voice.result" )
    assert result[ "document_mode" ] == "transient" and result[ "abstract_spilled" ] is False
    assert harness.log.of( "voice.posted" )[ 0 ][ "document_mode" ] == "transient"


def test_a_persistent_document_is_written_under_io_write_ups( tmp_path ):
    harness, poster, root = build_documents_harness( tmp_path )
    end_turn( harness, "The plan is written.\n<<<abstract\nFour steps.\n<<<document persistent\nThe plan." )
    name = expect_name( "The plan is written." )
    assert list_documents( root ) == [ f"io/write-ups/{name}" ]
    assert poster.calls[ 0 ][ 1 ].endswith( f"[Open: {name}](/app/docs?path=lupin/io/write-ups/{name})" )
    assert harness.log.of( "voice.result" )[ 0 ][ "document_mode" ] == "persistent"


def test_a_secret_in_a_document_block_never_reaches_the_file( tmp_path ):
    harness, poster, root = build_documents_harness( tmp_path )
    end_turn( harness, f"The key is rotated.\n<<<abstract\nDone.\n<<<document transient\nThe old key was {SECRET} and is gone." )
    written, = list_documents( root )
    text     = ( root / written ).read_text()
    assert SECRET not in text and "<redacted:anthropic:" in text
    assert SECRET not in poster.calls[ 0 ][ 1 ]


def test_documents_off_keeps_the_block_on_the_card_and_writes_no_file( tmp_path ):
    harness, poster, root = build_documents_harness( tmp_path, enabled=False )
    end_turn( harness, "The report is ready.\n<<<abstract\nThree findings.\n<<<document transient\nThe body." )
    assert list_documents( root ) == []
    assert poster.calls[ 0 ][ 1 ] == f"Three findings.\n\n{pyramid.RULE_LINE}\n\nThe body."
    assert harness.log.of( "voice.result" )[ 0 ][ "document_mode" ] is None


def test_a_folder_gone_since_the_start_leaves_the_block_on_the_card_and_names_the_cause( tmp_path, capsys ):
    harness, poster, root = build_documents_harness( tmp_path )
    shutil.rmtree( root / "io/tmp" )                                                    # removed after the start check passed
    end_turn( harness, "The report is ready.\n<<<abstract\nThree findings.\n<<<document transient\nThe body." )
    assert list_documents_present( root ) == []
    assert poster.calls == [ ( "The report is ready.", f"Three findings.\n\n{pyramid.RULE_LINE}\n\nThe body." ) ]
    result, = harness.log.of( "voice.result" )
    assert result[ "document_mode" ] is None and result[ "abstract_spilled" ] is False
    error = capsys.readouterr().err
    assert "the reply's document was not written" in error and "FileNotFoundError" in error and "io/tmp" in error


# ---- the abstract's spill (Voice-3) ----------------------------------------------------------------------------------------

def test_an_abstract_over_the_threshold_spills_and_the_card_keeps_the_head_and_the_link( tmp_path ):
    harness, poster, root = build_documents_harness( tmp_path, spill=40 )
    abstract = "The first paragraph is short.\n\nThe second paragraph pushes the abstract past forty characters."
    end_turn( harness, f"The work is done.\n<<<abstract\n{abstract}" )
    name = expect_name( "The work is done." )
    assert list_documents( root ) == [ f"io/tmp/{name}" ] and ( root / "io/tmp" / name ).read_text() == abstract
    assert poster.calls[ 0 ][ 1 ] == f"The first paragraph is short.\n\n{pyramid.build_link_line( 'transient', name )}"
    result, = harness.log.of( "voice.result" )
    assert result[ "abstract_spilled" ] is True and result[ "document_mode" ] == "transient" and result[ "abstract_chars" ] == len( abstract )


def test_an_abstract_at_the_threshold_does_not_spill( tmp_path ):
    harness, poster, root = build_documents_harness( tmp_path, spill=40 )
    abstract = "x" * 40
    end_turn( harness, f"The work is done.\n<<<abstract\n{abstract}" )
    assert list_documents( root ) == [] and poster.calls[ 0 ][ 1 ] == abstract
    assert harness.log.of( "voice.result" )[ 0 ][ "abstract_spilled" ] is False


# ---- the kernel never deletes a document -----------------------------------------------------------------------------------

def test_a_document_written_in_a_real_turn_still_exists_after_the_session_ends( tmp_path ):
    root = build_root( tmp_path )

    async def go():
        harness = Harness( tmp_path )
        poster  = Poster()
        harness.session.collab.post_reply = poster
        harness.session.settings = dataclasses.replace( harness.session.settings, voice_out=VoiceOutSettings( str( root ), True, 2000 ) )
        await harness.session.start()
        await harness.session.deliver( harness.message( "malformed:document_mode_missing" ) )   # a `<<<document` block with no mode: transient
        await wait_until( lambda: harness.session.state == SessionState.idle and poster.calls )
        written = list_documents( root )
        await harness.session.stop()
        assert harness.session.state == SessionState.closed
        return written, poster.calls

    written, calls = asyncio.run( go() )
    name = expect_name( "The build is green." )
    assert written == [ f"io/tmp/{name}" ] and calls[ 0 ][ 0 ] == "The build is green."
    assert list_documents( root ) == written and ( root / written[ 0 ] ).read_text() == "The document's body."


# ---- the start's settings reach every persona ------------------------------------------------------------------------------

def test_the_start_hands_each_persona_the_documents_settings_it_resolved( tmp_path ):
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path / "on", lupin.url, edits={ "kernel voice out abstract spill characters": "123" } )
        state = run_start_checks( root[ "environment" ], root[ "home" ], **build_check_arguments() )
        voice = state.runtime.build_session_settings( "advise", "respin", None, "none" ).voice_out
        assert voice == VoiceOutSettings( str( root[ "root" ] ), True, 123 )              # not lupin's 2000: the copy's own value

        root  = build_start_root( tmp_path / "off", lupin.url, edits={ "kernel voice out documents": "upload" } )
        state = run_start_checks( root[ "environment" ], root[ "home" ], **build_check_arguments() )
        assert state.runtime.build_session_settings( "advise", "respin", None, "none" ).voice_out.documents_enabled is False
