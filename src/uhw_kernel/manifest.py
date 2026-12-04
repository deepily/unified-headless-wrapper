"""A persona's manifest: load, validate, fill and render (Phase 1 spec, Section 8; launch-per-persona spec, Sections 6 and 7;
fleet spec, Sections 3 and 13; built-in tools spec, Sections 3 and 6).

A manifest is a template handed to the spawn route. It carries no `persona_id`: the kernel mints the id (D46), fills
`{persona_id}` into the template and writes the rendered copy, which gains `persona_id`, `project` and `sender_id`, to
`personas/<persona_id>/manifest.yaml`. The engine's launch (its line, environment and files) is `launch.py`'s.

What is checked, all at once and naming each field: the role; the engine (the Jetski family only; Claude Code's adapter is
outside the first MVP); the mode, which must be one `launch_mode.py` has a word for; the billing route the engine can serve
(`vertex` on Claude alone, `cloud` not yet captured); the built-in tool list, through `builtin_tools.validate_tool_list`; the
optional fields' shapes. A manifest that names no `native_tools` takes its role's list from the role table.

Reads YAML with PyYAML (the shared virtual environment carries it; the spec's own code names it). No import from lupin.
"""
import os
import re
from dataclasses import dataclass, fields, replace

import yaml

from uhw_kernel import builtin_tools, launch_mode

ROLES    = ( "chief_of_staff", "manager", "steward", "author", "implementer", "reviewer", "tester" )
ENGINES  = tuple( sorted( builtin_tools.ENGINES ) )                                      # agy, jetski
BILLING  = ( "default", "vertex", "cloud" )
RESUME_MISMATCH_WORDS = ( "stop", "continue" )
MODES    = { engine: set( launch_mode.MANIFEST_MODES ) for engine in launch_mode.ENGINE_MODE_WORDS }   # D47; widened in `launch_mode.py` alone
PERSONA_ID_PATTERN = re.compile( r"^[0-9a-f]{8}$" )
PERSONA_ID_PLACEHOLDER = "{persona_id}"
RIDER_KEYS = ( "prepend", "append", "rider_version" )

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
    """A manifest the kernel refuses before admission or launch; the message names every field at fault."""


@dataclass
class Manifest:
    """One manifest, a template or a rendered copy. `persona_id` and `sender_id` are None in a template."""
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
    persona_id         : str | None = None
    sender_id          : str | None = None


REQUIRED_KEYS = ( "role", "engine", "model", "mode", "workspace", "instructions" )
ADMITTED_KEYS = tuple( item.name for item in fields( Manifest ) )


def build_role_tools( role, engine ):
    """
    Requires:
        - role is one of ROLES; engine is one of ENGINES

    Ensures:
        - returns the role's built-in tools for that engine as a new list: the role table's row, without `invoke_subagent`
          on AGY (D39); never `manage_task`
    Raises:
        - ManifestError for a role or an engine outside the tables
    """
    if role not in ROLE_TOOLS: raise ManifestError( f"role: {role!r} is not one of {', '.join( ROLES )}" )
    if engine not in ENGINES: raise ManifestError( f"engine: {engine!r} is not one of {', '.join( ENGINES )}" )
    return [ name for name in ROLE_TOOLS[ role ] if not ( name == "invoke_subagent" and engine in NO_SUBAGENT_ENGINES ) ]


def get_native_tools( manifest ):
    """Ensures: the manifest's own list, or its role's for its engine when it names none."""
    return list( manifest.native_tools ) if manifest.native_tools is not None else build_role_tools( manifest.role, manifest.engine )


def get_mcp_role( manifest ):
    """Ensures: the role whose tool-server exposure the persona gets: `mcp_role`, or the role itself."""
    return manifest.mcp_role if manifest.mcp_role is not None else manifest.role


def parse_manifest( text, rendered=False ):
    """
    Requires:
        - text is YAML; rendered is True for a copy the kernel wrote (it may carry `persona_id` and `sender_id`)

    Ensures:
        - returns a Manifest with every key the text names; nothing is validated here but the keys: a missing required
          key, an unknown key, and `persona_id` or `sender_id` in a template are refused, all at once

    Raises:
        - ManifestError for text that is not YAML or not a mapping, or for the key faults above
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
    """Ensures: a fault naming the route and the engine when the engine cannot serve the billing route (fleet spec, Section 13)."""
    if manifest.billing not in BILLING:
        faults.append( f"billing: {manifest.billing!r} is not one of {', '.join( BILLING )}" )
    elif manifest.billing == "vertex" and manifest.engine != "claude":
        faults.append( f"billing: vertex is not available on engine {manifest.engine}" )
    elif manifest.billing == "cloud":
        faults.append( f"billing: cloud is not yet captured on engine {manifest.engine}" )


def check_inbox( faults, inbox ):
    """Ensures: a fault unless inbox is None or `{ rider: { prepend?, append?, rider_version? } }` of strings."""
    if inbox is None: return
    if not isinstance( inbox, dict ) or set( inbox ) - { "rider" }:
        faults.append( "inbox: only `rider` is admitted" )
        return
    rider = inbox.get( "rider" )
    if rider is None: return
    if not isinstance( rider, dict ) or set( rider ) - set( RIDER_KEYS ) or not all( isinstance( value, str ) for value in rider.values() ):
        faults.append( f"inbox.rider: a mapping of {', '.join( RIDER_KEYS )} to text" )


def validate_manifest( manifest ):
    """
    Requires:
        - manifest is a Manifest

    Ensures:
        - returns None when the manifest is admitted
    Raises:
        - ManifestError naming every faulty field at once (the field first, then the ruling): role; engine; the mode against
          `MODES`; billing against the engine; `native_tools` through `builtin_tools.validate_tool_list`; the shapes of
          `workspace`, `instructions`, `rules`, `brief`, `on_resume_mismatch`, `mcp_role`, `voice_preference`, `inbox` and the rest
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
    if manifest.persona_id is not None and not PERSONA_ID_PATTERN.match( str( manifest.persona_id ) ): faults.append( f"persona_id: {manifest.persona_id!r} is not eight hex digits" )
    if faults: raise ManifestError( "; ".join( faults ) )


def find_role_mismatch( body_role, manifest_role ):
    """
    A whole manifest handed over beside a role (control API contract spec, amendment of 2026-12-04, row 199, ruling 6).
    Ensures: None when the body's role is the manifest's; else the `detail` of the 422 `invalid_value` refusal
    """
    if body_role == manifest_role: return None
    return { "field": "role", "rule": "manifest_role", "value": body_role, "manifest_role": manifest_role }


def find_fallback_pool_fault( model, fallback_model, find_pool ):
    """
    The fallback model's pool (row 199, ruling 7). Applied at admission and at `PATCH`, where the meter's placing of models is at hand;
    it is called from there in Phase 2, with the fallback itself (Quota-8).

    Requires:
        - find_pool( model ) returns the pool a model draws on, or None when the engine's lists do not place it

    Ensures:
        - None when there is no fallback, or when either model is unplaced (the unplaced-model warning already tells it)
        - else, when both draw on one pool, the `detail` of the 422 `invalid_value` refusal, naming the pool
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
    """Ensures: every `{persona_id}` in the text is the id; any other brace is left alone (instructions may hold code)."""
    return text.replace( PERSONA_ID_PLACEHOLDER, persona_id ) if isinstance( text, str ) else text


def fill_template( manifest, persona_id, project, sender_id ):
    """
    Requires:
        - manifest validates; persona_id is eight hex digits; project and sender_id are the registry row's

    Ensures:
        - returns a new Manifest whose `workspace`, `instructions`, `brief` and rider texts have `{persona_id}` filled, whose
          `native_tools` and `mcp_role` are resolved, and which carries `persona_id`, `project` and `sender_id`
    Raises:
        - ManifestError when the manifest does not validate or the id is not eight hex digits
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
    """Ensures: the YAML of the manifest in its field order, every field present (a None is written `null`), unicode kept."""
    return yaml.safe_dump( { item.name: getattr( manifest, item.name ) for item in fields( Manifest ) }, sort_keys=False, allow_unicode=True )


def get_persona_directory( kernel_home, persona_id ):
    """Ensures: `<kernel_home>/personas/<persona_id>`, the folder of the persona's manifest, prompt record and inbox ledger."""
    return os.path.join( kernel_home, "personas", persona_id )


def write_rendered_manifest( persona_directory, manifest ):
    """
    Requires:
        - manifest is a filled Manifest (it has a `persona_id`)

    Ensures:
        - `<persona_directory>/manifest.yaml` holds the rendered text, written to a temporary file in the same folder, synced,
          then renamed over any earlier copy; returns the file's path
    """
    os.makedirs( persona_directory, exist_ok=True )
    path      = os.path.join( persona_directory, "manifest.yaml" )
    temporary = path + ".tmp"
    with open( temporary, "w", encoding="utf-8" ) as handle:
        handle.write( render_manifest_text( manifest ) )
        handle.flush()
        os.fsync( handle.fileno() )
    os.replace( temporary, path )
    return path
