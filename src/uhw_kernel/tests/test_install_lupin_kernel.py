"""
Settings-7 and the installer's fragment `build_settings_block_word` (turn-end policy spec, amendment of 2026-11-29,
row 160: five tests), and the installer `install-lupin-kernel.sh` itself with stand-ins for `systemctl` and `loginctl`
on the path. Every settings file here is a fake one under a temporary folder.
"""
import pathlib
import subprocess
import tempfile
import unittest

PACKAGE   = pathlib.Path( __file__ ).resolve().parent.parent
FRAGMENT  = PACKAGE / "settings_block.sh"
INSTALLER = PACKAGE / "install-lupin-kernel.sh"
TEMPLATE  = 'Environment="LUPIN_CONFIG_MGR_CLI_ARGS=config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id=__SETTINGS_BLOCK__"'


def write_fake_settings( root, held ):
    """
    Requires:
        - root is a temporary folder

    Ensures:
        - writes a fake settings file holding one block for each name in held, under root's `src/conf`
    """
    folder = pathlib.Path( root ) / "src/conf"
    folder.mkdir( parents=True )
    ( folder / "lupin-app.ini" ).write_text( "".join( f"[{name}]\nkey = value\n" for name in held ), encoding="utf-8" )


def build_word( block, held=( "default", "Lupin: Testing", "Lupin: Testing-GCS" ), root_suffix="" ):
    """Ensures: returns ( exit code, the template with the word filled in, standard error ) of the fragment."""
    with tempfile.TemporaryDirectory() as root:
        write_fake_settings( root, held )
        script = f'source "{FRAGMENT}"; word="$( build_settings_block_word "$1" "$2" )" || exit 1; printf \'%s\\n\' "$3" | sed "s#__SETTINGS_BLOCK__#${{word}}#g"'
        run = subprocess.run( [ "bash", "-c", script, "bash", block, root + root_suffix, TEMPLATE ], capture_output=True, text=True )
        return run.returncode, run.stdout.strip(), run.stderr.strip().replace( root, "<root>" )


class TestSettingsBlock( unittest.TestCase ):

    def test_the_name_as_the_file_writes_it_is_written_with_a_plus_sign( self ):
        code, line, _ = build_word( "Lupin: Testing" )
        self.assertEqual( ( code, line ), ( 0, TEMPLATE.replace( "__SETTINGS_BLOCK__", "Lupin:+Testing" ) ) )

    def test_no_name_is_refused_and_no_host_is_assumed_to_be_a_test_host( self ):
        code, line, said = build_word( "" )
        self.assertEqual( ( code, line ), ( 1, "" ) )
        self.assertTrue( said.startswith( "ERROR: no settings block given" ) )

    def test_a_name_the_file_does_not_hold_is_refused_by_name( self ):
        self.assertEqual( build_word( "Lupin: Nowhere" ), ( 1, "", "ERROR: <root>/src/conf/lupin-app.ini holds no block [Lupin: Nowhere]" ) )

    def test_the_plus_form_and_half_a_name_are_refused( self ):
        self.assertEqual( build_word( "Lupin:+Testing" )[ 0 ], 1 )
        self.assertEqual( build_word( "Lupin:" )[ 0 ], 1 )
        self.assertEqual( build_word( "Lupin: Test" )[ 0 ], 1 )

    def test_a_root_with_no_settings_file_is_refused_in_one_line_that_names_the_file_and_not_the_block( self ):
        for block in ( "Lupin: Testing", "" ):
            self.assertEqual( build_word( block, root_suffix="/src/conf" ), ( 1, "", "ERROR: settings file not found: <root>/src/conf/src/conf/lupin-app.ini" ) )


def make_interpreter( path, missing=None, old_websockets=False ):
    """
    Ensures: an executable stand-in for an interpreter at path. It fails the probe `import <name>` for the one name in `missing`, and the
             version probe (the one whose code names `__version__`) when old_websockets; everything else succeeds. It reads the whole
             command line, so the flag `-E` before `-c` makes no difference to it.
    """
    path.parent.mkdir( parents=True, exist_ok=True )
    lines = [ "#!/usr/bin/env bash" ]
    if missing:       lines.append( f'case "$*" in *"import {missing}"*) exit 1;; esac' )
    if old_websockets: lines.append( 'case "$*" in *__version__*) exit 1;; esac' )
    path.write_text( "\n".join( lines + [ "exit 0", "" ] ) )
    path.chmod( 0o755 )


def run_installer( arguments, held=( "default", "Lupin: Testing" ), build_root=True, environment_extra=None, folder=None, seed_unit=None, inspect=None, prepare=None ):
    """
    Requires:
        - arguments are the installer's own

    Ensures:
        - runs it with a fake root, a temporary config folder and stand-in `systemctl` and `loginctl`
        - returns ( code, standard output, standard error, the unit's text or None, the calls the stand-ins saw )
    """
    with tempfile.TemporaryDirectory() as work:
        work   = pathlib.Path( work )
        root   = work / "lupin"
        config = work / "config"
        stubs  = work / "bin"
        stubs.mkdir()
        if build_root: write_fake_settings( root, held )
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
        run   = subprocess.run( [ "bash", str( INSTALLER ), *arguments ], capture_output=True, text=True, env=environment, cwd=folder )
        if inspect is not None: inspect( config )
        unit  = config / "systemd/user/lupin-kernel.service"
        calls = ( work / "calls" ).read_text() if ( work / "calls" ).exists() else ""
        return ( run.returncode, run.stdout, run.stderr.replace( str( root ), "<root>" ).replace( str( work ), "<work>" ), unit.read_text().replace( str( work ), "<work>" ) if unit.exists() else None,
                 calls.replace( str( work ), "<work>" ) )


class TestInstaller( unittest.TestCase ):

    def test_settings_7_a_root_with_no_settings_file_is_refused_and_no_unit_is_written( self ):
        code, _, said, unit, calls = run_installer( [ "Lupin: Testing" ], build_root=False )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertEqual( said.strip(), "ERROR: settings file not found: <root>/src/conf/lupin-app.ini" )

    def test_settings_7_no_block_is_refused_and_no_unit_is_written( self ):
        code, _, said, unit, calls = run_installer( [] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertTrue( said.startswith( "ERROR: no settings block given" ) )

    def test_settings_7_a_block_the_file_does_not_hold_is_refused_and_no_unit_is_written( self ):
        code, _, said, unit, calls = run_installer( [ "Lupin: Nowhere" ] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertEqual( said.strip(), "ERROR: <root>/src/conf/lupin-app.ini holds no block [Lupin: Nowhere]" )

    def test_a_missing_root_variable_is_refused( self ):
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "LUPIN_ROOT": "" } )
        self.assertEqual( ( code, unit ), ( 1, None ) )
        self.assertTrue( said.startswith( "ERROR: LUPIN_ROOT is not set" ) )

    def test_the_unit_is_rendered_with_every_placeholder_filled_and_is_never_enabled_or_started( self ):
        code, said, _, unit, calls = run_installer( [ "Lupin: Testing", "@good@" ] )
        self.assertEqual( code, 0 )
        self.assertNotIn( "__", unit )
        lines = unit.splitlines()
        self.assertIn( 'Environment="LUPIN_CONFIG_MGR_CLI_ARGS=config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id=Lupin:+Testing"', lines )
        self.assertIn( "ExecStart=<work>/bin/good-python -m uhw_kernel", lines )
        self.assertIn( "RestartPreventExitStatus=78", lines )
        self.assertIn( f"WorkingDirectory={PACKAGE.parent}", lines )
        self.assertTrue( any( line.startswith( "Environment=LUPIN_ROOT=" ) and line.endswith( "/lupin" ) for line in lines ) )
        self.assertEqual( calls.splitlines(), [ "systemctl --user daemon-reload", "loginctl enable-linger tester" ] )
        self.assertNotIn( "enable --now", calls )
        self.assertIn( "not enabled, not started", said )

    def test_running_it_again_renders_the_same_unit( self ):
        first  = run_installer( [ "Lupin: Testing", "@good@" ] )[ 3 ]
        second = run_installer( [ "Lupin: Testing", "@good@" ] )[ 3 ]
        self.assertEqual( [ line for line in first.splitlines() if "LUPIN_ROOT=" not in line ],
                          [ line for line in second.splitlines() if "LUPIN_ROOT=" not in line ] )

    def test_an_interpreter_that_cannot_import_fastapi_or_websockets_is_refused_in_one_sentence_and_nothing_is_written( self ):
        for argument, name in ( ( "@no-fastapi@", "fastapi" ), ( "@no-websockets@", "websockets" ) ):
            code, _, said, unit, calls = run_installer( [ "Lupin: Testing", argument ] )
            self.assertEqual( ( code, unit, calls ), ( 1, None, "" ), name )
            self.assertRegex( said.strip(), rf"^ERROR: \S+ cannot import {name}: install requirements.txt into it, or give the interpreter that has them as the second argument$" )
            self.assertEqual( len( said.strip().splitlines() ), 1 )

    def test_an_interpreter_that_cannot_be_run_is_refused_too( self ):
        code, _, said, unit, calls = run_installer( [ "Lupin: Testing", "/nonexistent/python" ] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertIn( "/nonexistent/python cannot import fastapi", said )

    def test_with_no_second_argument_the_active_virtual_environments_interpreter_is_the_unit_s( self ):
        code, _, _, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "VIRTUAL_ENV": "@work@/venv", "@stubs": [ ( "venv/bin/python", None ) ] } )
        self.assertEqual( code, 0 )
        self.assertIn( "ExecStart=<work>/venv/bin/python -m uhw_kernel", unit.splitlines() )

    def test_the_active_environments_interpreter_is_checked_like_any_other( self ):
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "VIRTUAL_ENV": "@work@/venv", "@stubs": [ ( "venv/bin/python", "websockets" ) ] } )
        self.assertEqual( ( code, unit ), ( 1, None ) )
        self.assertIn( "venv/bin/python cannot import websockets", said )

    def test_with_neither_argument_nor_environment_the_first_python3_on_the_path_is_tried_and_checked( self ):
        """The stand-in is written to the stubs folder, which heads the path, so it is the first python3."""
        code, _, said, unit, _ = run_installer( [ "Lupin: Testing" ], environment_extra={ "@stubs": [ ( "bin/python3", "fastapi" ) ] } )
        self.assertEqual( code, 1 )                                                  # the python3 first on the path lacks fastapi: refused, not installed
        self.assertIn( "bin/python3 cannot import fastapi", said )
        self.assertIsNone( unit )

    def test_a_websockets_older_than_15_0_1_is_refused_in_one_sentence_and_nothing_is_written( self ):
        with tempfile.TemporaryDirectory() as holder:
            old = pathlib.Path( holder ) / "old-python"
            make_interpreter( old, old_websockets=True )
            code, _, said, unit, calls = run_installer( [ "Lupin: Testing", str( old ) ] )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )
        self.assertRegex( said.strip(), r"^ERROR: \S+ holds a websockets older than 15\.0\.1: install requirements\.txt into it, or give the interpreter that has it as the second argument$" )

    def test_a_refusal_creates_no_folder_and_leaves_an_earlier_unit_as_it_was( self ):
        seen = []
        run_installer( [ "Lupin: Testing", "@no-fastapi@" ], inspect=lambda config: seen.append( ( config / "systemd" ).exists() ) )
        self.assertEqual( seen, [ False ] )                                              # not the folder, not only the file
        kept = []
        run_installer( [ "Lupin: Testing", "@no-websockets@" ], seed_unit="an earlier unit\n",
                       inspect=lambda config: kept.append( ( config / "systemd/user/lupin-kernel.service" ).read_text() ) )
        self.assertEqual( kept, [ "an earlier unit\n" ] )

    @unittest.skipUnless( pathlib.Path( "/usr/bin/python3" ).exists(), "no system python3 here" )
    def test_the_probe_never_imports_or_runs_a_file_of_the_operators_folder( self ):
        with tempfile.TemporaryDirectory() as operator:
            for module in ( "fastapi", "websockets" ):
                ( pathlib.Path( operator ) / f"{module}.py" ).write_text( f"print( 'PLANTED {module} ran' )\n__version__ = '99.0'\n" )
            code, said_out, said, unit, calls = run_installer( [ "Lupin: Testing", "/usr/bin/python3" ], folder=operator )
        self.assertEqual( ( code, unit, calls ), ( 1, None, "" ) )                          # the system python3 has neither package: refused
        self.assertNotIn( "PLANTED", said_out + said )

    @unittest.skipUnless( pathlib.Path( "/usr/bin/python3" ).exists(), "no system python3 here" )
    def test_a_package_found_only_in_the_users_site_is_accepted_as_the_units_interpreter_would_find_it( self ):
        version = subprocess.run( [ "/usr/bin/python3", "-c", "import sys; print( '%d.%d' % sys.version_info[ :2 ] )" ], capture_output=True, text=True ).stdout.strip()

        def plant_user_site( work ):
            site = work / ".local" / "lib" / f"python{version}" / "site-packages"
            for module in ( "fastapi", "websockets" ):
                ( site / module ).mkdir( parents=True )
                ( site / module / "__init__.py" ).write_text( "__version__ = '16.0'\n" )

        code, _, said, unit, _ = run_installer( [ "Lupin: Testing", "/usr/bin/python3" ], prepare=plant_user_site )     # HOME is the temporary work folder
        self.assertEqual( ( code, said ), ( 0, "" ) )
        self.assertIn( "ExecStart=/usr/bin/python3 -m uhw_kernel", unit.splitlines() )

    @unittest.skipUnless( pathlib.Path( "/usr/bin/python3" ).exists(), "no system python3 here" )
    def test_the_python_variables_do_not_reach_the_probe( self ):
        with tempfile.TemporaryDirectory() as planted:
            for module in ( "fastapi", "websockets" ):
                ( pathlib.Path( planted ) / f"{module}.py" ).write_text( "__version__ = '99.0'\n" )
            code, _, _, unit, _ = run_installer( [ "Lupin: Testing", "/usr/bin/python3" ], environment_extra={ "PYTHONPATH": planted } )
        self.assertEqual( ( code, unit ), ( 1, None ) )                                      # PYTHONPATH is dropped: the planted files are not found


if __name__ == "__main__":
    unittest.main()
