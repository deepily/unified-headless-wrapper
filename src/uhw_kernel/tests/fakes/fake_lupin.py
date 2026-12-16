"""
Fake Lupin HTTP server for testing kernel startup.

It listens on an ephemeral loopback port in a background thread and serves scripted responses for `GET /api/tasks/approval-settings`.
The 200 response matches Lupin's shape, placing `value` and `source` inside `approver_accounts`.
Modes cover `ok`, `unauthorized`, `forbidden`, `error`, `empty`, `flat`, `slow`, `cut`, and `garbage` responses.
Each request's method, path, and headers are recorded so tests can inspect what was sent.
"""

import http.server
import json
import threading
import time

OWED_PATH = "/api/tasks"

APPROVER_ACCOUNTS = { "owner@example.org": "chief_of_staff" }


class FakeLupin:
    """A loopback HTTP server with a scripted answer. Use as a context manager."""

    def __init__( self, mode="ok", approver_accounts=None, slow_seconds=3.0 ):
        """
        Requires:
            - mode is ok, unauthorized, error, empty or slow
        """
        self.mode              = mode
        self.approver_accounts = APPROVER_ACCOUNTS if approver_accounts is None else approver_accounts
        self.slow_seconds      = slow_seconds
        self.requests          = []
        self.owed_tasks        = []
        fake                   = self

        class Handler( http.server.BaseHTTPRequestHandler ):

            """
            Serve HTTP GET requests according to the enclosing fake server's mode.

            Records each incoming request on the fake, applies any configured delay or malformed response mode, and otherwise replies with JSON from fake.answer(). Suppresses default request logging.
            """
            def do_GET( self ):
                """
                Record an incoming HTTP GET request and reply according to the fake server mode.

                In "slow" mode, delays the response by slow_seconds. In "cut" or "garbage" mode, writes raw malformed bytes and closes the connection.

                Ensures:
                    - Appends (command, path, headers) to fake.requests.
                    - Writes raw truncated or non-HTTP bytes and closes the connection in "cut" or "garbage" mode.
                    - Otherwise sends the status and JSON-encoded body from fake.answer(), ignoring OSError on write.

                Raises:
                    - nothing
                """
                fake.requests.append( ( self.command, self.path, dict( self.headers ) ) )
                if fake.mode == "slow": time.sleep( fake.slow_seconds )
                if fake.mode in ( "cut", "garbage" ):
                    self.close_connection = True
                    raw = b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n{\"app" if fake.mode == "cut" else b"NOT HTTP AT ALL\r\n\r\n"
                    self.wfile.write( raw )
                    return
                status, body = fake.answer_owed_set() if self.path.split( "?" )[ 0 ] == OWED_PATH else fake.answer()
                payload      = json.dumps( body ).encode()
                self.send_response( status )
                self.send_header( "Content-Type", "application/json" )
                self.send_header( "Content-Length", str( len( payload ) ) )
                self.end_headers()
                try: self.wfile.write( payload )
                except OSError: pass

            def log_message( self, *arguments ):
                """
                Discard a log message without producing output.

                Ensures:
                    - No action is taken and None is returned.

                Raises:
                    - nothing
                """
                pass

        self.server = http.server.ThreadingHTTPServer( ( "127.0.0.1", 0 ), Handler )
        self.server.daemon_threads = True
        self.thread = threading.Thread( target=self.server.serve_forever, daemon=True )

    @property
    def url( self ):
        """Ensures: returns the address the kernel's `kernel lupin url` names."""
        return f"http://127.0.0.1:{self.server.server_address[ 1 ]}"

    def answer( self ):
        """Ensures: returns ( status, body ) for the mode."""
        if self.mode == "unauthorized": return 401, { "detail": "Invalid API key" }
        if self.mode == "forbidden":    return 403, { "detail": "Forbidden" }
        if self.mode == "error":        return 500, { "detail": "boom" }
        if self.mode == "empty":        return 200, { "approvers": [] }
        if self.mode == "flat":         return 200, { "approver_accounts": self.approver_accounts }
        return 200, { "approvers": { "value": [ "chief_of_staff" ], "source": "file" },
                      "approver_accounts": { "value": self.approver_accounts, "source": "file" } }

    def answer_owed_set( self ):
        """Ensures: the mode's refusal, else `owed_tasks`, as ( status, body )."""
        if self.mode in ( "unauthorized", "forbidden", "error" ): return self.answer()
        return 200, { "tasks": self.owed_tasks, "count": len( self.owed_tasks ) }

    def __enter__( self ):
        """
        Start the instance thread and return self.

        Ensures:
            - self.thread is started.
            - Returns self.

        Raises:
            - nothing
        """
        self.thread.start()
        return self

    def __exit__( self, *arguments ):
        """
        Shut down and close the fake server when leaving the context manager.

        Ensures:
            - Stops the server loop and closes its underlying socket.
            - Returns None so any exception from the context block propagates.

        Raises:
            - nothing
        """
        self.server.shutdown()
        self.server.server_close()
