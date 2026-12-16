"""
Outbound kernel voice, watch, and document tests on the test VM.

Each test starts a real kernel via `lupin kernel run` on a copy of the test account's settings. It spawns the chief of staff on the real `agy` engine and posts to port 8000 with the kernel's key. Posts target the test account, never the owner, using a browser-named session on Lupin's queue socket. Each test waits for `/health` and reruns once on a refused or reset connection. Fake-based counterparts live in `test_watch_turn.py`, `test_reply_post.py`, `test_notifications.py`, and `test_pyramid.py`. All tests carry the `testvm` marker and are deselected by default. Run them one at a time via `bash -ic` so the test account's environment variables load. Nothing writes under Lupin's checkout; documents land under the copy's own `io/tmp`, and no GPU is used.
"""
import datetime
import hashlib
import json
import re
import time
import zoneinfo
from pathlib import Path

import pytest

from uhw_kernel import notifications, pyramid, reply_post
from uhw_kernel.registry import build_sender_id
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.kernel_clock import get_now
from uhw_kernel.log import mapper
from uhw_kernel.redaction import redact
from uhw_kernel.tests.signed_in_client import ( ServerConnectionLost, SignedInClient, read_frames_read, read_notification,
                                                run_test_account_kernel, run_with_one_rerun, send_request, test_account_kernel )
from uhw_kernel.tests.signed_in_client import REAL_KEY_FILE, TEST_SERVER_URL
from uhw_kernel.tests.test_kernel_testvm import read_envelopes, run_command, spawn_the_chief_of_staff, stop_persona

pytestmark = pytest.mark.testvm

TURN_SECONDS    = 240
NO_SOCKET_ID    = "deadbeef"                            # a persona id no kernel holds a socket for
FRAME_SECONDS   = 30
SPILL_SETTING   = "kernel voice out abstract spill characters"
SPILL_THRESHOLD = 400                     # lowered on the test's copy so that a model's abstract surely crosses it (ruling 1's copy)
KERNEL_ZONE     = "America/New_York"
POSTED_FIELDS   = { "notification_id", "http_status", "delivered", "delivery_path", "connection_count", "bytes", "spoken_chars", "document_mode" }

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
    """
    Return the persona's log directory from its row.

    Requires:
        - row["log_dir"] is a non-empty path string.

    Ensures:
        - Returns a Path to the persona's log directory under the test kernel's folder.

    Raises:
        - AssertionError when row["log_dir"] is empty.
        - KeyError when "log_dir" is missing from row.
    """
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
    """
    Return the data of the turn's single record matching kind.

    Requires:
        - turn contains envelope mappings with "kind" and "data" keys.

    Ensures:
        - returns the "data" value of the unique record whose "kind" equals kind.

    Raises:
        - AssertionError when the turn does not contain exactly one record of that kind.
    """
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
    Rebuild the spoken text of a turn's reply from its result frame.

    Matches how the session builds the post's `message` by parsing the pyramid and joining spoken lines. The `voice.result` frame carries `spoken_chars` instead of the spoken text.

    Ensures:
        - returns the spoken text built via `parse_pyramid` and `build_spoken_message`

    Raises:
        - nothing
    """
    return notifications.build_spoken_message( pyramid.parse_pyramid( read_result_text( turn ) ) )


def hash_text( text ):
    """Ensures: the SHA-256 of the text's UTF-8 bytes, in lower-case hexadecimal, as `voice.result` carries it."""
    return hashlib.sha256( text.encode( "utf-8" ) ).hexdigest()


def is_void( turn ):
    """
    Return whether a turn contains a tool_start engine frame.

    Requires:
        - turn is an iterable of envelope mappings with kind and data keys.

    Ensures:
        - Returns True when any envelope has kind "engine.frame" and data["event_kind"] "tool_start".
        - Returns False otherwise.

    Raises:
        - nothing
    """
    return any( envelope[ "kind" ] == "engine.frame" and envelope[ "data" ][ "event_kind" ] == "tool_start" for envelope in turn )


def run_document_turn( row, prompt, runs ):
    """
    Run a document turn, retrying once if a tool call voids it.

    Ensures:
        - appends one line per run to `runs`, citing the voiding record when void
        - returns the first non-void turn, or None after a second void run

    Raises:
        - nothing
    """
    for attempt in ( 1, 2 ):
        turn = send_and_wait_for_turn( row, prompt )
        if not is_void( turn ):
            runs.append( f"run {attempt}: not void" )
            return turn
        runs.append( f"run {attempt}: void, an engine.frame with event_kind tool_start in turn {turn[ 0 ].get( 'turn_id' )}" )
    return None


def read_copy_setting( root, name ):
    """
    Read the last integer value for a setting from the test copy of lupin-app.ini.

    Requires:
        - root is a Path to the test copy containing src/conf/lupin-app.ini.
        - name is a setting key with at least one integer value in that file.

    Ensures:
        - returns the last integer assigned to name (from the baseline or a later block).

    Raises:
        - AssertionError when name is not found in the file.
    """
    values = re.findall( rf"^{re.escape( name )}[ \t]*=[ \t]*(\d+)", ( root / "src/conf/lupin-app.ini" ).read_text( encoding="utf-8" ), re.MULTILINE )
    assert values, f"{name} is not in the test's copy"
    return int( values[ -1 ] )


def assert_posted_as_lupin_gave_it( posted ):
    """
    Assert that a voice.posted payload has the expected fields and a 2xx HTTP status.

    Requires:
        - posted is a mapping representing a voice.posted payload

    Ensures:
        - posted has exactly its eight expected fields and no others
        - posted["http_status"] is an integer from 200 to 299

    Raises:
        - AssertionError when the field set differs or http_status is not an integer from 200 to 299
    """
    assert set( posted ) == POSTED_FIELDS, sorted( posted )
    assert isinstance( posted[ "http_status" ], int ) and 200 <= posted[ "http_status" ] <= 299, posted


def assert_document_name( name, persona_id, spoken ):
    """
    Assert that a document name matches the expected date, persona, and slug format.

    Ensures:
        - `name` matches `yyyy.mm.dd-<persona_id>-<slug>.md` with an optional `-N` collision suffix.
        - The slug is derived from the first spoken line.
        - The date prefix matches today in the kernel timezone, and no other date.

    Raises:
        - AssertionError when the name format or date prefix does not match.
    """
    slug  = pyramid.build_document_slug( spoken.split( notifications.SPOKEN_LINE_SEPARATOR )[ 0 ] )
    today = get_now( zoneinfo.ZoneInfo( KERNEL_ZONE ) ).date()
    assert re.fullmatch( rf"(\d{{4}}\.\d{{2}}\.\d{{2}})-{persona_id}-{re.escape( slug )}(?:-\d+)?\.md", name ), ( name, slug )
    assert datetime.datetime.strptime( name[ :10 ], "%Y.%m.%d" ).date() == today, name


def assert_frames_and_watch( kernel, row, turns ):
    """
    Assert that logged engine frames and watch output match the recorded turns.

    Requires:
        - `kernel` is the running test kernel that ran the persona in `row`.
        - `turns` is a sequence of `(envelopes_or_none, prompt)` pairs.

    Ensures:
        - Engine frames read by the adapter match logged `engine.frame` records in count and order.
        - `persona watch <id> conversation --no-follow` prints each non-None turn's prompt and reply in order.

    Raises:
        - AssertionError when logged frames or watch output do not match the expected turns.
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
    Verify outbound notifications, document and spill turns, frame logs, and watch output.

    Runs hello and document turns on a kernel with the default spill threshold.
    Checks the notification against rebuilt spoken text and voice.result.spoken_chars.
    A second kernel lowers the spill threshold so the spill turn is independent of model length.

    Requires:
        - A test VM environment able to run the test account kernel and signed-in client.

    Ensures:
        - The signed-in client receives one notification matching the hello turn id and spoken text.
        - The hello turn sets document_mode to None and abstract_spilled to False.
        - A valid document turn writes a file at document_path with a valid document_mode.
        - The spill turn sets abstract_spilled to True and writes a file at document_path.
        - Logged engine.frame records match adapter frames and watch output follows turn order.

    Raises:
        - pytest.outcomes.XFailed when the document turn is void with tool_start frames twice.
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
                assert hash_text( note[ "message" ] ) == result[ "spoken_sha256" ], ( note[ "message" ], result[ "spoken_sha256" ] )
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
    if document is None: pytest.fail( "the document turn was void twice; " + "; ".join( runs ) )


@run_with_one_rerun
def test_voice_6_a_reply_reaches_the_connected_test_account_as_a_task_card_and_nobody_connected_is_recorded_as_given( test_account_kernel ):
    """
    Verify reply delivery with a connected client and after the client disconnects.

    With a signed-in client connected, the reply is queued and arrives as a task notification on the client socket. The notification matches the posted notification ID, spoken text, and persona job ID. After the client disconnects, the `voice.posted` record reports `delivered` false with no `delivery_path`, though the persona's socket is held.

    Requires:
        - `test_account_kernel` provides valid `email` and `password` credentials for the test account.

    Ensures:
        - Connected replies deliver a matching task notification frame and record `delivery_path` as `queue`.
        - Disconnected replies record `delivered` false and `delivery_path` as None.
        - The spawned persona is stopped in cleanup.

    Raises:
        - AssertionError when any delivery field or notification frame fails verification.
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
            assert posted[ "connection_count" ] == 1, posted              # the test's own client is the one session Lupin counted
            spoken = build_spoken_text( connected )
            note   = client.wait_for_notification( posted[ "notification_id" ], FRAME_SECONDS )
            assert note is not None, "the signed-in client received no frame with the reply's notification id"
            assert note[ "message" ] == spoken and len( spoken ) == result[ "spoken_chars" ], ( note[ "message" ], spoken )
            assert hash_text( note[ "message" ] ) == result[ "spoken_sha256" ], ( note[ "message" ], result[ "spoken_sha256" ] )
            assert ( note[ "type" ], note[ "job_id" ] ) == ( "task", persona_id ), ( note[ "type" ], note[ "job_id" ] )
        time.sleep( 1 )                                                   # probe 6, L: answered as to nobody at once after the close
        nobody = send_and_wait_for_turn( row, PRESENT_PROMPT )
        posted = find_data( nobody, "voice.posted" )
        assert_posted_as_lupin_gave_it( posted )
        assert ( posted[ "delivered" ], posted[ "delivery_path" ] ) == ( False, None ), posted          # row 373: the persona's held socket is no way to the human
    finally:
        stop_persona( persona_id )


@run_with_one_rerun
def test_voice_6_a_reply_with_nobody_connected_for_a_persona_whose_socket_is_not_held_is_answered_user_not_available( test_account_kernel ):
    """
    Verify a reply for an unheld persona socket returns undelivered with no path.

    No restart is needed because the test posts directly with `reply_post.build_reply_request` for `NO_SOCKET_ID` while nobody is connected. Lupin's answer is parsed with `reply_post.read_answer`.

    Requires:
        - `test_account_kernel` provides the test account email and `REAL_KEY_FILE` holds a valid key.

    Ensures:
        - The POST response has a 2xx HTTP status.
        - The parsed answer has `delivered` set to `False` and `delivery_path` set to `None`.

    Raises:
        - AssertionError when the HTTP status is not 2xx or the answer fields differ.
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
    Verify a document turn writes a named transient file and an unspilled link line.

    The file is written under `io/tmp/` in the kernel's Lupin root. A turn that calls a tool is void and retried once. Two void runs mark the test as expected failure.

    Requires:
        - `test_account_kernel` provides a running kernel root and signed-in credentials.

    Ensures:
        - `io/tmp/` contains a transient document matching the persona and spoken text naming rule.
        - `abstract_spilled` is false when `abstract_chars` stays within the configured spill threshold.
        - The client notification abstract ends with the transient document link line.
        - The spawned chief-of-staff persona is stopped in the cleanup block.

    Raises:
        - `AssertionError` when any document, threshold, or notification assertion fails.
    """
    kernel, runs = test_account_kernel, []
    row          = spawn_the_chief_of_staff()
    persona_id   = row[ "persona_id" ]
    try:
        with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
            turn = run_document_turn( row, DOCUMENT_PROMPT, runs )
            print( "Voice-2 document turn: " + "; ".join( runs ) )
            if turn is None: pytest.fail( "the document turn was void twice; " + "; ".join( runs ) )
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
            assert hash_text( note[ "message" ] ) == result[ "spoken_sha256" ], ( note[ "message" ], result[ "spoken_sha256" ] )
    finally:
        stop_persona( persona_id )


def test_voice_2_the_viewer_renders_the_transient_document_for_the_signed_in_client():
    """
    Skip the viewer rendering test for transient kernel documents.

    The intended check fetches `GET /api/docs/file?path=lupin/io/tmp/<file>` as a signed-in client and expects HTTP 200 with the kernel-written body. The viewer on port 8000 serves lupin's checkout (`/mnt/lupin-data/lupin`, mounted at `/var/lupin`). The kernel writes documents under its own copy's root. The builder's loader forbids writing into lupin's checkout.

    Ensures:
        - Calls pytest.skip unconditionally.

    Raises:
        - pytest.skip.Exception when called.
    """
    pytest.skip( "not run: the viewer on port 8000 serves lupin's checkout, the kernel under ruling 1 writes under its copy, and "
                 "lupin's checkout is never written (question 1 of seat 1's report)" )


@run_with_one_rerun
def test_voice_3_an_abstract_over_the_threshold_leaves_the_head_and_the_link_on_the_card( tmp_path ):
    """
    Verify that an abstract over the threshold leaves the head and link on the card.

    The spill threshold is lowered on the test kernel copy to `SPILL_THRESHOLD` so the check does not depend on model output length. The card is the abstract received by the signed-in client. Its head is compared with the head `cut_abstract_head` extracts from the reply abstract rebuilt from the result frame.

    Requires:
        - `tmp_path` is a writable temporary directory for the test kernel copy.

    Ensures:
        - The `voice.result` event reports `abstract_spilled` as true and writes the document file.
        - The signed-in client receives a notification whose abstract matches the cut head and link line.

    Raises:
        - AssertionError when any spill flag, document file, or notification card check fails.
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
