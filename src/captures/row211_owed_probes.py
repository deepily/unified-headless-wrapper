#!/usr/bin/env python3
"""
Row 211: the probes the plan for phase 4 still owed after 2026-12-04, each as the kernel will stand.

Zero tokens. Run on the test VM against the destructive-test server (port 8000). The persona's socket is held with the service sign-in
(the `[lupin]` section of `~/.lupin/config`, as the service sign-in ruling has it), posts carry the kernel's key, and the human is the
test account (`LUPIN_TEST_EMAIL`, `LUPIN_TEST_PASSWORD`), never the owner. Each sign-in is made once: five refusals in fifteen minutes
lock an account (section A). No password, token or key is printed, and the test account's address is withheld.

  A  what locks an account at `/auth/login` (lupin's two settings, read from its file; nothing is posted)
  B  a message a signed-in person types to the persona, as Lupin's web client posts it, under three targets; the frame on the persona's socket
  C  a question the persona asks, answered by the person: the frames on the socket, and `answers-owed` afterwards
  D  a direct message to the persona, and `GET /api/dm/list` with the item owed
  E  the document viewer: a file that is already under lupin's `io/tmp/`, fetched signed in, not signed in, and under a name that is not there
  R  only with `--restart`, and only on Rick's word: port 8000 restarted in place with the socket open, through the restart guard

What it changes: a handful of low and medium priority notifications stored on port 8000 for the test account, each marked as a probe.
With `--restart`: one `docker restart` of the test server's container, issued only when the guard's list of holds is empty.

    bash -ic 'python3 src/captures/row211_owed_probes.py'              # an interactive shell, so that ~/.bashrc's exports are read
    bash -ic 'python3 src/captures/row211_owed_probes.py --restart'    # section R alone
    bash -ic 'python3 src/captures/row211_owed_probes.py --restart --guard-only'    # the guard asked once; nothing restarted
"""
import base64, configparser, datetime, importlib.util, json, os, pathlib, secrets, socket, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request, zoneinfo

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import row181_lupin_door_and_socket_probe as door
import row211_human_connected_probe as human

say, ask   = door.say, door.ask
LUPIN_ROOT = pathlib.Path( "/mnt/lupin-data/lupin" )
DESCRIBED  = set()          # the frame types whose field names were already printed once
SAFE       = ( "type", "direction", "job_id", "priority", "response_requested", "response_type", "status", "delivered", "delivery_path", "connection_count" )


class GuardedSocket( door.Socket ):
    """door.Socket, except that a server that hangs up during the handshake raises instead of being read for ever."""

    def __init__( self, path ):
        host, port = urllib.parse.urlparse( door.URL ).hostname, urllib.parse.urlparse( door.URL ).port
        self.raw   = socket.create_connection( ( host, port ), timeout=3 )
        self.raw.sendall( ( f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                            f"Sec-WebSocket-Key: {base64.b64encode( os.urandom( 16 ) ).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n" ).encode() )
        head = b""
        while b"\r\n\r\n" not in head:
            piece = self.raw.recv( 1 )
            if not piece: raise ConnectionError( "closed during the handshake" )
            head += piece
        self.handshake = head.split( b"\r\n" )[ 0 ].decode()
        if " 101 " not in self.handshake: raise ConnectionError( self.handshake )


def open_guarded_session( session_id, token ):
    """Ensures: ( socket or None, the server's answer to the auth message in a word ), never blocking longer than about 8 seconds."""
    try:
        client = GuardedSocket( f"/ws/queue/{session_id}" )
        client.send( { "type": "auth_request", "token": token, "session_id": session_id, "subscribed_events": door.EVENTS } )
    except OSError as error: return None, f"not opened ({type( error ).__name__})"
    kind, answer = client.receive( 5 )
    words = answer.get( "type" ) if kind == "text" else f"{kind} {answer}"
    return ( client if words == "auth_success" else ( client.close() or None ) ), words


def sign_in( email, password ):
    """Ensures: ( status, 'Bearer …' or None ); one request."""
    status, reply = ask( "POST", "/auth/login", body={ "email": email, "password": password } )
    token = "Bearer " + reply[ "tokens" ][ "access_token" ] if status == 200 and isinstance( reply, dict ) and "tokens" in reply else None
    if token: door.SECRETS.append( token )
    return status, token


def show( reply ):
    """Ensures: the safe fields of an answer of the door, and whether it names a notification id."""
    if not isinstance( reply, dict ): return repr( reply )[ :160 ]
    shown = { name: reply[ name ] for name in SAFE if name in reply }
    if "detail" in reply: shown[ "detail" ] = str( reply[ "detail" ] )[ :700 ]
    return f"{shown}; notification_id {'present' if reply.get( 'notification_id' ) else 'absent'}"


def collect( client, seconds=3 ):
    """Ensures: every text frame that arrives within the wait, parsed."""
    frames = []
    while True:
        kind, frame = client.receive( seconds )
        if kind != "text": break
        frames.append( frame ); seconds = 1
    return frames


def describe( frames, ids=None ):
    """Ensures: for each frame its type, its field names, and the inner notification's field names with the safe values."""
    frames = [ frame for frame in frames if frame.get( "type" ) != "sys_ping" ]
    if not frames: return "nothing"
    told = []
    for frame in frames:
        inner = frame.get( "notification" ) if isinstance( frame.get( "notification" ), dict ) else None
        words = f"`{frame.get( 'type' )}`"
        if frame.get( "type" ) not in DESCRIBED: words += f" with the fields {sorted( frame )}"
        if frame.get( "job_id" ): words += f", job_id {frame[ 'job_id' ]!r}"
        if inner is not None:
            if frame.get( "type" ) not in DESCRIBED: words += f"; its notification's fields {sorted( inner )}"
            words += f"; of them { { name: inner[ name ] for name in SAFE if name in inner } }"
            DESCRIBED.add( frame.get( "type" ) )
            for name in sorted( inner ):
                if ids and inner[ name ] in ids: words += f"; `{name}` is {ids[ inner[ name ] ]}"
        told.append( words )
    return " | ".join( told )


def read_lockout():
    text  = ( LUPIN_ROOT / "src/conf/lupin-app.ini" ).read_text().split( "\n" )
    found = [ ( number + 1, line.strip() ) for number, line in enumerate( text ) if line.startswith( ( "auth max failed attempts", "auth lockout duration minutes" ) ) ]
    say( f"A  lupin's `src/conf/lupin-app.ini`, the settings that lock an account at `/auth/login`: {found}" )


def run_message_from_a_person( key, listener, other, persona_id, service_email, test_email, test_token ):
    targets = [ ( "the persona's own sender address before its `#` (what the web client sends today)", "agy@lupin.deepily.ai" ),
                ( "the service account the socket signed in with", service_email ),
                ( "the person's own account", test_email ) ]
    ids = {}
    for label, target in targets:
        query = { "message": f"Row 211 probe, a person's message to the persona, target {label}. No answer is needed.", "type": "user_initiated_message",
                  "direction": "human_to_ai", "priority": "medium", "target_user": target, "sender_id": test_email, "job_id": persona_id }
        status, reply = ask( "POST", "/api/notify", query, { "Authorization": test_token } )
        if isinstance( reply, dict ) and reply.get( "target_system_id" ): ids[ reply[ "target_system_id" ] ] = f"the id of {label}"
        say( f"B  target {label}: HTTP {status}; {show( reply )}; on the persona's socket: {describe( collect( listener ), ids )}; on ANOTHER persona's socket: {describe( collect( other, 1 ), ids )}" )
    query.update( { "target_user": service_email, "job_id": secrets.token_hex( 4 ) } )
    status, reply = ask( "POST", "/api/notify", query, { "Authorization": test_token } )
    say( f"B  target the service account, but ANOTHER persona's id as `job_id`: HTTP {status}; {show( reply )}; on the persona's socket: {describe( collect( listener ), ids )}; on the socket of yet another persona: {describe( collect( other, 1 ), ids )}" )


def run_question_answered( key, listener, other, browser, persona_id, test_email, test_token ):
    events, found = [], threading.Event()

    def hold_the_question():
        query = { "message": "Row 211 probe: a question that a script answers. Nobody need answer.", "type": "task", "priority": "low", "target_user": test_email,
                  "response_requested": "true", "response_type": "open_ended", "timeout_seconds": 40, "sender_id": f"agy@lupin.deepily.ai#{persona_id}", "job_id": persona_id }
        request = urllib.request.Request( f"{door.URL}/api/notify?" + urllib.parse.urlencode( query ), data=b"", method="POST", headers={ "X-API-Key": key } )
        try:
            with urllib.request.urlopen( request, timeout=50 ) as stream:
                for raw in stream:
                    line = raw.decode( "utf-8", "replace" ).strip()
                    if not line.startswith( "data:" ): continue
                    try: events.append( json.loads( line[ 5: ] ) )
                    except ValueError: events.append( { "status": "unparsed" } )
                    found.set()
        except urllib.error.HTTPError as error: events.append( { "status": f"HTTP {error.code}" } )
        except ( urllib.error.URLError, OSError ) as error: events.append( { "status": type( error ).__name__ } )
        found.set()

    asking = threading.Thread( target=hold_the_question, daemon=True ); asking.start()
    found.wait( 15 )
    notification_id = next( ( event.get( "notification_id" ) for event in events if event.get( "notification_id" ) ), None )
    say( f"C  the persona's question, posted in the door's waiting mode: first event {sorted( events[ 0 ] ) if events else 'none'}, status {events[ 0 ].get( 'status' ) if events else None!r}; notification id {'named' if notification_id else 'not named'}" )
    say( f"C  the question on the person's session: {describe( collect( browser ) )}" )
    say( f"C  the question on the persona's socket: {describe( collect( listener, 1 ) )}; on ANOTHER persona's socket: {describe( collect( other, 1 ) )}" )
    if not notification_id: return
    status, reply = ask( "POST", "/api/notify/response", headers={ "Authorization": test_token }, body={ "notification_id": notification_id, "response_value": "row 211 probe answer" } )
    say( f"C  the person's answer, `POST /api/notify/response`: HTTP {status}; {show( reply )}" )
    frames = collect( listener )
    named  = [ frame for frame in frames if notification_id in json.dumps( frame ) ]
    say( f"C  the answer on the persona's socket: {describe( frames )}; frames that name the question's notification id: {len( named )}; a `job_id` anywhere in them: {'yes' if 'job_id' in json.dumps( named ) else 'no'}" )
    say( f"C  the answer on ANOTHER persona's socket: {describe( collect( other, 1 ) )}; on the person's session: {describe( collect( browser, 1 ) )}" )
    asking.join( 10 )
    say( f"C  what the asking connection was sent in all: {[ event.get( 'status' ) for event in events ]}; the last event's fields {sorted( events[ -1 ] )}" )
    for label, query in ( ( "the persona's identifier as `persona`", { "persona": persona_id, "session_hash8": persona_id, "limit": 100 } ), ):
        status, reply = ask( "GET", "/api/notifications/answers-owed", query, { "X-API-Key": key } )
        items = reply.get( "answers" ) if isinstance( reply, dict ) else None
        say( f"C  `answers-owed` with {label}: HTTP {status}; owed_count {reply.get( 'owed_count' ) if isinstance( reply, dict ) else reply}; the answered question among them: {'yes' if items and any( item.get( 'id' ) == notification_id for item in items ) else 'no'}" )
    status, reply = ask( "GET", f"/api/notifications/response/{notification_id}", headers={ "X-API-Key": key } )
    say( f"C  the one-answer read, `GET /api/notifications/response/<id>`: HTTP {status}; fields {sorted( reply ) if isinstance( reply, dict ) else reply}; state {reply.get( 'state' ) if isinstance( reply, dict ) else None!r}; `responded_at` carries an offset: {'yes' if isinstance( reply, dict ) and str( reply.get( 'responded_at' ) )[ -6: -5 ] in '+-' and str( reply.get( 'responded_at' ) )[ -3 ] == ':' else 'no or absent'}" )


def run_direct_message( key, listener, persona_id ):
    before = datetime.datetime.now( datetime.timezone.utc ).isoformat()
    sender = f"row211-{secrets.token_hex( 2 )}"
    status, reply = ask( "POST", "/api/dm/send", headers={ "X-API-Key": key }, body={ "sender_session_id": sender, "recipient_session_id": persona_id, "body": "Row 211 probe: a direct message to a kernel persona's identifier. No answer is needed." } )
    say( f"D  `POST /api/dm/send` to the persona's identifier, the kernel's key: HTTP {status}; fields {sorted( reply ) if isinstance( reply, dict ) else reply}; {show( reply )}" )
    say( f"D  on the persona's socket: {describe( collect( listener ) )}" )
    for label, query in ( ( "with a cursor from before the message", { "session_id": persona_id, "scope": "session", "since": before, "limit": 200 } ),
                          ( "with no cursor", { "session_id": persona_id, "scope": "session", "limit": 200 } ) ):
        status, reply = ask( "GET", "/api/dm/list", query, { "X-API-Key": key } )
        messages = reply.get( "messages" ) if isinstance( reply, dict ) else None
        say( f"D  `GET /api/dm/list` for the persona, {label}: HTTP {status}; count {reply.get( 'count' ) if isinstance( reply, dict ) else reply}; the first item's fields {sorted( messages[ 0 ] ) if messages else 'none'}" )


def fetch( path, token=None ):
    request = urllib.request.Request( door.URL + path, headers={ "Authorization": token } if token else {} )
    try:
        with urllib.request.urlopen( request, timeout=15 ) as reply: return reply.status, reply.headers.get( "Content-Type" ), len( reply.read() )
    except urllib.error.HTTPError as error: return error.code, error.headers.get( "Content-Type" ), len( error.read() )
    except ( urllib.error.URLError, OSError ) as error: return None, type( error ).__name__, 0


def run_viewer( test_token ):
    folder = LUPIN_ROOT / "io/tmp"
    names  = sorted( path.name for path in folder.glob( "*.md" ) ) if folder.is_dir() else []
    status, reply = ask( "GET", "/api/docs/scopes", headers={ "Authorization": test_token } )
    scopes = reply.get( "scopes", reply ) if isinstance( reply, dict ) else reply
    listed = sorted( scope.get( "name", "?" ) if isinstance( scope, dict ) else str( scope ) for scope in scopes ) if isinstance( scopes, ( list, dict ) ) else scopes
    say( f"E  `GET /api/docs/scopes`, signed in as the test account: HTTP {status}; `lupin` among the projects: {'yes' if isinstance( listed, list ) and 'lupin' in listed else 'no'} ({len( listed ) if isinstance( listed, list ) else listed} listed)" )
    if not names: say( "E  no markdown file is under lupin's `io/tmp/`: the fetch was not run, and nothing was written there" ); return
    name, size = names[ -1 ], ( folder / names[ -1 ] ).stat().st_size
    path = "lupin/io/tmp/" + urllib.parse.quote( name )
    say( f"E  the file: `io/tmp/{name}`, {size} bytes on disk (already there; this script writes nothing under lupin)" )
    say( f"E  `GET /api/docs/file?path=lupin/io/tmp/<that name>`, signed in: (status, type, bytes) {fetch( '/api/docs/file?path=' + path, test_token )}" )
    say( f"E  the same with no sign-in: {fetch( '/api/docs/file?path=' + path )}" )
    say( f"E  the same signed in, a name that is not there: {fetch( '/api/docs/file?path=lupin/io/tmp/row211-no-such-file.md', test_token )}" )
    say( f"E  the page a person opens, for Rick's look: {door.URL}/app/docs?path={path}" )


def load_guard():
    here = pathlib.Path( __file__ ).resolve().parents[ 2 ]
    for path in ( here / "src/uhw_kernel/restart_guard.py", here / ".scratch/row220/restart_guard.py" ):
        if path.exists():
            spec   = importlib.util.spec_from_file_location( "restart_guard", path )
            module = importlib.util.module_from_spec( spec ); spec.loader.exec_module( module )
            return module, path
    return None, None


def run_restart( key, service_token, test_email ):
    guard, path = load_guard()
    if guard is None: say( "R  `restart_guard.py` is in neither place: not run" ); return
    say( f"R  the guard: `{path.relative_to( path.parents[ 2 ] if '.scratch' in str( path ) else path.parents[ 2 ] )}`" )

    def read_everything():
        try:
            created, started = guard.parse_container_reading( subprocess.run( guard.build_container_reading_command(), capture_output=True, text=True, timeout=20 ).stdout.strip() )
            commit, stamped  = guard.parse_stamp( ( LUPIN_ROOT / guard.DEPLOY_STAMP_NAME ).read_text().strip() )
            return guard.Reading( created, started, ( commit, stamped ) ), stamped, started
        except ( ValueError, OSError, subprocess.SubprocessError ): return None, None, None

    def ask_the_guard():
        argv, more, where = guard.build_idle_check_command( str( LUPIN_ROOT ) )
        try: code = subprocess.run( argv, env={ **os.environ, **more }, cwd=where, capture_output=True, timeout=guard.IDLE_CHECK_TIMEOUT_SECONDS ).returncode
        except ( OSError, subprocess.SubprocessError ): code = None
        reading, stamped, started = read_everything()
        holds = guard.list_holds( code, stamped, started, datetime.datetime.now( datetime.timezone.utc ) )
        if reading is None and guard.HOLD_UNREADABLE not in holds: holds = holds + [ guard.HOLD_UNREADABLE ]
        state[ "before" ] = reading
        say( f"R  the guard asked: the idle check exited {code}; holds {holds}" )
        return holds

    state       = {}
    persona_id  = secrets.token_hex( 4 )
    listener_id = f"cc-listener-{persona_id}"
    listener, words = open_guarded_session( listener_id, service_token )
    say( f"R  the persona's socket, the service sign-in, before anything: `{words}`" )
    if not listener: return
    if "--guard-only" in sys.argv:
        say( f"R  `--guard-only`: asked once, holds {ask_the_guard()}; the readings {'taken' if state.get( 'before' ) else 'NOT taken'}. Nothing was restarted" ); listener.close(); return
    clear, holds, waited = guard.wait_until_clear( ask_the_guard, time.sleep )
    if not clear: say( f"R  NOT RUN after {waited} seconds of waiting: {holds}. Nothing was restarted" ); listener.close(); return

    seen, zero = { "health": [] }, time.monotonic()
    commanded  = datetime.datetime.now( datetime.timezone.utc )

    def watch_the_socket():
        while True:
            kind, frame = listener.receive( 1 )
            if kind == "close": seen[ "socket_closed" ] = ( round( time.monotonic() - zero, 1 ), frame ); return
            if kind == "text": seen.setdefault( "frames", [] ).append( frame.get( "type" ) )
            if time.monotonic() - zero > 170: return

    def watch_the_door():
        human.PERSONA_ID = persona_id
        while time.monotonic() - zero < 170 and "reconnected" not in seen:
            tick = round( time.monotonic() - zero, 1 )
            try:
                with urllib.request.urlopen( door.URL + "/health", timeout=2 ) as reply: health = reply.status
            except urllib.error.HTTPError as error: health = error.code
            except ( urllib.error.URLError, OSError ) as error: health = type( getattr( error, "reason", error ) ).__name__
            if not seen[ "health" ] or seen[ "health" ][ -1 ][ 1 ] != health: seen[ "health" ].append( ( tick, health ) )
            if health != 200 and "post_in_gap" not in seen: seen[ "post_in_gap" ] = ( tick, human.post( key, test_email, "row 211, posted in the restart's gap" ) )
            if "socket_closed" in seen:
                again, answer = open_guarded_session( listener_id, service_token )
                seen.setdefault( "attempts", [] ).append( ( tick, answer ) )
                if again: seen[ "reconnected" ] = ( round( time.monotonic() - zero, 1 ), again ); return
            time.sleep( 1 )

    watchers = [ threading.Thread( target=watch_the_socket, daemon=True ), threading.Thread( target=watch_the_door, daemon=True ) ]
    for watcher in watchers: watcher.start()
    result   = subprocess.run( guard.build_restart_command(), capture_output=True, text=True, timeout=160 )
    returned = round( time.monotonic() - zero, 1 )
    after_restart = read_everything()[ 0 ]
    say( f"R  `docker restart` of the test server's container: exit {result.returncode}, returned after {returned} seconds" )
    for watcher in watchers: watcher.join( 175 )
    at_end = read_everything()[ 0 ]

    say( f"R  the open socket: {'closed ' + str( seen[ 'socket_closed' ][ 0 ] ) + ' seconds after the command, close code ' + str( seen[ 'socket_closed' ][ 1 ] ) if 'socket_closed' in seen else 'never seen to close'}; frames before that: {seen.get( 'frames', [] )}" )
    say( f"R  `/health`, each change, as (seconds after the command, answer): {seen[ 'health' ]}" )
    say( f"R  a reply posted in the gap: {seen.get( 'post_in_gap', 'the door never failed a health request, so none was posted' )}" )
    attempts = seen.get( "attempts", [] )
    changes  = [ attempt for index, attempt in enumerate( attempts ) if index == 0 or attempt[ 1 ] != attempts[ index - 1 ][ 1 ] ]
    say( f"R  reconnects tried once a second with the token held from before: {len( attempts )}; each change of answer: {changes}" )
    if "reconnected" in seen:
        moment, again = seen[ "reconnected" ]
        down = round( moment - seen[ "socket_closed" ][ 0 ], 1 )
        say( f"R  the reconnect was accepted {moment} seconds after the command, {down} seconds after the socket closed" )
        collect( again, 1 )
        say( f"R  a reply posted after the reconnect: {human.post( key, test_email, 'row 211, after the reconnect' )}; on the new socket: {human.drain( again )}" )
        again.close()
    else: say( "R  no reconnect was accepted within 170 seconds" )
    if None in ( state.get( "before" ), after_restart, at_end ): say( "R  a reading could not be taken afterwards: the run is NOT COUNTED" ); return
    counted, why, started = guard.judge_restart( state[ "before" ], after_restart, at_end, commanded )
    say( f"R  the guard's verdict: {'counted; the restart it records began ' + str( round( ( started - commanded ).total_seconds(), 1 ) ) + ' seconds after the command' if counted else 'NOT COUNTED: ' + why}" )


def main():
    now = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    restart = "--restart" in sys.argv
    say( f"row211 the probes still owed{', the restart' if restart else ''} · {socket.gethostname().split( '.' )[ 0 ]} · {now:%Y-%m-%d %H:%M} US East Coast · {door.URL}" )
    parser = configparser.ConfigParser(); parser.read( os.path.expanduser( "~/.lupin/config" ) )
    test_email, test_password = os.environ.get( "LUPIN_TEST_EMAIL" ), os.environ.get( "LUPIN_TEST_PASSWORD" )
    if "lupin" not in parser or not test_email or not test_password: say( "   the `[lupin]` section or the test account's two variables are missing: not run" ); return finish( now, restart )
    owner = door.OWNER_FILE.read_text().strip().lower() if door.OWNER_FILE.exists() else ""
    if test_email.lower() == owner: say( "   the test account is the owner's: not run" ); return finish( now, restart )
    service_email, service_password = parser[ "lupin" ][ "email" ], parser[ "lupin" ][ "password" ]
    key = door.KEY_FILE.read_text().strip()
    door.SECRETS.extend( [ key, service_password, test_password, test_email ] )
    if not restart: read_lockout()

    status, service_token = sign_in( service_email, service_password )
    say( f"   the service sign-in ({service_email}): HTTP {status}" )
    if not service_token: return finish( now, restart )
    if restart: run_restart( key, service_token, test_email ); return finish( now, restart )

    status, test_token = sign_in( test_email, test_password )
    say( f"   the test account's sign-in: HTTP {status}" )
    if not test_token: return finish( now, restart )
    persona_id = secrets.token_hex( 4 )
    listener, words = open_guarded_session( f"cc-listener-{persona_id}", service_token )
    browser, words2 = open_guarded_session( f"row211-probe-{secrets.token_hex( 4 )}", test_token )
    other, words3   = open_guarded_session( f"cc-listener-{secrets.token_hex( 4 )}", service_token )
    say( f"   the persona's socket (`cc-listener-<id>`, the service sign-in): `{words}`; the person's session (the test account): `{words2}`" )
    say( f"   another persona's socket, the same sign-in, held throughout: `{words3}`" )
    if listener and browser and other:
        collect( listener, 1 ); collect( browser, 1 ); collect( other, 1 )
        run_message_from_a_person( key, listener, other, persona_id, service_email, test_email, test_token )
        collect( browser, 1 )
        run_question_answered( key, listener, other, browser, persona_id, test_email, test_token )
        run_direct_message( key, listener, persona_id )
    for client in ( listener, browser, other ):
        if client: client.close()
    run_viewer( test_token )
    finish( now, restart )


def finish( now, restart ):
    out = door.HERE / "out" / f"row211-{( 'restart-guard-only' if '--guard-only' in sys.argv else 'restart-with-a-socket-open' ) if restart else 'owed-probes'}-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt"
    out.write_text( "\n".join( door.lines ) + "\n" )
    print( f"\nwritten: {out}" )


if __name__ == "__main__":
    main()
