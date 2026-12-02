"""The four types every module of the kernel shares (Phase 1 spec, Section 4; framework Section 4).

`EngineEvent` is the prototype's `Ev`, renamed; its `session` field is `conversation_id`. `InboundMessage` carries what
reaches a persona's inbox (inbox envelope spec, Section 3.6). `ResponsePyramid` is the spoken, abstract and document
split of a reply (voice out spec). `SessionState` is the state machine's closed set of states.

Standard library only.
"""
from dataclasses import dataclass, field
from enum import Enum


@dataclass
class EngineEvent:
    """
    One normalized event of an engine's output stream.

    kind: init | text | tool_start | tool_end | usage | compacted | result
        usage:     one per model call, from the agent_response DONE step, never the cumulative result.usage;
                   occupancy = input_tokens + cache_read_tokens (D57)
        compacted: lifted from a `checkpoint` step (Jetski family) or `compact_boundary` (Claude) (D57)
    text:            a delta, a tool name, or the final response
    conversation_id: the engine's conversation id, when the frame carries one
    status:          result only: success | error | interrupted
    raw:             the frame, step or usage dictionary the event was lifted from
    """
    kind            : str
    text            : str        = ""
    conversation_id : str | None = None
    status          : str | None = None
    raw             : dict       = field( default_factory=dict )


@dataclass
class InboundMessage:
    """One message for a persona (D52; inbox envelope spec, Section 3.6). Replaces the earlier `source` field."""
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
    A reply split in three layers (framework Section 4; voice out spec, Sections 3 to 6 and 8).

    spoken:          the spoken lines, in order (the parser's lines; "a line is one sentence that makes a claim")
    abstract:        the card's text; None when the reply has none
    document:        the long form; None when there is none
    document_mode:   None | transient | persistent (the model's, or transient when spilled with no document)
    After parsing (D53):
    needs_repair:    True when any repair code fired
    repair_reasons:  the codes that fired, in the voice out spec's Section 6.2 order
    abstract_spilled: True when the abstract was spilled to a document (Section 5)
    document_path:   relative to the Lupin root; None until a document is written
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
    interrupting   = "interrupting"
    respawning     = "respawning"
    closed         = "closed"
