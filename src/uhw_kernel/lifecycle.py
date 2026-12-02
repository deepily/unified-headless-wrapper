"""The kernel's own lifecycle (kernel lifecycle spec, Sections 3, 4, 6 and 9; its Section 12 reference module).

The systemd descriptor store that lets engines outlive a restart, the reattach plan, the stop sequence, the crash guard and the
crash block, and the memento verify's pure rule. The job table is in `jobs.py`. Clocks and sockets are injectable; nothing here
touches a real engine. Times are aware datetimes. Standard library only.
"""
import array
import os
import socket
from dataclasses import dataclass, field
from datetime import datetime, timedelta

EXIT_CONFIGURATION_REFUSED = 78        # RestartPreventExitStatus=78 in the unit


class DescriptorStore:
    """Park and recover engine pipes with systemd's per-service descriptor store.

    `push( name, descriptors )` and `remove( name )` speak to $NOTIFY_SOCKET; `read_inherited()` reads LISTEN_FDS / LISTEN_FDNAMES
    at start. `sender( text, descriptors )` is injectable for tests.
    """

    def __init__( self, environment=None, sender=None ):
        """
        Requires:
            - environment is a dictionary of variables, or None for the process's own
            - sender is a function( text, descriptors ), or None for the datagram to $NOTIFY_SOCKET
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
        """Ensures: { name: descriptor } for what systemd handed back (descriptors count from 3), or {} when `LISTEN_PID` is not this process."""
        if str( os.getpid() ) != self.environment.get( "LISTEN_PID", "" ): return {}
        count = int( self.environment.get( "LISTEN_FDS", "0" ) or 0 )
        names = self.environment.get( "LISTEN_FDNAMES", "" ).split( ":" ) if count else []
        return { names[ index ] if index < len( names ) else f"fd{3 + index}": 3 + index for index in range( count ) }

    def send_notification( self, text, descriptors ):
        """Ensures: the text, with the descriptors as SCM_RIGHTS, is sent to $NOTIFY_SOCKET (a leading `@` is an abstract socket); False when it is unset."""
        path = self.environment.get( "NOTIFY_SOCKET" )
        if not path: return False
        if path.startswith( "@" ): path = "\0" + path[ 1: ]
        with socket.socket( socket.AF_UNIX, socket.SOCK_DGRAM ) as connection:
            ancillary = [ ( socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array( "i", descriptors ) ) ] if descriptors else []
            connection.sendmsg( [ text.encode() ], ancillary, 0, path )
        return True


def build_descriptor_names( persona_id ):
    """Ensures: the three names a persona's pipes are parked under: `persona-<id>-in`, `-out`, `-err`."""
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
    """SIGTERM handling: idle engines closed at once, busy ones drained to a bound, then grace, then kill.
    Driven by `begin`, `handle_result`, `handle_exit` and `list_due_actions`; pure."""
    drain_seconds : int
    grace_seconds : int
    deadline      : dict = field( default_factory=dict )    # persona_id -> ( phase, when )
    outcome       : dict = field( default_factory=dict )    # persona_id -> drained | cut | killed

    def begin( self, rows, now ):
        """
        Requires:
            - rows are the running personas' rows (`PersonaRow`), read by attribute: `persona_id` and `state`

        Ensures:
            - a `busy` row gets a drain deadline; any other row is closed at once (returned as `( "close", persona_id )`)
              with a grace deadline to the next step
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
        """Ensures: a draining persona's result frame makes its outcome `drained`, closes it and starts its grace; any other persona's changes nothing."""
        phase, _ = self.deadline.get( persona_id, ( None, None ) )
        if phase == "drain":
            self.outcome[ persona_id ] = "drained"
            self.deadline[ persona_id ] = ( "close", now + timedelta( seconds=self.grace_seconds ) )
            return [ ( "close", persona_id ) ]
        return []

    def handle_exit( self, persona_id ):
        """Ensures: the persona's deadline is dropped; it counts as `drained` unless an outcome is already set."""
        self.deadline.pop( persona_id, None )
        self.outcome.setdefault( persona_id, "drained" )

    def list_due_actions( self, now ):
        """
        Ensures:
            - each deadline that has passed advances one step: drain -> `close` (outcome `cut`), close -> `term`,
              term -> `kill` (outcome `killed`, deadline removed); returns the actions as ( verb, persona_id )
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
        Requires:
            - count and minutes are whole numbers of at least 1 (the settings' bounds); there is no default here
        """
        self.count     = count
        self.window    = timedelta( minutes=minutes )
        self.sightings = {}

    def record( self, persona_id, now ):
        """Ensures: the crash is noted; returns True when `count` crashes of this persona lie within the window ending at `now`."""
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
    Personas whose last turn is more than `max_age_hours` newer than their newest memento record (or who have turns and no record).

    Requires:
        - rows are registry rows (`PersonaRow`); `last_turn_at` is epoch seconds (None before the first turn) and the values of newest_record_at are aware datetimes
        - max_age_hours is the setting `kernel memento verify max age hours`
    Ensures:
        - returns persona ids in row order; a closed row, or one with no `last_turn_at`, is never due
    """
    due, limit = [], timedelta( hours=max_age_hours )
    for row in rows:
        if row.state == "closed" or not row.last_turn_at: continue
        record = newest_record_at.get( row.persona_id )
        if record is None or datetime.fromtimestamp( row.last_turn_at, record.tzinfo ) - record > limit: due.append( row.persona_id )
    return due
