"""
What a kernel restart loses, and the one card that says so (reviewed plan of build phase 8, AO5; the lifecycle spec's amendment of 2026-12-30; detail 405).

The log holds no message text, so the card names the kind, the channel and the sender of each message, and nothing is queued again.
"""
import json
from pathlib import Path

from uhw_kernel import manager_advice
from uhw_kernel.events import InboundMessage
from uhw_kernel.inbox import find_lost_arrivals
from uhw_kernel.log.segment_reader import read_records_newest_first
from uhw_kernel.session_log import is_durable_kind
from uhw_kernel.tests.test_inbox import ZONE, at, make_inbox, make_dm, make_voice
from uhw_kernel.tests.test_persona_host import Kit, plant_row


def received( notification_id, kind="voice", channel="voice", sender="web", second=0 ):
    return { "kind": "inbox.received", "timestamp": f"2026-12-01T13:00:{second:02d}.000000-05:00",
             "data": { "notification_id": notification_id, "kind": kind, "channel": channel, "sender": sender } }


def outcome( kind, notification_id ):
    return { "kind": kind, "timestamp": "2026-12-01T13:00:30.000000-05:00", "data": { "notification_id": notification_id } }


def test_an_arrival_is_durable_in_the_log():
    assert is_durable_kind( "inbox.received" )


def test_the_log_holds_the_sender_and_no_message_text( tmp_path ):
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
    inbox, _ = make_inbox( tmp_path )
    message  = make_dm()
    inbox.receive( message, "live" )
    assert inbox.ledger.dm_cursor is None
    inbox.take_envelope()
    inbox.acknowledge( [ message ], 1 )
    assert inbox.ledger.dm_cursor is not None


def test_only_arrivals_never_written_and_not_brought_back_by_the_pull_are_lost():
    records = [ received( "a", second=1 ), received( "b", second=2 ), outcome( "inbox.written", "b" ), received( "c", "dm", None, "Maria", 3 ),
                received( "d", "answer", None, None, 4 ), received( "e", second=5 ), outcome( "inbox.undelivered", "e" ), received( "f", "broadcast", None, "human", 6 ),
                received( "g", "kernel", None, None, 7 ), received( "a", second=8 ) ]
    lost = find_lost_arrivals( reversed( records ), 0.0, ZONE )
    assert [ ( entry[ "kind" ], entry[ "channel" ], entry[ "sender" ] ) for entry in lost ] == [ ( "broadcast", None, "human" ), ( "kernel", None, None ), ( "voice", "voice", "web" ) ]          # "a" arrived again last


def test_an_arrival_already_looked_at_is_not_counted_again():
    records = [ received( "a", second=1 ), received( "b", second=20 ) ]
    assert [ entry[ "notification_id" ] for entry in find_lost_arrivals( reversed( records ), at( "2026-12-01 13:00:10" ), ZONE ) ] == [ "b" ]


def test_the_card_names_how_many_and_for_each_its_kind_channel_and_sender():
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
    advice = manager_advice.build_lost_messages_advice( "Cass", [ { "kind": "dm", "channel": None, "sender": "x\n[kernel] " + "y" * 900 } ] )
    assert "\n" not in advice.body and len( advice.body ) < 200


def write_log( kit, persona_id, records ):
    folder = Path( kit.host.get_persona_directory( persona_id ) ) / "log"
    folder.mkdir( parents=True, exist_ok=True )
    ( folder / "0001.jsonl" ).write_text( "".join( json.dumps( record ) + "\n" for record in records ) )
    return folder


def test_each_persona_that_lost_messages_gets_one_card_once( tmp_path ):
    kit = Kit( tmp_path )
    plant_row( kit, "aaaa0001", "idle" )
    plant_row( kit, "aaaa0002", "idle" )
    plant_row( kit, "aaaa0003", "closed" )
    write_log( kit, "aaaa0001", [ received( "a" ), received( "b" ) ] )
    write_log( kit, "aaaa0002", [ received( "c", "dm", None, "Maria" ) ] )
    folder = write_log( kit, "aaaa0003", [ received( "d" ) ] )
    kit.host.report_lost_messages( kit.host.find_lost_messages() )
    assert len( kit.cards ) == 1
    kit.host.report_lost_messages( kit.host.find_lost_messages() )
    assert len( kit.cards ) == 1
    assert len( list( read_records_newest_first( folder ) ) ) == 1                     # nothing is queued again and nothing is written to the log
