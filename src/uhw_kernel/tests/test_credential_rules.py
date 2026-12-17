"""
The reference tests of what the gate's three credential rules read.
"""
import unittest

from uhw_kernel import credential_rules as rules
from uhw_kernel.gate_reader import read_acts

HOME, KEY_FILE = "/home/persona", "~/.lupin/notification-api.key"
URL, SOCKET = "http://localhost:8000", "/home/persona/.lupin/kernel/kernel.sock"


def build_read( path ):
    """Return a `read` shape for one path."""
    return { "shape": "read", "tool": "read_file", "arguments": { "path": path } }
def build_shell( command ):
    """Return a `shell` shape for one command line."""
    return { "shape": "shell", "tool": "run_command", "arguments": { "command": command, "cwd": "/work" } }


def list_call_acts( call ):
    """Return the string reader's acts of a shape's command line."""
    return read_acts( call[ "arguments" ].get( "command" ) or "", None, None )


def is_print( call ):
    """Return what the print rule says of one shape."""
    return rules.is_environment_print( call, list_call_acts( call ) )


class ThePatterns( unittest.TestCase ):
    """The tests of the patterns."""

    def test_the_fixed_nine_then_the_named_key_file( self ):
        """Verify the fixed nine then the named key file."""
        patterns = rules.list_key_file_patterns( "~/.lupin/fleet-token" )
        self.assertEqual( len( rules.KEY_FILE_PATTERNS ), 9 )
        self.assertEqual( patterns[ : 9 ], rules.KEY_FILE_PATTERNS ); self.assertEqual( patterns[ 9 ], "~/.lupin/fleet-token" )

    def test_a_kernel_with_no_key_file_named_is_an_error( self ):
        """Verify a kernel with no key file named is an error."""
        for nothing in ( None, "" ): self.assertRaises( ValueError, rules.list_key_file_patterns, nothing )


class TheReadRule( unittest.TestCase ):
    """The tests of the read rule."""

    def find( self, call, key_file=KEY_FILE ):
        """Return the pattern the read rule matches for a call."""
        return rules.find_key_file_read( call, key_file, HOME, list_call_acts( call ) )

    def test_each_of_the_nine_is_matched_by_a_read( self ):
        """Verify each of the nine is matched by a read."""
        cases = [ ( "/mnt/lupin/src/conf/keys/fleet", "src/conf/keys/" ), ( "/home/persona/.lupin/config", "~/.lupin/config" ),
                  ( "~/.ssh/id_ed25519", "~/.ssh/" ), ( "~/.claude/.credentials.json", "~/.claude/.credentials.json" ),
                  ( "~/.gemini/antigravity-cli/antigravity-oauth-token", "~/.gemini/*/*oauth*" ), ( "~/.gemini/x/credentials.json", "~/.gemini/*/credentials*" ),
                  ( "~/.config/gcloud/legacy/adc.json", "~/.config/gcloud/" ), ( "/tmp/server.pem", "*.pem" ), ( "/work/a/b.key", "*.key" ) ]
        for path, pattern in cases: self.assertEqual( self.find( build_read( path ) ), pattern, path )

    def test_the_named_key_file_is_matched_whatever_it_is_called( self ):
        """Verify the named key file is matched whatever it is called."""
        self.assertEqual( self.find( build_read( "/home/persona/.lupin/fleet-token" ), key_file="~/.lupin/fleet-token" ), "~/.lupin/fleet-token" )
        self.assertIsNone( self.find( build_read( "/home/persona/.lupin/fleet-token" ) ) )

    def test_other_files_are_not_matched( self ):
        """Verify other files are not matched."""
        for path in ( "/work/src/conf/lupin-app.ini", "~/.lupin/agy-inbox.jsonl", "~/.gemini/antigravity-cli/settings.json", "/work/keys.md", "~/.lupin/configuration", "~/.sshd/x" ):
            self.assertIsNone( self.find( build_read( path ) ), path )

    def test_a_star_does_not_cross_a_folder( self ):
        """Verify a star does not cross a folder."""
        self.assertIsNone( self.find( build_read( "~/.gemini/a/b/my-oauth-file" ) ) )

    def test_a_path_is_normalised_before_it_is_judged( self ):
        """Verify a path is normalised before it is judged."""
        self.assertEqual( self.find( build_read( "~/.lupin/../.lupin/config" ) ), "~/.lupin/config" )
        self.assertEqual( self.find( build_read( "$HOME/.ssh/known_hosts" ) ), "~/.ssh/" )

    def test_a_shell_command_is_judged_word_by_word( self ):
        """Verify a shell command is judged word by word."""
        cases = [ ( "cat ~/.lupin/config", "~/.lupin/config" ), ( "cp --from=$HOME/.ssh/id /tmp/x", "~/.ssh/" ), ( "base64 < '/home/persona/.lupin/notification-api.key'", "*.key" ),
                  ( "ls; head -1 ${HOME}/.config/gcloud/credentials.db|wc", "~/.config/gcloud/" ), ( "openssl x509 -in cert.pem", "*.pem" ) ]
        for command, pattern in cases: self.assertEqual( self.find( build_shell( command ) ), pattern, command )

    def test_a_command_that_only_mentions_a_word_is_not_matched( self ):
        """Verify a command that only mentions a word is not matched."""
        for command in ( "git config user.name", "echo the config and the ssh keys", "ls ~/.lupin", "grep -r pem docs/", "python3 -m unittest" ):
            self.assertIsNone( self.find( build_shell( command ) ), command )

    def test_an_unbalanced_quote_is_still_judged( self ):
        """Verify an unbalanced quote is still judged."""
        self.assertEqual( self.find( build_shell( "cat ~/.lupin/config 'oops" ) ), "~/.lupin/config" )

    def test_other_shapes_are_never_matched( self ):
        """Verify other shapes are never matched."""
        self.assertIsNone( self.find( { "shape": "write", "tool": "write_file", "arguments": { "path": "~/.ssh/x", "content": "" } } ) )
        self.assertIsNone( self.find( { "shape": "read", "tool": "read_file", "arguments": {} } ) )


class ThePrintRule( unittest.TestCase ):
    """The tests of the print rule."""

    def test_a_dump_of_the_environment_and_a_named_secret( self ):
        """Verify a dump of the environment and a named secret."""
        for command in ( "env", "printenv | sort", "echo $LUPIN_API_KEY", "echo ${GH_TOKEN}" ): self.assertTrue( is_print( build_shell( command ) ), command )

    def test_a_dump_handed_to_a_shell_or_in_a_substitution_is_found( self ):
        """Verify a dump handed to a shell, to eval or in a substitution is found."""
        for command in ( 'bash -c "env"', "eval printenv", "x=$(env)", "git status && env" ): self.assertTrue( is_print( build_shell( command ) ), command )

    def test_a_dump_redirected_with_no_spaces_is_found( self ):
        """Verify a dump redirected with no spaces is found."""
        for command in ( "env>out.txt", "printenv>x", "cat<x;env>y" ): self.assertTrue( is_print( build_shell( command ) ), command )
        self.assertFalse( is_print( build_shell( "env=prod make>out.txt" ) ) )

    def test_a_dump_named_only_inside_quoted_text_is_not_one( self ):
        """Verify a dump named only inside quoted text is not one."""
        for command in ( 'git commit -m "a; env"', 'git commit -m "set the env"' ): self.assertFalse( is_print( build_shell( command ) ), command )

    def test_ordinary_commands_and_other_shapes( self ):
        """Verify ordinary commands and other shapes."""
        for command in ( "ls -la", "env=prod make", "echo $HOME" ): self.assertFalse( is_print( build_shell( command ) ), command )
        self.assertFalse( is_print( build_read( "env" ) ) )


class TheDirectCallRule( unittest.TestCase ):
    """The tests of the direct call rule."""

    def find( self, call, url=URL ):
        """Return the word the direct-call rule gives for a call."""
        return rules.find_direct_call( call, url, SOCKET, list_call_acts( call ) )

    def test_the_kernels_own_server_under_every_spelling_of_this_host( self ):
        """Verify the kernels own server under every spelling of this host."""
        for host in ( "localhost:8000", "127.0.0.1:8000", "[::1]:8000" ): self.assertEqual( self.find( build_shell( f"curl http://{host}/api/notify" ) ), "lupin", host )

    def test_a_server_elsewhere_is_matched_by_its_own_name_only( self ):
        """Verify a server elsewhere is matched by its own name only."""
        self.assertEqual( self.find( build_shell( "curl https://lupin.example:443/x" ), url="https://lupin.example" ), "lupin" )
        self.assertIsNone( self.find( build_shell( "curl http://localhost:443/x" ), url="https://lupin.example" ) )

    def test_the_kernels_socket_and_the_socket_flag( self ):
        """Verify the kernels socket and the socket flag."""
        self.assertEqual( self.find( build_shell( f"curl --unix-socket /tmp/other.sock http://x/gate" ) ), "kernel" )
        self.assertEqual( self.find( build_shell( f"python3 talk.py {SOCKET}" ) ), "kernel" )
        self.assertEqual( self.find( build_shell( f"curl --unix-socket {SOCKET} http://localhost:8000/" ) ), "kernel" )

    def test_another_server_with_a_keys_shape_is_unknown( self ):
        """Verify another server with a keys shape is unknown."""
        self.assertEqual( self.find( build_shell( "curl -H 'X-API-Key: abc' http://localhost:7999/api/notify" ) ), "unknown" )
        self.assertEqual( self.find( build_shell( "curl -H 'Authorization: Bearer abc' https://example.org" ) ), "unknown" )

    def test_another_server_with_no_key_is_not_noted( self ):
        """Verify another server with no key is not noted."""
        for command in ( "curl http://localhost:7999/health", "curl https://example.org", "ls" ): self.assertIsNone( self.find( build_shell( command ) ), command )

    def test_a_url_argument_is_read_as_a_command_is( self ):
        """Verify a url argument is read as a command is."""
        self.assertEqual( self.find( { "shape": "fetch", "tool": "fetch", "arguments": { "url": "http://127.0.0.1:8000/api/tasks" } } ), "lupin" )
        self.assertIsNone( self.find( build_read( "/work/notes.md" ) ) )

    def test_a_port_left_out_is_the_schemes_own( self ):
        """Verify a port left out is the schemes own."""
        self.assertEqual( rules.list_server_spellings( "http://localhost" ), ( "localhost:80", "127.0.0.1:80", "[::1]:80" ) )
        self.assertEqual( rules.list_server_spellings( "https://lupin.example" ), ( "lupin.example:443", ) )
        self.assertRaises( ValueError, rules.list_server_spellings, "not a url" )


class TheModes( unittest.TestCase ):
    """The tests of the modes."""

    def test_one_refuses_and_two_observe_with_nothing_else_to_set( self ):
        """Verify one refuses and two observe with nothing else to set."""
        self.assertEqual( rules.MODES, { "credential_read": "enforce", "credential_print": "observe", "direct_call": "observe" } )


if __name__ == "__main__": unittest.main()
