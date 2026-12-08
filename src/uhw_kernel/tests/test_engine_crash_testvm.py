"""
Lifecycle-4 on the test VM: the real engine killed in a turn, three times in ten minutes.

The kernel runs as a plain process on a clone of lupin's checkout (`test_kernel_testvm.kernel`). Each kill is made in a
turn. The test sends a long turn of plain text and waits for that envelope's `inbox.written`, the turn not yet ended. It
then kills the engine's process group with SIGKILL, as the kernel kills an engine. A kill that finds the turn already
ended is retried, not counted. Tests are marked `testvm` and deselected by default; one kernel runs on the host at a time.

The writer of `session.resumed { reason: crash }` comes in a later wave of Kernel-7. Until it is built, the test raises
`ResumedNotWrittenYet` at its last line, a strict expected failure, after every other clause is asserted. The cards Lupin
stored on port 8000 are not counted here, for want of a reader of them. The test asserts instead that no card to Rick was
recorded as undelivered.
"""
import contextlib
import json
import os
import signal
import time

import pytest

from uhw_kernel.tests.test_inbound_testvm import get_log_directory
from uhw_kernel.tests.test_kernel_testvm import KERNEL_HOME, kernel, read_envelopes, read_records, run_command, spawn_the_chief_of_staff, stop_persona   # noqa: F401 (`kernel` is the fixture)

pytestmark = pytest.mark.testvm

LONG_TURN      = "Write, in plain text and with no tool, a numbered list of two hundred short sentences about rivers, one per line."
SHORT_TURN     = "Reply with the single word received, and nothing else. Use no tool."
WRITTEN_SECONDS = 120        # how long a sent message may take to be written to the engine
CRASH_SECONDS  = 60          # how long the kernel may take to record a crash after the kill
TURN_SECONDS   = 240
KILL_TRIES     = 3           # kills that find the turn ended are retried this many times


class ResumedNotWrittenYet( AssertionError ):
    """`session.resumed { reason: crash }` was not written: its writer comes in a later wave."""


def read_row( persona_id ):
    """Ensures: the persona's row as `lupin persona list --json` gives it."""
    code, out, err = run_command( "persona", "list", "--json" )
    assert code == 0, err
    return next( row for row in json.loads( out )[ "rows" ] if row[ "persona_id" ] == persona_id )


def send( persona_id, text ):
    """Ensures: the send route's answer, `{ message_id, disposition, queued_position }`."""
    code, out, err = run_command( "persona", "send", persona_id, text, "--json" )
    assert code == 0, err
    return json.loads( out )


def read_after( row, start, kind ):
    """Ensures: the envelopes of the kind after the persona log's first `start` envelopes."""
    return [ envelope for envelope in read_envelopes( get_log_directory( row ) )[ start: ] if envelope[ "kind" ] == kind ]


def has_turn_ended( row, start ):
    """Ensures: True when a turn ended with a result after `start` (busy to idle, no exit)."""
    return any( envelope[ "data" ][ "from" ] == "busy" and envelope[ "data" ][ "to" ] == "idle" and envelope[ "data" ][ "reason" ] != "process exit"
                for envelope in read_after( row, start, "session.state" ) )


def wait_for( condition, seconds, what ):
    """
    Poll a condition once a second.

    Ensures:
        - returns once `condition()` is true

    Raises:
        - pytest.fail.Exception when it is not true within `seconds`
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition(): return
        time.sleep( 1 )
    pytest.fail( f"{what} within {seconds} seconds" )


def kill_in_turn( row ):
    """
    Make one kill in a turn and return its message's identifier and the crash's record.

    Ensures:
        - the long turn's envelope was written (`inbox.written`), the turn had not ended, and the engine's process group was killed with SIGKILL
        - `session.crashed { in_turn: true, signal: 9 }` follows; a kill that found the turn ended is retried, never counted

    Raises:
        - pytest.fail.Exception when no kill lands in a turn within `KILL_TRIES` tries
    """
    persona_id = row[ "persona_id" ]
    for _ in range( KILL_TRIES ):
        start      = len( read_envelopes( get_log_directory( row ) ) )
        message_id = send( persona_id, LONG_TURN )[ "message_id" ]
        wait_for( lambda: any( envelope[ "data" ][ "notification_id" ] == message_id for envelope in read_after( row, start, "inbox.written" ) ),
                  WRITTEN_SECONDS, "the long turn was not written" )
        process_id = read_row( persona_id )[ "process_id" ]
        if has_turn_ended( row, start ) or process_id is None: continue
        with contextlib.suppress( ProcessLookupError ): os.killpg( process_id, signal.SIGKILL )
        wait_for( lambda: read_after( row, start, "session.crashed" ) or has_turn_ended( row, start ), CRASH_SECONDS, "neither a crash nor a result followed the kill" )
        crashed = read_after( row, start, "session.crashed" )
        if not crashed: continue                                                   # the turn ended first: retried, not counted
        assert crashed[ 0 ][ "data" ][ "in_turn" ] is True and crashed[ 0 ][ "data" ][ "signal" ] == 9, crashed[ 0 ][ "data" ]
        return message_id, crashed[ 0 ][ "data" ]
    pytest.fail( f"no kill landed in a turn in {KILL_TRIES} tries" )


@pytest.mark.xfail( raises=ResumedNotWrittenYet, strict=True, reason="Kernel-7: `session.resumed { reason: crash }` is G3's writer, a later wave" )
def test_lifecycle_4_a_kill_in_a_turn_the_return_on_the_same_conversation_and_three_kills_hold_the_persona( kernel ):
    """
    Lifecycle-4 on the real engine.

    Ensures:
        - each kill in a turn writes `session.crashed { in_turn: true, signal: 9 }`
        - the next message starts the engine on the same conversation; its envelope opens with the crash block carrying the
          interrupted text, and the interrupted envelope's identifier has one `inbox.written`, from before the crash
        - three kills inside ten minutes: `session.crash_looping`, the row's `crash_looping`, and a fourth message answered
          `held_crash_looping` with its `queued_position` and no new process; no card to Rick recorded as undelivered
        - `session.resumed { reason: crash }` was written at the return (until its writer is built, `ResumedNotWrittenYet`)

    Raises:
        - AssertionError when any clause fails
    """
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        conversation = read_row( persona_id )[ "conversation_id" ]
        killed, _    = kill_in_turn( row )
        start        = len( read_envelopes( get_log_directory( row ) ) )
        returned     = send( persona_id, SHORT_TURN )[ "message_id" ]
        wait_for( lambda: has_turn_ended( row, start ), TURN_SECONDS, "the returning turn did not end" )
        stdin = [ envelope[ "data" ][ "raw" ][ "message" ][ "content" ] for envelope in read_after( row, start, "engine.stdin" ) ]
        assert len( stdin ) == 1, f"the engine received {len( stdin )} envelopes after the crash, not one"
        assert " crashed signal 9]" in stdin[ 0 ].split( "\n\n" )[ 0 ] + stdin[ 0 ] and LONG_TURN in stdin[ 0 ], stdin[ 0 ][ :400 ]
        assert stdin[ 0 ].index( "crashed signal 9]" ) < stdin[ 0 ].index( SHORT_TURN )
        assert read_row( persona_id )[ "conversation_id" ] == conversation
        written = [ envelope[ "data" ][ "notification_id" ] for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "inbox.written" ]
        assert written.count( killed ) == 1 and written.index( killed ) < written.index( returned ), "the interrupted turn was run again"
        resumed = [ envelope[ "data" ] for envelope in read_after( row, start, "session.resumed" ) ]
        kill_in_turn( row )
        kill_in_turn( row )
        looping = [ envelope[ "data" ] for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "session.crash_looping" ]
        assert len( looping ) == 1 and looping[ 0 ][ "notified" ] is False, looping                  # the test VM's persona has no manager (detail 3)
        assert read_row( persona_id )[ "crash_looping" ] is True
        spawned = len( [ envelope for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "session.spawned" ] )
        held    = send( persona_id, SHORT_TURN )
        assert held[ "disposition" ] == "held_crash_looping" and held[ "queued_position" ] >= 1, held
        time.sleep( 10 )
        assert read_row( persona_id )[ "process_id" ] is None
        assert len( [ envelope for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == "session.spawned" ] ) == spawned, "a fourth start"
        undelivered = [ data for kind, data in read_records( KERNEL_HOME / "log" ) if kind == "advice.undelivered" and data.get( "persona_id" ) == persona_id ]
        assert undelivered == [], undelivered
        if not [ data for data in resumed if data[ "reason" ] == "crash" ]: raise ResumedNotWrittenYet( "no session.resumed { reason: crash } at the return" )
    finally:
        stop_persona( persona_id )
