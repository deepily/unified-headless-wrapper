"""The reconnect test's readings on fakes (`restart_support.py`, row 220): what each command's answer becomes, and that a reading that fails holds the test back."""
import datetime
from zoneinfo import ZoneInfo

from uhw_kernel import restart_guard as guard
from uhw_kernel.tests import restart_support as support

UTC    = datetime.timezone.utc
STAMP  = "70020141c3d5a09b62a4c913aa3568a1003c58a8 2026-12-05T00:01:05Z push-bundle-reset"
ZONE   = ZoneInfo( "America/New_York" )
NOW    = datetime.datetime( 2026, 12, 5, 3, 0, 0, tzinfo=UTC )
CREATED, STARTED = "2026-12-05T00:02:29.873515265Z", "2026-12-05T00:02:31.243880321Z"


class FakeHost:
    """The three commands of the guard, answered as scripted; every call is kept."""

    def __init__( self, idle=0, container=( 0, f"{CREATED} {STARTED}\n" ), stamp=STAMP + "\n" ):
        self.idle, self.container, self.stamp, self.calls = idle, container, stamp, []

    def run( self, argv, environment, folder, timeout_seconds ):
        self.calls.append( ( argv, environment, folder, timeout_seconds ) )
        if argv[ :3 ] == [ "python3", "-m", "cosa.rest.venue_idle" ]: return self.idle, ""
        if argv[ :2 ] == [ "docker", "inspect" ]: return self.container
        if argv[ :2 ] == [ "docker", "restart" ]: return 0, ""
        raise AssertionError( argv )

    def read_text( self, path ):
        assert path.endswith( "/.deployed-ref" )
        if self.stamp is None: raise FileNotFoundError( path )
        return self.stamp


def take( host ): return support.take_reading( host.run, host.read_text, lambda: NOW, ZONE, "/lupin" )


def test_a_quiet_server_long_after_its_start_reads_clear():
    host    = FakeHost()
    reading = take( host )
    assert reading[ "idle_exit_code" ] == 0 and reading[ "stamp_line" ] == STAMP and reading[ "now" ] == NOW
    assert support.list_holds_of( reading ) == []
    idle = [ call for call in host.calls if call[ 0 ][ 2: 3 ] == [ "cosa.rest.venue_idle" ] ][ 0 ]
    assert idle[ 1 ] == { "PYTHONPATH": "/lupin/src" } and idle[ 2 ] == "/lupin" and idle[ 3 ] == guard.IDLE_CHECK_TIMEOUT_SECONDS


def test_only_the_test_server_container_is_read_and_port_7999_never_is():
    host = FakeHost()
    take( host )
    argvs = [ call[ 0 ] for call in host.calls ]
    assert [ "docker", "inspect", "--format", "{{.Created}} {{.State.StartedAt}}", "lupin-rest-test" ] in argvs
    assert all( "7999" not in " ".join( argv ) for argv in argvs )


def test_busy_unknown_and_a_check_that_could_not_run_each_hold_the_test_back():
    for code, hold in ( ( 1, guard.HOLD_QUEUE_BUSY ), ( 2, guard.HOLD_QUEUE_UNKNOWN ), ( None, guard.HOLD_QUEUE_UNKNOWN ) ):
        assert support.list_holds_of( take( FakeHost( idle=code ) ) ) == [ hold ], code


def test_an_unreadable_stamp_or_container_holds_the_test_back_as_unreadable():
    for host in ( FakeHost( stamp=None ), FakeHost( stamp="not a stamp\n" ), FakeHost( stamp="" ), FakeHost( container=( 1, "" ) ),
                  FakeHost( container=( 0, "one-field\n" ) ), FakeHost( container=( None, "" ) ) ):
        assert support.list_holds_of( take( host ) ) == [ guard.HOLD_UNREADABLE ]


def test_a_deploy_under_way_is_read_from_the_two_readings_of_one_moment():
    newer = STAMP.replace( "00:01:05", "05:00:00" )
    assert support.list_holds_of( take( FakeHost( stamp=newer + "\n" ) ) ) == [ guard.HOLD_DEPLOY_TO_COME ]
    young = datetime.datetime( 2026, 12, 5, 0, 5, 0, tzinfo=UTC )
    reading = support.take_reading( FakeHost().run, FakeHost().read_text, lambda: young, ZONE, "/lupin" )
    assert support.list_holds_of( reading ) == [ guard.HOLD_DEPLOY_SETTLING ]


def test_the_asker_takes_every_reading_afresh_and_keeps_each():
    host, readings, slept = FakeHost( idle=1 ), [], []
    ask = support.build_asker( host.run, host.read_text, lambda: NOW, ZONE, readings, "/lupin" )
    outcome = guard.wait_until_clear( ask, lambda seconds: ( slept.append( seconds ), setattr( host, "idle", 0 ) ) )
    assert outcome == ( True, [], 10 ) and slept == [ 10 ] and len( readings ) == 2
    assert [ reading[ "idle_exit_code" ] for reading in readings ] == [ 1, 0 ]


def test_a_reading_goes_to_the_judge_as_the_guards_three_fields():
    reading = take( FakeHost() )
    judged  = support.to_reading( reading )
    assert judged == guard.Reading( created=reading[ "created" ], started=reading[ "started" ], stamp=STAMP )


def test_the_restart_is_one_docker_restart_of_the_test_container_and_nothing_else():
    host      = FakeHost()
    clearance = support.grant_clearance( take( host ) )
    host.calls.clear()
    assert support.restart_the_server( host.run, clearance ) == 0
    assert [ call[ 0 ] for call in host.calls ] == [ [ "docker", "restart", "lupin-rest-test" ] ]


def test_no_restart_without_the_guards_clearance_and_none_is_given_while_a_hold_stands():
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
    host      = FakeHost()
    clearance = support.grant_clearance( take( host ) )
    support.restart_the_server( host.run, clearance )
    try: support.restart_the_server( host.run, clearance )
    except ValueError: pass
    else: raise AssertionError( "a second restart on one clearance" )
    assert [ call[ 0 ] for call in host.calls if call[ 0 ][ :2 ] == [ "docker", "restart" ] ] == [ [ "docker", "restart", "lupin-rest-test" ] ]


ALLOWED_TO_NAME_THE_SERVER = { "restart_guard.py", "tests/restart_support.py", "tests/test_reconnect_testvm.py", "tests/test_restart_guard.py" }


def list_package_texts():
    """Ensures: ( path relative to the package, its text ) for every readable file of the package but this one, bytecode and documents."""
    from pathlib import Path
    root = Path( __file__ ).resolve().parents[ 1 ]
    for path in sorted( root.rglob( "*" ) ):
        if not path.is_file() or any( part.startswith( "." ) or part == "__pycache__" for part in path.relative_to( root ).parts ) or path.suffix in ( ".md", ".pyc" ) or path.resolve() == Path( __file__ ).resolve(): continue
        try: yield path.relative_to( root ).as_posix(), path.read_text( encoding="utf-8" )
        except ( OSError, UnicodeDecodeError ): continue


def test_the_restart_command_is_issued_from_the_named_files_only():
    """Census, by the idioms: the restart's builder, its one caller and the literal command are in no other file of the package."""
    builder = "build_restart" + "_command"
    caller  = "restart_the" + "_server"
    literal = "docker\", \"re" + "start"
    found   = { path for path, text in list_package_texts() if any( word in text for word in ( builder, caller, literal ) ) }
    assert found == { "restart_guard.py", "tests/restart_support.py", "tests/test_reconnect_testvm.py", "tests/test_restart_guard.py" }


SERVER_NAME = "lupin-rest" + "-test"


def find_files_naming_the_server( texts ):
    """Ensures: the paths whose text names the test server's container, in any quoting and beside any verb."""
    return { path for path, text in texts if SERVER_NAME in text }


def find_files_driving_docker( texts ):
    """Ensures: the paths whose text holds `docker` and a verb that stops, restarts, recreates or composes."""
    verbs = ( "restart", "stop", "kill", "compose", "down", "recreate" )
    return { path for path, text in texts if "docker" in text and any( verb in text.lower() for verb in verbs ) }


def test_the_test_servers_container_is_named_in_the_four_files_only():
    """Census, by the name: a stop, a kill, a compose restart or a one-string `docker restart …` all name the container, so no other file may."""
    texts = list( list_package_texts() )
    assert find_files_naming_the_server( texts ) <= ALLOWED_TO_NAME_THE_SERVER
    assert find_files_driving_docker( texts ) <= ALLOWED_TO_NAME_THE_SERVER | { "__main__.py", "tests/test_start.py" }       # these two name the docker *group*


def test_the_census_catches_each_spelling_of_a_stray_restart_stop_or_compose():
    for line in ( f"[ 'docker', 'restart', '{SERVER_NAME}' ]", f"\"docker restart {SERVER_NAME}\"", f"[ \"docker\", \"compose\", \"restart\", \"{SERVER_NAME}\" ]",
                  f"[ \"docker\", \"stop\", \"{SERVER_NAME}\" ]", f"os.system( 'docker kill {SERVER_NAME}' )", f"run( [ 'docker', 'compose', 'down' ] )" ):
        stray = [ ( "tests/stray.py", line ) ]
        assert find_files_naming_the_server( stray ) == { "tests/stray.py" } or find_files_driving_docker( stray ) == { "tests/stray.py" }, line
    assert find_files_naming_the_server( [ ( "a.py", "no server here" ) ] ) == set() and find_files_driving_docker( [ ( "a.py", "the docker group" ) ] ) == set()


def test_the_clearance_is_made_by_a_direct_call_to_the_rule_and_by_no_other_function( monkeypatch ):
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
    asked, slept = [], []
    outcome = guard.wait_until_clear( lambda: asked.append( 1 ) or [ guard.HOLD_QUEUE_BUSY ], slept.append )
    assert outcome == ( False, [ guard.HOLD_QUEUE_BUSY ], 600 ) and len( asked ) == 61 and sum( slept ) == 600


def test_a_command_that_cannot_be_run_reads_as_no_answer():
    assert support.run_command_for_text( [ "/nonexistent/command-of-the-test" ] ) == ( None, "" )
    assert support.run_command_for_text( [ "sleep", "5" ], timeout_seconds=0.1 ) == ( None, "" )
    assert support.run_command_for_text( [ "echo", "hello" ] ) == ( 0, "hello\n" )
