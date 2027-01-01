"""
Tests of decisions 28 and 30: the settling of rows in passage, and `has_room_to_wake`.

The reference module's tests for these rules (`inbound_fault_rulings.py`), brought to where the rules live.
The settling and the living engine are in `lifecycle.py`; the room to wake is in `capacity.py`.
The undelivered message's tests are Inbox-10's.
"""
import pytest

from uhw_kernel.capacity import has_room_to_wake
from uhw_kernel.lifecycle import ( PASSAGE_STATES, SETTLED_KIND, SPAWN_DETAIL, SPAWN_REASON, STOPPED_WORD, build_dismissed_fields,
                                   build_failed_spawn_fields, is_engine_living, settle_row_in_passage )
from uhw_kernel.session_log import CATALOGUE

STATES        = ( "provisioning", "idle", "busy", "awaiting_human", "quota_blocked", "login_held", "interrupting", "respawning", "respinning", "dismissing", "hibernated", "closed" )
SPAWN_REASONS = ( "engine_refused", "engine_silent", "voice_persona_unavailable", "worktree_refused", "engine_vetting_failed", "box_refused", "hook_check_failed", "configuration", "protected_folder_refused" )


def refuse_call():
    """
    Stand in for the budget when the rule must not ask it.

    Raises:
        - AssertionError always
    """
    raise AssertionError( "the budget was asked" )


# ---- the rows in passage

def test_three_states_are_states_of_passage():
    """Ensures: the three states, and each is a state the registry knows."""
    assert PASSAGE_STATES == ( "provisioning", "dismissing", "respinning" )
    assert set( PASSAGE_STATES ) < set( STATES )


def test_every_other_state_is_left_to_the_plan():
    """Ensures: no row outside the three states is settled."""
    for state in STATES:
        if state not in PASSAGE_STATES: assert settle_row_in_passage( state, "c-1", 10.0, None ) is None, state


def test_provisioning_is_a_failed_spawn_with_no_sixth_word():
    """Ensures: a row found `provisioning` closes as a failed spawn, ruled reason and detail."""
    fields, record = settle_row_in_passage( "provisioning", None, 10.0, None )
    assert fields[ "state" ] == "closed" and fields[ "closed_at" ] == 10.0
    assert fields[ "closed_reason" ] == "spawn failed: engine_refused"
    assert fields[ "spawn" ] == { "status": "failed", "reason": SPAWN_REASON, "detail": SPAWN_DETAIL }
    assert SPAWN_REASON in SPAWN_REASONS and SPAWN_DETAIL == "kernel stopped during the spawn"
    assert record == { "found": "provisioning", "left": "closed", "engine_stopped": None }


def test_dismissing_is_finished():
    """Ensures: a row found `dismissing` is closed as dismissed with `dismiss.status` done."""
    fields, record = settle_row_in_passage( "dismissing", "c-1", 11.0, "killed" )
    assert ( fields[ "state" ], fields[ "closed_reason" ], fields[ "closed_at" ] ) == ( "closed", "dismissed", 11.0 )
    assert fields[ "dismiss" ] == { "status": "done", "stop": "killed" }
    assert record == { "found": "dismissing", "left": "closed", "engine_stopped": "killed" }


def test_respinning_is_idle_and_says_whether_the_conversation_was_kept():
    """Ensures: a row found `respinning` is idle; the record says if a conversation was kept."""
    fields, record = settle_row_in_passage( "respinning", None, 12.0, None )
    assert fields == { "state": "idle", "process_id": None } and record[ "conversation_kept" ] is False
    fields, record = settle_row_in_passage( "respinning", "c-1", 12.0, None )
    assert "conversation_id" not in fields                                      # left as found
    assert record[ "conversation_kept" ] is True and record[ "left" ] == "idle"


def test_no_settled_row_names_a_process():
    """Ensures: every settled row has no process, so the reattach plan takes none of them."""
    for state in PASSAGE_STATES: assert settle_row_in_passage( state, "c-1", 1.0, "killed" )[ 0 ][ "process_id" ] is None, state


def test_a_settled_row_that_is_closed_holds_no_socket():
    """Ensures: a settled `provisioning` or `dismissing` row is closed."""
    for state in ( "provisioning", "dismissing" ): assert settle_row_in_passage( state, None, 1.0, None )[ 0 ][ "state" ] == "closed"


def test_the_record_kind_is_in_the_catalogue():
    """Ensures: `registry.row_settled` is the kind, and the log's closed catalogue holds it."""
    assert SETTLED_KIND == "registry.row_settled" and SETTLED_KIND in CATALOGUE


def test_the_settled_shapes_are_the_built_closings():
    """Ensures: a settled row's fields come from the failed spawn's and the dismissal's builders."""
    assert settle_row_in_passage( "provisioning", None, 5.0, None )[ 0 ] == build_failed_spawn_fields( 5.0, "engine_refused", SPAWN_DETAIL )
    assert settle_row_in_passage( "dismissing", None, 5.0, "killed" )[ 0 ] == build_dismissed_fields( 5.0, "killed" )
    assert "detail" not in build_failed_spawn_fields( 5.0, "worktree_refused" )[ "spawn" ]


# ---- the room to wake

def test_a_persona_with_a_process_has_room_and_the_budget_is_not_asked():
    """Ensures: a persona with a process has room whatever its state."""
    assert has_room_to_wake( 4242, "hibernated", refuse_call ) is True


def test_every_state_but_hibernated_has_room_and_the_budget_is_not_asked():
    """Ensures: only a hibernated persona has given up its room."""
    for state in STATES:
        if state != "hibernated": assert has_room_to_wake( None, state, refuse_call ) is True, state


def test_a_hibernated_persona_asks_the_budget():
    """Ensures: a hibernated persona has room when at least one more engine fits."""
    assert has_room_to_wake( None, "hibernated", lambda: 1 ) is True
    assert has_room_to_wake( None, "hibernated", lambda: 3 ) is True
    assert has_room_to_wake( None, "hibernated", lambda: 0 ) is False


def test_a_full_host_after_a_restart_still_wakes_its_own():
    """Ensures: on a full host after a restart, no persona without a process is deferred."""
    for state in ( "idle", "idle", "awaiting_human", "idle" ): assert has_room_to_wake( None, state, lambda: 0 ) is True


# ---- a living engine

def test_a_process_that_exists_with_its_three_pipes_handed_back_is_living():
    """Ensures: the reattach plan's test, all three parts true."""
    assert is_engine_living( 4242, True, True ) is True


def test_a_process_number_alone_is_never_living():
    """Ensures: a process with no pipes handed back is not living."""
    assert is_engine_living( 4242, True, False ) is False


def test_pipes_with_no_process_are_not_a_living_engine():
    """Ensures: pipes handed back for a process that is gone are not living."""
    assert is_engine_living( 4242, False, True ) is False


def test_a_row_that_names_no_process_has_no_living_engine():
    """Ensures: a row with no process is never living."""
    assert is_engine_living( None, True, True ) is False


@pytest.mark.parametrize( "pipes, word", [ ( True, "killed" ), ( False, None ) ] )
def test_a_living_engine_is_killed_and_the_record_says_so( pipes, word ):
    """Ensures: `dismiss.stop` and `engine_stopped` read `killed` for a living engine only."""
    stopped = STOPPED_WORD if is_engine_living( 4242, True, pipes ) else None
    fields, record = settle_row_in_passage( "dismissing", "c-1", 100.0, stopped )
    assert ( fields[ "dismiss" ][ "stop" ], record[ "engine_stopped" ] ) == ( word, word )
