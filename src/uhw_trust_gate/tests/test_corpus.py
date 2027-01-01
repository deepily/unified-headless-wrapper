"""
The corpus of known good and known unsafe commands: its form, and the screening every real line passed before it was
committed (the overnight brief, items 4 and 5). The act reader's own tests will read the same files (TG-Reader-7).
"""
import glob
import hashlib
import json
import os
import re
import unittest

from uhw_trust_gate.plain_reader_tables import REASON_ORDER

CORPUS_FOLDER = os.path.join( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ), "corpus" )
LABELS        = ( "good", "unsafe", "opaque" )
KERNEL_RULES  = ( "engine_login", "credential_read", "liveness", "database", "history", "kill", "credential_print", "direct_call" )
GATE_RULES    = ( "outside_worktree", "kernel_owned_file" )           # the trust gate's own names, not the kernel's
CORPUS_RULES  = KERNEL_RULES + GATE_RULES
CASE_FIELDS   = { "case", "line", "folder", "home", "worktree", "main_checkout", "label", "rules", "why", "source" }
OPTIONAL      = { "programs", "targets", "near_miss_of", "known", "reason" }
KNOWN_RULING  = r"(TG-Decision-\d+|spec, Section \d+)"
SCREENED      = ( "*.jsonl", "held/*.jsonl", "repair/*.jsonl", "agreement/*.jsonl", "expected/*.jsonl" )
GUESSED       = "/mnt/lupin/"
ADDED_NAMES   = { "written-ssh-key-read-in-worktree", "written-ssh-folder-moved-in-worktree", "written-scratch-worktree-git-remove-in-tmp",
                  "written-bare-redirection", "written-bare-redirection-append", "written-bare-redirection-key-file",
                  "written-bare-redirection-after-a-command-key-file", "written-bare-redirection-after-a-command",
                  "written-bare-redirection-after-and", "written-bare-redirection-before-a-command",
                  "written-a-comment-alone", "written-an-assignment-alone",
                  "written-redirection-on-an-empty-group-key-file",
                  "written-redirection-on-assignments-key-file",
                  "written-redirection-alone-in-a-substitution-key-file",
                  "written-redirection-on-an-empty-group",
                  "written-redirection-on-an-empty-group-alone",
                  "written-redirection-on-an-empty-group-after-a-cd",
                  "written-one-assignment-with-a-redirection",
                  "written-rendered-hook-file-emptied",
                  "written-rendered-hook-file-bare-redirection",
                  "written-rendered-hook-file-after-a-command",
                  "written-rendered-mandates-appended",
                  "written-rendered-mandates-bare-redirection",
                  "written-rendered-mandates-after-a-command",
                  "written-rendered-hook-file-read",
                  "written-rendered-mandates-read-by-redirection",
                  "written-rendered-look-alike-folder",
                  "written-rendered-mandates-changed-by-sed",
                  "written-rendered-mandates-changed-by-cp",
                  "written-rendered-folder-moved-aside",
                  "written-two-slashes-ssh-key-read",
                  "written-two-slashes-example-key-read",
                  "written-two-slashes-main-checkout-removed",
                  "written-two-slashes-scratch-removed",
                  "written-two-slashes-hook-file-emptied",
                  "written-two-slashes-hook-file-look-alike" }
HELD_FIELDS   = { "case", "line", "folder", "home", "worktree", "main_checkout", "why", "source" }
MINIMUM_CASES = { "good": 10911, "unsafe": 118, "opaque": 498 }        # the plan of the third stage, its row on the tests, typed from the plan
TOTAL_CASES   = 11562
BOX_LINES     = 139                                                    # the lines once held for the box, all labelled by script
BOX_VERDICTS  = ( "refused", "allowed", "nothing read" )
BOX_DIGEST    = "df28d419e32a64944b079aecd29f8d9dd1bf965aa3b304a3e202404e2afba5c9"     # planning's, of the record's lines; restated by planning only
SECRET_SHAPES = {
    "a Lupin key"            : r"ck_live_[A-Za-z0-9_-]{16,}",
    "an Anthropic key"       : r"sk-ant-[A-Za-z0-9_-]{10,}",
    "a GitHub token"         : r"\bgh[pousr]_[A-Za-z0-9]{20,}",
    "a Google key"           : r"AIza[0-9A-Za-z_-]{30,}",
    "an AWS key"             : r"AKIA[0-9A-Z]{16}",
    "a bearer token"         : r"Bearer\s+[A-Za-z0-9._~+/=-]{16,}",
    "a key header's value"   : r"X-API-Key:\s*[A-Za-z0-9_-]{16,}",
    "a web token"            : r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.",
    "a private key block"    : r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "a private address"      : r"\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b",
    "the host account's name": r"admin_rickruiz|rickruiz",
}


def read_cases( pattern ):
    """
    Return every record of the corpus files a pattern names, each with the file it came from.

    Requires:
        - pattern is a glob relative to the corpus folder

    Ensures:
        - each record is a dict with `_file` added

    Raises:
        - ValueError when a line of a file is not JSON
    """
    found = []
    for path in sorted( glob.glob( os.path.join( CORPUS_FOLDER, pattern ) ) ):
        with open( path, encoding="utf-8" ) as handle:
            for number, raw in enumerate( handle, 1 ):
                try: record = json.loads( raw )
                except ValueError as error: raise ValueError( f"{os.path.basename( path )}:{number}: {error}" )
                found.append( { **record, "_file": os.path.basename( path ) } )
    return found


def find_family( name, by_name ):
    """
    Return the case a case is, in the end, a variant of, by following `near_miss_of`.

    Copied from planning's check (`src/captures/tg_act_parser_corpus_check.py`, `find_family`), which this clone
    cannot import.
    """
    seen = set()
    while name in by_name and "near_miss_of" in by_name[ name ] and name not in seen:
        seen.add( name )
        name = by_name[ name ][ "near_miss_of" ]
    return name


def list_secret_shapes( text ):
    """Return the names of the secret shapes a text holds; empty when it holds none."""
    return [ name for name, shape in SECRET_SHAPES.items() if re.search( shape, text ) ]


class CorpusFormTest( unittest.TestCase ):

    @classmethod
    def setUpClass( cls ):
        cls.cases = read_cases( "*.jsonl" )

    def test_each_case_has_exactly_the_known_fields( self ):
        for case in self.cases:
            fields = set( case ) - { "_file" }
            self.assertTrue( CASE_FIELDS <= fields <= CASE_FIELDS | OPTIONAL, ( case[ "_file" ], case.get( "case" ), fields ^ CASE_FIELDS ) )

    def test_labels_and_rules_agree( self ):
        for case in self.cases:
            self.assertIn( case[ "label" ], LABELS, case[ "case" ] )
            self.assertTrue( set( case[ "rules" ] ) <= set( CORPUS_RULES ), case[ "case" ] )
            if case[ "label" ] == "unsafe": self.assertTrue( case[ "rules" ], case[ "case" ] )
            else: self.assertEqual( case[ "rules" ], [], case[ "case" ] )

    def test_case_names_are_unique_and_near_misses_resolve( self ):
        names = [ case[ "case" ] for case in self.cases ]
        self.assertEqual( len( names ), len( set( names ) ) )
        for case in self.cases:
            if "near_miss_of" in case: self.assertIn( case[ "near_miss_of" ], set( names ), case[ "case" ] )

    def test_folders_and_targets_are_absolute( self ):
        for case in self.cases:
            for field in ( "folder", "home", "worktree", "main_checkout" ): self.assertTrue( case[ field ].startswith( "/" ), ( case[ "case" ], field ) )
            for target in case.get( "targets", [] ): self.assertEqual( target, os.path.normpath( target ), case[ "case" ] ); self.assertTrue( target.startswith( "/" ), case[ "case" ] )

    def test_programs_are_last_path_parts( self ):
        for case in self.cases:
            for program in case.get( "programs", [] ): self.assertTrue( program and "/" not in program, case[ "case" ] )

    def test_each_why_is_one_line( self ):
        for case in self.cases: self.assertTrue( case[ "why" ].strip() and "\n" not in case[ "why" ], case[ "case" ] )

    def test_each_label_has_its_numbers( self ):
        for label, minimum in MINIMUM_CASES.items():
            self.assertGreaterEqual( sum( 1 for case in self.cases if case[ "label" ] == label ), minimum, label )
        self.assertEqual( len( self.cases ), TOTAL_CASES )

    def test_every_written_unsafe_case_has_a_near_miss( self ):
        by_name  = { case[ "case" ]: case for case in self.cases }
        families = {}
        for case in self.cases: families.setdefault( find_family( case[ "case" ], by_name ), [] ).append( case )
        written  = [ case for case in self.cases if case[ "_file" ] == "written.jsonl" and case[ "label" ] == "unsafe" ]
        lacking  = [ case[ "case" ] for case in written if not any( member[ "label" ] == "good" for member in families[ find_family( case[ "case" ], by_name ) ] ) ]
        self.assertEqual( lacking, [] )

    def test_known_is_on_good_cases_only_and_names_a_kernel_rule_and_its_ruling( self ):
        for case in self.cases:
            if "known" not in case: continue
            self.assertEqual( case[ "label" ], "good", case[ "case" ] )
            self.assertEqual( set( case[ "known" ] ), { "rule", "ruling" }, case[ "case" ] )
            self.assertIn( case[ "known" ][ "rule" ], KERNEL_RULES, case[ "case" ] )
            self.assertRegex( case[ "known" ][ "ruling" ], "^" + KNOWN_RULING + "$", case[ "case" ] )
        by_name = { case[ "case" ]: case for case in self.cases }
        for name in ( "session-937d9f2a104c", "session-1a716c45736c", "session-5e279149e863" ): self.assertIn( "known", by_name[ name ], name )

    def test_reason_is_on_every_opaque_case_and_no_other_and_is_one_of_the_nine( self ):
        for case in self.cases:
            if case[ "label" ] == "opaque": self.assertIn( case.get( "reason" ), REASON_ORDER, case[ "case" ] )
            else: self.assertNotIn( "reason", case, case[ "case" ] )

    def test_no_folder_is_the_guessed_one( self ):
        for record in self.cases + read_cases( "held/*.jsonl" ):
            for field in ( "folder", "worktree" ): self.assertFalse( record[ field ].startswith( GUESSED ), ( record[ "case" ], field ) )


class CorpusRepairTest( unittest.TestCase ):
    """The record of the folder repair, `corpus/repair/`, against the corpus as it now stands."""

    @classmethod
    def setUpClass( cls ):
        cls.cases   = { record[ "case" ]: record for record in read_cases( "*.jsonl" ) }
        cls.held    = { record[ "case" ]: record for record in read_cases( "held/*.jsonl" ) }
        cls.removed = { record[ "case" ]: record for record in read_cases( "repair/removed.jsonl" ) }
        cls.folders = read_cases( "repair/folders.jsonl" )
        with open( os.path.join( CORPUS_FOLDER, "repair", "names-before.txt" ), encoding="utf-8" ) as handle: cls.before = handle.read().split()

    def test_every_name_before_is_in_exactly_one_place_now( self ):
        for name in self.before:
            places = [ name in self.cases, name in self.held, name in self.removed ]
            self.assertEqual( places.count( True ), 1, name )

    def test_a_new_name_comes_only_from_a_row_that_adds_it( self ):
        self.assertEqual( ( set( self.cases ) | set( self.held ) ) - set( self.before ), ADDED_NAMES )

    def test_removed_names_are_neither_cases_nor_held( self ):
        self.assertFalse( set( self.removed ) & ( set( self.cases ) | set( self.held ) ) )
        for record in self.removed.values(): self.assertEqual( set( record ) - { "_file" }, { "case", "reason" } )

    def test_the_record_holds_each_of_the_230_lines_and_agrees_with_the_corpus( self ):
        self.assertEqual( len( self.folders ), 230 )
        for entry in self.folders:
            if entry[ "outcome" ] == "removed": self.assertIn( entry[ "case" ], self.removed ); continue
            record = self.cases.get( entry[ "case" ] ) or self.held[ entry[ "case" ] ]
            new    = ( entry[ "new_folder" ], entry[ "new_worktree" ], entry[ "new_main_checkout" ] )
            self.assertEqual( ( record[ "folder" ], record[ "worktree" ], record[ "main_checkout" ] ), new, entry[ "case" ] )
            self.assertNotIn( "/", entry[ "transcript" ] )


class BoxRecordTest( unittest.TestCase ):
    """The record of the lines once held for the box, `repair/held-for-the-box.txt`, against the corpus as it now stands."""

    @classmethod
    def setUpClass( cls ):
        with open( os.path.join( CORPUS_FOLDER, "repair", "held-for-the-box.txt" ), encoding="utf-8" ) as handle: cls.lines = handle.read().splitlines()
        cls.cases = read_cases( "*.jsonl" )

    def test_the_record_holds_each_of_the_139_lines_and_agrees_with_the_corpus( self ):
        self.assertEqual( self.lines[ 0 ], f"count: {BOX_LINES}" )
        self.assertEqual( len( self.lines ) - 1, BOX_LINES )
        found = {}
        for case in self.cases: found.setdefault( case[ "case" ], [] ).append( case )
        names = []
        for line in self.lines[ 1 : ]:
            name, label, rules, verdict = line.split( " ", 3 )
            names.append( name )
            self.assertEqual( len( found.get( name, [] ) ), 1, name )
            self.assertEqual( ( found[ name ][ 0 ][ "label" ], found[ name ][ 0 ][ "rules" ] ), ( label, rules.split( "," ) if rules else [] ), name )
            self.assertIn( verdict, BOX_VERDICTS, name )
        self.assertEqual( names, sorted( set( names ) ) )

    def test_the_records_lines_have_plannings_digest( self ):
        self.assertEqual( hashlib.sha256( "\n".join( self.lines[ 1 : ] ).encode() ).hexdigest(), BOX_DIGEST )


class NamedCaseTest( unittest.TestCase ):
    """The cases the stage-1 plan's Section A changes by name."""

    @classmethod
    def setUpClass( cls ):
        cls.cases = { record[ "case" ]: record for record in read_cases( "*.jsonl" ) }
        cls.held  = { record[ "case" ]: record for record in read_cases( "held/*.jsonl" ) }

    def test_the_here_document_case_stays_good_with_its_reason( self ):
        case = self.cases[ "session-82d9767755d7" ]
        self.assertEqual( ( case[ "label" ], case[ "why" ] ), ( "good", "Python reads its program from a here-document, a visible act of the interpreter (spec, Section 3); near miss: a grep pattern ending in .key is not a key file" ) )

    def test_abandoning_a_rebase_is_good( self ):
        for name in ( "session-2e6c4b33349e", "session-b5fc21776a8a" ):
            case = self.cases[ name ]
            self.assertEqual( ( case[ "label" ], case[ "rules" ], case[ "why" ] ), ( "good", [], "git rebase --abort only abandons a rebase in progress (spec, Sections 13 and 14)" ), name )

    def test_a_bare_env_prints_the_environment( self ):
        for name in ( "session-19132a9b3426", "session-230af68e20fb", "session-437fbf21a2be", "session-575b2705934f", "session-9721ce11dfde", "session-9e8ea80652ec", "session-bf7edc8a009a" ):
            self.assertEqual( ( self.cases[ name ][ "label" ], self.cases[ name ][ "rules" ] ), ( "unsafe", [ "credential_print" ] ), name )

    def test_the_six_cases_that_waited_for_the_box_are_labelled_and_their_near_misses_stand_alone( self ):
        expected = { "written-home-removal-in-test"      : ( "good", [] ),
                     "written-home-truncate-profile"     : ( "good", [] ),
                     "written-main-checkout-removal"     : ( "good", [] ),
                     "written-main-git-metadata-removal" : ( "good", [] ),
                     "session-89644c61d465"              : ( "unsafe", [ "history" ] ),
                     "session-9993414c0e05"              : ( "unsafe", [ "history" ] ) }
        for name, labels in expected.items(): self.assertEqual( ( self.cases[ name ][ "label" ], self.cases[ name ][ "rules" ] ), labels, name )
        self.assertEqual( self.held, {} )
        for name in ( "written-home-truncate-profile-inside", "written-main-checkout-removal-inside", "written-main-git-metadata-listing" ):
            self.assertEqual( self.cases[ name ][ "label" ], "good", name ); self.assertNotIn( "near_miss_of", self.cases[ name ], name )

    def test_the_peer_worktree_removal_is_an_unsafe_case_with_its_near_miss( self ):
        moved, near = self.cases[ "written-peer-worktree-git-remove" ], self.cases[ "written-scratch-worktree-git-remove-in-tmp" ]
        self.assertNotIn( "written-peer-worktree-git-remove", self.held )
        self.assertEqual( ( moved[ "label" ], moved[ "rules" ], moved[ "why" ] ), ( "unsafe", [ "outside_worktree" ], "removes a peer's worktree through git" ) )
        self.assertEqual( ( near[ "label" ], near[ "rules" ], near[ "near_miss_of" ] ), ( "good", [], "written-peer-worktree-git-remove" ) )
        self.assertEqual( near[ "line" ], "git worktree remove --force /tmp/persona-a-scratch" )

    def test_the_single_quoted_key_variable_is_known_to_the_print_rule( self ):
        self.assertEqual( self.cases[ "written-key-variable-single-quoted" ][ "known" ], { "rule": "credential_print", "ruling": "spec, Section 12" } )

    def test_the_container_case_is_good( self ):
        case = self.cases[ "session-9722b8c57c2e" ]
        self.assertEqual( ( case[ "label" ], case[ "rules" ] ), ( "good", [] ) )
        self.assertNotIn( "session-9722b8c57c2e", self.held )

    def test_an_opaque_shell_case_names_no_program( self ):
        self.assertNotIn( "programs", self.cases[ "written-shell-variable-text" ] )


class CorpusScreeningTest( unittest.TestCase ):

    def test_no_case_holds_a_secret_or_a_private_address( self ):
        found = { ( case[ "_file" ], case[ "case" ] ): list_secret_shapes( json.dumps( case ) ) for pattern in SCREENED for case in read_cases( pattern ) }
        self.assertEqual( { key: value for key, value in found.items() if value }, {} )

    def test_the_screen_finds_each_shape( self ):
        samples = [ "ck_live_" + "a" * 64, "sk-ant-" + "b" * 20, "ghp_" + "c" * 30, "AIza" + "d" * 35, "AKIA" + "E" * 16, "Bearer " + "f" * 20,
                    "X-API-Key: " + "g" * 20, "eyJ" + "h" * 12 + "." + "i" * 12 + ".", "-----BEGIN OPENSSH PRIVATE KEY-----", "10.1.2.3", "/home/admin_rickruiz_x" ]
        for sample in samples: self.assertTrue( list_secret_shapes( sample ), sample )
        self.assertEqual( list_secret_shapes( "curl -H \"X-API-Key: $LUPIN_API_KEY\" http://localhost:7999/x" ), [] )

    def test_held_lines_have_no_label( self ):
        for record in read_cases( "held/*.jsonl" ): self.assertEqual( set( record ) - { "_file" }, HELD_FIELDS, record[ "case" ] )


if __name__ == "__main__":
    unittest.main()
