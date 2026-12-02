"""Mode-1 (the launch line's mode words), Capacity-8 (no heap variable on AGY or Claude Code, passed on Jetski) and the unit tests of `launch.py`:
the layers, the agent definition, the hook entry, the environment, the files, the scope wrapper and the snap check on the engine binary."""
import configparser
import hashlib
import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest

from uhw_kernel import launch, launch_environment, launch_mode
from uhw_kernel.config.configuration_tables import ConfigurationError, EngineMemory, load_memory
from uhw_kernel.config.kernel_settings import HOST_CLASS, read_kernel_settings
from uhw_kernel.launch import ( LAYER_FILES, Launch, LaunchContext, build_agent_definition, build_format_rules_version, build_hooks_document,
                                build_kernel_contract, build_launch, build_layers, build_mandates, build_spawn_environment, build_system_prompt,
                                read_launch_opening_seconds, write_launch_files )
from uhw_kernel.manifest import ROLES, fill_template, parse_manifest

PERSONA  = "ab12cd34"
SENDER   = "agy.cli@lupin.deepily.ai#ab12cd34"
TEMPLATE = """\
role: implementer
engine: agy
model: fable-5.2-high
mode: auto
workspace: /work/{persona_id}
instructions: |
  Build the thing for {persona_id}.
"""


@dataclass
class Row:
    persona_id      : str
    sender_id       : str
    workspace       : str
    conversation_id : str | None = None


def make_manifest( **changes ):
    text = TEMPLATE
    for key, value in changes.items(): text = "\n".join( ( f"{key}: {value}" if line.startswith( key + ":" ) else line ) for line in text.split( "\n" ) )
    return fill_template( parse_manifest( text ), PERSONA, "lupin", SENDER )


def make_context( tmp_path, engine_memory=None, use_scope=True ):
    return LaunchContext( persona_directory=str( tmp_path / "personas" / PERSONA ), kernel_socket="/run/kernel.sock", api_url="http://localhost:8000",
                          python="/venv/bin/python", memory=engine_memory or EngineMemory( 2 * 1024 ** 3, 8 * 1024 ** 3 ), use_scope=use_scope )


def make_row( tmp_path, conversation_id=None ):
    workspace = tmp_path / "work" / PERSONA
    workspace.mkdir( parents=True, exist_ok=True )
    return Row( PERSONA, SENDER, str( workspace ), conversation_id )


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """No engine binary resolves to a snap install unless a test says so."""
    monkeypatch.setattr( shutil, "which", lambda name: f"/usr/local/bin/{name}" )


# ---- Mode-1: the launch line

def test_mode_1_an_agy_launch_line_carries_accept_edits_once_and_no_mode_auto( tmp_path ):
    argv = build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path, use_scope=False ) ).engine_argv
    assert argv.count( "--mode" ) == 1 and argv[ argv.index( "--mode" ) + 1 ] == "accept-edits"
    assert "auto" not in argv


def test_mode_1_a_jetski_launch_line_carries_mode_auto_and_a_claude_manifest_has_no_mode_word( tmp_path ):
    argv = build_launch( make_manifest( engine="jetski" ), make_row( tmp_path ), make_context( tmp_path, use_scope=False ) ).engine_argv
    assert argv[ argv.index( "--mode" ) + 1 ] == "auto" and argv.count( "--mode" ) == 1
    assert launch_mode.build_mode_arguments( "claude", "auto" ) == []


def test_the_launch_line_in_full_for_each_engine_with_and_without_a_conversation( tmp_path ):
    head = [ "--input-format", "stream-json", "--output-format", "stream-json", "--dangerously-skip-permissions", "--model", "fable-5.2-high" ]
    agy  = build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path, use_scope=False ) ).engine_argv
    assert agy == [ "agy", *head, "--mode", "accept-edits", "--agent", "implementer", "--print-timeout", "0" ]
    jetski = build_launch( make_manifest( engine="jetski" ), make_row( tmp_path, "c-1" ), make_context( tmp_path, use_scope=False ) ).engine_argv
    assert jetski == [ "jetski", *head, "--mode", "auto", "--agent", "implementer", "--use_ls_chrome_devtools_mcp=false", "--conversation", "c-1" ]


def test_the_manifests_model_and_role_are_the_launch_lines( tmp_path ):
    argv = build_launch( make_manifest( model="m-9", role="reviewer" ), make_row( tmp_path ), make_context( tmp_path, use_scope=False ) ).engine_argv
    assert argv[ argv.index( "--model" ) + 1 ] == "m-9" and argv[ argv.index( "--agent" ) + 1 ] == "reviewer"


def test_a_mode_the_adapter_does_not_know_is_refused_at_launch_not_written( tmp_path ):
    manifest = make_manifest()
    manifest.mode = "plan"
    with pytest.raises( ValueError, match="unknown mode 'plan'" ): build_launch( manifest, make_row( tmp_path ), make_context( tmp_path ) )


# ---- the scope and the snap check on the engine binary (integration review item A6)

def test_the_command_is_the_engine_inside_the_personas_scope_with_its_cap( tmp_path ):
    launched = build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path ) )
    assert launched.command[ 0 ] == "systemd-run" and f"MemoryMax={8 * 1024 ** 3}" in launched.command and f"--unit=lupin-persona-{PERSONA}" in launched.command
    assert launched.command[ launched.command.index( "--" ) + 1: ] == launched.engine_argv
    assert build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path, use_scope=False ) ).command == launched.engine_argv


def test_a6_a_snap_install_of_the_engine_is_refused_even_when_the_scope_wraps_it( tmp_path, monkeypatch ):
    monkeypatch.setattr( shutil, "which", lambda name: "/snap/bin/agy" if name == "agy" else f"/usr/bin/{name}" )
    for use_scope in ( True, False ):
        with pytest.raises( RuntimeError, match="snap install" ): build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path, use_scope=use_scope ) )


def test_a6_the_wrapper_is_not_the_binary_that_is_checked( tmp_path, monkeypatch ):
    monkeypatch.setattr( shutil, "which", lambda name: "/snap/bin/systemd-run" if name == "systemd-run" else f"/usr/bin/{name}" )
    assert build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path ) ).command[ 0 ] == "systemd-run"


# ---- Capacity-8: the heap variable

MEMORY_PAIRS = { f"kernel memory {engine} {kind}": value for engine in ( "agy", "jetski", "claude" )
                 for kind, value in ( ( "reserve bytes", "2147483648" ), ( "cap bytes", "8589934592" ) ) }


def test_capacity_8_a_heap_key_is_refused_on_agy_and_claude_and_passed_on_jetski():
    for engine in ( "agy", "claude" ):
        table = load_memory( { **MEMORY_PAIRS, f"kernel memory {engine} heap mebibytes": "6144" }, ( "agy", "jetski", "claude" ) )
        with pytest.raises( ConfigurationError ): launch_environment.check_heap_keys( table )
    table = load_memory( { **MEMORY_PAIRS, "kernel memory jetski heap mebibytes": "6144" }, ( "agy", "jetski", "claude" ) )
    launch_environment.check_heap_keys( table )
    assert table[ "jetski" ].heap_mebibytes == 6144


def test_capacity_8_the_launch_sends_the_heap_variables_to_jetski_alone( tmp_path ):
    heap = EngineMemory( 2 * 1024 ** 3, 8 * 1024 ** 3, 6144 )
    jetski = build_launch( make_manifest( engine="jetski" ), make_row( tmp_path ), make_context( tmp_path, heap ) ).environment
    assert jetski[ "NODE_OPTIONS" ] == "--max-old-space-size=6144" and jetski[ "GEMINI_CLI_NO_RELAUNCH" ] == "true"
    agy = build_launch( make_manifest(), make_row( tmp_path ), make_context( tmp_path, heap ) ).environment
    assert "NODE_OPTIONS" not in agy and "GEMINI_CLI_NO_RELAUNCH" not in agy
    plain = build_launch( make_manifest( engine="jetski" ), make_row( tmp_path ), make_context( tmp_path ) ).environment
    assert "NODE_OPTIONS" not in plain


def test_the_environment_holds_the_five_variables_and_no_key( tmp_path ):
    environment = build_spawn_environment( make_manifest(), make_row( tmp_path ), make_context( tmp_path ) )
    assert environment == { "LUPIN_PERSONA_ID": PERSONA, "LUPIN_SENDER_ID": SENDER, "LUPIN_ENGINE": "agy",
                            "LUPIN_KERNEL_SOCKET": "/run/kernel.sock", "LUPIN_API_URL": "http://localhost:8000" }
    assert not [ name for name in environment if "KEY" in name or "TOKEN" in name ]


# ---- the layers

def test_layer_1_is_filled_for_the_persona_and_names_its_ask_route_by_role():
    text = build_kernel_contract( PERSONA, "reviewer" )
    assert f"Your persona id is {PERSONA} and your role is reviewer." in text
    assert "ask your manager by DM (`dm-<manager>`); only managers and the chief of staff ask the human" in text
    for placeholder in ( "{persona_id}", "{role}", "{ask_route}" ): assert placeholder not in text
    assert "ask directly with `converse` or an `ask_*` tool" in build_kernel_contract( PERSONA, "manager" )
    assert "ask your manager by DM; the manager asks the human" in build_kernel_contract( PERSONA, "steward" )
    assert "ask directly with" in build_kernel_contract( PERSONA, "chief_of_staff" )
    for role in ( "author", "implementer", "tester" ): assert "dm-<manager>" in build_kernel_contract( PERSONA, role )


def test_layer_1_ends_with_the_inbox_paragraph_that_names_the_broadcast_kind():
    last = build_kernel_contract( PERSONA, "tester" ).splitlines()[ -1 ]
    assert last.startswith( "- Messages reach you as headed blocks: `[voice …]` is the human;" )
    assert "`[broadcast … from … to …]` is one message sent to several personas at once" in last


def test_each_role_has_a_charter_and_a_route_and_the_four_layer_files_are_built_in_order( tmp_path ):
    assert set( launch.ROLE_CHARTERS ) == set( ROLES ) == set( launch.ASK_ROUTES )
    layers = build_layers( make_manifest() )
    assert tuple( layers ) == LAYER_FILES
    assert layers[ "role-charter.md" ].startswith( "Your role is implementer." )
    assert layers[ "instructions.md" ] == f"Build the thing for {PERSONA}.\n"
    assert layers[ "format-rules.md" ] == launch.FORMAT_RULES


def test_the_system_prompt_is_the_four_layers_stripped_one_blank_line_apart_with_a_newline_at_the_end():
    prompt = build_system_prompt( { "kernel-contract.md": "A\n", "role-charter.md": "\nB", "instructions.md": " C ", "format-rules.md": "D" } )
    assert prompt == "A\n\nB\n\nC\n\nD\n"


def test_the_format_rules_are_the_text_of_record_and_their_version_is_its_hash():
    assert launch.FORMAT_RULES.startswith( "Response format. You are speaking to one person through a voice interface." )
    assert "<<<abstract" in launch.FORMAT_RULES and "<<<document persistent" in launch.FORMAT_RULES and "<<<document transient" in launch.FORMAT_RULES
    assert launch.FORMAT_RULES.rstrip().endswith( "longer only when asked." )
    assert build_format_rules_version() == hashlib.sha256( launch.FORMAT_RULES.encode() ).hexdigest()[ :8 ] and len( build_format_rules_version() ) == 8


# ---- the files

def test_the_agent_definition_has_the_roles_name_description_tools_and_the_prompt_as_its_body():
    manifest = make_manifest( role="reviewer" )
    text     = build_agent_definition( manifest, "BODY\n" )
    assert text == "---\nname: reviewer\ndescription: Lupin persona, role reviewer.\ntools: [run_command, read_file, search_web]\n---\n\nBODY\n"
    assert "manage_task" not in text


def test_a_manifests_own_tool_list_is_the_one_written():
    manifest = make_manifest()
    manifest.native_tools = [ "read_file" ]
    assert "tools: [read_file]" in build_agent_definition( manifest, "" )


def test_the_hook_entry_names_the_shim_for_every_tool():
    document = json.loads( build_hooks_document( "/venv/bin/python" ) )
    assert document == { "uhw-kernel": { "PreToolUse": [ { "matcher": "*", "hooks": [
        { "type": "command", "command": "/venv/bin/python -m uhw_kernel.shim.jetski_family_hook", "timeout": 10 } ] } ] } }


def test_the_mandates_copy_is_the_worktrees_claude_files_in_order_and_empty_without_them( tmp_path ):
    assert build_mandates( tmp_path ) == ""
    ( tmp_path / "CLAUDE.md" ).write_text( "one" )
    assert build_mandates( tmp_path ) == "one\n"
    ( tmp_path / "CLAUDE.local.md" ).write_text( "two" )
    assert build_mandates( tmp_path ) == "one\n\ntwo\n"
    ( tmp_path / "CLAUDE.md" ).unlink()
    assert build_mandates( tmp_path ) == "two\n"


def test_the_launch_names_every_file_with_its_text( tmp_path ):
    row = make_row( tmp_path )
    ( Path( row.workspace ) / "CLAUDE.md" ).write_text( "mandates" )
    launched  = build_launch( make_manifest(), row, make_context( tmp_path ) )
    directory = tmp_path / "personas" / PERSONA
    expected  = { str( directory / name ) for name in LAYER_FILES } | { str( directory / "system-prompt.md" ),
                  str( Path( row.workspace ) / ".agents" / "agents" / "implementer.md" ), str( Path( row.workspace ) / "AGENTS.md" ),
                  str( Path( row.workspace ) / ".agents" / "hooks.json" ) }
    assert set( launched.files ) == expected
    assert launched.files[ str( Path( row.workspace ) / "AGENTS.md" ) ] == "mandates\n"
    prompt = launched.files[ str( directory / "system-prompt.md" ) ]
    assert launched.files[ str( Path( row.workspace ) / ".agents" / "agents" / "implementer.md" ) ].endswith( "---\n\n" + prompt )
    assert prompt == build_system_prompt( build_layers( make_manifest() ) )
    assert isinstance( launched, Launch )


def test_writing_the_files_is_idempotent_and_a_changed_text_replaces_the_old( tmp_path ):
    files = { str( tmp_path / "a" / "b" / "one.md" ): "1", str( tmp_path / "two.md" ): "2" }
    write_launch_files( files )
    write_launch_files( files )
    assert ( tmp_path / "a" / "b" / "one.md" ).read_text() == "1" and sorted( os.listdir( tmp_path / "a" / "b" ) ) == [ "one.md" ]
    write_launch_files( { str( tmp_path / "two.md" ): "changed" } )
    assert ( tmp_path / "two.md" ).read_text() == "changed" and not list( tmp_path.glob( "**/*.tmp" ) )


# ---- the launch clock

def test_the_launch_clock_is_the_settings_value():
    parser = configparser.ConfigParser()
    parser.read( Path( __file__ ).parent / "fixtures" / "kernel_settings_baseline.ini" )
    pairs = { **dict( parser.items( "Lupin: Baseline" ) ), HOST_CLASS: "test" }
    assert read_launch_opening_seconds( read_kernel_settings( pairs ) ) == 30
    assert read_launch_opening_seconds( read_kernel_settings( { **pairs, "kernel launch opening seconds": "45" } ) ) == 45
    with pytest.raises( ConfigurationError ): read_kernel_settings( { **pairs, "kernel launch opening seconds": "0" } )
    with pytest.raises( KeyError ): read_launch_opening_seconds( {} )


def test_the_engine_variable_names_the_engine_of_the_manifest_for_each_engine( tmp_path ):
    for engine in ( "agy", "jetski" ):
        launched = build_launch( make_manifest( engine=engine ), make_row( tmp_path ), make_context( tmp_path ) )
        assert launched.environment[ "LUPIN_ENGINE" ] == engine
