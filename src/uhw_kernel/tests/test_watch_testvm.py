"""
Console-2 and Log-6 (the kernel's side) on the test VM, Kernel-3: one real turn of the chief of staff on AGY, through the real kernel
started by `lupin kernel run` against port 8000 on the test account's copy of the settings (`signed_in_client.test_account_kernel`,
so that the turn's reply goes to the test account and never to the owner; row 216, ruling 1), then `lupin persona watch` over that persona's log.

The clauses with a tool call, its result and the `gate.deny` row are phase 5's (row 216, ruling 8); Console-2's roll is Kernel-7's and
Log-6's Lupin side follows the relocation. Each turn asks for plain words and invites no tool; a turn that calls one anyway is a failure
of the clause's premise and is named as such. A refused or reset connection to port 8000 is run again once and named (row 216, ruling 2;
row 219, point 4). No GPU is touched; nothing is written under lupin's checkout.
"""
import io
import json
import time
from pathlib import Path

import pytest

from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.log import mapper
from uhw_kernel.tests.signed_in_client import run_with_one_rerun, test_account_kernel   # noqa: F401 (test_account_kernel is a fixture)
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, run_command, spawn_the_chief_of_staff, stop_persona
from uhw_kernel.tests.test_watch_turn import TURN_KINDS
from uhw_kernel.watch import watch

pytestmark = pytest.mark.testvm

ASKED_WORDS = "Reply with exactly these four words, Console two watch ready, and do nothing else."


def run_one_real_turn( persona_id, row, text ):
    """
    Requires:
        - persona_id is an idle persona of the running kernel; row its row from the spawn

    Ensures:
        - sends text with `lupin persona send` and waits until the persona is idle again with its turn's result frame in the log
        - returns ( the log folder, the envelopes of the turn: every record from the `engine.stdin` that carried text onward )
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
    """Ensures: the turn holds no `engine.frame` whose event is a tool's start (the clauses here are for a turn without a tool)."""
    tool_starts = [ envelope for envelope in turn if envelope[ "kind" ] == "engine.frame"
                    and any( event.kind == "tool_start" for event in adapter.parse_frame( envelope[ "data" ][ "raw" ] ) ) ]
    assert tool_starts == [], "the turn called a tool: these clauses need a turn that calls none (the tool's clauses are phase 5's)"


def read_result_text( turn ):
    """Ensures: the assistant's text of the turn's last result frame, read as the mapper reads it."""
    results = [ envelope for envelope in turn if envelope[ "kind" ] == "engine.frame" and envelope[ "data" ].get( "event_kind" ) == "result" ]
    assert results, "the turn has no result frame"
    text, truncated = mapper.get_text( results[ -1 ][ "data" ] )
    assert text.strip() and not truncated, results[ -1 ][ "data" ]
    return text


@run_with_one_rerun
def test_console_2_the_watch_during_a_real_turn_prints_the_user_envelope_and_then_the_assistant_text( test_account_kernel ):
    """
    The test VM column of Console-2 (stage 2 plan, "The stop, by name"): "the watch during a real turn: the user envelope and the
    assistant text in order". The console spec's row (line 330) is `lupin persona watch <id>` during a real turn; its tool call, result
    and `gate.deny` row are phase 5's, its roll Kernel-7's.
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        log_directory, turn = run_one_real_turn( persona_id, row, ASKED_WORDS )
        assert_no_tool_was_called( turn )
        said = read_result_text( turn )
        out  = io.StringIO()
        watch( log_directory, view="conversation", follow=False, out=out )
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
    The test VM column of Log-6 (stage 2 plan, "The stop, by name"): "the records the console's mapper needs are all present for the
    turn: each kind on the list the mapper reads for a turn without a tool (`log/mapper.py`) is present". The list is the one the fakes
    test holds (`test_watch_turn.TURN_KINDS`: the envelope, the frames, the state changes); beside it, the turn's frames include the
    result the mapper turns into the assistant's text, and every record of the turn maps without error.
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
