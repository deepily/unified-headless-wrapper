"""
Acceptance tests for Kernel-6: the context the host builds and the `client_api` it stamps.

Written from the plan's acceptance cells alone, apart from the code they test. The host runs the real `build_launch` for its files and environment. The scripted engine is its process, so each test reads what a launch renders. The settings come from the host's `state.values`, as the kernel's start leaves them. A spawn and a re-spin stamp the row's `client_api` with `API_VERSION`. An adoption launches nothing and leaves the row as it was.
"""
import asyncio
import os
import shutil
import subprocess
import sys

import pytest

from uhw_kernel import control_api, launch
from uhw_kernel.launch import HOOKS_FILE, Launch
from uhw_kernel.manifest import fill_template, parse_manifest, write_rendered_manifest
from uhw_kernel.registry import PersonaRow
from uhw_kernel.tests.test_persona_host import ENGINE, FIXTURE, Kit, run

RETRY_KEY    = "kernel gate retry seconds"
DECISION_KEY = "kernel gate unreachable decision"
CLASS_KEY    = "kernel host class"
VERSION_WORD = "9.8.7-test"
CONTRACT     = 7                       # differs from `API_MINIMUM`, which is 1, so a mix-up of the two shows


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """
    No engine binary resolves to a snap install.

    Ensures:
        - no engine binary resolves to a snap install for the test

    Raises:
        - nothing
    """
    monkeypatch.setattr( shutil, "which", lambda name: f"/usr/local/bin/{name}" )


@pytest.fixture( autouse=True )
def distinct_contract( monkeypatch ):
    """
    Make `API_VERSION` 7 wherever a kernel module holds it, while `API_MINIMUM` stays 1.

    Ensures:
        - `API_VERSION` is 7 wherever a kernel module holds it, restored when the test ends

    Raises:
        - nothing
    """
    for name, module in list( sys.modules.items() ):
        if name.startswith( "uhw_kernel" ) and "API_VERSION" in vars( module ) and module.API_VERSION == 1: monkeypatch.setattr( module, "API_VERSION", CONTRACT )


def install_real_launch( kit, captured ):
    """
    Make the kit's host render with the real `build_launch` and run the scripted engine.

    Requires:
        - kit is a Kit whose host has not launched yet

    Ensures:
        - every launch appends the real Launch to `captured`
        - the process started is still the kit's scripted engine

    Raises:
        - nothing
    """
    def build( manifest, row, context ):
        """
        Build the real launch and swap in the scripted engine's command.

        Ensures:
            - returns a Launch with the real files and environment and the kit's engine line

        Raises:
            - nothing
        """
        real = launch.build_launch( manifest, row, context )
        fake = kit.build_launch( manifest, row, context )
        captured.append( real )
        return Launch( fake.engine_argv, fake.command, real.environment, real.files )
    kit.host.build_persona_launch = build


def set_settings( kit, retry=30, decision="deny", host_class="test" ):
    """
    Put the three settings in the checked values and give the host a distinctive version word.

    Ensures:
        - `state.values` holds the retry seconds as a whole number, the decision and the host's class, as `read_kernel_settings` hands them
        - `state.pairs` is left as the kit made it, empty, so a read of the raw text fails
        - the host's kernel version word is `VERSION_WORD`, which no literal in the code can match

    Raises:
        - nothing
    """
    kit.host.state.values.update( { RETRY_KEY: retry, DECISION_KEY: decision, CLASS_KEY: host_class } )
    kit.host.kernel_version = VERSION_WORD


async def read_environment( kit, client ):
    """
    Spawn one persona and return the environment its launch rendered.

    Ensures:
        - returns the persona id and the environment of the one launch

    Raises:
        - nothing
    """
    persona_id = await kit.spawn( client )
    await kit.finish()
    return persona_id


@pytest.mark.parametrize( "retry,decision", [ ( 30, "deny" ), ( 0, "allow" ), ( 12, "allow" ) ] )
def test_l8_the_context_the_host_builds_follows_the_two_settings( tmp_path, retry, decision ):
    """
    Verify a spawn's launch carries the retry seconds and the decision from the settings.

    Ensures:
        - `LUPIN_GATE_RETRY_SECONDS` is the setting as text and `LUPIN_GATE_UNREACHABLE` is the setting's word
        - `LUPIN_CLIENT_BUILD` is the host's kernel version word, `LUPIN_CLIENT_API` is `API_VERSION`, `LUPIN_APP_TIMEZONE` is the host's zone name

    Raises:
        - AssertionError when a variable is absent or differs
    """
    async def go():
        """
        Spawn under the settings and compare the first launch's environment.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit, retry, decision )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            await read_environment( kit, client )
        environment = captured[ 0 ].environment
        assert environment.get( "LUPIN_GATE_RETRY_SECONDS" ) == str( retry )
        assert environment.get( "LUPIN_GATE_UNREACHABLE" ) == decision
        assert environment.get( "LUPIN_CLIENT_BUILD" ) == VERSION_WORD
        assert environment.get( "LUPIN_CLIENT_API" ) == str( CONTRACT ) and control_api.API_VERSION == CONTRACT != control_api.API_MINIMUM
        assert environment.get( "LUPIN_APP_TIMEZONE" ) == "America/New_York"
        await kit.stop_all()
    run( go() )


@pytest.mark.parametrize( "host_class", [ "production", "test", "development" ] )
@pytest.mark.parametrize( "decision", [ "allow", "deny" ] )
def test_l8_no_code_compares_the_hosts_class_the_setting_alone_decides( tmp_path, host_class, decision ):
    """
    Verify `LUPIN_GATE_UNREACHABLE` is the decision setting's word on every class of host.

    Ensures:
        - the variable equals the decision at each of the three classes, `allow` on a production class included (the start's own relation refuses that pair; the launch does not look)

    Raises:
        - AssertionError when the variable follows the class instead of the setting
    """
    async def go():
        """
        Spawn under the class and decision and read the variable.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit, 30, decision, host_class )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            await read_environment( kit, client )
        assert captured[ 0 ].environment.get( "LUPIN_GATE_UNREACHABLE" ) == decision
        await kit.stop_all()
    run( go() )


def test_l8_a_respin_renders_hooks_json_again_from_the_settings_then_in_force( tmp_path ):
    """
    Verify a re-spin writes `hooks.json` and the variables again from the settings.

    Ensures:
        - after the file is removed, a re-spin writes it again
        - the retry seconds and the decision changed between the spawn and the re-spin are the ones the second launch carries

    Raises:
        - AssertionError when the file is not rewritten or the second launch repeats the first
    """
    async def go():
        """
        Spawn, change the settings, delete the file, re-spin, compare.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit, 30, "deny" )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            hooks = os.path.join( kit.registry.get_row( persona_id ).workspace, HOOKS_FILE )
            assert os.path.isfile( hooks )
            os.unlink( hooks )
            set_settings( kit, 4, "allow" )
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            assert reply.status_code == 202
            await kit.finish()
        assert len( captured ) == 2
        assert os.path.isfile( hooks ), "a re-spin renders the hook again"
        assert captured[ 1 ].environment.get( "LUPIN_GATE_RETRY_SECONDS" ) == "4"
        assert captured[ 1 ].environment.get( "LUPIN_GATE_UNREACHABLE" ) == "allow"
        await kit.stop_all()
    run( go() )


def test_l8_a_spawn_stamps_the_rows_client_api_with_the_contract_number( tmp_path ):
    """
    Verify the row holds `API_VERSION` as its `client_api` once a spawn has launched.

    Ensures:
        - the row held none before the spawn's launch and holds `API_VERSION` after

    Raises:
        - AssertionError when the row still holds none
    """
    async def go():
        """
        Spawn and read the row.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await read_environment( kit, client )
        assert kit.registry.get_row( persona_id ).client_api == control_api.API_VERSION
        await kit.stop_all()
    run( go() )


def test_l8_a_respin_stamps_the_rows_client_api_again( tmp_path ):
    """
    Verify a re-spin writes `client_api` anew, over whatever the row held.

    Ensures:
        - a row whose `client_api` was set to 0 holds `API_VERSION` after a re-spin

    Raises:
        - AssertionError when the row keeps the old number
    """
    async def go():
        """
        Spawn, put an old number on the row, re-spin, read the row.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await read_environment( kit, client )
            kit.registry.update_row( persona_id, { "client_api": 0 } )
            reply = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            assert reply.status_code == 202
            await kit.finish()
        assert kit.registry.get_row( persona_id ).client_api == control_api.API_VERSION
        await kit.stop_all()
    run( go() )


def test_l8_the_stamp_is_written_where_an_engine_process_is_launched_and_not_by_building_a_session( tmp_path ):
    """
    Verify `build_launch_with_files` stamps the row and `build_session` does not.

    Ensures:
        - building a session for a planted row whose `client_api` is 0 leaves it 0
        - the launch the session then makes through `build_launch_with_files` sets it to `API_VERSION`

    Raises:
        - AssertionError when building the session stamps, or the launch does not
    """
    async def go():
        """
        Plant a row, build its session, read the row, launch, read the row.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        persona_id = "aaaa0002"
        directory  = tmp_path / "trees" / "main" / persona_id
        directory.mkdir( parents=True )
        row = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state="idle", client_api=0 )
        kit.registry.rows[ persona_id ] = row
        manifest = fill_template( parse_manifest( FIXTURE.read_text() ), persona_id, "default", row.sender_id )
        write_rendered_manifest( kit.host.get_persona_directory( persona_id ), manifest )
        session = await kit.host.build_session( kit.registry.get_row( persona_id ), manifest, is_new=False )
        assert kit.registry.get_row( persona_id ).client_api == 0, "building a session is not a launch"
        assert captured == []
        await session.start()
        assert len( captured ) == 1
        assert kit.registry.get_row( persona_id ).client_api == control_api.API_VERSION
        await kit.host.stop_session( kit.registry.get_row( persona_id ), "test" )
        await asyncio.sleep( 0.1 )
    run( go() )


def test_l8_an_adopted_persona_keeps_the_client_api_its_row_already_held( tmp_path ):
    """
    Verify an adoption leaves the row's `client_api` as the old kernel's hook made it.

    Requires:
        - a running scripted engine whose descriptors are handed to the host, as after a kernel restart

    Ensures:
        - the adoption succeeds, no launch is built, and the row's `client_api` is still the number it held (not `API_VERSION`)

    Raises:
        - AssertionError when the adoption stamps the row or launches
    """
    async def go():
        """
        Plant a row with an old number, adopt a live engine, read the row.

        Ensures:
            - the test's steps run once and every check of the test is made

        Raises:
            - AssertionError when a check of the test fails
        """
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        persona_id = "aaaa0003"
        held       = control_api.API_VERSION + 41
        directory  = tmp_path / "trees" / "main" / persona_id
        directory.mkdir( parents=True )
        row = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state="idle",
                          conversation_id="c0ffee01", client_api=held )
        kit.registry.rows[ persona_id ] = row
        manifest = fill_template( parse_manifest( FIXTURE.read_text() ), persona_id, "default", row.sender_id )
        write_rendered_manifest( kit.host.get_persona_directory( persona_id ), manifest )
        engine = subprocess.Popen( [ sys.executable, ENGINE, "--input-format", "stream-json", "--conversation", "c0ffee01" ], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, cwd=str( directory ), start_new_session=True )
        kit.registry.update_row( persona_id, { "process_id": engine.pid } )
        row   = kit.registry.get_row( persona_id )
        ends  = { "in": os.dup( engine.stdin.fileno() ), "out": os.dup( engine.stdout.fileno() ), "err": os.dup( engine.stderr.fileno() ) }
        names = { f"persona-{persona_id}-{end}": descriptor for end, descriptor in ends.items() }
        try:
            assert await kit.host.adopt( row, names ) is True
            assert captured == [], "an adoption launches nothing"
            assert kit.registry.get_row( persona_id ).client_api == held
        finally:
            engine.kill()
            engine.wait()
            await kit.host.stop_session( kit.registry.get_row( persona_id ), "test" )
            await asyncio.sleep( 0.1 )
    run( go() )
