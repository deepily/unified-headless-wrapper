#!/usr/bin/env python3
"""The model names of the context windows table against the names the engines give on this host. Zero tokens.

Row 149 of "Outstanding actions" (2026-11-28): the table of `kernel context windows <engine> <model> …` settings was
written on 2026-11-09; a model with no row reads `unknown` and is never acted on (context exhaustion spec, Section 3,
ruling 2), so a row under a name no engine gives is a row nothing reads.

    python3 src/captures/t23_context_window_model_names.py            # the report, also written under src/captures/out/
    python3 src/captures/t23_context_window_model_names.py --check    # exit 1 while a row's name is one its engine does not give
    python3 src/captures/t23_context_window_model_names.py --lupin <a lupin checkout>

Ruled 2026-11-29 (row 149): the retired fast Gemini model's row is withdrawn; Fable 5.2, High, gains a row on agy and
jetski; the table is consulted under the name the engine reports, which is why the names here are compared with
what the engines list and write, not with what a manifest may ask for.

What it reads, and never writes: the table in the context exhaustion spec (Section 4 and its amendments, less the
withdrawn rows) and in lupin's `lupin-app.ini`;
`<engine> models` for the Jetski family (the engine's own list, no model call); the model name each engine wrote into
its own transcripts on this host; Claude Code's settings file. It makes no model call.

What it takes for "the engine gives the name": for agy and jetski, the name is in `<engine> models`; for claude, which
has no list command, the name is one Claude Code wrote into a transcript on this host (a weaker test, said as such).
An engine whose binary is not on this host is reported `not on this host` and is not a fault.
"""
import collections
import datetime
import glob
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import zoneinfo

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import t15_kernel_settings_without_splainer_line as record_names

REPOSITORY = pathlib.Path( __file__ ).resolve().parents[ 2 ]
RECORD     = REPOSITORY / "src/rnd/v0.0.1"
SPEC       = RECORD / "specs/2026.11.09-t23-context-exhaustion-spec.md"
PREFIX     = "kernel context windows "
QUANTITIES = ( "window tokens", "ceiling tokens" )
APP_ZONE   = zoneinfo.ZoneInfo( "America/New_York" )
HOME       = pathlib.Path.home()

AGY_TRANSCRIPTS    = str( HOME / ".gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl" )
JETSKI_TRANSCRIPTS = str( HOME / ".gemini/jetski/brain/*/.system_generated/logs/transcript.jsonl" )
CLAUDE_TRANSCRIPTS = str( HOME / ".claude/projects/**/*.jsonl" )
CLAUDE_SETTINGS    = HOME / ".claude/settings.json"
MODEL_FIELD        = re.compile( r'"model":"([^"]+)"' )


def normalize_model_name( name ):
    """As the turn-end policy spec's amendment of 2026-11-16 (row 57) has it: lowercase; a hyphen for each colon, equals sign or run of spaces."""
    return re.sub( r"[:=\s]+", "-", name.strip().lower() )


def read_table_rows( text ):
    """Ensures: { ( engine, model ): { quantity: value } } from every line that opens with the prefix."""
    rows = collections.defaultdict( dict )
    for line in text.splitlines():
        if not line.startswith( PREFIX ) or "=" not in line:
            continue
        key, value = ( part.strip() for part in line.split( "=", 1 ) )
        for quantity in QUANTITIES:
            if key.endswith( " " + quantity ):
                words = key[ len( PREFIX ) : -len( quantity ) ].split()
                if len( words ) == 2 and value.isdigit():
                    rows[ ( words[ 0 ], words[ 1 ] ) ][ quantity ] = int( value )
    return dict( rows )


def read_spec_table():
    """Ensures: the table as last amended: every row the spec writes, in Section 4 or in an amendment, less the rows
    whose settings the ledger of withdrawn names holds (`t15_kernel_settings_without_splainer_line.py`)."""
    rows = read_table_rows( SPEC.read_text() )
    return { key: quantities for key, quantities in rows.items()
             if not any( f"{PREFIX}{key[ 0 ]} {key[ 1 ]} {quantity}" in record_names.WITHDRAWN for quantity in QUANTITIES ) }


def list_engine_models( binary ):
    """Ensures: ( { model id: display name }, None ), or ( None, why ) when the engine cannot be asked."""
    if shutil.which( binary ) is None:
        return None, "not on this host"
    try:
        done = subprocess.run( [ binary, "models" ], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60 )
    except Exception as problem:
        return None, f"{type( problem ).__name__}: {problem}"
    models = {}
    for line in done.stdout.splitlines():
        if "\t" in line:
            identifier, name = line.split( "\t", 1 )
            models[ identifier.strip() ] = name.strip()
    if not models:
        return None, f"`{binary} models` listed nothing (exit {done.returncode})"
    return models, None


def get_engine_version( binary ):
    if shutil.which( binary ) is None:
        return "not on this host"
    try:
        return subprocess.run( [ binary, "--version" ], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30 ).stdout.strip().splitlines()[ 0 ]
    except Exception as problem:
        return f"{type( problem ).__name__}"


def count_recorded_names( pattern ):
    """Ensures: { name: ( files, newest modification time ) } for every `"model":"…"` an engine wrote into its transcripts."""
    seen = {}
    for path in glob.glob( pattern, recursive=True ):
        try:
            names = set( MODEL_FIELD.findall( pathlib.Path( path ).read_text( errors="replace" ) ) )
        except OSError:
            continue
        modified = os.path.getmtime( path )
        for name in names:
            files, newest = seen.get( name, ( 0, 0.0 ) )
            seen[ name ] = ( files + 1, max( newest, modified ) )
    return seen


def format_day( stamp ):
    return datetime.datetime.fromtimestamp( stamp, APP_ZONE ).strftime( "%Y-%m-%d" )


def find_names_in_record( names ):
    """Ensures: { name: [ file names ] } for the framework and the specs, the table's own settings lines left out."""
    found = collections.defaultdict( list )
    for path in [ RECORD / "01-framework.md" ] + sorted( ( RECORD / "specs" ).glob( "*.md" ) ):
        lines = [ line for line in path.read_text().splitlines() if PREFIX not in line ]
        for name in names:
            pattern = re.compile( r"(?<![\w.\-])" + re.escape( name ) + r"(?![\w.\-\[])" )
            hits = sum( 1 for line in lines if pattern.search( line ) )
            if hits:
                found[ name ].append( f"{path.name} ({hits})" )
    return found


def main():
    arguments = sys.argv[ 1 : ]
    check     = "--check" in arguments
    lupin     = pathlib.Path( arguments[ arguments.index( "--lupin" ) + 1 ] ) if "--lupin" in arguments else pathlib.Path( "/mnt/lupin-data/lupin" )
    now       = datetime.datetime.now( APP_ZONE )
    lines     = []
    say       = lines.append

    spec_rows  = read_spec_table()
    ini_path   = lupin / "src/conf/lupin-app.ini"
    lupin_rows = read_table_rows( ini_path.read_text() ) if ini_path.exists() else None

    say( f"# The context windows table's model names against the engines, {socket.gethostname()}, {now:%Y-%m-%d %H:%M} US Eastern" )
    say( "" )
    say( "## The table" )
    say( f"spec, as last amended: {len( spec_rows )} rows, {sum( len( v ) for v in spec_rows.values() )} settings" )
    if lupin_rows is None:
        say( f"lupin: {ini_path} not found" )
    else:
        same = "the same rows and values" if lupin_rows == spec_rows else "DIFFERS from the spec"
        say( f"lupin ({ini_path}): {len( lupin_rows )} rows, {sum( len( v ) for v in lupin_rows.values() )} settings, {same}" )

    listings, versions, recorded = {}, {}, {}
    for engine in ( "agy", "jetski" ):
        listings[ engine ] = list_engine_models( engine )
        versions[ engine ] = get_engine_version( engine )
    versions[ "claude" ] = get_engine_version( "claude" )
    recorded[ "agy" ]    = count_recorded_names( AGY_TRANSCRIPTS )
    recorded[ "jetski" ] = count_recorded_names( JETSKI_TRANSCRIPTS )
    recorded[ "claude" ] = { k: v for k, v in count_recorded_names( CLAUDE_TRANSCRIPTS ).items() if not k.startswith( "<" ) }

    say( "" )
    say( "## The engines" )
    for engine in ( "agy", "jetski", "claude" ):
        say( f"{engine}: version {versions[ engine ]}" )
    for engine in ( "agy", "jetski" ):
        models, why = listings[ engine ]
        say( f"`{engine} models`: " + ( f"{len( models )} names" if models else why ) )

    say( "" )
    say( "## Each row" )
    faults = []
    for ( engine, model ), quantities in sorted( spec_rows.items() ):
        files, newest = recorded.get( engine, {} ).get( model, ( 0, 0.0 ) )
        wrote = f"written into {files} transcripts here, newest {format_day( newest )}" if files else "in no transcript here"
        if engine in listings:
            models, why = listings[ engine ]
            if models is None:
                verdict = f"not checked ({why})"
            elif model in { normalize_model_name( m ) for m in models }:
                verdict = "listed"
            else:
                verdict = "NOT LISTED"
                faults.append( ( engine, model ) )
        else:
            verdict = "no list command; " + ( "seen" if files else "NOT SEEN" )
            if not files:
                faults.append( ( engine, model ) )
        say( f"{engine:7} {model:22} window {quantities.get( 'window tokens' ):>8}  ceiling {quantities.get( 'ceiling tokens' ):>7}  {verdict}; {wrote}" )

    say( "" )
    say( "## Names the engines give that have no row" )
    for engine in ( "agy", "jetski" ):
        models, why = listings[ engine ]
        if models is None:
            say( f"{engine}: {why}" )
            continue
        without = [ m for m in models if ( engine, normalize_model_name( m ) ) not in spec_rows ]
        say( f"{engine}: {len( without )} of {len( models )} listed names have no row" )
        for identifier in without:
            files, newest = recorded[ engine ].get( identifier, ( 0, 0.0 ) )
            used = f"   <- written into {files} transcripts here, newest {format_day( newest )}" if files else ""
            say( f"    {identifier:26} {models[ identifier ]}{used}" )
    for engine in ( "agy", "jetski", "claude" ):
        listed = listings.get( engine, ( None, None ) )[ 0 ] or {}
        for name, ( files, newest ) in sorted( recorded[ engine ].items() ):
            if ( engine, normalize_model_name( name ) ) not in spec_rows and name not in listed:
                say( f"{engine}: `{name}` has no row and is in no list; written into {files} transcripts here, newest {format_day( newest )}" )

    say( "" )
    say( "## The forms of a name `agy --model` takes (asked with `/usage`, which makes no model call)" )
    models = listings[ "agy" ][ 0 ]
    if models:
        listed  = next( ( m for m in models if ( "agy", m ) in spec_rows ), next( iter( models ) ) )
        retired = [ model for ( engine, model ) in faults if engine == "agy" ]
        forms   = [ ( "the listed name", listed ), ( "its display name", models[ listed ] ), ( "in capitals", listed.upper() ) ]
        forms  += [ ( "a row's name that is not listed", name ) for name in retired ]
        for label, form in forms:
            try:
                done   = subprocess.run( [ "agy", "-p", "/usage", "--model", form, "--output-format", "json" ], stdin=subprocess.DEVNULL,
                                         capture_output=True, text=True, timeout=60, cwd="/tmp" )
                answer = "taken" if '"status":"SUCCESS"' in done.stdout else "REFUSED: " + ( done.stdout + done.stderr ).strip().splitlines()[ 0 ][ :150 ]
            except Exception as problem:
                answer = f"{type( problem ).__name__}"
            say( f"{label:32} {form!r:28} {answer}" )
    else:
        say( listings[ "agy" ][ 1 ] )

    say( "" )
    say( "## What Claude Code is told and what it writes" )
    if CLAUDE_SETTINGS.exists():
        try:
            settings = json.loads( CLAUDE_SETTINGS.read_text() )
            say( f"settings `model`: {settings.get( 'model' )!r}" )
            for key, value in sorted( ( settings.get( "env" ) or {} ).items() ):
                if "MODEL" in key:
                    say( f"settings env {key} = {value}" )
        except ValueError as problem:
            say( f"settings unreadable: {problem}" )
    else:
        say( f"{CLAUDE_SETTINGS} not found" )
    for name, ( files, newest ) in sorted( recorded[ "claude" ].items() ):
        say( f"transcripts write `{name}`: {files} files, newest {format_day( newest )}" )

    say( "" )
    say( "## Where else the record writes the table's names (outside the table's own settings lines)" )
    names = sorted( { model for ( _, model ) in spec_rows } )
    found = find_names_in_record( names )
    for name in names:
        say( f"{name}: " + ( ", ".join( found[ name ] ) if found[ name ] else "nowhere else" ) )

    say( "" )
    say( f"{len( faults )} faults: " + ( ", ".join( f"{e} {m}" for e, m in faults ) if faults else "every row's name is one its engine gives, where the engine is on this host" ) )

    report = "\n".join( lines ) + "\n"
    sys.stdout.write( report )
    if not check:
        out = REPOSITORY / "src/captures/out" / f"t23-context-window-model-names-{socket.gethostname()}-{now:%Y%m%d}.txt"
        out.write_text( report )
        print( f"written: {out.relative_to( REPOSITORY )}" )
    return 1 if ( check and faults ) else 0


if __name__ == "__main__":
    sys.exit( main() )
