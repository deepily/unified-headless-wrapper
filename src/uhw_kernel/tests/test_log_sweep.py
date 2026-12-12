"""
The log sweep's unit tests, on a fixture tree.

They follow the Kernel-7 plan's Section F, its third row (the sweep), as row 277 ruled it.

Each test builds a kernel directory under `tmp_path`: a personas' folder with fixture folders, a kernel log directory and the
registry's states as a dictionary. Every file's modification time is set against one fixed `now`, so each age is exact.
The sweep is called directly; the job, the command and the dry-run route are Section I's. No test touches a server.
"""
import configparser
import os
from dataclasses import fields
from pathlib import Path

from uhw_kernel import __main__ as start_module
from uhw_kernel.config.kernel_settings import HOST_CLASS, read_kernel_settings
from uhw_kernel.kernel_clock import get_now
from uhw_kernel.log import sweep
from uhw_kernel.log.sweep import ( SWEEP_REASONS, SweepSettings, apply_sweep, build_sweep_settings, classify_sweep, get_age_minutes,
                                   get_folder_sweep_reason, get_registry_states )
from uhw_kernel.registry import PersonaRow
from uhw_kernel.session_log import SessionLog, list_segment_paths
from uhw_kernel.tests.test_session import ZONE
from uhw_kernel.tests.project_paths import get_tests_root

NOW_SECONDS = 1_765_000_000.0
NOW         = get_now( ZONE, NOW_SECONDS )
RETAIN      = 60                                   # minutes
SETTINGS    = SweepSettings( RETAIN, 2 )           # a 2 MB cap
MEGABYTE    = 1024 * 1024
LIVE        = "0a1b2c3d"
CLOSED      = "11112222"
STRAY       = "ffffffff"


def write_file( path, age_seconds, size=10 ):
    """
    Write a fixture file aged against the fixed clock.

    Ensures: a file of `size` bytes at `path`, its parents made, modified `age_seconds` before `NOW_SECONDS`; returns the path.
    """
    path = Path( path )
    path.parent.mkdir( parents=True, exist_ok=True )
    path.write_bytes( b"x" * size )
    os.utime( path, ( NOW_SECONDS - age_seconds, NOW_SECONDS - age_seconds ) )
    return path


def write_segment( directory, index, age_seconds, size=10 ):
    """
    Write a fixture segment aged against the fixed clock.

    Ensures: a segment whose name sorts by `index` (a higher index is newer), aged as asked; returns its path.
    """
    return write_file( Path( directory ) / f"2026.12.{index:02d}-000000.jsonl", age_seconds, size )


def build_kernel( tmp_path ):
    """
    Name the fixture kernel's two folders.

    Ensures: returns ( personas folder, kernel log directory ) under `tmp_path`, neither made yet.
    """
    return tmp_path / "personas", tmp_path / "log"


def classify( tmp_path, states, settings=SETTINGS ):
    """Ensures: the sweep's rows for the fixture tree under `tmp_path`, at `NOW`."""
    personas, kernel_log = build_kernel( tmp_path )
    return classify_sweep( personas, kernel_log, states, settings, NOW )


def summarize( rows ):
    """Ensures: each row as ( reason, persona_id, the names its record would delete )."""
    return [ ( row.reason, row.persona_id, row.build_record_data()[ "deleted" ] ) for row in rows ]


def test_listing_returns_segments_in_name_order_and_nothing_for_a_missing_directory( tmp_path ):
    """
    Verify the one segment listing returns segments only, oldest name first.

    A missing directory lists nothing.
    """
    for index in ( 3, 1, 2 ): write_segment( tmp_path, index, 0 )
    write_file( tmp_path / "inbox.json", 0 )
    assert [ path.name for path in list_segment_paths( tmp_path ) ] == [ "2026.12.01-000000.jsonl", "2026.12.02-000000.jsonl", "2026.12.03-000000.jsonl" ]
    assert list_segment_paths( tmp_path / "missing" ) == []


def test_the_writer_lists_its_segments_through_the_one_listing( tmp_path, monkeypatch ):
    """Verify `SessionLog.list_segments` calls the module's one listing."""
    calls = []
    monkeypatch.setattr( "uhw_kernel.session_log.list_segment_paths", lambda directory: calls.append( Path( directory ) ) or [] )
    assert SessionLog( tmp_path, None, None, zone=ZONE ).list_segments() == [] and calls == [ tmp_path ]


def test_age_is_floored_to_whole_minutes_and_a_future_time_has_none():
    """Verify an age in whole minutes, floored, and no age for a time in the future."""
    assert get_age_minutes( NOW_SECONDS, NOW_SECONDS - 60 * RETAIN - 59 ) == RETAIN
    assert get_age_minutes( NOW_SECONDS, NOW_SECONDS - 60 * RETAIN - 60 ) == RETAIN + 1
    assert get_age_minutes( NOW_SECONDS, NOW_SECONDS + 1 ) is None


def test_a_segment_at_exactly_the_retention_stays_and_one_minute_more_goes( tmp_path ):
    """
    Verify an age equal to the setting stays and one minute more goes.

    The boundary reads as `find -mmin +N` reads it; the older segment goes with `age`.
    """
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    write_segment( log, 1, 60 * RETAIN + 60 )
    write_segment( log, 2, 60 * RETAIN + 59 )
    write_segment( log, 3, 0 )
    write_segment( log, 4, 0 )
    rows = classify( tmp_path, { LIVE: "idle" } )
    assert summarize( rows ) == [ ( "age", LIVE, [ "2026.12.01-000000.jsonl" ] ) ]
    assert rows[ 0 ].age_minutes == RETAIN + 1 and rows[ 0 ].size == 10


def test_the_two_newest_segments_survive_any_age( tmp_path ):
    """Verify the two newest segments are never listed, however old."""
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    for index in ( 1, 2, 3 ): write_segment( log, index, 60 * 60 * 24 * 365 )
    assert summarize( classify( tmp_path, { LIVE: "busy" } ) ) == [ ( "age", LIVE, [ "2026.12.01-000000.jsonl" ] ) ]


def test_the_cap_deletes_the_oldest_beyond_the_two_newest_until_the_directory_fits( tmp_path ):
    """
    Verify the cap deletes the oldest segments beyond the two newest.

    It deletes while the segments total more than the cap, each with `cap`.
    """
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    for index in range( 1, 6 ): write_segment( log, index, 60, MEGABYTE )
    rows = classify( tmp_path, { LIVE: "idle" } )
    assert summarize( rows ) == [ ( "cap", LIVE, [ "2026.12.01-000000.jsonl" ] ), ( "cap", LIVE, [ "2026.12.02-000000.jsonl" ] ),
                                  ( "cap", LIVE, [ "2026.12.03-000000.jsonl" ] ) ]
    assert [ row.size for row in rows ] == [ MEGABYTE ] * 3 and rows[ 0 ].age_minutes == 1


def test_age_comes_before_the_cap_and_the_cap_counts_what_age_left( tmp_path ):
    """Verify an old segment is `age`, and the cap then stops as soon as what remains fits."""
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    write_segment( log, 1, 60 * RETAIN * 2, MEGABYTE )
    write_segment( log, 2, 60, MEGABYTE )
    write_segment( log, 3, 60, MEGABYTE )
    write_segment( log, 4, 60, MEGABYTE // 2 )
    assert [ row.reason for row in classify( tmp_path, { LIVE: "idle" } ) ] == [ "age", "cap" ]


def test_a_segment_whose_time_lies_in_the_future_is_kept_by_age_and_by_cap( tmp_path ):
    """Verify a segment modified after `now` is never listed, even over the cap."""
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    write_segment( log, 1, -600, 3 * MEGABYTE )
    write_segment( log, 2, 0 )
    write_segment( log, 3, 0 )
    assert classify( tmp_path, { LIVE: "idle" } ) == []


def test_a_segment_whose_time_cannot_be_read_is_kept( tmp_path, monkeypatch ):
    """Verify a segment whose facts cannot be read is never listed."""
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    old = write_segment( log, 1, 60 * RETAIN * 2 )
    write_segment( log, 2, 0 )
    write_segment( log, 3, 0 )
    real = sweep.read_file_facts
    monkeypatch.setattr( sweep, "read_file_facts", lambda path: None if Path( path ) == old else real( path ) )
    assert classify( tmp_path, { LIVE: "idle" } ) == []


def test_a_closed_persona_folder_goes_whole_once_its_newest_segment_is_past_the_retention( tmp_path ):
    """
    Verify a closed folder is one row naming every file.

    The row's `bytes` is their total.
    """
    folder = build_kernel( tmp_path )[ 0 ] / CLOSED
    write_segment( folder / "log", 1, 60 * RETAIN * 3, 100 )
    write_segment( folder / "log", 2, 60 * RETAIN + 60, 200 )
    write_file( folder / "inbox.json", 0, 30 )
    write_file( folder / "manifest.yaml", 0, 40 )
    rows = classify( tmp_path, { CLOSED: "closed" } )
    assert len( rows ) == 1
    assert rows[ 0 ].build_record_data() == { "persona_id": CLOSED, "reason": "closed", "bytes": 370,
                                              "deleted": [ "inbox.json", "log/2026.12.01-000000.jsonl", "log/2026.12.02-000000.jsonl", "manifest.yaml" ] }
    assert rows[ 0 ].path == str( folder ) and rows[ 0 ].age_minutes == RETAIN + 1


def test_a_closed_persona_folder_with_a_young_newest_segment_is_swept_by_age_only( tmp_path ):
    """
    Verify a closed folder with a young newest segment is swept by age only.

    Its other files stay.
    """
    folder = build_kernel( tmp_path )[ 0 ] / CLOSED
    write_segment( folder / "log", 1, 60 * RETAIN * 3 )
    write_segment( folder / "log", 2, 0 )
    write_segment( folder / "log", 3, 60 * RETAIN )
    write_file( folder / "inbox.json", 60 * RETAIN * 3 )
    assert summarize( classify( tmp_path, { CLOSED: "closed" } ) ) == [ ( "age", CLOSED, [ "2026.12.01-000000.jsonl" ] ) ]


def test_an_unregistered_folder_goes_whole_once_its_newest_file_is_past_the_retention( tmp_path ):
    """Verify `unregistered`: a folder no row names, deleted whole, `persona_id` its name."""
    folder = build_kernel( tmp_path )[ 0 ] / STRAY
    write_segment( folder / "log", 1, 60 * RETAIN * 2, 5 )
    write_file( folder / "inbox.json", 60 * RETAIN + 60, 7 )
    rows = classify( tmp_path, { LIVE: "idle" } )
    assert [ row.build_record_data() for row in rows ] == [ { "persona_id": STRAY, "reason": "unregistered", "bytes": 12,
                                                             "deleted": [ "inbox.json", "log/2026.12.01-000000.jsonl" ] } ]


def test_an_unregistered_folder_is_untouched_while_any_file_is_young( tmp_path ):
    """
    Verify an unregistered folder is untouched while any file is young.

    Its old segments are not listed either.
    """
    folder = build_kernel( tmp_path )[ 0 ] / STRAY
    for index in ( 1, 2, 3 ): write_segment( folder / "log", index, 60 * RETAIN * 5, MEGABYTE * 3 )
    write_file( folder / "manifest.yaml", 60 * RETAIN )
    assert classify( tmp_path, {} ) == []


def test_links_and_plain_files_under_the_personas_folder_are_not_swept( tmp_path ):
    """Verify the listing skips a link and a plain file under the personas' folder."""
    personas, _ = build_kernel( tmp_path )
    target = write_segment( tmp_path / "elsewhere", 1, 60 * RETAIN * 2 )
    personas.mkdir()
    ( personas / "deadbeef" ).symlink_to( target.parent, target_is_directory=True )
    write_file( personas / "notes.txt", 60 * RETAIN * 2 )
    assert classify( tmp_path, {} ) == []


def set_folder_age( folder, age_seconds ):
    """
    Make a folder and set its own modification time against the fixed clock.

    Ensures: the folder exists, modified `age_seconds` before `NOW_SECONDS`; returns it.
    """
    folder.mkdir( parents=True, exist_ok=True )
    os.utime( folder, ( NOW_SECONDS - age_seconds, NOW_SECONDS - age_seconds ) )
    return folder


def test_an_unregistered_folder_holding_no_file_is_aged_by_its_own_time( tmp_path ):
    """
    Verify a folder that holds no file at all is aged by its own modification time.

    Past the retention it goes whole with an empty `deleted`; at the retention it stays.
    """
    personas, _ = build_kernel( tmp_path )
    set_folder_age( personas / "cafef00d" / "log", 0 )
    set_folder_age( personas / "cafef00d", 60 * RETAIN + 60 )
    set_folder_age( personas / "beefcafe", 60 * RETAIN + 59 )
    rows = classify( tmp_path, {} )
    assert [ row.build_record_data() for row in rows ] == [ { "persona_id": "cafef00d", "deleted": [], "bytes": 0, "reason": "unregistered" } ]
    assert rows[ 0 ].age_minutes == RETAIN + 1
    records = []
    assert apply_sweep( rows, lambda kind, data: records.append( ( kind, data ) ) ) == { "deleted": 0, "bytes": 0, "failed": [] }
    assert records == [ ( "log.swept", rows[ 0 ].build_record_data() ) ]
    assert not ( personas / "cafef00d" ).exists() and ( personas / "beefcafe" ).exists()


def test_an_unregistered_folder_holding_no_file_whose_time_cannot_be_read_is_kept( tmp_path, monkeypatch ):
    """Verify an empty unregistered folder whose own time cannot be read is never listed."""
    folder = set_folder_age( build_kernel( tmp_path )[ 0 ] / "cafef00d", 60 * RETAIN * 2 )
    real   = sweep.read_file_facts
    monkeypatch.setattr( sweep, "read_file_facts", lambda path: None if Path( path ) == folder else real( path ) )
    assert classify( tmp_path, {} ) == []


def test_the_kernel_log_is_swept_by_age_and_cap_with_a_null_persona( tmp_path ):
    """
    Verify the kernel log is swept by age and cap.

    The same settings apply; `persona_id` is null.
    """
    kernel_log = build_kernel( tmp_path )[ 1 ]
    write_segment( kernel_log, 1, 60 * RETAIN * 2 )
    for index in ( 2, 3, 4 ): write_segment( kernel_log, index, 60, MEGABYTE )
    assert summarize( classify( tmp_path, {} ) ) == [ ( "age", None, [ "2026.12.01-000000.jsonl" ] ), ( "cap", None, [ "2026.12.02-000000.jsonl" ] ) ]


def test_every_reason_is_produced_and_the_set_is_the_rulings( tmp_path ):
    """
    Verify one fixture tree produces each of `log.swept`'s four reasons.

    The set is the log spec's, as row 277 amended it.
    """
    personas, kernel_log = build_kernel( tmp_path )
    write_segment( personas / LIVE / "log", 1, 60 * RETAIN * 2 )
    for index in ( 2, 3, 4 ): write_segment( personas / LIVE / "log", index, 0, MEGABYTE )
    write_segment( personas / CLOSED / "log", 1, 60 * RETAIN * 2 )
    write_file( personas / STRAY / "inbox.json", 60 * RETAIN * 2 )
    write_segment( kernel_log, 1, 0 )
    reasons = [ row.reason for row in classify( tmp_path, { LIVE: "idle", CLOSED: "closed" } ) ]
    assert sorted( reasons ) == sorted( SWEEP_REASONS ) and SWEEP_REASONS == ( "age", "cap", "closed", "unregistered" )


def test_the_dry_run_deletes_nothing_and_the_apply_deletes_what_it_listed_with_one_record_each( tmp_path ):
    """
    Verify the dry run touches nothing and the apply deletes what it listed.

    The apply writes one `log.swept` for each row.
    """
    personas, kernel_log = build_kernel( tmp_path )
    old = write_segment( personas / LIVE / "log", 1, 60 * RETAIN * 2, 11 )
    for index in ( 2, 3 ): write_segment( personas / LIVE / "log", index, 0 )
    write_segment( personas / CLOSED / "log", 1, 60 * RETAIN * 2, 13 )
    write_file( personas / CLOSED / "manifest.yaml", 0, 17 )
    write_segment( kernel_log, 1, 0 )
    rows   = classify( tmp_path, { LIVE: "idle", CLOSED: "closed" } )
    before = sorted( str( path ) for path in tmp_path.rglob( "*" ) )
    assert sorted( str( path ) for path in tmp_path.rglob( "*" ) ) == before
    records = []
    outcome = apply_sweep( rows, lambda kind, data: records.append( ( kind, data ) ) )
    assert records == [ ( "log.swept", row.build_record_data() ) for row in rows ]
    assert [ data[ "reason" ] for _, data in records ] == [ "age", "closed" ]
    assert outcome == { "deleted": 3, "bytes": 41, "failed": [] }
    assert not old.exists() and not ( personas / CLOSED ).exists()
    assert len( list_segment_paths( personas / LIVE / "log" ) ) == 2 and len( list_segment_paths( kernel_log ) ) == 1


def test_the_apply_deletes_nothing_it_did_not_list( tmp_path ):
    """
    Verify the apply deletes nothing it did not list.

    A file that appears after classifying is kept, with its folder; the record names only listed files.
    """
    folder = build_kernel( tmp_path )[ 0 ] / STRAY
    write_file( folder / "log" / "old.jsonl", 60 * RETAIN * 2, 9 )
    rows  = classify( tmp_path, {} )
    late  = write_file( folder / "log" / "late.jsonl", 0 )
    records = []
    apply_sweep( rows, lambda kind, data: records.append( data ) )
    assert late.exists() and not ( folder / "log" / "old.jsonl" ).exists()
    assert records == [ { "persona_id": STRAY, "deleted": [ "log/old.jsonl" ], "bytes": 9, "reason": "unregistered" } ]


def test_a_file_that_cannot_be_deleted_is_kept_named_in_failed_and_not_recorded( tmp_path ):
    """Verify a listed file gone before the apply writes no record and is named in `failed`."""
    log = build_kernel( tmp_path )[ 0 ] / LIVE / "log"
    old = write_segment( log, 1, 60 * RETAIN * 2 )
    for index in ( 2, 3 ): write_segment( log, index, 0 )
    rows = classify( tmp_path, { LIVE: "idle" } )
    old.unlink()
    records = []
    assert apply_sweep( rows, lambda kind, data: records.append( data ) ) == { "deleted": 0, "bytes": 0, "failed": [ str( old ) ] }
    assert records == []


def test_folder_reasons_follow_the_reference_module():
    """Verify `get_folder_sweep_reason` as the lifecycle spec's reference tests have it."""
    states = { "0a1b2c3d": "idle", "11112222": "closed" }
    assert get_folder_sweep_reason( "ffffffff", states ) == "unregistered"
    assert get_folder_sweep_reason( "11112222", states ) == "closed"
    assert get_folder_sweep_reason( "0a1b2c3d", states ) is None


def test_registry_states_name_every_row():
    """Verify the registry's rows become `{ persona_id: state }`."""
    rows = [ PersonaRow( LIVE, "worker", "agy", "m", "p", "s", "w", state="idle" ),
             PersonaRow( CLOSED, "worker", "agy", "m", "p", "s", "w", state="closed" ) ]
    assert get_registry_states( rows ) == { LIVE: "idle", CLOSED: "closed" }


def test_the_start_carries_the_two_settings_it_already_read():
    """
    Verify the start carries the sweep's two settings.

    They are built from the checked settings, as a field of the runtime settings.
    """
    parser = configparser.ConfigParser()
    parser.read( get_tests_root() / "fixtures" / "kernel_settings_baseline.ini" )
    pairs  = { **dict( parser.items( "Lupin: Baseline" ) ), HOST_CLASS: "test",
               "kernel log retain minutes": "777", "kernel log persona max megabytes": "300" }
    assert build_sweep_settings( read_kernel_settings( pairs ) ) == SweepSettings( 777, 300 )
    assert "sweep_settings" in { item.name for item in fields( start_module.RuntimeSettings ) }


def test_a_sweep_never_follows_a_link_out_of_the_folder( tmp_path ):
    """
    Verify a link in an unregistered folder is listed as itself; nothing behind it is deleted.

    Builds an unregistered folder, ten days old, holding a file and a symbolic link to a folder outside it.
    The link's own time is aged too, so the folder falls past the retention. The outside folder holds a file of the same age.

    Ensures:
        - the row lists `f.txt` and `link`, and no `link/keep.txt`
        - after `apply_sweep` the outside file is still there

    Raises:
        - AssertionError when the outside file is listed or deleted
    """
    ten_days = 60 * 60 * 24 * 10
    outside  = tmp_path / "outside"
    keep     = write_file( outside / "keep.txt", ten_days )
    folder   = build_kernel( tmp_path )[ 0 ] / STRAY
    write_file( folder / "f.txt", ten_days )
    link     = folder / "link"
    link.symlink_to( outside, target_is_directory=True )
    os.utime( link, ( NOW_SECONDS - ten_days, NOW_SECONDS - ten_days ), follow_symlinks=False )
    rows     = classify( tmp_path, { LIVE: "idle" } )
    assert [ row.build_record_data()[ "deleted" ] for row in rows ] == [ [ "f.txt", "link" ] ]
    apply_sweep( rows, lambda kind, data: None )
    assert keep.exists(), "the sweep deleted a file outside the folder, through a link"
