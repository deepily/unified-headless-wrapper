"""The registry: the row, the file, the migration, the lock, and admission under the lock (Registry-admission-1, Pressure-4, the row of Launch-1)."""
import asyncio
import json
from dataclasses import dataclass

import pytest

from uhw_kernel.config.configuration_reread import AdmissionSettings
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.registry import ( ROW_FIELDS, SPAWN_REASONS, AdmissionRefusal, PersonaRow, Registry, RegistryError, classify_refusal )


@dataclass
class FakeConfiguration:
    settings : AdmissionSettings


class FakeReader:
    def __init__( self, size_cap=14, batch_cap=5, skeleton_crew=False, error=None ):
        self.error = error
        self.configuration = FakeConfiguration( AdmissionSettings( size_cap, 30, batch_cap, skeleton_crew, 0.1, 1 ) )
    def get_current( self ):
        if self.error is not None: raise self.error
        return self.configuration


class FakeClock:
    def __init__( self ): self.now = 1000.0
    def time( self ): self.now += 1; return self.now


def request( role="implementer", model="Claude Fable 5.1 (High)", **extra ):
    return { "role": role, "engine": "agy", "model": model, "project": "uhw", "sender_id": "agy.cli@uhw.deepily.ai", "workspace": "/w", **extra }


def run( coroutine ):
    return asyncio.run( coroutine )


def make( tmp_path, **kwargs ):
    records = []
    return Registry( tmp_path / "registry.json", clock=FakeClock(), **kwargs ), records, lambda name, fields: records.append( ( name, fields ) )


# ---------------------------------------------------------------- Registry-admission-1

def test_registry_admission_1_an_admitted_spawn_leaves_a_provisioning_row_and_a_fleet_admitted_record( tmp_path ):
    registry, records, write_record = make( tmp_path )
    rows = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )
    assert len( rows ) == 1 and rows[ 0 ].state == "provisioning" and rows[ 0 ].spawn == { "status": "provisioning" }
    assert len( rows[ 0 ].persona_id ) == 8 and int( rows[ 0 ].persona_id, 16 ) >= 0 and registry.get_row( rows[ 0 ].persona_id ) is rows[ 0 ]
    assert records == [ ( "fleet.admitted", { "requested": 1, "live": 0, "managers": 0, "size_cap": 14, "batch_cap": 5, "skeleton_crew": False, "actor": "operator" } ) ]
    assert json.loads( ( tmp_path / "registry.json" ).read_text() )[ "rows" ][ 0 ][ "persona_id" ] == rows[ 0 ].persona_id        # flushed


def test_registry_admission_1_a_refused_spawn_leaves_no_row_and_a_fleet_refused_record( tmp_path ):
    registry, records, write_record = make( tmp_path )
    with pytest.raises( AdmissionRefusal ) as refused:
        run( registry.admit_spawn( [ request(), request() ], FakeReader( size_cap=1, batch_cap=5 ), "a1b2c3d4", write_record ) )
    assert registry.rows == {} and not ( tmp_path / "registry.json" ).exists()
    assert refused.value.detail == { "check": "fleet_cap", "running": 0, "cap": 1, "requested": 2 } and "fleet cap 1" in refused.value.message
    name, fields = records[ 0 ]
    assert name == "fleet.refused" and len( records ) == 1
    assert fields == { "requested": 2, "live": 0, "managers": 0, "size_cap": 1, "batch_cap": 5, "skeleton_crew": False, "actor": "a1b2c3d4",
                       "refusal": { "check": "fleet_cap", "running": 0, "cap": 1, "requested": 2 } }


def test_each_refusing_check_has_its_own_check_word( tmp_path ):
    registry, records, write_record = make( tmp_path )
    cases = [ ( FakeReader( skeleton_crew=True ), 1, "skeleton_crew" ), ( FakeReader( batch_cap=1 ), 2, "batch_cap" ), ( FakeReader( size_cap=1, batch_cap=5 ), 2, "fleet_cap" ) ]
    for reader, count, check in cases:
        with pytest.raises( AdmissionRefusal ) as refused:
            run( registry.admit_spawn( [ request() for _ in range( count ) ], reader, "operator", write_record ) )
        assert refused.value.detail[ "check" ] == check and refused.value.retryable is False
    census = { "requested": 2, "live": 0, "managers": 0, "size_cap": 14, "batch_cap": 5, "skeleton_crew": False }
    assert classify_refusal( "host capacity: budget 8 GiB", census )[ 1 ] == { "check": "host_capacity" }
    quota = { "check": "engine_quota", "pool": "third_party", "reason": "exhausted", "retry_after_seconds": 60 }
    assert classify_refusal( quota, census )[ 1 ] == quota
    assert AdmissionRefusal( "m", quota ).retryable is True and AdmissionRefusal( "m", { "check": "engine_login" } ).retryable is True
    assert [ name for name, _ in records ] == [ "fleet.refused" ] * 3 and registry.rows == {}


def test_a_refused_settings_file_refuses_the_spawn_with_the_check_configuration( tmp_path ):
    registry, records, write_record = make( tmp_path )
    error = ConfigurationError( "kernel fleet size cap", "not a positive whole number" )
    with pytest.raises( AdmissionRefusal ) as refused:
        run( registry.admit_spawn( [ request() ], FakeReader( error=error ), "operator", write_record ) )
    assert refused.value.detail == { "check": "configuration", "key": "kernel fleet size cap", "reason": "not a positive whole number" }
    assert records[ 0 ][ 0 ] == "fleet.refused" and records[ 0 ][ 1 ][ "size_cap" ] is None and registry.rows == {}


def test_closed_rows_do_not_count_and_hibernated_ones_do( tmp_path ):
    registry, records, write_record = make( tmp_path )
    first  = run( registry.admit_spawn( [ request( role="manager" ), request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    with pytest.raises( AdmissionRefusal ): run( registry.admit_spawn( [ request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    registry.update_row( first[ 1 ].persona_id, { "state": "hibernated" } )
    with pytest.raises( AdmissionRefusal ): run( registry.admit_spawn( [ request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    registry.update_row( first[ 1 ].persona_id, { "state": "closed" } )
    run( registry.admit_spawn( [ request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    assert registry.count_census() == ( 2, 1 )


def test_two_concurrent_batches_cannot_both_fit_into_the_same_room( tmp_path ):
    registry, records, write_record = make( tmp_path )
    reader = FakeReader( size_cap=2, batch_cap=2 )
    async def go():
        return await asyncio.gather( registry.admit_spawn( [ request(), request() ], reader, "one", write_record ),
                                     registry.admit_spawn( [ request(), request() ], reader, "two", write_record ), return_exceptions=True )
    outcomes = run( go() )
    assert sorted( type( outcome ).__name__ for outcome in outcomes ) == [ "AdmissionRefusal", "list" ]
    assert len( registry.rows ) == 2 and sorted( name for name, _ in records ) == [ "fleet.admitted", "fleet.refused" ]


def test_the_contexts_of_checks_4_and_5_are_built_from_the_configuration_inside_the_lock( tmp_path ):
    registry, records, write_record = make( tmp_path )
    seen = []
    seen_requests = []
    def build( config, requests ): seen.append( ( config, registry.lock.locked() ) ); seen_requests.append( requests ); return None
    run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record, build_capacity=build, build_quota=build ) )
    assert len( seen ) == 2 and all( locked for _, locked in seen )
    assert all( requests[ 0 ][ "engine" ] == request()[ "engine" ] for requests in seen_requests )


# ---------------------------------------------------------------- the row

def test_pressure_4_the_row_holds_the_asked_for_model_and_the_reported_one( tmp_path ):
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    assert row.model == "Claude Fable 5.1 (High)" and row.reported_model is None
    registry.build_row_writer( row.persona_id )( { "reported_model": "fable-5.1-high" } )
    assert ( row.model, row.reported_model ) == ( "Claude Fable 5.1 (High)", "fable-5.1-high" )
    registry.build_row_writer( row.persona_id )( { "pressure": { "ratio": 0.5, "status": "ok", "measured_at": 1.0 } } )
    reloaded = Registry( tmp_path / "registry.json" ); reloaded.load()
    stored = reloaded.get_row( row.persona_id )
    assert ( stored.model, stored.reported_model, stored.pressure[ "status" ] ) == ( "Claude Fable 5.1 (High)", "fable-5.1-high", "ok" )


def test_the_row_of_a_failed_launch_reads_spawn_failed_with_its_reason( tmp_path ):
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    registry.update_row( row.persona_id, { "spawn": { "status": "failed", "reason": "engine_refused" }, "state": "closed" } )
    assert registry.get_row( row.persona_id ).spawn == { "status": "failed", "reason": "engine_refused" }
    for reason in SPAWN_REASONS:                                                       # each value of the closed set is accepted
        registry.update_row( row.persona_id, { "spawn": { "status": "failed", "reason": reason } } )
        assert registry.get_row( row.persona_id ).spawn[ "reason" ] == reason
    assert SPAWN_REASONS == ( "engine_refused", "engine_silent", "voice_persona_unavailable", "worktree_refused", "engine_vetting_failed" )
    for reason in ( "crashed", "", "  ", None, 7, "Engine_Refused" ):                      # and nothing else
        with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "spawn": { "status": "failed", "reason": reason } } )
    with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "spawn": { "status": "launched" } } )


def test_update_refuses_an_unknown_field_an_unknown_state_and_an_unknown_persona( tmp_path ):
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "colour": "red" } )
    with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "state": "sleeping" } )
    with pytest.raises( KeyError ): registry.update_row( "ffffffff", { "topic": "x" } )
    before = row.updated_at
    registry.update_row( row.persona_id, { "topic": "plans" } )
    assert row.topic == "plans" and row.updated_at > before


def test_the_row_carries_every_field_of_the_contract_and_no_credential():
    names = set( ROW_FIELDS )
    assert "name" not in names                                                         # computed when read, never stored (row 199, ruling 2)
    for stable in ( "last_turn_at", "persona_id", "role", "engine", "engine_version", "model", "reported_model", "project", "sender_id", "manager_id", "state", "topic",
                    "voice_persona", "host", "billing", "workspace", "log_dir", "cgroup_path", "created_at", "updated_at", "last_event_at", "idle_since",
                    "hibernated_at", "closed_at", "closed_reason", "harvested_at", "harvested_by", "pressure", "memory", "capped", "owed", "hold", "stalled",
                    "pokes_this_episode", "crash_looping", "crash_count", "crashed_at", "resume_reason", "settings", "client_api", "upgrade_pending",
                    "spawn", "dismiss", "open_call", "process_id", "conversation_id", "turn_count", "kit_commit", "mandates_sha256", "stopped_at",
                    "stopped_in_turn", "interrupted_block" ):
        assert stable in names, stable
    assert not [ name for name in names if "key" in name or "token" in name or "password" in name ]
    assert PersonaRow( "a", "r", "agy", "m", "p", "s", "/w" ).settings is not PersonaRow( "a", "r", "agy", "m", "p", "s", "/w" ).settings


def test_minted_ids_are_eight_lowercase_hex_and_unique( tmp_path ):
    registry, records, write_record = make( tmp_path )
    rows = run( registry.admit_spawn( [ request() for _ in range( 5 ) ], FakeReader(), "operator", write_record ) )
    ids  = [ row.persona_id for row in rows ]
    assert len( set( ids ) ) == 5 and all( len( item ) == 8 and item == item.lower() and int( item, 16 ) >= 0 for item in ids )


def test_list_rows_filters_by_manager_and_subtree( tmp_path ):
    registry, records, write_record = make( tmp_path )
    boss = run( registry.admit_spawn( [ request( role="chief_of_staff" ) ], FakeReader(), "operator", write_record ) )[ 0 ]
    mid  = run( registry.admit_spawn( [ request( role="manager", manager_id=boss.persona_id ) ], FakeReader(), "operator", write_record ) )[ 0 ]
    leaf = run( registry.admit_spawn( [ request( manager_id=mid.persona_id ) ], FakeReader(), "operator", write_record ) )[ 0 ]
    assert [ row.persona_id for row in registry.list_rows() ] == [ boss.persona_id, mid.persona_id, leaf.persona_id ]
    assert [ row.persona_id for row in registry.list_rows( manager_id=boss.persona_id ) ] == [ mid.persona_id ]
    assert [ row.persona_id for row in registry.list_rows( manager_id=boss.persona_id, subtree=True ) ] == [ mid.persona_id, leaf.persona_id ]


# ---------------------------------------------------------------- the file

def test_load_of_an_absent_file_is_an_empty_registry_and_a_round_trip_keeps_every_row( tmp_path ):
    registry, records, write_record = make( tmp_path )
    assert registry.load() is None and registry.rows == {}
    rows = run( registry.admit_spawn( [ request(), request( topic="t", settings={ "a": 1 } ) ], FakeReader(), "operator", write_record ) )
    other = Registry( tmp_path / "registry.json" )
    assert other.load() is None and list( other.rows ) == [ row.persona_id for row in rows ] and other.rows == registry.rows


def test_the_write_is_atomic_and_leaves_no_temporary_file( tmp_path ):
    registry, records, write_record = make( tmp_path )
    run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )
    assert [ path.name for path in tmp_path.iterdir() ] == [ "registry.json" ]


def test_an_older_schema_is_migrated_forward_once_and_the_file_as_found_is_kept( tmp_path ):
    path = tmp_path / "registry.json"
    row  = asdict_row( "a1b2c3d4" )
    path.write_text( json.dumps( { "schema_version": 1, "rows": [ { key: value for key, value in row.items() if key != "topic" } ] } ) )
    def migrate_one( document ):
        document[ "rows" ] = [ { **item, "topic": "migrated" } for item in document[ "rows" ] ]
        return document
    registry = Registry( path, schema_version=2, migrations={ 1: migrate_one } )
    assert registry.load() == 1 and registry.get_row( "a1b2c3d4" ).topic == "migrated"
    assert json.loads( path.read_text() )[ "schema_version" ] == 2
    kept = tmp_path / "registry.json.v1"
    assert json.loads( kept.read_text() )[ "schema_version" ] == 1 and "topic" not in json.loads( kept.read_text() )[ "rows" ][ 0 ]
    again = Registry( path, schema_version=2, migrations={ 1: migrate_one } )
    assert again.load() is None                                                     # a migration runs once


def test_a_newer_schema_a_missing_migration_and_a_foreign_file_refuse_the_start( tmp_path ):
    path = tmp_path / "registry.json"
    path.write_text( json.dumps( { "schema_version": 3, "rows": [] } ) )
    with pytest.raises( RegistryError, match="newer" ): Registry( path, schema_version=2 ).load()
    path.write_text( json.dumps( { "schema_version": 1, "rows": [] } ) )
    with pytest.raises( RegistryError, match="no migration" ): Registry( path, schema_version=2 ).load()
    path.write_text( "not json" )
    with pytest.raises( RegistryError, match="not a registry" ): Registry( path ).load()
    path.write_text( json.dumps( { "schema_version": 1, "rows": [ { **asdict_row( "a1b2c3d4" ), "surprise": 1 } ] } ) )
    with pytest.raises( RegistryError, match="surprise" ): Registry( path ).load()


def asdict_row( persona_id ):
    from dataclasses import asdict
    return asdict( PersonaRow( persona_id, "implementer", "agy", "m", "p", "s", "/w" ) )


def test_a_failed_flush_leaves_no_phantom_row_and_the_next_census_is_right( tmp_path, monkeypatch ):
    registry, records, write_record = make( tmp_path )
    def refuse_to_write(): raise OSError( "disk full" )
    monkeypatch.setattr( registry, "flush", refuse_to_write )
    with pytest.raises( OSError ): run( registry.admit_spawn( [ request(), request() ], FakeReader(), "operator", write_record ) )
    assert registry.rows == {} and records == [] and registry.count_census() == ( 0, 0 )
    monkeypatch.undo()
    run( registry.admit_spawn( [ request() ], FakeReader( size_cap=1 ), "operator", write_record ) )               # the room the failed batch would have taken is free
    assert registry.count_census() == ( 1, 0 ) and records[ -1 ][ 0 ] == "fleet.admitted" and records[ -1 ][ 1 ][ "live" ] == 0


def test_a_failed_flush_in_update_row_puts_every_field_back( tmp_path, monkeypatch ):
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    updated = row.updated_at
    def refuse_to_write(): raise OSError( "disk full" )
    monkeypatch.setattr( registry, "flush", refuse_to_write )
    with pytest.raises( OSError ): registry.update_row( row.persona_id, { "state": "idle", "topic": "plans" } )
    assert ( row.state, row.topic, row.updated_at ) == ( "provisioning", None, updated )


def test_a_row_a_migration_left_without_a_required_field_is_a_registry_error( tmp_path ):
    path = tmp_path / "registry.json"
    path.write_text( json.dumps( { "schema_version": 1, "rows": [ { "persona_id": "a1b2c3d4" } ] } ) )
    with pytest.raises( RegistryError, match="cannot be read" ): Registry( path ).load()


def test_the_lapsed_sign_in_refusal_has_its_own_sentence_and_the_quota_one_names_its_pool():
    census = { "requested": 1, "live": 0, "managers": 0, "size_cap": 14, "batch_cap": 5, "skeleton_crew": False }
    message, detail = classify_refusal( { "check": "engine_login", "reason": "login_lapsed", "retry_after_seconds": None }, census )
    assert message == "The engine's sign-in has lapsed, so nothing is admitted until a person signs in again." and detail[ "check" ] == "engine_login"
    message, _ = classify_refusal( { "check": "engine_quota", "pool": "third_party", "reason": "low" }, census )
    assert message == "The third_party allowance is low, so the spawn is refused."
