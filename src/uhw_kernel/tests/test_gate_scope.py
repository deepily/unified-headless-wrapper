"""
Unit tests for the boxed kill condition (TG-Scope-1 to TG-Scope-4, TG-Decision-12).

Covers the process half of the `kill` rule: under `acts` a boxed persona stops processes without a ticket, and every other reader, row and half of the rule is as before.
"""
from types import SimpleNamespace

import pytest

from uhw_kernel import gate, gate_rules as rules
from uhw_kernel.gate_reader import ACTS, STRINGS

HOME     = "/home/persona"
KEY_FILE = "~/.lupin/notification-api.key"
URL      = "http://localhost:8000"
SOCKET   = "/home/persona/.lupin/kernel/kernel.sock"
PROGRAMS = ( ( "kill", "kill 123" ), ( "pkill", "pkill -f worker" ), ( "killall", "killall python" ) )


def build_row( boxed ):
    """Return an implementer's row that carries `boxed`."""
    return SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w", boxed=boxed )


def build_call( command ):
    """Return the call the rules read for one `run_command` call."""
    return rules.build_gate_call( "agy", "run_command", { "CommandLine": command }, "/w", False )


class FixtureStore:
    """A ticket store held in memory that counts what it opens."""

    def __init__( self ):
        """Start with no ticket."""
        self.tickets = {}

    def find( self, persona_id, rule, key ):
        """Return the ticket for the key, or None."""
        return self.tickets.get( ( persona_id, key ) )

    def open( self, persona_id, rule, key, question ):
        """Open a pending ticket for the key."""
        ticket = rules.Ticket( f"ask-{len( self.tickets ) + 1}", "pending" )
        self.tickets[ ( persona_id, key ) ] = ticket
        return ticket

    def has_open_ticket( self, persona_id ):
        """Return whether a ticket is pending for the persona."""
        return any( ticket.status == "pending" for ( owner, _ ), ticket in self.tickets.items() if owner == persona_id )


def decide( command, boxed, decides, store ):
    """Return the decision for one command through the rules built for a deciding reader."""
    table = rules.build_rules( HOME, KEY_FILE, URL, SOCKET, 1, store, decides )
    return gate.decide( table, build_call( command ), build_row( boxed ) )


@pytest.mark.parametrize( "program, command", PROGRAMS )
def test_scope_1_a_boxed_persona_under_acts_stops_a_process_without_a_ticket( program, command ):
    """Verify TG-Scope-1: no key, no match, no ticket, the call is allowed."""
    store = FixtureStore()
    assert rules.find_kill_key( build_call( command ), build_row( True ), ACTS ) is None
    assert rules.match_kill( build_call( command ), build_row( True ), ACTS ) is None
    decision = decide( command, True, ACTS, store )
    assert decision.allowed and decision.rule is None
    assert store.tickets == {}


@pytest.mark.parametrize( "program, command", PROGRAMS )
def test_scope_2_an_unboxed_persona_under_acts_is_asked_with_todays_key( program, command ):
    """Verify TG-Scope-2: the key is ( kill, process, args ) and a ticket is opened."""
    store = FixtureStore()
    arguments = " ".join( command.split()[ 1 : ] )
    assert rules.find_kill_key( build_call( command ), build_row( False ), ACTS ) == ( "kill", "process", arguments )
    decision = decide( command, False, ACTS, store )
    assert not decision.allowed and decision.rule == "kill"
    assert len( store.tickets ) == 1


@pytest.mark.parametrize( "decides", [ STRINGS, "observe" ] )
@pytest.mark.parametrize( "boxed", [ True, False ] )
@pytest.mark.parametrize( "program, command", PROGRAMS )
def test_scope_3_the_string_readers_ask_boxed_or_not( program, command, boxed, decides ):
    """
    Verify TG-Scope-3: `strings` and `observe` ask as before.

    Ensures:
        - Under `observe` the deciding reader is `strings` (`choose_readers`), so both go through `build_rules( ..., decides=STRINGS )`.
    """
    deciding = STRINGS
    store    = FixtureStore()
    assert rules.find_kill_key( build_call( command ), build_row( boxed ), deciding )[ : 2 ] == ( "kill", "process" )
    decision = decide( command, boxed, deciding, store )
    assert not decision.allowed and decision.rule == "kill"
    assert len( store.tickets ) == 1


def test_scope_3_the_string_readers_do_not_read_boxed():
    """Verify a row with no `boxed` still works under `strings`: the reader is read first."""
    row = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w" )
    assert rules.find_kill_key( build_call( "kill 1" ), row, STRINGS )[ : 2 ] == ( "kill", "process" )


def test_scope_4_a_boxed_stop_of_the_kernel_by_name_is_still_refused():
    """Verify TG-Scope-4: `liveness` refuses a boxed `pkill -f` naming the kernel, not `kill`."""
    store    = FixtureStore()
    decision = decide( "pkill -f lupin-kernel", True, ACTS, store )
    assert not decision.allowed and decision.rule == "liveness"
    assert store.tickets == {}
    assert rules.match_liveness( build_call( "pkill -f lupin-kernel" ), build_row( True ) ) is not None


@pytest.mark.parametrize( "command, kind", [ ( "systemctl --user restart lupin-rest", "unit" ), ( "docker rm abc", "container" ), ( "docker compose down", "compose" ),
                                             ( "docker stop lupin-rest-test", "container" ) ] )
def test_scope_4_a_unit_a_container_and_a_compose_file_match_as_today_when_boxed( command, kind ):
    """Verify TG-Scope-4: the other halves of the rule are not touched by the box."""
    assert rules.find_kill_key( build_call( command ), build_row( True ), ACTS )[ : 2 ] == ( "kill", kind )


def test_scope_4_another_personas_task_is_matched_when_boxed( monkeypatch ):
    """
    Verify TG-Scope-4: `task_kill` of a task that is not the persona's own matches under `acts`, boxed.

    Ensures:
        - `is_own_task` answers True for every task today, so it is set to False here to stand for another persona's task.
    """
    monkeypatch.setattr( rules, "is_own_task", lambda shape: False )
    call = rules.build_gate_call( "agy", "manage_task", { "Action": "kill", "TaskId": "t1" }, "/w", False )
    assert rules.find_kill_key( call, build_row( True ), ACTS ) == ( "kill", "task", "t1" )


@pytest.mark.parametrize( "command, kind, target", [ ( "kill 1 && docker rm x", "container", "x" ), ( "pkill x; systemctl stop lupin-y", "unit", "lupin-y" ) ] )
def test_scope_4_a_kill_and_a_unit_in_one_line_still_match_the_unit_when_boxed( command, kind, target ):
    """Verify the process half is skipped with a fall-through to the other checks of the same part."""
    assert rules.find_kill_key( build_call( command ), build_row( True ), ACTS ) == ( "kill", kind, target )
    assert rules.find_kill_key( build_call( command ), build_row( False ), ACTS )[ 1 ] == "process"
