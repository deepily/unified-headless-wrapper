"""
Test VM test of context pressure on a real engine.

A persona whose manifest sets the re-spin line low takes one turn that calls a tool. The kernel records the crossing, advises the human and leaves the turn alone. It re-spins nothing until the memento handshake is built. The kernel runs on a copy of the test account's settings, so its card reaches the signed-in test client and never the owner. It is marked for the test VM and is not run by the unit tier.
"""
import re
import time
from pathlib import Path

import pytest

from uhw_kernel.manager_advice import ADVISE, ALERT, CARD_LEVELS, build_pressure_advice
from uhw_kernel.tests.signed_in_client import SignedInClient, read_notification, run_test_account_kernel, run_with_one_rerun
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, stop_persona
from uhw_kernel.tests.test_tool_turns_testvm import ENGINES, run_turn, spawn_on

pytestmark = pytest.mark.testvm

LOW_LINE       = 0.01                  # of the model's ceiling, so one listing turn crosses it (the plan's reading 21)
CARD_SECONDS   = 30
POSTED_SECONDS = 30
PROMPT         = "Run one shell command that lists the files in your working folder, then reply done."
BLOCKS         = { "pressure": { "action": ADVISE, "respin_ratio": LOW_LINE, "compaction_action": "none" } }


def build_advice_pattern( ceiling_tokens ):
    """
    Build the pattern of the pressure card's sentence, for any persona name and ratio.

    Ensures:
        - the pattern holds the ceiling and the second sentence `build_pressure_advice` gives for `advise`
    """
    body   = build_pressure_advice( "NAME", LOW_LINE, ceiling_tokens, ADVISE ).body
    second = body.split( "-token ceiling." )[ 1 ]
    return re.compile( r" is at \d+% of its " + f"{ceiling_tokens:,}" + "-token ceiling\\." + re.escape( second ) )


def wait_for_posted_reply( log_directory, before ):
    """
    Wait for the turn's reply to be recorded and return the turn's records.

    Ensures:
        - returns the envelopes after `before` once one of them is `voice.posted`

    Raises:
        - Failed when none is within POSTED_SECONDS
    """
    deadline = time.monotonic() + POSTED_SECONDS
    while time.monotonic() < deadline:
        turn = read_envelopes( log_directory )[ before: ]
        if any( e[ "kind" ] == "voice.posted" for e in turn ): return turn
        time.sleep( 1 )
    pytest.fail( f"no `voice.posted` record within {POSTED_SECONDS} seconds of the turn's end" )


@pytest.mark.parametrize( "engine,model", ENGINES )
@run_with_one_rerun
def test_u1_the_respin_line_crossed_in_a_turn_is_recorded_and_advised_and_the_turn_ends_untouched( tmp_path, engine, model ):
    """
    Verify Pressure-5's two built clauses on a real engine.

    Ensures:
        - one `watch.pressure` record with `line` respin and `action` advise is written in the turn
        - the signed-in client receives the alert card with the pressure sentence for `advise`
        - the turn holds no `session.interrupt`, `respin.requested` or `session.respawn`, and ends with its `voice.posted`

    Raises:
        - AssertionError when a record or the card is missing, or the turn was touched
        - Failed when the turn wrote no pressure measurement, naming that
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
            row = spawn_on( tmp_path, engine, model, BLOCKS )
            try:
                log_directory = Path( row[ "log_dir" ] )
                before        = len( read_envelopes( log_directory ) )
                run_turn( row, PROMPT )
                turn          = wait_for_posted_reply( log_directory, before )
                kinds         = [ e[ "kind" ] for e in turn ]
                crossings     = [ e[ "data" ] for e in turn if e[ "kind" ] == "watch.pressure" and e[ "data" ][ "line" ] == "respin" ]
                if not crossings and "pressure.unmeasured" in kinds: pytest.fail( "not measured: the turn wrote `pressure.unmeasured` and no `watch.pressure`" )
                assert len( crossings ) == 1 and crossings[ 0 ][ "action" ] == "advise", crossings
                assert not set( kinds ) & { "session.interrupt", "respin.requested", "session.respawn" }, kinds
                pattern  = build_advice_pattern( crossings[ 0 ][ "ceiling_tokens" ] )
                priority = CARD_LEVELS[ ALERT ][ 0 ]
                frame    = client.wait_for_frame( lambda f: ( note := read_notification( f ) ) is not None and note.get( "priority" ) == priority
                                                            and pattern.search( note.get( "message", "" ) ) is not None, CARD_SECONDS )
                assert frame is not None, f"the signed-in client received no card matching {pattern.pattern!r}"
            finally:
                stop_persona( row[ "persona_id" ] )
