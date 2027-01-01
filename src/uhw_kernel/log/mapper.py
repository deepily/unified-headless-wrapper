"""
Map kernel log records to display blocks.

Pure: no side effects or I/O. It uses the standard library, `outbound_rules`, `socket_catch_up` and `worktree` (the level of `provision.worktree`).
It also reads the control API's table of error words (`kernel_errors.CATALOGUE`, for the level of `api.refused`).
Each call takes one log envelope and returns one block or None.
The caller owns the bounded call_id to tool index.
A kernel block has role "kernel", kind "kernel", a name equal to the record's kind, and a level.

Every kind the log writer accepts stands in exactly one of `LEVELS`, `SILENT` or `MAPPED_BY_CONTENT` (row 197).
A unit test keeps it so with `find_unplaced_kinds`, `find_kinds_placed_twice` and `find_stray_kinds`.
"""

import json

from uhw_kernel import outbound_rules
from uhw_kernel.kernel_errors import CATALOGUE as ERROR_CATALOGUE
from uhw_kernel.socket_catch_up import get_socket_level
from uhw_kernel.worktree import find_record_level

ALERT  = "alert"
NOTICE = "notice"
INFO   = "info"

FORBIDDEN_CODES = frozenset( code for code, ( status, _ ) in ERROR_CATALOGUE.items() if status == 403 )   # the control API's 403 words
FAULT_CODES     = frozenset( code for code, ( status, _ ) in ERROR_CATALOGUE.items() if status == 500 )   # its 500 word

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


# ---- the seven kinds read from their data, row 197 (console spec, amendment of 2026-12-07)

def get_level_of_api_refused( data ):
    """
    Requires:
        - data is a dict; its `code` is a word of the control API's table

    Ensures:
        - returns alert for the 500 word, notice for a 403 word, info for any other refusal
    """
    code = data.get( "code" )
    if code in FAULT_CODES: return ALERT
    return NOTICE if code in FORBIDDEN_CODES else INFO


def get_level_of_engine_login( data ):
    """
    Requires:
        - data is a dict

    Ensures:
        - returns alert when the sign-in has lapsed, info for every other state
    """
    return ALERT if data.get( "state" ) == "lapsed" else INFO


def get_level_of_worktree( data ):
    """
    Requires:
        - data is a dict; `setup`, when present and not None, is a list of steps

    Ensures:
        - returns alert when the tree was refused or a setup step ended with an exit code other than 0, info otherwise
    """
    return find_record_level( data )


def get_level_of_resume_deferred( data ):
    """
    Requires:
        - data is a dict

    Ensures:
        - returns info for a wake deferred for quota, notice for any other reason
    """
    return INFO if data.get( "reason" ) == "engine_quota" else NOTICE


def get_level_of_watch_memory( data ):
    """
    Requires:
        - data is a dict

    Ensures:
        - returns alert when the record carries `level: alert` (the second advice), notice otherwise
    """
    return ALERT if data.get( "level" ) == ALERT else NOTICE


def get_level_of_interrupt_exit( data ):
    """
    Requires:
        - data is a dict

    Ensures:
        - returns notice when the kernel had to kill the engine's process group, info when the engine left by itself
    """
    return NOTICE if data.get( "forced" ) else INFO


def get_level_of_job_finished( data ):
    """
    Requires:
        - data is a dict

    Ensures:
        - returns info when the job succeeded, notice when it failed
    """
    return INFO if data.get( "ok" ) else NOTICE


LEVELS = {
    "gate.deny"                      : ALERT,
    "gate.ask"                       : ALERT,
    "gate.unreachable"               : ALERT,
    "gate.reader_stuck"              : ALERT,
    "watch.held_turn"                : ALERT,
    "session.resume_mismatch"        : ALERT,
    "respin.without_memento"         : ALERT,
    "turn.cut"                       : ALERT,
    "ask.escalated"                  : ALERT,
    "ask.expired"                    : ALERT,
    "session.launch_refused"         : ALERT,
    "session.launch_silent"          : ALERT,
    "pressure.unmeasured"            : INFO,
    "engine.hook_file_unusable"      : NOTICE,
    "kernel.gate_unreachable_allows" : NOTICE,     # Kernel-6, L10
    "kernel.callers_asserted"        : NOTICE,            # Kernel-6, L11
    "voice.documents_off"            : INFO,      # row 216, details set without a click, 1
    "watch.pressure"                 : _level_of_pressure,
    "session.exited"                 : _level_of_exit,
    "watch.compacted"                : NOTICE,
    "session.interrupt"              : NOTICE,
    "session.respawn"                : NOTICE,
    "session.model_changed"          : NOTICE,
    "respin.requested"               : NOTICE,
    "respin.rehydrated"              : NOTICE,
    "respin.mirror_failed"           : NOTICE,
    "respin.mirror_replaced"         : NOTICE,
    "inbox.duplicate"                : NOTICE,
    "inbox.rebuilt"                  : NOTICE,
    "inbox.lost_check_failed"        : NOTICE,
    "log.truncated"                  : NOTICE,
    "ask.opened"                     : NOTICE,
    "ask.answered"                   : NOTICE,
    "voice.result"                   : _level_of_voice_result,
    "voice.posted"                   : outbound_rules.get_level_of_voice_posted,
    "advice.undelivered"             : outbound_rules.LEVEL_OF_ADVICE_UNDELIVERED,
    "session.spawned"                : INFO,
    "session.state"                  : INFO,
    "session.stopped"                : INFO,
    "session.model_reported"         : INFO,
    "gate.would_deny"                : INFO,
    "engine.stderr"                  : INFO,
    "inbox.received"                 : INFO,      # row 212, ruling 1
    "inbox.written"                  : INFO,
    "socket.connected"               : lambda data: get_socket_level( "socket.connected", data ),       # row 212, ruling 2: read from the data
    "socket.caught_up"               : lambda data: get_socket_level( "socket.caught_up", data ),
    "socket.dropped"                 : NOTICE,
    "socket.catch_up_failed"         : NOTICE,
    "socket.sign_in_refused"         : ALERT,
    # row 197: 22 levels copied from the specification that made the kind
    "engine.quota_exhausted"         : ALERT,
    "engine.pool_blocked"            : ALERT,
    "engine.refused_repeat"          : ALERT,
    "engine.model_unplaced"          : ALERT,
    "api.refused"                    : get_level_of_api_refused,
    "engine.login"                   : get_level_of_engine_login,
    "provision.worktree"             : get_level_of_worktree,
    "session.resume_deferred"        : get_level_of_resume_deferred,
    "watch.memory"                   : get_level_of_watch_memory,
    "api.version_refused"            : NOTICE,
    "fleet.refused"                  : NOTICE,
    "watch.idle_advised"             : NOTICE,
    "kernel.settings_changed"        : NOTICE,
    "persona.setting"                : INFO,
    "upgrade.pending"                : INFO,
    "engine.login.mode_fixed"        : INFO,
    "engine.pool_reopened"           : INFO,
    "engine.overage"                 : INFO,
    "session.turn_deferred"          : INFO,
    "fleet.admitted"                 : INFO,
    "fleet.reassigned"               : INFO,
    "session.hibernated"             : INFO,
    "session.resumed"                : INFO,
    # row 197: 39 levels ruled on 2026-12-07
    "session.crashed"                : ALERT,
    "session.crash_looping"          : ALERT,
    "session.oom_killed"             : ALERT,
    "inbox.undelivered"              : ALERT,
    "gate.grant_refused"             : ALERT,
    "session.interrupt_exit"         : get_level_of_interrupt_exit,
    "job.finished"                   : get_level_of_job_finished,
    "pressure.window_unknown"        : NOTICE,
    "registry.row_settled"           : NOTICE,
    "kernel.stopping"                : NOTICE,
    "kernel.upgraded"                : NOTICE,
    "memento.none"                   : NOTICE,
    "mandates.duplicate_global"      : NOTICE,
    "gate.unknown_tool"              : NOTICE,
    "gate.reader_disagreement"       : NOTICE,
    "memory.uncapped"                : NOTICE,
    "host.pressure"                  : NOTICE,
    "turn_end.poke"                  : NOTICE,
    "turn_end.cap_reached"           : NOTICE,
    "turn_end.hold"                  : NOTICE,
    "turn_end.stalled"               : NOTICE,
    "turn_end.idle_card"             : NOTICE,
    "session.reattached"             : INFO,
    "kernel.started"                 : INFO,
    "kernel.stopped"                 : INFO,
    "job.started"                    : INFO,
    "job.skipped"                    : INFO,
    "log.swept"                      : INFO,
    "log.segment"                    : INFO,
    "memento.rehydrated"             : INFO,
    "inbox.rider"                    : INFO,
    "inbox.suppressed"               : INFO,
    "inbox.broadcast_acked"          : INFO,
    "inbox.broadcast_ack_failed"     : NOTICE,
    "gate.grant"                     : INFO,
    "vetting.capability"             : INFO,
    "vetting.tools"                  : INFO,
    "vetting.verdict"                : NOTICE,
    "vetting.unfinished"             : NOTICE,
    "turn_end.verdict"               : INFO,
    "turn_end.poke_suppressed"       : INFO,
    "turn_end.release"               : INFO,
    "turn_end.looked_in"             : INFO,
    # row 264: a scope no row takes back is ended; no card
    "session.scope_ended"            : NOTICE,
}

SILENT            = frozenset( { "engine.meter", "gate.allow", "registry.written", "memory.sample", "host.memory" } )   # never shown
MAPPED_BY_CONTENT = frozenset( { "engine.frame", "engine.stdin" } )                                                     # shown as text and tool blocks


def get_level( kind, data, levels=LEVELS ):
    """
    Requires:
        - kind is a log kind; data is the record's data (a dict)

    Ensures:
        - returns the record's level, a function in the table being called with the data; None for a kind the table lacks
    """
    level = levels.get( kind )
    return level( data ) if callable( level ) else level


def find_unplaced_kinds( catalogue, levels=LEVELS, silent=SILENT, mapped=MAPPED_BY_CONTENT ):
    """
    Requires:
        - catalogue is every kind the log writer accepts (`session_log.CATALOGUE`)

    Ensures:
        - returns, sorted, the kinds that are in none of the three places; the unit test asserts the list is empty
    """
    return sorted( kind for kind in catalogue if kind not in levels and kind not in silent and kind not in mapped )


def find_kinds_placed_twice( levels=LEVELS, silent=SILENT, mapped=MAPPED_BY_CONTENT ):
    """
    Find the kinds that stand in more than one of the three places.

    Ensures:
        - returns them sorted; the unit test asserts the list is empty
    """
    places = ( set( levels ), set( silent ), set( mapped ) )
    return sorted( kind for kind in set().union( *places ) if sum( kind in place for place in places ) > 1 )


def find_stray_kinds( catalogue, levels=LEVELS, silent=SILENT, mapped=MAPPED_BY_CONTENT ):
    """
    Requires:
        - catalogue is every kind the log writer accepts

    Ensures:
        - returns, sorted, the kinds placed somewhere that the writer does not accept
    """
    return sorted( ( set( levels ) | set( silent ) | set( mapped ) ) - set( catalogue ) )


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
    level = get_level( kind, data )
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
