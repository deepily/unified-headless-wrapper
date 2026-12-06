"""The inbox: the merged-turn envelope, the delivery ledger and the pull catch-up (inbox envelope spec, D52; Sections 3 to 5).

Three parts, none of which touches a socket or an engine:

- the grammar: `build_header`, `sanitize`, `render_envelope` turn queued `InboundMessage`s into one plain-text envelope;
- the ledger: `Ledger` is `inbox.json`, the ids already written to an engine's stdin, capped at 500, written atomically;
- the inbox: `Inbox` holds the memory-only queue of one persona, drops what the ledger has seen, and runs the catch-up
  pull through fetchers the caller hands it.

Acknowledgement order (Section 5) is the session's: `stdin.write( envelope )`, then `Inbox.acknowledge`, then the receipt.
Records go through `write_record( kind, data, turn_id=None )`, which the session binds to its `SessionLog.append`.

Standard library only. Reference code of Section 3.7 is copied and renamed; the renames are listed in `BUILD.md`.
"""
import json
import os
import re
import time
from datetime import datetime

from uhw_kernel.kernel_clock import format_time, read_seconds

LEDGER_CAPACITY = 500
KINDS           = ( "voice", "dm", "answer", "kernel", "broadcast" )
# A line that would parse as a header (Section 3.1, "body": lines that would parse as a header are indented). Section 3.3
# rule 5 lists voice, dm, answer, kernel and inbox; `broadcast` is a kind of the grammar (D61) and is added here.
HEADER_PATTERN  = re.compile( r"^\[(voice|dm|answer|kernel|broadcast|inbox)\b" )
COUNT_LINE      = "[inbox: {count} messages, oldest first. They are separate messages, not one conversation.]"
INTERRUPT_BODY  = "Your previous turn was interrupted during the tool call `{tool}` by the urgent message below."
TIME_ONLY       = "%H:%M:%S"
DATE_AND_TIME   = "%Y-%m-%d %H:%M:%S"


def sanitize( body ):
    """
    Requires:
        - body is a string

    Ensures:
        - every line that would parse as a header is prefixed with one space; nothing is cut (Section 3.3, rule 5)
    """
    return "\n".join( ( " " + line ) if HEADER_PATTERN.match( line ) else line for line in body.splitlines() )


def is_same_day( first_seconds, second_seconds, zone ):
    """Requires: zone is the application's ZoneInfo (`app timezone`). Ensures: True when both instants fall on the same date there."""
    return datetime.fromtimestamp( first_seconds, zone ).date() == datetime.fromtimestamp( second_seconds, zone ).date()


def format_clock( seconds, zone, with_date ):
    """Requires: zone is the application's ZoneInfo. Ensures: the wall clock there, `HH:MM:SS`, or with its date when with_date."""
    return datetime.fromtimestamp( seconds, zone ).strftime( DATE_AND_TIME if with_date else TIME_ONLY )


def format_cursor( seconds, zone ):
    """Requires: zone is the application's ZoneInfo. Ensures: the ledger's cursor form, that zone's time with its offset, to the second (`2026-11-06T13:03:05-05:00`)."""
    return format_time( seconds, zone )


def parse_cursor( text, zone ):
    """Requires: zone is the application's ZoneInfo. Ensures: seconds since the epoch for a cursor in any ISO 8601 form; with no offset it is local time in that zone; a `Z` is read as UTC."""
    return read_seconds( text, zone )


def build_header( message, now, zone ):
    """
    Requires:
        - message.kind is one of KINDS; its attribute for that kind is set (a dm has a sender, message id and thread id)
        - `now` is seconds since the epoch; zone is the application's ZoneInfo (`app timezone`, never the host's clock)

    Ensures:
        - returns the block's header line of Section 3.1, time on the application's clock, with the date only when
          the message did not arrive today there
    Raises:
        - ValueError for a kind outside KINDS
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
    Requires:
        - message is an InboundMessage; `expand_skill`, when given, takes a body and returns it with a leading `/skill` expanded

    Ensures:
        - a `kernel` message is a complete block already (its own head, as `build_manager_block` and `build_crash_block`
          write it): it is returned as it stands, neither headed again nor sanitized, because the kernel wrote it
          Its text must therefore be assembled from sanitized parts: any text that did not come from the kernel
          (a repeated message) goes through `build_block` first
        - any other message is its header, a newline and its sanitized body; an answer's body is `Question: …` and `Answer: …`
    """
    if message.kind == "kernel": return message.text
    body = f"Question: {message.question}\nAnswer: {message.text}" if message.kind == "answer" else message.text
    if expand_skill is not None: body = expand_skill( body )
    return build_header( message, now, zone ) + "\n" + sanitize( body )


def render_envelope( messages, *, zone, interrupted_tool=None, rider=None, now=None, expand_skill=None ):
    """
    Requires:
        - messages is a non-empty list of InboundMessage in arrival order
        - rider is None or a dictionary with optional `prepend` and `append` texts
        - zone is the application's ZoneInfo: every clock head is written on it (the rule is `app timezone`)

    Ensures:
        - one string: rider prepend, the count line when there are two or more blocks (the interrupt block counts),
          the blocks in arrival order, rider append, joined by blank lines (Section 3.1)
        - when `interrupted_tool` is given the first block is the `kernel` interrupt block
    """
    now    = time.time() if now is None else now
    blocks = []
    if interrupted_tool:
        blocks.append( f"[kernel {format_clock( now, zone, False )}] " + INTERRUPT_BODY.format( tool=interrupted_tool ) )
    for message in messages: blocks.append( build_block( message, now, zone, expand_skill ) )
    parts = []
    if rider and rider.get( "prepend" ): parts.append( rider[ "prepend" ] )
    if len( blocks ) >= 2: parts.append( COUNT_LINE.format( count=len( blocks ) ) )
    parts.extend( blocks )
    if rider and rider.get( "append" ): parts.append( rider[ "append" ] )
    return "\n\n".join( parts )


class Ledger:
    """`inbox.json` of one persona (Section 4): the ids written to the engine, newest last, and the two pull cursors."""

    def __init__( self, path, zone, clock=time ):
        """
        Requires:
            - path is the full path of the persona's `inbox.json`
            - zone is the application's ZoneInfo, the zone the cursors are written in
            - clock has `time()`
        """
        self.path           = path
        self.zone           = zone
        self.clock          = clock
        self.acknowledged   = []
        self.answers_cursor = None
        self.dm_cursor      = None

    def has_seen( self, notification_id ):
        """Ensures: True when the id is among the acknowledged."""
        return notification_id in self.acknowledged

    def acknowledge( self, messages ):
        """
        Requires:
            - messages are InboundMessage the engine has been written

        Ensures:
            - their ids are appended oldest first, the oldest dropped past 500 (FIFO); an id already held is not held twice
            - the answers and dm cursors move forward to the newest answer or dm acknowledged, never back
            - the file is rewritten atomically
        """
        for message in messages:
            if message.notification_id not in self.acknowledged: self.acknowledged.append( message.notification_id )
            if message.kind == "answer": self.answers_cursor = self.advance_cursor( self.answers_cursor, message.received_at )
            if message.kind == "dm":     self.dm_cursor      = self.advance_cursor( self.dm_cursor, message.received_at )
        del self.acknowledged[ :max( 0, len( self.acknowledged ) - LEDGER_CAPACITY ) ]
        self.save()

    def advance_cursor( self, cursor, seconds ):
        """Ensures: the later of the cursor and the instant, as a cursor string."""
        if cursor is not None and parse_cursor( cursor, self.zone ) >= int( seconds ): return cursor
        return format_cursor( seconds, self.zone )

    def seed_dm_cursor( self ):
        """Ensures: the dm cursor is now and the file is written (the dm first-run rule: seed the cursor, surface nothing)."""
        self.dm_cursor = format_cursor( self.clock.time(), self.zone )
        self.save()

    def save( self ):
        """Ensures: the file holds the ledger, written to a temporary file in the same folder, synced, then renamed over it."""
        document = { "acknowledged": self.acknowledged, "answers_cursor": self.answers_cursor,
                     "dm_cursor": self.dm_cursor, "updated_at": self.clock.time() }
        os.makedirs( os.path.dirname( self.path ), exist_ok=True )
        temporary = self.path + ".tmp"
        with open( temporary, "w", encoding="utf-8" ) as handle:
            json.dump( document, handle )
            handle.flush()
            os.fsync( handle.fileno() )
        os.replace( temporary, self.path )

    def load( self, read_records ):
        """
        Requires:
            - read_records() returns the persona's session-log records newest first, each a dictionary with `kind`,
              `timestamp` and `data` (an iterator is read only as far as needed); `watch.read_records_newest_first`
              is the reader the kernel binds

        Ensures:
            - a readable file is loaded and None is returned
            - a missing or unparseable file is rebuilt from the log (Section 4 and the log spec's Section 6.3): the
              ids of the newest 500 `inbox.written` records, each cursor from the newest `inbox.received` of its kind;
              the file is written; returns `{ "from_log_lines": n, "ids_found": m }` for the `inbox.rebuilt` record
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
        """Ensures: True and the fields loaded when the file parses into the ledger's shape; otherwise False and no field changed."""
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
    """One persona's inbox: the queue (memory only; Section 4), the ledger, and the records of Section 4."""

    def __init__( self, persona_id, ledger, write_record, zone, clock=time, expand_skill=None ):
        """
        Requires:
            - ledger is a loaded Ledger
            - zone is the application's ZoneInfo (`app timezone`): the envelope's clock heads are written on it
            - write_record( kind, data, turn_id=None ) writes one record to the persona's session log
            - clock has `time()`; expand_skill is None or a function of a body (the installed skills, D41)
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
        Requires:
            - message is an InboundMessage for this persona; via is `live` or `pull`

        Ensures:
            - an id the ledger has seen, or one already queued, is dropped and `inbox.duplicate { notification_id, via }` written; returns False
            - otherwise `inbox.received` is written and the message queued in arrival order, an urgent one ahead of
              every non-urgent one and behind earlier urgent ones (D8); returns True
        """
        if self.ledger.has_seen( message.notification_id ) or any( queued.notification_id == message.notification_id for queued in self.queue ):
            self.write_record( "inbox.duplicate", { "notification_id": message.notification_id, "via": via } )
            return False
        self.write_record( "inbox.received", { "notification_id": message.notification_id, "kind": message.kind,
                                               "channel": message.channel, "urgent": message.urgent, "raw": message.raw } )
        position = 0
        if message.urgent:
            while position < len( self.queue ) and self.queue[ position ].urgent: position += 1
        else:
            position = len( self.queue )
        self.queue.insert( position, message )
        return True

    def take_envelope( self, interrupted_tool=None, rider=None ):
        """
        Ensures:
            - None when the queue is empty
            - otherwise `( envelope, messages )`: the whole queue merged by `render_envelope`, and the queue emptied;
              the caller writes the envelope to stdin and then calls `acknowledge( messages, turn_id, rider )`, or
              `requeue( messages )` when the write failed
        """
        if not self.queue: return None
        messages, self.queue = self.queue, []
        return render_envelope( messages, zone=self.zone, interrupted_tool=interrupted_tool, rider=rider, now=self.clock.time(), expand_skill=self.expand_skill ), messages

    def requeue( self, messages ):
        """Ensures: the messages are back at the head of the queue in their order, so a failed write loses nothing."""
        self.queue = list( messages ) + self.queue

    def acknowledge( self, messages, turn_id, rider=None ):
        """
        Requires:
            - the envelope holding `messages` has been written to the engine's stdin (Section 5: write, then ledger)

        Ensures:
            - the ledger holds their ids and the file is written
            - `inbox.written { notification_id, turn_id }` is written for each, in order, with the turn id
            - when a rider touched the envelope, `inbox.rider { persona_id, turn_id, prepend_chars, append_chars, rider_version }` is written
            - returns what `write_record` returned for each `inbox.written` (a log's futures), so the caller can wait for the log's sync
              before it sends the receipt (the order of Section 5: stdin write, ledger, log sync, receipt)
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
        Requires:
            - fetch_answers( since ) returns the InboundMessage the persona is owed an answer for; `since` is the answers
              cursor, or None on the first run
            - fetch_direct_messages( since ) returns the persona's direct messages newer than the cursor
            - called on every connect of the persona's socket, the first included (Section 5)

        Ensures:
            - answers: everything owed is received with via `pull`, the first run included
            - direct messages: with no cursor yet, the cursor is seeded to now and nothing is surfaced (and the
              fetcher is not called); otherwise those for this persona are received with via `pull`
            - the ledger's dedup applies to both; returns the number of messages queued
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
        """Ensures: the ledger is loaded; a rebuild writes `inbox.rebuilt { from_log_lines, ids_found }`; returns True when it rebuilt."""
        report = self.ledger.load( read_records )
        if report is not None: self.write_record( "inbox.rebuilt", report )
        return report is not None
