"""What the kernel sends to Lupin when a persona's turn ends with a reply, and what it writes down of Lupin's answer.

Rulings of 2026-12-01 (row 176 of "Outstanding actions"):
  1  the reply's kind travels as `type`, the name Lupin's door reads, and its value is `task`
  2  the reply carries the persona's sender as the registry holds it: `{engine}@{project}.deepily.ai#{persona_id}`
  3  the reply carries `job_id`, the persona's identifier; delivery means the message arrived at its destination
  4  Lupin's two words, `delivered` and `delivery_path`, are written down as given; the kernel draws no conclusion
     from them, sends nothing again and tracks nothing more
  5  `payload.engine` is not sent in Phase 1: the door has no field for it and reads no request body
  8  the two words are written on `voice.posted`, the record of the post, beside the answer's status code
  9  `notification_id` on that record is the id of Lupin's stored row when the answer carries one, and null otherwise
The standard library only. The owner's address is what `card_post.read_owner_address` returned. `NOTIFY_PATH` and
`KEY_HEADER` are `card_post`'s, imported and not declared again (voice-out spec, lines 232 and 233; the plan's Section D).
"""
import re
from urllib.parse import urlencode

from uhw_kernel.card_post import KEY_HEADER, NOTIFY_PATH

REPLY_FIELDS   = ( "message", "abstract", "job_id", "priority", "type", "target_user", "sender_id" )
REPLY_PRIORITY = "high"
REPLY_TYPE     = "task"
PERSONA_ID     = re.compile( r"[0-9a-f]{8}" )
SENDER         = re.compile( r"[a-z][a-z0-9.-]*@[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.deepily\.ai#([0-9a-f]{8})" )

def build_reply_query( message, abstract, persona_id, sender, owner_address ):
    """
    Requires: message is the reply's spoken lines joined; abstract is its abstract with the link line, or an empty
              text; persona_id and sender are the registry's; owner_address is what `read_owner_address` returned
    Ensures : the seven fields the kernel sends, in order, and no other: no title, no `payload`, no direction, no key
              against duplicates, so that each is Lupin's default. `abstract` is sent empty when the reply has none
    Raises  : ValueError for a message or an owner address that is blank or not text; for an abstract that is not
              text; for a persona identifier that is not eight hexadecimal characters; for a sender that is not in
              the ruled form or whose suffix is not the persona's identifier
    """
    for name, value in ( ( "message", message ), ( "target_user", owner_address ) ):
        if not isinstance( value, str ) or value.strip() == "":
            raise ValueError( f"a reply's {name} is a text that is not blank" )
    if not isinstance( abstract, str ):
        raise ValueError( "a reply's abstract is a text" )
    if not isinstance( persona_id, str ) or PERSONA_ID.fullmatch( persona_id ) is None:
        raise ValueError( "a reply's job_id is the persona's identifier, eight hexadecimal characters" )
    match = SENDER.fullmatch( sender ) if isinstance( sender, str ) else None
    if match is None:
        raise ValueError( "a reply's sender_id has the form {engine}@{project}.deepily.ai#{persona_id}" )
    if match.group( 1 ) != persona_id:
        raise ValueError( "a reply's sender_id ends with the persona's identifier" )
    return { "message": message, "abstract": abstract, "job_id": persona_id, "priority": REPLY_PRIORITY, "type": REPLY_TYPE,
             "target_user": owner_address, "sender_id": sender }

def build_reply_request( lupin_url, message, abstract, persona_id, sender, owner_address, key ):
    """
    Requires: lupin_url is `kernel lupin url` as `lupin_connection.load_lupin_connection` returned it; key is the
              key `read_lupin_key` returned
    Ensures : ( address, headers ) of the one POST request that posts the reply; the request has no body
    """
    query = build_reply_query( message, abstract, persona_id, sender, owner_address )
    return f"{lupin_url.rstrip( '/' )}{NOTIFY_PATH}?{urlencode( query )}", { KEY_HEADER: key }

def read_answer( status, reply ):
    """
    Requires: status is the answer's status code, or None when there was no answer; reply is the answer's body read
              as JSON, or None when it could not be
    Ensures : { "notification_id", "delivered", "delivery_path" } as Lupin gave them, for `voice.posted`:
              `notification_id` a text that is not empty or None, `delivered` true or false or None, `delivery_path`
              a text or None. Each is None when there was no answer, when the answer was not from 200 to 299, or
              when the reply does not hold the word in that type; a Lupin older than the day its answers gained
              `notification_id` leaves it None. Nothing is concluded
    """
    words = { "notification_id": None, "delivered": None, "delivery_path": None }
    if not isinstance( status, int ) or isinstance( status, bool ) or not 200 <= status <= 299: return words
    if not isinstance( reply, dict ): return words
    if isinstance( reply.get( "notification_id" ), str ) and reply[ "notification_id" ] != "": words[ "notification_id" ] = reply[ "notification_id" ]
    if isinstance( reply.get( "delivered" ), bool ):    words[ "delivered" ]     = reply[ "delivered" ]
    if isinstance( reply.get( "delivery_path" ), str ): words[ "delivery_path" ] = reply[ "delivery_path" ]
    return words
