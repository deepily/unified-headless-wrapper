"""
Guard for the reconnect test that may restart Lupin's test server.

Uses only the standard library and runs no commands or file reads.
Callers pass in every reading, so tests use fakes and the test VM supplies real readings.

The readings and where the test gets them:
    - Idle check exit code: `python3 -m cosa.rest.venue_idle --port 8000`, run as a
      separate program from lupin's tree (build_idle_check_command).
    - Container creation and start times: `docker inspect` of `lupin-rest-test`
      (build_container_reading_command, parse_container_reading).
    - Deploy stamp: the single line of `<lupin root>/.deployed-ref` (parse_stamp).
"""
import re
from collections import namedtuple

from uhw_kernel import lupin_compat
from uhw_kernel.kernel_clock import read_moment
from uhw_kernel.outbound_rules import may_restart_test_server       # the rule of 2026-12-02 lives there only; this module hands it its two inputs

TEST_SERVER_CONTAINER = lupin_compat.CONTAINERS[ "test_server" ]
TEST_SERVER_PORT      = 8000
DEPLOY_STAMP_NAME     = ".deployed-ref"

IDLE_EXIT_CODE        = 0      # lupin's idle check: 0 idle, 1 busy, 2 unknown
SETTLING_SECONDS      = 300    # a container younger than this may still be under a deploy's checks
WAIT_STEP_SECONDS     = 10     # how often the test asks again
WAIT_LIMIT_SECONDS    = 600    # after this the test is reported as not run
IDLE_CHECK_TIMEOUT_SECONDS = 30

HOLD_QUEUE_BUSY       = "someone else has a job in flight"
HOLD_QUEUE_UNKNOWN    = "the queue could not be read"
HOLD_DEPLOY_TO_COME   = "a deploy has moved the code and the server is still to be replaced"
HOLD_DEPLOY_SETTLING  = "the server was started too recently and a deploy may still be checking it"
HOLD_UNREADABLE       = "the stamp or the container could not be read"

VOID_UNREADABLE       = "the stamp or the container could not be read after the restart"
VOID_DEPLOY           = "a deploy landed during the test"
VOID_NO_RESTART       = "the test's restart did not take"
VOID_OTHER_RESTART    = "someone else restarted the server during the test"
VOID_CAUSES           = ( VOID_UNREADABLE, VOID_DEPLOY, VOID_NO_RESTART, VOID_OTHER_RESTART )

Reading = namedtuple( "Reading", [ "created", "started", "stamp" ] )


def build_idle_check_command( lupin_root, port=TEST_SERVER_PORT ):
    """
    The command that asks lupin's own idle check, as a separate program.

    Requires:
        - lupin_root is the deployed lupin tree (the value of LUPIN_ROOT)

    Ensures:
        - returns ( argv, environment additions, working directory )
        - nothing of lupin is imported by the caller: the exit code is the answer
    """
    return ( [ "python3", "-m", "cosa.rest.venue_idle", "--port", str( port ) ],
             { "PYTHONPATH": f"{lupin_root}/src" },
             lupin_root )


def build_container_reading_command( container=TEST_SERVER_CONTAINER ):
    """
    Build the docker inspect argv that prints container creation and start times.

    Ensures:
        - returns the argv list that prints the container's creation time and start time on one line

    Raises:
        - nothing
    """
    return [ "docker", "inspect", "--format", "{{.Created}} {{.State.StartedAt}}", container ]


def build_restart_command( container=TEST_SERVER_CONTAINER ):
    """Ensures: returns the argv that restarts the container in place, keeping its creation time."""
    return [ "docker", "restart", container ]


def parse_instant( text, zone ):
    """
    Read an ISO 8601 instant as docker and the stamp write it.

    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns an aware datetime in that zone; docker's nanoseconds are cut to microseconds

    Raises:
        - ValueError when the text is not an instant with a zone
    """
    text = re.sub( r"(\.\d{6})\d+", r"\1", text.strip() )
    if not re.search( r"(Z|[+-]\d\d:?\d\d)$", text ): raise ValueError( f"an instant with no zone: {text!r}" )
    return read_moment( text, zone )


def parse_container_reading( line, zone ):
    """
    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns ( created, started ) as aware datetimes from build_container_reading_command's line

    Raises:
        - ValueError when the line does not hold exactly two instants
    """
    fields = line.split()
    if len( fields ) != 2: raise ValueError( f"expected two instants, got {len( fields )} fields" )
    return parse_instant( fields[ 0 ], zone ), parse_instant( fields[ 1 ], zone )


def parse_stamp( line, zone ):
    """
    Read the deploy stamp's one line: the commit, the time, the kind of deploy.

    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns ( commit, stamped ) with stamped an aware datetime

    Raises:
        - ValueError when the line has no 40-character commit or no instant in its second field
    """
    fields = line.split()
    if len( fields ) < 2 or not re.fullmatch( r"[0-9a-f]{40}", fields[ 0 ] ):
        raise ValueError( "the stamp does not open with a 40-character commit" )
    return fields[ 0 ], parse_instant( fields[ 1 ], zone )


def get_jobs_of_others_in_flight( idle_exit_code ):
    """
    The first input of `may_restart_test_server`, from the idle check's exit code.

    Ensures:
        - returns 0 only when the check exited 0 (idle)
        - returns 1 for busy, unknown, and a check that could not be run (None or any other code):
          at least one job, or no proof that there is none
    """
    return 0 if idle_exit_code == IDLE_EXIT_CODE else 1


def is_deploy_under_way( stamped, started, now, settling_seconds=SETTLING_SECONDS ):
    """
    The second input of `may_restart_test_server`, from two readings taken at one moment.

    Requires:
        - stamped is the stamp's time, started the container's start time, now the moment of the reading;
          each an aware datetime, or None when it could not be read

    Ensures:
        - True when the stamp is later than the container's start (the replacement is to come)
        - True when the container started less than settling_seconds ago
        - True when either reading is None: a reading that failed never clears the test
        - False otherwise
    """
    if stamped is None or started is None: return True
    if stamped > started: return True
    return ( now - started ).total_seconds() < settling_seconds


def list_holds( idle_exit_code, stamped, started, now, settling_seconds=SETTLING_SECONDS ):
    """
    Why the test may not restart the server now, in words for its report.

    Ensures:
        - returns a list of the HOLD_ sentences that apply, empty when the test may restart
        - the list is empty exactly when may_restart_test_server says True for the same readings
    """
    holds = []
    if idle_exit_code == 1: holds.append( HOLD_QUEUE_BUSY )
    elif idle_exit_code != IDLE_EXIT_CODE: holds.append( HOLD_QUEUE_UNKNOWN )
    if stamped is None or started is None: holds.append( HOLD_UNREADABLE )
    elif stamped > started: holds.append( HOLD_DEPLOY_TO_COME )
    elif ( now - started ).total_seconds() < settling_seconds: holds.append( HOLD_DEPLOY_SETTLING )
    return holds


def wait_until_clear( ask, sleep, step_seconds=WAIT_STEP_SECONDS, limit_seconds=WAIT_LIMIT_SECONDS ):
    """
    Ask until the test may restart the server, or the wait runs out.

    Requires:
        - ask() takes every reading afresh and returns list_holds' list
        - sleep( seconds ) waits

    Ensures:
        - returns ( True, [], waited ) at the first empty list; the caller restarts at once, with nothing between
        - returns ( False, the last list, waited ) once another step would pass limit_seconds:
          the test is then reported as not run, with those sentences, never as passed
        - asks first without waiting, and never waits longer than limit_seconds in all
    """
    waited = 0
    while True:
        holds = ask()
        if not holds: return True, [], waited
        if waited + step_seconds > limit_seconds: return False, holds, waited
        sleep( step_seconds )
        waited += step_seconds


def is_readable( reading ):
    """
    Say whether a reading holds all three of its values.

    Ensures:
        - True when the reading holds its creation time, its start time and its stamp; False when any is None

    Raises:
        - nothing
    """
    return reading.created is not None and reading.started is not None and reading.stamp is not None


def judge_restart( before, after_restart, at_end, commanded ):
    """
    Say, afterwards, whether the one restart the test saw was its own.

    Requires:
        - before is the Reading taken with the guard's last asking; after_restart the Reading taken when the
          restart command returned; at_end the Reading taken once the reconnect was observed
        - commanded is the moment the test issued its restart command

    Ensures:
        - returns ( False, VOID_UNREADABLE, None ) when either reading taken after the restart could not be read,
          whatever else is true
        - returns ( True, None, after_restart.started ) when the creation time and the stamp are the same in
          all three readings, the start time moved to a time at or after commanded, and did not move again;
          the third value is the start time the test records for its restart
        - returns ( False, VOID_DEPLOY, None ) when the creation time or the stamp changed
        - returns ( False, VOID_NO_RESTART, None ) when the start time did not move, or moved to before commanded
        - returns ( False, VOID_OTHER_RESTART, None ) when the start time moved again by the end
        - a run that is not counted is reported as not run, with the sentence
    """
    if not ( is_readable( after_restart ) and is_readable( at_end ) ): return False, VOID_UNREADABLE, None
    if not ( before.created == after_restart.created == at_end.created ): return False, VOID_DEPLOY, None
    if not ( before.stamp == after_restart.stamp == at_end.stamp ): return False, VOID_DEPLOY, None
    if after_restart.started == before.started or after_restart.started < commanded: return False, VOID_NO_RESTART, None
    if at_end.started != after_restart.started: return False, VOID_OTHER_RESTART, None
    return True, None, after_restart.started
