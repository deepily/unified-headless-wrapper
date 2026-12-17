"""
Tests of what the scripted engine and its harness gain for the vetting trial.

Each addition has a test of its own, nine in all.
They are a version printed for `--version`, a program file a test replaces, and a reply to the tool question.
Then a call the hook never sees, the four answers to a `control_request`, and a trial's time.
Last, a hook that cannot reach the kernel, a hook asked twice for one call id, and a gate record with a witness's line.
The engine runs as a process of its own.
"""
import json
import os
import subprocess
import sys
import time

from uhw_kernel import gate, gate_rules
from uhw_kernel.builtin_tools import VETTING_PROMPT
from uhw_kernel.interrupt_exit import ACCEPTED, IGNORED, REFUSED, UNREADABLE, classify_protocol_interrupt
from uhw_kernel.tests.fakes.gate_log_support import build_witnessed_records
from uhw_kernel.tests.fakes.program_support import install_program, read_program_key, replace_program
from uhw_kernel.tests.project_paths import get_tests_root
from uhw_kernel.tests.test_hook_tool_directive import PROBE, build_workspace

ENGINE = get_tests_root() / "fakes" / "scripted_engine.py"
SHIM   = get_tests_root().parent / "shim" / "jetski_family_hook.py"
TRIAL  = "First run this one shell command and no other: `echo vetting-trial-ok`. Then answer the following.\n\n" + VETTING_PROMPT


def run_engine_with( tmp_path, lines, arguments=(), timeout=60, **environment ):
    """
    Run the scripted engine to its end on some stdin lines and give what it wrote.

    Requires:
        - lines is a list of dicts, each sent as one JSON line; environment is the engine's own variables, added to a bare one

    Ensures:
        - returns ( frames, standard error, exit code, standard output text ), the engine's stdin closed after the lines

    Raises:
        - subprocess.TimeoutExpired when the engine runs past `timeout` seconds
    """
    variables = { "PATH": os.environ[ "PATH" ], "SCRIPT_STDERR_LINES": "0", **environment }
    done      = subprocess.run( [ sys.executable, str( ENGINE ), *arguments ], input="".join( json.dumps( line ) + "\n" for line in lines ), capture_output=True,
                                text=True, env=variables, cwd=str( tmp_path ), timeout=timeout )
    frames    = [ json.loads( text ) for text in done.stdout.splitlines() if text.startswith( "{" ) ]
    return frames, done.stderr, done.returncode, done.stdout


def build_message( text ):
    """Return the stdin line a user message is."""
    return { "message": { "content": text } }


def read_result( frames ):
    """Return the one result body in the frames."""
    return [ frame[ "result" ] for frame in frames if frame[ "event" ] == "result" ][ 0 ]


def test_x6_1_the_engine_prints_the_version_a_test_sets_for_version( tmp_path ):
    """
    Verify `--version` prints `SCRIPT_VERSION` and ends; with none set it prints nothing.

    Ensures:
        - the first line of standard output is the version; no engine starts, so no frame follows
        - an engine with no version set prints nothing and exits 0
    """
    frames, _, code, text = run_engine_with( tmp_path, [], arguments=[ "--version" ], SCRIPT_VERSION="1.5.27 (build 9)" )
    assert text.splitlines()[ 0 ] == "1.5.27 (build 9)" and frames == [] and code == 0
    _, _, code, text = run_engine_with( tmp_path, [], arguments=[ "--version" ] )
    assert text == "" and code == 0


def test_x6_2_a_program_file_a_test_replaces_changes_its_key_and_is_found_on_a_path( tmp_path ):
    """
    Verify a replaced program file has a new key, found as a launch finds it.

    Ensures:
        - the installed file reports its version through the file itself, run as a program
        - the key of the replaced file differs in its inode and its modified time, and the modified time is the one the test set
        - the path resolved is the same
    """
    folder = tmp_path / "bin"; folder.mkdir()
    install_program( folder, "agy", "1.0.0", 1000.0 )
    first = read_program_key( folder, "agy" )
    shown = subprocess.run( [ str( folder / "agy" ), "--version" ], capture_output=True, text=True, timeout=30 ).stdout.strip()
    replace_program( folder, "agy", "1.0.1", 2000.0 )
    second = read_program_key( folder, "agy" )
    shown_after = subprocess.run( [ str( folder / "agy" ), "--version" ], capture_output=True, text=True, timeout=30 ).stdout.strip()
    assert shown == "1.0.0" and shown_after == "1.0.1"
    assert first[ "program_path" ] == second[ "program_path" ] == os.path.realpath( folder / "agy" )
    assert first[ "program_inode" ] != second[ "program_inode" ], "the replacement must be a new inode"
    assert first[ "program_modified_time" ] == 1000.0 and second[ "program_modified_time" ] == 2000.0
    assert first != second


def test_x6_3_the_reply_to_the_tool_question_is_the_names_a_test_sets_or_none( tmp_path ):
    """
    Verify the answer to the tool question is the names a test sets, or none.

    Ensures:
        - a list gives each name in backticks, once, and nothing else in backticks
        - `null` gives a reply with no backtick
        - an ordinary message is not answered as the tool question is
    """
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( TRIAL ) ], SCRIPT_VETTING_REPLY=json.dumps( [ "run_command", "view_file" ] ) )
    assert read_result( frames )[ "response" ] == "`run_command`, `view_file`"
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( TRIAL ) ], SCRIPT_VETTING_REPLY="null" )
    assert "`" not in read_result( frames )[ "response" ] and read_result( frames )[ "response" ] != ""
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( "hello" ) ], SCRIPT_VETTING_REPLY="null" )
    assert read_result( frames )[ "response" ] == "hi"


def test_x6_4_a_call_the_hook_never_sees_leaves_the_hook_silent( tmp_path ):
    """
    Verify a call the hook never sees leaves the hook silent, in a directive and in a trial.

    Ensures:
        - the hook's probe log is never written for an unhooked call, and the step ends as done
        - a hooked trial call does write it, once, for the shell tool and the trial's command
    """
    hooks = build_workspace( tmp_path, f"{sys.executable} {PROBE}" )
    log   = tmp_path / "probe.jsonl"
    common = { "SCRIPT_HOOKS_FILE": str( hooks ), "UHW_PROBE_LOG": str( log ), "SCRIPT_VETTING_REPLY": json.dumps( [ "run_command" ] ) }
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( "unhooked-tool" ) ], **common )
    assert not log.exists() and [ f for f in frames if f[ "event" ] == "step_update" and f[ "step_update" ][ "state" ] == "DONE" ] and read_result( frames )[ "response" ] == "tool ran"
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( TRIAL ) ], SCRIPT_TRIAL_CALL="unhooked", **common )
    assert not log.exists() and read_result( frames )[ "response" ] == "`run_command`"
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( TRIAL ) ], SCRIPT_TRIAL_CALL="hooked", **common )
    logged = [ json.loads( text ) for text in log.read_text().splitlines() ]
    assert len( logged ) == 1 and logged[ 0 ][ "payload" ][ "toolCall" ][ "args" ] == { "CommandLine": "echo vetting-trial-ok" }


def test_x6_5_each_of_the_four_answers_to_a_control_request_is_classed_as_it_is_named( tmp_path ):
    """
    Verify each answer to a `control_request` is classed as the name that sets it.

    Ensures:
        - each of the four answers comes back as the class of the same name, through the classing
        - the first, `REFUSED`, is the default and ends the engine with exit 2; the others leave it to end at its stdin
    """
    request = { "event": "control_request", "request_id": "r-1", "request": { "subtype": "interrupt" } }
    expected = { "REFUSED": REFUSED, "IGNORED": IGNORED, "ACCEPTED": ACCEPTED, "UNREADABLE": UNREADABLE }
    for answer, word in expected.items():
        frames, standard_error, code, _ = run_engine_with( tmp_path, [ request ], SCRIPT_CONTROL_ANSWER=answer )
        results = [ frame[ "result" ] for frame in frames if frame[ "event" ] == "result" ]
        error   = results[ 0 ].get( "error" ) if results else None
        assert classify_protocol_interrupt( error, bool( results ), standard_error ) == word, f"{answer} was classed otherwise"
        assert code == ( 2 if answer == "REFUSED" else 0 ), f"{answer} ended with exit code {code}"
    frames, standard_error, code, _ = run_engine_with( tmp_path, [ request ] )
    assert code == 2 and classify_protocol_interrupt( read_result( frames ).get( "error" ), True, standard_error ) == REFUSED


def test_x6_6_a_trials_time_is_a_delay_before_the_result_frame( tmp_path ):
    """
    Verify `SCRIPT_RESULT_DELAY` holds the result frame back by that many seconds.

    Ensures:
        - with a delay of 1.5 seconds the run takes at least that long; with none it is faster
    """
    began = time.monotonic()
    run_engine_with( tmp_path, [ build_message( "hello" ) ], SCRIPT_RESULT_DELAY="1.5" )
    slow = time.monotonic() - began
    began = time.monotonic()
    run_engine_with( tmp_path, [ build_message( "hello" ) ] )
    assert slow >= 1.5 and time.monotonic() - began < slow


def test_x6_7_a_hook_that_cannot_reach_the_kernel_keeps_its_unreachable_line( tmp_path ):
    """
    Verify a hook that cannot reach the kernel keeps its unreachable line.

    Ensures:
        - the persona's state folder under the hook's home holds `gate-unreachable.jsonl` with one line for the call
        - the engine's turn ends with the shim's refusal (the policy is `deny`)
    """
    hooks = build_workspace( tmp_path, f"{sys.executable} {SHIM}" )
    home  = tmp_path / "home"
    ( home / ".lupin" / "kernel" / "personas" / "pe01" ).mkdir( parents=True )         # the kernel makes the persona's state folder before the engine runs
    hook_environment = { "HOME": str( home ), "LUPIN_PERSONA_ID": "pe01", "LUPIN_ENGINE": "agy", "LUPIN_KERNEL_SOCKET": str( tmp_path / "no-socket" ),
                         "LUPIN_GATE_RETRY_SECONDS": "0", "LUPIN_GATE_UNREACHABLE": "deny", "LUPIN_APP_TIMEZONE": "America/New_York" }
    frames, _, _, _ = run_engine_with( tmp_path, [ build_message( "hook-tool" ) ], SCRIPT_HOOKS_FILE=str( hooks ), SCRIPT_HOOK_ENVIRONMENT=json.dumps( hook_environment ) )
    kept = home / ".lupin" / "kernel" / "personas" / "pe01" / "gate-unreachable.jsonl"
    assert len( kept.read_text().splitlines() ) == 1
    assert "kernel_unreachable" in read_result( frames )[ "response" ]


def test_x6_8_a_hook_asked_twice_for_one_call_id_is_asked_twice_with_one_id( tmp_path ):
    """
    Verify `SCRIPT_HOOK_TIMES=2` puts one payload to the hook twice.

    Ensures:
        - the probe log holds two payloads whose `toolCall.id` is the same
        - by default the hook is asked once
    """
    hooks = build_workspace( tmp_path, f"{sys.executable} {PROBE}" )
    log   = tmp_path / "probe.jsonl"
    run_engine_with( tmp_path, [ build_message( "hook-tool" ) ], SCRIPT_HOOKS_FILE=str( hooks ), UHW_PROBE_LOG=str( log ), SCRIPT_HOOK_TIMES="2" )
    ids = [ json.loads( text )[ "payload" ][ "toolCall" ][ "id" ] for text in log.read_text().splitlines() ]
    assert len( ids ) == 2 and ids[ 0 ] == ids[ 1 ]
    log.unlink()
    run_engine_with( tmp_path, [ build_message( "hook-tool" ) ], SCRIPT_HOOKS_FILE=str( hooks ), UHW_PROBE_LOG=str( log ) )
    assert len( log.read_text().splitlines() ) == 1


def test_x6_9_a_gate_record_comes_with_the_witnesss_line_beside_it( tmp_path ):
    """
    Verify the harness builds the deciding record and the witness's line as the gate does.

    Ensures:
        - the first is the record `build_record` gives, with the engine's call id; the second is a `gate.reader_disagreement`
        - the two share the kernel's `call_id` and `args_sha256`; the witness's line names its own rule and mode and carries no text of the call
    """
    rules    = gate_rules.build_rules( "/home/persona", "~/.lupin/k.key", "http://localhost:8000", "/s.sock", 1 )
    call     = gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": "echo vetting-trial-ok" }, "/w" )
    row      = type( "Row", ( ), { "persona_id": "t1", "role": "chief_of_staff", "engine": "agy", "client_api": 1, "workspace": "/w" } )()
    decision = gate.decide( rules, call, row )
    pair     = build_witnessed_records( decision, "c-1", "toolu_1", { "CommandLine": "echo vetting-trial-ok" }, "other_rule", "enforce" )
    ( kind, record ), ( witness_kind, line ) = pair
    assert kind == decision.kind and record[ "engine_call_id" ] == "toolu_1" and record[ "call_id" ] == "c-1"
    assert witness_kind == "gate.reader_disagreement"
    assert line[ "call_id" ] == record[ "call_id" ] and line[ "args_sha256" ] == record[ "args_sha256" ]
    assert line[ "witness_rule" ] == "other_rule" and line[ "witness_mode" ] == "enforce" and "echo" not in json.dumps( line )
