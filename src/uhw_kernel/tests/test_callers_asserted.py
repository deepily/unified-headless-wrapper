"""
Tests for the host that cannot make scopes saying so.

Covers the one sentence and its three uses. The uses are the line on standard error at a start, the `kernel.callers_asserted` record, and the first line of the status command. Each appears on a host that cannot make scopes, and none on a host that can. The operator's notes hold the sentence word for word.
"""
import io
import json
import shutil
from pathlib import Path

import pytest

from uhw_kernel import cli
from uhw_kernel.caller_word import RECORD_KIND, SENTENCE, build_start_lines, build_start_record
from uhw_kernel.host_scope import find_host_can_scope
from uhw_kernel.log import mapper
from uhw_kernel.session_log import CATALOGUE
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_documents_start import read_log, start_main
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.project_paths import get_package_root

NOTES = get_package_root() / "docs" / "operating-the-kernel.md"


def find_scope_command( can_scope ):
    """
    Build a stand-in for `shutil.which` that finds `systemd-run` or not.

    Requires:
        - can_scope is a bool

    Ensures:
        - returns a function that finds `systemd-run` exactly when can_scope is true

    Raises:
        - nothing
    """
    return lambda name: "/usr/bin/systemd-run" if can_scope and name == "systemd-run" else None


@pytest.mark.parametrize( "can_scope", [ True, False ] )
def test_the_host_can_make_scopes_exactly_when_systemd_run_is_found( monkeypatch, can_scope ):
    """
    Verify the one place that decides whether a host can make scopes.

    Requires:
        - can_scope is whether the stand-in finds `systemd-run`

    Ensures:
        - `find_host_can_scope` returns that bool

    Raises:
        - AssertionError when it differs
    """
    monkeypatch.setattr( shutil, "which", find_scope_command( can_scope ) )
    assert find_host_can_scope() is can_scope


@pytest.mark.parametrize( "can_scope", [ True, False ] )
def test_the_persona_host_takes_the_same_answer_by_default( tmp_path, monkeypatch, can_scope ):
    """
    Verify `PersonaHost.use_scope` and the start cannot disagree.

    Requires:
        - can_scope is whether the stand-in finds `systemd-run`

    Ensures:
        - a host built with no `use_scope` holds what `find_host_can_scope` gives

    Raises:
        - AssertionError when they differ
    """
    monkeypatch.setattr( shutil, "which", find_scope_command( can_scope ) )
    assert Kit( tmp_path, use_scope=None ).host.use_scope is can_scope


def test_the_sentence_says_why_what_is_taken_and_what_follows():
    """
    Verify the constant's words.

    Ensures:
        - the sentence names scopes, `systemd-run`, the caller's word and the memory cap

    Raises:
        - AssertionError when a part is missing
    """
    for part in ( "cannot make scopes", "`systemd-run` is not installed", "takes each caller's word", "no memory cap" ): assert part in SENTENCE


def test_the_lines_and_the_record_are_the_one_constant_where_it_is_true():
    """
    Verify the start's two texts are the constant, and absent on a host that makes scopes.

    Ensures:
        - lines are `[ SENTENCE ]` and the record is `kernel.callers_asserted` with reason `systemd_run_absent` and the sentence as its message
        - a host that makes scopes gets no line and no record

    Raises:
        - AssertionError when either differs
    """
    assert build_start_lines( False ) == [ SENTENCE ] and build_start_lines( True ) == []
    kind, fields = build_start_record( False )
    assert kind == "kernel.callers_asserted" and fields[ "reason" ] == "systemd_run_absent" and fields[ "message" ] is SENTENCE
    assert build_start_record( True ) is None


def test_the_kind_is_in_the_catalogue_at_notice():
    """
    Verify the kind joins the log's catalogue and the console's table at notice.

    Ensures:
        - the kind is in the catalogue and its console level is notice

    Raises:
        - AssertionError when either differs
    """
    assert RECORD_KIND in CATALOGUE and mapper.LEVELS[ RECORD_KIND ] == mapper.NOTICE


def test_a_start_on_a_host_that_cannot_make_scopes_prints_the_sentence_once_and_writes_one_record( tmp_path ):
    """
    Verify the start's line and record.

    Ensures:
        - the start returns 0
        - standard error holds the sentence once
        - the log holds one `kernel.callers_asserted { reason, message }`, before `kernel.started`

    Raises:
        - AssertionError when the count, the words or the order differ
    """
    errors = []
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        code, served = start_main( root, errors, read_can_scope=lambda: False )
    records = read_log( root[ "home" ] )
    kinds   = [ record[ "kind" ] for record in records ]
    assert code == 0 and "".join( errors ).count( SENTENCE ) == 1
    assert kinds.count( RECORD_KIND ) == 1 and kinds.index( RECORD_KIND ) < kinds.index( "kernel.started" )
    asserted = [ record for record in records if record[ "kind" ] == RECORD_KIND ][ 0 ]
    assert ( asserted[ "data" ][ "reason" ], asserted[ "data" ][ "message" ] ) == ( "systemd_run_absent", SENTENCE )


def test_a_start_on_a_host_that_makes_scopes_says_nothing( tmp_path ):
    """
    Verify no line and no record on a host that makes scopes.

    Ensures:
        - the start returns 0, standard error lacks the sentence, and the log holds no such record

    Raises:
        - AssertionError when either is present
    """
    errors = []
    with FakeLupin() as lupin:
        root = build_start_root( tmp_path, lupin.url )
        code, served = start_main( root, errors, read_can_scope=lambda: True )
    assert code == 0 and SENTENCE not in "".join( errors ) and RECORD_KIND not in [ record[ "kind" ] for record in read_log( root[ "home" ] ) ]


def run_status( monkeypatch, can_scope, *arguments ):
    """
    Run `lupin kernel status` against a kernel that answers one page.

    Requires:
        - can_scope is what the page's `host.can_scope` holds

    Ensures:
        - returns ( exit code, standard output text )

    Raises:
        - nothing
    """
    page = { "kernel": { "state": "ready" }, "host": { "class": "test", "can_scope": can_scope }, "sockets": 0 }
    monkeypatch.setattr( cli, "call_kernel", lambda method, path, *rest, **named: ( 200, page ) )
    out = io.StringIO()
    code = cli.main( [ "kernel", "status", *arguments ], out=out, err=io.StringIO() )
    return code, out.getvalue()


def test_the_status_command_prints_the_sentence_first_on_a_host_that_cannot_make_scopes( monkeypatch ):
    """
    Verify the status command's first line.

    Ensures:
        - exit code 0, and the first line is the sentence, followed by the page's lines

    Raises:
        - AssertionError when the first line differs
    """
    code, text = run_status( monkeypatch, False )
    lines = text.splitlines()
    assert code == 0 and lines[ 0 ] == SENTENCE and any( line.startswith( "kernel.state" ) for line in lines[ 1: ] )


def test_the_status_command_prints_no_sentence_on_a_host_that_makes_scopes( monkeypatch ):
    """
    Verify the status command is unchanged on a host that makes scopes.

    Ensures:
        - the sentence is absent and the first line is a page line

    Raises:
        - AssertionError when the sentence appears
    """
    code, text = run_status( monkeypatch, True )
    assert code == 0 and SENTENCE not in text and text.splitlines()[ 0 ].startswith( "kernel.state" )


def test_the_raw_page_is_not_changed_by_the_sentence( monkeypatch ):
    """
    Verify `--json` prints the page and nothing else.

    Ensures:
        - the output parses as the one JSON page, carrying `host.can_scope`

    Raises:
        - AssertionError when other text is printed
    """
    code, text = run_status( monkeypatch, False, "--json" )
    assert code == 0 and json.loads( text )[ "host" ][ "can_scope" ] is False


def test_the_operators_notes_hold_the_sentence_word_for_word():
    """
    Verify the document the builder names holds the constant's sentence.

    Ensures:
        - the notes file contains `SENTENCE` exactly, read from the constant
        - the notes carry decision 82's paragraph: the same account can call the gate as any persona, and the host is not for a fleet

    Raises:
        - AssertionError when the sentence or the paragraph is missing
    """
    text = NOTES.read_text( encoding="utf-8" )
    assert SENTENCE in text
    assert "same account can call the tool gate as any persona" in text and "Never use it for a fleet anyone depends on" in text
