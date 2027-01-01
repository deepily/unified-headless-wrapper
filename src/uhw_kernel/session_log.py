"""
Single-writer JSONL log for each log directory.

Each line is a UTF-8, newline-terminated JSON object. Keys appear in order: timestamp, monotonic, sequence, persona_id, turn_id, kind, data. Every time is local time in `app timezone`, made by `kernel_clock`. A line's timestamp carries its offset to the microsecond. Segment files are named `{yyyy.mm.dd-HHMMSS}.jsonl` by the local clock. A segment rolls at the local day. Only `SessionLog` creates, appends to, and ends segment files. Every line passes through `redact()` from `uhw_kernel.redaction`, and engine records pass through the size cap. This module uses the standard library and the kernel's clock module. Callers supply `LogSettings` from the kernel settings reader; this module defines no defaults.
"""
import asyncio
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

from uhw_kernel.kernel_clock import format_precise_time, get_now
from uhw_kernel.redaction import redact

SCHEMA_VERSION      = 1
KIND_SHAPE          = re.compile( r"^[a-z_]+(\.[a-z_]+){1,2}$" )   # owner.event or owner.noun.event
SEGMENT_NAME_FORMAT = "%Y.%m.%d-%H%M%S"
SEGMENT_SUFFIX      = ".jsonl"
TRUNCATION_MARKER   = "\n…[truncated]…\n"
CAPPED_KINDS        = frozenset( { "engine.stdin", "engine.frame", "engine.stderr" } )
DURABLE_KINDS       = frozenset( { "log.segment", "log.swept", "inbox.received", "inbox.written", "inbox.undelivered", "inbox.broadcast_ack_failed",
                                   "gate.deny", "gate.ask" } )
DURABLE_OWNERS      = frozenset( { "session" } )                       # every `session.` kind is durable

# The closed catalogue: every kind the log spec's Section 4 and its amendments name. Adding a kind means adding it here.
CATALOGUE = frozenset( {
    "log.segment", "log.truncated", "log.swept",
    "session.spawned", "session.state", "session.interrupt", "session.interrupt_exit", "session.respawn",
    "session.resume_mismatch", "session.exited", "session.stopped", "session.reattached", "session.resumed",
    "session.crashed", "session.crash_looping", "session.oom_killed", "session.resume_deferred",
    "session.scope_ended",                                                   # row 264: a scope no row takes back is ended
    "session.model_changed", "session.model_reported", "session.launch_refused", "session.launch_silent",
    "kernel.started", "kernel.stopping", "kernel.stopped", "kernel.upgraded", "kernel.settings_changed",
    "kernel.gate_unreachable_allows", "kernel.callers_asserted",                   # Kernel-6, L10 and L11: written at a start, at notice
    "job.started", "job.finished", "job.skipped",
    "engine.refused_repeat", "engine.stdin", "engine.frame", "engine.stderr", "engine.model_unplaced", "engine.pool_blocked", "engine.meter",
    "engine.hook_file_unusable",                                             # the machine-wide hook file (2026-12-31)
    "engine.login", "engine.login.mode_fixed", "engine.overage",
    "inbox.received", "inbox.written", "inbox.duplicate", "inbox.rider", "inbox.rebuilt",
    "inbox.undelivered", "inbox.lost_check_failed",                                                                   # the amendment of 2026-12-06 (rows 251, 259, 260); Kernel-7, J4
    "voice.result", "voice.posted", "voice.documents_off",
    "gate.allow", "gate.would_deny", "gate.deny", "gate.ask", "gate.unreachable", "gate.unknown_tool",
    "gate.reader_disagreement", "gate.reader_stuck",
    "ask.opened", "ask.answered", "ask.expired", "ask.escalated",
    "memento.rehydrated", "memento.none", "respin.requested", "respin.rehydrated", "respin.without_memento",
    "respin.mirror_failed", "respin.mirror_replaced",
    "mandates.duplicate_global",
    "watch.held_turn", "watch.pressure", "watch.compacted", "watch.memory",
    "pressure.window_unknown", "pressure.unmeasured", "memory.sample", "memory.uncapped",
    "host.memory", "host.pressure",
    "vetting.capability", "vetting.tools", "vetting.verdict", "vetting.unfinished", "registry.written", "registry.row_settled", "advice.undelivered",
    "turn_end.verdict", "turn_end.poke", "turn_end.cap_reached", "turn_end.poke_suppressed", "turn_end.hold",
    "turn_end.release", "turn_end.looked_in", "turn_end.stalled", "turn_end.idle_card",
    # added by the integration review (B1): kinds the built modules write that Section 4 and its amendments name elsewhere
    "fleet.admitted", "fleet.refused", "engine.quota_exhausted", "engine.pool_reopened", "engine.login", "engine.overage",
    "turn.cut", "session.turn_deferred", "session.hibernated", "watch.idle_advised", "inbox.suppressed", "inbox.broadcast_acked",
    "inbox.broadcast_ack_failed",
    "gate.grant", "gate.grant_refused", "persona.setting", "provision.worktree",
    "api.refused", "api.version_refused", "upgrade.pending", "fleet.reassigned",      # the control API contract, Sections 12 and 15
    "socket.connected", "socket.dropped", "socket.sign_in_refused", "socket.caught_up", "socket.catch_up_failed",   # row 212, ruling 2
} )


@dataclass( frozen=True )
class LogSettings:
    """
    Required settings for the log writer.

    Both fields are required and have no defaults. The caller reads them from the kernel's settings.
    """
    segment_max_megabytes : int      # `kernel log segment max megabytes`
    frame_max_kilobytes   : int      # `kernel log frame max kilobytes`


def is_durable_kind( kind ):
    """Ensures: True for a kind the writer syncs before resolving (log spec, Section 5.2)."""
    return kind in DURABLE_KINDS or kind.split( "." )[ 0 ] in DURABLE_OWNERS


def redact_strings( value ):
    """
    Apply `redact()` to every string in a value, including nested lists and dicts.

    Ensures:
        - applies `redact()` to `value` if it is a string, and recursively to list items and dict values
        - leaves dictionary keys and non-string values unchanged

    Raises:
        - nothing
    """
    if isinstance( value, str ):  return redact( value )
    if isinstance( value, list ): return [ redact_strings( item ) for item in value ]
    if isinstance( value, dict ): return { key: redact_strings( item ) for key, item in value.items() }
    return value


def find_largest_string( value, path=() ):
    """
    Find the longest string by byte length inside a nested value.

    Recurses into dicts and lists, appending each key or index to path.

    Ensures:
        - Returns (path, byte_length) for the longest string found, measured in UTF-8 bytes.
        - Returns (None, -1) when value contains no strings.

    Raises:
        - nothing
    """
    if isinstance( value, str ):
        return path, len( value.encode() )
    best = ( None, -1 )
    items = value.items() if isinstance( value, dict ) else enumerate( value ) if isinstance( value, list ) else ()
    for key, item in items:
        found = find_largest_string( item, path + ( key, ) )
        if found[ 1 ] > best[ 1 ]: best = found
    return best


def cap_data( data, cap_bytes ):
    """
    Cap a JSON-serializable dictionary to fit within a byte limit.

    Requires:
        - data is a JSON-serializable dictionary.
        - cap_bytes is a positive integer.

    Ensures:
        - Returns data unchanged when its JSON serialization fits within cap_bytes.
        - Returns data unchanged when it contains no strings to truncate.
        - Otherwise returns a copy with its longest string truncated.
        - The truncated string keeps the first and last quarter of cap_bytes, joined by `TRUNCATION_MARKER`.
        - The copy adds a `truncated` entry with `original_bytes`, `sha256`, and `field`.
        - `field` holds the key path to the string, and the metadata reflects the original string.

    Raises:
        - nothing
    """
    if len( json.dumps( data, ensure_ascii=False, separators=( ",", ":" ) ).encode() ) <= cap_bytes:
        return data
    path, size = find_largest_string( data )
    if path is None:
        return data
    copy   = json.loads( json.dumps( data ) )
    target = copy
    for key in path[ :-1 ]: target = target[ key ]
    original = target[ path[ -1 ] ]
    raw      = original.encode()
    quarter  = max( 1, cap_bytes // 4 )
    head     = raw[ :quarter ].decode( errors="ignore" )
    tail     = raw[ -quarter: ].decode( errors="ignore" )
    target[ path[ -1 ] ] = head + TRUNCATION_MARKER + tail
    copy[ "truncated" ]  = { "original_bytes": len( raw ), "sha256": hashlib.sha256( raw ).hexdigest(), "field": list( path ) }
    return copy


def list_segment_paths( directory ):
    """
    List one log directory's segments, oldest first.

    The one listing of segments: the writer and the sweep both call it. Segment names sort chronologically (log spec, Section 6.1).

    Requires:
        - directory is a path to a log directory; it may be missing

    Ensures:
        - returns the paths whose names end in `SEGMENT_SUFFIX`, sorted by name
        - returns an empty list when the directory is missing

    Raises:
        - nothing
    """
    return sorted( Path( directory ).glob( "*" + SEGMENT_SUFFIX ) )


TAIL_WINDOW_BYTES = 64 * 1024                                 # how much of a segment's end the first look reads


def read_last_sequence( segment_paths ):
    """
    Read the last sequence number from a log directory's segments.

    Reads the end of the newest segment, not the whole file: sequences only rise, so the last parsable complete line
    holds the highest. A segment with no valid line sends the search to the one before it.

    Requires:
        - segment_paths lists the segments of one log directory, oldest first.

    Ensures:
        - Returns the sequence of the last complete, parsable line of the newest segment that has one.
        - A line cut short by a crash (no trailing newline) is never read.
        - Returns 0 when no segment holds a valid line.

    Raises:
        - OSError when a segment file cannot be opened.
    """
    for path in reversed( segment_paths ):
        with open( path, "rb" ) as segment:
            size   = segment.seek( 0, 2 )
            window = TAIL_WINDOW_BYTES
            while True:
                start = max( 0, size - window )
                segment.seek( start )
                tail  = segment.read( size - start )
                end   = tail.rfind( b"\n" )
                lines = tail[ :end + 1 ].split( b"\n" )[ :-1 ] if end >= 0 else []
                if start > 0 and lines: lines = lines[ 1: ]           # the first line of a window that starts mid-file may be cut at its head
                for line in reversed( lines ):
                    try:    return int( json.loads( line )[ "sequence" ] )
                    except ( ValueError, KeyError, TypeError ): continue
                if start == 0: break
                window *= 2
    return 0


class SessionLog:
    """
    Single writer for a log directory.

    The only code path that creates, appends to, or ends a segment.
    """

    def __init__( self, directory, persona_id, settings, clock=time, identity=None, *, zone ):
        """
        Initialize the session log in a closed state.

        Requires:
            - directory is a path to the log directory, created if absent
            - persona_id is the eight-hex persona ID, or None for the kernel log
            - settings is a LogSettings instance
            - clock provides time() in seconds since the epoch and monotonic()
            - identity is a dict with kernel_version, engine, engine_version, and model for log.segment, or None
            - zone is the application's ZoneInfo (`app timezone`); every time the log writes is local time in it

        Ensures:
            - the log starts closed with sequence 0 and no open segment
            - identity defaults to an empty dict when None is passed

        Raises:
            - nothing
        """
        self.directory     = Path( directory )
        self.persona_id    = persona_id
        self.settings      = settings
        self.clock         = clock
        self.zone          = zone
        self.identity      = identity if identity is not None else {}
        self.sequence      = 0
        self.queue         = None
        self.closed        = True
        self.task          = None
        self.segment_file  = None
        self.segment_path  = None
        self.segment_date  = None
        self.segment_bytes = 0

    async def start( self ):
        """
        Open a new log segment and start the background draining task.

        Ensures:
            - the directory exists; `sequence` continues from the newest segment's last complete line
            - a new segment is open whose first line is `log.segment` with reason `start`
            - the draining task is running

        Raises:
            - nothing
        """
        self.directory.mkdir( parents=True, exist_ok=True )
        self.queue  = asyncio.Queue()
        self.closed = False
        self.sequence = read_last_sequence( self.list_segments() )
        self.open_segment( "start" )
        self.task = asyncio.create_task( self.drain() )

    def append( self, kind, data, turn_id=None, durable=False ):
        """
        Queue a session log record and return a future for its write completion.

        Requires:
            - `start()` has been called and `close()` has not.
            - `kind` matches `owner.event` or `owner.noun.event` in lowercase ASCII and underscores.

        Ensures:
            - The record is placed on the write queue.
            - The returned future resolves after flush, or after fsync when `durable` is true.

        Raises:
            - RuntimeError when called before `start()` or after `close()`.
            - ValueError when `kind` does not match the required shape.
        """
        if self.closed: raise RuntimeError( "append() called on a SessionLog that is not started or is closed" )
        if not KIND_SHAPE.match( kind ): raise ValueError( f"kind {kind!r} is not owner.event or owner.noun.event in lowercase" )
        future = asyncio.get_running_loop().create_future()
        self.queue.put_nowait( ( kind, data, turn_id, durable, future ) )
        return future

    async def close( self ):
        """
        Drain the write queue, sync and close the active segment, and mark the log closed.

        Ensures:
            - The queue is drained and the background writer task has finished.
            - The active segment file is flushed, synced to disk, and closed.
            - No further appends are accepted.

        Raises:
            - nothing
        """
        if self.closed: return
        self.closed = True
        self.queue.put_nowait( None )
        await self.task
        self.segment_file.flush()
        os.fsync( self.segment_file.fileno() )
        self.segment_file.close()
        self.segment_file = None

    def list_segments( self ):
        """
        Return the segment paths in this directory, oldest first.

        Ensures:
            - returns matching segment paths sorted chronologically by name

        Raises:
            - nothing
        """
        return list_segment_paths( self.directory )

    def build_segment_path( self, now ):
        """
        Build a segment path starting at `now` that sorts after every existing segment.

        Ensures:
            - returned path does not exist on disk
            - returned path name sorts after every existing segment in `self.directory`

        Raises:
            - nothing
        """
        existing = self.list_segments()
        seconds  = int( now )
        while True:
            path = self.directory / ( get_now( self.zone, seconds ).strftime( SEGMENT_NAME_FORMAT ) + SEGMENT_SUFFIX )
            if not path.exists() and ( not existing or path.name > existing[ -1 ].name ): return path
            seconds += 1

    def open_segment( self, reason ):
        """
        Open a new log segment and close any active segment.

        Ensures:
            - Any previous segment file is flushed, synced, and closed.
            - A new segment file is open with a synced `log.segment` header line.
            - The parent directory is synced to persist the new file entry.

        Raises:
            - OSError when opening, writing, or syncing the segment or directory fails.
        """
        now      = self.clock.time()
        previous = self.list_segments()
        if self.segment_file is not None:
            self.segment_file.flush()
            os.fsync( self.segment_file.fileno() )
            self.segment_file.close()
        self.segment_path  = self.build_segment_path( now )
        self.segment_file  = open( self.segment_path, "ab" )
        self.segment_date  = get_now( self.zone, now ).date()
        self.segment_bytes = 0
        data = { "schema_version": SCHEMA_VERSION, "kernel_version": self.identity.get( "kernel_version" ),
                 "engine": self.identity.get( "engine" ), "engine_version": self.identity.get( "engine_version" ),
                 "model": self.identity.get( "model" ), "previous_segment": previous[ -1 ].name if previous else None,
                 "first_sequence": self.sequence + 1, "reason": reason }
        self.write_line( self.build_line( "log.segment", data, None ) )
        self.segment_file.flush()
        os.fsync( self.segment_file.fileno() )
        directory_descriptor = os.open( self.directory, os.O_RDONLY )
        try:    os.fsync( directory_descriptor )
        finally: os.close( directory_descriptor )

    def build_line( self, kind, data, turn_id ):
        """
        Build the next session log envelope as a redacted, newline-terminated line of bytes.

        Ensures:
            - Returns one redacted, newline-terminated UTF-8 JSON line of bytes.
            - Advances `self.sequence` by one.
            - Caps `data` to `frame_max_kilobytes` when `kind` is in `CAPPED_KINDS`.

        Raises:
            - nothing
        """
        data = redact_strings( data )
        if kind in CAPPED_KINDS: data = cap_data( data, self.settings.frame_max_kilobytes * 1024 )
        self.sequence += 1
        envelope = { "timestamp": format_precise_time( self.clock.time(), self.zone ), "monotonic": self.clock.monotonic(),
                     "sequence": self.sequence, "persona_id": self.persona_id, "turn_id": turn_id, "kind": kind, "data": data }
        line = json.dumps( envelope, ensure_ascii=False, separators=( ",", ":" ) )
        return ( redact( line ) + "\n" ).encode()

    def write_line( self, line ):
        """Ensures: the line is appended to the open segment and the byte count advanced."""
        self.segment_file.write( line )
        self.segment_bytes += len( line )

    def is_roll_due( self ):
        """
        Return the reason a segment must roll before the next record, or None.

        Ensures:
            - Returns `"size"` if `self.segment_bytes` reaches or exceeds the configured megabyte limit.
            - Returns `"day"` if the current local date in `self.zone` differs from `self.segment_date`.
            - Returns `None` if neither condition holds.

        Raises:
            - nothing
        """
        if self.segment_bytes >= self.settings.segment_max_megabytes * 1024 * 1024: return "size"
        if get_now( self.zone, self.clock.time() ).date() != self.segment_date: return "day"
        return None

    async def drain( self ):
        """
        Writes queued records in order and resolves their futures.

        Each batch runs one fsync if it holds a durable record. A None sentinel stops the loop after the current batch.

        Ensures:
            - Every queued record is written, flushed, and resolved in arrival order.
            - Write and fsync failures are delivered to the affected futures.

        Raises:
            - nothing
        """
        finished = False
        while not finished:
            batch = [ await self.queue.get() ]
            while not self.queue.empty(): batch.append( await self.queue.get() )
            if batch[ -1 ] is None:
                finished = True
                batch.pop()
            resolved, durable_batch = [], False
            for kind, data, turn_id, durable, future in batch:
                try:
                    reason = self.is_roll_due()
                    if reason is not None: self.open_segment( reason )
                    self.write_line( self.build_line( kind, data, turn_id ) )
                    self.segment_file.flush()
                    durable_batch = durable_batch or durable or is_durable_kind( kind )
                    resolved.append( ( future, None ) )
                except Exception as error:
                    resolved.append( ( future, error ) )
            try:
                if durable_batch: os.fsync( self.segment_file.fileno() )
            except OSError as error:
                resolved = [ ( future, error if failure is None else failure ) for future, failure in resolved ]
            for future, failure in resolved:
                if future.done(): continue
                if failure is None: future.set_result( None )
                else:               future.set_exception( failure )
