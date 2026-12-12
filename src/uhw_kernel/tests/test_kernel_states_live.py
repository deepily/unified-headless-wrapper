"""
Contract-2's second half: a live kernel held in `starting`, then stopping.

It stops with one busy engine.

The kernel runs as a plain process on a temporary home, with a fake Lupin and a copy of Lupin's settings, as Log-3's does.
It never runs under the unit and never in the account's home, and nothing here talks to port 8000 or 7999.
The registry holds one planted `busy` row naming a scripted engine held in a tool step, and the launch hands back its three descriptors.
So the start's own plan marks the row `reattach`, with no hook in the kernel's code.
The launch script stands in for the take-over and for the busy engine's drain, each waiting on a file the test writes.
Each state is read from `/health`'s own field.
"""
import json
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
from uhw_kernel.control_api import API_VERSION
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.project_paths import get_source_root, get_tests_root

SOURCE_ROOT    = str( get_source_root() )
PERSONA        = "0b0b0b0b"
STATE_SECONDS  = 60
ENGINE_SCRIPT  = get_tests_root() / "fakes" / "scripted_engine.py"
STOP_SECONDS   = 30
KERNEL_LAUNCH  = """
import asyncio, os, shutil, sys, types
from uhw_kernel import __main__ as start, kernel_service, lifecycle, persona_host
real_which = shutil.which
shutil.which = lambda name, *rest, **keywords: None if name == "systemd-run" else real_which( name, *rest, **keywords )     # no scopes: the gate takes a persona's word
home, persona_id, released_start, released_drain = sys.argv[ 1: 5 ]
pipes = [ end for _ in range( 3 ) for end in os.pipe() ][ ::2 ]
lifecycle.DescriptorStore.read_inherited = lambda self: dict( zip( lifecycle.build_descriptor_names( persona_id ), pipes ) )

async def wait_for_file( path ):
    while not os.path.exists( path ): await asyncio.sleep( 0.05 )

async def interrupt( trigger, **details ):
    open( released_drain + ".interrupted", "w" ).close()

async def report_model( name, source ):
    return None

async def adopt( self, row, descriptors ):
    await wait_for_file( released_start )
    self.sessions[ row.persona_id ] = types.SimpleNamespace( describe_open_call=lambda: None, interrupt=interrupt, process=None, report_model=report_model,
                                                              identity=types.SimpleNamespace( engine="agy", engine_version="1.5.22" ) )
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


def launch_busy_engine():
    """
    Start a scripted engine and hold it in a tool step, as the row's planted engine.

    Ensures:
        - returns the running process, which has been told `hold-tool` and so sits in an open tool step until it is killed
        - the caller owns the process and kills it
    """
    process = subprocess.Popen( [ sys.executable, str( ENGINE_SCRIPT ) ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True )
    process.stdin.write( json.dumps( { "message": { "content": "hold-tool" } } ) + "\n" )
    process.stdin.flush()
    return process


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
            engine   = launch_busy_engine()
            registry.rows[ PERSONA ] = PersonaRow( PERSONA, "worker", "agy", "fable-5.1-high", "uhw", f"agy.cli@uhw.deepily.ai#{PERSONA}", "/w",
                                                   state="busy", process_id=engine.pid, client_api=API_VERSION )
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
                engine.kill()
                engine.wait( timeout=STOP_SECONDS )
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
