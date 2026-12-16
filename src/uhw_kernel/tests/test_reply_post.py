"""
Tests for reply query construction, request formatting, and Lupin response parsing.

Covers `build_reply_query`, `build_reply_request`, and `read_answer` in `uhw_kernel.reply_post`. Verifies field ordering, input validation, header placement, and status handling for Lupin responses.
"""
# Changes from the reference (voice-out spec, row 176), ruled by María on 2026-12-02 and owed to planning as a conflict with
# Naming-1: the two senders of the Claude engine are written in two pieces, as test_naming.py does; Lupin's listener words are
# built from `lupin_compat.LISTENER_PREFIX`, the one place the prefix is written.
import unittest
from urllib.parse import parse_qsl, urlsplit

from uhw_kernel.lupin_compat import LISTENER_PREFIX
from uhw_kernel.reply_post import KEY_HEADER, REPLY_FIELDS, build_reply_query, build_reply_request, read_answer

OWNER   = "rick@example.org"
PERSONA = "3f9a1c2e"
SENDER  = "agy@lupin.deepily.ai#3f9a1c2e"
SPOKEN  = "The build is green. Two tests were added."
LISTENER_PATH = LISTENER_PREFIX.rstrip( "-" )      # the path Lupin names: the prefix without its last hyphen
ABOUT   = "Details.\n\n[Open: note.md](/app/docs?path=lupin/io/tmp/note.md)"

class TheFieldsOfAReply( unittest.TestCase ):

    """
    Verify the fields and validation rules of build_reply_query.

    Checks that reply queries contain only the seven expected fields in order. Covers field values, empty abstracts, and ValueError rejections for malformed inputs.
    """
    def test_a_reply_carries_the_seven_fields_in_order_and_no_other( self ):
        """
        Verify that build_reply_query returns the seven expected reply fields in order.

        Ensures:
            - The returned dictionary keys match the expected seven-field tuple order.
            - The dictionary values match the passed arguments and fixed priority and type fields.

        Raises:
            - AssertionError when the query keys, order, or values differ from the expected mapping.
        """
        query = build_reply_query( SPOKEN, ABOUT, PERSONA, SENDER, OWNER )
        self.assertEqual( tuple( query ), REPLY_FIELDS )
        self.assertEqual( query, { "message": SPOKEN, "abstract": ABOUT, "job_id": PERSONA, "priority": "high", "type": "task",
                                   "target_user": OWNER, "sender_id": SENDER } )

    def test_the_kind_travels_as_type_and_never_as_notification_type( self ):
        """
        Verify that build_reply_query sets type to task and omits notification_type.

        Ensures:
            - query["type"] equals "task".
            - "notification_type" is absent from query.

        Raises:
            - AssertionError when type is not "task" or notification_type is present.
        """
        query = build_reply_query( SPOKEN, ABOUT, PERSONA, SENDER, OWNER )
        self.assertEqual( query[ "type" ], "task" )
        self.assertNotIn( "notification_type", query )

    def test_no_payload_and_no_title_are_sent( self ):
        """
        Verify that build_reply_query omits payload, title, and other excluded keys.

        Ensures:
            - The returned query omits payload, title, direction, idempotency_key, and suppress_ding.

        Raises:
            - AssertionError when any excluded key is present in the returned query.
        """
        query = build_reply_query( SPOKEN, ABOUT, PERSONA, SENDER, OWNER )
        for name in ( "payload", "title", "direction", "idempotency_key", "suppress_ding" ): self.assertNotIn( name, query )

    def test_the_job_stamp_is_the_persona_identifier( self ):
        """
        Verify that build_reply_query sets the job_id field to the persona identifier.

        Ensures:
            - The job_id value in the returned query matches the persona argument.

        Raises:
            - AssertionError when the job_id value does not match the persona argument.
        """
        self.assertEqual( build_reply_query( SPOKEN, ABOUT, PERSONA, SENDER, OWNER )[ "job_id" ], PERSONA )

    def test_a_reply_with_no_abstract_sends_it_empty( self ):
        """
        Verify that build_reply_query preserves an empty abstract string.

        Ensures:
            - Asserts that the abstract field is an empty string when no abstract is supplied.

        Raises:
            - AssertionError when the returned abstract field is not an empty string.
        """
        self.assertEqual( build_reply_query( SPOKEN, "", PERSONA, SENDER, OWNER )[ "abstract" ], "" )

    def test_a_sender_of_any_engine_in_the_ruled_form_is_taken( self ):
        """
        Verify build_reply_query preserves valid sender IDs across different engine prefixes.

        Ensures:
            - Each tested sender ID is returned unchanged under the sender_id key.

        Raises:
            - AssertionError when a returned sender_id does not match the input sender.
        """
        for sender in ( "agy@lupin.deepily.ai#3f9a1c2e", "jetski@lookml.deepily.ai#3f9a1c2e", "claude" + ".code@unified-headless-wrapper.deepily.ai#3f9a1c2e" ):
            self.assertEqual( build_reply_query( SPOKEN, ABOUT, PERSONA, sender, OWNER )[ "sender_id" ], sender )

    def test_a_sender_out_of_form_is_refused( self ):
        """
        Verify that build_reply_query rejects malformed sender identifiers with ValueError.

        Checks None, empty strings, missing or malformed hash suffixes, uppercase hashes, wrong domains, leading whitespace, and missing usernames.

        Ensures:
            - Each malformed sender value raises ValueError from build_reply_query.

        Raises:
            - nothing
        """
        for sender in ( None, "", "agy@lupin.deepily.ai", "claude" + ".code@unknown.deepily.ai", "agy@lupin.example.org#3f9a1c2e", "agy@lupin.deepily.ai#3F9A1C2E",
                        "agy@lupin.deepily.ai#3f9a1c2", " agy@lupin.deepily.ai#3f9a1c2e", "@lupin.deepily.ai#3f9a1c2e" ):
            with self.assertRaises( ValueError, msg=sender ): build_reply_query( SPOKEN, ABOUT, PERSONA, sender, OWNER )

    def test_a_sender_of_another_persona_is_refused( self ):
        """
        Verify build_reply_query rejects a sender belonging to a different persona.

        Ensures:
            - A ValueError is raised when the sender does not end with the persona identifier.
            - The exception message states that the sender must end with the persona identifier.

        Raises:
            - nothing
        """
        with self.assertRaises( ValueError ) as refusal: build_reply_query( SPOKEN, ABOUT, PERSONA, "agy@lupin.deepily.ai#00000000", OWNER )
        self.assertIn( "ends with the persona's identifier", str( refusal.exception ) )

    def test_a_persona_identifier_out_of_form_is_refused( self ):
        """
        Verify that build_reply_query rejects malformed persona identifiers.

        Checks None, empty strings, wrong lengths, uppercase hex, non-hex characters, and non-strings.

        Ensures:
            - Every malformed persona identifier causes build_reply_query to raise ValueError.

        Raises:
            - nothing
        """
        for persona in ( None, "", "3f9a1c2", "3F9A1C2E", "3f9a1c2e0", "zzzzzzzz", 12345678 ):
            with self.assertRaises( ValueError, msg=persona ): build_reply_query( SPOKEN, ABOUT, persona, SENDER, OWNER )

    def test_a_blank_message_or_owner_address_is_refused( self ):
        """
        Verify build_reply_query raises ValueError for blank or None message or owner.

        Ensures:
            - Each empty, whitespace-only, or None message or owner raises ValueError.

        Raises:
            - nothing
        """
        for message, owner in ( ( "", OWNER ), ( "   ", OWNER ), ( None, OWNER ), ( SPOKEN, "" ), ( SPOKEN, None ), ( SPOKEN, "  " ) ):
            with self.assertRaises( ValueError ): build_reply_query( message, ABOUT, PERSONA, SENDER, owner )

    def test_an_abstract_that_is_not_text_is_refused( self ):
        """
        Verify build_reply_query raises ValueError for non-string abstract values.

        Ensures:
            - Passing None, an integer, or a list as abstract raises ValueError.

        Raises:
            - AssertionError when build_reply_query does not raise ValueError.
        """
        for abstract in ( None, 7, [ "a" ] ):
            with self.assertRaises( ValueError ): build_reply_query( SPOKEN, abstract, PERSONA, SENDER, OWNER )

class TheRequest( unittest.TestCase ):

    """
    Tests how build_reply_request encodes reply fields and the API key.

    Verifies that reply fields appear in the /api/notify query string, including empty abstracts, while the secret key travels only in its header.
    """
    def test_every_field_travels_in_the_query_string_and_the_key_in_its_header( self ):
        """
        Verify that build_reply_request puts fields in the URL query and the key in headers.

        Ensures:
            - The request targets /api/notify with all fields encoded in the query string.
            - The secret key appears in the key header and is absent from the URL.

        Raises:
            - AssertionError when the request URL, query parameters, or headers do not match.
        """
        address, headers = build_reply_request( "http://localhost:8000/", SPOKEN, ABOUT, PERSONA, SENDER, OWNER, "secret" )
        parts = urlsplit( address )
        self.assertEqual( ( parts.scheme, parts.netloc, parts.path ), ( "http", "localhost:8000", "/api/notify" ) )
        self.assertEqual( dict( parse_qsl( parts.query, keep_blank_values=True ) ), build_reply_query( SPOKEN, ABOUT, PERSONA, SENDER, OWNER ) )
        self.assertEqual( headers, { KEY_HEADER: "secret" } )
        self.assertNotIn( "secret", address )

    def test_an_empty_abstract_still_travels( self ):
        """
        Verify that an empty abstract stays in the built reply request query string.

        Ensures:
            - The query string of the returned URL contains an abstract parameter with an empty value.

        Raises:
            - AssertionError when the abstract query parameter is missing or non-empty.
        """
        address, _ = build_reply_request( "http://localhost:8000", SPOKEN, "", PERSONA, SENDER, OWNER, "secret" )
        self.assertIn( ( "abstract", "" ), parse_qsl( urlsplit( address ).query, keep_blank_values=True ) )

class WhatIsWrittenDownOfLupinsAnswer( unittest.TestCase ):

    """
    Verify how read_answer extracts notification_id, delivered, and delivery_path.

    Covers 2xx responses, non-2xx statuses, non-mapping payloads, and invalid field types. Confirms that extra keys are dropped and invalid values become None.
    """
    ROW      = "0b5c1d0e-7a41-4c0e-9a55-2f6f3f1f9a10"
    QUEUED   = { "status": "queued", "delivered": True, "delivery_path": "queue", "connection_count": 2, "notification_id": ROW }
    LISTENER = { "status": "delivered_via_listener", "delivered": True, "delivery_path": LISTENER_PATH, "listener_session": LISTENER_PREFIX + "3f9a1c2e", "notification_id": ROW }
    NOBODY   = { "status": "user_not_available", "delivered": False, "delivery_path": None, "connection_count": 0, "notification_id": ROW }
    NOTHING  = { "notification_id": None, "delivered": None, "delivery_path": None, "connection_count": None }

    def test_the_words_are_written_as_lupin_gave_them( self ):
        """
        Verify read_answer parses queued, listener, and undelivered HTTP 200 payloads.

        Ensures:
            - Each HTTP 200 fixture decodes to the expected notification_id, delivered flag, and delivery_path.

        Raises:
            - AssertionError when read_answer returns a different mapping for any fixture.
        """
        self.assertEqual( read_answer( 200, self.QUEUED ),   { "notification_id": self.ROW, "delivered": True,  "delivery_path": "queue", "connection_count": 2 } )
        self.assertEqual( read_answer( 200, self.LISTENER ), { "notification_id": self.ROW, "delivered": True,  "delivery_path": LISTENER_PATH, "connection_count": None } )
        self.assertEqual( read_answer( 200, self.NOBODY ),   { "notification_id": self.ROW, "delivered": False, "delivery_path": None, "connection_count": 0 } )

    def test_nothing_is_concluded_from_the_path( self ):
        """
        Assert that read_answer marks a 200 response to self.LISTENER as delivered.

        Ensures:
            - read_answer(200, self.LISTENER)["delivered"] is True.

        Raises:
            - AssertionError when the delivered flag is not True.
        """
        self.assertIs( read_answer( 200, self.LISTENER )[ "delivered" ], True )

    def test_an_answer_with_no_id_leaves_it_null( self ):
        """
        Verify read_answer sets notification_id to None when missing or invalid.

        Ensures:
            - Asserts a response without notification_id parses with notification_id set to None.
            - Asserts None, empty string, integer, and list values for notification_id parse as None.

        Raises:
            - AssertionError when read_answer does not normalize a missing or invalid notification_id to None.
        """
        older = { "status": "queued", "delivered": True, "delivery_path": "queue" }
        self.assertEqual( read_answer( 200, older ), { "notification_id": None, "delivered": True, "delivery_path": "queue", "connection_count": None } )
        for value in ( None, "", 7, [ "a" ] ):
            self.assertIsNone( read_answer( 200, { **older, "notification_id": value } )[ "notification_id" ], value )

    def test_an_answer_that_is_not_from_200_to_299_gives_no_word( self ):
        """
        Verify `read_answer` returns `self.NOTHING` for statuses outside 200 to 299.

        Checks non-2xx integers, `None`, `True`, and the string `"200"` with `self.QUEUED`.

        Ensures:
            - Each tested status yields `self.NOTHING` from `read_answer`.

        Raises:
            - AssertionError when `read_answer` returns a value other than `self.NOTHING`.
        """
        for status in ( None, 199, 300, 400, 404, 422, 429, 500, True, "200" ):
            self.assertEqual( read_answer( status, self.QUEUED ), self.NOTHING, status )

    def test_a_reply_that_cannot_be_read_gives_no_word( self ):
        """
        Verify that unreadable replies cause read_answer to return self.NOTHING.

        Checks None, a string, a list, and an integer with status code 200.

        Ensures:
            - read_answer returns self.NOTHING for each tested reply.

        Raises:
            - AssertionError when read_answer returns any other value.
        """
        for reply in ( None, "delivered", [ True ], 7 ):
            self.assertEqual( read_answer( 200, reply ), self.NOTHING )

    def test_a_word_of_the_wrong_type_is_not_written( self ):
        """
        Verify that read_answer rejects response payloads with wrong field types.

        Ensures:
            - A 200 response with string or integer delivered values returns the nothing sentinel.
            - A 200 response with an integer delivery_path or a queued status returns the nothing sentinel.

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertEqual( read_answer( 200, { "delivered": "true", "delivery_path": 3 } ), self.NOTHING )
        self.assertEqual( read_answer( 200, { "delivered": 1 } ),                          self.NOTHING )
        for value in ( True, "2", 2.0 ):
            self.assertEqual( read_answer( 200, { "connection_count": value } ),            self.NOTHING, value )
        self.assertEqual( read_answer( 200, { "status": "queued" } ),                      self.NOTHING )

    def test_only_the_three_words_are_kept( self ):
        """
        Verify that read_answer returns only the four expected keys.

        Ensures:
            - The keys from read_answer(200, self.LISTENER) are notification_id, delivered, delivery_path, and connection_count.

        Raises:
            - AssertionError when the returned keys differ from the expected three.
        """
        self.assertEqual( set( read_answer( 200, self.LISTENER ) ), { "notification_id", "delivered", "delivery_path", "connection_count" } )

if __name__ == "__main__":
    unittest.main()
