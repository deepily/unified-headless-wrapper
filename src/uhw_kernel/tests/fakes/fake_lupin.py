"""
A fake Lupin for the kernel's start: one route, `GET /api/tasks/approval-settings`, answered as a script says.
It listens on an ephemeral port of the loopback address, in a thread of the test; no network beyond that.

Modes: `ok` answers 200 with an approver map; `unauthorized` 401; `error` 500; `empty` 200 with no map; `slow` waits too
long for any client's time limit. The headers of each request are kept, so a test can see the key travel and see nothing
else travel.
"""

import http.server
import json
import threading
import time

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
        fake                   = self

        class Handler( http.server.BaseHTTPRequestHandler ):

            def do_GET( self ):
                fake.requests.append( ( self.command, self.path, dict( self.headers ) ) )
                if fake.mode == "slow": time.sleep( fake.slow_seconds )
                status, body = fake.answer()
                payload      = json.dumps( body ).encode()
                self.send_response( status )
                self.send_header( "Content-Type", "application/json" )
                self.send_header( "Content-Length", str( len( payload ) ) )
                self.end_headers()
                try: self.wfile.write( payload )
                except OSError: pass

            def log_message( self, *arguments ):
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
        if self.mode == "error":        return 500, { "detail": "boom" }
        if self.mode == "empty":        return 200, { "approvers": [] }
        return 200, { "approvers": [ "chief_of_staff" ], "approver_accounts": self.approver_accounts }

    def __enter__( self ):
        self.thread.start()
        return self

    def __exit__( self, *arguments ):
        self.server.shutdown()
        self.server.server_close()
