"""The kernel's job table (kernel lifecycle spec, Section 8 and Section 12's `Scheduler`, `Job`, `Daily`, `Every`).

One table of jobs, each with a cadence, run by `Scheduler.tick( now )`; the kernel's event loop calls it every 30 seconds.
A job never overlaps itself, a job that raises is a failed run that waits for its cadence, and the last run of every job is
persisted so a kernel that was down runs each due job once at its start (catch-up). `Daily` is computed in the application's
timezone through `zoneinfo`, so a wall-clock time stays the same wall-clock time across the change to and from summer time.

The cadences of the five jobs are the table in `build_default_jobs`; none is a setting (the amendments of 2026-11-23, rows 124
and 125, and 2026-11-24, row 138): changing one is a change here. Standard library only; times are aware datetimes.
"""
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, time as time_of_day_type
from zoneinfo import ZoneInfo

from uhw_kernel.kernel_clock import read_moment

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
        """
        local     = last.astimezone( self.zone )
        candidate = datetime.combine( local.date(), self.time_of_day, tzinfo=self.zone )
        if candidate <= local: candidate = datetime.combine( local.date() + timedelta( days=1 ), self.time_of_day, tzinfo=self.zone )
        return candidate


@dataclass
class Every:
    """A fixed number of seconds after the last run."""
    seconds : int

    def find_next_after( self, last ):
        """Ensures: returns `last` plus the interval."""
        return last + timedelta( seconds=self.seconds )


@dataclass
class Job:
    """One row of the table. `action( now )` returns a detail dictionary (its `ok` key, true when absent, is the result) and may raise."""
    name    : str
    cadence : object
    action  : object
    enabled : bool = True


class Scheduler:
    """One table, persisted `last_run`, catch-up at start, no overlap, `job.*` records."""

    def __init__( self, jobs, last_run=None, write_record=None, save_last_run=None, monotonic=time.monotonic ):
        """
        Requires:
            - jobs is a list of Job with distinct names
            - last_run is None or a dictionary name -> aware datetime (the persisted table)
            - write_record( kind, data ) writes a `job.*` record; None writes nothing
            - save_last_run( last_run ) persists the table after every run; None persists nothing
            - monotonic() returns seconds, for `duration_ms`
        """
        self.jobs          = { job.name: job for job in jobs }
        self.last_run      = dict( last_run or {} )
        self.write_record  = write_record if write_record is not None else ( lambda kind, data: None )
        self.save_last_run = save_last_run if save_last_run is not None else ( lambda last_run: None )
        self.monotonic     = monotonic
        self.running       = set()

    def list_due_jobs( self, now ):
        """
        Ensures:
            - returns the names of the enabled jobs, not running, that have never run or whose next time after their
              last run has come; a job missed through many cadences is listed once
        """
        due = []
        for name, job in self.jobs.items():
            if not job.enabled or name in self.running: continue
            last = self.last_run.get( name )
            if last is None or now >= job.cadence.find_next_after( last ): due.append( name )
        return due

    def tick( self, now ):
        """
        Ensures:
            - every due job runs once; returns { name: ok } for the jobs that ran
        """
        return { name: self.force( name, now ) for name in self.list_due_jobs( now ) }

    def force( self, name, now, forced=False ):
        """
        Requires:
            - name is a job of the table; `forced` is true for `lupin kernel job run <name>`

        Ensures:
            - a job already running writes `job.skipped { name, reason: running }` and returns None
            - otherwise `job.started { name[, forced] }`, the run, `job.finished { name, ok, duration_ms, detail }`; a raise is
              `ok: false` with `detail.error`; `last_run[name]` is `now` either way and is persisted; returns ok
        """
        job = self.jobs[ name ]
        if name in self.running:
            self.write_record( "job.skipped", { "name": name, "reason": "running" } )
            return None
        self.running.add( name )
        self.write_record( "job.started", { "name": name, "forced": True } if forced else { "name": name } )
        began = self.monotonic()
        try:
            detail = job.action( now ) or {}
            ok     = bool( detail.get( "ok", True ) )
        except Exception as error:
            detail, ok = { "error": repr( error ) }, False
        finally:
            self.running.discard( name )
        self.last_run[ name ] = now
        self.save_last_run( self.last_run )
        self.write_record( "job.finished", { "name": name, "ok": ok, "duration_ms": round( ( self.monotonic() - began ) * 1000 ), "detail": detail } )
        return ok


def build_default_jobs( zone, actions, memento_verify_enabled, archive_sweep_enabled ):
    """
    Requires:
        - zone is the application's ZoneInfo (`app timezone`)
        - actions maps each of the five job names to its action( now ); a missing name is a KeyError
        - the two flags are the kernel's two on-off settings, already read

    Ensures:
        - returns the five jobs of Section 8 and the amendment of 2026-11-23: `memento.verify` daily at 03:30,
          `archive.sweep` daily at 04:00, `log.sweep` and `tree.sweep` every 3,600 seconds, `usage.rollup` daily at 00:10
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


def write_last_run( path, last_run ):
    """Ensures: `jobs.json` holds { name: ISO 8601 with offset }, written to a temporary file in the same folder, synced, then renamed over it."""
    os.makedirs( os.path.dirname( path ), exist_ok=True )
    temporary = path + ".tmp"
    with open( temporary, "w", encoding="utf-8" ) as handle:
        json.dump( { name: stamp.isoformat() for name, stamp in last_run.items() }, handle )
        handle.flush()
        os.fsync( handle.fileno() )
    os.replace( temporary, path )
