"""
Test inbound socket delivery and inbox handling on the test VM against port 8000.

Each test starts a real kernel with `lupin kernel run` and spawns the chief of staff on `agy`. It speaks to the persona via `speak_to_persona`, which delivers to the listener socket (`lupin_compat.LISTENER_PREFIX` and the persona ID). Account credentials stay in `WithheldText` and are never printed. The fleet key is read from its file and sent only in request headers. Tests are marked `testvm` and deselected by default. Run them from `src/uhw_kernel/` with `env -u PYTHONPATH .venv/bin/python -m pytest -m testvm <files>`. Each test waits for `/health` and reruns once on a refused or reset connection. No test restarts port 8000; reconnects are observed when it restarts on its own.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from uhw_kernel.socket_admission import TEST_VOICE_NAME
from uhw_kernel.tests import signed_in_client
from uhw_kernel.tests.signed_in_client import ( REAL_KEY_FILE, SignedInClient, TEST_SERVER_URL, ServerConnectionLost, run_test_account_kernel,
                                                run_with_one_rerun, send_request )
from uhw_kernel.tests.test_kernel_testvm import SOURCE_ROOT, read_envelopes, run_command, spawn_the_chief_of_staff, stop_persona
from uhw_kernel.tests.test_outbound_testvm import PRESENT_PROMPT, assert_posted_as_lupin_gave_it, find_data, send_and_wait_for_turn

pytestmark = pytest.mark.testvm

TURN_SECONDS      = 240
FACTS_FILE        = Path( SOURCE_ROOT ).parent / "io" / "tmp" / "p4e-inbox7-host-facts.json"   # the two host facts, written on every run, green or not
SETTLE_SECONDS    = 6          # how long the persona's own frame is given to arrive, and to be wrongly acted on
SOCKET_SECONDS    = 60         # how long a persona's socket may take to hold `socket.connected` and `socket.caught_up`
ANSWER_SECONDS    = 30
HUMAN_WORDS       = "Reply with the single word received, and nothing else. Use no tool."
QUESTION_WORDS    = "Is the inbound test question answered?"
STALE_ASKER       = "deadbeef"                      # an asker no persona holds: its answer stays owed, for the offset fact


# ------------------------------------------------------------------------------------------------------------ reading the log


def read_frame_kind_count( kind ):
    """
    Read the reader's count for one frame kind from `lupin kernel status --json`.

    Ensures:
        - returns `sockets.frame_kinds[ kind ]`, or 0 when the kernel has seen no such frame

    Raises:
        - AssertionError when the status command fails
    """
    code, out, err = run_command( "kernel", "status", "--json" )
    assert code == 0, err
    return json.loads( out )[ "sockets" ][ "frame_kinds" ].get( kind, 0 )


def get_log_directory( row ):
    """Ensures: the persona's log folder, as its row names it."""
    assert row[ "log_dir" ], row
    return Path( row[ "log_dir" ] )


def read_kind( row, kind ):
    """Ensures: the envelopes of that kind in the persona's log, oldest first."""
    return [ envelope for envelope in read_envelopes( get_log_directory( row ) ) if envelope[ "kind" ] == kind ]


def read_ledger_text( row ):
    """
    Return the text of the persona's inbox.json file, or an empty string if missing.

    Reads inbox.json from the parent directory of the persona's log directory.

    Ensures:
        - Returns the UTF-8 contents of inbox.json when the file exists.
        - Returns an empty string when inbox.json does not exist.

    Raises:
        - nothing
    """
    path = get_log_directory( row ).parent / "inbox.json"
    return path.read_text( encoding="utf-8" ) if path.exists() else ""


def wait_for_records( row, kinds, seconds ):
    """
    Poll the persona log until each requested kind has a record.

    Ensures:
        - Returns when each kind in `kinds` has a record in the log.
        - Fails the test, naming the missing kinds, if the wait expires.

    Raises:
        - pytest.fail.Exception when any kind is still missing after the wait.
    """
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
    """
    Read the fleet key used by the kernel from its configured file.

    The key is read from the file named by `kernel lupin key file` at its real location and is never printed.

    Requires:
        - `REAL_KEY_FILE` exists and is readable as UTF-8 text.

    Ensures:
        - Returns the stripped fleet key string without printing it.

    Raises:
        - OSError when `REAL_KEY_FILE` cannot be read.
    """
    return Path( REAL_KEY_FILE ).expanduser().read_text( encoding="utf-8" ).strip()


def speak_to_persona( client, row, text ):
    """
    Post a human message to a persona session and return its notification ID.

    Mirrors the web client POST to `/api/notify` with an Authorization header and empty body.

    Requires:
        - client is a SignedInClient with an open session.
        - row holds the persona's `sender_id` (containing `#`) and `persona_id`.
        - text is the message string to send.

    Ensures:
        - Posts to `/api/notify` with type `user_initiated_message`, direction `human_to_ai`, and priority `medium`.
        - Sets `target_user` to the part of `row["sender_id"]` before `#`.
        - Sets `sender_id` to `client.email` and `job_id` to `row["persona_id"]`.
        - Returns the non-empty `notification_id` string from the response.

    Raises:
        - AssertionError when `row["sender_id"]` contains no `#`.
        - AssertionError when the server does not return HTTP 200 with a dict reply.
        - AssertionError when the reply lacks a non-empty `notification_id` string.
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
    Post a blocking question as a persona and return its notification ID.

    Requires:
        - `persona_id` is an eight-character asker ID (a persona or `STALE_ASKER`).
        - The target human is connected so the question is not answered offline.

    Ensures:
        - Posts an open-ended question to `/api/notify` in blocking mode.
        - Reads the `ack` event, closes the connection without waiting for an answer, and returns its notification ID.

    Raises:
        - `ServerConnectionLost` when the connection drops with `URLError` or `OSError`.
        - Fails the test via `pytest.fail` on HTTP errors or if no `ack` event arrives.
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
    """
    Fetch an owed answer by notification ID for a voice name.

    Sends the API key in the X-API-Key request header.

    Ensures:
        - Returns the matching item from answers-owed, or None if absent or on error.

    Raises:
        - nothing
    """
    query = urllib.parse.urlencode( { "persona": row_voice_name, "session_hash8": asker, "limit": 100 } )
    status, reply = send_request( "GET", f"/api/notifications/answers-owed?{query}", headers={ "X-API-Key": read_key() } )
    if status != 200 or not isinstance( reply, dict ): return None
    return next( ( item for item in reply.get( "answers", [] ) if item.get( "id" ) == notification_id ), None )


def read_responded_at( notification_id ):
    """
    Read a notification's `responded_at` value from Lupin's read route.

    Performs a pure read via GET `/api/notifications/response/<id>` using the API key.

    Ensures:
        - returns the `responded_at` value when the response is HTTP 200 with a dict body, or None otherwise

    Raises:
        - nothing
    """
    status, reply = send_request( "GET", f"/api/notifications/response/{notification_id}", headers={ "X-API-Key": read_key() } )
    return reply.get( "responded_at" ) if status == 200 and isinstance( reply, dict ) else None


def write_facts( facts ):
    """
    Write the measured host facts as JSON to `FACTS_FILE`.

    Requires:
        - `facts` contains only the two host facts and their measurements, never an account address or key.

    Ensures:
        - Parent directories of `FACTS_FILE` exist.
        - `FACTS_FILE` holds `facts` as indented, key-sorted UTF-8 JSON with a trailing newline.

    Raises:
        - OSError when creating parent directories or writing `FACTS_FILE` fails.
    """
    FACTS_FILE.parent.mkdir( parents=True, exist_ok=True )
    FACTS_FILE.write_text( json.dumps( facts, indent=2, sort_keys=True ) + "\n", encoding="utf-8" )


def has_offset( text ):
    """
    Check whether an ISO timestamp string includes a timezone offset.

    Ensures:
        - returns True when text is a str with an offset (`Z`, `+`, or `-`) after `T`
        - returns False otherwise

    Raises:
        - nothing
    """
    if not isinstance( text, str ) or "T" not in text: return False
    tail = text.split( "T", 1 )[ 1 ]
    return tail.endswith( "Z" ) or any( mark in tail for mark in ( "+", "-" ) )


# --------------------------------------------------------------------------------------------------------------- the tests


@run_with_one_rerun
def test_kernel_4_words_sent_from_a_signed_in_client_arrive_over_the_personas_socket_run_as_a_turn_and_the_reply_is_narrated( tmp_path ):
    """
    Verify client speech arrives over the WebSocket, runs a turn, and narrates the reply.

    The words reach the engine only through the WebSocket without calling `lupin persona send`.
    The reply frame on the client carries the notification ID recorded in `voice.posted`.

    Requires:
        - `tmp_path` is a writable temporary directory for the test account kernel.

    Ensures:
        - The spoken message is received and written once as a `voice` inbox event.
        - The engine stdin envelope contains the spoken words.
        - The signed-in client receives the reply as a `task` notification for the persona.
        - The spawned persona is stopped before returning.

    Raises:
        - AssertionError when any envelope, inbox, stdin, or reply notification check fails.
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
def test_inbox_7_a_reply_to_nobody_is_not_delivered_a_connected_replys_own_frame_is_passed_over_and_the_socket_records_and_host_facts_hold( tmp_path, monkeypatch ):
    """
    Verify the absent-human answer, self-frame filtering, socket logs, and host facts.

    The persona ends one turn with a reply while no human is connected, then one with the human connected. Only the second
    reply's own frame reaches the persona's socket. Writes measured host facts to `io/tmp/p4e-inbox7-host-facts.json` on every run.

    Ensures:
        - With no human connected, `voice.posted` reports `delivered` false and no `delivery_path`.
        - With the human connected, `voice.posted` reports `delivered` true by the path `queue`.
        - That reply's own socket frame produces no extra turn, no `inbox.*` envelope, and no ledger entry.
        - The reader's count for the kind `task` rises by one (`/status` `sockets.frame_kinds`; written, not run).
        - The persona log records `socket.connected` and `socket.caught_up`.
        - Any `socket.dropped` event from an external port 8000 restart is followed by `socket.connected` with `down_seconds`.
        - A live `notification_responded` event matches the owed item's notification ID.
        - Lupin's `responded_at` offset check is readable and written to `io/tmp/p4e-inbox7-host-facts.json`.

    Raises:
        - AssertionError when any delivery, filtering, log record, or host fact check fails.
    """
    monkeypatch.setattr( signed_in_client, "SUBSCRIBED_EVENTS", [ *signed_in_client.SUBSCRIBED_EVENTS, "notification_responded" ] )   # the client also asks for the answer event, to read its id
    facts = { "live_answer_names_owed_items_id": None, "responded_at_carries_an_offset": None, "reconnect_down_seconds": None }
    with run_test_account_kernel( tmp_path ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            wait_for_records( row, [ "socket.connected", "socket.caught_up" ], SOCKET_SECONDS )

            # 1: nobody connected
            posted = find_data( send_and_wait_for_turn( row, PRESENT_PROMPT ), "voice.posted" )
            assert_posted_as_lupin_gave_it( posted )
            assert ( posted[ "delivered" ], posted[ "delivery_path" ] ) == ( False, None ), posted

            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                # 2: the human connected
                before       = len( read_envelopes( get_log_directory( row ) ) )
                tasks_before = read_frame_kind_count( "task" )                        # the kind of a persona's own reply
                code, _, err = run_command( "persona", "send", persona_id, PRESENT_PROMPT, "--json" )
                assert code == 0, err
                turn   = wait_for_posted_after( row, before )
                posted = find_data( turn, "voice.posted" )
                assert_posted_as_lupin_gave_it( posted )
                assert ( posted[ "delivered" ], posted[ "delivery_path" ] ) == ( True, "queue" ), posted
                reply_id = posted[ "notification_id" ]
                time.sleep( SETTLE_SECONDS )                                          # the reply's own frame arrives on the socket meanwhile
                assert read_frame_kind_count( "task" ) == tasks_before + 1, "the reader's count for the reply's own frame did not rise by one"   # written, not run (E2b)
                after = read_envelopes( get_log_directory( row ) )[ before: ]
                turns = [ envelope for envelope in after if envelope[ "kind" ] == "engine.stdin" ]
                assert len( turns ) == 1, f"{len( turns )} turns after the persona's own reply: its frame began one"
                assert reply_id not in json.dumps( [ envelope for envelope in after if envelope[ "kind" ].startswith( "inbox." ) ] ), "the reply's own frame reached the inbox"
                assert reply_id not in read_ledger_text( row ), "the reply's own frame reached the ledger"

                # 5: the two host facts; the human's own message is its own test, below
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


@run_with_one_rerun
def test_inbox_7_the_humans_message_is_written_once( tmp_path ):
    """
    Verify that one human message to a persona is written once.

    The test sends the message through `speak_to_persona`, matching Lupin's web client.
    The `target_user` is the persona's sender before `#`, which is a Lupin account for the engine's address.
    The kernel's sign-in account is not used as `target_user`.

    Requires:
        - `tmp_path` is a writable temporary directory for the test kernel.
        - A Lupin account exists for the persona's engine address.

    Ensures:
        - The posted turn contains one `inbox.written` envelope for the sent notification ID.
        - The persona's ledger contains the sent notification ID once.
        - The spawned persona is stopped before returning.

    Raises:
        - AssertionError when the message is written zero times or more than once.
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


@run_with_one_rerun
def test_inbox_7_a_live_answer_to_the_personas_own_question_reaches_the_persona( tmp_path ):
    """
    Verify a live human answer to a persona's question reaches its inbox.

    The persona asks a question while holding its socket open, and the human answers it.
    The answer event is flat and carries no `job_id`, only `type`, `notification_id`, `response_value`, `timestamp`, and two display fields.
    Admission accepts it on the receiving socket via `socket_admission.takes_live_answer`.

    Requires:
        - `tmp_path` is a writable temporary directory for the test account kernel.

    Ensures:
        - An `inbox.received` envelope with kind `answer` and the matching `notification_id` is recorded.
        - The spawned persona is stopped before the test returns.

    Raises:
        - `AssertionError` when no live answer arrives in time or its `notification_id` differs.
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
                assert live, "no live answer reached the persona's inbox"
                assert live[ 0 ][ "notification_id" ] == question_id
        finally:
            stop_persona( persona_id )


@pytest.mark.xfail( strict=True, reason="Phase 2: Lupin stamps a kernel persona's question with its voice name from the Move clock, by the roster reader (row 249, Inbox-9)" )
@run_with_one_rerun
def test_inbox_9_the_owed_route_returns_a_kernel_personas_answered_question_with_its_created_at( tmp_path ):
    """
    Verify the owed route returns a kernel persona's answered question with `created_at`.

    The owed route matches `sender_persona` alone, which Lupin reads only from a
    Claude Code session file. Kernel personas lack that file, so this test stays a
    strict expected failure until Lupin stamps their voice name.

    Requires:
        - `tmp_path` is a writable directory for the test-account kernel.

    Ensures:
        - The spawned persona is stopped after the check.
        - Measured results are merged into `FACTS_FILE`.

    Raises:
        - `AssertionError` when the owed route returns no item for the test voice name.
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
                item        = read_owed_answer( TEST_VOICE_NAME, persona_id, question_id )
                facts[ "voice_name_asked" ]           = TEST_VOICE_NAME
                facts[ "owed_route_returned_the_ask" ] = item is not None
                facts[ "created_at_carries_an_offset" ] = None if item is None else has_offset( item.get( "created_at" ) )
        finally:
            stop_persona( persona_id )
            write_facts( { **json.loads( FACTS_FILE.read_text() ), **facts } if FACTS_FILE.exists() else facts )
    assert facts[ "owed_route_returned_the_ask" ], "the owed route returned no item for the test's voice name (see the facts file)"
