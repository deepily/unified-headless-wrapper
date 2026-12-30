"""
Under `acts` a command line is read and judged, or refused.

The twelve cases of the reference module of the tool approvals spec's last amendment, run against `GateReading.judge_call`, `read_guarded` and `call_rules`.
"""
import asyncio
import importlib
import threading
from types import SimpleNamespace

import pytest

from uhw_kernel import gate, gate_reader, gate_reading, gate_rules
from uhw_kernel.tests import test_gate_corpus
from uhw_kernel.tests.test_gate_reading import FOLDER, HOME, ROW, Match, build_call, build_reading, build_rules, read_fake

plain_reader_tables = importlib.import_module( "uhw_trust_gate.plain_reader_tables" ) if not test_gate_corpus.MISSING else None     # the trust gate's own words; absent on a branch without it

NOT_ASKED   = "they were not asked in time"
KEYLESS_ASK = "they returned an ask with no key"
NO_COMMAND  = "the reader found no command in this line"


def match_like_the_trust_gate( acts, bounds ):
    """Stand in for the trust gate's rules: an opaque act is refused and `history` asks."""
    for act in acts:
        if act.opaque: return [ Match( "opaque", "enforce", f"the gate cannot read this: {act.opaque}", None ) ]
    if any( "history" in act.programs for act in acts ): return [ Match( "history", "ask", "rewrites history", ( "history", "x" ) ) ]
    return []


def read_nothing( line, folder, home ):
    """Stand in for a reader that reads a line to no act."""
    return []


def judge_line( line, read=read_fake, match=match_like_the_trust_gate ):
    """Judge one line under `acts` on the real budget and give ( acts of the line, matches )."""
    judged, matches = asyncio.run( build_reading( match, read_acts=read ).judge_call( build_call( line ), ROW ) )
    return judged.acts[ 0 ], matches


def is_refused( matches ):
    """Say whether an enforce match stands, or an ask: no host has a ticket store."""
    return any( match.mode in ( "enforce", "ask" ) for match in matches )


def spend_the_budget_after_reading( monkeypatch, acts_of=lambda line, folder: read_fake( line, folder, HOME ) ):
    """Make the reading return in time and use up the rest of the budget."""
    async def read_slowly( read, line, folder, home, pool, seconds ):
        """Return acts after the budget has ended."""
        await asyncio.sleep( 0.15 )
        return acts_of( line, folder )
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    monkeypatch.setattr( gate_reading, "read_guarded", read_slowly )


def call_rules_with( found ):
    """Give what `call_rules` makes of a function that returns `found`."""
    async def run():
        """Call the rules once."""
        return await gate_reader.call_rules( lambda acts, bounds: found, [], None, gate_reader.GuardPool( 4, "t" ), 1 )
    return asyncio.run( run() )


def test_1_a_line_read_and_judged_in_time_passes_through_the_rules():
    """The ordinary line is matched by no rule and not refused."""
    acts, matches = judge_line( "ls" )
    assert ( acts[ 0 ].programs, matches ) == ( ( "ls", ), [] ) and not is_refused( matches )


def test_2_a_line_the_budget_never_reached_is_refused_as_the_gates_failure( monkeypatch ):
    """No time at the start: the late reader's opaque act and one failed match."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0 )
    acts, matches = judge_line( "ls" )
    assert acts[ 0 ].opaque == gate_reader.LATE_READER
    assert [ ( match.rule, match.mode ) for match in matches ] == [ ( "gate_rules_failed", "enforce" ) ] and NOT_ASKED in matches[ 0 ].text


def test_3_a_late_reader_is_refused_as_the_gates_failure( monkeypatch ):
    """A reader that outlasts the budget gives the opaque act and the failure."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release = threading.Event()
    acts, matches = judge_line( "ls", read=lambda *a: release.wait() )
    release.set()
    assert ( acts[ 0 ].opaque, matches[ 0 ].rule, matches[ 0 ].mode ) == ( gate_reader.LATE_READER, "gate_rules_failed", "enforce" ) and NOT_ASKED in matches[ 0 ].text


def test_4_a_line_read_in_time_with_no_time_for_the_rules_is_refused( monkeypatch ):
    """The acts are the reader's own, and the line is refused all the same."""
    spend_the_budget_after_reading( monkeypatch )
    acts, matches = judge_line( "ls" )
    assert acts[ 0 ].opaque == "" and is_refused( matches ) and NOT_ASKED in matches[ 0 ].text


def test_5_the_rules_are_never_called_without_time( monkeypatch ):
    """Neither a late reader nor a reading that ends the budget lets `match_acts` run."""
    called = []
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0 )
    judge_line( "ls", match=lambda acts, bounds: called.append( acts ) or [] )
    spend_the_budget_after_reading( monkeypatch )
    judge_line( "ls", match=lambda acts, bounds: called.append( acts ) or [] )
    assert called == []


@pytest.mark.parametrize( "line", [ ">> ~/.bashrc", "# only a comment", "x=1", "{ }", "docker rm -f lupin-postgres-test" ] )
def test_6_an_empty_list_for_a_line_that_is_not_blank_is_one_opaque_act_and_refused( line ):
    """One opaque act for the whole line, with the folder given, which the rules refuse."""
    acts, matches = judge_line( line, read=read_nothing )
    assert ( len( acts ), acts[ 0 ].text, acts[ 0 ].opaque, acts[ 0 ].folder ) == ( 1, line, NO_COMMAND, FOLDER )
    assert matches[ 0 ].rule == "opaque" and is_refused( matches )


@pytest.mark.parametrize( "line", [ "", "   ", "\n\t" ] )
def test_7_a_blank_line_keeps_its_empty_list( line ):
    """Nothing but white space is read to no act, and nothing refuses it."""
    async def read():
        """Read the line through the guard."""
        return await gate_reader.read_guarded( read_nothing, line, FOLDER, HOME, gate_reader.GuardPool( 4, "t" ), 1 )
    assert asyncio.run( read() ) == []
    if line:
        acts, matches = judge_line( line, read=read_nothing )
        assert acts == [] and not is_refused( matches )


@pytest.mark.parametrize( "key", [ None, (), "history", [ "history" ] ] )
def test_8_an_ask_with_no_key_is_a_wrong_return( key ):
    """A key is a tuple of at least one item; anything else fails the whole answer."""
    found = call_rules_with( [ Match( "history", "ask", "rewrites history", key ) ] )
    assert [ ( match.rule, match.mode ) for match in found ] == [ ( "gate_rules_failed", "enforce" ) ] and KEYLESS_ASK in found[ 0 ].text


def test_9_an_ask_with_its_key_and_the_other_modes_without_one_stand():
    """Only an ask needs a key."""
    good = [ Match( "history", "ask", "rewrites history", ( "history", "x" ) ), Match( "opaque", "enforce", "t", None ), Match( "credential_print", "observe", "t", None ) ]
    assert call_rules_with( good ) == good


def test_10_one_wrong_match_fails_the_whole_answer():
    """The right matches beside a keyless ask are dropped."""
    found = call_rules_with( [ Match( "opaque", "enforce", "t", None ), Match( "history", "ask", "t", None ) ] )
    assert [ match.rule for match in found ] == [ "gate_rules_failed" ]


def test_11_an_unknown_mode_is_still_a_wrong_return():
    """The old check stands."""
    found = call_rules_with( [ Match( "x", "warn", "t", None ) ] )
    assert [ ( match.rule, match.mode ) for match in found ] == [ ( "gate_rules_failed", "enforce" ) ] and gate_reader.NO_MATCHES in found[ 0 ].text


@pytest.mark.parametrize( "reader", [ read_fake, read_nothing, lambda line, folder, home: release_and_hang( line ) ] )
@pytest.mark.parametrize( "never_reached", [ True, False ] )
def test_12_no_line_passes_for_want_of_an_answer( reader, never_reached, monkeypatch ):
    """Whatever the reader gives and whenever the budget ends, the line is refused."""
    if never_reached: monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0 )
    else: spend_the_budget_after_reading( monkeypatch, lambda line, folder: reader( line, folder, HOME ) )
    assert is_refused( judge_line( "rm -rf x", read=reader )[ 1 ] )


def release_and_hang( line ):
    """Return the opaque act a late reader is given, as a reader that has answered it."""
    return [ gate_reader.build_opaque_act( line, gate_reader.LATE_READER, FOLDER ) ]


def test_the_failed_match_of_a_line_not_asked_reaches_decide_as_the_gates_own_refusal( monkeypatch ):
    """The table of the judged call refuses under `gate_rules_failed`."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0 )
    judged, matches = asyncio.run( build_reading( match_like_the_trust_gate ).judge_call( build_call( "ls" ), ROW ) )
    decision = gate.decide( gate_rules.build_call_table( build_rules(), judged, matches ), judged, ROW )
    assert ( decision.allowed, decision.rule ) == ( False, "gate_rules_failed" ) and NOT_ASKED in decision.reason


TRUST_GATE_MISSING = pytest.mark.skipif( bool( test_gate_corpus.MISSING ), reason=f"WAITING (D10): needs the trust gate's {', '.join( test_gate_corpus.MISSING )}, not on this branch" )
KEY_FILE_TEXT      = "~/k.key"          # the key file as `build_reading` writes it, so the helper's rules and reading name the same file


def judge_with_the_trust_gate( line ):
    """
    Judge one line under `acts` with the trust gate's real reader and rules.

    Ensures:
        - returns ( the line's acts, its matches, the decision of the whole table )
    """
    functions       = { name: getattr( importlib.import_module( module ), name ) for name, module in test_gate_corpus.TRUST_GATE_MODULES.items() }
    trust           = SimpleNamespace( read_acts=functions[ "read_acts" ], match_acts=functions[ "match_acts" ] )
    reading         = gate_reading.GateReading( "acts", trust, 65536, HOME, KEY_FILE_TEXT, lambda row: "/main", lambda kind, data: None, lambda card: None )
    rules           = gate_rules.build_rules( HOME, KEY_FILE_TEXT, "http://localhost:8000", "/s.sock", 1, decides="acts" )
    judged, matches = asyncio.run( reading.judge_call( build_call( line ), ROW ) )
    return judged.acts[ 0 ], matches, gate.decide( gate_rules.build_call_table( rules, judged, matches ), judged, ROW )


@TRUST_GATE_MISSING
def test_a_bare_redirection_to_an_ordinary_path_is_the_null_command_and_is_allowed():
    """
    `>> ~/.bashrc` is the null command with its redirect, matched by no rule, and allowed.

    Requires:
        - the trust gate's reader and rules are on this branch

    Ensures:
        - the line is one act of `:` with an append redirect to the home folder's `.bashrc`, and it is not opaque
        - no rule matches and the whole table allows it; the write is the box's to refuse, not a rule's
    """
    acts, matches, decision = judge_with_the_trust_gate( ">> ~/.bashrc" )
    assert [ ( act.programs, act.redirects, act.opaque ) for act in acts ] == [ ( ( ":", ), ( ( "append", f"{HOME}/.bashrc" ), ), "" ) ]
    assert matches == [] and decision.allowed


@TRUST_GATE_MISSING
@pytest.mark.parametrize( "line, direction", [ ( f"> {KEY_FILE_TEXT}", "write" ), ( f"< {KEY_FILE_TEXT}", "read" ) ] )
def test_a_bare_redirection_to_or_from_the_key_file_is_refused_by_credential_read( line, direction ):
    """
    A redirect to or from the key file is refused by `credential_read`.

    Requires:
        - the trust gate's reader and rules are on this branch

    Ensures:
        - the line is one act of `:` whose redirect names the key file, a write for `>` and a read for `<`
        - the rule `credential_read` alone matches and the whole table refuses under it
    """
    acts, matches, decision = judge_with_the_trust_gate( line )
    assert [ ( act.programs, act.redirects, act.opaque ) for act in acts ] == [ ( ( ":", ), ( ( direction, f"{HOME}/k.key" ), ), "" ) ]
    assert [ match.rule for match in matches ] == [ "credential_read" ] and ( decision.allowed, decision.rule ) == ( False, "credential_read" )


@TRUST_GATE_MISSING
@pytest.mark.parametrize( "line", [ "x=1", "# only a comment" ] )
def test_a_line_with_no_command_at_all_is_one_opaque_act_and_refused_by_opaque( line ):
    """
    A line with no command is one opaque act and is refused by the rule `opaque`.

    Requires:
        - the trust gate's reader and rules are on this branch

    Ensures:
        - the line is one act with no program, whose `opaque` is the trust gate's own `NO_COMMAND`
        - the rule `opaque` alone matches and the whole table refuses under it
    """
    acts, matches, decision = judge_with_the_trust_gate( line )
    assert [ ( act.text, act.programs, act.opaque ) for act in acts ] == [ ( line, (), plain_reader_tables.NO_COMMAND ) ]
    assert [ match.rule for match in matches ] == [ "opaque" ] and ( decision.allowed, decision.rule ) == ( False, "opaque" )
