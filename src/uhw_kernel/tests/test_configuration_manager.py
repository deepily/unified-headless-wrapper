"""
Tests for the copied ConfigurationManager and its utility stand-in.

Verifies block inheritance with the stand-in registered as `cosa.utils.util`.
Also verifies reading lupin's settings and splainer files through the kernel's readers.
That test sets `LUPIN_ROOT` to lupin's checkout and reads both files without writing under that folder.
It fails instead of skipping when those files are absent.
"""

import contextlib
import io
import os
import subprocess
import sys
import types

import pytest

from uhw_kernel.config import utility_stand_in
from uhw_kernel.config.configuration_manager import ConfigurationManager
from uhw_kernel.config.configuration_splainer import find_unexplained_settings
from uhw_kernel.config.configuration_tables import ( load_context_pressure, load_context_windows, load_memory,
                                                     load_memory_settings )
from uhw_kernel.config.kernel_settings import SETTINGS, read_kernel_settings
from uhw_kernel.tests.start_support import BOX_NAME, CAP_NAME, FOLDERS_NAME, GATE_NAME, READER_NAME, SIGN_IN_NAME, find_settings_not_yet_in_lupin
from uhw_kernel.tests.project_paths import get_source_root, get_package_root

LUPIN_CHECKOUT = "/mnt/lupin-data/lupin"
ENGINES        = ( "agy", "jetski", "claude" )
FILLED_VALUES  = { SIGN_IN_NAME: "lupin", GATE_NAME: "deny", READER_NAME: "strings", BOX_NAME: "false", CAP_NAME: "65536", FOLDERS_NAME: "" }          # what a setting not yet in lupin's file is given; every other one is given 10


def build_manager( config_path, splainer_path, block ):
    """
    Requires:
        - the two paths are files, block names a block of the first

    Ensures:
        - returns a fresh ConfigurationManager (the singleton reset), its console output swallowed
    """
    with contextlib.redirect_stdout( io.StringIO() ):
        return ConfigurationManager( config_path=config_path, splainer_path=splainer_path, config_block_id=block,
                                     silent=True, _reset_singleton=True )


def read_pairs( manager ):
    """
    Return every key in force mapped to its value.

    Ensures:
        - Returns a dict mapping each key from `manager.get_keys()` to its value as kernel readers receive it.
        - Suppresses stdout while reading keys and values.

    Raises:
        - nothing
    """
    with contextlib.redirect_stdout( io.StringIO() ):
        return { key: manager.get( key, silent=True ) for key in manager.get_keys() }


def test_the_stand_in_is_registered_as_the_copys_utility_module():
    """
    Verify that the utility stand-in is registered and bound on configuration_manager.

    Ensures:
        - `sys.modules["cosa.utils.util"]` refers to `utility_stand_in`.
        - `uhw_kernel.config.configuration_manager.du` refers to `utility_stand_in`.

    Raises:
        - AssertionError when either reference does not match `utility_stand_in`.
    """
    assert sys.modules[ "cosa.utils.util" ] is utility_stand_in
    import uhw_kernel.config.configuration_manager as copy
    assert copy.du is utility_stand_in


def test_the_stand_in_answers_the_four_calls( tmp_path, monkeypatch ):
    """
    Verify that the utility stand-in implements its four helper functions.

    Checks `get_project_root`, `get_name_value_pairs`, `sanity_check_file_path`, and `print_banner` against expected inputs and outputs.

    Requires:
        - `tmp_path` is a writable temporary directory fixture.
        - `monkeypatch` is a pytest fixture for setting environment variables.

    Ensures:
        - Each of the four utility stand-in calls behaves as expected.

    Raises:
        - AssertionError when any stand-in call fails its assertion.
    """
    monkeypatch.setenv( "LUPIN_ROOT", "/some/root" )
    assert utility_stand_in.get_project_root() == "/some/root"
    assert utility_stand_in.get_name_value_pairs( [ "script", "a=1", "b=x=y", "plain" ] ) == { "a": "1", "b": "x=y" }
    assert utility_stand_in.get_name_value_pairs( [ "only" ] ) == {}
    assert utility_stand_in.get_name_value_pairs( [ "a=1" ] ) == {}                # lupin's rule: the first element is the script's name
    present = tmp_path / "f.ini"; present.write_text( "" )
    utility_stand_in.sanity_check_file_path( str( present ), silent=True )
    with pytest.raises( AssertionError, match="That file doesn't exist" ):
        utility_stand_in.sanity_check_file_path( str( tmp_path / "missing" ), silent=True )
    with contextlib.redirect_stdout( io.StringIO() ) as captured:
        utility_stand_in.print_banner( "hello" )
    assert "- hello" in captured.getvalue()


def test_configuration_copy_1_the_verbatim_copy_reads_a_block_with_the_stand_in_registered( tmp_path ):
    """
    Verify that the configuration manager reads inherited keys and splainer entries.

    Requires:
        - `tmp_path` is a writable temporary directory path.

    Ensures:
        - `read_pairs` returns the inherited and overridden `kernel ` keys for `Child`.
        - `manager.splainer` exposes the `default` section entries from `splainer.ini`.

    Raises:
        - AssertionError when the read pairs or splainer entries do not match expected values.
    """
    settings = tmp_path / "app.ini"
    settings.write_text( "[default]\n\n[Parent]\nkernel one = 1\nkernel two = 2\n\n[Child]\ninherits = Parent\nkernel two = 22\n" )
    splainer = tmp_path / "splainer.ini"
    splainer.write_text( "[default]\nkernel one = the first\n" )
    manager = build_manager( str( settings ), str( splainer ), "Child" )
    pairs = read_pairs( manager )
    assert { key: value for key, value in pairs.items() if key.startswith( "kernel " ) } == { "kernel one": "1", "kernel two": "22" }
    assert dict( manager.splainer.items( "default" ) ) == { "kernel one": "the first" }


def test_no_cosa_folder_exists_in_the_package():
    """
    Verify that no directory named cosa exists under the package root.

    Ensures:
        - No directory named cosa is present in the package directory tree.

    Raises:
        - AssertionError when a directory named cosa is found under the package root.
    """
    package_root = str( get_package_root() )
    found        = [ directory for directory, _, _ in os.walk( package_root ) if os.path.basename( directory ) == "cosa" ]
    assert found == []


def test_turn_end_8_the_configuration_is_read_from_lupins_settings_file_through_the_copied_reader( monkeypatch ):
    """
    Verify reading kernel configuration from Lupin's settings and splainer files.

    Sets the Lupin root environment variable and loads the testing configuration block. Checks block inheritance, kernel setting parsing, engine loaders, and splainer coverage.

    Requires:
        - Lupin's settings and splainer files exist in the checkout directory.
        - monkeypatch is a pytest fixture.

    Ensures:
        - All 58 kernel settings parse and every present setting has a splainer entry.
        - Context windows, memory, memory settings, and context pressure load cleanly.

    Raises:
        - AssertionError when a file is missing or any configuration check fails.
    """
    config_path   = f"{LUPIN_CHECKOUT}/src/conf/lupin-app.ini"
    splainer_path = f"{LUPIN_CHECKOUT}/src/conf/lupin-app-splainer.ini"
    assert os.path.isfile( config_path ),   f"lupin's settings file is absent: {config_path}"
    assert os.path.isfile( splainer_path ), f"lupin's splainer file is absent: {splainer_path}"
    monkeypatch.setenv( "LUPIN_ROOT", LUPIN_CHECKOUT )
    manager = build_manager( config_path, splainer_path, "Lupin: Testing" )
    pairs   = read_pairs( manager )

    assert pairs[ "kernel host class" ] == "test"                                  # the block's own, over the baseline's none
    assert "kernel host class" not in read_pairs( build_manager( config_path, splainer_path, "Lupin: Baseline" ) )   # inheritance: the child states it
    pending = find_settings_not_yet_in_lupin( pairs )                     # rows 222 and 210 settings, until lupin's deploy carries it
    values  = read_kernel_settings( { **pairs, **{ name: FILLED_VALUES.get( name, "10" ) for name in pending } } )
    assert len( values ) == len( SETTINGS ) == 58
    assert len( load_context_windows( pairs, ENGINES ) ) > 0
    assert set( load_memory( pairs, ENGINES ) ) == set( ENGINES )
    load_memory_settings( pairs )
    load_context_pressure( pairs )
    lines = dict( manager.splainer.items( "default" ) )
    assert find_unexplained_settings( lines, [ setting.name for setting in SETTINGS if setting.name not in pending ] ) == []


def test_register_stand_in_twice_changes_nothing():
    """
    Verify that calling register_stand_in again leaves sys.modules unchanged.

    Requires:
        - cosa.utils.util is already registered in sys.modules.

    Ensures:
        - The cosa.utils.util module entry and sys.modules keys remain unchanged.

    Raises:
        - AssertionError when the module entry or sys.modules keys change.
    """
    before = ( sys.modules[ "cosa.utils.util" ], dict( sys.modules ).keys() )
    utility_stand_in.register_stand_in()
    assert ( sys.modules[ "cosa.utils.util" ], dict( sys.modules ).keys() ) == before


def test_register_stand_in_refuses_to_replace_lupins_own_utility_module( monkeypatch ):
    """
    Verify that register_stand_in refuses to overwrite an existing cosa.utils.util module.

    Requires:
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - utility_stand_in.register_stand_in() raises RuntimeError when cosa.utils.util is already loaded.
        - sys.modules["cosa.utils.util"] remains the original module after the failed call.

    Raises:
        - nothing
    """
    lupins_own          = types.ModuleType( "cosa.utils.util" )
    lupins_own.__file__ = "/lupin/src/cosa/utils/util.py"
    monkeypatch.setitem( sys.modules, "cosa.utils.util", lupins_own )
    with pytest.raises( RuntimeError, match="already loaded from /lupin/src/cosa/utils/util.py" ):
        utility_stand_in.register_stand_in()
    assert sys.modules[ "cosa.utils.util" ] is lupins_own


CLEAN_INTERPRETER_PROGRAM = (
    "import sys; sys.path.insert( 0, sys.argv[ 1 ] )\n"
    "import uhw_kernel.config.configuration_manager as copy\n"
    "from uhw_kernel.config import utility_stand_in\n"
    "assert copy.du is utility_stand_in\n"
    "assert '__file__' not in vars( sys.modules[ 'cosa' ] ), 'a real cosa package is loaded'\n"
)


def test_the_copy_imports_in_an_interpreter_with_no_lupin_on_its_path():
    """
    Verify the copy imports in an isolated interpreter without cosa on sys.path.

    Runs python -I with PYTHONPATH removed so no real cosa exists and only the stand-in answers.

    Ensures:
        - The isolated subprocess exits with return code 0.

    Raises:
        - AssertionError when the isolated subprocess exits with a non-zero return code.
    """
    import uhw_kernel
    source_root = str( get_source_root() )
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    result      = subprocess.run( [ sys.executable, "-I", "-c", CLEAN_INTERPRETER_PROGRAM, source_root ],
                                  env=environment, capture_output=True, text=True )
    assert result.returncode == 0, result.stderr
