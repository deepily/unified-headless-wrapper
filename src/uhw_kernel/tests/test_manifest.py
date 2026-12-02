"""Fleet-10, Tools-1 and the validator's clause of Mode-1 (Kernel-1), and the unit tests of `manifest.py`: load, validate, overrides, fill, render."""
import os
import re
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from uhw_kernel import builtin_tools, launch_mode, manifest as manifest_module
from uhw_kernel.manifest import ( ADMITTED_KEYS, ENGINES, MODES, OVERRIDE_KEYS, ROLES, ROLE_TOOLS, Manifest, ManifestError, apply_overrides,
                                  build_role_tools, fill_template, get_mcp_role, get_native_tools, get_persona_directory, load_manifest,
                                  parse_manifest, render_manifest_text, validate_manifest, write_rendered_manifest )

FIXTURE  = Path( __file__ ).parent / "fixtures" / "chief-of-staff.yaml"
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
    return replace( parse_manifest( TEMPLATE ), **changes )


def refusal( manifest ):
    """Ensures: the text of the refusal validate_manifest raises, or fails the test when it admits."""
    with pytest.raises( ManifestError ) as caught: validate_manifest( manifest )
    return str( caught.value )


# ---- Fleet-10, Tools-1, Mode-1 (validator clause)

def test_fleet_10_billing_vertex_with_engine_agy_is_refused_at_validation_naming_the_field_and_the_engine():
    text = refusal( make_manifest( engine="agy", billing="vertex" ) )
    assert text == "billing: vertex is not available on engine agy"


def test_billing_cloud_is_refused_by_name_and_default_and_an_unknown_route_behave():
    assert refusal( make_manifest( billing="cloud" ) ) == "billing: cloud is not yet captured on engine jetski"
    assert "billing: 'gold' is not one of default, vertex, cloud" in refusal( make_manifest( billing="gold" ) )
    validate_manifest( make_manifest( billing="default" ) )


def test_tools_1_each_roles_list_passes_the_validator_on_each_engine_and_never_holds_manage_task():
    for role in ROLES:
        for engine in ENGINES:
            names = build_role_tools( role, engine )
            assert builtin_tools.validate_tool_list( engine, names ) == names
            assert "manage_task" not in names and names[ :2 ] == [ "run_command", "read_file" ]


def test_tools_1_the_role_table_row_by_row():
    assert build_role_tools( "reviewer", "jetski" ) == [ "run_command", "read_file", "search_web" ]
    assert build_role_tools( "steward", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file" ]
    assert build_role_tools( "tester", "agy" ) == [ "run_command", "read_file", "write_file", "edit_file" ]
    assert build_role_tools( "author", "agy" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    assert build_role_tools( "implementer", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    assert build_role_tools( "manager", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web" ]
    assert build_role_tools( "chief_of_staff", "jetski" ) == [ "run_command", "read_file", "write_file", "edit_file", "search_web", "invoke_subagent" ]


def test_tools_1_the_chief_of_staff_has_no_subagent_tool_on_agy_and_nobody_else_has_it_anywhere():
    assert "invoke_subagent" not in build_role_tools( "chief_of_staff", "agy" )
    assert [ role for role in ROLES for engine in ENGINES if "invoke_subagent" in build_role_tools( role, engine ) ] == [ "chief_of_staff" ]


def test_tools_1_an_unknown_role_or_engine_has_no_list():
    with pytest.raises( ManifestError, match="role: 'janitor'" ): build_role_tools( "janitor", "agy" )
    with pytest.raises( ManifestError, match="engine: 'claude'" ): build_role_tools( "manager", "claude" )


def test_tools_1_a_manifests_own_list_goes_through_the_validator_and_every_fault_is_named():
    text = refusal( make_manifest( native_tools=[ "view_file", "read_file", "read_file", "manage_task", "bogus" ] ) )
    assert text.startswith( "native_tools: " )
    for part in ( "view_file: retired; write read_file", "read_file: listed twice", "manage_task: never listed", "bogus: not in the jetski table" ):
        assert part in text


def test_a_manifest_with_no_list_takes_its_roles_and_a_named_list_is_kept():
    assert get_native_tools( make_manifest() ) == [ "run_command", "read_file", "search_web" ]
    assert get_native_tools( make_manifest( native_tools=[ "read_file" ] ) ) == [ "read_file" ]
    assert get_native_tools( make_manifest( role="chief_of_staff", engine="agy" ) ) == build_role_tools( "chief_of_staff", "agy" )


def test_mode_1_only_the_modes_launch_mode_has_a_word_for_are_admitted():
    assert MODES == { engine: set( launch_mode.MANIFEST_MODES ) for engine in launch_mode.ENGINE_MODE_WORDS }
    for engine in ENGINES:
        assert refusal( make_manifest( engine=engine, mode="plan" ) ).startswith( f"mode: 'plan' is not admitted on {engine} (D47); admitted: ['auto']" )
        validate_manifest( make_manifest( engine=engine, mode="auto" ) )


# ---- the other fields

def test_the_chief_of_staff_fixture_is_a_valid_template_with_the_ruled_model():
    manifest = load_manifest( FIXTURE )
    validate_manifest( manifest )
    assert ( manifest.role, manifest.engine, manifest.model, manifest.mode ) == ( "chief_of_staff", "agy", "fable-5.2-high", "auto" )
    assert manifest_module.PERSONA_ID_PLACEHOLDER in manifest.workspace and manifest.persona_id is None and manifest.on_resume_mismatch == "stop"


def test_a_template_loads_with_the_defaults_of_its_optional_keys():
    manifest = parse_manifest( TEMPLATE )
    assert ( manifest.rules, manifest.on_resume_mismatch, manifest.billing, manifest.native_tools, manifest.mcp_role ) == ( "default", "stop", "default", None, None )
    assert ( manifest.project, manifest.voice_preference, manifest.seed_memento, manifest.fallback_model, manifest.inbox ) == ( None, None, None, None, None )
    assert get_mcp_role( manifest ) == "reviewer" and get_mcp_role( replace( manifest, mcp_role="manager" ) ) == "manager"
    validate_manifest( manifest )


def test_parsing_names_every_missing_required_key_every_unknown_key_and_the_ids_a_template_may_not_carry():
    with pytest.raises( ManifestError ) as caught: parse_manifest( "role: manager\ncolour: blue\npersona_id: ab12cd34\nsender_id: x\n" )
    text = str( caught.value )
    for part in ( "engine: required", "model: required", "mode: required", "workspace: required", "instructions: required", "colour: not a manifest key",
                  "persona_id: a manifest template carries none", "sender_id: a manifest template carries none" ):
        assert part in text


def test_a_rendered_copy_may_carry_its_ids():
    manifest = parse_manifest( TEMPLATE + f"persona_id: {PERSONA}\nsender_id: s\n", rendered=True )
    assert ( manifest.persona_id, manifest.sender_id ) == ( PERSONA, "s" )


@pytest.mark.parametrize( "text", [ "a: [", "- one\n- two\n", "just words", "" ] )
def test_text_that_is_not_a_mapping_is_refused( text ):
    with pytest.raises( ManifestError, match="manifest: not" ): parse_manifest( text )


def test_role_and_engine_are_checked_and_claude_has_its_own_sentence():
    assert "role: 'janitor' is not one of chief_of_staff, manager" in refusal( make_manifest( role="janitor" ) )
    assert "engine: 'gemini' is not one of agy, jetski" in refusal( make_manifest( engine="gemini" ) )
    assert "engine: 'claude': Claude Code's adapter is outside the first MVP" in refusal( make_manifest( engine="claude" ) )


def test_an_unknown_engine_is_the_only_fault_when_nothing_else_is_wrong_and_a_mode_that_is_no_text_is_named():
    assert refusal( make_manifest( engine="gemini" ) ) == "engine: 'gemini' is not one of agy, jetski"
    assert "mode: must be a string" in refusal( make_manifest( engine="gemini", mode=7 ) )


def test_the_shapes_of_the_text_fields():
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
    validate_manifest( make_manifest( inbox={ "rider": { "prepend": "a", "append": "b", "rider_version": "v1" } } ) )
    validate_manifest( make_manifest( inbox={ "rider": None } ) )
    validate_manifest( make_manifest( inbox={} ) )
    assert "inbox: only `rider` is admitted" in refusal( make_manifest( inbox={ "other": 1 } ) )
    assert "inbox: only `rider` is admitted" in refusal( make_manifest( inbox=[ 1 ] ) )
    assert "inbox.rider:" in refusal( make_manifest( inbox={ "rider": { "prepend": 3 } } ) )
    assert "inbox.rider:" in refusal( make_manifest( inbox={ "rider": { "surround": "x" } } ) )


def test_every_fault_is_named_at_once_and_a_bad_persona_id_is_one_of_them():
    text = refusal( make_manifest( role="janitor", mode="plan", billing="cloud", model="", persona_id="XYZ" ) )
    for part in ( "role:", "mode:", "billing:", "model:", "persona_id: 'XYZ' is not eight hex digits" ): assert part in text
    assert text.count( "; " ) >= 4


# ---- overrides, fill, render

def test_overrides_replace_the_admitted_keys_and_leave_the_template_alone():
    template = parse_manifest( TEMPLATE )
    result   = apply_overrides( template, { "model": "gpt-x", "brief": "new", "project": "lupin", "voice_preference": [ "*" ], "seed_memento": "r.md", "billing": "default", "fallback_model": "m2", "engine": "agy" } )
    assert ( result.model, result.brief, result.project, result.engine ) == ( "gpt-x", "new", "lupin", "agy" )
    assert ( template.model, template.engine, template.project ) == ( "opus-5.5-high", "jetski", None )
    assert set( OVERRIDE_KEYS ) <= set( ADMITTED_KEYS )


def test_an_override_outside_the_list_is_refused_by_name_before_anything_is_applied():
    template = parse_manifest( TEMPLATE )
    with pytest.raises( ManifestError ) as caught: apply_overrides( template, { "model": "x", "role": "manager", "workspace": "/elsewhere" } )
    text = str( caught.value )
    assert "role: not an override a spawn may carry" in text and "workspace: not an override" in text and "model:" not in text
    assert template.model == "opus-5.5-high"


def test_filling_a_template_sets_the_id_everywhere_it_is_named_and_keeps_other_braces():
    filled = fill_template( parse_manifest( TEMPLATE ), PERSONA, "lupin", "agy.cli@lupin.deepily.ai#ab12cd34" )
    assert filled.workspace == f"/work/{PERSONA}"
    assert filled.instructions == f"Review {PERSONA}'s work. A brace {{ stays.\n"
    assert filled.brief == f"Brief for {PERSONA}.\n"
    assert ( filled.persona_id, filled.project, filled.sender_id ) == ( PERSONA, "lupin", "agy.cli@lupin.deepily.ai#ab12cd34" )
    assert filled.native_tools == [ "run_command", "read_file", "search_web" ] and filled.mcp_role == "reviewer"


def test_filling_reaches_the_rider_and_the_rules_and_keeps_a_project_the_template_named():
    template = make_manifest( project="kept", rules={ "note": "for {persona_id}" }, inbox={ "rider": { "prepend": "to {persona_id}", "append": "end" } } )
    filled   = fill_template( template, PERSONA, None, "s" )
    assert filled.inbox == { "rider": { "prepend": f"to {PERSONA}", "append": "end" } } and filled.rules == { "note": f"for {PERSONA}" }
    assert filled.project == "kept"
    assert fill_template( make_manifest( inbox={} ), PERSONA, None, "s" ).inbox == {}
    assert fill_template( make_manifest( inbox={ "rider": None } ), PERSONA, None, "s" ).inbox == {}


def test_filling_refuses_a_manifest_that_does_not_validate_and_an_id_that_is_not_hex():
    with pytest.raises( ManifestError, match="mode:" ): fill_template( make_manifest( mode="plan" ), PERSONA, "p", "s" )
    for bad in ( "ab12cd3", "AB12CD34", "ab12cd34x", "" ):
        with pytest.raises( ManifestError, match="persona_id" ): fill_template( make_manifest(), bad, "p", "s" )


def test_a_rendered_copy_round_trips_through_yaml_with_every_field_in_order( tmp_path ):
    filled = fill_template( make_manifest( inbox={ "rider": { "append": "é" } } ), PERSONA, "lupin", "s" )
    text   = render_manifest_text( filled )
    assert list( yaml.safe_load( text ) ) == list( ADMITTED_KEYS ) and "é" in text
    assert parse_manifest( text, rendered=True ) == filled
    path   = write_rendered_manifest( get_persona_directory( str( tmp_path ), PERSONA ), filled )
    assert path == str( tmp_path / "personas" / PERSONA / "manifest.yaml" )
    assert load_manifest( path, rendered=True ) == filled
    assert os.listdir( os.path.dirname( path ) ) == [ "manifest.yaml" ]


def test_writing_again_replaces_the_copy_atomically( tmp_path ):
    directory = get_persona_directory( str( tmp_path ), PERSONA )
    write_rendered_manifest( directory, fill_template( make_manifest(), PERSONA, "p", "s" ) )
    path = write_rendered_manifest( directory, fill_template( make_manifest( model="m2" ), PERSONA, "p", "s" ) )
    assert load_manifest( path, rendered=True ).model == "m2" and os.listdir( directory ) == [ "manifest.yaml" ]


def test_the_role_table_names_each_role_once_and_the_tables_agree():
    assert ROLES == tuple( ROLE_TOOLS ) and len( set( ROLES ) ) == 7
    assert ENGINES == ( "agy", "jetski" )
    assert re.fullmatch( r"\^\[0-9a-f\]\{8\}\$", manifest_module.PERSONA_ID_PATTERN.pattern )
