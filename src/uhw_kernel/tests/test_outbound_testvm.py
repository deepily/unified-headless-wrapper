"""
Kernel-3's outbound clauses on the test VM (seat 1): Kernel-3's own line, Voice-6, Voice-2 and Voice-3, each clause of the column
"Clauses on the test VM, real engine and port 8000" of the stage 2 plan's table "The stop, by name"
(`src/rnd/v0.0.1/plans/reviews/stage-2/2026.12.02-plan-stage-2-kernel-3-and-kernel-4-reviewed.md`, from line 432). The fakes'
column is `test_watch_turn.py`, `test_reply_post.py`, `test_notifications.py` and `test_pyramid.py`.

Every test starts a real kernel with `lupin kernel run` on the test account's copy of the settings (`signed_in_client`; row 216,
ruling 1), spawns the chief of staff on the real `agy`, and posts to port 8000 with the kernel's own key, addressed to the test
account and never to the owner. The test's signed-in client is the test account holding a browser-named session on Lupin's
queue socket (open decision 6). Each function waits for `/health` and is run again once on a refused or reset connection, the
rerun named (ruling 2; row 219, point 4). A test that cannot run is not run, never passed (row 219, point 5).

Marked `testvm`: deselected by default, run one at a time on the manager's `go`, through `bash -ic` so the test account's
variables are read. Nothing here writes under lupin's checkout: documents land under the copy's own `io/tmp` (María, 2026-12-02,
on the viewer question at the top of seat 1's report). No GPU is touched.
"""
import datetime
import json
import re
import time
import zoneinfo
from pathlib import Path

import pytest

from uhw_kernel import notifications, pyramid, reply_post
from uhw_kernel.registry import build_sender_id
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.log import mapper
from uhw_kernel.lupin_compat import LISTENER_PREFIX
from uhw_kernel.redaction import redact
from uhw_kernel.tests.signed_in_client import ( ServerConnectionLost, SignedInClient, read_frames_read, read_notification,
                                                run_test_account_kernel, run_with_one_rerun, send_request, test_account_kernel )
from uhw_kernel.tests.signed_in_client import REAL_KEY_FILE, TEST_SERVER_URL
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, run_command, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

TURN_SECONDS    = 240
SOCKET_PATH     = LISTENER_PREFIX.rstrip( "-" )          # the word Lupin gives as `delivery_path` for a reply a persona's held socket took (E6)
NO_SOCKET_ID    = "deadbeef"                            # a persona id no kernel holds a socket for
FRAME_SECONDS   = 30
SPILL_SETTING   = "kernel voice out abstract spill characters"
SPILL_THRESHOLD = 400                     # lowered on the test's copy so that a model's abstract surely crosses it (ruling 1's copy)
KERNEL_ZONE     = "America/New_York"
POSTED_FIELDS   = { "notification_id", "http_status", "delivered", "delivery_path", "bytes", "spoken_chars", "document_mode" }

HELLO_PROMPT    = "Say hello"
PRESENT_PROMPT  = "Reply with one short spoken sentence saying you are here, and nothing else. Use no tool."
DOCUMENT_PROMPT = ( "Use no tool for this. Reply with exactly one spoken sentence saying the note is ready. Then a line holding only "
                    "<<<abstract followed by one sentence describing the note. Then a line holding only <<<document transient followed "
                    "by a short markdown note of three bullet points on why software is tested." )
SPILL_PROMPT    = ( "Use no tool and write no document block. Reply with exactly one spoken sentence saying the summary is on the card. "
                    "Then a line holding only <<<abstract followed by an abstract of at least 300 words, in plain paragraphs separated "
                    "by blank lines, on why software is tested." )


# ------------------------------------------------------------------------------------------------------------- the turn's reading


def get_log_directory( row ):
    """Ensures: the persona's log folder, as its row names it (under the test kernel's own folder, never the host's)."""
    assert row[ "log_dir" ], row
    return Path( row[ "log_dir" ] )


def send_and_wait_for_turn( row, text ):
    """
    Requires:
        - row is a spawned persona's row; text the message `lupin persona send` carries

    Ensures:
        - sends the text and returns the envelopes of the turn it ran, in log order: every envelope after the send that carries
          the turn id of the first `voice.posted` written after it
        - fails when no `voice.posted` arrives within TURN_SECONDS

    Raises:
        - ServerConnectionLost when the kernel's post met no answer (`http_status` null): the rerun rule's connection failure
    """
    directory = get_log_directory( row )
    before    = len( read_envelopes( directory ) )
    code, _, err = run_command( "persona", "send", row[ "persona_id" ], text, "--json" )
    assert code == 0, err
    deadline = time.monotonic() + TURN_SECONDS
    while time.monotonic() < deadline:
        later  = read_envelopes( directory )[ before: ]
        posted = [ envelope for envelope in later if envelope[ "kind" ] == "voice.posted" ]
        if posted:
            turn = [ envelope for envelope in later if envelope.get( "turn_id" ) == posted[ 0 ].get( "turn_id" ) ]
            if posted[ 0 ][ "data" ][ "http_status" ] is None: raise ServerConnectionLost( "the kernel's post of the reply met no answer from port 8000" )
            return turn
        time.sleep( 1 )
    pytest.fail( f"no voice.posted within {TURN_SECONDS} seconds of sending {text!r}" )


def find_data( turn, kind ):
    """Ensures: the data of the turn's one record of that kind; fails when there is not exactly one."""
    found = [ envelope[ "data" ] for envelope in turn if envelope[ "kind" ] == kind ]
    assert len( found ) == 1, f"{len( found )} {kind} records in the turn"
    return found[ 0 ]


def read_result_text( turn ):
    """Ensures: the final response of the turn's result frame, as the engine adapter reads it."""
    frames = [ envelope[ "data" ][ "raw" ] for envelope in turn if envelope[ "kind" ] == "engine.frame" and envelope[ "data" ][ "event_kind" ] == "result" ]
    assert len( frames ) == 1, f"{len( frames )} result frames in the turn"
    events = [ event for event in adapter.parse_frame( frames[ 0 ] ) if event.kind == "result" ]
    return events[ 0 ].text or ""


def build_spoken_text( turn ):
    """
    Ensures:
        - the spoken text of the turn's reply, rebuilt from its result frame as the session builds the post's `message`
          (`parse_pyramid`, then the spoken lines joined); `voice.result` carries its length (`spoken_chars`) and not its text
    """
    return notifications.build_spoken_message( pyramid.parse_pyramid( read_result_text( turn ) ) )


def is_void( turn ):
    """Ensures: True when the turn's log holds an `engine.frame` with `event_kind: tool_start` (log spec, amendment of 2026-12-01, row 189)."""
    return any( envelope[ "kind" ] == "engine.frame" and envelope[ "data" ][ "event_kind" ] == "tool_start" for envelope in turn )


def run_document_turn( row, prompt, runs ):
    """
    The plan's rule for a turn that asks for a document (decision 15): a run is void when the turn called a tool, and is
    repeated once.

    Ensures:
        - appends one line per run to `runs`, void or not, citing the record that voided it
        - returns the turn of the first run that is not void, or None after a second void run (the clause is then owed to phase
          5 under decision 16, not skipped)
    """
    for attempt in ( 1, 2 ):
        turn = send_and_wait_for_turn( row, prompt )
        if not is_void( turn ):
            runs.append( f"run {attempt}: not void" )
            return turn
        runs.append( f"run {attempt}: void, an engine.frame with event_kind tool_start in turn {turn[ 0 ].get( 'turn_id' )}" )
    return None


def read_copy_setting( root, name ):
    """Ensures: the whole number the test's copy of lupin's settings gives the setting (its last line, the baseline's or the block's)."""
    values = re.findall( rf"^{re.escape( name )}[ \t]*=[ \t]*(\d+)", ( root / "src/conf/lupin-app.ini" ).read_text( encoding="utf-8" ), re.MULTILINE )
    assert values, f"{name} is not in the test's copy"
    return int( values[ -1 ] )


def assert_posted_as_lupin_gave_it( posted ):
    """Ensures: the `voice.posted` holds its seven fields and no other, and Lupin answered the post (200 to 299)."""
    assert set( posted ) == POSTED_FIELDS, sorted( posted )
    assert isinstance( posted[ "http_status" ], int ) and 200 <= posted[ "http_status" ] <= 299, posted


def assert_document_name( name, persona_id, spoken ):
    """Ensures: the name is the ruled one, `yyyy.mm.dd-<persona_id>-<slug of the first spoken line>.md` (a collision's `-N` allowed)."""
    slug  = pyramid.build_document_slug( spoken.split( notifications.SPOKEN_LINE_SEPARATOR )[ 0 ] )
    today = { datetime.datetime.now( zoneinfo.ZoneInfo( KERNEL_ZONE ) ).date(), datetime.datetime.now( datetime.timezone.utc ).date() }
    assert re.fullmatch( rf"(\d{{4}}\.\d{{2}}\.\d{{2}})-{persona_id}-{re.escape( slug )}(?:-\d+)?\.md", name ), ( name, slug )
    assert datetime.datetime.strptime( name[ :10 ], "%Y.%m.%d" ).date() in today, name


def assert_frames_and_watch( kernel, row, turns ):
    """
    Requires:
        - kernel is the running test kernel the persona of `row` ran on; turns is a sequence of ( the turn's envelopes or None, its prompt )
    Ensures:
        - the frames the engine adapter read equal the session log's `engine.frame` records, by count and order
        - `persona watch <id> conversation --no-follow` prints each turn's envelope and then its text, in order; a None turn is passed over
    """
    envelopes = read_envelopes( get_log_directory( row ) )
    logged    = [ envelope[ "data" ][ "raw" ] for envelope in envelopes if envelope[ "kind" ] == "engine.frame" ]
    assert len( logged ) >= 3 * len( [ envelope for envelope in envelopes if envelope[ "kind" ] == "voice.posted" ] )
    assert read_frames_read( kernel[ "frames_read" ] ) == logged, "the frames the adapter read differ from the log's engine.frame records"

    code, out, err = run_command( "persona", "watch", row[ "persona_id" ], "conversation", "--no-follow" )
    assert code == 0, err
    position = 0
    for turn, prompt in turns:
        if turn is None: continue
        said = mapper.get_text( [ envelope for envelope in turn if envelope[ "kind" ] == "engine.frame" and envelope[ "data" ][ "event_kind" ] == "result" ][ 0 ][ "data" ] )[ 0 ]
        envelope_at = out.find( " you: ", position )
        prompt_at   = out.find( prompt, envelope_at )
        said_at     = out.find( " said: ", prompt_at )
        said        = said.replace( "  ", " " )                     # the watch's row folds a double space, as `watch.render` does
        assert -1 not in ( envelope_at, prompt_at, said_at ) and out.find( said, said_at ) == said_at + len( " said: " ), ( prompt, out[ position: ][ :3000 ] )
        position = said_at + len( said )


# ------------------------------------------------------------------------------------------------------------------- the tests


@run_with_one_rerun
def test_kernel_3_say_hello_reaches_the_signed_in_client_and_every_frame_and_the_watch_follow_the_turns( tmp_path ):
    """
    Kernel-3's own line, the test VM column (the plan's table "The stop, by name"):

    `lupin persona send <id> "Say hello"`: one notification in the web client's session with the spoken line, that is, the test's
    signed-in client (open decision 6) receives the notification's frame on its socket, with an id equal to
    `voice.posted.notification_id` and a message equal to the spoken text in `voice.result`; its `voice.result` holds
    `document_mode` null and `abstract_spilled` false; a turn that asks for a document (its prompt asks for the answer as a
    `<<<document` block in the reply text, so that no tool is invited; the run is void when the session log holds an
    `engine.frame` record with `event_kind: tool_start` for the turn, and is repeated once; a second void run makes the clause
    owed to phase 5, listed in the stop as owed under decision 16, which is not a skip); a turn whose detail spills; every frame
    of each turn in the session log, that is, the frames the engine adapter read equal the session log's `engine.frame` records,
    by count and order; the watch prints the envelope and the text in order.

    `voice.result` carries the spoken text's length and not the text: the message is compared with the spoken text rebuilt
    from the turn's result frame as the session builds it, and its length with `voice.result.spoken_chars` (question 2 of the
    report). The spill threshold is lowered so the spill does not hang on the model's length, on a second kernel of its own:
    "Say hello" runs under the threshold as shipped, so that a long hello is not spilled by the test's own setting.
    """
    runs = []
    with run_test_account_kernel( tmp_path ) as kernel:                     # the spill threshold as shipped: "Say hello" must not spill
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        assert row[ "state" ] == "idle", row
        try:
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                hello  = send_and_wait_for_turn( row, HELLO_PROMPT )
                posted, result = find_data( hello, "voice.posted" ), find_data( hello, "voice.result" )
                assert_posted_as_lupin_gave_it( posted )
                spoken = build_spoken_text( hello )
                note   = client.wait_for_notification( posted[ "notification_id" ], FRAME_SECONDS )
                assert note is not None, "the signed-in client received no frame with the reply's notification id"
                assert note[ "message" ] == spoken and len( spoken ) == result[ "spoken_chars" ], ( note[ "message" ], spoken, result[ "spoken_chars" ] )
                assert result[ "document_mode" ] is None and result[ "abstract_spilled" ] is False, result
                ours = [ read_notification( frame ) for frame in client.frames if ( read_notification( frame ) or {} ).get( "job_id" ) == persona_id ]
                assert len( ours ) == 1, f"{len( ours )} notifications of the persona in the client's session after the hello"

                document = run_document_turn( row, DOCUMENT_PROMPT, runs )
                print( "Kernel-3 document turn: " + "; ".join( runs ) )
                if document is not None:
                    result = find_data( document, "voice.result" )
                    assert_posted_as_lupin_gave_it( find_data( document, "voice.posted" ) )
                    assert result[ "document_mode" ] in pyramid.DOCUMENT_MODES and result[ "document_path" ], result
                    assert ( kernel[ "root" ] / result[ "document_path" ] ).is_file(), result[ "document_path" ]
            assert_frames_and_watch( kernel, row, ( ( hello, HELLO_PROMPT ), ( document, DOCUMENT_PROMPT ) ) )
        finally:
            stop_persona( persona_id )

    with run_test_account_kernel( tmp_path, { SPILL_SETTING: str( SPILL_THRESHOLD ) } ) as kernel:   # a kernel of its own for the spill
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ):
                spill  = send_and_wait_for_turn( row, SPILL_PROMPT )
                result = find_data( spill, "voice.result" )
                assert_posted_as_lupin_gave_it( find_data( spill, "voice.posted" ) )
                assert result[ "abstract_spilled" ] is True and result[ "abstract_chars" ] > SPILL_THRESHOLD, result
                assert ( kernel[ "root" ] / result[ "document_path" ] ).is_file(), result[ "document_path" ]
            assert_frames_and_watch( kernel, row, ( ( spill, SPILL_PROMPT ), ) )
        finally:
            stop_persona( persona_id )
    if document is None: pytest.xfail( "owed to phase 5 under decision 16 (not a skip): the document turn was void twice; " + "; ".join( runs ) )


@run_with_one_rerun
def test_voice_6_a_reply_reaches_the_connected_test_account_as_a_task_card_and_nobody_connected_is_recorded_as_given( test_account_kernel ):
    """
    Voice-6, the test VM column:

    a reply with the human connected: `queued`, `delivered` true, `delivery_path` `queue`; on the persona's own card as a task,
    that is, the test's signed-in client (open decision 6) receives the notification's frame on its socket, with an id equal to
    `voice.posted.notification_id` and a message equal to the spoken text in `voice.result`, whose type is `task` and whose
    `job_id` is the persona's id (voice-out spec, line 203); a reply with nobody connected, from Kernel-4 on: `delivered` true
    by the path of the persona's held socket (E6; the voice-out spec's amendment of 2026-12-01, line 205: from Kernel-4 on the answer is
    `delivered: true` by the socket's path); a reply with nobody connected for a persona whose socket is not held (its own test below): `user_not_available`,
    `delivered` false, `delivery_path` null; each `voice.posted` as Lupin gave it.

    Lupin's `status` word (`queued`, `user_not_available`) is not a field of `voice.posted` (log spec, amendment of 2026-12-01,
    row 176: `read_answer` keeps three words); the record's words are asserted as given, and the status word is question 3 of
    the report. The message is compared as in Kernel-3's test (question 2).
    """
    kernel     = test_account_kernel
    row        = spawn_the_chief_of_staff()
    persona_id = row[ "persona_id" ]
    try:
        with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
            connected = send_and_wait_for_turn( row, PRESENT_PROMPT )
            posted, result = find_data( connected, "voice.posted" ), find_data( connected, "voice.result" )
            assert_posted_as_lupin_gave_it( posted )
            assert ( posted[ "delivered" ], posted[ "delivery_path" ] ) == ( True, "queue" ), posted
            spoken = build_spoken_text( connected )
            note   = client.wait_for_notification( posted[ "notification_id" ], FRAME_SECONDS )
            assert note is not None, "the signed-in client received no frame with the reply's notification id"
            assert note[ "message" ] == spoken and len( spoken ) == result[ "spoken_chars" ], ( note[ "message" ], spoken )
            assert ( note[ "type" ], note[ "job_id" ] ) == ( "task", persona_id ), ( note[ "type" ], note[ "job_id" ] )
        time.sleep( 1 )                                                   # probe 6, L: answered as to nobody at once after the close
        nobody = send_and_wait_for_turn( row, PRESENT_PROMPT )
        posted = find_data( nobody, "voice.posted" )
        assert_posted_as_lupin_gave_it( posted )
        assert ( posted[ "delivered" ], posted[ "delivery_path" ] ) == ( True, SOCKET_PATH ), posted      # E6: the persona's own socket is held (Kernel-4), so Lupin answers by its path
    finally:
        stop_persona( persona_id )


@run_with_one_rerun
def test_voice_6_a_reply_with_nobody_connected_for_a_persona_whose_socket_is_not_held_is_answered_user_not_available( test_account_kernel ):
    """
    Voice-6's earlier reading, kept for a persona whose socket is not held (E6; the voice-out spec's amendment of 2026-12-01, line 205:
    at Kernel-3, where the kernel held no socket, the answer is `user_not_available`, `delivered` false, `delivery_path` null).

    No restart is needed: the post is the kernel's own reply post (`reply_post.build_reply_request`, the shared sender) for a persona id
    no kernel holds a socket for (NO_SOCKET_ID), with the human not connected. Lupin's answer is read as `voice.posted` reads it
    (`reply_post.read_answer`) and is asserted as given.
    """
    kernel  = test_account_kernel
    address, headers = reply_post.build_reply_request( TEST_SERVER_URL, "No socket is held for this persona.", "", NO_SOCKET_ID,
                                                       build_sender_id( "agy", "lupin", NO_SOCKET_ID ), str( kernel[ "email" ] ),
                                                       Path( REAL_KEY_FILE ).expanduser().read_text( encoding="utf-8" ).strip() )
    status, reply = send_request( "POST", address[ len( TEST_SERVER_URL ): ], headers=headers )
    given = reply_post.read_answer( status, reply )
    assert status is not None and 200 <= status <= 299, f"the door answered {status}"
    assert ( given[ "delivered" ], given[ "delivery_path" ] ) == ( False, None ), given


@run_with_one_rerun
def test_voice_2_a_document_turn_writes_a_transient_document_with_the_ruled_name_and_the_link_line_unspilled( test_account_kernel ):
    """
    Voice-2, the test VM column, but its last clause:

    a transient document under `io/tmp/` with the ruled name; the link line in the abstract; `abstract_spilled` false when the
    abstract is under the threshold.

    `io/tmp/` is the copy's own (ruling 1's copy is the Lupin root the kernel writes under); the viewer's clause is the next test,
    not run. The turn follows the document turn's void rule (decision 15): void when it calls a tool, repeated once; a second void
    run leaves the clause owed to phase 5.
    """
    kernel, runs = test_account_kernel, []
    row          = spawn_the_chief_of_staff()
    persona_id   = row[ "persona_id" ]
    try:
        with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
            turn = run_document_turn( row, DOCUMENT_PROMPT, runs )
            print( "Voice-2 document turn: " + "; ".join( runs ) )
            if turn is None: pytest.xfail( "owed to phase 5 under decision 16 (not a skip): the document turn was void twice; " + "; ".join( runs ) )
            posted, result = find_data( turn, "voice.posted" ), find_data( turn, "voice.result" )
            assert_posted_as_lupin_gave_it( posted )
            assert result[ "document_mode" ] == "transient" and result[ "abstract_spilled" ] is False, result
            assert result[ "abstract_chars" ] <= read_copy_setting( kernel[ "root" ], SPILL_SETTING ), result   # under the threshold, as the clause has it
            path = result[ "document_path" ]
            assert path and path.startswith( "io/tmp/" ) and ( kernel[ "root" ] / path ).is_file(), path
            name = path[ len( "io/tmp/" ): ]
            assert_document_name( name, persona_id, build_spoken_text( turn ) )
            note = client.wait_for_notification( posted[ "notification_id" ], FRAME_SECONDS )
            assert note is not None, "the signed-in client received no frame with the reply's notification id"
            assert note[ "abstract" ].endswith( pyramid.build_link_line( "transient", name ) ), note[ "abstract" ]
    finally:
        stop_persona( persona_id )


def test_voice_2_the_viewer_renders_the_transient_document_for_the_signed_in_client():
    """
    Voice-2, the test VM column, its last clause:

    the viewer renders it, `EXECUTOR: AI`: the test's signed-in client fetches `GET /api/docs/file?path=lupin/io/tmp/<file>` and
    passes on 200 with a body equal to the file the kernel wrote.

    Not run: port 8000's viewer serves lupin's checkout (`/mnt/lupin-data/lupin`, mounted at `/var/lupin`), and the kernel under
    ruling 1 writes its documents under the copy's own root; writing the document into lupin's checkout is forbidden by the
    builder's loader (María, 2026-12-02 22:32). Question 1 of seat 1's report, for planning.
    """
    pytest.skip( "not run: the viewer on port 8000 serves lupin's checkout, the kernel under ruling 1 writes under its copy, and "
                 "lupin's checkout is never written (question 1 of seat 1's report)" )


@run_with_one_rerun
def test_voice_3_an_abstract_over_the_threshold_leaves_the_head_and_the_link_on_the_card( tmp_path ):
    """
    Voice-3, the test VM column:

    an abstract over the threshold: the card keeps the head and the link; `abstract_spilled: true`.

    The threshold is lowered on the test's copy (`kernel voice out abstract spill characters` = SPILL_THRESHOLD) so the clause does
    not hang on the model's length. The card is the abstract the signed-in client receives; its head is compared with the head
    `cut_abstract_head` takes from the reply's abstract, rebuilt from the result frame.
    """
    with run_test_account_kernel( tmp_path, { SPILL_SETTING: str( SPILL_THRESHOLD ) } ) as kernel:
        row        = spawn_the_chief_of_staff()
        persona_id = row[ "persona_id" ]
        try:
            with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
                turn   = send_and_wait_for_turn( row, SPILL_PROMPT )
                posted, result = find_data( turn, "voice.posted" ), find_data( turn, "voice.result" )
                assert_posted_as_lupin_gave_it( posted )
                assert result[ "abstract_spilled" ] is True and result[ "abstract_chars" ] > SPILL_THRESHOLD, result
                path = result[ "document_path" ]
                assert path and ( kernel[ "root" ] / path ).is_file(), path
                mode, name = result[ "document_mode" ], Path( path ).name
                abstract   = redact( pyramid.parse_pyramid( read_result_text( turn ) ).abstract )
                head       = pyramid.cut_abstract_head( abstract, SPILL_THRESHOLD )
                note       = client.wait_for_notification( posted[ "notification_id" ], FRAME_SECONDS )
                assert note is not None, "the signed-in client received no frame with the reply's notification id"
                assert note[ "abstract" ] == f"{head}\n\n{pyramid.build_link_line( mode, name )}", note[ "abstract" ]
                assert len( head ) <= SPILL_THRESHOLD and head
        finally:
            stop_persona( persona_id )
