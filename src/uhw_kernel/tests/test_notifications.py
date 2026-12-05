"""
The reply's post (D1), the malformed replies repaired on their way to it (D3) and the persona's sender (row 216, ruling 4), on the
fakes: `notifications.py` alone; the session at a result, its post through `post_reply` and its two records; the fake engine's seven
malformed replies, each posted with its expected spoken text exactly; a registry row's sender, spawned and adopted, passing the
reply's check. No network beyond a loopback server.
"""
import asyncio
import os
import subprocess
import sys
import time
from urllib.parse import parse_qsl, urlsplit

import pytest

from uhw_kernel import launch_outcome, pyramid
from uhw_kernel.events import EngineEvent, ResponsePyramid
from uhw_kernel.launch import build_format_rules_version
from uhw_kernel.lupin_sender import NO_ANSWER
from uhw_kernel.manifest import fill_template, parse_manifest, write_rendered_manifest
from uhw_kernel.notifications import ( SPOKEN_LINE_SEPARATOR, build_reply_poster, build_spoken_message, build_voice_posted, build_voice_result,
                                       count_payload_bytes )
from uhw_kernel.registry import PersonaRow, build_sender_id
from uhw_kernel.reply_post import REPLY_FIELDS, build_reply_query
from uhw_kernel.tests.fakes.malformed_replies import MALFORMED_REPLIES
from uhw_kernel.tests.test_lupin_sender import LoopbackLupin, find_closed_port
from uhw_kernel.tests.test_persona_host import ENGINE, FIXTURE, Kit
from uhw_kernel.tests.test_session import Harness, wait_until

OWNER   = "owner@example.org"
PERSONA = "a1b2c3d4"
SENDER  = f"agy@uhw.deepily.ai#{PERSONA}"
QUEUED  = { "status": "queued", "delivered": True, "delivery_path": "queue", "connection_count": 1, "notification_id": "0b5c1d0e-7a41" }
NOBODY  = { "status": "user_not_available", "delivered": False, "delivery_path": None, "connection_count": 0, "notification_id": "0b5c1d0e-7a42" }
NULLS   = { "notification_id": None, "delivered": None, "delivery_path": None, "http_status": None }


def run( coroutine ):
    return asyncio.run( coroutine )


class Poster:
    """A `post_reply` stand-in: keeps each ( message, abstract ) and answers as scripted, or raises."""

    def __init__( self, answer=( 200, QUEUED ) ):
        self.answer, self.calls = answer, []

    async def __call__( self, message, abstract ):
        self.calls.append( ( message, abstract ) )
        if isinstance( self.answer, BaseException ): raise self.answer
        return self.answer


def build_harness( tmp_path, post_reply=None ):
    """Ensures: a session on the test harness, its launch decided, with `post_reply` set; nothing is spawned."""
    harness = Harness( tmp_path )
    harness.session.collab.post_reply = post_reply
    harness.session.launch_outcome    = launch_outcome.STARTED
    return harness


def end_turn( harness, text, status="success" ):
    """Ensures: the session handles one result frame carrying text."""
    run( harness.session.handle_result( EngineEvent( "result", text, None, status, {} ) ) )


# ---------------------------------------------------------------- notifications.py alone

def test_the_spoken_lines_are_joined_by_the_separator():
    assert SPOKEN_LINE_SEPARATOR == "\n"
    assert build_spoken_message( ResponsePyramid( [ "One is done.", "Two is done." ] ) ) == "One is done.\nTwo is done."


def test_voice_result_holds_the_fifteen_fields_in_the_spec_order():
    reply = ResponsePyramid( [ "The build is green.", "Two tests were added." ], abstract="Details.", needs_repair=True, repair_reasons=[ "spoken_markup" ] )
    data  = build_voice_result( reply, "agy", "fable-5.1-high", PERSONA, "abcd1234", True, 8 )
    assert list( data ) == [ "engine", "model", "persona_id", "format_rules_version", "inbox_rider", "spoken_lines", "spoken_sentences", "spoken_chars",
                             "abstract_chars", "document_mode", "document_path", "abstract_spilled", "needs_repair", "repair_reasons", "payload_bytes" ]
    message = "The build is green.\nTwo tests were added."
    assert data == { "engine": "agy", "model": "fable-5.1-high", "persona_id": PERSONA, "format_rules_version": "abcd1234", "inbox_rider": True,
                     "spoken_lines": 2, "spoken_sentences": 2, "spoken_chars": len( message ), "abstract_chars": 8, "document_mode": None,
                     "document_path": None, "abstract_spilled": False, "needs_repair": True, "repair_reasons": [ "spoken_markup" ],
                     "payload_bytes": len( message ) + len( "Details." ) }


def test_the_payload_bytes_count_utf_8():
    assert count_payload_bytes( "café", "→" ) == 5 + 3


def test_voice_posted_holds_the_seven_fields_as_lupin_gave_them():
    data = build_voice_posted( 200, NOBODY, "Hi.", "", None )
    assert list( data ) == [ "notification_id", "http_status", "delivered", "delivery_path", "bytes", "spoken_chars", "document_mode" ]
    assert data == { "notification_id": "0b5c1d0e-7a42", "http_status": 200, "delivered": False, "delivery_path": None, "bytes": 3, "spoken_chars": 3, "document_mode": None }


def test_a_failed_post_leaves_the_three_words_null_and_keeps_the_status():
    assert build_voice_posted( *NO_ANSWER, "Hi.", "", None )[ "http_status" ] is None
    for status, reply in ( NO_ANSWER, ( 404, { "detail": "no such user" } ), ( 500, None ) ):
        data = build_voice_posted( status, reply, "Hi.", "", "transient" )
        assert ( data[ "notification_id" ], data[ "delivered" ], data[ "delivery_path" ], data[ "http_status" ] ) == ( None, None, None, status )


def test_the_poster_sends_one_post_of_the_seven_fields_through_the_shared_sender_with_its_time_limit():
    sent = []

    async def send( address, headers, method, timeout_seconds ):
        sent.append( ( address, headers, method, timeout_seconds ) )
        return 200, QUEUED

    post = build_reply_poster( "http://localhost:8000/", "secret-key", OWNER, PERSONA, SENDER, 4, send=send )
    assert run( post( "Hi.", "Details." ) ) == ( 200, QUEUED )
    ( address, headers, method, timeout ), = sent
    parts = urlsplit( address )
    assert ( parts.path, method, timeout, headers ) == ( "/api/notify", "POST", 4, { "X-API-Key": "secret-key" } )
    assert dict( parse_qsl( parts.query, keep_blank_values=True ) ) == build_reply_query( "Hi.", "Details.", PERSONA, SENDER, OWNER )
    assert tuple( dict( parse_qsl( parts.query, keep_blank_values=True ) ) ) == REPLY_FIELDS


def test_the_poster_refuses_a_sender_out_of_form_before_sending():
    sent = []

    async def send( *arguments ):
        sent.append( arguments )
        return 200, QUEUED

    post = build_reply_poster( "http://localhost:8000", "k", OWNER, PERSONA, "agy.cli@uhw.deepily.ai", 4, send=send )
    with pytest.raises( ValueError ): run( post( "Hi.", "" ) )
    assert sent == []


# ---------------------------------------------------------------- the session at a result (D1)

def test_at_a_result_the_session_writes_voice_result_posts_once_and_writes_voice_posted_as_lupin_gave_it( tmp_path ):
    poster  = Poster( ( 200, QUEUED ) )
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "The build is green.\n<<<abstract\nTwo tests were added." )
    assert poster.calls == [ ( "The build is green.", "Two tests were added." ) ]
    kinds = harness.log.kinds()
    assert kinds.index( "voice.result" ) < kinds.index( "voice.posted" ) and kinds.count( "voice.result" ) == kinds.count( "voice.posted" ) == 1
    result, = harness.log.of( "voice.result" )
    assert result[ "document_mode" ] is None and result[ "abstract_spilled" ] is False and result[ "needs_repair" ] is False
    assert result[ "model" ] == "fable-5.1-high" and result[ "format_rules_version" ] == build_format_rules_version()
    assert result[ "abstract_chars" ] == len( "Two tests were added." )
    posted, = harness.log.of( "voice.posted" )
    assert posted == { "notification_id": "0b5c1d0e-7a41", "http_status": 200, "delivered": True, "delivery_path": "queue",
                       "bytes": len( "The build is green." ) + len( "Two tests were added." ), "spoken_chars": len( "The build is green." ), "document_mode": None }


def test_a_reply_with_no_abstract_posts_it_empty( tmp_path ):
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "Hello there." )
    assert poster.calls == [ ( "Hello there.", "" ) ]


def test_a_reply_to_nobody_connected_is_written_down_as_lupin_gave_it_and_nothing_is_concluded( tmp_path ):
    harness = build_harness( tmp_path, Poster( ( 200, NOBODY ) ) )
    end_turn( harness, "Hello there." )
    posted, = harness.log.of( "voice.posted" )
    assert ( posted[ "http_status" ], posted[ "delivered" ], posted[ "delivery_path" ] ) == ( 200, False, None )
    assert harness.cards == [] and harness.kernel_records == []                     # no advice.undelivered for a reply


@pytest.mark.parametrize( "answer", [ NO_ANSWER, ( 404, { "detail": "no such user" } ), ( 500, None ) ] )
def test_a_failed_post_raises_nothing_is_not_sent_again_and_leaves_the_three_words_null( tmp_path, answer ):
    poster  = Poster( answer )
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "Hello there." )
    assert len( poster.calls ) == 1
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == { **NULLS, "http_status": answer[ 0 ] }
    assert harness.session.state.value == "idle"


def test_a_post_whose_fields_are_refused_raises_nothing_and_writes_voice_posted_null( tmp_path, capsys ):
    poster  = Poster( ValueError( "a reply's sender_id has the form {engine}@{project}.deepily.ai#{persona_id}" ) )
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "Hello there." )
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == NULLS and len( poster.calls ) == 1
    assert "the reply was not posted: ValueError" in capsys.readouterr().err


def test_the_door_refusing_the_connection_as_a_restart_does_is_one_voice_posted_null_and_no_resend( tmp_path ):
    post    = build_reply_poster( f"http://127.0.0.1:{find_closed_port()}", "k", OWNER, PERSONA, SENDER, 2 )
    harness = build_harness( tmp_path, post )
    end_turn( harness, "Hello there." )
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == NULLS


def test_with_no_poster_the_session_writes_voice_result_and_no_voice_posted( tmp_path ):
    harness = build_harness( tmp_path, None )
    end_turn( harness, "Hello there." )
    assert harness.log.kinds().count( "voice.result" ) == 1 and "voice.posted" not in harness.log.kinds()


def test_an_interrupted_result_is_not_posted_and_an_error_result_is( tmp_path ):
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "interrupted", status="interrupted" )
    assert poster.calls == [] and "voice.result" not in harness.log.kinds()
    end_turn( harness, "The engine failed.", status="error" )
    assert poster.calls == [ ( "The engine failed.", "" ) ]


def test_a_result_before_the_launch_is_decided_is_not_posted( tmp_path ):
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    harness.session.launch_outcome = launch_outcome.WAITING
    end_turn( harness, "Hello there." )
    assert poster.calls == [] and "voice.result" not in harness.log.kinds()


def test_the_inbox_rider_is_written_as_the_persona_has_it( tmp_path ):
    harness = build_harness( tmp_path, None )
    harness.session.collab.get_rider = lambda: { "prepend": "p", "append": "a", "rider_version": "1" }
    end_turn( harness, "Hello there." )
    assert harness.log.of( "voice.result" )[ 0 ][ "inbox_rider" ] is True


# ---------------------------------------------------------------- the malformed replies (D3)

def test_each_malformed_fixture_fires_its_own_repair_code_alone():
    assert set( MALFORMED_REPLIES ) == set( pyramid.REASON_CODES )
    for code, ( text, spoken ) in MALFORMED_REPLIES.items():
        reply = pyramid.parse_pyramid( text )
        assert reply.repair_reasons == [ code ], code
        assert build_spoken_message( reply ) == spoken, code


@pytest.mark.parametrize( "code", sorted( MALFORMED_REPLIES ) )
def test_a_malformed_reply_reaches_the_post_repaired_with_its_expected_spoken_text_exactly( tmp_path, code ):
    text, spoken = MALFORMED_REPLIES[ code ]
    poster       = Poster()
    harness      = build_harness( tmp_path, poster )
    end_turn( harness, text )
    ( message, abstract ), = poster.calls
    assert message == spoken
    result, = harness.log.of( "voice.result" )
    assert result[ "needs_repair" ] is True and result[ "repair_reasons" ] == [ code ]
    assert "<<<" not in message


def test_a_malformed_reply_from_the_scripted_engine_reaches_a_loopback_door_repaired( tmp_path ):
    """The whole path on the fakes: the engine's reply, the session, the shared sender and Lupin's door on a loopback server."""
    text, spoken = MALFORMED_REPLIES[ "spoken_over_three" ]

    async def go( lupin ):
        harness = Harness( tmp_path )
        harness.session.collab.post_reply = build_reply_poster( lupin.url, "secret-key", OWNER, PERSONA, SENDER, 3 )
        session = harness.session
        assert await session.start() == "started"
        await session.deliver( harness.message( "malformed:spoken_over_three" ) )
        await wait_until( lambda: harness.log.of( "voice.posted" ) )
        await session.stop()
        return harness

    with LoopbackLupin( "answer", 200, QUEUED ) as lupin:
        harness = run( go( lupin ) )
        ( method, path, headers, body ), = lupin.requests
    query = dict( parse_qsl( urlsplit( path ).query, keep_blank_values=True ) )
    assert ( method, body, query[ "message" ], query[ "sender_id" ], query[ "type" ] ) == ( "POST", b"", spoken, SENDER, "task" )
    assert query[ "abstract" ] == "Four is done.\n\n---\n\nThe rest."
    assert harness.log.of( "voice.posted" )[ 0 ][ "delivered" ] is True
    assert harness.log.of( "voice.result" )[ 0 ][ "repair_reasons" ] == [ "spoken_over_three" ]


# ---------------------------------------------------------------- the persona's sender (row 216, ruling 4)

def test_the_sender_is_the_engines_own_word_then_the_project_then_the_persona():
    assert build_sender_id( "agy", "uhw", PERSONA ) == SENDER
    assert build_sender_id( "jetski", "lookml", PERSONA ) == f"jetski@lookml.deepily.ai#{PERSONA}"
    with pytest.raises( KeyError ): build_sender_id( "no-such-engine", "uhw", PERSONA )


def test_a_spawned_rows_sender_passes_the_replys_check( tmp_path ):
    async def go():
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            await kit.stop_all()
        return row

    row = run( go() )
    assert row.sender_id == build_sender_id( row.engine, row.project, row.persona_id ) and ".cli@" not in row.sender_id
    assert build_reply_query( "Hi.", "", row.persona_id, row.sender_id, OWNER )[ "sender_id" ] == row.sender_id


def test_a_row_written_before_the_ruling_is_rewritten_at_adoption_and_then_passes_the_replys_check( tmp_path ):
    async def go():
        kit        = Kit( tmp_path )
        persona_id = "aaaa0001"
        directory  = tmp_path / "trees" / "main" / persona_id
        directory.mkdir( parents=True )
        old = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ),
                          state="idle", conversation_id="c0ffee01" )
        kit.registry.rows[ persona_id ] = old
        write_rendered_manifest( kit.host.get_persona_directory( persona_id ), fill_template( parse_manifest( FIXTURE.read_text() ), persona_id, "default", old.sender_id ) )
        engine = subprocess.Popen( [ sys.executable, ENGINE, "--input-format", "stream-json", "--conversation", "c0ffee01" ], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=str( directory ), start_new_session=True )
        kit.registry.update_row( persona_id, { "process_id": engine.pid } )
        ends  = { "in": os.dup( engine.stdin.fileno() ), "out": os.dup( engine.stdout.fileno() ), "err": os.dup( engine.stderr.fileno() ) }
        names = { f"persona-{persona_id}-{end}": descriptor for end, descriptor in ends.items() }
        try:
            assert await kit.host.adopt( kit.registry.get_row( persona_id ), names ) is True
            return kit.registry.get_row( persona_id )
        finally:
            engine.kill()
            engine.wait()
            await kit.host.stop_session( kit.registry.get_row( persona_id ), "test" )
            await asyncio.sleep( 0.1 )

    row = run( go() )
    assert row.sender_id == "agy@default.deepily.ai#aaaa0001"
    assert build_reply_query( "Hi.", "", row.persona_id, row.sender_id, OWNER )[ "sender_id" ] == row.sender_id


def test_with_the_senders_time_limit_set_a_session_posts_through_its_rows_sender( tmp_path ):
    async def go( lupin ):
        kit = Kit( tmp_path )
        kit.host.sender_timeout_seconds = 3
        kit.host.state.connection.url   = lupin.url
        kit.host.state.key              = "secret-key"
        kit.host.state.owner_address    = OWNER
        kit.host.start_socket           = lambda row: False                      # this test is the reply's post: no socket signs in beside it
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            from uhw_kernel.events import InboundMessage
            await session.deliver( InboundMessage( persona_id, "n-1", "voice", "web", "hello", False, time.time() ) )
            await wait_until( lambda: session.turn_id == 1 and session.state.value == "idle" and lupin.requests )
            row = kit.registry.get_row( persona_id )
            await kit.stop_all()
        return row

    with LoopbackLupin( "answer", 200, QUEUED ) as lupin:
        row = run( go( lupin ) )
        ( method, path, headers, body ), = lupin.requests
    query = dict( parse_qsl( urlsplit( path ).query, keep_blank_values=True ) )
    assert ( query[ "sender_id" ], query[ "job_id" ], query[ "target_user" ], query[ "message" ] ) == ( row.sender_id, row.persona_id, OWNER, "hi" )
    assert { name.lower(): value for name, value in headers.items() }[ "x-api-key" ] == "secret-key"


def test_with_the_senders_time_limit_unset_no_session_has_a_poster( tmp_path ):
    kit = Kit( tmp_path )
    row = PersonaRow( "aaaa0003", "chief_of_staff", "agy", "m", "default", "agy@default.deepily.ai#aaaa0003", "/w" )
    assert kit.host.sender_timeout_seconds is None and kit.host.build_post_reply( row ) is None
