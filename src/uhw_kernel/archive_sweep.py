"""
The archive sweep: the action of the job `archive.sweep`, from the Kernel-7 plan.

It deletes under `~/.lupin/archive/` only, and only files directly in that folder.
Those are the tarballs named `ah4l-*.tar.gz` and their manifests, named `ah4l-*.manifest.json`.
A file goes once it is older than `kernel archive retention days`.
The stage has one age rule, the log sweep's: the listing, the age and the comparison are `log/sweep.py`'s own functions.
An age is the job's `now` less a file's modification time, floored to whole minutes.
A file is past the retention only when its age is greater than the retention in minutes.
A file whose time cannot be read, or lies in the future, is kept.
`classify_archive` lists and deletes nothing; `sweep_archive` deletes what it lists. Standard library and the log sweep only.
"""
import os
from fnmatch import fnmatch

from uhw_kernel.log.sweep import get_age_minutes, is_past_retention, list_folder_files

ARCHIVE_FOLDER   = os.path.join( ".lupin", "archive" )
ARCHIVE_PATTERNS = ( "ah4l-*.tar.gz", "ah4l-*.manifest.json" )
MINUTES_PER_DAY  = 24 * 60


def get_archive_directory( home ):
    """
    Return the archive folder under a home.

    Requires:
        - home is the kernel's home directory

    Ensures:
        - returns `<home>/.lupin/archive`

    Raises:
        - nothing
    """
    return os.path.join( home, ARCHIVE_FOLDER )


def is_archive_name( name ):
    """
    Report whether a listed name is a tarball or manifest directly in the archive folder.

    Ensures:
        - True for `ah4l-*.tar.gz` and `ah4l-*.manifest.json` with no folder in the name; False otherwise

    Raises:
        - nothing
    """
    return "/" not in name and any( fnmatch( name, pattern ) for pattern in ARCHIVE_PATTERNS )


def classify_archive( archive_directory, retain_minutes, now ):
    """
    List the archive's files past the retention and those kept, deleting nothing.

    Requires:
        - retain_minutes is the retention in whole minutes
        - now is an aware time, the job's `now`

    Ensures:
        - returns ( expired, kept ): `expired` the log sweep's `SweptFile`s past the retention, `kept` the other archive names,
          both in name order
        - files of another name, in a subfolder, or outside the folder are in neither
        - a missing folder gives ( [], [] )

    Raises:
        - OSError when the folder exists and a file's facts cannot be read
    """
    if not os.path.isdir( archive_directory ): return [], []
    listed = list_folder_files( archive_directory )
    if listed is None: raise OSError( f"cannot read the files of {archive_directory}" )
    now_seconds   = now.timestamp()
    expired, kept = [], []
    for item, modified_seconds in listed:
        if not is_archive_name( item.name ): continue
        if is_past_retention( get_age_minutes( now_seconds, modified_seconds ), retain_minutes ):
            expired.append( item )
        else:
            kept.append( item.name )
    return expired, kept


def sweep_archive( archive_directory, retention_days, now ):
    """
    Delete the archive's files past the retention: the action of `archive.sweep`.

    Requires:
        - retention_days is `kernel archive retention days`, a whole number of at least 1
        - now is an aware time, the job's `now`

    Ensures:
        - deletes only the files `classify_archive` lists as expired
        - returns `{ deleted, kept }`, each a list of names in name order
        - a file that cannot be deleted is kept: the detail then also carries `failed`, its names, and `ok: False`

    Raises:
        - OSError when the folder's files cannot be listed (the scheduler records the job as failed)
    """
    expired, kept = classify_archive( archive_directory, retention_days * MINUTES_PER_DAY, now )
    deleted, failed = [], []
    for item in expired:
        try:
            os.unlink( item.path )
        except OSError:
            failed.append( item.name )
            continue
        deleted.append( item.name )
    if not failed: return { "deleted": deleted, "kept": kept }
    return { "ok": False, "deleted": deleted, "kept": sorted( kept + failed ), "failed": failed }


def build_archive_sweep_action( archive_directory, retention_days ):
    """
    Build the action the job table takes for `archive.sweep`.

    Requires:
        - archive_directory is `get_archive_directory( home )`; retention_days is `kernel archive retention days`

    Ensures:
        - returns `action( now )`, which calls `sweep_archive` with the job's `now`

    Raises:
        - nothing
    """
    return lambda now: sweep_archive( archive_directory, retention_days, now )
