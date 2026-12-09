"""
Tests voice-out document writing and abstract spilling against fakes.

On a result, the session writes a `<<<document` block or spilled abstract under `io/tmp` or `io/write-ups` of the Lupin root. Output passes through `redact()` and `pyramid.finalize_pyramid` with the ruled name, and appends a link line to the posted abstract. The kernel never deletes a written document, and start-check settings reach every persona through `SessionSettings.voice_out`.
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
    """
    Build a session harness with voice_out configured to write under a dedicated root.

    Ensures:
        - returns a tuple of the session harness, its poster, and the root directory.
        - configures harness.session.settings.voice_out with the root path, enabled flag, and spill limit.

    Raises:
        - nothing
    """
    root    = build_root( tmp_path )
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    harness.session.settings = dataclasses.replace( harness.session.settings, voice_out=VoiceOutSettings( str( root ), enabled, spill ) )
    return harness, poster, root


def list_documents( root ):
    """Ensures: every file under the two documents folders, as paths relative to root, sorted."""
    return sorted( str( path.relative_to( root ) ) for folder in ( "io/tmp", "io/write-ups" ) for path in ( root / folder ).iterdir() )


def list_documents_present( root ):
    """
    List sorted relative paths of entries in existing document folders.

    Requires:
        - root is a pathlib.Path pointing to the base directory.

    Ensures:
        - Returns sorted string paths relative to root for entries in io/tmp and io/write-ups.
        - Skips either folder if it does not exist as a directory.

    Raises:
        - nothing
    """
    return sorted( str( path.relative_to( root ) ) for folder in ( "io/tmp", "io/write-ups" ) if ( root / folder ).is_dir()
                   for path in ( root / folder ).iterdir() )


def expect_name( first_line ):
    """
    Return the expected name for today's persona document from its first spoken line.

    Ensures:
        - Returns the ruled name of today's persona document for the given first spoken line.

    Raises:
        - nothing
    """
    return pyramid.build_document_name( TODAY, PERSONA, pyramid.build_document_slug( first_line ) )


# ---- a document block ------------------------------------------------------------------------------------------------------

def test_a_transient_document_is_written_under_io_tmp_with_the_ruled_name_and_the_link_line_is_posted( tmp_path ):
    """
    Verify transient documents write under io/tmp and post with a link line.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The transient document is written under io/tmp with the expected name and body.
        - The posted message appends the transient link line to the abstract.
        - The voice.result and voice.posted logs record transient mode without abstract spill.

    Raises:
        - AssertionError when any document, post, or log assertion fails.
    """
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
    """
    Verify persistent documents are saved under io/write-ups and linked in voice output.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The document is written under `io/write-ups/` with the expected name.
        - The posted message ends with a link to the saved document path.
        - The `voice.result` log entry records `document_mode` as `persistent`.

    Raises:
        - AssertionError when any document path, link, or log assertion fails.
    """
    harness, poster, root = build_documents_harness( tmp_path )
    end_turn( harness, "The plan is written.\n<<<abstract\nFour steps.\n<<<document persistent\nThe plan." )
    name = expect_name( "The plan is written." )
    assert list_documents( root ) == [ f"io/write-ups/{name}" ]
    assert poster.calls[ 0 ][ 1 ].endswith( f"[Open: {name}](/app/docs?path=lupin/io/write-ups/{name})" )
    assert harness.log.of( "voice.result" )[ 0 ][ "document_mode" ] == "persistent"


def test_a_secret_in_a_document_block_never_reaches_the_file( tmp_path ):
    """
    Verify that a secret in a document block is redacted before writing to disk.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - The written document replaces the secret with an Anthropic redaction marker.
        - The first posted payload does not contain the secret.

    Raises:
        - nothing
    """
    harness, poster, root = build_documents_harness( tmp_path )
    end_turn( harness, f"The key is rotated.\n<<<abstract\nDone.\n<<<document transient\nThe old key was {SECRET} and is gone." )
    written, = list_documents( root )
    text     = ( root / written ).read_text()
    assert SECRET not in text and "<redacted:anthropic:" in text
    assert SECRET not in poster.calls[ 0 ][ 1 ]


def test_documents_off_keeps_the_block_on_the_card_and_writes_no_file( tmp_path ):
    """
    Verify disabled documents keep the block on the card without writing files.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - No document files are written under the document root.
        - The posted card joins the abstract and document body with the pyramid rule line.
        - The logged voice.result entry records document_mode as None.

    Raises:
        - AssertionError when any assertion fails.
    """
    harness, poster, root = build_documents_harness( tmp_path, enabled=False )
    end_turn( harness, "The report is ready.\n<<<abstract\nThree findings.\n<<<document transient\nThe body." )
    assert list_documents( root ) == []
    assert poster.calls[ 0 ][ 1 ] == f"Three findings.\n\n{pyramid.RULE_LINE}\n\nThe body."
    assert harness.log.of( "voice.result" )[ 0 ][ "document_mode" ] is None


def test_a_folder_gone_since_the_start_leaves_the_block_on_the_card_and_names_the_cause( tmp_path, capsys ):
    """
    Verify a missing transient folder keeps the document inline and logs the error.

    Ensures:
        - No document files are written when io/tmp is removed after startup.
        - The posted card includes the abstract and document body joined by the rule line.
        - The voice.result log records document_mode as None and abstract_spilled as False.
        - Standard error reports the write failure, FileNotFoundError, and io/tmp.

    Raises:
        - nothing
    """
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
    """
    Verify an oversized abstract spills to io/tmp and leaves its head and link on the card.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The full abstract is written to `io/tmp/<name>`.
        - The posted card contains the first paragraph and the transient link line.
        - The `voice.result` log entry records `abstract_spilled`, `transient` mode, and the abstract length.

    Raises:
        - AssertionError when any spill, card, or log assertion fails.
    """
    harness, poster, root = build_documents_harness( tmp_path, spill=40 )
    abstract = "The first paragraph is short.\n\nThe second paragraph pushes the abstract past forty characters."
    end_turn( harness, f"The work is done.\n<<<abstract\n{abstract}" )
    name = expect_name( "The work is done." )
    assert list_documents( root ) == [ f"io/tmp/{name}" ] and ( root / "io/tmp" / name ).read_text() == abstract
    assert poster.calls[ 0 ][ 1 ] == f"The first paragraph is short.\n\n{pyramid.build_link_line( 'transient', name )}"
    result, = harness.log.of( "voice.result" )
    assert result[ "abstract_spilled" ] is True and result[ "document_mode" ] == "transient" and result[ "abstract_chars" ] == len( abstract )


def test_an_abstract_at_the_threshold_does_not_spill( tmp_path ):
    """
    Verify an abstract at the spill threshold stays inline without creating a document.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - No document is written when the abstract length equals the 40-character spill threshold.
        - The poster receives the full abstract inline and `voice.result` logs `abstract_spilled` as False.

    Raises:
        - nothing
    """
    harness, poster, root = build_documents_harness( tmp_path, spill=40 )
    abstract = "x" * 40
    end_turn( harness, f"The work is done.\n<<<abstract\n{abstract}" )
    assert list_documents( root ) == [] and poster.calls[ 0 ][ 1 ] == abstract
    assert harness.log.of( "voice.result" )[ 0 ][ "abstract_spilled" ] is False


# ---- the kernel never deletes a document -----------------------------------------------------------------------------------

def test_a_document_written_in_a_real_turn_still_exists_after_the_session_ends( tmp_path ):
    """
    Verify that a transient document persists on disk after the session closes.

    Delivers a document block without a mode so it lands in io/tmp, then stops the session and checks the file remains intact.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The reply text matches the expected title.
        - The transient document under io/tmp exists with its body intact after the session stops.

    Raises:
        - AssertionError when the reply, document path, or file contents do not match.
    """
    root = build_root( tmp_path )

    async def go():
        """
        Run a session with a malformed document block missing its mode.

        Starts a harness session with voice-out enabled, delivers a document block without a mode, and waits for a reply.

        Ensures:
            - returns the list of written documents under `root` and recorded poster calls
            - stops the session and asserts it reaches `SessionState.closed`

        Raises:
            - AssertionError when the session does not reach `SessionState.closed` after stopping
        """
        harness = Harness( tmp_path )
        poster  = Poster()
        harness.session.collaborators.post_reply = poster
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
    """
    Verify startup passes resolved voice-out document settings to persona sessions.

    Checks that a local spill threshold overrides the remote default. Also checks that setting documents to upload disables document voice-out.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Session settings reflect the local spill threshold and root path when documents are enabled.
        - Session settings set `documents_enabled` to `False` when documents are set to `upload`.

    Raises:
        - AssertionError when resolved voice-out settings do not match expected values.
    """
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path / "on", lupin.url, edits={ "kernel voice out abstract spill characters": "123" } )
        state = run_start_checks( root[ "environment" ], root[ "home" ], **build_check_arguments() )
        voice = state.runtime.build_session_settings( "advise", "respin", None, "none" ).voice_out
        assert voice == VoiceOutSettings( str( root[ "root" ] ), True, 123 )              # not lupin's 2000: the copy's own value

        root  = build_start_root( tmp_path / "off", lupin.url, edits={ "kernel voice out documents": "upload" } )
        state = run_start_checks( root[ "environment" ], root[ "home" ], **build_check_arguments() )
        assert state.runtime.build_session_settings( "advise", "respin", None, "none" ).voice_out.documents_enabled is False
