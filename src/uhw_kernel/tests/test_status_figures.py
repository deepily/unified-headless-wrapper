"""
The figures of `/status` after a start, Contract-7's second half on the fakes.

A start runs through `main` on a fake Lupin, with the kernel's own `prepare_service` as its prepare step on a planted registry.
The fields it writes into `kernel.started` are handed to `build_services`, whose `describe_status` is what `GET /status` serves.
Two start figures cannot be planted on the live run: `start.crash_looping` and `start.schema_migrated_from`. They are proved here.
So are the job table's `last_status` words `failed` and `running`, the sockets' count, and the reading of systemd-oomd.
"""
import asyncio
import copy
import json
import subprocess
import threading
import types
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel.__main__ import main, read_host_oomd
from uhw_kernel.capacity import OOMD_ACTIVE_COMMAND, OOMD_PRESSURE_COMMAND, build_oomd_reading
from uhw_kernel.job_table import JobTable
from uhw_kernel.jobs import Every, Job, Scheduler
from uhw_kernel.kernel_service import LATER_MEMORY_FIELDS, build_services, prepare_service
from uhw_kernel.persona_host import PersonaHost
from uhw_kernel.persona_socket import PersonaSockets
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.contract_7_status import check_status_after_restart
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_check_arguments, build_start_root
from uhw_kernel.tests.test_kernel_service import build_fields, build_state, build_store
from uhw_kernel.tests.test_start import build_account_arguments

ZONE = ZoneInfo( "America/New_York" )
OOMD = { "active": True, "user_service_pressure": "kill" }


def build_stand_in_host( count_sockets=None ):
    """
    Build the host `build_services` reads, with only the sockets' count behind it.

    Ensures:
        - returns a namespace holding every attribute `build_services` takes from the host; `count_sockets()` answers `count_sockets`
          or `{ connected: 0, total: 0 }`

    Raises:
        - nothing
    """
    unused = lambda *arguments, **options: None
    counts = count_sockets or { "connected": 0, "total": 0 }
    return types.SimpleNamespace( sessions={}, use_scope=False, read_settings=lambda: {}, find_owed_reader=lambda: None, write_persona_record=unused, resolve_requests=unused,
                                  provision=unused, begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused, is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None, deliver=unused,
                                  build_capacity=unused, build_quota=unused, count_sockets=lambda: dict( counts ) )


def start_on( tmp_path, plant ):
    """
    Start a kernel through `main` on a fake Lupin after `plant( kernel_directory )`.

    `prepare_service` is the start's prepare step.

    Ensures:
        - returns ( the data of the one `kernel.started`, the `/status` figures `build_services` describes from the fields written )

    Raises:
        - AssertionError when the start does not exit 0 or does not write one `kernel.started`
    """
    with FakeLupin() as lupin:
        root      = build_start_root( tmp_path, lupin.url )
        directory = Path( root[ "home" ] ) / ".lupin" / "kernel"
        directory.mkdir( mode=0o700, parents=True, exist_ok=True )
        plant( directory )
        kept      = {}
        def prepare( state, home ):
            """Ensures: the kernel's own preparation, its context kept; returns its later fields."""
            store, _          = build_store()
            kept[ "context" ] = prepare_service( state, home, store=store )
            return kept[ "context" ].later_fields
        def serve( state, fields ):
            """Ensures: the state and the fields written kept for the test."""
            kept[ "state" ], kept[ "fields" ] = state, fields
        assert main( root[ "environment" ], root[ "home" ], prepare=prepare, serve=serve, bind=lambda budget: True, read_oomd=lambda: dict( OOMD ),
                     **build_account_arguments(), **build_check_arguments() ) == 0
        lines   = [ json.loads( line ) for path in sorted( ( directory / "log" ).glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]
        started = [ line[ "data" ] for line in lines if line[ "kind" ] == "kernel.started" ]
        assert len( started ) == 1
        services = build_services( kept[ "state" ], kept[ "fields" ], kept[ "context" ], lambda kind, data: None, build_stand_in_host(), state_name="ready" )
        return started[ 0 ], services.describe_status()


def build_row( persona_id, **changes ):
    """Ensures: a hibernated implementer row with `changes` applied."""
    return PersonaRow( persona_id, "implementer", "agy", "m", "uhw", "agy.cli@uhw.deepily.ai", "/w", **{ "state": "hibernated", **changes } )


def test_a_start_on_a_crash_looping_row_writes_it_in_kernel_started_and_status_shows_it( tmp_path ):
    """
    A kernel started on a registry with one row whose `crash_looping` is true.

    Ensures:
        - `kernel.started { crash_looping: [ id ] }`, and `/status`'s `start.crash_looping` is the same list
        - the other start figures and `host.oomd`, read once at the start, are carried to `/status` as written

    Raises:
        - AssertionError when either figure is missing or differs
    """
    def plant( directory ):
        """Ensures: one crash-looping row and one that is not, on a registry of this kernel's schema."""
        registry      = Registry( directory / "registry.json" )
        registry.rows = { "c0ffee01": build_row( "c0ffee01", crash_looping=True ), "c0ffee02": build_row( "c0ffee02" ) }
        registry.flush()
    started, figures = start_on( tmp_path, plant )
    assert started[ "crash_looping" ] == [ "c0ffee01" ] and figures[ "start" ][ "crash_looping" ] == [ "c0ffee01" ]
    assert started[ "schema_migrated_from" ] is None and figures[ "start" ][ "schema_migrated_from" ] is None
    assert { key: figures[ "start" ][ key ] for key in ( "reattached", "resume_pending" ) } == { key: started[ key ] for key in ( "reattached", "resume_pending" ) }
    assert started[ "oomd" ] == OOMD and figures[ "host" ][ "oomd" ] == OOMD


def test_a_start_on_an_older_registry_names_the_old_schema_in_kernel_started_and_status( tmp_path ):
    """
    A kernel started on a registry of the schema number before `due_since` (detail 12).

    Ensures:
        - `kernel.started { schema_migrated_from: 1 }`, and `/status`'s `start.schema_migrated_from` is 1

    Raises:
        - AssertionError when either figure is missing or differs
    """
    def plant( directory ):
        """Ensures: a schema 1 registry, whose row has neither `due_since` nor `due_told_at`."""
        row = { key: value for key, value in asdict( build_row( "a1b2c3d4" ) ).items() if key not in ( "due_since", "due_told_at" ) }
        ( directory / "registry.json" ).write_text( json.dumps( { "schema_version": 1, "rows": [ row ] } ) )
    started, figures = start_on( tmp_path, plant )
    assert started[ "schema_migrated_from" ] == 1 and figures[ "start" ][ "schema_migrated_from" ] == 1


def test_status_names_every_host_memory_field_and_counts_the_sockets_through_the_host( tmp_path ):
    """
    `/status`'s `host.memory` and `sockets` as `build_services` describes them.

    Ensures:
        - the five `host.memory` fields beyond `total_bytes` are present and null until the capacity check is built
        - `sockets` is the host's `count_sockets()` at each read, not a constant

    Raises:
        - AssertionError when a field is omitted or the count is not the host's
    """
    store, _ = build_store()
    home     = str( tmp_path )
    context  = prepare_service( build_state(), home, store=store )
    state    = build_state()
    state.runtime.host_config = types.SimpleNamespace( total_bytes=1024 )
    counts   = { "connected": 1, "total": 2 }
    figures  = build_services( state, build_fields(), context, lambda kind, data: None, build_stand_in_host( counts ) ).describe_status()
    assert figures[ "host" ][ "memory" ] == { "total_bytes": 1024 } | dict.fromkeys( LATER_MEMORY_FIELDS )
    assert len( LATER_MEMORY_FIELDS ) == 5 and figures[ "sockets" ] == counts


def test_the_sockets_are_counted_connected_when_their_connection_was_accepted():
    """
    `PersonaSockets.count_sockets` counts held and connected sockets.

    Ensures:
        - `total` is the sockets held; `connected` those whose `connected_at` is set

    Raises:
        - AssertionError when either count differs
    """
    sockets = PersonaSockets( types.SimpleNamespace() )
    assert sockets.count_sockets() == { "connected": 0, "total": 0, "frame_kinds": {} }
    sockets.sockets = { "a": ( types.SimpleNamespace( connected_at=5.0, frame_kinds={ "task": 1, "answer": 2 } ), None ),
                        "b": ( types.SimpleNamespace( connected_at=None, frame_kinds={ "task": 3 } ), None ),
                        "c": ( types.SimpleNamespace( connected_at=7.0, frame_kinds={} ), None ) }
    assert sockets.count_sockets() == { "connected": 2, "total": 3, "frame_kinds": { "task": 4, "answer": 2 } }


def test_the_host_counts_no_sockets_while_it_has_none():
    """
    `PersonaHost.count_sockets` while `host.sockets` is None.

    Ensures:
        - `{ connected: 0, total: 0 }`, and the sockets' own count once they exist

    Raises:
        - AssertionError when the count differs
    """
    host = types.SimpleNamespace( sockets=None )
    assert PersonaHost.count_sockets( host ) == { "connected": 0, "total": 0, "frame_kinds": {} }
    host.sockets = types.SimpleNamespace( count_sockets=lambda: { "connected": 3, "total": 4 } )
    assert PersonaHost.count_sockets( host ) == { "connected": 3, "total": 4 }


def test_the_oomd_reading_is_null_where_an_answer_cannot_be_read():
    """
    `build_oomd_reading` of `systemctl`'s two answers.

    Ensures:
        - `active` True for `active`, False for another state word, None for an answer that is no state word or no answer
        - `user_service_pressure` the printed word on exit 0, None on a failure or an empty answer

    Raises:
        - AssertionError when a reading differs
    """
    assert build_oomd_reading( ( 0, "active\n" ), ( 0, "kill\n" ) ) == { "active": True, "user_service_pressure": "kill" }
    assert build_oomd_reading( ( 3, "inactive\n" ), ( 0, "auto\n" ) ) == { "active": False, "user_service_pressure": "auto" }
    assert build_oomd_reading( ( 4, "" ), ( 1, "kill\n" ) ) == { "active": None, "user_service_pressure": None }
    assert build_oomd_reading( None, None ) == { "active": None, "user_service_pressure": None }
    assert build_oomd_reading( ( 0, "something else" ), ( 0, "  \n" ) ) == { "active": None, "user_service_pressure": None }


def test_reading_oomd_runs_the_two_commands_and_a_command_that_cannot_run_is_null():
    """
    `read_host_oomd` runs the two `systemctl` commands and reads their answers.

    Ensures:
        - the two commands are run in that order and their answers read
        - a command that raises `OSError` or times out reads as null, never a guess

    Raises:
        - AssertionError when the commands or the readings differ
    """
    asked   = []
    answers = { tuple( OOMD_ACTIVE_COMMAND ): ( 0, "active\n" ), tuple( OOMD_PRESSURE_COMMAND ): ( 0, "kill\n" ) }
    def run( command, **options ):
        """Ensures: the planted answer of the command, recorded."""
        asked.append( command )
        code, out = answers[ tuple( command ) ]
        return types.SimpleNamespace( returncode=code, stdout=out )
    assert read_host_oomd( run ) == { "active": True, "user_service_pressure": "kill" }
    assert asked == [ OOMD_ACTIVE_COMMAND, OOMD_PRESSURE_COMMAND ]
    def refuse( command, **options ):
        """Raises: OSError for the first command, a timeout for the second."""
        if command == OOMD_ACTIVE_COMMAND: raise OSError( "no systemctl" )
        raise subprocess.TimeoutExpired( command, 10 )
    assert read_host_oomd( refuse ) == { "active": None, "user_service_pressure": None }


def build_scheduler( actions ):
    """
    Build a scheduler of three jobs, `off.job` switched off.

    Ensures:
        - each job has the action `actions` names, or one that does nothing
    """
    names = ( "first.job", "second.job", "off.job" )
    jobs  = [ Job( name, Every( 3600 ), actions.get( name, lambda now: {} ), enabled=( name != "off.job" ) ) for name in names ]
    return Scheduler( jobs )


def test_describe_jobs_includes_a_job_switched_off_and_formats_its_times_in_the_zone_it_is_given():
    """
    `Scheduler.describe_jobs( zone )` describes every job of the table.

    Ensures:
        - one row per job of the table, the job switched off included, in the table's order
        - `last_run` and `next_run` formatted in the zone given; null before a first run, `next_run` null for the job switched off; `last_status` null before a run since the start

    Raises:
        - AssertionError when a row differs
    """
    now       = datetime( 2026, 12, 7, 10, 0, 0, tzinfo=ZONE )
    scheduler = build_scheduler( {} )
    scheduler.last_run[ "off.job" ] = now - timedelta( hours=2 )
    rows      = { row[ "name" ]: row for row in scheduler.describe_jobs( ZONE ) }
    assert list( rows ) == [ "first.job", "second.job", "off.job" ]
    assert rows[ "off.job" ][ "enabled" ] is False and rows[ "off.job" ][ "last_run" ] == "2026-12-07T08:00:00-05:00"
    assert rows[ "off.job" ][ "next_run" ] is None and rows[ "off.job" ][ "last_status" ] is None
    assert rows[ "first.job" ][ "last_run" ] is None and rows[ "first.job" ][ "next_run" ] is None


def test_last_status_is_failed_after_an_action_that_raises_and_running_while_an_action_is_held():
    """
    `last_status`'s two words on the fakes: `failed` and `running`.

    The third word, `ok`, is Contract-7's catch-up.

    Ensures:
        - an action that raises gives `failed` in `/status`'s `jobs`
        - `/status` read while an action is held on an event gives `running`, and `ok` once it ends

    Raises:
        - AssertionError when a word differs
    """
    gate  = threading.Event()
    held  = threading.Event()
    def hold( now ):
        """Ensures: the run is held until the test opens the gate."""
        held.set()
        gate.wait( 5 )
        return {}
    def fail( now ):
        """Raises: RuntimeError, the action's failure."""
        raise RuntimeError( "the action failed" )
    now   = datetime( 2026, 12, 7, 10, 0, 0, tzinfo=ZONE )
    table = JobTable( build_scheduler( { "first.job": hold, "second.job": fail } ), ZONE, get_time=lambda: now )
    async def scenario():
        """Ensures: the status rows while `first.job` is held, then after it ends."""
        task    = table.start_forced_run( "first.job" )
        await asyncio.get_running_loop().run_in_executor( None, held.wait, 5 )
        during  = { row[ "name" ]: row[ "last_status" ] for row in table.describe_status_jobs() }
        gate.set()
        await task
        await table.start_forced_run( "second.job" )
        after   = { row[ "name" ]: row[ "last_status" ] for row in table.describe_status_jobs() }
        return during, after
    during, after = asyncio.run( scenario() )
    assert during[ "first.job" ] == "running"
    assert after == { "first.job": "ok", "second.job": "failed", "off.job": None }


def build_status_document():
    """
    Build a `/status` document as Contract-7 expects it after Lifecycle-2's restart.

    Ensures:
        - the document read at 10:00 New York time
    """
    job = lambda name: { "name": name, "last_run": "2026-12-07T09:59:00-05:00", "next_run": "2026-12-07T10:59:00-05:00", "last_status": None, "detail": None }
    return { "kernel": { "state": "ready", "version": "0.0.1", "api_version": 1, "api_minimum": 1, "process_id": 4121, "started_at": "2026-12-07T09:59:00-05:00",
                         "settings_sha256": "0" * 64, "settings_changed_since_start": False, "invariants": [], "previous_run": { "stopped_at": "…", "reason": "restart" } },
             "start": { "reattached": 2, "resume_pending": 0, "crash_looping": [], "upgrade_pending": [], "schema_migrated_from": None },
             "host": { "class": "test", "persona_account_privileged": False, "can_scope": True, "slice_bound": True,
                       "oomd": { "active": False, "user_service_pressure": None }, "memory": { "total_bytes": 1 } | dict.fromkeys( LATER_MEMORY_FIELDS ) },
             "fleet": { "by_state": { "idle": 2 }, "running": 2, "size_cap": 14, "skeleton_crew": False },
             "sockets": { "connected": 2, "total": 2, "frame_kinds": { "task": 1 } },
             "jobs": [ job( name ) for name in ( "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" ) ] }


def test_contract_7s_clause_holds_on_a_document_as_ruled_and_names_each_part_that_does_not():
    """
    `check_status_after_restart`, the clause Contract-7's live run calls.

    Ensures:
        - a document as ruled passes
        - a missing key, a later memory field not null, an oomd reading that differs from `systemctl`, a `next_run` not later than
          the moment of reading, and a wrong reattached count each fail

    Raises:
        - AssertionError when the clause passes a document it should refuse, or refuses the good one
    """
    moment = datetime( 2026, 12, 7, 10, 0, 0, tzinfo=ZONE )
    check_status_after_restart( build_status_document(), "inactive", moment )
    def spoil( change ):
        """Ensures: a copy of the good document with `change` applied."""
        document = copy.deepcopy( build_status_document() )
        change( document )
        return document
    spoiled = [ spoil( lambda document: document[ "kernel" ].pop( "settings_sha256" ) ),
                spoil( lambda document: document[ "host" ][ "memory" ].update( { "budget_bytes": 0 } ) ),
                spoil( lambda document: document[ "host" ][ "oomd" ].update( { "active": True } ) ),
                spoil( lambda document: document[ "jobs" ][ 0 ].update( { "next_run": "2026-12-07T09:30:00-05:00" } ) ),
                spoil( lambda document: document[ "start" ].update( { "reattached": 1 } ) ),
                spoil( lambda document: document.pop( "fleet" ) ) ]
    for document in spoiled:
        with pytest.raises( AssertionError ): check_status_after_restart( document, "inactive", moment )


def test_contract_7s_clause_holds_a_switched_off_jobs_next_run_to_null():
    """
    Contract-7 asserts a null `next_run` for a switched-off job, which never runs.

    Ensures:
        - a null `next_run` on `memento.verify` passes when `memento.verify` is named switched off, and fails when it is not
        - a time on the switched-off job fails, a past one or a later one

    Raises:
        - AssertionError when the clause does not hold the switched-off job to null
    """
    moment   = datetime( 2026, 12, 7, 10, 0, 0, tzinfo=ZONE )
    off      = frozenset( { "memento.verify" } )
    document = build_status_document()
    document[ "jobs" ][ 0 ].update( { "next_run": None } )
    check_status_after_restart( document, "inactive", moment, disabled_names=off )
    with pytest.raises( AssertionError ): check_status_after_restart( document, "inactive", moment )
    for stale in ( "2026-12-07T03:30:00-05:00", "2026-12-07T10:59:00-05:00" ):
        document[ "jobs" ][ 0 ].update( { "next_run": stale } )
        with pytest.raises( AssertionError ): check_status_after_restart( document, "inactive", moment, disabled_names=off )


def test_status_jobs_are_the_job_tables_rows_at_each_read( tmp_path ):
    """
    `/status`'s `jobs` as `build_services` describes them, through the job table.

    Ensures:
        - `jobs` is `describe_status_jobs()` of the table given, read at each read
        - with no table, `jobs` is empty

    Raises:
        - AssertionError when the rows are not the table's
    """
    store, _ = build_store()
    context  = prepare_service( build_state(), str( tmp_path ), store=store )
    state    = build_state()
    state.runtime.host_config = types.SimpleNamespace( total_bytes=1 )
    rows     = [ { "name": name, "last_run": None, "next_run": None, "last_status": None } for name in ( "memento.verify", "log.sweep" ) ]
    table    = types.SimpleNamespace( describe_status_jobs=lambda: [ dict( row ) for row in rows ] )
    host     = build_stand_in_host()
    assert build_services( state, build_fields(), context, lambda kind, data: None, host, jobs=table ).describe_status()[ "jobs" ] == rows
    assert build_services( state, build_fields(), context, lambda kind, data: None, host ).describe_status()[ "jobs" ] == []
