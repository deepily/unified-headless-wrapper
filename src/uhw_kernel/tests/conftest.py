"""
Pytest hooks that keep the test account's address and password out of test output.

Failed comparisons touching the account are explained without showing either value. The
comparison hook inspects content, withholding `WithheldText`, derived strings, containers,
and dataclass fields. Every failed report and captured section is also redacted before
printing, covering assertion messages, `--showlocals`, `pytest.fail` text, and captured
output. This module imports no test modules, so unit runs do not load the test VM tests.
"""
import importlib
import shutil
import tempfile
from pathlib import Path

import pytest

from uhw_kernel.tests import box_place_guard
from uhw_kernel.tests.start_support import does_mention_account, redact_account
from uhw_kernel.tests.tier_cleanup import clean_tier_folder, make_writable, note_testvm_ran


def pytest_assertrepr_compare( config, op, left, right ):
    """
    Withhold assertion failure details when a compared value mentions the test account.

    Ensures:
        - returns a redacted explanation list when either side holds the test account's address or password (`does_mention_account`)
        - returns None otherwise, letting pytest format the comparison itself

    Raises:
        - nothing
    """
    if does_mention_account( left ) or does_mention_account( right ):
        return [ f"a comparison ({op}) with the test account's address or password failed; both sides are withheld" ]
    return None


@pytest.hookimpl( hookwrapper=True )
def pytest_runtest_makereport( item, call ):
    """
    Redact account identifiers from pytest failure reports and captured sections.

    Ensures:
        - Failed report `longrepr` text is redacted via `redact_account` when it matches the account.
        - Every captured section's content is redacted via `redact_account`.
        - Reports without the account, and passed or skipped report reasons, remain unchanged.

    Raises:
        - nothing
    """
    outcome = yield
    report  = outcome.get_result()
    if report.failed and report.longrepr is not None:
        text     = str( report.longrepr )
        redacted = redact_account( text )
        if redacted != text: report.longrepr = redacted
    report.sections = [ ( title, redact_account( content ) ) for title, content in report.sections ]


def pytest_runtest_setup( item ):
    """
    Tell the run that a test VM test is starting, so that the run empties its base temp.

    Requires:
        - item is the pytest item about to run

    Ensures:
        - the run is marked when the item carries the `testvm` mark; any other item changes nothing
    """
    note_testvm_ran( item )


@pytest.hookimpl( trylast=True )
def pytest_sessionfinish( session, exitstatus ):
    """
    Empty the run's own base temp after the last test, pass or fail, if a test VM test ran.

    Ensures:
        - runs after every teardown, so the host guard has already checked the host and failed any test that left it changed
        - the failure reports are text held in memory and printed as before; only the files the tests wrote under the base temp go
        - a run with no test VM test, or one given `--basetemp`, leaves its base temp as it was
    """
    clean_tier_folder( session.config )


def reverse_items( items ):
    """
    Return the collected tests in reverse order.

    Ensures:
        - returns a new list, the last test first; the argument is left as it is
    """
    return list( reversed( items ) )


def pytest_addoption( parser ):
    """Add `--reverse-order`, which runs the collected tests last to first."""
    parser.addoption( "--reverse-order", action="store_true", default=False, help="run the collected tests in reverse order" )


def pytest_collection_modifyitems( config, items ):
    """
    Reverse the order of the collected tests when `--reverse-order` is given.

    Ensures:
        - `items` holds the same tests, last to first, when the option is set; unchanged otherwise
    """
    if config.getoption( "--reverse-order" ): items[ : ] = reverse_items( items )


@pytest.fixture
def host_guard():
    """
    Give a test that starts a kernel a guard that fails it if it leaves the host changed.

    Ensures:
        - yields a `HostGuard` the test tells which registry files, folders and allowed folders to watch
        - checks the host when the test ends and fails the test naming each row, scope, file and checkout line left changed
        - also names each change to the home's PiP lock, PiP checkout and memento root
    """
    from uhw_kernel.tests.lupin_clone import ACCOUNT_REGISTRY, HostGuard
    guard = HostGuard( registry=ACCOUNT_REGISTRY, home=Path.home() )
    yield guard
    guard.check()


@pytest.fixture( autouse=True )
def leave_host_as_found( request ):
    """
    Fail a test VM test that leaves a scope, a stray checkout change or a worktree behind.

    Ensures:
        - a test marked `testvm` that does not ask for `host_guard` itself gets a guard that checks the host when the test ends
        - every other test is untouched, so the unit tier never reads the host
    """
    if request.node.get_closest_marker( "testvm" ) is None or "host_guard" in request.fixturenames:
        yield
        return
    guard = request.getfixturevalue( "host_guard" )
    yield
    return guard


@pytest.fixture( autouse=True )
def guard_the_accounts_vetted_file( request ):
    """
    Fail the test that touched the account's vetted-versions file.

    Ensures:
        - an audit hook in the test's own process records the touch, and the test fails when it ends, naming the event and the path
        - a test marked `testvm` is skipped by the guard: it runs against the real home
        - yields the list of touches, so a test of the guard itself can read and clear it
    """
    from uhw_kernel.tests import vetted_file_guard as guard
    if request.node.get_closest_marker( "testvm" ) is not None:
        yield []
        return
    guard.install_audit_hook()
    guard.state[ "touched" ].clear()
    guard.state[ "recording" ] = True
    try:
        yield guard.state[ "touched" ]
    finally:
        guard.state[ "recording" ] = False
    touched = list( guard.state[ "touched" ] )
    guard.state[ "touched" ].clear()
    if touched: pytest.fail( f"this test touched the account's own vetted-versions file or wrote into its ~/.gemini: {touched}" )


@pytest.fixture( name="home_folder" )
def make_home_folder():
    """
    Give a test a folder of its own under the home, for a worktree the box must accept.

    Requires:
        - the home folder can be written

    Ensures:
        - yields an empty folder under `~/.uhw-test-tmp`, and removes it when the test ends, read-only files too

    Raises:
        - OSError when the folder cannot be made
    """
    root = Path.home() / box_place_guard.HOME_TEMP_NAME
    root.mkdir( mode=0o700, exist_ok=True )
    folder = Path( tempfile.mkdtemp( dir=root ) )
    yield folder
    shutil.rmtree( folder, onerror=make_writable )


@pytest.fixture( autouse=True )
def guard_boxed_worktrees():
    """
    Fail the test that handed the trust gate's real line builder a worktree under `/tmp`.

    Requires:
        - the test reaches the builder through its module, after this fixture has run

    Ensures:
        - yields the list of such worktrees, so a test of the guard itself can read and clear it
        - on a branch with no trust gate, yields an empty list and watches nothing
    """
    found = []
    try:
        box_line = importlib.import_module( "uhw_trust_gate.box_line" )
    except ImportError:
        yield found
        return
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr( box_line, "build_boxed_line", box_place_guard.watch_line_builder( box_line.build_boxed_line, found ) )
        yield found
    if found: pytest.fail( f"this test boxed a worktree under /tmp; take its folder from `home_folder`: {found}" )
