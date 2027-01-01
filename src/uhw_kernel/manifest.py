"""
Load, validate, fill, and render a persona's YAML manifest.

A template carries no `persona_id` or `sender_id`. The kernel mints `persona_id`, fills
`{persona_id}`, and writes the rendered copy to `personas/<persona_id>/manifest.yaml`.
Validation checks all fields at once: role, engine, mode, billing route, built-in tools,
and optional shapes. A manifest without `native_tools` uses its role's default tool list.
Engine launch details belong to `launch.py`. This module parses YAML with PyYAML and
never imports from lupin.
"""
import os
import re
from dataclasses import dataclass, fields, replace

import yaml

from uhw_kernel import builtin_tools, launch_mode
from uhw_kernel.rendered_places import write_whole_file

ROLES    = ( "chief_of_staff", "manager", "steward", "author", "implementer", "reviewer", "tester" )
ENGINES  = tuple( sorted( builtin_tools.ENGINES ) )                                      # agy, jetski
BILLING  = ( "default", "vertex", "cloud" )
RESUME_MISMATCH_WORDS = ( "stop", "continue" )
MODES    = { engine: set( launch_mode.MANIFEST_MODES ) for engine in launch_mode.ENGINE_MODE_WORDS }   # D47; widened in `launch_mode.py` alone
PERSONA_ID_PATTERN = re.compile( r"^[0-9a-f]{8}$" )
PERSONA_ID_PLACEHOLDER = "{persona_id}"
RIDER_KEYS = ( "prepend", "append", "rider_version" )

# The per-persona settings blocks (context exhaustion, log schema and host capacity specs; the nested form ruled 2026-12-11).
# A tuple is the closed set of words a key admits; None marks a number, checked in `check_setting_blocks`.
SETTING_BLOCKS = {
    "pressure" : { "action": ( "respin", "advise" ), "respin_ratio": None, "compaction_action": ( "none", "interrupt" ) },
    "watch"    : { "held_turn_action": ( "advise", "interrupt" ) },
    "memory"   : { "action": ( "respin", "advise" ), "cap": None, "respin_ratio": None },
}

# The role table's Section 1 after the built-in tools ruling (Jetski-family names, current names only). `manage_task` is never
# listed: the engine attaches it beside `run_command`. `invoke_subagent` is the chief of staff's alone, and not on AGY (D39).
ROLE_TOOLS = {
    "chief_of_staff": ( "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" ),
    "manager"       : ( "run_command", "read_file", "write_file", "edit_file", "search_web" ),
    "steward"       : ( "run_command", "read_file", "write_file", "edit_file" ),
    "author"        : ( "run_command", "read_file", "write_file", "edit_file", "search_web" ),
    "implementer"   : ( "run_command", "read_file", "write_file", "edit_file", "search_web" ),
    "reviewer"      : ( "run_command", "read_file", "search_web" ),
    "tester"        : ( "run_command", "read_file", "write_file", "edit_file" ),
}
NO_SUBAGENT_ENGINES = ( "agy", )

# The override keys a spawn may carry over its template (fleet spec, Section 3, and the sign-in and quota amendment).
OVERRIDE_KEYS = ( "engine", "model", "project", "brief", "voice_preference", "seed_memento", "billing", "fallback_model" )
RENDERED_KEYS = ( "persona_id", "sender_id" )


class ManifestError( ValueError ):
    """
    Manifest rejected by the kernel before admission or launch.

    The message names every field at fault.
    """


@dataclass
class Manifest:
    """
    One manifest, a template or a rendered copy.

    `persona_id` and `sender_id` are None in a template.
    """
    role               : str
    engine             : str
    model              : str
    mode               : str
    workspace          : str
    instructions       : str
    rules              : object     = "default"
    brief              : str | None = None
    on_resume_mismatch : str        = "stop"
    native_tools       : list | None = None      # None: the role's list
    mcp_role           : str | None = None       # None: the role
    billing            : str        = "default"
    project            : str | None = None
    voice_preference   : list | None = None
    seed_memento       : str | None = None
    fallback_model     : str | None = None
    inbox              : dict | None = None
    pressure           : dict | None = None
    watch              : dict | None = None
    memory             : dict | None = None
    persona_id         : str | None = None
    sender_id          : str | None = None


REQUIRED_KEYS = ( "role", "engine", "model", "mode", "workspace", "instructions" )
ADMITTED_KEYS = tuple( item.name for item in fields( Manifest ) )


def build_role_tools( role, engine ):
    """
    Return the built-in tool names for a role and engine.

    Requires:
        - role is a supported role.
        - engine is a supported engine.

    Ensures:
        - returns a new list of built-in tools from the role table.
        - omits `invoke_subagent` on AGY and never includes `manage_task`.

    Raises:
        - ManifestError when role or engine is not in the supported tables.
    """
    if role not in ROLE_TOOLS: raise ManifestError( f"role: {role!r} is not one of {', '.join( ROLES )}" )
    if engine not in ENGINES: raise ManifestError( f"engine: {engine!r} is not one of {', '.join( ENGINES )}" )
    return [ name for name in ROLE_TOOLS[ role ] if not ( name == "invoke_subagent" and engine in NO_SUBAGENT_ENGINES ) ]


def get_native_tools( manifest ):
    """Ensures: the manifest's own list, or its role's for its engine when it names none."""
    return list( manifest.native_tools ) if manifest.native_tools is not None else build_role_tools( manifest.role, manifest.engine )


def get_mcp_role( manifest ):
    """
    Return the role whose tool-server exposure the persona receives.

    Ensures:
        - returns `manifest.mcp_role` when it is not None, otherwise `manifest.role`

    Raises:
        - nothing
    """
    return manifest.mcp_role if manifest.mcp_role is not None else manifest.role


def find_manifest_value( manifest, key ):
    """
    Find the value a manifest holds at a dotted key.

    Requires:
        - manifest is a mapping (the manifest as written, its blocks nested) or None; key is dotted, as `memory.action`

    Ensures:
        - returns the value at the nested key, or None when any step of the path is absent or is no mapping

    Raises:
        - nothing
    """
    found = manifest
    for step in key.split( "." ):
        if not isinstance( found, dict ) or step not in found: return None
        found = found[ step ]
    return found


def read_persona_setting( key, row_settings, manifest, default ):
    """
    Read one setting of a persona at the moment of use.

    Requires:
        - key is the dotted key the control API admits, without `settings.` in front (`memory.action`)
        - row_settings is the row's `settings` mapping; manifest is the persona's manifest as a mapping, or None
        - default is the value in force when neither names the key: the baseline, or the kernel setting where the contract says the default lives there

    Ensures:
        - returns the row's override when the key is in `row_settings`, else the manifest's value at the same dotted key, else `default`

    Raises:
        - nothing
    """
    if key in row_settings: return row_settings[ key ]
    found = find_manifest_value( manifest, key )
    return default if found is None else found


def parse_manifest( text, rendered=False ):
    """
    Parse YAML manifest text into a Manifest and validate its keys.

    Requires:
        - text is a YAML string representing a mapping
        - rendered is True when parsing a kernel-written copy that may carry `persona_id` and `sender_id`

    Ensures:
        - returns a Manifest populated with every key in text
        - validates only the keys, reporting missing required keys, unknown keys, and template-forbidden keys together

    Raises:
        - ManifestError when text is invalid YAML or not a mapping
        - ManifestError when required keys are missing, unknown keys appear, or `persona_id` or `sender_id` appear in a template
    """
    try:
        document = yaml.safe_load( text )
    except yaml.YAMLError as error:
        raise ManifestError( f"manifest: not valid YAML: {error}" ) from error
    if not isinstance( document, dict ): raise ManifestError( "manifest: not a mapping of keys to values" )
    faults = []
    for key in document:
        if key in RENDERED_KEYS and not rendered:
            faults.append( f"{key}: a manifest template carries none; the kernel sets it (D46)" )
        elif key not in ADMITTED_KEYS:
            faults.append( f"{key}: not a manifest key" )
    for key in REQUIRED_KEYS:
        if key not in document: faults.append( f"{key}: required" )
    if faults: raise ManifestError( "; ".join( faults ) )
    return Manifest( **document )


def load_manifest( path, rendered=False ):
    """
    Requires:
        - path names a manifest file

    Ensures:
        - returns `parse_manifest` of its text
    Raises:
        - ManifestError as parse_manifest does; OSError when the file cannot be read
    """
    with open( path, encoding="utf-8" ) as handle: return parse_manifest( handle.read(), rendered )


def check_text_field( faults, name, value, optional=False ):
    """Ensures: a fault is added unless the value is a non-blank string (or None when optional)."""
    if value is None and optional: return
    if not isinstance( value, str ) or value.strip() == "": faults.append( f"{name}: must be a non-blank string" )


def check_billing( faults, manifest ):
    """
    Validate that the manifest engine can serve the configured billing route.

    Ensures:
        - Appends a fault naming the invalid route and valid options when the route is unknown.
        - Appends a fault naming the billing route and engine when the engine cannot serve the route.

    Raises:
        - nothing
    """
    if manifest.billing not in BILLING:
        faults.append( f"billing: {manifest.billing!r} is not one of {', '.join( BILLING )}" )
    elif manifest.billing == "vertex" and manifest.engine != "claude":
        faults.append( f"billing: vertex is not available on engine {manifest.engine}" )
    elif manifest.billing == "cloud":
        faults.append( f"billing: cloud is not yet captured on engine {manifest.engine}" )


def check_inbox( faults, inbox ):
    """
    Validate the optional manifest inbox mapping and record any faults.

    Ensures:
        - Appends a fault unless `inbox` is `None` or a mapping with at most a `rider` key.
        - When `rider` is present and not `None`, appends a fault unless it maps `prepend`, `append`, or `rider_version` to strings.

    Raises:
        - nothing
    """
    if inbox is None: return
    if not isinstance( inbox, dict ) or set( inbox ) - { "rider" }:
        faults.append( "inbox: only `rider` is admitted" )
        return
    rider = inbox.get( "rider" )
    if rider is None: return
    if not isinstance( rider, dict ) or set( rider ) - set( RIDER_KEYS ) or not all( isinstance( value, str ) for value in rider.values() ):
        faults.append( f"inbox.rider: a mapping of {', '.join( RIDER_KEYS )} to text" )


def check_setting_blocks( faults, manifest ):
    """
    Validate the optional `pressure`, `watch` and `memory` blocks and record every fault.

    A key left out, or written as `null`, takes the value in force without it.

    Ensures:
        - Appends a fault unless each block is `None` or a mapping.
        - Appends a fault naming the dotted key for a key the block does not admit, or a word outside its closed set.
        - Appends a fault unless a `respin_ratio` is a number above 0 and at most 1, and `memory.cap` a whole number of bytes above 0.

    Raises:
        - nothing
    """
    for name, admitted in SETTING_BLOCKS.items():
        block = getattr( manifest, name )
        if block is None: continue
        if not isinstance( block, dict ):
            faults.append( f"{name}: a mapping of {', '.join( admitted )}" )
            continue
        for key, value in block.items():
            if key not in admitted:
                faults.append( f"{name}.{key}: not a manifest key" )
            elif value is None:
                continue
            elif admitted[ key ] is not None:
                if value not in admitted[ key ]: faults.append( f"{name}.{key}: {value!r} is not one of {', '.join( admitted[ key ] )}" )
            elif key == "cap":
                if type( value ) is not int or value <= 0: faults.append( f"{name}.{key}: a whole number of bytes above 0" )
            elif type( value ) not in ( int, float ) or not 0 < value <= 1:
                faults.append( f"{name}.{key}: a number above 0 and at most 1" )


def validate_manifest( manifest ):
    """
    Requires:
        - manifest is a Manifest

    Ensures:
        - returns None when the manifest is admitted
    Raises:
        - ManifestError naming every faulty field at once (the field first, then the ruling): role; engine; the mode against
          `MODES`; billing against the engine; `native_tools` through `builtin_tools.validate_tool_list`; the shapes of
          `workspace`, `instructions`, `rules`, `brief`, `on_resume_mismatch`, `mcp_role`, `voice_preference`, `inbox`, the `pressure`, `watch` and `memory` blocks and the rest
    """
    faults = []
    if manifest.role not in ROLES: faults.append( f"role: {manifest.role!r} is not one of {', '.join( ROLES )}" )
    engine_known = manifest.engine in ENGINES
    if not engine_known:
        if manifest.engine == "claude": faults.append( "engine: 'claude': Claude Code's adapter is outside the first MVP" )
        else:                           faults.append( f"engine: {manifest.engine!r} is not one of {', '.join( ENGINES )}" )
    check_text_field( faults, "model", manifest.model )
    if engine_known and manifest.mode not in MODES[ manifest.engine ]:
        faults.append( f"mode: {manifest.mode!r} is not admitted on {manifest.engine} (D47); admitted: {sorted( MODES[ manifest.engine ] )}" )
    elif not engine_known and not isinstance( manifest.mode, str ):
        faults.append( "mode: must be a string" )
    check_text_field( faults, "workspace", manifest.workspace )
    check_text_field( faults, "instructions", manifest.instructions )
    if not isinstance( manifest.rules, ( str, dict ) ): faults.append( "rules: a word or a mapping of rule modes" )
    check_text_field( faults, "brief", manifest.brief, optional=True )
    if manifest.on_resume_mismatch not in RESUME_MISMATCH_WORDS:
        faults.append( f"on_resume_mismatch: {manifest.on_resume_mismatch!r} is not one of {', '.join( RESUME_MISMATCH_WORDS )}" )
    if manifest.mcp_role is not None and manifest.mcp_role not in ROLES: faults.append( f"mcp_role: {manifest.mcp_role!r} is not one of {', '.join( ROLES )}" )
    check_billing( faults, manifest )
    if manifest.native_tools is not None and engine_known:
        if not isinstance( manifest.native_tools, list ):
            faults.append( "native_tools: a list of tool names" )
        else:
            try:
                builtin_tools.validate_tool_list( manifest.engine, manifest.native_tools )
            except builtin_tools.ToolListError as error:
                faults.append( f"native_tools: {error}" )
    check_text_field( faults, "project", manifest.project, optional=True )
    if manifest.voice_preference is not None and ( not isinstance( manifest.voice_preference, list ) or not all( isinstance( word, str ) for word in manifest.voice_preference ) ):
        faults.append( "voice_preference: a list of persona names, `*` last when anything free will do" )
    check_text_field( faults, "seed_memento", manifest.seed_memento, optional=True )
    check_text_field( faults, "fallback_model", manifest.fallback_model, optional=True )
    if manifest.fallback_model is not None and manifest.fallback_model == manifest.model:
        faults.append( f"fallback_model: {manifest.fallback_model!r} is the model itself" )         # row 199, ruling 7; the pool is checked at admission, Phase 2
    check_inbox( faults, manifest.inbox )
    check_setting_blocks( faults, manifest )
    if manifest.persona_id is not None and not PERSONA_ID_PATTERN.match( str( manifest.persona_id ) ): faults.append( f"persona_id: {manifest.persona_id!r} is not eight hex digits" )
    if faults: raise ManifestError( "; ".join( faults ) )


def find_role_mismatch( body_role, manifest_role ):
    """
    Return the 422 refusal detail when body and manifest roles differ.

    Ensures:
        - Returns None when `body_role` equals `manifest_role`.
        - Returns the `detail` dict for a 422 `invalid_value` refusal otherwise.

    Raises:
        - nothing
    """
    if body_role == manifest_role: return None
    return { "field": "role", "rule": "manifest_role", "value": body_role, "manifest_role": manifest_role }


def find_fallback_pool_fault( model, fallback_model, find_pool ):
    """
    Check whether a model and its fallback share the same pool.

    Applied at admission and at `PATCH`, where the meter's model placement is available.

    Requires:
        - `find_pool(model)` returns the pool a model draws on, or `None` if unplaced.

    Ensures:
        - Returns `None` when there is no fallback, either model is unplaced, or their pools differ.
        - Returns the 422 `invalid_value` refusal `detail` dict naming the shared pool when both draw on one pool.

    Raises:
        - nothing
    """
    if not fallback_model: return None
    pool, fallback_pool = find_pool( model ), find_pool( fallback_model )
    if pool is None or fallback_pool is None or pool != fallback_pool: return None
    return { "field": "fallback_model", "rule": "different_pool", "value": fallback_model, "pool": pool }


def apply_overrides( template, overrides ):
    """
    Requires:
        - template is a Manifest; overrides is a dictionary

    Ensures:
        - returns a new Manifest with each override applied; the template is unchanged
    Raises:
        - ManifestError naming every key outside OVERRIDE_KEYS, before anything is applied (fleet spec, Section 3)
    """
    refused = sorted( key for key in overrides if key not in OVERRIDE_KEYS )
    if refused: raise ManifestError( "; ".join( f"{key}: not an override a spawn may carry (admitted: {', '.join( OVERRIDE_KEYS )})" for key in refused ) )
    return replace( template, **overrides )


def fill_text( text, persona_id ):
    """
    Replace `{persona_id}` placeholders in text with the given persona ID.

    Other braces are left untouched because instructions may contain code.

    Ensures:
        - Every `{persona_id}` in a string `text` is replaced with `persona_id`.
        - Any other brace in `text` is left unchanged.
        - Non-string `text` values are returned unchanged.

    Raises:
        - nothing
    """
    return text.replace( PERSONA_ID_PLACEHOLDER, persona_id ) if isinstance( text, str ) else text


def fill_template( manifest, persona_id, project, sender_id ):
    """
    Fill a manifest template with persona identifiers and resolved tool settings.

    Requires:
        - `manifest` passes validation.
        - `persona_id` is eight hex digits.
        - `project` and `sender_id` match the registry entry.

    Ensures:
        - Returns a new Manifest with `{persona_id}` filled in `workspace`, `instructions`, `brief`, `rules`, and rider texts.
        - Resolves `native_tools` and `mcp_role`.
        - Carries `persona_id`, `sender_id`, and `project`, keeping `manifest.project` when `project` is None.

    Raises:
        - ManifestError when `manifest` fails validation or `persona_id` is not eight hex digits.
    """
    validate_manifest( manifest )
    if not PERSONA_ID_PATTERN.match( persona_id ): raise ManifestError( f"persona_id: {persona_id!r} is not eight hex digits" )
    inbox = None
    if manifest.inbox is not None:
        rider = manifest.inbox.get( "rider" )
        inbox = { "rider": { key: fill_text( value, persona_id ) for key, value in rider.items() } } if rider is not None else {}
    rules = { key: fill_text( value, persona_id ) for key, value in manifest.rules.items() } if isinstance( manifest.rules, dict ) else manifest.rules
    return replace( manifest, workspace=fill_text( manifest.workspace, persona_id ), instructions=fill_text( manifest.instructions, persona_id ),
                    brief=fill_text( manifest.brief, persona_id ), rules=rules, inbox=inbox, native_tools=get_native_tools( manifest ),
                    mcp_role=get_mcp_role( manifest ), project=project if project is not None else manifest.project,
                    persona_id=persona_id, sender_id=sender_id )


def render_manifest_text( manifest ):
    """
    Render a manifest as YAML text.

    Ensures:
        - Returns the manifest serialized as YAML in its field order.
        - Every field is present, with None written as `null`.
        - Unicode characters are preserved.

    Raises:
        - nothing
    """
    return yaml.safe_dump( { item.name: getattr( manifest, item.name ) for item in fields( Manifest ) }, sort_keys=False, allow_unicode=True )


def build_template_path( manifest_directory, role ):
    """
    Return the path of the operator's manifest template for a role.

    Ensures:
        - returns `<manifest_directory>/<role>.yaml`, each underscore of the role written as a hyphen,
          so `chief_of_staff` reads `chief-of-staff.yaml`
        - no file is looked at

    Raises:
        - nothing
    """
    return os.path.join( manifest_directory, f"{role.replace( '_', '-' )}.yaml" )


def get_persona_directory( kernel_home, persona_id ):
    """
    Return the directory path for a persona.

    This folder holds the persona's manifest, prompt record, and inbox ledger.

    Ensures:
        - returns `<kernel_home>/personas/<persona_id>`

    Raises:
        - nothing
    """
    return os.path.join( kernel_home, "personas", persona_id )


def write_rendered_manifest( persona_directory, manifest ):
    """
    Requires:
        - manifest is a filled Manifest (it has a `persona_id`)

    Ensures:
        - `<persona_directory>/manifest.yaml` holds the rendered text, written whole over any earlier copy by
          `rendered_places.write_whole_file`; returns the file's path
    """
    os.makedirs( persona_directory, exist_ok=True )
    path = os.path.join( persona_directory, "manifest.yaml" )
    write_whole_file( path, render_manifest_text( manifest ) )
    return path
