"""
The human's two cards of the kernel's own life.

One is posted at a plain stop, one at every start but the first.

The stop's card is posted once the drain has ended, with its counts, and is posted, not abandoned.
The start's card names the start's reason, read from `start_reason`, and counts the rows once the take-overs have run.
The kernel serves on fakes: a fake door answers each card, and a stand-in host adopts and stops.
No test here reads a card as Lupin stored it; that is Lifecycle-3's clause on the test VM.
"""
import asyncio
import os
import signal
import tempfile
import types
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel.kernel_service import START_REASONS, build_start_card, build_stop_card, prepare_service, serve_kernel
from uhw_kernel.tests.test_kernel_service import build_fields, build_row, build_state, build_store, read_kernel_log

ZONE = ZoneInfo( "America/New_York" )


def test_the_stop_card_is_in_the_specs_words_at_low_priority_with_no_fourth_field():
    """Verify the stop's card: the spec's sentence, priority `low`, type `info`, nothing else."""
    assert build_stop_card( 2, 1 ) == { "message": "Kernel stopping: 2 personas drained, 1 cut.", "priority": "low", "type": "info" }


@pytest.mark.parametrize( "reason", START_REASONS )
def test_the_start_card_names_each_of_the_five_reasons_and_its_three_counts( reason ):
    """
    Verify the start's card for each reason.

    Ensures:
        - the spec's sentence, the local time as `kernel_clock.format_time` writes it, the reason in brackets and the three counts
        - priority `low`, type `info`
    """
    card = build_start_card( 1765152000, ZONE, reason, 2, 3, 1 )
    assert card == { "message": f"Kernel restarted at 2025-12-07T19:00:00-05:00 ({reason}): 2 personas reattached, 3 resume on their next message, 1 crash-looping.",
                     "priority": "low", "type": "info" }


def serve_on_fakes( start_reason, rows, reattach, adopted, stop_signal, outcomes=() ):
    """
    Serve a kernel on fakes, stop it by `stop_signal`, and return the cards it posted.

    Requires:
        - rows are planted registry rows; reattach names the rows the start's plan takes over, each adopted as `adopted` says
        - outcomes are the stop outcomes the stand-in host returns, one for each session, at a plain stop

    Ensures:
        - returns ( reason, cards, context ): each card the door answered, as its query, in the order posted

    Raises:
        - nothing
    """
    home  = tempfile.mkdtemp()
    store, sent = build_store()
    state = build_state()
    cards = []

    async def door( address, headers, method, timeout ):
        """Ensures: records the card's query and answers it delivered."""
        cards.append( dict( parse_qsl( urlsplit( address ).query ) ) )
        return ( 200, { "status": "queued", "delivered": True } )
    state.card_poster.send = door
    context = prepare_service( state, home, store=store )
    for row in rows: context.registry.rows[ row.persona_id ] = row
    context.plan[ "reattach" ]       = { persona_id: {} for persona_id in reattach }
    context.plan[ "resume_pending" ] = [ row.persona_id for row in rows if row.persona_id not in reattach and row.state != "closed" ]
    fields   = { **build_fields(), "start_reason": start_reason }
    sessions = { f"s{index}": object() for index in range( len( outcomes ) ) }
    waiting  = list( outcomes )

    async def adopt( row, descriptors ):
        """Ensures: the take-over's answer as planted."""
        return adopted[ row.persona_id ]

    async def stop_for_kernel( row, drain_seconds, grace_seconds ):
        """Ensures: the next planted outcome."""
        return waiting.pop( 0 )

    async def wait_for_stop( stop ):
        """Ensures: ends at the stop."""
        await stop.wait()

    async def close_sockets():
        """Ensures: nothing; the sockets are stand-ins."""

    unused = lambda *arguments: None
    host   = types.SimpleNamespace( sessions=sessions, use_scope=False, read_settings=lambda: {}, adopt=adopt, stop_for_kernel=stop_for_kernel,
                                    write_persona_record=unused, resolve_requests=unused, provision=unused, begin_dismissal=unused, begin_respin=unused,
                                    has_room_to_wake=unused, deliver=unused, build_capacity=unused, build_quota=unused, run_memory_sampler=wait_for_stop,
                                    close_sockets=close_sockets, start_open_sockets=unused, run_memento_verify=lambda now: { "due": [] } )
    context.registry.get_row = lambda persona_id, rows=context.registry.rows: rows.get( persona_id, types.SimpleNamespace( persona_id=persona_id ) )

    async def scenario():
        """Ensures: the kernel served until ready, was signalled and ended."""
        task = asyncio.create_task( serve_kernel( state, fields, context, home, host=host, sender_timeout_seconds=5 ) )
        while not [ item for item in sent if item[ 0 ] == "READY=1\n" ]: await asyncio.sleep( 0.02 )
        os.kill( os.getpid(), stop_signal )
        return await asyncio.wait_for( task, 10 )

    reason = asyncio.run( scenario() )
    return reason, cards, context


def test_a_plain_stop_posts_one_card_after_the_drain_with_its_counts_and_it_is_not_abandoned():
    """
    Verify the plain stop's one card.

    Ensures:
        - on a first start no start card is posted
        - after the drain one card says two drained and one cut, at priority `low`; the killed outcome is in neither count
        - no `advice.undelivered` is written
    """
    reason, cards, context = serve_on_fakes( None, [], [], {}, signal.SIGTERM, outcomes=( "drained", "cut", "drained", "killed" ) )
    assert reason == "stop"
    assert [ ( card[ "message" ], card[ "priority" ], card[ "type" ] ) for card in cards ] == [ ( "Kernel stopping: 2 personas drained, 1 cut.", "low", "info" ) ]
    assert [ line for line in read_kernel_log( context ) if line[ "kind" ] == "advice.undelivered" ] == []


def test_a_restart_of_the_unit_posts_no_stop_card():
    """Verify SIGUSR1, the unit's restart, posts no card: only a plain stop has one."""
    reason, cards, context = serve_on_fakes( None, [], [], {}, signal.SIGUSR1 )
    assert reason == "restart" and cards == []


def test_a_start_that_is_not_the_first_posts_its_card_with_the_reason_and_the_counts_after_the_take_overs():
    """
    Verify the start's card counts what the take-overs left.

    Two rows are planned `reattach`; one take-over fails and so resumes later. One row is `resume_pending`.
    Two rows carry `crash_looping`, one of them closed, which is not counted.

    Ensures:
        - one card: `(watchdog)`, 1 reattached, 2 resume on their next message, 1 crash-looping, at priority `low`
    """
    rows = [ build_row( "aaaa0001", process_id=11, state="busy" ), build_row( "aaaa0002", process_id=12 ), build_row( "aaaa0003", crash_looping=True ),
             build_row( "aaaa0004", state="closed", crash_looping=True ) ]
    reason, cards, context = serve_on_fakes( "watchdog", rows, [ "aaaa0001", "aaaa0002" ], { "aaaa0001": True, "aaaa0002": False }, signal.SIGUSR1 )
    assert reason == "restart" and len( cards ) == 1
    message = cards[ 0 ][ "message" ]
    assert message.startswith( "Kernel restarted at " ) and cards[ 0 ][ "priority" ] == "low"
    assert message.endswith( " (watchdog): 1 personas reattached, 2 resume on their next message, 1 crash-looping." ), message
