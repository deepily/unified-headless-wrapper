"""Tests for lupin_connection.py: both settings required, the address's form, the key file's path, and the key read from its file."""
import os
import tempfile
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.lupin_connection import LUPIN_KEY_FILE, LUPIN_URL, LupinConnection, load_lupin_connection, read_lupin_key

TEST_VM = { LUPIN_URL: "http://localhost:8000", LUPIN_KEY_FILE: "~/.lupin/notification-api.key" }


class LoadLupinConnectionTest( unittest.TestCase ):

    def get_refusal( self, pairs ):
        with self.assertRaises( ConfigurationError ) as caught:
            load_lupin_connection( pairs )
        return caught.exception

    def test_the_test_vms_pair_loads_with_the_home_folder_expanded( self ):
        connection = load_lupin_connection( TEST_VM )
        self.assertEqual( connection.url, "http://localhost:8000" )
        self.assertEqual( connection.key_file, os.path.expanduser( "~/.lupin/notification-api.key" ) )

    def test_the_constants_are_the_settings_own_words( self ):
        self.assertEqual( ( LUPIN_URL, LUPIN_KEY_FILE ), ( "kernel lupin url", "kernel lupin key file" ) )

    def test_each_key_is_required_and_refused_by_its_own_name( self ):
        for key in ( LUPIN_URL, LUPIN_KEY_FILE ):
            refusal = self.get_refusal( { name: value for name, value in TEST_VM.items() if name != key } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( key, "missing: the key is required" ) )

    def test_neither_key_has_a_default( self ):
        self.assertEqual( self.get_refusal( {} ).key, LUPIN_URL )

    def test_a_trailing_slash_and_white_space_are_removed_and_the_host_is_lowered( self ):
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: " https://lupin.example:7999/ " } ).url, "https://lupin.example:7999" )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "HTTP://LocalHost:8000" } ).url, "http://localhost:8000" )

    def test_the_port_is_optional( self ):
        for url in ( "https://lupin.example", "http://localhost", "http://[::1]", "http://192.168.1.10" ):
            self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: url } ).url, url )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "http://[::1]:8000" } ).url, "http://[::1]:8000" )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "http://localhost:08000" } ).url, "http://localhost:8000" )

    def test_a_port_that_is_written_is_a_whole_number_from_1_to_65535( self ):
        for url in ( "http://localhost:", "http://localhost:port", "http://localhost:0", "http://localhost:65536", "http://localhost:99999",
                     "http://localhost:-1", "http://localhost:80:80", "http://localhost:８０００" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, f"the port is not a whole number from 1 to 65535: {url!r}" ), url )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "http://localhost:65535" } ).url, "http://localhost:65535" )

    def test_an_address_that_is_not_http_or_has_no_host_is_refused_by_the_setting( self ):
        for url in ( "localhost:8000", "ftp://localhost:8000", "http://", "", "8000", "http://:8000", "http://local host:8000",
                     "http://local\thost:8000", "http://[::1", "http://[::1]x:8000", "http://-:80", "http://lupin.exämple:8000" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, f"not an http or https address with a host: {url!r}" ), url )

    def test_an_address_with_anything_after_the_port_is_refused( self ):
        for url in ( "http://localhost:8000/api", "http://localhost:8000?x=1", "http://localhost:8000/#top", "http://localhost:8000//",
                     "http://localhost:8000?", "http://localhost:8000#", "http://localhost/api" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, f"the address carries more than scheme, host and port: {url!r}" ), url )

    def test_an_address_that_holds_an_at_sign_is_refused_and_never_repeated( self ):
        for url in ( "http://name:secret@localhost:8000", "http://name:secret@localhost:8000/api", "http://:secret@localhost:8000",
                     "http://@localhost:8000", "http://name:secret@:8000", "ftp://name:secret@localhost", "name:secret@localhost" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, "the address carries a credential; the key goes in the key file" ), url )
            self.assertNotIn( "secret", str( refusal ) )

    def test_a_blank_key_file_path_is_refused_in_words_that_name_the_path( self ):
        refusal = self.get_refusal( { **TEST_VM, LUPIN_KEY_FILE: "   " } )
        self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, "blank: the key file's path is required" ) )

    def test_the_path_is_a_full_path_once_the_home_folder_is_expanded( self ):
        for path in ( "relative/key", "notification-api.key", "~nobody-such-user/key", "$NOT_SET/key", "./key" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_KEY_FILE: path } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, f"not a full path once `~` is expanded: {path!r}" ), path )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_KEY_FILE: " /a/b " } ).key_file, "/a/b" )


class ReadLupinKeyTest( unittest.TestCase ):

    def setUp( self ):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup( self.folder.cleanup )
        self.path = os.path.join( self.folder.name, "notification-api.key" )

    def write_key_file( self, content ):
        with open( self.path, "wb" ) as handle:
            handle.write( content )
        return LupinConnection( "http://localhost:8000", self.path )

    def get_refusal( self, connection ):
        with self.assertRaises( ConfigurationError ) as caught:
            read_lupin_key( connection )
        return caught.exception

    def test_the_key_is_read_with_its_line_ending_removed( self ):
        self.assertEqual( read_lupin_key( self.write_key_file( b"ck_live_abc-DEF_123\n" ) ), "ck_live_abc-DEF_123" )
        self.assertEqual( read_lupin_key( self.write_key_file( b"  ck_live_abc\r\n\n" ) ), "ck_live_abc" )

    def test_a_byte_order_mark_before_the_key_is_removed( self ):
        self.assertEqual( read_lupin_key( self.write_key_file( b"\xef\xbb\xbfck_live_abc\n" ) ), "ck_live_abc" )

    def test_white_space_or_a_control_character_inside_the_key_is_refused_by_the_path_without_the_content( self ):
        for content in ( b"ck_live_abc\nck_live_def\n", b"ck_live abc\n", b"ck_live\tabc", b"ck_live\x00abc", b"ck_live\xef\xbb\xbfabc", b"ck_live\x7fabc" ):
            refusal = self.get_refusal( self.write_key_file( content ) )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, f"{self.path} holds white space or a control character inside the key" ), content )
            self.assertNotIn( "ck_live", str( refusal ) )

    def test_a_missing_file_is_refused_by_the_key_file_key( self ):
        refusal = self.get_refusal( LupinConnection( "http://localhost:8000", self.path ) )
        self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, f"cannot read {self.path}: FileNotFoundError" ) )

    def test_a_folder_is_refused( self ):
        refusal = self.get_refusal( LupinConnection( "http://localhost:8000", self.folder.name ) )
        self.assertEqual( refusal.reason, f"cannot read {self.folder.name}: IsADirectoryError" )

    def test_an_empty_file_is_refused( self ):
        for content in ( b"", b" \n", b"\xef\xbb\xbf\n" ):
            self.assertEqual( self.get_refusal( self.write_key_file( content ) ).reason, f"{self.path} is empty", content )

    def test_a_file_that_is_not_text_is_refused_without_its_content( self ):
        refusal = self.get_refusal( self.write_key_file( b"\xff\xfe\x00secret" ) )
        self.assertEqual( refusal.key, LUPIN_KEY_FILE )
        self.assertNotIn( "secret", str( refusal ) )


class TestStartRequestTimeout( unittest.TestCase ):
    """The third setting of this module's family (the Phase 1 spec's amendment of 2026-12-01, row 188)."""

    def test_the_setting_is_a_whole_number_from_1_to_60_and_is_returned_as_one( self ):
        from uhw_kernel.lupin_connection import START_REQUEST_TIMEOUT, read_start_request_timeout
        for text, expected in ( ( "1", 1 ), ( "10", 10 ), ( " 60 ", 60 ), ( "007", 7 ) ):
            self.assertEqual( read_start_request_timeout( { START_REQUEST_TIMEOUT: text } ), expected )

    def test_an_absent_blank_non_numeric_or_out_of_range_value_is_refused_by_the_settings_name( self ):
        from uhw_kernel.lupin_connection import START_REQUEST_TIMEOUT, read_start_request_timeout
        cases = ( ( None, "missing: the key is required" ), ( "", "blank: the key is required" ), ( "  ", "blank: the key is required" ),
                  ( "0", "below 1: '0'" ), ( "61", "above 60: '61'" ), ( "-5", "not a whole number: '-5'" ), ( "1.5", "not a whole number: '1.5'" ),
                  ( "ten", "not a whole number: 'ten'" ), ( "١٠", "not a whole number: '١٠'" ) )
        for text, reason in cases:
            pairs = {} if text is None else { START_REQUEST_TIMEOUT: text }
            with self.assertRaises( ConfigurationError ) as caught: read_start_request_timeout( pairs )
            self.assertEqual( ( caught.exception.key, caught.exception.reason ), ( START_REQUEST_TIMEOUT, reason ) )


if __name__ == "__main__":
    unittest.main()

