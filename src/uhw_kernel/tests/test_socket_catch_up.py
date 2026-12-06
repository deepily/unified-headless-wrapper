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
    item = { "id": ASK, "sender_id": f"agy.cli@lupin.deepily.ai#{asker}", "sender_persona": "maria", "session_hash8": asker,
             "question": "Delete the stale worktrees?", "title": "", "abstract": None, "response_value": "yes",
             "responded_at": "2026-11-06T13:03:05-05:00", "created_at": "2026-11-06T13:00:00-05:00", "job_id": None,
             "from_earlier_session": asker != PERSONA }
    item.update( changes )
    return item


def make_direct_message( number, to=PERSONA, **changes ):
    item = { "message_id": f"7f3e2c90-0000-4000-8000-{number:012d}", "thread_id": "9c1d4b77", "reply_to": None,
             "sender_id": f"service.account@lupin.deepily.ai#{OTHER}", "sender_persona": "sam", "sender_icon": None, "body": f"message {number}",
             "direction": "ai_to_ai", "state": "sent", "job_id": to, "recipient_session_hash8": to,
             "created_at": f"2026-11-06T13:{number % 60:02d}:00-05:00" }
    item.update( changes )
    return item


def read_query( address ):
    return { name: values[ 0 ] for name, values in parse_qs( urlsplit( address ).query ).items() }


class SocketRecords( unittest.TestCase ):

    def test_the_family_is_five_kinds( self ):
        self.assertEqual( sorted( SOCKET_FIELDS ), [ "socket.catch_up_failed", "socket.caught_up", "socket.connected", "socket.dropped", "socket.sign_in_refused" ] )

    def test_the_first_connect_is_info_and_a_connect_after_a_drop_a_notice( self ):
        self.assertEqual( get_socket_level( "socket.connected", build_socket_record( "socket.connected", attempt=1, down_seconds=None ) ), INFO )
        self.assertEqual( get_socket_level( "socket.connected", build_socket_record( "socket.connected", attempt=3, down_seconds=7.5 ) ), NOTICE )

    def test_a_drop_and_a_failed_request_are_notices_and_a_refusal_an_alert( self ):
        self.assertEqual( get_socket_level( "socket.dropped", {} ), NOTICE )
        self.assertEqual( get_socket_level( "socket.catch_up_failed", {} ), NOTICE )
        self.assertEqual( get_socket_level( "socket.sign_in_refused", { "http_status": 401 } ), ALERT )

    def test_a_catch_up_is_info_and_a_notice_when_the_list_was_cut( self ):
        whole = build_socket_record( "socket.caught_up", answers=1, direct_messages=2, queued=3, cut=False )
        self.assertEqual( ( list( whole ), get_socket_level( "socket.caught_up", whole ) ), ( [ "answers", "direct_messages", "queued", "cut" ], INFO ) )
        self.assertEqual( get_socket_level( "socket.caught_up", dict( whole, cut=True ) ), NOTICE )

    def test_another_kind_has_no_level_here( self ):
        with self.assertRaises( KeyError ): get_socket_level( "inbox.received", {} )

    def test_a_record_holds_exactly_its_kinds_fields( self ):
        with self.assertRaises( ValueError ): build_socket_record( "socket.dropped", reason="closed" )
        with self.assertRaises( ValueError ): build_socket_record( "socket.dropped", reason="closed", held_seconds=4, token="x" )
        with self.assertRaises( ValueError ): build_socket_record( "socket.opened" )

    def test_a_record_holds_no_content( self ):
        with self.assertRaises( ValueError ): build_socket_record( "socket.dropped", reason="the server said a long sentence", held_seconds=4 )
        with self.assertRaises( ValueError ): build_socket_record( "socket.sign_in_refused", http_status="401 for service.account@lupin.deepily.ai" )
        with self.assertRaises( ValueError ): build_socket_record( "socket.catch_up_failed", pull="voice", http_status=None, attempt=1 )
        self.assertEqual( build_socket_record( "socket.catch_up_failed", pull="answers", http_status=None, attempt=2 ),
                          { "pull": "answers", "http_status": None, "attempt": 2 } )


class AnswersOwed( unittest.TestCase ):

    def test_the_request_names_the_voice_the_identifier_and_the_cursor( self ):
        address, headers = build_answers_request( URL, "maria", PERSONA, "2026-11-06T13:03:05-05:00", KEY )
        self.assertTrue( address.startswith( "http://localhost:8000/api/notifications/answers-owed?" ) )
        self.assertEqual( read_query( address ), { "persona": "maria", "session_hash8": PERSONA, "limit": str( ANSWERS_LIMIT ), "since": "2026-11-06T13:03:05-05:00" } )
        self.assertEqual( headers, { "X-API-Key": KEY } ); self.assertNotIn( KEY, address )

    def test_the_first_run_sends_no_cursor( self ):
        self.assertNotIn( "since", read_query( build_answers_request( URL, "maria", PERSONA, None, KEY )[ 0 ] ) )

    def test_a_persona_with_no_voice_makes_no_request( self ):
        for name in ( "", None ):
            with self.assertRaises( ValueError ): build_answers_request( URL, name, PERSONA, None, KEY )

    def test_an_answer_is_its_list_and_an_empty_list_is_an_answer( self ):
        self.assertEqual( read_answers( 200, { "status": "success", "answers": [] } ), [] )
        self.assertEqual( len( read_answers( 200, { "answers": [ make_answer() ] } ) ), 1 )

    def test_a_failed_request_is_none( self ):
        for status, reply in ( ( None, None ), ( 500, { "detail": "x" } ), ( 400, None ), ( 200, None ), ( 200, { "answers": "many" } ), ( 200, [] ) ):
            self.assertIsNone( read_answers( status, reply ), ( status, reply ) )

    def test_only_an_answer_to_its_own_question_is_taken( self ):
        self.assertTrue( takes_answer( make_answer(), PERSONA ) )
        self.assertFalse( takes_answer( make_answer( asker=OTHER ), PERSONA ) )
        self.assertFalse( takes_answer( make_answer( session_hash8=None ), PERSONA ) )

    def test_an_item_without_a_question_an_answer_or_a_time_is_not_taken( self ):
        for name in ( "id", "question", "response_value", "responded_at" ):
            self.assertFalse( takes_answer( make_answer( **{ name: None } ), PERSONA ), name )
        self.assertFalse( takes_answer( "yes", PERSONA ) )

    def test_the_message_holds_the_question_the_answer_and_lupins_time( self ):
        message = build_answer_message( make_answer(), PERSONA, EAST )
        self.assertEqual( ( message[ "kind" ], message[ "notification_id" ], message[ "question" ], message[ "text" ] ), ( "answer", ASK, "Delete the stale worktrees?", "yes" ) )
        self.assertEqual( ( message[ "ticket_id" ], message[ "answered_by" ], message[ "urgent" ], message[ "channel" ] ), ( "ask-3f2a9c1e", "human", False, None ) )
        self.assertEqual( message[ "received_at" ], 1793988185.0 )          # 2026-11-06 18:03:05 UTC
        self.assertEqual( message[ "raw" ][ "from_earlier_session" ], False )

    def test_an_answer_that_is_not_text_is_made_text( self ):
        self.assertEqual( build_answer_message( make_answer( response_value=True ), PERSONA, EAST )[ "text" ], "True" )

    def test_a_time_without_an_offset_is_read_as_local_time( self ):
        self.assertEqual( build_answer_message( make_answer( responded_at="2026-11-06T13:03:05" ), PERSONA, EAST )[ "received_at" ],
                          build_answer_message( make_answer(), PERSONA, EAST )[ "received_at" ] )
        self.assertNotEqual( build_answer_message( make_answer( responded_at="2026-11-06T18:03:05" ), PERSONA, EAST )[ "received_at" ],
                             build_answer_message( make_answer(), PERSONA, EAST )[ "received_at" ] )

    def test_a_full_page_gives_the_next_cursor_and_a_short_one_none( self ):
        page = [ make_answer( asker=OTHER, responded_at=f"2026-11-06T13:{minute % 60:02d}:00-05:00" ) for minute in range( ANSWERS_LIMIT ) ]
        self.assertEqual( get_next_cursor( page ), page[ -1 ][ "responded_at" ] )
        self.assertIsNone( get_next_cursor( page[ :-1 ] ) ); self.assertIsNone( get_next_cursor( [] ) )
        self.assertIsNone( get_next_cursor( page[ :-1 ] + [ make_answer( responded_at=None ) ] ) )

    def test_the_acknowledgement_carries_the_id_in_its_body( self ):
        address, headers, body = build_acknowledgement_request( URL, ASK, KEY )
        self.assertEqual( ( address, body ), ( "http://localhost:8000/api/notifications/answers-owed/ack", { "notification_id": ASK } ) )
        self.assertEqual( headers, { "X-API-Key": KEY, "Content-Type": "application/json" } )

    def test_only_an_accepted_answer_is_an_acknowledgement( self ):
        self.assertTrue( is_acknowledged( 200, { "status": "success" } ) ); self.assertTrue( is_acknowledged( 204, None ) )
        for status in ( None, 404, 422, 500, True ): self.assertFalse( is_acknowledged( status, None ), status )


class DirectMessages( unittest.TestCase ):

    def test_the_request_names_the_persona_the_cursor_and_lupins_most( self ):
        address, headers = build_direct_messages_request( URL, PERSONA, "2026-11-06T13:02:40-05:00", KEY )
        self.assertTrue( address.startswith( "http://localhost:8000/api/dm/list?" ) )
        self.assertEqual( read_query( address ), { "session_id": PERSONA, "scope": "session", "since": "2026-11-06T13:02:40-05:00", "limit": str( DIRECT_MESSAGES_LIMIT ) } )
        self.assertEqual( headers, { "X-API-Key": KEY } )

    def test_nothing_is_asked_before_the_ledger_holds_a_cursor( self ):
        with self.assertRaises( ValueError ): build_direct_messages_request( URL, PERSONA, None, KEY )

    def test_the_messages_come_back_oldest_first( self ):
        items, cut = read_direct_messages( 200, { "count": 3, "messages": [ make_direct_message( 3 ), make_direct_message( 2 ), make_direct_message( 1 ) ] }, PERSONA, EAST )
        self.assertEqual( ( [ item[ "body" ] for item in items ], cut ), ( [ "message 1", "message 2", "message 3" ], False ) )

    def test_a_message_for_another_persona_or_without_a_body_is_left_out( self ):
        items, cut = read_direct_messages( 200, { "messages": [ make_direct_message( 1, to=OTHER ), make_direct_message( 2, body="" ), make_direct_message( 3 ), "x" ] }, PERSONA, EAST )
        self.assertEqual( [ item[ "body" ] for item in items ], [ "message 3" ] )

    def test_a_full_list_is_cut( self ):
        full = [ make_direct_message( number ) for number in range( DIRECT_MESSAGES_LIMIT, 0, -1 ) ]
        self.assertTrue( read_direct_messages( 200, { "messages": full }, PERSONA, EAST )[ 1 ] )
        self.assertFalse( read_direct_messages( 200, { "messages": full[ 1: ] }, PERSONA, EAST )[ 1 ] )

    def test_a_failed_request_is_none_and_an_empty_list_is_not( self ):
        for status, reply in ( ( None, None ), ( 400, { "detail": "x" } ), ( 200, None ), ( 200, { "messages": None } ) ):
            self.assertIsNone( read_direct_messages( status, reply, PERSONA, EAST ) )
        self.assertEqual( read_direct_messages( 200, { "messages": [] }, PERSONA, EAST ), ( [], False ) )

    def test_the_message_holds_its_sender_and_its_thread( self ):
        message = build_direct_message( make_direct_message( 1 ), PERSONA, EAST )
        self.assertEqual( ( message[ "kind" ], message[ "text" ], message[ "sender_name" ], message[ "sender_persona_id" ], message[ "thread_id" ] ),
                          ( "dm", "message 1", "sam", OTHER, "9c1d4b77" ) )
        self.assertEqual( message[ "notification_id" ], message[ "message_id" ] )

    def test_a_sender_without_an_identifier_has_none( self ):
        self.assertIsNone( build_direct_message( make_direct_message( 1, sender_id="human" ), PERSONA, EAST )[ "sender_persona_id" ] )


class Retry( unittest.TestCase ):

    def test_one_second_doubling_never_more_than_ten( self ):
        self.assertEqual( [ get_retry_wait( attempt ) for attempt in range( 1, 8 ) ], [ 1, 2, 4, 8, 10, 10, 10 ] )

    def test_attempts_count_from_one( self ):
        for attempt in ( 0, -1, 1.5, True ):
            with self.assertRaises( ValueError ): get_retry_wait( attempt )


if __name__ == "__main__":
    unittest.main()
