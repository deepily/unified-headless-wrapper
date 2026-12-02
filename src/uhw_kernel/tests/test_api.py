"""The control API (Contract-1, 3, 6, 7, 8, 9, 10 and Name-1 of the control API contract spec and the canonical persona name spec), on the fakes.

Every test runs the application and the sessions on one event loop through an in-process transport; no network, no port.
"""
import asyncio
import json
import re
import time
from dataclasses import fields
from pathlib import Path

import httpx
import pytest

from uhw_kernel import api as api_module
from uhw_kernel.api import KernelServices, build_application, collect_contract_items, find_removed_contract_items
from uhw_kernel.config.configuration_reread import AdmissionSettings
from uhw_kernel.control_api import API_MINIMUM, API_VERSION, CATALOGUE, KernelError, PeerAddress
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.session import Session
from uhw_kernel.session_log import CATALOGUE as LOG_CATALOGUE
from uhw_kernel.tests.test_session import Harness as SessionHarness, wait_until

CONTRACT_FILE = Path( __file__ ).parent.parent / f"control-api.contract-{API_VERSION}.json"
OPERATOR      = { "Lupin-Client": "cli/0.0.1 api=1" }
PERSONA       = lambda persona_id: { "Lupin-Persona-Id": persona_id, "Lupin-Client": "tool-server/0.0.1 api=1" }
NEW_ROW       = dict( engine="agy", model="fable-5.1-high", project="uhw", sender_id="agy.cli@uhw.deepily.ai", workspace="/w" )


class FakeReader:
    def __init__( self, size_cap=14, batch_cap=5, skeleton_crew=False ):
        class Configuration: pass
        self.configuration = Configuration()
        self.configuration.settings = AdmissionSettings( size_cap, 30, batch_cap, skeleton_crew, 0.1, 1 )
    def get_current( self ): return self.configuration


class Harness:
    """The services of the API, over a real registry, with the work after a reply recorded."""

    def __init__( self, tmp_path, state="ready", size_cap=14, can_fit=True, provision_seconds=0.0, fault=False ):
        self.kernel_records, self.persona_records = [], []
        self.provisioned, self.dismissed, self.respun, self.delivered = [], [], [], []
        self.can_fit, self.provision_seconds, self.fault = can_fit, provision_seconds, fault
        self.registry = Registry( tmp_path / "registry.json" )
        self.sessions = {}
        self.services = KernelServices(
            state=state, version="0.0.1", process_id=4121, started_at="2026-12-01T12:00:00-05:00", host_can_scope=False,
            registry=self.registry, sessions=self.sessions, reader=FakeReader( size_cap ),
            write_kernel_record=lambda kind, data: self.write_kernel( kind, data ), write_persona_record=lambda persona_id, kind, data: self.write_persona( persona_id, kind, data ),
            resolve_requests=self.resolve_requests, provision=self.provision, begin_dismissal=self.begin_dismissal, begin_respin=self.begin_respin,
            can_fit_wake=lambda row: self.can_fit, deliver=self.deliver, describe_status=self.describe_status,
            interrupt_hold_seconds=900, idempotency_minutes=10 )
        self.application = build_application( self.services )

    def write_kernel( self, kind, data ):
        assert kind in LOG_CATALOGUE, kind
        self.kernel_records.append( ( kind, data ) )

    def write_persona( self, persona_id, kind, data ):
        assert kind in LOG_CATALOGUE, kind
        self.persona_records.append( ( persona_id, kind, data ) )

    def resolve_requests( self, body ):
        if self.fault: raise RuntimeError( "boom" )
        return [ dict( role=body.role, name=f"{body.role}-{index}", **{ **NEW_ROW, **{ key: value for key, value in body.overrides.items() if key in ( "engine", "model", "project" ) } } )
                 for index in range( body.count ) ]

    async def provision( self, row, request ):
        await asyncio.sleep( self.provision_seconds )
        self.provisioned.append( row.persona_id )
        self.registry.update_row( row.persona_id, { "state": "idle", "spawn": { "status": "spawned" } } )

    async def begin_dismissal( self, row ): self.dismissed.append( row.persona_id )

    async def begin_respin( self, row, trigger ): self.respun.append( ( row.persona_id, trigger ) )

    async def deliver( self, row, message ):
        self.delivered.append( ( row.persona_id, message ) )
        session = self.sessions.get( row.persona_id )
        if session is None: return 1
        await session.deliver( message )
        return len( session.collab.inbox.queue )

    def describe_status( self ):
        return { "kernel": { "version": "0.0.1", "process_id": 4121, "started_at": "2026-12-01T12:00:00-05:00", "settings_sha256": "0" * 64,
                             "settings_changed_since_start": False, "invariants": [], "previous_run": { "stopped_at": "2026-12-01T11:00:00-05:00", "reason": "restart" } },
                 "start": { "reattached": 12, "resume_pending": 2, "crash_looping": [], "upgrade_pending": [], "schema_migrated_from": None },
                 "host": { "class": "test", "persona_account_privileged": True, "can_scope": False, "slice_bound": True,
                           "oomd": { "active": True, "user_service_pressure": "kill" }, "memory": { "total_bytes": 0 } },
                 "sockets": { "connected": 14, "total": 14 }, "jobs": [ { "name": "memento.verify", "last_run": None, "next_run": None, "last_status": None } ] }

    def add_row( self, persona_id, role="implementer", **changes ):
        row = PersonaRow( persona_id, role, "agy", "fable-5.1-high", "uhw", "agy.cli@uhw.deepily.ai", "/w", name=persona_id, **changes )
        self.registry.rows[ persona_id ] = row
        self.registry.flush()
        return row

    def client( self, headers=None, peer=None ):
        return httpx.AsyncClient( transport=httpx.ASGITransport( app=self.application, raise_app_exceptions=False, client=peer ), base_url="http://kernel", headers=headers or OPERATOR )

    async def finish( self ):
        if self.services.tasks: await asyncio.gather( *self.services.tasks, return_exceptions=True )


def run( coroutine ): return asyncio.run( coroutine )


# ---------------------------------------------------------------- Contract-1: one body shape

def test_contract_1_every_route_driven_into_each_refusal_it_can_make_has_one_body_shape( tmp_path ):
    async def go():
        harness, seen = Harness( tmp_path, size_cap=2 ), {}
        harness.add_row( "aaaaaaaa", role="manager" )
        harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa" )
        harness.add_row( "cccccccc", state="closed", closed_at=5.0 )
        harness.add_row( "dddddddd", state="dismissing" )
        async def expect( code, status, method, path, headers=None, on=None, peer=None, **kwargs ):
            async with ( on or harness ).client( headers, peer ) as client:
                response = await client.request( method, path, **kwargs )
            assert response.status_code == status, ( code, response.status_code, response.text )
            body = response.json()
            assert list( body ) == [ "error" ] and set( body[ "error" ] ) == { "code", "message", "retryable", "detail" }
            assert body[ "error" ][ "code" ] == code and CATALOGUE[ code ] == ( status, body[ "error" ][ "retryable" ] ) or code == "admission_refused"
            assert isinstance( body[ "error" ][ "message" ], str ) and ( body[ "error" ][ "message" ].endswith( "." ) or code == "admission_refused" )   # the admission sentence is verbatim (contract Section 4)
            seen[ code ] = body[ "error" ]
            return body[ "error" ]
        await expect( "malformed_request", 400, "POST", "/personas", content=b"{not json", headers={ **OPERATOR, "content-type": "application/json" } )
        await expect( "claim_refused", 403, "POST", "/personas", headers=PERSONA( "aaaaaaaa" ), json={ "role": "implementer" } )
        await expect( "operator_only", 403, "DELETE", "/personas/bbbbbbbb", headers=PERSONA( "bbbbbbbb" ) )
        await expect( "not_your_persona", 403, "PATCH", "/personas/aaaaaaaa", headers=PERSONA( "bbbbbbbb" ), json={ "topic": "x" } )
        await expect( "caller_unidentified", 403, "GET", "/personas", peer=PeerAddress( "1001", 7, None ) )
        await expect( "persona_not_found", 404, "GET", "/personas/ffffffff" )
        full = await expect( "admission_refused", 409, "POST", "/personas", json={ "role": "implementer", "count": 3 } )
        assert full[ "detail" ][ "check" ] in ( "batch_cap", "fleet_cap" ) and "fleet cap 2" in full[ "message" ]
        await expect( "persona_closed", 409, "POST", "/personas/cccccccc/messages", json={ "text": "hi" } )
        await expect( "persona_has_reports", 409, "DELETE", "/personas/aaaaaaaa" )
        await expect( "respawn_blocked", 409, "POST", "/personas/dddddddd/respin", json={} )
        roomy = Harness( tmp_path / "roomy" if ( tmp_path / "roomy" ).mkdir() is None else tmp_path )
        async with roomy.client( { **OPERATOR, "Idempotency-Key": "k1" } ) as client:
            assert ( await client.post( "/personas", json={ "role": "implementer", "overrides": { "model": "a" } } ) ).status_code == 202
        await expect( "state_conflict", 409, "POST", "/personas", on=roomy, headers={ **OPERATOR, "Idempotency-Key": "k1" }, json={ "role": "implementer", "overrides": { "model": "b" } } )
        await roomy.finish()
        await expect( "message_too_large", 413, "POST", "/personas/bbbbbbbb/messages", json={ "text": "x" * ( 1024 * 1024 + 1 ) } )
        await expect( "unknown_field", 422, "PATCH", "/personas/bbbbbbbb", json={ "state": "idle" } )
        await expect( "invalid_value", 422, "PATCH", "/personas/bbbbbbbb", json={ "settings": { "memory.action": "kill" } } )
        await expect( "api_version_unsupported", 426, "GET", "/personas", headers={ "Lupin-Client": "console/9 api=7" } )
        harness.fault = True
        await expect( "internal_error", 500, "POST", "/personas", json={ "role": "implementer" } )
        harness.fault = False
        harness.services.state = "starting"
        await expect( "kernel_starting", 503, "GET", "/personas" )
        harness.services.state = "stopping"
        await expect( "kernel_stopping", 503, "POST", "/personas/bbbbbbbb/messages", json={ "text": "hi" } )
        await harness.finish()
        return seen, harness
    seen, harness = run( go() )
    assert set( seen ) == set( CATALOGUE ), sorted( set( CATALOGUE ) - set( seen ) )
    assert seen[ "kernel_starting" ][ "retryable" ] is True and seen[ "kernel_stopping" ][ "retryable" ] is True
    assert seen[ "api_version_unsupported" ][ "detail" ] == { "client_api": 7, "api_version": API_VERSION, "api_minimum": API_MINIMUM }
    refusals = [ data for kind, data in harness.kernel_records if kind == "api.refused" ]
    assert refusals and all( set( data ) == { "route", "code", "actor" } and ( data[ "actor" ] is None or data[ "actor" ][ "kind" ] in ( "operator", "persona" ) ) for data in refusals )
    assert [ kind for kind, _ in harness.kernel_records if kind == "api.version_refused" ] == [ "api.version_refused" ]


def test_contract_1_a_refused_body_is_one_shape_whatever_the_route_and_the_state_conflict_comes_from_the_idempotency_key( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        async with harness.client() as client:
            first  = await client.post( "/personas", json={ "role": "implementer", "overrides": { "model": "a" } }, headers={ **OPERATOR, "Idempotency-Key": "k1" } )
            second = await client.post( "/personas", json={ "role": "implementer", "overrides": { "model": "b" } }, headers={ **OPERATOR, "Idempotency-Key": "k1" } )
        await harness.finish()
        return first, second, harness
    first, second, harness = run( go() )
    assert first.status_code == 202 and second.status_code == 409 and second.json()[ "error" ][ "code" ] == "state_conflict"
    assert len( harness.registry.rows ) == 1


# ---------------------------------------------------------------- Contract-3: the contract file

def test_contract_3_the_committed_contract_file_against_the_generated_one( tmp_path ):
    harness   = Harness( tmp_path )
    generated = harness.application.openapi()
    committed = json.loads( CONTRACT_FILE.read_text() )
    assert find_removed_contract_items( committed, generated ) == []
    assert "POST /personas" in collect_contract_items( generated ) and "PersonaRow.reported_model" in collect_contract_items( generated )


def test_contract_3_a_removed_path_field_or_status_fails_unless_the_number_rose( tmp_path ):
    harness   = Harness( tmp_path )
    committed = json.loads( CONTRACT_FILE.read_text() )
    mutated   = json.loads( json.dumps( committed ) )
    del mutated[ "paths" ][ "/personas/{persona_id}/respin" ]
    del mutated[ "components" ][ "schemas" ][ "PersonaRow" ][ "properties" ][ "reported_model" ]
    removed = find_removed_contract_items( committed, mutated )
    assert "POST /personas/{persona_id}/respin" in removed and "PersonaRow.reported_model" in removed
    assert find_removed_contract_items( mutated, committed ) == []                      # an addition is free


def test_contract_3_the_committed_file_is_for_the_number_the_kernel_speaks():
    assert CONTRACT_FILE.name == f"control-api.contract-{API_VERSION}.json" and CONTRACT_FILE.exists()


def test_contract_3_a_declared_contract_outside_the_range_is_426_and_a_missing_header_is_taken( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        async with harness.client( {} ) as client:
            bare = await client.get( "/personas" )
        async with harness.client( { "Lupin-Client": "console/9 api=7" } ) as client:
            old = await client.get( "/personas" )
        return bare, old
    bare, old = run( go() )
    assert bare.status_code == 200 and bare.headers[ "lupin-kernel-api" ] == f"{API_MINIMUM}-{API_VERSION}"
    assert old.status_code == 426 and old.json()[ "error" ][ "detail" ] == { "client_api": 7, "api_version": API_VERSION, "api_minimum": API_MINIMUM }


# ---------------------------------------------------------------- spawn, read, dismiss, respin

def test_a_spawn_answers_202_with_provisioning_rows_and_the_work_after_the_reply_runs_after_it( tmp_path ):
    async def go():
        harness = Harness( tmp_path, provision_seconds=0.3 )
        async with harness.client() as client:
            started  = time.monotonic()
            response = await client.post( "/personas", json={ "role": "implementer", "count": 2, "overrides": { "model": "opus-5.5-high" } } )
            replied  = time.monotonic() - started
            assert response.status_code == 202 and replied < 0.25                          # the reply does not wait for the provisioning
            rows = response.json()[ "rows" ]
            assert [ row[ "state" ] for row in rows ] == [ "provisioning", "provisioning" ] and [ row[ "spawn" ] for row in rows ] == [ { "status": "provisioning" } ] * 2
            assert all( re.fullmatch( r"[0-9a-f]{8}", row[ "persona_id" ] ) for row in rows ) and rows[ 0 ][ "model" ] == "opus-5.5-high"
            read = await client.get( f"/personas/{rows[ 0 ][ 'persona_id' ]}", params={ "wait_for": "idle", "timeout": 5 } )
            assert read.json()[ "state" ] == "idle" and read.json()[ "spawn" ] == { "status": "spawned" }
        await harness.finish()
        return harness, rows
    harness, rows = run( go() )
    assert sorted( harness.provisioned ) == sorted( row[ "persona_id" ] for row in rows )
    assert harness.kernel_records[ 0 ][ 0 ] == "fleet.admitted" and harness.kernel_records[ 0 ][ 1 ][ "actor" ] == "cli" and harness.kernel_records[ 0 ][ 1 ][ "requested" ] == 2


def test_contract_8_a_slow_provisioning_does_not_hold_the_reply_and_a_repeated_key_returns_the_first_reply_and_no_second_row( tmp_path ):
    async def go():
        harness = Harness( tmp_path, provision_seconds=2.5 )
        async with harness.client() as client:
            headers = { **OPERATOR, "Idempotency-Key": "once" }
            started = time.monotonic()
            first   = await client.post( "/personas", json={ "role": "implementer" }, headers=headers )
            repeat  = await client.post( "/personas", json={ "role": "implementer" }, headers=headers )
            elapsed = time.monotonic() - started
        for task in list( harness.services.tasks ): task.cancel()
        await harness.finish()
        return first, repeat, elapsed, harness
    first, repeat, elapsed, harness = run( go() )
    assert elapsed < 2 and first.status_code == repeat.status_code == 202 and repeat.json() == first.json()
    assert len( harness.registry.rows ) == 1 and len( [ kind for kind, _ in harness.kernel_records if kind == "fleet.admitted" ] ) == 1


def test_a_long_idempotency_key_is_malformed_and_a_stale_one_is_forgotten( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        async with harness.client() as client:
            long = await client.post( "/personas", json={ "role": "implementer" }, headers={ **OPERATOR, "Idempotency-Key": "k" * 129 } )
            first = await client.post( "/personas", json={ "role": "implementer" }, headers={ **OPERATOR, "Idempotency-Key": "stale" } )
            for key, ( digest, status, reply, until ) in list( harness.services.idempotency.items() ): harness.services.idempotency[ key ] = ( digest, status, reply, 0.0 )
            second = await client.post( "/personas", json={ "role": "implementer" }, headers={ **OPERATOR, "Idempotency-Key": "stale" } )
        await harness.finish()
        return long, first, second, harness
    long, first, second, harness = run( go() )
    assert long.status_code == 400 and long.json()[ "error" ][ "code" ] == "malformed_request"
    assert first.status_code == second.status_code == 202 and len( harness.registry.rows ) == 2


def test_the_list_filters_by_manager_and_subtree_and_a_row_waits_for_a_state( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", role="chief_of_staff" )
        harness.add_row( "bbbbbbbb", role="manager", manager_id="aaaaaaaa" )
        harness.add_row( "cccccccc", manager_id="bbbbbbbb" )
        async with harness.client( {} ) as client:
            everyone = ( await client.get( "/personas" ) ).json()[ "rows" ]
            direct   = ( await client.get( "/personas", params={ "manager_id": "aaaaaaaa" } ) ).json()[ "rows" ]
            deep     = ( await client.get( "/personas", params={ "manager_id": "aaaaaaaa", "subtree": "true" } ) ).json()[ "rows" ]
            started  = time.monotonic()
            held     = await client.get( "/personas/cccccccc", params={ "wait_for": "busy", "timeout": 0.3 } )
            waited   = time.monotonic() - started
            bad      = await client.get( "/personas/cccccccc", params={ "wait_for": "busy", "timeout": 61 } )
        return everyone, direct, deep, held, waited, bad
    everyone, direct, deep, held, waited, bad = run( go() )
    assert [ row[ "persona_id" ] for row in everyone ] == [ "aaaaaaaa", "bbbbbbbb", "cccccccc" ]
    assert [ row[ "persona_id" ] for row in direct ] == [ "bbbbbbbb"] and [ row[ "persona_id" ] for row in deep ] == [ "bbbbbbbb", "cccccccc" ]
    assert held.json()[ "state" ] == "provisioning" and 0.25 <= waited < 2                   # the row, either way, when the time is up
    assert bad.status_code == 422 and bad.json()[ "error" ][ "detail" ][ "field" ] == "timeout"


def test_pressure_6_a_row_never_measured_reads_unknown_with_a_null_ratio_and_a_measured_row_reads_as_written( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", state="idle" )
        harness.add_row( "bbbbbbbb", state="idle", pressure={ "ratio": 0.5, "status": "ok", "measured_at": 1.0 } )
        async with harness.client( {} ) as client:
            listed = ( await client.get( "/personas" ) ).json()[ "rows" ]
            one    = ( await client.get( "/personas/aaaaaaaa" ) ).json()
        return listed, one
    listed, one = run( go() )
    assert listed[ 0 ][ "pressure" ] == one[ "pressure" ] == { "ratio": None, "status": "unknown", "measured_at": None }
    assert listed[ 1 ][ "pressure" ] == { "ratio": 0.5, "status": "ok", "measured_at": 1.0 }


def test_dismiss_answers_202_with_a_dismissing_row_and_the_work_runs_after_it( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "bbbbbbbb", state="idle" )
        async with harness.client() as client:
            response = await client.delete( "/personas/bbbbbbbb" )
            again    = await client.delete( "/personas/bbbbbbbb" )                       # a manager with no reports, already dismissing: still 202
        await harness.finish()
        return response, again, harness
    response, again, harness = run( go() )
    assert response.status_code == 202 and response.json()[ "state" ] == "dismissing" and response.json()[ "dismiss" ] == { "status": "requested" }
    assert harness.dismissed[ 0 ] == "bbbbbbbb" and again.status_code == 202


def test_respin_takes_each_trigger_and_refuses_another_and_answers_202_with_a_respinning_row( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        triggers = ( "operator", "persona", "pressure", "memory", "upgrade" )
        for index, trigger in enumerate( triggers ):
            harness.add_row( f"{index:08d}", state="idle" )
        async with harness.client() as client:
            replies = [ await client.post( f"/personas/{index:08d}/respin", json={ "trigger": trigger } ) for index, trigger in enumerate( triggers ) ]
            bad     = await client.post( "/personas/00000000/respin", json={ "trigger": "whim" } )
            default = await client.post( "/personas/00000000/respin", json={} )
        await harness.finish()
        return replies, bad, default, harness, triggers
    replies, bad, default, harness, triggers = run( go() )
    assert [ reply.status_code for reply in replies ] == [ 202 ] * 5 and [ reply.json()[ "state" ] for reply in replies ] == [ "respinning" ] * 5
    assert [ trigger for _, trigger in harness.respun ] == list( triggers )
    assert bad.status_code == 422 and bad.json()[ "error" ][ "detail" ][ "field" ] == "trigger" and default.status_code == 409


# ---------------------------------------------------------------- Contract-7: reads that wait for nothing

def test_contract_7_health_answers_while_the_registry_lock_is_held_and_status_shows_the_start( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", state="idle" )
        harness.add_row( "bbbbbbbb", state="busy" )
        async with harness.client( {} ) as client:
            async with harness.registry.lock:
                health = await asyncio.wait_for( client.get( "/health" ), 2 )
                row    = await asyncio.wait_for( client.get( "/personas/aaaaaaaa" ), 2 )
            status = await client.get( "/status" )
        return health, row, status
    health, row, status = run( go() )
    assert health.json() == { "state": "ready", "api_version": API_VERSION, "api_minimum": API_MINIMUM, "kernel_version": "0.0.1", "process_id": 4121, "started_at": "2026-12-01T12:00:00-05:00" }
    document = status.json()
    assert status.status_code == 200 and set( document ) == { "kernel", "start", "host", "fleet", "sockets", "jobs" }
    assert document[ "start" ][ "reattached" ] == 12 and document[ "host" ][ "oomd" ][ "active"] is True and document[ "jobs" ][ 0 ][ "name" ] == "memento.verify"
    assert document[ "fleet" ] == { "by_state": { "idle": 1, "busy": 1 }, "running": 2, "size_cap": 14, "skeleton_crew": False }
    assert document[ "kernel" ][ "state" ] == "ready" and "settings_sha256" in document[ "kernel" ] and "config_sha256" not in document[ "kernel" ]
    contract = ( "persona_id role engine engine_version model reported_model project sender_id manager_id state topic voice_persona host billing workspace log_dir cgroup_path "
                 "created_at updated_at last_event_at idle_since hibernated_at closed_at closed_reason harvested_at harvested_by pressure memory capped owed hold stalled "
                 "pokes_this_episode crash_looping crash_count crashed_at resume_reason settings client_api upgrade_pending spawn dismiss open_call process_id conversation_id "
                 "turn_count kit_commit mandates_sha256 stopped_at stopped_in_turn interrupted_block" ).split()
    assert [ name for name in contract if name not in row.json() ] == []                    # every row field of Section 10.3 is present


def test_status_is_the_operators_page( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa" )
        async with harness.client( PERSONA( "aaaaaaaa" ) ) as client: return await client.get( "/status" )
    refused = run( go() )
    assert refused.status_code == 403 and refused.json()[ "error" ][ "code" ] == "operator_only"


def test_the_kernel_states_answer_as_the_contract_says( tmp_path ):
    async def go():
        harness = Harness( tmp_path, state="starting" )
        harness.add_row( "aaaaaaaa" )
        async with harness.client( {} ) as client:
            starting_health = await client.get( "/health" )
            starting_list   = await client.get( "/personas" )
            harness.services.state = "stopping"
            stopping_list   = await client.get( "/personas" )
            stopping_spawn  = await client.post( "/personas", json={ "role": "implementer" } )
        return starting_health, starting_list, stopping_list, stopping_spawn
    starting_health, starting_list, stopping_list, stopping_spawn = run( go() )
    assert starting_health.status_code == 200 and starting_health.json()[ "state" ] == "starting"
    assert starting_list.status_code == 503 and starting_list.headers[ "retry-after" ] == "1" and starting_list.json()[ "error" ][ "code" ] == "kernel_starting"
    assert stopping_list.status_code == 200 and stopping_spawn.status_code == 503 and stopping_spawn.json()[ "error" ][ "code" ] == "kernel_stopping"


# ---------------------------------------------------------------- Contract-9: settings

def test_contract_9_patch_of_each_setting_an_unknown_key_and_a_persona_patching_a_sibling( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", role="manager" )
        harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa" )
        values = { "inbox.rider": True, "inbox.dm_grades": False, "turn_end.pokes": False, "pressure.action": "advise", "memory.action": "respin", "watch.held_turn_action": "interrupt" }
        async with harness.client() as client:
            for key, value in values.items():
                response = await client.patch( "/personas/bbbbbbbb", json={ "settings": { key: value } } )
                assert response.status_code == 200 and response.json()[ "settings" ][ key ] == value, ( key, response.text )
            cleared = await client.patch( "/personas/bbbbbbbb", json={ "settings": { "pressure.action": None } } )
            unknown = await client.patch( "/personas/bbbbbbbb", json={ "settings": { "voice": 1 } } )
            invalid = await client.patch( "/personas/bbbbbbbb", json={ "settings": { "memory.action": "kill" } } )
            long    = await client.patch( "/personas/bbbbbbbb", json={ "topic": "t" * 80 } )
            reassign = await client.patch( "/personas/bbbbbbbb", json={ "manager_id": "aaaaaaaa" } )
            ghost    = await client.patch( "/personas/bbbbbbbb", json={ "manager_id": "ffffffff" } )
            own     = await client.patch( "/personas/bbbbbbbb", json={ "topic": "mine" }, headers=PERSONA( "bbbbbbbb" ) )
            sibling = await client.patch( "/personas/aaaaaaaa", json={ "topic": "not yours" }, headers=PERSONA( "bbbbbbbb" ) )
            beyond  = await client.patch( "/personas/bbbbbbbb", json={ "manager_id": None }, headers=PERSONA( "bbbbbbbb" ) )
        return harness, values, cleared, unknown, invalid, long, reassign, ghost, own, sibling, beyond
    harness, values, cleared, unknown, invalid, long, reassign, ghost, own, sibling, beyond = run( go() )
    assert "pressure.action" not in cleared.json()[ "settings" ] and len( cleared.json()[ "settings" ] ) == 5                  # null removes the override
    assert unknown.status_code == 422 and unknown.json()[ "error" ][ "code" ] == "unknown_field" and unknown.json()[ "error" ][ "detail" ] == { "field": "voice" }
    assert invalid.status_code == 422 and invalid.json()[ "error" ][ "code" ] == "invalid_value" and invalid.json()[ "error" ][ "detail" ][ "field" ] == "memory.action"
    assert long.json()[ "topic" ] == "t" * 64 and reassign.status_code == 200 and ghost.status_code == 422 and ghost.json()[ "error" ][ "detail" ][ "field" ] == "manager_id"
    assert own.status_code == 200 and own.json()[ "topic" ] == "mine"
    assert sibling.status_code == 403 and sibling.json()[ "error" ][ "code" ] == "not_your_persona"
    assert beyond.status_code == 403 and beyond.json()[ "error" ][ "code" ] == "operator_only"
    settings_records = [ data for persona_id, kind, data in harness.persona_records if kind == "persona.setting" ]
    assert [ data[ "key" ] for data in settings_records[ :6 ] ] == [ f"settings.{key}" for key in values ]
    assert settings_records[ 0 ] == { "key": "settings.inbox.rider", "from": None, "to": True, "actor": { "kind": "operator", "name": "cli", "identity": "declared" } }
    assert [ data for kind, data in harness.kernel_records if kind == "fleet.reassigned" ][ 0 ][ "to" ] == "aaaaaaaa"
    assert settings_records[ -1 ][ "actor" ] == { "kind": "persona", "name": "bbbbbbbb", "identity": "asserted" }


def test_the_patch_body_must_be_an_object( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "bbbbbbbb" )
        async with harness.client() as client:
            return ( await client.patch( "/personas/bbbbbbbb", json=[ 1 ] ) ), ( await client.patch( "/personas/bbbbbbbb", content=b"nope", headers={ **OPERATOR, "content-type": "application/json" } ) )
    listed, broken = run( go() )
    assert listed.status_code == broken.status_code == 400 and listed.json()[ "error" ][ "code" ] == "malformed_request"


# ---------------------------------------------------------------- Contract-10: send

def test_contract_10_a_send_to_each_row_of_the_table_says_where_it_went_and_loses_nothing( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "run00000", state="idle", process_id=10 )
        harness.add_row( "que00000", state="busy", process_id=11 )
        harness.add_row( "wak00000", state="hibernated", process_id=None )
        harness.add_row( "loop0000", state="idle", process_id=None, crash_looping=True )
        harness.add_row( "gone0000", state="closed", closed_at=7.0, closed_reason="dismissed" )
        async with harness.client() as client:
            replies = { name: await client.post( f"/personas/{name}/messages", json={ "text": f"to {name}" } ) for name in ( "run00000", "que00000", "wak00000", "loop0000" ) }
            harness.can_fit = False
            deferred = await client.post( "/personas/wak00000/messages", json={ "text": "no room", "channel": "console" } )
            closed   = await client.post( "/personas/gone0000/messages", json={ "text": "hello" } )
            channel  = await client.post( "/personas/run00000/messages", json={ "text": "x", "channel": "fax" } )
            missing  = await client.post( "/personas/run00000/messages", json={} )
            sneaky   = await client.post( "/personas/run00000/messages", json={ "text": "x", "colour": 1 } )
            persona  = await client.post( "/personas/run00000/messages", json={ "text": "x" }, headers=PERSONA( "que00000" ) )
        return harness, replies, deferred, closed, channel, missing, sneaky, persona
    harness, replies, deferred, closed, channel, missing, sneaky, persona = run( go() )
    assert { name: reply.json()[ "disposition" ] for name, reply in replies.items() } == { "run00000": "running", "que00000": "queued", "wak00000": "waking", "loop0000": "held_crash_looping" }
    assert deferred.json()[ "disposition" ] == "deferred_capacity"
    assert closed.status_code == 409 and closed.json()[ "error" ][ "code" ] == "persona_closed" and closed.json()[ "error" ][ "detail" ] == { "closed_at": 7.0 }
    assert channel.status_code == 422 and channel.json()[ "error" ][ "detail" ][ "field" ] == "channel"
    assert missing.status_code == 400 and sneaky.status_code == 422 and sneaky.json()[ "error" ][ "code" ] == "unknown_field"
    assert persona.status_code == 403 and persona.json()[ "error" ][ "code" ] == "operator_only"
    delivered = { message.notification_id: ( persona_id, message ) for persona_id, message in harness.delivered }
    for name, reply in replies.items():                                                    # nothing lost: every accepted send reached the services, under its id
        assert reply.json()[ "message_id" ] in delivered and delivered[ reply.json()[ "message_id" ] ][ 0 ] == name
    assert delivered[ deferred.json()[ "message_id" ] ][ 1 ].channel == "console" and delivered[ replies[ "run00000" ].json()[ "message_id" ] ][ 1 ].channel == "cli"
    assert len( harness.delivered ) == 5 and "queued_position" in replies[ "que00000" ].json()


def test_contract_10_urgent_on_a_persona_that_is_not_busy_is_an_ordinary_send( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "run00000", state="idle", process_id=10 )
        harness.add_row( "que00000", state="busy", process_id=11 )
        async with harness.client() as client:
            await client.post( "/personas/run00000/messages", json={ "text": "now", "urgent": True } )
            await client.post( "/personas/que00000/messages", json={ "text": "now", "urgent": True } )
        return harness
    harness = run( go() )
    assert [ message.urgent for _, message in harness.delivered ] == [ False, True ]


# ---------------------------------------------------------------- Contract-6: interrupt

def test_contract_6_an_interrupt_with_the_default_hold_on_a_busy_engine( tmp_path ):
    async def go():
        engine  = SessionHarness( tmp_path )
        session = engine.session
        harness = Harness( tmp_path )
        harness.add_row( "a1b2c3d4", state="idle", process_id=10 )
        session.collab.write_row = harness.registry.build_row_writer( "a1b2c3d4" )
        harness.sessions[ "a1b2c3d4" ] = session
        await session.start()
        await session.deliver( engine.message( "hold-tool" ) )
        await wait_until( lambda: session.has_open_call() and harness.registry.get_row( "a1b2c3d4" ).state == "busy" )
        async with harness.client() as client:
            idle = await client.post( "/personas/a1b2c3d4/interrupt", json={} ) if False else None
            reply = await client.post( "/personas/a1b2c3d4/interrupt", json={ "reason": "that is enough" } )
            hold  = dict( harness.registry.get_row( "a1b2c3d4" ).hold )
            await wait_until( lambda: len( engine.log.of( "session.respawn" ) ) == 1 and session.state.value == "idle" )
            lifted = await client.post( "/personas/a1b2c3d4/messages", json={ "text": "carry on" } )
            await wait_until( lambda: len( engine.log.of( "engine.stdin" ) ) == 2 and session.state.value == "idle" )
            second = await client.post( "/personas/a1b2c3d4/interrupt", json={} )
        interrupted = engine.log.of( "session.interrupt" )
        opened      = engine.log.of( "engine.stdin" )[ 1 ][ "raw" ][ "message" ][ "content" ]
        row_hold    = harness.registry.get_row( "a1b2c3d4" ).hold
        await session.stop()
        return reply, hold, lifted, second, interrupted, opened, row_hold
    reply, hold, lifted, second, interrupted, opened, row_hold = run( go() )
    assert reply.status_code == 200 and reply.json()[ "interrupted" ] is True and reply.json()[ "state" ] == "interrupting"
    assert hold[ "reason" ] == "interrupted by the operator" and hold[ "by" ] == "operator" and hold[ "covers" ] == "all" and 800 < hold[ "until" ] - time.time() <= 900
    assert interrupted == [ { "cause": "operator", "open_call_id": "4", "actor": { "kind": "operator", "name": "cli", "identity": "declared" }, "hold_seconds": 900 } ]
    assert row_hold is None and lifted.json()[ "disposition" ] == "running"                  # a human's block lifts the hold
    assert re.search( r"\[kernel \d\d:\d\d:\d\d\] Your previous turn was interrupted by the operator during the tool call `run_command`\. that is enough", opened )
    assert opened.startswith( "[inbox: 2 messages" ) and opened.endswith( "\ncarry on" )
    assert second.json() == { "interrupted": False, "state": "idle" } or second.json()[ "interrupted" ] is False


def test_contract_6_interrupting_without_a_hold_and_interrupting_what_is_not_busy( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "idle0000", state="idle", process_id=10 )
        harness.add_row( "gone0000", state="closed", closed_at=3.0 )
        harness.add_row( "dism0000", state="dismissing" )
        async with harness.client() as client:
            idle     = await client.post( "/personas/idle0000/interrupt", json={ "hold_seconds": 0 } )
            dismiss  = await client.post( "/personas/dism0000/interrupt" )
            closed   = await client.post( "/personas/gone0000/interrupt", json={} )
            negative = await client.post( "/personas/idle0000/interrupt", json={ "hold_seconds": -1 } )
            far      = await client.post( "/personas/idle0000/interrupt", params={ "wait": 90 }, json={} )
            persona  = await client.post( "/personas/idle0000/interrupt", json={}, headers=PERSONA( "dism0000" ) )
        return harness, idle, dismiss, closed, negative, far, persona
    harness, idle, dismiss, closed, negative, far, persona = run( go() )
    assert idle.json() == { "interrupted": False, "open_call": None, "state": "idle" } or idle.json()[ "interrupted" ] is False
    assert dismiss.json()[ "interrupted" ] is False and dismiss.json()[ "state" ] == "dismissing"
    assert closed.status_code == 409 and closed.json()[ "error" ][ "code" ] == "persona_closed"
    assert negative.status_code == 422 and far.status_code == 422 and persona.status_code == 403
    assert harness.registry.get_row( "idle0000" ).hold is None


# ---------------------------------------------------------------- Name-1

def test_name_1_a_voice_persona_not_in_key_form_is_refused_with_422_before_anything_changes( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        async with harness.client() as client:
            refused  = await client.post( "/personas", json={ "role": "implementer", "voice_persona": "Mr. Radio" } )
            chain    = await client.post( "/personas", json={ "role": "implementer", "overrides": { "voice_preference": [ "mr radio", "Maria", "*" ] } } )
            accepted = await client.post( "/personas", json={ "role": "implementer", "voice_persona": "mr radio" } )
            star     = await client.post( "/personas", json={ "role": "implementer", "overrides": { "voice_preference": [ "mr radio", "*" ] } } )
        await harness.finish()
        return harness, refused, chain, accepted, star
    harness, refused, chain, accepted, star = run( go() )
    body = refused.json()[ "error" ]
    assert refused.status_code == 422 and body[ "code" ] == "invalid_value" and body[ "retryable" ] is False
    assert body[ "detail" ] == { "field": "voice_persona", "rule": "key_form", "value": "Mr. Radio" }
    assert body[ "message" ] == "The voice_persona 'Mr. Radio' is not in key form (lowercase letters and digits, single spaces)."
    assert chain.status_code == 422 and chain.json()[ "error" ][ "detail" ] == { "field": "overrides.voice_preference", "rule": "key_form", "value": "Maria" }
    assert accepted.status_code == 202 and star.status_code == 202 and len( harness.registry.rows ) == 2                    # the refusals changed nothing
    assert [ kind for kind, _ in harness.kernel_records if kind == "fleet.admitted" ] == [ "fleet.admitted" ] * 2


def test_name_1_the_package_holds_no_unicodedata_import():
    package = Path( __file__ ).parent.parent
    pattern = re.compile( r"^\s*(import|from)\s+unicodedata\b", re.MULTILINE )
    assert [ path.name for path in package.rglob( "*.py" ) if pattern.search( path.read_text( encoding="utf-8" ) ) ] == []


# ---------------------------------------------------------------- the callers and the overrides

def test_an_override_the_template_does_not_admit_is_refused_by_name_before_admission( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        async with harness.client() as client:
            unknown = await client.post( "/personas", json={ "role": "implementer", "overrides": { "colour": "red" } } )
            zero    = await client.post( "/personas", json={ "role": "implementer", "count": 0 } )
            extra   = await client.post( "/personas", json={ "role": "implementer", "surprise": 1 } )
            norole  = await client.post( "/personas", json={ "count": 1 } )
        return harness, unknown, zero, extra, norole
    harness, unknown, zero, extra, norole = run( go() )
    assert unknown.status_code == 422 and unknown.json()[ "error" ] == { "code": "unknown_field", "message": "'colour' is not an override; the overrides are engine, model, project, brief, voice_preference, seed_memento, billing.", "retryable": False, "detail": { "field": "colour" } }
    assert zero.status_code == 422 and zero.json()[ "error" ][ "detail" ][ "field" ] == "count"
    assert extra.json()[ "error" ][ "code" ] == "unknown_field" and norole.status_code == 400 and harness.registry.rows == {}


def test_a_persona_the_scope_witnesses_is_a_persona_whatever_it_claims( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "bbbbbbbb" )
        async with harness.client( PERSONA( "bbbbbbbb" ) ) as client:
            return ( await client.get( "/whoami" ) ).json(), ( await client.get( "/personas" ) ).status_code
    who, listed = run( go() )
    assert who == { "kind": "persona", "name": "bbbbbbbb", "identity": "asserted" } and listed == 200


def test_the_idempotency_store_keeps_only_what_the_setting_says( tmp_path ):
    harness = Harness( tmp_path )
    harness.services.idempotency_minutes = 1
    api_module.keep_idempotent_reply( harness.services, "k", "POST /personas", { "a": 1 }, 202, { "rows": [] } )
    assert 55 < harness.services.idempotency[ "k" ][ 3 ] - time.time() <= 60
    assert api_module.find_idempotent_reply( harness.services, "k", "POST /personas", { "a": 1 } ) == ( 202, { "rows": [] } )
    assert api_module.find_idempotent_reply( harness.services, None, "POST /personas", {} ) is None
    with pytest.raises( KernelError ): api_module.find_idempotent_reply( harness.services, "k", "POST /personas", { "a": 2 } )


def test_a_manager_cannot_be_the_persona_or_in_its_subtree_and_only_the_chief_of_staff_has_none( tmp_path ):
    async def go():
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", role="chief_of_staff" )
        harness.add_row( "bbbbbbbb", role="manager", manager_id="aaaaaaaa" )
        harness.add_row( "cccccccc", manager_id="bbbbbbbb" )
        async with harness.client() as client:
            direct   = await client.patch( "/personas/bbbbbbbb", json={ "manager_id": "cccccccc" } )
            deep     = await client.patch( "/personas/aaaaaaaa", json={ "manager_id": "cccccccc" } )
            nobody   = await client.patch( "/personas/cccccccc", json={ "manager_id": None } )
            chief    = await client.patch( "/personas/aaaaaaaa", json={ "manager_id": None } )
        return harness, direct, deep, nobody, chief
    harness, direct, deep, nobody, chief = run( go() )
    for refused in ( direct, deep, nobody ): assert refused.status_code == 422 and refused.json()[ "error" ][ "detail" ][ "field" ] == "manager_id", refused.text
    assert chief.status_code == 200
    assert harness.registry.get_row( "bbbbbbbb" ).manager_id == "aaaaaaaa" and harness.registry.get_row( "cccccccc" ).manager_id == "bbbbbbbb"


def test_an_open_call_shows_on_the_row_with_its_age_and_in_the_interrupt_reply( tmp_path ):
    async def go():
        engine  = SessionHarness( tmp_path )
        session = engine.session
        harness = Harness( tmp_path )
        harness.add_row( "a1b2c3d4", state="idle", process_id=10 )
        session.collab.write_row = harness.registry.build_row_writer( "a1b2c3d4" )
        harness.sessions[ "a1b2c3d4" ] = session
        await session.start()
        await session.deliver( engine.message( "hold-tool" ) )
        await wait_until( lambda: session.has_open_call() and harness.registry.get_row( "a1b2c3d4" ).state == "busy" )
        async with harness.client() as client:
            shown = await client.get( "/personas/a1b2c3d4" )
            listed = await client.get( "/personas" )
            reply = await client.post( "/personas/a1b2c3d4/interrupt", json={} )
        await session.stop()
        return shown, listed, reply
    shown, listed, reply = run( go() )
    call = shown.json()[ "open_call" ]
    assert call[ "call_id" ] == "4" and call[ "tool" ] == "run_command" and isinstance( call[ "age_seconds" ], int ) and call[ "age_seconds" ] >= 0
    assert listed.json()[ "rows" ][ 0 ][ "open_call" ][ "call_id" ] == "4" and reply.json()[ "open_call" ][ "call_id" ] == "4"
