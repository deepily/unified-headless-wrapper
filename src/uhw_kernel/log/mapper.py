"""
Map kernel log records to display blocks.

Pure: no side effects or I/O, using only the standard library, `outbound_rules`, and `socket_catch_up`.
Each call takes one log envelope and returns one block or None.
The caller owns the bounded call_id to tool index.
A kernel block has role "kernel", kind "kernel", a name equal to the record's kind, and a level.
"""

import json

from uhw_kernel import outbound_rules
from uhw_kernel.socket_catch_up import get_socket_level

ALERT  = "alert"
NOTICE = "notice"
INFO   = "info"

# Closed: Console-1 fails on a level for a kind outside the log catalogue.
# A value is a level, or a function of the record's data that answers a level or None.
# `voice.posted` and `advice.undelivered` take their levels from outbound_rules (row 216, rulings 10 and 11).


def _level_of_pressure( data ):
    """
    Return the log level for a pressure event payload.

    Requires:
        - data is a dict

    Ensures:
        - returns the alert level for the "respin" line, and the notice level for any other line

    Raises:
        - nothing
    """
    return ALERT if data.get( "line" ) == "respin" else NOTICE


def _level_of_exit( data ):
    """
    Return the log level for an exit event.

    Requires:
        - data is a dict

    Ensures:
        - returns the info level for an expected exit, or the alert level otherwise

    Raises:
        - nothing
    """
    return INFO if data.get( "expected" ) else ALERT


def _level_of_voice_result( data ):
    """
    Return the notice level when a voice result needs repair.

    Requires:
        - data is a dict

    Ensures:
        - returns the notice level when the result needs repair, else None (the record is skipped)

    Raises:
        - nothing
    """
    return NOTICE if data.get( "needs_repair" ) else None


LEVELS = {
    "gate.deny"               : ALERT,
    "gate.ask"                : ALERT,
    "gate.unreachable"        : ALERT,
    "watch.held_turn"         : ALERT,
    "session.resume_mismatch" : ALERT,
    "respin.without_memento"  : ALERT,
    "ask.escalated"           : ALERT,
    "ask.expired"             : ALERT,
    "session.launch_refused"  : ALERT,
    "session.launch_silent"   : ALERT,
    "pressure.unmeasured"     : INFO,
    "voice.documents_off"     : INFO,      # row 216, details set without a click, 1
    "watch.pressure"          : _level_of_pressure,
    "session.exited"          : _level_of_exit,
    "watch.compacted"         : NOTICE,
    "session.interrupt"       : NOTICE,
    "session.respawn"         : NOTICE,
    "session.model_changed"   : NOTICE,
    "respin.requested"        : NOTICE,
    "respin.rehydrated"       : NOTICE,
    "inbox.duplicate"         : NOTICE,
    "inbox.rebuilt"           : NOTICE,
    "log.truncated"           : NOTICE,
    "ask.opened"              : NOTICE,
    "ask.answered"            : NOTICE,
    "voice.result"            : _level_of_voice_result,
    "voice.posted"            : outbound_rules.get_level_of_voice_posted,
    "advice.undelivered"      : outbound_rules.LEVEL_OF_ADVICE_UNDELIVERED,
    "session.spawned"         : INFO,
    "session.state"           : INFO,
    "session.stopped"         : INFO,
    "session.model_reported"  : INFO,
    "gate.would_deny"         : INFO,
    "engine.stderr"           : INFO,
    "inbox.received"          : INFO,      # row 212, ruling 1
    "inbox.written"           : INFO,
    "socket.connected"        : lambda data: get_socket_level( "socket.connected", data ),       # row 212, ruling 2: read from the data
    "socket.caught_up"        : lambda data: get_socket_level( "socket.caught_up", data ),
    "socket.dropped"          : NOTICE,
    "socket.catch_up_failed"  : NOTICE,
    "socket.sign_in_refused"  : ALERT,
}


def _format_one_line( data, limit=200 ):
    """
    Requires:
        - data is a dict
        - limit is a positive integer

    Ensures:
        - returns "key=value" pairs of data (without "raw") joined by spaces, cut at limit characters
    """
    text = " ".join( f"{key}={value}" for key, value in data.items() if key != "raw" )
    return text[ :limit ]


def get_text( data ):
    """
    Follow the adapter's text_at path into raw; the mapper knows no engine's frame shape.

    Requires:
        - data is a dict, with "raw" and optionally "text_at" (a list of keys and indexes)

    Ensures:
        - returns ( text, truncated )
        - truncated is True when the path falls in a record that was cut at 1 MiB
        - text is "" when raw is absent or the path ends at None
        - a value that is not a string is returned as JSON
    """
    value = data.get( "raw" )
    for key in data.get( "text_at" ) or []:
        try: value = value[ key ]
        except ( KeyError, IndexError, TypeError ): return "", True
    if value is None: return "", False
    return ( value if isinstance( value, str ) else json.dumps( value, ensure_ascii=False ) ), False


def _build_block( record, role, kind, text, truncated=False, **extra ):
    """
    Requires:
        - record has a "timestamp"

    Ensures:
        - returns a block { ts, role, kind, text, truncated, ... }; "ts" is the wire name the web console reads
    """
    return { "ts": record[ "timestamp" ], "role": role, "kind": kind, "text": text, "truncated": truncated, **extra }


def map_record( record, call_names, show_deltas=False ):
    """
    One envelope in; one block or None out.

    Requires:
        - record is a log envelope with "timestamp" and "kind"
        - call_names is the caller's bounded call_id -> tool index (a dict, mutated here)

    Ensures:
        - returns a block, or None for a kind the level table does not hold, a usage frame,
          an unknown frame, a text delta while show_deltas is False, and a voice.result without repair
        - a tool frame records its call_id in call_names
    """
    kind, data = record[ "kind" ], record.get( "data" ) or {}
    if kind == "engine.stdin":
        return _build_block( record, "user", "text", *get_text( data ) )
    if kind == "engine.frame":
        event = data.get( "event_kind" )
        if event == "tool_start":
            call_names[ data.get( "call_id" ) ] = data.get( "tool" )
            return _build_block( record, "assistant", "tool_call", *get_text( data ), name=data.get( "tool" ) )
        if event == "tool_end":
            return _build_block( record, "assistant", "tool_result", *get_text( data ), name=call_names.get( data.get( "call_id" ) ) )
        if event == "result":
            return _build_block( record, "assistant", "text", *get_text( data ) )
        if event == "text":
            return _build_block( record, "assistant", "text", *get_text( data ), name="delta" ) if show_deltas else None
        if event == "init":
            return _build_block( record, "kernel", "kernel", _format_one_line( data ), name="engine.init", level=INFO )
        return None
    level = LEVELS.get( kind )
    if callable( level ): level = level( data )
    if level is None: return None
    text = data.get( "line" ) if kind == "engine.stderr" else _format_one_line( data )
    return _build_block( record, "kernel", "kernel", text, name=kind, level=level )


def is_visible( block, view ):
    """
    conversation < work < everything; an alert passes every view.

    Requires:
        - block is a block built by map_record
        - view is "conversation", "work" or "everything"

    Ensures:
        - returns True when the view shows the block
    """
    if block.get( "level" ) == ALERT: return True
    if block[ "kind" ] == "text" and block.get( "name" ) != "delta": return True
    if view == "conversation": return False
    if block[ "kind" ] in ( "tool_call", "tool_result" ) or block.get( "level" ) == NOTICE: return True
    return view == "everything"
