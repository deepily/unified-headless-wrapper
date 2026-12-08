"""
The archive sweep's unit tests, on a planted tree.

They follow the Kernel-7 plan's archive sweep row and its detail 13, as row 277 ruled them.
The job `archive.sweep` deletes under `~/.lupin/archive/` only: tarballs named `ah4l-*.tar.gz` and their manifests.
It uses the log sweep's one age comparison: an age floored to whole minutes, greater than the setting.
Every file's modification time is set against one fixed `now`, so each age is exact.
The boundary pair is a file at the retention plus one minute, deleted, and one at the retention less one minute, kept.
No test touches a server.
"""
import os
from pathlib import Path

from uhw_kernel import archive_sweep
from uhw_kernel.archive_sweep import ( MINUTES_PER_DAY, build_archive_sweep_action, classify_archive, get_archive_directory,
                                       sweep_archive )
from uhw_kernel.kernel_clock import get_now
from uhw_kernel.log import sweep
from uhw_kernel.tests.test_session import ZONE

NOW_SECONDS    = 1_765_000_000.0
NOW            = get_now( ZONE, NOW_SECONDS )
RETENTION_DAYS = 30
RETAIN_SECONDS = RETENTION_DAYS * MINUTES_PER_DAY * 60


def write_file( path, age_seconds ):
    """
    Write a fixture file aged against the fixed clock.

    Ensures: a small file at `path`, its parents made, modified `age_seconds` before `NOW_SECONDS`; returns the path.
    """
    path = Path( path )
    path.parent.mkdir( parents=True, exist_ok=True )
    path.write_bytes( b"x" * 10 )
    os.utime( path, ( NOW_SECONDS - age_seconds, NOW_SECONDS - age_seconds ) )
    return path


def plant_archive( home ):
    """
    Plant an archive with the boundary pair, an old pair, and files the sweep never touches.

    Ensures: returns ( archive directory, names expected deleted, names expected kept, paths outside the rule )
    """
    archive = Path( get_archive_directory( str( home ) ) )
    old     = RETAIN_SECONDS + 60                   # the retention plus one minute: deleted
    young   = RETAIN_SECONDS - 60                   # the retention less one minute: kept
    write_file( archive / "ah4l-host-a-2026.10.01.tar.gz",        old )
    write_file( archive / "ah4l-host-a-2026.10.01.manifest.json", old )
    write_file( archive / "ah4l-host-b-2026.11.01.tar.gz",        young )
    write_file( archive / "ah4l-host-b-2026.11.01.manifest.json", young )
    write_file( archive / "ah4l-host-c-2026.10.31.tar.gz",        RETAIN_SECONDS )   # exactly at the retention: kept
    outside = [
        write_file( archive / "notes.txt",                          old ),           # not an archive's name
        write_file( archive / "other-2026.01.01.tar.gz",            old ),
        write_file( archive / "nested" / "ah4l-x-2026.01.01.tar.gz", old ),          # not directly under the archive
        write_file( Path( home ) / ".lupin" / "ah4l-y-2026.01.01.tar.gz", old ),     # outside the archive
    ]
    deleted = [ "ah4l-host-a-2026.10.01.manifest.json", "ah4l-host-a-2026.10.01.tar.gz" ]
    kept    = [ "ah4l-host-b-2026.11.01.manifest.json", "ah4l-host-b-2026.11.01.tar.gz", "ah4l-host-c-2026.10.31.tar.gz" ]
    return archive, deleted, kept, outside


def test_forced_sweep_on_planted_tree_deletes_only_the_expired_files( tmp_path ):
    """
    Lifecycle-5's forced `archive.sweep` on a planted tree, by its action.

    Ensures:
        - only the expired tarball and manifest are gone
        - the boundary pair and the file at the retention stay
        - files of another name, in a subfolder or outside the archive are untouched
        - the detail is `{ deleted, kept }`, by name
    """
    archive, deleted, kept, outside = plant_archive( tmp_path )
    detail = build_archive_sweep_action( str( archive ), RETENTION_DAYS )( NOW )
    assert detail == { "deleted": deleted, "kept": kept }
    assert sorted( path.name for path in archive.iterdir() if path.is_file() ) == sorted( kept + [ "notes.txt", "other-2026.01.01.tar.gz" ] )
    assert all( path.exists() for path in outside )


def test_classify_deletes_nothing( tmp_path ):
    """
    The classifier is the dry part: it lists and deletes nothing.

    Ensures: the rows name the expired pair; every planted file is still there afterwards.
    """
    archive, deleted, kept, _ = plant_archive( tmp_path )
    before          = sorted( os.listdir( archive ) )
    expired, intact = classify_archive( str( archive ), RETENTION_DAYS * MINUTES_PER_DAY, NOW )
    assert [ item.name for item in expired ] == deleted
    assert intact == kept
    assert sorted( os.listdir( archive ) ) == before


def test_the_age_comes_from_the_jobs_now( tmp_path ):
    """
    The ages are the job's `now` less each modification time, not the wall clock.

    Ensures: a `now` two minutes later deletes the file that was at the retention less one minute, and the one at the retention.
    """
    archive, _, _, _ = plant_archive( tmp_path )
    later  = get_now( ZONE, NOW_SECONDS + 120 )
    detail = sweep_archive( str( archive ), RETENTION_DAYS, later )
    assert detail[ "kept" ] == []
    assert len( detail[ "deleted" ] ) == 5


def test_a_missing_archive_is_nothing_to_do( tmp_path ):
    """
    Nothing writes the archive before the switch-over, so a missing folder is the normal case.

    Ensures: `{ deleted: [], kept: [] }`, no folder made.
    """
    archive = get_archive_directory( str( tmp_path ) )
    assert sweep_archive( archive, RETENTION_DAYS, NOW ) == { "deleted": [], "kept": [] }
    assert not os.path.exists( archive )


def test_a_file_that_cannot_be_deleted_fails_the_run( tmp_path, monkeypatch ):
    """
    A file the sweep cannot delete is kept and named.

    Ensures: the detail carries `ok: False` and `failed`; the file is listed among the kept.
    """
    archive, deleted, kept, _ = plant_archive( tmp_path )
    def refuse( path ):
        """Ensures: refuses every deletion, as a file the kernel may not delete."""
        raise PermissionError( path )
    monkeypatch.setattr( archive_sweep.os, "unlink", refuse )
    detail = sweep_archive( str( archive ), RETENTION_DAYS, NOW )
    assert detail[ "ok" ] is False
    assert detail[ "deleted" ] == []
    assert sorted( detail[ "failed" ] ) == deleted
    assert detail[ "kept" ] == sorted( kept + deleted )


def test_one_age_rule_reused_from_the_log_sweep():
    """
    The stage has one age rule: the archive sweep uses the log sweep's functions, not a copy.

    Ensures: the module's listing and age functions are the log sweep's own objects.
    """
    assert archive_sweep.list_folder_files is sweep.list_folder_files
    assert archive_sweep.get_age_minutes   is sweep.get_age_minutes
    assert archive_sweep.is_past_retention is sweep.is_past_retention


def test_archive_directory_is_under_the_home():
    """Ensures: the archive is `<home>/.lupin/archive`."""
    assert get_archive_directory( "/home/someone" ) == "/home/someone/.lupin/archive"
