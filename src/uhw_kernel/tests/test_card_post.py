"""Tests for card_post.py: the card of row 114, as Lupin's `/api/notify` takes it."""
import os
import tempfile
import unittest
from urllib.parse import parse_qsl, urlsplit

from uhw_kernel.card_post import ( CARD_FIELDS, KERNEL_SENDER, KEY_HEADER, LUPIN_OWNER_FILE, build_card_query, build_card_request,
                        is_posted, read_owner_address, silence_card )

ALERT = { "message": "Ada did not start: its engine refused the launch.", "priority": "high", "type": "alert" }
OWNER = "owner@example.org"

def write_owner_file( text ):
    """
    Write text to a persistent temporary .address file and return its path.

    Requires:
        - text is a string.

    Ensures:
        - Creates a UTF-8 file with a .address suffix that remains on disk after closing.
        - Returns the path to the created file.

    Raises:
        - OSError when the temporary file cannot be created or written.
    """
    handle = tempfile.NamedTemporaryFile( "w", suffix=".address", delete=False, encoding="utf-8" )
    handle.write( text ); handle.close()
    return handle.name

class TestWhomTheCardIsFor( unittest.TestCase ):

    """
    Tests reading and validating the owner address from the owner file.

    Covers trimming whitespace and byte order marks, loose address checks, and tilde expansion. Verifies that missing, invalid, or relative paths and malformed files raise ValueError prefixed with the setting name.
    """
    def read( self, text ):
        """
        Write text to a temporary owner file and return the parsed owner address.

        Ensures:
            - Schedules removal of the temporary file during test cleanup.
            - Returns the result of read_owner_address for the written file.

        Raises:
            - nothing
        """
        path = write_owner_file( text )
        self.addCleanup( os.remove, path )
        return read_owner_address( path )

    def test_the_file_holds_one_address( self ):
        """
        Verify that reading the owner address returns the owner address.

        Ensures:
            - The assertion passes when reading the owner address returns the owner address.

        Raises:
            - AssertionError when the read value differs from the owner address.
        """
        self.assertEqual( self.read( OWNER ), OWNER )

    def test_white_space_and_a_byte_order_mark_around_it_are_removed( self ):
        """
        Verify that reading strips a leading byte order mark and surrounding whitespace.

        Ensures:
            - The reader returns the owner value without the leading byte order mark or whitespace.

        Raises:
            - AssertionError when the returned value differs from the expected owner value.
        """
        self.assertEqual( self.read( "\ufeff  " + OWNER + "\n\n" ), OWNER )

    def test_a_file_that_does_not_hold_one_address_is_refused_by_its_path_and_never_by_its_content( self ):
        """
        Verify read_owner_address rejects invalid owner files with a path-only message.

        Ensures:
            - Each empty, malformed, or multi-line owner file causes read_owner_address to raise ValueError.
            - Each error message includes the file path and omits the file content.
            - Each temporary owner file is scheduled for removal via addCleanup.

        Raises:
            - nothing
        """
        for text in ( "", "\n", "owner", "@example.org", "owner@", "a@b@c", OWNER + "\nother@example.org", "own er@example.org" ):
            path = write_owner_file( text )
            self.addCleanup( os.remove, path )
            with self.assertRaises( ValueError ) as caught: read_owner_address( path )
            self.assertEqual( str( caught.exception ), f"{LUPIN_OWNER_FILE}: {path} does not hold one address" )

    def test_a_missing_file_is_refused_by_the_setting_and_the_path( self ):
        """
        Verify read_owner_address rejects a missing file with the setting name and path.

        Ensures:
            - read_owner_address raises ValueError naming the setting, path, and FileNotFoundError.

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( ValueError, r"^kernel lupin owner file: cannot read /no/such/folder/owner: FileNotFoundError$" ):
            read_owner_address( "/no/such/folder/owner" )

    def test_a_folder_in_the_files_place_is_refused_in_the_same_form( self ):
        """
        Verify read_owner_address rejects a directory path with a formatted ValueError.

        Ensures:
            - Passing a temporary directory to read_owner_address raises ValueError matching the IsADirectoryError message format.
            - The temporary directory is removed during test cleanup.

        Raises:
            - nothing
        """
        folder = tempfile.mkdtemp()
        self.addCleanup( os.rmdir, folder )
        with self.assertRaisesRegex( ValueError, "^kernel lupin owner file: cannot read " + folder + ": IsADirectoryError$" ):
            read_owner_address( folder )

    def test_every_refusal_of_the_owner_file_opens_with_the_settings_name( self ):
        """
        Verify each owner-file refusal error starts with the owner-file setting name.

        Checks empty, relative, missing, and blank-file inputs against `read_owner_address`.

        Ensures:
            - Each invalid owner-file path raises ValueError prefixed with the setting name.
            - The temporary empty owner file is removed during test cleanup.

        Raises:
            - AssertionError when an invalid path succeeds or omits the setting prefix.
        """
        empty = write_owner_file( "" )
        self.addCleanup( os.remove, empty )
        for path in ( "", "relative/owner", "/no/such/folder/owner", empty ):
            with self.assertRaises( ValueError ) as caught: read_owner_address( path )
            self.assertTrue( str( caught.exception ).startswith( LUPIN_OWNER_FILE + ": " ), str( caught.exception ) )

    def test_the_check_of_the_address_is_loose( self ):
        """
        Verify that address reading accepts loose formats unchanged.

        Ensures:
            - `self.read` returns short, mixed-case, and angle-bracketed addresses unchanged.

        Raises:
            - AssertionError when `self.read` alters or rejects a loose address.
        """
        for text in ( "a@b", "Owner@Example.ORG", "<owner@example.org>" ): self.assertEqual( self.read( text ), text )

    def test_a_blank_path_and_a_path_that_is_not_full_are_refused_by_the_setting( self ):
        """
        Verify read_owner_address rejects blank, None, and relative paths with ValueError.

        Ensures:
            - read_owner_address raises ValueError for empty, whitespace-only, None, and relative paths.

        Raises:
            - nothing
        """
        for path in ( "", "   ", None ):
            with self.assertRaisesRegex( ValueError, r"^kernel lupin owner file: blank: the owner file's path is required$" ): read_owner_address( path )
        with self.assertRaisesRegex( ValueError, r"^kernel lupin owner file: not a full path once `~` is expanded: 'relative/owner'$" ):
            read_owner_address( "relative/owner" )

    def test_a_leading_tilde_is_the_home_folder( self ):
        """
        Verify that read_owner_address expands a leading tilde to the user's home directory.

        Requires:
            - The file ~/no-such-owner-file does not exist.

        Ensures:
            - Asserts that read_owner_address raises ValueError naming the expanded home path and FileNotFoundError.

        Raises:
            - AssertionError when read_owner_address does not raise a matching ValueError.
        """
        with self.assertRaisesRegex( ValueError, "^kernel lupin owner file: cannot read " + os.path.expanduser( "~" ) + "/no-such-owner-file: FileNotFoundError$" ):
            read_owner_address( "~/no-such-owner-file" )

class TestWhatTheCardCarries( unittest.TestCase ):

    """
    Verify card query fields, sender identity, and input validation.

    Checks that build_card_query emits the five expected fields in order and omits extra keys. Verifies the kernel sender identity and rejects missing, extra, blank, or non-text fields and owner addresses.
    """
    def test_five_fields_in_order_and_no_other( self ):
        """
        Verify that build_card_query returns the five expected fields in exact order.

        Ensures:
            - The query dictionary contains only message, priority, type, target_user, and sender_id in that order.
            - Each field matches the expected value for the test alert and owner.

        Raises:
            - AssertionError when the returned items differ in keys, values, or order.
        """
        self.assertEqual( list( build_card_query( ALERT, OWNER ).items() ),
                          [ ( "message", ALERT[ "message" ] ), ( "priority", "high" ), ( "type", "alert" ), ( "target_user", OWNER ), ( "sender_id", KERNEL_SENDER ) ] )

    def test_the_sender_is_the_kernels_own_name_and_names_no_engine_and_no_session( self ):
        """
        Verify that the kernel sender constant holds the bare kernel address.

        Ensures:
            - The kernel sender constant equals "kernel@lupin.deepily.ai".
            - The kernel sender constant contains no "#" character.

        Raises:
            - AssertionError when the constant differs from "kernel@lupin.deepily.ai" or contains "#".
        """
        self.assertEqual( KERNEL_SENDER, "kernel@lupin.deepily.ai" )
        self.assertNotIn( "#", KERNEL_SENDER )

    def test_no_title_no_payload_no_job( self ):
        """
        Verify build_card_query omits optional fields when only alert and owner are passed.

        Ensures:
            - The returned query omits title, payload, job_id, abstract, suppress_ding, idempotency_key, and direction.

        Raises:
            - AssertionError when any optional field is present in the query.
        """
        query = build_card_query( ALERT, OWNER )
        for field in ( "title", "payload", "job_id", "abstract", "suppress_ding", "idempotency_key", "direction" ): self.assertNotIn( field, query )

    def test_a_card_with_a_field_missing_or_added_is_refused( self ):
        """
        Verify build_card_query rejects cards with missing or extra fields.

        Ensures:
            - build_card_query raises ValueError when a required field is missing.
            - build_card_query raises ValueError when an unexpected field is present.
            - Each error message lists the expected fields and the actual fields.

        Raises:
            - nothing
        """
        with self.assertRaisesRegex( ValueError, "^a card holds message, priority, type, not message, priority$" ):
            build_card_query( { "message": "x", "priority": "high" }, OWNER )
        with self.assertRaisesRegex( ValueError, "^a card holds message, priority, type, not message, priority, title, type$" ):
            build_card_query( { **ALERT, "title": "Alert" }, OWNER )

    def test_a_blank_field_and_a_field_that_is_not_text_are_refused( self ):
        """
        Verify that build_card_query rejects blank and non-text values for every card field.

        Ensures:
            - Each card field fails with ValueError when given an empty string, whitespace, None, or an integer.
            - The error message identifies the offending field and states that it must be non-blank text.

        Raises:
            - nothing
        """
        for field in CARD_FIELDS:
            for value in ( "", "  ", None, 3 ):
                with self.assertRaisesRegex( ValueError, f"^a card's {field} is a text that is not blank$" ):
                    build_card_query( { **ALERT, field: value }, OWNER )

    def test_a_card_with_no_owner_address_is_refused_before_anything_is_sent( self ):
        """
        Verify that missing, blank, or non-string target_user values are rejected.

        Ensures:
            - build_card_query raises ValueError for None, empty, whitespace, and integer addresses.
            - build_card_request raises ValueError for the same invalid addresses.

        Raises:
            - nothing
        """
        for address in ( None, "", "   ", 7 ):
            with self.assertRaisesRegex( ValueError, "^a card's target_user is a text that is not blank$" ):
                build_card_query( ALERT, address )
            with self.assertRaisesRegex( ValueError, "^a card's target_user is a text that is not blank$" ):
                build_card_request( "http://localhost:8000", ALERT, address, "k" )

class TestTheRequest( unittest.TestCase ):

    """
    Tests URL and header construction in build_card_request.

    Verifies that card fields are encoded in the query string and the key stays in headers. Also checks trailing-slash normalization and special-character escaping in messages.
    """
    def test_the_fields_travel_in_the_query_string_and_the_key_in_its_header( self ):
        """
        Verify that build_card_request puts fields in the query string and the key in a header.

        Ensures:
            - The request URL targets `/api/notify` with query parameters matching `build_card_query`.
            - The request headers contain `KEY_HEADER` mapped to the supplied key.
            - The supplied key does not appear anywhere in the request URL.

        Raises:
            - AssertionError when any URL, query parameter, or header assertion fails.
        """
        address, headers = build_card_request( "http://localhost:8000", ALERT, OWNER, "the-key" )
        parts = urlsplit( address )
        self.assertEqual( ( parts.scheme, parts.netloc, parts.path ), ( "http", "localhost:8000", "/api/notify" ) )
        self.assertEqual( dict( parse_qsl( parts.query ) ), build_card_query( ALERT, OWNER ) )
        self.assertEqual( headers, { KEY_HEADER: "the-key" } )
        self.assertNotIn( "the-key", address )

    def test_a_sentence_with_quotes_and_an_ampersand_survives_the_address_line( self ):
        """
        Verify that quotes and an ampersand survive URL query encoding in the request address.

        Ensures:
            - The decoded message query parameter matches the original card message.
            - The /api/notify path appears once without a double slash after the port.

        Raises:
            - AssertionError when the encoded message, path count, or slash normalization fails.
        """
        card = { **ALERT, "message": 'Ada did not start. The engine said: "model & mode not found".' }
        address, _ = build_card_request( "http://localhost:8000/", card, OWNER, "k" )
        self.assertEqual( dict( parse_qsl( urlsplit( address ).query ) )[ "message" ], card[ "message" ] )
        self.assertEqual( address.count( "/api/notify" ), 1 )
        self.assertNotIn( "8000//", address )

class TestWhatCountsAsPosted( unittest.TestCase ):

    """
    Verify the HTTP status and response payload rules for is_posted.

    Checks that only 2xx integer statuses paired with a dictionary containing a boolean True delivered flag count as posted. Rejects disconnected users, non-boolean or missing delivered values, non-2xx statuses, and non-integer status types.
    """
    DELIVERED     = { "status": "queued", "delivered": True, "connection_count": 2 }
    NOT_CONNECTED = { "status": "user_not_available", "delivered": False, "connection_count": 0 }

    def test_an_answer_from_200_to_299_that_says_delivered_is_a_posted_card( self ):
        """
        Verify that is_posted returns True for 2xx statuses with a delivered payload.

        Ensures:
            - is_posted returns True for HTTP statuses 200, 201, and 299 with self.DELIVERED.

        Raises:
            - AssertionError when is_posted returns a falsy value for any checked status.
        """
        for status in ( 200, 201, 299 ): self.assertTrue( is_posted( status, self.DELIVERED ) )

    def test_a_200_for_a_human_who_is_not_connected_is_not_a_posted_card( self ):
        """
        Verify that a 200 response for a disconnected human is not a posted card.

        Ensures:
            - is_posted returns False for HTTP 200 with a disconnected human.

        Raises:
            - AssertionError when is_posted returns a truthy value.
        """
        self.assertFalse( is_posted( 200, self.NOT_CONNECTED ) )

    def test_a_200_whose_reply_does_not_say_delivered_is_not_a_posted_card( self ):
        """
        Verify that is_posted rejects HTTP 200 replies without boolean True delivered.

        Ensures:
            - is_posted(200, reply) returns False for None, empty dicts, missing keys, non-boolean truthy values, and non-dict replies.

        Raises:
            - AssertionError when is_posted returns a truthy value for any tested reply.
        """
        for reply in ( None, {}, { "status": "queued" }, { "delivered": "true" }, { "delivered": 1 }, "delivered", [ True ] ):
            self.assertFalse( is_posted( 200, reply ), reply )

    def test_any_other_answer_and_no_answer_are_not_posted_whatever_the_reply_says( self ):
        """
        Verify that is_posted returns False for non-2xx statuses and non-int values.

        Ensures:
            - is_posted returns False for 199, 300, 400, 404, 422, 429, 500, None, True, and "200" with self.DELIVERED.

        Raises:
            - nothing
        """
        for status in ( 199, 300, 400, 404, 422, 429, 500, None, True, "200" ): self.assertFalse( is_posted( status, self.DELIVERED ), status )

if __name__ == "__main__":
    unittest.main()


class TestTheCardThatAsksLupinNotToRing( unittest.TestCase ):

    """
    Tests the silenced card of planning's row 302, which asks Lupin not to ring.

    A silenced card's query ends with a sixth field, `suppress_ding=true`; every other card keeps its five fields and no flag.
    """
    CARD = { "message": "Kernel stopping: 2 personas drained, 0 cut.", "priority": "low", "type": "info" }

    def test_a_plain_card_sends_five_fields_and_no_flag( self ):
        """
        Verify a card that is not silenced sends its five fields and no flag.

        Ensures:
            - The query's keys are message, priority, type, target_user and sender_id, in that order.
            - The sender is the kernel's own name.

        Raises:
            - AssertionError when the keys or the sender differ.
        """
        query = build_card_query( self.CARD, OWNER )
        self.assertEqual( list( query ), [ "message", "priority", "type", "target_user", "sender_id" ] )
        self.assertEqual( query[ "sender_id" ], KERNEL_SENDER )

    def test_a_silenced_card_sends_the_flag_as_the_sixth_field( self ):
        """
        Verify a silenced card's query ends with `suppress_ding`, the text `true`.

        Ensures:
            - The query's keys are the five fields followed by suppress_ding.
            - The flag's value is the text "true".

        Raises:
            - AssertionError when the keys or the flag's value differ.
        """
        query = build_card_query( silence_card( self.CARD ), OWNER )
        self.assertEqual( list( query ), [ "message", "priority", "type", "target_user", "sender_id", "suppress_ding" ] )
        self.assertEqual( query[ "suppress_ding" ], "true" )

    def test_silencing_leaves_the_card_given_unchanged( self ):
        """
        Verify silence_card returns a copy and does not change the card given.

        Ensures:
            - The card given holds no suppress_ding after silence_card.

        Raises:
            - AssertionError when the card given was changed.
        """
        silence_card( self.CARD )
        self.assertNotIn( "suppress_ding", self.CARD )

    def test_a_flag_that_is_not_true_is_refused( self ):
        """
        Verify a suppress_ding of any value but True is refused.

        Ensures:
            - build_card_query raises ValueError for False, "true", 1 and None.

        Raises:
            - AssertionError when any of those values is accepted.
        """
        for value in ( False, "true", 1, None ):
            with self.subTest( value=value ):
                with self.assertRaises( ValueError ): build_card_query( { **self.CARD, "suppress_ding": value }, OWNER )

    def test_any_other_added_field_and_any_missing_field_are_refused( self ):
        """
        Verify a field added, a field missing and a blank field are each refused.

        Ensures:
            - build_card_query raises ValueError for an added title, a missing type and a blank message.

        Raises:
            - AssertionError when any of those cards is accepted.
        """
        with self.assertRaises( ValueError ): build_card_query( { **self.CARD, "title": "x" }, OWNER )
        with self.assertRaises( ValueError ): build_card_query( { "message": "m", "priority": "low" }, OWNER )
        with self.assertRaises( ValueError ): build_card_query( { **self.CARD, "message": " " }, OWNER )
