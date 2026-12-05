"""
Console-1: the mapper over one record of every kind in the log catalogue (log spec, Section 4;
console spec, Sections 3 and 11), and the view rule of console spec Section 4.
"""

import json

import pytest

from uhw_kernel.log import mapper

# The kinds of the log spec's Section 4 and its amendments that are not engine.* frames.
CATALOGUE = (
    "log.segment", "log.truncated", "log.swept",
    "session.spawned", "session.state", "session.interrupt", "session.respawn", "session.resume_mismatch",
    "session.exited", "session.stopped", "session.reattached", "session.resumed", "session.crashed",
    "session.crash_looping", "session.oom_killed", "session.resume_deferred",
    "session.model_changed", "session.model_reported", "session.interrupt_exit",
    "session.launch_refused", "session.launch_silent", "pressure.unmeasured",
    "kernel.stopping", "kernel.stopped", "kernel.started", "kernel.upgraded",
    "job.started", "job.finished", "job.skipped",
    "engine.stdin", "engine.frame", "engine.stderr",
    "inbox.received", "inbox.written", "inbox.duplicate", "inbox.rider", "inbox.rebuilt",
    "voice.result", "voice.posted", "voice.documents_off",
    "gate.allow", "gate.would_deny", "gate.deny", "gate.ask", "gate.unreachable",
    "ask.opened", "ask.answered", "ask.expired", "ask.escalated",
    "memento.rehydrated", "memento.none", "respin.requested", "respin.rehydrated", "respin.without_memento",
    "mandates.duplicate_global",
    "watch.held_turn", "watch.pressure", "watch.compacted", "watch.memory",
    "pressure.window_unknown", "memory.sample", "memory.uncapped",
    "host.memory", "host.pressure", "registry.written", "advice.undelivered",
    "socket.connected", "socket.dropped", "socket.sign_in_refused", "socket.caught_up", "socket.catch_up_failed",   # row 212
)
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
    data  = { "line": "respin", "expected": False, "needs_repair": True }
    block = mapper.map_record( make_record( kind, data ), {} )
    assert block is not None
    assert block[ "name" ] == kind
    assert block[ "level" ] in LEVEL_NAMES
    assert block[ "role" ] == "kernel" and block[ "kind" ] == "kernel"


def test_every_other_kind_yields_nothing():
    for kind in CATALOGUE:
        if kind in mapper.LEVELS or kind.startswith( "engine." ): continue
        assert mapper.map_record( make_record( kind ), {} ) is None, kind


def test_levels_of_the_conditional_kinds():
    level = lambda kind, data: mapper.map_record( make_record( kind, data ), {} )
    assert level( "watch.pressure", { "line": "respin" } )[ "level" ] == mapper.ALERT
    assert level( "watch.pressure", { "line": "notice" } )[ "level" ] == mapper.NOTICE
    assert level( "session.exited", { "expected": True } )[ "level" ] == mapper.INFO
    assert level( "session.exited", { "expected": False } )[ "level" ] == mapper.ALERT
    assert level( "voice.result", { "needs_repair": True } )[ "level" ] == mapper.NOTICE
    assert level( "voice.result", { "needs_repair": False } ) is None


def test_the_two_outbound_levels_of_row_216():
    """Console-1 (row 216, rulings 10 and 11): `voice.posted` is info when answered, a notice when not; `advice.undelivered` a notice."""
    level = lambda kind, data: mapper.map_record( make_record( kind, data ), {} )[ "level" ]
    assert level( "voice.posted", { "http_status": 200, "delivered": True } ) == mapper.INFO
    assert level( "voice.posted", { "http_status": 404 } ) == mapper.NOTICE
    assert level( "voice.posted", { "http_status": None } ) == mapper.NOTICE
    assert level( "advice.undelivered", { "error": "user_not_available" } ) == mapper.NOTICE


def test_the_two_model_kinds_of_the_amendment_of_2026_11_29():
    assert mapper.LEVELS[ "session.model_changed" ] == mapper.NOTICE
    assert mapper.LEVELS[ "session.model_reported" ] == mapper.INFO


def test_engine_frames_follow_text_at_and_index_the_call():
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
    record = make_record( "engine.frame", { "event_kind": "result", "raw": { "head": "x" }, "text_at": [ "result" ] } )
    block  = mapper.map_record( record, {} )
    assert ( block[ "text" ], block[ "truncated" ] ) == ( "", True )


def test_a_value_that_is_not_text_is_returned_as_json():
    text, truncated = mapper.get_text( { "raw": { "k": { "n": [ 1, 2 ] } }, "text_at": [ "k" ] } )
    assert json.loads( text ) == { "n": [ 1, 2 ] } and truncated is False


def test_deltas_usage_and_unknown_frames():
    frame = lambda event: make_record( "engine.frame", { "event_kind": event, "raw": { "t": "hi" }, "text_at": [ "t" ] } )
    assert mapper.map_record( frame( "text" ), {} ) is None
    assert mapper.map_record( frame( "text" ), {}, show_deltas=True )[ "name" ] == "delta"
    assert mapper.map_record( frame( "usage" ), {} ) is None
    assert mapper.map_record( frame( "mystery" ), {} ) is None


def test_the_init_frame_becomes_an_info_block_named_engine_init():
    block = mapper.map_record( make_record( "engine.frame", { "event_kind": "init", "engine": "x", "raw": { "big": 1 } } ), {} )
    assert ( block[ "name" ], block[ "level" ] ) == ( "engine.init", mapper.INFO )
    assert "raw" not in block[ "text" ]


def test_the_view_rule():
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
    """Console-1's clause of row 212: `socket.connected` and `socket.caught_up` read their level from their data."""
    level = lambda kind, data: mapper.LEVELS[ kind ]( data ) if callable( mapper.LEVELS[ kind ] ) else mapper.LEVELS[ kind ]
    assert level( "socket.connected", { "attempt": 1, "down_seconds": None } ) == mapper.INFO
    assert level( "socket.connected", { "attempt": 2, "down_seconds": 12.5 } ) == mapper.NOTICE
    assert level( "socket.caught_up", { "answers": 1, "direct_messages": 0, "queued": 1, "cut": False } ) == mapper.INFO
    assert level( "socket.caught_up", { "answers": 0, "direct_messages": 200, "queued": 200, "cut": True } ) == mapper.NOTICE
    assert ( level( "socket.dropped", {} ), level( "socket.catch_up_failed", {} ), level( "socket.sign_in_refused", {} ) ) == ( mapper.NOTICE, mapper.NOTICE, mapper.ALERT )
    assert ( level( "inbox.received", {} ), level( "inbox.written", {} ) ) == ( mapper.INFO, mapper.INFO )
