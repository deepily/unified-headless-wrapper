"""
Tests for lupin_connection.py.

Covers required settings, address validation, key file path resolution, key file reading, and start request timeout parsing.
"""
import os
import tempfile
import unittest

from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.lupin_connection import LUPIN_KEY_FILE, LUPIN_URL, LupinConnection, load_lupin_connection, read_lupin_key

TEST_VM = { LUPIN_URL: "http://localhost:8000", LUPIN_KEY_FILE: "~/.lupin/notification-api.key" }


class LoadLupinConnectionTest( unittest.TestCase ):

    """
    Tests for loading and validating Lupin connection settings.

    Verifies required keys, URL normalization, and key file path expansion. Checks that invalid schemes, ports, extra URL parts, embedded credentials, and relative paths raise ConfigurationError.
    """
    def get_refusal( self, pairs ):
        """
        Assert that load_lupin_connection rejects pairs and return the ConfigurationError.

        Ensures:
            - Returns the raised ConfigurationError instance.

        Raises:
            - AssertionError when load_lupin_connection does not raise ConfigurationError.
        """
        with self.assertRaises( ConfigurationError ) as caught:
            load_lupin_connection( pairs )
        return caught.exception

    def test_the_test_vms_pair_loads_with_the_home_folder_expanded( self ):
        """
        Verify that the test VM connection loads the local URL and expanded key path.

        Ensures:
            - The loaded URL equals http://localhost:8000.
            - The loaded key file path expands ~/.lupin/notification-api.key.

        Raises:
            - AssertionError when the loaded URL or key file path does not match.
        """
        connection = load_lupin_connection( TEST_VM )
        self.assertEqual( connection.url, "http://localhost:8000" )
        self.assertEqual( connection.key_file, os.path.expanduser( "~/.lupin/notification-api.key" ) )

    def test_the_constants_are_the_settings_own_words( self ):
        """
        Verify that the Lupin URL and key-file constants match their setting keys.

        Ensures:
            - The URL constant equals "kernel lupin url".
            - The key-file constant equals "kernel lupin key file".

        Raises:
            - AssertionError when either constant does not match its expected setting key.
        """
        self.assertEqual( ( LUPIN_URL, LUPIN_KEY_FILE ), ( "kernel lupin url", "kernel lupin key file" ) )

    def test_each_key_is_required_and_refused_by_its_own_name( self ):
        """
        Verify that omitting each required Lupin key yields a refusal naming that key.

        Ensures:
            - Each omitted key produces a refusal with that key name and the missing-key reason.

        Raises:
            - AssertionError when the refusal key or reason does not match the expected value.
        """
        for key in ( LUPIN_URL, LUPIN_KEY_FILE ):
            refusal = self.get_refusal( { name: value for name, value in TEST_VM.items() if name != key } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( key, "missing: the key is required" ) )

    def test_neither_key_has_a_default( self ):
        """
        Verify that an empty mapping fails on the Lupin URL key.

        Ensures:
            - The refusal for an empty mapping reports the Lupin URL key.

        Raises:
            - AssertionError when the reported refusal key differs from the Lupin URL key.
        """
        self.assertEqual( self.get_refusal( {} ).key, LUPIN_URL )

    def test_a_trailing_slash_and_white_space_are_removed_and_the_host_is_lowered( self ):
        """
        Verify that load_lupin_connection normalizes URL whitespace, slashes, and case.

        Ensures:
            - Leading and trailing whitespace and trailing slashes are stripped from the URL.
            - The URL scheme and host are lowercased.

        Raises:
            - AssertionError when the normalized URL does not match the expected value.
        """
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: " https://lupin.example:7999/ " } ).url, "https://lupin.example:7999" )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "HTTP://LocalHost:8000" } ).url, "http://localhost:8000" )

    def test_the_port_is_optional( self ):
        """
        Verify `load_lupin_connection` accepts portless URLs and normalizes explicit ports.

        Ensures:
            - Hostname, IPv4, and IPv6 URLs without a port are preserved unchanged.
            - IPv6 URLs with an explicit port are accepted unchanged.
            - Leading zeros in an explicit port are stripped.

        Raises:
            - nothing
        """
        for url in ( "https://lupin.example", "http://localhost", "http://[::1]", "http://192.168.1.10" ):
            self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: url } ).url, url )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "http://[::1]:8000" } ).url, "http://[::1]:8000" )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "http://localhost:08000" } ).url, "http://localhost:8000" )

    def test_a_port_that_is_written_is_a_whole_number_from_1_to_65535( self ):
        """
        Verify that explicit URL ports must be whole numbers from 1 to 65535.

        Tests empty, non-numeric, out-of-range, negative, repeated, and full-width digit ports against the refusal reason, and confirms port 65535 is accepted.

        Ensures:
            - Invalid explicit ports produce a refusal on the Lupin URL key with the expected reason.
            - Port 65535 is accepted by load_lupin_connection.

        Raises:
            - AssertionError when any refusal or accepted URL assertion fails.
        """
        for url in ( "http://localhost:", "http://localhost:port", "http://localhost:0", "http://localhost:65536", "http://localhost:99999",
                     "http://localhost:-1", "http://localhost:80:80", "http://localhost:８０００" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, f"the port is not a whole number from 1 to 65535: {url!r}" ), url )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_URL: "http://localhost:65535" } ).url, "http://localhost:65535" )

    def test_an_address_that_is_not_http_or_has_no_host_is_refused_by_the_setting( self ):
        """
        Verify that malformed or non-HTTP URLs are refused by the Lupin URL setting.

        Covers missing or non-HTTP schemes, empty hosts, whitespace, malformed IPv6 brackets, and invalid or non-ASCII hostnames.

        Ensures:
            - each invalid URL produces a refusal for the Lupin URL key with the expected reason.

        Raises:
            - AssertionError when a refusal key or reason does not match the expected value.
        """
        for url in ( "localhost:8000", "ftp://localhost:8000", "http://", "", "8000", "http://:8000", "http://local host:8000",
                     "http://local\thost:8000", "http://[::1", "http://[::1]x:8000", "http://-:80", "http://lupin.exämple:8000" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, f"not an http or https address with a host: {url!r}" ), url )

    def test_an_address_with_anything_after_the_port_is_refused( self ):
        """
        Verify that URLs with paths, queries, or fragments are refused.

        Ensures:
            - Each URL with a path, query, or fragment produces a refusal for the Lupin URL key with the expected reason.

        Raises:
            - AssertionError when a tested URL is accepted or yields an unexpected refusal key or reason.
        """
        for url in ( "http://localhost:8000/api", "http://localhost:8000?x=1", "http://localhost:8000/#top", "http://localhost:8000//",
                     "http://localhost:8000?", "http://localhost:8000#", "http://localhost/api" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, f"the address carries more than scheme, host and port: {url!r}" ), url )

    def test_an_address_that_holds_an_at_sign_is_refused_and_never_repeated( self ):
        """
        Verify that URLs containing an at-sign are refused without echoing credentials.

        Ensures:
            - Each tested URL with an at-sign fails with the credential refusal reason.
            - The refusal text never contains the embedded secret value.

        Raises:
            - AssertionError when a URL is accepted, has the wrong refusal, or leaks the secret.
        """
        for url in ( "http://name:secret@localhost:8000", "http://name:secret@localhost:8000/api", "http://:secret@localhost:8000",
                     "http://@localhost:8000", "http://name:secret@:8000", "ftp://name:secret@localhost", "name:secret@localhost" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_URL: url } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_URL, "the address carries a credential; the key goes in the key file" ), url )
            self.assertNotIn( "secret", str( refusal ) )

    def test_a_blank_key_file_path_is_refused_in_words_that_name_the_path( self ):
        """
        Verify that a whitespace-only key file path is refused with a message naming the path.

        Ensures:
            - The refusal key identifies the key file setting and the reason states it is required.

        Raises:
            - AssertionError when the refusal key or reason does not match the expected tuple.
        """
        refusal = self.get_refusal( { **TEST_VM, LUPIN_KEY_FILE: "   " } )
        self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, "blank: the key file's path is required" ) )

    def test_the_path_is_a_full_path_once_the_home_folder_is_expanded( self ):
        """
        Verify that the key-file path resolves to an absolute path after tilde expansion.

        Checks relative paths, unknown home prefixes, and unexpanded environment variables for refusal. Confirms that surrounding whitespace is stripped from a valid absolute path.

        Ensures:
            - Each non-absolute path triggers a refusal for the key-file setting.
            - A valid absolute path with surrounding whitespace loads with whitespace stripped.

        Raises:
            - AssertionError when a refusal or loaded key-file path does not match expectations.
        """
        for path in ( "relative/key", "notification-api.key", "~nobody-such-user/key", "$NOT_SET/key", "./key" ):
            refusal = self.get_refusal( { **TEST_VM, LUPIN_KEY_FILE: path } )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, f"not a full path once `~` is expanded: {path!r}" ), path )
        self.assertEqual( load_lupin_connection( { **TEST_VM, LUPIN_KEY_FILE: " /a/b " } ).key_file, "/a/b" )


class ReadLupinKeyTest( unittest.TestCase ):

    """
    Verify `read_lupin_key` reads valid key files and refuses invalid ones safely.

    Tests stripping surrounding whitespace, line endings, and a leading UTF-8 BOM. Also checks that missing paths, directories, empty files, and non-text files raise `ConfigurationError`. Keys with internal whitespace or control characters are also refused without leaking file content.
    """
    def setUp( self ):
        """
        Create a temporary directory and key file path for each test.

        Ensures:
            - self.folder holds a temporary directory registered for test cleanup.
            - self.path points to notification-api.key inside self.folder.

        Raises:
            - nothing
        """
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup( self.folder.cleanup )
        self.path = os.path.join( self.folder.name, "notification-api.key" )

    def write_key_file( self, content ):
        """
        Write raw bytes to the test key file and return a LupinConnection.

        Requires:
            - `content` is a bytes-like object.
            - `self.path` is a writable file path.

        Ensures:
            - `self.path` contains `content`.
            - Returns a `LupinConnection` targeting `http://localhost:8000` with `self.path`.

        Raises:
            - OSError when `self.path` cannot be opened or written.
            - TypeError when `content` is not a bytes-like object.
        """
        with open( self.path, "wb" ) as handle:
            handle.write( content )
        return LupinConnection( "http://localhost:8000", self.path )

    def get_refusal( self, connection ):
        """
        Call read_lupin_key and return the raised ConfigurationError.

        Ensures:
            - Returns the ConfigurationError instance raised by read_lupin_key.

        Raises:
            - AssertionError when read_lupin_key does not raise ConfigurationError.
        """
        with self.assertRaises( ConfigurationError ) as caught:
            read_lupin_key( connection )
        return caught.exception

    def test_the_key_is_read_with_its_line_ending_removed( self ):
        """
        Verify read_lupin_key strips surrounding whitespace and line endings.

        Ensures:
            - Trailing newlines, carriage returns, and leading spaces are removed from the key.

        Raises:
            - AssertionError when the returned key does not match the expected value.
        """
        self.assertEqual( read_lupin_key( self.write_key_file( b"ck_live_abc-DEF_123\n" ) ), "ck_live_abc-DEF_123" )
        self.assertEqual( read_lupin_key( self.write_key_file( b"  ck_live_abc\r\n\n" ) ), "ck_live_abc" )

    def test_a_byte_order_mark_before_the_key_is_removed( self ):
        """
        Verify that read_lupin_key strips a leading UTF-8 BOM from the key file.

        Ensures:
            - read_lupin_key returns the key without the leading byte order mark or trailing newline.

        Raises:
            - AssertionError when the returned key does not match the expected value.
        """
        self.assertEqual( read_lupin_key( self.write_key_file( b"\xef\xbb\xbfck_live_abc\n" ) ), "ck_live_abc" )

    def test_white_space_or_a_control_character_inside_the_key_is_refused_by_the_path_without_the_content( self ):
        """
        Verify keys with inner whitespace or control bytes are refused without leaking content.

        Ensures:
            - Refusal cites the file path for newline, space, tab, null, byte-order mark, and delete bytes.
            - Refusal text omits the key content.

        Raises:
            - AssertionError when a payload is accepted, the reason mismatches, or the key leaks.
        """
        for content in ( b"ck_live_abc\nck_live_def\n", b"ck_live abc\n", b"ck_live\tabc", b"ck_live\x00abc", b"ck_live\xef\xbb\xbfabc", b"ck_live\x7fabc" ):
            refusal = self.get_refusal( self.write_key_file( content ) )
            self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, f"{self.path} holds white space or a control character inside the key" ), content )
            self.assertNotIn( "ck_live", str( refusal ) )

    def test_a_missing_file_is_refused_by_the_key_file_key( self ):
        """
        Verify that a missing key file produces a key-file refusal with FileNotFoundError.

        Requires:
            - self.path does not exist on disk.

        Ensures:
            - Refusal key matches the key-file constant and reason reports FileNotFoundError.

        Raises:
            - AssertionError when the refusal key or reason does not match.
        """
        refusal = self.get_refusal( LupinConnection( "http://localhost:8000", self.path ) )
        self.assertEqual( ( refusal.key, refusal.reason ), ( LUPIN_KEY_FILE, f"cannot read {self.path}: FileNotFoundError" ) )

    def test_a_folder_is_refused( self ):
        """
        Verify that LupinConnection refuses a directory path with IsADirectoryError.

        Requires:
            - self.folder is an existing directory fixture.

        Ensures:
            - The refusal reason matches the expected IsADirectoryError message for self.folder.name.

        Raises:
            - AssertionError when the refusal reason does not match.
        """
        refusal = self.get_refusal( LupinConnection( "http://localhost:8000", self.folder.name ) )
        self.assertEqual( refusal.reason, f"cannot read {self.folder.name}: IsADirectoryError" )

    def test_an_empty_file_is_refused( self ):
        """
        Verify that empty, whitespace-only, and BOM-only key files are refused.

        Ensures:
            - Refusal reason equals "{self.path} is empty" for empty, whitespace-only, and UTF-8 BOM-only files.

        Raises:
            - AssertionError when the refusal reason does not match.
        """
        for content in ( b"", b" \n", b"\xef\xbb\xbf\n" ):
            self.assertEqual( self.get_refusal( self.write_key_file( content ) ).reason, f"{self.path} is empty", content )

    def test_a_file_that_is_not_text_is_refused_without_its_content( self ):
        """
        Verify that a non-text key file is refused without leaking its content.

        Ensures:
            - The refusal key equals LUPIN_KEY_FILE.
            - The string representation of the refusal omits the file secret.

        Raises:
            - AssertionError when the refusal key mismatches or the secret appears in the refusal.
        """
        refusal = self.get_refusal( self.write_key_file( b"\xff\xfe\x00secret" ) )
        self.assertEqual( refusal.key, LUPIN_KEY_FILE )
        self.assertNotIn( "secret", str( refusal ) )


class TestStartRequestTimeout( unittest.TestCase ):
    """
    Tests for reading and validating the start request timeout setting.

    Covers valid whole numbers from 1 to 60 and rejection of missing, blank, non-numeric, or out-of-range values.
    """

    def test_the_setting_is_a_whole_number_from_1_to_60_and_is_returned_as_one( self ):
        """
        Verify read_start_request_timeout parses valid integer strings from 1 to 60.

        Checks boundary values, padded whitespace, and leading zeros.

        Ensures:
            - Each valid string input returns the expected integer value.

        Raises:
            - AssertionError when a parsed value does not match the expected integer.
        """
        from uhw_kernel.lupin_connection import START_REQUEST_TIMEOUT, read_start_request_timeout
        for text, expected in ( ( "1", 1 ), ( "10", 10 ), ( " 60 ", 60 ), ( "007", 7 ) ):
            self.assertEqual( read_start_request_timeout( { START_REQUEST_TIMEOUT: text } ), expected )

    def test_an_absent_blank_non_numeric_or_out_of_range_value_is_refused_by_the_settings_name( self ):
        """
        Verify read_start_request_timeout rejects invalid or missing timeout values.

        Ensures:
            - Each missing, blank, non-numeric, or out-of-range case raises ConfigurationError.
            - Each raised error reports the timeout setting key and the expected reason.

        Raises:
            - AssertionError when any invalid case does not raise ConfigurationError with the expected key and reason.
        """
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

