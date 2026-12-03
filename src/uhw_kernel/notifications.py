"""
notifications.py, outbound: what the session sends to Lupin at each result of a turn, and the two records of it (the plan of
stage 2, phase 4, Section D: D1 and D3; voice-out spec, Sections 7 and 8 and its amendment of 2026-12-01, row 176; log spec,
amendment of 2026-12-01, row 176).

    the reply's post     one POST to `/api/notify` built by `reply_post.build_reply_request` and sent by the shared sender
                         (`lupin_sender.send_request_in_thread`); a failed post raises nothing and is not sent again
    `voice.result`       the fifteen fields of the voice-out spec's Section 8, one per result
    `voice.posted`       the seven fields of the log spec's amendment: Lupin's three words as `reply_post.read_answer` gives
                         them, beside `http_status`, `bytes`, `spoken_chars` and `document_mode`

The session reaches the post through `SessionCollaborators.post_reply`, which `build_reply_poster` makes with the Lupin URL,
the key, the owner's address, the persona's identifier and sender, and the sender's time limit bound in. Nothing from lupin is
imported; the key is never written into a record.
"""

from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.reply_post import build_reply_request, read_answer
from uhw_kernel.sentences import count_sentences

SPOKEN_LINE_SEPARATOR = "\n"      # "the spoken lines joined" (voice-out spec, lines 203 and 239) names no separator: a question for planning
POST_METHOD           = "POST"


def build_spoken_message( pyramid ):
    """
    Requires:
        - pyramid is a ResponsePyramid after `parse_pyramid`, whose `spoken` holds at least one line

    Ensures:
        - returns the reply's spoken lines joined by SPOKEN_LINE_SEPARATOR: the post's `message`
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
    """Ensures: the UTF-8 length of `message` plus `abstract` as posted (voice-out spec, Section 8, `payload_bytes`)."""
    return len( message.encode( "utf-8" ) ) + len( abstract.encode( "utf-8" ) )


def build_voice_result( pyramid, engine, model, persona_id, format_rules_version, inbox_rider, abstract_chars ):
    """
    Requires:
        - pyramid is the ResponsePyramid after `finalize_pyramid`
        - engine, model (the name the launch asked for, row 155) and persona_id are the session's
        - format_rules_version is `launch.build_format_rules_version()`; inbox_rider is True when the persona's envelopes carry a rider
        - abstract_chars is the abstract's length after `redact()` and before the spill, 0 when the reply has none

    Ensures:
        - returns the fifteen fields of `voice.result`, in the voice-out spec's Section 8 order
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
             "abstract_chars"       : abstract_chars,
             "document_mode"        : pyramid.document_mode,
             "document_path"        : pyramid.document_path,
             "abstract_spilled"     : pyramid.abstract_spilled,
             "needs_repair"         : pyramid.needs_repair,
             "repair_reasons"       : list( pyramid.repair_reasons ),
             "payload_bytes"        : count_payload_bytes( message, abstract ) }


def build_voice_posted( status, reply, message, abstract, document_mode ):
    """
    Requires:
        - ( status, reply ) is what the shared sender gave: ( None, None ) when no answer came
        - message and abstract are the post's two texts; document_mode is the pyramid's

    Ensures:
        - returns the seven fields of `voice.posted`: `notification_id`, `http_status`, `delivered`, `delivery_path`, `bytes`,
          `spoken_chars` and `document_mode`; the three words as Lupin gave them, each null for a failed post; nothing concluded
    """
    words = read_answer( status, reply )
    return { "notification_id" : words[ "notification_id" ],
             "http_status"     : status,
             "delivered"       : words[ "delivered" ],
             "delivery_path"   : words[ "delivery_path" ],
             "bytes"           : count_payload_bytes( message, abstract ),
             "spoken_chars"    : len( message ),
             "document_mode"   : document_mode }


def build_reply_poster( lupin_url, key, owner_address, persona_id, sender, timeout_seconds, send=send_request_in_thread ):
    """
    Requires:
        - lupin_url is `kernel lupin url`; key is what `read_lupin_key` returned; owner_address what `read_owner_address` returned
        - persona_id and sender are the registry row's; timeout_seconds is the shared sender's time limit
        - send is `lupin_sender.send_request_in_thread`, or a stand-in of the same shape for tests

    Ensures:
        - returns `post_reply( message, abstract )`, a coroutine function that sends the reply once and gives ( status, reply )
          as the shared sender gave them; it never sends again

    Raises (from the returned function):
        - ValueError, before anything is sent, when `reply_post.build_reply_query` refuses the fields (a sender out of form, say)
    """
    async def post_reply( message, abstract ):
        address, headers = build_reply_request( lupin_url, message, abstract, persona_id, sender, owner_address, key )
        return await send( address, headers, POST_METHOD, timeout_seconds )
    return post_reply
