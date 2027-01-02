"""
Tests for registry rows, file persistence, migration, locking, and spawn admission.
"""
import asyncio
import json
from dataclasses import dataclass

import pytest

from uhw_kernel.config.configuration_reread import AdmissionSettings
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.registry import ( MIGRATIONS, ROW_FIELDS, SCHEMA_PINS, SCHEMA_VERSION, digest_fields, find_schema_pin_fault, SPAWN_REASONS, AdmissionRefusal, PersonaRow, Registry, RegistryError, classify_refusal )


@dataclass
class FakeConfiguration:
    """
    Test double configuration holding admission settings for registry tests.
    """
    settings : AdmissionSettings


class FakeReader:
    """
    Test double for a configuration reader returning fixed admission settings.

    Builds a FakeConfiguration from the supplied admission limits. Calling get_current raises the configured error when set, otherwise returns the stored configuration.
    """
    def __init__( self, size_cap=14, batch_cap=5, skeleton_crew=False, error=None ):
        """
        Initialize the test double with admission settings and an optional error.

        Ensures:
            - `self.error` holds the provided error value.
            - `self.configuration` wraps an `AdmissionSettings` instance with the given limits.

        Raises:
            - nothing
        """
        self.error = error
        self.configuration = FakeConfiguration( AdmissionSettings( size_cap, 30, batch_cap, skeleton_crew, 0.1, 1 ) )
    def get_current( self ):
        """
        Return the stored configuration or raise the configured error.

        Ensures:
            - returns self.configuration when self.error is None.

        Raises:
            - self.error when it is not None.
        """
        if self.error is not None: raise self.error
        return self.configuration


class FakeClock:
    """
    Deterministic clock stub for tests.

    Starts at 1000.0 and increments `now` by 1 on each `time()` call.
    """
    def __init__( self ):
        """
        Initialize the instance with a default timestamp.

        Ensures:
            - self.now is set to 1000.0

        Raises:
            - nothing
        """
        self.now = 1000.0
    def time( self ):
        """
        Increment self.now by one and return the updated value.

        Ensures:
            - `self.now` is incremented by 1.
            - Returns the new value of `self.now`.

        Raises:
            - nothing
        """
        self.now += 1; return self.now


def request( role="implementer", model="Claude Fable 5.1 (High)", **extra ):
    """
    Build a default registry request dictionary for tests.

    Ensures:
        - Returns a dictionary containing default role, engine, model, project, sender_id, and workspace fields.
        - Applies any extra keyword arguments on top of the default fields.

    Raises:
        - nothing
    """
    return { "role": role, "engine": "agy", "model": model, "project": "uhw", "sender_id": "agy.cli@uhw.deepily.ai", "workspace": "/w", **extra }


def run( coroutine ):
    """
    Execute a coroutine in a new event loop and return its result.

    Requires:
        - `coroutine` is an awaitable coroutine object.
        - No asyncio event loop is currently running in this thread.

    Ensures:
        - Runs `coroutine` to completion via `asyncio.run` and returns its result.

    Raises:
        - RuntimeError when called while an event loop is already running in this thread.
        - Any exception raised by `coroutine` propagates to the caller.
    """
    return asyncio.run( coroutine )


def make( tmp_path, **kwargs ):
    """
    Build a test Registry with a fake clock and an in-memory event recorder.

    Requires:
        - tmp_path is a Path supporting the / operator.

    Ensures:
        - Returns a tuple of (registry, records, emit).
        - registry uses tmp_path / "registry.json" with FakeClock and kwargs.
        - Calling emit(name, fields) appends (name, fields) to records.

    Raises:
        - nothing
    """
    records = []
    return Registry( tmp_path / "registry.json", clock=FakeClock(), **kwargs ), records, lambda name, fields: records.append( ( name, fields ) )


# ---------------------------------------------------------------- Registry-admission-1

def test_registry_admission_1_an_admitted_spawn_leaves_a_provisioning_row_and_a_fleet_admitted_record( tmp_path ):
    """
    Verify that admitting a spawn creates a provisioning row and a fleet.admitted record.

    Requires:
        - `tmp_path` is a writable directory provided by pytest.

    Ensures:
        - Asserts `admit_spawn` returns one row in the provisioning state with an 8-character hex `persona_id`.
        - Asserts the row is stored in the registry and flushed to `registry.json`.
        - Asserts a `fleet.admitted` record is written with the expected admission payload.

    Raises:
        - AssertionError when any admission, persistence, or record check fails.
    """
    registry, records, write_record = make( tmp_path )
    rows = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )
    assert len( rows ) == 1 and rows[ 0 ].state == "provisioning" and rows[ 0 ].spawn == { "status": "provisioning" }
    assert len( rows[ 0 ].persona_id ) == 8 and int( rows[ 0 ].persona_id, 16 ) >= 0 and registry.get_row( rows[ 0 ].persona_id ) is rows[ 0 ]
    assert records == [ ( "fleet.admitted", { "requested": 1, "live": 0, "managers": 0, "size_cap": 14, "batch_cap": 5, "skeleton_crew": False, "actor": "operator" } ) ]
    assert json.loads( ( tmp_path / "registry.json" ).read_text() )[ "rows" ][ 0 ][ "persona_id" ] == rows[ 0 ].persona_id        # flushed


def test_registry_admission_1_a_refused_spawn_leaves_no_row_and_a_fleet_refused_record( tmp_path ):
    """
    Verify that a fleet-cap refusal leaves no registry state and logs one refusal record.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - AdmissionRefusal is raised with fleet_cap details when requested spawns exceed size_cap.
        - Registry rows remain empty and registry.json is not created.
        - One fleet.refused record is written with the refusal details and actor.

    Raises:
        - AssertionError when an assertion fails.
    """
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
    """
    Verify that each admission refusal check reports its own check word and retryability.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - skeleton_crew, batch_cap, and fleet_cap refusals are non-retryable and emit fleet.refused records.
        - classify_refusal maps host capacity messages and preserves engine_quota detail dictionaries.
        - engine_quota and engine_login refusals are marked retryable and registry rows stay empty.

    Raises:
        - AssertionError when any check word, retryable flag, record list, or registry state mismatches.
    """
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
    """
    Verify spawn admission refuses with a configuration check when settings fail.

    Requires:
        - `tmp_path` is a temporary directory path provided by pytest.

    Ensures:
        - `AdmissionRefusal` detail carries the configuration check, key, and reason.
        - A `fleet.refused` record is written with `size_cap` set to `None`.
        - `registry.rows` remains empty.

    Raises:
        - AssertionError when any expected refusal detail, record, or registry state fails.
    """
    registry, records, write_record = make( tmp_path )
    error = ConfigurationError( "kernel fleet size cap", "not a positive whole number" )
    with pytest.raises( AdmissionRefusal ) as refused:
        run( registry.admit_spawn( [ request() ], FakeReader( error=error ), "operator", write_record ) )
    assert refused.value.detail == { "check": "configuration", "key": "kernel fleet size cap", "reason": "not a positive whole number" }
    assert records[ 0 ][ 0 ] == "fleet.refused" and records[ 0 ][ 1 ][ "size_cap" ] is None and registry.rows == {}


def test_closed_rows_do_not_count_and_hibernated_ones_do( tmp_path ):
    """
    Verify that hibernated rows count toward the size cap while closed rows do not.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Admission is refused when active and hibernated rows fill the size cap.
        - Admission succeeds after a row is closed and the final census is (2, 1).

    Raises:
        - nothing
    """
    registry, records, write_record = make( tmp_path )
    first  = run( registry.admit_spawn( [ request( role="manager" ), request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    with pytest.raises( AdmissionRefusal ): run( registry.admit_spawn( [ request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    registry.update_row( first[ 1 ].persona_id, { "state": "hibernated" } )
    with pytest.raises( AdmissionRefusal ): run( registry.admit_spawn( [ request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    registry.update_row( first[ 1 ].persona_id, { "state": "closed" } )
    run( registry.admit_spawn( [ request() ], FakeReader( size_cap=2 ), "operator", write_record ) )
    assert registry.count_census() == ( 2, 1 )


def test_two_concurrent_batches_cannot_both_fit_into_the_same_room( tmp_path ):
    """
    Verify concurrent spawn batches cannot both claim the same registry capacity.

    Ensures:
        - One concurrent batch succeeds with a list and the other raises AdmissionRefusal.
        - The registry holds two rows and records one fleet.admitted and one fleet.refused event.

    Raises:
        - nothing
    """
    registry, records, write_record = make( tmp_path )
    reader = FakeReader( size_cap=2, batch_cap=2 )
    async def go():
        """
        Run two concurrent `admit_spawn` calls and return their results or exceptions.

        Ensures:
            - Returns a two-element list containing each `admit_spawn` result or raised exception.

        Raises:
            - nothing
        """
        return await asyncio.gather( registry.admit_spawn( [ request(), request() ], reader, "one", write_record ),
                                     registry.admit_spawn( [ request(), request() ], reader, "two", write_record ), return_exceptions=True )
    outcomes = run( go() )
    assert sorted( type( outcome ).__name__ for outcome in outcomes ) == [ "AdmissionRefusal", "list" ]
    assert len( registry.rows ) == 2 and sorted( name for name, _ in records ) == [ "fleet.admitted", "fleet.refused" ]


def test_the_contexts_of_checks_4_and_5_are_built_from_the_configuration_inside_the_lock( tmp_path ):
    """
    Verify capacity and quota builders run while the registry lock is held.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Both build_capacity and build_quota run while registry.lock is locked.
        - Both builders receive the spawn request list with the expected engine.

    Raises:
        - AssertionError when a builder runs unlocked or receives unexpected requests.
    """
    registry, records, write_record = make( tmp_path )
    seen = []
    seen_requests = []
    def build( config, requests ):
        """
        Record build inputs and the registry lock state, then return None.

        Ensures:
            - Appends `(config, registry.lock.locked())` to `seen`.
            - Appends `requests` to `seen_requests`.
            - Returns `None`.

        Raises:
            - nothing
        """
        seen.append( ( config, registry.lock.locked() ) ); seen_requests.append( requests ); return None
    run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record, build_capacity=build, build_quota=build ) )
    assert len( seen ) == 2 and all( locked for _, locked in seen )
    assert all( requests[ 0 ][ "engine" ] == request()[ "engine" ] for requests in seen_requests )


# ---------------------------------------------------------------- the row

def test_pressure_4_the_row_holds_the_asked_for_model_and_the_reported_one( tmp_path ):
    """
    Verify that a registry row keeps both requested and reported models across reload.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Admitting a spawn sets model and leaves reported_model as None.
        - Writing reported_model and pressure updates the row without overwriting model.
        - Reloading the registry preserves model, reported_model, and pressure status.

    Raises:
        - AssertionError when any row field does not match the expected value.
    """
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
    """
    Verify failed spawn updates record accepted reasons and reject invalid values.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Each of the eight allowed failure reasons is accepted and stored on the row.
        - Unknown reasons, wrong casing, non-string values, and disallowed spawn statuses raise `ValueError`.

    Raises:
        - AssertionError when any spawn status or reason assertion fails.
    """
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    registry.update_row( row.persona_id, { "spawn": { "status": "failed", "reason": "engine_refused" }, "state": "closed" } )
    assert registry.get_row( row.persona_id ).spawn == { "status": "failed", "reason": "engine_refused" }
    for reason in SPAWN_REASONS:                                                       # each value of the closed set is accepted
        registry.update_row( row.persona_id, { "spawn": { "status": "failed", "reason": reason } } )
        assert registry.get_row( row.persona_id ).spawn[ "reason" ] == reason
    assert SPAWN_REASONS == ( "engine_refused", "engine_silent", "voice_persona_unavailable", "worktree_refused", "engine_vetting_failed", "box_refused", "hook_check_failed", "configuration", "protected_folder_refused", "dismissed" )
    for reason in ( "crashed", "", "  ", None, 7, "Engine_Refused" ):                      # and nothing else
        with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "spawn": { "status": "failed", "reason": reason } } )
    with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "spawn": { "status": "launched" } } )


def test_a_row_stored_with_the_old_reason_word_still_loads_and_takes_a_change( tmp_path ):
    """Ensures: a row stored with the old reason word is read and takes a change."""
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    registry.update_row( row.persona_id, { "state": "closed" } )
    document = json.loads( registry.path.read_text() )
    document[ "rows" ][ 0 ][ "spawn" ] = { "status": "failed", "reason": "rendered_place_refused" }
    registry.path.write_text( json.dumps( document ) )
    again = Registry( registry.path )
    again.load()
    again.update_row( row.persona_id, { "closed_reason": "read again" } )
    assert again.get_row( row.persona_id ).spawn == { "status": "failed", "reason": "rendered_place_refused" }


def test_update_refuses_an_unknown_field_an_unknown_state_and_an_unknown_persona( tmp_path ):
    """
    Verify that update_row rejects invalid inputs and applies valid updates.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Unknown fields and unknown states raise ValueError.
        - An unknown persona ID raises KeyError.
        - A valid topic update changes the row topic and advances updated_at.

    Raises:
        - AssertionError when any validation or update check fails.
    """
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "colour": "red" } )
    with pytest.raises( ValueError ): registry.update_row( row.persona_id, { "state": "sleeping" } )
    with pytest.raises( KeyError ): registry.update_row( "ffffffff", { "topic": "x" } )
    before = row.updated_at
    registry.update_row( row.persona_id, { "topic": "plans" } )
    assert row.topic == "plans" and row.updated_at > before


def test_the_row_carries_every_field_of_the_contract_and_no_credential():
    """
    Verify PersonaRow field membership, credential exclusion, and settings isolation.

    Checks that the stored schema excludes the computed name field and any credential-like names. Also confirms each PersonaRow instance receives a distinct settings object.

    Ensures:
        - All required contract fields are present in the row field set.
        - The name field and any key, token, or password fields are absent.
        - Separate PersonaRow instances do not share the same settings object.

    Raises:
        - AssertionError when any schema or isolation check fails.
    """
    names = set( ROW_FIELDS )
    assert "name" not in names                                                         # computed when read, never stored (row 199, ruling 2)
    for stable in ( "last_turn_at", "persona_id", "role", "engine", "engine_version", "model", "reported_model", "project", "sender_id", "manager_id", "state", "topic",
                    "voice_persona", "host", "billing", "workspace", "log_dir", "cgroup_path", "created_at", "updated_at", "last_event_at", "idle_since",
                    "hibernated_at", "closed_at", "closed_reason", "harvested_at", "harvested_by", "pressure", "memory", "capped", "owed", "hold", "stalled",
                    "pokes_this_episode", "crash_looping", "crash_count", "crashed_at", "resume_reason", "settings", "client_api", "upgrade_pending",
                    "spawn", "dismiss", "open_call", "process_id", "conversation_id", "turn_count", "planning_is_prompting_commit", "mandates_sha256", "stopped_at",
                    "stopped_in_turn", "interrupted_block" ):
        assert stable in names, stable
    assert not [ name for name in names if "key" in name or "token" in name or "password" in name ]
    assert PersonaRow( "a", "r", "agy", "m", "p", "s", "/w" ).settings is not PersonaRow( "a", "r", "agy", "m", "p", "s", "/w" ).settings


def test_minted_ids_are_eight_lowercase_hex_and_unique( tmp_path ):
    """
    Verify minted persona IDs are unique eight-character lowercase hexadecimal strings.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Five admitted spawn requests receive distinct eight-character lowercase hexadecimal persona IDs.

    Raises:
        - AssertionError when minted IDs are not unique or fail the format check.
    """
    registry, records, write_record = make( tmp_path )
    rows = run( registry.admit_spawn( [ request() for _ in range( 5 ) ], FakeReader(), "operator", write_record ) )
    ids  = [ row.persona_id for row in rows ]
    assert len( set( ids ) ) == 5 and all( len( item ) == 8 and item == item.lower() and int( item, 16 ) >= 0 for item in ids )


def test_list_rows_filters_by_manager_and_subtree( tmp_path ):
    """
    Verify `list_rows` filters personas by direct manager or full reporting subtree.

    Ensures:
        - Unfiltered `list_rows` returns all three personas in the hierarchy.
        - Filtering by `manager_id` returns only direct reports.
        - Filtering by `manager_id` with `subtree=True` returns all descendants.

    Raises:
        - nothing
    """
    registry, records, write_record = make( tmp_path )
    boss = run( registry.admit_spawn( [ request( role="chief_of_staff" ) ], FakeReader(), "operator", write_record ) )[ 0 ]
    mid  = run( registry.admit_spawn( [ request( role="manager", manager_id=boss.persona_id ) ], FakeReader(), "operator", write_record ) )[ 0 ]
    leaf = run( registry.admit_spawn( [ request( manager_id=mid.persona_id ) ], FakeReader(), "operator", write_record ) )[ 0 ]
    assert [ row.persona_id for row in registry.list_rows() ] == [ boss.persona_id, mid.persona_id, leaf.persona_id ]
    assert [ row.persona_id for row in registry.list_rows( manager_id=boss.persona_id ) ] == [ mid.persona_id ]
    assert [ row.persona_id for row in registry.list_rows( manager_id=boss.persona_id, subtree=True ) ] == [ mid.persona_id, leaf.persona_id ]


# ---------------------------------------------------------------- the file

def test_load_of_an_absent_file_is_an_empty_registry_and_a_round_trip_keeps_every_row( tmp_path ):
    """
    Verify absent registry loads as empty and a disk round-trip preserves all rows.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Loading an absent registry file leaves rows empty.
        - Reloading registry.json into a new Registry preserves row order and contents.

    Raises:
        - AssertionError when any load or round-trip assertion fails.
    """
    registry, records, write_record = make( tmp_path )
    assert registry.load() is None and registry.rows == {}
    rows = run( registry.admit_spawn( [ request(), request( topic="t", settings={ "a": 1 } ) ], FakeReader(), "operator", write_record ) )
    other = Registry( tmp_path / "registry.json" )
    assert other.load() is None and list( other.rows ) == [ row.persona_id for row in rows ] and other.rows == registry.rows


def test_the_write_is_atomic_and_leaves_no_temporary_file( tmp_path ):
    """
    Verify that admitting a spawn leaves only registry.json in the temporary directory.

    Requires:
        - tmp_path is an empty temporary directory.

    Ensures:
        - Only registry.json exists in tmp_path after admitting a spawn.

    Raises:
        - AssertionError when tmp_path contains any files other than registry.json.
    """
    registry, records, write_record = make( tmp_path )
    run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )
    assert [ path.name for path in tmp_path.iterdir() ] == [ "registry.json" ]


def test_an_older_schema_is_migrated_forward_once_and_the_file_as_found_is_kept( tmp_path ):
    """
    Verify that loading an older registry migrates it once and keeps the original file.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Loading a v1 registry migrates it to v2 and returns 1.
        - The original v1 file is preserved as registry.json.v1.
        - A second load returns None without re-running the migration.

    Raises:
        - nothing
    """
    path = tmp_path / "registry.json"
    row  = asdict_row( "a1b2c3d4" )
    path.write_text( json.dumps( { "schema_version": 1, "rows": [ { key: value for key, value in row.items() if key != "topic" } ] } ) )
    def migrate_one( document ):
        """
        Set each row's topic to "migrated" in place and return the document.

        Requires:
            - document is a dictionary with a "rows" iterable of dictionaries.

        Ensures:
            - document["rows"] is replaced with copies of each item having "topic" set to "migrated".
            - Returns the mutated document.

        Raises:
            - KeyError when "rows" is missing from document.
        """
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
    """
    Verify Registry.load rejects incompatible schemas, invalid JSON, and unknown row fields.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - Registry.load raises RegistryError for a newer schema version.
        - Registry.load raises RegistryError when no migration path exists.
        - Registry.load raises RegistryError for non-JSON content and unexpected row keys.

    Raises:
        - nothing
    """
    path = tmp_path / "registry.json"
    path.write_text( json.dumps( { "schema_version": 3, "rows": [] } ) )
    with pytest.raises( RegistryError, match="newer" ): Registry( path, schema_version=2 ).load()
    path.write_text( json.dumps( { "schema_version": 1, "rows": [] } ) )
    with pytest.raises( RegistryError, match="no migration" ): Registry( path, schema_version=2, migrations={} ).load()
    path.write_text( "not json" )
    with pytest.raises( RegistryError, match="not a registry" ): Registry( path ).load()
    path.write_text( json.dumps( { "schema_version": SCHEMA_VERSION, "rows": [ { **asdict_row( "a1b2c3d4" ), "surprise": 1 } ] } ) )
    with pytest.raises( RegistryError, match="surprise" ): Registry( path ).load()


def asdict_row( persona_id ):
    """
    Build a dictionary representation of a fixture PersonaRow for the given persona ID.

    Requires:
        - persona_id is a valid identifier accepted by PersonaRow.

    Ensures:
        - returns a dict with fixed fixture values for the remaining PersonaRow fields.

    Raises:
        - nothing
    """
    from dataclasses import asdict
    return asdict( PersonaRow( persona_id, "implementer", "agy", "m", "p", "s", "/w" ) )


def test_a_failed_flush_leaves_no_phantom_row_and_the_next_census_is_right( tmp_path, monkeypatch ):
    """
    Verify that a failed flush rolls back admission and preserves census accuracy.

    Ensures:
        - Asserts a failed flush leaves registry rows, records, and census empty.
        - Asserts a subsequent admission under a size cap of one succeeds and updates the census.

    Raises:
        - nothing
    """
    registry, records, write_record = make( tmp_path )
    def refuse_to_write():
        """
        Raise an OSError simulating a full disk.

        Raises:
            - OSError whenever called, with message "disk full".
        """
        raise OSError( "disk full" )
    monkeypatch.setattr( registry, "flush", refuse_to_write )
    with pytest.raises( OSError ): run( registry.admit_spawn( [ request(), request() ], FakeReader(), "operator", write_record ) )
    assert registry.rows == {} and records == [] and registry.count_census() == ( 0, 0 )
    monkeypatch.undo()
    run( registry.admit_spawn( [ request() ], FakeReader( size_cap=1 ), "operator", write_record ) )               # the room the failed batch would have taken is free
    assert registry.count_census() == ( 1, 0 ) and records[ -1 ][ 0 ] == "fleet.admitted" and records[ -1 ][ 1 ][ "live" ] == 0


def test_a_failed_flush_in_update_row_puts_every_field_back( tmp_path, monkeypatch ):
    """
    Verify that a failed flush during update_row restores every modified row field.

    Monkeypatches registry.flush to raise OSError and checks that state, topic, and updated_at revert to their prior values.

    Ensures:
        - update_row propagates the OSError raised by registry.flush.
        - row.state, row.topic, and row.updated_at remain at their pre-update values.

    Raises:
        - nothing
    """
    registry, records, write_record = make( tmp_path )
    row = run( registry.admit_spawn( [ request() ], FakeReader(), "operator", write_record ) )[ 0 ]
    updated = row.updated_at
    def refuse_to_write():
        """
        Raise OSError with a "disk full" message.

        Raises:
            - OSError on every call with the message "disk full".
        """
        raise OSError( "disk full" )
    monkeypatch.setattr( registry, "flush", refuse_to_write )
    with pytest.raises( OSError ): registry.update_row( row.persona_id, { "state": "idle", "topic": "plans" } )
    assert ( row.state, row.topic, row.updated_at ) == ( "provisioning", None, updated )


def test_a_row_a_migration_left_without_a_required_field_is_a_registry_error( tmp_path ):
    """
    Verify loading a registry row missing a required field raises RegistryError.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Registry.load() raises RegistryError matching "cannot be read" for the incomplete row.

    Raises:
        - nothing
    """
    path = tmp_path / "registry.json"
    path.write_text( json.dumps( { "schema_version": SCHEMA_VERSION, "rows": [ { "persona_id": "a1b2c3d4" } ] } ) )
    with pytest.raises( RegistryError, match="cannot be read" ): Registry( path ).load()


def test_the_lapsed_sign_in_refusal_has_its_own_sentence_and_the_quota_one_names_its_pool():
    """
    Verify refusal messages for lapsed engine sign-in and low third-party quota.

    Ensures:
        - `classify_refusal` returns the lapsed sign-in sentence and `engine_login` check detail.
        - `classify_refusal` names the `third_party` pool in the low-quota refusal message.

    Raises:
        - AssertionError when `classify_refusal` returns an unexpected message or check detail.
    """
    census = { "requested": 1, "live": 0, "managers": 0, "size_cap": 14, "batch_cap": 5, "skeleton_crew": False }
    message, detail = classify_refusal( { "check": "engine_login", "reason": "login_lapsed", "retry_after_seconds": None }, census )
    assert message == "The engine's sign-in has lapsed, so nothing is admitted until a person signs in again." and detail[ "check" ] == "engine_login"
    message, _ = classify_refusal( { "check": "engine_quota", "pool": "third_party", "reason": "low" }, census )
    assert message == "The third_party allowance is low, so the spawn is refused."


def test_a_schema_1_file_migrates_to_the_memento_verifys_two_fields_and_is_kept( tmp_path ):
    """
    Verify the kernel's own migration from schema 1, the plan's detail 12.

    A row as schema 1 stored it gains `due_since` and `due_told_at`.

    Ensures:
        - `Registry.load()` with the kernel's own migrations returns 1 and the file is rewritten at `SCHEMA_VERSION`, 7, through every step
        - the row reads both fields as None and the file as found is kept as `registry.json.v1`

    Raises:
        - AssertionError when the migration does not run or loses the row
    """
    path = tmp_path / "registry.json"
    row  = { key: value for key, value in asdict_row( "a1b2c3d4" ).items() if key not in ( "due_since", "due_told_at" ) }
    path.write_text( json.dumps( { "schema_version": 1, "rows": [ row ] } ) )
    registry = Registry( path )
    assert SCHEMA_VERSION == 7 and registry.load() == 1
    assert registry.get_row( "a1b2c3d4" ).due_since is None and registry.get_row( "a1b2c3d4" ).due_told_at is None
    assert json.loads( path.read_text() )[ "schema_version" ] == 7 and ( tmp_path / "registry.json.v1" ).exists()


def test_a_schema_2_file_migrates_with_no_idle_card_owed( tmp_path ):
    """
    Verify the migration from schema 2 owes no card for an earlier conversation.

    Ensures:
        - a row as schema 2 stored it gains `idle_card_due` False and the file as found is kept as `registry.json.v2`

    Raises:
        - AssertionError when the migration does not run
    """
    path = tmp_path / "registry.json"
    row  = { key: value for key, value in asdict_row( "a1b2c3d4" ).items() if key != "idle_card_due" }
    path.write_text( json.dumps( { "schema_version": 2, "rows": [ row ] } ) )
    registry = Registry( path )
    assert registry.load() == 2 and registry.get_row( "a1b2c3d4" ).idle_card_due is False
    assert json.loads( path.read_text() )[ "schema_version" ] == 7 and ( tmp_path / "registry.json.v2" ).exists()


def test_a_schema_3_row_gains_the_three_fields_of_a_held_persona():
    """
    Verify the migration from schema 3 adds the held persona's fields.

    Ensures:
        - a row without them gains each as None, and a value already there is kept

    Raises:
        - AssertionError when the migration does not add them
    """
    bare, held = { "persona_id": "a1b2c3d4" }, { "persona_id": "b1b2c3d4", "blocked_pool": "p" }
    document = MIGRATIONS[ 3 ]( { "schema_version": 3, "rows": [ bare, held ] } )
    assert [ ( row[ "blocked_pool" ], row[ "blocked_until" ], row[ "blocked_since" ] ) for row in document[ "rows" ] ] == [ ( None, None, None ), ( "p", None, None ) ]


def test_a_schema_5_row_gains_trial_false_and_keeps_every_other_field():
    """
    Verify the step from schema 5 to 6, and the field's default.

    Ensures:
        - `MIGRATIONS[ 5 ]` sets `trial` False on every row and changes nothing else
        - a row made with no `trial` has it False
    """
    bare = { key: value for key, value in asdict_row( "a1b2c3d4" ).items() if key != "trial" }
    document = MIGRATIONS[ 5 ]( { "schema_version": 5, "rows": [ dict( bare ), dict( bare, persona_id="b2c3d4e5" ) ] } )
    assert all( row[ "trial" ] is False for row in document[ "rows" ] )
    assert [ { key: value for key, value in row.items() if key != "trial" } for row in document[ "rows" ] ] == [ bare, dict( bare, persona_id="b2c3d4e5" ) ]
    assert PersonaRow( "a1b2c3d4", "implementer", "agy", "m", "p", "s", "/w" ).trial is False


def test_the_schema_is_pinned_at_six_and_schema_five_keeps_its_pin():
    """
    Verify schema 6's pin and migration, and that schema 5 keeps its pin.

    Ensures:
        - `find_schema_pin_fault` finds none for schema 6 and a fault for a pin that does not fit the fields
        - the digest of the stored fields without `trial` is the pin released as schema 5
    """
    assert SCHEMA_VERSION == 7 and 5 in MIGRATIONS and "trial" in ROW_FIELDS
    assert find_schema_pin_fault( 7, ROW_FIELDS, SCHEMA_PINS, set( MIGRATIONS ) ) is None
    assert find_schema_pin_fault( 7, ROW_FIELDS, { **SCHEMA_PINS, 7: "0" * 16 }, set( MIGRATIONS ) ) is not None
    assert SCHEMA_PINS[ 5 ] == digest_fields( [ "kit_commit" if name == "planning_is_prompting_commit" else name for name in ROW_FIELDS if name != "trial" ] )


def test_a_registry_of_schema_six_renames_the_commit_and_loads( tmp_path ):
    """
    Verify the step from schema 6 to 7 on a registry on disk.

    Ensures:
        - `kit_commit`'s value is held as `planning_is_prompting_commit`, the file is rewritten at 7 and the old one kept
    """
    row = asdict_row( "a1b2c3d4" )
    del row[ "planning_is_prompting_commit" ]
    path = tmp_path / "registry.json"
    path.write_text( json.dumps( { "schema_version": 6, "rows": [ dict( row, kit_commit="abc" ) ] } ) )
    registry = Registry( path )
    registry.load()
    written = json.loads( path.read_text() )
    assert written[ "schema_version" ] == 7 and "kit_commit" not in written[ "rows" ][ 0 ]
    assert registry.get_row( "a1b2c3d4" ).planning_is_prompting_commit == "abc" and ( tmp_path / "registry.json.v6" ).exists()


def test_a_flush_whose_rename_fails_leaves_no_temporary_file( tmp_path, monkeypatch ):
    """
    Verify a failed flush leaves the folder as it was, and a written registry has mode 0600.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - The written file's mode is 0600.
        - A flush whose rename fails raises `OSError`, keeps the old file and leaves nothing beside it.

    Raises:
        - AssertionError when a file is left behind or the mode differs.
    """
    registry, _, _ = make( tmp_path )
    registry.flush()
    before = ( tmp_path / "registry.json" ).read_bytes()
    assert ( tmp_path / "registry.json" ).stat().st_mode & 0o777 == 0o600

    def refuse_rename( *arguments, **keywords ):
        """Raise as a rename the host refuses."""
        raise OSError( "refused" )
    monkeypatch.setattr( "os.replace", refuse_rename )
    with pytest.raises( OSError ): registry.flush()
    assert [ entry.name for entry in tmp_path.iterdir() ] == [ "registry.json" ]
    assert ( tmp_path / "registry.json" ).read_bytes() == before
