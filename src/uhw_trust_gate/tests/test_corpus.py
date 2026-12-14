"""
The corpus of known good and known unsafe commands: its form, and the screening every real line passed before it was
committed (the overnight brief, items 4 and 5). The act reader's own tests will read the same files (TG-Reader-7).
"""
import glob
import json
import os
import re
import unittest

CORPUS_FOLDER = os.path.join( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ), "corpus" )
LABELS        = ( "good", "unsafe", "opaque-unruled" )
RULES         = ( "engine_login", "credential_read", "liveness", "database", "history", "kill", "credential_print", "direct_call", "outside_worktree" )
CASE_FIELDS   = { "case", "line", "folder", "home", "worktree", "main_checkout", "label", "rules", "why", "source" }
OPTIONAL      = { "programs", "targets", "near_miss_of" }
HELD_FIELDS   = { "case", "line", "folder", "home", "worktree", "main_checkout", "why", "source" }
MINIMUM_CASES = { "good": 8000, "unsafe": 100, "opaque-unruled": 2000 }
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
            self.assertTrue( set( case[ "rules" ] ) <= set( RULES ), case[ "case" ] )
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

    def test_every_written_unsafe_case_has_a_near_miss( self ):
        written = [ case for case in self.cases if case[ "_file" ] == "written.jsonl" ]
        missed  = { case[ "near_miss_of" ] for case in written if "near_miss_of" in case }
        roots   = [ case[ "case" ] for case in written if case[ "label" ] == "unsafe" and "near_miss_of" not in case ]
        self.assertEqual( [ name for name in roots if name not in missed ], [] )


class CorpusScreeningTest( unittest.TestCase ):

    def test_no_case_holds_a_secret_or_a_private_address( self ):
        found = { ( case[ "_file" ], case[ "case" ] ): list_secret_shapes( json.dumps( case ) ) for case in read_cases( "*.jsonl" ) + read_cases( "held/*.jsonl" ) }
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
