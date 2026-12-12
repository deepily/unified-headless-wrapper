"""
Acceptance tests for Kernel-6: the stopping kernel's gate, live, and a kept line.

Written from the plan's acceptance cells alone, apart from the code they test. A kernel runs as a plain process on a temporary home, as `test_kernel_states_live.py` runs it. It has one planted busy row, and a file holds its drain. The kernel cannot make scopes here, so the shim's header names an asserted caller. After the termination signal the test runs the hook command that `build_hooks_document` renders. Nothing here touches port 7999 or 8000.
"""
import inspect
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path


from uhw_kernel import control_api, launch
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_documents_start import read_log
from uhw_kernel.tests.test_hook_fakes_acceptance import build_payload
from uhw_kernel.tests.test_kernel_states_live import PERSONA, SOURCE_ROOT, STOP_SECONDS, ask, code_of, wait_for_state

KERNEL_SCRIPT = """
import asyncio, os, sys, types
from uhw_kernel import __main__ as start, kernel_service, lifecycle, persona_host
import shutil
real_which = shutil.which
shutil.which = lambda name, *rest, **keywords: None if name == "systemd-run" else real_which( name, *rest, **keywords )
home, persona_id, released_drain = sys.argv[ 1: 4 ]
pipes = [ end for _ in range( 3 ) for end in os.pipe() ][ ::2 ]
lifecycle.DescriptorStore.read_inherited = lambda self: dict( zip( lifecycle.build_descriptor_names( persona_id ), pipes ) )

async def wait_for_file( path ):
    while not os.path.exists( path ): await asyncio.sleep( 0.05 )

async def interrupt( trigger, **details ):
    open( released_drain + ".interrupted", "w" ).close()

async def report_model( name, source ):
    return None

async def adopt( self, row, descriptors ):
    identity = types.SimpleNamespace( engine_version="1.5.22", engine="agy" )
    self.sessions[ row.persona_id ] = types.SimpleNamespace( describe_open_call=lambda: None, interrupt=interrupt, process=None,
                                                              report_model=report_model, identity=identity )
    return True

async def stop_for_kernel( self, row, drain_seconds, grace_seconds ):
    await wait_for_file( released_drain )
    self.sessions.pop( row.persona_id, None )
    self.registry.update_row( row.persona_id, { "state": "idle", "process_id": None } )
    return "drained"

persona_host.PersonaHost.adopt           = adopt
persona_host.PersonaHost.stop_for_kernel = stop_for_kernel
prepare, serve = kernel_service.build_entry_points( home )
sys.exit( start.main( home=home, prepare=prepare, serve=serve, bind=lambda budget: False,
                      account_run=lambda command, seconds, environment=None: ( None, "" ) ) )
"""


def render_command( python ):
    """
    Render the hook command with `build_hooks_document`.

    Requires:
        - python is the interpreter's path

    Ensures:
        - returns ( the command string, the whole document ) of the PreToolUse hook of the `uhw-kernel` set
        - any other parameter of the function is given 0, the retry seconds the test sets
    """
    names    = list( inspect.signature( launch.build_hooks_document ).parameters )
    document = json.loads( launch.build_hooks_document( *[ python if name == "python" else 0 for name in names ] ) )
    return document[ "uhw-kernel" ][ "PreToolUse" ][ 0 ][ "hooks" ][ 0 ][ "command" ], document


def run_hook( command, home, socket_path, payload ):
    """
    Run the hook command under `sh -c` with the shim's variables set.

    Requires:
        - home is the kernel's home folder, where the shim keeps its lines

    Ensures:
        - returns the finished process, text output
    """
    environment = { "PATH": os.environ[ "PATH" ], "HOME": home, "LUPIN_PERSONA_ID": PERSONA, "LUPIN_ENGINE": "agy", "LUPIN_KERNEL_SOCKET": socket_path,
                    "LUPIN_GATE_RETRY_SECONDS": "0", "LUPIN_GATE_UNREACHABLE": "deny", "LUPIN_CLIENT_BUILD": "0.0.1",
                    "LUPIN_CLIENT_API": str( control_api.API_VERSION ), "LUPIN_APP_TIMEZONE": "America/New_York" }
    return subprocess.run( command, shell=True, input=json.dumps( payload ), capture_output=True, text=True, env=environment, timeout=60 )


def run_kernel_window( body ):
    """
    Run a kernel with one busy row, stop it, call `body` during the drain, then release it.

    Requires:
        - body( socket_path, home, payload ) is called once the kernel reads `stopping`; its return value is returned

    Ensures:
        - returns ( body's result, the kernel's exit code, the kernel's log records, the kernel's output text )
        - the planted row carries `client_api` equal to `API_VERSION`, so the gate does not refuse it as too old
    """
    work = Path( tempfile.mkdtemp( prefix="o3-", dir="/tmp" ) )
    try:
        with FakeLupin() as fake:
            built  = build_start_root( work, fake.url )
            kernel = Path( built[ "home" ] ) / ".lupin" / "kernel"
            kernel.mkdir( mode=0o700 )
            registry = Registry( str( kernel / "registry.json" ) )
            registry.rows[ PERSONA ] = PersonaRow( PERSONA, "worker", "agy", "fable-5.1-high", "uhw", f"agy.cli@uhw.deepily.ai#{PERSONA}", "/w",
                                                   state="busy", process_id=os.getpid(), client_api=control_api.API_VERSION )
            registry.flush()
            socket_path, released = str( kernel / "kernel.sock" ), str( work / "drain" )
            environment = { key: value for key, value in os.environ.items() if not key.startswith( "LUPIN_" ) and key != "PYTHONPATH" }
            environment.update( built[ "environment" ], HOME=built[ "home" ], PYTHONPATH=SOURCE_ROOT )
            output  = work / "kernel-output.txt"
            sink    = output.open( "w" )
            process = subprocess.Popen( [ sys.executable, "-c", KERNEL_SCRIPT, built[ "home" ], PERSONA, released ], env=environment, stdout=sink, stderr=subprocess.STDOUT )
            try:
                wait_for_state( socket_path, "ready", process, output )
                process.send_signal( signal.SIGTERM )
                wait_for_state( socket_path, "stopping", process, output )
                payload = build_payload( "view_file", { "AbsolutePath": "/w/a.txt" }, "conv-1", "conv-1", "fable-5.1-high" )
                result  = body( socket_path, built[ "home" ], payload )
                Path( released ).touch()
                code = process.wait( timeout=STOP_SECONDS )
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait( timeout=STOP_SECONDS )
                sink.close()
            return result, code, read_log( built[ "home" ] ), output.read_text()
    finally:
        shutil.rmtree( work, ignore_errors=True )


def test_contract_2_a_gate_call_is_answered_during_the_drain_and_a_spawn_is_refused():
    """
    Verify a stopping kernel answers `POST /gate` with a real hook, and still refuses a spawn.

    Ensures:
        - the hook command the test ran is the one `build_hooks_document` renders, and it exits 0 printing an allow
        - the kernel's log holds one `gate.allow` for the persona with `caller_identity: asserted`
        - a spawn during the drain is 503 `kernel_stopping`; the kernel then ends with 0

    Raises:
        - AssertionError when the call is refused, unrecorded, or the spawn is let in
    """
    def body( socket_path, home, payload ):
        """Run the hook, then try a spawn."""
        command, _ = render_command( sys.executable )
        ran        = run_hook( command, home, socket_path, payload )
        return ran, code_of( ask( socket_path, "POST", "/personas", { "role": "implementer" } ) )
    ( ran, spawn ), code, records, output = run_kernel_window( body )
    assert ran.returncode == 0, ran.stderr
    assert json.loads( ran.stdout )[ "decision" ] == "allow", ran.stdout
    assert spawn == ( 503, "kernel_stopping" )
    allows = [ record for record in records if record[ "kind" ] == "gate.allow" ]
    assert len( allows ) == 1, [ record[ "kind" ] for record in records ]
    assert allows[ 0 ][ "data" ][ "caller_identity" ] == "asserted" and PERSONA in json.dumps( allows[ 0 ] )
    assert code == 0, output[ -2000: ]


def test_a_line_kept_by_the_real_shim_reaches_the_real_route_once_and_the_shims_file_is_gone():
    """
    Verify one kept line goes from the shim to the route.

    Requires:
        - the retry seconds at 0; the first run points the shim at a socket path that does not exist, the second at the kernel's socket

    Ensures:
        - the first run prints the policy's refusal and keeps one line in the persona's state folder
        - the second run is answered, and the kernel's log holds exactly one `gate.unreachable { decision, waited_ms }` with the persona
        - the shim's file of lines is gone after the second run

    Raises:
        - AssertionError when the line is lost, doubled or left behind
    """
    def body( socket_path, home, payload ):
        """Run the hook twice and report what the folder held between."""
        folder = Path( home ) / ".lupin" / "kernel" / "personas" / PERSONA
        folder.mkdir( parents=True, exist_ok=True )
        command, _ = render_command( sys.executable )
        first      = run_hook( command, home, str( Path( home ) / "no-such.sock" ), payload )
        kept       = ( folder / "gate-unreachable.jsonl" ).exists()
        second     = run_hook( command, home, socket_path, payload )
        return first, kept, second, ( folder / "gate-unreachable.jsonl" ).exists()
    ( first, kept, second, left ), code, records, output = run_kernel_window( body )
    assert first.returncode == 0 and json.loads( first.stdout )[ "decision" ] == "deny" and kept
    assert second.returncode == 0 and json.loads( second.stdout )[ "decision" ] == "allow", second.stderr
    found = [ record for record in records if record[ "kind" ] == "gate.unreachable" ]
    assert len( found ) == 1 and found[ 0 ][ "data" ][ "decision" ] == "deny" and "waited_ms" in found[ 0 ][ "data" ] and PERSONA in json.dumps( found[ 0 ] ), records
    assert not left
    assert code == 0, output[ -2000: ]
