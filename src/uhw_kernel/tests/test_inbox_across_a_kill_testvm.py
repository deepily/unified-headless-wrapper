"""
Inbox-4 on the test VM: a kernel killed before its ledger is written; a deleted ledger.

Each test runs a kernel as a plain process on the test account's copy, a clone of lupin's checkout. It then starts a second
kernel on the same home and the same copy. The kill is the test launcher's own: a patch of `Ledger.acknowledge` kills the
kernel at its start, for the envelope that holds the test's marker. The kernel's own code has no hook for dying. Tests are
marked `testvm` and deselected by default; one kernel runs on the host at a time.

Lupin holds no message for a kernel persona that the catch-up can fetch in the first phase. A direct message to one is refused, and
no question of one carries a voice name. So the redelivery of the killed message is a strict expected failure until the
Move clock; every other line of the test is asserted.
"""
import contextlib
import json
import os
import secrets
import shutil
import signal
import tempfile
import time
from pathlib import Path

import pytest

from uhw_kernel.tests.lupin_clone import require_checkout_unchanged
from uhw_kernel.tests.signed_in_client import ( KERNEL_LAUNCH, SOCKET_VARIABLE, SignedInClient, build_test_account_root, read_test_account,
                                                run_with_one_rerun, start_kernel, wait_for_health )
from uhw_kernel.tests.test_inbound_testvm import ( SOCKET_SECONDS, get_log_directory, read_ledger_text, speak_to_persona, wait_for_posted_after,
                                                   wait_for_records )
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

KILL_MARKER   = "uhw-inbox-4-kill-here"
KILL_SECONDS  = 120          # how long the patched kernel is given to reach the ledger's write and die there
ENGINE_SECONDS = 30          # how long an engine left by a killed kernel is given to end on its own end of file
WORDS         = "Reply with the single word received, and nothing else. Use no tool."
KILL_PATCH    = """
import os, signal
from uhw_kernel import inbox as inbox_module
acknowledge = inbox_module.Ledger.acknowledge
def acknowledge_or_die( self, messages ):
    if any( {marker!r} in ( message.text or "" ) for message in messages ): os.kill( os.getpid(), signal.SIGKILL )
    return acknowledge( self, messages )
inbox_module.Ledger.acknowledge = acknowledge_or_die
"""
KILL_LAUNCH   = KERNEL_LAUNCH.replace( "from uhw_kernel.cli import main", KILL_PATCH.format( marker=KILL_MARKER ) + "from uhw_kernel.cli import main" )


class NotRedeliveredYet( AssertionError ):
    """
    The killed message was not written again.

    In the first phase Lupin holds no message a kernel persona's catch-up can fetch.
    """


@contextlib.contextmanager
def hold_test_account_home( work ):
    """
    Hold one test account copy and one kernel home for several kernels in turn.

    Requires:
        - `work` is the test's temporary folder; both test account variables are set and port 8000 answers `/health`

    Ensures:
        - yields `built`, `kernel_home`, `email` and `password`; `LUPIN_KERNEL_SOCKET` names the home's socket meanwhile
        - on exit the socket variable is restored and the kernel home removed
        - on an exit without an exception, lupin's checkout has the status and worktrees it had before

    Raises:
        - AssertionError when lupin's checkout changed
    """
    email, password = read_test_account()
    wait_for_health()
    work        = Path( work ) / secrets.token_hex( 3 )
    built       = build_test_account_root( work, email )
    kernel_home = tempfile.mkdtemp( prefix="uhw-kernel-" )
    held_socket = os.environ.get( SOCKET_VARIABLE )
    os.environ[ SOCKET_VARIABLE ] = str( Path( kernel_home ) / ".lupin" / "kernel" / "kernel.sock" )
    try:
        with require_checkout_unchanged():
            yield { "work": work, "built": built, "kernel_home": kernel_home, "email": email, "password": password }
    finally:
        if held_socket is None: os.environ.pop( SOCKET_VARIABLE, None )
        else:                   os.environ[ SOCKET_VARIABLE ] = held_socket
        shutil.rmtree( kernel_home, ignore_errors=True )


def start_in( home, name, launch=KERNEL_LAUNCH ):
    """
    Start one kernel on the held copy and home, its output in a folder of its own.

    Ensures:
        - returns the context of `start_kernel`; the kernel answers `lupin kernel status` when it is entered

    Raises:
        - nothing
    """
    folder = home[ "work" ] / name
    folder.mkdir( parents=True, exist_ok=True )
    return start_kernel( folder, home[ "built" ], home[ "kernel_home" ], launch=launch )


def read_process_id( home, persona_id ):
    """Ensures: the persona's `process_id` as the registry file holds it, or None."""
    path = Path( home[ "kernel_home" ] ) / ".lupin" / "kernel" / "registry.json"
    rows = json.loads( path.read_text( encoding="utf-8" ) )[ "rows" ]
    return next( ( row.get( "process_id" ) for row in rows if row[ "persona_id" ] == persona_id ), None )


def end_left_engine( process_id ):
    """
    End an engine a killed kernel left behind, as systemd would end the unit's group.

    Ensures:
        - returns True when the engine ended on its own within `ENGINE_SECONDS`, False when its group was killed

    Raises:
        - nothing
    """
    if process_id is None: return True
    deadline = time.monotonic() + ENGINE_SECONDS
    while time.monotonic() < deadline:
        try:
            os.kill( process_id, 0 )
        except ProcessLookupError:
            return True
        time.sleep( 1 )
    with contextlib.suppress( ProcessLookupError ): os.killpg( process_id, signal.SIGKILL )
    return False


def wait_for_death( kernel ):
    """
    Wait for the patched kernel to kill itself at the ledger's write.

    Ensures:
        - returns once the kernel process ended by SIGKILL

    Raises:
        - pytest.fail.Exception when it did not end within `KILL_SECONDS`, or ended otherwise
    """
    deadline = time.monotonic() + KILL_SECONDS
    while kernel[ "process" ].poll() is None:
        if time.monotonic() > deadline: pytest.fail( f"the patched kernel did not reach the ledger's write within {KILL_SECONDS} seconds" )
        time.sleep( 0.5 )
    assert kernel[ "process" ].returncode == -signal.SIGKILL, f"the kernel ended with {kernel[ 'process' ].returncode}, not at the kill"


def read_records_of( row, kind, after=0 ):
    """Ensures: the data of the persona's records of that kind, after its first `after` records."""
    return [ envelope[ "data" ] for envelope in read_envelopes( get_log_directory( row ) )[ after: ] if envelope[ "kind" ] == kind ]


def wait_for_record_after( row, kind, after, seconds=SOCKET_SECONDS ):
    """
    Poll the persona's log until a record of the kind follows its first `after` records.

    Ensures:
        - returns the data of the records of that kind after `after`, once there is one

    Raises:
        - pytest.fail.Exception when none is written within `seconds`
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        found = read_records_of( row, kind, after )
        if found: return found
        time.sleep( 1 )
    pytest.fail( f"no {kind} in the persona's log after the start within {seconds} seconds" )


def read_kernel_records( home, kind, persona_id ):
    """
    Read the kernel log's records of the kind for one persona, across every run on the home.

    A persona with no session writes its socket's records to the kernel's log, with its identifier added.

    Ensures:
        - returns the data of those records, oldest first; an absent log gives an empty list

    Raises:
        - nothing
    """
    directory = Path( home[ "kernel_home" ] ) / ".lupin" / "kernel" / "log"
    if not directory.exists(): return []
    return [ envelope[ "data" ] for envelope in read_envelopes( directory ) if envelope[ "kind" ] == kind and envelope[ "data" ].get( "persona_id" ) == persona_id ]


def wait_for_kernel_record( home, kind, persona_id, after, seconds=SOCKET_SECONDS ):
    """
    Poll the kernel's log until the persona has more than `after` records of the kind.

    Ensures:
        - returns once such a record is written

    Raises:
        - pytest.fail.Exception when none is written within `seconds`
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if len( read_kernel_records( home, kind, persona_id ) ) > after: return
        time.sleep( 1 )
    pytest.fail( f"no {kind} for the persona in the kernel's log within {seconds} seconds" )


@run_with_one_rerun
@pytest.mark.xfail( raises=NotRedeliveredYet, strict=True, reason="Phase 1: Lupin holds nothing a kernel persona's catch-up can fetch, until the Move clock" )
def test_inbox_4_a_kernel_killed_at_the_ledgers_write_is_started_again_and_the_next_message_wakes_the_persona( tmp_path ):
    """
    Inbox-4 on the test VM: the kernel killed at `Ledger.acknowledge`, then started again.

    The second kernel is a plain process on the same home.

    Ensures:
        - the killed message reached the engine's stdin and `inbox.json` does not hold its identifier
        - the kernel started again on the same home answers, and a second message wakes the persona and is answered
        - the catch-up runs after that wake and writes `socket.caught_up`
        - the killed message is written once more after the waking turn; until the Move clock this is `NotRedeliveredYet`

    Raises:
        - AssertionError when any line but the redelivery fails
        - NotRedeliveredYet when only the redelivery fails
    """
    with hold_test_account_home( tmp_path ) as home:
        with start_in( home, "killed", KILL_LAUNCH ) as kernel:
            row        = spawn_the_chief_of_staff()
            persona_id = row[ "persona_id" ]
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( home[ "email" ], home[ "password" ] ) as client:
                killed = speak_to_persona( client, row, f"{KILL_MARKER} {WORDS}" )
            wait_for_death( kernel )
            stdin = read_records_of( row, "engine.stdin" )
            assert any( KILL_MARKER in data[ "raw" ][ "message" ][ "content" ] for data in stdin ), "the killed message never reached the engine"
            assert killed not in read_ledger_text( row ), "inbox.json holds the killed message: the kill came too late, a fault of the test"
            assert killed not in [ data[ "notification_id" ] for data in read_records_of( row, "inbox.written" ) ]
            ended_alone = end_left_engine( read_process_id( home, persona_id ) )
        before = len( read_envelopes( get_log_directory( row ) ) )
        with start_in( home, "started-again" ):
            try:
                with SignedInClient( home[ "email" ], home[ "password" ] ) as client:
                    waking = speak_to_persona( client, row, WORDS )
                    later  = wait_for_posted_after( row, before )                      # a wake that raised would post nothing: a failed run
                assert waking in [ data[ "notification_id" ] for data in read_records_of( row, "inbox.written", before ) ]
                wait_for_record_after( row, "socket.caught_up", before )                  # the catch-up after the successful wake (row 250)
                written = [ data[ "notification_id" ] for data in read_records_of( row, "inbox.written", before ) ]
                assert written.count( killed ) <= 1, "the killed message was written twice"
                print( f"the engine the killed kernel left ended on its own: {ended_alone}; records after the start: {len( later )}" )
                if killed not in written: raise NotRedeliveredYet( "the killed message was not written again after the waking turn" )
                assert written.index( killed ) > written.index( waking ), "the killed message was written before the waking message's turn"
            finally:
                stop_persona( persona_id )


@run_with_one_rerun
def test_inbox_4_a_deleted_ledger_is_rebuilt_at_the_waking_message_and_nothing_acknowledged_is_written_again( tmp_path ):
    """
    Inbox-4 on the test VM: `inbox.json` deleted between two kernels, then a waking message.

    Ensures:
        - no `inbox.rebuilt` is written before the wake; one is written at it, finding the first message's identifier
        - the rebuilt ledger holds the first message, which is not written again, and the waking message once

    Raises:
        - AssertionError when any of these does not hold
    """
    with hold_test_account_home( tmp_path ) as home:
        with start_in( home, "first" ):
            row        = spawn_the_chief_of_staff()
            persona_id = row[ "persona_id" ]
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( home[ "email" ], home[ "password" ] ) as client:
                start = len( read_envelopes( get_log_directory( row ) ) )
                first = speak_to_persona( client, row, WORDS )
                wait_for_posted_after( row, start )
            assert first in read_ledger_text( row )
        ( get_log_directory( row ).parent / "inbox.json" ).unlink()
        before    = len( read_envelopes( get_log_directory( row ) ) )
        connected = len( read_kernel_records( home, "socket.connected", persona_id ) )
        with start_in( home, "started-again" ):
            try:
                wait_for_kernel_record( home, "socket.connected", persona_id, connected )       # sessionless: the socket's records go to the kernel's log
                assert read_records_of( row, "inbox.rebuilt", before ) == [], "the ledger was rebuilt before the wake"
                with SignedInClient( home[ "email" ], home[ "password" ] ) as client:
                    waking = speak_to_persona( client, row, WORDS )
                    wait_for_posted_after( row, before )
                rebuilt = read_records_of( row, "inbox.rebuilt", before )
                assert len( rebuilt ) == 1 and rebuilt[ 0 ][ "ids_found" ] >= 1 and rebuilt[ 0 ][ "from_log_lines" ] >= 1, rebuilt
                written = [ data[ "notification_id" ] for data in read_records_of( row, "inbox.written", before ) ]
                assert first not in written and written.count( waking ) == 1, written
                ledger = json.loads( read_ledger_text( row ) )
                assert ledger[ "acknowledged" ].count( first ) == 1 and ledger[ "acknowledged" ].count( waking ) == 1
            finally:
                stop_persona( persona_id )
