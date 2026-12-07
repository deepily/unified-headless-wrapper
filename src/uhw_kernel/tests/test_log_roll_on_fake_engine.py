"""
Log-2's first half and Console-2's roll: the log's roll driven by a fake engine, and the watch following across it.

Both tests run turns on the scripted engine through a real `SessionLog`, built from a copy of the kernel's settings with
`kernel log segment max megabytes` at 1, its lowest bound, and `kernel log persona max megabytes` at 2, the least the start
accepts (Kernel-7 plan, detail 17). Log-2 (F1) drives the log past the segment size and across a local midnight and reads the
chain of the two new segments. Console-2's roll (F2) follows the log with `watch()` while a size roll is forced and reads the
numbered texts back, none missing and none twice. Log-2's second half, Lupin's tailer, is proved after the relocation (open
decision 3). No test here touches a server.
"""
import asyncio
import configparser
import io
import json
import re
import threading
import time
from pathlib import Path

from uhw_kernel.config.kernel_settings import HOST_CLASS, read_kernel_settings
from uhw_kernel.events import InboundMessage, SessionState
from uhw_kernel.session import DISPOSITION_WRITTEN
from uhw_kernel.session_log import SEGMENT_SUFFIX, LogSettings, SessionLog
from uhw_kernel.tests.test_session import ZONE, FixedClock, Harness, wait_until
from uhw_kernel.tests.test_session_log import FakeClock
from uhw_kernel.watch import watch

PERSONA_ID      = "a1b2c3d4"
PADDING_BYTES   = 300 * 1024                  # each envelope's padding: four turns pass a 1 MB segment
NUMBERED_ROW    = re.compile( r" said: line (\d+)$" )
ENVELOPE_NUMBER = re.compile( r"number:(\d+) z" )
FOLLOW_SECONDS  = 30


def read_settings_copy():
    """
    Read the log's settings from a copy of the baseline settings with the segment at 1 MB and the persona cap at 2 MB.

    Requires:
        - `fixtures/kernel_settings_baseline.ini` beside this file holds a `Lupin: Baseline` section

    Ensures:
        - the copy passes `read_kernel_settings`, the start's own reader and checker, cross-setting bounds included
        - returns the `LogSettings` the start builds from those values (`__main__.map_runtime_settings`)

    Raises:
        - ConfigurationError if the copy is refused
    """
    parser = configparser.ConfigParser()
    parser.read( Path( __file__ ).parent / "fixtures" / "kernel_settings_baseline.ini" )
    pairs  = { **dict( parser.items( "Lupin: Baseline" ) ), HOST_CLASS: "test",
               "kernel log segment max megabytes": "1", "kernel log persona max megabytes": "2" }
    values = read_kernel_settings( pairs )
    return LogSettings( values[ "kernel log segment max megabytes" ], values[ "kernel log frame max kilobytes" ] )


def build_numbered_message( number ):
    """
    Build an inbound message that asks the scripted engine for the text `line <number>`, padded to fill the segment.

    Ensures:
        - the text opens with the directive `number:<number>`, followed by padding that holds no digit
        - the message id is distinct for each number

    Raises:
        - nothing
    """
    return InboundMessage( PERSONA_ID, f"n-number-{number}", "voice", "web", f"number:{number} " + "z" * PADDING_BYTES, False, FixedClock().time() )


async def run_numbered_turns( harness, numbers, clock=None, step_before=None ):
    """
    Run one turn for each number on the scripted engine, one at a time.

    Requires:
        - the harness's session is started and writes to a started `SessionLog`
        - `step_before` is None or maps a number to the seconds `clock` is stepped before that number's turn

    Ensures:
        - each turn is written to an idle session and has ended, the session idle again, before the next is delivered

    Raises:
        - AssertionError if the session is not idle within `wait_until`'s bound, or a turn is not written at once
    """
    for number in numbers:
        await wait_until( lambda: harness.session.state == SessionState.idle )
        if step_before is not None and number in step_before: clock.step( step_before[ number ] )
        assert await harness.session.deliver( build_numbered_message( number ) ) == DISPOSITION_WRITTEN
        await wait_until( lambda: harness.session.state == SessionState.idle )


def open_harness_log( tmp_path, folder, clock ):
    """
    Build a scripted-engine harness whose session and inbox write to one real `SessionLog`.

    Ensures:
        - returns ( harness, log ); the log is built from the settings copy and is not yet started

    Raises:
        - ConfigurationError if the settings copy is refused
    """
    harness = Harness( tmp_path )
    log     = SessionLog( folder, PERSONA_ID, read_settings_copy(), clock=clock, zone=ZONE )
    return harness, log


def count_numbered_rows( printed ):
    """Ensures: returns how many rows printed so far carry a numbered text."""
    return sum( 1 for row in printed.getvalue().splitlines() if NUMBERED_ROW.search( row ) )


def read_segment_lines( folder ):
    """
    Ensures: returns { segment name: [ parsed records ] } for every segment in `folder`, in name order.
    """
    return { path.name: [ json.loads( line ) for line in path.read_text().splitlines() ]
             for path in sorted( folder.glob( "*" + SEGMENT_SUFFIX ) ) }


def test_log_2_a_fake_engine_past_the_segment_size_and_across_a_local_midnight_leaves_two_chained_segments( tmp_path ):
    """
    Log-2, its first half (Kernel-7 plan, F1): the size roll and the day roll on a fake engine, each segment naming the one before.

    Requires:
        - tmp_path is a writable directory

    Ensures:
        - the settings copy sets the segment at 1 MB and is accepted by the start's checker
        - turns on the scripted engine fill the first segment past 1 MB, and a turn after a local midnight opens a third
        - exactly three segments exist: the start's, then one by `size`, then one by `day`
        - each new segment's first line is `log.segment` whose `previous_segment` names the segment before it and whose
          `first_sequence` follows the last sequence of that segment
        - the segment rolled by size follows one that holds at least 1 MB; the day's segment is named by the new local date

    Raises:
        - AssertionError when a segment, its reason or its chain differs
    """
    folder = tmp_path / "log"
    clock  = FakeClock( "2026-12-01T23:50:00" )                                            # ten minutes before a local midnight

    async def go():
        """
        Ensures: six numbered turns run; the clock passes local midnight before the sixth.
        """
        harness, log = open_harness_log( tmp_path, folder, clock )
        await log.start()
        harness.log = harness.session.collab.log = log
        await harness.session.start()
        await run_numbered_turns( harness, range( 1, 7 ), clock=clock, step_before={ 6: 20 * 60 } )
        await harness.session.stop()
        await log.close()

    asyncio.run( go() )
    segments = read_segment_lines( folder )
    names    = list( segments )
    assert len( names ) == 3, names
    headers  = [ segments[ name ][ 0 ] for name in names ]
    assert [ header[ "kind" ] for header in headers ] == [ "log.segment" ] * 3
    assert [ header[ "data" ][ "reason" ] for header in headers ] == [ "start", "size", "day" ]
    assert [ header[ "data" ][ "previous_segment" ] for header in headers ] == [ None, names[ 0 ], names[ 1 ] ]
    for before, header in zip( names, headers[ 1: ] ):
        assert header[ "data" ][ "first_sequence" ] == segments[ before ][ -1 ][ "sequence" ] + 1
    assert ( folder / names[ 0 ] ).stat().st_size >= 1024 * 1024
    assert names[ 0 ].startswith( "2026.12.01-" ) and names[ 1 ].startswith( "2026.12.01-" ) and names[ 2 ].startswith( "2026.12.02-" )
    texts = [ record[ "data" ][ "raw" ][ "result" ][ "response" ] for name in names for record in segments[ name ]
              if record[ "kind" ] == "engine.frame" and record[ "data" ][ "event_kind" ] == "result" ]
    assert texts == [ f"line {number}" for number in range( 1, 7 ) ]                       # the fake engine wrote every turn's text


def test_console_2_the_watch_following_a_live_log_prints_every_numbered_text_once_across_a_forced_roll( tmp_path ):
    """
    Console-2, the roll (Kernel-7 plan, F2; the stop table's line): `watch()` follows the log while a size roll is forced.

    Requires:
        - tmp_path is a writable directory

    Ensures:
        - `watch()` is called directly in the `everything` view and follows the log from before the first turn
        - the scripted engine writes the texts "line 1" to "line N" on both sides of a roll forced by size on the settings copy
        - the printed rows that carry a numbered text, taken in order, are exactly lines 1 to N, none missing and none twice
        - the envelopes that asked for them are printed once each, in the same order

    Raises:
        - AssertionError when a numbered text is missing, repeated or out of order, or when no roll fell between them
    """
    folder  = tmp_path / "log"
    numbers = range( 1, 9 )
    printed = io.StringIO()
    folder.mkdir()
    follower = threading.Thread( target=watch, args=( folder, ), kwargs={ "view": "everything", "follow": True, "out": printed }, daemon=True )
    follower.start()                                                                       # following before the log's first line

    async def go():
        """
        Ensures: eight numbered turns run on the scripted engine while the watch follows.
        """
        harness, log = open_harness_log( tmp_path, folder, time )
        await log.start()
        harness.log = harness.session.collab.log = log
        await harness.session.start()
        await run_numbered_turns( harness, numbers )
        await harness.session.stop()
        await log.close()

    asyncio.run( go() )
    deadline = time.monotonic() + FOLLOW_SECONDS
    while time.monotonic() < deadline and count_numbered_rows( printed ) < len( numbers ): time.sleep( 0.05 )
    time.sleep( 0.5 )                                                                      # a repeat, were there one, would print now
    rows     = printed.getvalue().splitlines()
    numbered = [ int( NUMBERED_ROW.search( row ).group( 1 ) ) for row in rows if NUMBERED_ROW.search( row ) ]
    assert numbered == list( numbers ), numbered
    envelopes = [ int( found.group( 1 ) ) for found in ( ENVELOPE_NUMBER.search( row ) for row in rows ) if found ]
    assert envelopes == list( numbers ), envelopes                                         # each turn's envelope, too, once and in order
    segments = read_segment_lines( folder )
    reasons  = [ records[ 0 ][ "data" ][ "reason" ] for records in segments.values() ]
    assert reasons[ 0 ] == "start" and "size" in reasons[ 1: ], reasons
    holding  = [ { record[ "data" ][ "raw" ][ "result" ][ "response" ] for record in records
                   if record[ "kind" ] == "engine.frame" and record[ "data" ][ "event_kind" ] == "result" } for records in segments.values() ]
    assert holding[ 0 ] and holding[ -1 ] and holding[ 0 ].isdisjoint( holding[ -1 ] )     # numbered texts on both sides of the roll
