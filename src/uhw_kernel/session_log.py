"""SessionLog: the one writer for each log directory (log spec, Sections 3 to 6; credential exposure spec, Section 4.5).

One JSON object per line, UTF-8, `\\n` terminated, keys in the order timestamp, monotonic, sequence, persona_id,
turn_id, kind, data. Segments are files named `{yyyy.mm.dd-HHMMSS}.jsonl` (UTC) and are created, appended to and ended
by this class and by nothing else. Every line passes through `redact()` (from `redaction.py`, which neither this module
nor `pyramid.py` imports from the other) and engine records pass through the size cap. Standard library only.

The writer does not read settings itself: its caller hands it `LogSettings`, whose values come from the kernel's
settings reader. No value has a default here.
"""
import asyncio
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from uhw_kernel.redaction import redact

SCHEMA_VERSION      = 1
KIND_SHAPE          = re.compile( r"^[a-z_]+(\.[a-z_]+){1,2}$" )      # owner.event or owner.noun.event
SEGMENT_NAME_FORMAT = "%Y.%m.%d-%H%M%S"
SEGMENT_SUFFIX      = ".jsonl"
TRUNCATION_MARKER   = "\n…[truncated]…\n"
CAPPED_KINDS        = frozenset( { "engine.stdin", "engine.frame", "engine.stderr" } )
DURABLE_KINDS       = frozenset( { "log.segment", "log.swept", "inbox.written", "gate.deny", "gate.ask" } )
DURABLE_OWNERS      = frozenset( { "session" } )                       # every `session.` kind is durable

# The closed catalogue: every kind the log spec's Section 4 and its amendments name. Adding a kind means adding it here.
CATALOGUE = frozenset( {
    "log.segment", "log.truncated", "log.swept",
    "session.spawned", "session.state", "session.interrupt", "session.interrupt_exit", "session.respawn",
    "session.resume_mismatch", "session.exited", "session.stopped", "session.reattached", "session.resumed",
    "session.crashed", "session.crash_looping", "session.oom_killed", "session.resume_deferred",
    "session.model_changed", "session.model_reported", "session.launch_refused", "session.launch_silent",
    "kernel.started", "kernel.stopping", "kernel.stopped", "kernel.upgraded", "kernel.settings_changed",
    "job.started", "job.finished", "job.skipped",
    "engine.stdin", "engine.frame", "engine.stderr", "engine.model_unplaced", "engine.pool_blocked", "engine.meter",
    "engine.login", "engine.login.mode_fixed", "engine.overage",
    "inbox.received", "inbox.written", "inbox.duplicate", "inbox.rider", "inbox.rebuilt",
    "voice.result", "voice.posted", "voice.documents_off",
    "gate.allow", "gate.would_deny", "gate.deny", "gate.ask", "gate.unreachable", "gate.unknown_tool",
    "ask.opened", "ask.answered", "ask.expired", "ask.escalated",
    "memento.rehydrated", "memento.none", "respin.requested", "respin.rehydrated", "respin.without_memento",
    "mandates.duplicate_global",
    "watch.held_turn", "watch.pressure", "watch.compacted", "watch.memory",
    "pressure.window_unknown", "pressure.unmeasured", "memory.sample", "memory.uncapped",
    "host.memory", "host.pressure",
    "vetting.capability", "vetting.tools", "registry.written", "advice.undelivered",
    "turn_end.verdict", "turn_end.poke", "turn_end.cap_reached", "turn_end.poke_suppressed", "turn_end.hold",
    "turn_end.release", "turn_end.looked_in", "turn_end.stalled", "turn_end.idle_card",
    # added by the integration review (B1): kinds the built modules write that Section 4 and its amendments name elsewhere
    "fleet.admitted", "fleet.refused", "engine.quota_exhausted", "engine.pool_reopened", "engine.login", "engine.overage",
    "session.turn_deferred", "session.hibernated", "watch.idle_advised", "inbox.suppressed", "inbox.broadcast_acked",
    "gate.grant", "gate.grant_refused", "persona.setting", "provision.worktree",
    "api.refused", "api.version_refused", "upgrade.pending", "fleet.reassigned",      # the control API contract, Sections 12 and 15
    "socket.connected", "socket.dropped", "socket.sign_in_refused", "socket.caught_up", "socket.catch_up_failed",   # row 212, ruling 2
} )


@dataclass( frozen=True )
class LogSettings:
    """The writer's two settings, both required; the caller reads them from the kernel's settings (no default here)."""
    segment_max_megabytes : int      # `kernel log segment max megabytes`
    frame_max_kilobytes   : int      # `kernel log frame max kilobytes`


def is_durable_kind( kind ):
    """Ensures: True for a kind the writer syncs before resolving (log spec, Section 5.2)."""
    return kind in DURABLE_KINDS or kind.split( "." )[ 0 ] in DURABLE_OWNERS


def format_timestamp( seconds ):
    """Ensures: UTC, RFC 3339, microseconds, `Z`, for the given seconds since the epoch."""
    return datetime.fromtimestamp( seconds, timezone.utc ).strftime( "%Y-%m-%dT%H:%M:%S.%fZ" )


def redact_strings( value ):
    """Ensures: value with `redact()` applied to every string in it, nested ones included (keys are left as they are)."""
    if isinstance( value, str ):  return redact( value )
    if isinstance( value, list ): return [ redact_strings( item ) for item in value ]
    if isinstance( value, dict ): return { key: redact_strings( item ) for key, item in value.items() }
    return value


def find_largest_string( value, path=() ):
    """Ensures: ( path of keys and indexes, byte length ) of the longest string inside value, or ( None, -1 ) when none."""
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
    Requires:
        - data is a JSON-serializable dictionary; cap_bytes is a positive integer
    Ensures:
        - returns data unchanged when its serialization fits in cap_bytes
        - otherwise returns a copy whose longest string is replaced by its first and its last quarter of the cap
          joined by TRUNCATION_MARKER, with `truncated` = { original_bytes, sha256, field } added, `field` being the
          list of keys that reaches the string and the numbers taken from the string as it was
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


def read_last_sequence( segment_paths ):
    """
    Requires: segment_paths is the segments of one log directory, oldest first
    Ensures: the sequence of the last complete, parsable line of the newest segment that holds one; 0 when none does
    """
    for path in reversed( segment_paths ):
        last = 0
        with open( path, "rb" ) as segment:
            for line in segment:
                if not line.endswith( b"\n" ): break                  # a line cut short by a crash
                try:    last = max( last, int( json.loads( line )[ "sequence" ] ) )
                except ( ValueError, KeyError, TypeError ): continue
        if last: return last
    return 0


class SessionLog:
    """One writer per log directory. The only code path that creates, appends to or ends a segment."""

    def __init__( self, directory, persona_id, settings, clock=time, identity=None ):
        """
        Requires:
            - directory is a path to the log directory (it is created if absent)
            - persona_id is the eight-hex persona id, or None for the kernel's log
            - settings is a LogSettings
            - clock has `time()` (seconds since the epoch) and `monotonic()`
            - identity is a dictionary with kernel_version, engine, engine_version and model for `log.segment`, or None
        """
        self.directory     = Path( directory )
        self.persona_id    = persona_id
        self.settings      = settings
        self.clock         = clock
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
        Ensures:
            - the directory exists; `sequence` continues from the newest segment's last complete line
            - a new segment is open whose first line is `log.segment` with reason `start`
            - the draining task is running
        """
        self.directory.mkdir( parents=True, exist_ok=True )
        self.queue  = asyncio.Queue()
        self.closed = False
        self.sequence = read_last_sequence( self.list_segments() )
        self.open_segment( "start" )
        self.task = asyncio.create_task( self.drain() )

    def append( self, kind, data, turn_id=None, durable=False ):
        """
        Requires: start() has run; kind is `owner.event` or `owner.noun.event`, lowercase ASCII and underscores
        Ensures: the record is queued; the returned future resolves after flush, or after fsync for a durable record
        Raises: RuntimeError before start() or after close(); ValueError for a kind of the wrong shape
        """
        if self.closed: raise RuntimeError( "append() called on a SessionLog that is not started or is closed" )
        if not KIND_SHAPE.match( kind ): raise ValueError( f"kind {kind!r} is not owner.event or owner.noun.event in lowercase" )
        future = asyncio.get_running_loop().create_future()
        self.queue.put_nowait( ( kind, data, turn_id, durable, future ) )
        return future

    async def close( self ):
        """Ensures: the queue is drained, the last segment synced and closed, and no further append is accepted."""
        if self.closed: return
        self.closed = True
        self.queue.put_nowait( None )
        await self.task
        self.segment_file.flush()
        os.fsync( self.segment_file.fileno() )
        self.segment_file.close()
        self.segment_file = None

    def list_segments( self ):
        """Ensures: the segment paths of this directory, oldest first (the names sort chronologically)."""
        return sorted( self.directory.glob( "*" + SEGMENT_SUFFIX ) )

    def build_segment_path( self, now ):
        """Ensures: a path for a segment started at `now` that does not exist and sorts after every existing one."""
        existing = self.list_segments()
        seconds  = int( now )
        while True:
            path = self.directory / ( datetime.fromtimestamp( seconds, timezone.utc ).strftime( SEGMENT_NAME_FORMAT ) + SEGMENT_SUFFIX )
            if not path.exists() and ( not existing or path.name > existing[ -1 ].name ): return path
            seconds += 1

    def open_segment( self, reason ):
        """Ensures: a new segment is open and its `log.segment` line is the first line, synced; the previous one is closed."""
        now      = self.clock.time()
        previous = self.list_segments()
        if self.segment_file is not None:
            self.segment_file.flush()
            os.fsync( self.segment_file.fileno() )
            self.segment_file.close()
        self.segment_path  = self.build_segment_path( now )
        self.segment_file  = open( self.segment_path, "ab" )
        self.segment_date  = datetime.fromtimestamp( now, timezone.utc ).date()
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
        """Ensures: the next envelope as one redacted, `\\n`-terminated line of bytes; `sequence` is advanced by one."""
        data = redact_strings( data )
        if kind in CAPPED_KINDS: data = cap_data( data, self.settings.frame_max_kilobytes * 1024 )
        self.sequence += 1
        envelope = { "timestamp": format_timestamp( self.clock.time() ), "monotonic": self.clock.monotonic(),
                     "sequence": self.sequence, "persona_id": self.persona_id, "turn_id": turn_id, "kind": kind, "data": data }
        line = json.dumps( envelope, ensure_ascii=False, separators=( ",", ":" ) )
        return ( redact( line ) + "\n" ).encode()

    def write_line( self, line ):
        """Ensures: the line is appended to the open segment and the byte count advanced."""
        self.segment_file.write( line )
        self.segment_bytes += len( line )

    def is_roll_due( self ):
        """Ensures: the reason a segment must be rolled before the next record (`size` or `day`), or None."""
        if self.segment_bytes >= self.settings.segment_max_megabytes * 1024 * 1024: return "size"
        if datetime.fromtimestamp( self.clock.time(), timezone.utc ).date() != self.segment_date: return "day"
        return None

    async def drain( self ):
        """Writes queued records in order; one fsync for a batch that holds a durable record; then resolves its futures."""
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
