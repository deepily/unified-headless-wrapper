#!/usr/bin/env python3
"""Row 114 of "Outstanding actions": what a card the kernel posts to Lupin's `/api/notify` must and may carry.
Zero tokens. Reads lupin's route (never writes lupin); asks the destructive-test server three things it refuses.

A. The route as lupin's source states it: every parameter, which are required, its defaults, the types and
   priorities it accepts, whether a caller can give a `payload`, and the sender it assumes when none is given.
B. The kernel's settings as lupin's file holds them: whether any names the human a card is addressed to.
C. Three requests to the server the kernel is pointed at (`kernel lupin url`, with the key of `kernel lupin key
   file`), each one refused before anything is stored or shown to anyone:
     1. the card as `build_human_card` returns it (message, priority, type) and nothing else;
     2. the same with `type=info`, addressed to an account that does not exist;
     3. the same with `type=alert`, addressed to an account that does not exist.
   The key itself is never printed. Lupin stamps the key's `last_used_at`; nothing else changes.

Run: python3 src/captures/t23_card_to_lupin_probe.py [--lupin /mnt/lupin-data/lupin] [--url http://localhost:8000] [--no-requests]
"""
import ast, configparser, json, os, pathlib, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

DEFAULT_LUPIN = pathlib.Path( "/mnt/lupin-data/lupin" )
ROUTE_FILE    = "src/cosa/rest/routers/notifications.py"
SETTINGS_FILE = "src/conf/lupin-app.ini"
KEY_FILE      = pathlib.Path( "~/.lupin/notification-api.key" ).expanduser()
NOBODY        = "nobody@example.invalid"
CARD          = { "message": "Row 114 probe: a card with three fields.", "priority": "low", "type": "alert" }

def read_route_parameters( source ):
    """
    Ensures: ( name, required, default text ) for every parameter of `notify_user` that a caller gives in the query
    """
    tree     = ast.parse( source )
    function = next( node for node in ast.walk( tree ) if isinstance( node, ast.AsyncFunctionDef ) and node.name == "notify_user" )
    names    = [ argument.arg for argument in function.args.args ]
    defaults = [ None ] * ( len( names ) - len( function.args.defaults ) ) + list( function.args.defaults )
    found    = []
    for name, default in zip( names, defaults ):
        if not ( isinstance( default, ast.Call ) and getattr( default.func, "id", "" ) == "Query" ): continue
        first    = default.args[ 0 ] if default.args else None
        required = isinstance( first, ast.Constant ) and first.value is Ellipsis
        found.append( ( name, required, "" if required else ast.unparse( first ) ) )
    return found, function

def read_list( function_source, name ):
    match = re.search( name + r"\s*=\s*\[(.*?)\]", function_source, re.S )
    return re.findall( r'"([^"]+)"', match.group( 1 ) ) if match else []

def ask( url, query, key ):
    request = urllib.request.Request( url + "/api/notify?" + urllib.parse.urlencode( query ), method="POST", headers={ "X-API-Key": key } )
    try:
        with urllib.request.urlopen( request, timeout=10 ) as reply: return reply.status, reply.read().decode( "utf-8", "replace" )
    except urllib.error.HTTPError as error: return error.code, error.read().decode( "utf-8", "replace" )
    except Exception as error: return None, f"{type( error ).__name__}: {error}"

def main( arguments ):
    lupin = pathlib.Path( arguments[ arguments.index( "--lupin" ) + 1 ] ) if "--lupin" in arguments else DEFAULT_LUPIN
    url   = ( arguments[ arguments.index( "--url" ) + 1 ] if "--url" in arguments else "http://localhost:8000" ).rstrip( "/" )
    head  = subprocess.run( [ "git", "-C", str( lupin ), "rev-parse", "--short=10", "HEAD" ], capture_output=True, text=True ).stdout.strip()
    print( f"lupin at {head} ({lupin}); the server asked: {url}" )

    print( "\n== A. the route, as lupin's source states it" )
    source = ( lupin / ROUTE_FILE ).read_text( encoding="utf-8" )
    parameters, function = read_route_parameters( source )
    body     = ast.get_source_segment( source, function )
    required = [ name for name, needed, _ in parameters if needed ]
    print( f"parameters a caller gives, all in the query string: {len( parameters )}; required: {len( required )} ({', '.join( required )})" )
    for name, needed, default in parameters:
        if name in ( "message", "type", "priority", "target_user", "title", "sender_id", "direction", "job_id", "abstract", "suppress_ding", "session_name", "idempotency_key", "persist", "response_requested" ):
            print( f"   {name:20} {'required' if needed else 'default ' + default}" )
    print( f"a parameter named `payload`: {'yes' if any( name == 'payload' for name, _, _ in parameters ) else 'no'}; a request body read by the route: {'yes' if 'Body(' in body else 'no'}" )
    types = read_list( body, "valid_types" )
    print( f"types accepted ({len( types )}): {', '.join( types )}" )
    print( f"   `info` among them: {'yes' if 'info' in types else 'no'}; `alert`: {'yes' if 'alert' in types else 'no'}" )
    print( f"priorities accepted: {', '.join( read_list( body, 'valid_priorities' ) )}" )
    fallback = re.search( r'return "([^"]+@[^"]+)"', source[ source.index( "def resolve_sender_id" ): source.index( "def _persist_notification_sync" ) ] )
    print( f"the sender assumed when none is given and the message opens with no [PREFIX]: {fallback.group( 1 ) if fallback else 'not found'}" )
    print( f"files under lupin's src that hold the text `kernel_event`: {int( subprocess.run( 'grep -rl kernel_event ' + str( lupin / 'src' ) + ' | wc -l', shell=True, capture_output=True, text=True ).stdout.strip() or 0 )}" )
    limiter = configparser.ConfigParser( interpolation=None ); limiter.read( lupin / SETTINGS_FILE, encoding="utf-8" )
    limits  = { key: value for section in limiter.sections() for key, value in limiter[ section ].items() if key.startswith( "messaging backpressure" ) }
    print( f"the limit on posts from one sender: {limits.get( 'messaging backpressure max per session' )} in {limits.get( 'messaging backpressure window seconds' )} seconds (enabled: {limits.get( 'messaging backpressure enabled' )}); over it, a 429" )

    print( "\n== B. the kernel's settings in lupin's file" )
    lines = [ line.split( "=", 1 )[ 0 ].strip() for line in ( lupin / SETTINGS_FILE ).read_text( encoding="utf-8" ).splitlines() if line.startswith( "kernel " ) and "=" in line ]
    names = sorted( set( lines ) )
    about = [ name for name in names if re.search( r"owner|operator|recipient|human|email|sender|target", name ) ]
    print( f"kernel settings written: {len( names )} names; of them naming a person, an address or a sender: {len( about )} {about}" )
    print( f"kernel settings that begin `kernel lupin`: {[ name for name in names if name.startswith( 'kernel lupin' ) ]}" )

    if "--no-requests" in arguments: return 0
    print( "\n== C. three requests the server refuses" )
    if not KEY_FILE.exists(): print( f"no key file at {KEY_FILE}; nothing asked" ); return 0
    key = KEY_FILE.read_text().strip()
    for label, query in ( ( "1. the three fields alone", dict( CARD ) ),
                          ( "2. type info, to an account that does not exist", { **CARD, "type": "info", "target_user": NOBODY } ),
                          ( "3. type alert, to an account that does not exist", { **CARD, "target_user": NOBODY } ) ):
        status, text = ask( url, query, key )
        try: detail = json.dumps( json.loads( text ).get( "detail" ) )
        except Exception: detail = text
        print( f"   {label:50} HTTP {status}: {detail[ :260 ]}" )
    return 0

if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
