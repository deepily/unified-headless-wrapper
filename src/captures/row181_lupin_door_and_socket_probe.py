#!/usr/bin/env python3
"""Row 181: what Lupin's test server on port 8000 does with the kernel's side of phase 4, before the plan places a test.

Zero tokens: no engine is started and no model is called. Standard library only (its own small WebSocket client), so it
runs as the kernel would stand: one process, one socket for one persona, nothing beside it. It prints no key, token,
password or address. It never writes under lupin's checkout.

  A  the sign-in a socket needs: `/auth/login` on port 8000 with this checkout's own account from `~/.lupin/config`
  B  the socket: `ws/queue/cc-listener-<id>` opened; the auth message lupin's listener sends, with that sign-in's token;
     then the same with the kernel's key in the token's place
  C  a reply posted for that persona, as the ruled seven fields, with the kernel's key: before the socket is held, and
     while it is held; and what arrives on the socket
  D  the socket closed from this side and opened again at once
  E  the two catch-up routes with the kernel's key, with and without the persona's parameter
  F  a card as `card_post.py` builds it (five fields): to the owner with nobody connected, and to an account the server
     does not hold
  G  whether the door knows the notification type `info`: a post of that type to an account that does not exist, which
     the door refuses for its type before it looks the account up
  H  the document viewer's address, asked without a sign-in
  I  with `--watch-restart <seconds>`: port 8000 asked once a second, and a reply posted in every second it does not
     answer, so that a restart of the server, which this probe never causes, shows what a caller sees

What it changes: C and F store three low-priority notifications on port 8000 addressed to the kernel's owner (the address in
`~/.lupin/kernel-owner-address`), each marked as a probe.

    python3 src/captures/row181_lupin_door_and_socket_probe.py [--url http://localhost:8000]
"""
import base64, configparser, datetime, json, os, pathlib, socket, struct, sys, time, urllib.error, urllib.parse, urllib.request, zoneinfo

HERE       = pathlib.Path( __file__ ).resolve().parent
URL        = sys.argv[ sys.argv.index( "--url" ) + 1 ] if "--url" in sys.argv else "http://localhost:8000"
KEY_FILE   = pathlib.Path( "~/.lupin/notification-api.key" ).expanduser()
OWNER_FILE = pathlib.Path( "~/.lupin/kernel-owner-address" ).expanduser()
PERSONA_ID = "0b5e7ab1"
SENDER     = f"agy@lupin.deepily.ai#{PERSONA_ID}"
KERNEL_SENDER = "kernel@lupin.deepily.ai"
EVENTS     = [ "notification_queue_update" ]          # lupin's listener, SUBSCRIBED_EVENTS
lines      = []


SECRETS    = []


def say( text ):
    for secret in SECRETS: text = text.replace( secret, "<withheld>" )
    lines.append( text ); print( text )


def ask( method, path, query=None, headers=None, body=None ):
    """Ensures: ( status, parsed JSON or text ) of one request; a refused connection is ( None, the error's words )."""
    url     = URL + path + ( "?" + urllib.parse.urlencode( query ) if query else "" )
    data    = json.dumps( body ).encode() if body is not None else ( b"" if method == "POST" else None )
    request = urllib.request.Request( url, data=data, method=method, headers={ "Content-Type": "application/json", **( headers or {} ) } )
    try:
        with urllib.request.urlopen( request, timeout=15 ) as reply: status, text = reply.status, reply.read().decode()
    except urllib.error.HTTPError as error: status, text = error.code, error.read().decode()
    except ( urllib.error.URLError, OSError ) as error: return None, str( error )
    try: return status, json.loads( text )
    except ValueError: return status, text[ :120 ]


class Socket:
    """A WebSocket client in the standard library: one text frame out, frames in, nothing more."""

    def __init__( self, path ):
        host, port = urllib.parse.urlparse( URL ).hostname, urllib.parse.urlparse( URL ).port
        self.raw   = socket.create_connection( ( host, port ), timeout=10 )
        key        = base64.b64encode( os.urandom( 16 ) ).decode()
        self.raw.sendall( ( f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n" ).encode() )
        head = b""
        while b"\r\n\r\n" not in head: head += self.raw.recv( 1 )
        self.handshake = head.split( b"\r\n" )[ 0 ].decode()

    def send( self, message ):
        data, mask = json.dumps( message ).encode(), os.urandom( 4 )
        size       = bytes( [ 0x80 | len( data ) ] ) if len( data ) < 126 else bytes( [ 0x80 | 126 ] ) + struct.pack( ">H", len( data ) )
        self.raw.sendall( b"\x81" + size + mask + bytes( byte ^ mask[ index % 4 ] for index, byte in enumerate( data ) ) )

    def read_exactly( self, count ):
        data = b""
        while len( data ) < count:
            piece = self.raw.recv( count - len( data ) )
            if not piece: raise ConnectionError( "closed" )
            data += piece
        return data

    def receive( self, seconds ):
        """Ensures: ( 'text', parsed ) for a text frame, ( 'close', code ) for a close, ( 'none', None ) at the timeout."""
        self.raw.settimeout( seconds )
        try:
            while True:
                first, second = self.read_exactly( 2 )
                size = second & 0x7F
                if size == 126: size = struct.unpack( ">H", self.read_exactly( 2 ) )[ 0 ]
                elif size == 127: size = struct.unpack( ">Q", self.read_exactly( 8 ) )[ 0 ]
                data = self.read_exactly( size )
                if first & 0x0F == 0x1: return "text", json.loads( data.decode() )
                if first & 0x0F == 0x8: return "close", struct.unpack( ">H", data[ :2 ] )[ 0 ] if len( data ) >= 2 else None
        except ( socket.timeout, TimeoutError ): return "none", None
        except ( ConnectionError, OSError ): return "close", None

    def close( self ):
        try: self.raw.close()
        except OSError: pass


def open_socket( token, label ):
    """Ensures: ( socket or None, what the server answered the auth message )."""
    try: client = Socket( f"/ws/queue/cc-listener-{PERSONA_ID}" )
    except OSError as error: say( f"B  {label}: the socket could not be opened: {error}" ); return None, None
    client.send( { "type": "auth_request", "token": token, "session_id": f"cc-listener-{PERSONA_ID}", "subscribed_events": EVENTS } )
    kind, answer = client.receive( 10 )
    words = answer.get( "type" ) if kind == "text" else f"{kind} {answer}"
    extra = sorted( key for key in answer if key != "type" ) if kind == "text" else []
    say( f"B  {label}: handshake `{client.handshake}`; the auth message answered `{words}`, with the fields {extra}" )
    return ( client if words == "auth_success" else ( client.close() or None ) ), words


def post_reply( key, owner, label ):
    query = { "message": f"Row 181 probe ({label}): a spoken reply. No answer is needed.", "abstract": "Row 181 probe.", "job_id": PERSONA_ID,
              "priority": "low", "type": "task", "target_user": owner, "sender_id": SENDER }
    status, reply = ask( "POST", "/api/notify", query, { "X-API-Key": key } )
    shown = { name: reply.get( name ) for name in ( "status", "delivered", "delivery_path" ) } if isinstance( reply, dict ) else reply
    say( f"C  a reply posted {label}: HTTP {status}; {shown}; notification_id {'present' if isinstance( reply, dict ) and reply.get( 'notification_id' ) else 'absent'}" )


def main():
    now = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    say( f"row181 Lupin's door and a persona's socket · {socket.gethostname().split( '.' )[ 0 ]} · {now:%Y-%m-%d %H:%M} US East Coast · {URL}" )
    key   = KEY_FILE.read_text().strip()
    owner = OWNER_FILE.read_text().strip() if OWNER_FILE.exists() else None
    SECRETS.extend( word for word in ( key, owner ) if word )
    say( f"   the kernel's key file: read; the owner file: {'read' if owner else 'ABSENT'}" )

    configuration = configparser.ConfigParser(); configuration.read( os.path.expanduser( "~/.lupin/config" ) )
    project = HERE.parents[ 1 ].name
    token   = None
    if project in configuration:
        status, reply = ask( "POST", "/auth/login", body={ "email": configuration[ project ][ "email" ], "password": configuration[ project ][ "password" ] } )
        token = "Bearer " + reply[ "tokens" ][ "access_token" ] if status == 200 and isinstance( reply, dict ) and "tokens" in reply else None
        say( f"A  `/auth/login` with this checkout's own account: HTTP {status}; a token {'was' if token else 'was not'} given" )
    else:
        say( f"A  `~/.lupin/config` holds no section for {project}: no sign-in tried" )

    if owner: post_reply( key, owner, "with no socket held" )

    _, _ = open_socket( key, "the kernel's key as the token" )
    client = None
    if token: client, _ = open_socket( token, "the sign-in's token" )
    if client:
        kind, frame = client.receive( 2 )
        say( f"B  nothing sent for 2 seconds: the socket gave `{kind}`" + ( f" {sorted( frame )}" if kind == "text" else "" ) )
        if owner:
            post_reply( key, owner, "with the socket held" )
            for _ in range( 4 ):
                kind, frame = client.receive( 3 )
                if kind != "text": say( f"C  on the socket: `{kind}`" ); break
                inner = frame.get( "notification" ) or frame.get( "data" ) or {}
                say( f"C  on the socket: a frame of type `{frame.get( 'type' )}`, fields {sorted( frame )}; inside: job_id {inner.get( 'job_id' ) if isinstance( inner, dict ) else None!r}, "
                     f"type {( inner.get( 'type' ) or inner.get( 'notification_type' ) ) if isinstance( inner, dict ) else None!r}, sender given: {bool( isinstance( inner, dict ) and inner.get( 'sender_id' ) )}" )
        client.close()
        started = time.monotonic()
        again, words = open_socket( token, "closed from this side and opened again at once" )
        say( f"D  the second socket was answered in {time.monotonic() - started:.2f} seconds" )
        if again: again.close()

    for path, query in ( ( "/api/notifications/answers-owed", None ), ( "/api/notifications/answers-owed", { "persona": PERSONA_ID } ), ( "/api/dm/list", None ), ( "/api/dm/list", { "recipient_session_hash8": PERSONA_ID } ) ):
        status, reply = ask( "GET", path, query, { "X-API-Key": key } )
        shape = sorted( reply ) if isinstance( reply, dict ) else ( f"a list of {len( reply )}" if isinstance( reply, list ) else reply )
        say( f"E  GET {path}{' ' + str( sorted( query ) ) if query else ''} with the kernel's key: HTTP {status}; {shape}" )

    if owner:
        for label, target in ( ( "to the owner, nobody connected", owner ), ( "to an account the server does not hold", "nobody@example.invalid" ) ):
            query = { "message": "Row 181 probe: a card. No answer is needed.", "priority": "low", "type": "alert", "target_user": target, "sender_id": KERNEL_SENDER }
            status, reply = ask( "POST", "/api/notify", query, { "X-API-Key": key } )
            shown = { name: reply.get( name ) for name in ( "status", "delivered", "delivery_path", "detail" ) if name in reply } if isinstance( reply, dict ) else reply
            say( f"F  a card {label}: HTTP {status}; {shown}" )

    for word in ( "info", "no-such-type" ):
        status, reply = ask( "POST", "/api/notify", { "message": "Row 181 probe.", "priority": "low", "type": word, "target_user": "nobody@example.invalid", "sender_id": KERNEL_SENDER }, { "X-API-Key": key } )
        say( f"G  type `{word}` to an account that does not exist: HTTP {status}; {str( reply.get( 'detail' ) if isinstance( reply, dict ) else reply )[ :110 ]}" )

    for path in ( "/app/docs?path=lupin/io/tmp/no-such-file.md", "/api/docs/render?path=lupin/io/tmp/no-such-file.md" ):
        status, reply = ask( "GET", path )
        say( f"H  GET {path} with no sign-in: HTTP {status}; {'a page of ' + str( len( reply ) ) + ' characters shown' if isinstance( reply, str ) else sorted( reply ) if isinstance( reply, dict ) else reply}" )

    if "--watch-restart" in sys.argv:
        seconds, down_since, gaps = int( sys.argv[ sys.argv.index( "--watch-restart" ) + 1 ] ), None, 0
        say( f"I  watching port 8000 for {seconds} seconds, one request a second" )
        for tick in range( seconds ):
            began = time.monotonic()
            status, reply = ask( "GET", "/health" )
            took = time.monotonic() - began
            if status != 200 and down_since is None:
                down_since, gaps = time.monotonic(), gaps + 1
                say( f"I  second {tick}: `/health` gave {status}: {str( reply )[ :70 ]} (after {took:.1f} s)" )
                if owner:
                    began = time.monotonic()
                    query = { "message": "Row 181 probe (during a restart): a spoken reply. No answer is needed.", "abstract": "Row 181 probe.", "job_id": PERSONA_ID, "priority": "low", "type": "task", "target_user": owner, "sender_id": SENDER }
                    status, reply = ask( "POST", "/api/notify", query, { "X-API-Key": key } )
                    say( f"I  a reply posted in that second: HTTP {status}: {str( reply )[ :70 ]} (after {time.monotonic() - began:.1f} s)" )
            elif status == 200 and down_since is not None:
                say( f"I  second {tick}: `/health` answers again, {time.monotonic() - down_since:.1f} seconds after it first failed" )
                down_since = None
            time.sleep( max( 0, 1 - took ) )
        say( f"I  restarts seen: {gaps}" + ( "; still down at the end" if down_since is not None else "" ) )

    out = HERE / "out" / f"row181-lupin-door-and-socket-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt"
    out.write_text( "\n".join( lines ) + "\n" )
    print( f"\nwritten: {out}" )


if __name__ == "__main__":
    main()
