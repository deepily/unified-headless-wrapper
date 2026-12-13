#!/usr/bin/env python3
"""
Row 349: what the tool gate's rules judge on real command lines (zero tokens).

Runs every Bash command of the Claude Code sessions of the builder's clone and of lupin's checkout, and every commit
subject of lupin and of this repository as `git commit -m '<subject>'`, through the gate's own decision function, on a
clean copy of the builder's tree. Each session line a rule judges is judged again with the bodies of its here-documents
removed. Prints counts only; no command line is printed.

Run with the builder's clone's interpreter (it needs pytest), about five minutes:
    git -C /mnt/lupin-data/unified-headless-wrapper-builder archive <commit> | tar -x -C <copy>
    /mnt/lupin-data/unified-headless-wrapper-builder/.venv/bin/python src/captures/row349_gate_stops_on_real_lines.py <copy>
"""
import collections
import glob
import json
import os
import re
import shlex
import subprocess
import sys

PROJECTS = ( "-mnt-lupin-data-unified-headless-wrapper-builder", "-mnt-lupin-data-lupin" )
REPOSITORIES = ( "/mnt/lupin-data/lupin", "/mnt/lupin-data/unified-headless-wrapper" )
HERE_DOCUMENT = re.compile( r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?=\n|$)", re.DOTALL )


def list_session_lines():
    """Return every distinct Bash command of the two projects' sessions."""
    lines = set()
    for project in PROJECTS:
        for path in glob.glob( os.path.expanduser( f"~/.claude/projects/{project}/**/*.jsonl" ), recursive=True ):
            with open( path, errors="replace" ) as handle:
                for raw in handle:
                    if '"Bash"' not in raw: continue
                    try: content = ( json.loads( raw ).get( "message" ) or {} ).get( "content" )
                    except ValueError: continue
                    for item in content if isinstance( content, list ) else []:
                        if isinstance( item, dict ) and item.get( "type" ) == "tool_use" and item.get( "name" ) == "Bash":
                            command = ( item.get( "input" ) or {} ).get( "command" )
                            if command: lines.add( command )
    return sorted( lines )


def list_subject_lines():
    """Return every distinct commit subject of the two repositories, as a `git commit -m` line."""
    lines = set()
    for repository in REPOSITORIES:
        subjects = subprocess.run( [ "git", "-C", repository, "log", "--all", "--format=%s" ], capture_output=True, text=True ).stdout
        lines.update( "git commit -m " + shlex.quote( subject ) for subject in subjects.splitlines() if subject )
    return sorted( lines )


def remove_bodies( line ):
    """Return the line with the body and end word of each here-document removed."""
    return HERE_DOCUMENT.sub( lambda found: found.group( 0 ).split( "\n", 1 )[ 0 ], line )


def main( copy ):
    sys.path.insert( 0, os.path.join( copy, "src" ) )
    from uhw_kernel.tests.test_gate_rules import decide_shell
    sessions, subjects, table = list_session_lines(), list_subject_lines(), collections.Counter()
    judged_subjects = sum( 1 for line in subjects if decide_shell( line ).rule is not None )
    for line in sessions:
        first = decide_shell( line )
        if first.rule is None: continue
        if "<<" not in line: where = "no here-document"
        else: where = "still judged with the body removed" if decide_shell( remove_bodies( line ) ).rule == first.rule else "judged only for the body"
        table[ ( first.rule, first.mode, where ) ] += 1
    print( f"session lines: {len( sessions )}; commit subjects: {len( subjects )}; subjects judged by any rule: {judged_subjects}" )
    for key in sorted( table ): print( f"{key[ 0 ]:17} {key[ 1 ]:8} {key[ 2 ]:36} {table[ key ]}" )


if __name__ == "__main__":
    if len( sys.argv ) != 2: sys.exit( __doc__ )
    main( sys.argv[ 1 ] )
