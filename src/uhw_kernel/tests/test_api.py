"""
Tests for the control API contract and persona naming against fake services.

Every test runs the application and sessions on one event loop through an in-process transport with no network or port.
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
from uhw_kernel.tests.project_paths import get_package_root

CONTRACT_FILE = get_package_root() / f"control-api.contract-{API_VERSION}.json"
OPERATOR      = { "Lupin-Client": "cli/0.0.1 api=1" }
PERSONA       = lambda persona_id: { "Lupin-Persona-Id": persona_id, "Lupin-Client": "tool-server/0.0.1 api=1" }
NEW_ROW       = dict( engine="agy", model="fable-5.1-high", project="uhw", sender_id="agy.cli@uhw.deepily.ai", workspace="/w" )


class FakeReader:
    """
    Test double that supplies fixed admission settings via a configuration object.

    Exposes an AdmissionSettings instance on the settings attribute of the object returned by get_current().
    """
    def __init__( self, size_cap=14, batch_cap=5, skeleton_crew=False ):
        """
        Attach a minimal configuration holding AdmissionSettings to the instance.

        Ensures:
            - self.configuration.settings is an AdmissionSettings instance using the given arguments and fixed defaults (30, 0.1, 1).

        Raises:
            - nothing
        """
        class Configuration:
            """
            Stub configuration class used in API tests.
            """
            pass
        self.configuration = Configuration()
        self.configuration.settings = AdmissionSettings( size_cap, 30, batch_cap, skeleton_crew, 0.1, 1 )
        self.engines = ( "agy", "jetski", "claude" )
    def get_current( self ):
        """
        Return the current configuration.

        Ensures:
            - Returns `self.configuration`.

        Raises:
            - nothing
        """
        return self.configuration


class Harness:
    """The services of the API, over a real registry, with the work after a reply recorded."""

    def __init__( self, tmp_path, state="ready", size_cap=14, has_room=True, provision_seconds=0.0, fault=False ):
        """
        Initialize the test harness with a registry, kernel services, and application.

        Requires:
            - tmp_path is a writable directory path for storing registry.json.

        Ensures:
            - Recording lists and the session map start empty.
            - self.registry points to registry.json inside tmp_path.
            - self.services wires KernelServices to the harness callbacks and a FakeReader.
            - self.application holds the application built from self.services.

        Raises:
            - nothing
        """
        self.kernel_records, self.persona_records = [], []
        self.provisioned, self.dismissed, self.respun, self.delivered = [], [], [], []
        self.respun_waiting = []
        self.has_room, self.provision_seconds, self.fault = has_room, provision_seconds, fault
        self.registry = Registry( tmp_path / "registry.json" )
        self.sessions = {}
        self.services = KernelServices(
            state=state, version="0.0.1", process_id=4121, started_at="2026-12-01T12:00:00-05:00", host_can_scope=False,
            registry=self.registry, sessions=self.sessions, reader=FakeReader( size_cap ),
            write_kernel_record=lambda kind, data: self.write_kernel( kind, data ), write_persona_record=lambda persona_id, kind, data: self.write_persona( persona_id, kind, data ),
            resolve_requests=self.resolve_requests, provision=self.provision, begin_dismissal=self.begin_dismissal, begin_respin=self.begin_respin,
            has_room_to_wake=lambda row: self.has_room, deliver=self.deliver, describe_status=self.describe_status,
            interrupt_hold_seconds=900, idempotency_minutes=10, hold_maximum_seconds=14400 )
        self.application = build_application( self.services )

    def write_kernel( self, kind, data ):
        """
        Append a kernel record to `self.kernel_records`.

        Requires:
            - `kind` is in `LOG_CATALOGUE`.

        Ensures:
            - `(kind, data)` is appended to `self.kernel_records`.

        Raises:
            - AssertionError when `kind` is not in `LOG_CATALOGUE`.
        """
        assert kind in LOG_CATALOGUE, kind
        self.kernel_records.append( ( kind, data ) )

    def write_persona( self, persona_id, kind, data ):
        """
        Record a persona log entry in memory for test inspection.

        Requires:
            - `kind` is present in the log catalogue.

        Ensures:
            - Appends `(persona_id, kind, data)` to `self.persona_records`.

        Raises:
            - AssertionError when `kind` is not in the log catalogue.
        """
        assert kind in LOG_CATALOGUE, kind
        self.persona_records.append( ( persona_id, kind, data ) )

    def resolve_requests( self, body ):
        """
        Build a list of resolved request rows from the given request body.

        Requires:
            - body provides role, count, and an overrides mapping.

        Ensures:
            - Returns body.count dictionaries based on the default row template with body.role applied.
            - Applies only the engine, model, and project keys from body.overrides.

        Raises:
            - RuntimeError when self.fault is truthy.
        """
        if self.fault: raise RuntimeError( "boom" )
        return [ dict( role=body.role, **{ **NEW_ROW, **{ key: value for key, value in body.overrides.items() if key in ( "engine", "model", "project" ) } } )
                 for index in range( body.count ) ]

    async def provision( self, row, request ):
        """
        Simulate provisioning a persona after the configured delay.

        Requires:
            - row has a persona_id attribute.

        Ensures:
            - Awaits self.provision_seconds before updating state.
            - Appends row.persona_id to self.provisioned.
            - Updates the registry row to idle state with spawned status.

        Raises:
            - nothing
        """
        await asyncio.sleep( self.provision_seconds )
        self.provisioned.append( row.persona_id )
        self.registry.update_row( row.persona_id, { "state": "idle", "spawn": { "status": "spawned" } } )

    async def begin_dismissal( self, row ):
        """
        Record the persona ID from a dismissal row in the dismissed list.

        Requires:
            - row has a persona_id attribute

        Ensures:
            - row.persona_id is appended to self.dismissed

        Raises:
            - nothing
        """
        self.dismissed.append( row.persona_id )

    async def begin_respin( self, row, trigger, wait_for_turn_end=False, now=False ):
        """
        Record a respin request for the given persona and trigger.

        Requires:
            - row exposes a persona_id attribute.

        Ensures:
            - (row.persona_id, trigger) is appended to self.respun.
            - (row.persona_id, trigger) is appended to self.respun_waiting too when `wait_for_turn_end` is true.

        Raises:
            - nothing
        """
        self.respun.append( ( row.persona_id, trigger ) )
        if wait_for_turn_end: self.respun_waiting.append( ( row.persona_id, trigger ) )

    async def deliver( self, row, message ):
        """
        Record a delivered message and forward it to the persona's active session.

        Requires:
            - row has a persona_id attribute.

        Ensures:
            - Appends (row.persona_id, message) to self.delivered.
            - Returns 1 when no session exists for row.persona_id.
            - Awaits session.deliver(message) and returns the inbox queue length when a session exists.

        Raises:
            - nothing
        """
        self.delivered.append( ( row.persona_id, message ) )
        session = self.sessions.get( row.persona_id )
        if session is None: return 1
        await session.deliver( message )
        return len( session.collaborators.inbox.queue )

    def describe_status( self ):
        """
        Return a fixed kernel status payload for API tests.

        Ensures:
            - returns a dictionary with fixed kernel, start, host, sockets, and jobs sections.

        Raises:
            - nothing
        """
        return { "kernel": { "version": "0.0.1", "process_id": 4121, "started_at": "2026-12-01T12:00:00-05:00", "settings_sha256": "0" * 64,
                             "settings_changed_since_start": False, "invariants": [], "previous_run": { "stopped_at": "2026-12-01T11:00:00-05:00", "reason": "restart" } },
                 "start": { "reattached": 12, "resume_pending": 2, "crash_looping": [], "upgrade_pending": [], "schema_migrated_from": None },
                 "host": { "class": "test", "persona_account_privileged": True, "can_scope": False, "slice_bound": True,
                           "oomd": { "active": True, "user_service_pressure": "kill" }, "memory": { "total_bytes": 0 } },
                 "sockets": { "connected": 14, "total": 14, "frame_kinds": {} }, "jobs": [ { "name": "memento.verify", "last_run": None, "next_run": None, "last_status": None } ], "engine_account": None }

    def add_row( self, persona_id, role="implementer", **changes ):
        """
        Insert a persona row into the registry and flush it.

        Populates the remaining PersonaRow fields with default values and applies overrides from changes.

        Ensures:
            - The new PersonaRow is stored under persona_id in self.registry.rows.
            - The registry is flushed and the created PersonaRow is returned.

        Raises:
            - nothing
        """
        row = PersonaRow( persona_id, role, "agy", "fable-5.1-high", "uhw", "agy.cli@uhw.deepily.ai", "/w", **changes )
        self.registry.rows[ persona_id ] = row
        self.registry.flush()
        return row

    def client( self, headers=None, peer=None ):
        """
        Return an async HTTP client bound to the test ASGI application.

        Uses `http://kernel` as the base URL and suppresses unhandled application exceptions in the transport. Defaults to the operator headers when `headers` is omitted or falsy.

        Ensures:
            - returns an `httpx.AsyncClient` backed by `httpx.ASGITransport` for `self.application`
            - passes `peer` as the transport client address

        Raises:
            - nothing
        """
        return httpx.AsyncClient( transport=httpx.ASGITransport( app=self.application, raise_app_exceptions=False, client=peer ), base_url="http://kernel", headers=headers or OPERATOR )

    async def finish( self ):
        """
        Wait for all background service tasks to complete.

        Ensures:
            - All tasks in `self.services.tasks` have completed.
            - Exceptions raised by those tasks are suppressed.

        Raises:
            - nothing
        """
        if self.services.tasks: await asyncio.gather( *self.services.tasks, return_exceptions=True )


def run( coroutine ):
    """
    Execute a coroutine to completion in a new asyncio event loop.

    Requires:
        - coroutine is an awaitable coroutine object.
        - No asyncio event loop is currently running in the calling thread.

    Ensures:
        - Returns the result produced by the coroutine.

    Raises:
        - RuntimeError when called from a thread with a running event loop.
        - Exception propagated from the coroutine if it fails.
    """
    return asyncio.run( coroutine )


# ---------------------------------------------------------------- Contract-1: one body shape

def test_contract_1_every_route_driven_into_each_refusal_it_can_make_has_one_body_shape( tmp_path ):
    """
    Verify every catalogue refusal returns one error envelope and logs refusal records.

    Drives API routes into every code in the error catalogue using a temporary harness. Checks HTTP status, retryable flags, message formatting, version details, and kernel audit events.

    Requires:
        - `tmp_path` is a writable directory provided by pytest.

    Ensures:
        - Every code in the error catalogue is triggered and returns the error envelope shape.
        - Refusal and version-refusal events are recorded on the kernel harness.

    Raises:
        - AssertionError when any response body, status code, or kernel record mismatches.
    """
    async def go():
        """
        Exercise each API error code and verify its response envelope.

        Ensures:
            - Returns `(seen, harness)` mapping each tested error code to its error payload.
            - Finishes both the main harness and the temporary idempotency harness before returning.

        Raises:
            - AssertionError when any response status, error envelope, or catalogue entry mismatches.
        """
        harness, seen = Harness( tmp_path, size_cap=2 ), {}
        harness.add_row( "aaaaaaaa", role="manager" )
        harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa" )
        harness.add_row( "cccccccc", state="closed", closed_at=5.0 )
        harness.add_row( "dddddddd", state="dismissing" )
        async def expect( code, status, method, path, headers=None, on=None, peer=None, **kwargs ):
            """
            Send a request and assert that it returns the expected error payload.

            Uses `on` when provided and otherwise falls back to the enclosing `harness`.
            Skips the catalogue and trailing-period checks for `admission_refused`.

            Requires:
                - `code` is a key in the error catalogue or equals `admission_refused`.

            Ensures:
                - The response status matches `status`.
                - The JSON body contains only an `error` object with `code`, `message`, `retryable`, and `detail`.
                - The error payload is stored in `seen` under `code` and returned.

            Raises:
                - AssertionError when the status, envelope shape, catalogue entry, or message format fails.
            """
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
    """
    Verify that reusing an idempotency key with a different body returns a 409 conflict.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The first request to `/personas` returns HTTP 202.
        - The second request with the same idempotency key and a different body returns HTTP 409 with error code `state_conflict`.
        - The harness registry contains exactly one row.

    Raises:
        - AssertionError when any status code, error code, or registry row count assertion fails.
    """
    async def go():
        """
        Post two persona requests with the same idempotency key and different payloads.

        Ensures:
            - returns a tuple of the first response, second response, and finished harness.

        Raises:
            - nothing
        """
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
    """
    Verify the generated OpenAPI schema keeps all committed contract items.

    Requires:
        - `tmp_path` is a writable directory for the test harness.
        - `CONTRACT_FILE` exists and contains valid JSON.

    Ensures:
        - No items from the committed contract are missing from the generated schema.
        - The generated schema includes `POST /personas` and `PersonaRow.reported_model`.

    Raises:
        - AssertionError when any committed contract item is removed or required items are missing.
    """
    harness   = Harness( tmp_path )
    generated = harness.application.openapi()
    committed = json.loads( CONTRACT_FILE.read_text() )
    assert find_removed_contract_items( committed, generated ) == []
    assert "POST /personas" in collect_contract_items( generated ) and "PersonaRow.reported_model" in collect_contract_items( generated )
    for route in ( "GET /engines", "POST /engines/{binary}/vet" ):
        assert route in collect_contract_items( committed ), f"the contract file lacks {route}"
        assert route in collect_contract_items( generated ), f"the generated schema lacks {route}"


def test_contract_3_a_removed_path_field_or_status_fails_unless_the_number_rose( tmp_path ):
    """
    Verify that removed contract paths and schema fields are detected while additions pass.

    Deletes a path and a schema property from a copy of the committed contract, then checks both directions of `find_removed_contract_items`.

    Requires:
        - `tmp_path` is a writable temporary directory for `Harness`.
        - `CONTRACT_FILE` exists and contains valid JSON with the expected path and schema property.

    Ensures:
        - Removing a path or schema property reports both items in `find_removed_contract_items`.
        - Adding the same items back reports an empty list.

    Raises:
        - `AssertionError` when removed items are missed or additions are flagged.
    """
    harness   = Harness( tmp_path )
    committed = json.loads( CONTRACT_FILE.read_text() )
    mutated   = json.loads( json.dumps( committed ) )
    del mutated[ "paths" ][ "/personas/{persona_id}/respin" ]
    del mutated[ "components" ][ "schemas" ][ "PersonaRow" ][ "properties" ][ "reported_model" ]
    removed = find_removed_contract_items( committed, mutated )
    assert "POST /personas/{persona_id}/respin" in removed and "PersonaRow.reported_model" in removed
    assert find_removed_contract_items( mutated, committed ) == []                      # an addition is free


def test_contract_3_the_committed_file_is_for_the_number_the_kernel_speaks():
    """
    Verify the committed contract file exists and matches the kernel API version.

    Ensures:
        - The contract file name matches the expected pattern for the current API version.
        - The contract file exists on disk.

    Raises:
        - AssertionError when the contract file is missing or has an unexpected name.
    """
    assert CONTRACT_FILE.name == f"control-api.contract-{API_VERSION}.json" and CONTRACT_FILE.exists()


def test_contract_3_a_declared_contract_outside_the_range_is_426_and_a_missing_header_is_taken( tmp_path ):
    """
    Verify API version negotiation for missing and out-of-range client headers.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - A request without a Lupin-Client header returns HTTP 200 and the lupin-kernel-api version range header.
        - A request declaring an API version outside the supported range returns HTTP 426 with version details.

    Raises:
        - AssertionError when either response status, header, or error detail does not match.
    """
    async def go():
        """
        Fetch `/personas` with no headers and with an older `Lupin-Client` header.

        Requires:
            - `tmp_path` is bound in the enclosing test scope.

        Ensures:
            - returns a tuple of responses for the bare request and the `console/9 api=7` request.

        Raises:
            - nothing
        """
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
    """
    Verify POST /personas returns 202 before provisioning finishes.

    Requires:
        - tmp_path is a writable directory provided by pytest.

    Ensures:
        - POST /personas replies with HTTP 202 in under 0.25 seconds.
        - Returned rows report provisioning state, 8-hex persona IDs, and the model override.
        - Waiting for idle observes idle state and spawned status.
        - Both personas finish provisioning and emit a fleet.admitted record for actor cli.

    Raises:
        - AssertionError when any response, timing, provisioning, or kernel record check fails.
    """
    async def go():
        """
        Post two personas, verify asynchronous provisioning, and wait for idle state.

        Creates a harness with a 0.3s provisioning delay and posts two implementer personas. Asserts the 202 reply returns before provisioning finishes and the first persona reaches idle.

        Ensures:
            - returns the finished harness and the two persona rows from the POST response

        Raises:
            - AssertionError when the status, timing, persona fields, or idle check fails
        """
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
    """
    Verify slow provisioning returns immediately and repeated keys stay idempotent.

    Sends two identical persona requests with a 2.5-second provisioning delay and cancels background tasks afterward.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - Both requests to `/personas` return HTTP 202 with identical JSON bodies in under two seconds.
        - The registry holds one row and the kernel records one `fleet.admitted` event.

    Raises:
        - AssertionError when timing, status, payload, or record-count assertions fail.
    """
    async def go():
        """
        Send two identical persona requests with a shared idempotency key.

        Uses a test harness with a 2.5 second provisioning delay. Cancels all
        background service tasks and finishes the harness before returning.

        Ensures:
            - Returns the first response, the repeat response, elapsed seconds, and the harness.

        Raises:
            - nothing
        """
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
    """
    Verify overlong idempotency keys fail with 400 and expired keys are not replayed.

    Sends a 129-character key to /personas and checks for a malformed_request error.
    Expires the cached entry for a valid key, repeats the request, and checks that a second persona row is created.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - The 129-character key yields HTTP 400 with error code malformed_request.
        - Both requests with the expired key yield HTTP 202 and produce two registry rows.

    Raises:
        - AssertionError when a response status, error code, or registry row count does not match.
    """
    async def go():
        """
        Exercise oversized and expired idempotency keys against the personas endpoint.

        Sends an oversized key, records a valid key, expires all cached idempotency entries, and replays the valid key.

        Ensures:
            - Returns the three responses and the finished harness as a four-tuple.
            - All cached idempotency entries have their expiry timestamp set to zero before the replay.

        Raises:
            - nothing
        """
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
    """
    Verify persona list filtering and state-wait timeout handling.

    Requires:
        - tmp_path is a writable directory for the test harness.

    Ensures:
        - Unfiltered list requests return all three personas in the hierarchy.
        - Filtering by manager_id returns direct reports, and subtree includes descendants.
        - Waiting for an unreached state returns the current row after the timeout.
        - A timeout value of 61 seconds fails with HTTP 422 on the timeout field.

    Raises:
        - nothing
    """
    async def go():
        """
        Query persona hierarchy and wait_for endpoints against a three-persona harness.

        Seeds a three-level management chain under tmp_path and issues five HTTP requests.
        Measures elapsed monotonic time for the 0.3-second wait_for request.

        Requires:
            - tmp_path is a writable directory from the enclosing test scope.

        Ensures:
            - Returns a 6-tuple of (everyone, direct, deep, held, waited, bad).
            - everyone, direct, and deep are the rows lists from /personas responses.
            - held and bad are raw HTTP responses from /personas/cccccccc.
            - waited is the elapsed monotonic time in seconds for the held request.

        Raises:
            - nothing
        """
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
    """
    Verify pressure reads as unknown when unmeasured and as written when measured.

    Checks both the list endpoint and the single-persona endpoint for an unmeasured row.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Unmeasured rows return status unknown with reason `no_usage` and null ratio and measured_at.
        - A row with no `memory` is answered with every figure null, `unknown`, or `uncapped` when it is not capped.
        - A reading stored without `reason` is answered with one, and no stored row is changed.
        - Measured rows return the stored ratio, status, and measured_at values.

    Raises:
        - AssertionError when any returned pressure payload differs from the expected dict.
    """
    async def go():
        """
        Fetch persona list and single persona detail from a seeded test harness.

        Ensures:
            - Seeds two idle personas: one without pressure and one with pressure metrics.
            - Returns a tuple of the `/personas` rows list and the `/personas/aaaaaaaa` JSON payload.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", state="idle" )
        harness.add_row( "bbbbbbbb", state="idle", pressure={ "ratio": 0.5, "status": "ok", "measured_at": 1.0 } )
        harness.add_row( "cccccccc", state="idle", capped=False, pressure={ "ratio": None, "status": "unknown", "measured_at": 2.0 } )
        async with harness.client( {} ) as client:
            listed = ( await client.get( "/personas" ) ).json()[ "rows" ]
            one    = ( await client.get( "/personas/aaaaaaaa" ) ).json()
        stored = harness.registry.get_row( "aaaaaaaa" )
        assert stored.pressure is None and stored.memory is None
        return listed, one
    listed, one = run( go() )
    assert listed[ 0 ][ "pressure" ] == one[ "pressure" ] == { "ratio": None, "status": "unknown", "reason": "no_usage", "measured_at": None }
    assert listed[ 1 ][ "pressure" ] == { "ratio": 0.5, "status": "ok", "reason": None, "measured_at": 1.0 }
    assert listed[ 2 ][ "pressure" ] == { "ratio": None, "status": "unknown", "reason": "window_unknown", "measured_at": 2.0 }
    missing = { "current_bytes": None, "anon_bytes": None, "peak_bytes": None, "cap_bytes": None, "ratio": None, "measured_at": None }
    assert listed[ 0 ][ "memory" ] == one[ "memory" ] == missing | { "status": "unknown" }
    assert listed[ 2 ][ "memory" ] == missing | { "status": "uncapped" }


def test_dismiss_answers_202_with_a_dismissing_row_and_the_work_runs_after_it( tmp_path ):
    """
    Verify persona dismissal returns 202, marks the row dismissing, and runs dismissal work.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The first delete request returns HTTP 202 with state `dismissing` and dismiss status `requested`.
        - A repeated delete request on the dismissing persona still returns HTTP 202.
        - The harness records the persona as dismissed after finishing background work.

    Raises:
        - AssertionError when any response status, payload field, or recorded dismissal mismatches.
    """
    async def go():
        """
        Send two DELETE requests for an idle persona and return both responses and the harness.

        Requires:
            - tmp_path is a valid temporary directory from the enclosing test.

        Ensures:
            - Adds an idle persona with ID "bbbbbbbb" to a new Harness.
            - Sends two DELETE /personas/bbbbbbbb requests and finishes the harness.
            - Returns (response, again, harness).

        Raises:
            - nothing
        """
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
    """
    Verify respin accepts valid triggers and rejects invalid or conflicting ones.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - Each of the five valid triggers returns HTTP 202 with state set to respinning.
        - All five triggers are recorded on the harness in request order.
        - An unknown trigger returns HTTP 422 naming the trigger field in the error detail.
        - A repeat respin request with an empty body returns HTTP 409.

    Raises:
        - AssertionError when any response status, payload, or recorded trigger differs from expected.
    """
    async def go():
        """
        Post valid, invalid, and default respin trigger payloads to the API.

        Ensures:
            - Seeds one idle persona row for each of the five valid triggers.
            - Sends one respin request per valid trigger, one with an invalid trigger, and one with an empty body.
            - Shuts down the harness before returning `(replies, bad, default, harness, triggers)`.

        Raises:
            - nothing
        """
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


def test_respin_of_a_busy_persona_waits_unless_now_is_sent( tmp_path ):
    """
    Verify the route waits for a busy persona's turn and cuts only when the body says `now`.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - a busy persona without `now` is answered 202 with `waiting: true`, stays `busy`, and `begin_respin` gets `wait_for_turn_end`.
        - a busy persona with `now: true` is answered 202 without `waiting`, set `respinning`, and `begin_respin` gets no wait.
        - an idle persona is answered without `waiting` and set `respinning`.

    Raises:
        - AssertionError when an answer, a state, or a call differs.
    """
    async def go():
        """
        Post the three requests to three seeded rows.

        Ensures:
            - returns the replies, the harness, and the rows' states.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        harness.add_row( "00000001", state="busy" )
        harness.add_row( "00000002", state="busy" )
        harness.add_row( "00000003", state="idle" )
        async with harness.client() as client:
            waits = await client.post( "/personas/00000001/respin", json={} )
            cuts  = await client.post( "/personas/00000002/respin", json={ "now": True } )
            idles = await client.post( "/personas/00000003/respin", json={} )
        await harness.finish()
        return waits, cuts, idles, harness
    waits, cuts, idles, harness = run( go() )
    assert waits.status_code == 202 and waits.json()[ "waiting" ] is True and waits.json()[ "state" ] == "busy"
    assert cuts.status_code == 202 and "waiting" not in cuts.json() and cuts.json()[ "state" ] == "respinning"
    assert idles.status_code == 202 and "waiting" not in idles.json() and idles.json()[ "state" ] == "respinning"
    assert harness.respun_waiting == [ ( "00000001", "operator" ) ] and len( harness.respun ) == 3


# ---------------------------------------------------------------- Contract-7: reads that wait for nothing

def test_contract_7_health_answers_while_the_registry_lock_is_held_and_status_shows_the_start( tmp_path ):
    """
    Verify /health and persona reads bypass the registry lock and /status reports state.

    Holds the registry lock while requesting /health and a persona row, then checks
    the /status payload and persona field coverage.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - /health and /personas/aaaaaaaa respond within two seconds while the registry lock is held.
        - /health returns the expected readiness, version, process, and start fields.
        - /status returns the kernel, start, host, fleet, sockets, and jobs sections.
        - /personas/aaaaaaaa includes every required persona row field.

    Raises:
        - AssertionError when any response payload or field check fails.
    """
    async def go():
        """
        Fetch health, persona, and status responses across a registry lock hold.

        Seeds a test harness with one idle and one busy persona.
        Requests `/health` and `/personas/aaaaaaaa` with a two-second timeout while holding the registry lock, then requests `/status`.

        Ensures:
            - returns a three-tuple of HTTP responses for `/health`, `/personas/aaaaaaaa`, and `/status`

        Raises:
            - asyncio.TimeoutError when `/health` or `/personas/aaaaaaaa` does not respond within two seconds
        """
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
    assert status.status_code == 200 and set( document ) == { "kernel", "start", "host", "fleet", "sockets", "jobs", "engine_account" }
    assert document[ "start" ][ "reattached" ] == 12 and document[ "host" ][ "oomd" ][ "active"] is True and document[ "jobs" ][ 0 ][ "name" ] == "memento.verify"
    assert document[ "fleet" ] == { "by_state": { "idle": 1, "busy": 1 }, "running": 2, "size_cap": 14, "skeleton_crew": False }
    assert document[ "kernel" ][ "state" ] == "ready" and "settings_sha256" in document[ "kernel" ] and "config_sha256" not in document[ "kernel" ]
    assert ( document[ "kernel" ][ "api_version" ], document[ "kernel" ][ "api_minimum" ] ) == ( API_VERSION, API_MINIMUM )      # plan row K1
    contract = ( "persona_id role engine engine_version model reported_model project sender_id manager_id state topic voice_persona host billing workspace log_dir cgroup_path "
                 "created_at updated_at last_event_at idle_since hibernated_at closed_at closed_reason harvested_at harvested_by pressure memory capped owed hold stalled "
                 "pokes_this_episode crash_looping crash_count crashed_at resume_reason settings client_api upgrade_pending spawn dismiss open_call process_id conversation_id "
                 "turn_count planning_is_prompting_commit mandates_sha256 stopped_at stopped_in_turn interrupted_block" ).split()
    assert [ name for name in contract if name not in row.json() ] == []                    # every row field of Section 10.3 is present


def test_status_is_the_operators_page( tmp_path ):
    """
    Verify that a persona request to /status is refused as operator-only.

    Ensures:
        - A persona request to /status returns HTTP 403 with error code operator_only.

    Raises:
        - AssertionError when the status code is not 403 or the error code differs.
    """
    async def go():
        """
        Send a GET request to `/status` using a seeded test harness.

        Ensures:
            - Returns the HTTP response from `/status` for the seeded `aaaaaaaa` row.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa" )
        async with harness.client( PERSONA( "aaaaaaaa" ) ) as client: return await client.get( "/status" )
    refused = run( go() )
    assert refused.status_code == 403 and refused.json()[ "error" ][ "code" ] == "operator_only"


def test_the_kernel_states_answer_as_the_contract_says( tmp_path ):
    """
    Verify HTTP responses for the starting and stopping kernel states.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Starting state serves /health with 200 and rejects /personas with 503.
        - Stopping state serves /personas reads with 200 and rejects persona creation with 503.

    Raises:
        - AssertionError when any response status, header, or error code mismatches.
    """
    async def go():
        """
        Exercise health and persona endpoints during starting and stopping states.

        Ensures:
            - returns a 4-tuple of responses: starting health, starting list, stopping list, and stopping spawn
            - queries /health and /personas while the harness state is "starting"
            - queries /personas and posts an implementer persona while the harness state is "stopping"

        Raises:
            - nothing
        """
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
    """
    Verify persona patch requests handle settings, validation, permissions, and audits.

    Ensures:
        - Each valid setting update returns HTTP 200, and a null value clears the override.
        - Unknown fields, invalid values, and missing managers return HTTP 422 with error details.
        - Topics longer than 64 characters are truncated to 64 characters.
        - Personas can patch their own topic, while sibling and operator-only patches return HTTP 403.
        - Setting and reassignment audit records capture the expected keys, values, and actors.

    Raises:
        - AssertionError when any response status, payload, or audit record mismatches expectations.
    """
    async def go():
        """
        Exercise persona update requests for settings, topic, and manager changes.

        Creates a manager and subordinate persona in a test harness, then sends valid and invalid update requests.

        Ensures:
            - Returns the harness, tested setting values, and nine HTTP responses for subsequent assertions.

        Raises:
            - AssertionError when any valid setting update fails to return HTTP 200 with the expected value.
        """
        harness = Harness( tmp_path )
        harness.add_row( "aaaaaaaa", role="manager" )
        harness.add_row( "bbbbbbbb", manager_id="aaaaaaaa" )
        values = { "inbox.rider": True, "inbox.grade_dms": False, "turn_end.pokes": False, "pressure.action": "advise", "memory.action": "respin", "watch.held_turn_action": "interrupt" }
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
    """
    Verify that PATCH /personas rejects non-object and invalid JSON bodies.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Both a JSON array body and invalid JSON bytes return HTTP 400.
        - The array body response reports the error code malformed_request.

    Raises:
        - AssertionError when either response does not match the expected status or error code.
    """
    async def go():
        """
        Send two PATCH requests with invalid JSON payloads to a seeded persona.

        Seeds persona "bbbbbbbb" in a test harness, then sends a JSON list body
        and an operator-authenticated request with invalid JSON bytes.

        Ensures:
            - Returns a tuple containing both HTTP responses in request order.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        harness.add_row( "bbbbbbbb" )
        async with harness.client() as client:
            return ( await client.patch( "/personas/bbbbbbbb", json=[ 1 ] ) ), ( await client.patch( "/personas/bbbbbbbb", content=b"nope", headers={ **OPERATOR, "content-type": "application/json" } ) )
    listed, broken = run( go() )
    assert listed.status_code == broken.status_code == 400 and listed.json()[ "error" ][ "code" ] == "malformed_request"


# ---------------------------------------------------------------- Contract-10: send

def test_contract_10_a_send_to_each_row_of_the_table_says_where_it_went_and_loses_nothing( tmp_path ):
    """
    Verify message posting dispositions, error codes, and delivery across persona states.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - Accepted sends return the expected disposition for idle, busy, hibernated, crash-looping, and full-capacity states.
        - Rejected sends return 409 for closed personas, 422 for bad channels or unknown fields, 400 for empty payloads, and 403 for persona callers.
        - Every accepted message is delivered under its returned message ID with the expected channel and queued position.

    Raises:
        - AssertionError when any response status, disposition, error payload, or delivery check fails.
    """
    async def go():
        """
        Exercise persona message posting across states and invalid payloads.

        Seeds five personas in distinct lifecycle states and posts message requests to them. Covers normal delivery, capacity deferral, closed targets, bad channels, missing text, unknown fields, and persona headers.

        Ensures:
            - returns the harness, a dict of responses by persona name, and six individual responses.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        harness.add_row( "run00000", state="idle", process_id=10 )
        harness.add_row( "que00000", state="busy", process_id=11 )
        harness.add_row( "wak00000", state="hibernated", process_id=None )
        harness.add_row( "loop0000", state="idle", process_id=None, crash_looping=True )
        harness.add_row( "gone0000", state="closed", closed_at=7.0, closed_reason="dismissed" )
        async with harness.client() as client:
            replies = { name: await client.post( f"/personas/{name}/messages", json={ "text": f"to {name}" } ) for name in ( "run00000", "que00000", "wak00000", "loop0000" ) }
            harness.has_room = False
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
    """
    Verify that urgent messages clear the urgent flag for idle personas.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - An urgent post to an idle persona is delivered with `urgent` set to `False`.
        - An urgent post to a busy persona is delivered with `urgent` set to `True`.

    Raises:
        - AssertionError when the delivered urgency flags do not match `[False, True]`.
    """
    async def go():
        """
        Send urgent messages to an idle and a busy persona and return the harness.

        Ensures:
            - Returns a `Harness` with idle persona `run00000` and busy persona `que00000`.
            - Both personas receive an urgent message with text `"now"`.

        Raises:
            - nothing
        """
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
    """
    Verify interrupting a busy engine applies a default hold and lifts it on human input.

    Ensures:
        - Interrupting a busy session returns 200 with interrupting state and logs a 900-second operator hold.
        - The registry row records an operator hold covering all callers for up to 900 seconds.
        - Posting a subsequent message delivers the interruption notice with the new text. The hold's lift is the host's delivery, tested with it.
        - Interrupting an idle session returns false for the interrupted flag.

    Raises:
        - AssertionError when any assertion fails.
    """
    async def go():
        """
        Exercise interrupt, respawn, and message delivery on a live persona session.

        Starts a session holding an open tool call, posts an interrupt, waits for
        respawn, sends a follow-up message, and posts a second interrupt. Stops the
        session before returning captured responses, logs, and hold states.

        Ensures:
            - Returns the interrupt and message responses, initial and final hold
              states, interrupt log entries, and second stdin message content.
            - Stops the session before returning.

        Raises:
            - nothing
        """
        engine  = SessionHarness( tmp_path )
        session = engine.session
        harness = Harness( tmp_path )
        harness.add_row( "a1b2c3d4", state="idle", process_id=10 )
        session.collaborators.write_row = harness.registry.build_row_writer( "a1b2c3d4" )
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
        await session.stop()
        return reply, hold, lifted, second, interrupted, opened
    reply, hold, lifted, second, interrupted, opened = run( go() )
    assert reply.status_code == 200 and reply.json()[ "interrupted" ] is True and reply.json()[ "state" ] == "interrupting"
    assert hold[ "reason" ] == "interrupted by the operator" and hold[ "by" ] == "operator" and hold[ "covers" ] == "all" and 800 < hold[ "until" ] - time.time() <= 900
    assert interrupted == [ { "cause": "operator", "open_call_id": "4", "actor": { "kind": "operator", "name": "cli", "identity": "declared" }, "hold_seconds": 900 } ]
    assert lifted.json()[ "disposition" ] == "running"
    assert re.search( r"\[kernel \d\d:\d\d:\d\d\] Your previous turn was interrupted by the operator during the tool call `run_command`\. that is enough", opened )
    assert opened.startswith( "[inbox: 2 messages" ) and opened.endswith( "\ncarry on" )
    assert second.json() == { "interrupted": False, "state": "idle" } or second.json()[ "interrupted" ] is False


def test_contract_6_interrupting_without_a_hold_and_interrupting_what_is_not_busy( tmp_path ):
    """
    Verify interrupt handling for non-busy personas, zero holds, and invalid requests.

    Ensures:
        - Idle and dismissing personas return interrupted as False, and the idle persona creates no hold.
        - Closed personas return HTTP 409 with error code persona_closed.
        - Negative hold_seconds and out-of-range wait parameters return HTTP 422.
        - Persona-authenticated callers receive HTTP 403.

    Raises:
        - AssertionError when any response status, payload, or hold state fails verification.
    """
    async def go():
        """
        Seed three personas and issue six interrupt requests across states and parameters.

        Ensures:
            - returns the harness and the six interrupt responses in request order

        Raises:
            - nothing
        """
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
    """
    Verify POST /personas rejects non-key-form voice names with 422 and no side effects.

    Tests both top-level voice_persona and overrides.voice_preference entries, including the * wildcard.

    Ensures:
        - Non-key-form values return 422 with an invalid_value error and field detail.
        - Valid key-form values and the * wildcard return 202.
        - Refused requests add no registry rows and no fleet.admitted kernel records.

    Raises:
        - AssertionError when any response status, error payload, or state check fails.
    """
    async def go():
        """
        Post four persona voice payloads to /personas and shut down the test harness.

        Ensures:
            - Returns a tuple of the finished harness and the four HTTP responses.
            - Stops the harness before returning.

        Raises:
            - nothing
        """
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
    """
    Verify that no Python file in the package imports unicodedata.

    Ensures:
        - No Python file under the package root contains an import or from statement for unicodedata.

    Raises:
        - AssertionError when any Python file under the package root matches a unicodedata import.
    """
    package = get_package_root()
    pattern = re.compile( r"^\s*(import|from)\s+unicodedata\b", re.MULTILINE )
    assert [ path.name for path in package.rglob( "*.py" ) if pattern.search( path.read_text( encoding="utf-8" ) ) ] == []


# ---------------------------------------------------------------- the callers and the overrides

def test_an_override_the_template_does_not_admit_is_refused_by_name_before_admission( tmp_path ):
    """
    Verify persona creation rejects invalid overrides and payloads before admission.

    Requires:
        - tmp_path is a writable temporary directory for the test harness.

    Ensures:
        - An unknown override returns HTTP 422 with an unknown_field error naming the field.
        - A zero count returns HTTP 422 referencing the count field.
        - An extra top-level field returns an unknown_field error.
        - A missing role returns HTTP 400.
        - No rows are written to the harness registry.

    Raises:
        - AssertionError when any response status, error payload, or registry state mismatches.
    """
    async def go():
        """
        Post four invalid persona payloads to the API and return the harness and responses.

        Ensures:
            - Returns a tuple of the harness and the four HTTP responses in request order.
            - Sends payloads with an unknown override, zero count, extra field, and missing role.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        async with harness.client() as client:
            unknown = await client.post( "/personas", json={ "role": "implementer", "overrides": { "colour": "red" } } )
            zero    = await client.post( "/personas", json={ "role": "implementer", "count": 0 } )
            extra   = await client.post( "/personas", json={ "role": "implementer", "surprise": 1 } )
            norole  = await client.post( "/personas", json={ "count": 1 } )
        return harness, unknown, zero, extra, norole
    harness, unknown, zero, extra, norole = run( go() )
    assert unknown.status_code == 422 and unknown.json()[ "error" ] == { "code": "unknown_field", "message": "'colour' is not an override; the overrides are engine, model, project, brief, voice_preference, seed_memento, billing, fallback_model.", "retryable": False, "detail": { "field": "colour" } }
    assert zero.status_code == 422 and zero.json()[ "error" ][ "detail" ][ "field" ] == "count"
    assert extra.json()[ "error" ][ "code" ] == "unknown_field" and norole.status_code == 400 and harness.registry.rows == {}


def test_a_persona_the_scope_witnesses_is_a_persona_whatever_it_claims( tmp_path ):
    """
    Verify a persona row resolves as asserted on /whoami and returns 200 on /personas.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - GET /whoami returns kind "persona", name "bbbbbbbb", and identity "asserted".
        - GET /personas returns HTTP 200 for the persona client.

    Raises:
        - AssertionError when the /whoami payload or /personas status code does not match.
    """
    async def go():
        """
        Query `/whoami` and `/personas` using a harness seeded with persona `bbbbbbbb`.

        Ensures:
            - Returns a tuple of the `/whoami` JSON payload and the `/personas` status code.

        Raises:
            - nothing
        """
        harness = Harness( tmp_path )
        harness.add_row( "bbbbbbbb" )
        async with harness.client( PERSONA( "bbbbbbbb" ) ) as client:
            return ( await client.get( "/whoami" ) ).json(), ( await client.get( "/personas" ) ).status_code
    who, listed = run( go() )
    assert who == { "kind": "persona", "name": "bbbbbbbb", "identity": "asserted" } and listed == 200


def test_the_idempotency_store_keeps_only_what_the_setting_says( tmp_path ):
    """
    Verify idempotency reply expiry, lookup, and payload mismatch handling.

    Requires:
        - `tmp_path` is a writable temporary directory provided by pytest.

    Ensures:
        - Stored reply expiry matches `idempotency_minutes` within a five-second window.
        - Matching key, route, and payload return the stored status and body.
        - A `None` key returns `None`.
        - A mismatched payload for an existing key raises `KernelError`.

    Raises:
        - nothing
    """
    harness = Harness( tmp_path )
    harness.services.idempotency_minutes = 1
    api_module.keep_idempotent_reply( harness.services, "k", "POST /personas", { "a": 1 }, 202, { "rows": [] } )
    assert 55 < harness.services.idempotency[ "k" ][ 3 ] - time.time() <= 60
    assert api_module.find_idempotent_reply( harness.services, "k", "POST /personas", { "a": 1 } ) == ( 202, { "rows": [] } )
    assert api_module.find_idempotent_reply( harness.services, None, "POST /personas", {} ) is None
    with pytest.raises( KernelError ): api_module.find_idempotent_reply( harness.services, "k", "POST /personas", { "a": 2 } )


def test_a_manager_cannot_be_the_persona_or_in_its_subtree_and_only_the_chief_of_staff_has_none( tmp_path ):
    """
    Verify manager assignment rejects cycles and null managers for non-chief personas.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harness.

    Ensures:
        - Direct and deep subtree manager assignments return HTTP 422 on the `manager_id` field.
        - Clearing `manager_id` returns HTTP 422 for non-chief personas and HTTP 200 for the chief of staff.
        - Rejected updates leave existing `manager_id` values unchanged in the registry.

    Raises:
        - AssertionError when any response status, error field, or stored `manager_id` fails validation.
    """
    async def go():
        """
        Run manager-reassignment PATCH requests against a three-persona chain.

        Seeds a chief of staff, a manager, and a report, then patches manager links for direct cycle, deep cycle, and cleared-manager cases.

        Requires:
            - `tmp_path` is bound in the enclosing test scope.

        Ensures:
            - Returns `(harness, direct, deep, nobody, chief)` with the seeded harness and four responses.

        Raises:
            - nothing
        """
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
    """
    Verify open call metadata appears in persona responses and interrupt replies.

    Delivers a hold-tool message so a session holds an open tool call while busy. Checks that persona detail, list, and interrupt endpoints report the call ID, tool name, and non-negative age.

    Requires:
        - `tmp_path` is a writable temporary directory for the test harnesses.

    Ensures:
        - Persona detail, list, and interrupt responses include the active open call metadata.

    Raises:
        - AssertionError when any endpoint omits the open call or reports unexpected fields.
    """
    async def go():
        """
        Run a busy session, query persona endpoints, and interrupt it.

        Starts a session with a held tool call and waits until its registry row is busy. Queries the persona detail, list, and interrupt endpoints before stopping the session.

        Ensures:
            - Returns a tuple of HTTP responses for show, list, and interrupt.
            - Stops the session before returning.

        Raises:
            - nothing
        """
        engine  = SessionHarness( tmp_path )
        session = engine.session
        harness = Harness( tmp_path )
        harness.add_row( "a1b2c3d4", state="idle", process_id=10 )
        session.collaborators.write_row = harness.registry.build_row_writer( "a1b2c3d4" )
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


# ---------------------------------------------------------------- spawn overrides

def test_every_override_the_manifest_admits_gets_through_post_personas_fallback_model_included( tmp_path ):
    """
    Verify POST /personas admits every key of `manifest.OVERRIDE_KEYS`, with no second list.

    Requires:
        - tmp_path is a writable directory provided by pytest.

    Ensures:
        - `api.OVERRIDE_KEYS` is the very tuple of `manifest.OVERRIDE_KEYS`.
        - A spawn carrying one admitted key is never answered `unknown_field`, for every admitted key.
        - A key outside the list is still answered 422 `unknown_field`.

    Raises:
        - AssertionError when any key is refused as unknown or the unknown key is let through.
    """
    from uhw_kernel import manifest as manifest_module
    assert api_module.OVERRIDE_KEYS is manifest_module.OVERRIDE_KEYS and "fallback_model" in api_module.OVERRIDE_KEYS
    values = { "engine": "claude", "model": "opus-5.5-high", "project": "p", "brief": "b", "voice_preference": [ "*" ],
               "seed_memento": "m", "billing": "subscription", "fallback_model": "opus-5.5-high" }
    assert sorted( values ) == sorted( manifest_module.OVERRIDE_KEYS )                 # the table above misses no admitted key

    async def go():
        """
        Post one spawn per admitted key and one with an unknown key, then stop the harness.

        Ensures:
            - Returns a dict of key to response, with the unknown key under `bogus`.

        Raises:
            - nothing
        """
        harness  = Harness( tmp_path )
        answers  = {}
        async with harness.client() as client:
            for key, value in values.items():
                answers[ key ] = await client.post( "/personas", json={ "role": "implementer", "overrides": { key: value } } )
            answers[ "bogus" ] = await client.post( "/personas", json={ "role": "implementer", "overrides": { "bogus": "x" } } )
        await harness.finish()
        return answers
    answers = run( go() )
    for key in values:
        refused_as_unknown = answers[ key ].status_code == 422 and answers[ key ].json()[ "error" ][ "code" ] == "unknown_field"
        assert not refused_as_unknown, f"{key} was refused as unknown_field: {answers[ key ].text}"
    assert answers[ "bogus" ].status_code == 422 and answers[ "bogus" ].json()[ "error" ][ "code" ] == "unknown_field"
