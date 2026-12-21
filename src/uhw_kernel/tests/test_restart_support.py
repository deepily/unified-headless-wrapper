"""
Tests for restart support readings, holds, clearances, and restart guards.

Uses fake host commands to verify how src/uhw_kernel/tests/restart_support.py maps command outputs to readings and holds. Also verifies single-use clearances, wait timeouts, and that only allowed files reference the test server container.
"""
import datetime
from zoneinfo import ZoneInfo

from uhw_kernel import restart_guard as guard
from uhw_kernel.tests import restart_support as support
from uhw_kernel.tests.project_paths import get_package_root, get_tests_root

UTC    = datetime.timezone.utc
STAMP  = "70020141c3d5a09b62a4c913aa3568a1003c58a8 2026-12-05T00:01:05Z push-bundle-reset"
ZONE   = ZoneInfo( "America/New_York" )
NOW    = datetime.datetime( 2026, 12, 5, 3, 0, 0, tzinfo=UTC )
CREATED, STARTED = "2026-12-05T00:02:29.873515265Z", "2026-12-05T00:02:31.243880321Z"


class FakeHost:
    """The three commands of the guard, answered as scripted; every call is kept."""

    def __init__( self, idle=0, container=( 0, f"{CREATED} {STARTED}\n" ), stamp=STAMP + "\n" ):
        """
        Store the configured attributes and initialize an empty call log.

        Ensures:
            - `self.idle`, `self.container`, and `self.stamp` hold the given values.
            - `self.calls` is an empty list.

        Raises:
            - nothing
        """
        self.idle, self.container, self.stamp, self.calls = idle, container, stamp, []

    def run( self, argv, environment, folder, timeout_seconds ):
        """
        Record a command invocation and return a canned response for known commands.

        Ensures:
            - Appends (argv, environment, folder, timeout_seconds) to self.calls.
            - Returns (self.idle, "") for python3 -m cosa.rest.venue_idle.
            - Returns self.container for docker inspect.
            - Returns (0, "") for docker restart.

        Raises:
            - AssertionError when argv does not match a known command prefix.
        """
        self.calls.append( ( argv, environment, folder, timeout_seconds ) )
        if argv[ :3 ] == [ "python3", "-m", "cosa.rest.venue_idle" ]: return self.idle, ""
        if argv[ :2 ] == [ "docker", "inspect" ]: return self.container
        if argv[ :2 ] == [ "docker", "restart" ]: return 0, ""
        raise AssertionError( argv )

    def read_text( self, path ):
        """
        Return the stored stamp text for a deployed-ref path.

        Requires:
            - path ends with "/.deployed-ref"

        Ensures:
            - returns self.stamp when it is set

        Raises:
            - AssertionError when path does not end with "/.deployed-ref"
            - FileNotFoundError when self.stamp is None
        """
        assert path.endswith( "/.deployed-ref" )
        if self.stamp is None: raise FileNotFoundError( path )
        return self.stamp


def take( host ):
    """
    Take a restart-support reading against a test host using fixed test defaults.

    Requires:
        - host provides run and read_text callables compatible with support.take_reading.

    Ensures:
        - Returns the reading from support.take_reading using the fixed test clock, zone, and /lupin root.

    Raises:
        - Any exception propagated by support.take_reading.
    """
    return support.take_reading( host.run, host.read_text, lambda: NOW, ZONE, "/lupin" )


def test_a_quiet_server_long_after_its_start_reads_clear():
    """
    Verify a quiet server reading has no holds and runs the idle check as expected.

    Ensures:
        - The reading reports exit code 0, the expected stamp line, and the expected timestamp.
        - No restart holds are listed for the reading.
        - The idle check invokes `cosa.rest.venue_idle` in `/lupin` with the expected environment and timeout.

    Raises:
        - AssertionError when the reading, hold list, or idle check call does not match expectations.
    """
    host    = FakeHost()
    reading = take( host )
    assert reading[ "idle_exit_code" ] == 0 and reading[ "stamp_line" ] == STAMP and reading[ "now" ] == NOW
    assert support.list_holds_of( reading ) == []
    idle = [ call for call in host.calls if call[ 0 ][ 2: 3 ] == [ "cosa.rest.venue_idle" ] ][ 0 ]
    assert idle[ 1 ] == { "PYTHONPATH": "/lupin/src" } and idle[ 2 ] == "/lupin" and idle[ 3 ] == guard.IDLE_CHECK_TIMEOUT_SECONDS


def test_only_the_test_server_container_is_read_and_port_7999_never_is():
    """
    Verify take inspects the lupin-rest-test container and never references port 7999.

    Ensures:
        - docker inspect queries Created and State.StartedAt on lupin-rest-test.
        - No recorded command argument contains 7999.

    Raises:
        - AssertionError when the expected docker inspect call is missing or port 7999 appears.
    """
    host = FakeHost()
    take( host )
    argvs = [ call[ 0 ] for call in host.calls ]
    assert [ "docker", "inspect", "--format", "{{.Created}} {{.State.StartedAt}}", "lupin-rest-test" ] in argvs
    assert all( "7999" not in " ".join( argv ) for argv in argvs )


def test_busy_unknown_and_a_check_that_could_not_run_each_hold_the_test_back():
    """
    Verify that busy, unknown, and unrunnable idle checks each produce a hold.

    Ensures:
        - `support.list_holds_of` returns a single busy hold for exit code 1.
        - `support.list_holds_of` returns a single unknown hold for exit code 2 or `None`.

    Raises:
        - AssertionError when `support.list_holds_of` does not return the expected hold.
    """
    for code, hold in ( ( 1, guard.HOLD_QUEUE_BUSY ), ( 2, guard.HOLD_QUEUE_UNKNOWN ), ( None, guard.HOLD_QUEUE_UNKNOWN ) ):
        assert support.list_holds_of( take( FakeHost( idle=code ) ) ) == [ hold ], code


def test_an_unreadable_stamp_or_container_holds_the_test_back_as_unreadable():
    """
    Verify that unreadable stamps or containers produce an unreadable hold.

    Tests missing, empty, and malformed stamp values alongside failing or malformed container outputs.

    Ensures:
        - Each unreadable host configuration yields a single unreadable hold.

    Raises:
        - AssertionError when any case does not yield the unreadable hold.
    """
    for host in ( FakeHost( stamp=None ), FakeHost( stamp="not a stamp\n" ), FakeHost( stamp="" ), FakeHost( container=( 1, "" ) ),
                  FakeHost( container=( 0, "one-field\n" ) ), FakeHost( container=( None, "" ) ) ):
        assert support.list_holds_of( take( host ) ) == [ guard.HOLD_UNREADABLE ]


def test_a_deploy_under_way_is_read_from_the_two_readings_of_one_moment():
    """
    Verify that upcoming and settling deploy holds are detected from host readings.

    Ensures:
        - `support.list_holds_of` returns only the upcoming deploy hold for a newer stamp.
        - `support.list_holds_of` returns only the settling deploy hold for a recent clock reading.

    Raises:
        - nothing
    """
    newer = STAMP.replace( "00:01:05", "05:00:00" )
    assert support.list_holds_of( take( FakeHost( stamp=newer + "\n" ) ) ) == [ guard.HOLD_DEPLOY_TO_COME ]
    young = datetime.datetime( 2026, 12, 5, 0, 5, 0, tzinfo=UTC )
    reading = support.take_reading( FakeHost().run, FakeHost().read_text, lambda: young, ZONE, "/lupin" )
    assert support.list_holds_of( reading ) == [ guard.HOLD_DEPLOY_SETTLING ]


def test_the_asker_takes_every_reading_afresh_and_keeps_each():
    """
    Verify that the asker polls afresh on each retry and records every reading.

    Ensures:
        - `guard.wait_until_clear` succeeds after one 10-second sleep when the host becomes idle.
        - `readings` records both the initial busy exit code and the subsequent idle exit code.

    Raises:
        - AssertionError when any assertion on outcome, sleep duration, or recorded readings fails.
    """
    host, readings, slept = FakeHost( idle=1 ), [], []
    ask = support.build_asker( host.run, host.read_text, lambda: NOW, ZONE, readings, "/lupin" )
    outcome = guard.wait_until_clear( ask, lambda seconds: ( slept.append( seconds ), setattr( host, "idle", 0 ) ) )
    assert outcome == ( True, [], 10 ) and slept == [ 10 ] and len( readings ) == 2
    assert [ reading[ "idle_exit_code" ] for reading in readings ] == [ 1, 0 ]


def test_a_reading_goes_to_the_judge_as_the_guards_three_fields():
    """
    Verify that support.to_reading maps a host reading to a guard.Reading.

    Ensures:
        - The returned guard.Reading matches the reading's created and started fields and uses the module stamp constant.

    Raises:
        - AssertionError when the converted reading differs from the expected guard.Reading.
    """
    reading = take( FakeHost() )
    judged  = support.to_reading( reading )
    assert judged == guard.Reading( created=reading[ "created" ], started=reading[ "started" ], stamp=STAMP )


def test_the_restart_is_one_docker_restart_of_the_test_container_and_nothing_else():
    """
    Verify that restarting the server runs one docker restart on lupin-rest-test.

    Ensures:
        - `support.restart_the_server` returns 0.
        - The host executes only `docker restart lupin-rest-test` after clearance is granted.

    Raises:
        - AssertionError when the exit code is non-zero or the recorded commands differ.
    """
    host      = FakeHost()
    clearance = support.grant_clearance( take( host ) )
    host.calls.clear()
    assert support.restart_the_server( host.run, clearance ) == 0
    assert [ call[ 0 ] for call in host.calls ] == [ [ "docker", "restart", "lupin-rest-test" ] ]


def test_no_restart_without_the_guards_clearance_and_none_is_given_while_a_hold_stands():
    """
    Verify restarts require valid clearance and holds block clearance.

    Ensures:
        - `restart_the_server` rejects non-clearance values with `ValueError`.
        - `Clearance` rejects direct construction with an invalid token.
        - `grant_clearance` returns `None` when idle or timestamp checks fail.
        - No `docker restart` command is issued during the test.

    Raises:
        - AssertionError when any clearance guard or hold check fails.
    """
    host = FakeHost()
    for bad in ( None, True, object(), "cleared" ):
        try: support.restart_the_server( host.run, bad )
        except ValueError: pass
        else: raise AssertionError( bad )
    try: support.Clearance( take( host ), object() )
    except ValueError: pass
    else: raise AssertionError( "a clearance was made outside grant_clearance" )
    for held in ( FakeHost( idle=1 ), FakeHost( idle=None ), FakeHost( stamp=None ), FakeHost( stamp=STAMP.replace( "00:01:05", "05:00:00" ) + "\n" ) ):
        assert support.grant_clearance( take( held ) ) is None
    assert host.calls and all( call[ 0 ][ :2 ] != [ "docker", "restart" ] for call in host.calls )          # nothing was restarted by any of it


def test_a_clearance_is_used_once():
    """
    Verify that a clearance allows only one server restart.

    Ensures:
        - The first restart succeeds and runs docker restart for lupin-rest-test.
        - A second restart with the same clearance raises ValueError.

    Raises:
        - AssertionError when the second restart succeeds or the restart command does not run exactly once.
    """
    host      = FakeHost()
    clearance = support.grant_clearance( take( host ) )
    support.restart_the_server( host.run, clearance )
    try: support.restart_the_server( host.run, clearance )
    except ValueError: pass
    else: raise AssertionError( "a second restart on one clearance" )
    assert [ call[ 0 ] for call in host.calls if call[ 0 ][ :2 ] == [ "docker", "restart" ] ] == [ [ "docker", "restart", "lupin-rest-test" ] ]


ALLOWED_TO_NAME_THE_SERVER = { "restart_guard.py", "tests/restart_support.py", "tests/test_reconnect_testvm.py", "tests/test_restart_guard.py" }
ALLOWED_TO_LIST_CONTAINERS = { "lupin_compat.py" }                                  # the one list of Lupin's containers, which restart_guard reads (the gate's plan, N7)
ALLOWED_TO_REFUSE_DOCKER   = { "gate_rules.py", "tests/test_gate_rules.py", "tests/test_gate_scope.py", "tests/test_gate_rules_acceptance.py", "tests/test_command_parts.py", "tests/test_gate_command_forms.py", "tests/test_database_rule_container.py" }         # the gate's rules refuse these commands and its tests spell them; neither runs docker


def list_package_texts():
    """
    Yield relative POSIX paths and UTF-8 text for readable files in the package.

    Ensures:
        - yields `(relative_path, text)` pairs sorted by path.
        - skips hidden paths, `__pycache__`, `.md` and `.pyc` files, and this module.
        - skips files that cannot be read as UTF-8.

    Raises:
        - nothing
    """
    from pathlib import Path
    root = get_package_root()
    for path in sorted( root.rglob( "*" ) ):
        if not path.is_file() or any( part.startswith( "." ) or part == "__pycache__" for part in path.relative_to( root ).parts ) or path.suffix in ( ".md", ".pyc" ) or path.resolve() == ( get_tests_root() / "test_restart_support.py" ).resolve(): continue
        try: yield path.relative_to( root ).as_posix(), path.read_text( encoding="utf-8" )
        except ( OSError, UnicodeDecodeError ): continue


def test_the_restart_command_is_issued_from_the_named_files_only():
    """
    Verify that restart command idioms appear only in the allowed package files.

    Scans all package texts for the restart builder, its caller, and the literal command.

    Ensures:
        - The set of files containing any restart idiom equals the four allowlisted files.

    Raises:
        - AssertionError when the matching files differ from the allowlisted set.
    """
    builder = "build_restart" + "_command"
    caller  = "restart_the" + "_server"
    literal = "docker\", \"re" + "start"
    found   = { path for path, text in list_package_texts() if any( word in text for word in ( builder, caller, literal ) ) }
    assert found == { "restart_guard.py", "tests/restart_support.py", "tests/test_reconnect_testvm.py", "tests/test_restart_guard.py" }


SERVER_NAME = "lupin-rest" + "-test"


def find_files_naming_the_server( texts ):
    """
    Return paths whose text names the test server container.

    Requires:
        - texts is an iterable of (path, text) pairs.

    Ensures:
        - returns the set of paths whose text contains the test server container name, regardless of quoting or surrounding verbs.

    Raises:
        - nothing
    """
    return { path for path, text in texts if SERVER_NAME in text }


def find_files_driving_docker( texts ):
    """
    Return paths whose text mentions docker and a container lifecycle verb.

    Requires:
        - `texts` is an iterable of `(path, text)` pairs.

    Ensures:
        - Returns the set of paths whose text contains `docker` and a lifecycle verb.
        - Matches `restart`, `stop`, `kill`, `compose`, `down`, or `recreate` case-insensitively.

    Raises:
        - nothing
    """
    verbs = ( "restart", "stop", "kill", "compose", "down", "recreate" )
    return { path for path, text in texts if "docker" in text and any( verb in text.lower() for verb in verbs ) }


def test_the_test_servers_container_is_named_in_the_four_files_only():
    """
    Verify that only the allowed files name the test server container or drive docker.

    A stop, kill, compose restart, or one-string docker restart all name the container. Restricting the name prevents other files from restarting or stopping it. Only __main__.py and tests/test_start.py may additionally mention docker because they reference the docker group. The container list in lupin_compat.py and the gate's rules and their tests may name it, since they refuse these commands and run none.

    Ensures:
        - Only the allowed files name the test server container.
        - Only the allowed files, __main__.py, and tests/test_start.py drive docker.

    Raises:
        - AssertionError when any other file names the container or drives docker.
    """
    texts = list( list_package_texts() )
    assert find_files_naming_the_server( texts ) <= ALLOWED_TO_NAME_THE_SERVER | ALLOWED_TO_LIST_CONTAINERS | ALLOWED_TO_REFUSE_DOCKER
    assert find_files_driving_docker( texts ) <= ALLOWED_TO_NAME_THE_SERVER | ALLOWED_TO_REFUSE_DOCKER | { "__main__.py", "tests/test_start.py" }       # these two name the docker *group*


def test_the_census_catches_each_spelling_of_a_stray_restart_stop_or_compose():
    """
    Verify census helpers catch stray docker commands and ignore benign lines.

    Checks docker restart, stop, kill, and compose spellings against both helpers.

    Ensures:
        - each stray docker command is caught by at least one census helper
        - benign lines return empty sets from both helpers

    Raises:
        - AssertionError when a stray command is missed or a benign line is flagged
    """
    for line in ( f"[ 'docker', 'restart', '{SERVER_NAME}' ]", f"\"docker restart {SERVER_NAME}\"", f"[ \"docker\", \"compose\", \"restart\", \"{SERVER_NAME}\" ]",
                  f"[ \"docker\", \"stop\", \"{SERVER_NAME}\" ]", f"os.system( 'docker kill {SERVER_NAME}' )", f"run( [ 'docker', 'compose', 'down' ] )" ):
        stray = [ ( "tests/stray.py", line ) ]
        assert find_files_naming_the_server( stray ) == { "tests/stray.py" } or find_files_driving_docker( stray ) == { "tests/stray.py" }, line
    assert find_files_naming_the_server( [ ( "a.py", "no server here" ) ] ) == set() and find_files_driving_docker( [ ( "a.py", "the docker group" ) ] ) == set()


def test_the_clearance_is_made_by_a_direct_call_to_the_rule_and_by_no_other_function( monkeypatch ):
    """
    Verify grant_clearance delegates directly to guard.may_restart_test_server.

    Patches the rule to disagree with the host holds and checks that the rule outcome wins. Also records one call with the readings' job count and deploy flag.

    Ensures:
        - Returning False from the rule yields None even when no holds exist.
        - Returning True from the rule yields a Clearance even when holds exist.
        - The rule is called once with the readings' (jobs, deploy) pair.

    Raises:
        - AssertionError when grant_clearance ignores the rule or passes wrong arguments.
    """
    cleared = take( FakeHost() )
    held    = take( FakeHost( idle=1 ) )
    assert support.list_holds_of( cleared ) == [] and support.list_holds_of( held ) != []
    monkeypatch.setattr( guard, "may_restart_test_server", lambda jobs, deploy: False )
    assert support.grant_clearance( cleared ) is None                       # the guard's holds say clear; the rule says no
    monkeypatch.setattr( guard, "may_restart_test_server", lambda jobs, deploy: True )
    assert isinstance( support.grant_clearance( held ), support.Clearance )   # the guard's holds say held; the rule says yes
    seen = []
    monkeypatch.setattr( guard, "may_restart_test_server", lambda jobs, deploy: seen.append( ( jobs, deploy ) ) or True )
    support.grant_clearance( held )
    assert seen == [ ( 1, False ) ]                                           # called once, with the two inputs the readings give


def test_the_waits_give_up_is_an_assertion_and_not_a_hang():
    """
    Verify guard.wait_until_clear stops and returns failure after 600 seconds of holds.

    Ensures:
        - The poll callback runs 61 times with a persistent busy-queue hold.
        - The sleep callback accumulates 600 seconds before wait_until_clear returns.
        - The returned tuple reports False, the active hold list, and 600 elapsed seconds.

    Raises:
        - AssertionError when the outcome, poll count, or elapsed sleep time differs.
    """
    asked, slept = [], []
    outcome = guard.wait_until_clear( lambda: asked.append( 1 ) or [ guard.HOLD_QUEUE_BUSY ], slept.append )
    assert outcome == ( False, [ guard.HOLD_QUEUE_BUSY ], 600 ) and len( asked ) == 61 and sum( slept ) == 600


def test_a_command_that_cannot_be_run_reads_as_no_answer():
    """
    Verify that run_command_for_text handles missing, timed-out, and working commands.

    Ensures:
        - A nonexistent executable returns (None, "").
        - A command exceeding timeout_seconds returns (None, "").
        - A succeeding echo command returns (0, "hello\n").

    Raises:
        - AssertionError when any return value differs from the expected tuple.
    """
    assert support.run_command_for_text( [ "/nonexistent/command-of-the-test" ] ) == ( None, "" )
    assert support.run_command_for_text( [ "sleep", "5" ], timeout_seconds=0.1 ) == ( None, "" )
    assert support.run_command_for_text( [ "echo", "hello" ] ) == ( 0, "hello\n" )
