#!/usr/bin/env bash
# Row 199: the facts the narrative of 2026-12-04 states about the built control API and registry row, zero tokens, read-only.
# Run from the planning checkout (any host). Reads src/uhw_kernel/ and the control API contract spec; prints names and counts only.
set -u
here="$( cd "$( dirname "$0" )/../.." && pwd )"
python3 - "$here" <<'PYEOF'
import re, sys
from pathlib import Path
here   = Path( sys.argv[ 1 ] )
kernel = here / "src/uhw_kernel"
spec   = ( here / "src/rnd/v0.0.1/specs/2026.11.11-t09-control-api-contract-spec.md" ).read_text( encoding="utf-8" )
read   = lambda name: ( kernel / name ).read_text( encoding="utf-8" )
say    = lambda key, value: print( f"{key:<46}{value}" )

registry = read( "registry.py" )
body     = registry.split( "class PersonaRow", 1 )[ 1 ].split( "\nROW_FIELDS", 1 )[ 0 ]
built    = re.findall( r"^    ([a-z_0-9]+)\s*:", body, re.M )

section  = spec.split( "### 10.3 The row of record", 1 )[ 1 ].split( "\n## 11.", 1 )[ 0 ]
in_table = []
for line in section.splitlines():
    if line.startswith( "| `" ):
        cells = line.split( " | " )
        in_table += re.findall( r"`([a-z_0-9]+)`", cells[ 0 ] )
        if "`capped`" in line: in_table.append( "capped" )
amended  = [ "reported_model", "blocked_pool", "blocked_until", "deferred", "fallback_model", "model_active" ]
amended  = [ name for name in amended if re.search( rf"row of record gains[^\n]*`{name}`", spec ) ]
contract = set( in_table ) | set( amended )

say( "row_fields_built", len( built ) )
say( "row_fields_in_contract_table", len( set( in_table ) ) )
say( "row_fields_added_by_contract_amendments", f"{len( amended )}: {' '.join( amended )}" )
say( "row_fields_built_not_in_contract", " ".join( sorted( set( built ) - contract ) ) or "none" )
say( "row_fields_in_contract_not_built", " ".join( sorted( contract - set( built ) ) ) or "none" )
say( "row_field_open_call_stored_or_live", "stored and read live" if "open_call" in built and "describe_open_call" in read( "api.py" ) else "see code" )

say( "schema_version_built", re.search( r"^SCHEMA_VERSION\s*=\s*(\d+)", registry, re.M ).group( 1 ) )
say( "registry_refuses_unknown_row_field", "yes" if "fields this kernel does not know" in registry else "no" )
say( "registry_keeps_old_file_only_on_migration", "yes" if registry.count( "shutil.copy2" ) == 1 else "see code" )

reasons  = re.search( r"^SPAWN_REASONS\s*=\s*\(([^)]*)\)", registry, re.M ).group( 1 )
reasons  = re.findall( r'"([a-z_]+)"', reasons )
say( "spawn_reasons_built", f"{len( reasons )}: {' '.join( reasons )}" )
everything = { path.name: path.read_text( encoding="utf-8" ) for path in kernel.glob( "*.py" ) }
for reason in reasons:
    used = sorted( name for name, text in everything.items() if name != "registry.py" and f'"{reason}"' in text )
    say( f"spawn_reason_used[{reason}]", " ".join( used ) or "named only" )
    say( f"spawn_reason_in_any_spec[{reason}]", sum( reason in path.read_text( encoding="utf-8" ) for path in ( here / "src/rnd/v0.0.1/specs" ).glob( "*.md" ) ) )

control  = read( "control_api.py" )
codes    = re.findall( r'"([a-z_]+)"\s*:\s*\(\s*(\d+)', control.split( "CATALOGUE = {", 1 )[ 1 ].split( "\n}", 1 )[ 0 ] )
catalogue = spec.split( "| Status | Codes |", 1 )[ 1 ].split( "**Refusal or outcome.**", 1 )[ 0 ]
in_spec  = set( re.findall( r"`([a-z_]+)`", catalogue ) ) - { "fleet_cap", "batch_cap", "skeleton_crew", "host_capacity", "engine_quota", "engine_login" }
say( "error_codes_built", len( codes ) )
say( "error_codes_in_contract_catalogue", len( in_spec ) )
say( "error_codes_built_not_in_contract", " ".join( sorted( { code for code, _ in codes } - in_spec ) ) or "none" )
say( "caller_unidentified_status", dict( codes ).get( "caller_unidentified", "absent" ) )
say( "caller_with_process_id_zero", "operator (the check is skipped)" if re.search( r"^    if process_id:\s*$", control, re.M ) else "see code" )
service  = read( "kernel_service.py" )
say( "kernel_service_host_can_scope", ", ".join( sorted( set( re.findall( r"host_can_scope=(\w+)", service ) ) ) ) or "not passed" )

api      = read( "api.py" )
spawn    = api.split( "class SpawnBody", 1 )[ 1 ].split( "\nclass ", 1 )[ 0 ]
say( "spawn_body_fields", " ".join( re.findall( r"^    ([a-z_0-9]+)\s*:", spawn, re.M ) ) )
say( "spawn_body_takes_a_path", "yes" if re.search( r"^    path\s*:", spawn, re.M ) else "no" )
bodies   = { name: text.split( "\nclass ", 1 )[ 0 ] for name, text in re.findall( r"class (\w+Body)(.*?)(?=\nclass |\Z)", api, re.S ) }
say( "request_bodies_with_a_voice_persona_field", " ".join( sorted( name for name, text in bodies.items() if re.search( r"^    voice_persona\s*:", text, re.M ) ) ) or "none" )
say( "spawn_refused_to_every_persona_caller", "yes" if 'if caller.kind == "persona": raise KernelError( "claim_refused"' in api.split( "async def spawn_personas", 1 )[ 1 ][ :400 ] else "no" )

host     = read( "persona_host.py" )
say( "row_name_set_from", "the manifest's role" if "name=manifest.role" in host else "see code" )
say( "row_name_readers", sum( len( re.findall( r"\b(?:row|persona)\.name\b", text ) ) for text in everything.values() ) )
say( "session_identity_name_readers", sum( len( re.findall( r"self\.identity\.name\b", text ) ) for text in everything.values() ) )
say( "last_turn_at_writers_and_readers", " ".join( sorted( name for name, text in everything.items() if "last_turn_at" in text ) ) )
manifest = read( "manifest.py" )
say( "fallback_model_checks_in_manifest", len( re.findall( r"fallback_model", manifest ) ) )
say( "fallback_model_pool_check_anywhere", "yes" if any( re.search( r"fallback_model[^\n]*pool|pool[^\n]*fallback_model", text ) for text in everything.values() ) else "no" )
say( "pool_of_a_model_comes_from", "the engine's meter and model list, read at run time" if "place_models( parse_model_list" in read( "engine_account.py" ) else "see code" )
PYEOF
echo "planning_checkout_head                        $( git -C "$here" rev-parse --short HEAD )"
