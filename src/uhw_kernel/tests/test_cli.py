"""The command line against a live kernel API on a Unix socket (Kernel-2's own line is its first half; the test VM runs the rest)."""
import io
import json
import os
import re
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from uhw_kernel import cli
from uhw_kernel.api import build_application
from uhw_kernel.control_api import PeerProtocol
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.tests.test_api import Harness, run


class Server:
    """The API of a Harness served on a socket in a thread of its own."""

    def __init__( self, tmp_path, **kwargs ):
        self.harness = Harness( tmp_path, **kwargs )
        self.path    = str( tmp_path / "kernel.sock" )
        self.server  = uvicorn.Server( uvicorn.Config( self.harness.application, uds=self.path, http=PeerProtocol, log_level="error" ) )
        self.thread  = threading.Thread( target=self.server.run, daemon=True )
        self.thread.start()
        while not os.path.exists( self.path ): time.sleep( 0.02 )

    def stop( self ):
        self.server.should_exit = True
        self.thread.join( 5 )


@pytest.fixture
def kernel( tmp_path, monkeypatch ):
    server = Server( tmp_path )
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    yield server
    server.stop()


def lupin( *arguments, **kwargs ):
    out, err = io.StringIO(), io.StringIO()
    code = cli.main( list( arguments ), out=out, err=err, **kwargs )
    return code, out.getvalue(), err.getvalue()


def test_spawn_by_role_prints_the_row_and_waits_until_it_is_idle( kernel ):
    code, out, err = lupin( "persona", "spawn", "implementer", "--wait", "5" )
    assert code == 0 and err == "" and out.startswith( kernel.harness.registry.list_rows()[ 0 ].persona_id ) and "idle" in out and "spawn spawned" in out
    assert len( kernel.harness.provisioned ) == 1


def test_spawn_without_a_wait_prints_the_provisioning_row_and_a_count_makes_a_batch( kernel ):
    code, out, err = lupin( "persona", "spawn", "implementer", "--count", "2", "--override", "model=opus-5.5-high", "--json" )
    rows = json.loads( out )[ "rows" ]
    assert code == 0 and len( rows ) == 2 and rows[ 0 ][ "model" ] == "opus-5.5-high" and rows[ 0 ][ "spawn" ] == { "status": "provisioning" }


def test_spawn_by_a_manifest_file_sends_its_whole_template( kernel, tmp_path ):
    manifest = tmp_path / "chief-of-staff.yaml"
    manifest.write_text( "role: chief_of_staff\nengine: agy\nmodel: fable-5.2-high\nmode: auto\n" )
    seen = []
    original = kernel.harness.resolve_requests
    kernel.harness.services.resolve_requests = lambda body: ( seen.append( body ), original( body ) )[ 1 ]
    code, out, err = lupin( "persona", "spawn", str( manifest ) )
    assert code == 0 and seen[ 0 ].role == "chief_of_staff" and seen[ 0 ].manifest == { "role": "chief_of_staff", "engine": "agy", "model": "fable-5.2-high", "mode": "auto" }


def test_a_refused_spawn_prints_the_sentence_and_exits_1( kernel ):
    kernel.harness.services.reader.configuration.settings = type( kernel.harness.services.reader.configuration.settings )( 1, 30, 5, False, 0.1, 1 )
    lupin( "persona", "spawn", "implementer" )
    code, out, err = lupin( "persona", "spawn", "implementer" )
    assert code == 1 and out == "" and err.startswith( "refused (admission_refused): fleet cap 1" )


def test_a_spawn_whose_child_failed_exits_1_after_the_wait( kernel ):
    async def failing( row, request ):
        kernel.harness.registry.update_row( row.persona_id, { "state": "closed", "spawn": { "status": "failed", "reason": "engine_refused" } } )
    kernel.harness.services.provision = failing
    code, out, err = lupin( "persona", "spawn", "implementer", "--wait", "0" )
    time.sleep( 0.2 )
    code, out, err = lupin( "persona", "spawn", "implementer", "--wait", "1" )
    assert code == 1 and "spawn failed" in out


def test_each_invocation_sends_a_fresh_idempotency_key_and_the_retry_reuses_its_own( kernel, monkeypatch ):
    lupin( "persona", "spawn", "implementer" )
    lupin( "persona", "spawn", "implementer" )
    assert len( kernel.harness.services.idempotency ) == 2
    sent, real = [], cli.watch.UnixConnection
    class Flaky( real ):
        calls = 0
        def request( self, method, url, body=None, headers=None, **kwargs ):
            sent.append( headers.get( "Idempotency-Key" ) )
            super().request( method, url, body=body, headers=headers, **kwargs )
        def getresponse( self ):
            Flaky.calls += 1
            if Flaky.calls == 1: raise ConnectionResetError
            return super().getresponse()
    monkeypatch.setattr( cli.watch, "UnixConnection", Flaky )
    code, out, err = lupin( "persona", "stop", "nobody0" )
    assert len( sent ) == 2 and sent[ 0 ] == sent[ 1 ] and sent[ 0 ] is not None and code == 1          # one retry, the same key; the answer is a refusal
    Flaky.calls = 0
    monkeypatch.setattr( Flaky, "getresponse", lambda self: ( _ for _ in () ).throw( ConnectionResetError ) )
    code, out, err = lupin( "persona", "stop", "nobody0" )
    assert code == 3 and "twice" in err


def test_send_prints_the_disposition_and_a_refusal_exits_1( kernel ):
    kernel.harness.add_row( "run00000", state="idle", process_id=10 )
    kernel.harness.add_row( "gone0000", state="closed", closed_at=2.0 )
    code, out, err = lupin( "persona", "send", "run00000", "say hello" )
    assert code == 0 and out.startswith( "running  message " ) and "queued position" in out
    code, out, err = lupin( "persona", "send", "run00000", "now", "--urgent", "--channel", "console", "--json" )
    assert json.loads( out )[ "disposition" ] == "running" and kernel.harness.delivered[ -1 ][ 1 ].channel == "console" and kernel.harness.delivered[ -1 ][ 1 ].urgent is False
    code, out, err = lupin( "persona", "send", "gone0000", "hello" )
    assert code == 1 and err.startswith( "refused (persona_closed):" )


def test_list_prints_one_line_for_each_row_and_filters( kernel ):
    kernel.harness.add_row( "aaaaaaaa", role="manager", state="idle" )
    kernel.harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa", state="busy" )
    kernel.harness.add_row( "cccccccc", manager_id="bbbbbbbb" )
    code, out, err = lupin( "persona", "list" )
    assert code == 0 and [ line.split()[ 0 ] for line in out.splitlines() ] == [ "aaaaaaaa", "bbbbbbbb", "cccccccc" ] and "manager aaaaaaaa" in out.splitlines()[ 1 ]
    assert [ line.split()[ 0 ] for line in lupin( "persona", "list", "--manager", "aaaaaaaa" )[ 1 ].splitlines() ] == [ "bbbbbbbb" ]
    assert [ line.split()[ 0 ] for line in lupin( "persona", "list", "--manager", "aaaaaaaa", "--subtree" )[ 1 ].splitlines() ] == [ "bbbbbbbb", "cccccccc" ]
    assert len( json.loads( lupin( "persona", "list", "--json" )[ 1 ] )[ "rows" ] ) == 3


def test_stop_prints_the_dismissing_row_and_a_manager_with_reports_is_refused( kernel ):
    kernel.harness.add_row( "aaaaaaaa", role="manager" )
    kernel.harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa" )
    code, out, err = lupin( "persona", "stop", "aaaaaaaa" )
    assert code == 1 and err.startswith( "refused (persona_has_reports):" )
    code, out, err = lupin( "persona", "stop", "bbbbbbbb" )
    assert code == 0 and "dismissing" in out and kernel.harness.dismissed == [ "bbbbbbbb" ]


def test_status_prints_aligned_lines_or_the_raw_page( kernel ):
    kernel.harness.add_row( "aaaaaaaa", state="idle" )
    code, out, err = lupin( "kernel", "status" )
    lines = out.splitlines()
    assert code == 0 and any( line.startswith( "kernel.state" ) and line.endswith( "ready" ) for line in lines ) and any( line.startswith( "fleet.by_state.idle" ) for line in lines )
    assert len( { re.match( r"\S+ +", line ).end() for line in lines } ) == 1                                                                  # one value column
    assert set( json.loads( lupin( "kernel", "status", "--json" )[ 1 ] ) ) == { "kernel", "start", "host", "fleet", "sockets", "jobs" }


def test_watch_tails_the_personas_log_through_the_mapper( kernel, tmp_path ):
    import asyncio
    log_dir = tmp_path / "log"
    async def write():
        log = SessionLog( log_dir, "a1b2c3d4", LogSettings( 64, 1024 ), identity={ "kernel_version": "0.1", "engine": "agy", "engine_version": "1", "model": "m" } )
        await log.start()
        await log.append( "engine.stdin", { "raw": { "event": "user", "message": { "role": "user", "content": "hello there" } }, "bytes": 10, "text_at": [ "message", "content" ] } )
        await log.append( "engine.frame", { "event_kind": "result", "raw": { "event": "result", "result": { "status": "SUCCESS", "response": "hi back" } }, "bytes": 5, "text_at": [ "result", "response" ] } )
        await log.close()
    run( write() )
    kernel.harness.add_row( "a1b2c3d4", log_dir=str( log_dir ) )
    code, out, err = lupin( "persona", "watch", "a1b2c3d4", "everything", "--no-follow" )
    assert code == 0 and "hello there" in out and "hi back" in out
    assert lupin( "persona", "watch", "ffffffff", "--no-follow" )[ 0 ] == 1


def test_an_unreachable_kernel_is_exit_3_and_one_that_is_not_ready_too( tmp_path, monkeypatch ):
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", str( tmp_path / "nothing.sock" ) )
    code, out, err = lupin( "kernel", "status" )
    assert code == 3 and "not running" in err and out == ""
    server = Server( tmp_path, state="starting" )
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    try:
        code, out, err = lupin( "persona", "list" )
        assert code == 3 and "starting" in err
    finally:
        server.stop()


def test_a_usage_mistake_is_exit_2_with_the_usage_on_stderr():
    for arguments in ( [], [ "kernel" ], [ "kernel", "reboot" ], [ "persona", "dance" ], [ "persona", "spawn" ], [ "persona", "send", "a1b2c3d4" ], [ "persona", "stop" ],
                       [ "persona", "list", "extra" ], [ "persona", "spawn", "implementer", "--count", "zero" ], [ "persona", "spawn", "implementer", "--wait", "90" ],
                       [ "persona", "spawn", "implementer", "--override", "nope" ], [ "persona", "send", "a", "b", "--bogus" ], [ "persona", "watch", "a", "sideways" ],
                       [ "persona", "send", "a", "b", "--channel" ], [ "kernel", "run", "now" ], [ "kernel", "status", "extra" ] ):
        out, err = io.StringIO(), io.StringIO()
        assert cli.main( arguments, out=out, err=err ) == 2, arguments
        assert err.getvalue().startswith( "lupin: " ) and "usage: lupin kernel run" in err.getvalue() and out.getvalue() == ""


def test_kernel_run_hands_over_to_the_kernels_start_and_returns_its_exit_code():
    assert cli.main( [ "kernel", "run" ], kernel_runner=lambda: 78 ) == 78


def test_kernel_run_starts_the_kernel_with_its_service_wired_not_the_bare_start( monkeypatch ):
    from uhw_kernel import __main__ as start
    calls = []
    monkeypatch.setattr( start, "run_service", lambda: calls.append( "run_service" ) or 0 )
    monkeypatch.setattr( start, "main", lambda **kwargs: calls.append( "bare main" ) or 0 )
    assert cli.main( [ "kernel", "run" ] ) == 0 and calls == [ "run_service" ]


def test_run_service_hands_main_the_home_and_both_entry_points():
    from uhw_kernel import __main__ as start
    seen  = {}
    homes = []
    def entry_points( home ):
        homes.append( home )
        return "prepare", "serve"
    def fake_main( **kwargs ):
        seen.update( kwargs )
        return 7
    assert start.run_service( start=fake_main, entry_points=entry_points ) == 7
    assert seen == { "home": os.path.expanduser( "~" ), "prepare": "prepare", "serve": "serve" } and homes == [ os.path.expanduser( "~" ) ]


def test_a_file_that_is_no_manifest_is_a_usage_mistake( tmp_path, monkeypatch ):
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", str( tmp_path / "nothing.sock" ) )
    broken = tmp_path / "broken.yaml"
    broken.write_text( "- just\n- a list\n" )
    out, err = io.StringIO(), io.StringIO()
    assert cli.main( [ "persona", "spawn", str( broken ) ], out=out, err=err ) == 2 and "names no role" in err.getvalue()


def test_the_client_header_names_the_command_line_and_its_contract( kernel ):
    lupin( "persona", "list" )
    from uhw_kernel.control_api import API_VERSION
    assert [ data for kind, data in kernel.harness.kernel_records if kind == "api.refused" ] == []
    code, out, err = lupin( "persona", "send", "ffffffff", "x" )
    refused = [ data for kind, data in kernel.harness.kernel_records if kind == "api.refused" ][ 0 ]
    assert code == 1 and refused[ "actor" ] == { "kind": "operator", "name": "cli", "identity": "declared" } and refused[ "code" ] == "persona_not_found"
