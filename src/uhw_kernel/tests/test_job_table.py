"""
Tests for the job table on the kernel's loop, its two routes and its two commands.

They cover the ticking task, the catch-up, the forced run and its refusals, and the log sweep's dry run.
Everything runs on the fakes, with no kernel process.
"""
import asyncio
import io
import json
import os
import threading
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import cli
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.job_table import ( NOT_BUILT_WORDS, JobAlreadyRunning, JobTable, JobUnknown, build_job_table, do_nothing_yet,
                                   run_on_loop )
from uhw_kernel.jobs import Daily, Every, Job, Scheduler, build_default_jobs, read_last_run, write_last_run
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.test_api import PERSONA, Harness, run
from uhw_kernel.tests.test_cli import Server

ZONE      = ZoneInfo( "America/New_York" )
JOB_NAMES = ( "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" )
VALUES    = { "kernel log retain minutes": 60, "kernel log persona max megabytes": 128,
              "kernel job memento verify enabled": True, "kernel job archive sweep enabled": True }


def at( text ):
    """Ensures: the aware time `text` names in New York."""
    return datetime.fromisoformat( text ).replace( tzinfo=ZONE )


def inline( function, *arguments ):
    """
    Run a function on the loop's own thread, awaitable like `asyncio.to_thread`.

    Tests that read records in order use it in place of a worker thread.
    """
    async def call():
        """Ensures: the function's result."""
        return function( *arguments )
    return call()


def make_table( actions=None, last_run=None, run_in_thread=inline, now=None, previews=None, enabled=True ):
    """
    Build a JobTable over the five default jobs with recording actions.

    Ensures:
        - returns ( table, records, ran ): records holds every ( kind, data ) written; ran the names of the actions run

    Raises:
        - nothing
    """
    records, ran = [], []
    def recorder( name ):
        """Ensures: an action that records its name."""
        return lambda moment: ran.append( name ) or {}
    table_actions = { name: recorder( name ) for name in JOB_NAMES } | { "tree.sweep": do_nothing_yet, "usage.rollup": do_nothing_yet } | dict( actions or {} )
    scheduler = Scheduler( build_default_jobs( ZONE, table_actions, enabled, enabled ), last_run,
                           write_record=lambda kind, data: records.append( ( kind, data ) ) )
    table = JobTable( scheduler, ZONE, previews=previews, run_in_thread=run_in_thread, get_time=( lambda: now ) if now is not None else None )
    return table, records, ran


def kinds_of( records, kind ):
    """Ensures: the data of every record of `kind`, in order."""
    return [ data for record_kind, data in records if record_kind == kind ]


# ---------------------------------------------------------------- I1: the catch-up and the tick

def test_lifecycle_5_a_kernel_started_with_a_file_twelve_days_old_runs_each_job_once_and_none_more_at_the_next_tick( tmp_path ):
    """
    Lifecycle-5's catch-up, on a settings copy with both switches on.

    Ensures:
        - the first tick writes five `job.started` and five `job.finished`, one for each job, `memento.verify` and `archive.sweep` among them
        - `tree.sweep` and `usage.rollup` finish ok, saying "the not-built words" (open decision 8a)
        - a tick 30 seconds later writes no `job.started`; `jobs.json` holds the catch-up's time for each job
    """
    path  = str( tmp_path / "jobs.json" )
    now   = at( "2026-12-07 10:00:00" )
    write_last_run( path, { name: now - timedelta( days=12 ) for name in JOB_NAMES }, ZONE )
    table, records, ran = make_table( last_run=read_last_run( path, ZONE ) )
    table.scheduler.save_last_run = lambda last_run: write_last_run( path, last_run, ZONE )
    run( table.tick( now ) )
    assert sorted( data[ "name" ] for data in kinds_of( records, "job.started" ) ) == sorted( JOB_NAMES )
    assert sorted( data[ "name" ] for data in kinds_of( records, "job.finished" ) ) == sorted( JOB_NAMES )
    assert sorted( ran ) == [ "archive.sweep", "log.sweep", "memento.verify" ]
    finished = { data[ "name" ]: data for data in kinds_of( records, "job.finished" ) }
    for name in ( "tree.sweep", "usage.rollup" ):
        assert finished[ name ][ "ok" ] is True and finished[ name ][ "detail" ] == { "skipped": NOT_BUILT_WORDS }
    run( table.tick( now + timedelta( seconds=30 ) ) )
    assert len( kinds_of( records, "job.started" ) ) == 5
    assert read_last_run( path, ZONE ) == { name: now for name in JOB_NAMES }


def test_the_ticking_task_ticks_at_once_then_every_period_with_an_aware_time_and_ends_at_the_stop():
    """
    The ticking task ticks at once, then every period, with an aware time.

    Ensures:
        - `run_ticks` ticks before its first wait (the start's catch-up, after `READY=1`) and again after each wait
        - each tick is given `get_time()`; by default an aware time of the application's zone
        - it returns once `stop` is set
    """
    table, _, _ = make_table()
    seen        = []
    async def record( now ):
        """Ensures: the tick's `now` recorded."""
        seen.append( now )
        return {}
    table.tick = record
    async def scenario():
        """Ensures: two or more ticks, then the stop."""
        stop = asyncio.Event()
        task = asyncio.create_task( table.run_ticks( stop, sleep_seconds=0.05 ) )
        await asyncio.sleep( 0.01 )
        assert len( seen ) == 1                                        # the catch-up, before any wait
        await asyncio.sleep( 0.12 )
        stop.set()
        await asyncio.wait_for( task, 1 )
    run( scenario() )
    assert len( seen ) >= 2
    assert all( moment.tzinfo is not None and moment.utcoffset() is not None for moment in seen )
    assert str( seen[ 0 ].tzinfo ) == "America/New_York"


def test_a_slow_action_runs_in_a_worker_thread_and_does_not_hold_up_health( tmp_path ):
    """
    A slow action runs in a worker thread and does not hold up `/health`.

    Ensures:
        - while a job's action blocks for half a second in its thread, `/health` answers at once on the same loop
        - the action ran off the loop's thread
    """
    threads = []
    def slow( now ):
        """Ensures: half a second of blocking work, its thread recorded."""
        threads.append( threading.get_ident() )
        time.sleep( 0.5 )
        return {}
    harness = Harness( tmp_path )
    table, records, _ = make_table( actions={ "log.sweep": slow }, run_in_thread=asyncio.to_thread )
    harness.services.jobs = table
    async def scenario():
        """Ensures: `/health` timed while the slow job runs."""
        task = table.start_forced_run( "log.sweep" )
        async with harness.client() as client:
            began    = time.monotonic()
            response = await client.get( "/health" )
            took     = time.monotonic() - began
        assert not task.done()
        await task
        return response, took, threading.get_ident()
    response, took, loop_thread = run( scenario() )
    assert response.status_code == 200 and took < 0.25
    assert threads and threads[ 0 ] != loop_thread
    assert kinds_of( records, "job.finished" )[ 0 ][ "ok" ] is True


def test_a_due_job_found_running_at_a_tick_writes_job_skipped_and_is_not_run_twice():
    """
    A due job found running at a tick writes `job.skipped` and runs once.

    Ensures:
        - a tick that finds a due job held by a forced run writes `job.skipped { name, reason: running }` (row 278 keeps it)
        - the job's action runs once, for the forced run
    """
    gate  = threading.Event()
    calls = []
    def held( now ):
        """Ensures: blocks until the gate opens."""
        calls.append( now )
        gate.wait( 2 )
        return {}
    now = at( "2026-12-07 10:00:00" )
    table, records, _ = make_table( actions={ "log.sweep": held }, run_in_thread=asyncio.to_thread, now=now,
                                    last_run={ name: now for name in JOB_NAMES if name != "log.sweep" } | { "log.sweep": now - timedelta( hours=2 ) } )
    async def scenario():
        """Ensures: a forced run, a tick while it runs, then the run's end."""
        task = table.start_forced_run( "log.sweep" )
        await table.tick( now )
        gate.set()
        await task
    run( scenario() )
    assert len( calls ) == 1
    assert ( "job.skipped", { "name": "log.sweep", "reason": "running" } ) in records


def test_run_on_loop_calls_back_on_the_loop_from_a_worker_thread_and_awaits_a_coroutine():
    """
    `run_on_loop` calls back on the loop from a worker thread.

    Ensures:
        - a plain function and a coroutine function both run on the loop's thread, called from a worker thread
        - their results come back to the thread
    """
    async def scenario():
        """Ensures: two calls back from a thread."""
        loop  = asyncio.get_running_loop()
        owner = threading.get_ident()
        async def later( value ):
            """Ensures: the value and the thread it ran on."""
            await asyncio.sleep( 0 )
            return value, threading.get_ident()
        def work():
            """Ensures: both calls made from the worker thread."""
            return run_on_loop( loop, lambda: threading.get_ident() ), run_on_loop( loop, later, 7 )
        plain, ( value, thread ) = await asyncio.to_thread( work )
        return owner, plain, value, thread
    owner, plain, value, thread = run( scenario() )
    assert plain == owner and thread == owner and value == 7


# ---------------------------------------------------------------- I1: the log sweep is F3's

def plant( path, minutes_old, now, size=10 ):
    """Ensures: a file of `size` bytes at path, modified `minutes_old` minutes before now."""
    os.makedirs( os.path.dirname( path ), exist_ok=True )
    with open( path, "wb" ) as handle: handle.write( b"x" * size )
    stamp = now.timestamp() - minutes_old * 60
    os.utime( path, ( stamp, stamp ) )


def test_the_tables_log_sweep_is_f3s_sweep_applying_and_its_dry_run_lists_without_deleting_or_writing( tmp_path ):
    """
    The table's `log.sweep` is the log sweep; its dry run deletes nothing.

    Ensures:
        - the dry run lists the expired unregistered folder in `log.swept`'s fields and deletes and writes nothing
        - the forced `log.sweep` deletes the expired folder only, writes one `log.swept` (on the loop), and `job.*` around it
        - a registered persona's young segment is kept
    """
    now       = datetime.now( ZONE ).replace( microsecond=0 )
    kernel    = tmp_path / ".lupin" / "kernel"
    registry  = Registry( str( kernel / "registry.json" ) )
    registry.rows[ "a1b2c3d4" ] = PersonaRow( "a1b2c3d4", "worker", "agy", "fable-5.1-high", "uhw", "agy.cli@uhw.deepily.ai", "/w" )
    plant( str( kernel / "personas" / "deadbeef" / "log" / "0001.jsonl" ), 61, now )
    plant( str( kernel / "personas" / "a1b2c3d4" / "log" / "0001.jsonl" ), 5, now )
    records = []
    async def scenario():
        """Ensures: the dry run, then the forced run."""
        table = build_job_table( str( kernel ), str( kernel / "log" ), VALUES, ZONE, registry, lambda kind, data: records.append( ( kind, data ) ),
                                 asyncio.get_running_loop() )
        table.get_time = lambda: now
        preview = await table.preview_run( "log.sweep" )
        assert records == [] and ( kernel / "personas" / "deadbeef" ).exists()
        assert "log.sweep" not in table.scheduler.last_run
        await table.start_forced_run( "log.sweep" )
        return preview
    preview = run( scenario() )
    assert preview == [ { "persona_id": "deadbeef", "deleted": [ "log/0001.jsonl" ], "bytes": 10, "reason": "unregistered" } ]
    assert [ kind for kind, _ in records ] == [ "job.started", "log.swept", "job.finished" ]
    assert records[ 0 ][ 1 ] == { "name": "log.sweep", "forced": True }
    assert records[ 2 ][ 1 ][ "ok" ] is True and records[ 2 ][ 1 ][ "detail" ][ "deleted" ] == 1
    assert not ( kernel / "personas" / "deadbeef" ).exists() and ( kernel / "personas" / "a1b2c3d4" / "log" / "0001.jsonl" ).exists()
    assert json.loads( ( kernel / "jobs.json" ).read_text() ).keys() == { "log.sweep" }


def test_a_table_built_without_the_memento_and_archive_actions_fails_them_rather_than_passing_silently( tmp_path ):
    """
    A table without the memento and archive actions fails them, never silently.

    Ensures:
        - `memento.verify` and `archive.sweep` not handed to `build_job_table` finish `ok: false`
        - handed in `actions`, they replace the stand-in
    """
    records = []
    async def scenario():
        """Ensures: one tick over each table."""
        loop     = asyncio.get_running_loop()
        registry = Registry( str( tmp_path / "registry.json" ) )
        bare     = build_job_table( str( tmp_path / "k1" ), str( tmp_path / "k1" / "log" ), VALUES, ZONE, registry, lambda kind, data: records.append( ( kind, data ) ), loop )
        await bare.tick( datetime.now( ZONE ) )
        wired    = build_job_table( str( tmp_path / "k2" ), str( tmp_path / "k2" / "log" ), VALUES, ZONE, registry, lambda kind, data: records.append( ( kind, data ) ), loop,
                                    actions={ "memento.verify": lambda now: { "due": [] }, "archive.sweep": lambda now: { "deleted": 0 } } )
        await wired.tick( datetime.now( ZONE ) )
    run( scenario() )
    finished = kinds_of( records, "job.finished" )
    first    = { data[ "name" ]: data[ "ok" ] for data in finished[ :5 ] }
    second   = { data[ "name" ]: data[ "ok" ] for data in finished[ 5: ] }
    assert first[ "memento.verify" ] is False and first[ "archive.sweep" ] is False
    assert all( second.values() )


# ---------------------------------------------------------------- I2: the forced run and the table

def test_a_forced_run_of_a_job_already_running_is_refused_with_nothing_written():
    """
    A forced run of a running job is refused with nothing written.

    Ensures:
        - a second `start_forced_run` of a running job raises JobAlreadyRunning and writes nothing (row 278, every job)
        - an unknown name raises JobUnknown
    """
    gate = threading.Event()
    table, records, _ = make_table( actions={ "tree.sweep": lambda now: gate.wait( 2 ) and {} }, run_in_thread=asyncio.to_thread )
    async def scenario():
        """Ensures: the two refusals while the first run is held."""
        task = table.start_forced_run( "tree.sweep" )
        with pytest.raises( JobAlreadyRunning ): table.start_forced_run( "tree.sweep" )
        with pytest.raises( JobUnknown ): table.start_forced_run( "no.such" )
        written = list( records )
        gate.set()
        await task
        return written
    written = run( scenario() )
    assert written == [ ( "job.started", { "name": "tree.sweep", "forced": True } ) ]


def test_the_table_describes_each_job_and_status_carries_five_fields():
    """
    The table describes each job; `/status` carries four fields.

    Ensures:
        - before a run since the start: `last_status` and `detail` null; `last_run` from `jobs.json`
        - after a run: `last_status` "ok", the detail, `next_run` one cadence on; a job that does nothing shows "the not-built words"
        - `/status`'s entry is name, last_run, next_run, last_status and detail, the not-built words for a job that does nothing (K1)
    """
    now = at( "2026-12-07 10:00:00" )
    table, _, _ = make_table( last_run={ "usage.rollup": now - timedelta( days=1 ) }, now=now )
    before = { job[ "name" ]: job for job in table.describe_jobs() }
    assert [ job[ "name" ] for job in table.describe_jobs() ] == list( JOB_NAMES )
    assert before[ "usage.rollup" ][ "last_status" ] is None and before[ "usage.rollup" ][ "last_run" ] == "2026-12-06T10:00:00-05:00"
    assert before[ "memento.verify" ] == { "name": "memento.verify", "cadence": "daily at 03:30", "enabled": True, "running": False,
                                           "last_run": None, "next_run": None, "last_status": None, "detail": None }
    run( table.tick( now ) )
    after = { job[ "name" ]: job for job in table.describe_jobs() }
    assert after[ "tree.sweep" ][ "detail" ] == { "skipped": NOT_BUILT_WORDS } and after[ "tree.sweep" ][ "last_status" ] == "ok"
    assert after[ "tree.sweep" ][ "cadence" ] == "every 3600 s" and after[ "tree.sweep" ][ "next_run" ] == "2026-12-07T11:00:00-05:00"
    status = { job[ "name" ]: job for job in table.describe_status_jobs() }
    assert all( job.keys() == { "name", "last_run", "next_run", "last_status", "detail" } for job in status.values() )
    assert status[ "tree.sweep" ][ "detail" ] == NOT_BUILT_WORDS and status[ "usage.rollup" ][ "detail" ] == NOT_BUILT_WORDS


def test_the_scheduler_keeps_the_last_result_in_memory_and_is_due_ignores_running():
    """
    The scheduler keeps the last result in memory only.

    Ensures:
        - `finish_run` keeps `{ ok, detail }` in `results`; a fresh scheduler over the same `last_run` has none (null after a restart)
        - `is_due` says due for a running job; `list_due_jobs` still leaves it out
    """
    now       = at( "2026-12-07 10:00:00" )
    scheduler = Scheduler( [ Job( "log.sweep", Every( 60 ), lambda moment: { "ok": False, "why": "x" } ) ] )
    scheduler.force( "log.sweep", now )
    assert scheduler.results == { "log.sweep": { "ok": False, "detail": { "ok": False, "why": "x" } } }
    assert Scheduler( list( scheduler.jobs.values() ), scheduler.last_run ).results == {}
    later = now + timedelta( minutes=2 )
    scheduler.begin_run( "log.sweep" )
    assert scheduler.is_due( "log.sweep", later ) and scheduler.list_due_jobs( later ) == []
    assert Daily( datetime.min.time().replace( hour=4 ), ZONE ).describe_cadence() == "daily at 04:00"


# ---------------------------------------------------------------- I2: the routes

def build_harness( tmp_path, **options ):
    """
    Build an API harness whose services hold a JobTable.

    Ensures:
        - returns ( harness, table, records ), the table from `make_table( **options )`
    """
    harness = Harness( tmp_path )
    table, records, _ = make_table( **options )
    harness.services.jobs = table
    return harness, table, records


def test_get_jobs_is_the_table_and_the_operators_alone( tmp_path ):
    """
    `GET /jobs` is the table, and the operator's alone.

    Ensures:
        - `GET /jobs` answers 200 `{ jobs: [ … ] }` with the five jobs
        - a persona is refused 403 `operator_only`
    """
    harness, _, _ = build_harness( tmp_path )
    async def scenario():
        """Ensures: the two reads."""
        async with harness.client() as client: operator = await client.get( "/jobs" )
        async with harness.client( PERSONA( "a1b2c3d4" ) ) as client: persona = await client.get( "/jobs" )
        return operator, persona
    operator, persona = run( scenario() )
    assert operator.status_code == 200 and [ job[ "name" ] for job in operator.json()[ "jobs" ] ] == list( JOB_NAMES )
    assert persona.status_code == 403 and persona.json()[ "error" ][ "code" ] == "operator_only"


def test_post_run_answers_202_and_a_second_while_running_is_409_state_conflict( tmp_path ):
    """
    A forced run answers 202; a second while it runs is 409.

    Ensures:
        - the forced run answers 202 with the job's entry, `running` true, and writes `job.started { forced: true }` then `job.finished`
        - a second request while it runs answers 409 `state_conflict`, `<name> is already running`, and writes no `job.*`
        - an unknown job is 422 `invalid_value` on `name`; a persona is 403
    """
    gate = threading.Event()
    harness, table, records = build_harness( tmp_path, actions={ "archive.sweep": lambda now: gate.wait( 2 ) and { "deleted": 0 } }, run_in_thread=asyncio.to_thread )
    async def scenario():
        """Ensures: the run, the refusals, then the run's end."""
        async with harness.client() as client:
            first   = await client.post( "/jobs/archive.sweep/run" )
            second  = await client.post( "/jobs/archive.sweep/run" )
            unknown = await client.post( "/jobs/no.such/run" )
        async with harness.client( PERSONA( "a1b2c3d4" ) ) as client: persona = await client.post( "/jobs/archive.sweep/run" )
        gate.set()
        await table.wait_for_forced_runs()
        return first, second, unknown, persona
    first, second, unknown, persona = run( scenario() )
    assert first.status_code == 202 and first.json()[ "name" ] == "archive.sweep" and first.json()[ "running" ] is True
    assert second.status_code == 409 and second.json()[ "error" ][ "code" ] == "state_conflict"
    assert second.json()[ "error" ][ "message" ] == "archive.sweep is already running"
    assert unknown.status_code == 422 and unknown.json()[ "error" ][ "code" ] == "invalid_value" and unknown.json()[ "error" ][ "detail" ][ "field" ] == "name"
    assert persona.status_code == 403
    jobs = [ ( kind, data[ "name" ] ) for kind, data in records if kind.startswith( "job." ) ]
    assert jobs == [ ( "job.started", "archive.sweep" ), ( "job.finished", "archive.sweep" ) ]
    assert kinds_of( records, "job.started" )[ 0 ][ "forced" ] is True


def test_the_sweeps_dry_run_answers_200_outside_the_forced_run_even_while_it_runs( tmp_path ):
    """
    The sweep's dry run answers 200 outside the forced run.

    Ensures:
        - `{ dry_run: true }` on `log.sweep` answers 200 `{ dry_run: true, would_delete: [ … ] }`, writes no `job.*`, moves no `last_run`
        - it answers 200 while the job runs; the apply then is 409
        - `dry_run` on another job is 422 `invalid_value` on `dry_run`
    """
    gate  = threading.Event()
    rows  = [ { "persona_id": None, "deleted": [ "0001.jsonl" ], "bytes": 3, "reason": "age" } ]
    harness, table, records = build_harness( tmp_path, actions={ "log.sweep": lambda now: gate.wait( 2 ) and {} }, run_in_thread=asyncio.to_thread,
                                             previews={ "log.sweep": lambda now: rows } )
    async def scenario():
        """Ensures: dry runs idle and while running, an apply while running, a dry run elsewhere."""
        async with harness.client() as client:
            idle    = await client.post( "/jobs/log.sweep/run", json={ "dry_run": True } )
            written = list( records )
            await client.post( "/jobs/log.sweep/run" )
            busy    = await client.post( "/jobs/log.sweep/run", json={ "dry_run": True } )
            apply   = await client.post( "/jobs/log.sweep/run", json={ "dry_run": False } )
            other   = await client.post( "/jobs/tree.sweep/run", json={ "dry_run": True } )
        gate.set()
        await table.wait_for_forced_runs()
        return idle, written, busy, apply, other
    idle, written, busy, apply, other = run( scenario() )
    assert idle.status_code == 200 and idle.json() == { "dry_run": True, "would_delete": rows } and written == []
    assert busy.status_code == 200 and busy.json()[ "would_delete" ] == rows
    assert apply.status_code == 409 and apply.json()[ "error" ][ "message" ] == "log.sweep is already running"
    assert other.status_code == 422 and other.json()[ "error" ][ "detail" ][ "field" ] == "dry_run"
    assert len( kinds_of( records, "job.started" ) ) == 1


# ---------------------------------------------------------------- I2: the commands

def lupin( *arguments ):
    """Ensures: ( exit code, standard output, standard error ) of `cli.main`."""
    out, err = io.StringIO(), io.StringIO()
    code = cli.main( list( arguments ), out=out, err=err )
    return code, out.getvalue(), err.getvalue()


@pytest.fixture
def job_kernel( tmp_path, monkeypatch ):
    """
    Serve a harness with a job table on a socket.

    Its `archive.sweep` is held by a gate the test opens.

    Ensures:
        - yields ( server, gate ); `LUPIN_KERNEL_SOCKET` names the socket; the server is stopped after
    """
    gate   = threading.Event()
    server = Server( tmp_path )
    table, _, _ = make_table( actions={ "archive.sweep": lambda now: gate.wait( 5 ) and { "deleted": 2 } }, run_in_thread=asyncio.to_thread )
    server.harness.services.jobs = table
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    monkeypatch.setattr( cli, "JOB_POLL_SECONDS", 0.05 )
    yield server, gate
    gate.set()
    server.stop()


def test_lupin_kernel_jobs_prints_a_line_per_job_or_the_raw_table( job_kernel ):
    """
    `lupin kernel jobs` prints a line per job, or the raw table.

    Ensures:
        - each job is one line with its name, cadence and enabled; `--json` prints the route's document
    """
    code, out, err = lupin( "kernel", "jobs" )
    assert code == 0 and err == "" and len( out.splitlines() ) == 5
    assert out.splitlines()[ 2 ].startswith( "log.sweep" ) and "every 3600 s" in out and "last result -" in out
    code, out, _ = lupin( "kernel", "jobs", "--json" )
    assert code == 0 and [ job[ "name" ] for job in json.loads( out )[ "jobs" ] ] == list( JOB_NAMES )


def test_lupin_kernel_job_run_waits_for_the_runs_end_and_prints_its_result( job_kernel ):
    """
    `lupin kernel job run` waits for the run's end and prints its result.

    Ensures:
        - the command does not return at the 202: it returns once the run has finished, printing `last result ok` and the detail
        - a job that does nothing prints "the not-built words"
    """
    server, gate = job_kernel
    threading.Timer( 0.3, gate.set ).start()
    began = time.monotonic()
    code, out, err = lupin( "kernel", "job", "run", "archive.sweep" )
    assert code == 0 and err == "" and time.monotonic() - began >= 0.25
    assert out.startswith( "archive.sweep" ) and "last result ok" in out and '{"deleted": 2}' in out
    code, out, _ = lupin( "kernel", "job", "run", "usage.rollup", "--json" )
    assert code == 0 and json.loads( out )[ "detail" ] == { "skipped": NOT_BUILT_WORDS }


def test_lupin_kernel_job_run_refusals_through_cli_main( job_kernel, tmp_path, monkeypatch ):
    """
    The refusals of `lupin kernel job run`, through `cli.main`.

    Ensures:
        - a job already running: `lupin: archive.sweep is already running`, exit 1 (row 278)
        - an unknown job: a usage refusal, exit 2, the usage on standard error
        - a missing variable or setting: one line, exit 1; a kernel nobody answers: exit 3
        - a run that outlasts the wait: one line, exit 1
    """
    server, gate = job_kernel
    assert cli.call_kernel( "POST", "/jobs/archive.sweep/run" )[ 0 ] == 202
    assert lupin( "kernel", "job", "run", "archive.sweep" ) == ( 1, "", "lupin: archive.sweep is already running\n" )
    monkeypatch.setattr( cli, "JOB_WAIT_SECONDS", 0.2 )
    monkeypatch.setattr( cli, "wait_for_job", lambda name: None )
    code, out, err = lupin( "kernel", "job", "run", "log.sweep" )
    assert code == 1 and out == "" and len( err.splitlines() ) == 1 and "has not finished" in err
    code, out, err = lupin( "kernel", "job", "run", "no.such" )
    assert code == 2 and "'no.such' is not a job" in err and "usage:" in err
    assert lupin( "kernel", "job", "start", "log.sweep" )[ 0 ] == 2
    gate.set()
    def refuse( *arguments, **options ):
        """Raises: ConfigurationError, as for an unset variable."""
        raise ConfigurationError( "LUPIN_ROOT", "missing: the variable is required" )
    monkeypatch.setattr( cli, "call_kernel", refuse )
    for command in ( ( "kernel", "jobs" ), ( "kernel", "job", "run", "log.sweep" ) ):
        assert lupin( *command ) == ( 1, "", "lupin: LUPIN_ROOT: missing: the variable is required\n" ), command
    monkeypatch.undo()
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", str( tmp_path / "nothing.sock" ) )
    for command in ( ( "kernel", "jobs" ), ( "kernel", "job", "run", "log.sweep" ) ):
        code, out, err = lupin( *command )
        assert code == 3 and "not running" in err and out == "", command


def test_a_failed_run_exits_1_with_its_result_printed( tmp_path, monkeypatch ):
    """
    A failed run exits 1 with its result printed.

    Ensures:
        - a run that finished `ok: false` prints its line, `last result failed`, and exits 1
    """
    server = Server( tmp_path )
    table, _, _ = make_table( actions={ "log.sweep": lambda now: { "ok": False, "failed": [ "/x" ] } }, run_in_thread=asyncio.to_thread )
    server.harness.services.jobs = table
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    monkeypatch.setattr( cli, "JOB_POLL_SECONDS", 0.05 )
    try:
        code, out, err = lupin( "kernel", "job", "run", "log.sweep" )
    finally:
        server.stop()
    assert code == 1 and "last result failed" in out and err == ""


# ---------------------------------------------------------------- I6: `lupin kernel sweep`

SWEPT_ROWS = [ { "persona_id": "deadbeef", "deleted": [ "log/0001.jsonl", "inbox.json" ], "bytes": 30, "reason": "unregistered" },
               { "persona_id": None, "deleted": [ "2026.01.01-000000.jsonl" ], "bytes": 7, "reason": "age" } ]


@pytest.fixture
def sweep_kernel( tmp_path, monkeypatch ):
    """
    Serve a harness whose `log.sweep` has a fixed dry run and a gated apply.

    The test opens the gate.

    Ensures:
        - yields ( gate, records ); `LUPIN_KERNEL_SOCKET` names the socket; the server is stopped after
    """
    gate   = threading.Event()
    server = Server( tmp_path )
    table, records, _ = make_table( actions={ "log.sweep": lambda now: gate.wait( 5 ) and { "ok": True, "deleted": 2, "bytes": 37, "failed": [] } },
                                    run_in_thread=asyncio.to_thread, previews={ "log.sweep": lambda now: SWEPT_ROWS } )
    server.harness.services.jobs = table
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    monkeypatch.setattr( cli, "JOB_POLL_SECONDS", 0.05 )
    yield gate, records
    gate.set()
    server.stop()


def test_lupin_kernel_sweep_is_a_dry_run_by_default_listing_each_row_and_forcing_nothing( sweep_kernel ):
    """
    `lupin kernel sweep` with no option is the dry run.

    Ensures:
        - one line per row (reason, persona or `kernel`, bytes, every file), then the count; exit 0
        - no `job.*` is written, so nothing was forced; `--json` prints the route's document
    """
    _, records = sweep_kernel
    code, out, err = lupin( "kernel", "sweep" )
    lines = out.splitlines()
    assert code == 0 and err == "" and len( lines ) == 3
    assert lines[ 0 ].split()[ :2 ] == [ "unregistered", "deadbeef" ] and "30 bytes" in lines[ 0 ] and lines[ 0 ].endswith( "log/0001.jsonl, inbox.json" )
    assert lines[ 1 ].split()[ :2 ] == [ "age", "kernel" ] and lines[ 1 ].endswith( "2026.01.01-000000.jsonl" )
    assert lines[ 2 ] == "2 to delete; nothing deleted (a dry run: --apply deletes)"
    code, out, _ = lupin( "kernel", "sweep", "--json" )
    assert code == 0 and json.loads( out ) == { "dry_run": True, "would_delete": SWEPT_ROWS }
    assert [ kind for kind, _ in records if kind.startswith( "job." ) ] == []


def test_lupin_kernel_sweep_with_nothing_to_delete_says_so( tmp_path, monkeypatch ):
    """
    Ensures:
        - an empty dry run prints `nothing to delete` and exits 0
    """
    server = Server( tmp_path )
    table, _, _ = make_table( previews={ "log.sweep": lambda now: [] } )
    server.harness.services.jobs = table
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", server.path )
    try:
        assert lupin( "kernel", "sweep" ) == ( 0, "nothing to delete\n", "" )
    finally:
        server.stop()


def test_lupin_kernel_sweep_apply_forces_the_job_and_waits_and_is_refused_while_it_runs( sweep_kernel ):
    """
    `lupin kernel sweep --apply` is the forced `log.sweep`.

    Ensures:
        - while the job runs: `lupin: log.sweep is already running`, exit 1, and the dry run still answers, exit 0
        - the apply waits for the run's end and prints the job's line with its result; exit 0
        - one `job.started { forced: true }` and one `job.finished`
    """
    gate, records = sweep_kernel
    assert cli.call_kernel( "POST", "/jobs/log.sweep/run" )[ 0 ] == 202
    assert lupin( "kernel", "sweep", "--apply" ) == ( 1, "", "lupin: log.sweep is already running\n" )
    assert lupin( "kernel", "sweep" )[ 0 ] == 0
    gate.set()
    assert cli.wait_for_job( "log.sweep" ) is not None
    gate.clear()
    threading.Timer( 0.3, gate.set ).start()
    began = time.monotonic()
    code, out, err = lupin( "kernel", "sweep", "--apply" )
    assert code == 0 and err == "" and time.monotonic() - began >= 0.25
    assert out.startswith( "log.sweep" ) and "last result ok" in out and '"deleted": 2' in out
    started = kinds_of( records, "job.started" )
    assert len( started ) == 2 and all( data[ "forced" ] for data in started ) and len( kinds_of( records, "job.finished" ) ) == 2


def test_lupin_kernel_sweep_refusals_through_cli_main( sweep_kernel, tmp_path, monkeypatch ):
    """
    The refusals of `lupin kernel sweep`, through `cli.main` (row 268).

    Ensures:
        - a word beyond the options is a usage refusal, exit 2
        - a missing variable or setting: one line, exit 1, dry or applied
        - a kernel nobody answers: exit 3, dry or applied
    """
    assert lupin( "kernel", "sweep", "now" )[ 0 ] == 2
    assert lupin( "kernel", "sweep", "--force" )[ 0 ] == 2
    def refuse( *arguments, **options ):
        """Raises: ConfigurationError, as for an unset variable."""
        raise ConfigurationError( "LUPIN_ROOT", "missing: the variable is required" )
    monkeypatch.setattr( cli, "call_kernel", refuse )
    for command in ( ( "kernel", "sweep" ), ( "kernel", "sweep", "--apply" ) ):
        assert lupin( *command ) == ( 1, "", "lupin: LUPIN_ROOT: missing: the variable is required\n" ), command
    monkeypatch.undo()
    monkeypatch.setenv( "LUPIN_KERNEL_SOCKET", str( tmp_path / "nothing.sock" ) )
    for command in ( ( "kernel", "sweep" ), ( "kernel", "sweep", "--apply" ) ):
        code, out, err = lupin( *command )
        assert code == 3 and "not running" in err and out == "", command
