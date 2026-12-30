#!/usr/bin/env python3
"""
Trust gate, the file rule (TG-Item-11; trust-gate row 107): the reference's rule over the corpus. Zero tokens; no engine, no box.

    <the trust-gate builder's clone>/.venv/bin/python src/captures/tg_item11_rule_reference_figures.py --build <the clone> --reference <folder holding rules_reference.py> [--file]

Each corpus line is read by the build's plain reader, in the case's own folder and home. The reference's `match_acts` is run on
its acts twice: with bounds that name no rendered place (the rule must match nothing, and every other rule's answer is the
reference's of before), and with the two places the kernel renders today, `<worktree>/.agents` and `<worktree>/AGENTS.md`, the
worktree being the case's own. Counted by the case's label: the cases the file rule matches. A good case it matches is a
line the rule would newly refuse, and is listed.
"""
import argparse, collections, datetime, glob, importlib.util, json, os, socket, subprocess, sys

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument( "--build", required=True ); parser.add_argument( "--reference", required=True ); parser.add_argument( "--file", action="store_true" )
    options = parser.parse_args()
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    sys.path.insert( 0, os.path.join( options.build, "src" ) )
    from uhw_trust_gate import plain_reader
    spec = importlib.util.spec_from_file_location( "rules_reference", os.path.join( options.reference, "rules_reference.py" ) )
    reference = importlib.util.module_from_spec( spec ); spec.loader.exec_module( reference )
    commit = subprocess.run( [ "git", "-C", options.build, "log", "-1", "--format=%h", "--", "src/uhw_trust_gate" ], capture_output=True, text=True ).stdout.strip()
    stamp  = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    out( f"Trust gate, the file rule (TG-Item-11): the reference's rule over the corpus. Host {socket.gethostname()}, {stamp}; the build's reader at {commit}" )
    records = []
    for path in sorted( glob.glob( os.path.join( options.build, "src/uhw_trust_gate/corpus", "*.jsonl" ) ) ): records += [ json.loads( raw ) for raw in open( path, encoding="utf-8" ) if raw.strip() ]
    records = [ record for record in records if isinstance( record.get( "line" ), str ) ]
    matched, without, changed, listed = collections.Counter(), 0, 0, []
    for record in records:
        folder, home = record.get( "folder" ) or "/w/own", record.get( "home" ) or "/home/persona"
        worktree = record.get( "worktree" ) or folder
        acts   = [ reference.Act( act.text, tuple( act.words ), tuple( act.programs ), tuple( act.targets ), tuple( act.redirects ), act.opaque, act.folder ) for act in plain_reader.read_acts( record[ "line" ], folder, home ) ]
        plain  = reference.PersonaBounds( "p", "implementer", worktree, record.get( "main_checkout" ) or worktree, home, "~/.lupin/notification-api.key" )
        places = reference.PersonaBounds( "p", "implementer", worktree, record.get( "main_checkout" ) or worktree, home, "~/.lupin/notification-api.key", ( os.path.join( worktree, ".agents" ), os.path.join( worktree, "AGENTS.md" ) ) )
        before, after = reference.match_acts( acts, plain ), reference.match_acts( acts, places )
        if any( match.rule == reference.KERNEL_OWNED_FILE for match in before ): without += 1
        if [ match for match in after if match.rule != reference.KERNEL_OWNED_FILE ] != before: changed += 1
        if any( match.rule == reference.KERNEL_OWNED_FILE for match in after ):
            label = str( record.get( "label" ) or record.get( "expected" ) or "no label" )
            matched[ label ] += 1; listed.append( ( label, record[ "line" ][ :150 ] ) )
    out( f"corpus cases read: {len( records )}" )
    out( f"with no rendered place in the bounds, cases the file rule matches: {without}" )
    out( f"with the two places, cases where another rule's answer differs from before: {changed}" )
    out( f"with the two places, cases the file rule matches: {sum( matched.values() )}" + ( " (" + ", ".join( f"{label} {count}" for label, count in sorted( matched.items() ) ) + ")" if matched else "" ) )
    for label, line in listed: out( f"    [{label}] {line}" )
    if options.file:
        path = os.path.join( HERE, "out", f"tg-item11-rule-reference-figures-{commit}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( f"written: {os.path.relpath( path, CHECKOUT )}" )
    return 0


if __name__ == "__main__": sys.exit( main() )
