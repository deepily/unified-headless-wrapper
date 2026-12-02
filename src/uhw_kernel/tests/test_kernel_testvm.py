"""Kernel-2's own line and Pressure-6 on the test VM: the real kernel, started by `lupin kernel run`, driven only through the command line.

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
from uhw_kernel.config.configuration_tables import load_context_windows
from uhw_kernel.context_window_lookup import find_context_window
from uhw_kernel.session import compute_occupancy
from uhw_kernel.tests.test_testvm import REAL_ENVIRONMENT, start_on_the_real_files
from uhw_kernel.__main__ import KNOWN_ENGINES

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


def find_last_usage( records ):
    """Ensures: the `usage` dictionary of the newest `engine.frame` that carries a usage event, or None."""
    last = None
    for kind, data in records:
        if kind != "engine.frame": continue
        for event in adapter.parse_frame( data[ "raw" ] ):
            if event.kind == "usage": last = event.raw
    return last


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


def test_pressure_6_after_a_turn_the_rows_pressure_is_the_last_usage_record( kernel ):
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        assert row[ "state" ] == "idle", row
        code, _, err = run_command( "persona", "send", persona_id, "Reply with the single word ready, and do nothing else.", "--json" )
        assert code == 0, err
        deadline = time.monotonic() + TURN_SECONDS
        usage    = None
        while time.monotonic() < deadline:
            code, out, _ = run_command( "persona", "list", "--json" )
            current      = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == persona_id ][ 0 ]
            usage        = find_last_usage( read_records( current[ "log_dir" ] or KERNEL_HOME / "personas" / persona_id / "log" ) )
            if usage is not None and current[ "state" ] == "idle" and current[ "last_turn_at" ]: break
            time.sleep( 1 )
        assert usage is not None, "no usage record arrived within the turn"
        state   = start_on_the_real_files()
        window  = find_context_window( load_context_windows( state.pairs, KNOWN_ENGINES ), current[ "engine" ], current[ "reported_model" ] )
        assert window is not None, f"no context window for {current[ 'engine' ]} {current[ 'reported_model' ]}"
        assert current[ "pressure" ][ "ratio" ] == pytest.approx( compute_occupancy( usage ) / window.ceiling_tokens )
        assert current[ "pressure" ][ "status" ] in ( "ok", "notice", "over_budget" )
    finally:
        stop_persona( persona_id )
