"""
Stand-ins for the shim's tests: a gate server on a Unix socket, and an environment.

The server records every request it receives and answers with what the test set. It lives in a temporary folder the test owns, so no kernel and no port is reached.
"""
import http.server
import json
import os
import shutil
import socketserver
import tempfile
import threading

import pytest

from uhw_kernel.shim import jetski_family_hook as shim

PERSONA = "ab12cd34"


class StandInServer( socketserver.ThreadingMixIn, socketserver.UnixStreamServer ):
    """
    A gate server on a Unix socket that records what it is sent.

    Ensures:
        - `requests` holds one dict of method, path, headers and parsed body for each request, in arrival order.
        - `answers` is a list of ( status, body text ) pairs, handed out in order; the last one repeats.
    """
    daemon_threads = True

    def __init__( self, socket_path, answers ):
        """
        Bind the socket and start serving on a thread.

        Requires:
            - socket_path is a path in a folder that exists and holds no file of that name.
            - answers is a non-empty list of ( status, body text ) pairs.

        Ensures:
            - The server accepts connections when this returns.

        Raises:
            - OSError when the socket path cannot be bound
        """
        self.requests = []
        self.answers  = list( answers )
        super().__init__( socket_path, StandInHandler )
        self.thread = threading.Thread( target=self.serve_forever, daemon=True )
        self.thread.start()

    def take_answer( self ):
        """
        Hand out the next answer.

        Ensures:
            - Returns the next pair, or the last one again when none is left.

        Raises:
            - nothing
        """
        return self.answers.pop( 0 ) if len( self.answers ) > 1 else self.answers[ 0 ]

    def stop( self ):
        """
        Stop serving and close the socket.

        Ensures:
            - The listening socket is closed.

        Raises:
            - nothing
        """
        self.shutdown()
        self.server_close()


class StandInHandler( http.server.BaseHTTPRequestHandler ):
    """Answer one request from the stand-in server's list and record it."""

    def log_message( self, *arguments ):
        """
        Say nothing on standard error.

        Ensures:
            - Nothing is written.

        Raises:
            - nothing
        """

    def do_POST( self ):
        """
        Record the request and answer it.

        Ensures:
            - The request is appended to the server's `requests`.
            - The reply carries the status and the text of the next answer.

        Raises:
            - ValueError when the request body is not JSON
        """
        length = int( self.headers.get( "Content-Length", "0" ) )
        body   = json.loads( self.rfile.read( length ) )
        self.server.requests.append( { "method": self.command, "path": self.path, "headers": dict( self.headers.items() ), "body": body } )
        status, text = self.server.take_answer()
        data = text.encode( "utf-8" )
        self.send_response( status )
        self.send_header( "Content-Type", "application/json" )
        self.send_header( "Content-Length", str( len( data ) ) )
        self.end_headers()
        self.wfile.write( data )

    def address_string( self ):
        """
        Give a fixed name, since a Unix socket has no client address.

        Ensures:
            - Returns the word `unix`.

        Raises:
            - nothing
        """
        return "unix"


def build_environment( socket_path, retry_seconds="0", decision="deny", **extra ):
    """
    Build the environment the launch gives the shim.

    Requires:
        - socket_path is a string.

    Ensures:
        - Returns a dict of the policy variables, the persona, the engine, the socket, the build and the contract number.
        - Each keyword in `extra` is added, overriding any variable of the same name.

    Raises:
        - nothing
    """
    environment = { shim.RETRY_SECONDS_VARIABLE: retry_seconds, shim.DECISION_VARIABLE: decision, shim.PERSONA_VARIABLE: PERSONA,
                    shim.ENGINE_VARIABLE: "agy", shim.SOCKET_VARIABLE: str( socket_path ), shim.BUILD_VARIABLE: "0.9.1", shim.CONTRACT_VARIABLE: "1" }
    environment.update( extra )
    return environment


def find_kept_file( home ):
    """
    Give the path of the persona's kept-lines file under a home folder.

    Ensures:
        - Returns the path the shim writes, whether or not the file exists.

    Raises:
        - nothing
    """
    return os.path.join( shim.find_state_folder( { shim.PERSONA_VARIABLE: PERSONA }, str( home ) ), shim.KEPT_LINES_FILE )


@pytest.fixture
def socket_folder():
    """
    Give a short temporary folder, so a socket path stays inside the length limit.

    Ensures:
        - Yields the path of a new empty folder, and removes it afterwards.

    Raises:
        - OSError when the folder cannot be made
    """
    folder = tempfile.mkdtemp( prefix="shim" )
    yield folder
    shutil.rmtree( folder, ignore_errors=True )
