"""
Contract-2's second half: a live kernel held in `starting`, then stopping.

It stops with one busy engine.

The kernel runs as a plain process on a temporary home, with a fake Lupin and a copy of Lupin's settings, as Log-3's does.
It never runs under the unit and never in the account's home, and nothing here talks to port 8000 or 7999.
The registry holds one planted `busy` row naming a live process, and the launch hands back its three descriptors.
So the start's own plan marks the row `reattach`, with no hook in the kernel's code.
The launch script stands in for the take-over and for the busy engine's drain, each waiting on a file the test writes.
Each state is read from `/health`'s own field.
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import pytest

from uhw_kernel import cli
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root

pytestmark = pytest.mark.testvm                  # the manager's word: held off the unit tier until she says otherwise

SOURCE_ROOT    = str( Path( cli.__file__ ).resolve().parents[ 1 ] )
PERSONA        = "0b0b0b0b"
STATE_SECONDS  = 60
STOP_SECONDS   = 30
KERNEL_LAUNCH  = """
import asyncio, os, sys, types
from uhw_kernel import __main__ as start, kernel_service, lifecycle, persona_host
home, persona_id, released_start, released_drain = sys.argv[ 1: 5 ]
pipes = [ end for _ in range( 3 ) for end in os.pipe() ][ ::2 ]
lifecycle.DescriptorStore.read_inherited = lambda self: dict( zip( lifecycle.build_descriptor_names( persona_id ), pipes ) )

async def wait_for_file( path ):
    while not os.path.exists( path ): await asyncio.sleep( 0.05 )

async def interrupt( trigger, **details ):
    open( released_drain + ".interrupted", "w" ).close()

async def adopt( self, row, descriptors ):
    await wait_for_file( released_start )
    self.sessions[ row.persona_id ] = types.SimpleNamespace( describe_open_call=lambda: None, interrupt=interrupt, process=None )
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


def ask( socket_path, method, path, body=None ):
    """
    Send one request to the kernel's socket.

    Ensures:
        - returns the response, or None when nothing answers on the socket
    """
    try:
        with httpx.Client( transport=httpx.HTTPTransport( uds=socket_path ), base_url="http://kernel", timeout=10 ) as client:
            return client.request( method, path, json=body )
    except ( httpx.TransportError, OSError ):
        return None


def wait_for_state( socket_path, state, process, output ):
    """
    Poll `/health` until it reads `state`.

    Ensures:
        - returns once `/health`'s `state` field is `state`

    Raises:
        - pytest's failure when the kernel ends or the time runs out
    """
    deadline = time.monotonic() + STATE_SECONDS
    while True:
        answer = ask( socket_path, "GET", "/health" )
        if answer is not None and answer.status_code == 200 and answer.json()[ "state" ] == state: return
        if process.poll() is not None: pytest.fail( f"the kernel ended with {process.returncode}: {output.read_text()[ -2000: ]}" )
        if time.monotonic() > deadline: pytest.fail( f"/health never read {state} within {STATE_SECONDS} s: {output.read_text()[ -2000: ]}" )
        time.sleep( 0.1 )


def code_of( answer ):
    """Ensures: ( status, error code or None ) of a response."""
    error = answer.json().get( "error" ) if answer.headers.get( "content-type", "" ).startswith( "application/json" ) else None
    return answer.status_code, ( error or {} ).get( "code" )


def test_contract_2_second_half_a_live_kernel_held_in_starting_then_stopping_with_one_busy_engine():
    """
    Contract-2, its second half (Section 5 of the control API spec), on a live kernel.

    Ensures:
        - held in `starting`: `/health` reads `starting`, and a fleet read and a message are 503 `kernel_starting`
        - released: `/health` reads `ready` and the fleet read answers 200
        - SIGTERM with the busy engine held in its drain: `/health` reads `stopping`, a read answers, the interrupt is served and reaches
          the session, and a spawn and a message are 503 `kernel_stopping`
        - the drain released: the kernel ends with 0, its socket file removed only then
    """
    work = Path( tempfile.mkdtemp( prefix="c2-", dir="/tmp" ) )
    try:
        with FakeLupin() as fake:
            built  = build_start_root( work, fake.url )
            kernel = Path( built[ "home" ] ) / ".lupin" / "kernel"
            kernel.mkdir( mode=0o700 )
            registry = Registry( str( kernel / "registry.json" ) )
            registry.rows[ PERSONA ] = PersonaRow( PERSONA, "worker", "agy", "fable-5.1-high", "uhw", f"agy.cli@uhw.deepily.ai#{PERSONA}", "/w",
                                                   state="busy", process_id=os.getpid() )
            registry.flush()
            socket_path, released_start, released_drain = str( kernel / "kernel.sock" ), str( work / "start" ), str( work / "drain" )
            environment = { key: value for key, value in os.environ.items() if not key.startswith( "LUPIN_" ) and key != "PYTHONPATH" }
            environment.update( built[ "environment" ], HOME=built[ "home" ], PYTHONPATH=SOURCE_ROOT )
            output  = work / "kernel-output.txt"
            sink    = output.open( "w" )
            process = subprocess.Popen( [ sys.executable, "-c", KERNEL_LAUNCH, built[ "home" ], PERSONA, released_start, released_drain ],
                                        env=environment, stdout=sink, stderr=subprocess.STDOUT )
            try:
                wait_for_state( socket_path, "starting", process, output )
                starting = { "list": code_of( ask( socket_path, "GET", "/personas" ) ),
                             "message": code_of( ask( socket_path, "POST", f"/personas/{PERSONA}/messages", { "text": "hi" } ) ) }
                Path( released_start ).touch()
                wait_for_state( socket_path, "ready", process, output )
                ready_list = code_of( ask( socket_path, "GET", "/personas" ) )
                process.send_signal( signal.SIGTERM )
                wait_for_state( socket_path, "stopping", process, output )
                stopping = { "list": code_of( ask( socket_path, "GET", "/personas" ) ),
                             "interrupt": code_of( ask( socket_path, "POST", f"/personas/{PERSONA}/interrupt", {} ) ),
                             "spawn": code_of( ask( socket_path, "POST", "/personas", { "role": "implementer" } ) ),
                             "message": code_of( ask( socket_path, "POST", f"/personas/{PERSONA}/messages", { "text": "hi" } ) ),
                             "socket": os.path.exists( socket_path ) }
                Path( released_drain ).touch()
                code = process.wait( timeout=STOP_SECONDS )
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait( timeout=STOP_SECONDS )
                sink.close()
            assert starting == { "list": ( 503, "kernel_starting" ), "message": ( 503, "kernel_starting" ) }, output.read_text()[ -2000: ]
            assert ready_list == ( 200, None )
            assert stopping == { "list": ( 200, None ), "interrupt": ( 200, None ), "spawn": ( 503, "kernel_stopping" ),
                                 "message": ( 503, "kernel_stopping" ), "socket": True }, output.read_text()[ -2000: ]
            assert os.path.exists( released_drain + ".interrupted" )
            assert code == 0 and not os.path.exists( socket_path ), output.read_text()[ -2000: ]
    finally:
        shutil.rmtree( work, ignore_errors=True )
