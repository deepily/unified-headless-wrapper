"""
Kernel lifecycle primitives for restarts, shutdowns, and crash handling.

Provides the systemd descriptor store so engines outlive restarts, along with reattach planning and stop sequencing. Also includes the crash guard, crash block, and pure memento verification. The job table is in `jobs.py`. Clocks and sockets are injectable, and nothing here touches a real engine. Times are aware datetimes, made through `kernel_clock`. Uses the standard library and the kernel's clock module.
"""
import array
import os
import socket
from dataclasses import dataclass, field
from datetime import timedelta

from uhw_kernel import kernel_clock

EXIT_CONFIGURATION_REFUSED = 78        # RestartPreventExitStatus=78 in the unit


class DescriptorStore:
    """Park and recover engine pipes with systemd's per-service descriptor store.

    `push( name, descriptors )` and `remove( name )` speak to $NOTIFY_SOCKET; `read_inherited()` reads LISTEN_FDS / LISTEN_FDNAMES
    at start. `sender( text, descriptors )` is injectable for tests.
    """

    def __init__( self, environment=None, sender=None ):
        """
        Initialize the lifecycle notifier with an environment and a notification sender.

        Requires:
            - environment is a dictionary of variables, or None for the process's own.
            - sender is a function(text, descriptors), or None for the datagram to $NOTIFY_SOCKET.

        Ensures:
            - self.environment is set to environment, or os.environ when environment is None.
            - self.sender is set to sender, or self.send_notification when sender is None.

        Raises:
            - nothing
        """
        self.environment = os.environ if environment is None else environment
        self.sender      = self.send_notification if sender is None else sender

    def push( self, name, descriptors ):
        """Ensures: `FDSTORE=1` with the name and the descriptors is sent."""
        return self.sender( f"FDSTORE=1\nFDNAME={name}\n", list( descriptors ) )

    def remove( self, name ):
        """Ensures: `FDSTOREREMOVE=1` with the name is sent."""
        return self.sender( f"FDSTOREREMOVE=1\nFDNAME={name}\n", [] )

    def read_inherited( self ):
        """
        Return file descriptors inherited from systemd as a name-to-descriptor map.

        Ensures:
            - Returns `{}` when `LISTEN_PID` does not match the current process ID.
            - Maps each name from `LISTEN_FDNAMES` or `fd<n>` to its inherited descriptor, numbered from 3.

        Raises:
            - ValueError when `LISTEN_FDS` is not an integer.
        """
        if str( os.getpid() ) != self.environment.get( "LISTEN_PID", "" ): return {}
        count = int( self.environment.get( "LISTEN_FDS", "0" ) or 0 )
        names = self.environment.get( "LISTEN_FDNAMES", "" ).split( ":" ) if count else []
        return { names[ index ] if index < len( names ) else f"fd{3 + index}": 3 + index for index in range( count ) }

    def send_notification( self, text, descriptors ):
        """
        Send a notification datagram to the NOTIFY_SOCKET Unix socket.

        A leading `@` in the socket path selects an abstract Unix socket.

        Ensures:
            - returns True after sending `text` with `descriptors` as SCM_RIGHTS ancillary data
            - returns False when NOTIFY_SOCKET is unset or empty

        Raises:
            - OSError when the socket operation fails
        """
        path = self.environment.get( "NOTIFY_SOCKET" )
        if not path: return False
        if path.startswith( "@" ): path = "\0" + path[ 1: ]
        with socket.socket( socket.AF_UNIX, socket.SOCK_DGRAM ) as connection:
            ancillary = [ ( socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array( "i", descriptors ) ) ] if descriptors else []
            connection.sendmsg( [ text.encode() ], ancillary, 0, path )
        return True


def build_descriptor_names( persona_id ):
    """
    Return the three descriptor names a persona's pipes are parked under.

    Ensures:
        - returns `persona-<id>-in`, `persona-<id>-out`, and `persona-<id>-err` in that order.

    Raises:
        - nothing
    """
    return [ f"persona-{persona_id}-{end}" for end in ( "in", "out", "err" ) ]


def plan_reattach( rows, inherited, alive ):
    """
    Decide, per non-closed row, `reattach` or `resume_pending`.

    Requires:
        - rows are registry rows (`PersonaRow`, read by attribute: `persona_id`, `state`, `process_id`)
        - inherited is { name: descriptor }; alive( process_id ) says whether the process exists

    Ensures:
        - a row reattaches when it names a live process and all three of its descriptors came back; every other non-closed row
          resumes lazily; returns ( plan, stray ) where stray lists the descriptors no reattached row uses, to be closed
    """
    plan, used = {}, set()
    for row in rows:
        if row.state == "closed": continue
        names = build_descriptor_names( row.persona_id )
        have  = all( name in inherited for name in names )
        if row.process_id and alive( row.process_id ) and have:
            plan[ row.persona_id ] = "reattach"
            used.update( names )
        else:
            plan[ row.persona_id ] = "resume_pending"
    stray = [ descriptor for name, descriptor in inherited.items() if name not in used ]
    return plan, stray


def discard_partial_line( buffer ):
    """
    After a reattach the pipe may sit mid-line: drop through the first newline.

    Requires:
        - buffer is bytes
    Ensures:
        - returns ( discarded_bytes, remainder ); a buffer with no newline is discarded whole
    """
    cut = buffer.find( b"\n" )
    if cut < 0: return len( buffer ), b""
    return cut + 1, buffer[ cut + 1: ]


@dataclass
class StopSequence:
    """
    Pure state machine that sequences SIGTERM shutdown for persona engines.

    Idle engines close at once, while busy engines drain up to a bound before grace and kill steps. Callers drive transitions through `begin`, `handle_result`, `handle_exit`, and `list_due_actions`.
    """
    drain_seconds : int
    grace_seconds : int
    deadline      : dict = field( default_factory=dict )    # persona_id -> ( phase, when )
    outcome       : dict = field( default_factory=dict )    # persona_id -> drained | cut | killed

    def begin( self, rows, now ):
        """
        Set drain or close deadlines for running personas and return immediate closes.

        Requires:
            - `rows` contains running `PersonaRow` objects with `persona_id` and `state` attributes.

        Ensures:
            - Each `busy` row gets a drain deadline in `self.deadline` after `drain_seconds`.
            - Any other row gets a close deadline after `grace_seconds` and a `("close", persona_id)` entry in the returned list.

        Raises:
            - nothing
        """
        actions = []
        for row in rows:
            persona_id = row.persona_id
            if row.state == "busy":
                self.deadline[ persona_id ] = ( "drain", now + timedelta( seconds=self.drain_seconds ) )
            else:
                actions.append( ( "close", persona_id ) )
                self.deadline[ persona_id ] = ( "close", now + timedelta( seconds=self.grace_seconds ) )
        return actions

    def handle_result( self, persona_id, now ):
        """
        Handle a persona result frame and move a draining persona to close.

        Ensures:
            - For a draining persona, sets outcome to `drained` and starts the close grace deadline.
            - Returns `[("close", persona_id)]` when draining, or an empty list otherwise.
            - Leaves state unchanged for any persona not in the `drain` phase.

        Raises:
            - nothing
        """
        phase, _ = self.deadline.get( persona_id, ( None, None ) )
        if phase == "drain":
            self.outcome[ persona_id ] = "drained"
            self.deadline[ persona_id ] = ( "close", now + timedelta( seconds=self.grace_seconds ) )
            return [ ( "close", persona_id ) ]
        return []

    def handle_exit( self, persona_id ):
        """
        Clear a persona's deadline and default its outcome to `drained`.

        Ensures:
            - The persona's deadline is dropped if present.
            - The persona's outcome is set to `drained` unless already set.

        Raises:
            - nothing
        """
        self.deadline.pop( persona_id, None )
        self.outcome.setdefault( persona_id, "drained" )

    def list_due_actions( self, now ):
        """
        Advance passed deadlines by one phase and return the due (verb, persona_id) actions.

        Ensures:
            - each passed `drain` deadline emits `close`, sets outcome `cut`, and schedules `close`
            - each passed `close` deadline emits `term` and schedules `term`
            - each passed `term` deadline emits `kill`, sets outcome `killed`, and removes the deadline
            - returns a list of `( verb, persona_id )` tuples for all advanced deadlines

        Raises:
            - nothing
        """
        actions = []
        for persona_id, ( phase, when ) in list( self.deadline.items() ):
            if now < when: continue
            if phase == "drain":
                self.outcome[ persona_id ] = "cut"
                actions.append( ( "close", persona_id ) )
                self.deadline[ persona_id ] = ( "close", now + timedelta( seconds=self.grace_seconds ) )
            elif phase == "close":
                actions.append( ( "term", persona_id ) )
                self.deadline[ persona_id ] = ( "term", now + timedelta( seconds=self.grace_seconds ) )
            elif phase == "term":
                self.outcome[ persona_id ] = "killed"
                actions.append( ( "kill", persona_id ) )
                del self.deadline[ persona_id ]
        return actions

    def is_finished( self ):
        """Ensures: True when no persona has a deadline left."""
        return not self.deadline

    def summarize( self ):
        """Ensures: { drained, cut, killed } counts, the payload of `kernel.stopped`."""
        return { kind: sum( 1 for value in self.outcome.values() if value == kind ) for kind in ( "drained", "cut", "killed" ) }


class CrashGuard:
    """`kernel crash loop count` crashes within `kernel crash loop minutes` is a loop."""

    def __init__( self, count, minutes ):
        """
        Initialize the count, time window, and empty sightings table.

        Requires:
            - count and minutes are whole numbers of at least 1 with no defaults.

        Ensures:
            - self.count is set to count.
            - self.window is a timedelta of minutes.
            - self.sightings is an empty dict.

        Raises:
            - nothing
        """
        self.count     = count
        self.window    = timedelta( minutes=minutes )
        self.sightings = {}

    def record( self, persona_id, now ):
        """
        Record a crash for a persona and report whether the crash threshold is met.

        Ensures:
            - The crash at `now` is recorded for `persona_id` and older sightings outside `self.window` are dropped.
            - Returns True when at least `self.count` crashes for this persona lie within the window ending at `now`.

        Raises:
            - nothing
        """
        hits = [ seen for seen in self.sightings.get( persona_id, [] ) if now - seen < self.window ] + [ now ]
        self.sightings[ persona_id ] = hits
        return len( hits ) >= self.count

    def clear( self, persona_id ):
        """Ensures: the persona's crashes are forgotten (a re-spin or a dismissal resets the guard)."""
        self.sightings.pop( persona_id, None )


def build_crash_block( now, reason, interrupted=None ):
    """
    The first block of the turn after a crash, in the inbox grammar.

    Requires:
        - now is an aware datetime; reason is one word or phrase for the head; interrupted is the header line and text of the
          message the crash cut, or None
    Ensures:
        - head `[kernel HH:MM:SS crashed <reason>]`, one sentence, and, when there was a message, the second sentence and that
          message repeated; the kernel repeats the text and never re-runs the turn
    """
    head = f"[kernel {now.strftime( '%H:%M:%S' )} crashed {reason}]"
    body = f"Your previous turn ended without a result at {now.strftime( '%H:%M' )}."
    if interrupted: body += " The message it was answering is repeated below; decide what still needs doing.\n\n" + interrupted
    return head + "\n" + body


def build_kernel_block( now, kind, sentence ):
    """Ensures: `[kernel HH:MM:SS <kind>]`, a newline and the sentence."""
    return f"[kernel {now.strftime( '%H:%M:%S' )} {kind}]\n{sentence}"


def find_due_mementos( rows, newest_record_at, max_age_hours ):
    """
    Return persona IDs whose newest memento record is stale or missing.

    A persona is due when its last turn is more than `max_age_hours` newer than its newest memento record. A persona with turns and no record is also due.

    Requires:
        - `rows` are `PersonaRow` registry rows with `last_turn_at` in epoch seconds (or None before the first turn).
        - Values of `newest_record_at` are timezone-aware datetimes.
        - `max_age_hours` is the setting `kernel memento verify max age hours`.

    Ensures:
        - Returns persona IDs in row order.
        - Closed rows and rows with no `last_turn_at` are never due.

    Raises:
        - nothing
    """
    due, limit = [], timedelta( hours=max_age_hours )
    for row in rows:
        if row.state == "closed" or not row.last_turn_at: continue
        record = newest_record_at.get( row.persona_id )
        if record is None or kernel_clock.get_now( record.tzinfo, row.last_turn_at ) - record > limit: due.append( row.persona_id )
    return due
