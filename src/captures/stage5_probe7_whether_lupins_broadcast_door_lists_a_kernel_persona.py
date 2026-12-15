#!/usr/bin/env python3
"""
stage5_probe7_whether_lupins_broadcast_door_lists_a_kernel_persona.py

Stage 5, probe 7 (row 181; open decision 12 of the stage 5 plan, ruled 2026-12-14). Zero tokens: no engine is launched,
no model is called, nothing is posted, and nothing is written but this probe's own report under src/captures/out/.

The question. Broadcast-1 has a kernel persona receive a broadcast. Lupin's door for a broadcast is
`POST /api/commons/broadcast-to-cc-sessions`. Does that door reach a kernel persona at all?

How it is answered, and why no broadcast is pushed. The door's route takes a message and no list of recipients, so one
push goes to every live Claude Code session of the account, the two builders' seats among them. The probe therefore
reads instead of pushing:

  1. In lupin's checkout: which function gives the door its recipients, and where that function looks.
  2. In the kernel's package: whether any production file writes what that function reads.
  3. On the running Lupin: the roster the door would use, by the read-only `GET /api/commons/active-sessions`,
     with each recipient's kind (the part of its sender id before the `#`).

What it does not show: a frame arriving, or not arriving, on a kernel persona's held socket. Nothing in the record
needs that once 1 and 2 are read: a persona the door does not list is sent nothing.

Usage:
    python3 src/captures/stage5_probe7_whether_lupins_broadcast_door_lists_a_kernel_persona.py
    python3 src/captures/stage5_probe7_whether_lupins_broadcast_door_lists_a_kernel_persona.py --no-live   # the two readings only

Reads `~/.lupin/config` as `operator_ping.py` does. Prints no secret, token, email address or session hash.
"""
import argparse
import configparser
import datetime
import json
import os
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.request
import zoneinfo
from pathlib import Path

HERE         = Path( __file__ ).resolve().parent
CHECKOUT     = HERE.parent.parent
LUPIN        = Path( os.environ.get( "LUPIN_ROOT", "/mnt/lupin-data/lupin" ) )
DOOR         = LUPIN / "src/cosa/rest/routers/commons.py"
BRIDGE       = LUPIN / "src/lupin_cli/claude_code/hooks/lib/session_bridge.py"
KERNEL       = CHECKOUT / "src/uhw_kernel"
ROSTER_ROUTE = "/api/commons/active-sessions"
TIMEOUT      = 15
BRIDGE_WORDS = ( "session_bridge", "sessions_dir", "LUPIN_HOOK_SESSIONS_DIR", ".claude/sessions", "atomic_write_json" )


def get_head( folder ):
    """
    Ensures: returns the short commit of the checkout at folder, or "no git" when it has none
    """
    done = subprocess.run( [ "git", "-C", str( folder ), "rev-parse", "--short", "HEAD" ], capture_output=True, text=True )
    return done.stdout.strip() if done.returncode == 0 else "no git"


def find_lines( path, pattern ):
    """
    Requires: path is a readable text file; pattern is a regular expression
    Ensures : returns [ ( line number, stripped line ) ] for every line the pattern matches
    """
    found = []
    for number, line in enumerate( path.read_text( encoding="utf-8" ).split( "\n" ), 1 ):
        if re.search( pattern, line ): found.append( ( number, line.strip() ) )
    return found


def read_door():
    """
    Ensures: returns report lines saying which function gives the broadcast door and the roster route their sessions
    """
    lines = [ f"1. The door's recipients, read in lupin at {get_head( LUPIN )} ({DOOR.relative_to( LUPIN )})" ]
    for number, line in find_lines( DOOR, r"raw_sessions(_fn)?\s*=\s*find_active" ):
        lines.append( f"    line {number}: {line}" )
    for number, line in find_lines( DOOR, r'^\s*"/(broadcast-to-cc-sessions|active-sessions)",' ):
        lines.append( f"    line {number}: route {line}" )
    body = find_lines( DOOR, r"^class BroadcastRequestBody" )
    if body:
        start  = body[ 0 ][ 0 ]
        fields = [ line.split( ":" )[ 0 ].strip() for number, line in find_lines( DOOR, r"^\s{4}\w+\s*:\s" ) if start < number < start + 8 ]
        lines.append( f"    the request body's fields (line {start}): {', '.join( fields )}; a list of recipients is among them: {'yes' if any( 'session' in f or 'recipient' in f for f in fields ) else 'no'}" )
    lines.append( f"   Where that function looks ({BRIDGE.relative_to( LUPIN )})" )
    for number, line in find_lines( BRIDGE, r"^def find_active_voice_persona_sessions|^def find_active_sessions|^SESSION_DIR\s*=" ):
        lines.append( f"    line {number}: {line}" )
    return lines


def read_kernel():
    """
    Ensures: returns ( report lines, count ) for the kernel's production files that name a session bridge
    """
    hits = []
    for path in sorted( KERNEL.rglob( "*.py" ) ):
        if "tests" in path.relative_to( KERNEL ).parts: continue
        text = path.read_text( encoding="utf-8", errors="replace" )
        for word in BRIDGE_WORDS:
            if word in text: hits.append( f"    {path.relative_to( CHECKOUT )}: names `{word}`" )
    lines = [ f"2. The kernel's production files that name a session bridge, read at {get_head( CHECKOUT )} (words searched: {', '.join( BRIDGE_WORDS )})" ]
    lines += hits or [ "    none" ]
    return lines, len( hits )


def call( url, body=None, token=None ):
    """
    Ensures: returns ( http status, parsed JSON reply or {} ); never raises for an HTTP error status
    """
    headers = { "Content-Type": "application/json" }
    if token: headers[ "Authorization" ] = f"Bearer {token}"
    data    = json.dumps( body ).encode() if body is not None else None
    request = urllib.request.Request( url, data=data, method="POST" if body is not None else "GET", headers=headers )
    try:
        with urllib.request.urlopen( request, timeout=TIMEOUT ) as reply: status, text = reply.status, reply.read().decode()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode()
    try: return status, json.loads( text )
    except ValueError: return status, {}


def read_roster():
    """
    Ensures: returns report lines for the running Lupin's roster: its count and each recipient's kind, with no hash and no token
    """
    configuration = configparser.ConfigParser()
    if not configuration.read( os.path.expanduser( "~/.lupin/config" ) ): return [ "3. The running Lupin's roster: not read, ~/.lupin/config is missing" ]
    environment = configuration[ configuration[ "environments" ][ "default" ] ]
    account     = configuration[ CHECKOUT.name ]
    api_url     = environment[ "api_url" ].rstrip( "/" )
    lines       = [ f"3. The running Lupin's roster, by GET {ROSTER_ROUTE} at {api_url} (read-only)" ]
    status, reply = call( f"{api_url}/auth/login", { "email": account[ "email" ], "password": account[ "password" ] } )
    if status != 200: return lines + [ f"    sign-in refused: HTTP {status}" ]
    status, reply = call( f"{api_url}{ROSTER_ROUTE}", token=reply[ "tokens" ][ "access_token" ] )
    if status != 200: return lines + [ f"    the roster was refused: HTTP {status}" ]
    sessions = reply.get( "sessions", [] )
    kinds    = {}
    for session in sessions:
        kind = ( session.get( "sender_id" ) or "no sender id" ).split( "#" )[ 0 ]
        kinds[ kind ] = kinds.get( kind, 0 ) + 1
    lines.append( f"    sessions listed: {len( sessions )}" )
    for kind in sorted( kinds ): lines.append( f"        {kinds[ kind ]} x {kind}" )
    kernel_kinds = [ kind for kind in kinds if kind.split( "@" )[ 0 ] in ( "agy", "jetski" ) ]
    lines.append( f"    of them, with a kernel persona's sender id (`agy@…` or `jetski@…`): {sum( kinds[ k ] for k in kernel_kinds )}" )
    done = subprocess.run( [ "pgrep", "-af", "uhw_kernel|lupin-kernel" ], capture_output=True, text=True )
    alive = [ line for line in done.stdout.split( "\n" ) if line.strip() and "pgrep" not in line and "stage5_probe7" not in line ]
    lines.append( f"    kernel processes on this host while it was read: {len( alive )} (with none, the roster cannot hold a kernel persona whatever the door does; lines 1 and 2 carry the answer)" )
    return lines


def main():
    parser = argparse.ArgumentParser( description="Stage 5, probe 7: does Lupin's broadcast door list a kernel persona. Zero tokens, read-only." )
    parser.add_argument( "--no-live", action="store_true", help="skip the roster call; the two readings only" )
    arguments = parser.parse_args()
    now   = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )   # clocks are US East Coast (ruling protocol, Section 10)
    host  = socket.gethostname()
    lines = [ f"Stage 5, probe 7 · whether Lupin's broadcast door lists a kernel persona · {host} · {now.strftime( '%Y-%m-%d %H:%M' ) + ' US Eastern'}",
              "cost of this run: no engine launched, no model request, nothing posted", "" ]
    lines += read_door() + [ "" ]
    kernel_lines, count = read_kernel()
    lines += kernel_lines + [ "" ]
    if not arguments.no_live:
        try:    lines += read_roster()
        except ( KeyError, urllib.error.URLError, OSError ) as error: lines.append( f"3. The running Lupin's roster: not read: {type( error ).__name__}" )
        lines.append( "" )
    lines.append( "in one line: the door sends to the Claude Code sessions whose bridge files it finds; "
                  + ( "the kernel writes no such file, so the door lists no kernel persona." if count == 0 else f"the kernel names a session bridge in {count} place(s): read them before concluding." ) )
    lines.append( "decides: R1 and R2 of the stage 5 plan have no leg through Lupin's door in Phase 1. Not shown: a frame on a held socket (no broadcast was pushed: the route takes no list of recipients)." )
    report = "\n".join( lines ) + "\n"
    out    = HERE / "out" / f"stage5-probe7-broadcast-door-roster-{host}-{now.strftime( '%Y%m%dT%H%M%S' )}.txt"
    out.parent.mkdir( exist_ok=True )
    out.write_text( report, encoding="utf-8" )
    sys.stdout.write( report )
    print( f"report: {out.relative_to( CHECKOUT )}" )


if __name__ == "__main__":
    main()
