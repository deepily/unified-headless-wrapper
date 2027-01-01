"""
What a kernel restart loses, and the card that says so until it is accepted.

The log holds no message text, so the card names the kind, the channel and the sender of each message.
Nothing is queued again.
"""
import asyncio
import json
import types
from pathlib import Path

import pytest

from uhw_kernel import manager_advice
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.events import InboundMessage
from uhw_kernel.inbox import find_lost_arrivals
from uhw_kernel.log.segment_reader import read_records_newest_first
from uhw_kernel.session_log import is_durable_kind
from uhw_kernel.tests.test_inbox import ZONE, at, make_inbox, make_dm, make_voice
from uhw_kernel.tests.test_persona_host import Kit, plant_row


def received( notification_id, kind="voice", channel="voice", sender="web", second=0 ):
    """
    Ensures:
        - gives back what its name says: received
    """
    return { "kind": "inbox.received", "timestamp": f"2026-12-01T13:00:{second:02d}.000000-05:00",
             "data": { "notification_id": notification_id, "kind": kind, "channel": channel, "sender": sender } }


def outcome( kind, notification_id ):
    """
    Ensures:
        - gives back what its name says: outcome
    """
    return { "kind": kind, "timestamp": "2026-12-01T13:00:30.000000-05:00", "data": { "notification_id": notification_id } }


def test_an_arrival_is_durable_in_the_log():
    """
    Ensures:
        - an arrival is durable in the log
    """
    assert is_durable_kind( "inbox.received" )


def test_the_log_holds_the_sender_and_no_message_text( tmp_path ):
    """
    Ensures:
        - the log holds the sender and no message text
    """
    inbox, box = make_inbox( tmp_path )
    message     = make_voice( text="SECRET-WORDS" )
    message.raw = { "actor": "operator:rick", "disposition": "waking", "message": "SECRET-WORDS" }
    inbox.receive( message, "live" )
    data = box.records[ 0 ][ 1 ]
    assert data[ "raw" ] == { "actor": "operator:rick", "disposition": "waking" } and data[ "sender" ] == "voice"
    assert "SECRET-WORDS" not in json.dumps( box.records )
    message = InboundMessage( message.persona_id, "n9", "broadcast", None, "SECRET-WORDS", False, at( "2026-12-01 13:02:11" ), broadcast_from="human", raw={ "payload": { "body": "SECRET-WORDS" } } )
    inbox.receive( message, "live" )
    assert box.records[ 1 ][ 1 ][ "raw" ] == {} and box.records[ 1 ][ 1 ][ "sender" ] == "human"


def test_the_reading_position_moves_only_when_a_message_is_written( tmp_path ):
    """
    Ensures:
        - the reading position moves only when a message is written
    """
    inbox, _ = make_inbox( tmp_path )
    message  = make_dm()
    inbox.receive( message, "live" )
    assert inbox.ledger.dm_cursor is None
    inbox.take_envelope()
    inbox.acknowledge( [ message ], 1 )
    assert inbox.ledger.dm_cursor is not None


PULLS = types.SimpleNamespace( dm_cursor="2026-12-01T12:00:00-05:00", answers_cursor=None )      # a ledger the pull reads from


def test_only_arrivals_never_written_and_not_brought_back_by_the_pull_are_lost():
    """
    Ensures:
        - only arrivals never written and not brought back by the pull are lost
    """
    records = [ received( "a", second=1 ), received( "b", second=2 ), outcome( "inbox.written", "b" ), received( "c", "dm", None, "Maria", 3 ),
                received( "d", "answer", None, None, 4 ), received( "e", second=5 ), outcome( "inbox.undelivered", "e" ), received( "f", "broadcast", None, "human", 6 ),
                received( "g", "kernel", None, None, 7 ), received( "a", second=8 ) ]
    lost = find_lost_arrivals( reversed( records ), 0.0, ZONE, PULLS )
    assert [ ( entry[ "kind" ], entry[ "channel" ], entry[ "sender" ] ) for entry in lost ] == [ ( "broadcast", None, "human" ), ( "kernel", None, None ), ( "voice", "voice", "web" ) ]          # "a" arrived again last


@pytest.mark.parametrize( "ledger, later_written, lost", [
    ( None,  False, [ "old-dm", "old-answer" ] ),                                                     # rebuilt from the log: the pull reads past both
    ( PULLS, False, [] ),                                                                             # the pull reads from before them
    ( PULLS, True,  [ "old-dm", "old-answer" ] ),                                                     # a later one was written, so the pull reads past
    ( types.SimpleNamespace( dm_cursor=None, answers_cursor=None ), False, [ "old-dm" ] ),            # a first pull starts at the present
] )
def test_a_direct_message_or_answer_the_pull_will_skip_is_lost( ledger, later_written, lost ):
    """
    Ensures:
        - a direct message or answer the pull will skip is lost
    """
    records = [ received( "old-dm", "dm", None, "Maria", 1 ), received( "old-answer", "answer", None, None, 2 ) ]
    if later_written: records += [ received( "new-dm", "dm", None, "Maria", 3 ), outcome( "inbox.written", "new-dm" ), received( "new-answer", "answer", None, None, 4 ), outcome( "inbox.written", "new-answer" ) ]
    assert [ entry[ "notification_id" ] for entry in find_lost_arrivals( reversed( records ), 0.0, ZONE, ledger ) ] == lost


def test_an_arrival_already_looked_at_is_not_counted_again():
    """
    Ensures:
        - an arrival already looked at is not counted again
    """
    records = [ received( "a", second=1 ), received( "b", second=20 ) ]
    assert [ entry[ "notification_id" ] for entry in find_lost_arrivals( reversed( records ), at( "2026-12-01 13:00:10" ), ZONE, PULLS ) ] == [ "b" ]


def test_the_card_names_how_many_and_for_each_its_kind_channel_and_sender():
    """
    Ensures:
        - the card names how many and for each its kind channel and sender
    """
    advice = manager_advice.build_lost_messages_advice( "Cass", [ { "kind": "voice", "channel": "web", "sender": "web" }, { "kind": "broadcast", "channel": None, "sender": "human" },
                                                                 { "kind": "kernel", "channel": None, "sender": None } ] )
    assert advice.level == manager_advice.ALERT
    assert advice.body == ( "Cass had 3 messages waiting when the kernel restarted; they were not kept: "
                            "voice on web from web, broadcast from human, kernel from the kernel." )
    one = manager_advice.build_lost_messages_advice( "Cass", [ { "kind": "voice", "channel": "web", "sender": "web" } ] )
    assert one.body == "Cass had 1 message waiting when the kernel restarted; it was not kept: voice on web from web."
    many = manager_advice.build_lost_messages_advice( "Cass", [ { "kind": "voice", "channel": "web", "sender": "web" } ] * 9 )
    assert many.body.count( "voice on web" ) == 5 and many.body.endswith( ", and 4 more." )


def test_a_senders_name_cannot_make_a_second_line_or_a_long_card():
    """
    Ensures:
        - a senders name cannot make a second line or a long card
    """
    advice = manager_advice.build_lost_messages_advice( "Cass", [ { "kind": "dm", "channel": None, "sender": "x\n[kernel] " + "y" * 900 } ] )
    assert "\n" not in advice.body and len( advice.body ) < 200


def write_log( kit, persona_id, records, mark=True ):
    """
    Ensures:
        - gives back what its name says: write log
    """
    folder = Path( kit.host.get_persona_directory( persona_id ) ) / "log"
    folder.mkdir( parents=True, exist_ok=True )
    ( folder / "0001.jsonl" ).write_text( "".join( json.dumps( record ) + "\n" for record in records ) )
    if mark: ( folder.parent / "arrivals-checked.json" ).write_text( json.dumps( { "checked_at": 0.0 } ) )     # looked at before
    return folder


def capture_cards( kit ):
    """
    Capture the host's cards.

    Ensures:
        - returns the list of ( card, the callback for an accepted post ) the host hands over.
    """
    posted = []
    kit.host.post_card = lambda card, on_posted=None, **context: posted.append( ( card, on_posted ) )
    return posted


def keep_ledger( kit, persona_id, dm_cursor="2026-12-01T12:00:00-05:00" ):
    """
    Ensures:
        - gives back what its name says: keep ledger
    """
    Path( kit.host.get_persona_directory( persona_id ), "inbox.json" ).write_text( json.dumps( { "acknowledged": [], "answers_cursor": None, "dm_cursor": dm_cursor, "updated_at": 0 } ) )


def look( kit ):
    """
    Ensures:
        - gives back what its name says: look
    """
    kit.host.report_lost_messages( kit.host.find_lost_messages() )


def test_each_persona_that_lost_messages_gets_a_card_until_one_is_accepted( tmp_path ):
    """
    Ensures:
        - each persona that lost messages gets a card until one is accepted
    """
    kit, = ( Kit( tmp_path ), )
    for persona_id, state in ( ( "aaaa0001", "idle" ), ( "aaaa0002", "idle" ), ( "aaaa0003", "closed" ) ): plant_row( kit, persona_id, state )
    write_log( kit, "aaaa0001", [ received( "a" ), received( "b" ) ] )
    write_log( kit, "aaaa0002", [ received( "c", "dm", None, "Maria" ) ] )
    keep_ledger( kit, "aaaa0002" )                                                    # the pull brings that one back
    folder = write_log( kit, "aaaa0003", [ received( "d" ) ] )
    posted = capture_cards( kit )
    look( kit )
    look( kit )                                                                       # the first post was never accepted, so it is said again
    assert len( posted ) == 2 and posted[ 0 ][ 0 ] == posted[ 1 ][ 0 ]
    posted[ 1 ][ 1 ]()
    look( kit )
    assert len( posted ) == 2
    assert len( list( read_records_newest_first( folder ) ) ) == 1                     # nothing is queued again and nothing is written to the log


def test_a_direct_message_a_rebuilt_ledger_skips_is_on_the_card( tmp_path ):
    """
    Ensures:
        - a direct message a rebuilt ledger skips is on the card
    """
    kit = Kit( tmp_path )
    plant_row( kit, "aaaa0001", "idle" )
    write_log( kit, "aaaa0001", [ received( "unwritten", "dm", None, "Maria" ) ] )    # and no inbox.json: it will be rebuilt from the log
    posted = capture_cards( kit )
    look( kit )
    assert len( posted ) == 1 and "dm from Maria" in posted[ 0 ][ 0 ][ "message" ]


@pytest.mark.parametrize( "delivered, said", [ ( True, [ "posted" ] ), ( False, [] ) ] )
def test_the_card_writer_tells_of_an_accepted_card_and_of_no_other( delivered, said ):
    """
    Ensures:
        - the card writer tells of an accepted card and of no other
    """
    async def go():
        """
        Ensures:
            - gives back what its name says: go
        """
        async def send( address, headers, method, timeout_seconds ):
            """
            Ensures:
                - gives back what its name says: send
            """
            return 200, { "delivered": delivered, "status": "queued" }
        poster = CardPoster( "http://localhost:8000", "someone@example.com", "key", [], send=send )
        told   = []
        poster.post_card( manager_advice.build_human_card( manager_advice.ALERT, "words" ), persona_id="a", level="alert", word="lost", on_posted=lambda: told.append( "posted" ) )
        poster.begin_serving( lambda kind, data: None, 5 )
        await poster.wait_for_posts()
        return told
    assert asyncio.run( go() ) == said


def read_mark( kit, persona_id ):
    """
    Ensures:
        - returns the persona's kept time, or None when none is kept.
    """
    path = Path( kit.host.get_persona_directory( persona_id ), "arrivals-checked.json" )
    return json.loads( path.read_text() )[ "checked_at" ] if path.exists() else None


def test_a_persona_with_no_mark_yet_gets_the_mark_and_no_card( tmp_path ):
    """
    Ensures:
        - arrivals from before they were durable are not said to be lost.
    """
    kit = Kit( tmp_path )
    plant_row( kit, "aaaa0001", "idle" )
    write_log( kit, "aaaa0001", [ received( "a" ) ], mark=False )
    posted = capture_cards( kit )
    look( kit )
    assert posted == [] and read_mark( kit, "aaaa0001" ) > 0


@pytest.mark.parametrize( "spoil, named", [
    ( lambda folder: ( folder / "0002.jsonl" ).write_text( '{"kind": "inbox.received"}\n' ), "0002.jsonl" ),      # a line with no timestamp
    ( lambda folder: ( folder / "0002.jsonl" ).mkdir(),                                      "0002.jsonl" ),      # a segment that cannot be read
] )
def test_a_bad_log_file_costs_only_that_persona_its_card( tmp_path, spoil, named ):
    """
    A bad file is recorded and the start goes on.

    Ensures:
        - a record names the file, the mark stays and the next persona gets its card.
    """
    kit = Kit( tmp_path )
    for persona_id in ( "aaaa0001", "aaaa0002" ): plant_row( kit, persona_id, "idle" )
    spoil( write_log( kit, "aaaa0001", [ received( "a" ) ] ) )
    write_log( kit, "aaaa0002", [ received( "b" ) ] )
    posted = capture_cards( kit )
    look( kit )
    assert len( posted ) == 1 and read_mark( kit, "aaaa0001" ) == 0.0
    faults = [ data for kind, data in kit.records if kind == "inbox.lost_check_failed" ]
    assert len( faults ) == 1 and faults[ 0 ][ "persona_id" ] == "aaaa0001" and faults[ 0 ][ "file" ].endswith( named )


def test_a_spoilt_mark_is_written_again_and_posts_nothing( tmp_path ):
    """
    Ensures:
        - a mark that cannot be read does not stop the start and does not stay spoilt.
    """
    kit = Kit( tmp_path )
    plant_row( kit, "aaaa0001", "idle" )
    write_log( kit, "aaaa0001", [ received( "a" ) ] )
    Path( kit.host.get_persona_directory( "aaaa0001" ), "arrivals-checked.json" ).write_text( "[]" )
    posted = capture_cards( kit )
    look( kit )
    assert posted == [] and read_mark( kit, "aaaa0001" ) > 0
    assert [ data[ "file" ].endswith( "arrivals-checked.json" ) for kind, data in kit.records if kind == "inbox.lost_check_failed" ] == [ True ]


def test_a_new_persona_has_its_mark_from_its_spawn( tmp_path ):
    """
    Ensures:
        - a persona spawned by this kernel is told of what its first restart loses.
    """
    async def go():
        """
        Ensures:
            - returns the mark of one spawned persona.
        """
        kit = Kit( tmp_path )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        return read_mark( kit, persona_id )
    assert asyncio.run( go() ) == 0.0


def test_an_unreadable_log_folder_is_recorded_and_the_mark_stays( tmp_path ):
    """
    A folder that cannot be listed is a fault, not an empty log.

    Ensures:
        - a record names the folder, no card is posted and the mark is not moved.
    """
    kit = Kit( tmp_path )
    plant_row( kit, "aaaa0001", "idle" )
    folder = write_log( kit, "aaaa0001", [ received( "a" ) ] )
    posted = capture_cards( kit )
    folder.chmod( 0 )
    try: look( kit )
    finally: folder.chmod( 0o700 )
    assert posted == [] and read_mark( kit, "aaaa0001" ) == 0.0
    assert [ data[ "file" ] for kind, data in kit.records if kind == "inbox.lost_check_failed" ] == [ str( folder ) ]
