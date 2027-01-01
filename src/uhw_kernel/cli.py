"""
Command-line client for `lupin kernel` and `lupin persona` over the kernel Unix socket.

It implements `lupin kernel run|status|jobs`, `lupin kernel job run <name>`, `lupin kernel sweep [--apply]` and `lupin persona spawn|send|list|stop|respin|watch` against the control API.
Connections use `LUPIN_KERNEL_SOCKET`, defaulting to `~/.lupin/kernel/kernel.sock`, and send `Lupin-Client: cli/<build> api=<n>`.
`respin` waits for a busy persona's turn to end; `respin --now` cuts the turn.
Spawn and stop requests include a fresh `Idempotency-Key` per invocation, reused if the single retry runs.
Exit codes are 0 (done), 1 (refused), 2 (usage), and 3 (kernel unreachable or not ready).
The `watch` subcommand delegates to `watch.py`, and manifest loading uses PyYAML alongside the standard library.
"""
import getpass
import http.client
import json
import os
import sys
import time
import uuid

import yaml

from uhw_kernel import watch
from uhw_kernel.__main__ import StartEnded, build_settings_reader
from uhw_kernel.caller_word import build_start_lines
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.context_window_lookup import describe_pressure
from uhw_kernel.control_api import API_VERSION, KernelError
from uhw_kernel.kernel_clock import ZONE_SETTING, get_zone
from uhw_kernel.lupin_root import read_launch_words, read_lupin_root
from uhw_kernel.planning_is_prompting import PinError, pin_commit

BUILD            = "0.0.1"
PROGRAM          = "lupin"
EXIT_DONE        = 0
EXIT_REFUSED     = 1                    # the command line's code for a refusal, a kernel's or a missing variable's (row 268)
EXIT_USAGE       = 2
EXIT_UNREACHABLE = 3
VIEWS            = ( "conversation", "work", "everything" )
JOB_WAIT_SECONDS = 300                  # `lupin kernel job run` waits this long for the run's end before it gives up
JOB_POLL_SECONDS = 0.5
LOG_SWEEP_JOB    = "log.sweep"                   # `lupin kernel sweep` is this job, forced or dry (row 277)
MISSING_ERRORS   = ( ConfigurationError, StartEnded )      # a variable or a setting a command needs and cannot read (row 268)
USAGE            = """usage: lupin kernel run
       lupin kernel status [--json]
       lupin kernel jobs [--json]
       lupin kernel job run <name> [--json]
       lupin kernel sweep [--apply] [--json]
       lupin kernel engines [--json]
       lupin kernel vet <engine> [--model NAME]
       lupin planning-is-prompting pin <commit>
       lupin persona spawn <manifest file | role> [--count N] [--override key=value ...] [--wait SECONDS] [--json]
       lupin persona send <persona id> <text> [--urgent] [--channel operator|console] [--json]
       lupin persona list [--manager ID] [--subtree] [--json]
       lupin persona stop <persona id> [--json]
       lupin persona respin <persona id> [--now] [--model <name>] [--json]
       lupin persona watch <persona id> [conversation|work|everything] [--no-follow]"""


class UsageError( Exception ):
    """The command line is not a command."""


class Unreachable( Exception ):
    """The kernel cannot be reached or is not ready; `message` is what the operator reads."""


def build_refusal_line( error ):
    """
    Return the line printed on standard error when a command lacks something it needs.

    Requires:
        - error is the exception that named what is missing

    Ensures:
        - returns ( line, exit code ): `lupin: <the error's own words>` on one line, and the refusal's code
        - an error with no words is named by its class, so the line is never empty after the colon

    Raises:
        - nothing
    """
    words = " ".join( str( error ).split() )
    return f"{PROGRAM}: {words or type( error ).__name__}", EXIT_REFUSED


def get_socket_path():
    """
    Return the kernel socket path from the environment or default location.

    Ensures:
        - returns `LUPIN_KERNEL_SOCKET` if set, else `~/.lupin/kernel/kernel.sock` expanded

    Raises:
        - nothing
    """
    return os.environ.get( "LUPIN_KERNEL_SOCKET", os.path.expanduser( "~/.lupin/kernel/kernel.sock" ) )


def call_kernel( method, path, body=None, key=None, query=None ):
    """
    Send an HTTP request to the kernel over its Unix socket and return the JSON response.

    Requires:
        - method and path name a route of the control API
        - body is a dictionary or None

    Ensures:
        - returns (status, document) for any response, including error bodies
        - retries once with the same Idempotency-Key if the connection breaks after sending

    Raises:
        - Unreachable when the socket is absent or refuses the connection
        - Unreachable when the kernel returns 503 while starting or stopping
        - Unreachable when the connection breaks twice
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
    """
    Format a persona row as one line for `lupin persona list`.

    Requires:
        - `row` is a mapping with keys `persona_id`, `state`, `role`, `engine`, `model`, `manager_id`, and `pressure`.

    Ensures:
        - Returns one formatted line with the ID, state, role, engine, asked-for model, manager, and pressure status, an unknown one with its sentence.
        - Uses `-` when `manager_id` is falsy.

    Raises:
        - KeyError when a required key is missing from `row`.
    """
    return f"{row[ 'persona_id' ]}  {row[ 'state' ]:<14} {row[ 'role' ]:<16} {row[ 'engine' ]:<7} {row[ 'model' ]}  manager {row[ 'manager_id' ] or '-'}  pressure {describe_pressure( row[ 'pressure' ] )}"


def flatten_status( document, prefix="" ):
    """Ensures: ( dotted name, value ) pairs of the status page, in order."""
    pairs = []
    for name, value in document.items():
        if isinstance( value, dict ) and value: pairs += flatten_status( value, f"{prefix}{name}." )
        else: pairs.append( ( f"{prefix}{name}", json.dumps( value ) if isinstance( value, ( dict, list ) ) else value ) )
    return pairs


def read_options( arguments, flags, valued ):
    """
    Parse command arguments into positional words and option values.

    Requires:
        - flags contains option names like `--urgent` that take no value.
        - valued contains option names that take a following value.

    Ensures:
        - Returns `(positional, options)` with positional words in order.
        - Flags map to `True` and valued options map to their value.
        - `--override` may repeat and collects its values in a list.

    Raises:
        - UsageError when an option is unknown or a required value is missing.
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
    Build the request body for `POST /personas` from a target and options.

    Requires:
        - `target` is a manifest file path or a role name.

    Ensures:
        - Returns a dict with `role`, plus optional `count` and `overrides`.
        - Includes the parsed YAML template under `manifest` when `target` is a file.

    Raises:
        - UsageError when a manifest file does not define a string `role`.
        - UsageError when `--count` is not a positive whole number.
        - UsageError when an `--override` entry is not in `key=value` form.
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
    """
    Spawn personas from a manifest or role and print the resulting rows.

    Ensures:
        - Sends the spawn request with a fresh key.
        - With `--wait N`, waits for each spawned row until it is idle or failed.
        - Prints the resulting rows to `out` as JSON or formatted text.
        - Returns `EXIT_REFUSED` if the kernel refuses or any spawn fails, otherwise `EXIT_DONE`.

    Raises:
        - UsageError when the positional argument count is not one.
        - UsageError when `--wait` is not an integer from 0 to 60.
    """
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
    """
    Send a text message to a persona and print the response.

    Requires:
        - `arguments` contains a persona ID and message text, with optional `--urgent`, `--json`, and `--channel` options.

    Ensures:
        - Posts the message to the kernel and prints the response as JSON or a summary line to `out`.
        - Returns `EXIT_DONE` on HTTP 200, or prints the refusal to `err` and returns `EXIT_REFUSED` otherwise.

    Raises:
        - UsageError when `arguments` does not have exactly two positional arguments.
    """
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


def respin_persona( arguments, out, err ):
    """
    Re-spin a persona, waiting for its turn to end unless `--now` is given.

    Ensures:
        - the re-spin is sent with a fresh key; `--now` sends `now: true`, which cuts a running turn.
        - a persona that is busy and not cut prints `re-spin requested: <name> re-spins when its turn ends` and returns done.
        - any other answer prints the `respinning` row.

    Raises:
        - UsageError when the command does not take exactly one persona id.
    """
    positional, options = read_options( arguments, ( "--json", "--now" ), ( "--model", ) )
    if len( positional ) != 1: raise UsageError( "respin takes a persona id" )
    body             = { "trigger": "operator", "now": "--now" in options, **( { "model": options[ "--model" ] } if "--model" in options else {} ) }
    status, document = call_kernel( "POST", f"/personas/{positional[ 0 ]}/respin", body=body, key=uuid.uuid4().hex )
    if status != 202: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out )
    elif document.get( "waiting" ): print( f"re-spin requested: {document[ 'name' ]} re-spins when its turn ends", file=out )
    else: print( format_row( document ), file=out )
    return EXIT_DONE


def show_status( arguments, out, err ):
    """
    Print the status page.

    Requires:
        - `arguments` holds no word, and `--json` at most

    Ensures:
        - prints the page raw with `--json`
        - otherwise prints, first, the sentence of a host that cannot make scopes (from `host.can_scope`), then the page as aligned `name  value` lines
        - returns `EXIT_DONE`, or `EXIT_REFUSED` when the kernel refuses the request

    Raises:
        - UsageError when a word is given
    """
    positional, options = read_options( arguments, ( "--json", ), () )
    if positional: raise UsageError( "status takes no words" )
    status, document = call_kernel( "GET", "/status" )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out ); return EXIT_DONE
    pairs = flatten_status( document )
    width = max( len( name ) for name, _ in pairs )
    for line in build_start_lines( document[ "host" ][ "can_scope" ] ): print( line, file=out )
    for name, value in pairs: print( f"{name:<{width}}  {value}", file=out )
    return EXIT_DONE


def watch_persona( arguments, out, err ):
    """
    Tail a persona's log through the watch mapper.

    Pass `--no-follow` to print existing log entries and exit. The default view is `work`.

    Requires:
        - `arguments` contains a persona ID and an optional view name in `VIEWS`.

    Ensures:
        - Returns `EXIT_DONE` after streaming the log to `out`.
        - Prints the refusal to `err` and returns `EXIT_REFUSED` if the kernel lookup fails.
        - Reads no settings and no variable of Lupin's: each row shows the time its line carries (row 268).

    Raises:
        - `UsageError` when `arguments` has the wrong arity or an unknown view name.
    """
    positional, options = read_options( arguments, ( "--no-follow", ), () )
    if not 1 <= len( positional ) <= 2 or ( len( positional ) == 2 and positional[ 1 ] not in VIEWS ): raise UsageError( f"watch takes a persona id and a view: {', '.join( VIEWS )}" )
    status, document = call_kernel( "GET", f"/personas/{positional[ 0 ]}" )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    from pathlib import Path
    watch.watch( Path( document[ "log_dir" ] ), view=positional[ 1 ] if len( positional ) == 2 else "work", follow="--no-follow" not in options, out=out )
    return EXIT_DONE


def format_job( job ):
    """
    Format one job of the table as one line for `lupin kernel jobs`.

    Requires:
        - job is an entry of `GET /jobs`

    Ensures:
        - returns the name, cadence, enabled, last run and last result, and the last run's detail when it has one
        - a value the kernel has not yet set prints as `-`

    Raises:
        - KeyError when a field of the entry is missing
    """
    detail = "" if job[ "detail" ] is None else "  " + json.dumps( job[ "detail" ] )
    enabled = "enabled" if job[ "enabled" ] else "disabled"
    return f"{job[ 'name' ]:<15} {job[ 'cadence' ]:<16} {enabled:<8}  last run {job[ 'last_run' ] or '-'}  last result {job[ 'last_status' ] or '-'}{detail}"


def list_jobs( arguments, out, err ):
    """Ensures: the job table printed, one line per job, or raw with `--json`."""
    positional, options = read_options( arguments, ( "--json", ), () )
    if positional: raise UsageError( "jobs takes no words" )
    status, document = call_kernel( "GET", "/jobs" )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out )
    else:
        for job in document[ "jobs" ]: print( format_job( job ), file=out )
    return EXIT_DONE


def wait_for_job( name, wait_seconds=JOB_WAIT_SECONDS, poll_seconds=JOB_POLL_SECONDS, sleep=time.sleep, monotonic=time.monotonic ):
    """
    Wait for a forced run's end by polling `GET /jobs`.

    The route answers 202 before the run ends, so the command reads the table until the job stops running.

    Requires:
        - the run of `name` was answered 202, so the job read `running` when it was claimed

    Ensures:
        - returns the job's entry once it no longer reads `running`, or None when `wait_seconds` pass first

    Raises:
        - Unreachable when the kernel stops answering
    """
    deadline = monotonic() + wait_seconds
    while True:
        status, document = call_kernel( "GET", "/jobs" )
        job = next( ( job for job in document.get( "jobs", [] ) if job[ "name" ] == name ), None ) if status == 200 else None
        if job is not None and not job[ "running" ]: return job
        if monotonic() >= deadline: return None
        sleep( poll_seconds )


def force_job( name, options, out, err ):
    """
    Force one run of a job and wait for its end.

    `lupin kernel job run <name>` and `lupin kernel sweep --apply` share it.

    Requires:
        - options are the command's options; `--json` prints the job's entry raw

    Ensures:
        - on 202, waits for the run's end and prints the job's line (or raw with `--json`); returns 0 when the run was ok, 1 when it failed
        - a job already running prints `lupin: <name> is already running` and returns 1 (row 278)
        - a run that has not ended within `JOB_WAIT_SECONDS` prints one line and returns 1

    Raises:
        - UsageError for a job name the table does not hold
        - Unreachable when no kernel answers
    """
    status, document = call_kernel( "POST", f"/jobs/{name}/run" )
    if status == 422 and document[ "error" ][ "detail" ].get( "field" ) == "name": raise UsageError( document[ "error" ][ "message" ] )
    if status == 409 and document[ "error" ][ "code" ] == "state_conflict": print( f"{PROGRAM}: {document[ 'error' ][ 'message' ]}", file=err ); return EXIT_REFUSED
    if status != 202: print_refusal( status, document, err ); return EXIT_REFUSED
    job = wait_for_job( name )
    if job is None: print( f"{PROGRAM}: {name} has not finished after {JOB_WAIT_SECONDS} s; read `lupin kernel jobs` for its end", file=err ); return EXIT_REFUSED
    print( json.dumps( job ) if "--json" in options else format_job( job ), file=out )
    return EXIT_DONE if job[ "last_status" ] == "ok" else EXIT_REFUSED


def run_job( arguments, out, err ):
    """
    Force one run of a job and wait for its end: `lupin kernel job run <name>`.

    Ensures:
        - the run forced and waited for as `force_job` does

    Raises:
        - UsageError for a job name the table does not hold, or a malformed command line
    """
    positional, options = read_options( arguments, ( "--json", ), () )
    if len( positional ) != 2 or positional[ 0 ] != "run": raise UsageError( "job takes run and a job name" )
    return force_job( positional[ 1 ], options, out, err )


def format_swept_row( row ):
    """
    Format one row of the sweep's dry run as one line for `lupin kernel sweep`.

    Requires:
        - row is an entry of `would_delete`, in `log.swept`'s fields

    Ensures:
        - returns the reason, the persona (`kernel` for the kernel's own log), the bytes and every file the row would delete

    Raises:
        - KeyError when a field of the entry is missing
    """
    owner = row[ "persona_id" ] if row[ "persona_id" ] is not None else "kernel"
    return f"{row[ 'reason' ]:<12} {owner:<10} {row[ 'bytes' ]:>12} bytes  {', '.join( row[ 'deleted' ] )}"


def sweep_logs( arguments, out, err ):
    """
    List what the log sweep would delete, or delete it: `lupin kernel sweep [--apply]`.

    Open decision 13, as row 277 ruled it.

    The dry run is the default and asks the route for `log.sweep`'s list outside the forced run; `--apply` forces the job.

    Ensures:
        - a dry run prints one line per row the sweep would delete and a closing count (or the route's document with `--json`),
          deletes nothing and returns 0, whether or not the job is running
        - `--apply` forces `log.sweep` and waits for its end as `force_job` does; while the job runs it prints
          `lupin: log.sweep is already running` and returns 1

    Raises:
        - UsageError for any word beyond the two options
        - Unreachable when no kernel answers
    """
    positional, options = read_options( arguments, ( "--apply", "--json" ), () )
    if positional: raise UsageError( "sweep takes no words" )
    if "--apply" in options: return force_job( LOG_SWEEP_JOB, options, out, err )
    status, document = call_kernel( "POST", f"/jobs/{LOG_SWEEP_JOB}/run", body={ "dry_run": True } )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out ); return EXIT_DONE
    rows = document[ "would_delete" ]
    for row in rows: print( format_swept_row( row ), file=out )
    print( f"{len( rows )} to delete; nothing deleted (a dry run: --apply deletes)" if rows else "nothing to delete", file=out )
    return EXIT_DONE


def format_engine( entry ):
    """
    Format one entry of the vetted-versions file as one line for `lupin kernel engines`.

    Requires:
        - entry is an element of `GET /engines`

    Ensures:
        - returns the engine, version, verdict, cause, the time vetted and `running` while a run is in progress; a value not yet set prints as `-`

    Raises:
        - KeyError when a field of the entry is missing
    """
    running = "  running" if entry[ "running" ] else ""
    return f"{entry[ 'engine' ]:<10} {entry[ 'version' ]:<24} {entry[ 'verdict' ]:<8} {entry.get( 'cause' ) or '-':<18} vetted {entry.get( 'vetted_at' ) or '-'}{running}"


def list_engines( arguments, out, err ):
    """Ensures: the vetted-versions file printed one line for each version, or raw with `--json`."""
    positional, options = read_options( arguments, ( "--json", ), () )
    if positional: raise UsageError( "engines takes no words" )
    status, document = call_kernel( "GET", "/engines" )
    if status != 200: print_refusal( status, document, err ); return EXIT_REFUSED
    if "--json" in options: print( json.dumps( document ), file=out )
    else:
        for entry in document[ "engines" ]: print( format_engine( entry ), file=out )
    return EXIT_DONE


def vet_engine( arguments, out, err ):
    """
    Force a trial of an engine's installed version: `lupin kernel vet <engine>`.

    It takes the option `--model NAME`.

    Ensures:
        - returns at the route's 202, prints `Trial of <engine> started. Read the answer with: lupin kernel engines` and returns 0; the verdict's card tells the rest
        - any other answer is printed as every refusal is and returns 1

    Raises:
        - UsageError for an engine the host does not know (the route's 422 on `binary`), or a malformed command line
        - Unreachable when no kernel answers
    """
    positional, options = read_options( arguments, (), ( "--model", ) )
    if len( positional ) != 1: raise UsageError( "vet takes one engine" )
    status, document = call_kernel( "POST", f"/engines/{positional[ 0 ]}/vet", body={ "model": options[ "--model" ] } if "--model" in options else None )
    if status == 422 and document[ "error" ][ "detail" ].get( "field" ) == "binary": raise UsageError( document[ "error" ][ "message" ] )
    if status != 202: print_refusal( status, document, err ); return EXIT_REFUSED
    print( f"Trial of {positional[ 0 ]} started. Read the answer with: lupin kernel engines", file=out )
    return EXIT_DONE


def run_kernel():
    """
    Start and serve the kernel in this process.

    Ensures:
        - Delegates to `uhw_kernel.__main__.run_service` and returns its exit code.

    Raises:
        - nothing
    """
    from uhw_kernel import __main__ as start
    return start.run_service()


def read_application_zone( environment ):
    """
    Read `app timezone` from the settings, for a command with no running kernel.

    Requires:
        - environment maps variable names to values.

    Ensures:
        - returns the application's ZoneInfo

    Raises:
        - ConfigurationError or StartEnded when a launch variable is missing or the settings reader cannot be built
        - KernelError when `app timezone` is not in force or names no zone
    """
    root, words = read_lupin_root( environment ), read_launch_words( environment )
    manager = build_settings_reader( environment, root, words )
    return get_zone( { ZONE_SETTING: manager.get( ZONE_SETTING, silent=True ) } )


def pin_planning_is_prompting( arguments, out, err ):
    """
    Pin this host's planning-is-prompting checkout for every later launch.

    It works on the files of the operator's own account and needs no running kernel, only the settings' zone.

    Requires:
        - arguments are the words after the group; out and err are text streams.

    Ensures:
        - prints the full commit pinned and returns 0; a refused pin prints its one line to `err` and returns 1

    Raises:
        - UsageError for any other command line
    """
    positional, _ = read_options( arguments, (), () )
    if len( positional ) != 2 or positional[ 0 ] != "pin": raise UsageError( "planning-is-prompting takes pin and a commit" )
    try: commit = pin_commit( os.path.expanduser( "~" ), positional[ 1 ], getpass.getuser(), time.time(), read_application_zone( os.environ ) )
    except ( PinError, OSError, KernelError ) as error:
        print( f"{PROGRAM}: {error}", file=err )
        return EXIT_REFUSED
    print( f"pinned {commit}", file=out )
    return EXIT_DONE


KERNEL_COMMANDS  = { "jobs": list_jobs, "job": run_job, "sweep": sweep_logs, "engines": list_engines, "vet": vet_engine }
PERSONA_COMMANDS = { "spawn": spawn_personas, "send": send_message, "list": list_personas, "stop": stop_persona, "respin": respin_persona, "watch": watch_persona }


def main( arguments, out=None, err=None, kernel_runner=None ):
    """
    Dispatch a CLI command and return its exit code.

    Requires:
        - `arguments` is the command line without the program name.

    Ensures:
        - Runs the matched command and returns its exit code (0, 1, 2, or 3).
        - Prints the usage text to `err` on a usage error.
        - A command that lacks a variable or a setting it needs prints one line, `lupin: <what is missing>`, to `err`
          and returns `EXIT_REFUSED`, never a traceback (row 268).

    Raises:
        - nothing
    """
    out, err = out if out is not None else sys.stdout, err if err is not None else sys.stderr
    try:
        if len( arguments ) >= 2 and arguments[ 0 ] == "kernel" and arguments[ 1 ] == "run" and len( arguments ) == 2:
            return ( kernel_runner or run_kernel )()
        if len( arguments ) >= 2 and arguments[ 0 ] == "kernel" and arguments[ 1 ] == "status": return show_status( arguments[ 2: ], out, err )
        if len( arguments ) >= 2 and arguments[ 0 ] == "kernel" and arguments[ 1 ] in KERNEL_COMMANDS: return KERNEL_COMMANDS[ arguments[ 1 ] ]( arguments[ 2: ], out, err )
        if len( arguments ) >= 2 and arguments[ 0 ] == "persona" and arguments[ 1 ] in PERSONA_COMMANDS: return PERSONA_COMMANDS[ arguments[ 1 ] ]( arguments[ 2: ], out, err )
        if len( arguments ) >= 1 and arguments[ 0 ] == "planning-is-prompting": return pin_planning_is_prompting( arguments[ 1: ], out, err )
        raise UsageError( "not a command" )
    except UsageError as error:
        print( f"lupin: {error}\n{USAGE}", file=err )
        return EXIT_USAGE
    except Unreachable as error:
        print( f"lupin: {error}", file=err )
        return EXIT_UNREACHABLE
    except MISSING_ERRORS as error:
        line, code = build_refusal_line( error )
        print( line, file=err )
        return code


if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
