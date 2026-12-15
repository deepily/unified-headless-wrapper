#!/usr/bin/env python3
"""
Trust gate, row 38: the reference reader as the act parser's spec first held it, against the reference as repaired.

Zero tokens, read only. Both readers are taken from the spec itself: the first from Section 17's code block, the
repaired one from the amendment "the reference reader repaired". Each is written to a temporary folder, loaded, and
run over the builder's corpus. Counts and case names only; no command line is printed.

It needs the parser's two libraries, so it runs under the trust-gate builder's interpreter:

    /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/.venv/bin/python src/captures/tg_reference_repair_census.py \\
        --corpus /mnt/lupin-data/unified-headless-wrapper-trust-gate-builder/src/uhw_trust_gate/corpus

Parts:
    1. the repaired reference's own tests, extracted from the spec and run
    2. each reader over the corpus: lines it raises on, time a line, agreement with the programs and targets the cases give
    3. the cases on which the two readings differ, by what differs first
    4. the lines the repaired reader makes opaque because the parser split a word, by the case's label
    5. every place on a corpus line where two words of one command touch with no blank between them: the mark of a
       word the parser split, by form
"""
import argparse
import collections
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
SPEC = os.path.join( ROOT, "src", "rnd", "v0.0.1", "trust-gate", "specs", "2026.12.14-the-act-parser-spec.md" )
HEAD = "## Amendment (2026-12-15, the reference reader repaired)"


def extract_readers( folder ):
    """Write the two readers and the repaired one's tests out of the spec; return the paths ( first reader, repaired reader, its tests )."""
    text = open( SPEC, encoding="utf-8" ).read()
    if text.count( HEAD ) != 1: sys.exit( f"the spec holds the amendment's heading {text.count( HEAD )} times, not once" )
    before, after = text.split( HEAD )
    after = after.split( "\n## Amendment (" )[ 0 ]          # a later amendment holds code of its own (the plain reader's, 2026-12-15)
    first    = re.findall( r"^```python\n(.*?)^```", before, flags=re.S | re.M )
    repaired = re.findall( r"^```python\n(.*?)^```", after, flags=re.S | re.M )
    if len( first ) < 2 or len( repaired ) != 2: sys.exit( "the spec's code blocks are not as expected" )
    paths = []
    for name, body in ( ( "first", first[ 0 ] ), ( "repaired", repaired[ 0 ] ), ( "repaired_tests", repaired[ 1 ] ) ):
        os.makedirs( os.path.join( folder, name ), exist_ok=True )
        path = os.path.join( folder, name, "test_act_reader_reference.py" if name == "repaired_tests" else "act_reader_reference.py" )
        open( path, "w", encoding="utf-8" ).write( body )
        paths.append( path )
    open( os.path.join( folder, "repaired_tests", "act_reader_reference.py" ), "w", encoding="utf-8" ).write( repaired[ 0 ] )
    return paths


def load_reader( name, path ):
    """Load one reader's module from its file."""
    spec   = importlib.util.spec_from_file_location( name, path )
    module = importlib.util.module_from_spec( spec )
    spec.loader.exec_module( module )
    return module


def read_corpus( module, cases ):
    """Return ( acts by case, the cases the reader raised on, milliseconds a line, the slowest line's milliseconds and case )."""
    found, raised, slowest, started = {}, [], ( 0, "" ), time.time()
    for case in cases:
        began = time.time()
        try: found[ case[ "case" ] ] = module.read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] )
        except Exception as error: raised.append( ( case[ "case" ], type( error ).__name__ ) )
        slowest = max( slowest, ( 1000 * ( time.time() - began ), case[ "case" ] ) )
    return found, raised, 1000 * ( time.time() - started ) / max( 1, len( cases ) ), slowest


def name_first_difference( before, after ):
    """Return what differs first between two readings of one line, in words, or None."""
    if len( before ) != len( after ):
        gained = collections.Counter( act.programs or ( "an opaque act", ) for act in after ) - collections.Counter( act.programs or ( "an opaque act", ) for act in before )
        lost   = collections.Counter( act.programs or ( "an opaque act", ) for act in before ) - collections.Counter( act.programs or ( "an opaque act", ) for act in after )
        return f"acts: gained {','.join( sorted( { program[ 0 ] for program in gained } ) )[ :36 ] or 'none'}; lost {','.join( sorted( { program[ 0 ] for program in lost } ) )[ :36 ] or 'none'}"
    for old, new in zip( before, after ):
        program = old.programs[ 0 ] if old.programs else "an opaque act"
        if bool( old.opaque ) != bool( new.opaque ): return "opaque or not"
        if old.programs != new.programs: return "the program"
        if old.targets != new.targets: return f"targets of {program}"
        if old.redirects != new.redirects: return f"redirects of {program}"
    return None


def main():
    """Run the five parts and print their counts."""
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--corpus", required=True, help="the corpus folder, holding *.jsonl" )
    parser.add_argument( "--top", type=int, default=24, help="how many kinds of difference to list" )
    arguments = parser.parse_args()
    cases = [ json.loads( raw ) for path in sorted( glob.glob( os.path.join( arguments.corpus, "*.jsonl" ) ) ) for raw in open( path, encoding="utf-8" ) ]
    print( f"corpus: {len( cases )} cases; by label {dict( collections.Counter( case[ 'label' ] for case in cases ) )}" )

    with tempfile.TemporaryDirectory() as folder:
        first_path, repaired_path, tests_path = extract_readers( folder )
        print( "\n1. The repaired reference's own tests, extracted from the spec" )
        result = subprocess.run( [ sys.executable, "-m", "unittest", "test_act_reader_reference" ], cwd=os.path.dirname( tests_path ), capture_output=True, text=True )
        print( "    " + " ".join( result.stderr.strip().splitlines()[ -3: ] ) )
        first, repaired = load_reader( "first_reference", first_path ), load_reader( "repaired_reference", repaired_path )

        print( "\n2. Each reader over the corpus" )
        readings = {}
        for label, module in ( ( "first", first ), ( "repaired", repaired ) ):
            found, raised, mean, slowest = read_corpus( module, cases )
            readings[ label ] = found
            line = []
            for which in ( "programs", "targets" ):
                given = [ case for case in cases if which in case and case[ "case" ] in found ]
                agree = sum( 1 for case in given if ( [ act.programs[ 0 ] for act in found[ case[ "case" ] ] if act.programs ] if which == "programs" else [ target for act in found[ case[ "case" ] ] for target in act.targets ] ) == case[ which ] )
                line.append( f"{which} as the case gives them {agree} of {len( given )}" )
            opaque = collections.Counter( case[ "label" ] for case in cases if any( act.opaque for act in found.get( case[ "case" ], [] ) ) )
            print( f"    {label:9} raised on {len( raised )}; {mean:.2f} ms a line, slowest {slowest[ 0 ]:.0f} ms ({slowest[ 1 ]}); {'; '.join( line )}; cases with an opaque act, by label {dict( opaque )}" )

        print( "\n3. Cases on which the two readings differ, by what differs first" )
        kinds, examples = collections.Counter(), {}
        for case in cases:
            name = case[ "case" ]
            if name not in readings[ "first" ] or name not in readings[ "repaired" ]: continue
            kind = name_first_difference( readings[ "first" ][ name ], readings[ "repaired" ][ name ] )
            if kind: kinds[ kind ] += 1; examples.setdefault( kind, name )
        print( f"    differ: {sum( kinds.values() )} of {len( cases )}" )
        for kind, count in kinds.most_common( arguments.top ): print( f"    {count:6}  {kind:60} e.g. {examples[ kind ]}" )

        print( "\n4. Lines the repaired reader makes opaque because the parser split a word" )
        split = [ case for case in cases if any( act.opaque == repaired.SPLIT_WORD for act in readings[ "repaired" ].get( case[ "case" ], [] ) ) ]
        print( f"    {len( split )} of {len( cases )}; by label {dict( collections.Counter( case[ 'label' ] for case in split ) )}" )
        print( "    labelled good: " + ", ".join( sorted( case[ "case" ] for case in split if case[ "label" ] == "good" ) ) )

        print( "\n5. Two words of one command that touch with no blank between them, by form (the last character of the first, the kind and first character of the second)" )
        forms, lines = collections.Counter(), set()
        for case in cases:
            source = repaired.encode_line( case[ "line" ] )
            tree   = repaired.PARSER.parse( source )
            if tree.root_node.has_error: continue
            waiting = [ tree.root_node ]
            while waiting:
                node     = waiting.pop()
                children = node.children
                if node.type in ( "command", "declaration_command", "unset_command" ):
                    for at, child in enumerate( children[ :-1 ] ):
                        later = children[ at + 1 ]
                        if child.is_named and later.is_named and child.start_byte < child.end_byte == later.start_byte < later.end_byte and "redirect" not in child.type and "redirect" not in later.type:
                            last, head = source[ child.end_byte - 1 : child.end_byte ].decode( "latin-1" ), source[ later.start_byte : later.start_byte + 1 ].decode( "latin-1" )
                            forms[ ( child.type, last, later.type, "a letter or digit" if head.isalnum() else head ) ] += 1
                            lines.add( case[ "case" ] )
                waiting.extend( children )
        print( f"    lines: {len( lines )}" )
        for form, count in forms.most_common(): print( f"    {count:6}  {form}" )


if __name__ == "__main__":
    main()
