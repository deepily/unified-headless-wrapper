"""
D6 on the fakes (Console-2's and Log-6's kernel side, Kernel-3's "the session log holds every frame"): a whole turn of a session
on the scripted engine, written by the real session log, then `lupin persona watch` over that log. The watch prints the user's
envelope and the assistant's text in order, from records the mapper already knows; the frames the engine adapter read equal the
log's `engine.frame` records, by count and order. The same during a real turn on port 8000 is the test VM's (María runs it).
"""
import asyncio
import io
import json

from uhw_kernel import session as session_module
from uhw_kernel.events import SessionState
from uhw_kernel.log import mapper
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.tests.test_session import Harness, wait_until
from uhw_kernel.watch import read_records, watch

# The kinds the mapper reads for a turn without a tool (Log-6's kernel side): the envelope, the frames, the state changes.
TURN_KINDS = ( "engine.stdin", "engine.frame", "session.state" )


def run_one_turn( tmp_path, monkeypatch, text ):
    """
    Ensures:
        - runs one turn of `text` through a session on the scripted engine whose log is a real SessionLog under tmp_path/log
        - returns ( the log folder, the frames the engine adapter was handed, in order )
    """
    read_frames = []
    parse_frame = session_module.adapter.parse_frame
    monkeypatch.setattr( session_module.adapter, "parse_frame", lambda frame: read_frames.append( frame ) or parse_frame( frame ) )
    folder = tmp_path / "log"

    async def go():
        harness = Harness( tmp_path )
        message = harness.message( text )
        log     = SessionLog( folder, "a1b2c3d4", LogSettings( 64, 1024 ) )
        await log.start()
        harness.log = harness.session.collab.log = log                                  # the session's and the inbox's records alike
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
    folder, read_frames = run_one_turn( tmp_path, monkeypatch, "hello" )
    logged = [ record[ "data" ][ "raw" ] for record in read_records( folder, follow=False ) if record[ "kind" ] == "engine.frame" ]
    assert len( read_frames ) >= 3                                                       # the opening frame, the text, the result
    assert logged == read_frames


def test_the_watch_prints_the_envelope_then_the_text_of_the_turn( tmp_path, monkeypatch ):
    folder, _ = run_one_turn( tmp_path, monkeypatch, "hello" )
    rows = print_watch( folder, "conversation" )                                         # the envelope's header and body are two lines
    assert len( rows ) == 3, rows
    assert " you: [voice " in rows[ 0 ] and rows[ 1 ] == "hello"
    spoken = [ record for record in read_records( folder, follow=False ) if record[ "kind" ] == "engine.frame" and record[ "data" ][ "event_kind" ] == "result" ]
    text   = mapper.get_text( spoken[ 0 ][ "data" ] )[ 0 ]
    assert len( spoken ) == 1 and text and " said: " in rows[ 2 ] and rows[ 2 ].endswith( text )


def test_every_record_of_the_turn_is_one_the_mapper_already_knows( tmp_path, monkeypatch ):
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
    folder, _ = run_one_turn( tmp_path, monkeypatch, "hello" )
    rows    = print_watch( folder, "everything" )
    marks   = [ "envelope" if " you: " in row else "text" if " said: " in row else "init" if "engine.init" in row else None for row in rows ]
    ordered = [ mark for mark in marks if mark is not None ]
    assert ordered.index( "init" ) < ordered.index( "text" ) and ordered.index( "envelope" ) < ordered.index( "text" )
    assert [ json.loads( line )[ "sequence" ] for path in sorted( folder.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ] == \
           sorted( json.loads( line )[ "sequence" ] for path in sorted( folder.glob( "*.jsonl" ) ) for line in path.read_text().splitlines() )
