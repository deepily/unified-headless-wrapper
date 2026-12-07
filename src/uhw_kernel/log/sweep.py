"""
The log sweep: what retention deletes from the persona logs and the kernel log.

The log spec's Section 6.2 states the rules.

One classifying function, `classify_sweep`, makes the rows that a dry run prints and the apply deletes, so the two cannot differ.
The sweep lists the personas' folder itself (row 277). Each folder a registry row names has its segments swept by age and by
the size cap. A closed persona's folder goes whole once its newest segment is past the retention. A folder no row names goes
whole once its newest file is past the retention (`unregistered`). The kernel's own log is swept by age and cap, with
`persona_id` null. An age is the caller's `now` less a file's modification time, floored to whole minutes. It is past the
retention only when greater than `kernel log retain minutes`. A file whose time cannot be read, or lies in the future, is kept.
`apply_sweep` deletes only the files a row lists. It writes one `log.swept` for each row. A dry run is `classify_sweep` alone
and writes nothing. Standard library and the kernel's session log only.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from uhw_kernel.session_log import list_segment_paths

SWEEP_REASONS       = ( "age", "cap", "closed", "unregistered" )     # `log.swept`'s closed set (log spec, amendment of 2026-12-07)
SWEPT_KIND          = "log.swept"
PROTECTED_SEGMENTS  = 2                                              # the two newest segments survive age and cap
BYTES_PER_MEGABYTE  = 1024 * 1024
PERSONA_LOG_FOLDER  = "log"                                          # `<personas folder>/<persona_id>/log`, as the persona host writes it


@dataclass( frozen=True )
class SweepSettings:
    """
    The sweep's two settings, read and checked once at the start.

    Both fields are required and have no defaults.
    """
    retain_minutes        : int      # `kernel log retain minutes`
    persona_max_megabytes : int      # `kernel log persona max megabytes`


@dataclass( frozen=True )
class SweptFile:
    """One file a row would delete: its path, its name in the record, and its size in bytes."""
    path : str
    name : str
    size : int


@dataclass( frozen=True )
class SweepRow:
    """
    One classified deletion: a segment or a whole folder.

    A segment goes for `age` or `cap`; a whole folder for `closed` or `unregistered`.

    `path` is the segment or the folder. `age_minutes` is the segment's age, or the age of the folder's newest file or
    segment. `size` is the total of `files` in bytes. `persona_id` is null for the kernel's own log.
    """
    path        : str
    reason      : str
    age_minutes : int
    size        : int
    persona_id  : str | None
    files       : tuple

    def build_record_data( self ):
        """
        Build the `log.swept` data this row would write.

        Ensures:
            - returns `{ persona_id, deleted, bytes, reason }`, `deleted` naming every file of the row

        Raises:
            - nothing
        """
        return { "persona_id": self.persona_id, "deleted": [ item.name for item in self.files ], "bytes": self.size, "reason": self.reason }


def build_sweep_settings( values ):
    """
    Build the sweep's settings from the values the start already read and checked.

    Requires:
        - values is what `read_kernel_settings` returned

    Ensures:
        - returns a `SweepSettings` with `kernel log retain minutes` and `kernel log persona max megabytes`

    Raises:
        - KeyError when either setting is missing from values
    """
    return SweepSettings( values[ "kernel log retain minutes" ], values[ "kernel log persona max megabytes" ] )


def get_registry_states( rows ):
    """
    Map each persona a registry row names to its state.

    Requires:
        - rows are the registry's `PersonaRow`s

    Ensures:
        - returns `{ persona_id: state }` for every row

    Raises:
        - nothing
    """
    return { row.persona_id: row.state for row in rows }


def get_folder_sweep_reason( folder_name, registry_states ):
    """
    Return the reason a whole folder may be swept for, or None.

    None means its files are swept one by one. Copied from the kernel lifecycle spec's reference module
    for row 277 (`kernel_7_review_rulings.py`).

    Requires:
        - registry_states maps each persona id a registry row names to its state

    Ensures:
        - returns "unregistered" for a folder no row names (deleted whole once its newest file is past the retention)
        - returns "closed" for a closed persona's folder; None otherwise

    Raises:
        - nothing
    """
    if folder_name not in registry_states:
        return "unregistered"
    return "closed" if registry_states[ folder_name ] == "closed" else None


def read_file_facts( path ):
    """
    Read a file's modification time and size without following a link.

    Ensures:
        - returns ( modification time in epoch seconds, size in bytes )
        - returns None when the file cannot be read

    Raises:
        - nothing
    """
    try:
        facts = os.lstat( path )
    except OSError:
        return None
    return ( facts.st_mtime, facts.st_size )


def read_folder_time( folder ):
    """
    Read a folder's own modification time, for a folder that holds no file.

    Ensures:
        - returns the modification time in epoch seconds, or None when it cannot be read

    Raises:
        - nothing
    """
    facts = read_file_facts( folder )
    return None if facts is None else facts[ 0 ]


def get_age_minutes( now_seconds, modified_seconds ):
    """
    Return a file's age in whole minutes, floored.

    Ensures:
        - returns the floor of ( now_seconds less modified_seconds ) over 60
        - returns None when the modification time lies in the future

    Raises:
        - nothing
    """
    if modified_seconds > now_seconds:
        return None
    return int( ( now_seconds - modified_seconds ) // 60 )


def is_past_retention( age_minutes, retain_minutes ):
    """
    Report whether an age is past the retention.

    Ensures:
        - True only when the age is known and greater than the retention
        - an age equal to the setting stays
    """
    return age_minutes is not None and age_minutes > retain_minutes


def list_folder_files( folder ):
    """
    List every file under a folder, links included as files and never followed.

    Ensures:
        - returns `SweptFile`s sorted by name, each `name` the path relative to the folder with forward slashes
        - returns None when any file's facts cannot be read

    Raises:
        - nothing
    """
    found = []
    for directory, folder_names, file_names in os.walk( folder, followlinks=False ):
        links = [ name for name in folder_names if os.path.islink( os.path.join( directory, name ) ) ]
        for name in file_names + links:
            path  = os.path.join( directory, name )
            facts = read_file_facts( path )
            if facts is None: return None
            found.append( ( SweptFile( path, Path( path ).relative_to( folder ).as_posix(), facts[ 1 ] ), facts[ 0 ] ) )
    return sorted( found, key=lambda pair: pair[ 0 ].name )


def classify_whole_folder( folder, reason, persona_id, newest_seconds, files, settings, now_seconds ):
    """
    Make the one row of a folder deleted whole, when its newest time is past the retention.

    Requires:
        - files is what `list_folder_files` returned for the folder, not None

    Ensures:
        - returns a `SweepRow` naming every file, or None when the newest time is not past the retention

    Raises:
        - nothing
    """
    age_minutes = get_age_minutes( now_seconds, newest_seconds )
    if not is_past_retention( age_minutes, settings.retain_minutes ): return None
    swept = tuple( item for item, _ in files )
    return SweepRow( str( folder ), reason, age_minutes, sum( item.size for item in swept ), persona_id, swept )


def classify_segments( directory, persona_id, settings, now_seconds ):
    """
    Make the rows of one log directory's segments: by age, then by the size cap.

    Ensures:
        - the two newest segments are never listed
        - a segment past the retention is listed with `age`
        - while the remaining segments total more than the cap, the oldest beyond the two newest is listed with `cap`
        - a segment whose time cannot be read, or lies in the future, is never listed

    Raises:
        - nothing
    """
    segments  = [ ( path, read_file_facts( path ) ) for path in list_segment_paths( directory ) ]
    rows, kept = [], []
    for path, facts in segments[ :-PROTECTED_SEGMENTS ] if len( segments ) > PROTECTED_SEGMENTS else []:
        age_minutes = None if facts is None else get_age_minutes( now_seconds, facts[ 0 ] )
        if is_past_retention( age_minutes, settings.retain_minutes ):
            rows.append( build_segment_row( path, "age", age_minutes, facts[ 1 ], persona_id ) )
        else:
            kept.append( ( path, facts, age_minutes ) )
    swept = { row.path for row in rows }
    total = sum( facts[ 1 ] for path, facts in segments if facts is not None and str( path ) not in swept )
    for path, facts, age_minutes in kept:
        if total <= settings.persona_max_megabytes * BYTES_PER_MEGABYTE: break
        if age_minutes is None: continue
        rows.append( build_segment_row( path, "cap", age_minutes, facts[ 1 ], persona_id ) )
        total -= facts[ 1 ]
    return rows


def build_segment_row( path, reason, age_minutes, size, persona_id ):
    """Ensures: returns the row of one segment, its record naming the segment's file name."""
    return SweepRow( str( path ), reason, age_minutes, size, persona_id, ( SweptFile( str( path ), Path( path ).name, size ), ) )


def classify_persona_folder( folder, registry_states, settings, now_seconds ):
    """
    Make the rows of one folder under the personas' folder.

    Ensures:
        - a folder no row names: one `unregistered` row once its newest file, at any depth, is past the retention, else nothing
        - such a folder that holds no file at all is aged by its own modification time (row 278)
        - a closed persona's folder: one `closed` row once its newest segment is past the retention
        - otherwise the rows of its log directory's segments, by age and cap
        - a folder whose files cannot all be read is never deleted whole

    Raises:
        - nothing
    """
    reason = get_folder_sweep_reason( folder.name, registry_states )
    if reason == "unregistered":
        files = list_folder_files( folder )
        if files is None: return []
        newest = max( modified for _, modified in files ) if files else read_folder_time( folder )
        if newest is None: return []
        row = classify_whole_folder( folder, reason, folder.name, newest, files, settings, now_seconds )
        return [ row ] if row is not None else []
    log_directory = folder / PERSONA_LOG_FOLDER
    if reason == "closed":
        segments = list_segment_paths( log_directory )
        facts    = read_file_facts( segments[ -1 ] ) if segments else None
        files    = list_folder_files( folder ) if facts is not None else None
        if files:
            row = classify_whole_folder( folder, reason, folder.name, facts[ 0 ], files, settings, now_seconds )
            if row is not None: return [ row ]
    return classify_segments( log_directory, folder.name, settings, now_seconds )


def classify_sweep( personas_directory, kernel_log_directory, registry_states, settings, now ):
    """
    Make every row the sweep would delete: the one classifier of the dry run and the apply.

    Requires:
        - personas_directory is `<kernel directory>/personas`; kernel_log_directory is `<kernel directory>/log`; either may be missing
        - registry_states is what `get_registry_states` returned
        - settings is a `SweepSettings`; now is an aware time from `kernel_clock.get_now`, the job's `now`

    Ensures:
        - lists every folder under the personas' folder, in name order, links and plain files skipped
        - then the kernel's own log, by age and cap, with `persona_id` None
        - deletes nothing and writes nothing

    Raises:
        - nothing
    """
    now_seconds = now.timestamp()
    rows        = []
    personas    = Path( personas_directory )
    if personas.is_dir():
        for folder in sorted( personas.iterdir() ):
            if folder.is_symlink() or not folder.is_dir(): continue
            rows += classify_persona_folder( folder, registry_states, settings, now_seconds )
    rows += classify_segments( kernel_log_directory, None, settings, now_seconds )
    return rows


def remove_empty_folders( folder ):
    """
    Remove a folder and the folders under it that are empty, deepest first.

    Ensures:
        - a folder that still holds a file the sweep did not list is left in place

    Raises:
        - nothing
    """
    for directory, _, _ in os.walk( folder, topdown=False ):
        try:    os.rmdir( directory )
        except OSError: pass


def apply_sweep( rows, write_record ):
    """
    Delete the files the rows list and record each row.

    Requires:
        - rows is what `classify_sweep` returned
        - write_record( kind, data ) writes a record in the kernel's log

    Ensures:
        - deletes only the files the rows list; a whole folder's emptied folders are removed after its files
        - writes one `log.swept` for each row that deleted a file, naming the files it deleted and their bytes
        - a folder that held no file writes its `log.swept` once removed, `deleted` empty and `bytes` nought
        - a file that cannot be deleted is kept and named in `failed`
        - returns `{ deleted, bytes, failed }`: files deleted, their bytes, and the paths not deleted

    Raises:
        - nothing of its own; what `write_record` raises
    """
    deleted, total, failed = 0, 0, []
    for row in rows:
        names, size = [], 0
        for item in row.files:
            try:
                os.unlink( item.path )
            except OSError:
                failed.append( item.path )
                continue
            names.append( item.name )
            size += item.size
        if row.reason in ( "closed", "unregistered" ): remove_empty_folders( row.path )
        emptied = not row.files and not os.path.lexists( row.path )          # a folder that held no file, now gone
        if not names and not emptied: continue
        write_record( SWEPT_KIND, { "persona_id": row.persona_id, "deleted": names, "bytes": size, "reason": row.reason } )
        deleted += len( names )
        total   += size
    return { "deleted": deleted, "bytes": total, "failed": failed }
