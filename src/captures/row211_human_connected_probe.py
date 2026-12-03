#!/usr/bin/env python3
"""
Row 211 (probe 6 of the plan for phase 4, with probe 4): does a client signed in by a script count, to Lupin, as the human connected?

Zero tokens. Run on the test VM against the destructive-test server (port 8000). It stands as a test of the kernel will stand
(the Phase 1 spec's amendment of 2026-12-02 for row 216, ruling 1): the sign-in is a test account the environment holds,
`LUPIN_TEST_EMAIL` and `LUPIN_TEST_PASSWORD` (Rick, 2026-12-02; `--account <PREFIX>` reads `<PREFIX>_EMAIL` and `<PREFIX>_PASSWORD`
instead); replies and cards are posted with the kernel's key and addressed to that account, never to the owner. Neither the
address nor the password is printed. The script refuses an account that is the owner's or is on lupin's approver map.

  J  the sign-in, and a reply with nothing connected
  K  a browser's session held by this script: a reply and a card, what each is answered, and what arrives on the session
  L  the session closed: how soon a reply is answered as to nobody
  M  a persona's listener session held with the same sign-in, no browser: a reply, its answer and its frame (probe 4)
  N  both held: which path a reply takes

What it changes: about six low-priority notifications are stored on port 8000 for the test account, each marked as a probe.

    bash -ic 'python3 src/captures/row211_human_connected_probe.py'      # an interactive shell, so that ~/.bashrc's exports are read
"""
import datetime, os, pathlib, secrets, socket, sys, time, zoneinfo

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import row181_lupin_door_and_socket_probe as door

PERSONA_ID = door.PERSONA_ID
say, ask   = door.say, door.ask


def open_session( session_id, token ):
    """Ensures: ( socket or None, the type of the server's answer to the auth message )."""
    try: client = door.Socket( f"/ws/queue/{session_id}" )
    except OSError as error: return None, f"not opened: {error}"
    client.send( { "type": "auth_request", "token": token, "session_id": session_id, "subscribed_events": door.EVENTS } )
    kind, answer = client.receive( 10 )
    words = answer.get( "type" ) if kind == "text" else f"{kind} {answer}"
    return ( client if words == "auth_success" else ( client.close() or None ) ), words


def post( key, target, label, card=False ):
    query = { "message": f"Row 211 probe ({label}). No answer is needed.", "priority": "low", "target_user": target }
    if card: query.update( { "type": "alert", "sender_id": door.KERNEL_SENDER } )
    else:    query.update( { "type": "task", "abstract": "Row 211 probe.", "job_id": PERSONA_ID, "sender_id": door.SENDER } )
    status, reply = ask( "POST", "/api/notify", query, { "X-API-Key": key } )
    return status, ( { name: reply.get( name ) for name in ( "status", "delivered", "delivery_path", "connection_count" ) if name in reply } if isinstance( reply, dict ) else reply )


def drain( client, seconds=3 ):
    """Ensures: the types of the frames that arrive within the wait, each with its inner job_id when it has one."""
    seen = []
    while True:
        kind, frame = client.receive( seconds )
        if kind != "text": break
        inner = frame.get( "notification" ) or frame.get( "data" ) or {}
        seen.append( f"{frame.get( 'type' )}" + ( f" (job_id {inner.get( 'job_id' )!r})" if isinstance( inner, dict ) and inner.get( "job_id" ) else "" ) )
        seconds = 1
    return seen or [ "nothing" ]


def main():
    now = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    say( f"row211 the human connected · {socket.gethostname().split( '.' )[ 0 ]} · {now:%Y-%m-%d %H:%M} US East Coast · {door.URL}" )
    prefix = sys.argv[ sys.argv.index( "--account" ) + 1 ] if "--account" in sys.argv else "LUPIN_TEST"
    email, password = os.environ.get( f"{prefix}_EMAIL" ), os.environ.get( f"{prefix}_PASSWORD" )
    say( f"   the test account: `{prefix}_EMAIL` and `{prefix}_PASSWORD`" )
    if not email or not password: say( "J  the test account's two variables are not both set: not run" ); return finish( now )
    owner     = door.OWNER_FILE.read_text().strip().lower() if door.OWNER_FILE.exists() else ""
    approvers = " ".join( line.split( "=", 1 )[ 1 ].lower() for line in pathlib.Path( "/mnt/lupin-data/lupin/src/conf/lupin-app.ini" ).read_text().split( "\n" ) if line.startswith( "task approval approver " ) and "=" in line )
    if email.lower() == owner or email.lower() in approvers: say( "J  the test account is the owner's or is on the approver map: not run" ); return finish( now )
    say( "   the test account is not the owner's and is not on the approver map" )
    key = door.KEY_FILE.read_text().strip()
    door.SECRETS.extend( [ key, email, password ] )

    for _ in range( 90 ):
        if ask( "GET", "/health" )[ 0 ] == 200: break
        time.sleep( 1 )
    else: say( "J  port 8000 did not answer `/health` in 90 seconds: not run" ); return finish( now )

    status, reply = ask( "POST", "/auth/login", body={ "email": email, "password": password } )
    token = "Bearer " + reply[ "tokens" ][ "access_token" ] if status == 200 and isinstance( reply, dict ) and "tokens" in reply else None
    if token: door.SECRETS.append( token )
    say( f"J  `/auth/login` with the test account: HTTP {status}; a token {'was' if token else 'was not'} given" )
    if not token: return finish( now )
    say( f"J  a reply to the test account, nothing held by this script: {post( key, email, 'nothing connected' )}" )

    browser_id = f"row211-probe-{secrets.token_hex( 4 )}"
    browser, words = open_session( browser_id, token )
    say( f"K  a session named as a browser's (`row211-probe-<hex>`), the test account's token: `{words}`" )
    if browser:
        drain( browser, 1 )
        say( f"K  a reply with that session held: {post( key, email, 'a browser session held' )}; on the session: {drain( browser )}" )
        say( f"K  a card with that session held: {post( key, email, 'a card, a browser session held', card=True )}; on the session: {drain( browser )}" )
        browser.close()
        for wait in ( 0, 1, 3 ):
            time.sleep( wait )
            say( f"L  a reply {wait} s after the session was closed: {post( key, email, f'{wait} s after the session closed' )}" )

    listener_id = f"cc-listener-{PERSONA_ID}"
    listener, words = open_session( listener_id, token )
    say( f"M  the persona's listener session (`cc-listener-<id>`), the test account's token: `{words}`" )
    if listener:
        drain( listener, 1 )
        say( f"M  a reply with only the listener held: {post( key, email, 'only a listener held' )}; on the listener: {drain( listener )}" )
        browser, words = open_session( browser_id, token )
        if browser:
            drain( browser, 1 )
            say( f"N  a reply with both held: {post( key, email, 'a browser session and a listener held' )}; on the browser's: {drain( browser )}; on the listener: {drain( listener )}" )
            browser.close()
        listener.close()
    finish( now )


def finish( now ):
    out = door.HERE / "out" / f"row211-human-connected-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt"
    out.write_text( "\n".join( door.lines ) + "\n" )
    print( f"\nwritten: {out}" )


if __name__ == "__main__":
    main()
