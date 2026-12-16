"""
The four data types shared by every module in the kernel.

`EngineEvent` represents one normalized event from an engine's output stream.
`InboundMessage` carries a message delivered to a persona's inbox.
`ResponsePyramid` splits a reply into spoken, abstract, and document layers.
`SessionState` defines the closed set of states for an engine session.
This module depends on the standard library only.
"""
from dataclasses import dataclass, field
from enum import Enum


@dataclass
class EngineEvent:
    """
    One normalized event of an engine's output stream.

    Valid `kind` values are `init`, `text`, `tool_start`, `tool_end`, `usage`,
    `compacted`, `error`, and `result`. An `error` event is an error step that carries text. A `usage` event fires once per model call from the
    `agent_response` done step, never from cumulative `result.usage`. Token
    occupancy equals `input_tokens + cache_read_tokens`. A `compacted` event comes
    from a `checkpoint` step (Jetski family) or `compact_boundary` (Claude). The
    `text` field holds a delta, a tool name, or the final response. The
    `conversation_id` field holds the engine's conversation ID when the frame
    carries one. The `status` field applies to `result` events only: `success`,
    `error`, or `interrupted`. The `raw` field holds the frame, step, or usage
    dictionary the event was lifted from.
    """
    kind            : str
    text            : str        = ""
    conversation_id : str | None = None
    status          : str | None = None
    raw             : dict       = field( default_factory=dict )
    error           : str | None = None          # a `result`'s error text as the frame gave it
    response        : str | None = None          # a `result`'s response as the frame gave it


@dataclass
class InboundMessage:
    """
    Inbox envelope for one message addressed to a persona.
    """
    persona_id        : str
    notification_id   : str
    kind              : str                    # voice | dm | answer | kernel | broadcast (D61)
    channel           : str | None             # voice | web | console | cli (human messages); None otherwise
    text              : str
    urgent            : bool                   # "!" prefix or priority urgent; voice only
    received_at       : float
    sender_name       : str | None = None      # dm
    sender_persona_id : str | None = None
    message_id        : str | None = None
    thread_id         : str | None = None
    ticket_id         : str | None = None      # answer
    answered_by       : str | None = None      # human | <persona_id> | learner
    question          : str | None = None
    broadcast_id      : str | None = None      # broadcast (D61): 8-hex head of the door's UUID
    broadcast_from    : str | None = None      # human | lupin
    broadcast_to      : tuple[ str, ... ] | None = None    # () means all
    raw               : dict       = field( default_factory=dict )    # the notification dict verbatim


@dataclass
class ResponsePyramid:
    """
    A reply split into spoken, abstract, and document layers.

    The spoken list holds ordered spoken lines, each one sentence making a claim.
    The abstract field holds card text, and document holds the long form; either is None when absent.
    The document_mode field is None, transient, or persistent, becoming transient when an abstract spills without a document.
    After parsing, needs_repair is True if any repair code fired, and repair_reasons lists those codes in spec order.
    The abstract_spilled flag is True when the abstract spilled to a document.
    The document_path field is relative to the Lupin root, or None until written.
    """
    spoken           : list[ str ]
    abstract         : str | None       = None
    document         : str | None       = None
    document_mode    : str | None       = None
    needs_repair     : bool             = False
    repair_reasons   : list[ str ]      = field( default_factory=list )
    abstract_spilled : bool             = False
    document_path    : str | None       = None


class SessionState( str, Enum ):
    """The states of one engine process's session."""
    idle           = "idle"
    busy           = "busy"
    awaiting_human = "awaiting_human"
    quota_blocked  = "quota_blocked"
    login_held     = "login_held"
    interrupting   = "interrupting"
    respawning     = "respawning"
    closed         = "closed"
