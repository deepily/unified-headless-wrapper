"""
The box in the launch, the refusals before a process starts, and the boxed hook check.

The plan of the trust gate's call site, on the kernel's side, requirements AI1 to AI6. The box is a stand-in: no test imports
the real trust gate, and no bubblewrap is run.
"""
import asyncio
import contextlib
import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading
import types
from dataclasses import replace

import pytest

from uhw_kernel import capacity, launch, registry, session as session_module
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.events import SessionState
from uhw_kernel.gate_reader import BoxFacts
from uhw_kernel.launch import Launch, LaunchRefused, SHIM_FILE, build_launch
from uhw_kernel.persona_host import find_shim_refusal
from uhw_kernel.tests.project_paths import get_project_root
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_session import ENGINE, Harness, finish, run, wait_until


class BoxRefused( Exception ):
    """Stand-in for the trust gate's own refusal."""


def refuse_with( error ):
    """Ensures: returns a box that raises `error`."""
    def box( line ):
        """Ensures: raises the error."""
        raise error
    return box


def build( tmp_path, box, use_scope=True ):
    """Ensures: returns the launch of the fixture persona with the box."""
    return build_launch( make_manifest(), make_row( tmp_path ), replace( make_context( tmp_path, use_scope=use_scope ), box=box ) )


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """Ensures: the engine binary is never judged a snap."""
    monkeypatch.setattr( launch.jetski_family, "refuse_snap_binary", lambda path: None )


# ---------------------------------------------------------------- AI1, AI2: the line


def test_without_a_box_the_line_is_todays( tmp_path ):
    """Ensures: bare, the command is the engine's words in the scope."""
    made = build( tmp_path, None )
    assert not made.boxed and made.command == capacity.build_scope_command( make_row( tmp_path ).persona_id, 8 * 1024 ** 3, made.engine_argv )


@pytest.mark.parametrize( "use_scope", [ True, False ] )
def test_the_boxed_line_stands_inside_the_scope_and_the_engines_words_stay( tmp_path, use_scope ):
    """Ensures: scope outside, box inside; with no scope the boxed line alone."""
    bare = build( tmp_path, None, use_scope )
    made = build( tmp_path, lambda line: [ "bwrap", "--", *line ], use_scope )
    line = [ "bwrap", "--", *bare.engine_argv ]
    assert made.boxed and made.engine_argv == bare.engine_argv
    assert made.command == ( capacity.build_scope_command( make_row( tmp_path ).persona_id, 8 * 1024 ** 3, line ) if use_scope else line )


@pytest.mark.parametrize( "error", [ BoxRefused( "no bubblewrap here" ), OSError( 'a "quoted"\nreason' ) ] )
def test_any_error_of_the_box_refuses_the_launch( tmp_path, error ):
    """Ensures: `box_refused`, the error's reason on one line without quotes."""
    with pytest.raises( LaunchRefused ) as caught: build( tmp_path, refuse_with( error ) )
    assert caught.value.reason_word == "box_refused" and '"' not in caught.value.sentence and "\n" not in caught.value.sentence
    assert ( "bubblewrap" in caught.value.sentence ) or ( "quoted" in caught.value.sentence )


class FakeAdmission:
    """An admission reader that answers the box's switch, or raises."""

    def __init__( self, enabled=False, error=None, folders=() ):
        """Ensures: the switch, the error and the shared folders are held."""
        self.enabled, self.error, self.folders = enabled, error, folders

    def get_current( self ):
        """Ensures: the configuration in force, or the held error."""
        if self.error is not None: raise self.error
        return types.SimpleNamespace( box_enabled=self.enabled, box_shared_folders=self.folders )


def make_host( tmp_path, admission ):
    """Ensures: returns a host whose switch is read from `admission`."""
    kit = Kit( tmp_path )
    kit.host.state.admission_reader = admission
    kit.host.state.connection.key_file = "~/.lupin/keys/kernel"
    return kit.host


ROW = types.SimpleNamespace( persona_id="aaaa0001", workspace="/work/tree", project="default" )


def test_the_box_is_handed_the_facts_of_the_persona( tmp_path, monkeypatch ):
    """Ensures: the nine facts are filled, as read at this launch, with six places."""
    seen = []
    stand_in = types.SimpleNamespace( build_boxed_line=lambda line, facts: seen.append( ( line, facts ) ) or [ "boxed", *line ] )
    monkeypatch.setitem( sys.modules, launch.BOX_MODULE, stand_in )
    host = make_host( tmp_path, FakeAdmission( True, folders=( "/mnt/reviews", "/mnt/scratch" ) ) )
    assert host.build_box( ROW, "/work/main" )( [ "engine" ] ) == [ "boxed", "engine" ]
    facts = seen[ 0 ][ 1 ]
    assert facts == BoxFacts( "/work/tree", "/work/main", os.path.join( host.home, ".gemini", "antigravity-cli" ), host.home, "~/.lupin/keys/kernel",
                              ( os.path.join( host.home, ".gemini", "config" ), ), os.path.join( host.kernel_directory, "personas", "aaaa0001" ), ( "/mnt/reviews", "/mnt/scratch" ),
                              ( "/work/tree/.agents", "/work/tree/AGENTS.md", "/work/tree/.agent", "/work/tree/_agents", "/work/tree/_agent", "/work/tree/.lupin" ) )
    assert os.path.isabs( facts.other_engine_state[ 0 ] ) and os.path.isabs( facts.persona_folder )


def test_the_shared_folders_are_read_at_each_launch_with_the_switch( tmp_path, monkeypatch ):
    """Ensures: a change of the setting between two launches reaches the second one only."""
    seen = []
    monkeypatch.setitem( sys.modules, launch.BOX_MODULE, types.SimpleNamespace( build_boxed_line=lambda line, facts: seen.append( facts ) or line ) )
    admission = FakeAdmission( True, folders=( "/mnt/reviews", ) )
    host = make_host( tmp_path, admission )
    host.build_box( ROW, "/work/main" )( [ "engine" ] )
    admission.folders = ()
    host.build_box( ROW, "/work/main" )( [ "engine" ] )
    assert [ facts.shared_folders for facts in seen ] == [ ( "/mnt/reviews", ), () ]


def test_every_fact_is_text_from_the_hosts_own_checkout_finder( tmp_path, monkeypatch ):
    """Ensures: the default finder's path reaches the box as a str."""
    seen = []
    monkeypatch.setitem( sys.modules, launch.BOX_MODULE, types.SimpleNamespace( build_boxed_line=lambda line, facts: seen.append( facts ) or line ) )
    host = make_host( tmp_path, FakeAdmission( True ) )
    host.build_box( ROW, host.find_main_checkout( ROW.project ) )( [ "engine" ] )
    values = [ getattr( seen[ 0 ], name ) for name in ( "worktree", "main_checkout", "engine_state", "home", "key_file", "persona_folder" ) ]
    assert [ type( value ) for value in values ] == [ str ] * 6 and seen[ 0 ].main_checkout == host.state.root
    assert [ type( getattr( seen[ 0 ], name ) ) for name in ( "other_engine_state", "shared_folders" ) ] == [ tuple ] * 2


def test_a_box_module_that_cannot_be_loaded_refuses_the_launch( tmp_path, monkeypatch ):
    """Ensures: `box_refused` when the module's import fails."""
    monkeypatch.setitem( sys.modules, launch.BOX_MODULE, None )
    box = make_host( tmp_path, FakeAdmission( True ) ).build_box( ROW, "/work/main" )
    with pytest.raises( LaunchRefused ) as caught: build( tmp_path, box )
    assert caught.value.reason_word == "box_refused"


def test_the_switch_is_read_at_each_launch( tmp_path ):
    """Ensures: off gives no box, then on gives one, on one host."""
    admission = FakeAdmission( False )
    host      = make_host( tmp_path, admission )
    assert host.build_box( ROW, "/work/main" ) is None
    admission.enabled = True
    assert callable( host.build_box( ROW, "/work/main" ) )


def test_settings_that_cannot_be_read_refuse_the_launch( tmp_path ):
    """Ensures: `configuration`, with the key and the admission's sentence."""
    host = make_host( tmp_path, FakeAdmission( error=ConfigurationError( "kernel gate box enabled", "not true or false" ) ) )
    with pytest.raises( LaunchRefused ) as caught: host.build_box( ROW, "/work/main" )
    assert ( caught.value.reason_word, caught.value.key ) == ( "configuration", "kernel gate box enabled" )
    assert "kernel gate box enabled" in caught.value.sentence


# ---------------------------------------------------------------- AI1: nothing of the trust gate is loaded for a bare launch


CHILD = """
import sys, types
from pathlib import Path
from uhw_kernel import launch
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row

launch.jetski_family.refuse_snap_binary = lambda path: None
context = make_context( Path( sys.argv[ 1 ] ) )
if sys.argv[ 2 ] == "boxed":
    context.box = lambda line: __import__( "importlib" ).import_module( launch.BOX_MODULE ).build_boxed_line( line, None )
made = launch.build_launch( make_manifest(), make_row( Path( sys.argv[ 1 ] ) ), context )
print( made.boxed, sorted( name for name in sys.modules if name.startswith( "uhw_trust_gate" ) ) )
"""


@pytest.mark.parametrize( "mode, printed", [ ( "bare", "False []" ), ( "boxed", "True ['uhw_trust_gate', 'uhw_trust_gate.box_line']" ) ] )
def test_a_launch_loads_of_the_trust_gate_only_what_the_switch_needs( tmp_path, mode, printed ):
    """Ensures: bare loads nothing; boxed loads the box's module alone."""
    package = tmp_path / "stand_in" / "uhw_trust_gate"
    package.mkdir( parents=True )
    ( package / "__init__.py" ).write_text( "" )
    ( package / "box_line.py" ).write_text( "def build_boxed_line( line, facts ): return list( line )\n" )
    path = os.pathsep.join( [ str( tmp_path / "stand_in" ), str( get_project_root() / "src" ) ] )
    done = subprocess.run( [ sys.executable, "-c", CHILD, str( tmp_path ), mode ], capture_output=True, text=True, timeout=60, env={ **os.environ, "PYTHONPATH": path } )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == printed


# ---------------------------------------------------------------- AI3: a refusal before any process starts


def boxed_launch( harness, box=lambda line: line ):
    """Ensures: returns a builder of boxed launches of the harness's engine."""
    def build_one( conversation_id ):
        """Ensures: the launch, its command the boxed line."""
        line = harness.build_launch_line( conversation_id )
        return Launch( line, [ "env", *line ], {}, box=box )
    return build_one


async def accept( box=None ):
    """Ensures: the hook's check passes."""


async def refuse( box=None ):
    """Ensures: the hook's check refuses."""
    raise RuntimeError( "refusing to start the persona: the shim in the box cannot reach the kernel's socket" )


def raise_box_refused( conversation_id ):
    """Ensures: a launch whose box cannot be built."""
    raise LaunchRefused( "box_refused", "the box cannot be built: no bubblewrap here" )


def check_left_free( harness, word ):
    """Ensures: one refusal recorded with the word, nothing held, no process."""
    session = harness.session
    assert session.process is None and not session.launch_blocked and session.state == SessionState.idle
    assert len( harness.log.of( "session.launch_refused" ) ) == 1 and len( harness.log.of( "session.spawned" ) ) == 0
    assert harness.log.of( "session.resume_deferred" ) == [ { "reason": word } ]


def set_cause( harness, cause ):
    """Ensures: the harness's next launch is refused for `cause`."""
    collaborators = harness.session.collaborators
    if cause == "box_refused":
        collaborators.build_launch, collaborators.check_shim = raise_box_refused, accept
    else:
        collaborators.build_launch, collaborators.check_shim = boxed_launch( harness ), refuse


@pytest.mark.parametrize( "cause", [ "box_refused", "hook_check_failed" ] )
@pytest.mark.parametrize( "caller", [ "start", "continue", "message", "respawn" ] )
def test_each_caller_of_a_launch_meets_a_refusal_as_a_refused_launch( tmp_path, monkeypatch, cause, caller ):
    """Ensures: refused, nothing held, for every cause and caller."""
    async def go():
        """Ensures: the one caller under test is run."""
        harness = Harness( tmp_path )
        session = harness.session
        set_cause( harness, cause )
        if caller == "start": assert await session.start() == "refused"
        elif caller == "message": await session.deliver( harness.message( "hello" ) )
        elif caller == "respawn": await session.respawn()
        else:
            monkeypatch.setattr( session_module.adapter, "is_conversation_not_found", lambda *arguments: True )
            session.identity.on_resume_mismatch = "continue"
            session.conversation_id, session.result_error = "c-1", "no such conversation"
            assert await session.decide_failed_launch( "refused" ) == "refused"
        if caller == "continue":
            assert not session.launch_blocked and session.state == SessionState.idle
            assert [ data[ "reason" ] for data in harness.log.of( "session.resume_deferred" ) ] == [ cause ]
        else:
            check_left_free( harness, cause )
        await finish( harness )
    run( go() )


def test_the_next_message_launches_after_a_refusal( tmp_path ):
    """Ensures: the held message is written once the box can be built."""
    async def go():
        """Ensures: refused, then launched."""
        harness = Harness( tmp_path )
        session = harness.session
        set_cause( harness, "box_refused" )
        assert await session.deliver( harness.message( "first" ) ) == "queued"
        session.collaborators.build_launch = boxed_launch( harness )
        session.collaborators.check_shim   = accept
        await session.deliver( harness.message( "second" ) )
        await wait_until( lambda: session.state == SessionState.idle and harness.log.of( "engine.stdin" ) )
        assert len( harness.log.of( "session.spawned" ) ) == 1
        assert harness.log.of( "session.spawned" )[ 0 ][ "argv" ][ 0 ] == "env"
        await finish( harness )
    run( go() )


def test_a_new_persona_refused_at_its_spawn_is_a_failed_spawn( tmp_path ):
    """Ensures: the row's spawn fails with the word and the session closes."""
    async def go():
        """Ensures: the spawn is refused."""
        harness = Harness( tmp_path, is_new=True )
        set_cause( harness, "hook_check_failed" )
        assert await harness.session.start() == "refused"
        assert { "spawn": { "status": "failed", "reason": "hook_check_failed" } } in harness.rows
        assert harness.session.state == SessionState.closed and len( harness.blocks ) == 1
        await finish( harness )
    run( go() )


def raise_unreadable( conversation_id ):
    """Ensures: a launch whose settings file cannot be read."""
    raise LaunchRefused( "configuration", "the settings file cannot be used", "kernel gate box enabled" )


@pytest.mark.parametrize( "is_new", [ True, False ] )
def test_settings_that_cannot_be_read_refuse_a_sessions_launch( tmp_path, is_new ):
    """Ensures: a new persona's spawn fails; a running one is left free."""
    async def go():
        """Ensures: the launch is refused for the configuration."""
        harness = Harness( tmp_path, is_new=is_new )
        session = harness.session
        session.collaborators.build_launch = raise_unreadable
        assert await session.start() == "refused"
        assert [ data[ "error" ] for data in harness.log.of( "session.launch_refused" ) ] == [ "the settings file cannot be used" ]
        assert session.process is None and not session.launch_blocked and len( harness.blocks ) == 1
        if is_new:
            assert { "spawn": { "status": "failed", "reason": "configuration", "detail": "the settings file cannot be used" } } in harness.rows
            assert session.state == SessionState.closed and harness.log.of( "session.resume_deferred" ) == []
        else:
            assert session.state == SessionState.idle
            assert harness.log.of( "session.resume_deferred" ) == [ { "reason": "configuration", "key": "kernel gate box enabled" } ]
        await finish( harness )
    run( go() )


def test_with_the_box_off_a_shim_refusal_is_raised_as_before( tmp_path ):
    """Ensures: the bare launch's refusal passes through unchanged."""
    async def go():
        """Ensures: the RuntimeError escapes, nothing is recorded as refused."""
        harness = Harness( tmp_path )
        harness.session.collaborators.check_shim = refuse
        with pytest.raises( RuntimeError ): await harness.session.start()
        assert harness.log.of( "session.launch_refused" ) == []
        await finish( harness )
    run( go() )


# ---------------------------------------------------------------- AI4: the row and the registry


def test_the_row_records_each_launches_box_and_a_later_launch_rewrites_it( tmp_path ):
    """Ensures: true when boxed, false after a respawn with the box off."""
    async def go():
        """Ensures: two launches of one session."""
        harness = Harness( tmp_path )
        session = harness.session
        session.collaborators.build_launch = boxed_launch( harness )
        session.collaborators.check_shim   = accept
        assert await session.start() == "started"
        assert [ fields[ "boxed" ] for fields in harness.rows if "boxed" in fields ] == [ True ] and session.boxed
        session.collaborators.build_launch = harness.build_launch
        await session.end_process_group( 9 )
        await wait_until( lambda: session.process is None or session.exited )
        await session.respawn()
        assert [ fields[ "boxed" ] for fields in harness.rows if "boxed" in fields ] == [ True, False ] and not session.boxed
        await finish( harness )
    run( go() )


def test_a_taken_back_session_reads_boxed_from_the_row( tmp_path ):
    """Ensures: `adopt` sets `boxed` as handed."""
    async def go():
        """Ensures: the adopted session is boxed."""
        harness = Harness( tmp_path )
        process = await asyncio.create_subprocess_exec( sys.executable, "-c", "import sys; sys.stdin.read()", stdin=asyncio.subprocess.PIPE,
                                                        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=True )
        await harness.session.adopt( process, "idle", boxed=True )
        assert harness.session.boxed
        await finish( harness )
    run( go() )


def test_schema_five_keeps_its_pin_and_its_step( tmp_path ):
    """Ensures: schema 5's digest is the one released with `boxed`; schema 4 has its step."""
    assert registry.SCHEMA_PINS[ 5 ] == registry.digest_fields( [ "kit_commit" if name == "planning_is_prompting_commit" else name for name in registry.ROW_FIELDS if name != "trial" ] ) and 4 in registry.MIGRATIONS


def test_a_registry_of_schema_four_loads_with_every_row_bare( tmp_path ):
    """Ensures: `boxed` false on an old row, the old file kept."""
    row  = { name: getattr( registry.PersonaRow( "a1b2c3d4", "author", "agy", "m", "default", "s", "/w" ), name ) for name in registry.ROW_FIELDS if name != "boxed" }
    path = tmp_path / "registry.json"
    path.write_text( json.dumps( { "schema_version": 4, "rows": [ row ] } ) )
    holder = registry.Registry( path )
    assert holder.load() == 4 and holder.get_row( "a1b2c3d4" ).boxed is False
    assert ( tmp_path / "registry.json.v4" ).exists()


# ---------------------------------------------------------------- AI6: the hook's check through the box


class Health( http.server.BaseHTTPRequestHandler ):
    """Answers `GET /health` and counts the requests."""

    seen = []

    def do_GET( self ):
        """Ensures: 200 with a small body."""
        Health.seen.append( self.path )
        self.send_response( 200 )
        self.send_header( "Content-Length", "2" )
        self.end_headers()
        self.wfile.write( b"{}" )

    def address_string( self ):
        """Ensures: a name for a socket with no address."""
        return "shim"

    def log_message( self, *arguments ):
        """Ensures: silence."""


@contextlib.contextmanager
def serve_health( folder ):
    """Ensures: yields a Unix socket that answers `/health`."""
    path   = str( folder / "k.sock" )
    server = socketserver.ThreadingUnixStreamServer( path, Health )
    thread = threading.Thread( target=server.serve_forever, daemon=True )
    thread.start()
    Health.seen.clear()
    try: yield path
    finally:
        server.shutdown()
        server.server_close()


def check_boxed( folder, socket_path, box ):
    """Ensures: returns the cause of the boxed check, or None."""
    return asyncio.run( find_shim_refusal( sys.executable, box=box, socket_path=socket_path, folder=str( folder ) ) )


def test_a_box_that_keeps_the_socket_in_reach_passes( tmp_path ):
    """Ensures: no cause, and the kernel's probe was asked."""
    with serve_health( tmp_path ) as path:
        assert check_boxed( tmp_path, path, lambda line: line ) is None
    assert Health.seen == [ "/health" ]


def test_a_box_that_hides_the_socket_fails_the_check( tmp_path ):
    """Ensures: the cause names the socket."""
    with serve_health( tmp_path ) as path:
        cause = check_boxed( tmp_path, path, lambda line: [ "env", "LUPIN_KERNEL_SOCKET=/nonexistent/k.sock", *line ] )
    assert cause == "the shim in the box cannot reach the kernel's socket"


def test_a_line_that_cannot_be_boxed_fails_the_check( tmp_path ):
    """Ensures: the cause says so."""
    assert "cannot be put in the box" in check_boxed( tmp_path, "/nonexistent", refuse_with( BoxRefused( "no" ) ) )


def test_without_a_box_the_self_test_makes_no_probe( tmp_path ):
    """Ensures: today's answer, and nothing on the socket."""
    with serve_health( tmp_path ) as path:
        done = subprocess.run( [ sys.executable, str( SHIM_FILE ), "--self-test" ], capture_output=True, text=True, timeout=60,
                               env={ **os.environ, "LUPIN_KERNEL_SOCKET": path } )
    assert json.loads( done.stdout ) == { "self_test": "ok" } and Health.seen == []


def test_the_host_checks_bare_then_boxed( tmp_path, monkeypatch ):
    """Ensures: the two checks, and the boxed cause raised."""
    calls = []

    async def find( python, box=None, socket_path=None, folder=None ):
        """Ensures: records the call; the boxed one refuses."""
        calls.append( ( box is not None, folder ) )
        return None if box is None else "no socket"

    monkeypatch.setattr( "uhw_kernel.persona_host.find_shim_refusal", find )
    host = Kit( tmp_path ).host
    with pytest.raises( RuntimeError ): asyncio.run( host.refuse_broken_shim( sys.executable, lambda line: line, "/work/tree" ) )
    assert calls == [ ( False, None ), ( True, "/work/tree" ) ]


def test_the_kernels_health_answers_a_caller_with_no_header( tmp_path ):
    """Ensures: the probe's route answers 200 to a bare request."""
    from fastapi.testclient import TestClient
    with TestClient( Kit( tmp_path ).application ) as client:
        assert client.get( "/health" ).status_code == 200
