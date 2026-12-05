"""
The test's signed-in client on the test VM, and the rules every test of phase 4 that runs against port 8000 follows.

Shared by the test VM tests of Kernel-3's outbound clauses (seat 1: Kernel-3's own line, Voice-6, Voice-2, Voice-3; seat 3:
Card-2, Console-2, Log-6). Rulings it serves, all in the Phase 1 spec's amendments of 2026-12-02:

    row 216, ruling 1   the human connected is the test account the environment holds: `LUPIN_TEST_EMAIL` and
                        `LUPIN_TEST_PASSWORD` (Rick, 2026-12-02, probe 6); a test starts its kernel on a copy of the settings
                        whose `kernel lupin owner file` is a file of the test's own, holding that account's address; a test
                        that finds either variable unset is not run, never passed
    row 216, ruling 2   each test waits for `/health` on port 8000 before it begins; a refused or reset connection is run
                        again once, when `/health` answers, and the rerun is named; any other failure stands
    row 219, points 4, 5  one rerun for each test function in a run; a test that cannot run is reported as not run and holds
                        the stop

"Not run" is spelled `pytest.skip( "not run: <reason>" )`: pytest's skip is a test that did not run, and the report lists every
one of them as not run, holding the stop (row 219, point 5). It is never a pass.

The client is the probe's (planning's `src/captures/row211_human_connected_probe.py`, measured 2026-12-02 20:42): it signs in
with `POST /auth/login`, opens a session on `/ws/queue/<id>` whose id is named as a browser's (not a persona listener's), sends the
auth message with the bearer token, and collects every frame the server sends until it is closed. Standard library only: the
builder's environment has no WebSocket package. Nothing from lupin is imported. Neither the address, the password, the token
nor the key is printed or written into an assertion's words.

Run through `bash -ic '…'` so that `~/.bashrc`'s exports are read.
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

from uhw_kernel.outbound_rules import decide_rerun
from uhw_kernel.tests.start_support import ACCOUNT_VARIABLES, LAUNCH_VALUE, LUPIN_CHECKOUT, add_missing_settings, read_real_settings, replace_setting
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
    A test met a refused or reset connection to port 8000, or saw the kernel record a post that met one (a `voice.posted` or a
    card post with no answer at all). The rerun rule treats it, and only it, as a connection failure.
    """


class ServerRerunWarning( UserWarning ):
    """The warning that names a rerun in pytest's summary, so that the report and `BUILD.md` can name each one (ruling 2)."""


# --------------------------------------------------------------------------------------------------------------- the account


class WithheldText( str ):
    """
    A text whose repr is withheld: the test account's address and password. Its value is the text itself wherever it is used as
    a text (the sign-in's body, the owner file); its repr, which pytest prints in an assertion's explanation, a fixture's value or
    a dict's repr, is `'<withheld>'`. `str()` of it gives a plain `str` holding the same text, so nothing writes it by accident:
    the helper never formats it into a sentence.
    """

    def __repr__( self ):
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
    Requires:
        - path begins with `/`; body is a JSON-able value or None; headers maps names to values

    Ensures:
        - returns ( status, body as JSON when it parses, else the raw text ) of one request to the server
        - an answer outside 200 to 299 is returned, not raised

    Raises:
        - ServerConnectionLost when the connection is refused or reset, or cannot be made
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
    Ensures:
        - returns once `GET /health` answers 200 (row 216, ruling 2)
        - when it has not answered within `seconds` the test is not run, never passed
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
    """Ensures: True when the error, or any error it was raised from, is a refused or reset connection (ruling 2)."""
    while error is not None:
        if isinstance( error, ( ServerConnectionLost, *CONNECTION_ERRORS ) ): return True
        error = error.__cause__                                       # only an error raised from a connection failure; one raised while handling it stands (review of e611966, finding 2)
    return False


def run_with_one_rerun( test_function ):
    """
    Wraps a test VM test function (row 216, ruling 2; row 219, point 4).

    Ensures:
        - waits for `/health` before the function begins, and again before a rerun
        - a function that fails on a connection failure (`is_connection_failure`) runs once more; the rerun is named by a
          `ServerRerunWarning` warning carrying the test's name and the cause, and printed (shown by `-rA` or `-s`)
        - a second connection failure, and any other failure, stands; a skip ("not run") is never rerun
    """
    @functools.wraps( test_function )
    def run( *arguments, **keywords ):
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
    """A WebSocket client in the standard library: text frames out (masked), text frames in. Enough for Lupin's queue socket."""

    def __init__( self, path, url=TEST_SERVER_URL ):
        """
        Raises:
            - ServerConnectionLost when the connection cannot be made or the upgrade is refused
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
        data = b""
        while len( data ) < count:
            piece = self.raw.recv( count - len( data ) )
            if not piece: raise ConnectionResetError( "the server closed the socket" )
            data += piece
        return data

    def receive( self, seconds ):
        """
        Ensures:
            - ( "text", parsed JSON ) for a text frame; ( "close", code or None ) for a close frame or a cut connection;
              ( "none", None ) when nothing arrived within `seconds`; a ping is answered and not returned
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
        try:
            self.raw.close()
        except OSError:
            pass


class SignedInClient:
    """
    The test's signed-in client (open decision 6): the test account signed in to port 8000, holding one browser-named session on
    Lupin's queue socket, collecting every frame in a thread of its own until it is closed. Use it as a context manager.
    """

    def __init__( self, email, password, url=TEST_SERVER_URL ):
        """
        Requires:
            - email and password are the test account's, as `read_test_account` returned them

        Ensures:
            - nothing is opened until `open()` (or `with`)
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
        Ensures:
            - returns the bearer token `POST /auth/login` gave the test account, kept on the client
            - fails the test, with the status only, when the sign-in is refused

        Raises:
            - ServerConnectionLost on a refused or reset connection
        """
        __tracebackhide__ = True                                       # this frame holds the password: never shown, even under `-l`
        status, answer = send_request( "POST", "/auth/login", body={ "email": self.email, "password": self.password }, url=self.url )
        assert status == 200 and isinstance( answer, dict ) and "tokens" in answer, f"the test account's sign-in on port 8000 was answered {status}"
        self.token = "Bearer " + answer[ "tokens" ][ "access_token" ]
        return self.token

    def open( self ):
        """
        Ensures:
            - signs in when not yet signed in; opens `/ws/queue/<session id>`; sends the auth message with the token, this
              session's id and the subscribed events; asserts the answer is `auth_success`; then collects frames in a thread
            - returns the client

        Raises:
            - ServerConnectionLost when the socket cannot be opened, or closes before the auth message is answered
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
        """The reader thread: every text frame is appended to `frames`, in arrival order, until the client or the server closes."""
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
        """Ensures: the `notification` of the first queue update frame whose notification's `id` is `notification_id`, or None."""
        frame = self.wait_for_frame( lambda frame: read_notification( frame ) is not None and read_notification( frame ).get( "id" ) == notification_id, seconds )
        return None if frame is None else read_notification( frame )

    def fetch( self, path ):
        """
        Requires:
            - the client is signed in; path begins with `/` (the document viewer's `/api/docs/file?path=…`, say)

        Ensures:
            - returns ( status, body ) of a GET with the test account's bearer token
        """
        assert self.token is not None, "fetch before sign-in"
        return send_request( "GET", path, headers={ "Authorization": self.token }, url=self.url )

    def close( self ):
        """Ensures: the session is closed and the reader thread ended; the collected frames stay readable."""
        self.stopping.set()
        if self.socket is not None: self.socket.close()
        if self.reader is not None: self.reader.join( timeout=5 )

    def __enter__( self ):
        return self.open()

    def __exit__( self, *exception ):
        self.close()
        return False


def read_notification( frame ):
    """Ensures: the frame's `notification` dict when it is a queue update frame carrying one (lupin's live emit), else None."""
    if not isinstance( frame, dict ) or frame.get( "type" ) != QUEUE_UPDATE: return None
    notification = frame.get( "notification" )
    return notification if isinstance( notification, dict ) else None


# ------------------------------------------------------------------------------------------------ the kernel's settings copy


def build_test_account_root( work, email, edits=None ):
    """
    Requires:
        - work is a temporary folder of the test; email is the test account's address (`read_test_account`)
        - edits maps a setting's name to its new value (None removes it), applied after the owner file

    Ensures (row 216, ruling 1):
        - returns { "environment", "root", "settings_path", "owner_file" }: a Lupin root under work holding a copy of lupin's two
          settings files and both documents folders (`io/tmp`, `io/write-ups`); in the copy, `kernel lupin owner file` names a
          file of the test's own holding the test account's address; `kernel lupin url` stays port 8000 and `kernel lupin key
          file` the real key, so the kernel posts with its own key to the test account and never to the owner
        - the host's owner file and lupin's checkout are only read; the owner file the test writes is mode 0600
        - `environment` holds `LUPIN_ROOT` and `LUPIN_CONFIG_MGR_CLI_ARGS` for a kernel started on the copy
    """
    work, edits = Path( work ), edits or {}
    root        = work / "lupin"
    ( root / "src/conf" ).mkdir( parents=True )
    ( root / "io/tmp" ).mkdir( parents=True )
    ( root / "io/write-ups" ).mkdir()
    owner_file = work / "kernel-owner-address"
    owner_file.write_text( email + "\n" )
    os.chmod( owner_file, 0o600 )
    ini, splainer = add_missing_settings( *read_real_settings() )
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
# One more test-only change: the persona host cuts each persona's worktree from lupin's checkout (`sys.argv[ 2 ]`), as it does for
# the earlier test VM tests whose kernel runs with `LUPIN_ROOT` on that checkout, and not from the copy's root, which is no git
# checkout (seat 3's report, fault 1). The copy still holds the settings and the documents. No `git init` is run anywhere.
# And the kernel's own folder (socket, registry, personas, its log) is `<sys.argv[ 3 ]>/.lupin/kernel`, a home of the test's own,
# never the host's `~/.lupin/kernel` (seat 2's review of e611966, finding 3). Everything else the start reads under the home (the
# credential files, the engine's sign-in, the key) stays the host's.
KERNEL_LAUNCH = """
import json, sys
from pathlib import Path
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel import persona_host, kernel_service
from uhw_kernel import __main__ as start
kernel_home, find_directory, write_started = sys.argv[ 3 ], kernel_service.get_kernel_directory, start.write_started
kernel_service.get_kernel_directory = lambda home: find_directory( kernel_home )
async def write_started_in_kernel_home( state, home, *arguments, **keywords ):
    return await write_started( state, kernel_home, *arguments, **keywords )
start.write_started = write_started_in_kernel_home
original, tap = adapter.parse_frame, open( sys.argv[ 1 ], "a", encoding="utf-8", buffering=1 )
def parse_frame( frame ):
    tap.write( json.dumps( frame ) + "\\n" )
    return original( frame )
adapter.parse_frame = parse_frame
checkout, build_host = Path( sys.argv[ 2 ] ), persona_host.PersonaHost.__init__
def build_host_on_checkout( self, *arguments, **keywords ):
    if keywords.get( "find_main_checkout" ) is None: keywords[ "find_main_checkout" ] = lambda project: checkout
    build_host( self, *arguments, **keywords )
persona_host.PersonaHost.__init__ = build_host_on_checkout
from uhw_kernel.cli import main
sys.exit( main( [ "kernel", "run" ] ) )
"""


def read_frames_read( path ):
    """Ensures: every frame the tap wrote, parsed, in the order the adapter was handed them; [] when the file is absent."""
    path = Path( path )
    if not path.exists(): return []
    return [ json.loads( line ) for line in path.read_text( encoding="utf-8" ).splitlines() if line.strip() ]


@contextlib.contextmanager
def run_test_account_kernel( work, edits=None ):
    """
    A running kernel started by `lupin kernel run` on the test account's copy of the settings (`build_test_account_root`), so
    that every reply and card it posts goes to the test account and never to the owner (row 216, ruling 1).

    Requires:
        - work is a temporary folder of the test; edits as `build_test_account_root` takes them (a lower spill threshold, say)

    Ensures:
        - not run when either test account variable is unset, or when port 8000 does not answer `/health` (rulings 1 and 2)
        - each call builds its copy in a new folder under work, so ruling 2's rerun never meets the first attempt's copy or tap file
        - the kernel's own folder is `<kernel home>/.lupin/kernel` under a short temporary folder of its own (a Unix socket's
          path is limited to 107 bytes, which pytest's `tmp_path` overruns), never the host's; `LUPIN_KERNEL_SOCKET` names its
          socket, for the kernel and for `lupin …` commands run in this process, until the kernel is stopped
        - fails when a kernel already answers on that socket, so the test never fights a running one
        - yields { "process", "root", "email", "password", "environment", "output", "frames_read", "kernel_directory" } once
          `lupin kernel status` answers: `root` is the copy's Lupin root (documents land under its `io/tmp` and `io/write-ups`),
          `output` the file holding the kernel's standard output and error, `frames_read` the tap's file (`read_frames_read`),
          `kernel_directory` the kernel's own folder
        - stops the kernel with SIGTERM afterwards, killing it after KERNEL_STOP_SECONDS; restores `LUPIN_KERNEL_SOCKET`; removes
          the kernel's home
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
        with start_kernel( work, built, kernel_home ) as kernel:
            yield { **kernel, "email": email, "password": password, "kernel_directory": kernel_directory }
    finally:
        if held_socket is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                   os.environ[ SOCKET_VARIABLE ] = held_socket
        shutil.rmtree( kernel_home, ignore_errors=True )


@contextlib.contextmanager
def start_kernel( work, built, kernel_home ):
    """
    Requires:
        - built is `build_test_account_root`'s answer; kernel_home the kernel's own home; `LUPIN_KERNEL_SOCKET` already names its socket

    Ensures:
        - yields { "process", "root", "environment", "output", "frames_read" } of a kernel serving on that socket, and stops it
    """
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment.update( built[ "environment" ], PYTHONPATH=SOURCE_ROOT )
    environment[ SOCKET_VARIABLE ] = os.environ[ SOCKET_VARIABLE ]
    output, frames_read = work / "kernel-output.txt", work / FRAMES_READ_FILE
    sink     = output.open( "w" )
    process  = subprocess.Popen( [ sys.executable, "-c", KERNEL_LAUNCH, str( frames_read ), LUPIN_CHECKOUT, kernel_home ], env=environment, stdout=sink, stderr=subprocess.STDOUT, text=True )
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
    """Ensures: `run_test_account_kernel` on lupin's settings as they are, but for the test account's owner file (ruling 1)."""
    with run_test_account_kernel( tmp_path ) as kernel:
        yield kernel
