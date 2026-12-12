"""
Acceptance tests for Kernel-6: the hook's limit, the new setting, the no-scopes host.

Written from the plan's acceptance cells alone, apart from the code they test. The hook's limit is the retry seconds plus 10 and equals the shim's figure. The kernel's start, run as `main` runs it, refuses a missing or unknown decision. It refuses a production host set to allow. It records an `allow` at every start. A host with no `systemd-run` says so in three places.
"""
import json
import re
import shutil
import types
from pathlib import Path

import pytest

from uhw_kernel import cli, launch
from uhw_kernel.log import mapper
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_documents_start import read_log, start_main
from uhw_kernel.tests.test_shim_launch import PACKAGE, make_context
from uhw_kernel.tests.test_shim_request_policy_acceptance import load_shim
from uhw_kernel.tests.test_launch import make_manifest, make_row

DECISION           = "kernel gate unreachable decision"
HOST_CLASS         = "kernel host class"
ALLOWS_KIND        = "kernel.gate_unreachable_allows"
ASSERTED_KIND      = "kernel.callers_asserted"
REFUSAL_SENTENCE   = ( "A production host may not let tools run while the kernel cannot be reached, and this host is set to do so. "
                       "Set `kernel gate unreachable decision = deny`, or correct `kernel host class` if this is not a production host." )
NO_SCOPES_SENTENCE = ( "This host cannot make scopes (`systemd-run` is not installed), so the kernel cannot see which process is calling it: "
                       "it takes each caller's word for which persona it is, and engines run with no memory cap." )


# ---- the hook's limit

def read_limit( tmp_path, retry ):
    """
    Return the `timeout` a launch writes into hooks.json for a retry window.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - returns the number from the PreToolUse hook of the `uhw-kernel` set in the launch's file
    """
    row      = make_row( tmp_path )
    launched = launch.build_launch( make_manifest(), row, make_context( tmp_path, retry=retry ) )
    document = json.loads( launched.files[ str( Path( row.workspace ) / launch.HOOKS_FILE ) ] )
    return document[ "uhw-kernel" ][ "PreToolUse" ][ 0 ][ "hooks" ][ 0 ][ "timeout" ]


@pytest.mark.parametrize( "retry", [ 0, 1, 30, 45 ] )
def test_the_hooks_limit_is_the_retry_seconds_plus_ten_and_equals_the_shims_own_figure( tmp_path, retry ):
    """
    Verify the limit written into hooks.json is the retry seconds plus 10.

    Ensures:
        - the written timeout is `retry + 10`
        - it equals `render_hook_limit` of the shim's file for the same retry seconds

    Raises:
        - AssertionError when the limit is the old fixed 10, or differs from the shim's
    """
    written = read_limit( tmp_path, retry )
    assert written == retry + 10
    assert written == load_shim().render_hook_limit( retry )


def test_the_two_fixed_constants_are_gone_and_the_kernel_keeps_no_copy_of_the_limit_function():
    """
    Verify `launch` holds no fixed limit, and no kernel file defines `render_hook_limit`.

    Ensures:
        - `launch` has neither `SHIM_TIMEOUT_SECONDS` nor `SHIM_MODULE`
        - no file of the package outside `shim/` and `tests/` defines a function of that name

    Raises:
        - AssertionError when a constant remains or the function is copied
    """
    assert not hasattr( launch, "SHIM_TIMEOUT_SECONDS" ) and not hasattr( launch, "SHIM_MODULE" )
    copies = [ str( path.relative_to( PACKAGE ) ) for path in PACKAGE.rglob( "*.py" )
               if path.relative_to( PACKAGE ).parts[ 0 ] not in ( "shim", "tests" ) and re.search( r"^def render_hook_limit\b", path.read_text( encoding="utf-8" ), re.MULTILINE ) ]
    assert copies == []


# ---- the new setting at the start

def put_decision( root, value, splainer_line="Whether a persona's tool call is allowed or refused while the kernel cannot be reached. Required. `allow` or `deny`. Checked at the kernel's start." ):
    """
    Write `kernel gate unreachable decision` into the settings copy of a built start root.

    Requires:
        - root is what `build_start_root` returned
        - value is the text to set, or None to leave the setting out

    Ensures:
        - the setting's line is in the baseline block with the value, or absent when None; its splainer line is there, as lupin's will be
    """
    path = root[ "settings_path" ]
    text = re.sub( rf"^{re.escape( DECISION )}[ \t]*=.*\n?", "", path.read_text( encoding="utf-8" ), flags=re.MULTILINE )
    if value is not None: text = text.replace( "[Lupin: Baseline]\n", f"[Lupin: Baseline]\n{DECISION} = {value}\n", 1 )
    path.write_text( text, encoding="utf-8" )
    lines = path.with_name( "lupin-app-splainer.ini" )
    body  = lines.read_text( encoding="utf-8" )
    if DECISION not in body: lines.write_text( body.replace( "[default]\n", f"[default]\n{DECISION} = {splainer_line}\n", 1 ), encoding="utf-8" )


def start_with( tmp_path, decision, host_class="test", **checks ):
    """
    Start the kernel on a fake Lupin with the decision and the host class set.

    Requires:
        - tmp_path is a writable Path

    Ensures:
        - returns ( exit code, the words written to standard error, the log's records, the served states )
    """
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url, edits={ HOST_CLASS: host_class } )
        put_decision( root, decision )
        errors = []
        code, served = start_main( root, errors, **checks )
        records = read_log( root[ "home" ] ) if code == 0 else []
        return code, "".join( errors ), records, served


@pytest.mark.parametrize( "host_class", [ "development", "test" ] )
def test_a_start_with_allow_writes_one_record_at_notice_before_the_start_record( tmp_path, host_class ):
    """
    Verify an `allow` is recorded once at every start, on a development and a test host.

    Ensures:
        - the start succeeds and the log holds one `kernel.gate_unreachable_allows { setting, value }` with no persona
        - the record comes before `kernel.started` and the console shows it at `notice`

    Raises:
        - AssertionError when the record is absent, doubled, differently shaped or at another level
    """
    code, errors, records, _ = start_with( tmp_path, "allow", host_class )
    assert code == 0, errors
    found = [ record for record in records if record[ "kind" ] == ALLOWS_KIND ]
    assert len( found ) == 1 and found[ 0 ][ "data" ] == { "setting": DECISION, "value": "allow" } and found[ 0 ][ "persona_id" ] is None
    kinds = [ record[ "kind" ] for record in records ]
    assert kinds.index( ALLOWS_KIND ) < kinds.index( "kernel.started" )
    assert mapper.map_record( { "timestamp": "2026-12-11T12:00:00.000000Z", "kind": ALLOWS_KIND, "data": found[ 0 ][ "data" ] }, {} )[ "level" ] == mapper.NOTICE


@pytest.mark.parametrize( "host_class", [ "production", "development", "test" ] )
def test_a_start_with_deny_writes_no_such_record( tmp_path, host_class ):
    """
    Verify `deny` starts on every class of host and writes no record of an allow.

    Ensures:
        - the start succeeds and the log has no `kernel.gate_unreachable_allows`

    Raises:
        - AssertionError when the record is written
    """
    code, errors, records, _ = start_with( tmp_path, "deny", host_class )
    assert code == 0, errors
    assert [ record for record in records if record[ "kind" ] == ALLOWS_KIND ] == []


@pytest.mark.parametrize( "decision", [ None, "maybe", "" ] )
def test_a_missing_or_unknown_decision_refuses_the_start_by_the_settings_name( tmp_path, decision ):
    """
    Verify the setting is read and checked with the others.

    Ensures:
        - the start exits 78 and its sentence names `kernel gate unreachable decision`, with no traceback
        - nothing is served and no log is written

    Raises:
        - AssertionError when the start goes ahead
    """
    code, errors, _, served = start_with( tmp_path, decision )
    assert code == 78 and served == []
    assert DECISION in errors and "Traceback" not in errors


def test_allow_on_a_production_host_refuses_the_start_and_names_both_settings_in_the_rulings_words( tmp_path ):
    """
    Verify the relation between the two settings is checked once each passes alone.

    Ensures:
        - the start exits 78 and writes the ruled sentence, which names both settings
        - nothing is served and no `allow` record is written

    Raises:
        - AssertionError when the start goes ahead or the sentence differs
    """
    code, errors, _, served = start_with( tmp_path, "allow", "production" )
    assert code == 78 and served == []
    assert REFUSAL_SENTENCE in errors, errors
    assert DECISION in errors and HOST_CLASS in errors


# ---- a host that cannot make scopes says so

@pytest.fixture
def no_systemd_run( monkeypatch ):
    """Make the host report that `systemd-run` is not installed, and nothing else missing."""
    real = shutil.which
    monkeypatch.setattr( shutil, "which", lambda name, *rest, **keywords: None if name == "systemd-run" else real( name, *rest, **keywords ) )


@pytest.fixture
def has_systemd_run( monkeypatch ):
    """Make the host report that `systemd-run` is installed."""
    real = shutil.which
    monkeypatch.setattr( shutil, "which", lambda name, *rest, **keywords: "/usr/bin/systemd-run" if name == "systemd-run" else real( name, *rest, **keywords ) )


def test_a_host_that_cannot_make_scopes_prints_the_sentence_and_logs_one_notice_record( tmp_path, no_systemd_run ):
    """
    Verify the start's line and record on a host with no `systemd-run`.

    Ensures:
        - standard error holds the one sentence
        - the log holds one `kernel.callers_asserted` whose `reason` is `systemd_run_absent` and whose `message` is that sentence, before `kernel.started`
        - the console shows it at `notice`

    Raises:
        - AssertionError when the line or the record is absent, doubled or differently worded
    """
    code, errors, records, _ = start_with( tmp_path, "deny" )
    assert code == 0, errors
    assert errors.count( NO_SCOPES_SENTENCE ) == 1, errors
    found = [ record for record in records if record[ "kind" ] == ASSERTED_KIND ]
    assert len( found ) == 1 and found[ 0 ][ "data" ][ "reason" ] == "systemd_run_absent" and found[ 0 ][ "data" ][ "message" ] == NO_SCOPES_SENTENCE
    kinds = [ record[ "kind" ] for record in records ]
    assert kinds.index( ASSERTED_KIND ) < kinds.index( "kernel.started" )
    assert mapper.map_record( { "timestamp": "2026-12-11T12:00:00.000000Z", "kind": ASSERTED_KIND, "data": found[ 0 ][ "data" ] }, {} )[ "level" ] == mapper.NOTICE


def test_a_host_that_makes_scopes_prints_no_sentence_and_logs_no_record( tmp_path, has_systemd_run ):
    """
    Verify none of the start's two texts appears on a host that makes scopes.

    Ensures:
        - standard error does not hold the sentence and the log has no `kernel.callers_asserted`

    Raises:
        - AssertionError when either appears
    """
    code, errors, records, _ = start_with( tmp_path, "deny" )
    assert code == 0, errors
    assert "cannot make scopes" not in errors
    assert [ record for record in records if record[ "kind" ] == ASSERTED_KIND ] == []


@pytest.mark.parametrize( "can_scope,first_is_sentence", [ ( False, True ), ( True, False ) ] )
def test_the_status_command_prints_the_sentence_as_its_first_line_only_when_the_host_cannot_make_scopes( monkeypatch, can_scope, first_is_sentence ):
    """
    Verify the first line of `lupin kernel status` follows `host.can_scope`.

    Requires:
        - a stand-in for the control API answering 200 with a status page whose `host.can_scope` is the parameter

    Ensures:
        - with `can_scope` false the first printed line is the sentence
        - with it true the sentence is nowhere in the output

    Raises:
        - AssertionError when the line is missing, not first, or present on a host that makes scopes
    """
    document = { "state": "ready", "version": "0.0.1", "host": { "class": "test", "can_scope": can_scope } }
    monkeypatch.setattr( cli, "call_kernel", lambda *arguments, **keywords: ( 200, document ) )
    out = types.SimpleNamespace( lines=[], write=lambda text: out.lines.append( text ), flush=lambda: None )
    assert cli.show_status( [], out, out ) == cli.EXIT_DONE
    printed = "".join( out.lines ).splitlines()
    if first_is_sentence: assert printed[ 0 ] == NO_SCOPES_SENTENCE, printed[ :2 ]
    else:                 assert NO_SCOPES_SENTENCE not in printed
