"""
Tests reply posting, malformed-reply repair, and persona sender validation on fakes.

Covers `notifications.py` helpers, session result handling through `post_reply`, and its
`voice.result` and `voice.posted` records. Also verifies the fake engine's seven malformed
replies and that spawned or adopted registry senders pass reply checks. Uses no network
beyond a loopback server.
"""
import asyncio
import hashlib
import os
import subprocess
import sys
import time
from urllib.parse import parse_qsl, urlsplit

import pytest

from uhw_kernel import launch_outcome, pyramid
from uhw_kernel.events import EngineEvent, ResponsePyramid, SessionState
from uhw_kernel.log import mapper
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
    """
    Run a coroutine to completion in a new event loop.

    Requires:
        - coroutine is an awaitable coroutine object.

    Ensures:
        - Returns the result produced by coroutine.

    Raises:
        - Propagates any exception raised by coroutine or asyncio.run.
    """
    return asyncio.run( coroutine )


class Poster:
    """
    Stand-in for `post_reply` that records calls and returns or raises a scripted answer.

    Each call appends `(message, abstract)` to `calls` before returning or raising `answer`.
    """

    def __init__( self, answer=( 200, QUEUED ) ):
        """
        Store the canned response and initialize an empty call log.

        Ensures:
            - self.answer is set to answer.
            - self.calls is initialized to an empty list.

        Raises:
            - nothing
        """
        self.answer, self.calls = answer, []

    async def __call__( self, message, abstract ):
        """
        Record the call arguments and return or raise the configured answer.

        Ensures:
            - Appends `(message, abstract)` to `self.calls`.
            - Returns `self.answer` when it is not an exception instance.

        Raises:
            - BaseException when `self.answer` is an exception instance.
        """
        self.calls.append( ( message, abstract ) )
        if isinstance( self.answer, BaseException ): raise self.answer
        return self.answer


def build_harness( tmp_path, post_reply=None ):
    """
    Build a test harness with a started session and no spawned process.

    Ensures:
        - Returns a `Harness` rooted at `tmp_path` with its session launch outcome marked started.
        - Sets `harness.session.collaborators.post_reply` to `post_reply`.
        - Spawns no subprocesses.

    Raises:
        - nothing
    """
    harness = Harness( tmp_path )
    harness.session.collaborators.post_reply = post_reply
    harness.session.launch_outcome    = launch_outcome.STARTED
    return harness


def end_turn( harness, text, status="success" ):
    """Ensures: the session handles one result frame carrying text."""
    run( harness.session.handle_result( EngineEvent( "result", text, None, status, {} ) ) )


# ---------------------------------------------------------------- notifications.py alone

def test_the_spoken_lines_are_joined_by_the_separator():
    """
    Verify that spoken lines are joined by the newline separator.

    Ensures:
        - The spoken line separator equals a newline character.
        - `build_spoken_message` joins pyramid lines with that separator.

    Raises:
        - AssertionError when the separator or joined message differs from expected.
    """
    assert SPOKEN_LINE_SEPARATOR == "\n"
    assert build_spoken_message( ResponsePyramid( [ "One is done.", "Two is done." ] ) ) == "One is done.\nTwo is done."


def test_voice_result_holds_the_seventeen_fields_in_the_spec_order():
    """
    Verify build_voice_result returns all seventeen fields in order with expected values.

    Ensures:
        - The returned dictionary keys match the seventeen specified field names in order.
        - Every field value matches the counts, metadata, and repair flags from the sample reply.

    Raises:
        - AssertionError when the returned key order or any field value differs from the expected result.
    """
    reply = ResponsePyramid( [ "The build is green.", "Two tests were added." ], abstract="Details.", needs_repair=True, repair_reasons=[ "spoken_markup" ] )
    data  = build_voice_result( reply, "agy", "fable-5.1-high", PERSONA, "abcd1234", True, 8, False )
    assert list( data ) == [ "engine", "model", "persona_id", "format_rules_version", "inbox_rider", "spoken_lines", "spoken_sentences", "spoken_chars", "spoken_sha256",
                             "abstract_chars", "document_mode", "document_path", "abstract_spilled", "needs_repair", "repair_reasons", "payload_bytes", "broadcast_only" ]
    message = "The build is green.\nTwo tests were added."
    assert data == { "engine": "agy", "model": "fable-5.1-high", "persona_id": PERSONA, "format_rules_version": "abcd1234", "inbox_rider": True,
                     "spoken_lines": 2, "spoken_sentences": 2, "spoken_chars": len( message ), "spoken_sha256": hashlib.sha256( message.encode( "utf-8" ) ).hexdigest(), "abstract_chars": 8, "document_mode": None,
                     "document_path": None, "abstract_spilled": False, "needs_repair": True, "repair_reasons": [ "spoken_markup" ],
                     "payload_bytes": len( message ) + len( "Details." ), "broadcast_only": False }


def test_the_payload_bytes_count_utf_8():
    """
    Verify count_payload_bytes counts UTF-8 encoded bytes for multibyte characters.

    Ensures:
        - count_payload_bytes returns the summed UTF-8 byte length of both string arguments.

    Raises:
        - AssertionError when count_payload_bytes does not return the expected byte count.
    """
    assert count_payload_bytes( "café", "→" ) == 5 + 3


def test_voice_posted_holds_the_eight_fields_as_lupin_gave_them():
    """
    Verify build_voice_posted returns the eight expected fields in order.

    Ensures:
        - The returned dictionary has the eight expected keys in order.
        - The returned values match the expected voice-posted payload.

    Raises:
        - AssertionError when the returned keys or values differ from expected.
    """
    data = build_voice_posted( 200, NOBODY, "Hi.", "", None )
    assert list( data ) == [ "notification_id", "http_status", "delivered", "delivery_path", "connection_count", "bytes", "spoken_chars", "document_mode" ]
    assert data == { "notification_id": "0b5c1d0e-7a42", "http_status": 200, "delivered": False, "delivery_path": None, "connection_count": 0, "bytes": 3, "spoken_chars": 3, "document_mode": None }


def test_a_failed_post_leaves_the_three_words_null_and_keeps_the_status():
    """
    Verify that failed voice posts keep http_status and leave delivery fields null.

    Ensures:
        - `http_status` is `None` when no answer is received.
        - `notification_id`, `delivered`, and `delivery_path` are `None` for failed responses.
        - `http_status` matches the given status for no-answer, 404, and 500 responses.

    Raises:
        - AssertionError when `build_voice_posted` returns unexpected field values.
    """
    assert build_voice_posted( *NO_ANSWER, "Hi.", "", None )[ "http_status" ] is None
    for status, reply in ( NO_ANSWER, ( 404, { "detail": "no such user" } ), ( 500, None ) ):
        data = build_voice_posted( status, reply, "Hi.", "", "transient" )
        assert ( data[ "notification_id" ], data[ "delivered" ], data[ "delivery_path" ], data[ "connection_count" ], data[ "http_status" ] ) == ( None, None, None, None, status )


def test_the_poster_sends_one_post_of_the_eight_fields_through_the_shared_sender_with_its_time_limit():
    """
    Verify that the reply poster sends one POST request with all seven reply fields.

    Ensures:
        - Asserts that build_reply_poster sends one POST to /api/notify with the API key header and timeout.
        - Asserts that the query string matches build_reply_query in REPLY_FIELDS order.
        - Asserts that the poster returns the status and payload from the injected sender.

    Raises:
        - AssertionError when the request or return value does not match expectations.
    """
    sent = []

    async def send( address, headers, method, timeout_seconds ):
        """
        Record a notification send call and return a queued 200 response.

        Ensures:
            - Appends the call arguments as a tuple to `sent`.
            - Returns 200 and the queued status value.

        Raises:
            - nothing
        """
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
    """
    Verify that the reply poster rejects an invalid sender before calling the transport.

    Ensures:
        - Calling `post` with an empty sender raises `ValueError`.
        - The stub `send` transport is never invoked.

    Raises:
        - nothing
    """
    sent = []

    async def send( *arguments ):
        """
        Record the call arguments and return a queued response.

        Ensures:
            - appends the arguments tuple to `sent`
            - returns HTTP 200 and the queued status

        Raises:
            - nothing
        """
        sent.append( arguments )
        return 200, QUEUED

    post = build_reply_poster( "http://localhost:8000", "k", OWNER, PERSONA, "agy.cli@uhw.deepily.ai", 4, send=send )
    with pytest.raises( ValueError ): run( post( "Hi.", "" ) )
    assert sent == []


# ---------------------------------------------------------------- the session at a result (D1)

def test_at_a_result_the_session_writes_voice_result_posts_once_and_writes_voice_posted_as_lupin_gave_it( tmp_path ):
    """
    Verify a turn result logs voice.result, posts once, and logs voice.posted.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - The poster receives the spoken text and abstract in one call.
        - voice.result is logged before voice.posted, each exactly once.
        - Both logged records match the expected metadata and delivery fields.

    Raises:
        - AssertionError when any assertion fails.
    """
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
    assert posted == { "notification_id": "0b5c1d0e-7a41", "http_status": 200, "delivered": True, "delivery_path": "queue", "connection_count": 1,
                       "bytes": len( "The build is green." ) + len( "Two tests were added." ), "spoken_chars": len( "The build is green." ), "document_mode": None }


def test_a_reply_with_no_abstract_posts_it_empty( tmp_path ):
    """
    Verify that a reply without an abstract posts with an empty abstract.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The poster records one call with the reply text and an empty abstract string.

    Raises:
        - AssertionError when the recorded poster calls do not match the expected call.
    """
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "Hello there." )
    assert poster.calls == [ ( "Hello there.", "" ) ]


def test_a_reply_to_nobody_connected_is_written_down_as_lupin_gave_it_and_nothing_is_concluded( tmp_path ):
    """
    Verify a reply with nobody connected logs the response and creates no extra records.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - One `voice.posted` entry is logged with status 200, `delivered=False`, and `delivery_path=None`.
        - No cards or kernel records are created for the undelivered reply.

    Raises:
        - nothing
    """
    harness = build_harness( tmp_path, Poster( ( 200, NOBODY ) ) )
    end_turn( harness, "Hello there." )
    posted, = harness.log.of( "voice.posted" )
    assert ( posted[ "http_status" ], posted[ "delivered" ], posted[ "delivery_path" ] ) == ( 200, False, None )
    assert harness.cards == [] and harness.kernel_records == []                     # no advice.undelivered for a reply


@pytest.mark.parametrize( "answer", [ NO_ANSWER, ( 404, { "detail": "no such user" } ), ( 500, None ) ] )
def test_a_failed_post_raises_nothing_is_not_sent_again_and_leaves_the_three_words_null( tmp_path, answer ):
    """
    Verify that a failed post is not retried, logs null fields, and leaves the session idle.

    Requires:
        - tmp_path is a writable temporary directory.
        - answer is a failed post response tuple of status and body.

    Ensures:
        - The poster receives exactly one call.
        - The voice.posted event records the status with remaining null fields unchanged.
        - The session returns to the idle state.

    Raises:
        - nothing
    """
    poster  = Poster( answer )
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "Hello there." )
    assert len( poster.calls ) == 1
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == { **NULLS, "http_status": answer[ 0 ] }
    assert harness.session.state.value == "idle"


def test_a_post_whose_fields_are_refused_raises_nothing_and_writes_voice_posted_null( tmp_path, capsys ):
    """
    Verify that a rejected post logs null fields and an error without raising.

    Ensures:
        - The voice.posted event records null fields after a single poster call.
        - Standard error reports that the reply was not posted due to ValueError.

    Raises:
        - nothing
    """
    poster  = Poster( ValueError( "a reply's sender_id has the form {engine}@{project}.deepily.ai#{persona_id}" ) )
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "Hello there." )
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == NULLS and len( poster.calls ) == 1
    assert "the reply was not posted: ValueError" in capsys.readouterr().err


def test_the_door_refusing_the_connection_as_a_restart_does_is_one_voice_posted_null_and_no_resend( tmp_path ):
    """
    Verify a refused connection logs one null voice.posted event without resending.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Exactly one voice.posted event is logged when the reply poster hits a closed port.
        - All expected null fields on that event match their null values.

    Raises:
        - nothing
    """
    post    = build_reply_poster( f"http://127.0.0.1:{find_closed_port()}", "k", OWNER, PERSONA, SENDER, 2 )
    harness = build_harness( tmp_path, post )
    end_turn( harness, "Hello there." )
    posted, = harness.log.of( "voice.posted" )
    assert { key: posted[ key ] for key in NULLS } == NULLS


def test_with_no_poster_the_session_writes_voice_result_and_no_voice_posted( tmp_path ):
    """
    Verify that ending a turn without a poster logs voice.result and omits voice.posted.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Asserts voice.result appears once in the harness log and voice.posted is absent.

    Raises:
        - AssertionError when the logged event kinds do not match the expected counts.
    """
    harness = build_harness( tmp_path, None )
    end_turn( harness, "Hello there." )
    assert harness.log.kinds().count( "voice.result" ) == 1 and "voice.posted" not in harness.log.kinds()


def test_an_interrupted_result_is_not_posted_and_an_error_result_is( tmp_path ):
    """
    Verify interrupted turns skip posting while error turns post the failure text.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - An interrupted turn produces no poster calls and no voice.result log event.
        - An error turn posts the error message with an empty secondary field.

    Raises:
        - nothing
    """
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    end_turn( harness, "interrupted", status="interrupted" )
    assert poster.calls == [] and "voice.result" not in harness.log.kinds()
    end_turn( harness, "The engine failed.", status="error" )
    assert poster.calls == [ ( "The engine failed.", "" ) ]


def test_voice_4_an_interrupted_result_writes_neither_record_and_posts_nothing( tmp_path ):
    """
    Voice-4 (row 225): an interrupted result leaves no voice record and no post.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - an `interrupted` result, in a session the kernel is interrupting and in one it is not, writes no `voice.result`
          and no `voice.posted`, and makes no post.
        - its record, `session.interrupt`, is shown at notice.
        - a `success` result after it writes both records and posts once, so the figures count only finished replies.

    Raises:
        - AssertionError when an interrupted result leaves a voice record or a post.
    """
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    harness.session.state = SessionState.interrupting
    end_turn( harness, "half a reply", status="interrupted" )
    harness.session.state = SessionState.busy
    end_turn( harness, "half a reply", status="interrupted" )
    kinds = harness.log.kinds()
    assert poster.calls == [] and "voice.result" not in kinds and "voice.posted" not in kinds
    assert mapper.get_level( "session.interrupt", {} ) == mapper.NOTICE
    end_turn( harness, "The build is green.", status="success" )
    kinds = harness.log.kinds()
    assert len( poster.calls ) == 1 and kinds.count( "voice.result" ) == 1 and kinds.count( "voice.posted" ) == 1


def test_a_result_before_the_launch_is_decided_is_not_posted( tmp_path ):
    """
    Verify that ending a turn while launch outcome is waiting posts no result.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Poster receives no calls after ending a turn while waiting.
        - No voice.result event is recorded in the harness log.

    Raises:
        - AssertionError when a result is posted or logged while waiting.
    """
    poster  = Poster()
    harness = build_harness( tmp_path, poster )
    harness.session.launch_outcome = launch_outcome.WAITING
    end_turn( harness, "Hello there." )
    assert poster.calls == [] and "voice.result" not in harness.log.kinds()


def test_the_inbox_rider_is_written_as_the_persona_has_it( tmp_path ):
    """
    Verify that a persona inbox rider sets the inbox_rider flag on voice.result.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - The first voice.result log entry has inbox_rider set to True.

    Raises:
        - AssertionError when inbox_rider is not True on the first voice.result entry.
    """
    harness = build_harness( tmp_path, None )
    harness.session.collaborators.get_rider = lambda: { "prepend": "p", "append": "a", "rider_version": "1" }
    end_turn( harness, "Hello there." )
    assert harness.log.of( "voice.result" )[ 0 ][ "inbox_rider" ] is True


# ---------------------------------------------------------------- the malformed replies (D3)

def test_each_malformed_fixture_fires_its_own_repair_code_alone():
    """
    Verify each malformed fixture triggers only its own repair code.

    Ensures:
        - The fixture map covers every pyramid reason code with no extras.
        - Parsing each fixture produces a single matching repair reason.
        - The spoken message for each parsed reply matches its expected text.

    Raises:
        - AssertionError when the fixture keys, repair reasons, or spoken text do not match.
    """
    assert set( MALFORMED_REPLIES ) == set( pyramid.REASON_CODES )
    for code, ( text, spoken ) in MALFORMED_REPLIES.items():
        reply = pyramid.parse_pyramid( text )
        assert reply.repair_reasons == [ code ], code
        assert build_spoken_message( reply ) == spoken, code


@pytest.mark.parametrize( "code", sorted( MALFORMED_REPLIES ) )
def test_a_malformed_reply_reaches_the_post_repaired_with_its_expected_spoken_text_exactly( tmp_path, code ):
    """
    Verify malformed replies are repaired to expected spoken text and logged.

    Requires:
        - `tmp_path` is a writable pytest temporary directory.
        - `code` is a valid key in the malformed-replies table.

    Ensures:
        - Posts exactly one message matching the expected spoken text without `"<<<"` markers.
        - Logs one `voice.result` entry with `needs_repair` set to `True` and `repair_reasons` equal to `[code]`.

    Raises:
        - `AssertionError` when the posted message or logged repair metadata does not match expectations.
    """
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
    """
    Verify a malformed engine reply is repaired and posted to a loopback Lupin server.

    Exercises the full path across the fake engine, session, shared sender, and loopback Lupin door.

    Requires:
        - tmp_path is a writable directory for the test harness.

    Ensures:
        - The repaired reply is delivered to the loopback server as a task POST request.
        - The voice.result log records the spoken_over_three repair reason.

    Raises:
        - AssertionError when the delivered request or voice logs do not match expectations.
    """
    text, spoken = MALFORMED_REPLIES[ "spoken_over_three" ]

    async def go( lupin ):
        """
        Run a session against a Lupin stub and deliver a malformed voice message.

        Requires:
            - lupin exposes a url attribute for the reply poster

        Ensures:
            - the session starts, posts a voice reply, and stops
            - returns the Harness instance with recorded log events

        Raises:
            - AssertionError when session.start() does not return "started
        """
        harness = Harness( tmp_path )
        harness.session.collaborators.post_reply = build_reply_poster( lupin.url, "secret-key", OWNER, PERSONA, SENDER, 3 )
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
    """
    Verify build_sender_id formats valid sender IDs and rejects unknown engines.

    Ensures:
        - Valid engine, project, and persona inputs produce the expected sender ID format.
        - Unknown engine names cause build_sender_id to raise KeyError.

    Raises:
        - nothing
    """
    assert build_sender_id( "agy", "uhw", PERSONA ) == SENDER
    assert build_sender_id( "jetski", "lookml", PERSONA ) == f"jetski@lookml.deepily.ai#{PERSONA}"
    with pytest.raises( KeyError ): build_sender_id( "no-such-engine", "uhw", PERSONA )


def test_a_spawned_rows_sender_passes_the_replys_check( tmp_path ):
    """
    Verify a spawned row's sender ID matches the builder and passes the reply query check.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The spawned row's `sender_id` equals `build_sender_id` output and excludes `.cli@`.
        - `build_reply_query` preserves the row's `sender_id` in its result.

    Raises:
        - AssertionError when the sender ID format or reply query check fails.
    """
    async def go():
        """
        Spawn a persona, finish the run, and return its registry row.

        Ensures:
            - All kit resources are stopped before returning.
            - Returns the registry row for the spawned persona.

        Raises:
            - nothing
        """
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
    """
    Verify that adoption rewrites a legacy sender ID for use in reply queries.

    Seeds a registry row with an old sender ID and adopts a live engine process.
    Checks that the updated ID works in a reply query.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The adopted row has its sender ID updated to the canonical format.
        - build_reply_query accepts the rewritten sender ID and returns it unchanged.

    Raises:
        - AssertionError when adoption fails or the rewritten sender ID does not match.
    """
    async def go():
        """
        Adopt a running engine subprocess for a test persona and return its registry row.

        Starts a fixture-backed engine process, duplicates its stdio descriptors for adoption, and cleans up the process and session before returning.

        Ensures:
            - Returns the updated PersonaRow after kit.host.adopt succeeds.
            - Kills the engine subprocess and stops the session before exiting.

        Raises:
            - AssertionError when kit.host.adopt does not return True.
        """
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
    """
    Verify a session posts replies through its row's sender when a sender timeout is set.

    Disables socket startup so only the reply post hits the loopback Lupin server.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - The loopback server receives one request with the row's sender ID, persona ID, owner address, and reply text.
        - The request includes the configured `x-api-key` header.

    Raises:
        - AssertionError when the request query parameters or API key header do not match.
    """
    async def go( lupin ):
        """
        Run one inbound voice turn against a mock Lupin server and return the registry row.

        Socket startup is disabled so only the reply post runs against the mock server.

        Requires:
            - lupin is a running mock server with a url attribute and a requests list.

        Ensures:
            - A persona is spawned, receives one inbound message, and finishes turn 1.
            - All kit resources are stopped before returning the persona's registry row.

        Raises:
            - nothing
        """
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
    """
    Verify build_post_reply returns None when sender_timeout_seconds is unset.

    Requires:
        - tmp_path is a pytest temporary directory path.

    Ensures:
        - Asserts kit.host.sender_timeout_seconds is None.
        - Asserts kit.host.build_post_reply returns None for a persona row.

    Raises:
        - AssertionError when sender_timeout_seconds or build_post_reply is not None.
    """
    kit = Kit( tmp_path )
    row = PersonaRow( "aaaa0003", "chief_of_staff", "agy", "m", "default", "agy@default.deepily.ai#aaaa0003", "/w" )
    assert kit.host.sender_timeout_seconds is None and kit.host.build_post_reply( row ) is None
