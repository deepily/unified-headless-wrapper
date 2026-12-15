"""
Unit tests for manifest loading, validation, overrides, filling, and rendering.

Covers parsing, field and billing validation, role tool lists, launch mode checks, spawn overrides, template filling, and rendering.
"""
import os
import re
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from uhw_kernel import builtin_tools, launch_mode, manifest as manifest_module
from uhw_kernel.control_api import SETTINGS
from uhw_kernel.manifest import ( ADMITTED_KEYS, ENGINES, MODES, OVERRIDE_KEYS, ROLES, ROLE_TOOLS, Manifest, ManifestError, apply_overrides,
                                  build_role_tools, fill_template, get_mcp_role, get_native_tools, get_persona_directory, load_manifest,
                                  parse_manifest, read_persona_setting, render_manifest_text, validate_manifest, write_rendered_manifest )
from uhw_kernel.tests.project_paths import get_tests_root

FIXTURE  = get_tests_root() / "fixtures" / "chief-of-staff.yaml"
PERSONA  = "ab12cd34"
TEMPLATE = """\
role: reviewer
engine: jetski
model: opus-5.5-high
mode: auto
workspace: /work/{persona_id}
instructions: |
  Review {persona_id}'s work. A brace { stays.
brief: |
  Brief for {persona_id}.
"""


def make_manifest( **changes ):
    """
    Build a test manifest from the template with optional field overrides.

    Requires:
        - changes keys match fields on the parsed manifest.

    Ensures:
        - returns a manifest copied from the parsed template with changes applied.

    Raises:
        - nothing
    """
    return replace( parse_manifest( TEMPLATE ), **changes )


def refusal( manifest ):
    """
    Return the error text raised by validate_manifest for a rejected manifest.

    Ensures:
        - Returns the string form of the raised ManifestError.
        - Fails the test if validate_manifest admits the manifest.

    Raises:
        - pytest.raises failure when validate_manifest admits the manifest.
    """
    with pytest.raises( ManifestError ) as caught: validate_manifest( manifest )
    return str( caught.value )


# ---- Fleet-10, Tools-1, Mode-1 (validator clause)

def test_fleet_10_billing_vertex_with_engine_agy_is_refused_at_validation_naming_the_field_and_the_engine():
    """
    Verify that manifest validation refuses vertex billing on engine agy.

    Ensures:
        - Validation refuses a manifest with engine agy and billing vertex.
        - The refusal message names both the billing field and the agy engine.

    Raises:
        - AssertionError when the refusal message does not match the expected text.
    """
    text = refusal( make_manifest( engine="agy", billing="vertex" ) )
    assert text == "billing: vertex is not available on engine agy"


def test_billing_cloud_is_refused_by_name_and_default_and_an_unknown_route_behave():
    """
    Verify manifest validation for cloud, unknown, and default billing routes.

    Ensures:
        - Billing route "cloud" is refused with the uncaptured jetski message.
        - Unknown billing route "gold" is refused with the allowed routes list.
        - Billing route "default" passes manifest validation.

    Raises:
        - AssertionError when a refusal message or validation outcome differs.
    """
    assert refusal( make_manifest( billing="cloud" ) ) == "billing: cloud is not yet captured on engine jetski"
    assert "billing: 'gold' is not one of default, vertex, cloud" in refusal( make_manifest( billing="gold" ) )
    validate_manifest( make_manifest( billing="default" ) )


def test_tools_1_each_roles_list_passes_the_validator_on_each_engine_and_never_holds_manage_task():
    """
    Verify role tool lists pass validation, omit manage_task, and lead with core tools.

    Ensures:
        - Every role and engine pair produces a tool list accepted by `validate_tool_list`.
        - No tool list contains `manage_task`.
        - Every tool list starts with `run_command` followed by `read_file`.

    Raises:
        - AssertionError when validation fails, `manage_task` appears, or the leading tools differ.
    """
    for role in ROLES:
        for engine in ENGINES:
            names = build_role_tools( role, engine )
            assert builtin_tools.validate_tool_list( engine, names ) == names
            assert "manage_task" not in names and names[ :2 ] == [ "run_command", "read_file" ]


def test_tools_1_the_role_table_row_by_row():
    """
    Verify build_role_tools returns the expected tool list for each role and backend.

    Ensures:
        - Each of the seven roles maps to its exact ordered list of tool names.

    Raises:
        - AssertionError when any role and backend pair returns a different tool list.
    """
    assert build_role_tools( "reviewer", "jetski" ) == [ "run_command", "read_file", "search_web" ]
    assert build_role_tools( "steward", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file" ]
    assert build_role_tools( "tester", "agy" ) == [ "run_command", "read_file", "write_file", "edit_file" ]
    assert build_role_tools( "author", "agy" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    assert build_role_tools( "implementer", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    assert build_role_tools( "manager", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    assert build_role_tools( "chief_of_staff", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" ]


def test_tools_1_the_chief_of_staff_has_no_subagent_tool_on_agy_and_nobody_else_has_it_anywhere():
    """
    Verify invoke_subagent is excluded from agy and granted only to chief_of_staff.

    Ensures:
        - chief_of_staff does not receive invoke_subagent on the agy engine.
        - Only chief_of_staff receives invoke_subagent across all role and engine pairs.

    Raises:
        - AssertionError when any role and engine pair violates the invoke_subagent grant.
    """
    assert "invoke_subagent" not in build_role_tools( "chief_of_staff", "agy" )
    assert [ role for role in ROLES for engine in ENGINES if "invoke_subagent" in build_role_tools( role, engine ) ] == [ "chief_of_staff" ]


def test_tools_1_an_unknown_role_or_engine_has_no_list():
    """
    Verify that build_role_tools raises ManifestError for unknown roles and engines.

    Ensures:
        - An unknown role raises ManifestError naming the role.
        - An unknown engine raises ManifestError naming the engine.

    Raises:
        - nothing
    """
    with pytest.raises( ManifestError, match="role: 'janitor'" ): build_role_tools( "janitor", "agy" )
    with pytest.raises( ManifestError, match="engine: 'claude'" ): build_role_tools( "manager", "claude" )


def test_tools_1_a_manifests_own_list_goes_through_the_validator_and_every_fault_is_named():
    """
    Verify that manifest validation names every fault in native_tools.

    Ensures:
        - Refusal text starts with the native_tools prefix.
        - Refusal text names retired, duplicate, disallowed, and unknown tool entries.

    Raises:
        - AssertionError when the refusal text omits the prefix or any expected fault.
    """
    text = refusal( make_manifest( native_tools=[ "view_file", "read_file", "read_file", "manage_task", "bogus" ] ) )
    assert text.startswith( "native_tools: " )
    for part in ( "view_file: retired; write read_file", "read_file: listed twice", "manage_task: never listed", "bogus: not in the jetski table" ):
        assert part in text


def test_a_manifest_with_no_list_takes_its_roles_and_a_named_list_is_kept():
    """
    Verify get_native_tools falls back to role tools and preserves explicit tool lists.

    Ensures:
        - a manifest without native_tools receives the default or role-based tool list
        - a manifest with an explicit native_tools list keeps that list unchanged

    Raises:
        - AssertionError when any tool list expectation fails
    """
    assert get_native_tools( make_manifest() ) == [ "run_command", "read_file", "search_web" ]
    assert get_native_tools( make_manifest( native_tools=[ "read_file" ] ) ) == [ "read_file" ]
    assert get_native_tools( make_manifest( role="chief_of_staff", engine="agy" ) ) == build_role_tools( "chief_of_staff", "agy" )


def test_mode_1_only_the_modes_launch_mode_has_a_word_for_are_admitted():
    """
    Verify that manifest validation admits only the modes defined by launch_mode.

    Ensures:
        - Admitted modes per engine match the modes declared in launch_mode.
        - Manifests with mode 'plan' are refused with the expected message for every engine.
        - Manifests with mode 'auto' pass validation for every engine.

    Raises:
        - AssertionError when any mode-table or validation check fails.
    """
    assert MODES == { engine: set( launch_mode.MANIFEST_MODES ) for engine in launch_mode.ENGINE_MODE_WORDS }
    for engine in ENGINES:
        assert refusal( make_manifest( engine=engine, mode="plan" ) ).startswith( f"mode: 'plan' is not admitted on {engine} (D47); admitted: ['auto']" )
        validate_manifest( make_manifest( engine=engine, mode="auto" ) )


# ---- the other fields

def test_the_chief_of_staff_fixture_is_a_valid_template_with_the_ruled_model():
    """
    Verify the chief of staff fixture validates with the expected template fields.

    Ensures:
        - The fixture loads and passes manifest validation.
        - Role, engine, model, and mode match the chief of staff defaults.
        - Workspace includes the persona ID placeholder, persona ID is None, and resume mismatch stops.

    Raises:
        - AssertionError when any field check fails.
    """
    manifest = load_manifest( FIXTURE )
    validate_manifest( manifest )
    assert ( manifest.role, manifest.engine, manifest.model, manifest.mode ) == ( "chief_of_staff", "agy", "fable-5.2-high", "auto" )
    assert manifest_module.PERSONA_ID_PLACEHOLDER in manifest.workspace and manifest.persona_id is None and manifest.on_resume_mismatch == "stop"


def test_a_template_loads_with_the_defaults_of_its_optional_keys():
    """
    Verify that parsing the template applies default values to optional manifest keys.

    Ensures:
        - Optional fields receive their expected default values after parsing.
        - get_mcp_role returns "reviewer" by default and honors an explicit override.
        - validate_manifest accepts the parsed manifest.

    Raises:
        - AssertionError when any assertion fails.
    """
    manifest = parse_manifest( TEMPLATE )
    assert ( manifest.rules, manifest.on_resume_mismatch, manifest.billing, manifest.native_tools, manifest.mcp_role ) == ( "default", "stop", "default", None, None )
    assert ( manifest.project, manifest.voice_preference, manifest.seed_memento, manifest.fallback_model, manifest.inbox ) == ( None, None, None, None, None )
    assert get_mcp_role( manifest ) == "reviewer" and get_mcp_role( replace( manifest, mcp_role="manager" ) ) == "manager"
    validate_manifest( manifest )


def test_parsing_names_every_missing_required_key_every_unknown_key_and_the_ids_a_template_may_not_carry():
    """
    Verify parse_manifest reports all missing, unknown, and forbidden keys in one error.

    Ensures:
        - ManifestError message lists missing required keys, unknown keys, and forbidden ID keys.

    Raises:
        - AssertionError when any expected error fragment is missing from the ManifestError message.
    """
    with pytest.raises( ManifestError ) as caught: parse_manifest( "role: manager\ncolour: blue\npersona_id: ab12cd34\nsender_id: x\n" )
    text = str( caught.value )
    for part in ( "engine: required", "model: required", "mode: required", "workspace: required", "instructions: required", "colour: not a manifest key",
                  "persona_id: a manifest template carries none", "sender_id: a manifest template carries none" ):
        assert part in text


def test_a_rendered_copy_may_carry_its_ids():
    """
    Verify that a rendered manifest parses persona and sender IDs.

    Ensures:
        - Parsing with rendered=True preserves persona_id and sender_id on the returned manifest.

    Raises:
        - AssertionError when the parsed persona_id or sender_id does not match.
    """
    manifest = parse_manifest( TEMPLATE + f"persona_id: {PERSONA}\nsender_id: s\n", rendered=True )
    assert ( manifest.persona_id, manifest.sender_id ) == ( PERSONA, "s" )


@pytest.mark.parametrize( "text", [ "a: [", "- one\n- two\n", "just words", "" ] )
def test_text_that_is_not_a_mapping_is_refused( text ):
    """
    Verify that parse_manifest rejects non-mapping text with a ManifestError.

    Requires:
        - text is a parametrized string that does not parse to a mapping.

    Ensures:
        - parse_manifest raises ManifestError matching "manifest: not".

    Raises:
        - nothing
    """
    with pytest.raises( ManifestError, match="manifest: not" ): parse_manifest( text )


def test_role_and_engine_are_checked_and_claude_has_its_own_sentence():
    """
    Verify manifest refusal messages for invalid role, invalid engine, and claude engine.

    Ensures:
        - Unknown role values produce a refusal listing allowed roles.
        - Unknown engine values produce a refusal listing allowed engines.
        - The claude engine produces a refusal stating its adapter is outside the first MVP.

    Raises:
        - AssertionError when any expected refusal message is missing.
    """
    assert "role: 'janitor' is not one of chief_of_staff, manager" in refusal( make_manifest( role="janitor" ) )
    assert "engine: 'gemini' is not one of agy, jetski" in refusal( make_manifest( engine="gemini" ) )
    assert "engine: 'claude': Claude Code's adapter is outside the first MVP" in refusal( make_manifest( engine="claude" ) )


def test_an_unknown_engine_is_the_only_fault_when_nothing_else_is_wrong_and_a_mode_that_is_no_text_is_named():
    """
    Verify refusal messages for an unknown engine and a non-string mode.

    Ensures:
        - An unknown engine yields only the allowed-engines refusal message.
        - A non-string mode adds the string-type refusal message.

    Raises:
        - AssertionError when either refusal message differs from the expected text.
    """
    assert refusal( make_manifest( engine="gemini" ) ) == "engine: 'gemini' is not one of agy, jetski"
    assert "mode: must be a string" in refusal( make_manifest( engine="gemini", mode=7 ) )


def test_the_shapes_of_the_text_fields():
    """
    Verify manifest validation for text, enum, mapping, and list fields.

    Ensures:
        - Required and optional string fields reject blank or non-string values.
        - The rules field accepts a mapping and rejects a list.
        - Enum fields on_resume_mismatch and mcp_role reject unknown values.
        - List fields voice_preference and native_tools reject bare strings.

    Raises:
        - AssertionError when a manifest validation check fails.
    """
    for field_name in ( "model", "workspace", "instructions" ):
        assert f"{field_name}: must be a non-blank string" in refusal( make_manifest( **{ field_name: "  " } ) )
        assert f"{field_name}: must be a non-blank string" in refusal( make_manifest( **{ field_name: 7 } ) )
    for field_name in ( "brief", "project", "seed_memento", "fallback_model" ):
        assert f"{field_name}: must be a non-blank string" in refusal( make_manifest( **{ field_name: "" } ) )
        validate_manifest( make_manifest( **{ field_name: "x" } ) )
    assert "rules: a word or a mapping" in refusal( make_manifest( rules=[ 1 ] ) )
    validate_manifest( make_manifest( rules={ "branch_lock": "ask" } ) )
    assert "on_resume_mismatch: 'ignore' is not one of stop, continue" in refusal( make_manifest( on_resume_mismatch="ignore" ) )
    validate_manifest( make_manifest( on_resume_mismatch="continue" ) )
    assert "mcp_role: 'janitor'" in refusal( make_manifest( mcp_role="janitor" ) )
    assert "voice_preference: a list of persona names" in refusal( make_manifest( voice_preference="maria" ) )
    validate_manifest( make_manifest( voice_preference=[ "maria", "*" ] ) )
    assert "native_tools: a list of tool names" in refusal( make_manifest( native_tools="read_file" ) )


def test_the_inbox_rider_is_the_only_inbox_key_and_holds_text_only():
    """
    Verify that manifest inbox only admits a rider mapping with text fields.

    Ensures:
        - Validates inbox with text rider fields, a null rider, or an empty mapping.
        - Refuses non-mapping inbox values and unknown inbox keys.
        - Refuses non-text rider values and unknown rider keys.

    Raises:
        - AssertionError when manifest validation or refusal checks fail.
    """
    validate_manifest( make_manifest( inbox={ "rider": { "prepend": "a", "append": "b", "rider_version": "v1" } } ) )
    validate_manifest( make_manifest( inbox={ "rider": None } ) )
    validate_manifest( make_manifest( inbox={} ) )
    assert "inbox: only `rider` is admitted" in refusal( make_manifest( inbox={ "other": 1 } ) )
    assert "inbox: only `rider` is admitted" in refusal( make_manifest( inbox=[ 1 ] ) )
    assert "inbox.rider:" in refusal( make_manifest( inbox={ "rider": { "prepend": 3 } } ) )
    assert "inbox.rider:" in refusal( make_manifest( inbox={ "rider": { "surround": "x" } } ) )


def test_every_fault_is_named_at_once_and_a_bad_persona_id_is_one_of_them():
    """
    Verify refusal reports all manifest faults at once, including an invalid persona ID.

    Ensures:
        - Refusal text names faults for role, mode, billing, model, and persona_id.
        - Refusal text joins faults with at least four "; " separators.

    Raises:
        - AssertionError when any expected fault or separator is missing.
    """
    text = refusal( make_manifest( role="janitor", mode="plan", billing="cloud", model="", persona_id="XYZ" ) )
    for part in ( "role:", "mode:", "billing:", "model:", "persona_id: 'XYZ' is not eight hex digits" ): assert part in text
    assert text.count( "; " ) >= 4


# ---- overrides, fill, render

def test_overrides_replace_the_admitted_keys_and_leave_the_template_alone():
    """
    Verify that applying overrides updates admitted keys without mutating the template.

    Ensures:
        - The returned manifest reflects the overridden field values.
        - The original template manifest remains unchanged.
        - All override keys are a subset of the admitted keys.

    Raises:
        - AssertionError when any override, immutability, or key-subset check fails.
    """
    template = parse_manifest( TEMPLATE )
    result   = apply_overrides( template, { "model": "gpt-x", "brief": "new", "project": "lupin", "voice_preference": [ "*" ], "seed_memento": "r.md", "billing": "default", "fallback_model": "m2", "engine": "agy" } )
    assert ( result.model, result.brief, result.project, result.engine ) == ( "gpt-x", "new", "lupin", "agy" )
    assert ( template.model, template.engine, template.project ) == ( "opus-5.5-high", "jetski", None )
    assert set( OVERRIDE_KEYS ) <= set( ADMITTED_KEYS )


def test_an_override_outside_the_list_is_refused_by_name_before_anything_is_applied():
    """
    Verify that disallowed overrides fail by name without mutating the template.

    Ensures:
        - `apply_overrides` raises `ManifestError` naming each disallowed override key.
        - Allowed keys are omitted from the error message.
        - The template manifest remains unchanged when an override is rejected.

    Raises:
        - nothing
    """
    template = parse_manifest( TEMPLATE )
    with pytest.raises( ManifestError ) as caught: apply_overrides( template, { "model": "x", "role": "manager", "workspace": "/elsewhere" } )
    text = str( caught.value )
    assert "role: not an override a spawn may carry" in text and "workspace: not an override" in text and "model:" not in text
    assert template.model == "opus-5.5-high"


def test_filling_a_template_sets_the_id_everywhere_it_is_named_and_keeps_other_braces():
    """
    Verify fill_template substitutes the persona ID while preserving other braces.

    Ensures:
        - Workspace, instructions, and brief contain the substituted persona ID.
        - Unrelated braces in instructions remain intact.
        - Persona ID, project, sender ID, native tools, and MCP role match expected values.

    Raises:
        - AssertionError when any filled manifest field differs from its expected value.
    """
    filled = fill_template( parse_manifest( TEMPLATE ), PERSONA, "lupin", "agy.cli@lupin.deepily.ai#ab12cd34" )
    assert filled.workspace == f"/work/{PERSONA}"
    assert filled.instructions == f"Review {PERSONA}'s work. A brace {{ stays.\n"
    assert filled.brief == f"Brief for {PERSONA}.\n"
    assert ( filled.persona_id, filled.project, filled.sender_id ) == ( PERSONA, "lupin", "agy.cli@lupin.deepily.ai#ab12cd34" )
    assert filled.native_tools == [ "run_command", "read_file", "search_web" ] and filled.mcp_role == "reviewer"


def test_filling_reaches_the_rider_and_the_rules_and_keeps_a_project_the_template_named():
    """
    Verify that fill_template fills rider and rules and preserves a named project.

    Ensures:
        - Placeholders in inbox rider and rules values expand with the persona ID.
        - An existing template project name is preserved when no project is passed.
        - Empty inbox dicts and null rider entries produce an empty inbox.

    Raises:
        - AssertionError when any filled manifest field differs from the expected value.
    """
    template = make_manifest( project="kept", rules={ "note": "for {persona_id}" }, inbox={ "rider": { "prepend": "to {persona_id}", "append": "end" } } )
    filled   = fill_template( template, PERSONA, None, "s" )
    assert filled.inbox == { "rider": { "prepend": f"to {PERSONA}", "append": "end" } } and filled.rules == { "note": f"for {PERSONA}" }
    assert filled.project == "kept"
    assert fill_template( make_manifest( inbox={} ), PERSONA, None, "s" ).inbox == {}
    assert fill_template( make_manifest( inbox={ "rider": None } ), PERSONA, None, "s" ).inbox == {}


def test_filling_refuses_a_manifest_that_does_not_validate_and_an_id_that_is_not_hex():
    """
    Verify fill_template rejects invalid manifests and non-hex persona IDs.

    Ensures:
        - fill_template raises ManifestError when given an invalid manifest mode.
        - fill_template raises ManifestError for short, uppercase, overlong, or empty persona IDs.

    Raises:
        - nothing
    """
    with pytest.raises( ManifestError, match="mode:" ): fill_template( make_manifest( mode="plan" ), PERSONA, "p", "s" )
    for bad in ( "ab12cd3", "AB12CD34", "ab12cd34x", "" ):
        with pytest.raises( ManifestError, match="persona_id" ): fill_template( make_manifest(), bad, "p", "s" )


def test_a_rendered_copy_round_trips_through_yaml_with_every_field_in_order( tmp_path ):
    """
    Verify that a rendered manifest round-trips through YAML with ordered keys.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Rendered YAML preserves ADMITTED_KEYS order and non-ASCII characters.
        - Parsing rendered text and loading the written file recover the filled manifest.
        - Writing the manifest leaves only manifest.yaml in the persona directory.

    Raises:
        - AssertionError when any key-order, round-trip, path, or directory check fails.
    """
    filled = fill_template( make_manifest( inbox={ "rider": { "append": "é" } } ), PERSONA, "lupin", "s" )
    text   = render_manifest_text( filled )
    assert list( yaml.safe_load( text ) ) == list( ADMITTED_KEYS ) and "é" in text
    assert parse_manifest( text, rendered=True ) == filled
    path   = write_rendered_manifest( get_persona_directory( str( tmp_path ), PERSONA ), filled )
    assert path == str( tmp_path / "personas" / PERSONA / "manifest.yaml" )
    assert load_manifest( path, rendered=True ) == filled
    assert os.listdir( os.path.dirname( path ) ) == [ "manifest.yaml" ]


def test_writing_again_replaces_the_copy_atomically( tmp_path ):
    """
    Verify that rewriting a rendered manifest replaces it without leaving extra files.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The reloaded manifest contains the updated model value.
        - The persona directory contains only manifest.yaml.

    Raises:
        - AssertionError when the updated model is missing or extra files remain.
    """
    directory = get_persona_directory( str( tmp_path ), PERSONA )
    write_rendered_manifest( directory, fill_template( make_manifest(), PERSONA, "p", "s" ) )
    path = write_rendered_manifest( directory, fill_template( make_manifest( model="m2" ), PERSONA, "p", "s" ) )
    assert load_manifest( path, rendered=True ).model == "m2" and os.listdir( directory ) == [ "manifest.yaml" ]


def test_the_role_table_names_each_role_once_and_the_tables_agree():
    """
    Verify manifest role, engine, and persona ID constants.

    Ensures:
        - The role table matches the role-tools keys and has seven unique entries.
        - The engine tuple equals ("agy", "jetski").
        - The persona ID pattern matches the anchored eight-hex-digit regex.

    Raises:
        - AssertionError when any manifest constant fails validation.
    """
    assert ROLES == tuple( ROLE_TOOLS ) and len( set( ROLES ) ) == 7
    assert ENGINES == ( "agy", "jetski" )
    assert re.fullmatch( r"\^\[0-9a-f\]\{8\}\$", manifest_module.PERSONA_ID_PATTERN.pattern )


BLOCKS = """\
pressure:
  action: advise
  respin_ratio: 0.01
  compaction_action: none
watch:
  held_turn_action: interrupt
memory:
  action: advise
  cap: 8589934592
  respin_ratio: 0.8
"""


def test_the_nested_setting_blocks_are_admitted_and_survive_rendering():
    """
    Admit the nested setting blocks and render them.

    Ensures:
        - the context exhaustion spec's `pressure:` block parses and validates beside `watch:` and `memory:`
        - a rendered copy carries the three blocks unchanged
    """
    manifest = parse_manifest( TEMPLATE + BLOCKS )
    validate_manifest( manifest )
    assert manifest.pressure == { "action": "advise", "respin_ratio": 0.01, "compaction_action": "none" }
    again = parse_manifest( render_manifest_text( fill_template( manifest, PERSONA, "p", "s" ) ), rendered=True )
    assert ( again.pressure, again.watch, again.memory ) == ( manifest.pressure, manifest.watch, manifest.memory )


@pytest.mark.parametrize( "field_name, block, fault", [
    ( "pressure", "respin",                          "pressure: a mapping of action, respin_ratio, compaction_action" ),
    ( "pressure", { "respin": 0.5 },                 "pressure.respin: not a manifest key" ),
    ( "pressure", { "action": "kill" },              "pressure.action: 'kill' is not one of respin, advise" ),
    ( "pressure", { "compaction_action": "stop" },   "pressure.compaction_action: 'stop' is not one of none, interrupt" ),
    ( "pressure", { "respin_ratio": 0 },             "pressure.respin_ratio: a number above 0 and at most 1" ),
    ( "pressure", { "respin_ratio": 1.01 },          "pressure.respin_ratio: a number above 0 and at most 1" ),
    ( "pressure", { "respin_ratio": "0.5" },         "pressure.respin_ratio: a number above 0 and at most 1" ),
    ( "watch",    { "held_turn_action": "respin" },  "watch.held_turn_action: 'respin' is not one of advise, interrupt" ),
    ( "memory",   { "cap": 0 },                      "memory.cap: a whole number of bytes above 0" ),
    ( "memory",   { "respin_ratio": True },          "memory.respin_ratio: a number above 0 and at most 1" ),
] )
def test_a_faulty_setting_block_is_refused_naming_the_dotted_key( field_name, block, fault ):
    """Ensures: each faulty block is refused with a fault that names it."""
    assert fault in refusal( make_manifest( **{ field_name: block } ) )


def test_a_ratio_of_one_and_a_null_key_are_admitted():
    """Ensures: the upper end of a ratio is inside it, and a key written as null is no fault."""
    validate_manifest( make_manifest( pressure={ "respin_ratio": 1, "action": None } ) )


SIX_SETTINGS = [   # key, the operator's value, the manifest as written, the manifest's value, the default in force without either
    ( "inbox.rider",            False,       { "inbox": { "rider": { "append": "a" } } },     { "append": "a" }, None ),
    ( "inbox.grade_dms",        False,       { "inbox": { "grade_dms": True } },              True,              True ),
    ( "turn_end.pokes",         False,       { "turn_end": { "pokes": True } },               True,              True ),
    ( "pressure.action",        "advise",    { "pressure": { "action": "respin" } },          "respin",          "respin" ),
    ( "memory.action",          "advise",    { "memory": { "action": "respin" } },            "respin",          "respin" ),
    ( "watch.held_turn_action", "interrupt", { "watch": { "held_turn_action": "advise" } },   "advise",          "advise" ),
]


def test_the_six_settings_of_the_control_api_are_the_six_read_here():
    """Ensures: the clause test covers every key the route admits, and no other."""
    assert sorted( row[ 0 ] for row in SIX_SETTINGS ) == sorted( SETTINGS )


@pytest.mark.parametrize( "key, override, written, from_manifest, default", SIX_SETTINGS )
def test_contract_9_the_next_use_reads_the_override_then_the_manifest_then_the_default( key, override, written, from_manifest, default ):
    """
    Read each of the six settings in its three states.

    Ensures:
        - with an override the next use reads it; cleared, the manifest's value; with none there, the default
        - a flat key inside the manifest's `rules` is not read
    """
    row_settings = { key: override }
    assert read_persona_setting( key, row_settings, written, default ) == override
    del row_settings[ key ]
    assert read_persona_setting( key, row_settings, written, default ) == from_manifest
    for absent in ( None, {}, { "rules": { key: override, key.split( "." )[ -1 ]: override } }, { key.split( "." )[ 0 ]: None } ):
        assert read_persona_setting( key, row_settings, absent, default ) == default, absent
