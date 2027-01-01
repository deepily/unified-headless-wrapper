"""
Build merged-turn envelopes, track delivery in a ledger, and run pull catch-up.

This module uses the standard library and the kernel's clock and whole-file writer, and never touches a socket or an engine. The grammar helpers (`build_header`, `sanitize`, `render_envelope`) turn queued `InboundMessage` items into one plain-text envelope. `Ledger` persists `inbox.json` atomically, capping acknowledged IDs at 500. `Inbox` holds one persona's in-memory queue, drops seen IDs, and runs catch-up pulls through caller-supplied fetchers.

The session owns acknowledgement order: write the envelope to stdin, call `Inbox.acknowledge`, then emit the receipt. Records go through `write_record( kind, data, turn_id=None )`, which the session binds to `SessionLog.append`.
"""
import json
import os
import re
import time

from uhw_kernel.kernel_clock import format_time, get_now, read_seconds
from uhw_kernel.rendered_places import write_whole_file

LEDGER_CAPACITY = 500
KINDS           = ( "voice", "dm", "answer", "kernel", "broadcast" )
# A line that would parse as a header (Section 3.1, "body": lines that would parse as a header are indented). Section 3.3
# rule 5 lists voice, dm, answer, kernel and inbox; `broadcast` is a kind of the grammar (D61) and is added here.
HEADER_PATTERN  = re.compile( r"^\[(voice|dm|answer|kernel|broadcast|inbox)\b" )
COUNT_LINE      = "[inbox: {count} messages, oldest first. They are separate messages, not one conversation.]"
INTERRUPT_BODY  = "Your previous turn was interrupted during the tool call `{tool}` by the urgent message below."
INTERRUPT_BARE  = "Your previous turn was interrupted by the urgent message below."
NO_TOOL         = ""            # `interrupted_tool` value for an interrupt with no tool call open; None means no interrupt
TIME_ONLY       = "%H:%M:%S"
DATE_AND_TIME   = "%Y-%m-%d %H:%M:%S"


def sanitize( body ):
    """
    Requires:
        - body is a string

    Ensures:
        - every line that would parse as a header is prefixed with one space; nothing is cut (Section 3.3, rule 5)

    Raises:
        - nothing
    """
    return "\n".join( ( " " + line ) if HEADER_PATTERN.match( line ) else line for line in body.splitlines() )


def is_same_day( first_seconds, second_seconds, zone ):
    """
    Return whether two timestamps fall on the same date in the given timezone.

    Requires:
        - zone is the application's ZoneInfo (`app timezone`).

    Ensures:
        - Returns True when both instants fall on the same date in zone.

    Raises:
        - nothing
    """
    return get_now( zone, first_seconds ).date() == get_now( zone, second_seconds ).date()


def format_clock( seconds, zone, with_date ):
    """
    Format a Unix timestamp as a wall-clock string in the given zone.

    Requires:
        - `zone` is the application's `ZoneInfo`.

    Ensures:
        - Returns the wall clock in `zone` as `HH:MM:SS`, or with its date when `with_date` is true.

    Raises:
        - nothing
    """
    return get_now( zone, seconds ).strftime( DATE_AND_TIME if with_date else TIME_ONLY )


def format_cursor( seconds, zone ):
    """
    Format a timestamp as a ledger cursor string in the given time zone.

    Requires:
        - `zone` is the application's `ZoneInfo`.

    Ensures:
        - returns the time in `zone` with its offset, to the second.

    Raises:
        - nothing
    """
    return format_time( seconds, zone )


def parse_cursor( text, zone ):
    """
    Parse an ISO 8601 cursor into seconds since the epoch.

    Requires:
        - zone is the application's ZoneInfo.

    Ensures:
        - Returns seconds since the epoch for any ISO 8601 form.
        - Interprets a cursor with no offset as local time in zone.
        - Reads `Z` as UTC.

    Raises:
        - nothing
    """
    return read_seconds( text, zone )


def get_sender_of( message ):
    """
    Name who sent a message.

    Ensures:
        - returns the sending persona's id, else the sender's name, else the broadcast's origin, else the human channel, else `None`.
    """
    return message.sender_persona_id or message.sender_name or message.broadcast_from or message.channel


def find_lost_arrivals( records, checked_at, zone, ledger ):
    """
    Find in a persona's log the messages a kernel restart lost.

    Requires:
        - records yields the persona's session-log records newest first
        - checked_at is the time in seconds of the last look, or 0
        - ledger is the persona's `Ledger` as read from its file, or None when the file cannot be read and will be rebuilt

    Ensures:
        - returns the `inbox.received` data of each lost message, oldest first and once for each id
        - a message written or recorded as undelivered is not lost
        - a direct message or an answer is lost only when the pull will read past it: the ledger is to be rebuilt, which sets its
          reading position to the newest arrival; a later one of its kind was written; or no direct message position is held yet
        - reads no record older than `checked_at`

    Raises:
        - nothing
    """
    written, settled, read_past, lost = set(), set(), set(), []
    if ledger is None:             read_past = { "dm", "answer" }
    elif ledger.dm_cursor is None: read_past = { "dm" }
    for record in records:
        if read_seconds( record[ "timestamp" ], zone ) <= checked_at: break
        if record[ "kind" ] == "inbox.written":
            written.add( record[ "data" ][ "notification_id" ] )
        elif record[ "kind" ] == "inbox.undelivered":
            settled.add( record[ "data" ][ "notification_id" ] )
        elif record[ "kind" ] == "inbox.received":
            identifier, kind = record[ "data" ][ "notification_id" ], record[ "data" ][ "kind" ]
            if identifier in written: read_past.add( kind )                      # every older one of this kind is behind the reading position
            elif identifier not in settled and ( kind not in ( "dm", "answer" ) or kind in read_past ):
                settled.add( identifier )
                lost.append( record[ "data" ] )
    return list( reversed( lost ) )


def build_header( message, now, zone ):
    """
    Build the bracketed header line for an inbox message block.

    Requires:
        - message.kind is a known message kind with its kind-specific attributes set.
        - now is seconds since the epoch.
        - zone is the application ZoneInfo, never the host clock.

    Ensures:
        - Returns the formatted header line using the application clock.
        - Includes the date only when the message did not arrive today in zone.

    Raises:
        - ValueError when message.kind is not a known message kind.
    """
    time_text = format_clock( message.received_at, zone, not is_same_day( message.received_at, now, zone ) )
    if message.kind == "voice":     return f"[voice {time_text}{' urgent' if message.urgent else ''}]"
    if message.kind == "dm":        return f"[dm {time_text} from {message.sender_name} {message.sender_persona_id} message {message.message_id[ :8 ]} thread {message.thread_id[ :8 ]}]"
    if message.kind == "answer":    return f"[answer {time_text} ticket {message.ticket_id} by {message.answered_by}]"
    if message.kind == "broadcast":
        recipients = "all" if not message.broadcast_to else ",".join( message.broadcast_to )
        return f"[broadcast {time_text} from {message.broadcast_from} id {message.broadcast_id} to {recipients}]"
    if message.kind == "kernel":    return f"[kernel {time_text}]"
    raise ValueError( f"kind {message.kind!r} is not one of {KINDS}" )


def build_block( message, now, zone, expand_skill=None ):
    """
    Format an inbound message into a sanitized inbox block.

    Requires:
        - `message` is an `InboundMessage`.
        - `expand_skill`, when given, takes a body and returns it with a leading `/skill` expanded; it is called for a `voice` message alone.
        - A `kernel` message is already assembled from sanitized parts, with any non-kernel text passed through `build_block` first.

    Ensures:
        - A `kernel` message already has its header from `build_manager_block` or `build_crash_block` and is returned as it stands without sanitizing.
        - Any other message is returned as its header, a newline, and its sanitized body.
        - An `answer` message formats its body as `Question: …` and `Answer: …`.

    Raises:
        - nothing
    """
    if message.kind == "kernel": return message.text
    body = f"Question: {message.question}\nAnswer: {message.text}" if message.kind == "answer" else message.text
    if expand_skill is not None and message.kind == "voice": body = expand_skill( body )      # not ruled: a human's words alone are commands
    return build_header( message, now, zone ) + "\n" + sanitize( body )


def render_envelope( messages, *, zone, interrupted_tool=None, rider=None, now=None, expand_skill=None ):
    """
    Render inbound messages and optional rider text into a single envelope string.

    Requires:
        - `messages` is a non-empty list of InboundMessage in arrival order.
        - `rider` is None or a dict with optional `prepend` and `append` texts.
        - `zone` is the application ZoneInfo used to format every clock head.

    Ensures:
        - Returns a string joining rider prepend, an optional count line, message blocks, and rider append with blank lines.
        - Includes the count line when there are two or more blocks, counting the interrupt block.
        - Places the `kernel` interrupt block first when `interrupted_tool` is not None.
        - The block names the tool call when `interrupted_tool` is a name, and omits the tool clause when it is `NO_TOOL`.

    Raises:
        - nothing
    """
    now    = time.time() if now is None else now
    blocks = []
    if interrupted_tool is not None:
        body = INTERRUPT_BODY.format( tool=sanitize( interrupted_tool ) ) if interrupted_tool else INTERRUPT_BARE
        blocks.append( f"[kernel {format_clock( now, zone, False )}] " + body )
    for message in messages: blocks.append( build_block( message, now, zone, expand_skill ) )
    parts = []
    if rider and rider.get( "prepend" ): parts.append( rider[ "prepend" ] )
    if len( blocks ) >= 2: parts.append( COUNT_LINE.format( count=len( blocks ) ) )
    parts.extend( blocks )
    if rider and rider.get( "append" ): parts.append( rider[ "append" ] )
    return "\n\n".join( parts )


class Ledger:
    """
    Manages one persona's `inbox.json` ledger.

    Holds the notification IDs written to the engine, newest last, and the two pull cursors.
    """

    def __init__( self, path, zone, clock=time ):
        """
        Initialize an inbox with its file path, time zone, and clock.

        Requires:
            - `path` is the full path of the persona's `inbox.json`
            - `zone` is the application's ZoneInfo used to write cursors
            - `clock` provides a `time()` method

        Ensures:
            - `acknowledged` is an empty list
            - `answers_cursor` and `dm_cursor` are `None`

        Raises:
            - nothing
        """
        self.path           = path
        self.zone           = zone
        self.clock          = clock
        self.acknowledged   = []
        self.answers_cursor = None
        self.dm_cursor      = None

    def has_seen( self, notification_id ):
        """
        Requires:
            - notification_id is a string

        Ensures:
            - True when the id is among the acknowledged.

        Raises:
            - nothing
        """
        return notification_id in self.acknowledged

    def acknowledge( self, messages ):
        """
        Requires:
            - messages are InboundMessage the engine has been written

        Ensures:
            - their ids are appended oldest first, the oldest dropped past 500 (FIFO); an id already held is not held twice
            - the answers and dm cursors move forward to the newest answer or dm acknowledged, never back
            - the file is rewritten atomically

        Raises:
            - OSError when the ledger file cannot be written
        """
        for message in messages:
            if message.notification_id not in self.acknowledged: self.acknowledged.append( message.notification_id )
            if message.kind == "answer": self.answers_cursor = self.advance_cursor( self.answers_cursor, message.received_at )
            if message.kind == "dm":     self.dm_cursor      = self.advance_cursor( self.dm_cursor, message.received_at )
        del self.acknowledged[ :max( 0, len( self.acknowledged ) - LEDGER_CAPACITY ) ]
        self.save()

    def advance_cursor( self, cursor, seconds ):
        """
        Requires:
            - cursor is a cursor string or None; seconds is the instant in epoch seconds

        Ensures:
            - the later of the cursor and the instant, as a cursor string.

        Raises:
            - nothing
        """
        if cursor is not None and parse_cursor( cursor, self.zone ) >= int( seconds ): return cursor
        return format_cursor( seconds, self.zone )

    def seed_dm_cursor( self ):
        """
        Set the dm cursor to the current time and persist the state.

        Implements the first-run rule to seed the cursor without surfacing items.

        Ensures:
            - `self.dm_cursor` is formatted from the current clock time and zone.
            - The updated state is written to disk via `self.save()`.

        Raises:
            - nothing
        """
        self.dm_cursor = format_cursor( self.clock.time(), self.zone )
        self.save()

    def save( self ):
        """
        Write the ledger to disk atomically.

        Ensures:
            - The file at `self.path` holds the current ledger as JSON.
            - The file is written whole, by `rendered_places.write_whole_file`.

        Raises:
            - OSError when creating directories, writing, syncing, or replacing the file fails.
        """
        document = { "acknowledged": self.acknowledged, "answers_cursor": self.answers_cursor,
                     "dm_cursor": self.dm_cursor, "updated_at": self.clock.time() }
        os.makedirs( os.path.dirname( self.path ), exist_ok=True )
        write_whole_file( self.path, json.dumps( document ) )

    def load( self, read_records ):
        """
        Load the inbox state from disk, or rebuild it from session-log records.

        Requires:
            - `read_records()` yields the persona's session-log records newest first.
            - Each record is a dictionary with `kind`, `timestamp`, and `data`.
            - `read_records()` is consumed only as far as needed.
            - The kernel binds `read_records_newest_first` as the reader.

        Ensures:
            - A readable file is loaded and `None` is returned.
            - A missing or unparseable file is rebuilt from the session log and saved.
            - Rebuilding keeps the newest 500 `inbox.written` notification IDs in chronological order.
            - Each cursor is set from the newest matching `inbox.received` timestamp.
            - Rebuilding returns `{"from_log_lines": n, "ids_found": m}` for the `inbox.rebuilt` record.

        Raises:
            - nothing
        """
        if self.read_file(): return None
        found, cursors, lines = [], { "answer": None, "dm": None }, 0
        for record in read_records():
            lines += 1
            if record[ "kind" ] == "inbox.written":
                found.append( record[ "data" ][ "notification_id" ] )
            elif record[ "kind" ] == "inbox.received" and record[ "data" ][ "kind" ] in cursors and cursors[ record[ "data" ][ "kind" ] ] is None:
                cursors[ record[ "data" ][ "kind" ] ] = record[ "timestamp" ]
            if len( found ) >= LEDGER_CAPACITY: break
        self.acknowledged   = list( reversed( found ) )
        self.answers_cursor = cursors[ "answer" ]
        self.dm_cursor      = cursors[ "dm" ]
        self.save()
        return { "from_log_lines": lines, "ids_found": len( found ) }

    def read_file( self ):
        """
        Load ledger fields from disk if the file matches the expected JSON shape.

        Ensures:
            - Returns True and updates acknowledged, answers_cursor, and dm_cursor on a valid file.
            - Returns False and leaves all fields unchanged on read, parse, or shape errors.

        Raises:
            - nothing
        """
        try:
            with open( self.path, encoding="utf-8" ) as handle: document = json.load( handle )
            acknowledged = document[ "acknowledged" ]
            if not isinstance( acknowledged, list ) or not all( isinstance( item, str ) for item in acknowledged ): return False
            answers_cursor, dm_cursor = document[ "answers_cursor" ], document[ "dm_cursor" ]
        except ( OSError, ValueError, KeyError, TypeError ):
            return False
        self.acknowledged   = acknowledged
        self.answers_cursor = answers_cursor
        self.dm_cursor      = dm_cursor
        return True


class Inbox:
    """
    One persona's inbox, managing an in-memory message queue, ledger, and inbox records.
    """

    def __init__( self, persona_id, ledger, write_record, zone, clock=time, expand_skill=None ):
        """
        Initialize the inbox with persona state, logging, timezone, and an empty queue.

        Requires:
            - ledger is a loaded Ledger
            - zone is the application's ZoneInfo; envelope clock heads are written in this zone
            - write_record( kind, data, turn_id=None ) writes one record to the persona's session log
            - clock provides a time() method
            - expand_skill is None or a function of a body for installed skills

        Ensures:
            - All dependencies are stored on the instance and queue is initialized as empty

        Raises:
            - nothing
        """
        self.persona_id   = persona_id
        self.ledger       = ledger
        self.write_record = write_record
        self.zone         = zone
        self.clock        = clock
        self.expand_skill = expand_skill
        self.queue        = []

    def receive( self, message, via ):
        """
        Record and queue an inbound message, dropping duplicates.

        Requires:
            - message is an InboundMessage for this persona.
            - via is `live` or `pull`.

        Ensures:
            - If the notification ID is seen or queued, writes `inbox.duplicate` with `notification_id` and `via`, and returns False.
            - Otherwise writes `inbox.received`, queues the message in arrival order, and returns True.
            - Urgent messages are queued ahead of non-urgent ones and behind earlier urgent ones.

        Raises:
            - nothing
        """
        if self.ledger.has_seen( message.notification_id ) or any( queued.notification_id == message.notification_id for queued in self.queue ):
            self.write_record( "inbox.duplicate", { "notification_id": message.notification_id, "via": via } )
            return False
        routing = { key: value for key, value in ( message.raw or {} ).items() if key in ( "actor", "disposition" ) }      # never the text
        self.write_record( "inbox.received", { "notification_id": message.notification_id, "kind": message.kind, "channel": message.channel,
                                               "sender": get_sender_of( message ), "urgent": message.urgent, "raw": routing } )
        position = 0
        if message.urgent:
            while position < len( self.queue ) and self.queue[ position ].urgent: position += 1
        else:
            position = len( self.queue )
        self.queue.insert( position, message )
        return True

    def take_envelope( self, interrupted_tool=None, rider=None, only=None ):
        """
        Drain the queue and render all queued messages into a single envelope.

        After writing the envelope to stdin, the caller calls `acknowledge( messages, turn_id, rider )`. If the write fails, the caller calls `requeue( messages )`.

        Requires:
            - interrupted_tool is None (no interrupt), `NO_TOOL` (interrupted with no tool call open) or the name of the cut tool call; rider is None or a mapping with optional `prepend` and `append`
            - only is None, or one queued message to be rendered alone

        Ensures:
            - returns None when the queue is empty
            - otherwise empties the queue and returns `( envelope, messages )`
            - with `only`, takes that message alone and leaves the others queued in their order
            - `envelope` is the drained queue merged by `render_envelope`

        Raises:
            - nothing
        """
        if not self.queue: return None
        if only is None: messages, self.queue = self.queue, []
        else:            messages, self.queue = [ only ], [ queued for queued in self.queue if queued is not only ]
        return render_envelope( messages, zone=self.zone, interrupted_tool=interrupted_tool, rider=rider, now=self.clock.time(), expand_skill=self.expand_skill ), messages

    def requeue( self, messages ):
        """
        Prepend messages to the head of the queue in their original order.

        Preserves message order so a failed write loses nothing.

        Requires:
            - messages are the InboundMessage a failed write took off the queue

        Ensures:
            - Messages are at the head of the queue in their given order.

        Raises:
            - nothing
        """
        self.queue = list( messages ) + self.queue

    def discard( self, notification_id ):
        """
        Take one queued message off the queue, unwritten and unacknowledged.

        A message recorded as `inbox.undelivered` after it was queued is taken off. It is then not also delivered later, as
        the inbox envelope spec's amendment for row 277 rules.

        Requires:
            - notification_id is a string

        Ensures:
            - returns True when a message with `notification_id` was queued, and it no longer is
            - returns False when none was queued
            - the ledger and the log are not touched; the other messages keep their order

        Raises:
            - nothing
        """
        kept = [ message for message in self.queue if message.notification_id != notification_id ]
        found, self.queue = len( kept ) != len( self.queue ), kept
        return found

    def acknowledge( self, messages, turn_id, rider=None ):
        """
        Record acknowledged messages in the ledger and write inbox records to the log.

        Requires:
            - the envelope holding `messages` has been written to the engine's stdin

        Ensures:
            - the ledger holds the message IDs and the ledger file is written
            - an `inbox.written` record with `notification_id` and `turn_id` is written for each message in order
            - when a rider modified the envelope, an `inbox.rider` record is written with persona, turn, char counts, and version
            - returns the `write_record` results for each `inbox.written` so the caller can wait for log sync before sending the receipt

        Raises:
            - nothing
        """
        self.ledger.acknowledge( messages )
        written = [ self.write_record( "inbox.written", { "notification_id": message.notification_id, "turn_id": turn_id }, turn_id ) for message in messages ]
        if rider and ( rider.get( "prepend" ) or rider.get( "append" ) ):
            self.write_record( "inbox.rider", { "persona_id": self.persona_id, "turn_id": turn_id,
                                                "prepend_chars": len( rider.get( "prepend" ) or "" ),
                                                "append_chars": len( rider.get( "append" ) or "" ),
                                                "rider_version": rider.get( "rider_version" ) }, turn_id )
        return written

    def catch_up( self, fetch_answers, fetch_direct_messages ):
        """
        Pull owed answers and direct messages for this persona on socket connect.

        Requires:
            - `fetch_answers(since)` returns owed `InboundMessage` items after the answers cursor, or all if `since` is `None`.
            - `fetch_direct_messages(since)` returns direct messages newer than the direct-message cursor.
            - Called on every connect of the persona's socket, including the first.

        Ensures:
            - All owed answers for this persona are received with `via="pull"`, including on the first run.
            - If no direct-message cursor exists, it is seeded to now without calling `fetch_direct_messages`.
            - Otherwise, direct messages for this persona are received with `via="pull"`.
            - Ledger deduplication applies to both streams, and the count of queued messages is returned.

        Raises:
            - nothing
        """
        queued = 0
        for message in fetch_answers( self.ledger.answers_cursor ):
            if message.persona_id == self.persona_id and self.receive( message, "pull" ): queued += 1
        if self.ledger.dm_cursor is None:
            self.ledger.seed_dm_cursor()
            return queued
        for message in fetch_direct_messages( self.ledger.dm_cursor ):
            if message.persona_id == self.persona_id and self.receive( message, "pull" ): queued += 1
        return queued

    def rebuild_ledger( self, read_records ):
        """
        Load the ledger and record a rebuild event when rebuilt.

        Requires:
            - read_records is a callable returning the log's records

        Ensures:
            - The ledger is loaded.
            - A rebuild writes `inbox.rebuilt { from_log_lines, ids_found }`.
            - Returns True when the ledger rebuilt, or False otherwise.

        Raises:
            - nothing
        """
        report = self.ledger.load( read_records )
        if report is not None: self.write_record( "inbox.rebuilt", report )
        return report is not None
