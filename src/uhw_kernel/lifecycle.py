"""
Kernel lifecycle primitives for restarts, shutdowns, and crash handling.

Provides the systemd descriptor store so engines outlive restarts, along with reattach planning and the plain stop's budget. Also includes the crash guard, crash block, and pure memento verification. The job table is in `jobs.py`. Clocks and sockets are injectable, and nothing here touches a real engine. Times are aware datetimes, made through `kernel_clock`. Uses the standard library, the kernel's clock module, the inbox's `sanitize` and `memento_files`.
"""
import array
import os
import re
import socket
from dataclasses import dataclass, field
from datetime import timedelta

from uhw_kernel import kernel_clock
from uhw_kernel.inbox import sanitize
from uhw_kernel.memento_files import list_memento_files

EXIT_CONFIGURATION_REFUSED = 78        # RestartPreventExitStatus=78 in the unit
UNIT_STOP_LIMIT_SECONDS    = 230       # the unit template's TimeoutStopSec
STOP_CARD_SECONDS          = 10        # the longest a plain stop waits for its cards to be posted (row 277, ruling 2)
STOP_MARGIN_SECONDS        = 10        # what a plain stop keeps for the flush and the exit

PROVISIONING   = "provisioning"
DISMISSING     = "dismissing"
RESPINNING     = "respinning"
IDLE           = "idle"
CLOSED         = "closed"
PASSAGE_STATES = ( PROVISIONING, DISMISSING, RESPINNING )     # the states a living kernel never leaves a row in (decision 28)
SPAWN_REASON   = "engine_refused"                              # one of the closed set of eight (the control API contract spec, amendment of 2026-12-17)
SPAWN_DETAIL   = "kernel stopped during the spawn"
DISMISSED      = "dismissed"
SETTLED_KIND   = "registry.row_settled"                        # one record for each row a start settles, in the kernel's log
STOPPED_WORD   = "killed"                                      # how a living engine of a settled row is ended: never drained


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
        """
        Requires:
            - name is a descriptor name; descriptors is a list of open file descriptors

        Ensures:
            - `FDSTORE=1` with the name and the descriptors is sent.

        Raises:
            - OSError when the socket operation fails
        """
        return self.sender( f"FDSTORE=1\nFDNAME={name}\n", list( descriptors ) )

    def remove( self, name ):
        """
        Requires:
            - name is a descriptor name already pushed

        Ensures:
            - `FDSTOREREMOVE=1` with the name is sent.

        Raises:
            - OSError when the socket operation fails
        """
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

        Requires:
            - text is the datagram's text; descriptors is a list of open file descriptors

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

    Requires:
        - persona_id is a non-empty string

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

    Raises:
        - nothing
    """
    plan, used = {}, set()
    for row in rows:
        if row.state == "closed": continue
        names = build_descriptor_names( row.persona_id )
        have  = all( name in inherited for name in names )
        if is_engine_living( row.process_id, row.process_id is not None and alive( row.process_id ), have ):
            plan[ row.persona_id ] = "reattach"
            used.update( names )
        else:
            plan[ row.persona_id ] = "resume_pending"
    stray = [ descriptor for name, descriptor in inherited.items() if name not in used ]
    return plan, stray


def find_names_to_release( inherited_names, reattached_names ):
    """
    Name the descriptors a start takes out of the descriptor store (row 284, question 4).

    Requires:
        - inherited_names are the names the store handed back; reattached_names are those a reattached row uses

    Ensures:
        - returns, in name order, every inherited name no reattached row uses: each is closed and removed by name,
          a settled row's killed engine among them

    Raises:
        - nothing
    """
    return sorted( set( inherited_names ) - set( reattached_names ) )


def is_engine_living( process_id, process_exists, pipes_handed_back ):
    """
    Whether a row names an engine the start may take back or kill.

    The reattach plan's one test of a living engine, used again by the settling of rows in passage.

    Requires:
        - process_id is the row's, or None; process_exists says whether a process of that number exists now
        - pipes_handed_back says whether all three of the row's descriptors came back from the descriptor store

    Ensures:
        - True only when the row names a process, that process exists, and its three pipes were handed back
        - a process number alone is never living: after a reboot it may be any process (row 263, detail 2)

    Raises:
        - nothing
    """
    return process_id is not None and bool( process_exists ) and bool( pipes_handed_back )


def build_failed_spawn_fields( now, reason, detail=None ):
    """
    Return the fields that close a row as a failed spawn.

    Written by the spawn's own fault and by a start that finds the row `provisioning`, so the two are one shape.

    Requires:
        - now is the kernel clock's time in epoch seconds; reason is one of the closed set of eight spawn reasons; detail is text or None

    Ensures:
        - returns the row's fields: `closed`, `closed_at` now, `closed_reason` "spawn failed: <reason>", no process, and `spawn`
          `{ status: failed, reason }` with `detail` only when one is given

    Raises:
        - nothing
    """
    return { "state": CLOSED, "closed_at": now, "closed_reason": f"spawn failed: {reason}", "process_id": None,
             "spawn": { "status": "failed", "reason": reason, **( { "detail": detail } if detail else {} ) } }


def build_dismissed_fields( now, stopped ):
    """
    Return the fields that close a row as dismissed.

    Written by a dismissal and by a start that finds the row `dismissing`, so the two are one shape.

    Requires:
        - now is the kernel clock's time in epoch seconds; stopped is the word for how the engine was ended, or None for no engine

    Ensures:
        - returns the row's fields: `closed`, `closed_at` now, `closed_reason` dismissed, no process, `dismiss { status: done, stop }`

    Raises:
        - nothing
    """
    return { "state": CLOSED, "closed_at": now, "closed_reason": DISMISSED, "process_id": None, "dismiss": { "status": "done", "stop": stopped } }


def settle_row_in_passage( state, conversation_id, now, stopped, trial=False ):
    """
    Decide what a start does with one row in a state of passage (decision 28).

    Runs after the descriptor store is read and before the reattach plan is applied.

    Requires:
        - state is the row's state as the registry holds it; conversation_id is the row's, or None
        - now is the kernel clock's time in epoch seconds; stopped is `STOPPED_WORD` for a living engine the start killed, or None
        - trial is True for a vetting trial's row, which a start closes whatever its state is and never resumes

    Ensures:
        - returns None for a row in no state of passage: the start's plan takes it as it always has
        - else returns ( fields, record ): the fields the row is updated with, and the payload of one `registry.row_settled`
          without its `persona_id`
        - `provisioning`: closed as a failed spawn, the reason `engine_refused` with the detail `SPAWN_DETAIL`
        - `dismissing`: closed as dismissed, `dismiss.status` done
        - `respinning`: idle with no process; the conversation is left as found, and the record says whether one was kept
        - every settled row has `process_id` None, so the plan that follows reattaches none of them

    Raises:
        - nothing
    """
    if trial: return build_failed_spawn_fields( now, SPAWN_REASON, SPAWN_DETAIL ), { "found": state, "left": CLOSED, "engine_stopped": stopped }
    if state not in PASSAGE_STATES: return None
    if state == PROVISIONING: return build_failed_spawn_fields( now, SPAWN_REASON, SPAWN_DETAIL ), { "found": state, "left": CLOSED, "engine_stopped": stopped }
    if state == DISMISSING:   return build_dismissed_fields( now, stopped ), { "found": state, "left": CLOSED, "engine_stopped": stopped }
    return { "state": IDLE, "process_id": None }, { "found": state, "left": IDLE, "engine_stopped": stopped, "conversation_kept": conversation_id is not None }


def discard_partial_line( buffer ):
    """
    After a reattach the pipe may sit mid-line: drop through the first newline.

    Requires:
        - buffer is bytes

    Ensures:
        - returns ( discarded_bytes, remainder ); a buffer with no newline is discarded whole

    Raises:
        - nothing
    """
    cut = buffer.find( b"\n" )
    if cut < 0: return len( buffer ), b""
    return cut + 1, buffer[ cut + 1: ]


def get_stop_budget_seconds( drain_seconds, grace_seconds ):
    """
    Return the seconds a plain stop may take.

    Requires:
        - drain_seconds is `kernel stop drain seconds`; grace_seconds is `kernel stop grace seconds`

    Ensures:
        - returns the drain, twice the grace, the card's wait and the margin, added together

    Raises:
        - nothing
    """
    return drain_seconds + 2 * grace_seconds + STOP_CARD_SECONDS + STOP_MARGIN_SECONDS


def check_stop_budget( drain_seconds, grace_seconds ):
    """
    Refuse settings under which a plain stop could outlast the unit's `TimeoutStopSec`.

    Requires:
        - drain_seconds is `kernel stop drain seconds`; grace_seconds is `kernel stop grace seconds`

    Ensures:
        - returns None when `get_stop_budget_seconds` is at most UNIT_STOP_LIMIT_SECONDS

    Raises:
        - ValueError, naming both settings and the sum, for the start to refuse on (exit code 78)
    """
    budget = get_stop_budget_seconds( drain_seconds, grace_seconds )
    if budget > UNIT_STOP_LIMIT_SECONDS:
        raise ValueError(
            f"kernel stop drain seconds ({drain_seconds}) plus twice kernel stop grace seconds ({grace_seconds}) "
            f"plus {STOP_CARD_SECONDS + STOP_MARGIN_SECONDS} is {budget}, more than the unit's {UNIT_STOP_LIMIT_SECONDS}"
        )


def get_stop_card_wait_seconds( elapsed_seconds ):
    """
    Return how long the stop may wait for its cards to be posted.

    Requires:
        - elapsed_seconds is the time since the stop began, on `time.monotonic()`

    Ensures:
        - returns at most STOP_CARD_SECONDS, never less than 0, and never past the unit's limit less the margin

    Raises:
        - nothing
    """
    left = UNIT_STOP_LIMIT_SECONDS - STOP_MARGIN_SECONDS - elapsed_seconds
    return max( 0, min( STOP_CARD_SECONDS, left ) )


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

        Requires:
            - persona_id is a string; now is an aware datetime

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
        """
        Requires:
            - persona_id is a string

        Ensures:
            - the persona's crashes are forgotten (a re-spin or a dismissal resets the guard).

        Raises:
            - nothing
        """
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

    Raises:
        - nothing
    """
    head = f"[kernel {now.strftime( '%H:%M:%S' )} crashed {reason}]"
    body = f"Your previous turn ended without a result at {now.strftime( '%H:%M' )}."
    if interrupted: body += " The message it was answering is repeated below; decide what still needs doing.\n\n" + interrupted
    return head + "\n" + body


def build_kernel_block( now, kind, sentence ):
    """
    Requires:
        - now is an aware datetime; kind is the block's kind word; sentence is its text

    Ensures:
        - `[kernel HH:MM:SS <kind>]`, a newline and the sentence.

    Raises:
        - nothing
    """
    return f"[kernel {now.strftime( '%H:%M:%S' )} {kind}]\n{sentence}"


def describe_age( seconds ):
    """
    Say how old something is, in its largest whole unit.

    Ensures:
        - Returns `<n> second(s)`, `minute(s)`, `hour(s)` or `day(s)`; a negative age is 0 seconds.

    Raises:
        - nothing
    """
    seconds = max( 0, int( seconds ) )
    for size, unit in ( ( 86400, "day" ), ( 3600, "hour" ), ( 60, "minute" ), ( 1, "second" ) ):
        if seconds >= size or size == 1:
            count = seconds // size
            return f"{count} {unit}{'' if count == 1 else 's'}"


def build_first_turn_block( now, persona_id, role, planning_is_prompting_commit, mandates_sha256, session_start, brief, record ):
    """
    Compose the first turn of a fresh conversation.

    Requires:
        - now is an aware datetime; session_start is the session-start skill as expanded.
        - planning_is_prompting_commit, mandates_sha256 and brief are text or None; record is a `MementoRecord` or None.

    Ensures:
        - `[kernel HH:MM:SS first turn]`, the spawn line, the skill, `# Brief` when there is one, and `# Prior context` when there is a record.
        - `spawn=` is `rehydrate` with a record and `cold` without one; a value that is absent reads `none`.
        - `; STALE` follows an age past `MEMENTO_STALE_SECONDS`.
        - The skill, the brief, the record and its stamp's fields hold no line that reads as a header.

    Raises:
        - nothing
    """
    head  = f"[kernel {now.strftime( '%H:%M:%S' )} first turn]"
    line  = ( f"persona={persona_id} role={role} spawn={'cold' if record is None else 'rehydrate'} "
              f"planning_is_prompting={planning_is_prompting_commit or 'none'} mandates={mandates_sha256 or 'none'}" )
    parts = [ head + "\n" + line, sanitize( session_start ) ]
    if brief: parts.append( "# Brief\n" + sanitize( brief ) )
    if record is not None:
        age   = now.timestamp() - record.modified_at
        stale = "; STALE" if age > MEMENTO_STALE_SECONDS else ""
        stamp = { name: " ".join( value.split() ) for name, value in ( ( "persona", record.persona ), ( "persona_id", record.persona_id ),
                                                                                    ( "written_at", record.written_at ), ( "slot", record.slot ) ) }
        heading = f"# Prior context (memento written {stamp[ 'written_at' ]}, {describe_age( age )} ago{stale}; verify before you carry it)"
        comment = "<!-- memento-record: " + " ".join( f"{name}={value}" for name, value in stamp.items() ) + " -->"
        parts.append( "\n".join( ( heading, comment, sanitize( record.content ) ) ) )
    return "\n\n".join( parts )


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


MEMENTO_STAMP         = re.compile( r"\b(?:persona_id|session_id)=([0-9a-f]{8})\b" )   # line 1 of a record; readers accept both keys (persona bootstrap spec, line 86)
MEMENTO_DUE_KIND      = "memento due"
MEMENTO_STALE_SECONDS = 86400   # past this age a record is inlined as STALE (bootstrap spec, Section 6); a constant, not a setting
MEMENTO_ROOT          = os.path.join( ".lupin", "mementos" )   # the mirror's root, below the kernel account's home


def find_memento_mirror_path( home, root=MEMENTO_ROOT ):
    """
    Return the path of the memento mirror's root under a home folder.

    Requires:
        - home is the kernel account's home; root is the mirror's path below it.

    Ensures:
        - The path is `<home>/.lupin/mementos` unless another root is given.

    Raises:
        - nothing
    """
    return os.path.join( home, root )


def read_newest_memento_times( root, zone ):
    """
    Read each persona's newest memento record time from the mirror.

    Every repository's folder under `root` is searched for files stamped `persona_id=<eight hex>` on their first line.
    The older `session_id=` stamp is read too, and each file's modification time is taken (the plan's detail 11).

    Requires:
        - `root` is the memento mirror's root, `~/.lupin/mementos`.
        - `zone` is the application's ZoneInfo.

    Ensures:
        - returns None when `root` itself is not a directory: a check that cannot see the records says so, never "no record"
        - otherwise returns { persona_id: aware datetime in `zone` } of each persona's newest record; a persona with no record is absent
        - a file `memento_files.read_memento_file` does not give, or whose first line carries no stamp, is not a record

    Raises:
        - nothing
    """
    if not os.path.isdir( root ): return None
    newest = {}
    for directory, _, _ in os.walk( os.path.realpath( root ) ):
        for _, data, modified in list_memento_files( directory ):
            found = MEMENTO_STAMP.search( re.split( r"[\r\n]", data.decode( "utf-8", errors="replace" ), maxsplit=1 )[ 0 ] )
            if found is None: continue
            persona_id = found.group( 1 )
            if persona_id not in newest or modified > newest[ persona_id ]: newest[ persona_id ] = modified
    return { persona_id: kernel_clock.get_now( zone, seconds ) for persona_id, seconds in newest.items() }


def build_memento_due_block( now, record ):
    """
    Build the `memento due` block a due persona is sent (kernel lifecycle spec, Section 9).

    Requires:
        - `now` is the job's aware time; `record` is the persona's newest record time (aware) or None when it has none.

    Ensures:
        - returns `[kernel HH:MM:SS memento due]` and the sentence "Write a memento now; your last record is <hours> old."
          with the age in whole hours, floored ("1 hour", "25 hours"), or "Write a memento now; there is no record." when there is none

    Raises:
        - nothing
    """
    if record is None:
        sentence = "Write a memento now; there is no record."
    else:
        hours    = max( 0, int( ( now - record ).total_seconds() // 3600 ) )
        sentence = f"Write a memento now; your last record is {hours} hour{'' if hours == 1 else 's'} old."
    return build_kernel_block( now, MEMENTO_DUE_KIND, sentence )


@dataclass
class MementoVerifyPlan:
    """
    What one run of the memento verify does, decided before anything is written.

    `due` lists the personas sent a `memento due` block. `overdue` lists those whose manager (or Rick) is told.
    `changes` maps a persona to the row fields to write: `due_since` and `due_told_at`, in epoch seconds.
    """
    due     : list = field( default_factory=list )
    overdue : list = field( default_factory=list )
    changes : dict = field( default_factory=dict )


def plan_memento_verify( rows, newest_record_at, max_age_hours, now, cadence ):
    """
    Decide one run of the memento verify.

    The rule is the kernel lifecycle spec's Section 9, with a manager told once a cadence later.

    Requires:
        - `rows` are registry rows; `newest_record_at` is `read_newest_memento_times`' map; `now` is the job's aware time.
        - `cadence` is the job's cadence (`jobs.Daily`), whose `find_next_after( moment )` gives its next run after a moment.

    Ensures:
        - `due` is `find_due_mementos` of the rows, in row order.
        - a due persona with no `due_since` gets `due_since` = now; one already due keeps it.
        - a due persona whose `due_since` is older than one cadence (the job's next run after it is at or before now) and
          whose `due_told_at` is null is `overdue` and gets `due_told_at` = now: told once, however many runs follow.
        - a persona not due that holds either field has both set back to None, so that being due again tells again.
        - closed rows are left alone.

    Raises:
        - nothing
    """
    plan, stamp = MementoVerifyPlan(), now.timestamp()
    plan.due    = find_due_mementos( rows, newest_record_at, max_age_hours )
    due         = set( plan.due )
    for row in rows:
        if row.state == "closed": continue
        if row.persona_id in due:
            if row.due_since is None:
                plan.changes[ row.persona_id ] = { "due_since": stamp }
            elif row.due_told_at is None and cadence.find_next_after( kernel_clock.get_now( now.tzinfo, row.due_since ) ) <= now:
                plan.overdue.append( row.persona_id )
                plan.changes[ row.persona_id ] = { "due_told_at": stamp }
        elif row.due_since is not None or row.due_told_at is not None:
            plan.changes[ row.persona_id ] = { "due_since": None, "due_told_at": None }
    return plan


def decide_stop_outcome( busy_at_the_end_of_the_drain, needed_the_kill_signal ):
    """
    Decide one persona's outcome at a plain stop and its row's mark (row 291).

    Requires:
        - busy_at_the_end_of_the_drain says whether the engine was still in a turn when the drain's time ran out
        - needed_the_kill_signal says whether the engine was ended by SIGKILL

    Ensures:
        - returns ( outcome, stopped_in_turn )
        - outcome is `killed` when the kill signal was needed, else `cut` when the turn was cut, else `drained`
        - stopped_in_turn is True exactly when the turn was cut, whether or not the engine then had to be killed

    Raises:
        - nothing
    """
    outcome = "killed" if needed_the_kill_signal else "cut" if busy_at_the_end_of_the_drain else "drained"
    return outcome, bool( busy_at_the_end_of_the_drain )


def count_expected_voice_results( result_frames, interrupted_frames, refused_launch_frames ):
    """
    Count the `voice.result` records a log folder must hold for Voice-5 (row 282).

    Requires:
        - result_frames is every result frame in the folder's log
        - interrupted_frames is those of an interrupted turn
        - refused_launch_frames is those of a launch the engine refused: a result frame no opening frame of its launch precedes

    Ensures:
        - returns result_frames less the other two

    Raises:
        - ValueError when the count would be below 0
    """
    expected = result_frames - interrupted_frames - refused_launch_frames
    if expected < 0: raise ValueError( "more frames left out than result frames read" )
    return expected
