"""
The trust gate's settings and what the start does with them.

The plan of the trust gate's call site, on the kernel's side, requirements AF1 to AF4. No test imports the real trust gate: a
stand-in, or a blocked import, is put in `sys.modules`.
"""
import asyncio
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

from uhw_kernel.__main__ import write_started
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.kernel_settings import SETTINGS, parse_folders
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.project_paths import get_project_root
from uhw_kernel.tests.start_support import BOX_NAME, CAP_NAME, FOLDERS_NAME, READER_NAME, build_start_root, replace_setting
from uhw_kernel.tests.test_start import refusal_of, start_with

READER_MODULE, RULES_MODULE = "uhw_trust_gate.plain_reader", "uhw_trust_gate.act_rules"


def build_start( tmp_path, edits=None ):
    """Ensures: returns the state of a start on a built root with the edits."""
    with FakeLupin() as lupin:
        return start_with( build_start_root( tmp_path, lupin.url, edits=edits ) )


def build_refusal( tmp_path, edits ):
    """Ensures: returns the sentence a start on a built root with the edits is refused with."""
    with FakeLupin() as lupin:
        return refusal_of( build_start_root( tmp_path, lupin.url, edits=edits ) )


def stand_in( monkeypatch, module, **functions ):
    """Ensures: `module` imports as a stand-in with the functions, or not at all."""
    monkeypatch.setitem( sys.modules, module, types.SimpleNamespace( **functions ) if functions else None )


def stand_in_both( monkeypatch ):
    """Ensures: both modules of the trust gate import, each with its functions."""
    stand_in( monkeypatch, READER_MODULE, read_acts=lambda line, folder, home: [] )
    stand_in( monkeypatch, RULES_MODULE, match_acts=lambda acts, bounds: [], match_file_call=lambda name, path, bounds: [] )


def test_the_shipped_values_are_read( tmp_path, monkeypatch ):
    """Ensures: the four values as shipped, with the trust gate's modules blocked."""
    stand_in( monkeypatch, READER_MODULE )
    stand_in( monkeypatch, RULES_MODULE )
    state = build_start( tmp_path )
    assert [ state.values[ name ] for name in ( READER_NAME, BOX_NAME, CAP_NAME, FOLDERS_NAME ) ] == [ "strings", False, 65536, () ]
    assert state.trust_gate is None


@pytest.mark.parametrize( "name, value", [ ( READER_NAME, "both" ), ( BOX_NAME, "maybe" ), ( CAP_NAME, "1023" ), ( CAP_NAME, "many" ),
                                           ( FOLDERS_NAME, "relative/folder" ), ( FOLDERS_NAME, "/a,,/b" ), ( READER_NAME, None ), ( FOLDERS_NAME, None ) ] )
def test_a_bad_or_missing_value_refuses_the_start_naming_the_setting( tmp_path, name, value ):
    """Ensures: the sentence names the setting."""
    assert name in build_refusal( tmp_path, { name: value } )


def test_a_list_of_folders_is_read_in_order():
    """Ensures: full paths as written, `~` expanded; blank names none."""
    setting = next( item for item in SETTINGS if item.name == FOLDERS_NAME )
    assert parse_folders( setting, "/srv/a, ~/b" ) == ( "/srv/a", os.path.expanduser( "~/b" ) )
    assert parse_folders( setting, "" ) == ()
    with pytest.raises( ConfigurationError ): parse_folders( setting, "/a," )


@pytest.mark.parametrize( "word", [ "observe", "acts" ] )
def test_a_reader_that_loads_hands_the_start_its_functions( tmp_path, monkeypatch, word ):
    """Ensures: the state holds `read_acts`, `match_acts` and `match_file_call`."""
    stand_in_both( monkeypatch )
    state = build_start( tmp_path, { READER_NAME: word } )
    assert callable( state.trust_gate.read_acts ) and callable( state.trust_gate.match_acts ) and callable( state.trust_gate.match_file_call )


@pytest.mark.parametrize( "word", [ "observe", "acts" ] )
@pytest.mark.parametrize( "module, functions, named", [
    ( READER_MODULE, {}, "ModuleNotFoundError" ),                        # no trust gate, or a library it needs is missing
    ( READER_MODULE, { "other": 1 }, "read_acts" ),
    ( RULES_MODULE, { "other": 1 }, "match_acts" ),
    ( RULES_MODULE, { "match_acts": print }, "match_file_call" ),
] )
def test_a_trust_gate_that_cannot_serve_refuses_the_start( tmp_path, monkeypatch, word, module, functions, named ):
    """Ensures: the refusal names the setting, gives the cause and prints the splainer's line."""
    stand_in_both( monkeypatch )
    stand_in( monkeypatch, module, **functions )
    sentence = build_refusal( tmp_path, { READER_NAME: word } )
    assert READER_NAME in sentence and named in sentence and "Which reader turns a command line into the acts" in sentence


@pytest.mark.parametrize( "word", [ "strings", "observe", "acts" ] )
def test_the_start_record_carries_the_reader_in_force( tmp_path, monkeypatch, word ):
    """Ensures: `kernel.started` carries `gate_reader`."""
    stand_in_both( monkeypatch )
    state  = build_start( tmp_path, { READER_NAME: word } )
    fields = asyncio.run( write_started( state, str( tmp_path / "home" ), {} ) )
    assert fields[ "gate_reader" ] == word


def test_a_changed_reader_and_cap_wait_for_a_restart( tmp_path ):
    """Ensures: after a change and a re-read, the values of the start stay in force."""
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path, lupin.url )
        state = start_with( root )
    path = Path( root[ "settings_path" ] )
    text = replace_setting( replace_setting( path.read_text(), READER_NAME, "acts" ), CAP_NAME, "2048" )
    path.write_text( replace_setting( text, BOX_NAME, "true" ) )
    assert state.admission_reader.get_current().box_enabled is True             # the switch alone is taken at the next launch
    assert state.admission_reader.get_current().box_shared_folders == ()         # and the shared folders with it (row 406)
    assert state.admission_reader.reads == 1
    assert ( state.values[ READER_NAME ], state.values[ CAP_NAME ], state.trust_gate ) == ( "strings", 65536, None )


CHILD = """
import sys
import types
from uhw_kernel import gate, gate_rules
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.test_start import start_with

with FakeLupin() as lupin:
    root  = build_start_root( __import__( "pathlib" ).Path( sys.argv[ 1 ] ), lupin.url )
    state = start_with( root )
rules = gate_rules.build_rules( root[ "home" ], state.connection.key_file, state.connection.url, "/tmp/kernel.sock", 1, None )
assert state.values[ "kernel gate reader" ] == "strings"
call  = gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": "echo one && git status" }, "/tmp" )
gate.decide( rules, call, types.SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/tmp" ) )
from uhw_kernel import launch
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row
launch.jetski_family.refuse_snap_binary = lambda path: None
work = __import__( "pathlib" ).Path( sys.argv[ 1 ] )
assert not launch.build_launch( make_manifest(), make_row( work ), make_context( work ) ).boxed
print( sorted( name for name in sys.modules if name.startswith( "uhw_trust_gate" ) ) )
"""


def test_with_strings_a_start_a_gate_call_and_a_bare_launch_load_no_trust_gate( tmp_path ):
    """Ensures: in a fresh interpreter no module of the trust gate is loaded."""
    source = str( get_project_root() / "src" )
    done   = subprocess.run( [ sys.executable, "-c", CHILD, str( tmp_path ) ], capture_output=True, text=True, timeout=120,
                             env={ **os.environ, "PYTHONPATH": source } )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip().splitlines()[ -1 ] == "[]"


def test_the_shared_folders_are_taken_at_the_next_launch_with_the_switch( tmp_path ):
    """Ensures: a changed shared folders setting is in force at the next launch; blank is none."""
    with FakeLupin() as lupin:
        root  = build_start_root( tmp_path, lupin.url )
        state = start_with( root )
    path = Path( root[ "settings_path" ] )
    assert state.admission_reader.get_current().box_shared_folders == ()
    path.write_text( replace_setting( path.read_text(), FOLDERS_NAME, "/mnt/a, /mnt/b" ) )
    assert state.admission_reader.get_current().box_shared_folders == ( "/mnt/a", "/mnt/b" )
