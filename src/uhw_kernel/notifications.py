"""
Outbound Lupin notifications for turn results and their log records.

Replies post once to `/api/notify` via `reply_post.build_reply_request` and
`lupin_sender.send_request_in_thread`. Failed posts raise nothing and are not
retried. Each turn produces a seventeen-field `voice.result` record and an
eight-field `voice.posted` record. `build_reply_poster` binds the Lupin URL,
key, owner address, persona ID, sender, and timeout for
`SessionCollaborators.post_reply`. This module imports nothing from `lupin`
and never writes the key into a record.
"""

import hashlib

from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.reply_post import build_reply_request, read_answer
from uhw_kernel.sentences import count_sentences

SPOKEN_LINE_SEPARATOR = "\n"      # "the spoken lines joined" (voice-out spec, lines 203 and 239) names no separator: a question for planning
POST_METHOD           = "POST"


def build_spoken_message( pyramid ):
    """
    Join the reply's spoken lines into the post's message.

    Requires:
        - pyramid is a ResponsePyramid from `parse_pyramid` with at least one spoken line

    Ensures:
        - returns the spoken lines joined by `SPOKEN_LINE_SEPARATOR` as the post's `message`

    Raises:
        - nothing
    """
    return SPOKEN_LINE_SEPARATOR.join( pyramid.spoken )


def build_posted_abstract( pyramid ):
    """
    Requires:
        - pyramid is a ResponsePyramid after `finalize_pyramid`

    Ensures:
        - returns the abstract as posted, with its link line when there is one; an empty text when the reply has none
    """
    return pyramid.abstract if pyramid.abstract is not None else ""


def count_payload_bytes( message, abstract ):
    """
    Return the combined UTF-8 byte length of message and abstract.

    Requires:
        - message and abstract are strings.

    Ensures:
        - returns the UTF-8 byte length of message plus abstract as posted for payload_bytes.

    Raises:
        - nothing
    """
    return len( message.encode( "utf-8" ) ) + len( abstract.encode( "utf-8" ) )


def is_broadcast_only( kinds ):
    """
    Tell whether every block of an envelope is a broadcast, so its result goes out quietly.

    Requires:
        - kinds are the `kind` of each message of the envelope.

    Ensures:
        - True when there is at least one and every one is `broadcast`.

    Raises:
        - nothing
    """
    kinds = list( kinds )
    return bool( kinds ) and all( kind == "broadcast" for kind in kinds )


def build_voice_result( pyramid, engine, model, persona_id, format_rules_version, inbox_rider, abstract_chars, broadcast_only ):
    """
    Build the seventeen-field voice.result payload dict from a finalized pyramid.

    Requires:
        - pyramid is a ResponsePyramid returned by finalize_pyramid
        - engine, model (the name requested at launch), and persona_id identify the session
        - format_rules_version comes from launch.build_format_rules_version()
        - inbox_rider is True when the persona's envelopes carry a rider
        - abstract_chars is the abstract length after redact() and before spill, or 0 if none
        - broadcast_only is `is_broadcast_only` of the turn's messages

    Ensures:
        - returns a dict with the seventeen fields of voice.result
        - `spoken_sha256` is the SHA-256 of the posted spoken text's UTF-8 bytes, in lower-case hexadecimal

    Raises:
        - nothing
    """
    message  = build_spoken_message( pyramid )
    abstract = build_posted_abstract( pyramid )
    return { "engine"               : engine,
             "model"                : model,
             "persona_id"           : persona_id,
             "format_rules_version" : format_rules_version,
             "inbox_rider"          : inbox_rider,
             "spoken_lines"         : len( pyramid.spoken ),
             "spoken_sentences"     : count_sentences( message ),
             "spoken_chars"         : len( message ),
             "spoken_sha256"        : hashlib.sha256( message.encode( "utf-8" ) ).hexdigest(),
             "abstract_chars"       : abstract_chars,
             "document_mode"        : pyramid.document_mode,
             "document_path"        : pyramid.document_path,
             "abstract_spilled"     : pyramid.abstract_spilled,
             "needs_repair"         : pyramid.needs_repair,
             "repair_reasons"       : list( pyramid.repair_reasons ),
             "payload_bytes"        : count_payload_bytes( message, abstract ),
             "broadcast_only"       : broadcast_only }


def build_voice_posted( status, reply, message, abstract, document_mode ):
    """
    Build the eight-field `voice.posted` payload from a sender reply.

    Requires:
        - `(status, reply)` is the shared sender result, or `(None, None)` when no answer came.
        - `message` and `abstract` are the post's two texts.
        - `document_mode` is the pyramid's document mode.

    Ensures:
        - Returns a dict with `notification_id`, `http_status`, `delivered`, `delivery_path`, `connection_count`, `bytes`, `spoken_chars`, and `document_mode`.
        - Preserves `notification_id`, `delivered`, `delivery_path`, and `connection_count` from Lupin's reply, or `None` for a failed post.
        - Computes `bytes` from `message` and `abstract`, and `spoken_chars` from `len(message)`.

    Raises:
        - nothing
    """
    words = read_answer( status, reply )
    return { "notification_id" : words[ "notification_id" ],
             "http_status"     : status,
             "delivered"       : words[ "delivered" ],
             "delivery_path"   : words[ "delivery_path" ],
             "connection_count": words[ "connection_count" ],
             "bytes"           : count_payload_bytes( message, abstract ),
             "spoken_chars"    : len( message ),
             "document_mode"   : document_mode }


def build_reply_poster( lupin_url, key, owner_address, persona_id, sender, timeout_seconds, send=send_request_in_thread, broadcast_priority=None ):
    """
    Build a coroutine function that posts a single reply to Lupin.

    Requires:
        - lupin_url is the kernel Lupin URL, key comes from read_lupin_key, and owner_address comes from read_owner_address.
        - persona_id and sender come from the registry row, and timeout_seconds is the sender time limit.
        - send is send_request_in_thread or a test stand-in with the same signature.

    Ensures:
        - Returns post_reply( message, abstract, broadcast_only=False ), a coroutine function that sends the reply once without retrying.
        - with broadcast_only, the reply goes at `broadcast_priority` with the ding suppressed.
        - post_reply returns ( status, reply ) as produced by send.

    Raises:
        - ValueError from the returned function, before sending, when build_reply_request rejects the fields.
    """
    async def post_reply( message, abstract, broadcast_only=False ):
        """
        Post a reply notification to the configured Lupin endpoint.

        Builds the request using the enclosing sender, persona, and key settings, then sends it via HTTP POST.

        Ensures:
            - Returns the result of sending the POST request.

        Raises:
            - nothing
        """
        address, headers = build_reply_request( lupin_url, message, abstract, persona_id, sender, owner_address, key,
                                                broadcast_priority if broadcast_only else None )
        return await send( address, headers, POST_METHOD, timeout_seconds )
    return post_reply
