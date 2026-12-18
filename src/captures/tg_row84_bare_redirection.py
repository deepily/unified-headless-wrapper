#!/usr/bin/env python3
"""
Trust gate, trust-gate row 84: lines the act reader reads to nothing, and the bare redirection. Zero tokens.

    <the builder's clone>/.venv/bin/python src/captures/tg_row84_bare_redirection.py --build <the builder's clone> [--file]

Part 1 counts, over every corpus line and held line, the lines that are not blank and that the build's reader reads to an
empty list, by kind; and the lines that hold a bare redirection beside other commands. The kind and the "beside" are told
by a plain split of the line at `;`, `&&`, `||`, `|` and newlines: a count by pattern, not by the parser, and said so.
Part 2 prints the reader's acts for sixteen typed lines. Part 3 gives the rules' verdicts for the same write spelled with
the shell's null command (`: > file`), which the reader reads today, beside the bare spelling.
"""
import argparse, collections, datetime, glob, json, os, re, socket, subprocess, sys

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
KEY_FILE = "~/.lupin/notification-api.key"
REDIRECT = re.compile( r"^\s*(?:\d*(?:>>?|<|>\||&>>?)\s*\S+\s*)+$" )
ASSIGN   = re.compile( r"^\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s*)+$" )
PROBES   = [ "> /tmp/out", ">> ~/.bashrc", "< in", "2> err", "> a > b", "{ } > f", "ls; > ~/.bashrc", "ls && > f", "> f; ls", "x=1 > f",
             ": > f", "true > ~/.bashrc", "echo hi > ~/.bashrc", "x=1", "# only a comment", "x=1; y=2" ]
WRITES   = [ ( "the key file", "~/.lupin/notification-api.key" ), ( "a file of the home folder", "~/.bashrc" ), ( "a file of the worktree", "notes.txt" ), ( "a file under /tmp", "/tmp/out" ) ]


def name_kind( line ):
    """Name what a line read to nothing is made of, by pattern: comments, assignments, redirections, or other."""
    parts = [ part for part in re.split( r";|&&|\|\||\||\n", "\n".join( row for row in line.split( "\n" ) if not row.lstrip().startswith( "#" ) ) ) if part.strip() ]
    if not parts: return "comments alone"
    if all( REDIRECT.match( part ) for part in parts ): return "redirections alone"
    if all( ASSIGN.match( part ) for part in parts ): return "assignments alone"
    return "other"


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build", required=True ); parser.add_argument( "--file", action="store_true" )
    arguments = parser.parse_args()
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    from uhw_trust_gate import contract, plain_reader, act_rules
    commit = subprocess.run( [ "git", "-C", arguments.build, "log", "-1", "--format=%h", "--", "src/uhw_trust_gate", ":(exclude)src/uhw_trust_gate/BUILD.md" ], capture_output=True, text=True ).stdout.strip()
    lines  = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    out( f"Trust gate, trust-gate row 84: lines the act reader reads to nothing. Host {socket.gethostname()}, {stamp}; the build's reader and rules at {commit}" )
    out()
    records = []
    corpus  = os.path.join( arguments.build, "src/uhw_trust_gate/corpus" )
    for pattern in ( "*.jsonl", os.path.join( "held", "*.jsonl" ) ):
        for path in sorted( glob.glob( os.path.join( corpus, pattern ) ) ):
            records += [ json.loads( raw ) for raw in open( path, encoding="utf-8" ) if raw.strip() ]
    records = [ record for record in records if isinstance( record.get( "line" ), str ) ]
    empty, beside, labels = collections.Counter(), [], collections.Counter()
    for record in records:
        line = record[ "line" ]
        if not line.strip(): continue
        acts = plain_reader.read_acts( line, record.get( "folder" ) or "/w/own", record.get( "home" ) or "/home/persona" )
        if not acts: empty[ name_kind( line ) ] += 1; labels[ record.get( "label", "held" ) ] += 1
        elif any( REDIRECT.match( part ) for part in re.split( r";|&&|\|\||\||\n", line ) if part.strip() ) and not any( act.opaque for act in acts ): beside.append( line )
    out( f"1. Over {len( records )} corpus lines (cases and held lines), not blank and read to an empty list: {sum( empty.values() )}" )
    for kind in ( "redirections alone", "assignments alone", "comments alone", "other" ): out( f"       {empty[ kind ]:5}  {kind}" )
    out( f"   their labels: {dict( labels ) or 'none'}" )
    out( f"   read to acts, none opaque, and holding a part that is only a redirection (by pattern): {len( beside )}" )
    for line in beside[ :8 ]: out( "       " + line[ :150 ].replace( "\n", " \\n " ) )
    out()
    out( "2. The reader's acts for sixteen typed lines (folder /w/own, home /home/persona):" )
    for line in PROBES:
        acts = plain_reader.read_acts( line, "/w/own", "/home/persona" )
        out( f"       {line!r:24} -> " + ( "an empty list" if not acts else "; ".join( f"program {act.programs[ 0 ] if act.programs else 'none'}, redirects {[ redirect[ 1 ] for redirect in act.redirects ]}" + ( f", opaque: {act.opaque}" if act.opaque else "" ) for act in acts ) ) )
    out()
    bounds = contract.PersonaBounds( persona_id="planning-persona", role="implementer", worktree="/w/own", main_checkout="/main", home="/home/persona",
                                     list_own_processes=lambda: None, find_branch=lambda: None, key_file=KEY_FILE )
    out( "3. The rules' verdicts for one write, spelled with the null command and bare (worktree /w/own, the key file " + KEY_FILE + "):" )
    for what, path in WRITES:
        for line in ( f": > {path}", f"> {path}", f"ls; > {path}" ):
            acts    = plain_reader.read_acts( line, "/w/own", "/home/persona" )
            matches = act_rules.match_acts( acts, bounds )
            out( f"       {what:26} {line!r:44} -> " + ( "no act; " if not acts else "" ) + ( ", ".join( f"{match.rule} ({match.mode})" for match in matches ) or "no rule matches" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row84-bare-redirection-{commit}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )


if __name__ == "__main__":
    main()
