"""Tests for card_post.py: the card of row 114, as Lupin's `/api/notify` takes it."""
import os
import tempfile
import unittest
from urllib.parse import parse_qsl, urlsplit

from uhw_kernel.card_post import ( CARD_FIELDS, KERNEL_SENDER, KEY_HEADER, LUPIN_OWNER_FILE, build_card_query, build_card_request,
                        is_posted, read_owner_address )

ALERT = { "message": "Ada did not start: its engine refused the launch.", "priority": "high", "type": "alert" }
OWNER = "owner@example.org"

def write_owner_file( text ):
    handle = tempfile.NamedTemporaryFile( "w", suffix=".address", delete=False, encoding="utf-8" )
    handle.write( text ); handle.close()
    return handle.name

class TestWhomTheCardIsFor( unittest.TestCase ):

    def read( self, text ):
        path = write_owner_file( text )
        self.addCleanup( os.remove, path )
        return read_owner_address( path )

    def test_the_file_holds_one_address( self ):
        self.assertEqual( self.read( OWNER ), OWNER )

    def test_white_space_and_a_byte_order_mark_around_it_are_removed( self ):
        self.assertEqual( self.read( "\ufeff  " + OWNER + "\n\n" ), OWNER )

    def test_a_file_that_does_not_hold_one_address_is_refused_by_its_path_and_never_by_its_content( self ):
        for text in ( "", "\n", "owner", "@example.org", "owner@", "a@b@c", OWNER + "\nother@example.org", "own er@example.org" ):
            path = write_owner_file( text )
            self.addCleanup( os.remove, path )
            with self.assertRaises( ValueError ) as caught: read_owner_address( path )
            self.assertEqual( str( caught.exception ), f"{LUPIN_OWNER_FILE}: {path} does not hold one address" )

    def test_a_missing_file_is_refused_by_the_setting_and_the_path( self ):
        with self.assertRaisesRegex( ValueError, r"^kernel lupin owner file: cannot read /no/such/folder/owner: FileNotFoundError$" ):
            read_owner_address( "/no/such/folder/owner" )

    def test_a_folder_in_the_files_place_is_refused_in_the_same_form( self ):
        folder = tempfile.mkdtemp()
        self.addCleanup( os.rmdir, folder )
        with self.assertRaisesRegex( ValueError, "^kernel lupin owner file: cannot read " + folder + ": IsADirectoryError$" ):
            read_owner_address( folder )

    def test_every_refusal_of_the_owner_file_opens_with_the_settings_name( self ):
        empty = write_owner_file( "" )
        self.addCleanup( os.remove, empty )
        for path in ( "", "relative/owner", "/no/such/folder/owner", empty ):
            with self.assertRaises( ValueError ) as caught: read_owner_address( path )
            self.assertTrue( str( caught.exception ).startswith( LUPIN_OWNER_FILE + ": " ), str( caught.exception ) )

    def test_the_check_of_the_address_is_loose( self ):
        for text in ( "a@b", "Owner@Example.ORG", "<owner@example.org>" ): self.assertEqual( self.read( text ), text )

    def test_a_blank_path_and_a_path_that_is_not_full_are_refused_by_the_setting( self ):
        for path in ( "", "   ", None ):
            with self.assertRaisesRegex( ValueError, r"^kernel lupin owner file: blank: the owner file's path is required$" ): read_owner_address( path )
        with self.assertRaisesRegex( ValueError, r"^kernel lupin owner file: not a full path once `~` is expanded: 'relative/owner'$" ):
            read_owner_address( "relative/owner" )

    def test_a_leading_tilde_is_the_home_folder( self ):
        with self.assertRaisesRegex( ValueError, "^kernel lupin owner file: cannot read " + os.path.expanduser( "~" ) + "/no-such-owner-file: FileNotFoundError$" ):
            read_owner_address( "~/no-such-owner-file" )

class TestWhatTheCardCarries( unittest.TestCase ):

    def test_five_fields_in_order_and_no_other( self ):
        self.assertEqual( list( build_card_query( ALERT, OWNER ).items() ),
                          [ ( "message", ALERT[ "message" ] ), ( "priority", "high" ), ( "type", "alert" ), ( "target_user", OWNER ), ( "sender_id", KERNEL_SENDER ) ] )

    def test_the_sender_is_the_kernels_own_name_and_names_no_engine_and_no_session( self ):
        self.assertEqual( KERNEL_SENDER, "kernel@lupin.deepily.ai" )
        self.assertNotIn( "#", KERNEL_SENDER )

    def test_no_title_no_payload_no_job( self ):
        query = build_card_query( ALERT, OWNER )
        for field in ( "title", "payload", "job_id", "abstract", "suppress_ding", "idempotency_key", "direction" ): self.assertNotIn( field, query )

    def test_a_card_with_a_field_missing_or_added_is_refused( self ):
        with self.assertRaisesRegex( ValueError, "^a card holds message, priority, type, not message, priority$" ):
            build_card_query( { "message": "x", "priority": "high" }, OWNER )
        with self.assertRaisesRegex( ValueError, "^a card holds message, priority, type, not message, priority, title, type$" ):
            build_card_query( { **ALERT, "title": "Alert" }, OWNER )

    def test_a_blank_field_and_a_field_that_is_not_text_are_refused( self ):
        for field in CARD_FIELDS:
            for value in ( "", "  ", None, 3 ):
                with self.assertRaisesRegex( ValueError, f"^a card's {field} is a text that is not blank$" ):
                    build_card_query( { **ALERT, field: value }, OWNER )

    def test_a_card_with_no_owner_address_is_refused_before_anything_is_sent( self ):
        for address in ( None, "", "   ", 7 ):
            with self.assertRaisesRegex( ValueError, "^a card's target_user is a text that is not blank$" ):
                build_card_query( ALERT, address )
            with self.assertRaisesRegex( ValueError, "^a card's target_user is a text that is not blank$" ):
                build_card_request( "http://localhost:8000", ALERT, address, "k" )

class TestTheRequest( unittest.TestCase ):

    def test_the_fields_travel_in_the_query_string_and_the_key_in_its_header( self ):
        address, headers = build_card_request( "http://localhost:8000", ALERT, OWNER, "the-key" )
        parts = urlsplit( address )
        self.assertEqual( ( parts.scheme, parts.netloc, parts.path ), ( "http", "localhost:8000", "/api/notify" ) )
        self.assertEqual( dict( parse_qsl( parts.query ) ), build_card_query( ALERT, OWNER ) )
        self.assertEqual( headers, { KEY_HEADER: "the-key" } )
        self.assertNotIn( "the-key", address )

    def test_a_sentence_with_quotes_and_an_ampersand_survives_the_address_line( self ):
        card = { **ALERT, "message": 'Ada did not start. The engine said: "model & mode not found".' }
        address, _ = build_card_request( "http://localhost:8000/", card, OWNER, "k" )
        self.assertEqual( dict( parse_qsl( urlsplit( address ).query ) )[ "message" ], card[ "message" ] )
        self.assertEqual( address.count( "/api/notify" ), 1 )
        self.assertNotIn( "8000//", address )

class TestWhatCountsAsPosted( unittest.TestCase ):

    DELIVERED     = { "status": "queued", "delivered": True, "connection_count": 2 }
    NOT_CONNECTED = { "status": "user_not_available", "delivered": False, "connection_count": 0 }

    def test_an_answer_from_200_to_299_that_says_delivered_is_a_posted_card( self ):
        for status in ( 200, 201, 299 ): self.assertTrue( is_posted( status, self.DELIVERED ) )

    def test_a_200_for_a_human_who_is_not_connected_is_not_a_posted_card( self ):
        self.assertFalse( is_posted( 200, self.NOT_CONNECTED ) )

    def test_a_200_whose_reply_does_not_say_delivered_is_not_a_posted_card( self ):
        for reply in ( None, {}, { "status": "queued" }, { "delivered": "true" }, { "delivered": 1 }, "delivered", [ True ] ):
            self.assertFalse( is_posted( 200, reply ), reply )

    def test_any_other_answer_and_no_answer_are_not_posted_whatever_the_reply_says( self ):
        for status in ( 199, 300, 400, 404, 422, 429, 500, None, True, "200" ): self.assertFalse( is_posted( status, self.DELIVERED ), status )

if __name__ == "__main__":
    unittest.main()
