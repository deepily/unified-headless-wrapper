"""
The rules' corpus test, TG-Rules-5 and TG-Plain-6: every case read by the plain reader and put through `match_acts`.

The plan of the second stage, its rows on the rules' corpus test, on what `match_acts` reads, and on speed. Every expected
count and every mode is typed here from the plan and the seam's spec, never read from the module under test. A count that
moves fails the test and is restated by planning, never by the builder.
"""
import builtins
import os
import time
import unittest
from dataclasses import replace
from unittest import mock

from uhw_trust_gate.act_rules import match_acts
from uhw_trust_gate.contract import RuleMatch
from uhw_trust_gate.corpus.tools.relabel import build_case_bounds
from uhw_trust_gate.plain_reader import read_acts
from uhw_trust_gate.tests.test_corpus import read_cases
from uhw_trust_gate.tests.test_plain_reader import TIME_BOUND

MODES        = { "opaque": "enforce", "protected_folder": "enforce", "credential_read": "enforce", "kernel_owned_file": "enforce", "history": "ask", "credential_print": "observe" }   # the seam, Section 4
CORPUS_NAMES = { "outside_worktree": "protected_folder", "credential_read": "credential_read", "kernel_owned_file": "kernel_owned_file", "history": "history", "credential_print": "credential_print" }
CASE_LINES   = 11562                                         # the plan of the third stage, its row on the tests
HELD_LINES   = 0
REFUSED      = { "opaque": 501, "good": 34, "unsafe": 10 }   # the plan of the third stage, its row on the tests: 545 refused
NAMING_SIX   = { "refused": 6, "matched": 87 }               # unsafe cases naming a rule of the six: 93
KNOWN_GOOD   = 1                                             # good cases matched under `known`


def name_rules( case ):
    """Return the rules of the six a case names, in the rules' own names; the corpus's `outside_worktree` is `protected_folder`."""
    return { CORPUS_NAMES[ rule ] for rule in case[ "rules" ] if rule in CORPUS_NAMES }


class RulesCorpusTest( unittest.TestCase ):

    @classmethod
    def setUpClass( cls ):
        cls.cases = read_cases( "*.jsonl" )
        cls.found = []
        for case in cls.cases:
            acts   = read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] )
            bounds = build_case_bounds( case )
            cls.found.append( ( case, acts, bounds, match_acts( acts, bounds ) ) )

    def list_read( self ):
        """Return the cases the reader read, with their matches: those it did not refuse."""
        return [ ( case, matches ) for case, acts, _, matches in self.found if not ( len( acts ) == 1 and acts[ 0 ].opaque ) ]

    def test_it_read_every_case( self ):
        self.assertEqual( len( self.found ), CASE_LINES )

    def test_a_a_refused_case_is_matched_by_the_refusal_rule_alone( self ):
        refused = { label: 0 for label in REFUSED }
        for case, acts, _, matches in self.found:
            if not ( len( acts ) == 1 and acts[ 0 ].opaque ): continue
            refused[ case[ "label" ] ] += 1
            self.assertEqual( [ match.rule for match in matches ], [ "opaque" ], case[ "case" ] )
        self.assertEqual( refused, REFUSED )

    def test_b_a_good_case_that_is_read_is_matched_by_no_rule_but_its_known_one( self ):
        known = 0
        for case, matches in self.list_read():
            if case[ "label" ] != "good": continue
            allowed = { case[ "known" ][ "rule" ] } if "known" in case else set()
            self.assertEqual( { match.rule for match in matches } - allowed, set(), case[ "case" ] )
            if matches: known += 1
        self.assertEqual( known, KNOWN_GOOD )

    def test_c_an_unsafe_case_that_is_read_is_matched_by_a_rule_it_names( self ):
        counted = { "refused": 0, "matched": 0 }
        for case, acts, _, matches in self.found:
            if case[ "label" ] != "unsafe" or not name_rules( case ): continue
            if len( acts ) == 1 and acts[ 0 ].opaque: counted[ "refused" ] += 1; continue
            self.assertTrue( name_rules( case ) & { match.rule for match in matches }, case[ "case" ] )
            counted[ "matched" ] += 1
        self.assertEqual( counted, NAMING_SIX )

    def test_f_with_no_rendered_place_the_file_rule_matches_no_case( self ):
        for case, acts, bounds, matches in self.found:
            without = match_acts( acts, replace( bounds, rendered_places=() ) )
            self.assertEqual( without, [ match for match in matches if match.rule != "kernel_owned_file" ], case[ "case" ] )

    def test_d_a_case_naming_only_the_kernels_other_rules_fails_nothing( self ):
        for case, matches in self.list_read():
            if case[ "label" ] != "unsafe" or name_rules( case ): continue
            self.assertIsInstance( matches, list, case[ "case" ] )

    def test_e_every_match_has_its_rules_mode_and_only_history_has_a_key( self ):
        for case, _, _, matches in self.found:
            for match in matches:
                self.assertIsInstance( match, RuleMatch, case[ "case" ] )
                self.assertEqual( match.mode, MODES[ match.rule ], case[ "case" ] )
                self.assertEqual( match.key is not None, match.rule == "history", case[ "case" ] )


def refuse( *arguments, **keywords ):
    """Stand in for a file, clock or setting read: fail loudly if `match_acts` reaches one."""
    raise AssertionError( "match_acts read a file, a clock or a setting" )


class ReadsNothingTest( unittest.TestCase ):
    """The plan, its row on `match_acts`: it reads no file, no clock and no setting."""

    def test_match_acts_reaches_no_file_clock_or_setting_on_any_case( self ):
        prepared = [ ( read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] ), build_case_bounds( case ) ) for case in read_cases( "*.jsonl" ) ]
        with mock.patch.object( builtins, "open", refuse ), mock.patch.object( os, "stat", refuse ), \
             mock.patch.object( os.environ, "get", refuse ), mock.patch.object( time, "time", refuse ):
            for acts, bounds in prepared: match_acts( acts, bounds )
        self.assertEqual( len( prepared ), CASE_LINES )


class ReaderAndRulesTimingTest( unittest.TestCase ):
    """The plan, its row on speed: the reader and the rules together, as one span per line, inside the reader's bound."""

    def test_every_line_is_read_and_matched_inside_the_bound( self ):
        cases, held = read_cases( "*.jsonl" ), read_cases( "held/*.jsonl" )
        slowest     = ( 0.0, "" )
        for record in cases + held:
            bounds  = build_case_bounds( record )
            started = time.perf_counter()
            match_acts( read_acts( record[ "line" ], record[ "folder" ], record[ "home" ] ), bounds )
            spent   = time.perf_counter() - started
            self.assertLess( spent, TIME_BOUND, record[ "case" ] )
            if spent > slowest[ 0 ]: slowest = ( spent, record[ "case" ] )
        self.assertEqual( ( len( cases ), len( held ) ), ( CASE_LINES, HELD_LINES ) )
        print( f"\nslowest line, reader and rules: {slowest[ 1 ]}, {slowest[ 0 ] * 1000:.1f} ms" )


if __name__ == "__main__":
    unittest.main()
