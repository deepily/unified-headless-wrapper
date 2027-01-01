"""
Tests for the log mapper across the record catalogue and view visibility rules.

Covers every kind in the log catalogue against the level table and engine frame rules. Also checks which block kinds appear in each console view.
"""

import json

import pytest

from uhw_kernel.log import mapper
from uhw_kernel.session_log import CATALOGUE     # the writer's closed list: every kind it accepts

LEVEL_NAMES = ( mapper.ALERT, mapper.NOTICE, mapper.INFO )


def make_record( kind, data=None ):
    """Ensures: returns a log envelope of the kind."""
    return { "timestamp": "2026-12-01T12:04:01.000000Z", "kind": kind, "data": data or {} }


def test_every_level_names_a_kind_of_the_catalogue():
    """A level for a kind missing from the catalogue fails."""
    missing = [ kind for kind in mapper.LEVELS if kind not in CATALOGUE ]
    assert missing == []


@pytest.mark.parametrize( "kind", sorted( mapper.LEVELS ) )
def test_every_kind_in_the_level_table_yields_a_named_block_or_nothing( kind ):
    """
    Verify that every kind in the level table maps to a named kernel block.

    Requires:
        - `kind` is a key from the mapper's level table.

    Ensures:
        - Mapping a record of `kind` returns a block named `kind`.
        - The returned block has a valid level name and kernel role and kind.

    Raises:
        - AssertionError when the mapped block is missing or has unexpected fields.
    """
    data  = { "line": "respin", "expected": False, "needs_repair": True }
    block = mapper.map_record( make_record( kind, data ), {} )
    assert block is not None
    assert block[ "name" ] == kind
    assert block[ "level" ] in LEVEL_NAMES
    assert block[ "role" ] == "kernel" and block[ "kind" ] == "kernel"


def test_every_silent_kind_yields_nothing():
    """
    Verify that the five kinds of `SILENT` return None from the log mapper.

    Ensures:
        - every kind of `SILENT` maps to None, with or without data.

    Raises:
        - AssertionError when any such kind produces a block.
    """
    assert len( mapper.SILENT ) == 5
    for kind in mapper.SILENT:
        assert mapper.map_record( make_record( kind ), {} ) is None, kind
        assert mapper.map_record( make_record( kind, { "line": "respin", "level": "alert" } ), {} ) is None, kind


def test_every_kind_of_the_writer_stands_in_exactly_one_place():
    """
    Row 197: the completeness test of the level table, a unit test of no gate.

    Ensures:
        - no kind of `CATALOGUE` is in none of `LEVELS`, `SILENT` and `MAPPED_BY_CONTENT`.
        - no kind is in two of them.
        - no place names a kind the writer does not accept.
        - the counts are those of the amendment: 109 kinds, 102 levels (41 and 61), five silent, two by content.

    Raises:
        - AssertionError naming the misplaced kinds.
    """
    assert mapper.find_unplaced_kinds( CATALOGUE ) == []
    assert mapper.find_kinds_placed_twice() == []
    assert mapper.find_stray_kinds( CATALOGUE ) == []
    assert ( len( CATALOGUE ), len( mapper.LEVELS ), len( mapper.SILENT ), len( mapper.MAPPED_BY_CONTENT ) ) == ( 123, 116, 5, 2 )      # vetting AB adds `vetting.verdict` and `vetting.unfinished`; row 264 adds `session.scope_ended`; row 316 `turn.cut`; R2 `inbox.broadcast_ack_failed`; T5 `engine.refused_repeat`; stage 7 the gate reader's two; `engine.hook_file_unusable` one; AN the mirror's two; AO one


def test_the_completeness_check_fails_on_each_of_its_three_faults():
    """
    Verify that each of the three finders reports its planted fault.

    Ensures:
        - a writer's kind missing from every place is found unplaced.
        - a kind in both the level table and `SILENT` is found placed twice.
        - a level for a kind the writer does not accept is found stray.

    Raises:
        - AssertionError when a finder misses its planted fault.
    """
    assert mapper.find_unplaced_kinds( CATALOGUE | { "planted.kind" } ) == [ "planted.kind" ]
    assert mapper.find_kinds_placed_twice( { **mapper.LEVELS, "gate.allow": mapper.INFO } ) == [ "gate.allow" ]
    assert mapper.find_kinds_placed_twice( mapper.LEVELS, mapper.SILENT, mapper.MAPPED_BY_CONTENT | { "engine.meter" } ) == [ "engine.meter" ]
    assert mapper.find_stray_kinds( CATALOGUE, { **mapper.LEVELS, "planted.kind": mapper.INFO } ) == [ "planted.kind" ]
    assert mapper.find_unplaced_kinds( CATALOGUE, { kind: level for kind, level in mapper.LEVELS.items() if kind != "kernel.started" } ) == [ "kernel.started" ]


def test_console_1_the_seven_kinds_read_from_their_data_give_each_of_their_levels():
    """
    Console-1 (row 197): each kind read from its data gives each of its levels.

    Ensures:
        - `api.refused` is alert for the 500 word, notice for a 403 word, info for another word.
        - `engine.login`, `provision.worktree`, `session.resume_deferred`, `watch.memory`, `session.interrupt_exit`
          and `job.finished` give each of their levels as the amendment rules.

    Raises:
        - AssertionError naming the kind and the data whose level differs.
    """
    cases = [ ( "api.refused", { "code": "internal_error" }, mapper.ALERT ), ( "api.refused", { "code": "operator_only" }, mapper.NOTICE ),
              ( "api.refused", { "code": "caller_unidentified" }, mapper.NOTICE ), ( "api.refused", { "code": "state_conflict" }, mapper.INFO ),
              ( "engine.login", { "state": "lapsed" }, mapper.ALERT ), ( "engine.login", { "state": "ok" }, mapper.INFO ),
              ( "engine.login", { "state": "unknown" }, mapper.INFO ),
              ( "provision.worktree", { "status": "refused", "setup": [] }, mapper.ALERT ),
              ( "provision.worktree", { "status": "created", "setup": [ { "exit_code": 1 } ] }, mapper.ALERT ),
              ( "provision.worktree", { "status": "created", "setup": [ { "exit_code": 0 } ] }, mapper.INFO ),
              ( "provision.worktree", { "status": "reused", "setup": None }, mapper.INFO ),
              ( "session.resume_deferred", { "reason": "engine_quota" }, mapper.INFO ),
              ( "session.resume_deferred", { "reason": "host_capacity" }, mapper.NOTICE ),
              ( "session.resume_deferred", { "reason": "adopt_failed" }, mapper.NOTICE ),
              ( "watch.memory", { "line": "respin", "action": "advise", "level": "alert" }, mapper.ALERT ),
              ( "watch.memory", { "line": "notice", "action": "none" }, mapper.NOTICE ),
              ( "session.interrupt_exit", { "forced": True }, mapper.NOTICE ), ( "session.interrupt_exit", { "forced": False }, mapper.INFO ),
              ( "job.finished", { "ok": False }, mapper.NOTICE ), ( "job.finished", { "ok": True }, mapper.INFO ) ]
    for kind, data, expected in cases:
        block = mapper.map_record( make_record( kind, data ), {} )
        assert block[ "level" ] == expected, ( kind, data )
    assert len( { kind for kind, _, _ in cases } ) == 7


def test_console_1_the_five_failures_are_shown_in_the_conversation_view():
    """
    Console-1 (row 197): each of the five failures is shown in the `conversation` view.

    Ensures:
        - `session.crashed`, `session.crash_looping`, `session.oom_killed`, `inbox.undelivered` and `gate.grant_refused`
          each map to an alert block that `is_visible` shows in the `conversation` view.

    Raises:
        - AssertionError naming the kind that is not shown.
    """
    for kind in ( "session.crashed", "session.crash_looping", "session.oom_killed", "inbox.undelivered", "gate.grant_refused" ):
        block = mapper.map_record( make_record( kind, { "persona_id": "p1" } ), {} )
        assert block[ "level" ] == mapper.ALERT, kind
        assert mapper.is_visible( block, "conversation" ), kind


def test_the_403_and_500_words_are_read_from_the_control_api_table():
    """
    Verify that `api.refused`'s words come from the control API's one table.

    Ensures:
        - `FORBIDDEN_CODES` is the four 403 words and `FAULT_CODES` the one 500 word.

    Raises:
        - AssertionError when the sets differ.
    """
    assert mapper.FORBIDDEN_CODES == { "claim_refused", "operator_only", "not_your_persona", "caller_unidentified" }
    assert mapper.FAULT_CODES == { "internal_error" }


def test_levels_of_the_conditional_kinds():
    """
    Verify mapped log levels for event kinds whose level depends on record data.

    Ensures:
        - watch.pressure maps to alert for respin and notice for notice.
        - session.exited maps to info when expected and alert when unexpected.
        - voice.result maps to notice when repair is needed and returns None otherwise.

    Raises:
        - AssertionError when any mapped level or None result differs from expected.
    """
    level = lambda kind, data: mapper.map_record( make_record( kind, data ), {} )
    assert level( "watch.pressure", { "line": "respin" } )[ "level" ] == mapper.ALERT
    assert level( "watch.pressure", { "line": "notice" } )[ "level" ] == mapper.NOTICE
    assert level( "session.exited", { "expected": True } )[ "level" ] == mapper.INFO
    assert level( "session.exited", { "expected": False } )[ "level" ] == mapper.ALERT
    assert level( "voice.result", { "needs_repair": True } )[ "level" ] == mapper.NOTICE
    assert level( "voice.result", { "needs_repair": False } ) is None


def test_the_two_outbound_levels_of_row_216():
    """
    Verify outbound log levels for `voice.posted` and `advice.undelivered` records.

    Checks that `voice.posted` maps to info when answered and notice when unanswered. Checks that `advice.undelivered` maps to notice.

    Ensures:
        - `voice.posted` with HTTP 200 and delivered maps to info.
        - `voice.posted` with HTTP 404 or missing HTTP status maps to notice.
        - `advice.undelivered` maps to notice.

    Raises:
        - AssertionError when any mapped level differs from the expected level.
    """
    level = lambda kind, data: mapper.map_record( make_record( kind, data ), {} )[ "level" ]
    assert level( "voice.posted", { "http_status": 200, "delivered": True } ) == mapper.INFO
    assert level( "voice.posted", { "http_status": 404 } ) == mapper.NOTICE
    assert level( "voice.posted", { "http_status": None } ) == mapper.NOTICE
    assert level( "advice.undelivered", { "error": "user_not_available" } ) == mapper.NOTICE


def test_the_two_model_kinds_of_the_amendment_of_2026_11_29():
    """
    Verify log levels for session model change and report events.

    Ensures:
        - `mapper.LEVELS["session.model_changed"]` equals `mapper.NOTICE`.
        - `mapper.LEVELS["session.model_reported"]` equals `mapper.INFO`.

    Raises:
        - AssertionError when either event maps to a different log level.
    """
    assert mapper.LEVELS[ "session.model_changed" ] == mapper.NOTICE
    assert mapper.LEVELS[ "session.model_reported" ] == mapper.INFO


def test_engine_frames_follow_text_at_and_index_the_call():
    """
    Verify that engine frames follow `text_at` paths and index tool names by call ID.

    Ensures:
        - `tool_start` frames resolve nested `text_at` paths and record the tool name under `call_id`.
        - `tool_end` frames stringify extracted values and reuse the indexed tool name.

    Raises:
        - AssertionError when mapped blocks or indexed call names do not match expectations.
    """
    names = {}
    tool  = make_record( "engine.frame", { "event_kind": "tool_start", "call_id": "c1", "tool": "shell",
                                           "raw": { "a": { "b": [ "ls" ] } }, "text_at": [ "a", "b", 0 ] } )
    done  = make_record( "engine.frame", { "event_kind": "tool_end", "call_id": "c1", "raw": { "out": 7 }, "text_at": [ "out" ] } )
    block = mapper.map_record( tool, names )
    assert ( block[ "kind" ], block[ "name" ], block[ "text" ] ) == ( "tool_call", "shell", "ls" )
    assert names == { "c1": "shell" }
    block = mapper.map_record( done, names )
    assert ( block[ "kind" ], block[ "name" ], block[ "text" ] ) == ( "tool_result", "shell", "7" )


def test_a_path_that_falls_in_a_cut_record_is_truncated():
    """
    Verify that a text path into a cut record produces an empty truncated block.

    Ensures:
        - The mapped block has empty text and its truncated flag is True.

    Raises:
        - AssertionError when the mapped block text is non-empty or truncated is not True.
    """
    record = make_record( "engine.frame", { "event_kind": "result", "raw": { "head": "x" }, "text_at": [ "result" ] } )
    block  = mapper.map_record( record, {} )
    assert ( block[ "text" ], block[ "truncated" ] ) == ( "", True )


def test_a_value_that_is_not_text_is_returned_as_json():
    """
    Verify that mapper.get_text serializes non-text values as JSON without truncation.

    Ensures:
        - The returned text parses back to the original mapping and truncated is False.

    Raises:
        - AssertionError when the parsed JSON does not match or truncated is not False.
    """
    text, truncated = mapper.get_text( { "raw": { "k": { "n": [ 1, 2 ] } }, "text_at": [ "k" ] } )
    assert json.loads( text ) == { "n": [ 1, 2 ] } and truncated is False


def test_deltas_usage_and_unknown_frames():
    """
    Verify that text, usage, and unknown engine frames map as expected.

    Ensures:
        - Text frames return None unless show_deltas is True, in which case name is "delta".
        - Usage and unknown event_kind frames return None.

    Raises:
        - AssertionError when any mapped frame result does not match the expected value.
    """
    frame = lambda event: make_record( "engine.frame", { "event_kind": event, "raw": { "t": "hi" }, "text_at": [ "t" ] } )
    assert mapper.map_record( frame( "text" ), {} ) is None
    assert mapper.map_record( frame( "text" ), {}, show_deltas=True )[ "name" ] == "delta"
    assert mapper.map_record( frame( "usage" ), {} ) is None
    assert mapper.map_record( frame( "mystery" ), {} ) is None


def test_the_init_frame_becomes_an_info_block_named_engine_init():
    """
    Verify an init engine frame maps to an info block named engine.init without raw data.

    Ensures:
        - The mapped block has name engine.init and info level.
        - The raw field is absent from the mapped block text.

    Raises:
        - AssertionError when the mapped block fails the name, level, or text assertions.
    """
    block = mapper.map_record( make_record( "engine.frame", { "event_kind": "init", "engine": "x", "raw": { "big": 1 } } ), {} )
    assert ( block[ "name" ], block[ "level" ] ) == ( "engine.init", mapper.INFO )
    assert "raw" not in block[ "text" ]


def test_the_view_rule():
    """
    Verify block visibility rules across conversation, work, and everything views.

    Checks text, delta, tool_call, and kernel blocks against mapper.is_visible.

    Ensures:
        - Text and alert blocks appear in all three views.
        - Tool call and notice blocks appear in work and everything views.
        - Info and delta blocks appear only in the everything view.

    Raises:
        - AssertionError when the views where mapper.is_visible is true do not match the expected list.
    """
    text    = { "kind": "text", "role": "assistant", "text": "a" }
    delta   = { **text, "name": "delta" }
    call    = { "kind": "tool_call", "text": "" }
    alert   = { "kind": "kernel", "level": mapper.ALERT }
    notice  = { "kind": "kernel", "level": mapper.NOTICE }
    info    = { "kind": "kernel", "level": mapper.INFO }
    shown   = lambda block: [ view for view in ( "conversation", "work", "everything" ) if mapper.is_visible( block, view ) ]
    assert shown( text )   == [ "conversation", "work", "everything" ]
    assert shown( alert )  == [ "conversation", "work", "everything" ]
    assert shown( call )   == [ "work", "everything" ]
    assert shown( notice ) == [ "work", "everything" ]
    assert shown( info )   == [ "everything" ]
    assert shown( delta )  == [ "everything" ]


def test_console_1_the_socket_levels_and_the_two_inbox_levels_of_row_212():
    """
    Verify socket and inbox event log levels, including data-driven socket levels.

    `socket.connected` and `socket.caught_up` compute their level from event data. The remaining socket and inbox events map to fixed levels.

    Ensures:
        - `socket.connected` and `socket.caught_up` return the expected level for each data case.
        - Fixed-level socket and inbox events map to their expected log levels.

    Raises:
        - AssertionError when any mapped log level does not match the expected value.
    """
    level = lambda kind, data: mapper.LEVELS[ kind ]( data ) if callable( mapper.LEVELS[ kind ] ) else mapper.LEVELS[ kind ]
    assert level( "socket.connected", { "attempt": 1, "down_seconds": None } ) == mapper.INFO
    assert level( "socket.connected", { "attempt": 2, "down_seconds": 12.5 } ) == mapper.NOTICE
    assert level( "socket.caught_up", { "answers": 1, "direct_messages": 0, "queued": 1, "cut": False } ) == mapper.INFO
    assert level( "socket.caught_up", { "answers": 0, "direct_messages": 200, "queued": 200, "cut": True } ) == mapper.NOTICE
    assert ( level( "socket.dropped", {} ), level( "socket.catch_up_failed", {} ), level( "socket.sign_in_refused", {} ) ) == ( mapper.NOTICE, mapper.NOTICE, mapper.ALERT )
    assert ( level( "inbox.received", {} ), level( "inbox.written", {} ) ) == ( mapper.INFO, mapper.INFO )


def test_mapper_watch_and_session_log_import_without_fastapi_or_uvicorn():
    """
    Verify that the mapper, the watch and the session log import without fastapi or uvicorn.

    Requires:
        - the `uhw_kernel` package is importable by the interpreter that runs the tests.

    Ensures:
        - a fresh interpreter, with both packages blocked, imports the three modules and exits 0.

    Raises:
        - nothing
    """
    import subprocess, sys
    program = ( "import sys\n"
                "class Block:\n"
                "    def find_spec( self, name, path=None, target=None ):\n"
                "        if name.split( '.' )[ 0 ] in ( 'fastapi', 'uvicorn' ): raise ModuleNotFoundError( name )\n"
                "sys.meta_path.insert( 0, Block() )\n"
                "import uhw_kernel.log.mapper, uhw_kernel.watch, uhw_kernel.session_log\n" )
    done = subprocess.run( [ sys.executable, "-c", program ], capture_output=True, text=True, env={ **__import__( "os" ).environ, "PYTHONPATH": ":".join( sys.path ) } )
    assert done.returncode == 0, done.stderr
