"""The command line: `lupin kernel run|status` and `lupin persona spawn|send|list|stop|watch` (Phase 1 spec, Section 3; control API contract spec).

A thin client of the control API over the kernel's Unix socket (`LUPIN_KERNEL_SOCKET`, default `~/.lupin/kernel/kernel.sock`). It sends
`Lupin-Client: cli/<build> api=<n>` and, for a spawn and a stop, a fresh `Idempotency-Key` for each invocation that its one retry reuses.
Exit codes (contract Section 4): 0 done; 1 refused (any error body); 2 usage; 3 the kernel is unreachable or not ready.
`watch` is `watch.py`'s read-only tail. Standard library and PyYAML (a manifest file is YAML).
"""
import http.client
import json
import os
import sys
import uuid

import yaml

from uhw_kernel import watch
from uhw_kernel.control_api import API_VERSION

BUILD            = "0.0.1"
EXIT_DONE        = 0
EXIT_REFUSED     = 1
EXIT_USAGE       = 2
EXIT_UNREACHABLE = 3
VIEWS            = ( "conversation", "work", "everything" )
USAGE            = """usage: lupin kernel run
       lupin kernel status [--json]
       lupin persona spawn <manifest file | role> [--count N] [--override key=value ...] [--wait SECONDS] [--json]
       lupin persona send <persona id> <text> [--urgent] [--channel operator|console] [--json]
       lupin persona list [--manager ID] [--subtree] [--json]
       lupin persona stop <persona id> [--json]
       lupin persona watch <persona id> [conversation|work|everything] [--no-follow]"""


class UsageError( Exception ):
    """The command line is not a command."""


class Unreachable( Exception ):
    """The kernel cannot be reached or is not ready; `message` is what the operator reads."""


def get_socket_path():
    """Ensures: the kernel's socket path: `LUPIN_KERNEL_SOCKET`, else `~/.lupin/kernel/kernel.sock`."""
    return os.environ.get( "LUPIN_KERNEL_SOCKET", os.path.expanduser( "~/.lupin/kernel/kernel.sock" ) )


def call_kernel( method, path, body=None, key=None, query=None ):
    """
    Requires: method and path name a route of the control API; body is a dictionary or None
    Ensures:
        - returns ( status, document ) for any answer, an error body included
        - a request that was sent and whose connection then broke is sent once more with the same Idempotency-Key
    Raises: Unreachable for a socket that is absent or refuses, a kernel that is starting or stopping (503), or a second broken connection
    """
    socket_path = get_socket_path()
    target      = path if not query else path + "?" + "&".join( f"{name}={value}" for name, value in query.items() )
    headers     = { "Lupin-Client": f"cli/{BUILD} api={API_VERSION}", "Content-Type": "application/json" }
    if key is not None: headers[ "Idempotency-Key" ] = key
    payload = None if body is None else json.dumps( body )
    for attempt in ( 1, 2 ):
        connection = watch.UnixConnection( socket_path )
        try:
            connection.request( method, target, body=payload, headers=headers )
            response = connection.getresponse()
            document = json.loads( response.read() or b"null" )
            break
        except ( FileNotFoundError, ConnectionRefusedError ):
            raise Unreachable( f"The kernel is not running: nothing answers at {socket_path}." )
        except ( ConnectionResetError, BrokenPipeError, http.client.RemoteDisconnected ):
            if attempt == 2: raise Unreachable( f"The kernel closed the connection at {socket_path} twice." )
        finally:
            connection.close()
    if response.status == 503: raise Unreachable( document[ "error" ][ "message" ] )
    return response.status, document


def print_refusal( status, document, err ):
    """Ensures: the refusal's one sentence on `err`."""
    print( f"refused ({document[ 'error' ][ 'code' ]}): {document[ 'error' ][ 'message' ]}", file=err )


def format_row( row ):
    """Ensures: one line for a row: id, state, role, engine, the asked-for model and its manager, the columns of `lupin persona list`."""
    return f"{row[ 'persona_id' ]}  {row[ 'state' ]:<14} {row[ 'role' ]:<16} {row[ 'engine' ]:<7} {row[ 'model' ]}  manager {row[ 'manager_id' ] or '-'}"


def flatten_status( document, prefix="" ):
    """Ensures: ( dotted name, value ) pairs of the status page, in order."""
    pairs = []
    for name, value in document.items():
        if isinstance( value, dict ) and value: pairs += flatten_status( value, f"{prefix}{name}." )
        else: pairs.append( ( f"{prefix}{name}", json.dumps( value ) if isinstance( value, ( dict, list ) ) else value ) )
    return pairs


def read_options( arguments, flags, valued ):
    """
    Requires: flags and valued are the option names (`--urgent`) this command takes, without and with a value
    Ensures: ( positional words, { option: True | value | [ values ] } ); `--override` may repeat
    Raises: UsageError for an option the command does not take or a value that is missing
    """
    positional, options, index = [], {}, 0
    while index < len( arguments ):
        word = arguments[ index ]
        if word in flags:
            options[ word ] = True
        elif word in valued:
            index += 1
            if index >= len( arguments ): raise UsageError( f"{word} needs a value" )
            options.setdefault( word, [] ).append( arguments[ index ] ) if word == "--override" else options.__setitem__( word, arguments[ index ] )
        elif word.startswith( "--" ):
            raise UsageError( f"unknown option {word}" )
        else:
            positional.append( word )
        index += 1
    return positional, options


def build_spawn_body( target, options ):
    """
    Requires: target is a manifest file's path or a role's name
    Ensures: the body of `POST /personas`: a role, a count, the overrides; a manifest file's whole template rides in `manifest`
    Raises: UsageError for a count that is not a positive whole number or an override that is not key=value
    """
    body = { "role": target }
    if os.path.isfile( target ):
        with open( target, encoding="utf-8" ) as handle: manifest = yaml.safe_load( handle )
        if not isinstance( manifest, dict ) or not isinstance( manifest.get( "role" ), str ): raise UsageError( f"{target} is not a manifest: it names no role" )
        body = { "role": manifest[ "role" ], "manifest": manifest }
    if "--count" in options:
        if not options[ "--count" ].isdigit() or int( options[ "--count" ] ) < 1: raise UsageError( "--count is a whole number of at least 1" )
        body[ "count" ] = int( options[ "--count" ] )
    overrides = {}
    for pair in options.get( "--override", [] ):
        name, separator, value = pair.partition( "=" )
        if not separator or not name: raise UsageError( f"an override is key=value, not {pair!r}" )
        overrides[ name ] = value
    if overrides: body[ "overrides" ] = overrides
    return body


def spawn_personas( arguments, out, err ):
    """Ensures: the spawn is sent with a fresh key, the rows are printed, and with `--wait N` each row is waited for until it is idle or failed."""
    positional, options = read_options( arguments, ( "--json", ), ( "--count", "--override", "--wait" ) )
    if len( positional ) != 1: raise UsageError( "spawn takes one manifest file or role" )
    wait = options.get( "--wait" )
    if wait is not None and ( not wait.isdigit() or int( wait ) > 60 ): raise UsageError( "--wait is 0 to 60 seconds" )
    status, document = call_kernel( "POST", "/personas", build_spawn_body( positional[ 0 ], options ), key=uuid.uuid4().hex )
    if status != 202: print_refusal( status, document, err ); return EXIT_REFUSED
    rows = document[ "rows" ]
    if wait is not None:
        waited = []
        for row in rows:
            _, latest = call_kernel( "GET", f"/personas/{row[ 'persona_id' ]}", query={ "wait_for": "idle", "timeout": wait } )
            waited.append( latest )
        rows = waited
    if "--json" in options: print( json.dumps( { "rows": rows } ), file=out )
    else:
        for row in rows: print( format_row( row ) + f"  spawn {row[ 'spawn' ][ 'status' ]}", file=out )
    return EXIT_REFUSED if any( row[ "spawn" ][ "status" ] == "failed" for row in rows ) else EXIT_DONE


def send_message( arguments, out, err ):
    """Ensures: the text is sent to the persona and the disposition and the message id are printed."""
    positional, options = read_options( arguments, ( "--urgent", "--json" ), ( "--channel", ) )
    if len( positional ) != 2: raise UsageError( "send takes a persona id and a text" )
    body = { "text": positional[ 1 ], "urgent": "--urgent" in options, "channel": options.get( "--channel", "operator" ) }
    status, document = call_kernel( "POST", f"/personas/{positional[ 0 ]}/messages", body )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out )
    else: print( f"{document[ 'disposition' ]}  message {document[ 'message_id' ]}  queued position {document[ 'queued_position' ]}", file=out )
    return EXIT_DONE


def list_personas( arguments, out, err ):
    """Ensures: the rows are printed, one line each, or raw with `--json`."""
    positional, options = read_options( arguments, ( "--subtree", "--json" ), ( "--manager", ) )
    if positional: raise UsageError( "list takes no words" )
    query = { "manager_id": options[ "--manager" ] } if "--manager" in options else {}
    if "--subtree" in options: query[ "subtree" ] = "true"
    status, document = call_kernel( "GET", "/personas", query=query )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out )
    else:
        for row in document[ "rows" ]: print( format_row( row ), file=out )
    return EXIT_DONE


def stop_persona( arguments, out, err ):
    """Ensures: the dismissal is sent with a fresh key and the `dismissing` row printed."""
    positional, options = read_options( arguments, ( "--json", ), () )
    if len( positional ) != 1: raise UsageError( "stop takes a persona id" )
    status, document = call_kernel( "DELETE", f"/personas/{positional[ 0 ]}", key=uuid.uuid4().hex )
    if status != 202: print_refusal( status, document, err ); return EXIT_REFUSED
    print( json.dumps( document ) if "--json" in options else format_row( document ), file=out )
    return EXIT_DONE


def show_status( arguments, out, err ):
    """Ensures: the status page as aligned `name  value` lines, or raw with `--json`."""
    positional, options = read_options( arguments, ( "--json", ), () )
    if positional: raise UsageError( "status takes no words" )
    status, document = call_kernel( "GET", "/status" )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out ); return EXIT_DONE
    pairs = flatten_status( document )
    width = max( len( name ) for name, _ in pairs )
    for name, value in pairs: print( f"{name:<{width}}  {value}", file=out )
    return EXIT_DONE


def watch_persona( arguments, out, err ):
    """Ensures: the persona's log is tailed through the mapper (`watch.py`); `--no-follow` prints what is there and ends."""
    positional, options = read_options( arguments, ( "--no-follow", ), () )
    if not 1 <= len( positional ) <= 2 or ( len( positional ) == 2 and positional[ 1 ] not in VIEWS ): raise UsageError( f"watch takes a persona id and a view: {', '.join( VIEWS )}" )
    status, document = call_kernel( "GET", f"/personas/{positional[ 0 ]}" )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    from pathlib import Path
    watch.watch( Path( document[ "log_dir" ] ), view=positional[ 1 ] if len( positional ) == 2 else "work", follow="--no-follow" not in options, out=out )
    return EXIT_DONE


def run_kernel():
    """Ensures: the kernel starts and serves in this process (`uhw_kernel.__main__.run_service`), and its exit code is returned."""
    from uhw_kernel import __main__ as start
    return start.run_service()


PERSONA_COMMANDS = { "spawn": spawn_personas, "send": send_message, "list": list_personas, "stop": stop_persona, "watch": watch_persona }


def main( arguments, out=None, err=None, kernel_runner=None ):
    """
    Requires: arguments is the command line without the program's name
    Ensures: the command runs and its exit code is returned: 0, 1, 2 or 3 as the module's docstring says; a usage mistake prints the usage on `err`
    """
    out, err = out if out is not None else sys.stdout, err if err is not None else sys.stderr
    try:
        if len( arguments ) >= 2 and arguments[ 0 ] == "kernel" and arguments[ 1 ] == "run" and len( arguments ) == 2:
            return ( kernel_runner or run_kernel )()
        if len( arguments ) >= 2 and arguments[ 0 ] == "kernel" and arguments[ 1 ] == "status": return show_status( arguments[ 2: ], out, err )
        if len( arguments ) >= 2 and arguments[ 0 ] == "persona" and arguments[ 1 ] in PERSONA_COMMANDS: return PERSONA_COMMANDS[ arguments[ 1 ] ]( arguments[ 2: ], out, err )
        raise UsageError( "not a command" )
    except UsageError as error:
        print( f"lupin: {error}\n{USAGE}", file=err )
        return EXIT_USAGE
    except Unreachable as error:
        print( f"lupin: {error}", file=err )
        return EXIT_UNREACHABLE


if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
