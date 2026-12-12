"""
Acceptance tests for Kernel-6: the shim file the hook names and the launch variables.

Written from the plan's acceptance cells alone, apart from the code they test. The rendered command names a file that exists and runs, even from a path with a space. A payload of each engine's keys is read. Each of the five launch variables is rendered with its value. The tests that need the persona host are in `test_persona_host_shim_launch.py`.

`LaunchContext` gains fields for the retry seconds, the decision, the version word, the contract number and the zone. The plan fixes their meaning and not their names. `LOGICAL_FIELDS` is the one place these tests name them. A field that does not exist is skipped, so one builder serves the tree before and after the build.
"""
import dataclasses
import json
import os
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

from uhw_kernel import control_api
from uhw_kernel.config.configuration_tables import EngineMemory
from uhw_kernel.launch import HOOKS_FILE, LaunchContext, build_launch, build_spawn_environment
from uhw_kernel.tests.test_launch import make_manifest, make_row
from uhw_kernel.tests.project_paths import get_package_root

PACKAGE        = get_package_root()
LOGICAL_FIELDS = { "retry"    : "gate_retry_seconds",
                   "decision" : "gate_unreachable_decision",
                   "version"  : "client_build",
                   "contract" : "client_api",
                   "zone"     : "application_timezone" }
VARIABLES      = { "retry"    : "LUPIN_GATE_RETRY_SECONDS",
                   "decision" : "LUPIN_GATE_UNREACHABLE",
                   "version"  : "LUPIN_CLIENT_BUILD",
                   "contract" : "LUPIN_CLIENT_API",
                   "zone"     : "LUPIN_APP_TIMEZONE" }
ENGINE_PAYLOADS = {
    "agy"    : { "artifactDirectoryPath": "/tmp/artifacts", "conversationId": "c-1", "cwd": "/work/ab12cd34", "hookEventName": "PreToolUse",
                 "lastUserInput": "list the files", "modelName": "fable-5.2-high", "rootConversationId": "c-1", "stepIdx": 4,
                 "toolCall": { "args": { "CommandLine": "ls" }, "id": "toolu_01", "name": "run_command" }, "transcriptPath": "/tmp/t.jsonl",
                 "workspacePaths": [ "/work/ab12cd34" ] },
    "jetski" : { "artifactDirectoryPath": "/tmp/artifacts", "conversationId": "c-2", "cwd": "/work/ab12cd34", "hookEventName": "PreToolUse",
                 "lastUserInput": "read it", "modelName": "gemini-3", "rootConversationId": "c-2", "stepIdx": 1,
                 "toolCall": { "args": { "AbsolutePath": "/work/ab12cd34/a.txt" }, "id": "toolu_02", "name": "view_file" }, "transcriptPath": "/tmp/t2.jsonl",
                 "workspacePaths": [ "/work/ab12cd34" ] },
    "claude" : { "session_id": "s-3", "transcript_path": "/tmp/t3.jsonl", "cwd": "/work/ab12cd34", "hook_event_name": "PreToolUse",
                 "tool_name": "Bash", "tool_input": { "command": "ls" } },
}


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """
    No engine binary resolves to a snap install.

    Ensures:
        - no engine binary resolves to a snap install for the test

    Raises:
        - nothing
    """
    monkeypatch.setattr( shutil, "which", lambda name: f"/usr/local/bin/{name}" )


def make_context( tmp_path, retry=30, decision="deny", version="0.0.1", contract=None, zone="America/New_York", python="/venv/bin/python" ):
    """
    Build a LaunchContext for whichever fields it has.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - fills the six fields that exist today, and each of the five new fields named in LOGICAL_FIELDS that the class has
        - `contract` defaults to the kernel's `API_VERSION`

    Raises:
        - AssertionError when the class has a required field that neither list names (rename it in LOGICAL_FIELDS)
    """
    values = { "persona_directory": str( tmp_path / "personas" / "ab12cd34" ), "kernel_socket": "/run/kernel.sock", "api_url": "http://localhost:8000",
               "python": python, "memory": EngineMemory( 2 * 1024 ** 3, 8 * 1024 ** 3 ), "use_scope": False }
    given  = { "retry": retry, "decision": decision, "version": version, "contract": control_api.API_VERSION if contract is None else contract, "zone": zone }
    names  = { field.name for field in dataclasses.fields( LaunchContext ) }
    for logical, value in given.items():
        if LOGICAL_FIELDS[ logical ] in names: values[ LOGICAL_FIELDS[ logical ] ] = value
    missing = [ field.name for field in dataclasses.fields( LaunchContext ) if field.name not in values and field.default is dataclasses.MISSING
                and field.default_factory is dataclasses.MISSING ]
    assert not missing, f"LaunchContext has fields these tests do not name: {missing}; add them to LOGICAL_FIELDS"
    return LaunchContext( **values )


def read_hook_command( launched, row ):
    """
    Return the one command `hooks.json` registers.

    Requires:
        - launched is the Launch from `build_launch`; row is the row it was built for

    Ensures:
        - returns the command string of the PreToolUse hook of the `uhw-kernel` set

    Raises:
        - KeyError when the file is not among the launch's files
    """
    document = json.loads( launched.files[ str( Path( row.workspace ) / HOOKS_FILE ) ] )
    return document[ "uhw-kernel" ][ "PreToolUse" ][ 0 ][ "hooks" ][ 0 ][ "command" ]


def render_command( tmp_path, **context_changes ):
    """
    Render the hook command through a whole launch.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - returns the command `build_launch` writes into `hooks.json` for the test manifest, with the context changes applied

    Raises:
        - nothing
    """
    row = make_row( tmp_path )
    return read_hook_command( build_launch( make_manifest(), row, make_context( tmp_path, **context_changes ) ), row )


class StandInGate:
    """
    A stand-in kernel that answers `POST /gate` on a Unix socket and keeps what it was sent.

    Ensures:
        - answers `POST /gate` on a Unix socket and keeps each request it is sent

    Raises:
        - nothing
    """

    def __init__( self, answer ):
        """
        Bind the socket and start answering.

        Requires:
            - answer is the JSON-able object every request is answered with, status 200

        Ensures:
            - `self.delay` seconds pass between a request's arrival and its answer (default 0)
            - `self.path` is the socket's path; `self.requests` fills with ( request line, headers, body ) for each request

        Raises:
            - nothing
        """
        self.directory = tempfile.mkdtemp( prefix="uhw-gate-" )
        self.path      = os.path.join( self.directory, "k.sock" )
        self.answer    = answer
        self.requests  = []
        self.delay     = 0.0
        self.server    = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
        self.server.bind( self.path )
        self.server.listen( 8 )
        self.thread    = threading.Thread( target=self.serve, daemon=True )
        self.thread.start()

    def serve( self ):
        """
        Answer connections until the socket is closed.

        Ensures:
            - each request is read to the end of its body, recorded, and answered with `self.answer`

        Raises:
            - nothing
        """
        while True:
            try: connection, _ = self.server.accept()
            except OSError: return
            with connection:
                data = b""
                while b"\r\n\r\n" not in data:
                    chunk = connection.recv( 65536 )
                    if not chunk: break
                    data += chunk
                head, _, body = data.partition( b"\r\n\r\n" )
                lines   = head.decode( "latin-1" ).split( "\r\n" )
                headers = { line.split( ":", 1 )[ 0 ].strip().lower(): line.split( ":", 1 )[ 1 ].strip() for line in lines[ 1: ] if ":" in line }
                while len( body ) < int( headers.get( "content-length", "0" ) ):
                    body += connection.recv( 65536 )
                self.requests.append( ( lines[ 0 ], headers, json.loads( body ) if body else None ) )
                time.sleep( self.delay )
                text = json.dumps( self.answer ).encode()
                connection.sendall( b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: " + str( len( text ) ).encode() + b"\r\nConnection: close\r\n\r\n" + text )

    def close( self ):
        """
        Close the socket and remove its folder.

        Ensures:
            - the socket is closed and its folder removed

        Raises:
            - nothing
        """
        self.server.close()
        shutil.rmtree( self.directory, ignore_errors=True )


# ---- L1: the file the hook names

def test_l1_the_command_is_the_interpreter_then_the_shim_files_full_path_and_nothing_else( tmp_path ):
    """
    Verify the rendered command names the interpreter and then a shim file that exists.

    Ensures:
        - the command splits, as a shell splits it, into exactly two words
        - the first is the launch's interpreter; the second is an absolute path to an existing file named `jetski_family_hook.py`

    Raises:
        - AssertionError when the command still names the shim as a module, or names a file that is absent
    """
    words = shlex.split( render_command( tmp_path ) )
    assert words[ 0 ] == "/venv/bin/python"
    assert len( words ) == 2, f"the command is the interpreter and the file only, got {words}"
    assert os.path.isabs( words[ 1 ] ) and words[ 1 ].endswith( "jetski_family_hook.py" ), words
    assert os.path.isfile( words[ 1 ] ), f"the command names {words[ 1 ]}, which does not exist"


def test_l1_the_interpreter_and_the_path_are_each_rendered_with_shlex_quote( tmp_path ):
    """
    Verify an interpreter path that holds a space and a quote survives a shell's splitting.

    Ensures:
        - the first word the shell reads is the interpreter, whole
        - the command carries `shlex.quote` of that interpreter and of the shim's file

    Raises:
        - AssertionError when either is rendered bare
    """
    python  = "/opt/my python/bin/it's"
    command = render_command( tmp_path, python=python )
    try: words = shlex.split( command )
    except ValueError: pytest.fail( f"the command is not safe under a shell: {command}" )
    assert words[ 0 ] == python
    assert command.startswith( shlex.quote( python ) + " " ), command
    assert command.endswith( shlex.quote( words[ 1 ] ) ), command


def test_l1_the_file_the_command_names_runs_from_a_path_that_holds_a_space( tmp_path ):
    """
    Verify the command runs from a package folder and an interpreter that hold a space.

    Requires:
        - the kernel package copied below a folder whose name has a space in it

    Ensures:
        - rendering the command from the copy names the copy's file, quoted, and `sh -c` of it exits 0 with one verdict object on standard output
        - the shim runs with no kernel package on the import path: it imports nothing of the kernel

    Raises:
        - AssertionError when the command does not run
    """
    parent = tmp_path / "a folder with space"
    shutil.copytree( PACKAGE, parent / "uhw_kernel", ignore=shutil.ignore_patterns( "tests", "__pycache__", "log", "*.pyc" ) )
    python = tmp_path / "py bin" / "python3"
    python.parent.mkdir()
    python.symlink_to( sys.executable )
    script = ( "import inspect, sys\nfrom uhw_kernel import launch\n"
               "values = { 'python': sys.argv[ 1 ] }\n"
               "arguments = [ values.get( name, 30 ) for name in inspect.signature( launch.build_hooks_document ).parameters ]\n"
               "print( json.loads( launch.build_hooks_document( *arguments ) )[ 'uhw-kernel' ][ 'PreToolUse' ][ 0 ][ 'hooks' ][ 0 ][ 'command' ] )\n" )
    script = "import json\n" + script
    environment = { "PATH": os.environ[ "PATH" ], "PYTHONPATH": str( parent ), "HOME": str( tmp_path ) }
    rendered    = subprocess.run( [ sys.executable, "-c", script, str( python ) ], capture_output=True, text=True, env=environment, timeout=60 )
    assert rendered.returncode == 0, rendered.stderr
    command = rendered.stdout.strip()
    assert str( parent / "uhw_kernel" / "shim" / "jetski_family_hook.py" ) in shlex.split( command ), command
    ran = subprocess.run( command, shell=True, input=json.dumps( ENGINE_PAYLOADS[ "agy" ] ), capture_output=True, text=True,
                          env={ "PATH": os.environ[ "PATH" ], "HOME": str( tmp_path ) }, timeout=60 )
    assert ran.returncode == 0, ran.stderr
    assert json.loads( ran.stdout )[ "decision" ] in ( "allow", "deny" ), ran.stdout


@pytest.mark.parametrize( "engine", sorted( ENGINE_PAYLOADS ) )
def test_l1_a_payload_of_each_engines_keys_is_read_and_reaches_the_gate_as_it_came( tmp_path, engine ):
    """
    Verify the shim reads one JSON payload from standard input, whatever the engine.

    Requires:
        - a stand-in kernel on a Unix socket that answers every request `{ "allow": true }`

    Ensures:
        - the command the launch rendered, run under `sh -c` with the payload on standard input, exits 0 and prints an allow
        - the stand-in was sent exactly one `POST /gate` whose body carries the payload unchanged, with the persona and the engine

    Raises:
        - AssertionError when the payload is not read, or is altered on the way
    """
    gate    = StandInGate( { "allow": True } )
    try:
        environment = { "PATH": os.environ[ "PATH" ], "HOME": str( tmp_path ), "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_ENGINE": engine,
                        "LUPIN_KERNEL_SOCKET": gate.path, "LUPIN_GATE_RETRY_SECONDS": "0", "LUPIN_GATE_UNREACHABLE": "deny" }
        command = render_command( tmp_path, python=sys.executable )
        ran     = subprocess.run( command, shell=True, input=json.dumps( ENGINE_PAYLOADS[ engine ] ), capture_output=True, text=True, env=environment, timeout=60 )
        assert ran.returncode == 0, ran.stderr
        assert json.loads( ran.stdout )[ "decision" ] == "allow", ran.stdout
        assert len( gate.requests ) == 1, gate.requests
        line, headers, body = gate.requests[ 0 ]
        assert line.startswith( "POST /gate" ), line
        assert body[ "payload" ] == ENGINE_PAYLOADS[ engine ]
        assert body[ "persona_id" ] == "ab12cd34" and body[ "engine" ] == engine
    finally:
        gate.close()


# ---- L8: the five variables a launch sets

def make_environment( tmp_path, **context_changes ):
    """
    Build the spawn environment for the test manifest and row.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - returns what `build_spawn_environment` gives for a context made with the changes

    Raises:
        - nothing
    """
    return build_spawn_environment( make_manifest(), make_row( tmp_path ), make_context( tmp_path, **context_changes ) )


@pytest.mark.parametrize( "retry", [ 30, 0, 7 ] )
def test_l8_lupin_gate_retry_seconds_is_rendered_with_its_value( tmp_path, retry ):
    """
    Verify `LUPIN_GATE_RETRY_SECONDS` carries the retry seconds, as text.

    Ensures:
        - the variable equals `str( retry )`, including at 0

    Raises:
        - AssertionError when the variable is absent or differs
    """
    assert make_environment( tmp_path, retry=retry ).get( VARIABLES[ "retry" ] ) == str( retry )


@pytest.mark.parametrize( "decision", [ "allow", "deny" ] )
def test_l8_lupin_gate_unreachable_is_rendered_at_both_settings( tmp_path, decision ):
    """
    Verify `LUPIN_GATE_UNREACHABLE` is the setting's own word.

    Ensures:
        - the variable is `allow` for `allow` and `deny` for `deny`

    Raises:
        - AssertionError when the variable is absent or differs
    """
    assert make_environment( tmp_path, decision=decision ).get( VARIABLES[ "decision" ] ) == decision


def test_l8_lupin_client_build_carries_the_kernels_version_word( tmp_path ):
    """
    Verify `LUPIN_CLIENT_BUILD` is the kernel's version word.

    Ensures:
        - the variable equals the version the context carries

    Raises:
        - AssertionError when the variable is absent or differs
    """
    assert make_environment( tmp_path, version="0.0.1-test" ).get( VARIABLES[ "version" ] ) == "0.0.1-test"


def test_l8_lupin_client_api_is_the_contract_number_the_context_carries( tmp_path ):
    """
    Verify `LUPIN_CLIENT_API` is the context's contract number, as text.

    Ensures:
        - a context carrying 9 renders "9"; one carrying `API_VERSION` renders that number

    Raises:
        - AssertionError when the variable is absent or differs
    """
    assert make_environment( tmp_path, contract=9 ).get( VARIABLES[ "contract" ] ) == "9"
    assert make_environment( tmp_path ).get( VARIABLES[ "contract" ] ) == str( control_api.API_VERSION )


def test_l8_lupin_app_timezone_is_the_zone_name_of_app_timezone( tmp_path ):
    """
    Verify `LUPIN_APP_TIMEZONE` is the zone's name, the `app timezone` in force.

    Ensures:
        - the variable equals the name the context carries

    Raises:
        - AssertionError when the variable is absent or differs
    """
    assert make_environment( tmp_path, zone="Europe/Paris" ).get( VARIABLES[ "zone" ] ) == "Europe/Paris"


def test_l8_the_five_new_variables_are_added_and_the_five_existing_ones_stay( tmp_path ):
    """
    Verify the launch environment holds the five variables it held and the five new ones.

    Ensures:
        - `LUPIN_PERSONA_ID`, `LUPIN_SENDER_ID`, `LUPIN_ENGINE`, `LUPIN_KERNEL_SOCKET` and `LUPIN_API_URL` are present
        - the five new names are present

    Raises:
        - AssertionError when a name is missing
    """
    environment = make_environment( tmp_path )
    old         = { "LUPIN_PERSONA_ID", "LUPIN_SENDER_ID", "LUPIN_ENGINE", "LUPIN_KERNEL_SOCKET", "LUPIN_API_URL" }
    assert old <= set( environment )
    assert set( VARIABLES.values() ) <= set( environment ), sorted( set( VARIABLES.values() ) - set( environment ) )


def test_l8_each_launch_renders_the_hook_again_from_its_own_context( tmp_path ):
    """
    Verify two launches built from two contexts render two documents.

    Ensures:
        - a second `build_launch` writes a `hooks.json` and a `LUPIN_GATE_RETRY_SECONDS` that follow its own context

    Raises:
        - AssertionError when the second launch repeats the first
    """
    row    = make_row( tmp_path )
    first  = build_launch( make_manifest(), row, make_context( tmp_path, retry=30 ) )
    second = build_launch( make_manifest(), row, make_context( tmp_path, retry=5 ) )
    assert first.environment.get( VARIABLES[ "retry" ] ) == "30" and second.environment.get( VARIABLES[ "retry" ] ) == "5"
    assert str( Path( row.workspace ) / HOOKS_FILE ) in second.files
