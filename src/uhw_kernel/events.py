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

    kind: init | text | tool | tool_done | usage | compacted | result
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
    kind              : str                    # voice | dm | answer | kernel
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
    raw               : dict       = field( default_factory=dict )    # the notification dict verbatim


@dataclass
class ResponsePyramid:
    """
    A reply split in three layers (voice out spec; Phase 1 spec, Section 9).

    spoken:   the lines said aloud
    abstract: the card's text
    document: the long form, written to a file when it is spilled; None when there is none
    """
    spoken   : str
    abstract : str
    document : str | None = None


class SessionState( str, Enum ):
    """The states of one engine process's session."""
    idle           = "idle"
    busy           = "busy"
    awaiting_human = "awaiting_human"
    interrupting   = "interrupting"
    respawning     = "respawning"
    closed         = "closed"
