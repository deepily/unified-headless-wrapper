"""
The bounds, the rules' call, a call's table and the deciding pass: TG-Rules-6 and 7.
"""
import asyncio
import builtins
import subprocess
import threading
from types import SimpleNamespace

import pytest

from uhw_kernel import gate, gate_reader, gate_reading, gate_rules
from uhw_kernel.tests.gate_route_support import GateHarness, build_shell_payload

HOME, FOLDER = "/home/persona", "/w"
ROW = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace=FOLDER, project="x", cgroup_path=None )
Match = gate_reader.RuleMatch


def read_fake( line, folder, home ):
    """Stand in for the trust gate's reader: one act per `;`."""
    return [ gate_reader.Act( part.strip(), tuple( part.split() ), ( part.split()[ 0 ], ), (), (), "", folder ) for part in line.split( ";" ) if part.strip() ]


def build_reading( match_acts=lambda acts, bounds: [], read_acts=read_fake, cap=65536, records=None, cards=None ):
    """Build a `GateReading` at `acts` on a fake trust gate."""
    trust = SimpleNamespace( read_acts=read_acts, match_acts=match_acts )
    records, cards = [] if records is None else records, [] if cards is None else cards
    return gate_reading.GateReading( "acts", trust, cap, HOME, "~/k.key", lambda row: "/main", lambda kind, data: records.append( ( kind, data ) ), cards.append )


def build_call( command, name="run_command", with_acts=False ):
    """Build a call of one command line, by default with no acts."""
    key = { "run_command": "CommandLine" }[ name ]
    return gate_rules.build_gate_call( "agy", name, { key: command }, FOLDER, with_acts=with_acts )


def build_typed_call( text ):
    """Build a call that sends text to a running command."""
    return gate_rules.build_gate_call( "agy", "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": text }, FOLDER, with_acts=False )


def judge( reading, call ):
    """Judge one call and give ( call, matches )."""
    return asyncio.run( reading.judge_call( call, ROW ) )


def build_rules():
    """Return the start's rules."""
    return gate_rules.build_rules( HOME, "~/k.key", "http://localhost:8000", "/s.sock", 1 )


def decide_with( matches, command="ls", store=None ):
    """Decide one command with the trust gate's matches in the table."""
    call = build_call( command, with_acts=True )
    return gate.decide( gate_rules.build_call_table( build_rules(), call, matches, store ), call, ROW )


# the bounds

def test_the_bounds_hold_the_rows_values_and_the_key_file_as_written():
    """Six values from the row and the caller."""
    bounds = gate_reader.build_persona_bounds( ROW, HOME, "~/.lupin/k", "/main" )
    assert ( bounds.persona_id, bounds.role, bounds.worktree, bounds.main_checkout, bounds.home, bounds.key_file ) == ( "p1", "implementer", FOLDER, "/main", HOME, "~/.lupin/k" )


def test_building_the_bounds_reads_nothing_and_each_function_reads_when_called( monkeypatch ):
    """No process and no file at the build; the branch and the processes are read on the call."""
    def refuse( *a, **k ):
        """Fail if anything is read."""
        raise AssertionError( "read at build" )
    monkeypatch.setattr( subprocess, "run", refuse )
    monkeypatch.setattr( builtins, "open", refuse )
    asked = []
    row    = SimpleNamespace( **{ **vars( ROW ), "cgroup_path": "/g" } )
    bounds = gate_reader.build_persona_bounds( row, HOME, "k", "/main", read_text=lambda path: asked.append( path ) or "12\n34\n",
                                               git=lambda *a: asked.append( a ) or SimpleNamespace( returncode=0, stdout="wip\n", stderr="" ) )
    assert asked == []
    assert bounds.list_own_processes() == [ 12, 34 ] and bounds.find_branch() == "wip"
    assert asked == [ "/g/cgroup.procs", ( FOLDER, "symbolic-ref", "--quiet", "--short", "HEAD" ) ]


def test_no_scope_and_a_detached_tree_give_none():
    """A row with no control group, and git's exit 1."""
    bounds = gate_reader.build_persona_bounds( ROW, HOME, "k", "/main", git=lambda *a: SimpleNamespace( returncode=1, stdout="", stderr="" ) )
    assert bounds.list_own_processes() is None and bounds.find_branch() is None


# the rules' call

def call_once( match_acts, seconds=1.0 ):
    """Run one guarded rules' call."""
    async def run():
        """Run the guarded calls on the loop."""
        return await gate_reader.call_rules( match_acts, [], None, gate_reader.GuardPool( 4, "t" ), seconds )
    return asyncio.run( run() )


def test_a_good_answer_passes_through():
    """A list of matches with known modes, another package's record among them."""
    assert call_once( lambda a, b: [ Match( "history", "ask", "x", ( "history", ) ) ] ) == [ Match( "history", "ask", "x", ( "history", ) ) ]


@pytest.mark.parametrize( "function, word", [ ( lambda a, b: 1 / 0, "ZeroDivisionError" ), ( lambda a, b: None, gate_reader.NO_MATCHES ),
                                             ( lambda a, b: [ Match( "x", "warn", "y", None ) ], gate_reader.NO_MATCHES ), ( lambda a, b: [ ( "x", ) ], gate_reader.NO_MATCHES ) ] )
def test_a_failed_function_gives_gate_rules_failed_in_enforce( function, word ):
    """A raise, a wrong return and an unknown mode refuse under `gate_rules_failed`."""
    found = call_once( function )
    assert [ ( match.rule, match.mode ) for match in found ] == [ ( "gate_rules_failed", "enforce" ) ]
    assert word in found[ 0 ].text and "do not rephrase it: tell your manager" in found[ 0 ].text


def test_a_late_function_gives_gate_rules_failed():
    """The budget's end refuses."""
    release = threading.Event()
    found = call_once( lambda a, b: release.wait(), seconds=0.05 )
    release.set()
    assert gate_reader.LATE_RULES in found[ 0 ].text


# the table of a call

def test_matches_are_read_after_the_kernels_rules_of_their_mode():
    """A kernel rule's text wins; a trust match decides where no kernel rule does."""
    failed = gate_reader.build_failed_match( "x" )
    assert decide_with( [ failed ], "psql -h x" ).rule == "database"
    assert decide_with( [ failed ], "ls" ).reason == f"gate_rules_failed: {failed.text}"
    assert decide_with( [ Match( "opaque", "enforce", "no", None ) ] ).reason == "opaque: no"
    observed = decide_with( [ Match( "credential_print", "observe", "note", None ) ] )
    assert ( observed.allowed, observed.reason ) == ( True, "credential_print: note" )


def test_each_match_keeps_its_own_text_and_key():
    """Two matches of different rules, each bound when its rule is made."""
    matches = [ Match( "history", "ask", "first", ( "history", "a" ) ), Match( "other", "ask", "second", ( "other", "b" ) ) ]
    table   = gate_rules.build_call_table( [], build_call( "ls", with_acts=True ), matches, store=object() )
    assert [ rule.match( None, ROW ) for rule in table ] == [ "first", "second" ]
    keys = [ cell.cell_contents for rule in table for cell in rule.consult.__closure__ if callable( cell.cell_contents ) ]
    assert [ find( None, ROW ) for find in keys ] == [ ( "history", "a" ), ( "other", "b" ) ]


def test_an_ask_match_with_no_store_refuses_plainly_and_with_one_opens_a_ticket():
    """The kernel's own sentence; with a store the ticket carries the match's key."""
    ask = [ Match( "history", "ask", "history rewrite", ( "history", FOLDER, "rebase", "main" ) ) ]
    assert decide_with( ask ).reason == f"history: {gate.NO_STORE_REASON}"
    opened = []

    class Store:
        """A ticket store that keeps what it opens."""
        def find( self, persona_id, rule, key ):
            """Find no ticket."""
            return None

        def open( self, persona_id, rule, key, question ):
            """Open a ticket."""
            opened.append( ( persona_id, rule, key ) )
            return gate_rules.Ticket( "t-1", "pending" )

        def has_open_ticket( self, persona_id ):
            """Say whether the persona has a ticket."""
            return any( entry[ 0 ] == persona_id for entry in opened )

    store = Store()
    assert decide_with( ask, store=store ).ticket == "t-1" and opened == [ ( "p1", "history", ask[ 0 ].key ) ]
    assert store.has_open_ticket( "p1" )


def test_a_call_with_a_command_and_no_acts_is_refused():
    """The kernel's own mistake fails closed."""
    call = build_call( "ls" )
    decision = gate.decide( gate_rules.build_call_table( build_rules(), call, [] ), call, ROW )
    assert ( decision.allowed, decision.rule ) == ( False, "gate_rules_failed" )


# the deciding pass

def test_match_acts_is_called_once_for_each_line_and_a_repeated_rule_keeps_its_first():
    """Both shapes, a command and typed text; a rule named for two lines is kept once."""
    seen = []
    def match_acts( acts, bounds ):
        """Note the lines given and match history."""
        seen.append( [ act.text for act in acts ] )
        return [ Match( "history", "ask", f"line {len( seen )}", ( "history", ) ) ]
    reading = build_reading( match_acts )
    for call, line in ( ( build_call( "ls; pwd" ), [ "ls", "pwd" ] ), ( build_typed_call( "whoami" ), [ "whoami" ] ) ):
        del seen[ : ]
        judged, matches = judge( reading, call )
        assert seen == [ line ] and [ act.text for act in judged.acts[ 0 ] ] == line and matches[ 0 ].text == "line 1"
    assert gate_reader.join_matches( [ [ Match( "a", "enforce", "one", None ) ], [ Match( "a", "enforce", "two", None ), Match( "b", "enforce", "x", None ) ] ] ) == [
        Match( "a", "enforce", "one", None ), Match( "b", "enforce", "x", None ) ]


def test_a_line_over_the_cap_is_one_opaque_act_and_the_reader_is_not_called():
    """A line at the cap is read; one byte over is opaque with the reason."""
    read = []
    reading = build_reading( read_acts=lambda *a: read.append( a ) or read_fake( *a ), cap=8 )
    judge( reading, build_call( "ls abcde" ) )
    judged, _ = judge( reading, build_call( "ls abcdef" ) )
    assert len( read ) == 1 and [ act.opaque for act in judged.acts[ 0 ] ] == [ "the command line is longer than 8 bytes" ]


def test_a_late_reader_gives_the_opaque_act_and_the_rules_are_not_called( monkeypatch ):
    """A line past the budget is one opaque act; what refuses it is open (the report)."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release, matched = threading.Event(), []
    reading = build_reading( lambda a, b: matched.append( a ) or [], read_acts=lambda *a: release.wait() )
    judged, _ = judge( reading, build_call( "ls" ) )
    release.set()
    assert [ act.opaque for act in judged.acts[ 0 ] ] == [ gate_reader.LATE_READER ] and matched == []


def test_the_budget_is_one_for_every_line( monkeypatch ):
    """The second line of a call whose first spends the budget is not read."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release, read = threading.Event(), []
    def read_acts( line, folder, home ):
        """Note the line, then hang."""
        read.append( line )
        release.wait()
    reading = build_reading( read_acts=read_acts )
    call = gate_rules.GateCall( "agy", "run_command", "run_command", False,
                                tuple( { "shape": "shell", "tool": "run_command", "arguments": { "command": line, "cwd": None } } for line in ( "first", "second" ) ) )
    judged, _ = judge( reading, call )
    release.set()
    assert read == [ "first" ] and [ acts[ 0 ].opaque for acts in judged.acts ] == [ gate_reader.LATE_READER ] * 2


def test_a_slow_match_acts_within_the_budget_refuses( monkeypatch ):
    """A fast reader and a slow function: the budget ends in the rules."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release = threading.Event()
    _, matches = judge( build_reading( lambda a, b: release.wait() ), build_call( "ls" ) )
    release.set()
    assert [ match.rule for match in matches ] == [ "gate_rules_failed" ]


def test_a_stuck_pool_is_told_once_with_one_card_and_refuses_the_rules( monkeypatch ):
    """Four held workers: an opaque act, `gate_rules_failed`, one record and one card."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.05 )
    release, records, cards = threading.Event(), [], []
    reading = build_reading( read_acts=lambda *a: release.wait(), records=records, cards=cards )

    async def run():
        """Hold the four workers, then judge two more calls."""
        for _ in range( 4 ): await reading.judge_call( build_call( "ls" ), ROW )
        monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 3 )
        began = asyncio.get_running_loop().time()
        found = [ await reading.judge_call( build_call( "ls" ), ROW ) for _ in range( 2 ) ]
        return found, asyncio.get_running_loop().time() - began

    found, took = asyncio.run( run() )
    release.set()
    judged, matches = found[ 0 ]
    assert took < 1 and [ act.opaque for act in judged.acts[ 0 ] ] == [ gate_reader.LATE_READER ] and [ match.rule for match in matches ] == [ "gate_rules_failed" ]
    assert records == [ ( "gate.reader_stuck", { "workers": 4 } ) ]
    assert cards == [ { "message": "The tool gate's reader is stuck. Every shell command is refused until the kernel is restarted.", "priority": "high", "type": "alert" } ]


# the route

def post( tmp_path, monkeypatch, reading, command ):
    """Post one shell call to a harness whose gate reads by `reading`."""
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    harness = GateHarness( tmp_path )
    harness.services.gate_reading = reading
    return asyncio.run( harness.post_gate( build_shell_payload( command ) ) ).json()


def test_under_acts_the_route_decides_with_the_trust_gates_matches( tmp_path, monkeypatch ):
    """The match of the fake refuses the call with its rule's name."""
    reply = post( tmp_path, monkeypatch, build_reading( lambda a, b: [ Match( "opaque", "enforce", "no", None ) ] ), "ls" )
    assert ( reply[ "allow" ], reply[ "rule" ], reply[ "reason" ] ) == ( False, "opaque", "opaque: no" )


def test_a_call_the_first_rules_refuse_is_still_matched_once_for_each_line( tmp_path, monkeypatch ):
    """The contract's rule refuses old tools, and `match_acts` was still called for the line."""
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    seen    = []
    harness = GateHarness( tmp_path, client_api=0 )
    harness.services.gate_reading = build_reading( lambda a, b: seen.append( a ) or [] )
    reply = asyncio.run( harness.post_gate( build_shell_payload( "ls" ) ) ).json()
    assert reply[ "rule" ] == "contract" and len( seen ) == 1
