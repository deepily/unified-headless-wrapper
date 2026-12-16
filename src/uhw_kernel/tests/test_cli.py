"""
Tests for the command line over a Unix socket, and the one-line refusal (row 268).
"""
import io
import json
import os
import re
import threading
import time
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import uvicorn

from uhw_kernel import cli
from uhw_kernel.caller_word import SENTENCE
from uhw_kernel.api import build_application
from uhw_kernel.control_api import PeerProtocol
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.tests.test_api import Harness, run


class Server:
    """The API of a Harness served on a socket in a thread of its own."""

    def __init__( self, tmp_path, **kwargs ):
        """
        Start a test uvicorn server on a Unix domain socket in a daemon thread.

        Requires:
            - `tmp_path` is a writable directory path.

        Ensures:
            - `self.harness` holds the initialized `Harness` instance.
            - `self.path` points to a `kernel.sock` socket in `tmp_path` that is listening, not only bound.
            - `self.server` runs `self.harness.application` with `PeerProtocol` on `self.thread`.

        Raises:
            - RuntimeError when the server thread dies or is not listening within ten seconds.
        """
        self.harness = Harness( tmp_path, **kwargs )
        self.path    = str( tmp_path / "kernel.sock" )
        self.server  = uvicorn.Server( uvicorn.Config( self.harness.application, uds=self.path, http=PeerProtocol, log_level="error" ) )
        self.thread  = threading.Thread( target=self.server.run, daemon=True )
        self.thread.start()
        # The socket file appears at bind, a moment before listen; `started` is set once the server accepts connections
        deadline = time.monotonic() + 10
        while not self.server.started:
            if not self.thread.is_alive() or time.monotonic() > deadline: raise RuntimeError( f"The test kernel did not start listening at {self.path}." )
            time.sleep( 0.005 )

    def stop( self ):
        """
        Signal the server to exit and wait up to five seconds for its thread to finish.

        Ensures:
            - The server exit flag is set to True.
            - The server thread has been joined with a five-second timeout.

        Raises:
            - nothing
        """
        self.server.should_exit = True
        self.thread.join( 5 )


@pytest.fixture
def kernel( tmp_path, monkeypatch ):
    """
    Start a temporary kernel server and expose its socket path for a test.

    Ensures:
        - yields a running `Server` rooted in `tmp_path`
        - sets `LUPIN_KERNEL_SOCKET` to the server socket path
        - stops the server during teardown

    Raises:
        - nothing
    """
    server = Server( tmp_path )
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    yield server
    server.stop()


def lupin( *arguments, **kwargs ):
    """
    Invoke cli.main with captured stdout and stderr streams.

    Ensures:
        - converts positional arguments to a list and forwards keyword arguments to cli.main
        - returns a tuple of the exit code, stdout text, and stderr text

    Raises:
        - nothing
    """
    out, err = io.StringIO(), io.StringIO()
    code = cli.main( list( arguments ), out=out, err=err, **kwargs )
    return code, out.getvalue(), err.getvalue()


def test_spawn_by_role_prints_the_row_and_waits_until_it_is_idle( kernel ):
    """
    Verify that spawning a persona by role prints its row and waits until idle.

    Requires:
        - kernel is a test fixture providing a harness with a registry and provisioned list.

    Ensures:
        - The CLI exits with code 0 and empty stderr.
        - Stdout starts with the registered persona ID and contains "idle" and "spawn spawned".
        - Exactly one persona is recorded in kernel.harness.provisioned.

    Raises:
        - AssertionError when the CLI output, exit code, or provisioned count does not match.
    """
    code, out, err = lupin( "persona", "spawn", "implementer", "--wait", "5" )
    assert code == 0 and err == "" and out.startswith( kernel.harness.registry.list_rows()[ 0 ].persona_id ) and "idle" in out and "spawn spawned" in out
    assert len( kernel.harness.provisioned ) == 1


def test_spawn_without_a_wait_prints_the_provisioning_row_and_a_count_makes_a_batch( kernel ):
    """
    Verify persona spawn with a count and model override returns provisioning rows.

    Requires:
        - kernel is an initialized test kernel fixture.

    Ensures:
        - Spawning two implementers without waiting exits zero and returns two provisioning rows.
        - The first returned row reflects the overridden model name.

    Raises:
        - AssertionError when the exit code, row count, model, or spawn status is unexpected.
    """
    code, out, err = lupin( "persona", "spawn", "implementer", "--count", "2", "--override", "model=opus-5.5-high", "--json" )
    rows = json.loads( out )[ "rows" ]
    assert code == 0 and len( rows ) == 2 and rows[ 0 ][ "model" ] == "opus-5.5-high" and rows[ 0 ][ "spawn" ] == { "status": "provisioning" }


def test_spawn_by_a_manifest_file_sends_its_whole_template( kernel, tmp_path ):
    """
    Verify that spawning a persona from a manifest file sends the full manifest.

    Requires:
        - kernel provides a test harness with resolve_requests and services attributes.
        - tmp_path is a writable temporary directory.

    Ensures:
        - The spawn command exits with status 0.
        - The recorded request contains the role and the full parsed manifest dictionary.

    Raises:
        - AssertionError when the exit code, role, or manifest payload does not match.
    """
    manifest = tmp_path / "chief-of-staff.yaml"
    manifest.write_text( "role: chief_of_staff\nengine: agy\nmodel: fable-5.2-high\nmode: auto\n" )
    seen = []
    original = kernel.harness.resolve_requests
    kernel.harness.services.resolve_requests = lambda body: ( seen.append( body ), original( body ) )[ 1 ]
    code, out, err = lupin( "persona", "spawn", str( manifest ) )
    assert code == 0 and seen[ 0 ].role == "chief_of_staff" and seen[ 0 ].manifest == { "role": "chief_of_staff", "engine": "agy", "model": "fable-5.2-high", "mode": "auto" }


def test_a_refused_spawn_prints_the_sentence_and_exits_1( kernel ):
    """
    Verify that a refused persona spawn prints the refusal message and exits with code 1.

    Requires:
        - kernel is a test fixture providing a harness with reader configuration settings.

    Ensures:
        - Spawning a second implementer under a fleet cap of 1 exits with status 1.
        - Standard output is empty and standard error starts with the admission refusal message.

    Raises:
        - AssertionError when the exit code, stdout, or stderr does not match expectations.
    """
    kernel.harness.services.reader.configuration.settings = type( kernel.harness.services.reader.configuration.settings )( 1, 30, 5, False, 0.1, 1 )
    lupin( "persona", "spawn", "implementer" )
    code, out, err = lupin( "persona", "spawn", "implementer" )
    assert code == 1 and out == "" and err.startswith( "refused (admission_refused): fleet cap 1" )


def test_a_spawn_whose_child_failed_exits_1_after_the_wait( kernel ):
    """
    Verify that persona spawn exits with status 1 when provisioning fails during the wait.

    Replaces the provision service with a stub that marks the persona row closed and failed. Runs two spawn commands and checks the exit code and output.

    Requires:
        - kernel is a running test kernel fixture with a writable registry and provision service.

    Ensures:
        - The second spawn command exits with code 1 and prints "spawn failed".

    Raises:
        - AssertionError when the exit code is not 1 or the output omits "spawn failed".
    """
    async def failing( row, request ):
        """
        Record a failed spawn attempt for the persona row in the harness registry.

        Requires:
            - row exposes a persona_id attribute.

        Ensures:
            - The registry row state is set to closed.
            - The registry row spawn status is set to failed with reason engine_refused.

        Raises:
            - nothing
        """
        kernel.harness.registry.update_row( row.persona_id, { "state": "closed", "spawn": { "status": "failed", "reason": "engine_refused" } } )
    kernel.harness.services.provision = failing
    code, out, err = lupin( "persona", "spawn", "implementer", "--wait", "0" )
    time.sleep( 0.2 )
    code, out, err = lupin( "persona", "spawn", "implementer", "--wait", "1" )
    assert code == 1 and "spawn failed" in out


def test_each_invocation_sends_a_fresh_idempotency_key_and_the_retry_reuses_its_own( kernel, monkeypatch ):
    """
    Verify each CLI call uses a fresh idempotency key and retries reuse that key.

    Two invocations must record distinct idempotency keys. A single connection reset retries with the same key, while repeated resets exit with code 3.

    Requires:
        - kernel is a running test kernel fixture.
        - monkeypatch is a pytest monkeypatch fixture.

    Ensures:
        - Two spawn calls create two entries in the kernel idempotency store.
        - A single ConnectionResetError triggers one retry with the same Idempotency-Key header.
        - Consecutive ConnectionResetError failures exit with code 3 and mention "twice" on stderr.

    Raises:
        - AssertionError when idempotency key handling or retry behavior fails.
    """
    lupin( "persona", "spawn", "implementer" )
    lupin( "persona", "spawn", "implementer" )
    assert len( kernel.harness.services.idempotency ) == 2
    sent, real = [], cli.watch.UnixConnection
    class Flaky( real ):
        """
        Test double that fails the first response with `ConnectionResetError`.

        Records each request's `Idempotency-Key` header in `sent` before delegating to the parent class. Subsequent `getresponse` calls pass through normally.
        """
        calls = 0
        def request( self, method, url, body=None, headers=None, **kwargs ):
            """
            Record the Idempotency-Key header and delegate the request to the superclass.

            Requires:
                - `headers` is a mapping that implements `get`.

            Ensures:
                - Appends the `Idempotency-Key` header value to `sent`.
                - Calls `super().request` with the given arguments.

            Raises:
                - `AttributeError` when `headers` does not implement `get`.
                - Any exception raised by `super().request`.
            """
            sent.append( headers.get( "Idempotency-Key" ) )
            super().request( method, url, body=body, headers=headers, **kwargs )
        def getresponse( self ):
            """
            Fail the first response attempt and delegate subsequent calls to the superclass.

            Ensures:
                - Increments Flaky.calls on every invocation.
                - Returns the superclass response on calls after the first.

            Raises:
                - ConnectionResetError when Flaky.calls equals 1.
            """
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
    """
    Verify persona send CLI output, JSON flags, and closed-persona refusal.

    Exercises plain text output, JSON output with channel and urgent flags, and exit code 1 on refusal.

    Requires:
        - kernel provides a test harness fixture supporting add_row and delivered inspection.

    Ensures:
        - Plain send exits 0 and prints the running disposition with queued position.
        - JSON send reports running disposition and records the console channel with urgent False.
        - Sending to a closed persona exits 1 and writes a persona_closed refusal to stderr.

    Raises:
        - AssertionError when any CLI exit code, output, or delivery assertion fails.
    """
    kernel.harness.add_row( "run00000", state="idle", process_id=10 )
    kernel.harness.add_row( "gone0000", state="closed", closed_at=2.0 )
    code, out, err = lupin( "persona", "send", "run00000", "say hello" )
    assert code == 0 and out.startswith( "running  message " ) and "queued position" in out
    code, out, err = lupin( "persona", "send", "run00000", "now", "--urgent", "--channel", "console", "--json" )
    assert json.loads( out )[ "disposition" ] == "running" and kernel.harness.delivered[ -1 ][ 1 ].channel == "console" and kernel.harness.delivered[ -1 ][ 1 ].urgent is False
    code, out, err = lupin( "persona", "send", "gone0000", "hello" )
    assert code == 1 and err.startswith( "refused (persona_closed):" )


def test_list_prints_one_line_for_each_row_and_filters( kernel ):
    """
    Verify persona list output, manager filtering, subtree traversal, and JSON formatting.

    Requires:
        - kernel provides a test harness supporting add_row for persona rows.

    Ensures:
        - Unfiltered list prints one line per row with manager metadata.
        - The --manager flag returns only direct reports.
        - The --subtree flag includes transitive descendants.
        - The --json flag returns a JSON object with all three rows.

    Raises:
        - AssertionError when any output or filter assertion fails.
    """
    kernel.harness.add_row( "aaaaaaaa", role="manager", state="idle" )
    kernel.harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa", state="busy" )
    kernel.harness.add_row( "cccccccc", manager_id="bbbbbbbb" )
    code, out, err = lupin( "persona", "list" )
    assert code == 0 and [ line.split()[ 0 ] for line in out.splitlines() ] == [ "aaaaaaaa", "bbbbbbbb", "cccccccc" ] and "manager aaaaaaaa" in out.splitlines()[ 1 ]
    assert [ line.split()[ 0 ] for line in lupin( "persona", "list", "--manager", "aaaaaaaa" )[ 1 ].splitlines() ] == [ "bbbbbbbb" ]
    assert [ line.split()[ 0 ] for line in lupin( "persona", "list", "--manager", "aaaaaaaa", "--subtree" )[ 1 ].splitlines() ] == [ "bbbbbbbb", "cccccccc" ]
    assert len( json.loads( lupin( "persona", "list", "--json" )[ 1 ] )[ "rows" ] ) == 3


def test_stop_prints_the_dismissing_row_and_a_manager_with_reports_is_refused( kernel ):
    """
    Verify that stopping a manager with reports fails and stopping a report succeeds.

    Requires:
        - kernel provides a test harness fixture supporting row setup and dismissal tracking.

    Ensures:
        - Stopping a manager with active reports exits with code 1 and a refusal error.
        - Stopping a persona without reports exits with code 0 and prints a dismissing line.
        - The dismissed persona ID is recorded on the harness.

    Raises:
        - AssertionError when any CLI exit code, output, or harness state assertion fails.
    """
    kernel.harness.add_row( "aaaaaaaa", role="manager" )
    kernel.harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa" )
    code, out, err = lupin( "persona", "stop", "aaaaaaaa" )
    assert code == 1 and err.startswith( "refused (persona_has_reports):" )
    code, out, err = lupin( "persona", "stop", "bbbbbbbb" )
    assert code == 0 and "dismissing" in out and kernel.harness.dismissed == [ "bbbbbbbb" ]


def test_respin_of_a_busy_persona_prints_that_it_waits_and_now_cuts_it( kernel ):
    """
    Verify `lupin persona respin` waits for a busy turn, and `--now` cuts it.

    Requires:
        - kernel provides a test harness fixture supporting row setup and respin tracking.

    Ensures:
        - a busy persona prints `re-spin requested: <name> re-spins when its turn ends` and the command returns 0.
        - `--now` prints the `respinning` row and asks the kernel for no wait.
        - an idle persona prints the `respinning` row.
        - a missing persona id is a usage error.

    Raises:
        - AssertionError when an exit code, a line, or a recorded call differs.
    """
    kernel.harness.add_row( "bbbbbbbb", state="busy" )
    kernel.harness.add_row( "cccccccc", state="busy" )
    kernel.harness.add_row( "dddddddd", state="idle" )
    name = json.loads( lupin( "persona", "list", "--json" )[ 1 ] )[ "rows" ][ 0 ][ "name" ]
    code, out, err = lupin( "persona", "respin", "bbbbbbbb" )
    assert code == 0 and err == "" and out == f"re-spin requested: {name} re-spins when its turn ends\n"
    code, out, err = lupin( "persona", "respin", "cccccccc", "--now" )
    assert code == 0 and out.startswith( "cccccccc  respinning" ) and "waiting" not in out
    code, out, err = lupin( "persona", "respin", "dddddddd" )
    assert code == 0 and out.startswith( "dddddddd  respinning" )
    time.sleep( 0.2 )
    assert kernel.harness.respun_waiting == [ ( "bbbbbbbb", "operator" ) ] and [ persona for persona, _ in kernel.harness.respun ] == [ "bbbbbbbb", "cccccccc", "dddddddd" ]
    assert lupin( "persona", "respin" )[ 0 ] == 2


def test_status_prints_aligned_lines_or_the_raw_page( kernel ):
    """
    Verify kernel status prints aligned text lines and a JSON object with expected keys.

    Requires:
        - kernel is a test fixture exposing a harness that accepts added rows.

    Ensures:
        - `lupin kernel status` exits with code 0, starts with the sentence of a host that cannot make scopes, and aligns all values in one column.
        - Text output includes `kernel.state` ending with `ready` and a `fleet.by_state.idle` line.
        - `lupin kernel status --json` returns a JSON object with the seven expected top-level keys.

    Raises:
        - AssertionError when the command output, column alignment, or JSON keys do not match.
    """
    kernel.harness.add_row( "aaaaaaaa", state="idle" )
    code, out, err = lupin( "kernel", "status" )
    lines = out.splitlines()
    assert code == 0 and any( line.startswith( "kernel.state" ) and line.endswith( "ready" ) for line in lines ) and any( line.startswith( "fleet.by_state.idle" ) for line in lines )
    page = [ line for line in lines if line != SENTENCE ]                                                                                        # the harness's host cannot make scopes: the sentence heads the page
    assert lines[ 0 ] == SENTENCE and len( { re.match( r"\S+ +", line ).end() for line in page } ) == 1                                         # one value column
    assert set( json.loads( lupin( "kernel", "status", "--json" )[ 1 ] ) ) == { "kernel", "start", "host", "fleet", "sockets", "jobs", "engine_account" }


def test_watch_tails_the_personas_log_through_the_mapper( kernel, tmp_path, monkeypatch ):
    """
    Verify that persona watch renders session log entries and rejects unknown IDs.

    Requires:
        - kernel is a test fixture whose harness accepts added persona rows.
        - tmp_path is a writable temporary directory for the session log.
        - monkeypatch replaces the zone reading, as the CLI has no kernel settings in a test.

    Ensures:
        - persona watch exits with code 0 and prints mapped user and result text.
        - persona watch exits with code 1 when given an unknown persona ID.

    Raises:
        - AssertionError when exit codes or output text do not match expectations.
    """
    import asyncio
    log_dir = tmp_path / "log"
    async def write():
        """
        Write a sample session log with one user prompt and one result event.

        Requires:
            - log_dir exists and is writable.

        Ensures:
            - A sample SessionLog is started, populated with stdin and frame events, and closed.

        Raises:
            - nothing
        """
        log = SessionLog( log_dir, "a1b2c3d4", LogSettings( 64, 1024 ), identity={ "kernel_version": "0.1", "engine": "agy", "engine_version": "1", "model": "m" },
                          zone=ZoneInfo( "America/New_York" ) )
        await log.start()
        await log.append( "engine.stdin", { "raw": { "event": "user", "message": { "role": "user", "content": "hello there" } }, "bytes": 10, "text_at": [ "message", "content" ] } )
        await log.append( "engine.frame", { "event_kind": "result", "raw": { "event": "result", "result": { "status": "SUCCESS", "response": "hi back" } }, "bytes": 5, "text_at": [ "result", "response" ] } )
        await log.close()
    run( write() )
    kernel.harness.add_row( "a1b2c3d4", log_dir=str( log_dir ) )
    code, out, err = lupin( "persona", "watch", "a1b2c3d4", "everything", "--no-follow" )
    assert code == 0 and "hello there" in out and "hi back" in out
    assert lupin( "persona", "watch", "ffffffff", "--no-follow" )[ 0 ] == 1


def test_watch_from_a_shell_with_no_lupin_variables_shows_each_lines_own_clock( kernel, tmp_path, monkeypatch ):
    """
    Verify that persona watch reads no Lupin variable and shows each line's clock (row 268).

    Ensures:
        - with both variables unset, watch exits 0 and prints every row
        - a line written with an offset shows its own clock, and a line written with `Z` shows its clock followed by `Z`

    Raises:
        - AssertionError when the exit code or a row differs
    """
    log_dir = tmp_path / "log"
    log_dir.mkdir()
    lines   = [ { "timestamp": "2026-12-05T23:00:01.000000Z", "kind": "gate.deny", "data": { "rule": "old", "tool": "shell", "call_id": "c0" } },
                { "timestamp": "2026-12-06T21:05:26.123456-05:00", "kind": "gate.deny", "data": { "rule": "new", "tool": "shell", "call_id": "c1" } } ]
    ( log_dir / "segment-000001.jsonl" ).write_text( "".join( json.dumps( line ) + "\n" for line in lines ) )
    kernel.harness.add_row( "a1b2c3d4", log_dir=str( log_dir ) )
    monkeypatch.delenv( "LUPIN_ROOT", raising=False )
    monkeypatch.delenv( "LUPIN_CONFIG_MGR_CLI_ARGS", raising=False )
    code, out, err = lupin( "persona", "watch", "a1b2c3d4", "everything", "--no-follow" )
    assert ( code, err ) == ( 0, "" )
    assert [ row.split( " " )[ 0 ] for row in out.splitlines() ] == [ "23:00:01Z", "21:05:26" ]


def test_a_command_that_lacks_a_variable_or_setting_refuses_in_one_line( monkeypatch ):
    """
    Verify that a command lacking a variable or setting refuses in one line (row 268).

    It never ends in a traceback.

    Ensures:
        - a ConfigurationError met by any persona or kernel command prints `lupin: <its words>` on standard error and exits 1
        - a refusal of several lines is printed on one line

    Raises:
        - AssertionError when an exception escapes, or the exit code or line differ
    """
    from uhw_kernel.__main__ import StartRefused
    from uhw_kernel.config.configuration_tables import ConfigurationError
    def refuse( *arguments, **options ):
        """Raises: ConfigurationError, as for an unset variable."""
        raise ConfigurationError( "LUPIN_ROOT", "missing: the variable is required" )
    monkeypatch.setattr( cli, "call_kernel", refuse )
    for command in ( ( "kernel", "status" ), ( "persona", "list" ), ( "persona", "stop", "a1b2c3d4" ), ( "persona", "watch", "a1b2c3d4" ) ):
        assert lupin( *command ) == ( 1, "", "lupin: LUPIN_ROOT: missing: the variable is required\n" ), command
    def refuse_start():
        """Raises: StartRefused of two lines, as the start's refusal of a launch variable."""
        raise StartRefused( "LUPIN_ROOT: missing\nSet it where the kernel is launched." )
    assert lupin( "kernel", "run", kernel_runner=refuse_start ) == ( 1, "", "lupin: LUPIN_ROOT: missing Set it where the kernel is launched.\n" )


def test_an_unreachable_kernel_is_exit_3_and_one_that_is_not_ready_too( tmp_path, monkeypatch ):
    """
    Verify that an unreachable or unready kernel causes the CLI to exit with code 3.

    Requires:
        - `tmp_path` provides a writable temporary directory for test sockets.
        - `monkeypatch` isolates environment variable changes to the test.

    Ensures:
        - Querying status against a missing socket exits with code 3 and reports the kernel as not running.
        - Querying a server in the starting state exits with code 3 and reports the starting state.
        - The temporary server is stopped after the check.

    Raises:
        - AssertionError when an exit code or output stream differs from expected values.
    """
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
    """
    Verify invalid CLI invocations exit with status 2 and write usage to stderr.

    Checks missing subcommands, unknown verbs, bad option values, and extra arguments across kernel and persona commands.

    Ensures:
        - `cli.main` returns 2 for each malformed argument list.
        - Standard error starts with `lupin: ` and includes the usage text.
        - Standard output remains empty.

    Raises:
        - AssertionError when any tested invocation fails the exit code or stream checks.
    """
    for arguments in ( [], [ "kernel" ], [ "kernel", "reboot" ], [ "persona", "dance" ], [ "persona", "spawn" ], [ "persona", "send", "a1b2c3d4" ], [ "persona", "stop" ],
                       [ "persona", "list", "extra" ], [ "persona", "spawn", "implementer", "--count", "zero" ], [ "persona", "spawn", "implementer", "--wait", "90" ],
                       [ "persona", "spawn", "implementer", "--override", "nope" ], [ "persona", "send", "a", "b", "--bogus" ], [ "persona", "watch", "a", "sideways" ],
                       [ "persona", "send", "a", "b", "--channel" ], [ "kernel", "run", "now" ], [ "kernel", "status", "extra" ] ):
        out, err = io.StringIO(), io.StringIO()
        assert cli.main( arguments, out=out, err=err ) == 2, arguments
        assert err.getvalue().startswith( "lupin: " ) and "usage: lupin kernel run" in err.getvalue() and out.getvalue() == ""


def test_kernel_run_hands_over_to_the_kernels_start_and_returns_its_exit_code():
    """
    Verify that kernel run invokes the kernel runner and returns its exit code.

    Ensures:
        - cli.main with "kernel run" returns the integer produced by kernel_runner.

    Raises:
        - AssertionError when cli.main returns a value other than the runner exit code.
    """
    assert cli.main( [ "kernel", "run" ], kernel_runner=lambda: 78 ) == 78


def test_kernel_run_starts_the_kernel_with_its_service_wired_not_the_bare_start( monkeypatch ):
    """
    Verify `kernel run` dispatches to `uhw_kernel.__main__.run_service`.

    Ensures:
        - `cli.main(["kernel", "run"])` returns 0.
        - `uhw_kernel.__main__.run_service` is called once.
        - `uhw_kernel.__main__.main` is not called.

    Raises:
        - AssertionError when `cli.main` returns non-zero or invokes the wrong entry point.
    """
    from uhw_kernel import __main__ as start
    calls = []
    monkeypatch.setattr( start, "run_service", lambda: calls.append( "run_service" ) or 0 )
    monkeypatch.setattr( start, "main", lambda **kwargs: calls.append( "bare main" ) or 0 )
    assert cli.main( [ "kernel", "run" ] ) == 0 and calls == [ "run_service" ]


def test_run_service_hands_main_the_home_and_both_entry_points():
    """
    Verify run_service passes the expanded home directory and both entry points to start.

    Ensures:
        - `run_service` returns the value returned by the `start` callback.
        - `entry_points` receives the expanded user home path.
        - `start` receives `home`, `prepare`, and `serve` keyword arguments.

    Raises:
        - AssertionError when any expected call argument or return value does not match.
    """
    from uhw_kernel import __main__ as start
    seen  = {}
    homes = []
    def entry_points( home ):
        """
        Record the home argument and return the prepare and serve entry points.

        Ensures:
            - Appends `home` to `homes`.
            - Returns `("prepare", "serve")`.

        Raises:
            - nothing
        """
        homes.append( home )
        return "prepare", "serve"
    def fake_main( **kwargs ):
        """
        Record keyword arguments in the enclosing mapping and return a fixed exit code.

        Ensures:
            - `seen` is updated with all passed keyword arguments.
            - Returns `7`.

        Raises:
            - nothing
        """
        seen.update( kwargs )
        return 7
    assert start.run_service( start=fake_main, entry_points=entry_points ) == 7
    assert seen == { "home": os.path.expanduser( "~" ), "prepare": "prepare", "serve": "serve" } and homes == [ os.path.expanduser( "~" ) ]


def test_a_file_that_is_no_manifest_is_a_usage_mistake( tmp_path, monkeypatch ):
    """
    Verify that spawning a non-manifest YAML file exits with a usage error.

    Ensures:
        - `cli.main` returns exit code 2 for a YAML list without a role.
        - Error output includes "names no role".

    Raises:
        - AssertionError when the exit code is not 2 or the error message is missing.
    """
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", str( tmp_path / "nothing.sock" ) )
    broken = tmp_path / "broken.yaml"
    broken.write_text( "- just\n- a list\n" )
    out, err = io.StringIO(), io.StringIO()
    assert cli.main( [ "persona", "spawn", str( broken ) ], out=out, err=err ) == 2 and "names no role" in err.getvalue()


def test_the_client_header_names_the_command_line_and_its_contract( kernel ):
    """
    Verify CLI requests succeed on list and record the CLI operator actor on refusal.

    Requires:
        - kernel is a running test kernel fixture with a harness recording kernel events.

    Ensures:
        - Listing personas produces no api.refused records.
        - Sending to an unknown persona exits with code 1 and records persona_not_found for the cli operator actor.

    Raises:
        - AssertionError when a refusal record or exit code does not match expectations.
    """
    lupin( "persona", "list" )
    from uhw_kernel.control_api import API_VERSION
    assert [ data for kind, data in kernel.harness.kernel_records if kind == "api.refused" ] == []
    code, out, err = lupin( "persona", "send", "ffffffff", "x" )
    refused = [ data for kind, data in kernel.harness.kernel_records if kind == "api.refused" ][ 0 ]
    assert code == 1 and refused[ "actor" ] == { "kind": "operator", "name": "cli", "identity": "declared" } and refused[ "code" ] == "persona_not_found"


class ARefusal( unittest.TestCase ):
    """The one line a command prints when it lacks what it needs."""

    def test_the_line_names_what_is_missing_and_the_code_is_the_refusals( self ):
        """
        Verify the line's words and the refusal's exit code.

        Ensures:
            - the line carries the error's own words after `lupin: `, and the code is the refusal's
        """
        line, code = cli.build_refusal_line( KeyError( "LUPIN_ROOT" ) )
        self.assertEqual( ( line, code ), ( "lupin: 'LUPIN_ROOT'", cli.EXIT_REFUSED ) )
        self.assertEqual( cli.build_refusal_line( ValueError( "LUPIN_ROOT: missing: the variable is required" ) )[ 0 ], "lupin: LUPIN_ROOT: missing: the variable is required" )

    def test_the_line_is_one_line( self ):
        """
        Ensures:
            - line breaks in the error's words become single spaces
        """
        self.assertNotIn( "\n", cli.build_refusal_line( ValueError( "first\nsecond\n  third" ) )[ 0 ] )
        self.assertEqual( cli.build_refusal_line( ValueError( "first\nsecond" ) )[ 0 ], "lupin: first second" )

    def test_an_error_with_no_words_is_named_by_its_class( self ):
        """
        Ensures:
            - an error with no words is named by its class
        """
        self.assertEqual( cli.build_refusal_line( RuntimeError() )[ 0 ], "lupin: RuntimeError" )


@pytest.mark.parametrize( "pressure, shown", [
    ( { "status": "ok",      "reason": None },               "pressure ok" ),
    ( { "status": "unknown", "reason": "no_usage" },         "pressure unknown: no turn has reported usage yet" ),
    ( { "status": "unknown", "reason": "model_unreported" }, "pressure unknown: the engine has not named its model yet (on AGY, at its first tool call)" ),
    ( { "status": "unknown", "reason": "window_unknown" },   "pressure unknown: no context window is on file for this model" ),
] )
def test_row_337_the_list_shows_the_pressure_status_and_why_it_is_unknown( pressure, shown ):
    """Ensures: the list line ends with the status, an unknown one with its sentence."""
    row = { "persona_id": "aaaaaaaa", "state": "idle", "role": "implementer", "engine": "agy", "model": "m", "manager_id": None, "pressure": pressure }
    assert cli.format_row( row ).endswith( f"manager -  {shown}" )
