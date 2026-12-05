#!/usr/bin/env python3
"""
Row 239, ruling 1: an account in Lupin for each engine's address, and what Lupin does with a person's message addressed to one.

Zero tokens. Run on the test VM against the destructive-test server (port 8000, the container `lupin-rest-test`). Port 7999 and the
development server are never touched.

  (no flag)  measure: whether the two accounts exist; then a message a signed-in person types to a persona, as Lupin's web client
             posts it, addressed to each engine's account, with two persona sockets held under the service sign-in. It reports
             which socket each message reaches, and that an address with no account is still refused.
  --make     make the two accounts where they are absent, with lupin's own `create_user`, inside the container: the plain `user`
             role, a random password that is never printed and never kept (nobody signs in as these accounts), no API key, no
             file written. Lupin's `create_service_account_postgres.py` is NOT used: it replaces the service account's key file.
             Standing accounts, by Rick's word of 2026-12-05: they are not removed after a run.

What it changes: with `--make`, at most two rows in the test server's user table. Without it, four medium priority notifications
stored on port 8000, each marked as a probe.

    bash -ic 'python3 src/captures/row239_engine_accounts.py'           # an interactive shell, so that ~/.bashrc's exports are read
    bash -ic 'python3 src/captures/row239_engine_accounts.py --make'
"""
import configparser, datetime, os, pathlib, secrets, socket, subprocess, sys, zoneinfo

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import row181_lupin_door_and_socket_probe as door
import row211_owed_probes as probe

CONTAINER = "lupin-rest-test"
PROJECT   = "lupin"
ACCOUNTS  = ( f"agy@{PROJECT}.deepily.ai", f"jetski@{PROJECT}.deepily.ai" )
ABSENT    = "agy@no-such-project.deepily.ai"

READ_ACCOUNTS = """
import sys
from cosa.rest.user_service import get_user_by_email
for address in sys.argv[ 1: ]:
    user = get_user_by_email( address )
    print( "ACCOUNT", address, "present" if user else "absent", ( user or {} ).get( "roles" ), ( user or {} ).get( "is_active" ) )
"""

MAKE_ACCOUNTS = """
import secrets, sys
from cosa.rest.user_service import create_user, get_user_by_email
for address in sys.argv[ 1: ]:
    if get_user_by_email( address ): print( "ACCOUNT", address, "already present; left as it is" ); continue
    made, message, _ = create_user( address, secrets.token_urlsafe( 32 ) + "aA1!" )
    print( "ACCOUNT", address, "made" if made else f"NOT made: {message}" )
"""


def run_in_container( code, addresses ):
    """Ensures: the `ACCOUNT` lines the code printed inside the test server's container; nothing else of its output is kept."""
    done = subprocess.run( [ "docker", "exec", "-w", "/var/lupin/src", CONTAINER, "python", "-c", code, *addresses ], capture_output=True, text=True, timeout=120 )
    lines = [ line for line in done.stdout.splitlines() if line.startswith( "ACCOUNT" ) ]
    return lines or [ f"ACCOUNT no answer from the container (exit {done.returncode})" ]


def post_message( target, persona_id, test_email, test_token, label ):
    query = { "message": f"Row 239 probe, a person's message to a kernel persona, target {label}. No answer is needed.", "type": "user_initiated_message",
              "direction": "human_to_ai", "priority": "medium", "target_user": target, "sender_id": test_email, "job_id": persona_id }
    return door.ask( "POST", "/api/notify", query, { "Authorization": test_token } )


def measure():
    parser = configparser.ConfigParser(); parser.read( os.path.expanduser( "~/.lupin/config" ) )
    test_email, test_password = os.environ.get( "LUPIN_TEST_EMAIL" ), os.environ.get( "LUPIN_TEST_PASSWORD" )
    if "lupin" not in parser or not test_email or not test_password: door.say( "   the `[lupin]` section or the test account's two variables are missing: not run" ); return
    owner = door.OWNER_FILE.read_text().strip().lower() if door.OWNER_FILE.exists() else ""
    if test_email.lower() == owner: door.say( "   the test account is the owner's: not run" ); return
    service_email, service_password = parser[ "lupin" ][ "email" ], parser[ "lupin" ][ "password" ]
    door.SECRETS.extend( [ door.KEY_FILE.read_text().strip(), service_password, test_password, test_email ] )
    status, service_token = probe.sign_in( service_email, service_password )
    door.say( f"   the service sign-in ({service_email}): HTTP {status}" )
    status, test_token = probe.sign_in( test_email, test_password ) if service_token else ( None, None )
    door.say( f"   the test account's sign-in: HTTP {status}" )
    if not service_token or not test_token: return
    first_id, second_id = secrets.token_hex( 4 ), secrets.token_hex( 4 )
    first, words   = probe.open_guarded_session( f"cc-listener-{first_id}", service_token )
    second, words2 = probe.open_guarded_session( f"cc-listener-{second_id}", service_token )
    door.say( f"   persona ONE's socket (`cc-listener-<id>`, the service sign-in): `{words}`; persona TWO's socket, the same sign-in: `{words2}`" )
    if first and second:
        probe.collect( first, 1 ); probe.collect( second, 1 )
        for target in ACCOUNTS:
            for name, persona_id in ( ( "ONE", first_id ), ( "TWO", second_id ) ):
                status, reply = post_message( target, persona_id, test_email, test_token, f"{target}, persona {name}" )
                door.say( f"M  target {target}, `job_id` persona {name}'s: HTTP {status}; {probe.show( reply )}; on ONE's socket: {probe.describe( probe.collect( first ) )}; on TWO's socket: {probe.describe( probe.collect( second, 1 ) )}" )
        status, reply = post_message( ABSENT, first_id, test_email, test_token, "an address with no account" )
        door.say( f"M  control, target {ABSENT} (no account), `job_id` persona ONE's: HTTP {status}; {probe.show( reply )}; on ONE's socket: {probe.describe( probe.collect( first ) )}" )
    for client in ( first, second ):
        if client: client.close()


def main():
    now  = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    make = "--make" in sys.argv
    door.say( f"row239 the engines' accounts{', made' if make else ', measured'} · {socket.gethostname().split( '.' )[ 0 ]} · {now:%Y-%m-%d %H:%M} US East Coast · {door.URL} · container {CONTAINER}" )
    if make:
        for line in run_in_container( MAKE_ACCOUNTS, ACCOUNTS ): door.say( f"K  {line}" )
    for line in run_in_container( READ_ACCOUNTS, ( *ACCOUNTS, ABSENT ) ): door.say( f"A  {line}" )
    if not make: measure()
    out = door.HERE / "out" / f"row239-engine-accounts-{'made' if make else 'measured'}-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt"
    out.write_text( "\n".join( door.lines ) + "\n" )
    print( f"\nwritten: {out}" )


if __name__ == "__main__":
    main()
