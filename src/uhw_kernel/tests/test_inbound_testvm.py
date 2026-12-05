"""Kernel-4's own line and Inbox-7 on the test VM (seat 2 of phase 4, Section E: E1 to E6), the column "Clauses on the test VM, real
engine and port 8000" of the stage 2 plan's table "The stop, by name".

Needs the persona's socket (seat 1: the listener class, the sign-in, the connect hook and `PersonaHost.deliver_frame`) merged into the
tree. Every test starts a real kernel with `lupin kernel run` on the test account's copy of the settings, spawns the chief of staff
on the real `agy`, and speaks to the persona as Lupin's web client does (`speak_to_persona`, which cites the client's source by line); the door emits the message to the persona's own listener socket (`lupin_compat.LISTENER_PREFIX` and the id).

Credentials: the account's address and password stay in `WithheldText` and are never printed; the key is read from its file and sent
in a header, never written into a sentence or an assertion. Marked `testvm`: deselected by default; run in exactly the form
`env -u PYTHONPATH .venv/bin/python -m pytest -m testvm <files>` from `src/uhw_kernel/`. Each function waits for `/health` and is run
again once on a refused or reset connection (row 216, ruling 2). A reconnect is observed when port 8000 restarts by itself during
the run; no test restarts it.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from uhw_kernel.lupin_compat import LISTENER_PREFIX
from uhw_kernel.tests import signed_in_client
from uhw_kernel.tests.signed_in_client import ( REAL_KEY_FILE, SignedInClient, TEST_SERVER_URL, ServerConnectionLost, run_test_account_kernel,
                                                run_with_one_rerun, send_request )
from uhw_kernel.tests.test_kernel_testvm import SOURCE_ROOT, read_envelopes, run_command, spawn_the_chief_of_staff, stop_persona
from uhw_kernel.tests.test_outbound_testvm import PRESENT_PROMPT, find_data, send_and_wait_for_turn

pytestmark = pytest.mark.testvm

TURN_SECONDS      = 240
FACTS_FILE        = Path( SOURCE_ROOT ).parent / "io" / "tmp" / "p4e-inbox7-host-facts.json"   # the two host facts, written on every run, green or not
SOCKET_PATH       = LISTENER_PREFIX.rstrip( "-" )          # the word Lupin gives as `delivery_path` for a reply a persona's socket took
SETTLE_SECONDS    = 6          # how long the persona's own frame is given to arrive, and to be wrongly acted on
SOCKET_SECONDS    = 60         # how long a persona's socket may take to hold `socket.connected` and `socket.caught_up`
ANSWER_SECONDS    = 30
HUMAN_WORDS       = "Reply with the single word received, and nothing else. Use no tool."
QUESTION_WORDS    = "Is the inbound test question answered?"
STALE_ASKER       = "deadbeef"                      # an asker no persona holds: its answer stays owed, for the offset fact


# ------------------------------------------------------------------------------------------------------------ reading the log


def get_log_directory( row ):
    """Ensures: the persona's log folder, as its row names it."""
    assert row[ "log_dir" ], row
    return Path( row[ "log_dir" ] )


def read_kind( row, kind ):
    """Ensures: the envelopes of that kind in the persona's log, oldest first."""
    return [ envelope for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == kind ]


def read_ledger_text( row ):
    """Ensures: the text of the persona's `inbox.json` (the folder beside its log), or the empty text when there is none."""
    path = get_log_directory( row ).parent / "inbox.json"
    return path.read_text( encoding="utf-8" ) if path.exists() else ""


def wait_for_records( row, kinds, seconds ):
    """Ensures: returns when each kind has one record in the log; fails, naming the missing kinds, after the wait."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if all( read_kind( row, kind ) for kind in kinds ): return
        time.sleep( 1 )
    pytest.fail( f"no {', '.join( kind for kind in kinds if not read_kind( row, kind ) )} in the persona's log within {seconds} seconds" )


def wait_for_posted_after( row, before, seconds=TURN_SECONDS ):
    """
    Requires:
        - before is the number of envelopes in the log when the message was sent

    Ensures:
        - returns the envelopes after it, once a `voice.posted` has been written among them
        - raises ServerConnectionLost when that post met no answer from port 8000 (the rerun rule's failure)
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        later  = read_envelopes( get_log_directory( row ) )[ before: ]
        posted = [ envelope for envelope in later if envelope[ "kind" ] == "voice.posted" ]
        if posted:
            if posted[ 0 ][ "data" ][ "http_status" ] is None: raise ServerConnectionLost( "the kernel's post of the reply met no answer from port 8000" )
            return later
        time.sleep( 1 )
    pytest.fail( f"no voice.posted within {seconds} seconds" )


# ------------------------------------------------------------------------------------------------------ speaking as the human


def read_key():
    """Ensures: the fleet key the kernel uses (the file `kernel lupin key file` names, left at its real place); never printed."""
    return Path( REAL_KEY_FILE ).expanduser().read_text( encoding="utf-8" ).strip()


def speak_to_persona( client, row, text ):
    """
    Requires:
        - client is a SignedInClient that has opened its session; row the spawned persona's row (`sender_id`, `persona_id`); text the words

    Ensures:
        - sends what the web client sends when a human types to a session, read from Lupin's own source (lupin at /mnt/lupin-data/lupin, read only):
            method and header  POST with `Authorization: Bearer <token>`: `lupin_app/static/js/multiplexer/render/SenderCardRecorderRenderer.ts`
                               lines 335 to 343 (`fetch( path, { method: "POST", headers } )`, the header at line 340); the classic client's `authedFetch` does the same,
                               `lupin_app/static/js/notifications.js` lines 2774 to 2776
            path and query     `/api/notify?` with message, type `user_initiated_message`, direction `human_to_ai`, priority `medium`,
                               target_user, sender_id, job_id: `lupin_app/static/js/shared/operator-message.js` lines 28 to 39
            target_user        the listener's account: the persona's sender_id before its `#` (`SenderCardRecorderRenderer.ts` line 335;
                               `notifications.js` lines 2764 to 2769), never the signed-in account
            sender_id          the signed-in operator's email (`from: this.currentUserEmail`, `SenderCardRecorderRenderer.ts` line 336)
            job_id             the persona's id, the id its listener filters on (`jobId: sessionHash`, same line)
            body               none
          the reply is read as the client reads it (`operator-message.js` lines 60 to 67): a notification id as text is the receipt; `delivered`
          false with no id is a failure
        - returns the notification id
    """
    assert "#" in row[ "sender_id" ], "the persona's sender_id holds no #: the client would refuse to send"
    query = { "message": text, "type": "user_initiated_message", "direction": "human_to_ai", "priority": "medium",
              "target_user": row[ "sender_id" ].split( "#", 1 )[ 0 ], "sender_id": str( client.email ), "job_id": row[ "persona_id" ] }
    status, reply = send_request( "POST", "/api/notify?" + urllib.parse.urlencode( query ), headers={ "Authorization": client.token } )
    assert status == 200 and isinstance( reply, dict ), f"the door answered {status} to the human's message"
    assert isinstance( reply.get( "notification_id" ), str ) and reply[ "notification_id" ], "the door gave the human's message no notification id (the client calls that a failure)"
    return reply[ "notification_id" ]


def ask_as_persona( client, persona_id, email, question ):
    """
    Requires:
        - persona_id is the asker's eight characters (a persona's, or STALE_ASKER); the human is connected, so the ask is not answered offline

    Ensures:
        - posts a question that wants an answer (the door's blocking mode), reads the one `ack` event that names its notification id
          and closes the connection without waiting for an answer, as an asking client that went away does
        - returns that notification id
    """
    query = { "message": question, "type": "task", "priority": "medium", "target_user": str( email ), "response_requested": "true",
              "response_type": "open_ended", "timeout_seconds": 120, "sender_id": f"agy@lupin.deepily.ai#{persona_id}" }
    request = urllib.request.Request( f"{TEST_SERVER_URL}/api/notify?" + urllib.parse.urlencode( query ), method="POST", headers={ "X-API-Key": read_key() } )
    try:
        with urllib.request.urlopen( request, timeout=ANSWER_SECONDS ) as stream:
            for raw in stream:
                line = raw.decode( "utf-8", "replace" ).strip()
                if not line.startswith( "data:" ): continue
                event = json.loads( line[ 5: ] )
                if event.get( "status" ) == "ack": return event[ "notification_id" ]
    except urllib.error.HTTPError as error:                                          # the door answered and refused: not a lost connection, so no rerun
        pytest.fail( f"the door refused the question: HTTP {error.code} from POST /api/notify (blocking)" )
    except ( urllib.error.URLError, OSError ) as error:                              # port 8000 restarts by itself: the rerun rule's failure, with no query in its words
        raise ServerConnectionLost( f"POST /api/notify (blocking): {type( getattr( error, 'reason', error ) ).__name__}" ) from None
    pytest.fail( "the door's blocking mode named no notification id for the question" )


def answer_as_human( client, notification_id, words ):
    """Ensures: the test account answers the question; asserts the door took it (status 200)."""
    status, _ = send_request( "POST", "/api/notify/response", body={ "notification_id": notification_id, "response_value": words }, headers={ "Authorization": client.token } )
    assert status == 200, f"the door answered {status} to the human's answer"


def read_owed_answer( row_voice_name, asker, notification_id ):
    """Ensures: the item of `answers-owed` for that voice name whose id is `notification_id`, or None; the key stays in the header."""
    query = urllib.parse.urlencode( { "persona": row_voice_name, "session_hash8": asker, "limit": 100 } )
    status, reply = send_request( "GET", f"/api/notifications/answers-owed?{query}", headers={ "X-API-Key": read_key() } )
    if status != 200 or not isinstance( reply, dict ): return None
    return next( ( item for item in reply.get( "answers", [] ) if item.get( "id" ) == notification_id ), None )


def read_responded_at( notification_id ):
    """Ensures: `responded_at` of one notification as Lupin's read route gives it (`/api/notifications/response/<id>`, a pure read), or None."""
    status, reply = send_request( "GET", f"/api/notifications/response/{notification_id}", headers={ "X-API-Key": read_key() } )
    return reply.get( "responded_at" ) if status == 200 and isinstance( reply, dict ) else None


def write_facts( facts ):
    """Ensures: the two host facts, with what was measured of each, are in FACTS_FILE (never the account's address or any key), whatever the run's end."""
    FACTS_FILE.parent.mkdir( parents=True, exist_ok=True )
    FACTS_FILE.write_text( json.dumps( facts, indent=2, sort_keys=True ) + "\n", encoding="utf-8" )


def has_offset( text ):
    """Ensures: True when an ISO time text ends in an offset (`Z`, `+hh:mm` or `-hh:mm`) after its time of day."""
    if not isinstance( text, str ) or "T" not in text: return False
    tail = text.split( "T", 1 )[ 1 ]
    return tail.endswith( "Z" ) or any( mark in tail for mark in ( "+", "-" ) )


# --------------------------------------------------------------------------------------------------------------- the tests


@pytest.mark.xfail( strict=True, reason="owed to planning: what address does the web client send for a kernel persona, whose sender is no Lupin user (the door answers 404)?" )
@run_with_one_rerun
def test_kernel_4_words_sent_from_a_signed_in_client_arrive_over_the_personas_socket_run_as_a_turn_and_the_reply_is_narrated( tmp_path ):
    """
    Kernel-4's own line: speak to the persona from a signed-in client; the words arrive over the WebSocket, run as a turn, and the
    reply is narrated, that is, the client's own frame for the reply carries the notification id `voice.posted` holds.

    The words reach the engine only by the socket: the test sends no `lupin persona send`. The turn's envelope holds the words, the
    message was written once (`inbox.written` once for its id), and the signed-in client receives the reply as a task of the persona.
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                before = len( read_envelopes( get_log_directory( row ) ) )
                sent   = speak_to_persona( client, row, HUMAN_WORDS )
                turn   = wait_for_posted_after( row, before )
                received = [ envelope[ "data" ] for envelope in turn if envelope[ "kind" ] == "inbox.received" and envelope[ "data" ][ "notification_id" ] == sent ]
                written  = [ envelope[ "data" ] for envelope in turn if envelope[ "kind" ] == "inbox.written" and envelope[ "data" ][ "notification_id" ] == sent ]
                assert len( received ) == 1 and len( written ) == 1, ( len( received ), len( written ) )
                assert received[ 0 ][ "kind" ] == "voice", received[ 0 ]
                stdin = [ envelope for envelope in turn if envelope[ "kind" ] == "engine.stdin" ]
                assert len( stdin ) == 1 and HUMAN_WORDS in stdin[ 0 ][ "data" ][ "raw" ][ "message" ][ "content" ]
                posted = find_data( turn, "voice.posted" )
                note   = client.wait_for_notification( posted[ "notification_id" ], 30 )
                assert note is not None, "the signed-in client received no frame with the reply's notification id"
                assert ( note[ "type" ], note[ "job_id" ] ) == ( "task", persona_id ), ( note[ "type" ], note[ "job_id" ] )
        finally:
            stop_persona( persona_id )


@run_with_one_rerun
def test_inbox_7_a_reply_with_nobody_connected_is_answered_by_the_personas_socket_its_own_frame_is_passed_over_and_the_socket_records_and_host_facts_hold( tmp_path, monkeypatch ):
    """
    Inbox-7:
      1. the human is not connected: the persona's reply is answered by the path of the persona's listener socket, `delivered` true, and `voice.posted` says so
      2. the reply's own frame arrives on the persona's socket and is passed over: no envelope, no turn, nothing added to the ledger
      3. (the human's message, written once, is `test_inbox_7_the_humans_message_is_written_once`: split out, see its docstring)
      4. `socket.connected` and `socket.caught_up` are in the persona's log; where port 8000 restarted by itself during the run,
         `socket.dropped` then `socket.connected` with a `down_seconds` (reported, never forced: no test restarts port 8000)
      5. two host facts, written to `io/tmp/p4e-inbox7-host-facts.json` on every run and asserted: a live answer event names the same
         notification id as the owed item's `id` (a missing live answer fails), and whether Lupin's `responded_at` carries an
         offset (a fact that could not be read fails the test, never a `None` on a green run). `created_at`, read from the owed route,
         is its own test below
    """
    monkeypatch.setattr( signed_in_client, "SUBSCRIBED_EVENTS", [ *signed_in_client.SUBSCRIBED_EVENTS, "notification_responded" ] )   # the client also asks for the answer event, to read its id
    facts = { "live_answer_names_owed_items_id": None, "responded_at_carries_an_offset": None, "reconnect_down_seconds": None }
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )

            # 1 and 2: nobody connected
            before = len( read_envelopes( get_log_directory( row ) ) )
            code, _, err = run_command( "persona", "send", persona_id, PRESENT_PROMPT, "--json" )
            assert code == 0, err
            turn   = wait_for_posted_after( row, before )
            posted = find_data( turn, "voice.posted" )
            assert ( posted[ "delivered" ], posted[ "delivery_path" ] ) == ( True, SOCKET_PATH ), posted
            reply_id = posted[ "notification_id" ]
            time.sleep( SETTLE_SECONDS )                                              # the reply's own frame arrives on the socket meanwhile
            after = read_envelopes( get_log_directory( row ) )[ before: ]
            turns = [ envelope for envelope in after if envelope[ "kind" ] == "engine.stdin" ]
            assert len( turns ) == 1, f"{len( turns )} turns after the persona's own reply: its frame began one"
            assert reply_id not in json.dumps( [ envelope for envelope in after if envelope[ "kind" ].startswith( "inbox." ) ] ), "the reply's own frame reached the inbox"
            assert reply_id not in read_ledger_text( row ), "the reply's own frame reached the ledger"

            # 5 needs the human connected; the human's own message is its own test, below
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                # 5: the two host facts
                question_id = ask_as_persona( client, persona_id, client.email, QUESTION_WORDS )
                answer_as_human( client, question_id, "yes" )
                event = client.wait_for_frame( lambda frame: isinstance( frame, dict ) and frame.get( "type" ) == "notification_responded"
                                               and ( frame.get( "notification_id" ) or ( frame.get( "data" ) or {} ).get( "notification_id" ) ) == question_id, ANSWER_SECONDS )
                facts[ "live_answer_names_owed_items_id" ] = event is not None             # the event Lupin emits for the answer, as the signed-in client's session received it
                assert event is not None, "Lupin's answer event for the question did not name the owed item's id on the signed-in client's session"
                responded_at = read_responded_at( question_id )
                facts[ "responded_at_carries_an_offset" ] = None if responded_at is None else has_offset( responded_at )

            # 4: the socket's records
            connected = read_kind( row, "socket.connected" )
            assert connected and connected[ 0 ][ "data" ][ "attempt" ] == 1 and connected[ 0 ][ "data" ][ "down_seconds" ] is None, connected[ :1 ]
            assert read_kind( row, "socket.caught_up" )
            dropped = read_kind( row, "socket.dropped" )
            if dropped:                                                              # port 8000 restarted by itself during the run
                again = [ envelope for envelope in read_kind( row, "socket.connected" ) if envelope[ "data" ][ "down_seconds" ] is not None ]
                assert again, "a drop with no later connect"
                assert isinstance( again[ 0 ][ "data" ][ "down_seconds" ], ( int, float ) )
                facts[ "reconnect_down_seconds" ] = again[ 0 ][ "data" ][ "down_seconds" ]
            else:
                facts[ "reconnect_down_seconds" ] = "not caused: port 8000 did not restart during the run"
        finally:
            stop_persona( persona_id )
            write_facts( facts )
    assert facts[ "responded_at_carries_an_offset" ] is not None, f"not measured, so not reported as a result: responded_at (see {FACTS_FILE.name})"


@pytest.mark.xfail( strict=True, reason="owed to planning: what address does the web client send for a kernel persona, whose sender is no Lupin user (the door answers 404)?" )
@run_with_one_rerun
def test_inbox_7_the_humans_message_is_written_once( tmp_path ):
    """
    Inbox-7's last clause: the human connects and sends one message, which is written once.

    The message is sent exactly as Lupin's web client sends it (`speak_to_persona`), `target_user` included. On 2026-12-04 the door
    answered it 404, "User not found", for a kernel persona: the client addresses the persona's sender before its `#`, and a kernel
    persona's sender (`agy@<project>.deepily.ai`) is no Lupin user. That is a gap in the specification (taken to planning), not a
    fault of this test, and it is left failing as it is until planning rules on the persona's sender; the kernel's sign-in account is
    deliberately not used instead, because it would hide the gap.
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                before  = len( read_envelopes( get_log_directory( row ) ) )
                sent    = speak_to_persona( client, row, HUMAN_WORDS )
                turn    = wait_for_posted_after( row, before )
                written = [ envelope for envelope in turn if envelope[ "kind" ] == "inbox.written" and envelope[ "data" ][ "notification_id" ] == sent ]
                assert len( written ) == 1, f"the human's message was written {len( written )} times"
                assert read_ledger_text( row ).count( sent ) == 1
        finally:
            stop_persona( persona_id )


@pytest.mark.xfail( strict=True, reason="owed to planning: is a live answer taken by the socket it arrived on, since Lupin's event carries no job_id?" )
@run_with_one_rerun
def test_inbox_7_a_live_answer_to_the_personas_own_question_reaches_the_persona( tmp_path ):
    """
    Inbox-7's live answer: a question the persona asked is answered by the human while the persona's socket is held; the answer event
    arrives on that socket and is written to the persona's inbox as an answer.

    Measured 2026-12-04: the event reaches the persona's socket but is flat (`type`, `notification_id`, `response_value`, `timestamp`,
    two display fields) and carries no `job_id` anywhere, so `frame_delivery` (which requires the asker's `job_id`, as lupin's own
    listener does) passes it over. Whether the socket the frame arrived on is proof enough of the asker is a ruling for planning;
    this test is left failing as it is until then.
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                question_id = ask_as_persona( client, persona_id, client.email, QUESTION_WORDS )
                before      = len( read_envelopes( get_log_directory( row ) ) )
                answer_as_human( client, question_id, "yes" )
                deadline    = time.monotonic() + ANSWER_SECONDS
                live        = []
                while time.monotonic() < deadline and not live:
                    live = [ envelope[ "data" ] for envelope in read_envelopes( get_log_directory( row ) )[ before: ]
                             if envelope[ "kind" ] == "inbox.received" and envelope[ "data" ][ "kind" ] == "answer" ]
                    time.sleep( 1 )
                assert live, "no live answer reached the persona's inbox: the event carries no job_id, so the filter passed it over"
                assert live[ 0 ][ "notification_id" ] == question_id
        finally:
            stop_persona( persona_id )


@pytest.mark.xfail( strict=True, reason="owed to planning: a kernel persona's row holds no voice name, so its answers cannot be asked for (created_at unread)" )
@run_with_one_rerun
def test_inbox_7_the_owed_route_returns_a_kernel_personas_answered_question_with_its_created_at( tmp_path ):
    """
    Inbox-7's second offset fact, `created_at` as the answers-owed route gives it (`notifications.py` `_project_owed_answer`, 2574).

    The route is asked by the persona's voice name (`build_answers_request`: a persona with no voice name makes no request). Measured
    2026-12-04: the spawned persona's row holds no voice name (`voice_persona` empty), so the route cannot be asked for it and
    `created_at` cannot be read; the catch-up's answers pull makes no request for such a persona. Left failing as it is, for planning,
    beside the human's address and the live answer's missing `job_id`. The facts file records what was measured.
    """
    facts = {}
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                question_id = ask_as_persona( client, persona_id, client.email, QUESTION_WORDS )
                answer_as_human( client, question_id, "yes" )
                voice_name  = row.get( "voice_persona" )
                item        = read_owed_answer( voice_name, persona_id, question_id ) if voice_name else None
                facts[ "voice_name_in_the_row" ]      = bool( voice_name )
                facts[ "owed_route_returned_the_ask" ] = item is not None
                facts[ "created_at_carries_an_offset" ] = None if item is None else has_offset( item.get( "created_at" ) )
        finally:
            stop_persona( persona_id )
            write_facts( { **json.loads( FACTS_FILE.read_text() ), **facts } if FACTS_FILE.exists() else facts )
    assert facts[ "owed_route_returned_the_ask" ], "the owed route returned no item: the persona's row holds no voice name, so it cannot be asked (see the facts file)"
