"""
Tests a scripted session turn written to a real session log and read by watch.

Each test runs one turn on the scripted engine through SessionLog, then inspects the output of watch. The watch output must print the user envelope and assistant text in order from records the mapper knows. The frames read by the engine adapter must match the logged engine.frame records in count and order. Real turns on port 8000 are exercised on the test VM.
"""
import asyncio
import io

from uhw_kernel import session as session_module
from uhw_kernel.events import SessionState
from uhw_kernel.log import mapper
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.tests.test_session import ZONE, Harness, wait_until
from uhw_kernel.watch import read_records, watch

# The kinds the mapper reads for a turn without a tool (Log-6's kernel side): the envelope, the frames, the state changes.
TURN_KINDS = ( "engine.stdin", "engine.frame", "session.state" )


def run_one_turn( tmp_path, monkeypatch, text ):
    """
    Run one turn of `text` through a scripted session backed by a real SessionLog.

    Ensures:
        - writes session and inbox records to a real SessionLog under `tmp_path/log`
        - returns the log folder and the frames handed to the engine adapter, in order

    Raises:
        - nothing
    """
    read_frames = []
    parse_frame = session_module.adapter.parse_frame
    monkeypatch.setattr( session_module.adapter, "parse_frame", lambda frame: read_frames.append( frame ) or parse_frame( frame ) )
    folder = tmp_path / "log"

    async def go():
        """
        Run one harness turn with a shared session log and close both cleanly.

        Attaches the same `SessionLog` to the harness and its collaboration inbox so both write to `folder`.

        Ensures:
            - The harness session delivers `text` and reaches `SessionState.idle`.
            - Both the session and the session log are stopped and closed.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        message = harness.message( text )
        log     = SessionLog( folder, "a1b2c3d4", LogSettings( 64, 1024 ), zone=ZONE )
        await log.start()
        harness.log = harness.session.collaborators.log = log                                  # the session's and the inbox's records alike
        await harness.session.start()
        await harness.session.deliver( message )
        await wait_until( lambda: harness.session.state == SessionState.idle )
        await harness.session.stop()
        await log.close()

    asyncio.run( go() )
    return folder, read_frames


def print_watch( folder, view ):
    """Ensures: the rows `watch` prints for the folder in the view, not following."""
    out = io.StringIO()
    watch( folder, view=view, follow=False, out=out )
    return out.getvalue().splitlines()


def test_the_frames_the_adapter_read_equal_the_logs_frame_records_by_count_and_order( tmp_path, monkeypatch ):
    """
    Verify adapter-read frames match logged engine.frame records in count and order.

    Requires:
        - tmp_path is a writable pytest temporary directory.
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - At least three frames are read during the turn.
        - Logged engine.frame raw payloads equal the frames read by the adapter.

    Raises:
        - AssertionError when fewer than three frames are read or logged frames differ.
    """
    folder, read_frames = run_one_turn( tmp_path, monkeypatch, "hello" )
    logged = [ record[ "data" ][ "raw" ] for record in read_records( folder, follow=False ) if record[ "kind" ] == "engine.frame" ]
    assert len( read_frames ) >= 3                                                       # the opening frame, the text, the result
    assert logged == read_frames


def test_the_watch_prints_the_envelope_then_the_text_of_the_turn( tmp_path, monkeypatch ):
    """
    Verify that the conversation watch prints the envelope lines and the spoken reply.

    Ensures:
        - The conversation watch emits three lines for one turn.
        - The first two lines contain the voice envelope header and the "hello" body.
        - The third line contains " said: " and ends with the single result frame's text.

    Raises:
        - AssertionError when the watch output or recorded result frame does not match.
    """
    folder, _ = run_one_turn( tmp_path, monkeypatch, "hello" )
    rows = print_watch( folder, "conversation" )                                         # the envelope's header and body are two lines
    assert len( rows ) == 3, rows
    assert " you: [voice " in rows[ 0 ] and rows[ 1 ] == "hello"
    spoken = [ record for record in read_records( folder, follow=False ) if record[ "kind" ] == "engine.frame" and record[ "data" ][ "event_kind" ] == "result" ]
    text   = mapper.get_text( spoken[ 0 ][ "data" ] )[ 0 ]
    assert len( spoken ) == 1 and text and " said: " in rows[ 2 ] and rows[ 2 ].endswith( text )


def test_every_record_of_the_turn_is_one_the_mapper_already_knows( tmp_path, monkeypatch ):
    """
    Verify that every turn record kind is emitted and mapped to a display block.

    Runs a single turn and reads all emitted records without following. Checks that engine frames arrive in init, text, and result order.

    Requires:
        - tmp_path is a writable temporary directory.
        - monkeypatch is a pytest fixture for patching test state.

    Ensures:
        - Every expected turn record kind appears in the emitted records.
        - Engine frames appear in init, text, and result order.
        - Every expected turn record maps to a non-empty block when deltas are enabled.

    Raises:
        - AssertionError when a turn record is missing, frame order differs, or mapping returns None.
    """
    folder, _ = run_one_turn( tmp_path, monkeypatch, "hello" )
    records = list( read_records( folder, follow=False ) )
    kinds   = { record[ "kind" ] for record in records }
    assert set( TURN_KINDS ) <= kinds                                                     # every kind the turn needs is present
    frames  = [ record for record in records if record[ "kind" ] == "engine.frame" ]
    assert [ frame[ "data" ][ "event_kind" ] for frame in frames ] == [ "init", "text", "result" ]
    for record in records:                                                                # a delta is shown only with deltas on
        if record[ "kind" ] not in TURN_KINDS: continue
        block = mapper.map_record( record, {}, show_deltas=True )
        assert block is not None, record[ "kind" ]


def test_the_everything_view_keeps_the_order_the_log_wrote( tmp_path, monkeypatch ):
    """
    Verify the everything watch view preserves log order for init, envelope, and text rows.

    Ensures:
        - Runs one turn with "hello" and renders the everything watch view.
        - Asserts engine.init and user envelope rows appear before the spoken text row.

    Raises:
        - AssertionError when init or envelope rows do not precede the text row.
    """
    folder, _ = run_one_turn( tmp_path, monkeypatch, "hello" )
    rows    = print_watch( folder, "everything" )
    marks   = [ "envelope" if " you: " in row else "text" if " said: " in row else "init" if "engine.init" in row else None for row in rows ]
    ordered = [ mark for mark in marks if mark is not None ]
    assert ordered.index( "init" ) < ordered.index( "text" ) and ordered.index( "envelope" ) < ordered.index( "text" )
