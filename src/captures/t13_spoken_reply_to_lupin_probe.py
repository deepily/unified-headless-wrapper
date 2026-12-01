#!/usr/bin/env python3
"""Row 176 of "Outstanding actions": a persona's spoken reply, as the Phase 1 spec's Section 9 words it, against
Lupin's `/api/notify` as it stands. Zero tokens. Reads lupin's source (never writes lupin); asks the
destructive-test server four things, each addressed to an account that does not exist.

A. The route's parameters: which of the names the reply uses the door knows (`type`, `notification_type`,
   `payload`, `sender_id`, `job_id`, `abstract`, `target_user`), and whether it reads a request body.
B. What the door answers a post that is not a question, by case: the `status`, `delivered` and `delivery_path`
   of each reply its source builds, whether each carries `notification_id` (lupin's merge 50cb49c7c of
   2026-12-01 adds it), and where a post that carries a `job_id` is also sent.
C. Who else reads a `#`-suffixed sender today: whether lupin holds the grant check of the proven persona
   identity ruling, and what AH4L's listener does with a frame that is not a human's message.
D. Four requests to the server the kernel is pointed at, with the key of `kernel lupin key file`:
     1. `type` set to a word the door does not know;
     2. `notification_type` set to that word, and no `type`;
     3. the reply as Section 9 words it: `notification_type=task`, and `payload.engine` in a JSON body;
     4. the reply under the door's own names: `type=task`, an engine-named sender with a persona suffix.
   The door checks the type before it looks the account up, and looks the account up before it stores or sends
   anything, so 1 shows which name is read and 2 to 4 end at "User not found". The key is never printed. Lupin
   stamps the key's `last_used_at` and counts requests 2 to 4 against their sender's rate limit; nothing else changes.

Run: python3 src/captures/t13_spoken_reply_to_lupin_probe.py [--lupin /mnt/lupin-data/lupin] [--url http://localhost:8000] [--no-requests]
"""
import ast, json, pathlib, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

DEFAULT_LUPIN  = pathlib.Path( "/mnt/lupin-data/lupin" )
ROUTE_FILE     = "src/cosa/rest/routers/notifications.py"
QUEUE_FILE     = "src/cosa/rest/notification_fifo_queue.py"
MANAGER_FILE   = "src/cosa/rest/websocket_manager.py"
LISTENER_FILE  = "src/lupin_cli/claude_code/hooks/lib/cc_notification_listener.py"
KEY_FILE       = pathlib.Path( "~/.lupin/notification-api.key" ).expanduser()
NOBODY         = "nobody@example.invalid"
UNKNOWN_TYPE   = "no-such-type"
PERSONA_ID     = "00000000"
SENDER         = f"agy@lupin.deepily.ai#{PERSONA_ID}"
ENGINE         = { "payload": { "engine": { "name": "agy", "version": "1.4.7", "model": "probe" } } }
REPLY          = { "message": "Row 176 probe: a spoken reply.", "abstract": "Row 176 probe.", "job_id": PERSONA_ID, "priority": "high", "target_user": NOBODY }
NAMES_OF_REPLY = ( "message", "abstract", "job_id", "priority", "type", "notification_type", "payload", "sender_id", "target_user" )

def find_route( source ):
    """Ensures: the syntax node of `notify_user`"""
    return next( node for node in ast.walk( ast.parse( source ) ) if isinstance( node, ast.AsyncFunctionDef ) and node.name == "notify_user" )

def read_query_parameters( function ):
    """Ensures: the names of the parameters of the route that a caller gives in the query string"""
    names    = [ argument.arg for argument in function.args.args ]
    defaults = [ None ] * ( len( names ) - len( function.args.defaults ) ) + list( function.args.defaults )
    return [ name for name, default in zip( names, defaults ) if isinstance( default, ast.Call ) and getattr( default.func, "id", "" ) == "Query" ]

def read_replies( function ):
    """Ensures: ( status, delivered, delivery_path, whether it holds `notification_id`, line ) for every reply the route builds as a dict holding `delivered`"""
    found = []
    for node in ast.walk( function ):
        if not isinstance( node, ast.Dict ): continue
        pairs = { key.value: value for key, value in zip( node.keys, node.values ) if isinstance( key, ast.Constant ) }
        if "delivered" not in pairs or "status" not in pairs: continue
        found.append( tuple( ast.unparse( pairs[ name ] ) if name in pairs else "absent" for name in ( "status", "delivered", "delivery_path" ) ) + ( "notification_id" in pairs, node.lineno ) )
    return sorted( found, key=lambda reply: reply[ 4 ] )

def count_lines( path, pattern ):
    """Ensures: the numbers of the lines of the file that hold the pattern"""
    return [ number for number, line in enumerate( path.read_text( encoding="utf-8" ).splitlines(), 1 ) if re.search( pattern, line ) ]

def ask( url, query, key, body=None ):
    """Ensures: ( status code, text ) of one POST to the door; a failure to connect is returned as text, never raised"""
    headers = { "X-API-Key": key }
    data    = None
    if body is not None:
        headers[ "Content-Type" ] = "application/json"
        data = json.dumps( body ).encode( "utf-8" )
    request = urllib.request.Request( url + "/api/notify?" + urllib.parse.urlencode( query ), method="POST", headers=headers, data=data )
    try:
        with urllib.request.urlopen( request, timeout=10 ) as reply: return reply.status, reply.read().decode( "utf-8", "replace" )
    except urllib.error.HTTPError as error: return error.code, error.read().decode( "utf-8", "replace" )
    except Exception as error: return None, f"{type( error ).__name__}: {error}"

def main( arguments ):
    lupin = pathlib.Path( arguments[ arguments.index( "--lupin" ) + 1 ] ) if "--lupin" in arguments else DEFAULT_LUPIN
    url   = ( arguments[ arguments.index( "--url" ) + 1 ] if "--url" in arguments else "http://localhost:8000" ).rstrip( "/" )
    head  = subprocess.run( [ "git", "-C", str( lupin ), "rev-parse", "--short=10", "HEAD" ], capture_output=True, text=True ).stdout.strip()
    print( f"lupin at {head} ({lupin}); the server asked: {url}" )

    source     = ( lupin / ROUTE_FILE ).read_text( encoding="utf-8" )
    function   = find_route( source )
    body       = ast.get_source_segment( source, function )
    parameters = read_query_parameters( function )

    print( "\n== A. the names the reply uses, against the route's parameters" )
    print( f"parameters a caller gives, all in the query string: {len( parameters )}" )
    for name in NAMES_OF_REPLY:
        print( f"   {name:20} {'a parameter of the door' if name in parameters else 'not a parameter of the door'}" )
    print( f"a request body read by the route: {'yes' if 'Body(' in body or 'request.json' in body or 'request.body' in body else 'no'}" )
    types = re.search( r"valid_types\s*=\s*\[(.*?)\]", body, re.S )
    types = re.findall( r'"([^"]+)"', types.group( 1 ) ) if types else []
    print( f"types accepted: {len( types )}; `task` among them: {'yes' if 'task' in types else 'no'}; `info`: {'yes' if 'info' in types else 'no'}" )

    print( "\n== B. what the door answers a post that asks no question, as its source builds each reply" )
    replies = read_replies( function )
    print( f"replies built with a `delivered` field: {len( replies )}" )
    for status, delivered, path, has_id, line in replies:
        print( f"   line {line:5}  status {status:28} delivered {delivered:6} delivery_path {path:14} notification_id {'yes' if has_id else 'no'}" )
    print( f"`notification_id` in every one of them: {'yes' if replies and all( reply[ 3 ] for reply in replies ) else 'no'}" )
    sites = count_lines( lupin / ROUTE_FILE, r"emit_to_user_or_listener_sync\(" )
    print( f"places in the route's file that send to the human and to the session named `cc-listener-<job_id>`: {len( sites )} (lines {', '.join( map( str, sites ) )})" )
    pushes = count_lines( lupin / QUEUE_FILE, r"emit_to_user_or_listener_sync\(" )
    named  = count_lines( lupin / MANAGER_FILE, r"cc-listener-\{job_id\}" )
    print( f"the queue's push sends there too: {'yes' if pushes else 'no'} ({QUEUE_FILE}, lines {', '.join( map( str, pushes ) )})" )
    print( f"the helper names the session: {'yes' if named else 'no'} ({MANAGER_FILE})" )

    print( "\n== C. who else reads the sender, and what AH4L's listener does with a frame that is not a human's message" )
    grant = subprocess.run( f"grep -rl --include=*.py require_kernel_grant {lupin / 'src'} | wc -l", shell=True, capture_output=True, text=True ).stdout.strip()
    print( f"files under lupin's src that hold `require_kernel_grant`: {grant}" )
    skips = count_lines( lupin / LISTENER_FILE, r'notif_type\s*!=\s*"user_initiated_message"' )
    print( f"AH4L's listener passes over every type but `user_initiated_message`: {'yes' if skips else 'not found'} ({LISTENER_FILE}, line {', '.join( map( str, skips ) )})" )
    tests = count_lines( lupin / LISTENER_FILE, r"not in \{self\.accepted_ids\}" )
    print( f"the listener's test on the frame's `job_id`: line {', '.join( map( str, tests ) )}" )

    if "--no-requests" in arguments: return 0
    print( "\n== D. four requests, each to an account that does not exist" )
    if not KEY_FILE.exists(): print( f"no key file at {KEY_FILE}; nothing asked" ); return 0
    key = KEY_FILE.read_text().strip()
    for label, query, sent_body in (
        ( "1. `type` set to a word the door does not know",                 { **REPLY, "type": UNKNOWN_TYPE }, None ),
        ( "2. `notification_type` set to that word, no `type`",             { **REPLY, "notification_type": UNKNOWN_TYPE }, None ),
        ( "3. as Section 9 words it: `notification_type`, a JSON body",     { **REPLY, "notification_type": "task" }, ENGINE ),
        ( "4. the door's own names: `type=task`, an engine-named sender",   { **REPLY, "type": "task", "sender_id": SENDER }, None ) ):
        status, text = ask( url, query, key, sent_body )
        try: detail = json.dumps( json.loads( text ).get( "detail" ) )
        except Exception: detail = text
        print( f"   {label:62} HTTP {status}: {detail[ :120 ]}" )
    return 0

if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
