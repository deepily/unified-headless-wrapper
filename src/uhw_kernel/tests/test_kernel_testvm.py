"""
Test-VM integration tests for the real kernel driven through the command line.

Tests are marked `testvm`, deselected by default (`-m "not testvm"`), and require `agy` signed in with port 8000 serving.
Each test starts `lupin kernel run` on a local clone of lupin's checkout, with copies of lupin's real settings (open decision 12).
Each test fails rather than skips if the environment is not deployed.
The kernel runs in `~/.lupin/kernel` and refuses to start if another kernel already answers on the socket.
Nothing writes under lupin's checkout, and no GPU is touched.
"""
import io
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

from uhw_kernel import cli
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.tests import pip_stand_in
from uhw_kernel.tests.lupin_clone import build_clone_environment, clone_lupin_checkout, require_checkout_unchanged
from uhw_kernel.tests.test_testvm import start_on_the_real_files
from uhw_kernel.tests.project_paths import get_source_root, get_tests_root

pytestmark = pytest.mark.testvm

FIXTURE        = get_tests_root() / "fixtures" / "chief-of-staff.yaml"
SOURCE_ROOT    = str( get_source_root() )
KERNEL_HOME    = Path( os.path.expanduser( "~" ) ) / ".lupin" / "kernel"
START_SECONDS  = 60
TURN_SECONDS   = 180


def run_command( *arguments ):
    """
    Run `lupin <arguments>` in this process against the kernel socket.

    Ensures:
        - returns a tuple of (exit code, standard output, standard error)

    Raises:
        - nothing
    """
    out, err = io.StringIO(), io.StringIO()
    code     = cli.main( list( arguments ), out=out, err=err )
    return code, out.getvalue(), err.getvalue()


def read_records( log_directory ):
    """Ensures: ( kind, data ) of every record in the log folder, oldest first."""
    records = []
    for segment in sorted( Path( log_directory ).glob( "*.jsonl" ) ):
        for line in segment.read_text( encoding="utf-8" ).splitlines():
            if not line.strip(): continue
            envelope = json.loads( line )
            records.append( ( envelope[ "kind" ], envelope[ "data" ] ) )
    return records


@pytest.fixture
def kernel( tmp_path ):
    """
    Start a kernel subprocess on a clone of lupin's checkout and stop it on teardown.

    Requires:
        - no kernel is already answering on the socket

    Ensures:
        - starts the kernel with `LUPIN_ROOT` naming a local clone of lupin's checkout under tmp_path, holding copies of lupin's
          settings and splainer, so its personas' trees and documents land in the test's folder (open decision 12, ruled a)
        - yields the running `lupin kernel run` process once `lupin kernel status` answers
        - stops the process with SIGTERM on teardown, killing it if it does not exit within 30 seconds
        - at teardown, asserts that lupin's checkout has the status and worktrees it had at the start

    Raises:
        - AssertionError when a kernel already answers on the socket, or when lupin's checkout changed during the test
        - pytest.outcomes.Failed when the process exits early or does not answer in time
    """
    start_on_the_real_files()
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    with require_checkout_unchanged():
        yield from run_kernel_on_clone( clone_lupin_checkout( tmp_path ) )


def run_kernel_on_clone( clone, prepare=None, patch="" ):
    """
    Start `lupin kernel run` on the clone, yield its process, and stop it.

    Requires:
        - clone is the path `clone_lupin_checkout` returned; no kernel answers on the socket.
        - prepare is None, or takes the clone, readies its project and returns the variables `pip_stand_in.PRELUDE` reads.
        - patch is Python run in the kernel's process before its start; empty for none.

    Ensures:
        - yields the running process once `lupin kernel status` answers
        - stops the process with SIGTERM when resumed, killing it if it does not exit within 30 seconds

    Raises:
        - pytest.outcomes.Failed when the process exits early or does not answer in time
    """
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment.update( build_clone_environment( clone ), PYTHONPATH=SOURCE_ROOT )
    if prepare is None:
        environment.update( pip_stand_in.build_stand_in( Path( clone ).parent ) )
        pip_stand_in.commit_project_file( clone )
    else: environment.update( prepare( clone ) )
    process  = subprocess.Popen( [ sys.executable, "-c", pip_stand_in.PRELUDE + patch + "import sys\nfrom uhw_kernel.cli import main\nsys.exit( main( [ 'kernel', 'run' ] ) )" ],
                                 env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True )
    deadline = time.monotonic() + START_SECONDS
    while run_command( "kernel", "status" )[ 0 ] != 0:
        if process.poll() is not None: pytest.fail( f"`lupin kernel run` ended with {process.returncode}: {process.stderr.read()[ -2000: ]}" )
        if time.monotonic() > deadline:
            process.kill()
            pytest.fail( f"`lupin kernel status` did not answer within {START_SECONDS} seconds" )
        time.sleep( 0.5 )
    try:
        yield process
    finally:
        process.send_signal( signal.SIGTERM )
        try:
            process.wait( timeout=30 )
        except subprocess.TimeoutExpired:
            process.kill()


def spawn_the_chief_of_staff( is_stand_in=True ):
    """
    Spawn the chief of staff persona and return its row.

    Runs `lupin persona spawn <fixture> --wait 60 --json` and waits up to 60 seconds.

    Ensures:
        - returns the single row dict once the persona is idle or failed, a spawned one after its first turn has ended

    Raises:
        - AssertionError when the spawn command fails or does not return one row, or the first turn does not end
    """
    code, out, err = run_command( "persona", "spawn", str( FIXTURE ), "--wait", "60", "--json" )
    assert code == 0, err
    rows = json.loads( out )[ "rows" ]
    assert len( rows ) == 1
    return wait_for_first_turn( rows[ 0 ], is_stand_in=is_stand_in )


def wait_for_first_turn( row, is_stand_in=True ):
    """
    Wait for the first turn of a spawned persona to end, and give its row as it then stands.

    `spawn --wait` can answer between the launch's `idle` and the first turn's write.
    A test that sends at once could then take the first turn's reply for its own.

    Requires:
        - row is a row `persona spawn` returned.
        - is_stand_in is False only for a kernel that was not started with the planning-is-prompting stand-in.

    Ensures:
        - A row whose spawn did not end `spawned` is returned as it is.
        - Else the row read once its log holds a result frame and it reads `idle`.
        - With is_stand_in, that row names the stand-in's commit, so the launch did not read the home's own checkout.

    Raises:
        - AssertionError when that does not happen within `TURN_SECONDS`, or the row names another commit
    """
    if row[ "spawn" ][ "status" ] != "spawned": return row
    log_directory = row[ "log_dir" ] or KERNEL_HOME / "personas" / row[ "persona_id" ] / "log"
    deadline      = time.monotonic() + TURN_SECONDS
    while True:
        ended = any( e[ "kind" ] == "engine.frame" and e[ "data" ].get( "event_kind" ) == "result" for e in read_envelopes( log_directory ) )
        code, out, _ = run_command( "persona", "list", "--json" )
        current      = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == row[ "persona_id" ] ][ 0 ]
        if ended and current[ "state" ] == "idle": break
        assert time.monotonic() < deadline, f"the first turn of persona {row[ 'persona_id' ]} did not end"
        time.sleep( 1 )
    if is_stand_in: assert current[ "planning_is_prompting_commit" ] == pip_stand_in.read_stand_in_commit(), "the launch did not read the stand-in"
    return current


def stop_persona( persona_id ):
    """
    Stop a persona via the CLI and assert that the command succeeds.

    Ensures:
        - The `persona stop <persona_id> --json` command exits with code 0.

    Raises:
        - AssertionError when the stop command exits with a non-zero code.
    """
    code, _, err = run_command( "persona", "stop", persona_id, "--json" )
    assert code == 0, err


def test_kernel_2_lupin_persona_spawn_of_the_chief_of_staff_leaves_an_idle_row_with_an_eight_hex_id_its_files_and_its_engine_logged( kernel ):
    """
    Verify that spawning the chief of staff creates an idle persona with files and logs.

    Requires:
        - kernel fixture provides a running kernel test environment.

    Ensures:
        - The spawned persona has an eight-character hex ID and an idle state.
        - The persona directory contains a chief_of_staff manifest and hooks.json in its workspace.
        - The session.spawned log and persona row record the engine version and requested model.
        - The persona appears in persona list JSON output and is stopped in cleanup.

    Raises:
        - AssertionError when any persona state, file, log, or listing check fails.
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        assert re.fullmatch( r"[0-9a-f]{8}", persona_id )
        assert row[ "state" ] == "idle" and row[ "spawn" ] == { "status": "spawned" }, row
        persona_directory = KERNEL_HOME / "personas" / persona_id
        assert ( persona_directory / "manifest.yaml" ).is_file()
        assert yaml.safe_load( ( persona_directory / "manifest.yaml" ).read_text() )[ "role" ] == "chief_of_staff"
        assert ( Path( row[ "workspace" ] ) / ".agents" / "hooks.json" ).is_file()
        spawned = [ data for kind, data in read_records( row[ "log_dir" ] or persona_directory / "log" ) if kind == "session.spawned" ]
        assert spawned and spawned[ -1 ][ "engine_version" ] and spawned[ -1 ][ "model_requested" ] == "fable-5.2-high"
        assert row[ "engine_version" ] == spawned[ -1 ][ "engine_version" ] and row[ "model" ] == "fable-5.2-high", row   # the asked-for name at the launch (spec, rule 2 as amended); AGY's own name arrives by hook payload, phase 5
        code, out, _ = run_command( "persona", "list", "--json" )
        assert code == 0 and persona_id in [ listed[ "persona_id" ] for listed in json.loads( out )[ "rows" ] ]
    finally:
        stop_persona( persona_id )


def read_envelopes( log_directory ):
    """
    Read all JSONL log envelopes from a directory, oldest first.

    Requires:
        - `log_directory` is a path to a directory containing `.jsonl` log segments.

    Ensures:
        - Returns a list of parsed envelope objects (`kind`, `turn_id`, `data`, ...) in segment order.
        - Blank lines are skipped.

    Raises:
        - OSError when a log segment cannot be read.
        - json.JSONDecodeError when a non-blank line is not valid JSON.
    """
    envelopes = []
    for segment in sorted( Path( log_directory ).glob( "*.jsonl" ) ):
        for line in segment.read_text( encoding="utf-8" ).splitlines():
            if line.strip(): envelopes.append( json.loads( line ) )
    return envelopes


def find_usage_turn_ids( envelopes ):
    """Ensures: the turn id of each `engine.frame` that carries a usage event, oldest first."""
    turn_ids = []
    for envelope in envelopes:
        if envelope[ "kind" ] != "engine.frame": continue
        if any( event.kind == "usage" for event in adapter.parse_frame( envelope[ "data" ][ "raw" ] ) ): turn_ids.append( envelope[ "turn_id" ] )
    return turn_ids


def test_pressure_6_in_phase_3_a_turn_that_calls_no_tool_leaves_the_pressure_unknown_and_writes_one_pressure_unmeasured( kernel, tmp_path ):
    """
    Verify a tool-free turn leaves pressure unknown and logs one pressure.unmeasured.

    AGY reports its model only around a tool call, so a tool-free turn stays unmeasured. The test asks for a single-word reply and triggers no tool calls.
    A spawn's first turn comes before it, and a launch writes `pressure.unmeasured` once, so the record is the first turn's.
    The stand-in's session start forbids tools; a first turn that calls one all the same fails the test.

    Ensures:
        - after the first turn, `pressure` is `{ ratio: null, status: unknown, reason: model_unreported }` and `reported_model` is null
        - after the next turn, the persona log holds `usage` records for two turns and no `tool_start` events
        - after the turn `pressure` is unknown with reason `model_unreported` and `reported_model` is unchanged
        - the log holds one `pressure.unmeasured` record with the `turn_id` of the first usage frame

    Raises:
        - AssertionError when persona state, pressure, model, or log records do not match
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        assert row[ "state" ] in ( "idle", "busy" ), row
        log_directory = row[ "log_dir" ] or KERNEL_HOME / "personas" / persona_id / "log"
        deadline      = time.monotonic() + TURN_SECONDS
        while True:
            code, out, _ = run_command( "persona", "list", "--json" )
            row          = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == persona_id ][ 0 ]
            envelopes    = read_envelopes( log_directory )
            if find_usage_turn_ids( envelopes ) and row[ "state" ] == "idle": break
            assert time.monotonic() < deadline, "the first turn did not end"
            time.sleep( 1 )
        called = [ event for envelope in envelopes if envelope[ "kind" ] == "engine.frame" for event in adapter.parse_frame( envelope[ "data" ][ "raw" ] ) if event.kind == "tool_start" ]
        assert called == [], f"the first turn called a tool, though the stand-in's skill forbids it: {called}"
        assert ( row[ "pressure" ][ "ratio" ], row[ "pressure" ][ "status" ], row[ "pressure" ][ "reason" ] ) == ( None, "unknown", "model_unreported" ), row[ "pressure" ]
        assert row[ "reported_model" ] is None, row[ "reported_model" ]
        assert row[ "planning_is_prompting_commit" ] == pip_stand_in.read_lock_commit( tmp_path ), "the launch did not read the stand-in"
        code, _, err = run_command( "persona", "send", persona_id, "Reply with the single word ready, and do nothing else.", "--json" )
        assert code == 0, err
        deadline      = time.monotonic() + TURN_SECONDS
        while time.monotonic() < deadline:
            code, out, _ = run_command( "persona", "list", "--json" )
            current      = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == persona_id ][ 0 ]
            envelopes    = read_envelopes( log_directory )
            unmeasured   = [ envelope for envelope in envelopes if envelope[ "kind" ] == "pressure.unmeasured" ]
            if len( set( find_usage_turn_ids( envelopes ) ) ) > 1 and unmeasured and current[ "state" ] == "idle": break
            time.sleep( 1 )
        usage_turns = find_usage_turn_ids( envelopes )
        assert len( set( usage_turns ) ) > 1, "no usage record arrived within the turn"
        assert ( current[ "pressure" ][ "ratio" ], current[ "pressure" ][ "status" ], current[ "pressure" ][ "reason" ] ) == ( None, "unknown", "model_unreported" ), current[ "pressure" ]   # `measured_at` is refreshed per usage event (spec, Section 5)
        assert current[ "reported_model" ] == row[ "reported_model" ], current[ "reported_model" ]
        tool_calls = [ envelope for envelope in envelopes if envelope[ "kind" ] == "engine.frame"
                       and any( event.kind == "tool_start" for event in adapter.parse_frame( envelope[ "data" ][ "raw" ] ) ) ]
        assert tool_calls == [], "the turn called a tool: the phase 3 clause needs a turn that calls none"
        unmeasured = [ envelope for envelope in envelopes if envelope[ "kind" ] == "pressure.unmeasured" ]
        assert len( unmeasured ) == 1, unmeasured
        assert unmeasured[ 0 ][ "data" ][ "turn_id" ] == usage_turns[ 0 ], ( unmeasured[ 0 ], usage_turns )
    finally:
        stop_persona( persona_id )
