#!/usr/bin/env python3
"""
Row 210: can the kernel hold a persona's socket with the service sign-in the host already holds?

Zero tokens. Run on the test VM against the destructive-test server (port 8000). The sign-in tried is the one lupin's own listeners use
there: the `[lupin]` section of `~/.lupin/config` (`--section <name>` reads another). Replies are posted with the kernel's key and
addressed to the test account (`LUPIN_TEST_EMAIL`), never to the owner. No password and no token is printed; a service account's address is.

  P  the service sign-in at `/auth/login`: its answer, its roles, its token's life
  Q  the service account against the approver map and the owner file
  R  a persona's listener session held with the service token; a reply for that persona addressed to another account
  S  the same with the addressee's own browser session held as well
  T  the kernel's key as the token, once more (the measure of 2026-12-02)

What it changes: three low-priority notifications are stored on port 8000 for the test account, each marked as a probe.

    bash -ic 'python3 src/captures/row210_service_sign_in_probe.py'      # an interactive shell, so that ~/.bashrc's exports are read
"""
import base64, configparser, datetime, json, os, pathlib, secrets, socket, sys, time, zoneinfo

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import row181_lupin_door_and_socket_probe as door
import row211_human_connected_probe as human

say, ask = door.say, door.ask


def read_token_life( token ):
    """Ensures: the token's life in whole minutes, from its own `exp` and `iat`, or None when it is not a JWT with both."""
    try:
        payload = token.split( " " )[ -1 ].split( "." )[ 1 ]
        claims  = json.loads( base64.urlsafe_b64decode( payload + "=" * ( -len( payload ) % 4 ) ) )
        return ( claims[ "exp" ] - claims[ "iat" ] ) // 60, claims.get( "roles" )
    except ( IndexError, KeyError, ValueError ):
        return None, None


def main():
    now = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    say( f"row210 the service sign-in · {socket.gethostname().split( '.' )[ 0 ]} · {now:%Y-%m-%d %H:%M} US East Coast · {door.URL}" )
    section = sys.argv[ sys.argv.index( "--section" ) + 1 ] if "--section" in sys.argv else "lupin"
    parser  = configparser.ConfigParser(); parser.read( os.path.expanduser( "~/.lupin/config" ) )
    logins  = [ name for name in parser.sections() if parser[ name ].get( "email" ) and parser[ name ].get( "password" ) ]
    say( f"   `~/.lupin/config`: {len( logins )} sections hold a sign-in; an `[owner]` section is {'present' if 'owner' in parser else 'absent'}; mode {oct( os.stat( os.path.expanduser( '~/.lupin/config' ) ).st_mode & 0o777 )}" )
    if section not in logins: say( f"P  no sign-in in section [{section}]: not run" ); return finish( now )
    email, password = parser[ section ][ "email" ], parser[ section ][ "password" ]
    target = os.environ.get( "LUPIN_TEST_EMAIL" )
    key    = door.KEY_FILE.read_text().strip()
    door.SECRETS.extend( [ key, password ] + ( [ target ] if target else [] ) )

    status, reply = ask( "POST", "/auth/login", body={ "email": email, "password": password } )
    token = "Bearer " + reply[ "tokens" ][ "access_token" ] if status == 200 and isinstance( reply, dict ) and "tokens" in reply else None
    if token: door.SECRETS.append( token )
    life, roles = read_token_life( token ) if token else ( None, None )
    say( f"P  `/auth/login` as [{section}] ({email}): HTTP {status}; a token {'was' if token else 'was not'} given; its life {life} minutes; its roles {roles}" )

    status, settings = ask( "GET", "/api/tasks/approval-settings", headers={ "X-API-Key": key } )
    approvers = [ str( item ).lower() for item in ( settings.get( "approver_accounts" ) or [] ) ] if isinstance( settings, dict ) else None
    owner     = door.OWNER_FILE.read_text().strip().lower() if door.OWNER_FILE.exists() else ""
    say( f"Q  the approver map on this server (HTTP {status}): {len( approvers ) if approvers is not None else 'not read'} accounts; the service account is {'ON it' if approvers and email.lower() in approvers else 'not on it'}; it is {'THE OWNER' if email.lower() == owner else 'not the owner'}" )
    on_map = [ name for name in logins if approvers and parser[ name ][ "email" ].lower() in approvers ]
    say( f"Q  of the {len( logins )} sign-ins in the file, on the approver map: {len( on_map )}" )
    if not token: return finish( now )

    persona_id  = secrets.token_hex( 4 )
    listener_id = f"cc-listener-{persona_id}"
    listener, words = human.open_session( listener_id, token )
    say( f"R  a persona's listener session (`cc-listener-<id>`), the service account's token: `{words}`" )
    if listener and target:
        human.PERSONA_ID = persona_id
        human.drain( listener, 1 )
        say( f"R  a reply for that persona, addressed to the test account, only the listener held: {human.post( key, target, 'row 210, only the service listener held' )}; on the listener: {human.drain( listener )}" )
        status, reply = ask( "POST", "/auth/login", body={ "email": target, "password": os.environ.get( "LUPIN_TEST_PASSWORD", "" ) } )
        if status == 200 and isinstance( reply, dict ) and "tokens" in reply:
            test_token = "Bearer " + reply[ "tokens" ][ "access_token" ]; door.SECRETS.append( test_token )
            browser, words = human.open_session( f"row210-probe-{secrets.token_hex( 4 )}", test_token )
            if browser:
                human.drain( browser, 1 )
                say( f"S  the same with the test account's browser session held too: {human.post( key, target, 'row 210, a browser and the service listener held' )}; on the browser's: {human.drain( browser )}; on the listener: {human.drain( listener )}" )
                browser.close()
        else: say( f"S  the test account's sign-in: HTTP {status}: not run" )
        say( f"R  a reply for ANOTHER persona id, the listener still held: {post_other( key, target )}; on the listener: {human.drain( listener )}" )
    elif not target: say( "R  `LUPIN_TEST_EMAIL` is not set: no reply posted" )
    if listener: listener.close()

    other, words = human.open_session( f"cc-listener-{secrets.token_hex( 4 )}", key )
    say( f"T  a listener session with the kernel's key as its token: `{words}`" )
    if other: other.close()
    finish( now )


def post_other( key, target ):
    kept, human.PERSONA_ID = human.PERSONA_ID, secrets.token_hex( 4 )
    try: return human.post( key, target, "row 210, another persona's id" )
    finally: human.PERSONA_ID = kept


def finish( now ):
    out = door.HERE / "out" / f"row210-service-sign-in-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt"
    out.write_text( "\n".join( door.lines ) + "\n" )
    print( f"\nwritten: {out}" )


if __name__ == "__main__":
    main()
