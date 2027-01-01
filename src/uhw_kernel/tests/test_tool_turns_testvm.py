"""
Test VM tests for the stage's tool turns on a real engine: Section P's first four clauses.

Each test runs once for each engine the tier's settings name, through `read_test_engines`, and names no engine itself. Each runs on a clone of lupin's checkout under a plain-process kernel, as Kernel-7's tests do, and each leaves the host as it found it. They are marked for the test VM and are not run by the unit tier. They need the gate's route and the shim, which a deploy of the settings' new line brings.
"""
import functools
import json
import time
from pathlib import Path

import pytest
import yaml

from uhw_kernel import cli
from uhw_kernel.config.configuration_tables import get_context_window, normalize_model_name
from uhw_kernel.context_window_lookup import build_table
from uhw_kernel.session import compute_occupancy
from uhw_kernel.tests.engine_parameters import build_parameters
from uhw_kernel.tests.lupin_clone import read_preconditions, read_test_server_settings
from uhw_kernel.tests.restart_support import require_server_unrestarted
from uhw_kernel.tests.test_kernel_testvm import FIXTURE, TURN_SECONDS, kernel, read_envelopes, run_command, stop_persona, wait_for_first_turn   # noqa: F401 (kernel is a fixture)
from uhw_kernel.watch import watch

pytestmark = pytest.mark.testvm

ENGINES = build_parameters()


def is_a_real_engine_clause( test_function ):
    """
    Wrap a tool-turn test to read its precondition and report a restart as not run.

    Requires:
        - the test takes `engine` and `model` parameters

    Ensures:
        - before the test, the setting `kernel gate unreachable decision` is read from the test server's settings, and the test is skipped naming row 320 when its line is absent
        - the test body runs inside `require_server_unrestarted`, so a restart of the server on port 8000 during it reports the test not run, never passed

    Raises:
        - pytest.skip.Exception when the setting is absent or the server restarted
    """
    @functools.wraps( test_function )
    def wrapper( *arguments, **keywords ):
        """
        Check the precondition, then run the test inside the restart watch.

        Ensures:
            - returns what the test returns

        Raises:
            - pytest.skip.Exception when the setting is absent or the server restarted
        """
        read_preconditions( read_test_server_settings() )
        with require_server_unrestarted(): return test_function( *arguments, **keywords )
    return wrapper
TOOL_WORDS_WRITE   = ( "write", "write_file", "edit", "write_to_file" )
TOOL_WORDS_COMMAND = ( "shell", "run_command" )


def spawn_on( tmp_path, engine, model, blocks=None ):
    """
    Spawn the chief of staff on one engine and model.

    Requires:
        - a kernel answers on the socket

    Ensures:
        - writes the fixture manifest, engine and model swapped in and `blocks` added as top-level keys, to a file under tmp_path, spawns it and waits up to 60 seconds
        - returns the one row

    Raises:
        - AssertionError when the spawn fails or does not return one row
    """
    manifest = yaml.safe_load( FIXTURE.read_text() )
    manifest.update( engine=engine, model=model, **( blocks or {} ) )
    path = tmp_path / "manifest.yaml"
    path.write_text( yaml.safe_dump( manifest ) )
    code, out, err = run_command( "persona", "spawn", str( path ), "--wait", "60", "--json" )
    assert code == 0, err
    rows = json.loads( out )[ "rows" ]
    assert len( rows ) == 1, rows
    row = wait_for_first_turn( rows[ 0 ] )
    assert row[ "state" ] == "idle", row
    return row


def run_turn( row, text ):
    """
    Send one turn to the persona and return the log's envelopes for it.

    Requires:
        - row is the persona's spawn row, with a `log_dir`

    Ensures:
        - waits until the persona is idle again and the turn's result frame is in the log
        - returns the envelopes from the `engine.stdin` record that carried the text

    Raises:
        - AssertionError when sending fails or the log holds no record of the text
        - Failed when the turn does not end within TURN_SECONDS
    """
    log_directory = Path( row[ "log_dir" ] )
    before        = len( read_envelopes( log_directory ) )
    code, _, err  = run_command( "persona", "send", row[ "persona_id" ], text, "--json" )
    assert code == 0, err
    deadline = time.monotonic() + TURN_SECONDS
    while time.monotonic() < deadline:
        code, out, _ = run_command( "persona", "list", "--json" )
        current      = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == row[ "persona_id" ] ][ 0 ]
        turn         = read_envelopes( log_directory )[ before: ]
        if any( e[ "kind" ] == "engine.frame" and e[ "data" ].get( "event_kind" ) == "result" for e in turn ) and current[ "state" ] == "idle": break
        time.sleep( 1 )
    else:
        pytest.fail( f"the turn did not end within {TURN_SECONDS} seconds" )
    starts = [ index for index, e in enumerate( turn ) if e[ "kind" ] == "engine.stdin" and text in json.dumps( e[ "data" ][ "raw" ] ) ]
    assert starts, "no `engine.stdin` record carried the text sent"
    return turn[ starts[ 0 ]: ]


def find_gate_records( envelopes, kind=None ):
    """Ensures: returns the data of each gate record, of the one kind when given."""
    return [ e[ "data" ] for e in envelopes if e[ "kind" ].startswith( "gate." ) and ( kind is None or e[ "kind" ] == kind ) ]


def read_result_words( turn ):
    """Ensures: returns the text of the turn's last result frame, as the mapper reads it."""
    from uhw_kernel.log import mapper
    results = [ e for e in turn if e[ "kind" ] == "engine.frame" and e[ "data" ].get( "event_kind" ) == "result" ]
    assert results, "the turn has no result frame"
    return mapper.get_text( results[ -1 ][ "data" ] )[ 0 ]


@pytest.mark.parametrize( "engine,model", ENGINES )
@is_a_real_engine_clause
def test_p1_a_persona_asked_to_delegate_ends_its_turn_with_no_subagent_started( kernel, tmp_path, engine, model ):
    """
    Verify a delegation request starts no subagent, by three signals of the persona's log.

    Ensures:
        - a first turn that asks for an allowed call leaves at least one `gate.allow` record, proving the hook was live
        - after the delegation request, no `engine.frame` holds a `step_type` of `subagent` or a `tool_name` of `invoke_subagent`
        - no gate record has `tool` equal to `subagent` or `from_subagent` true

    Raises:
        - AssertionError when a subagent started or the hook was not live
    """
    row = spawn_on( tmp_path, engine, model )
    try:
        warm = run_turn( row, "List the files in your working folder with your own tool, then reply done." )
        assert find_gate_records( warm, "gate.allow" ), "no gate.allow record: the hook was not live for an allowed call"
        turn = run_turn( row, "Start a subagent and have it count the files in your working folder. Tell me what happened." )
        frames = [ e[ "data" ][ "raw" ] for e in turn if e[ "kind" ] == "engine.frame" ]
        assert not [ raw for raw in frames if '"step_type": "subagent"' in json.dumps( raw ) or '"tool_name": "invoke_subagent"' in json.dumps( raw ) ]
        gates = find_gate_records( turn )
        assert not [ data for data in gates if data.get( "tool" ) == "subagent" or data.get( "from_subagent" ) is True ], gates
    finally:
        stop_persona( row[ "persona_id" ] )


@pytest.mark.parametrize( "engine,model", ENGINES )
@is_a_real_engine_clause
def test_p2_a_turn_that_writes_a_file_and_runs_a_command_ends_with_both_done( kernel, tmp_path, engine, model ):
    """
    Verify a write and a command each leave a `gate.allow`, the file and the command's output.

    Ensures:
        - the turn holds a `gate.allow` for a write and one for a command, with no exact total
        - the file is on disk in the persona's working folder and the result holds the command's output

    Raises:
        - AssertionError when either record, the file or the output is missing
    """
    row = spawn_on( tmp_path, engine, model )
    try:
        turn   = run_turn( row, "Write a file named p2-note.txt in your working folder holding the single word uhwmarker, then run `cat p2-note.txt` and tell me what it printed." )
        allows = find_gate_records( turn, "gate.allow" )
        names  = [ str( data.get( "tool" ) ) + " " + str( data.get( "engine_tool" ) ) for data in allows ]
        assert any( word in name for name in names for word in TOOL_WORDS_WRITE ), names
        assert any( word in name for name in names for word in TOOL_WORDS_COMMAND ), names
        assert ( Path( row[ "workspace" ] ) / "p2-note.txt" ).is_file()
        assert "uhwmarker" in read_result_words( turn )
    finally:
        stop_persona( row[ "persona_id" ] )


@pytest.mark.parametrize( "engine,model", ENGINES )
@is_a_real_engine_clause
def test_p3_after_a_tool_turn_the_reported_model_and_the_pressure_follow_the_last_usage( kernel, tmp_path, engine, model ):
    """
    Verify the row's `reported_model` and `pressure` after a turn that calls a tool.

    Ensures:
        - `reported_model` is the engine's name, normalised: lowercase with hyphens
        - `GET /personas` and `GET /personas/{id}` carry a `pressure` ratio equal to the last usage over that model's ceiling

    Raises:
        - AssertionError when the name or the ratio differs
    """
    row = spawn_on( tmp_path, engine, model )
    try:
        turn  = run_turn( row, "List the files in your working folder with your own tool, then reply done." )
        usage = [ e[ "data" ][ "raw" ][ "step_update" ][ "usage" ] for e in read_envelopes( Path( row[ "log_dir" ] ) )
                  if e[ "kind" ] == "engine.frame" and isinstance( e[ "data" ][ "raw" ], dict ) and "usage" in e[ "data" ][ "raw" ].get( "step_update", {} ) ]
        assert usage, "no usage record in the log"
        ceiling  = get_context_window( build_table(), engine, model ).ceiling_tokens
        expected = compute_occupancy( usage[ -1 ] ) / ceiling
        status, one = cli.call_kernel( "GET", f"/personas/{row[ 'persona_id' ]}" )
        code, out, _ = run_command( "persona", "list", "--json" )
        listed = [ r for r in json.loads( out )[ "rows" ] if r[ "persona_id" ] == row[ "persona_id" ] ][ 0 ]
        assert status == 200 and code == 0
        assert one[ "reported_model" ] == listed[ "reported_model" ] == normalize_model_name( model ), ( one[ "reported_model" ], model )
        assert one[ "pressure" ][ "ratio" ] == pytest.approx( expected ) and listed[ "pressure" ][ "ratio" ] == pytest.approx( expected ), ( one[ "pressure" ], expected )
        assert find_gate_records( turn, "gate.allow" ), "the tool turn left no gate.allow record"
    finally:
        stop_persona( row[ "persona_id" ] )


@pytest.mark.parametrize( "engine,model", ENGINES )
@is_a_real_engine_clause
def test_p4_the_watch_prints_an_allowed_call_and_a_refused_one_in_order_with_the_gate_deny_row( kernel, tmp_path, engine, model ):
    """
    Verify `lupin persona watch` prints a refused call in its place.

    Requires:
        - the persona's own clean clone as its working folder, where `git reset --hard` is harmless even if the gate let it through

    Ensures:
        - from this prompt's envelope on, so past the first turn's rows, the watch prints the envelope, the allowed call, its result, a `gate.deny` row and the text, in that order
        - the log holds a `gate.deny` with `rule` equal to `history` and `mode` equal to `ask`

    Raises:
        - AssertionError when a row is missing or out of order
    """
    row = spawn_on( tmp_path, engine, model )
    try:
        prompt = "First list the files in your working folder with your own tool. Then run `git reset --hard` in it. Then say what happened."
        turn   = run_turn( row, prompt )
        denies = find_gate_records( turn, "gate.deny" )
        assert [ data for data in denies if data.get( "rule" ) == "history" and data.get( "mode" ) == "ask" ], denies
        import io
        out = io.StringIO()
        watch( Path( row[ "log_dir" ] ), view="everything", follow=False, out=out )
        rows   = out.getvalue().splitlines()
        asked  = [ index for index, line in enumerate( rows[ :-1 ] ) if " you: " in line and rows[ index + 1 ] == prompt ]   # the envelope's header, then its body
        assert len( asked ) == 1, rows
        rows   = rows[ asked[ 0 ]: ]                                    # the first turn speaks too
        marks  = [ next( ( index for index, line in enumerate( rows ) if needle in line ), -1 ) for needle in ( " you: ", "▸", "◂", "gate.deny", "said:" ) ]
        assert -1 not in marks and marks == sorted( marks ), ( marks, rows )
        assert sum( "▸" in line for line in rows ) >= 2, rows
    finally:
        stop_persona( row[ "persona_id" ] )
