"""
Schedules and runs the kernel's periodic jobs (`Scheduler`, `Job`, `Daily`, `Every`).

The kernel event loop calls `Scheduler.tick(now)` every 30 seconds to run due jobs from one table.
A job never overlaps itself, and a job that raises fails and waits for its next cadence.
Each job's last run is persisted, so a restarted kernel runs each missed due job once at startup.
`Daily` computes times in the application's timezone via `zoneinfo`, keeping wall-clock times fixed across summer time changes.
The five default cadences live in `build_default_jobs` and have no settings.
This module uses the standard library only, and all times are aware datetimes.
"""
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, time as time_of_day_type
from zoneinfo import ZoneInfo

from uhw_kernel.kernel_clock import format_precise_time, format_time, get_now, read_moment

TICK_SECONDS = 30


@dataclass
class Daily:
    """Once a day at a wall-clock time in the application's zone (DST-aware)."""
    time_of_day : time_of_day_type
    zone        : ZoneInfo

    def find_next_after( self, last ):
        """
        Requires:
            - last is an aware datetime

        Ensures:
            - returns the first instant after `last` at which the wall clock of `zone` reads `time_of_day`

        Raises:
            - nothing
        """
        local     = get_now( self.zone, last.timestamp() )
        candidate = datetime.combine( local.date(), self.time_of_day, tzinfo=self.zone )
        if candidate <= local: candidate = datetime.combine( local.date() + timedelta( days=1 ), self.time_of_day, tzinfo=self.zone )
        return candidate

    def describe_cadence( self ):
        """
        Ensures:
            - returns `daily at HH:MM`, the wall-clock time in the application's zone.

        Raises:
            - nothing
        """
        return f"daily at {self.time_of_day.strftime( '%H:%M' )}"


@dataclass
class Every:
    """A fixed number of seconds after the last run."""
    seconds : int

    def find_next_after( self, last ):
        """
        Requires:
            - last is an aware datetime

        Ensures:
            - returns `last` plus the interval.

        Raises:
            - nothing
        """
        return last + timedelta( seconds=self.seconds )

    def describe_cadence( self ):
        """
        Ensures:
            - returns `every N s`.

        Raises:
            - nothing
        """
        return f"every {self.seconds} s"


@dataclass
class Job:
    """
    One row of the table.

    `action( now )` returns a detail dictionary and may raise. Its `ok` key is the result and defaults to true when absent.
    """
    name    : str
    cadence : object
    action  : object
    enabled : bool = True


class Scheduler:
    """One table, persisted `last_run`, catch-up at start, no overlap, `job.*` records."""

    def __init__( self, jobs, last_run=None, write_record=None, save_last_run=None, monotonic=time.monotonic ):
        """
        Initialize the job runner with jobs, persisted run times, and callbacks.

        Requires:
            - jobs is a list of Job with distinct names
            - last_run is None or a dictionary mapping job names to aware datetimes
            - write_record(kind, data) writes a `job.*` record; None writes nothing
            - save_last_run(last_run) persists the table after every run; None persists nothing
            - monotonic() returns seconds for `duration_ms`

        Ensures:
            - jobs are indexed by name and last_run is copied
            - running and results start empty

        Raises:
            - nothing
        """
        self.jobs          = { job.name: job for job in jobs }
        self.last_run      = dict( last_run or {} )
        self.write_record  = write_record if write_record is not None else ( lambda kind, data: None )
        self.save_last_run = save_last_run if save_last_run is not None else ( lambda last_run: None )
        self.monotonic     = monotonic
        self.running       = set()
        self.results       = {}

    def list_due_jobs( self, now ):
        """
        Return the names of enabled, non-running jobs that are due at now.

        Requires:
            - now is an aware datetime

        Ensures:
            - returns the names of enabled jobs that are not currently running.
            - includes jobs that have never run or whose next scheduled time is at or before now.
            - lists a job once even if multiple cadences were missed.

        Raises:
            - nothing
        """
        return [ name for name in self.jobs if name not in self.running and self.is_due( name, now ) ]

    def is_due( self, name, now ):
        """
        Say whether a job's cadence makes it due at now, running or not.

        Requires:
            - name is a job of the table; now is an aware datetime

        Ensures:
            - true for an enabled job that has never run or whose next time is at or before now; false for a disabled job

        Raises:
            - KeyError when name is not a job of the table
        """
        job  = self.jobs[ name ]
        last = self.last_run.get( name )
        return job.enabled and ( last is None or now >= job.cadence.find_next_after( last ) )

    def tick( self, now ):
        """
        Requires:
            - now is an aware datetime

        Ensures:
            - every due job runs once; returns { name: ok } for the jobs that ran

        Raises:
            - nothing
        """
        return { name: self.force( name, now ) for name in self.list_due_jobs( now ) }

    def is_running( self, name ):
        """
        Requires:
            - name is a job of the table

        Ensures:
            - returns true while a run of the job `name` has begun and not finished.

        Raises:
            - nothing
        """
        return name in self.running

    def begin_run( self, name, forced=False ):
        """
        Mark a job running and write its `job.started`.

        Requires:
            - name is a job of the table and is not running (the caller checked `is_running` with no wait between)

        Ensures:
            - the job is running; `job.started { name[, forced: true] }` is written
            - returns the `monotonic` reading the run's `duration_ms` is counted from

        Raises:
            - KeyError when name is not a job of the table
        """
        self.jobs[ name ]
        self.running.add( name )
        self.write_record( "job.started", { "name": name, "forced": True } if forced else { "name": name } )
        return self.monotonic()

    def finish_run( self, name, now, began, detail, ok ):
        """
        Record the end of a run that `begin_run` began.

        Requires:
            - began is what `begin_run` returned; detail is a dictionary

        Ensures:
            - the job is no longer running; `last_run[name]` is `now` and is persisted
            - `results[name]` holds `{ ok, detail }`, in memory only (`last_status` is null after a restart, row 277)
            - `job.finished { name, ok, duration_ms, detail }` is written

        Raises:
            - what `save_last_run` or `write_record` raises
        """
        self.running.discard( name )
        self.last_run[ name ] = now
        self.results[ name ]  = { "ok": ok, "detail": detail }
        self.save_last_run( self.last_run )
        self.write_record( "job.finished", { "name": name, "ok": ok, "duration_ms": round( ( self.monotonic() - began ) * 1000 ), "detail": detail } )

    def describe_jobs( self, zone ):
        """
        Describe every job of the table, a job switched off included.

        Requires:
            - zone is the application's ZoneInfo, the zone the times are written in

        Ensures:
            - returns one dictionary per job, in the table's order: `name`, `cadence`, `enabled`, `running`, `last_run` and
              `next_run` (`cadence.find_next_after( last_run )`), both formatted by `kernel_clock.format_time` in `zone` and
              null before a first run, `last_status` and `detail`
            - `last_status` is `running` while a run is going, else `ok` or `failed` from the last run since the start, else null;
              it is kept in memory only, so it is null after a restart until the job next runs (detail 18, row 277)
            - `detail` is the last run's detail since the start, null before one

        Raises:
            - nothing
        """
        jobs = []
        for name, job in self.jobs.items():
            last   = self.last_run.get( name )
            result = self.results.get( name )
            if name in self.running: status = "running"
            elif result is None:     status = None
            else:                    status = "ok" if result[ "ok" ] else "failed"
            jobs.append( { "name": name, "cadence": job.cadence.describe_cadence(), "enabled": job.enabled, "running": name in self.running,
                           "last_run": None if last is None else format_time( last.timestamp(), zone ),
                           "next_run": None if last is None else format_time( job.cadence.find_next_after( last ).timestamp(), zone ),
                           "last_status": status, "detail": None if result is None else result[ "detail" ] } )
        return jobs

    def force( self, name, now, forced=False ):
        """
        Requires:
            - name is a job of the table; `forced` is true for `lupin kernel job run <name>`

        Ensures:
            - a job already running writes `job.skipped { name, reason: running }` and returns None
            - otherwise `job.started { name[, forced] }`, the run, `job.finished { name, ok, duration_ms, detail }`; a raise is
              `ok: false` with `detail.error`; `last_run[name]` is `now` either way and is persisted; returns ok

        Raises:
            - nothing
        """
        job = self.jobs[ name ]
        if name in self.running:
            self.write_record( "job.skipped", { "name": name, "reason": "running" } )
            return None
        began      = self.begin_run( name, forced )
        detail, ok = run_action( job.action, now )
        self.finish_run( name, now, began, detail, ok )
        return ok


def run_action( action, now ):
    """
    Run one job's action and read its result.

    Requires:
        - action is a callable returning a dictionary or None; now is the run's instant

    Ensures:
        - returns ( detail, ok ): the action's dictionary (empty for None) and its `ok` key, true when absent
        - an action that raises returns ( { error: repr }, False )

    Raises:
        - nothing
    """
    try:
        detail = action( now ) or {}
        return detail, bool( detail.get( "ok", True ) )
    except Exception as error:
        return { "error": repr( error ) }, False


def build_default_jobs( zone, actions, memento_verify_enabled, archive_sweep_enabled ):
    """
    Build the five default scheduled kernel jobs.

    Requires:
        - zone is the application's ZoneInfo (`app timezone`).
        - actions maps each of the five job names to its action(now).
        - memento_verify_enabled and archive_sweep_enabled are the kernel's two on-off settings.

    Ensures:
        - returns `memento.verify` daily at 03:30 and `archive.sweep` daily at 04:00.
        - returns `log.sweep` and `tree.sweep` every 3,600 seconds.
        - returns `usage.rollup` daily at 00:10.

    Raises:
        - KeyError when any of the five required job names is missing from actions.
    """
    return [
        Job( "memento.verify", Daily( time_of_day_type( 3, 30 ), zone ), actions[ "memento.verify" ], memento_verify_enabled ),
        Job( "archive.sweep",  Daily( time_of_day_type( 4, 0 ), zone ),  actions[ "archive.sweep" ],  archive_sweep_enabled ),
        Job( "log.sweep",      Every( 3600 ),                            actions[ "log.sweep" ] ),
        Job( "tree.sweep",     Every( 3600 ),                            actions[ "tree.sweep" ] ),
        Job( "usage.rollup",   Daily( time_of_day_type( 0, 10 ), zone ), actions[ "usage.rollup" ] ),
    ]


def read_last_run( path, zone ):
    """
    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns { name: aware datetime in the application's zone } from `jobs.json`; {} when the file is missing
    Raises:
        - ValueError when the file exists and is not the table (a corrupt table is not silently a first run)
    """
    try:
        with open( path, encoding="utf-8" ) as handle: document = json.load( handle )
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as error:
        raise ValueError( f"{path} is not valid JSON: {error}" ) from error
    if not isinstance( document, dict ): raise ValueError( f"{path} does not hold an object of job names" )
    return { name: read_moment( stamp, zone ) for name, stamp in document.items() }


def write_last_run( path, last_run, zone ):
    """
    Atomically write last-run timestamps to a JSON file.

    Requires:
        - `last_run` maps job names to timezone-aware datetime objects.
        - `zone` is the application's ZoneInfo.

    Ensures:
        - Parent directories of `path` exist.
        - `path` holds a JSON object mapping each job name to its local time in `zone`, with its offset, written by
          `kernel_clock.format_precise_time`.
        - Data is written to a temporary sibling file, flushed, synced, and renamed into place.

    Raises:
        - OSError when directory creation, file writing, syncing, or renaming fails.
    """
    os.makedirs( os.path.dirname( path ), exist_ok=True )
    temporary = path + ".tmp"
    with open( temporary, "w", encoding="utf-8" ) as handle:
        json.dump( { name: format_precise_time( stamp.timestamp(), zone ) for name, stamp in last_run.items() }, handle )
        handle.flush()
        os.fsync( handle.fileno() )
    os.replace( temporary, path )
