"""
Signed-in test client and runner helpers for test VM tests against port 8000.

Tests read the test account from `LUPIN_TEST_EMAIL` and `LUPIN_TEST_PASSWORD` in the environment. Each test starts its kernel on a settings copy whose `kernel lupin owner file` is a test-owned file holding the test account's address. Run tests through `bash -ic '…'` so `~/.bashrc` exports are loaded. Missing credentials or an unresponsive `/health` endpoint skip the test with `pytest.skip("not run: <reason>")`. Each test waits for `/health` on port 8000 before starting. A refused or reset connection triggers at most one named rerun per test function once `/health` answers. The client uses only the Python standard library and imports nothing from lupin. It signs in via `POST /auth/login` and opens `/ws/queue/<id>` with a browser session ID. It then sends the bearer token and collects server frames until closed. Account addresses, passwords, tokens, and keys are never printed or written into assertion messages.
"""
import base64
import contextlib
import functools
import json
import os
import secrets
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
from pathlib import Path

import pytest

from uhw_kernel.tests import pip_stand_in
from uhw_kernel.outbound_rules import decide_rerun
from uhw_kernel.tests.lupin_clone import SETTINGS_FILES, clone_lupin_checkout, require_checkout_unchanged
from uhw_kernel.tests.start_support import ACCOUNT_VARIABLES, LAUNCH_VALUE, add_missing_settings, replace_setting
from uhw_kernel.tests.test_kernel_testvm import SOURCE_ROOT, run_command

TEST_SERVER_URL       = "http://localhost:8000"         # the destructive-test server; port 7999 is never reached from here
REAL_KEY_FILE         = "~/.lupin/notification-api.key"
HEALTH_WAIT_SECONDS   = 90
REQUEST_SECONDS       = 15
AUTH_ANSWER_SECONDS   = 10
SUBSCRIBED_EVENTS     = [ "notification_queue_update" ]  # lupin's listener subscribes to the same
QUEUE_UPDATE          = "notification_queue_update"
BROWSER_SESSION_STEM  = "uhw-testvm"                    # any id not a persona listener's is a browser's session to Lupin (probe 6, K)
CONNECTION_ERRORS     = ( ConnectionRefusedError, ConnectionResetError, ConnectionAbortedError, BrokenPipeError )


class ServerConnectionLost( Exception ):
    """
    Raised when a test meets a refused or reset connection to port 8000.

    Also raised when the kernel records a `voice.posted` or card post with no answer. The rerun rule treats only this exception as a connection failure.
    """


class ServerRerunWarning( UserWarning ):
    """
    Warning that names a server rerun in pytest's summary.

    Allows the test report and `BUILD.md` to name each rerun.
    """


# --------------------------------------------------------------------------------------------------------------- the account


class WithheldText( str ):
    """
    String whose repr is withheld, used for the test account's address and password.

    It behaves as its underlying text in string contexts such as the sign-in body or owner file. Its repr returns '<withheld>', which pytest prints in assertion explanations, fixture values, and dict reprs. Calling str() returns a plain str with the same text, and the helper never formats it into a sentence.
    """

    def __repr__( self ):
        """
        Return a placeholder representation that withholds the object's value.

        Ensures:
            - returns the literal string "'<withheld>'".

        Raises:
            - nothing
        """
        return "'<withheld>'"


def read_test_account( environment=None ):
    """
    Requires:
        - environment maps variable names to values; None reads `os.environ`

    Ensures:
        - returns ( email, password ) of the test account, each a WithheldText, so that neither reaches a repr
        - when either variable is unset or blank the test is not run (`pytest.skip( "not run: …" )`), never passed; the
          variables' values are never written into the reason
    """
    environment = os.environ if environment is None else environment
    missing     = [ name for name in ACCOUNT_VARIABLES if not environment.get( name, "" ).strip() ]
    if missing: pytest.skip( f"not run: the test account's variable{'s' if len( missing ) > 1 else ''} {', '.join( missing )} unset (row 216, ruling 1; run through `bash -ic`)" )
    return WithheldText( environment[ ACCOUNT_VARIABLES[ 0 ] ].strip() ), WithheldText( environment[ ACCOUNT_VARIABLES[ 1 ] ] )


# ------------------------------------------------------------------------------------------------------------ the requests


def send_request( method, path, body=None, headers=None, url=TEST_SERVER_URL, timeout_seconds=REQUEST_SECONDS ):
    """
    Send one HTTP request and return the status and decoded body.

    Requires:
        - path begins with `/`; body is JSON-serializable or None; headers maps names to values

    Ensures:
        - returns `(status, body)` with body parsed as JSON when valid, else raw UTF-8 text
        - responses outside 200 to 299 are returned rather than raised

    Raises:
        - ServerConnectionLost when the connection fails, is refused, or is reset
    """
    __tracebackhide__ = True                                       # its locals can hold the sign-in body: never shown, even under `-l`
    data    = json.dumps( body ).encode() if body is not None else ( b"" if method == "POST" else None )
    request = urllib.request.Request( url + path, data=data, method=method, headers={ "Content-Type": "application/json", **( headers or {} ) } )
    try:
        with urllib.request.urlopen( request, timeout=timeout_seconds ) as answer:
            status, text = answer.status, answer.read().decode( "utf-8" )
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode( "utf-8", "replace" )
    except ( urllib.error.URLError, OSError ) as error:
        raise ServerConnectionLost( f"{method} {path.split( '?', 1 )[ 0 ]}: {type( getattr( error, 'reason', error ) ).__name__}" ) from None      # no query: it can hold the test account's address
    try:
        return status, json.loads( text )
    except ValueError:
        return status, text


def wait_for_health( url=TEST_SERVER_URL, seconds=HEALTH_WAIT_SECONDS, sleep=time.sleep ):
    """
    Wait until the test server answers HTTP 200 on GET /health.

    Ensures:
        - returns once `GET /health` answers 200
        - skips the test if `/health` does not answer 200 within `seconds`

    Raises:
        - nothing
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if send_request( "GET", "/health", url=url, timeout_seconds=5 )[ 0 ] == 200: return
        except ServerConnectionLost:
            pass
        sleep( 1 )
    pytest.skip( f"not run: port 8000 did not answer /health within {seconds} seconds (row 216, ruling 2)" )


def is_connection_failure( error ):
    """
    Return whether an error or its cause is a refused or reset connection.

    Follows only explicit causes (`__cause__`) and ignores errors raised while handling another error.

    Ensures:
        - Returns True when error, or any error it was raised from, is a refused or reset connection.
        - Returns False otherwise.

    Raises:
        - nothing
    """
    while error is not None:
        if isinstance( error, ( ServerConnectionLost, *CONNECTION_ERRORS ) ): return True
        error = error.__cause__                                       # only an error raised from a connection failure; one raised while handling it stands (review of e611966, finding 2)
    return False


def run_with_one_rerun( test_function ):
    """
    Wrap a test VM test function to retry once on a connection failure.

    Ensures:
        - waits for `/health` before the function begins, and again before a rerun
        - reruns once when `is_connection_failure` matches the raised exception
        - prints the rerun notice and emits `ServerRerunWarning` with the test name and cause
        - re-raises a second connection failure or any other failure without rerunning
        - never reruns a skipped test

    Raises:
        - nothing
    """
    @functools.wraps( test_function )
    def run( *arguments, **keywords ):
        """
        Run the wrapped test function, retrying on connection failures.

        Waits for server health before each attempt. Prints a notice and emits a ServerRerunWarning before each retry.

        Ensures:
            - Returns the result of the wrapped test function on success.

        Raises:
            - Exception when the test fails and decide_rerun returns false.
        """
        reruns = 0
        while True:
            wait_for_health()
            try:
                return test_function( *arguments, **keywords )
            except Exception as error:
                if not decide_rerun( is_connection_failure( error ), reruns ): raise
                reruns += 1
                words   = f"RERUN {reruns} of {test_function.__name__}: a connection failure to port 8000 ({type( error ).__name__}: {str( error )[ :200 ]})"
                print( words )
                warnings.warn( ServerRerunWarning( words ) )
    return run


# ---------------------------------------------------------------------------------------------------------------- the socket


class WebSocketSession:
    """
    Minimal WebSocket client built on the Python standard library.

    Sends masked JSON text frames and reads text frames for Lupin's queue socket.
    """

    def __init__( self, path, url=TEST_SERVER_URL ):
        """
        Open a WebSocket connection to path and complete the HTTP upgrade handshake.

        Ensures:
            - self.raw is an open socket upgraded to WebSocket with status 101
            - self.status_line holds the HTTP response status line

        Raises:
            - ServerConnectionLost when the connection fails or the upgrade is refused
        """
        parts     = urllib.parse.urlparse( url )
        self.host = parts.hostname
        self.port = parts.port
        try:
            self.raw = socket.create_connection( ( self.host, self.port ), timeout=10 )
            key      = base64.b64encode( os.urandom( 16 ) ).decode()
            self.raw.sendall( ( f"GET {path} HTTP/1.1\r\nHost: {self.host}:{self.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n" ).encode() )
            head = b""
            while b"\r\n\r\n" not in head:
                piece = self.raw.recv( 1 )
                if not piece: raise ConnectionResetError( "closed during the upgrade" )
                head += piece
        except OSError as error:
            raise ServerConnectionLost( f"the socket {path}: {type( error ).__name__}" ) from error
        self.status_line = head.split( b"\r\n" )[ 0 ].decode()
        if " 101 " not in self.status_line + " ":
            self.close()
            raise ServerConnectionLost( f"the socket {path}: the upgrade was answered {self.status_line!r}" )

    def send_text( self, message ):
        """Ensures: one masked text frame holding `message` as JSON is sent."""
        data, mask = json.dumps( message ).encode(), os.urandom( 4 )
        if len( data ) < 126:     size = bytes( [ 0x80 | len( data ) ] )
        elif len( data ) < 65536: size = bytes( [ 0x80 | 126 ] ) + struct.pack( ">H", len( data ) )
        else:                     size = bytes( [ 0x80 | 127 ] ) + struct.pack( ">Q", len( data ) )
        self.raw.sendall( b"\x81" + size + mask + bytes( byte ^ mask[ index % 4 ] for index, byte in enumerate( data ) ) )

    def read_exactly( self, count ):
        """
        Read exactly count bytes from the underlying socket.

        Loops over `recv` calls until the requested number of bytes arrives.

        Requires:
            - `self.raw` is an open socket.
            - `count` is a non-negative integer.

        Ensures:
            - Returns a `bytes` object of length `count`.

        Raises:
            - ConnectionResetError when the server closes the socket before `count` bytes arrive.
        """
        data = b""
        while len( data ) < count:
            piece = self.raw.recv( count - len( data ) )
            if not piece: raise ConnectionResetError( "the server closed the socket" )
            data += piece
        return data

    def receive( self, seconds ):
        """
        Read the next WebSocket frame within the given timeout.

        Ensures:
            - returns `("text", parsed JSON)` for a text frame
            - returns `("close", code or None)` for a close frame or a dropped connection
            - returns `("none", None)` when nothing arrives within `seconds`
            - answers ping frames with a pong and keeps waiting

        Raises:
            - nothing
        """
        self.raw.settimeout( seconds )
        try:
            while True:
                first, second = self.read_exactly( 2 )
                size = second & 0x7F
                if size == 126:   size = struct.unpack( ">H", self.read_exactly( 2 ) )[ 0 ]
                elif size == 127: size = struct.unpack( ">Q", self.read_exactly( 8 ) )[ 0 ]
                data   = self.read_exactly( size )
                opcode = first & 0x0F
                if opcode == 0x1: return "text", json.loads( data.decode( "utf-8" ) )
                if opcode == 0x8: return "close", struct.unpack( ">H", data[ :2 ] )[ 0 ] if len( data ) >= 2 else None
                if opcode == 0x9:
                    mask = os.urandom( 4 )
                    self.raw.sendall( bytes( [ 0x8A, 0x80 | len( data ) ] ) + mask + bytes( byte ^ mask[ index % 4 ] for index, byte in enumerate( data ) ) )
        except ( socket.timeout, TimeoutError ):
            return "none", None
        except OSError:
            return "close", None

    def close( self ):
        """
        Close the underlying raw client, ignoring any OSError.

        Ensures:
            - self.raw.close() has been called.
            - Any OSError from closing is suppressed.

        Raises:
            - nothing
        """
        try:
            self.raw.close()
        except OSError:
            pass


class SignedInClient:
    """
    Signed-in test client holding one browser-named session on Lupin's queue socket.

    Signs in with the test account on port 8000 and collects every frame in a background thread until closed. Use it as a context manager.
    """

    def __init__( self, email, password, url=TEST_SERVER_URL ):
        """
        Initialize the client with credentials and a fresh browser session ID.

        Requires:
            - email and password are the test account's, as `read_test_account` returned them

        Ensures:
            - nothing is opened until `open()` (or `with`)

        Raises:
            - nothing
        """
        self.email      = email
        self.password   = password
        self.url        = url
        self.token      = None
        self.session_id = f"{BROWSER_SESSION_STEM}-{secrets.token_hex( 4 )}"
        self.socket     = None
        self.frames     = []
        self.closed_by_server = False
        self.lock       = threading.Lock()
        self.arrived    = threading.Condition( self.lock )
        self.reader     = None
        self.stopping   = threading.Event()

    def sign_in( self ):
        """
        Sign in the test account and store the returned bearer token.

        Ensures:
            - returns the bearer token `POST /auth/login` gave the test account, stored on the client
            - fails the test with the status only when sign-in is refused

        Raises:
            - ServerConnectionLost when the connection is refused or reset
        """
        __tracebackhide__ = True                                       # this frame holds the password: never shown, even under `-l`
        status, answer = send_request( "POST", "/auth/login", body={ "email": self.email, "password": self.password }, url=self.url )
        assert status == 200 and isinstance( answer, dict ) and "tokens" in answer, f"the test account's sign-in on port 8000 was answered {status}"
        self.token = "Bearer " + answer[ "tokens" ][ "access_token" ]
        return self.token

    def open( self ):
        """
        Open the WebSocket session, authenticate it, and start collecting frames.

        Ensures:
            - signs in first when no token is held
            - opens `/ws/queue/<session_id>` and sends `auth_request` with token, session ID, and subscribed events
            - asserts the server replies with `auth_success`
            - starts a daemon thread to collect incoming frames
            - returns the client

        Raises:
            - ServerConnectionLost when the socket cannot be opened or closes before auth is answered
            - AssertionError when the auth response type is not `auth_success`
        """
        if self.token is None: self.sign_in()
        self.socket = WebSocketSession( f"/ws/queue/{self.session_id}", url=self.url )
        self.socket.send_text( { "type": "auth_request", "token": self.token, "session_id": self.session_id, "subscribed_events": SUBSCRIBED_EVENTS } )
        kind, answer = self.socket.receive( AUTH_ANSWER_SECONDS )
        if kind == "close": raise ServerConnectionLost( "the socket closed before the auth message was answered" )
        words = answer.get( "type" ) if kind == "text" else "no answer"
        assert words == "auth_success", f"the browser-named session's auth message was answered {words!r}"
        self.reader = threading.Thread( target=self.collect_frames, name=f"signed-in-client-{self.session_id}", daemon=True )
        self.reader.start()
        return self

    def collect_frames( self ):
        """
        Read incoming frames until the client or server closes.

        Runs on the reader thread and notifies `self.arrived` on every text or close frame.

        Ensures:
            - Each text frame is appended to `self.frames` in arrival order.
            - `self.closed_by_server` is set when a close frame arrives while not stopping.

        Raises:
            - nothing
        """
        while not self.stopping.is_set():
            kind, frame = self.socket.receive( 0.5 )
            if kind == "none": continue
            with self.arrived:
                if kind == "text": self.frames.append( frame )
                else:              self.closed_by_server = not self.stopping.is_set()
                self.arrived.notify_all()
            if kind == "close": return

    def wait_for_frame( self, matches, seconds ):
        """
        Requires:
            - matches is a function( frame ) -> bool

        Ensures:
            - returns the first collected frame, in arrival order, for which matches is true, waiting up to `seconds`
            - returns None when none arrived within the wait

        Raises:
            - ServerConnectionLost when the server closed the session before a match arrived
        """
        deadline = time.monotonic() + seconds
        with self.arrived:
            while True:
                found = [ frame for frame in self.frames if matches( frame ) ]
                if found: return found[ 0 ]
                if self.closed_by_server: raise ServerConnectionLost( "the server closed the signed-in client's session" )
                left = deadline - time.monotonic()
                if left <= 0: return None
                self.arrived.wait( left )

    def wait_for_notification( self, notification_id, seconds ):
        """
        Wait for a queue update frame with the given notification ID.

        Ensures:
            - Returns the notification of the first queue update frame with `id` equal to `notification_id`, or None.

        Raises:
            - nothing
        """
        frame = self.wait_for_frame( lambda frame: read_notification( frame ) is not None and read_notification( frame ).get( "id" ) == notification_id, seconds )
        return None if frame is None else read_notification( frame )

    def fetch( self, path ):
        """
        Send an authenticated GET request to path using the test account's bearer token.

        Requires:
            - the client is signed in
            - `path` begins with `/` (for example, `/api/docs/file?path=…`)

        Ensures:
            - returns `(status, body)` from the GET request

        Raises:
            - `AssertionError` when called before sign-in
        """
        assert self.token is not None, "fetch before sign-in"
        return send_request( "GET", path, headers={ "Authorization": self.token }, url=self.url )

    def close( self ):
        """
        Close the session and stop the reader thread.

        Ensures:
            - The session socket is closed and the reader thread has exited.
            - Collected frames remain readable.

        Raises:
            - nothing
        """
        self.stopping.set()
        if self.socket is not None: self.socket.close()
        if self.reader is not None: self.reader.join( timeout=5 )

    def __enter__( self ):
        """
        Enter the context manager by calling `self.open()`.

        Ensures:
            - Returns the result of `self.open()`.

        Raises:
            - any exception raised by `self.open()`.
        """
        return self.open()

    def __exit__( self, *exception ):
        """
        Close the client when exiting a context manager block.

        Ensures:
            - The client is closed via `self.close()`.
            - Returns `False` so any active exception propagates.

        Raises:
            - nothing
        """
        self.close()
        return False


def read_notification( frame ):
    """
    Extract the notification dict from a queue update frame.

    Ensures:
        - returns the frame's `notification` dict when `frame` is a queue update carrying one (lupin's live emit)
        - returns None otherwise

    Raises:
        - nothing
    """
    if not isinstance( frame, dict ) or frame.get( "type" ) != QUEUE_UPDATE: return None
    notification = frame.get( "notification" )
    return notification if isinstance( notification, dict ) else None


# ------------------------------------------------------------------------------------------------ the kernel's settings copy


def build_test_account_root( work, email, edits=None ):
    """
    Build an isolated Lupin root under work configured for a test account.

    Requires:
        - work is a temporary folder for the test.
        - email is the test account's address (`read_test_account`).
        - edits maps setting names to new values, or None to remove a setting.

    Ensures:
        - Returns a dict with keys `environment`, `root`, `settings_path`, and `owner_file`.
        - Makes the Lupin root a local clone of lupin's checkout under work (`clone_lupin_checkout`), with copies of both settings
          files, `io/tmp`, `io/write-ups`, and `kernel fleet worktree root` naming `<work>/trees`.
        - Writes email to a mode 0600 owner file and points `kernel lupin owner file` to it.
        - Keeps `kernel lupin url` on port 8000 and `kernel lupin key file` on the real key.
        - Applies edits after setting the URL, key file, and owner file.
        - Reads the host's owner file and Lupin's checkout without writing under either.
        - `environment` holds `LUPIN_ROOT` and `LUPIN_CONFIG_MGR_CLI_ARGS` for a kernel started on the copy.

    Raises:
        - nothing
    """
    work, edits = Path( work ), edits or {}
    root        = clone_lupin_checkout( work )                       # open decision 12, ruled a: a clone, never the deployed tree
    owner_file  = work / "kernel-owner-address"
    owner_file.write_text( email + "\n" )
    os.chmod( owner_file, 0o600 )
    ini, splainer = add_missing_settings( *( ( root / relative ).read_text( encoding="utf-8" ) for relative in SETTINGS_FILES ) )
    settings      = { "kernel lupin url": TEST_SERVER_URL, "kernel lupin key file": REAL_KEY_FILE, "kernel lupin owner file": str( owner_file ), **edits }
    for name, value in settings.items():
        ini = replace_setting( ini, name, value )
    settings_path = root / "src/conf/lupin-app.ini"
    settings_path.write_text( ini, encoding="utf-8" )
    ( root / "src/conf/lupin-app-splainer.ini" ).write_text( splainer, encoding="utf-8" )
    return { "environment": { "LUPIN_ROOT": str( root ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }, "root": root,
             "settings_path": settings_path, "owner_file": owner_file }


# ------------------------------------------------------------------------------------------- a kernel on the test account's copy


KERNEL_START_SECONDS = 60
KERNEL_STOP_SECONDS  = 30
FRAMES_READ_FILE     = "frames-read.jsonl"
SOCKET_VARIABLE      = "LUPIN_KERNEL_SOCKET"

# The kernel's own start, with one tap: each frame handed to the engine adapter's `parse_frame` (its only caller is the session's
# `handle_frame`) is appended to a file first, as the fakes' test of the same clause records it in process (`test_watch_turn.py`).
# The tap reads; it changes no frame and no event.
# The persona host cuts each persona's worktree from its default main checkout, `LUPIN_ROOT`, which is the test's own clone of
# lupin's checkout (open decision 12, ruled a; `lupin_clone.py`), so nothing is written under the deployed tree.
# And the kernel's own folder (socket, registry, personas, its log) is `<sys.argv[ 2 ]>/.lupin/kernel`, a home of the test's own,
# never the host's `~/.lupin/kernel` (seat 2's review of e611966, finding 3). Everything else the start reads under the home (the
# credential files, the engine's sign-in, the key) stays the host's.
KERNEL_LAUNCH = """
import json, sys
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel import kernel_service, kept_lines
from uhw_kernel import __main__ as start
kernel_home, find_directory, write_started = sys.argv[ 2 ], kernel_service.get_kernel_directory, start.write_started
kernel_service.get_kernel_directory = lambda home: find_directory( kernel_home )
kept_lines.get_kernel_directory = kernel_service.get_kernel_directory     # it holds the name by its own import and loads the registry
async def write_started_in_kernel_home( state, home, *arguments, **keywords ):
    return await write_started( state, kernel_home, *arguments, **keywords )
start.write_started = write_started_in_kernel_home
original, tap = adapter.parse_frame, open( sys.argv[ 1 ], "a", encoding="utf-8", buffering=1 )
def parse_frame( frame ):
    tap.write( json.dumps( frame ) + "\\n" )
    return original( frame )
adapter.parse_frame = parse_frame
""" + pip_stand_in.PRELUDE + """from uhw_kernel.cli import main
sys.exit( main( [ "kernel", "run" ] ) )
"""


def read_frames_read( path ):
    """
    Return parsed JSON frames written by the tap, or an empty list if absent.

    Ensures:
        - Returns every frame the tap wrote, parsed from JSON, in the order handed to the adapter.
        - Returns an empty list when the file is absent.

    Raises:
        - json.JSONDecodeError when a non-empty line is not valid JSON.
    """
    path = Path( path )
    if not path.exists(): return []
    return [ json.loads( line ) for line in path.read_text( encoding="utf-8" ).splitlines() if line.strip() ]


@contextlib.contextmanager
def run_test_account_kernel( work, edits=None ):
    """
    Run a kernel on the test account's settings copy for the duration of the context.

    Every reply and card posted by the kernel goes to the test account.

    Requires:
        - `work` is a temporary directory for the test.
        - `edits` matches the format accepted by `build_test_account_root`.

    Ensures:
        - Does not run if either test account variable is unset or port 8000 fails `/health`.
        - Builds each call's copy in a fresh subdirectory under `work` so reruns start clean.
        - Creates `<kernel home>/.lupin/kernel` in a short temporary directory to stay under the 107-byte Unix socket limit.
        - Sets `LUPIN_KERNEL_SOCKET` to the kernel's socket until the kernel stops.
        - Fails if a kernel already answers on that socket.
        - Yields `process`, `root`, `email`, `password`, `environment`, `output`, `frames_read`, and `kernel_directory` once `lupin kernel status` answers.
        - Stops the kernel with SIGTERM on exit, kills it after `KERNEL_STOP_SECONDS`, restores `LUPIN_KERNEL_SOCKET`, and removes the kernel home.
        - On an exit without an exception, asserts that lupin's checkout has the status and worktrees it had before the kernel started.

    Raises:
        - AssertionError when lupin's checkout changed while the kernel ran.
    """
    email, password = read_test_account()
    wait_for_health()
    work  = Path( work ) / secrets.token_hex( 3 )                    # each attempt on a folder of its own, so a rerun starts clean (review of 3d736af, finding A)
    built = build_test_account_root( work, email, edits )
    kernel_home      = tempfile.mkdtemp( prefix="uhw-kernel-" )
    kernel_directory = Path( kernel_home ) / ".lupin" / "kernel"
    held_socket      = os.environ.get( SOCKET_VARIABLE )
    os.environ[ SOCKET_VARIABLE ] = str( kernel_directory / "kernel.sock" )
    try:
        with require_checkout_unchanged(), start_kernel( work, built, kernel_home ) as kernel:
            yield { **kernel, "email": email, "password": password, "kernel_directory": kernel_directory }
    finally:
        if held_socket is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                   os.environ[ SOCKET_VARIABLE ] = held_socket
        shutil.rmtree( kernel_home, ignore_errors=True )


@contextlib.contextmanager
def start_kernel( work, built, kernel_home, launch=KERNEL_LAUNCH ):
    """
    Start a test kernel on the configured socket and stop it on exit.

    Requires:
        - `built` is the dict returned by `build_test_account_root`.
        - `kernel_home` is the kernel's own home directory.
        - `LUPIN_KERNEL_SOCKET` names the target socket and no kernel is listening on it.
        - `launch` is the kernel's start script, `KERNEL_LAUNCH` or a copy of it with patches of a test's own.

    Ensures:
        - Yields a dict with `process`, `root`, `environment`, `output`, and `frames_read` for the running kernel.
        - Stops the kernel process and closes its output file when the context exits.

    Raises:
        - `AssertionError` when a kernel already answers on the socket.
        - `pytest.fail.Exception` when the kernel exits early or fails to answer before the startup timeout.
    """
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment.update( built[ "environment" ], PYTHONPATH=SOURCE_ROOT, **pip_stand_in.build_stand_in( work ) )
    pip_stand_in.commit_project_file( built[ "root" ] )
    environment[ SOCKET_VARIABLE ] = os.environ[ SOCKET_VARIABLE ]
    output, frames_read = work / "kernel-output.txt", work / FRAMES_READ_FILE
    sink     = output.open( "w" )
    process  = subprocess.Popen( [ sys.executable, "-c", launch, str( frames_read ), kernel_home ], env=environment, stdout=sink, stderr=subprocess.STDOUT, text=True )
    deadline = time.monotonic() + KERNEL_START_SECONDS
    while run_command( "kernel", "status" )[ 0 ] != 0:
        if process.poll() is not None:
            sink.close()
            pytest.fail( f"`lupin kernel run` on the test account's copy ended with {process.returncode}: {output.read_text()[ -2000: ]}" )
        if time.monotonic() > deadline:
            process.kill(); sink.close()
            pytest.fail( f"`lupin kernel status` did not answer within {KERNEL_START_SECONDS} seconds" )
        time.sleep( 0.5 )
    try:
        yield { "process": process, "root": built[ "root" ], "environment": built[ "environment" ], "output": output, "frames_read": frames_read }
    finally:
        process.send_signal( signal.SIGTERM )
        try:
            process.wait( timeout=KERNEL_STOP_SECONDS )
        except subprocess.TimeoutExpired:
            process.kill()
        sink.close()


@pytest.fixture
def test_account_kernel( tmp_path ):
    """
    Yield a test account kernel with lupin's settings and the test account's owner file.

    Ensures:
        - yields the kernel from `run_test_account_kernel( tmp_path )`
        - uses lupin's existing settings except for the test account's owner file

    Raises:
        - nothing
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        yield kernel
