"""
The job table connected to the kernel's event loop (the kernel lifecycle spec, Section 8).

`JobTable` holds the one `Scheduler`. Its task ticks the table once after `READY=1`, the catch-up, and then every 30 seconds.
Each tick is given `kernel_clock.get_now( zone )`, an aware time.
Every action runs in a worker thread through `asyncio.to_thread`. The control API, the socket readers and the watchdog's
ping are never held up by a job's file work.
`job.started` and `job.finished` are written on the loop. An action that must reach the loop goes through `run_on_loop`.
A forced run is claimed on the loop before the route answers 202. A second forced run of a running job is refused (row 278).
The scheduler's `job.skipped` stays for a due run that finds the job running.
The dry run of `log.sweep` lists what the apply would delete, outside the forced run (row 277).
It writes no `job.*` and no `log.swept`, and leaves `last_run` alone.
"""
import asyncio
import contextlib
import os

from uhw_kernel.jobs import TICK_SECONDS, Scheduler, build_default_jobs, read_last_run, run_action, write_last_run
from uhw_kernel.kernel_clock import format_time, get_now
from uhw_kernel.log.sweep import apply_sweep, build_sweep_settings, classify_sweep, get_registry_states

JOBS_FILE          = "jobs.json"
PERSONAS_FOLDER    = "personas"
NOT_BUILT_WORDS    = "not built in Phase 1"                    # the plan's open decision 8a (row 277, ruling 7)
LOG_SWEEP          = "log.sweep"


class JobUnknown( Exception ):
    """The name is not a job of the table."""


class JobAlreadyRunning( Exception ):
    """A forced run of a job that is already running (row 278)."""


class DryRunRefused( Exception ):
    """A dry run asked of a job that has none: only `log.sweep` takes `dry_run` (row 277)."""


def do_nothing_yet( now ):
    """
    The action of a job this phase does not build (`tree.sweep`, `usage.rollup`).

    Ensures:
        - returns `{ skipped: NOT_BUILT_WORDS }`, so `job.finished` reads `ok: true` and says nothing was done

    Raises:
        - nothing
    """
    return { "skipped": NOT_BUILT_WORDS }


def report_unwired( now ):
    """
    Stand in for an action built elsewhere and not yet handed to the table.

    The two jobs it stands for are `memento.verify` and `archive.sweep`.

    Ensures:
        - returns `{ ok: false, error: … }`, so a table run without its action fails where it is read, never passing silently

    Raises:
        - nothing
    """
    return { "ok": False, "error": "this job's action was not handed to the job table" }


def run_on_loop( loop, function, *arguments ):
    """
    Call a function on the kernel's loop from a job's worker thread, and wait for its result.

    Requires:
        - the caller is a worker thread, never the loop's own thread (the loop would wait on itself)
        - loop is the running kernel loop

    Ensures:
        - `function( *arguments )` runs on the loop; when it returns an awaitable, that is awaited on the loop
        - returns the result, or raises what the function raised

    Raises:
        - what the function raises
    """
    async def call():
        """Ensures: the function's result, awaited when it is awaitable."""
        result = function( *arguments )
        if asyncio.iscoroutine( result ) or isinstance( result, asyncio.Future ): result = await result
        return result
    return asyncio.run_coroutine_threadsafe( call(), loop ).result()


def build_log_sweep_actions( loop, registry, personas_directory, kernel_log_directory, settings, write_record ):
    """
    Build `log.sweep`'s action and its dry run, both on the one classifier of `log/sweep.py`.

    Requires:
        - loop is the kernel loop; registry is the kernel's `Registry`, read on the loop only
        - settings is a `SweepSettings`; write_record( kind, data ) is the kernel log's writer, called on the loop only

    Ensures:
        - returns ( apply, preview ), each taking the job's `now` and meant for a worker thread
        - apply classifies and deletes (`apply_sweep`), each `log.swept` written on the loop; returns `{ ok, deleted, bytes, failed }`
        - preview classifies only and returns the rows' `log.swept` fields, deleting and writing nothing

    Raises:
        - nothing
    """
    def classify( now ):
        """Ensures: the rows the sweep would delete at `now`, the registry's states read on the loop."""
        states = run_on_loop( loop, lambda: get_registry_states( registry.list_rows() ) )
        return classify_sweep( personas_directory, kernel_log_directory, states, settings, now )

    def apply( now ):
        """Ensures: the expired files deleted and recorded; `ok` false when a file stayed."""
        result = apply_sweep( classify( now ), lambda kind, data: run_on_loop( loop, write_record, kind, data ) )
        return { "ok": not result[ "failed" ] } | result

    def preview( now ):
        """Ensures: every row's `log.swept` fields, in the classifier's order."""
        return [ row.build_record_data() for row in classify( now ) ]

    return apply, preview


class JobTable:
    """The scheduler on the kernel loop: its ticking task, forced runs, dry run and listing."""

    def __init__( self, scheduler, zone, previews=None, run_in_thread=asyncio.to_thread, get_time=None ):
        """
        Hold the scheduler and what the loop needs to run it.

        Requires:
            - scheduler is a `Scheduler` whose actions take an aware `now` and may block (they run in a worker thread)
            - zone is the application's ZoneInfo; previews maps a job name to its dry run( now ) -> list
            - run_in_thread( function, *arguments ) is awaitable; get_time() returns an aware now, by default `get_now( zone )`

        Ensures:
            - no forced run is pending

        Raises:
            - nothing
        """
        self.scheduler     = scheduler
        self.zone          = zone
        self.previews      = dict( previews or {} )
        self.run_in_thread = run_in_thread
        self.get_time      = get_time if get_time is not None else ( lambda: get_now( zone ) )
        self.forced        = set()

    async def run_job( self, name, now, began ):
        """
        Run one begun job in a worker thread and record its end on the loop.

        Ensures:
            - returns the run's ok; `job.finished` is written whatever the action did

        Raises:
            - what `finish_run` raises
        """
        try:
            detail, ok = await self.run_in_thread( run_action, self.scheduler.jobs[ name ].action, now )
        except asyncio.CancelledError:
            detail, ok = { "error": "the run was cancelled at the kernel's stop" }, False
            self.scheduler.finish_run( name, now, began, detail, ok )
            raise
        self.scheduler.finish_run( name, now, began, detail, ok )
        return ok

    async def tick( self, now ):
        """
        Run every job due at `now`, one after another.

        Ensures:
            - each due job runs once (the catch-up: once however many cadences were missed); returns { name: ok }
            - a due job found running (a forced run holds it) is not run twice: it writes `job.skipped { name, reason: running }`

        Raises:
            - nothing of its own
        """
        outcomes = {}
        for name in [ name for name in self.scheduler.jobs if self.scheduler.is_due( name, now ) ]:
            if self.scheduler.is_running( name ):
                self.scheduler.write_record( "job.skipped", { "name": name, "reason": "running" } )
                continue
            outcomes[ name ] = await self.run_job( name, now, self.scheduler.begin_run( name ) )
        return outcomes

    async def run_ticks( self, stop, sleep_seconds=TICK_SECONDS ):
        """
        Tick the table at once and then every 30 seconds until `stop` is set.

        The first tick is the start's catch-up, after `READY=1`.

        Ensures:
            - every tick is given `get_time()`, an aware time; the 30 seconds is only the wait between ticks
            - returns once `stop` is set, after the tick under way ends

        Raises:
            - nothing of its own
        """
        while not stop.is_set():
            await self.tick( self.get_time() )
            with contextlib.suppress( asyncio.TimeoutError ): await asyncio.wait_for( stop.wait(), timeout=sleep_seconds )

    def start_forced_run( self, name ):
        """
        Begin `lupin kernel job run <name>`, claimed on the loop before the route answers 202.

        Requires:
            - the caller is on the kernel loop (no wait between the check and the claim)

        Ensures:
            - `job.started { name, forced: true }` is written and the run goes on in a task; returns the task

        Raises:
            - JobUnknown when the table holds no such job
            - JobAlreadyRunning when the job is running (row 278: 409 `state_conflict`), with nothing written
        """
        if name not in self.scheduler.jobs: raise JobUnknown( name )
        if self.scheduler.is_running( name ): raise JobAlreadyRunning( name )
        now  = self.get_time()
        task = asyncio.create_task( self.run_job( name, now, self.scheduler.begin_run( name, forced=True ) ) )
        self.forced.add( task )
        task.add_done_callback( self.forced.discard )
        return task

    async def preview_run( self, name ):
        """
        The dry run of a job (`log.sweep` alone), outside the forced run.

        Ensures:
            - returns what the job's apply would delete at `get_time()`, listed in a worker thread
            - writes no `job.*` and no `log.swept`, and leaves `last_run` as it was, whether or not the job is running

        Raises:
            - JobUnknown when the table holds no such job; DryRunRefused when the job has no dry run
        """
        if name not in self.scheduler.jobs: raise JobUnknown( name )
        if name not in self.previews: raise DryRunRefused( name )
        return await self.run_in_thread( self.previews[ name ], self.get_time() )

    async def wait_for_forced_runs( self ):
        """
        Wait until every forced run under way has ended.

        An action in a thread cannot be cut; the table's jobs are bounded file work.
        """
        if self.forced: await asyncio.gather( *list( self.forced ), return_exceptions=True )

    def describe_jobs( self ):
        """
        Describe the table for `GET /jobs`, `lupin kernel jobs` and `/status`.

        Ensures:
            - returns one dictionary per job, in the table's order: `name`, `cadence`, `enabled`, `running`, `last_run`,
              `next_run` (both local times with offset, null before a first run), `last_status` (`ok`, `failed`, or null
              before a run since the start) and `detail` (the last run's, null likewise)

        Raises:
            - nothing
        """
        jobs = []
        for name, job in self.scheduler.jobs.items():
            last   = self.scheduler.last_run.get( name )
            result = self.scheduler.results.get( name )
            jobs.append( { "name": name, "cadence": job.cadence.describe_cadence(), "enabled": job.enabled,
                           "running": self.scheduler.is_running( name ),
                           "last_run": None if last is None else format_time( last.timestamp(), self.zone ),
                           "next_run": None if last is None else format_time( job.cadence.find_next_after( last ).timestamp(), self.zone ),
                           "last_status": None if result is None else ( "ok" if result[ "ok" ] else "failed" ),
                           "detail": None if result is None else result[ "detail" ] } )
        return jobs

    def describe_status_jobs( self ):
        """
        Describe the table for `/status`'s `jobs` (control API spec, Section 10.2).

        Ensures:
            - returns `name`, `last_run`, `next_run` and `last_status` of each job
        """
        return [ { key: job[ key ] for key in ( "name", "last_run", "next_run", "last_status" ) } for job in self.describe_jobs() ]


def build_job_table( kernel_directory, kernel_log_directory, values, zone, registry, write_record, loop, actions=None ):
    """
    Build the kernel's job table from the five jobs and `<kernel directory>/jobs.json`.

    Requires:
        - values is what `read_kernel_settings` returned (the two job switches and the log sweep's two settings)
        - registry is the kernel's `Registry`; write_record( kind, data ) writes the kernel log, on the loop; loop is the kernel loop
        - actions, when given, maps job names to actions( now ) that replace the defaults (the memento verify, the archive sweep)

    Ensures:
        - returns a `JobTable` whose `log.sweep` is the log sweep, applying, with its dry run; `tree.sweep` and `usage.rollup`
          do nothing and say so; `last_run` is read from `jobs.json` and written back after every run

    Raises:
        - ValueError when `jobs.json` exists and is not the table
    """
    apply, preview = build_log_sweep_actions( loop, registry, os.path.join( kernel_directory, PERSONAS_FOLDER ), kernel_log_directory,
                                              build_sweep_settings( values ), write_record )
    table_actions  = { "memento.verify": report_unwired, "archive.sweep": report_unwired, LOG_SWEEP: apply,
                       "tree.sweep": do_nothing_yet, "usage.rollup": do_nothing_yet } | dict( actions or {} )
    path           = os.path.join( kernel_directory, JOBS_FILE )
    jobs           = build_default_jobs( zone, table_actions, values[ "kernel job memento verify enabled" ], values[ "kernel job archive sweep enabled" ] )
    scheduler      = Scheduler( jobs, read_last_run( path, zone ), write_record, lambda last_run: write_last_run( path, last_run, zone ) )
    return JobTable( scheduler, zone, previews={ LOG_SWEEP: preview } )
