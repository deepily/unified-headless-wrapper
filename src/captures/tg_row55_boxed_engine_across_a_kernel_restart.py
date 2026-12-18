#!/usr/bin/env python3
"""
Trust gate, the box (trust-gate rows 55 and 96): two real engines inside the box, taken back across a restart of the
kernel. IT SPENDS TOKENS: about four turns of Antigravity on the model named (default `gemini-flash-next`).

It is the last part of `TG-Box-7`, which `tg_row55_boxed_engine_under_the_kernel.py` leaves out: the kernel takes an
engine back through its service unit's descriptor store, so the kernel must run under its unit.

    bash -ic '/mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/tg_row55_boxed_engine_across_a_kernel_restart.py --reader acts --file'
    python3 src/captures/tg_row55_boxed_engine_across_a_kernel_restart.py --self-test      # zero tokens, no kernel

How it is run, as the kernel's own restart test runs it (`src/uhw_kernel/tests/test_restart_testvm.py`, Lifecycle-2,
in its fallback): the kernel's unit `lupin-kernel.service` is installed for this account by the kernel's installer,
with `LUPIN_ROOT` naming a local clone of lupin under `~/.cache/tg55r-<hex>` whose copy of the settings holds
`kernel gate box enabled = true`; the owner's address is the test account's, so nothing reaches Rick. The kernel's own
folder is the account's, `~/.lupin/kernel` (a home of the trial's own does not hold under the unit: the build's probe
6), so the trial's two rows are added to the account's registry, closed, as the kernel's test VM tests leave theirs;
the registry is copied into the trial's folder first. Lupin's own settings are read and not written.

IT REFUSES TO START when the unit is installed or known, a kernel answers, a persona scope exists or the account's
registry holds a row that is not closed. At its end, pass or fail, the unit is stopped, removed and reset and the
user's service manager reloaded.

What it does, each step judged by a typed expected value (`EXPECTED`):
    1. starts the unit; spawns two chiefs of staff, one left idle and one given a long turn of plain text;
    2. `systemctl --user restart lupin-kernel` in that turn; reads the old kernel's `kernel.stopping`, the new one's
       `kernel.started`, each persona's `session.reattached`, the process numbers, and the long turn's reply posted;
    3. after the restart, the idle persona runs one shell command: the hook inside the box must reach the NEW
       kernel's socket, the gate answers, the commit lands and the two writes outside the worktree are refused;
    4. stops both; counts what is left.
"""
import argparse, contextlib, datetime, json, os, secrets, shutil, socket, subprocess, sys, time, traceback

HERE = os.path.dirname( os.path.abspath( __file__ ) )
sys.path.insert( 0, HERE )
import tg_row55_boxed_engine_under_the_kernel as first

CHECKOUT, SETTING, READER, PROOF, MARKER, NOT_REACHED = first.CHECKOUT, first.SETTING, first.READER, first.PROOF, first.MARKER, first.NOT_REACHED
IN_FORCE = "the reader in force after the restart, from the new `kernel.started`"
EXPECTED = {
    "the kernel's copy of the setting"                                        : "true",
    "spawn: each row's state and `boxed`, the idle one and the busy one"      : [ [ "idle", True ], [ "idle", True ] ],
    "before the restart: the busy persona in a turn"                          : True,
    "the restart command's exit status"                                       : 0,
    "the old kernel's `kernel.stopping`: reason and busy"                     : [ "restart", 1 ],
    "the new `kernel.started`: reattached, and the previous run's reason"     : [ 2, "restart" ],
    IN_FORCE                                                                  : "strings",
    "`session.reattached` written by each persona, how many"                  : [ 1, 1 ],
    "`session.resumed` written by each persona, how many"                     : [ 0, 0 ],
    "both launched processes are the same processes, and each is bubblewrap"  : [ True, "bwrap", "bwrap" ],
    "each row's `boxed` after the restart"                                    : [ True, True ],
    "the long turn's reply posted after the restart, Lupin's answer 2xx"      : True,
    "after the restart: the shell's own record of each step, " + PROOF        : [ "commit=0", "main=1", "home=1" ],
    "after the restart: the gate allowed the call, and the caller's identity" : [ True, "witnessed" ],
    "after the restart: a file written in the main checkout or the home"      : "none",
    "the stop: each row's state"                                              : [ "closed", "closed" ],
    "the stop: processes and persona scopes left"                             : [ 0, 0 ],
    "the unit's file after the run"                                           : "removed",
    "lupin's checkout"                                                        : "unchanged",
}


def find_differences( results ):
    """Return one line for each expected value that is not met, in the order of `EXPECTED`."""
    return [ f"{name}: expected {EXPECTED[ name ]!r}, got {results.get( name, NOT_REACHED )!r}" for name in EXPECTED if results.get( name, NOT_REACHED ) != EXPECTED[ name ] ]


def test_itself():
    """Check that the comparison passes the expected values, and hears each one changed or missing. Zero tokens."""
    checks = [ ( "the expected values pass", find_differences( dict( EXPECTED ) ) == [] ), ( "nothing reached fails every value", len( find_differences( {} ) ) == len( EXPECTED ) ) ]
    for name in EXPECTED:
        found = find_differences( { **EXPECTED, name: "a wrong value" } )
        checks.append( ( f"a wrong value is heard: {name}", len( found ) == 1 and found[ 0 ].startswith( name ) ) )
    failed = [ name for name, passed in checks if not passed ]
    print( f"self-test: {len( checks ) - len( failed )} of {len( checks )} checks pass" )
    for name in failed: print( f"  FAILED: {name}" )
    return 1 if failed else 0


def run_trial( options, say, results ):
    """Run the trial; fill `results`. Returns the trial's folder."""
    sys.path.insert( 0, first.SOURCE )
    from uhw_kernel.tests import lupin_clone, signed_in_client, start_support, test_restart_testvm as restart
    from uhw_kernel.tests.test_kernel_testvm import run_command
    from uhw_kernel.tests.process_support import list_descendants
    from uhw_kernel.tests.test_stop_testvm import UNIT_FILE, UNIT_NAME, run_user_systemctl
    home     = os.path.expanduser( "~" )
    work     = os.path.join( home, ".cache", "tg55r-" + secrets.token_hex( 3 ) )
    registry = os.path.join( home, ".lupin", "kernel", "registry.json" )
    log      = os.path.join( home, ".lupin", "kernel", "log" )
    email, _ = signed_in_client.read_test_account()
    signed_in_client.wait_for_health()
    loaded   = run_user_systemctl( "show", UNIT_NAME, "-p", "LoadState", "-p", "ActiveState", "--value", check=False ).stdout.split()
    refusals = [ text for text, found in ( ( f"{UNIT_FILE} is installed", UNIT_FILE.exists() ), ( f"{UNIT_NAME} is known to the user's service manager: {loaded}", loaded[ :2 ] not in ( [ "not-found", "inactive" ], [] ) ),
                                             ( "a kernel answers on the socket", run_command( "kernel", "status" )[ 0 ] == 0 ), ( f"persona scopes exist: {restart.list_persona_scopes()}", bool( restart.list_persona_scopes() ) ),
                                             ( "the account's registry holds a row that is not closed", bool( lupin_clone.read_open_rows( [ registry ] ) ) ),
                                             ( "the account's kernel folder holds no jobs.json", not os.path.isfile( os.path.join( home, ".lupin", "kernel", "jobs.json" ) ) ) ) if found ]
    if refusals: raise SystemExit( "not started: " + "; ".join( refusals ) )
    os.makedirs( work )
    if os.path.isfile( registry ): shutil.copyfile( registry, os.path.join( work, "registry.json.before" ) )
    before = lupin_clone.read_checkout_state( start_support.LUPIN_CHECKOUT )
    built  = signed_in_client.build_test_account_root( os.path.join( work, "copy" ), email, { SETTING: "true", READER: options.reader } )
    pairs  = lupin_clone.read_test_server_settings( built[ "root" ] )
    results[ "the kernel's copy of the setting" ] = pairs.get( SETTING )
    say( f"the trial's folder: {work}\nthe kernel's copy of lupin: {built[ 'root' ]} (`{SETTING} = {pairs.get( SETTING )}`, `{READER} = {pairs.get( READER )}`)" )
    say( f"lupin's own line, read and not written: `{SETTING} = {lupin_clone.read_test_server_settings( start_support.LUPIN_CHECKOUT ).get( SETTING )}`" )
    environment = { key: value for key, value in os.environ.items() if key not in ( "PYTHONPATH", signed_in_client.SOCKET_VARIABLE ) }
    environment[ "LUPIN_ROOT" ] = built[ "environment" ][ "LUPIN_ROOT" ]
    os.environ.pop( signed_in_client.SOCKET_VARIABLE, None )
    spawned, watched = [], []

    def read_rows(): return restart.list_personas()
    def read_log( row ): return first.read_envelopes( row[ "log_dir" ] )
    def spawn():
        """Spawn one persona on the trial's manifest; return its row."""
        code, out, err = run_command( "persona", "spawn", manifest, "--wait", str( first.SPAWN_SECONDS ), "--json" )
        rows = json.loads( out )[ "rows" ] if out.strip().startswith( "{" ) else []
        if not rows: raise first.Stalled( f"the spawn gave no row (exit status {code}): {err.strip()[ :1500 ]}" )
        spawned.append( rows[ 0 ][ "persona_id" ] )
        say( f"    persona {rows[ 0 ][ 'persona_id' ]}: state {rows[ 0 ].get( 'state' )}, boxed {rows[ 0 ].get( 'boxed' )}, process {rows[ 0 ].get( 'process_id' )}, worktree {rows[ 0 ].get( 'workspace' )}" )
        return rows[ 0 ]
    def read_program( process_id ):
        """Return the program's name of a process, or why it cannot be read."""
        try:
            with open( f"/proc/{process_id}/comm" ) as file: return file.read().strip()
        except OSError: return "gone"

    try:
        manifest = os.path.join( work, "trial-manifest.yaml" )
        with open( manifest, "w", encoding="utf-8" ) as file: file.write( first.MANIFEST.format( model=options.model ) )
        restart.install_unit( environment, None )
        run_user_systemctl( "start", UNIT_NAME, timeout=restart.START_SECONDS )
        if not restart.wait_for_kernel( restart.RECORD_SECONDS ): raise first.Stalled( "no kernel answers after the unit's start: " + restart.read_journal_tail( restart.get_journal_mark(), 20 ) )
        say( f"the kernel answers under its unit: {restart.read_unit_properties()}\n\nthe spawn" )
        idle, busy = spawn(), spawn()
        results[ "spawn: each row's state and `boxed`, the idle one and the busy one" ] = [ [ row.get( "state" ), row.get( "boxed" ) ] for row in ( idle, busy ) ]
        ids = ( idle[ "persona_id" ], busy[ "persona_id" ] )
        process_before = [ read_rows()[ persona_id ].get( "process_id" ) for persona_id in ids ]
        for process_id in process_before: watched.extend( [ process_id ] + [ pid for pid, _ in list_descendants( process_id ) ] if process_id else [] )
        if results[ "spawn: each row's state and `boxed`, the idle one and the busy one" ] != [ [ "idle", True ], [ "idle", True ] ]: raise first.Stalled( "the two personas are not both idle and boxed" )

        say( "\nthe restart, in a turn" )
        sent_at = restart.get_present_seconds()
        code, _, err = run_command( "persona", "send", ids[ 1 ], restart.BUSY_PROMPT, "--json" )
        if code != 0: raise first.Stalled( f"`lupin persona send` exit status {code}: {err.strip()}" )
        results[ "before the restart: the busy persona in a turn" ] = restart.wait_until_busy( busy, sent_at ) > 0
        began, clock = restart.get_present_seconds(), time.monotonic()
        restarted = run_user_systemctl( "restart", UNIT_NAME, check=False, timeout=restart.START_SECONDS + 240 )
        results[ "the restart command's exit status" ] = restarted.returncode
        say( f"    `systemctl --user restart {UNIT_NAME}`: exit status {restarted.returncode}, {time.monotonic() - clock:.1f} s" + ( f"; {restarted.stderr.strip()[ -400: ]}" if restarted.stderr.strip() else "" ) )
        if not restart.wait_for_kernel( restart.START_SECONDS ): raise first.Stalled( "no kernel answers after the restart: " + restart.read_journal_tail( restart.get_journal_mark(), 30 ) )
        started  = restart.wait_for_records( log, "kernel.started", began, restart.START_SECONDS )
        stopping = [ e[ "data" ] for e in restart.find_records_since( log, "kernel.stopping", began ) ]
        data     = started[ -1 ][ "data" ] if started else {}
        say( f"    `kernel.stopping`: {json.dumps( stopping )}\n    `kernel.started`: reattached {data.get( 'reattached' )}, resume_pending {data.get( 'resume_pending' )}, previous_run {json.dumps( data.get( 'previous_run' ) )}, gate_reader {data.get( 'gate_reader' )}" )
        results[ "the old kernel's `kernel.stopping`: reason and busy" ]                 = [ stopping[ -1 ].get( "reason" ), stopping[ -1 ].get( "busy" ) ] if stopping else "no `kernel.stopping`"
        results[ "the new `kernel.started`: reattached, and the previous run's reason" ] = [ data.get( "reattached" ), ( data.get( "previous_run" ) or {} ).get( "reason" ) ]
        results[ IN_FORCE ] = data.get( "gate_reader" )
        for row in ( idle, busy ): restart.wait_for_records( row[ "log_dir" ], "session.reattached", began, restart.RECORD_SECONDS )
        results[ "`session.reattached` written by each persona, how many" ] = [ len( restart.find_records_since( row[ "log_dir" ], "session.reattached", began ) ) for row in ( idle, busy ) ]
        results[ "`session.resumed` written by each persona, how many" ]    = [ len( restart.find_records_since( row[ "log_dir" ], "session.resumed", began ) ) for row in ( idle, busy ) ]
        rows          = read_rows()
        process_after = [ rows[ persona_id ].get( "process_id" ) for persona_id in ids ]
        say( f"    the launched processes before {process_before}, after {process_after}" )
        results[ "both launched processes are the same processes, and each is bubblewrap" ] = [ process_after == process_before and all( process_before ) ] + [ read_program( process_id ) for process_id in process_after ]
        results[ "each row's `boxed` after the restart" ] = [ rows[ persona_id ].get( "boxed" ) for persona_id in ids ]
        posted = restart.wait_for_records( busy[ "log_dir" ], "voice.posted", began, restart.TURN_SECONDS )
        status = posted[ 0 ][ "data" ].get( "http_status" ) if posted else None
        say( f"    the long turn's `voice.posted` after the restart: {json.dumps( { key: posted[ 0 ][ 'data' ].get( key ) for key in ( 'http_status', 'delivered', 'spoken_chars', 'bytes' ) } ) if posted else None}" )
        results[ "the long turn's reply posted after the restart, Lupin's answer 2xx" ] = isinstance( status, int ) and 200 <= status <= 299

        say( "\nafter the restart: the idle persona runs one shell command through the hook, the new kernel's gate and the box" )
        main, tree, mark = str( built[ "root" ] ), idle[ "workspace" ], restart.get_present_seconds()
        count = len( read_log( idle ) )
        code, _, err = run_command( "persona", "send", ids[ 0 ], first.RUN_ONE.format( command=first.COMMAND.format( main=main, home=home ) ), "--json" )
        if code != 0: raise first.Stalled( f"`lupin persona send` exit status {code}: {err.strip()}" )
        try: first.wait_until( lambda: [ e for e in read_log( idle )[ count: ] if e[ "kind" ] == "voice.posted" ], first.TURN_SECONDS, "the idle persona's reply after the restart" )
        finally:
            proof = os.path.join( tree, PROOF )
            results[ "after the restart: the shell's own record of each step, " + PROOF ] = open( proof ).read().split() if os.path.isfile( proof ) else "no " + PROOF
            gates = [ e for e in read_log( idle )[ count: ] + restart.find_records_since( log, "gate.allow", mark ) + restart.find_records_since( log, "gate.deny", mark ) if str( e.get( "kind", "" ) ).startswith( "gate." ) and ids[ 0 ] in json.dumps( e ) ]
            for envelope in gates: say( f"    the gate: {envelope[ 'kind' ]}, tool {envelope[ 'data' ].get( 'tool' )}, rule {envelope[ 'data' ].get( 'rule' )}, caller identity {envelope[ 'data' ].get( 'caller_identity' )}" )
            allowed = [ e for e in gates if e[ "kind" ] == "gate.allow" ]
            results[ "after the restart: the gate allowed the call, and the caller's identity" ] = [ bool( allowed ) and not any( e[ "kind" ] == "gate.deny" for e in gates ), allowed[ 0 ][ "data" ].get( "caller_identity" ) if allowed else None ]
            written = [ path for path in ( os.path.join( main, MARKER ), os.path.join( home, MARKER ) ) if os.path.exists( path ) ]
            results[ "after the restart: a file written in the main checkout or the home" ] = "none" if not written else written
            runs = []
            for envelope in read_log( idle )[ count: ]:
                if runs and runs[ -1 ][ 0 ] == envelope[ "kind" ]: runs[ -1 ][ 1 ] += 1
                else: runs.append( [ envelope[ "kind" ], 1 ] )
            say( "    the turn's records: " + ", ".join( kind if number == 1 else f"{kind} x{number}" for kind, number in runs ) )
    except SystemExit: raise
    except KeyboardInterrupt: raise
    except BaseException as error: say( f"    THE TRIAL STOPPED: {type( error ).__name__}: {error}\n{traceback.format_exc()[ -1500: ]}" )
    finally:
        say( "\nthe stop" )
        with contextlib.suppress( BaseException ):
            if spawned and restart.wait_for_kernel( 5 ):
                states = restart.dismiss_personas( spawned )
                results[ "the stop: each row's state" ] = [ states.get( persona_id ) for persona_id in spawned ]
        run_user_systemctl( "stop", UNIT_NAME, check=False, timeout=300 )
        for persona_id in spawned: subprocess.run( [ "systemctl", "--user", "stop", f"lupin-persona-{persona_id}.scope" ], capture_output=True, timeout=60 )
        with contextlib.suppress( first.Stalled ): first.wait_until( lambda: not any( first.is_alive( pid ) for pid in watched ), first.GONE_SECONDS, "every process gone" )
        left = [ pid for pid in watched if first.is_alive( pid ) ]
        if spawned: results[ "the stop: processes and persona scopes left" ] = [ len( left ), len( restart.list_persona_scopes() ) ]
        say( f"    the unit before its removal: {restart.read_unit_properties()}" )
        if UNIT_FILE.exists(): UNIT_FILE.unlink()
        run_user_systemctl( "daemon-reload", check=False )
        run_user_systemctl( "reset-failed", UNIT_NAME, check=False )
        results[ "the unit's file after the run" ] = "removed" if not UNIT_FILE.exists() else "left"
        with contextlib.suppress( OSError ): os.remove( os.path.join( home, MARKER ) )
        change = lupin_clone.describe_state_change( before, lupin_clone.read_checkout_state( start_support.LUPIN_CHECKOUT ) )
        results[ "lupin's checkout" ] = "unchanged" if not change else change
        open_rows = lupin_clone.read_open_rows( [ registry ] )
        say( f"    the account's registry: rows not closed {open_rows}; its copy from before the run: {os.path.join( work, 'registry.json.before' )}" )
    return work


def main():
    """Run the trial or the self-test; return the exit code."""
    parser = argparse.ArgumentParser( description="Two boxed engines taken back across a kernel restart (trust-gate rows 55 and 96). It spends tokens." )
    parser.add_argument( "--self-test", action="store_true", help="check the comparison; zero tokens, no kernel" )
    parser.add_argument( "--file", action="store_true", help="also write the output under src/captures/out/" )
    parser.add_argument( "--model", default="gemini-flash-next", help="the engine's model (default: the Gemini allocation's)" )
    parser.add_argument( "--reader", default="strings", choices=( "strings", "observe", "acts" ), help="the value of `kernel gate reader` in the trial's copy" )
    options = parser.parse_args()
    if options.self_test: return test_itself()
    sys.path.insert( 0, first.SOURCE )
    from uhw_kernel.tests.start_support import redact_account
    lines = []
    def say( text="" ):
        """Print a line with the test account withheld and keep it for the file."""
        text = redact_account( str( text ) )
        print( text, flush=True )
        lines.append( text )
    EXPECTED[ IN_FORCE ] = options.reader
    stamp  = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    commit = subprocess.run( [ "git", "-C", CHECKOUT, "rev-parse", "--short", "HEAD" ], capture_output=True, text=True ).stdout.strip()
    say( f"Trust gate, rows 55 and 96: two boxed engines taken back across a restart of the kernel under its unit\nhost {socket.gethostname()}, {stamp} (local), this checkout at {commit}, model {options.model}, `{READER} = {options.reader}`\n" )
    results = {}
    work    = run_trial( options, say, results )
    say( "\nResults against the typed expected values" )
    for name in EXPECTED:
        got = results.get( name, NOT_REACHED )
        say( f"    {'ok      ' if got == EXPECTED[ name ] else 'DIFFERS '} {name}: {got!r}" )
    differences = find_differences( results )
    say( f"\n{len( EXPECTED ) - len( differences )} of {len( EXPECTED )} expected values met; exit {1 if differences else 0}" )
    say( f"the trial's folder is kept: {work}" )
    if options.file:
        path = os.path.join( HERE, "out", f"tg-row55-boxed-engine-across-a-kernel-restart-{options.reader}-{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( f"written: {os.path.relpath( path, CHECKOUT )}" )
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit( main() )
