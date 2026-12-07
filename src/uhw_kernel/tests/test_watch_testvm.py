"""
Test-VM tests for watching a real turn and checking its mapped log records.

Each test runs one real turn of the chief of staff on AGY through `lupin kernel run` on port 8000.
The `signed_in_client.test_account_kernel` fixture uses the test account's settings, so replies go to the test account and never to the owner.
Each turn asks for plain words without tools, and any tool call fails the test.
A refused or reset connection to port 8000 is retried once.
No GPU is touched, and nothing is written under lupin's checkout.
"""
import io
import json
import time
from pathlib import Path

from zoneinfo import ZoneInfo

import pytest

from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.log import mapper
from uhw_kernel.tests.signed_in_client import run_with_one_rerun, test_account_kernel   # noqa: F401 (test_account_kernel is a fixture)
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, run_command, spawn_the_chief_of_staff, stop_persona
from uhw_kernel.tests.test_watch_turn import TURN_KINDS
from uhw_kernel.watch import watch

pytestmark = pytest.mark.testvm

KERNEL_ZONE = "America/New_York"                   # the test VM's `app timezone`
ASKED_WORDS = "Reply with exactly these four words, Console two watch ready, and do nothing else."


def run_one_real_turn( persona_id, row, text ):
    """
    Send one turn to an idle persona and return its log folder and turn envelopes.

    Requires:
        - persona_id is an idle persona of the running kernel.
        - row is the persona's spawn row with a non-empty log_dir.

    Ensures:
        - Sends text via lupin persona send and waits until the persona is idle again.
        - Waits until the turn's result frame appears in the log.
        - Returns the log folder and turn envelopes starting at the matching engine.stdin record.

    Raises:
        - AssertionError when log_dir is empty, sending fails, or no engine.stdin record carries text.
        - Failed when the turn does not end within TURN_SECONDS.
    """
    assert row[ "log_dir" ], row                                     # the test kernel's own folder, never the host's (review of c78675f, finding 6)
    log_directory = Path( row[ "log_dir" ] )
    before        = len( read_envelopes( log_directory ) )
    code, _, err  = run_command( "persona", "send", persona_id, text, "--json" )
    assert code == 0, err
    deadline = time.monotonic() + TURN_SECONDS
    while time.monotonic() < deadline:
        code, out, _ = run_command( "persona", "list", "--json" )
        current      = [ listed for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == persona_id ][ 0 ]
        turn         = read_envelopes( log_directory )[ before: ]
        finished     = any( envelope[ "kind" ] == "engine.frame" and envelope[ "data" ].get( "event_kind" ) == "result" for envelope in turn )
        if finished and current[ "state" ] == "idle": break
        time.sleep( 1 )
    else:
        pytest.fail( f"the turn did not end within {TURN_SECONDS} seconds" )
    starts = [ index for index, envelope in enumerate( turn ) if envelope[ "kind" ] == "engine.stdin" and text in json.dumps( envelope[ "data" ][ "raw" ] ) ]
    assert starts, "no `engine.stdin` record carried the text sent"
    return log_directory, turn[ starts[ 0 ]: ]


def assert_no_tool_was_called( turn ):
    """
    Assert that the turn contains no tool-start engine frame.

    Ensures:
        - No `engine.frame` envelope in `turn` parses to a `tool_start` event.

    Raises:
        - AssertionError when any `engine.frame` envelope contains a `tool_start` event.
    """
    tool_starts = [ envelope for envelope in turn if envelope[ "kind" ] == "engine.frame"
                    and any( event.kind == "tool_start" for event in adapter.parse_frame( envelope[ "data" ][ "raw" ] ) ) ]
    assert tool_starts == [], "the turn called a tool: these clauses need a turn that calls none (the tool's clauses are phase 5's)"


def read_result_text( turn ):
    """
    Return the assistant's text from the turn's last result frame via mapper.get_text.

    Requires:
        - turn is an iterable of envelope dicts containing at least one result frame.

    Ensures:
        - returns the non-empty, untruncated text of the last result frame, read as the mapper reads it.

    Raises:
        - AssertionError when the turn has no result frame, or the text is blank or truncated.
    """
    results = [ envelope for envelope in turn if envelope[ "kind" ] == "engine.frame" and envelope[ "data" ].get( "event_kind" ) == "result" ]
    assert results, "the turn has no result frame"
    text, truncated = mapper.get_text( results[ -1 ][ "data" ] )
    assert text.strip() and not truncated, results[ -1 ][ "data" ]
    return text


@run_with_one_rerun
def test_console_2_the_watch_during_a_real_turn_prints_the_user_envelope_and_then_the_assistant_text( test_account_kernel ):
    """
    Verify conversation watch prints the user envelope before the assistant text.

    Spawns a persona, runs one real turn without tool calls, and checks watch output order.

    Requires:
        - test_account_kernel fixture provides a live test VM account.

    Ensures:
        - The conversation view shows one user envelope followed by one assistant reply.
        - The spawned persona is stopped after the check.

    Raises:
        - AssertionError when the turn calls a tool or output order does not match.
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        log_directory, turn = run_one_real_turn( persona_id, row, ASKED_WORDS )
        assert_no_tool_was_called( turn )
        said = read_result_text( turn )
        out  = io.StringIO()
        watch( log_directory, ZoneInfo( KERNEL_ZONE ), view="conversation", follow=False, out=out )
        rows = out.getvalue().splitlines()
        user_rows = [ index for index, line in enumerate( rows[ :-1 ] ) if " you: " in line and rows[ index + 1 ] == ASKED_WORDS ]   # the envelope's header, then its body
        first     = said.splitlines()[ 0 ]
        said_rows = [ index for index, line in enumerate( rows ) if " said: " in line and line.endswith( first ) ]
        assert len( user_rows ) == 1, rows
        assert len( said_rows ) == 1 and said_rows[ 0 ] > user_rows[ 0 ] + 1, rows
    finally:
        stop_persona( persona_id )


@run_with_one_rerun
def test_log_6_the_kernel_side_every_kind_the_mapper_reads_for_a_turn_without_a_tool_is_in_the_log_for_a_real_turn( test_account_kernel ):
    """
    Verify a real non-tool turn logs every record kind the console mapper reads.

    Spawns a persona on the test VM and runs one real turn without tool calls.
    Checks that every kind in `TURN_KINDS` appears, result text is present, and all records map cleanly.

    Requires:
        - `test_account_kernel` fixture provides a running test VM kernel.

    Ensures:
        - The spawned persona is stopped after the turn completes.
        - Mapped text blocks start with a user role and include an assistant role.

    Raises:
        - AssertionError when a tool is called, a kind is missing, or mapped roles fail.
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        _, turn = run_one_real_turn( persona_id, row, ASKED_WORDS )
        assert_no_tool_was_called( turn )
        kinds = { envelope[ "kind" ] for envelope in turn }
        assert set( TURN_KINDS ) <= kinds, ( sorted( set( TURN_KINDS ) - kinds ), sorted( kinds ) )
        read_result_text( turn )
        call_names = {}
        blocks     = [ mapper.map_record( envelope, call_names ) for envelope in turn ]          # every record of the turn maps without error
        roles      = [ block[ "role" ] for block in blocks if block is not None and block[ "kind" ] == "text" ]
        assert roles[ :1 ] == [ "user" ] and "assistant" in roles, roles
    finally:
        stop_persona( persona_id )
