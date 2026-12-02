"""Kernel-2's own line and Pressure-6's phase 3 clause on the test VM: the real kernel, started by `lupin kernel run`, driven only through the command line.

Marked `testvm`: deselected by default (`-m "not testvm"`), run only on the manager's word, with `agy` signed in and port 8000 serving.
Both tests start the kernel on lupin's real settings, so both fail, never skip, until planning's row 190 is deployed (the same check as
`test_testvm.py`). The kernel runs in the test account's own home, `~/.lupin/kernel`, as on the host it is built for; a kernel that
already answers there is refused first, so the test never fights a running one. Nothing here writes under lupin's checkout. No GPU is touched.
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
from uhw_kernel.tests.test_testvm import REAL_ENVIRONMENT, start_on_the_real_files

pytestmark = pytest.mark.testvm

FIXTURE        = Path( __file__ ).parent / "fixtures" / "chief-of-staff.yaml"
SOURCE_ROOT    = str( Path( __file__ ).resolve().parents[ 2 ] )
KERNEL_HOME    = Path( os.path.expanduser( "~" ) ) / ".lupin" / "kernel"
START_SECONDS  = 60
TURN_SECONDS   = 180


def run_command( *arguments ):
    """Ensures: ( exit code, standard output, standard error ) of `lupin <arguments>`, run in this process against the kernel's socket."""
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
def kernel():
    """
    Ensures:
        - fails until row 190 is deployed; fails when a kernel already answers on the socket
        - yields the running `lupin kernel run` process once `lupin kernel status` answers, and stops it with SIGTERM afterwards
    """
    start_on_the_real_files()
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    environment.update( REAL_ENVIRONMENT, PYTHONPATH=SOURCE_ROOT )
    process  = subprocess.Popen( [ sys.executable, "-c", "import sys; from uhw_kernel.cli import main; sys.exit( main( [ 'kernel', 'run' ] ) )" ],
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


def spawn_the_chief_of_staff():
    """Ensures: the row of the chief of staff spawned with `lupin persona spawn <fixture> --wait 60 --json`, once it is idle or failed."""
    code, out, err = run_command( "persona", "spawn", str( FIXTURE ), "--wait", "60", "--json" )
    assert code == 0, err
    rows = json.loads( out )[ "rows" ]
    assert len( rows ) == 1
    return rows[ 0 ]


def stop_persona( persona_id ):
    code, _, err = run_command( "persona", "stop", persona_id, "--json" )
    assert code == 0, err


def test_kernel_2_lupin_persona_spawn_of_the_chief_of_staff_leaves_an_idle_row_with_an_eight_hex_id_its_files_and_its_engine_logged( kernel ):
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
    """Ensures: every record of the log folder as its whole envelope ( `kind`, `turn_id`, `data`, ... ), oldest first."""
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


def test_pressure_6_in_phase_3_a_turn_that_calls_no_tool_leaves_the_pressure_unknown_and_writes_one_pressure_unmeasured( kernel ):
    """
    The phase 3 clause of Pressure-6 (context exhaustion spec, amendment of 2026-12-02, row 206): AGY names its model only around a
    tool call, so before phase 5's shim the row stays unmeasured. The turn asks for one word and calls no tool.

    Ensures:
        - after the spawn the row's `pressure` is `{ ratio: null, status: unknown }` and `reported_model` is null
        - after the turn a `usage` record is in the persona's log, `pressure` and `reported_model` are as they were, and the log
          holds exactly one `pressure.unmeasured`, carrying the id of the turn whose frame carried the usage
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        assert row[ "state" ] == "idle", row
        assert row[ "pressure" ][ "ratio" ] is None and row[ "pressure" ][ "status" ] == "unknown", row[ "pressure" ]
        assert row[ "reported_model" ] is None, row[ "reported_model" ]
        code, _, err = run_command( "persona", "send", persona_id, "Reply with the single word ready, and do nothing else.", "--json" )
        assert code == 0, err
        log_directory = row[ "log_dir" ] or KERNEL_HOME / "personas" / persona_id / "log"
        deadline      = time.monotonic() + TURN_SECONDS
        envelopes     = []
        while time.monotonic() < deadline:
            code, out, _ = run_command( "persona", "list", "--json" )
            current      = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == persona_id ][ 0 ]
            envelopes    = read_envelopes( log_directory )
            unmeasured   = [ envelope for envelope in envelopes if envelope[ "kind" ] == "pressure.unmeasured" ]
            if find_usage_turn_ids( envelopes ) and unmeasured and current[ "state" ] == "idle" and current[ "last_turn_at" ]: break
            time.sleep( 1 )
        usage_turns = find_usage_turn_ids( envelopes )
        assert usage_turns, "no usage record arrived within the turn"
        assert ( current[ "pressure" ][ "ratio" ], current[ "pressure" ][ "status" ] ) == ( None, "unknown" ), current[ "pressure" ]   # `measured_at` is refreshed per usage event (spec, Section 5)
        assert current[ "reported_model" ] == row[ "reported_model" ], current[ "reported_model" ]
        tool_calls = [ envelope for envelope in envelopes if envelope[ "kind" ] == "engine.frame"
                       and any( event.kind == "tool_start" for event in adapter.parse_frame( envelope[ "data" ][ "raw" ] ) ) ]
        assert tool_calls == [], "the turn called a tool: the phase 3 clause needs a turn that calls none"
        unmeasured = [ envelope for envelope in envelopes if envelope[ "kind" ] == "pressure.unmeasured" ]
        assert len( unmeasured ) == 1, unmeasured
        assert unmeasured[ 0 ][ "data" ][ "turn_id" ] == usage_turns[ -1 ], ( unmeasured[ 0 ], usage_turns )
    finally:
        stop_persona( persona_id )
