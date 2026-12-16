"""
Reference tests for the turn-end policy in uhw_kernel.turn_end.

Covers queued messages, owed-work evaluation, hold behavior, poke capping, stall detection, and poke block rendering.
"""

from uhw_kernel.turn_end import ( CAP_REACHED, HONORED, NOT_OWED, POKE, START_QUEUED, UNKNOWN, TurnEndState, decide_turn_end,
                                  declare_hold, evaluate_owed, is_hibernation_allowed, is_stalled, render_poke_block )

NOW = 1_000_000.0


def build_verdict( tasks=(), reports=(), tickets=(), look=None, unknown_tasks=False ):
    """
    Return the verdict of evaluate_owed over the given rows at the module timestamp.

    Ensures:
        - passes None for tasks when unknown_tasks is true, otherwise a list of tasks
        - returns the verdict produced by evaluate_owed

    Raises:
        - nothing
    """
    return evaluate_owed( None if unknown_tasks else list( tasks ), list( reports ), list( tickets ), look, NOW, 600 )


def build_state( verdict, queue_length=0, hold=None, pokes=0, enabled=True ):
    """
    Build a TurnEndState at the module's fixed timestamp.

    Ensures:
        - returns a TurnEndState with the given fields and the module's fixed timestamp

    Raises:
        - nothing
    """
    return TurnEndState( queue_length=queue_length, verdict=verdict, hold=hold, pokes_this_tick=pokes, now=NOW, pokes_enabled=enabled, poke_cap=1 )


def test_queued_message_wins():
    """
    Verify that queued messages take precedence over an in-progress task at turn end.

    Ensures:
        - The turn-end decision selects the queued message when tasks remain in progress and the queue is non-empty.

    Raises:
        - AssertionError when the turn-end outcome does not start the queued message.
    """
    assert decide_turn_end( build_state( build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] ), queue_length=2 ) ).outcome == START_QUEUED


def test_nothing_owed_idles():
    """
    Verify that a default turn state yields a not-owed outcome and allows hibernation.

    Ensures:
        - The turn-end decision outcome is not owed for a default state and verdict.
        - Hibernation is allowed for that turn-end decision.

    Raises:
        - AssertionError when either turn-end expectation fails.
    """
    assert decide_turn_end( build_state( build_verdict() ) ).outcome == NOT_OWED
    assert is_hibernation_allowed( decide_turn_end( build_state( build_verdict() ) ) )


def test_owed_row_pokes_once_per_tick():
    """
    Verify that an in-progress task triggers one poke per tick before hitting the cap.

    Ensures:
        - The first turn-end decision returns a poke outcome listing the uncovered task.
        - A second decision with one prior poke returns the cap-reached outcome.
        - Hibernation is disallowed for the poke decision.

    Raises:
        - AssertionError when any turn-end decision assertion fails.
    """
    verdict  = build_verdict( tasks=[ { "id": "t1", "status": "in_progress", "title": "port the gate" } ] )
    decision = decide_turn_end( build_state( verdict ) )
    assert decision.outcome == POKE and decision.uncovered[ 0 ].id == "t1"
    assert decide_turn_end( build_state( verdict, pokes=1 ) ).outcome == CAP_REACHED
    assert not is_hibernation_allowed( decision )


def test_live_reports_owe_a_manager():
    """
    Verify that live reports emit a verification item when look is 601 seconds in the past.

    Ensures:
        - build_verdict returns only a report item for a current look timestamp.
        - build_verdict returns report and verification items when look is 601 seconds older.

    Raises:
        - AssertionError when the returned verdict item kinds do not match expectations.
    """
    verdict = build_verdict( reports=[ "a1b2c3d4" ], look=NOW )
    assert [ item.kind for item in verdict.items ] == [ "report" ]
    later = build_verdict( reports=[ "a1b2c3d4" ], look=NOW - 601 )
    assert [ item.kind for item in later.items ] == [ "report", "verification" ]


def test_hold_covers_the_owed_set_at_declaration():
    """
    Verify that a declared hold covers only the tasks owed at declaration time.

    A hold declared against one in-progress task honors turn end for that task. Adding a second pending task triggers a poke that lists only the new task as uncovered.

    Ensures:
        - Turn end is honored when the verdict matches the tasks held at declaration.
        - Turn end pokes with the added task as uncovered when new work appears.

    Raises:
        - AssertionError when the hold fails to honor declared tasks or covers new ones.
    """
    verdict = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] )
    hold    = declare_hold( "waiting on the reviewer", 900, NOW, verdict, 14400 )
    assert decide_turn_end( build_state( verdict, hold=hold ) ).outcome == HONORED
    more     = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" }, { "id": "t2", "status": "pending" } ] )
    decision = decide_turn_end( build_state( more, hold=hold ) )
    assert decision.outcome == POKE and [ item.id for item in decision.uncovered ] == [ "t2" ]      # unrelated work pokes through


def test_due_ticket_pokes_through_a_hold():
    """
    Verify that a due ticket produces a poke outcome even while a hold is active.

    Ensures:
        - Asserts that `decide_turn_end` returns a poke outcome when a ticket is past due during an active hold.

    Raises:
        - AssertionError when the turn-end decision does not return a poke outcome.
    """
    verdict = build_verdict( tickets=[ { "id": "ask-9", "kind": "ask", "due": NOW - 1 } ] )
    hold    = declare_hold( "long external job", 900, NOW, verdict, 14400 )
    assert decide_turn_end( build_state( verdict, hold=hold ) ).outcome == POKE


def test_expired_hold_is_not_honored():
    """
    Verify that an expired hold results in a poke outcome at turn end.

    Ensures:
        - Asserts `decide_turn_end` returns a poke outcome when the hold has expired.

    Raises:
        - AssertionError when the turn-end outcome is not a poke.
    """
    verdict = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] )
    hold    = declare_hold( "x", 100, NOW - 200, verdict, 14400 )
    assert decide_turn_end( build_state( verdict, hold=hold ) ).outcome == POKE


def test_store_outage_is_unknown_never_not_owed():
    """
    Verify that unknown tasks produce an unknown outcome and block hibernation.

    Ensures:
        - `decide_turn_end` returns an unknown outcome when `unknown_tasks` is true.
        - `is_hibernation_allowed` returns false for that decision.

    Raises:
        - AssertionError when the outcome is not unknown or hibernation is allowed.
    """
    decision = decide_turn_end( build_state( build_verdict( unknown_tasks=True ) ) )
    assert decision.outcome == UNKNOWN and not is_hibernation_allowed( decision )


def test_stalled_after_three_unproductive_pokes_and_mute():
    """
    Verify stall detection, mute suppression, and poke block rendering.

    Ensures:
        - `is_stalled` requires three consecutive unproductive pokes and resets on progress.
        - `decide_turn_end` logs suppression when pokes are disabled.
        - `render_poke_block` includes the header, sweep progress, and goal line.

    Raises:
        - AssertionError when any assertion fails.
    """
    assert not is_stalled( [ { "progress": False } ] * 2, 3 )
    assert is_stalled( [ { "progress": True } ] + [ { "progress": False } ] * 3, 3 )
    assert not is_stalled( [ { "progress": False }, { "progress": True }, { "progress": False } ], 3 )
    verdict = build_verdict( tasks=[ { "id": "t1", "status": "in_progress" } ] )
    assert decide_turn_end( build_state( verdict, enabled=False ) ).log == { "suppressed": "pokes off" }
    body = render_poke_block( "19:40:01", verdict.items, goal_line="Your goal: finish your owed work.", sweep=( 3, 7 ) )
    assert body.startswith( "[kernel 19:40:01 poke owed 1]\nDo not stop yet." ) and "3 of 7" in body and body.endswith( "owed work." )
