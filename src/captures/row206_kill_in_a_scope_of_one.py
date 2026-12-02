#!/usr/bin/env python3
"""Row 206 (the builder's entry of 2026-12-02 12:53): what is left to read when the cgroup's kill empties a scope of one.

Zero tokens: no engine is started. Each trial starts one process alone in a transient scope capped at 64 MiB with the swap
bound (`systemd-run --user --scope`, the host capacity spec's Section 3, but in a slice of this probe's own, never
`lupin-personas.slice`). After three seconds that process becomes, by `exec`, an allocator of 256 MiB, so the kill takes the
only process the scope holds, as it takes a persona's engine. The probe then says, for the launch with `--collect` (the
kernel's) and without it, what each of five witnesses saw:

  wait status    how the scope's process ended, as its parent sees it (the kernel is the engine's parent)
  watcher        a reader that held the scope's `memory.events` open and waited on it (POLLPRI), then read the count
  after          the same file read by path once the process has been reaped (what the builder's test does)
  systemd        `systemctl --user show <unit> -p Result`, read after the end
  parent slice   the `oom_kill` count of the slice above the scope, before and after (`memory.events` counts descendants)

    python3 src/captures/row206_kill_in_a_scope_of_one.py [trials, default 5]

It kills nothing it did not start, and writes src/captures/out/row206-kill-in-a-scope-of-one-<host>-<date>.txt.
"""
import datetime
import os
import pathlib
import select
import socket
import subprocess
import sys
import threading
import time
import zoneinfo

HERE           = pathlib.Path( __file__ ).resolve().parent
CAP_BYTES      = 64 * 1048576
ALLOCATION_MIB = 256
SLICE          = "uhw-row206-probe.slice"
ALLOCATOR      = ( f"block = bytearray( {ALLOCATION_MIB} * 1048576 )\n"
                   "for offset in range( 0, len( block ), 4096 ): block[ offset ] = 1\n" )


def read_kill_count( text ):
    for line in text.splitlines():
        words = line.split()
        if len( words ) == 2 and words[ 0 ] == "oom_kill": return int( words[ 1 ] )
    return 0


def show( unit, *properties ):
    answer = subprocess.run( [ "systemctl", "--user", "show", unit ] + [ f"--property={name}" for name in properties ], capture_output=True, text=True )
    return dict( line.split( "=", 1 ) for line in answer.stdout.splitlines() if "=" in line )


def watch_events( path, seen ):
    """Ensures: seen holds what a reader that kept the file open read at each notification, until the file is gone."""
    try: descriptor = os.open( path, os.O_RDONLY )
    except OSError as refusal: seen.append( ( "open failed", refusal.strerror ) ); return
    poller = select.poll(); poller.register( descriptor, select.POLLPRI | select.POLLERR )
    started = time.monotonic()
    while time.monotonic() - started < 12:
        if not poller.poll( 200 ): continue
        try: text = os.pread( descriptor, 4096, 0 ).decode()
        except OSError as refusal: seen.append( ( "read failed", refusal.strerror ) ); break
        seen.append( ( "read", read_kill_count( text ) ) )
        if not os.path.exists( path ): break
    os.close( descriptor )


def run_trial( number, collect ):
    unit    = f"uhw-row206-probe-{os.getpid()}-{'c' if collect else 'n'}{number}"
    command = [ "systemd-run", "--user", "--scope", "--quiet" ] + ( [ "--collect" ] if collect else [] ) + [
                "-p", "MemoryAccounting=yes", "-p", f"MemoryMax={CAP_BYTES}", "-p", "MemorySwapMax=0", f"--slice={SLICE}", f"--unit={unit}", "--",
                "sh", "-c", f"sleep 3; exec python3 -c '{ALLOCATOR}'" ]
    process = subprocess.Popen( command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
    time.sleep( 1.5 )
    group   = "/sys/fs/cgroup" + show( f"{unit}.scope", "ControlGroup" ).get( "ControlGroup", "" )
    parent  = os.path.dirname( group )
    members = pathlib.Path( group, "cgroup.procs" ).read_text().split()
    before  = read_kill_count( pathlib.Path( parent, "memory.events" ).read_text() )
    seen    = []
    watcher = threading.Thread( target=watch_events, args=( f"{group}/memory.events", seen ) ); watcher.start()
    status  = process.wait()
    try: after = str( read_kill_count( pathlib.Path( group, "memory.events" ).read_text() ) )
    except OSError as refusal: after = f"gone ({refusal.strerror})"
    watcher.join()
    time.sleep( 0.5 )
    state   = show( f"{unit}.scope", "LoadState", "ActiveState", "Result" )
    try: parent_after = str( read_kill_count( pathlib.Path( parent, "memory.events" ).read_text() ) )
    except OSError as refusal: parent_after = f"gone ({refusal.strerror})"
    counts  = [ value for word, value in seen if word == "read" ]
    watched = f"count {max( counts )}" if counts else "; ".join( f"{word}: {value}" for word, value in seen ) or "no notification"
    subprocess.run( [ "systemctl", "--user", "reset-failed", f"{unit}.scope" ], capture_output=True )
    return ( f"{'yes' if collect else 'no':<9}{number:<6}{len( members ):<9}{status:<12}{watched:<18}{after:<28}"
             f"{state.get( 'LoadState', '?' ) + '/' + state.get( 'ActiveState', '?' ) + '/' + state.get( 'Result', '?' ):<34}{before} -> {parent_after}" )


def main():
    trials = int( sys.argv[ 1 ] ) if len( sys.argv ) > 1 else 5
    now    = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )
    lines  = [ f"row206 kill in a scope of one · {socket.gethostname().split( '.' )[ 0 ]} · {now:%Y-%m-%d %H:%M} US East Coast",
               subprocess.run( [ "systemctl", "--version" ], capture_output=True, text=True ).stdout.splitlines()[ 0 ] + f" · Linux {os.uname().release}",
               f"cap {CAP_BYTES // 1048576} MiB, swap bound 0, allocation {ALLOCATION_MIB} MiB, one process in the scope; a wait status of -9 is SIGKILL",
               "members is read at 1.5 seconds, when the scope holds the shell and its sleep; from 3 seconds it holds the allocator alone",
               "",
               f"{'collect':<9}{'trial':<6}{'members':<9}{'wait status':<12}{'watcher':<18}{'after, by path':<28}{'systemd load/active/result':<34}parent slice" ]
    for collect in ( True, False ):
        for number in range( 1, trials + 1 ):
            lines.append( run_trial( number, collect ) )
    subprocess.run( [ "systemctl", "--user", "stop", SLICE ], capture_output=True )
    text = "\n".join( lines ) + "\n"
    out  = HERE / "out" / f"row206-kill-in-a-scope-of-one-{socket.gethostname().split( '.' )[ 0 ]}-{now:%Y%m%d}.txt"
    out.write_text( text )
    print( text + f"\nwritten: {out}" )


if __name__ == "__main__":
    main()
