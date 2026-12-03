"""
Tests for turn_end.py: the nine reference tests of the turn-end policy spec, Section 11 (D62), with the names
brought under the house rule. The module is connected to nothing in phase 4 (row 216, ruling 6).
"""

from uhw_kernel.turn_end import ( CAP_REACHED, HONORED, NOT_OWED, POKE, START_QUEUED, UNKNOWN, TurnEndState, decide_turn_end,
                                  declare_hold, evaluate_owed, is_hibernation_allowed, is_stalled, render_poke_block )

NOW = 1_000_000.0


def build_verdict( tasks=(), reports=(), tickets=(), look=None, unknown_tasks=False ):
    """Ensures: returns the verdict of evaluate_owed at NOW over the given rows."""
    return evaluate_owed( None if unknown_tasks else list( tasks ), list( reports ), list( tickets ), look, NOW )


def build_state( verdict, queue_length=0, hold=None, pokes=0, enabled=True ):
    """Ensures: returns a TurnEndState at NOW."""
    return TurnEndState( queue_length=queue_length, verdict=verdict, hold=hold, pokes_this_tick=pokes, now=NOW, pokes_enabled=enabled )


def test_queued_message_wins():
    assert decide_turn_end( build_state( build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] ), queue_length=2 ) ).outcome == START_QUEUED


def test_nothing_owed_idles():
    assert decide_turn_end( build_state( build_verdict() ) ).outcome == NOT_OWED
    assert is_hibernation_allowed( decide_turn_end( build_state( build_verdict() ) ) )


def test_owed_row_pokes_once_per_tick():
    verdict  = build_verdict( tasks=[ { "id": "t1", "status": "in_progress", "title": "port the gate" } ] )
    decision = decide_turn_end( build_state( verdict ) )
    assert decision.outcome == POKE and decision.uncovered[ 0 ].id == "t1"
    assert decide_turn_end( build_state( verdict, pokes=1 ) ).outcome == CAP_REACHED
    assert not is_hibernation_allowed( decision )


def test_live_reports_owe_a_manager():
    verdict = build_verdict( reports=[ "a1b2c3d4" ], look=NOW )
    assert [ item.kind for item in verdict.items ] == [ "report" ]
    later = build_verdict( reports=[ "a1b2c3d4" ], look=NOW - 601 )
    assert [ item.kind for item in later.items ] == [ "report", "verification" ]


def test_hold_covers_the_owed_set_at_declaration():
    verdict = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] )
    hold    = declare_hold( "waiting on the reviewer", 900, NOW, verdict )
    assert decide_turn_end( build_state( verdict, hold=hold ) ).outcome == HONORED
    more     = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" }, { "id": "t2", "status": "pending" } ] )
    decision = decide_turn_end( build_state( more, hold=hold ) )
    assert decision.outcome == POKE and [ item.id for item in decision.uncovered ] == [ "t2" ]      # unrelated work pokes through


def test_due_ticket_pokes_through_a_hold():
    verdict = build_verdict( tickets=[ { "id": "ask-9", "kind": "ask", "due": NOW - 1 } ] )
    hold    = declare_hold( "long external job", 900, NOW, verdict )
    assert decide_turn_end( build_state( verdict, hold=hold ) ).outcome == POKE


def test_expired_hold_is_not_honored():
    verdict = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] )
    hold    = declare_hold( "x", 100, NOW - 200, verdict )
    assert decide_turn_end( build_state( verdict, hold=hold ) ).outcome == POKE


def test_store_outage_is_unknown_never_not_owed():
    decision = decide_turn_end( build_state( build_verdict( unknown_tasks=True ) ) )
    assert decision.outcome == UNKNOWN and not is_hibernation_allowed( decision )


def test_stalled_after_three_unproductive_pokes_and_mute():
    assert not is_stalled( [ { "progress": False } ] * 2 )
    assert is_stalled( [ { "progress": True } ] + [ { "progress": False } ] * 3 )
    assert not is_stalled( [ { "progress": False }, { "progress": True }, { "progress": False } ] )
    verdict = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] )
    assert decide_turn_end( build_state( verdict, enabled=False ) ).log == { "suppressed": "pokes off" }
    body = render_poke_block( "19:40:01", verdict.items, goal_line="Your goal: finish your owed work.", sweep=( 3, 7 ) )
    assert body.startswith( "[kernel 19:40:01 poke owed 1]\nDo not stop yet." ) and "3 of 7" in body and body.endswith( "owed work." )
