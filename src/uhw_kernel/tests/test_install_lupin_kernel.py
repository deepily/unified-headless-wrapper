"""
Tests for `build_settings_block_word` and `install-lupin-kernel.sh`.

Runs the installer with stand-ins for `systemctl` and `loginctl` on the path. Every settings file is a fake under a temporary folder.
"""
import os
import pathlib
import pwd
import shutil
import subprocess
import sys
import tempfile
import unittest
from uhw_kernel.tests.project_paths import get_package_root

PACKAGE   = get_package_root()
FRAGMENT  = PACKAGE / "settings_block.sh"
INSTALLER = PACKAGE / "install-lupin-kernel.sh"
TEMPLATE  = 'Environment="LUPIN_CONFIG_MGR_CLI_ARGS=config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id=__SETTINGS_BLOCK__"'

# Row 284 item 1 (kernel lifecycle spec, amendment of 2026-12-07; reference `rows_gate_reference.py` in the console spec's amendment of that date)
UNIT_PATH_LINE  = "Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin"
SYSTEM_FOLDERS  = ( "/usr/local/bin", "/usr/bin", "/bin" )
ENGINES         = ( "agy", "jetski", "claude" )
INSTALL_WARNING = ( "warning: no engine (agy, jetski, claude) is on the unit's search path (~/.local/bin, /usr/local/bin, /usr/bin, /bin); "
                    "the kernel will read the sign-in as lapsed until one is." )
KEY_FILE        = "~/.lupin/notification-api.key"


def make_stub( path, refused=None, said="refused" ):
    """
    Create an executable stand-in for a program of the host.

    Requires:
        - path is a pathlib path in a folder the test may write

    Ensures:
        - it exits 0, or says `said` on standard error and exits 1 when its arguments hold `refused`

    Raises:
        - OSError when the file cannot be written
    """
    path.parent.mkdir( parents=True, exist_ok=True )
    lines = [ "#!/bin/bash" ]
    if refused: lines.append( f'case "$*" in *"{refused}"*) echo "{said}" >&2; exit 1;; esac' )
    path.write_text( "\n".join( lines + [ "exit 0", "" ] ) )
    path.chmod( 0o755 )


def write_fake_settings( root, held ):
    """
    Requires:
        - root is a temporary folder

    Ensures:
        - writes a fake settings file holding one block for each name in held, each naming a key file, and its splainer, under root's `src/conf`
    """
    folder = pathlib.Path( root ) / "src/conf"
    folder.mkdir( parents=True )
    ( folder / "lupin-app.ini" ).write_text( "".join( f"[{name}]\nkernel lupin key file = {KEY_FILE}\n" for name in held ), encoding="utf-8" )
    ( folder / "lupin-app-splainer.ini" ).write_text( "[default]\nkernel lupin key file = fake\n", encoding="utf-8" )


def build_word( block, held=( "default", "Lupin: Testing", "Lupin: Testing-GCS" ), root_suffix="" ):
    """
    Run the fragment in a temporary directory and substitute the word into the template.

    Ensures:
        - Returns a tuple of exit code, rendered template text, and stderr with the temporary root replaced by `<root>`.

    Raises:
        - nothing
    """
    with tempfile.TemporaryDirectory() as root:
        write_fake_settings( root, held )
        script = f'source "{FRAGMENT}"; word="$( build_settings_block_word "$1" "$2" )" || exit 1; printf \'%s\\n\' "$3" | sed "s#__SETTINGS_BLOCK__#${{word}}#g"'
        run = subprocess.run( [ "bash", "-c", script, "bash", block, root + root_suffix, TEMPLATE ], capture_output=True, text=True )
        return run.returncode, run.stdout.strip(), run.stderr.strip().replace( root, "<root>" )


class TestSettingsBlock( unittest.TestCase ):

    """
    Tests settings block validation and encoding in build_word.

    Verifies that valid block names are encoded with plus signs in the output template. Checks that empty, unknown, partial, or pre-encoded names are refused. Also verifies that a missing settings file fails with a file-not-found error.
    """
    def test_the_name_as_the_file_writes_it_is_written_with_a_plus_sign( self ):
        """
        Verify that build_word replaces spaces with plus signs in the kernel name.

        Ensures:
            - build_word returns exit code 0 and substitutes Lupin:+Testing into the template.

        Raises:
            - AssertionError when the returned exit code or output line differs from expected.
        """
        code, line, _ = build_word( "Lupin: Testing" )
        self.assertEqual( ( code, line ), ( 0, TEMPLATE.replace( "__SETTINGS_BLOCK__", "Lupin:+Testing" ) ) )

    def test_no_name_is_refused_and_no_host_is_assumed_to_be_a_test_host( self ):
        """
        Verify that an empty settings block name is rejected with exit code 1.

        Ensures:
            - `build_word` returns exit code 1 and an empty output line for an empty name.
            - The returned message reports that no settings block was given.

        Raises:
            - AssertionError when the return code, output line, or message does not match.
        """
        code, line, said = build_word( "" )
        self.assertEqual( ( code, line ), ( 1, "" ) )
        self.assertTrue( said.startswith( "ERROR: no settings block given" ) )

    def test_a_name_the_file_does_not_hold_is_refused_by_name( self ):
        """
        Verify that build_word rejects a section name absent from lupin-app.ini.

        Ensures:
            - Calling `build_word` with a missing block returns exit code 1, empty stdout, and an error naming the block.

        Raises:
            - nothing
        """
        self.assertEqual( build_word( "Lupin: Nowhere" ), ( 1, "", "ERROR: <root>/src/conf/lupin-app.ini holds no block [Lupin: Nowhere]" ) )

    def test_the_plus_form_and_half_a_name_are_refused( self ):
        """
        Verify build_word rejects plus-prefixed suffixes and incomplete names.

        Ensures:
            - Each invalid name returns 1 as the first element of the build_word result.

        Raises:
            - AssertionError when any build_word call does not return 1 in its first element.
        """
        self.assertEqual( build_word( "Lupin:+Testing" )[ 0 ], 1 )
        self.assertEqual( build_word( "Lupin:" )[ 0 ], 1 )
        self.assertEqual( build_word( "Lupin: Test" )[ 0 ], 1 )

    def test_a_root_with_no_settings_file_is_refused_in_one_line_that_names_the_file_and_not_the_block( self ):
        """
        Verify that a root missing lupin-app.ini fails with an error naming the missing file.

        Checks both a named block and an empty block against a root suffix lacking the settings file.

        Ensures:
            - build_word returns exit code 1, empty stdout, and the missing-file error on stderr.

        Raises:
            - AssertionError when the returned tuple does not match the expected error output.
        """
        for block in ( "Lupin: Testing", "" ):
            self.assertEqual( build_word( block, root_suffix="/src/conf" ), ( 1, "", "ERROR: settings file not found: <root>/src/conf/src/conf/lupin-app.ini" ) )


def make_interpreter( path, missing=None, old_websockets=False ):
    """
    Create an executable stand-in interpreter script at path.

    The script inspects its full command line, so passing `-E` before `-c` does not affect matching.

    Ensures:
        - Parent directories of `path` exist and `path` is written with mode 0755.
        - The script exits 1 when arguments contain `import <missing>` if `missing` is set.
        - The script exits 1 when arguments contain `__version__` if `old_websockets` is true.
        - The script exits 0 for all other invocations.

    Raises:
        - nothing
    """
    path.parent.mkdir( parents=True, exist_ok=True )
    lines = [ "#!/usr/bin/env bash" ]
    if missing:       lines.append( f'case "$*" in *"import {missing}"*) exit 1;; esac' )
    if old_websockets: lines.append( 'case "$*" in *__version__*) exit 1;; esac' )
    path.write_text( "\n".join( lines + [ "exit 0", "" ] ) )
    path.chmod( 0o755 )


def run_installer( arguments, held=( "default", "Lupin: Testing" ), build_root=True, environment_extra=None, folder=None, seed_unit=None, inspect=None, prepare=None, prefix=None,
                   installer=None ):
    """
    Run the installer in a temporary folder with stand-in commands.

    Requires:
        - arguments are the installer's own
        - prefix is None or the start of the temporary working folder's name
        - installer is None, or builds another installer script from the working folder

    Ensures:
        - runs it with a fake root, a temporary config folder and stand-in `systemctl` and `loginctl`
        - returns ( code, standard output, standard error, the unit's text or None, the calls the stand-ins saw )
    """
    with tempfile.TemporaryDirectory( prefix=prefix ) as work:
        work   = pathlib.Path( work )
        root   = work / "lupin"
        config = work / "config"
        stubs  = work / "bin"
        stubs.mkdir()
        if build_root: write_fake_settings( root, held )
        make_stub( work / ".local/bin/bwrap" )                                        # first on the unit's search path: no test depends on the host's bubblewrap
        for command in ( "systemctl", "loginctl" ):
            stub = stubs / command
            stub.write_text( f'#!/usr/bin/env bash\necho "{command} $*" >> "{work}/calls"\n' )
            stub.chmod( 0o755 )
        make_interpreter( stubs / "good-python" )
        make_interpreter( stubs / "no-fastapi-python", missing="fastapi" )
        make_interpreter( stubs / "no-websockets-python", missing="websockets" )
        arguments   = [ argument.replace( "@good@", str( stubs / "good-python" ) ).replace( "@no-fastapi@", str( stubs / "no-fastapi-python" ) )
                        .replace( "@no-websockets@", str( stubs / "no-websockets-python" ) ) for argument in arguments ]
        for name, kind in ( environment_extra or {} ).get( "@stubs", () ):
            make_interpreter( work / name, missing=kind )
        if prepare is not None: prepare( work )
        if seed_unit is not None:
            ( config / "systemd/user" ).mkdir( parents=True )
            ( config / "systemd/user/lupin-kernel.service" ).write_text( seed_unit )
        environment = { "PATH": f"{stubs}:/usr/bin:/bin", "HOME": str( work ), "USER": "tester", "XDG_CONFIG_HOME": str( config ),
                        "LUPIN_ROOT": str( root ), **{ key: value.replace( "@work@", str( work ) ) for key, value in ( environment_extra or {} ).items() if key != "@stubs" } }
        run   = subprocess.run( [ "bash", str( INSTALLER if installer is None else installer( work ) ), *arguments ], capture_output=True, text=True, env=environment, cwd=folder )
        if inspect is not None: inspect( config )
        unit  = config / "systemd/user/lupin-kernel.service"
        calls = ( work / "calls" ).read_text() if ( work / "calls" ).exists() else ""
        return ( run.returncode, run.stdout, run.stderr.replace( str( root ), "<root>" ).replace( str( work ), "<work>" ), unit.read_text().replace( str( work ), "<work>" ) if unit.exists() else None,
                 calls.replace( str( work ), "<work>" ) )


class TestInstaller( unittest.TestCase ):

    """
    Verify the Lupin kernel systemd unit installer and its interpreter probes.

    Covers argument and settings validation, unit rendering, idempotency, and refusal behaviour. Also checks interpreter resolution, dependency version probes, and probe environment isolation.
    """
    def test_settings_7_a_root_with_no_settings_file_is_refused_and_no_unit_is_written( self ):
        """
        Verify the installer exits with code 1 when the settings file is missing.

        Ensures:
            - The installer returns exit code 1, writes no unit file, and makes no calls.
            - The output reports the missing settings file at `<root>/src/conf/lupin-app.ini`.

        Raises:
            - AssertionError when any assertion fails.
        """
        code, _, said, unit, calls = run_installer( [ "Lupin: Testing" ], build_root=False )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertEqual( said.strip(), "ERROR: settings file not found: <root>/src/conf/lupin-app.ini" )

    def test_settings_7_no_block_is_refused_and_no_unit_is_written( self ):
        """
        Verify that invoking the installer with no arguments fails without writing a unit.

        Ensures:
            - Exit code is 1, no unit file is written, and no calls are recorded.
            - Output starts with the missing settings block error message.

        Raises:
            - AssertionError when any installer outcome differs from the expected failure.
        """
        code, _, said, unit, calls = run_installer( [] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertTrue( said.startswith( "ERROR: no settings block given" ) )

    def test_settings_7_a_block_the_file_does_not_hold_is_refused_and_no_unit_is_written( self ):
        """
        Verify the installer rejects a missing config block without writing a unit.

        Ensures:
            - the installer exits with code 1, writes no unit, and records no calls
            - the installer output reports that `lupin-app.ini` holds no `[Lupin: Nowhere]` block

        Raises:
            - AssertionError when the exit code, unit, calls, or output differs from expected
        """
        code, _, said, unit, calls = run_installer( [ "Lupin: Nowhere" ] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertEqual( said.strip(), "ERROR: <root>/src/conf/lupin-app.ini holds no block [Lupin: Nowhere]" )

    def test_a_missing_root_variable_is_refused( self ):
        """
        Verify that the installer refuses an empty `LUPIN_ROOT` environment variable.

        Ensures:
            - Asserts that `run_installer` exits with status 1 and writes no unit file.
            - Asserts that output starts with the missing `LUPIN_ROOT` error message.

        Raises:
            - nothing
        """
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "LUPIN_ROOT": "" } )
        self.assertEqual( ( code, unit ), ( 1, None ) )
        self.assertTrue( said.startswith( "ERROR: LUPIN_ROOT is not set" ) )

    def test_the_unit_is_rendered_with_every_placeholder_filled_and_is_never_enabled_or_started( self ):
        """
        Verify the installer renders the unit file completely without enabling or starting it.

        Ensures:
            - Exit code is 0 and no "__" placeholders remain in the rendered unit.
            - Rendered lines include the expected environment variables, ExecStart, RestartPreventExitStatus, and WorkingDirectory entries.
            - System calls run only daemon-reload and enable-linger, never "enable --now".
            - Installer output states that the unit is not enabled and not started.

        Raises:
            - nothing
        """
        code, said, _, unit, calls = run_installer( [ "Lupin: Testing", "@good@" ] )
        self.assertEqual( code, 0 )
        self.assertNotIn( "__", unit )
        lines = unit.splitlines()
        self.assertIn( 'Environment="LUPIN_CONFIG_MGR_CLI_ARGS=config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id=Lupin:+Testing"', lines )
        self.assertIn( "ExecStart=<work>/bin/good-python -m uhw_kernel", lines )
        self.assertIn( "RestartPreventExitStatus=78", lines )
        self.assertIn( """ExecStopPost=-/bin/sh -c 'echo "$${SERVICE_RESULT}" > "$${HOME}/.lupin/kernel/stop-result"'""", lines )
        self.assertIn( f"WorkingDirectory={PACKAGE.parent}", lines )
        self.assertTrue( any( line.startswith( "Environment=LUPIN_ROOT=" ) and line.endswith( "/lupin" ) for line in lines ) )
        self.assertEqual( calls.splitlines(), [ "systemctl --user daemon-reload", "loginctl enable-linger tester" ] )
        self.assertNotIn( "enable --now", calls )
        self.assertIn( "not enabled, not started", said )

    def test_the_unit_names_its_own_search_path_after_the_two_environment_lines( self ):
        """
        Verify the template's one fixed search path line, ruled for row 284.

        Ensures:
            - the rendered unit holds `Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin` once, `%h` left for systemd, directly after
              the two `Environment=` lines that stood before it

        Raises:
            - AssertionError when the line is missing, altered, doubled or misplaced
        """
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", "@good@" ] )
        self.assertEqual( code, 0, said )
        lines = unit.splitlines()
        self.assertEqual( lines.count( UNIT_PATH_LINE ), 1 )
        index = lines.index( UNIT_PATH_LINE )
        self.assertTrue( lines[ index - 2 ].startswith( "Environment=LUPIN_ROOT=" ) and lines[ index - 1 ].startswith( 'Environment="LUPIN_CONFIG_MGR_CLI_ARGS=' ) )

    def test_with_no_engine_on_the_units_search_path_the_installer_warns_in_one_line_and_still_installs( self ):
        """
        Verify the installer warns, and still installs, when no engine is on the unit's path.

        The home is the test's empty folder, and the three system folders are this host's.
        The expected answer is read from those folders by the same rule.

        Ensures:
            - the unit is written and the exit code is 0 either way
            - standard error holds the ruled warning line exactly once when no engine is in the four folders, and not at all otherwise

        Raises:
            - AssertionError when the warning's presence does not follow the folders, or the install is refused
        """
        code, _, said, unit, calls = run_installer( [ "Lupin: Testing", "@good@" ] )
        self.assertEqual( code, 0, said )
        self.assertIsNotNone( unit )
        self.assertIn( "systemctl --user daemon-reload", calls )
        found = [ engine for engine in ENGINES if any( os.path.isfile( f"{folder}/{engine}" ) and os.access( f"{folder}/{engine}", os.X_OK ) for folder in SYSTEM_FOLDERS ) ]
        self.assertEqual( said.splitlines().count( INSTALL_WARNING ), 0 if found else 1, said )

    def test_an_engine_in_the_homes_local_bin_silences_the_warning( self ):
        """
        Verify an engine in `~/.local/bin`, the path's first folder, is found.

        Ensures:
            - with an executable `agy` in the test home's `.local/bin`, the install writes no warning line

        Raises:
            - AssertionError when the warning is printed
        """
        def place_engine( work ):
            """Write an executable `agy` stand-in under the test home's `.local/bin`."""
            make_interpreter( work / ".local/bin/agy" )
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", "@good@" ], prepare=place_engine )
        self.assertEqual( code, 0, said )
        self.assertNotIn( INSTALL_WARNING, said )

    def test_a_path_holding_a_run_of_underscores_is_not_mistaken_for_a_placeholder( self ):
        """
        Verify the installer accepts a folder name with four underscores in a row.

        The temporary folder names Python makes can hold such a run by chance; that once failed the test above.

        Ensures:
            - Exit code is 0 and the unit is written.

        Raises:
            - AssertionError when the installer refuses the path.
        """
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", "@good@" ], prefix="tmp____" )
        self.assertEqual( code, 0, said )
        self.assertIsNotNone( unit )

    def test_running_it_again_renders_the_same_unit( self ):
        """
        Verify that running the installer twice renders the same unit file.

        Lines containing `LUPIN_ROOT=` are excluded from the comparison.

        Ensures:
            - Both installer runs produce identical unit lines outside `LUPIN_ROOT=`.

        Raises:
            - AssertionError when the two rendered units differ.
        """
        first  = run_installer( [ "Lupin: Testing", "@good@" ] )[ 3 ]
        second = run_installer( [ "Lupin: Testing", "@good@" ] )[ 3 ]
        self.assertEqual( [ line for line in first.splitlines() if "LUPIN_ROOT=" not in line ],
                          [ line for line in second.splitlines() if "LUPIN_ROOT=" not in line ] )

    def test_an_interpreter_that_cannot_import_fastapi_or_websockets_is_refused_in_one_sentence_and_nothing_is_written( self ):
        """
        Verify the installer rejects interpreters missing fastapi or websockets.

        Ensures:
            - Each run exits with status 1 and writes no unit file or side-effect calls.
            - Each run prints a single-line error naming the missing package and remediation.

        Raises:
            - AssertionError when exit status, written state, or error output does not match expectations.
        """
        for argument, name in ( ( "@no-fastapi@", "fastapi" ), ( "@no-websockets@", "websockets" ) ):
            code, _, said, unit, calls = run_installer( [ "Lupin: Testing", argument ] )
            self.assertEqual( ( code, unit, calls ), ( 1, None, "" ), name )
            self.assertRegex( said.strip(), rf"^ERROR: \S+ cannot import {name}: install requirements.txt into it, or give the interpreter that has them as the second argument$" )
            self.assertEqual( len( said.strip().splitlines() ), 1 )

    def test_an_interpreter_that_cannot_be_run_is_refused_too( self ):
        """
        Verify the installer rejects an interpreter path that cannot be executed.

        Ensures:
            - `run_installer` exits with status 1 for `/nonexistent/python`.
            - No unit is created and no calls are recorded.
            - Output states that `/nonexistent/python` cannot import `fastapi`.

        Raises:
            - `AssertionError` when any expected refusal condition fails.
        """
        code, _, said, unit, calls = run_installer( [ "Lupin: Testing", "/nonexistent/python" ] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertIn( "/nonexistent/python cannot import fastapi", said )

    def test_with_no_second_argument_the_active_virtual_environments_interpreter_is_the_unit_s( self ):
        """
        Verify the installer uses the active virtual environment interpreter by default.

        Ensures:
            - The installer exits with code 0 when given only a display name.
            - The generated unit sets ExecStart to the stubbed virtual environment interpreter.

        Raises:
            - AssertionError when the exit code is non-zero or ExecStart does not match.
        """
        code, _, _, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "VIRTUAL_ENV": "@work@/venv", "@stubs": [ ( "venv/bin/python", None ) ] } )
        self.assertEqual( code, 0 )
        self.assertIn( "ExecStart=<work>/venv/bin/python -m uhw_kernel", unit.splitlines() )

    def test_the_active_environments_interpreter_is_checked_like_any_other( self ):
        """
        Verify the installer checks the active virtual environment interpreter for imports.

        Ensures:
            - the installer exits with code 1 and writes no unit when websockets is missing
            - the output reports that the virtual environment interpreter cannot import websockets

        Raises:
            - AssertionError when the installer succeeds, writes a unit, or omits the error message
        """
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "VIRTUAL_ENV": "@work@/venv", "@stubs": [ ( "venv/bin/python", "websockets" ) ] } )
        self.assertEqual( ( code, unit ), ( 1, None ) )
        self.assertIn( "venv/bin/python cannot import websockets", said )

    def test_with_neither_argument_nor_environment_the_first_python3_on_the_path_is_tried_and_checked( self ):
        """
        Verify the installer checks the first python3 on the path when no override is given.

        The stand-in is written to the stubs folder, which heads the path, so it is the first python3.

        Ensures:
            - installer exits with code 1, reports the missing fastapi import, and installs no unit

        Raises:
            - nothing
        """
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "@stubs": [ ( "bin/python3", "fastapi" ) ] } )
        self.assertEqual( code, 1 )                                                  # the python3 first on the path lacks fastapi: refused, not installed
        self.assertIn( "bin/python3 cannot import fastapi", said )
        self.assertIsNone( unit )

    def test_a_websockets_older_than_15_0_1_is_refused_in_one_sentence_and_nothing_is_written( self ):
        """
        Verify the installer rejects an interpreter with websockets older than 15.0.1.

        Ensures:
            - The installer exits with status 1, writes no unit file, and makes no calls.
            - The error output names the interpreter, notes websockets is older than 15.0.1, and suggests a fix.

        Raises:
            - AssertionError when the exit code, side effects, or error message do not match expectations.
        """
        with tempfile.TemporaryDirectory() as holder:
            old = pathlib.Path( holder ) / "old-python"
            make_interpreter( old, old_websockets=True )
            code, _, said, unit, calls = run_installer( [ "Lupin: Testing", str( old ) ] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertRegex( said.strip(), r"^ERROR: \S+ holds a websockets older than 15\.0\.1: install requirements\.txt into it, or give the interpreter that has it as the second argument$" )

    def test_a_refusal_creates_no_folder_and_leaves_an_earlier_unit_as_it_was( self ):
        """
        Verify installer refusal leaves no systemd folder and preserves an existing unit.

        Ensures:
            - Asserts the `systemd` directory is absent after a refused `@no-fastapi@` install.
            - Asserts a seeded `systemd/user/lupin-kernel.service` is unchanged after a refused `@no-websockets@` install.

        Raises:
            - AssertionError when the `systemd` folder is created or the seeded unit file changes.
        """
        seen = []
        run_installer( [ "Lupin: Testing", "@no-fastapi@" ], inspect=lambda config: seen.append( ( config / "systemd" ).exists() ) )
        self.assertEqual( seen, [ False ] )                                              # not the folder, not only the file
        kept = []
        run_installer( [ "Lupin: Testing", "@no-websockets@" ], seed_unit="an earlier unit\n",
                       inspect=lambda config: kept.append( ( config / "systemd/user/lupin-kernel.service" ).read_text() ) )
        self.assertEqual( kept, [ "an earlier unit\n" ] )

    @unittest.skipUnless( pathlib.Path( "/usr/bin/python3" ).exists(), "no system python3 here" )
    def test_the_probe_never_imports_or_runs_a_file_of_the_operators_folder( self ):
        """
        Verify the installer probe ignores Python files in the operator folder.

        Plants fake fastapi and websockets modules in a temporary folder, then runs the installer against /usr/bin/python3.

        Requires:
            - /usr/bin/python3 exists without fastapi or websockets installed.

        Ensures:
            - The installer exits with code 1, writes no unit, and records no calls.
            - Neither planted module executes during the probe.

        Raises:
            - AssertionError when the installer succeeds, writes a unit, records calls, or runs a planted file.
        """
        with tempfile.TemporaryDirectory() as operator:
            for module in ( "fastapi", "websockets" ):
                ( pathlib.Path( operator ) / f"{module}.py" ).write_text( f"print( 'PLANTED {module} ran' )\n__version__ = '99.0'\n" )
            code, said_out, said, unit, calls = run_installer( [ "Lupin: Testing", "/usr/bin/python3" ], folder=operator )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )                          # the system python3 has neither package: refused
        self.assertNotIn( "PLANTED", said_out + said )

    @unittest.skipUnless( pathlib.Path( "/usr/bin/python3" ).exists(), "no system python3 here" )
    def test_a_package_found_only_in_the_users_site_is_accepted_as_the_units_interpreter_would_find_it( self ):
        """
        Verify the installer accepts packages found only in the user site-packages.

        Plants stub fastapi and websockets packages under the temporary home directory before running the installer with /usr/bin/python3.

        Requires:
            - /usr/bin/python3 exists on the host (skipped otherwise).

        Ensures:
            - The installer exits with code 0 and empty output.
            - The generated unit file contains ExecStart=/usr/bin/python3 -m uhw_kernel.

        Raises:
            - AssertionError when the installer fails or omits the expected ExecStart line.
        """
        version = subprocess.run( [ "/usr/bin/python3", "-c", "import sys; print( '%d.%d' % sys.version_info[ :2 ] )" ], capture_output=True, text=True ).stdout.strip()

        def plant_user_site( work ):
            """
            Create stub fastapi and websockets packages in a user site-packages directory.

            Requires:
                - work is a Path representing a home directory
                - version in the enclosing scope is a Python version string

            Ensures:
                - creates fastapi and websockets packages under .local/lib/python{version}/site-packages
                - writes __version__ = '16.0' into each package's __init__.py

            Raises:
                - FileExistsError when either package directory already exists
            """
            site = work / ".local" / "lib" / f"python{version}" / "site-packages"
            for module in ( "fastapi", "websockets" ):
                ( site / module ).mkdir( parents=True )
                ( site / module / "__init__.py" ).write_text( "__version__ = '16.0'\n" )

        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", "/usr/bin/python3" ], prepare=plant_user_site )     # HOME is the temporary work folder
        self.assertEqual( ( code, said.replace( INSTALL_WARNING + "\n", "" ) ), ( 0, "" ) )                           # row 284's warning, when no engine is on this host's path, is no refusal
        self.assertIn( "ExecStart=/usr/bin/python3 -m uhw_kernel", unit.splitlines() )

    @unittest.skipUnless( pathlib.Path( "/usr/bin/python3" ).exists(), "no system python3 here" )
    def test_the_python_variables_do_not_reach_the_probe( self ):
        """
        Verify that the installer strips `PYTHONPATH` before probing the target interpreter.

        Plants fake `fastapi` and `websockets` modules in a temporary directory and passes it via `PYTHONPATH`. The installer must ignore them and fail.

        Requires:
            - `/usr/bin/python3` exists on the host (skipped otherwise).

        Ensures:
            - The installer exits with code 1 and writes no unit file.

        Raises:
            - AssertionError when the installer exits with a different code or writes a unit file.
        """
        with tempfile.TemporaryDirectory() as planted:
            for module in ( "fastapi", "websockets" ):
                ( pathlib.Path( planted ) / f"{module}.py" ).write_text( "__version__ = '99.0'\n" )
            code, _, _, unit, _ = run_installer( [ "Lupin: Testing", "/usr/bin/python3" ], environment_extra={ "PYTHONPATH": planted } )
        self.assertEqual( ( code, unit ), ( 1, None ) )                                      # PYTHONPATH is dropped: the planted files are not found


def call_installer_function( call ):
    """
    Source the installer and run one bash line against its functions.

    Ensures:
        - returns ( exit code, standard output ) of `call` run after the installer is sourced (its `main` is not run)

    Raises:
        - nothing
    """
    run = subprocess.run( [ "bash", "-c", f'source "{INSTALLER}"; {call}' ], capture_output=True, text=True )
    return run.returncode, run.stdout


def build_installer_with_path( work, tools ):
    """
    Copy the installer into `work` with another search path in the unit's template.

    Requires:
        - tools are the programs the new path's one folder holds, as links to the host's

    Ensures:
        - returns the copied script; every other file of the package, and the trust gate, are links to the real ones

    Raises:
        - OSError when a link or a file cannot be made, or a tool is not on the host
    """
    folder, path = work / "source/uhw_kernel", work / "tools"
    folder.mkdir( parents=True )
    path.mkdir()
    for tool in tools: ( path / tool ).symlink_to( shutil.which( tool ) )
    for entry in PACKAGE.iterdir():
        if entry.name not in ( INSTALLER.name, "lupin-kernel.service" ): ( folder / entry.name ).symlink_to( entry )
    ( folder.parent / "uhw_trust_gate" ).symlink_to( PACKAGE.parent / "uhw_trust_gate" )
    shutil.copy( INSTALLER, folder / INSTALLER.name )
    lines = ( PACKAGE / "lupin-kernel.service" ).read_text().splitlines( keepends=True )
    ( folder / "lupin-kernel.service" ).write_text( "".join( f"Environment=PATH={path}\n" if line.startswith( "Environment=PATH=" ) else line for line in lines ) )
    return folder / INSTALLER.name


def build_source_copy( work ):
    """
    Copy the two packages into `work`, as real files with no bytecode.

    Requires:
        - work is the test's working folder

    Ensures:
        - returns the copied installer script

    Raises:
        - OSError when a file cannot be copied
    """
    for package in ( PACKAGE, PACKAGE.parent / "uhw_trust_gate" ):
        shutil.copytree( package, work / "copy" / package.name, ignore=shutil.ignore_patterns( "__pycache__", "tests" ) )
    return work / "copy" / PACKAGE.name / INSTALLER.name


def link_hidden_name( name ):
    """
    Build a step that makes `name`, under the test's home, a link.

    Requires:
        - name is a path relative to the working folder

    Ensures:
        - returns a function of the working folder that makes the link

    Raises:
        - nothing; the returned function raises OSError when the link cannot be made
    """
    def make_link( work ):
        """
        Make the link.

        Requires:
            - work is the test's working folder

        Ensures:
            - `work / name` is a link to a path that does not exist

        Raises:
            - OSError when it cannot be made
        """
        ( work / name ).parent.mkdir( parents=True, exist_ok=True )
        ( work / name ).symlink_to( "/nonexistent" )
    return make_link


def write_key_setting( line ):
    """
    Build a step that rewrites the fake settings so each block holds `line` alone.

    Requires:
        - line is one settings line

    Ensures:
        - returns a function of the working folder that writes the file

    Raises:
        - nothing
    """
    def write_block( work ):
        """
        Write the two blocks.

        Requires:
            - work is the test's working folder, its fake settings already written

        Ensures:
            - both blocks hold `line`

        Raises:
            - OSError when the file cannot be written
        """
        ( work / "lupin/src/conf/lupin-app.ini" ).write_text( f"[default]\n{line}\n[Lupin: Testing]\n{line}\n" )
    return write_block


def build_installer_with_dying_probe( said ):
    """
    Build an installer whose hidden-name probe dies, saying `said`.

    Requires:
        - said is one line of words, or empty

    Ensures:
        - returns a function of the working folder that gives a copy of the source with the probe's module replaced

    Raises:
        - nothing
    """
    def build_copy( work ):
        """
        Copy the source and replace the probe's module.

        Requires:
            - work is the test's working folder

        Ensures:
            - returns the copied script; its interpreter for the probe is the real one

        Raises:
            - OSError when a file cannot be written
        """
        script = build_source_copy( work )
        ( script.parent / "box_host_check.py" ).write_text( f"import sys\nsys.stderr.write( {said!r} )\nsys.exit( 1 )\n" )
        make_stub( work / "bin/good-python" )
        ( work / "bin/good-python" ).write_text( f'#!/bin/bash\ncase "$*" in *box_host_check*) exec "{sys.executable}" "$@";; esac\nexit 0\n' )
        return script
    return build_copy


class TestBoxHostChecks( unittest.TestCase ):

    """
    The three checks of the host for the box (row 439; details 317 and 407).

    Each passes on a good stand-in, fails by name on a bad one, and writes nothing when it fails.
    """

    def check_refused( self, result, *expected ):
        """
        Assert a failed install that wrote nothing, with one `ERROR:` line per pattern.

        Requires:
            - result is what `run_installer` returned; expected are patterns in the order the lines come

        Ensures:
            - returns None when the install failed, wrote no unit, called nothing and said exactly those lines

        Raises:
            - AssertionError when any of that does not hold
        """
        code, _, said, unit, calls = result
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ), said )
        self.assertEqual( len( said.splitlines() ), len( expected ), said )
        for line, pattern in zip( said.splitlines(), expected ): self.assertRegex( line, pattern )

    def test_a_good_host_is_installed_with_the_real_probe_of_the_hidden_names( self ):
        """A host with no linked name installs; the probe runs in a real interpreter."""
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", sys.executable ] )
        self.assertEqual( ( code, said.replace( INSTALL_WARNING + "\n", "" ) ), ( 0, "" ) )
        self.assertIsNotNone( unit )

    def test_a_bwrap_that_refuses_as_pid_1_is_named( self ):
        """A `bwrap` that does not know the option stops the install, with its own words."""
        def break_bwrap( work ):
            """
            Put a refusing `bwrap` first on the unit's path.

            Requires:
                - work is the test's working folder

            Ensures:
                - the stand-in refuses `--as-pid-1`

            Raises:
                - OSError when it cannot be written
            """
            make_stub( work / ".local/bin/bwrap", "--as-pid-1", "bwrap: Unknown option --as-pid-1" )
        self.check_refused( run_installer( [ "Lupin: Testing", "@good@" ], prepare=break_bwrap ),
                            r"^ERROR: <work>/\.local/bin/bwrap cannot run with --as-pid-1, which the box needs: bwrap: Unknown option --as-pid-1$" )

    def test_no_bwrap_at_all_is_named( self ):
        """A unit search path without `bwrap` stops the install."""
        self.check_refused( run_installer( [ "Lupin: Testing", "@good@" ], installer=lambda work: build_installer_with_path( work, ( "env", "true" ) ) ),
                            r"^ERROR: bwrap is not on the unit's search path \(<work>/tools\): install bubblewrap, which the box needs$" )

    def test_the_copied_installer_installs_when_its_path_holds_both_programs( self ):
        """The control of the test above: the same copy installs with a `bwrap` on its path."""
        def build_installer_with_bwrap( work ):
            """
            Build the copy, then add a `bwrap` to its path.

            Requires:
                - work is the test's working folder

            Ensures:
                - returns the copied script

            Raises:
                - OSError when a file cannot be made
            """
            script = build_installer_with_path( work, ( "env", "true" ) )
            make_stub( work / "tools/bwrap" )
            return script
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", "@good@" ], installer=build_installer_with_bwrap )
        self.assertEqual( code, 0, said )
        self.assertIsNotNone( unit )

    def test_an_env_that_refuses_ignore_signal_is_named( self ):
        """An `env` without the option stops the install."""
        def break_env( work ):
            """
            Put a refusing `env` first on the unit's path.

            Requires:
                - work is the test's working folder

            Ensures:
                - the stand-in refuses `--ignore-signal`

            Raises:
                - OSError when it cannot be written
            """
            make_stub( work / ".local/bin/env", "--ignore-signal", "env: unrecognized option" )
        self.check_refused( run_installer( [ "Lupin: Testing", "@good@" ], prepare=break_env ),
                            r"^ERROR: env on the unit's search path \(.*\) does not accept --ignore-signal, which the box needs: env: unrecognized option$" )

    def test_every_linked_hidden_name_is_named( self ):
        """A linked folder, sign-in and key file are all named in one sentence."""
        def link_three_names( work ):
            """
            Make three hidden names links.

            Requires:
                - work is the test's working folder

            Ensures:
                - a folder, a sign-in and the key file are links

            Raises:
                - OSError when a link cannot be made
            """
            for name in ( ".config/gcloud", ".claude/.credentials.json", ".lupin/notification-api.key" ): link_hidden_name( name )( work )
        self.check_refused( run_installer( [ "Lupin: Testing", sys.executable ], prepare=link_three_names ),
                            r"^ERROR: a name to hide is a link, which cannot be hidden: <work>/\.lupin/notification-api\.key, <work>/\.claude/\.credentials\.json, <work>/\.config/gcloud$" )

    def test_a_linked_key_folder_of_the_main_checkout_is_named( self ):
        """The main checkout taken is `LUPIN_ROOT`."""
        self.check_refused( run_installer( [ "Lupin: Testing", sys.executable ], prepare=link_hidden_name( "lupin/src/conf/keys" ) ),
                            r"^ERROR: a name to hide is a link, which cannot be hidden: <root>/src/conf/keys$" )

    def test_the_engines_own_sign_in_is_not_a_hidden_name( self ):
        """A link at AGY's own token, in the engine's state folder, is accepted."""
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", sys.executable ], prepare=link_hidden_name( ".gemini/antigravity-cli/antigravity-oauth-token" ) )
        self.assertEqual( code, 0, said )
        self.assertIsNotNone( unit )

    def test_settings_that_name_no_key_file_stop_the_install( self ):
        """Without the key file the check cannot be made, and says so."""
        self.check_refused( run_installer( [ "Lupin: Testing", sys.executable ], prepare=write_key_setting( "other = value" ) ),
                            r"^ERROR: cannot check the box's hidden names, the settings do not give the key file: .*kernel lupin key file" )

    def test_an_empty_key_file_value_is_refused_by_name( self ):
        """A blank value is refused here, as the kernel's start refuses it."""
        self.check_refused( run_installer( [ "Lupin: Testing", sys.executable ], prepare=write_key_setting( "kernel lupin key file =" ) ),
                            r"^ERROR: cannot check the box's hidden names, the settings do not give the key file: .*kernel lupin key file" )

    def test_a_key_file_under_a_named_accounts_home_installs( self ):
        """`~account/` is expanded as the kernel expands it."""
        account = pwd.getpwuid( os.getuid() ).pw_name
        line    = f"kernel lupin key file = ~{account}/.no-such-folder/notification-api.key"
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", sys.executable ], prepare=write_key_setting( line ) )
        self.assertEqual( code, 0, said )
        self.assertIsNotNone( unit )

    def test_a_probe_that_dies_without_words_says_the_check_could_not_be_made( self ):
        """No bare `ERROR:` line."""
        self.check_refused( run_installer( [ "Lupin: Testing", "@good@" ], installer=build_installer_with_dying_probe( "" ) ),
                            r"^ERROR: cannot check the box's hidden names, the probe ended with status 1: it said nothing$" )

    def test_a_missing_module_is_named_as_why_the_check_could_not_be_made( self ):
        """An interpreter without a module the probe imports."""
        self.check_refused( run_installer( [ "Lupin: Testing", "@good@" ], installer=build_installer_with_dying_probe( "ModuleNotFoundError: No module named 'yaml'" ) ),
                            r"^ERROR: cannot check the box's hidden names, the probe ended with status 1: ModuleNotFoundError: No module named 'yaml'$" )

    def test_a_refused_install_leaves_no_new_file_in_the_source_tree( self ):
        """The probe writes no bytecode."""
        listed = {}

        def list_files( folder ):
            """
            List every path under a folder.

            Requires:
                - folder is a folder

            Ensures:
                - returns the set of its paths

            Raises:
                - OSError when it cannot be read
            """
            return set( folder.rglob( "*" ) )

        def build_listed_copy( work ):
            """
            Copy the source tree and list it before the install.

            Requires:
                - work is the test's working folder

            Ensures:
                - returns the copied script

            Raises:
                - OSError when a file cannot be copied
            """
            script          = build_source_copy( work )
            listed[ "before" ] = list_files( work / "copy" )
            return script

        result = run_installer( [ "Lupin: Testing", sys.executable ], installer=build_listed_copy, prepare=link_hidden_name( ".config/gcloud" ),
                                inspect=lambda config: listed.update( after=list_files( config.parent / "copy" ) ) )
        self.check_refused( result, r"<work>/\.config/gcloud$" )
        self.assertEqual( listed[ "after" ] - listed[ "before" ], set() )

    def test_all_three_failures_are_named_in_one_run( self ):
        """Each check runs whatever the others answered."""
        def break_all_three( work ):
            """
            Break all three.

            Requires:
                - work is the test's working folder

            Ensures:
                - `bwrap`, `env` and a hidden name each fail their check

            Raises:
                - OSError when a stand-in or a link cannot be made
            """
            make_stub( work / ".local/bin/bwrap", "--as-pid-1" )
            make_stub( work / ".local/bin/env", "--ignore-signal" )
            link_hidden_name( ".config/gcloud" )( work )
        self.check_refused( run_installer( [ "Lupin: Testing", sys.executable ], prepare=break_all_three ), r"bwrap", r"env on the unit's", r"<work>/\.config/gcloud$" )


class TestUnitPath( unittest.TestCase ):

    """
    The unit's search path and the installer's warning, ruled for row 284.

    The three tests are the reference module's, brought to the installer's bash functions.
    """

    def test_the_folders_are_read_from_the_templates_line_with_the_home_first( self ):
        """
        Verify the installer's folders come from the template's own line.

        Ensures:
            - the four folders the installer searches are the template's `Environment=PATH=` line, `%h` read as the home given

        Raises:
            - AssertionError when the folders differ
        """
        code, said = call_installer_function( 'read_unit_path_folders /home/x' )
        self.assertEqual( ( code, said.splitlines() ), ( 0, [ "/home/x/.local/bin", "/usr/local/bin", "/usr/bin", "/bin" ] ) )

    def test_an_engine_in_any_folder_is_found_in_the_order_agy_jetski_claude( self ):
        """
        Verify engines are found in any folder, in their fixed order.

        Ensures:
            - an executable `claude` in one folder and `agy` in another are both found, `agy` first; a file that cannot be run is not

        Raises:
            - AssertionError when the engines found differ
        """
        with tempfile.TemporaryDirectory() as work:
            first, second = pathlib.Path( work ) / "first", pathlib.Path( work ) / "second"
            make_interpreter( second / "agy" )
            make_interpreter( first / "claude" )
            ( first / "jetski" ).write_text( "" )                                            # present, not executable
            code, said = call_installer_function( f'find_engines_on_unit_path /home/x "{first}" "{second}"' )
        self.assertEqual( ( code, said.splitlines() ), ( 0, [ "agy", "claude" ] ) )

    def test_the_warning_is_one_line_and_only_when_no_engine_is_found( self ):
        """
        Verify the warning is one line, printed only when no engine is found.

        Ensures:
            - `build_install_warning` prints nothing for a found engine and the ruled line, alone, for none

        Raises:
            - AssertionError when the warning's text or presence differs
        """
        self.assertEqual( call_installer_function( 'build_install_warning agy' ), ( 0, "" ) )
        code, said = call_installer_function( 'build_install_warning ""' )
        self.assertEqual( ( code, said ), ( 0, INSTALL_WARNING + "\n" ) )


if __name__ == "__main__":
    unittest.main()
