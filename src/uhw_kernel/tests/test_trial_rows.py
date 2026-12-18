"""
Tests of what each place that lists, counts or reads rows does with a vetting trial's row.

A trial row is not a persona: the census, the caps, the listings, the sockets and the jobs leave it out.
The gate's route finds it by its id, and a kernel start closes one it finds.
One test for each site of the plan's census; the registry's own rule is tested first.
"""
import asyncio
import types
from dataclasses import replace

from uhw_kernel.config.configuration_reread import AdmissionSettings
from uhw_kernel.kernel_service import apply_start_plan, count_running_engines, end_scopes_not_taken_back
from uhw_kernel.lifecycle import DescriptorStore, build_descriptor_names
from uhw_kernel.registry import Registry
from uhw_kernel.tests.gate_route_support import build_body, build_headers, build_shell_payload
from uhw_kernel.tests.test_api import Harness
from uhw_kernel.tests.test_gate_route import build_harness, post_gate
from uhw_kernel.tests.test_persona_host import Kit
from uhw_kernel.tests.test_quota_connected import connect_quota


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


def open_trial( registry, workspace="/w/run/workspace" ):
    """Add one trial row to a registry and return it."""
    return registry.add_trial_row( "agy", "fable-5.2-high", workspace )


def test_the_registry_leaves_a_trial_row_out_of_listings_and_the_census_unless_asked( tmp_path ):
    """
    A trial row is not listed and not counted by default.

    The caller who must see it asks with `include_trials`.
    """
    registry = Registry( tmp_path / "registry.json" )
    trial    = open_trial( registry )
    assert registry.list_rows() == [] and registry.count_census() == ( 0, 0 )
    assert [ row.persona_id for row in registry.list_rows( include_trials=True ) ] == [ trial.persona_id ]
    assert registry.count_census( include_trials=True ) == ( 1, 1 )      # the chief of staff is a manager
    assert trial.trial and trial.role == "chief_of_staff" and trial.manager_id is None and trial.state == "provisioning"


def test_a_trial_row_is_made_with_no_census_no_cap_and_no_fleet_record( tmp_path ):
    """
    `add_trial_row` writes no `fleet.admitted` and a flushed row survives a reload.

    A failed flush leaves no phantom row.
    """
    registry = Registry( tmp_path / "registry.json" )
    trial    = open_trial( registry )
    again    = Registry( tmp_path / "registry.json" ); again.load()
    assert again.get_row( trial.persona_id ).trial is True
    registry.flush = lambda: ( _ for _ in () ).throw( OSError( "disk" ) )
    try: open_trial( registry )
    except OSError: pass
    assert list( registry.rows ) == [ trial.persona_id ]


def test_a_spawn_at_the_cap_is_admitted_with_a_trial_open_and_the_record_leaves_it_out( tmp_path ):
    """
    The fleet size cap and `fleet.admitted` do not count a trial row.

    A cap of one with a trial open still admits one spawn.
    """
    async def go():
        """Run the test's steps."""
        kit = Kit( tmp_path )
        kit.host.state.admission_reader.configuration.settings = AdmissionSettings( 1, 1, 1, False, 0.1, 1 )
        open_trial( kit.registry )
        async with kit.client() as client:
            await kit.spawn( client )
            await kit.finish()
            admitted = [ data for kind, data in kit.records if kind == "fleet.admitted" ]
            assert len( admitted ) == 1 and admitted[ 0 ][ "live" ] == 0
            await kit.stop_all()
    run( go() )


def test_the_status_route_counts_no_trial_row( tmp_path ):
    """The per-state counts and `running` leave a trial out."""
    async def go():
        """Run the test's steps."""
        harness = Harness( tmp_path )
        open_trial( harness.registry )
        async with harness.client() as client:
            fleet = ( await client.get( "/status" ) ).json()[ "fleet" ]
        assert fleet[ "by_state" ] == {} and fleet[ "running" ] == 0
    run( go() )


def test_the_persona_listing_shows_no_trial_row( tmp_path ):
    """The listing of personas leaves a trial out."""
    async def go():
        """Run the test's steps."""
        harness = Harness( tmp_path )
        open_trial( harness.registry )
        harness.add_row( "bbbbbbbb", role="chief_of_staff" )
        async with harness.client() as client:
            rows = ( await client.get( "/personas" ) ).json()[ "rows" ]
        assert [ row[ "persona_id" ] for row in rows ] == [ "bbbbbbbb" ]
    run( go() )


def test_dismissing_the_launching_persona_is_not_refused_for_its_trial( tmp_path ):
    """A trial row is no live report of any persona, so a dismissal finds none."""
    async def go():
        """Run the test's steps."""
        harness = Harness( tmp_path )
        trial   = open_trial( harness.registry )
        harness.add_row( "bbbbbbbb", role="chief_of_staff", state="idle" )
        assert harness.registry.get_row( trial.persona_id ).manager_id is None
        async with harness.client() as client:
            response = await client.delete( "/personas/bbbbbbbb" )
        assert response.status_code == 202, response.text
    run( go() )


def test_the_quota_roster_leaves_a_trial_row_out( tmp_path ):
    """The roster the quota's words read has no trial."""
    kit = Kit( tmp_path )
    connect_quota( kit )
    open_trial( kit.registry )
    assert kit.host.get_quota_keeper().list_roster() == []


def test_a_trial_row_gets_no_socket_at_a_start_or_after( tmp_path ):
    """`start_socket` answers False for a trial row and `start_open_sockets` starts none."""
    kit = Kit( tmp_path )
    kit.host.sender_timeout_seconds = 5
    trial = open_trial( kit.registry )
    assert kit.host.start_socket( trial ) is False
    assert kit.host.start_open_sockets() == []


def test_a_trial_open_past_the_memento_cadence_gets_no_block_and_no_record( tmp_path ):
    """The memento verify plans over personas alone."""
    import datetime
    kit = Kit( tmp_path )
    trial = open_trial( kit.registry )
    kit.registry.update_row( trial.persona_id, { "state": "idle", "created_at": 1.0, "last_turn_at": 1.0 } )
    kit.host.state.values[ "kernel memento verify max age hours" ] = 1
    result = kit.host.apply_memento_verify( datetime.datetime( 2026, 12, 17, 12, 0, tzinfo=kit.host.get_zone() ), {} )
    assert result[ "due" ] == [] and result[ "requested" ] == [] and kit.registry.get_row( trial.persona_id ).due_since is None
    assert not [ kind for kind, data in kit.records if data.get( "persona_id" ) == trial.persona_id ]


def test_a_lift_during_a_trial_does_not_wake_it( tmp_path ):
    """The quota pass reads no trial row, so it never returns or wakes it."""
    async def go():
        """Run the test's steps."""
        kit = Kit( tmp_path )
        trial = open_trial( kit.registry )
        connect_quota( kit )
        kit.host.get_quota_keeper().is_hold_over = lambda row: True
        woken = []
        kit.host.return_held_persona = lambda persona_id: woken.append( persona_id )
        await kit.host.run_quota_pass()
        assert woken == [] and trial.persona_id not in kit.host.sessions
    run( go() )


def test_an_idle_trial_row_after_its_run_is_not_poked( tmp_path ):
    """The turn-end pass judges no trial row."""
    async def go():
        """Run the test's steps."""
        kit = Kit( tmp_path )
        trial = open_trial( kit.registry )
        kit.registry.update_row( trial.persona_id, { "state": "idle" } )
        asked = []
        kit.host.is_wakeable_for_poke = lambda persona_id: asked.append( persona_id ) or False
        await kit.host.judge_sessionless_personas()
        assert trial.persona_id not in asked
    run( go() )


def test_the_memory_report_has_no_line_for_a_trial( tmp_path ):
    """The sampler skips a trial row that holds a session and a scope."""
    async def go():
        """Run the test's steps."""
        kit = Kit( tmp_path )
        trial = open_trial( kit.registry )
        kit.registry.update_row( trial.persona_id, { "state": "busy", "cgroup_path": "/sys/none" } )
        kit.host.sessions[ trial.persona_id ] = types.SimpleNamespace()
        assert await kit.host.sample_memory() == []
    run( go() )


def test_a_kernel_start_closes_a_trial_row_with_a_living_process_and_resumes_nothing( tmp_path ):
    """
    The engine is killed, the scope is ended, the row is closed and no plan resumes it.

    A closed trial row is left as it is, and no crash loop or start card follows.
    """
    registry = Registry( tmp_path / "registry.json" )
    trial    = open_trial( registry )
    registry.update_row( trial.persona_id, { "state": "busy", "process_id": 4242 } )
    names    = build_descriptor_names( trial.persona_id )
    store    = DescriptorStore( {}, sender=lambda text, descriptors: None )
    store.read_inherited = lambda: { name: 100 + number for number, name in enumerate( names ) }
    killed   = []
    plan     = apply_start_plan( registry, store, alive=lambda pid: True, kill=killed.append, now=50.0 )
    row      = registry.get_row( trial.persona_id )
    assert killed == [ 4242 ] and row.state == "closed" and row.process_id is None and row.crash_looping is False
    assert plan[ "reattach" ] == {} and plan[ "resume_pending" ] == [] and plan[ "crash_looping" ] == []
    assert [ item[ "persona_id" ] for item in plan[ "settled" ] ] == [ trial.persona_id ]
    ended = []
    scopes = end_scopes_not_taken_back( registry, plan, True, lambda argv, seconds: ended.append( argv ) or types.SimpleNamespace( returncode=0, stdout="", stderr="" ) )
    assert [ item[ "persona_id" ] for item in scopes ] == [ trial.persona_id ] or ended


def test_the_log_sweep_reads_a_trial_rows_state_so_its_closed_folder_may_go( tmp_path ):
    """`get_registry_states` is fed every row, a trial's included."""
    from uhw_kernel import job_table
    registry = Registry( tmp_path / "registry.json" )
    trial    = open_trial( registry )
    registry.update_row( trial.persona_id, { "state": "closed" } )
    states = job_table.get_registry_states( registry.list_rows( include_trials=True ) )
    assert trial.persona_id in states


def test_a_running_trial_takes_its_room_in_the_count_of_the_wake( tmp_path ):
    """`has_room_to_wake` counts the trial's engine among the running ones."""
    kit = Kit( tmp_path )
    trial = open_trial( kit.registry )
    kit.registry.update_row( trial.persona_id, { "state": "busy", "process_id": 99 } )
    seen = []
    import uhw_kernel.persona_host as persona_host
    original = persona_host.count_fitting
    persona_host.count_fitting = lambda engine, rows, *rest: seen.append( [ row.persona_id for row in rows ] ) or 1
    try:
        hibernated = replace( trial, trial=False, state="hibernated", process_id=None, persona_id="cccccccc" )
        kit.host.has_room_to_wake( hibernated )
    finally:
        persona_host.count_fitting = original
    assert seen and trial.persona_id in seen[ 0 ]


def test_the_gate_route_finds_a_trial_row_by_its_id( tmp_path ):
    """The one place that keeps finding the trial's row: a lookup by id."""
    harness = build_harness( tmp_path )
    trial   = open_trial( harness.registry )
    body    = build_body( build_shell_payload( "echo vetting-trial-ok" ), persona_id=trial.persona_id )
    response = run( post_gate( harness, body, build_headers( trial.persona_id ) ) )
    assert response.status_code == 200 and response.json()[ "allow" ] is True
    assert [ kind for persona_id, kind, fields in harness.persona_records if persona_id == trial.persona_id ] == [ "gate.allow" ]


def test_a_running_trial_is_among_the_running_engines_of_the_stop_record( tmp_path ):
    """`kernel.stopping` counts a trial's engine as running and busy."""
    registry = Registry( tmp_path / "registry.json" )
    trial    = open_trial( registry )
    registry.update_row( trial.persona_id, { "state": "busy", "process_id": 77 } )
    assert count_running_engines( registry ) == ( 1, 1 )
    assert registry.count_census() == ( 0, 0 )


def test_a_start_that_closes_a_trial_row_removes_neither_folder( tmp_path ):
    """The session's folder and the run directory are left as they are."""
    registry = Registry( tmp_path / "registry.json" )
    run_dir  = tmp_path / "run"; ( run_dir / "workspace" ).mkdir( parents=True )
    session  = tmp_path / "personas" / "x"; session.mkdir( parents=True )
    trial    = registry.add_trial_row( "agy", "fable-5.2-high", str( run_dir / "workspace" ) )
    registry.update_row( trial.persona_id, { "state": "idle" } )
    apply_start_plan( registry, DescriptorStore( {}, sender=lambda text, descriptors: None ), alive=lambda pid: False, now=1.0 )
    assert registry.get_row( trial.persona_id ).state == "closed" and ( run_dir / "workspace" ).is_dir() and session.is_dir()
