"""
Unit tests for socket catch-up records, requests, message parsing, and retry waits.

Covers socket event levels and field validation, answers-owed polling and acknowledgements, direct-message polling and parsing, and retry backoff.
"""
import unittest
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from uhw_kernel.socket_catch_up import ( ALERT, ANSWERS_LIMIT, DIRECT_MESSAGES_LIMIT, INFO, NOTICE, SOCKET_FIELDS, build_acknowledgement_request,
                              build_answer_message, build_answers_request, build_direct_message, build_direct_messages_request,
                              build_socket_record, get_next_cursor, get_retry_wait, get_socket_level, is_acknowledged,
                              read_answers, read_direct_messages, takes_answer )

EAST = ZoneInfo( "America/New_York" )
URL, KEY, PERSONA, OTHER = "http://localhost:8000/", "not-a-real-key", "a1b2c3d4", "0f0f0f0f"
ASK = "3f2a9c1e-0000-4000-8000-000000000001"


def make_answer( asker=PERSONA, **changes ):
    """
    Build a synthetic answer record for socket catch-up tests.

    Ensures:
        - Returns a dict with default answer fields updated by changes.
        - Sets from_earlier_session to True when asker differs from the default persona.

    Raises:
        - nothing
    """
    item = { "id": ASK, "sender_id": f"agy.cli@lupin.deepily.ai#{asker}", "sender_persona": "maria", "session_hash8": asker,
             "question": "Delete the stale worktrees?", "title": "", "abstract": None, "response_value": "yes",
             "responded_at": "2026-11-06T13:03:05-05:00", "created_at": "2026-11-06T13:00:00-05:00", "job_id": None,
             "from_earlier_session": asker != PERSONA }
    item.update( changes )
    return item


def make_direct_message( number, to=PERSONA, **changes ):
    """
    Build a direct-message fixture dictionary with optional field overrides.

    Requires:
        - number is an integer.

    Ensures:
        - Returns a dictionary with default direct-message fields for the recipient in to.
        - Derives message_id, body, and the created_at minute from number.
        - Applies any keyword arguments in changes over the default fields.

    Raises:
        - nothing
    """
    item = { "message_id": f"7f3e2c90-0000-4000-8000-{number:012d}", "thread_id": "9c1d4b77", "reply_to": None,
             "sender_id": f"service.account@lupin.deepily.ai#{OTHER}", "sender_persona": "sam", "sender_icon": None, "body": f"message {number}",
             "direction": "ai_to_ai", "state": "sent", "job_id": to, "recipient_session_hash8": to,
             "created_at": f"2026-11-06T13:{number % 60:02d}:00-05:00" }
    item.update( changes )
    return item


def read_query( address ):
    """
    Return the first value for each query parameter in a URL.

    Requires:
        - address is a URL string accepted by urlsplit.

    Ensures:
        - returns a dict mapping each query parameter name to its first value.

    Raises:
        - nothing
    """
    return { name: values[ 0 ] for name, values in parse_qs( urlsplit( address ).query ).items() }


class SocketRecords( unittest.TestCase ):

    """
    Tests socket record kinds, severity levels, and field validation.

    Covers the five socket record kinds, severity levels from get_socket_level, and field validation in build_socket_record.
    """
    def test_the_family_is_five_kinds( self ):
        """
        Verify that the socket field family contains the five expected event kinds.

        Ensures:
            - The sorted socket fields match the five expected socket event names.

        Raises:
            - AssertionError when the socket field family differs from the expected five kinds.
        """
        self.assertEqual( sorted( SOCKET_FIELDS ), [ "socket.catch_up_failed", "socket.caught_up", "socket.connected", "socket.dropped", "socket.sign_in_refused" ] )

    def test_the_first_connect_is_info_and_a_connect_after_a_drop_a_notice( self ):
        """
        Verify socket connect log levels for initial connects and reconnects after a drop.

        Ensures:
            - An initial connect with no downtime maps to the info level.
            - A reconnect after downtime maps to the notice level.

        Raises:
            - AssertionError when a returned log level does not match.
        """
        self.assertEqual( get_socket_level( "socket.connected", build_socket_record( "socket.connected", attempt=1, down_seconds=None ) ), INFO )
        self.assertEqual( get_socket_level( "socket.connected", build_socket_record( "socket.connected", attempt=3, down_seconds=7.5 ) ), NOTICE )

    def test_a_drop_and_a_failed_request_are_notices_and_a_refusal_an_alert( self ):
        """
        Verify socket level mapping for drop, catch-up failure, and sign-in refusal events.

        Ensures:
            - `socket.dropped` and `socket.catch_up_failed` map to the notice level.
            - `socket.sign_in_refused` with HTTP status 401 maps to the alert level.

        Raises:
            - AssertionError when `get_socket_level` returns an unexpected level.
        """
        self.assertEqual( get_socket_level( "socket.dropped", {} ), NOTICE )
        self.assertEqual( get_socket_level( "socket.catch_up_failed", {} ), NOTICE )
        self.assertEqual( get_socket_level( "socket.sign_in_refused", { "http_status": 401 } ), ALERT )

    def test_a_catch_up_is_info_and_a_notice_when_the_list_was_cut( self ):
        """
        Verify socket.caught_up record keys and log levels for full and cut lists.

        Ensures:
            - The built record preserves the keys answers, direct_messages, queued, and cut in order.
            - Uncut catch-up records map to the info level and cut records map to notice.

        Raises:
            - AssertionError when the record keys or log levels do not match.
        """
        whole = build_socket_record( "socket.caught_up", answers=1, direct_messages=2, queued=3, cut=False )
        self.assertEqual( ( list( whole ), get_socket_level( "socket.caught_up", whole ) ), ( [ "answers", "direct_messages", "queued", "cut" ], INFO ) )
        self.assertEqual( get_socket_level( "socket.caught_up", dict( whole, cut=True ) ), NOTICE )

    def test_another_kind_has_no_level_here( self ):
        """
        Verify that `get_socket_level` raises `KeyError` for an unknown event kind.

        Ensures:
            - Calling `get_socket_level` with `"inbox.received"` and an empty mapping raises `KeyError`.

        Raises:
            - AssertionError when `get_socket_level` does not raise `KeyError`.
        """
        with self.assertRaises( KeyError ): get_socket_level( "inbox.received", {} )

    def test_a_record_holds_exactly_its_kinds_fields( self ):
        """
        Verify that build_socket_record rejects missing or extra fields for a record kind.

        Ensures:
            - ValueError is raised when build_socket_record receives incomplete or extra fields.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ): build_socket_record( "socket.dropped", reason="closed" )
        with self.assertRaises( ValueError ): build_socket_record( "socket.dropped", reason="closed", held_seconds=4, token="x" )
        with self.assertRaises( ValueError ): build_socket_record( "socket.opened" )

    def test_a_record_holds_no_content( self ):
        """
        Verify build_socket_record rejects invalid field values and accepts valid records.

        Ensures:
            - build_socket_record raises ValueError for invalid reason, http_status, and pull values.
            - build_socket_record returns the expected dictionary for a valid socket.catch_up_failed record.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ): build_socket_record( "socket.dropped", reason="the server said a long sentence", held_seconds=4 )
        with self.assertRaises( ValueError ): build_socket_record( "socket.sign_in_refused", http_status="401 for service.account@lupin.deepily.ai" )
        with self.assertRaises( ValueError ): build_socket_record( "socket.catch_up_failed", pull="voice", http_status=None, attempt=1 )
        self.assertEqual( build_socket_record( "socket.catch_up_failed", pull="answers", http_status=None, attempt=2 ),
                          { "pull": "answers", "http_status": None, "attempt": 2 } )


class AnswersOwed( unittest.TestCase ):

    """
    Tests for fetching, filtering, formatting, and acknowledging owed answers.

    Covers request construction, response parsing, answer filtering, message building, cursor pagination, and acknowledgement handling for the answers-owed API.
    """
    def test_the_request_names_the_voice_the_identifier_and_the_cursor( self ):
        """
        Verify build_answers_request sets the endpoint, query parameters, and API key header.

        Ensures:
            - The returned URL targets the answers-owed endpoint with persona, session hash, limit, and cursor query parameters.
            - The API key is sent in the X-API-Key header and omitted from the URL.

        Raises:
            - AssertionError when the URL, query parameters, or headers do not match.
        """
        address, headers = build_answers_request( URL, "maria", PERSONA, "2026-11-06T13:03:05-05:00", KEY )
        self.assertTrue( address.startswith( "http://localhost:8000/api/notifications/answers-owed?" ) )
        self.assertEqual( read_query( address ), { "persona": "maria", "session_hash8": PERSONA, "limit": str( ANSWERS_LIMIT ), "since": "2026-11-06T13:03:05-05:00" } )
        self.assertEqual( headers, { "X-API-Key": KEY } ); self.assertNotIn( KEY, address )

    def test_the_first_run_sends_no_cursor( self ):
        """
        Verify that building an answers request with no cursor omits the since query parameter.

        Ensures:
            - Assertion passes when the request query string does not contain a since parameter.

        Raises:
            - AssertionError when the generated request URL includes a since query parameter.
        """
        self.assertNotIn( "since", read_query( build_answers_request( URL, "maria", PERSONA, None, KEY )[ 0 ] ) )

    def test_a_persona_with_no_voice_makes_no_request( self ):
        """
        Verify that build_answers_request rejects an empty or None voice name.

        Ensures:
            - ValueError is raised when the voice name is an empty string or None.

        Raises:
            - nothing
        """
        for name in ( "", None ):
            with self.assertRaises( ValueError ): build_answers_request( URL, name, PERSONA, None, KEY )

    def test_an_answer_is_its_list_and_an_empty_list_is_an_answer( self ):
        """
        Verify read_answers returns the answers list for empty and populated HTTP 200 payloads.

        Ensures:
            - An HTTP 200 payload with an empty answers list returns an empty list.
            - An HTTP 200 payload with one answer returns a single-element list.

        Raises:
            - AssertionError when read_answers returns an unexpected result.
        """
        self.assertEqual( read_answers( 200, { "status": "success", "answers": [] } ), [] )
        self.assertEqual( len( read_answers( 200, { "answers": [ make_answer() ] } ) ), 1 )

    def test_a_failed_request_is_none( self ):
        """
        Verify read_answers returns None for failed or malformed HTTP responses.

        Checks missing status, 400 and 500 errors, empty bodies, non-list answers, and list payloads.

        Ensures:
            - read_answers returns None for every invalid status and reply pair.

        Raises:
            - AssertionError when read_answers returns a non-None value.
        """
        for status, reply in ( ( None, None ), ( 500, { "detail": "x" } ), ( 400, None ), ( 200, None ), ( 200, { "answers": "many" } ), ( 200, [] ) ):
            self.assertIsNone( read_answers( status, reply ), ( status, reply ) )

    def test_only_an_answer_to_its_own_question_is_taken( self ):
        """
        Verify takes_answer accepts only answers to the persona's own question.

        Ensures:
            - An answer from the matching persona with a session hash is accepted.
            - An answer with a different asker is rejected.
            - An answer with a missing session hash is rejected.

        Raises:
            - AssertionError when takes_answer does not match the expected acceptance rules.
        """
        self.assertTrue( takes_answer( make_answer(), PERSONA ) )
        self.assertFalse( takes_answer( make_answer( asker=OTHER ), PERSONA ) )
        self.assertFalse( takes_answer( make_answer( session_hash8=None ), PERSONA ) )

    def test_an_item_without_a_question_an_answer_or_a_time_is_not_taken( self ):
        """
        Verify takes_answer rejects incomplete answers and non-mapping items.

        Ensures:
            - takes_answer returns False when id, question, response_value, or responded_at is None.
            - takes_answer returns False when given a plain string instead of an answer mapping.

        Raises:
            - AssertionError when takes_answer accepts an incomplete or non-mapping item.
        """
        for name in ( "id", "question", "response_value", "responded_at" ):
            self.assertFalse( takes_answer( make_answer( **{ name: None } ), PERSONA ), name )
        self.assertFalse( takes_answer( "yes", PERSONA ) )

    def test_the_message_holds_the_question_the_answer_and_lupins_time( self ):
        """
        Verify build_answer_message populates the question, answer, metadata, and timestamp.

        Ensures:
            - The returned message carries the expected kind, notification ID, question, and text.
            - The ticket ID, responder, urgency, channel, and session flag match the fixture.
            - The received_at timestamp equals the expected epoch seconds.

        Raises:
            - nothing
        """
        message = build_answer_message( make_answer(), PERSONA, EAST )
        self.assertEqual( ( message[ "kind" ], message[ "notification_id" ], message[ "question" ], message[ "text" ] ), ( "answer", ASK, "Delete the stale worktrees?", "yes" ) )
        self.assertEqual( ( message[ "ticket_id" ], message[ "answered_by" ], message[ "urgent" ], message[ "channel" ] ), ( "ask-3f2a9c1e", "human", False, None ) )
        self.assertEqual( message[ "received_at" ], 1793988185.0 )          # 2026-11-06 18:03:05 UTC
        self.assertEqual( message[ "raw" ][ "from_earlier_session" ], False )

    def test_an_answer_that_is_not_text_is_made_text( self ):
        """
        Verify that build_answer_message converts a non-string response value to text.

        Ensures:
            - The "text" field of the built answer message equals "True" for a boolean True value.

        Raises:
            - AssertionError when the "text" field does not equal "True".
        """
        self.assertEqual( build_answer_message( make_answer( response_value=True ), PERSONA, EAST )[ "text" ], "True" )

    def test_a_time_without_an_offset_is_read_as_local_time( self ):
        """
        Verify that a naive timestamp is interpreted in the caller's local timezone.

        Ensures:
            - An offset-free timestamp matching local time produces the same `received_at` as the default answer.
            - An offset-free timestamp shifted by five hours produces a different `received_at`.

        Raises:
            - AssertionError when `build_answer_message` does not treat a naive timestamp as local time.
        """
        self.assertEqual( build_answer_message( make_answer( responded_at="2026-11-06T13:03:05" ), PERSONA, EAST )[ "received_at" ],
                          build_answer_message( make_answer(), PERSONA, EAST )[ "received_at" ] )
        self.assertNotEqual( build_answer_message( make_answer( responded_at="2026-11-06T18:03:05" ), PERSONA, EAST )[ "received_at" ],
                             build_answer_message( make_answer(), PERSONA, EAST )[ "received_at" ] )

    def test_a_full_page_gives_the_next_cursor_and_a_short_one_none( self ):
        """
        Verify that get_next_cursor returns a cursor only for full pages with a final timestamp.

        Ensures:
            - A full page of answers returns the last answer's responded_at value.
            - Shorter pages, empty pages, and pages ending with a None timestamp return None.

        Raises:
            - nothing
        """
        page = [ make_answer( asker=OTHER, responded_at=f"2026-11-06T13:{minute % 60:02d}:00-05:00" ) for minute in range( ANSWERS_LIMIT ) ]
        self.assertEqual( get_next_cursor( page ), page[ -1 ][ "responded_at" ] )
        self.assertIsNone( get_next_cursor( page[ :-1 ] ) ); self.assertIsNone( get_next_cursor( [] ) )
        self.assertIsNone( get_next_cursor( page[ :-1 ] + [ make_answer( responded_at=None ) ] ) )

    def test_the_acknowledgement_carries_the_id_in_its_body( self ):
        """
        Verify the acknowledgement request puts the notification ID in the JSON body.

        Ensures:
            - `build_acknowledgement_request` targets the answers-owed acknowledgement endpoint with the notification ID in the body.
            - Request headers include `X-API-Key` and `Content-Type` set to `application/json`.

        Raises:
            - AssertionError when the request address, body, or headers do not match.
        """
        address, headers, body = build_acknowledgement_request( URL, ASK, KEY )
        self.assertEqual( ( address, body ), ( "http://localhost:8000/api/notifications/answers-owed/ack", { "notification_id": ASK } ) )
        self.assertEqual( headers, { "X-API-Key": KEY, "Content-Type": "application/json" } )

    def test_only_an_accepted_answer_is_an_acknowledgement( self ):
        """
        Verify that is_acknowledged accepts HTTP 200 and 204 and rejects other statuses.

        Ensures:
            - is_acknowledged returns True for status 200 with a success payload and for 204.
            - is_acknowledged returns False for None, 404, 422, 500, and True.

        Raises:
            - AssertionError when any acknowledgement check fails.
        """
        self.assertTrue( is_acknowledged( 200, { "status": "success" } ) ); self.assertTrue( is_acknowledged( 204, None ) )
        for status in ( None, 404, 422, 500, True ): self.assertFalse( is_acknowledged( status, None ), status )


class DirectMessages( unittest.TestCase ):

    """
    Tests direct-message catch-up request building, response parsing, and normalization.

    Covers request parameters, headers, and missing-cursor errors. Verifies response ordering, filtering, truncation detection, failure handling, and message field mapping.
    """
    def test_the_request_names_the_persona_the_cursor_and_lupins_most( self ):
        """
        Verify that build_direct_messages_request sets the path, query parameters, and header.

        Ensures:
            - Asserts that the request URL starts with the direct messages list endpoint.
            - Asserts that the query includes session_id, scope, since, and limit.
            - Asserts that the X-API-Key header matches the configured key.

        Raises:
            - AssertionError when the generated URL, query parameters, or headers do not match.
        """
        address, headers = build_direct_messages_request( URL, PERSONA, "2026-11-06T13:02:40-05:00", KEY )
        self.assertTrue( address.startswith( "http://localhost:8000/api/dm/list?" ) )
        self.assertEqual( read_query( address ), { "session_id": PERSONA, "scope": "session", "since": "2026-11-06T13:02:40-05:00", "limit": str( DIRECT_MESSAGES_LIMIT ) } )
        self.assertEqual( headers, { "X-API-Key": KEY } )

    def test_nothing_is_asked_before_the_ledger_holds_a_cursor( self ):
        """
        Verify that building a direct messages request without a cursor raises ValueError.

        Ensures:
            - `build_direct_messages_request` raises `ValueError` when the cursor argument is `None`.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ): build_direct_messages_request( URL, PERSONA, None, KEY )

    def test_the_messages_come_back_oldest_first( self ):
        """
        Verify read_direct_messages returns messages oldest-first without truncation.

        Ensures:
            - The returned message bodies are ordered from oldest to newest with the cut flag set to False.

        Raises:
            - AssertionError when the returned bodies or cut flag do not match the expected values.
        """
        items, cut = read_direct_messages( 200, { "count": 3, "messages": [ make_direct_message( 3 ), make_direct_message( 2 ), make_direct_message( 1 ) ] }, PERSONA, EAST )
        self.assertEqual( ( [ item[ "body" ] for item in items ], cut ), ( [ "message 1", "message 2", "message 3" ], False ) )

    def test_a_message_for_another_persona_or_without_a_body_is_left_out( self ):
        """
        Verify read_direct_messages skips wrong-recipient, empty-body, and non-mapping entries.

        Ensures:
            - Only the valid direct message addressed to the target persona is returned.

        Raises:
            - AssertionError when the returned message bodies do not match the expected list.
        """
        items, cut = read_direct_messages( 200, { "messages": [ make_direct_message( 1, to=OTHER ), make_direct_message( 2, body="" ), make_direct_message( 3 ), "x" ] }, PERSONA, EAST )
        self.assertEqual( [ item[ "body" ] for item in items ], [ "message 3" ] )

    def test_a_full_list_is_cut( self ):
        """
        Verify that read_direct_messages flags a full message list as truncated.

        Ensures:
            - A message list at the direct messages limit sets the second return element to True.
            - A message list with one fewer message sets the second return element to False.

        Raises:
            - nothing
        """
        full = [ make_direct_message( number ) for number in range( DIRECT_MESSAGES_LIMIT, 0, -1 ) ]
        self.assertTrue( read_direct_messages( 200, { "messages": full }, PERSONA, EAST )[ 1 ] )
        self.assertFalse( read_direct_messages( 200, { "messages": full[ 1: ] }, PERSONA, EAST )[ 1 ] )

    def test_a_failed_request_is_none_and_an_empty_list_is_not( self ):
        """
        Verify that read_direct_messages returns None on bad replies and a tuple on empty lists.

        Ensures:
            - read_direct_messages returns None for missing status, HTTP 400, or missing messages.
            - read_direct_messages returns ([], False) for HTTP 200 with an empty messages list.

        Raises:
            - AssertionError when any assertion fails.
        """
        for status, reply in ( ( None, None ), ( 400, { "detail": "x" } ), ( 200, None ), ( 200, { "messages": None } ) ):
            self.assertIsNone( read_direct_messages( status, reply, PERSONA, EAST ) )
        self.assertEqual( read_direct_messages( 200, { "messages": [] }, PERSONA, EAST ), ( [], False ) )

    def test_the_message_holds_its_sender_and_its_thread( self ):
        """
        Verify that a built direct message keeps its sender, thread, and notification ID.

        Ensures:
            - The built message matches the expected kind, text, sender fields, and thread ID.
            - The notification ID equals the message ID.

        Raises:
            - AssertionError when any direct message field does not match the expected value.
        """
        message = build_direct_message( make_direct_message( 1 ), PERSONA, EAST )
        self.assertEqual( ( message[ "kind" ], message[ "text" ], message[ "sender_name" ], message[ "sender_persona_id" ], message[ "thread_id" ] ),
                          ( "dm", "message 1", "sam", OTHER, "9c1d4b77" ) )
        self.assertEqual( message[ "notification_id" ], message[ "message_id" ] )

    def test_a_sender_without_an_identifier_has_none( self ):
        """
        Verify that build_direct_message sets sender_persona_id to None for a human sender.

        Ensures:
            - The built direct message has None for sender_persona_id when sender_id is "human".

        Raises:
            - AssertionError when sender_persona_id is not None.
        """
        self.assertIsNone( build_direct_message( make_direct_message( 1, sender_id="human" ), PERSONA, EAST )[ "sender_persona_id" ] )


class Retry( unittest.TestCase ):

    """
    Tests for retry backoff timing and attempt validation in get_retry_wait.

    Verifies that wait times double from one second up to a ten-second cap. Confirms that non-positive, non-integer, or boolean attempt counts raise ValueError.
    """
    def test_one_second_doubling_never_more_than_ten( self ):
        """
        Verify retry wait time doubles from one second and caps at ten seconds.

        Ensures:
            - get_retry_wait returns [1, 2, 4, 8, 10, 10, 10] for attempts 1 through 7.

        Raises:
            - AssertionError when get_retry_wait returns an unexpected wait sequence.
        """
        self.assertEqual( [ get_retry_wait( attempt ) for attempt in range( 1, 8 ) ], [ 1, 2, 4, 8, 10, 10, 10 ] )

    def test_attempts_count_from_one( self ):
        """
        Verify that get_retry_wait rejects non-positive and non-integer attempt values.

        Ensures:
            - get_retry_wait raises ValueError for 0, -1, 1.5, and True.

        Raises:
            - nothing
        """
        for attempt in ( 0, -1, 1.5, True ):
            with self.assertRaises( ValueError ): get_retry_wait( attempt )


if __name__ == "__main__":
    unittest.main()
