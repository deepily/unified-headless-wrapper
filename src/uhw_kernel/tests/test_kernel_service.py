"""
Tests for the kernel service startup, serving, and shutdown paths using fakes.

Covers the registry, the one-kernel socket check, and the reattach plan. Also verifies socket binding, readiness signaling, and both stop and restart shutdowns.
"""
import asyncio
import fcntl
import json
import math
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import types
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo

import httpx
import pytest

from uhw_kernel import job_table, kernel_service
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.kernel_service import ( ServiceRefused, apply_start_plan, claim_socket, prepare_service, probe_kernel, read_previous_run,
                                        serve_kernel )
from uhw_kernel.jobs import run_action
from uhw_kernel.lifecycle import DescriptorStore, build_descriptor_names
from uhw_kernel.registry import SCHEMA_VERSION, PersonaRow, Registry
from uhw_kernel.session_log import LogSettings
from uhw_kernel.tests.test_api import FakeReader
from uhw_kernel.tests.project_paths import get_source_root

ZONE = ZoneInfo( "America/New_York" )


def build_state():
    """
    Build a test kernel state namespace with stubbed runtime and card poster.

    Ensures:
        - Returns a types.SimpleNamespace populated with test defaults, a FakeReader, and a shared pending_cards list.

    Raises:
        - nothing
    """
    runtime = types.SimpleNamespace( log_settings=LogSettings( 64, 1024 ), host_config=types.SimpleNamespace( total_bytes=1 ), stop_drain_seconds=1, stop_grace_seconds=1, turn_end=None )
    pending = []
    return types.SimpleNamespace( card_poster=CardPoster( "http://lupin.test", "owner@example.org", "key", pending ), runtime=runtime, settings_sha256="0" * 64, values={ "kernel host class": "test", "kernel gate reader": "strings", "kernel interrupt hold seconds": 900, "kernel turn end hold max seconds": 14400, "kernel idempotency minutes": 10,
                                                                                  "kernel host memory sample seconds": 15, "kernel host memory log minutes": 10,
                                                                                  "kernel log retain minutes": 20160, "kernel log persona max megabytes": 128,
                                                                                  "kernel job memento verify enabled": False, "kernel job archive sweep enabled": False,
                                                                                  "kernel archive retention days": 30 },
                                  account_privileged=False, admission_reader=FakeReader(), monitor=None, pending_cards=pending, pairs={ "app timezone": "America/New_York", "kernel lupin url": "http://lupin.test", "kernel lupin key file": "/home/test/.lupin/test.key" }, root="/lupin" )


def build_fields():
    """
    Return a default status-field dictionary for kernel service tests.

    Ensures:
        - Returns a new dict with default version, invariant, run, migration, and slice fields.

    Raises:
        - nothing
    """
    return { "version": "0.0.1", "invariants": [], "previous_run": None, "reattached": 0, "resume_pending": 0, "crash_looping": [],
             "schema_migrated_from": None, "slice_bound": True, "oomd": { "active": False, "user_service_pressure": None }, "start_reason": None }


def build_row( persona_id, **changes ):
    """
    Build a PersonaRow fixture with default implementer fields and optional overrides.

    Requires:
        - persona_id is a valid identifier accepted by PersonaRow.
        - changes holds keyword arguments accepted by PersonaRow.

    Ensures:
        - Returns a PersonaRow with default implementer fields, idle state, and applied changes.

    Raises:
        - TypeError when changes contains unknown or duplicate keyword arguments for PersonaRow.
    """
    return PersonaRow( persona_id, "implementer", "agy", "m", "uhw", "agy.cli@uhw.deepily.ai", "/w", **{ "state": "idle", **changes } )


def build_store( environment=None ):
    """
    Build a DescriptorStore with a recording sender and its captured messages list.

    Ensures:
        - Returns a tuple of `(store, sent)` where `sent` collects `(text, descriptors)` pairs passed to the sender.
        - Uses an empty dict when `environment` is omitted or falsy.

    Raises:
        - nothing
    """
    sent = []
    return DescriptorStore( environment or {}, sender=lambda text, descriptors: sent.append( ( text, descriptors ) ) ), sent


def build_socket_directory():
    """
    Create a temporary directory for a short socket path.

    Uses tempfile.mkdtemp() so the socket path stays short.

    Ensures:
        - Returns the path to a newly created temporary directory.

    Raises:
        - OSError when creating the temporary directory fails.
    """
    return tempfile.mkdtemp()      # a socket path must stay short


def test_a_dead_socket_file_is_removed_and_a_missing_one_is_left_alone():
    """
    Verify claim_socket ignores a missing path and removes a dead socket file.

    Uses a stub probe returning None to simulate a stale socket file after creating an empty file at the target path.

    Ensures:
        - claim_socket succeeds when the socket path does not exist.
        - claim_socket deletes the file when the probe reports no live listener.

    Raises:
        - AssertionError when the dead socket file remains on disk.
    """
    path = os.path.join( build_socket_directory(), "kernel.sock" )
    claim_socket( path )
    Path( path ).write_text( "" )
    os.utime( path, ( 1, 1 ) )                                    # long dead: older than the starting grace
    claim_socket( path, probe=lambda given: None )
    assert not os.path.exists( path )


def test_a_socket_bound_but_not_yet_listening_is_not_removed_when_its_kernel_starts_answering():
    """
    Verify claim_socket spares a fresh socket whose kernel is between bind and listen.

    Uses a probe that is refused twice, as a bound but not listening socket refuses, then answers with process 4121.

    Ensures:
        - claim_socket waits and probes again while the file is within the starting grace.
        - claim_socket then raises ServiceRefused naming process 4121.
        - The socket file remains on disk.

    Raises:
        - AssertionError when the live kernel's socket file was removed.
    """
    path    = os.path.join( build_socket_directory(), "kernel.sock" )
    answers = [ None, None, 4121 ]
    waits   = []
    with socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ) as bound: bound.bind( path )   # bound, not listening
    with pytest.raises( ServiceRefused, match="process 4121" ): claim_socket( path, probe=lambda given: answers.pop( 0 ), wait=waits.append )
    assert os.path.exists( path )
    assert len( waits ) == 2


def test_a_real_kernel_between_bind_and_listen_keeps_its_socket_when_a_second_kernel_claims_it():
    """
    Verify a kernel that binds, pauses, then listens keeps its socket by default.

    Uses a real Unix socket, bound at once and listening 0.3 seconds later, as a starting kernel does.
    It uses no stub probe and no grace or wait argument, so it names nothing the repair added.

    Ensures:
        - claim_socket raises ServiceRefused naming process 4242 once the kernel listens.
        - The kernel's socket file remains on disk and the kernel accepts a connection.

    Raises:
        - AssertionError when the live kernel's socket file was removed.
    """
    path   = os.path.join( build_socket_directory(), "kernel.sock" )
    server = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
    server.bind( path )                                           # bound, not listening: a connection is refused

    def serve_after_a_pause():
        """Ensures: listens after 0.3 seconds, then answers one `/health` request with process 4242."""
        threading.Event().wait( 0.3 )
        server.listen()
        connection, _ = server.accept()
        with connection:
            connection.recv( 4096 )
            connection.sendall( b'HTTP/1.0 200 OK\r\n\r\n{"process_id": 4242}' )

    thread = threading.Thread( target=serve_after_a_pause, daemon=True )
    thread.start()
    try:
        with pytest.raises( ServiceRefused, match="process 4242" ): claim_socket( path )
        assert os.path.exists( path )
    finally:
        thread.join( timeout=5 )
        server.close()


def test_a_dead_socket_file_dated_ahead_of_the_clock_is_removed_within_the_grace():
    """
    Verify a dead socket file with a future timestamp cannot extend the wait past the grace.

    Dates the file one day ahead and uses a probe that never answers and a recording wait.

    Ensures:
        - claim_socket removes the file.
        - the seconds waited in total do not exceed the grace.

    Raises:
        - AssertionError when the file remains or the total wait exceeds the grace.
    """
    path   = os.path.join( build_socket_directory(), "kernel.sock" )
    Path( path ).write_text( "" )
    future = time.time() + 86400
    os.utime( path, ( future, future ) )
    waits  = []
    claim_socket( path, probe=lambda given: None, grace_seconds=0.5, wait=waits.append )
    assert not os.path.exists( path )
    assert sum( waits ) <= 0.5 + 1e-9


def test_a_fresh_socket_file_nobody_answers_on_is_removed_once_the_grace_has_passed():
    """
    Verify a fresh socket file that never answers is removed after the starting grace.

    Ensures:
        - claim_socket probes repeatedly, waiting between probes, then removes the file.

    Raises:
        - AssertionError when the file remains or no wait took place.
    """
    path = os.path.join( build_socket_directory(), "kernel.sock" )
    Path( path ).write_text( "" )
    waits = []
    claim_socket( path, probe=lambda given: None, grace_seconds=0.3, wait=lambda seconds: ( waits.append( seconds ), os.utime( path, ( 1, 1 ) ) ) )
    assert not os.path.exists( path )
    assert len( waits ) == 1


def test_a_live_kernel_on_the_socket_is_a_refusal_naming_its_process():
    """
    Verify claiming a socket held by a live process raises ServiceRefused.

    Ensures:
        - claim_socket raises ServiceRefused naming process 4121 when the probe reports a live holder.
        - The existing socket file remains on disk after the refusal.

    Raises:
        - nothing
    """
    path = os.path.join( build_socket_directory(), "kernel.sock" )
    Path( path ).write_text( "" )
    with pytest.raises( ServiceRefused, match="process 4121" ): claim_socket( path, probe=lambda given: 4121 )
    assert os.path.exists( path )


def test_probe_kernel_reads_nothing_from_a_path_nobody_listens_on():
    """
    Verify probe_kernel returns None for an unbound socket path.

    Ensures:
        - probe_kernel returns None when given a socket path with no listener.

    Raises:
        - AssertionError when probe_kernel does not return None.
    """
    assert probe_kernel( os.path.join( build_socket_directory(), "none.sock" ) ) is None


def write_record( path, timestamp, kind, data ):
    """Ensures: appends one compact JSON log line to path, as `SessionLog` writes it."""
    with open( path, "a" ) as handle:
        handle.write( json.dumps( { "timestamp": timestamp, "kind": kind, "data": data }, separators=( ",", ":" ) ) + "\n" )


def seed_started_record( log_directory ):
    """
    Write a `kernel.started` line into a segment older than any the kernel writes.

    Ensures:
        - the run that serves next counts as a previous run for the next start
    """
    os.makedirs( log_directory, exist_ok=True )
    write_record( os.path.join( log_directory, "2000.01.01-000000.jsonl" ), "2000-01-01T00:00:00.000000-05:00", "kernel.started", { "boot_id": "a" } )


def test_the_previous_run_is_the_newest_stopping_record( tmp_path ):
    """
    Verify read_previous_run returns the previous run's newest stopping record, in local time.

    Requires:
        - tmp_path is an empty writable temporary directory.

    Ensures:
        - read_previous_run returns None for an empty directory, and for a stopping record with no started record before it.
        - read_previous_run returns the reason and the local `stopped_at` of the newest stopping record after the newest started record,
          in a newer segment, an old `Z` line included.

    Raises:
        - AssertionError when read_previous_run returns an unexpected value.
    """
    assert read_previous_run( tmp_path, ZONE ) is None
    write_record( tmp_path / "a.jsonl", "2026-12-01T09:00:00.000000-05:00", "kernel.stopping", { "reason": "stop" } )
    assert read_previous_run( tmp_path, ZONE ) is None
    write_record( tmp_path / "a.jsonl", "2026-12-01T09:30:00.000000-05:00", "kernel.started", {} )
    write_record( tmp_path / "a.jsonl", "2026-12-01T10:00:00.000000-05:00", "kernel.stopping", { "reason": "stop" } )
    write_record( tmp_path / "b.jsonl", "2026-12-01T17:00:00.000000Z", "kernel.stopping", { "reason": "restart" } )
    assert read_previous_run( tmp_path, ZONE ) == { "stopped_at": "2026-12-01T12:00:00.000000-05:00", "reason": "restart" }


def test_a_stopping_record_of_an_older_run_is_not_the_previous_runs( tmp_path ):
    """
    Verify that a clean stop, a start and a crash read as a run with no stop of its own.

    Row 278, sentence 1.

    Ensures:
        - read_previous_run returns None, not the older run's `stop`
        - a `crashed` reason written after the previous run's start is reported as written

    Raises:
        - AssertionError when read_previous_run returns an unexpected value.
    """
    write_record( tmp_path / "a.jsonl", "2026-12-01T09:00:00.000000-05:00", "kernel.started", {} )
    write_record( tmp_path / "a.jsonl", "2026-12-01T10:00:00.000000-05:00", "kernel.stopping", { "reason": "stop" } )
    write_record( tmp_path / "b.jsonl", "2026-12-01T11:00:00.000000-05:00", "kernel.started", {} )
    assert read_previous_run( tmp_path, ZONE ) is None
    write_record( tmp_path / "b.jsonl", "2026-12-01T12:00:00.000000-05:00", "kernel.stopping", { "reason": "crashed" } )
    assert read_previous_run( tmp_path, ZONE ) == { "stopped_at": "2026-12-01T12:00:00.000000-05:00", "reason": "crashed" }


def test_a_row_with_a_process_and_no_descriptors_resumes_and_loses_its_process( tmp_path ):
    """
    Verify apply_start_plan clears process_id and queues resume when descriptors are absent.

    Requires:
        - tmp_path is a writable directory provided by pytest.

    Ensures:
        - All three rows appear in resume_pending and none in reattach.
        - The row with an alive process loses process_id and sets resume_reason to kernel_restart.
        - The crash_looping row is reported in crash_looping.
        - The row without a process keeps resume_reason as None.

    Raises:
        - nothing
    """
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", process_id=999 ), "aaaa0002": build_row( "aaaa0002" ), "aaaa0003": build_row( "aaaa0003", crash_looping=True ) }
    store, _ = build_store()
    result = apply_start_plan( registry, store, alive=lambda process_id: True )
    assert result[ "reattach" ] == {} and sorted( result[ "resume_pending" ] ) == [ "aaaa0001", "aaaa0002", "aaaa0003" ] and result[ "crash_looping" ] == [ "aaaa0003" ]
    assert registry.get_row( "aaaa0001" ).process_id is None and registry.get_row( "aaaa0001" ).resume_reason == "kernel_restart"
    assert registry.get_row( "aaaa0002" ).resume_reason is None


def test_a_row_with_a_live_process_and_its_three_descriptors_is_left_for_serving_to_adopt( tmp_path ):
    """
    Verify that a live row with three descriptors is scheduled for reattachment.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The row keeps its process ID and is omitted from resume_pending.
        - All three inherited descriptors are mapped under reattach for the row.

    Raises:
        - AssertionError when the start plan or registry state does not match.
    """
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", process_id=999 ) }
    environment = { "LISTEN_PID": str( os.getpid() ), "LISTEN_FDS": "3", "LISTEN_FDNAMES": "persona-aaaa0001-in:persona-aaaa0001-out:persona-aaaa0001-err" }
    store, _ = build_store( environment )
    result = apply_start_plan( registry, store, alive=lambda process_id: True )
    assert result[ "resume_pending" ] == [] and registry.get_row( "aaaa0001" ).process_id == 999
    assert result[ "reattach" ] == { "aaaa0001": { "persona-aaaa0001-in": 3, "persona-aaaa0001-out": 4, "persona-aaaa0001-err": 5 } }


def build_handed_store( persona_ids ):
    """
    Build a stand-in descriptor store that hands back three real pipe ends for each persona.

    Ensures:
        - returns ( store, ends ): `store.read_inherited()` gives { name: descriptor } for each persona's three names; ends lists them
        - `store.remove( name )` appends the name to `store.removed`

    Raises:
        - OSError when the pipes cannot be made
    """
    handed = {}
    for persona_id in persona_ids:
        for name in build_descriptor_names( persona_id ):
            reading, writing = os.pipe()
            os.close( writing )
            handed[ name ] = reading
    store = types.SimpleNamespace( read_inherited=lambda: dict( handed ), removed=[] )
    store.remove = store.removed.append
    return store, list( handed.values() )


def is_descriptor_open( descriptor ):
    """Ensures: whether the descriptor is still open in this process."""
    try:
        os.fstat( descriptor )
    except OSError:
        return False
    return True


def test_a_start_settles_every_row_in_passage_before_the_plan_and_kills_only_a_living_engine( tmp_path ):
    """
    Verify decision 28: rows in passage are settled first, and only a living engine is killed.

    Ensures:
        - two `provisioning` rows close as failed spawns, the `dismissing` rows close as dismissed, the `respinning` rows are idle
        - the `dismissing` row with a live process and its three pipes is killed and reads `killed`; one with a process number alone is
          not killed and reads null
        - no settled row is reattached, and the pipes of the killed engine are closed as stray
        - one settled payload is returned for each, and an idle row is left to the plan

    Raises:
        - AssertionError when a row, a kill or a payload differs
    """
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", state="provisioning" ),
                      "aaaa0002": build_row( "aaaa0002", state="provisioning", process_id=777 ),
                      "aaaa0003": build_row( "aaaa0003", state="dismissing", process_id=888, conversation_id="c-3" ),
                      "aaaa0004": build_row( "aaaa0004", state="dismissing", process_id=999 ),
                      "aaaa0005": build_row( "aaaa0005", state="respinning", conversation_id="c-5" ),
                      "aaaa0006": build_row( "aaaa0006", state="respinning", process_id=555 ),
                      "aaaa0007": build_row( "aaaa0007", conversation_id="c-7" ) }
    store, ends = build_handed_store( [ "aaaa0003" ] )
    killed      = []
    plan        = apply_start_plan( registry, store, alive=lambda process_id: True, kill=killed.append, now=50.0 )
    assert killed == [ 888 ]                                                    # a process number alone (777, 999, 555) is never killed
    for persona_id in ( "aaaa0001", "aaaa0002" ):
        row = registry.get_row( persona_id )
        assert ( row.state, row.closed_at, row.closed_reason, row.process_id ) == ( "closed", 50.0, "spawn failed: engine_refused", None )
        assert row.spawn == { "status": "failed", "reason": "engine_refused", "detail": "kernel stopped during the spawn" }
    assert [ registry.get_row( persona_id ).dismiss for persona_id in ( "aaaa0003", "aaaa0004" ) ] == [ { "status": "done", "stop": "killed" }, { "status": "done", "stop": None } ]
    assert all( registry.get_row( persona_id ).closed_reason == "dismissed" for persona_id in ( "aaaa0003", "aaaa0004" ) )
    assert [ ( registry.get_row( persona_id ).state, registry.get_row( persona_id ).process_id ) for persona_id in ( "aaaa0005", "aaaa0006" ) ] == [ ( "idle", None ) ] * 2
    assert registry.get_row( "aaaa0005" ).conversation_id == "c-5"              # left as found
    assert plan[ "reattach" ] == {} and sorted( plan[ "resume_pending" ] ) == [ "aaaa0005", "aaaa0006", "aaaa0007" ]
    assert not any( is_descriptor_open( descriptor ) for descriptor in ends )
    assert plan[ "settled" ] == [
        { "persona_id": "aaaa0001", "found": "provisioning", "left": "closed", "engine_stopped": None },
        { "persona_id": "aaaa0002", "found": "provisioning", "left": "closed", "engine_stopped": None },
        { "persona_id": "aaaa0003", "found": "dismissing", "left": "closed", "engine_stopped": "killed" },
        { "persona_id": "aaaa0004", "found": "dismissing", "left": "closed", "engine_stopped": None },
        { "persona_id": "aaaa0005", "found": "respinning", "left": "idle", "engine_stopped": None, "conversation_kept": True },
        { "persona_id": "aaaa0006", "found": "respinning", "left": "idle", "engine_stopped": None, "conversation_kept": False } ]
    assert registry.get_row( "aaaa0007" ).state == "idle" and registry.get_row( "aaaa0007" ).conversation_id == "c-7"


def test_a_living_engine_of_a_settled_row_is_really_killed( tmp_path ):
    """
    Verify the default kill ends a real process group the settling judges living.

    Ensures:
        - a child started in a session of its own, named by a `respinning` row with its three pipes handed back, is ended by SIGKILL

    Raises:
        - AssertionError when the child outlives the start
    """
    child    = subprocess.Popen( [ sys.executable, "-c", "import time; time.sleep( 60 )" ], start_new_session=True )
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", state="respinning", process_id=child.pid ) }
    store, _ = build_handed_store( [ "aaaa0001" ] )
    try:
        plan = apply_start_plan( registry, store )
        assert child.wait( timeout=10 ) == -signal.SIGKILL
        assert plan[ "settled" ][ 0 ][ "engine_stopped" ] == "killed"
    finally:
        if child.poll() is None: child.kill()


def test_lifecycle_8_a_start_removes_from_the_store_each_name_it_closes_and_none_it_reattaches( tmp_path ):
    """
    Lifecycle-8, row 284: a start sends one removal for each descriptor name it closes.

    Ensures:
        - a living idle row with its three pipes is reattached, and none of its names is removed
        - the three names of a `dismissing` row's killed engine and a name no row owns are each removed once, in name order
        - every closed descriptor is closed

    Raises:
        - AssertionError when a removal is missing, repeated or extra
    """
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", process_id=111 ),
                      "aaaa0002": build_row( "aaaa0002", state="dismissing", process_id=222 ) }
    store, ends = build_handed_store( [ "aaaa0001", "aaaa0002", "gone0003" ] )
    plan        = apply_start_plan( registry, store, alive=lambda process_id: True, kill=lambda process_id: None, now=50.0 )
    assert list( plan[ "reattach" ] ) == [ "aaaa0001" ]
    assert store.removed == sorted( build_descriptor_names( "aaaa0002" ) + build_descriptor_names( "gone0003" ) )
    assert not any( is_descriptor_open( descriptor ) for descriptor in ends[ 3: ] )
    for descriptor in plan[ "reattach" ][ "aaaa0001" ].values(): os.close( descriptor )


def test_a_start_with_the_real_descriptor_store_sends_one_fdstoreremove_for_each_name_it_closes( tmp_path ):
    """
    Verify the removal's wire text through `DescriptorStore` (row 284, question 4).

    Ensures:
        - a start that closes a settled row's three names sends three `FDSTOREREMOVE=1` messages, one naming each

    Raises:
        - AssertionError when the messages differ
    """
    registry = Registry( tmp_path / "registry.json" )
    registry.rows = { "aaaa0001": build_row( "aaaa0001", state="respinning" ) }
    handed, _ = build_handed_store( [ "aaaa0001" ] )
    sent      = []
    store     = DescriptorStore( {}, sender=lambda text, descriptors: sent.append( text ) )
    store.read_inherited = handed.read_inherited
    apply_start_plan( registry, store, alive=lambda process_id: False, now=50.0 )
    assert sent == [ f"FDSTOREREMOVE=1\nFDNAME={name}\n" for name in sorted( build_descriptor_names( "aaaa0001" ) ) ]


def test_the_start_carries_one_row_settled_record_to_the_kernel_log_once_it_is_open():
    """
    Verify the settled rows' records reach the serving kernel's log, one for each.

    Ensures:
        - a start on a registry with a `provisioning` and a `respinning` row writes two `registry.row_settled`, in the registry's order
        - the registry on disk holds the rows as settled before the serving begins

    Raises:
        - AssertionError when the records or the rows differ
    """
    home      = tempfile.mkdtemp()
    directory = Path( home ) / ".lupin" / "kernel"
    directory.mkdir( parents=True )
    planted   = Registry( directory / "registry.json" )
    planted.rows = { "aaaa0001": build_row( "aaaa0001", state="provisioning" ), "aaaa0002": build_row( "aaaa0002", state="respinning", conversation_id="c-2" ) }
    planted.flush()
    store, _ = build_store()
    context  = prepare_service( build_state(), home, store=store )
    stored   = Registry( directory / "registry.json" )
    stored.load()
    assert ( stored.get_row( "aaaa0001" ).state, stored.get_row( "aaaa0002" ).state ) == ( "closed", "idle" )
    asyncio.run( run_until_stopped( context, home ) )
    settled = [ record[ "data" ] for record in read_kernel_log( context ) if record[ "kind" ] == "registry.row_settled" ]
    assert [ ( data[ "persona_id" ], data[ "found" ], data[ "left" ] ) for data in settled ] == [ ( "aaaa0001", "provisioning", "closed" ), ( "aaaa0002", "respinning", "idle" ) ]
    assert settled[ 1 ][ "conversation_kept" ] is True and "conversation_kept" not in settled[ 0 ]


def test_the_served_job_table_holds_the_memento_verify_and_the_archive_sweep_never_the_stand_in( monkeypatch ):
    """
    Verify the kernel hands the job table both actions built outside it.

    Ensures:
        - `memento.verify` is the host's `run_memento_verify` and `archive.sweep` is the archive sweep, neither `report_unwired`
        - each, run as the table runs it, finishes without the stand-in's error

    Raises:
        - AssertionError when either job holds the stand-in
    """
    built = []
    def keep( *arguments, **options ):
        """Ensures: the table `build_job_table` builds, kept for the test."""
        table = job_table.build_job_table( *arguments, **options )
        built.append( table )
        return table
    monkeypatch.setattr( kernel_service, "build_job_table", keep )
    home      = tempfile.mkdtemp()
    ( Path( home ) / ".lupin" / "kernel" ).mkdir( parents=True )
    store, _  = build_store()
    context   = prepare_service( build_state(), home, store=store )
    asyncio.run( run_until_stopped( context, home ) )
    jobs      = built[ 0 ].scheduler.jobs
    for name in ( "memento.verify", "archive.sweep" ):
        assert jobs[ name ].action is not job_table.report_unwired, name
        detail, ok = run_action( jobs[ name ].action, datetime.now( ZONE ) )
        assert ok and "error" not in detail, ( name, detail )
    assert jobs[ "memento.verify" ].action( datetime.now( ZONE ) ) == { "due": [] }                 # the stand-in host's own


async def run_until_stopped( context, home ):
    """
    Serve the kernel with a stand-in host until it is ready, then stop it with SIGUSR1.

    Ensures:
        - `serve_kernel` has returned `"restart"`, its log closed

    Raises:
        - AssertionError when the kernel does not return `"restart"`
    """
    ready  = asyncio.Event()

    async def wait_for_stop( stop ):
        """Ensures: returns once the kernel's stop is set."""
        await stop.wait()

    async def close_sockets():
        """Ensures: nothing; the stand-in host holds no socket."""

    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={}, use_scope=False, read_settings=lambda: {}, adopt=unused, stop_for_kernel=unused, write_persona_record=unused,
                                    resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused,
                                    deliver=unused, build_capacity=unused, build_quota=unused, find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=wait_for_stop, close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None,
                                    start_open_sockets=lambda: [], find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] } )
    task   = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=ready.set, host=host ) )
    await asyncio.wait_for( ready.wait(), 10 )
    os.kill( os.getpid(), signal.SIGUSR1 )
    assert await asyncio.wait_for( task, 10 ) == "restart"


def test_a_registry_newer_than_the_kernel_is_a_refusal( tmp_path ):
    """
    Verify prepare_service refuses a registry with a schema version newer than the kernel.

    Requires:
        - `tmp_path` is a writable pytest temporary directory.

    Ensures:
        - `prepare_service` raises `ServiceRefused` matching "newer than the kernel" when `registry.json` has `schema_version` 99.

    Raises:
        - nothing
    """
    directory = tmp_path / ".lupin" / "kernel"
    directory.mkdir( parents=True )
    ( directory / "registry.json" ).write_text( json.dumps( { "schema_version": 99, "rows": [] } ) )
    store, _ = build_store()
    with pytest.raises( ServiceRefused, match="newer than the kernel" ): prepare_service( build_state(), str( tmp_path ), store=store )


def test_prepare_gives_the_later_fields_of_the_started_record( tmp_path ):
    """
    Verify prepare_service sets default later_fields on a fresh store.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - context.later_fields matches the expected default dictionary for a fresh run.

    Raises:
        - AssertionError when context.later_fields does not match the expected defaults.
    """
    store, _ = build_store()
    boot     = tmp_path / "boot_id"
    boot.write_text( "0b5e\n" )
    context = prepare_service( build_state(), str( tmp_path ), store=store, boot_id_path=str( boot ) )
    assert context.later_fields == { "previous_run": None, "reattached": 0, "resume_pending": 0, "crash_looping": [], "schema_migrated_from": None,
                                     "boot_id": "0b5e", "start_reason": None }


def test_serving_binds_the_socket_at_0600_answers_ready_and_a_restart_stop_removes_it( tmp_path ):
    """
    Verify kernel serving binds a 0600 socket, reports ready, and cleans up on restart.

    Starts the kernel service in a temporary directory and queries its health endpoint over the Unix socket.
    Triggers a restart stop, then checks the socket removal and recorded previous-run reason.

    Ensures:
        - The Unix socket has mode 0o600 once the service signals readiness.
        - The health endpoint returns state "ready" over the Unix socket.
        - Stopping for restart removes the socket and records reason "restart" in the previous run.

    Raises:
        - AssertionError when socket permissions, readiness, or restart cleanup checks fail.
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    seed_started_record( context.log_directory )
    seen = {}

    async def scenario():
        """
        Run the kernel server, probe its health endpoint, and stop it with a signal.

        Ensures:
            - Records the socket permission bits, health JSON payload, and shutdown reason in `seen`.

        Raises:
            - TimeoutError when the kernel server task does not finish within 10 seconds.
        """
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home ) )
        while not os.path.exists( context.socket_path ) or not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        seen[ "mode" ] = os.stat( context.socket_path ).st_mode & 0o777
        transport = httpx.AsyncHTTPTransport( uds=context.socket_path )
        async with httpx.AsyncClient( transport=transport, base_url="http://kernel" ) as client:
            seen[ "health" ] = ( await client.get( "/health" ) ).json()
        os.kill( os.getpid(), signal.SIGUSR1 )
        seen[ "reason" ] = await asyncio.wait_for( task, 10 )

    asyncio.run( scenario() )
    assert seen[ "mode" ] == 0o600 and seen[ "health" ][ "state" ] == "ready" and seen[ "reason" ] == "restart"
    assert not os.path.exists( context.socket_path )
    assert read_previous_run( context.log_directory, ZONE )[ "reason" ] == "restart"


def test_a_stop_writes_kernel_stopped_and_a_second_start_sees_the_previous_run():
    """
    Verify SIGTERM stops the kernel, logs shutdown events, and records the prior run.

    Ensures:
        - `serve_kernel` returns `"stop"` after receiving `SIGTERM` once ready.
        - JSONL logs contain `kernel.stopping` and `kernel.stopped` events.
        - A subsequent `prepare_service` call sees `"stop"` as the previous run reason.

    Raises:
        - AssertionError when any shutdown outcome, log event, or previous-run check fails.
        - TimeoutError when `serve_kernel` does not stop within 10 seconds.
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    seed_started_record( context.log_directory )

    async def scenario():
        """
        Run the kernel service until ready, send SIGTERM, and return its result.

        Polls `sent` for a readiness notification before signaling the current process.

        Requires:
            - enclosing scope provides `build_state`, `build_fields`, `context`, `home`, and `sent`

        Ensures:
            - returns the result of `serve_kernel` after shutdown

        Raises:
            - asyncio.TimeoutError when the kernel task does not finish within 10 seconds
        """
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    log_text = "".join( path.read_text() for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) )
    assert '"kind":"kernel.stopping"' in log_text and '"kind":"kernel.stopped"' in log_text
    again = prepare_service( build_state(), home, store=store )
    assert again.later_fields[ "previous_run" ][ "reason" ] == "stop"


def test_g2_the_stopped_records_duration_is_the_stops_own_not_the_runs():
    """
    Verify `kernel.stopped.duration_ms` is measured from the stop's beginning.

    The kernel serves for 0.6 s before SIGTERM, and its stop has no session to drain.

    Ensures:
        - `duration_ms` is under 500, so it does not count the time the kernel served
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )

    async def scenario():
        """Ensures: the kernel served 0.6 s, was stopped by SIGTERM and ended."""
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        await asyncio.sleep( 0.6 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    ( stopped, ) = [ line[ "data" ] for line in read_kernel_log( context ) if line[ "kind" ] == "kernel.stopped" ]
    assert stopped[ "duration_ms" ] < 500, stopped


def serve_through_a_held_drain( during ):
    """
    Serve a kernel on fakes with one busy row and hold its SIGTERM drain while `during` runs.

    Requires:
        - during( client, state, context, order ) is a coroutine run while the drain is held; client speaks to the kernel's socket

    Ensures:
        - returns ( reason, order, context, posted, seen ): `order` names "sockets closed", "drain begins" and "drain ends" as they
          happened; `posted` holds each card the fake door answered; `seen` what `during` returned

    Raises:
        - nothing
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    state = build_state()
    posted, order, seen = [], [], {}

    async def door( address, headers, method, timeout ):
        """Ensures: answers each card delivered after 0.1 s and records its query."""
        await asyncio.sleep( 0.1 )
        posted.append( dict( parse_qsl( urlsplit( address ).query ) ) )
        return ( 200, { "status": "queued", "delivered": True } )
    state.card_poster.send = door
    context = prepare_service( state, home, store=store )
    context.registry.rows[ "aaaa0001" ] = build_row( "aaaa0001", state="busy" )
    released = asyncio.Event()

    async def stop_for_kernel( row, drain_seconds, grace_seconds ):
        """Ensures: the drain is held until `during` has run; the turn is drained."""
        order.append( "drain begins" )
        await released.wait()
        order.append( "drain ends" )
        return "drained"

    async def close_sockets():
        """Ensures: the sockets' closing is placed in `order`."""
        order.append( "sockets closed" )

    async def wait_for_stop( stop ):
        """Ensures: ends at the stop."""
        await stop.wait()

    async def interrupt( trigger, **details ):
        """Ensures: the interrupt reaching the session is placed in `order`."""
        order.append( f"interrupt by {trigger}" )

    unused  = lambda *arguments: None
    session = types.SimpleNamespace( describe_open_call=lambda: None, interrupt=interrupt )
    host    = types.SimpleNamespace( sessions={ "aaaa0001": session }, use_scope=False, read_settings=lambda: {}, adopt=unused, stop_for_kernel=stop_for_kernel,
                                     write_persona_record=unused, resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused,
                                     has_room_to_wake=unused, deliver=unused, build_capacity=unused, build_quota=unused, find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=wait_for_stop,
                                     close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None, start_open_sockets=unused, find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] } )

    async def scenario():
        """Ensures: the kernel stopped by SIGTERM and `during` run inside the held drain."""
        task = asyncio.create_task( serve_kernel( state, build_fields(), context, home, host=host, sender_timeout_seconds=5 ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        while "drain begins" not in order: await asyncio.sleep( 0.02 )
        transport = httpx.AsyncHTTPTransport( uds=context.socket_path )
        async with httpx.AsyncClient( transport=transport, base_url="http://kernel" ) as client:
            seen[ "during" ] = await during( client, state, context, order )
        released.set()
        return await asyncio.wait_for( task, 10 )

    reason = asyncio.run( scenario() )
    return reason, order, context, posted, seen[ "during" ]


def test_g5_through_the_drain_the_kernel_answers_as_stopping_and_its_socket_is_removed_after_the_last_engine():
    """
    Verify the control API is served through the drain and ends after it.

    Ensures:
        - during the drain `/health` reads `stopping`, a read answers 200, and the interrupt reaches the busy session
        - during the drain a spawn and a message are refused 503 `kernel_stopping`, and the socket file exists
        - the personas' Lupin sockets closed before the drain began
        - after the stop the socket file is gone and `kernel.stopped` counts the drained turn
    """
    async def during( client, state, context, order ):
        """Ensures: every answer and the socket file's presence during the drain."""
        return { "health"    : ( await client.get( "/health" ) ).json()[ "state" ],
                 "list"      : ( await client.get( "/personas" ) ).status_code,
                 "interrupt" : await client.post( "/personas/aaaa0001/interrupt", json={} ),
                 "spawn"     : await client.post( "/personas", json={ "role": "implementer" } ),
                 "message"   : await client.post( "/personas/aaaa0001/messages", json={ "text": "hi" } ),
                 "socket"    : os.path.exists( context.socket_path ) }

    reason, order, context, posted, seen = serve_through_a_held_drain( during )
    assert reason == "stop" and seen[ "health" ] == "stopping" and seen[ "list" ] == 200 and seen[ "socket" ] is True
    assert seen[ "interrupt" ].status_code == 200, seen[ "interrupt" ].text
    for answer in ( seen[ "spawn" ], seen[ "message" ] ):
        assert answer.status_code == 503 and answer.json()[ "error" ][ "code" ] == "kernel_stopping"
    assert order == [ "sockets closed", "drain begins", "interrupt by operator", "drain ends" ]
    assert not os.path.exists( context.socket_path )
    ( stopped, ) = [ line[ "data" ] for line in read_kernel_log( context ) if line[ "kind" ] == "kernel.stopped" ]
    assert ( stopped[ "drained" ], stopped[ "cut" ], stopped[ "killed" ] ) == ( 1, 0, 0 )


def test_g5_a_card_handed_over_during_the_drain_is_posted_and_not_abandoned():
    """
    Verify the stop waits for its cards after the drain.

    So a card handed over while it drains is posted.

    Ensures:
        - the card posted during the drain reaches the fake door once and writes no `advice.undelivered`
        - the registry on disk names the row with the state the drain left it in, flushed before the cards' wait
    """
    async def during( client, state, context, order ):
        """Ensures: one card handed to the poster while the drain is held."""
        state.card_poster.post_card( { "message": "Kernel stopping.", "priority": "low", "type": "alert" } )
        return None

    reason, order, context, posted, seen = serve_through_a_held_drain( during )
    assert reason == "stop" and [ card[ "message" ] for card in posted ] == [ "Kernel stopping.", "Kernel stopping: 1 persona drained, 0 cut." ]
    assert [ line for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ] == []


def test_the_kernel_directory_is_private_so_the_socket_is_unreachable_before_its_own_mode_is_set( tmp_path ):
    """
    Verify prepare_service sets the kernel directory mode to 0o700.

    Checks both an existing world-readable directory and a newly created one.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Both pre-existing and freshly created .lupin/kernel directories have mode 0o700.

    Raises:
        - nothing
    """
    directory = tmp_path / ".lupin" / "kernel"
    directory.mkdir( parents=True, mode=0o755 )
    os.chmod( directory, 0o755 )
    store, _ = build_store()
    prepare_service( build_state(), str( tmp_path ), store=store )
    assert ( directory.stat().st_mode & 0o777 ) == 0o700
    fresh = tmp_path / "other"
    prepare_service( build_state(), str( fresh ), store=store )
    assert ( ( fresh / ".lupin" / "kernel" ).stat().st_mode & 0o777 ) == 0o700


def test_an_api_server_that_dies_ends_the_kernel_with_its_error_and_leaves_no_socket( monkeypatch ):
    """
    Verify that a crashing API server propagates its error and removes the socket.

    Replaces uvicorn.Server.serve with a stub that creates the socket and raises RuntimeError.

    Requires:
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - serve_kernel raises the RuntimeError from the crashed server.
        - The Unix domain socket file does not exist after the crash.
        - The JSONL logs record kernel.stopping with reason crashed and omit kernel.stopped.

    Raises:
        - AssertionError when any check fails.
    """
    import uvicorn
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )

    async def dying_serve( self, sockets=None ):
        """
        Simulate a server that starts and then fails with a runtime error.

        Requires:
            - `self.config.uds` points to a writable file path.

        Ensures:
            - Creates or truncates the file at `self.config.uds`.
            - Sets `self.started` to True before sleeping 0.3 seconds.

        Raises:
            - RuntimeError always, after the 0.3-second sleep.
        """
        Path( self.config.uds ).write_text( "" )
        self.started = True
        await asyncio.sleep( 0.3 )
        raise RuntimeError( "the server died" )

    monkeypatch.setattr( uvicorn.Server, "serve", dying_serve )
    with pytest.raises( RuntimeError, match="the server died" ):
        asyncio.run( asyncio.wait_for( serve_kernel( build_state(), build_fields(), context, home ), 10 ) )
    assert not os.path.exists( context.socket_path )
    log_text = "".join( path.read_text() for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) )
    assert '"kind":"kernel.stopping"' in log_text and '"reason":"crashed"' in log_text and '"kind":"kernel.stopped"' not in log_text


def test_serving_adopts_each_reattach_row_before_ready_and_a_plain_stop_stops_every_session_and_counts_the_outcomes():
    """
    Verify reattach adoption order before ready and session teardown on SIGTERM.

    Ensures:
        - Each planned reattach row is adopted before opening sockets and signalling ready.
        - The memory sampler starts after the service signals ready.
        - Sending SIGTERM returns "stop", stops each session, and closes sockets once.
        - The JSONL log records the cut and drained stop outcome counts.

    Raises:
        - nothing
    """
    home    = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    context.registry.rows[ "aaaa0001" ] = build_row( "aaaa0001", process_id=999 )
    context.plan[ "reattach" ] = { "aaaa0001": { "persona-aaaa0001-in": 3, "persona-aaaa0001-out": 4, "persona-aaaa0001-err": 5 } }
    order, stopped, closed = [], [], []

    async def adopt( row, descriptors ):
        """
        Record an adopt call in the test call log and return True.

        Requires:
            - `row` exposes a `persona_id` attribute and `descriptors` is an iterable of comparable items.

        Ensures:
            - Appends `("adopt", row.persona_id, sorted(descriptors))` to `order` and returns `True`.

        Raises:
            - nothing
        """
        order.append( ( "adopt", row.persona_id, sorted( descriptors ) ) )
        return True

    async def stop_for_kernel( row, drain_seconds, grace_seconds ):
        """
        Record a kernel stop call for a persona row and return a cut outcome.

        Requires:
            - row exposes a persona_id attribute.

        Ensures:
            - Appends (row.persona_id, "kernel_stop", drain_seconds rounded up, grace_seconds) to stopped.
            - Returns the string "cut".

        Raises:
            - nothing
        """
        stopped.append( ( row.persona_id, "kernel_stop", math.ceil( drain_seconds ), grace_seconds ) )
        return "cut"

    async def run_memory_sampler( stop ):
        """
        Record the sampler start in order and wait for the stop event.

        Requires:
            - stop provides an awaitable wait method.

        Ensures:
            - Appends "sampler" to order before awaiting stop.wait().

        Raises:
            - nothing
        """
        order.append( "sampler" )
        await stop.wait()

    async def close_sockets():
        """
        Record socket closure by appending "sockets" to the closed list.

        Ensures:
            - "sockets" is appended to closed.

        Raises:
            - nothing
        """
        closed.append( "sockets" )

    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={ "aaaa0001": object() }, use_scope=False, read_settings=lambda: {}, adopt=adopt, stop_for_kernel=stop_for_kernel, write_persona_record=unused, resolve_requests=unused, provision=unused,
                                    begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused, deliver=unused, build_capacity=unused, build_quota=unused,
                                    find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=run_memory_sampler, close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None,
                                    start_open_sockets=lambda: order.append( "sockets" ), find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] } )

    async def scenario():
        """
        Start the kernel service, send SIGTERM once ready, and return its result.

        Polls the enclosing `order` list every 0.02 seconds until `"ready"` is appended, then signals the current process.

        Ensures:
            - Returns the result of `serve_kernel` after graceful shutdown.

        Raises:
            - `asyncio.TimeoutError` when the service does not exit within 10 seconds.
        """
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=lambda: order.append( "ready" ), host=host ) )
        while "ready" not in order: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    assert order[ 0 ][ :2 ] == ( "adopt", "aaaa0001" ) and order[ 1: 3 ] == [ "sockets", "ready" ] and order[ 3: ] == [ "sampler" ] and stopped == [ ( "aaaa0001", "kernel_stop", 1, 1 ) ]
    assert closed == [ "sockets" ]                                              # the sockets are closed once, at the stop
    log_text = "".join( path.read_text() for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) )
    assert '"cut":1' in log_text and '"drained":0' in log_text



def test_the_personas_sockets_close_before_the_stop_waits_for_its_helpers_and_stops_the_first_session():
    """
    Verify the personas' Lupin sockets close as the stop's first act.

    Ensures:
        - the sockets close before a helper still running at the stop has ended, and before the first session's stop begins
        - the sockets close once

    Raises:
        - nothing
    """
    home    = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    context.registry.rows[ "aaaa0001" ] = build_row( "aaaa0001", state="busy" )
    order   = []

    async def stop_for_kernel( row, drain_seconds, grace_seconds ):
        """Ensures: the session's stop is placed in `order`; the turn is drained."""
        order.append( "session stop" )
        return "drained"

    async def run_memory_sampler( stop ):
        """Ensures: a helper that takes a moment to end after the stop, its end placed in `order`."""
        await stop.wait()
        await asyncio.sleep( 0.05 )
        order.append( "helper ended" )

    async def close_sockets():
        """Ensures: the sockets' closing is placed in `order`."""
        order.append( "sockets closed" )

    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions={ "aaaa0001": object() }, use_scope=False, read_settings=lambda: {}, adopt=unused, stop_for_kernel=stop_for_kernel,
                                    write_persona_record=unused, resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused,
                                    has_room_to_wake=unused, deliver=unused, build_capacity=unused, build_quota=unused, find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=run_memory_sampler,
                                    close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None, start_open_sockets=unused, find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] } )

    async def scenario():
        """Ensures: the kernel served on fakes and stopped by SIGTERM once ready; returns its reason."""
        ready = asyncio.Event()
        task  = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=ready.set, host=host ) )
        await asyncio.wait_for( ready.wait(), 10 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    assert order == [ "sockets closed", "helper ended", "session stop" ]


def test_a_frame_arriving_during_the_drain_starts_no_session( tmp_path ):
    """
    Verify a frame Lupin sends while the kernel drains is neither delivered nor written.

    Runs a real persona socket over a fake connection whose one frame is held back until the drain has begun, then released.

    Ensures:
        - the frame is not handed to delivery,, so no session is started
        - the same frame, released while the socket is still held, is delivered (the held-back frame is a real one)

    Raises:
        - AssertionError when the frame reaches delivery after the stop began
    """
    from uhw_kernel.persona_socket import PersonaSockets
    from uhw_kernel.tests.test_persona_socket import FakeConnection, FakeLupin, Harness, PERSONA, signed_in

    class HeldFrameConnection( FakeConnection ):
        """A connection that yields its frame only after `gate` is set."""

        def __init__( self, gate, frame ):
            """Ensures: one frame, held until `gate` is set; the connection otherwise holds open."""
            super().__init__( [], end="hold" )
            self.gate, self.frame = gate, frame

        async def iterate( self ):
            """Ensures: yields the frame once `gate` is set, then holds until closed."""
            await self.gate.wait()
            yield json.dumps( self.frame )
            await self.released.wait()

    frame     = { "type": "x", "n": 1 }
    delivered = []

    async def deliver( persona_id, event_type, event_data ):
        """Ensures: the frame is placed in `delivered` as a session start would be."""
        delivered.append( event_data[ "n" ] )

    async def run_scenario( stop_with_frame_released ):
        """Ensures: the kernel served on real sockets; the frame released at the drain or before it."""
        gate    = asyncio.Event()
        harness = Harness( tmp_path, FakeLupin( [ HeldFrameConnection( gate, frame ) ], signed_in() ), voice_name=None, deliver=deliver )
        sockets = PersonaSockets( harness.collaborators )
        await harness.start()
        sockets.sockets[ PERSONA ] = ( harness.socket, harness.task )
        for _ in range( 100 ):
            if harness.socket.is_connected: break
            await asyncio.sleep( 0.02 )
        assert harness.socket.is_connected
        home    = tempfile.mkdtemp()
        store, _ = build_store()
        context = prepare_service( build_state(), home, store=store )
        context.registry.rows[ "aaaa0001" ] = build_row( "aaaa0001", state="busy" )

        async def stop_for_kernel( row, drain_seconds, grace_seconds ):
            """Ensures: the frame is released during the drain and given a moment; the turn is drained."""
            if stop_with_frame_released:
                gate.set()
                await asyncio.sleep( 0.2 )
            return "drained"

        unused = lambda *arguments: None
        host   = types.SimpleNamespace( sessions={ "aaaa0001": object() }, use_scope=False, read_settings=lambda: {}, adopt=unused, stop_for_kernel=stop_for_kernel,
                                        write_persona_record=unused, resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused,
                                        has_room_to_wake=unused, deliver=unused, build_capacity=unused, build_quota=unused,
                                        find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=lambda stop: stop.wait(), close_sockets=sockets.close, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None, start_open_sockets=unused, find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None,
                                        run_memento_verify=lambda now: { "due": [] } )
        ready  = asyncio.Event()
        task   = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=ready.set, host=host ) )
        await asyncio.wait_for( ready.wait(), 10 )
        if not stop_with_frame_released:
            gate.set()                                                           # the control: the frame arrives while the socket is still held
            for _ in range( 100 ):
                if delivered: break
                await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        assert await asyncio.wait_for( task, 10 ) == "stop"

    asyncio.run( run_scenario( False ) )
    assert delivered == [ 1 ], "a frame sent while the socket is held is delivered"
    delivered.clear()
    asyncio.run( run_scenario( True ) )
    assert delivered == [], "a frame arriving during the drain reached delivery"


def test_serve_kernel_ticks_the_job_table_after_ready_and_ends_it_at_the_stop( monkeypatch ):
    """
    Verify `serve_kernel` ticks the job table after `READY=1` and ends it at the stop.

    Replaces `build_job_table` with a stand-in that records `run_ticks` and `wait_for_forced_runs`.

    Ensures:
        - `run_ticks` is started after the readiness notice, and is given the stop event, which is set at the stop
        - `wait_for_forced_runs` is awaited once, after the ticker has been told to stop

    Raises:
        - AssertionError when the ticker is never started or never told to stop
    """
    order = []

    class StandInTable:
        """A job table that records how the kernel drives it."""

        async def run_ticks( self, stop ):
            """Ensures: the start is placed in `order`; the end too, once `stop` is set."""
            order.append( "ticks started" )
            await stop.wait()
            order.append( "ticks ended" )

        async def wait_for_forced_runs( self ):
            """Ensures: the wait is placed in `order`."""
            order.append( "forced runs awaited" )

        def describe_status_jobs( self ):
            """Ensures: no rows."""
            return []

    monkeypatch.setattr( kernel_service, "build_job_table", lambda *arguments, **keywords: StandInTable() )
    home    = tempfile.mkdtemp()
    store, sent = build_store()
    context = prepare_service( build_state(), home, store=store )
    unused  = lambda *arguments: None

    async def close_sockets():
        """Ensures: nothing."""

    host    = types.SimpleNamespace( sessions={}, use_scope=False, read_settings=lambda: {}, adopt=unused, stop_for_kernel=unused, write_persona_record=unused,
                                     resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused, has_room_to_wake=unused,
                                     deliver=unused, build_capacity=unused, build_quota=unused, find_owed_reader=lambda: None, run_turn_end_pass=lambda stop: stop.wait(), run_memory_sampler=lambda stop: stop.wait(),
                                     close_sockets=close_sockets, cancel_setups=lambda: asyncio.sleep( 0 ), cancel_handshakes=lambda: None, cancel_trials=lambda: asyncio.sleep( 0 ), is_vetting=lambda: False, advise_undelivered=lambda *arguments: None, describe_engines=lambda: [], start_forced_vetting=lambda *arguments: None, start_open_sockets=unused, find_lost_messages=lambda: [], report_lost_messages=lambda found: None, queue_held_first_turns=lambda: None, run_memento_verify=lambda now: { "due": [] },
                                     count_sockets=lambda: { "connected": 0, "total": 0, "frame_kinds": {} } )

    async def scenario():
        """Ensures: the kernel served on fakes and stopped by SIGTERM once ready; returns its reason."""
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home, notify_ready=lambda: order.append( "ready" ), host=host ) )
        for _ in range( 100 ):                                                   # two seconds, then the stop either way: a missing ticker fails below
            if "ticks started" in order: break
            await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    assert order[ :2 ] == [ "ready", "ticks started" ] and "ticks ended" in order and order[ -1 ] == "forced runs awaited", order


def read_kernel_log( context ):
    """Ensures: every record of the kernel's log under the context's folder, in order."""
    return [ json.loads( line ) for path in sorted( Path( context.log_directory ).glob( "*.jsonl" ) ) for line in path.read_text().splitlines() ]


def serve_with_cards( monkeypatch, timeout_seconds, answer=( 200, { "status": "queued", "delivered": True } ), door_seconds=0.0 ):
    """
    Serve a kernel on fakes with a queued card and one alert.

    Ensures:
        - queues one card before serving and captures the persona host built by `serve_kernel`
        - fires one alert through that host after the ready notification, then stops with SIGUSR1
        - returns `(state, context, posted, post_card)` with the door posts and captured card writer

    Raises:
        - nothing
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    state = build_state()
    posted, handed = [], {}

    async def door( address, headers, method, timeout ):
        """
        Simulate an async request, record the call, and return the canned answer.

        Ensures:
            - Sleeps for `door_seconds` before recording and returning.
            - Appends `(method, timeout)` to `posted`.
            - Returns `answer`.

        Raises:
            - nothing
        """
        await asyncio.sleep( door_seconds )
        posted.append( ( method, timeout ) )
        return answer
    state.card_poster.send = door
    state.card_poster.post_card( { "message": "AGY's sign-in has lapsed.", "priority": "urgent", "type": "alert" } )
    real_host = kernel_service.PersonaHost

    def build_host( state_given, context_given, home_given, write, post_card, **options ):
        """
        Build the real host while recording the callback and created host in handed.

        Ensures:
            - Stores post_card under handed["post_card"].
            - Stores the created host under handed["host"].
            - Returns the host produced by real_host.

        Raises:
            - nothing
        """
        handed[ "post_card" ] = post_card
        handed[ "host" ]      = real_host( state_given, context_given, home_given, write, post_card, **options )
        return handed[ "host" ]
    monkeypatch.setattr( kernel_service, "PersonaHost", build_host )
    context = prepare_service( state, home, store=store )

    async def scenario():
        """
        Run the kernel service, post an alert, and stop it with `SIGUSR1`.

        Starts `serve_kernel` in a background task and waits for the readiness message in `sent`.
        Posts an engine-exit alert through `handed["host"]`, then signals the current process.

        Requires:
            - Enclosing scope provides `state`, `context`, `home`, `sent`, `handed`, and `timeout_seconds`.

        Ensures:
            - `serve_kernel` finishes within 10 seconds after `SIGUSR1` is sent.

        Raises:
            - asyncio.TimeoutError when `serve_kernel` does not finish within 10 seconds.
        """
        task = asyncio.create_task( serve_kernel( state, build_fields(), context, home, sender_timeout_seconds=timeout_seconds ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        handed[ "host" ].post_alert_of( build_row( "a1b2c3d4" ) )( "a1b2c3d4's engine process ended during a turn." )
        os.kill( os.getpid(), signal.SIGUSR1 )
        await asyncio.wait_for( task, 10 )

    asyncio.run( scenario() )
    return state, context, posted, handed[ "post_card" ]


def test_the_serve_step_posts_the_queued_card_once_and_hands_the_persona_host_the_cards_post( monkeypatch ):
    """
    Verify the serve step posts queued cards and passes post_card to the persona host.

    Ensures:
        - The queued card is posted as the serve step begins and pending_cards stays empty.
        - The persona host receives card_poster.post_card so its alert reaches the door.
        - No advice.undelivered entry is written to the kernel log.

    Raises:
        - nothing
    """
    state, context, posted, handed = serve_with_cards( monkeypatch, 5 )
    assert handed == state.card_poster.post_card
    assert posted == [ ( "POST", 5 ), ( "POST", 5 ) ] and state.pending_cards == []
    assert [ line for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ] == []


def test_with_no_time_limit_named_nothing_posts_and_each_queued_card_leaves_one_record_at_the_stop( monkeypatch ):
    """
    Verify that omitting a time limit posts no cards and logs each as undelivered.

    Requires:
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - No cards are posted and pending_cards is empty.
        - Each queued card writes one advice.undelivered record with its persona_id and channel.

    Raises:
        - AssertionError when an assertion fails.
    """
    state, context, posted, handed = serve_with_cards( monkeypatch, None )
    assert posted == [] and state.pending_cards == []
    records = [ line[ "data" ] for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ]
    assert [ ( record[ "persona_id" ], record[ "channel" ] ) for record in records ] == [ ( None, "card" ), ( "a1b2c3d4", "card" ) ]


def test_the_stop_waits_for_a_post_under_way_and_its_record_reaches_the_log( monkeypatch ):
    """
    Verify that stopping waits for an in-flight post and logs its undelivered record.

    Runs the kernel service with five cards, a 0.3 second door window, and a 200 user_not_available response.

    Requires:
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - Exactly two posts are sent before the service stops.
        - The kernel log contains advice.undelivered records for both persona IDs with status user_not_available.

    Raises:
        - AssertionError when the post count or logged advice.undelivered records do not match expectations.
    """
    state, context, posted, handed = serve_with_cards( monkeypatch, 5, answer=( 200, { "status": "user_not_available", "delivered": False } ),
                                                       door_seconds=0.3 )
    assert len( posted ) == 2
    records = [ line[ "data" ] for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ]
    assert sorted( ( record[ "persona_id" ] or "" ) for record in records ) == [ "", "a1b2c3d4" ]
    assert all( record[ "status" ] == "user_not_available" for record in records )


def test_a_start_on_a_schema_1_registry_migrates_it_and_names_the_old_number( tmp_path ):
    """
    Verify the start's forward migration on a registry of schema 1, the plan's detail 12.

    Ensures:
        - `prepare_service` carries the row to the current schema and `later_fields[ "schema_migrated_from" ]` is 1

    Raises:
        - AssertionError when the start does not migrate the file
    """
    from dataclasses import asdict
    directory = tmp_path / ".lupin" / "kernel"
    directory.mkdir( parents=True )
    row = { key: value for key, value in asdict( PersonaRow( "a1b2c3d4", "implementer", "agy", "m", "p", "s", "/w", state="hibernated" ) ).items()
            if key not in ( "due_since", "due_told_at" ) }
    ( directory / "registry.json" ).write_text( json.dumps( { "schema_version": 1, "rows": [ row ] } ) )
    store, _ = build_store()
    context  = prepare_service( build_state(), str( tmp_path ), store=store )
    assert context.later_fields[ "schema_migrated_from" ] == 1
    assert json.loads( ( directory / "registry.json" ).read_text() )[ "schema_version" ] == SCHEMA_VERSION


def test_a_start_under_trust_over_a_schema_5_registry_migrates_it_forward_and_changes_no_row( tmp_path ):
    """
    Verify the start's migration of a registry of schema 5, which lacks `trial`.

    Ensures:
        - with `kernel engine update policy` at `trust`, `prepare_service` names the old number 5 and the file reads the current schema, the file as found kept as `.v5`
        - every row's fields are as before, and no row has `trial` set
        - a listing and a census of the migrated file return what they returned before the start
    """
    from dataclasses import asdict
    directory = tmp_path / ".lupin" / "kernel"
    directory.mkdir( parents=True )
    rows = [ { key: value for key, value in asdict( PersonaRow( persona_id, "implementer", "agy", "m", "p", "s", "/w", state=state ) ).items() if key != "trial" }
             for persona_id, state in ( ( "a1b2c3d4", "hibernated" ), ( "b2c3d4e5", "closed" ), ( "c3d4e5f6", "idle" ) ) ]
    path = directory / "registry.json"
    path.write_text( json.dumps( { "schema_version": 5, "rows": rows } ) )
    before = Registry( directory / "before.json", schema_version=5, migrations={} )
    before.rows = { row[ "persona_id" ]: PersonaRow( **row ) for row in rows }
    state    = build_state()
    state.values[ "kernel engine update policy" ] = "trust"
    store, _ = build_store()
    context  = prepare_service( state, str( tmp_path ), store=store )
    assert context.later_fields[ "schema_migrated_from" ] == 5
    document = json.loads( path.read_text() )
    assert document[ "schema_version" ] == SCHEMA_VERSION and ( directory / "registry.json.v5" ).exists()
    assert [ { key: value for key, value in row.items() if key != "trial" } for row in document[ "rows" ] ] == rows, "a row's other fields changed"
    assert all( row[ "trial" ] is False for row in document[ "rows" ] ), "a row has `trial` set"
    after = Registry( path )
    after.load()
    assert [ row.persona_id for row in after.list_rows() ] == [ row.persona_id for row in before.list_rows() ]
    assert after.count_census() == before.count_census() == ( 2, 0 )


def test_a_second_kernel_is_refused_between_the_first_ones_claim_and_its_bind( tmp_path ):
    """
    Verify a kernel that has claimed the socket path keeps it until its socket is removed.

    The first kernel has claimed the path and not yet bound, so no socket file exists for `claim_socket` to probe. Without a lock, a second kernel
    passes its claim as well, and its bind in `serve_kernel` deletes whatever socket the first has bound by then. It names no argument the repair added.

    Ensures:
        - a second `prepare_service` on the same home raises ServiceRefused while the first kernel's context is unserved, and again on a third try
        - once the first kernel's lock is released, a start succeeds

    Raises:
        - AssertionError when the second start is not refused or the released path cannot be claimed
    """
    store, _ = build_store()
    first    = prepare_service( build_state(), str( tmp_path ), store=store )
    with pytest.raises( ServiceRefused, match="already serving" ): prepare_service( build_state(), str( tmp_path ), store=store )
    with pytest.raises( ServiceRefused, match="already serving" ): prepare_service( build_state(), str( tmp_path ), store=store )
    kernel_service.release_socket_lock( first )
    assert first.lock_descriptor is None
    kernel_service.release_socket_lock( first )                     # a second release does nothing
    again = prepare_service( build_state(), str( tmp_path ), store=store )
    kernel_service.release_socket_lock( again )


def test_a_refused_second_kernel_leaves_the_first_ones_live_socket_in_place():
    """
    Verify a refused start neither removes the live socket nor drops the winner's lock.

    Ensures:
        - with the first kernel's socket bound and listening at the path, a second `prepare_service` raises ServiceRefused
        - the socket file is still there, and the first kernel's lock is still held

    Raises:
        - AssertionError when the socket file is gone or the lock was released by the refused start
    """
    home     = build_socket_directory()                              # the socket path under it must stay short
    store, _ = build_store()
    first    = prepare_service( build_state(), home, store=store )
    server   = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
    try:
        server.bind( first.socket_path )
        server.listen()
        with pytest.raises( ServiceRefused ): prepare_service( build_state(), home, store=store, probe=lambda path: None )
        assert os.path.exists( first.socket_path ) and first.lock_descriptor is not None
        with pytest.raises( ServiceRefused ): prepare_service( build_state(), home, store=store, probe=lambda path: None )
    finally:
        server.close()
        kernel_service.release_socket_lock( first )


def is_socket_lock_held( socket_path ):
    """
    Report whether some process holds the socket lock beside socket_path.

    It probes with a descriptor of its own.

    Requires:
        - the lock file `<socket_path>.lock` exists

    Ensures:
        - returns True when a non-blocking exclusive flock on a fresh descriptor is refused, and False otherwise
        - a lock this probe takes is released before it returns

    Raises:
        - nothing
    """
    descriptor = os.open( socket_path + kernel_service.LOCK_SUFFIX, os.O_RDWR )
    try:
        fcntl.flock( descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB )
    except BlockingIOError:
        return True
    finally:
        os.close( descriptor )
    return False


def test_the_socket_lock_is_released_when_the_process_holding_it_is_killed( tmp_path ):
    """
    Verify the system releases the socket lock of a kernel that dies without cleanup.

    A child process takes the lock with `take_socket_lock` and is killed with SIGKILL, so no `release_socket_lock` runs.

    Ensures:
        - while the child lives, `prepare_service` on the same home raises ServiceRefused
        - once the child is killed, a start succeeds, though the lock file is still on disk

    Raises:
        - AssertionError when the start is not refused while the child lives, or is refused after it died
    """
    store, _     = build_store()
    directory    = Path( kernel_service.get_kernel_directory( str( tmp_path ) ) )
    directory.mkdir( parents=True, exist_ok=True )
    socket_path  = str( directory / kernel_service.SOCKET_NAME )
    package_root = str( get_source_root() )
    script       = ( "import sys, time; from uhw_kernel.kernel_service import take_socket_lock; "
                     "take_socket_lock( sys.argv[ 1 ] ); print( 'held', flush=True ); time.sleep( 60 )" )
    child        = subprocess.Popen( [ sys.executable, "-c", script, socket_path ], stdout=subprocess.PIPE, text=True,
                                     env={ **os.environ, "PYTHONPATH": package_root } )
    try:
        assert child.stdout.readline().strip() == "held"
        with pytest.raises( ServiceRefused, match="already serving" ): prepare_service( build_state(), str( tmp_path ), store=store )
    finally:
        child.kill()
        child.wait( timeout=10 )
        child.stdout.close()
    assert os.path.exists( socket_path + kernel_service.LOCK_SUFFIX )
    context = prepare_service( build_state(), str( tmp_path ), store=store )
    assert is_socket_lock_held( socket_path )
    kernel_service.release_socket_lock( context )
    assert not is_socket_lock_held( socket_path )


def test_a_lock_file_left_on_disk_with_no_holder_does_not_block_a_start( tmp_path ):
    """
    Verify a lock file nobody holds, as one a stopped kernel leaves, lets a start through.

    Ensures:
        - with `kernel.sock.lock` already on disk, and holding text, `prepare_service` succeeds and its context holds the lock
        - the start does not truncate or remove the lock file

    Raises:
        - AssertionError when the start is refused, or the lock is not held, or the file is changed
    """
    store, _  = build_store()
    directory = Path( kernel_service.get_kernel_directory( str( tmp_path ) ) )
    directory.mkdir( parents=True, exist_ok=True )
    lock_path = directory / ( kernel_service.SOCKET_NAME + kernel_service.LOCK_SUFFIX )
    lock_path.write_text( "left by an earlier kernel" )
    context   = prepare_service( build_state(), str( tmp_path ), store=store )
    try:
        assert context.lock_descriptor is not None and is_socket_lock_held( context.socket_path )
        assert lock_path.read_text() == "left by an earlier kernel"
    finally:
        kernel_service.release_socket_lock( context )


def test_a_kernel_that_loses_the_claim_leaves_the_winners_socket_and_lock_in_place_on_its_way_out():
    """
    Verify a refused kernel removes nothing of the winner's, on its way out included.

    The winner holds the lock with its socket bound and listening. The loser runs `build_entry_points`' `prepare`, the path `main` takes.
    It is refused, and `main` then returns 78 without further cleanup. So the state after the refusal is the state on its way out.

    Ensures:
        - the loser's `prepare` raises ServiceRefused, and holds no context
        - the winner's socket file and lock file are still on disk, and the lock is still held, by the winner's descriptor
        - the winner's socket still accepts a connection

    Raises:
        - AssertionError when any of the winner's socket, lock file or lock is gone after the refusal
    """
    home      = build_socket_directory()                                 # the socket path under it must stay short
    store, _  = build_store()
    winner    = prepare_service( build_state(), home, store=store )
    lock_path = winner.socket_path + kernel_service.LOCK_SUFFIX
    server    = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM )
    try:
        server.bind( winner.socket_path )
        server.listen()

        def answer_one_health_request():
            """Ensures: answers one `/health` request with process 4242, so the probe returns at once."""
            connection, _ = server.accept()
            with connection:
                connection.recv( 4096 )
                connection.sendall( b'HTTP/1.0 200 OK\r\n\r\n{"process_id": 4242}' )

        thread = threading.Thread( target=answer_one_health_request, daemon=True )
        thread.start()
        prepare, _ = kernel_service.build_entry_points( home )
        with pytest.raises( ServiceRefused, match="already serving" ): prepare( build_state(), home )
        thread.join( timeout=5 )
        assert os.path.exists( winner.socket_path ) and os.path.exists( lock_path )
        assert is_socket_lock_held( winner.socket_path )
        with socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ) as client: client.connect( winner.socket_path )
    finally:
        server.close()
        kernel_service.release_socket_lock( winner )
    assert not is_socket_lock_held( winner.socket_path )


def test_the_socket_lock_descriptor_is_not_inherited_by_child_processes( tmp_path ):
    """
    Verify the lock's descriptor is close-on-exec.

    A persona process the kernel spawns then cannot keep the lock after the kernel dies.

    Ensures:
        - the context's lock descriptor is not inheritable
        - a child started with `close_fds=False` cannot see the descriptor

    Raises:
        - AssertionError when the descriptor is inheritable or open in the child
    """
    store, _ = build_store()
    context  = prepare_service( build_state(), str( tmp_path ), store=store )
    try:
        assert not os.get_inheritable( context.lock_descriptor )
        script = f"import os, sys; sys.exit( 1 if os.path.exists( '/proc/self/fd/{context.lock_descriptor}' ) else 0 )"
        assert subprocess.run( [ sys.executable, "-c", script ], close_fds=False, timeout=30 ).returncode == 0
    finally:
        kernel_service.release_socket_lock( context )


def test_a_second_kernel_is_refused_until_the_first_has_flushed_its_registry():
    """
    Verify the socket lock outlasts the socket file, through the final registry flush.

    At each registry flush after readiness, tries a second `prepare_service` on the same home and records whether it was refused.

    Ensures:
        - the final flush, which comes after the socket file was removed, runs with a second start refused
        - once `serve_kernel` has returned, a start succeeds

    Raises:
        - AssertionError when a second start was accepted at any flush, or none was tried after the socket was removed
        - TimeoutError when `serve_kernel` does not stop within 10 seconds
    """
    home            = build_socket_directory()
    store, sent     = build_store()
    context         = prepare_service( build_state(), home, store=store )
    original_flush  = context.registry.flush
    attempts        = []

    def flush_and_try_a_second_start():
        """Ensures: records whether a second start is refused once the socket is gone; then flushes."""
        if not os.path.exists( context.socket_path ) and [ item for item in sent if item[ 0 ] == "READY=1\n" ]:
            try:
                prepare_service( build_state(), home, store=build_store()[ 0 ] )
                attempts.append( "accepted" )
            except ServiceRefused:
                attempts.append( "refused" )
        original_flush()

    context.registry.flush = flush_and_try_a_second_start

    async def scenario():
        """Ensures: runs the kernel until ready, sends SIGTERM and returns what it returns."""
        task = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, home ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), signal.SIGTERM )
        return await asyncio.wait_for( task, 10 )

    assert asyncio.run( scenario() ) == "stop"
    assert attempts and set( attempts ) == { "refused" }
    kernel_service.release_socket_lock( prepare_service( build_state(), home, store=store ) )
