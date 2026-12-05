#!/usr/bin/env python3
"""
Row 220 of "Outstanding actions": the facts the reconnect's test needs before it may restart
Lupin's test server (the container `lupin-rest-test`, port 8000) on the test VM.

Zero tokens, read-only: it restarts nothing, submits nothing, signs in nowhere and writes nothing
but its own report to standard output.

What it reads:
    A. what `GET /api/busy` answers on port 8000 with no sign-in, and lupin's own verdict on it
       (`cosa.rest.venue_idle`)
    B. the two server containers' `Created`, `StartedAt` and `RestartCount`, and whether this
       account reads them without `sudo`
    C. the deploy stamp `/mnt/lupin-data/lupin/.deployed-ref`, and how long after it each
       container was started by the last deploy
    D. the deploys the deployed tree's reflog holds, each against the promotion windows
    E. the promotion windows as lupin's settings file gives them
    F. lupin's own count of each server's starts (`io/managed-bounce/boot-counter-<port>.txt`)
    G. what reached the test server in the fifteen minutes after its last start, by caller:
       when it was ready, and when the deploy that started it last asked it anything

Usage:
    python3 src/captures/row220_restart_guard_facts.py \
        > src/captures/out/row220-restart-guard-facts-$(hostname)-$(TZ=America/New_York date +%Y%m%d).txt
"""
import datetime
import json
import os
import re
import socket
import subprocess
import urllib.request
import zoneinfo

LUPIN_ROOT     = "/mnt/lupin-data/lupin"
DEPLOYED_REF   = f"{LUPIN_ROOT}/.deployed-ref"
SETTINGS_FILE  = f"{LUPIN_ROOT}/src/conf/lupin-app.ini"
TEST_CONTAINER = "lupin-rest-test"
MAIN_CONTAINER = "lupin-rest-cloud-gpu"
APP_ZONE       = zoneinfo.ZoneInfo( "America/New_York" )
WINDOWS_BEGAN  = datetime.datetime( 2026, 12, 3, 16, 10, tzinfo=APP_ZONE )      # Rick's word on row 215
NEAR_WINDOW_SECONDS = 1800


def run_command( argv ):
    """Ensures: returns ( exit code, standard output and standard error as one stripped string ); never raises."""
    try:
        done = subprocess.run( argv, capture_output=True, text=True, timeout=30 )
        return done.returncode, ( done.stdout + done.stderr ).strip()
    except Exception as e:
        return 127, f"{type( e ).__name__}: {e}"


def get_url( url ):
    """Ensures: returns ( HTTP status or None, body text or the failure's words ); never raises."""
    try:
        with urllib.request.urlopen( url, timeout=5 ) as response:
            return response.status, response.read().decode()
    except Exception as e:
        return None, f"{type( e ).__name__}: {e}"


def parse_instant( text ):
    """Ensures: returns an aware datetime for an ISO 8601 instant, docker's nanoseconds cut to microseconds."""
    text = re.sub( r"(\.\d{6})\d+", r"\1", text.strip() ).replace( "Z", "+00:00" )
    return datetime.datetime.fromisoformat( text )


def say_clock( instant ):
    """Ensures: returns the instant in the app time zone, to the second."""
    return instant.astimezone( APP_ZONE ).strftime( "%Y-%m-%d %H:%M:%S %Z" )


def read_container( name ):
    """Ensures: returns ( dict with Created, StartedAt, RestartCount, Status ) or None when docker did not answer."""
    code, out = run_command( [ "docker", "inspect", "--format",
                               "{{.Created}} {{.State.StartedAt}} {{.RestartCount}} {{.State.Status}}", name ] )
    if code != 0:
        print( f"  {name}: docker inspect failed ({code}): {out}" )
        return None
    created, started, restarts, status = out.split()
    return { "Created": parse_instant( created ), "StartedAt": parse_instant( started ),
             "RestartCount": int( restarts ), "Status": status }


def read_windows():
    """Ensures: returns ( the setting's lines as found, the windows as ( hour, minute ) pairs from the first line )."""
    lines = [ line.strip() for line in open( SETTINGS_FILE, encoding="utf-8" )
              if line.strip().lower().startswith( "test promotion windows" ) ]
    pairs = [ ( int( h ), int( m ) ) for h, m in re.findall( r"(\d{1,2}):(\d{2})", lines[ 0 ] ) ] if lines else []
    return lines, pairs


def get_seconds_after_window( instant, windows ):
    """Ensures: returns the seconds from the latest window at or before the instant, in the app time zone."""
    local = instant.astimezone( APP_ZONE )
    best  = None
    for offset in ( -1, 0 ):
        day = local.date() + datetime.timedelta( days=offset )
        for hour, minute in windows:
            opened = datetime.datetime( day.year, day.month, day.day, hour, minute, tzinfo=APP_ZONE )
            if opened <= local and ( best is None or opened > best ): best = opened
    return None if best is None else ( local - best ).total_seconds()


def main():
    now = datetime.datetime.now( datetime.timezone.utc )
    print( f"row 220 · restart guard facts · host {socket.gethostname()} · read {say_clock( now )}" )
    print( "zero tokens; read-only; nothing restarted, nothing submitted, no sign-in" )

    print( "\n== A. the queue's occupancy, asked with no sign-in ==" )
    for port in ( 8000, 7999 ):
        status, body = get_url( f"http://localhost:{port}/api/busy" )
        print( f"  GET :{port}/api/busy -> {status}  {body}" )
        if status == 200:
            print( f"    fields: {', '.join( sorted( json.loads( body ) ) )}" )
    environment = dict( os.environ, PYTHONPATH=f"{LUPIN_ROOT}/src" )
    try:
        done = subprocess.run( [ "python3", "-m", "cosa.rest.venue_idle", "--port", "8000" ],
                               capture_output=True, text=True, timeout=30, env=environment, cwd=LUPIN_ROOT )
        print( f"  lupin's own verdict, `python3 -m cosa.rest.venue_idle --port 8000` -> exit {done.returncode} (0 idle, 1 busy, 2 unknown)" )
        for line in ( done.stdout + done.stderr ).strip().splitlines(): print( f"    {line}" )
    except Exception as e:
        print( f"  venue_idle could not be run: {type( e ).__name__}: {e}" )
    status, body = get_url( "http://localhost:8000/api/get-queue/run" )
    print( f"  GET :8000/api/get-queue/run with no sign-in -> {status}  {body[ :120 ]}" )

    print( "\n== B. the containers, read without sudo ==" )
    code, groups = run_command( [ "id", "-nG" ] )
    print( f"  this account is in the group `docker`: {'docker' in groups.split()}" )
    containers = {}
    for name in ( TEST_CONTAINER, MAIN_CONTAINER ):
        found = read_container( name )
        if found is None: continue
        containers[ name ] = found
        print( f"  {name}: Created {say_clock( found[ 'Created' ] )} · StartedAt {say_clock( found[ 'StartedAt' ] )} · "
               f"RestartCount {found[ 'RestartCount' ]} · {found[ 'Status' ]} · "
               f"StartedAt minus Created {( found[ 'StartedAt' ] - found[ 'Created' ] ).total_seconds():.1f}s" )

    print( "\n== C. the deploy stamp against the containers' starts ==" )
    try:
        line  = open( DEPLOYED_REF, encoding="utf-8" ).read().strip()
        sha, stamped_text, mode = line.split()
        stamped = parse_instant( stamped_text )
        mtime   = datetime.datetime.fromtimestamp( os.stat( DEPLOYED_REF ).st_mtime, datetime.timezone.utc )
        print( f"  {DEPLOYED_REF}: {sha[ :12 ]} · stamped {say_clock( stamped )} · {mode}" )
        print( f"  the file's own modification time: {say_clock( mtime )} ({( mtime - stamped ).total_seconds():+.1f}s from its second field)" )
        code, head = run_command( [ "git", "-C", LUPIN_ROOT, "rev-parse", "HEAD" ] )
        print( f"  the tree's HEAD equals the stamp's first field: {head == sha}" )
        for name, found in containers.items():
            gap = ( found[ "StartedAt" ] - stamped ).total_seconds()
            print( f"  {name} started {gap:+.1f}s from the stamp" )
        fetch_head = f"{LUPIN_ROOT}/.git/FETCH_HEAD"
        if os.path.exists( fetch_head ):
            fetched = datetime.datetime.fromtimestamp( os.stat( fetch_head ).st_mtime, datetime.timezone.utc )
            print( f"  .git/FETCH_HEAD written {( fetched - stamped ).total_seconds():+.1f}s from the stamp" )
    except Exception as e:
        print( f"  the stamp could not be read: {type( e ).__name__}: {e}" )

    print( "\n== E. the promotion windows, from lupin's settings file ==" )
    lines, windows = read_windows()
    for line in lines: print( f"  {line}" )
    print( f"  read as: {', '.join( f'{h:02d}:{m:02d}' for h, m in windows )} (app time zone)" )

    print( "\n== D. the deploys the deployed tree's reflog holds ==" )
    code, out = run_command( [ "git", "-C", LUPIN_ROOT, "reflog", "--date=iso-strict", "-n", "400" ] )
    deploys = []
    for line in out.splitlines():
        found = re.search( r"\{(\d{4}-\d{2}-\d{2}T[^}]+)\}: reset: moving to FETCH_HEAD", line )
        if found: deploys.append( parse_instant( found.group( 1 ) ) )
    print( f"  reflog entries `reset: moving to FETCH_HEAD`: {len( deploys )}" )
    since   = [ instant for instant in deploys if instant >= WINDOWS_BEGAN ]
    near    = 0
    print( f"  since the windows began ({say_clock( WINDOWS_BEGAN )}): {len( since )}" )
    for instant in since:
        after = get_seconds_after_window( instant, windows )
        inside = after is not None and after <= NEAR_WINDOW_SECONDS
        near += inside
        print( f"    {say_clock( instant )} · {'' if after is None else f'{after / 60:.0f} minutes after a window'} · "
               f"{'within' if inside else 'OUTSIDE'} {NEAR_WINDOW_SECONDS // 60} minutes of a window" )
    print( f"  within {NEAR_WINDOW_SECONDS // 60} minutes after a window: {near} of {len( since )}; outside: {len( since ) - near}" )

    print( "\n== F. lupin's own count of each server's starts ==" )
    for port in ( 8000, 7999 ):
        path = f"{LUPIN_ROOT}/io/managed-bounce/boot-counter-{port}.txt"
        try:
            written = datetime.datetime.fromtimestamp( os.stat( path ).st_mtime, datetime.timezone.utc )
            print( f"  {path}: {open( path, encoding='utf-8' ).read().strip()} · written {say_clock( written )}" )
        except Exception as e:
            print( f"  {path}: not read ({type( e ).__name__}: {e})" )

    print( "\n== G. the test server's first fifteen minutes after its last start ==" )
    found = containers.get( TEST_CONTAINER )
    if found is not None:
        started = found[ "StartedAt" ]
        until   = started + datetime.timedelta( minutes=15 )
        code, out = run_command( [ "docker", "logs", "-t", "--since", started.isoformat(), "--until", until.isoformat(), TEST_CONTAINER ] )
        ready, callers = None, {}
        for line in out.splitlines():
            parts = line.split( " ", 1 )
            if len( parts ) < 2: continue
            try: at = parse_instant( parts[ 0 ] )
            except ValueError: continue
            if ready is None and "Application startup complete" in parts[ 1 ]: ready = at
            request = re.search( r"INFO:\s+(\d+\.\d+\.\d+\.\d+):\d+ - \"(\w+) ([^ ?\"]+)", parts[ 1 ] )
            if request:
                caller = "the container's own health check" if request.group( 1 ) == "127.0.0.1" else "a caller outside the container"
                entry  = callers.setdefault( caller, { "count": 0, "last": None, "last_path": None, "paths": {} } )
                entry[ "count" ] += 1
                entry[ "last" ], entry[ "last_path" ] = at, request.group( 3 )
                entry[ "paths" ][ request.group( 3 ) ] = entry[ "paths" ].get( request.group( 3 ), 0 ) + 1
        if ready is not None:
            print( f"  started {say_clock( started )}; `Application startup complete` {( ready - started ).total_seconds():+.1f}s later" )
        for caller, entry in callers.items():
            print( f"  {caller}: {entry[ 'count' ]} requests; the last {( entry[ 'last' ] - started ).total_seconds():+.1f}s after the start, {entry[ 'last_path' ]}" )
            print( f"    paths: {', '.join( f'{path} x{count}' for path, count in sorted( entry[ 'paths' ].items() ) )}" )


if __name__ == "__main__":
    main()
