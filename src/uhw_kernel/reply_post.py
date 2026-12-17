"""
Build Lupin reply requests and parse Lupin's delivery answers.

Each reply sends `type` as `task`, `job_id` as the persona ID, and `sender_id` as
`{engine}@{project}.deepily.ai#{persona_id}`. Requests carry no body and omit
`payload.engine`. From Lupin's answer, `delivered`, `delivery_path`,
`connection_count` and `notification_id` are extracted verbatim for `voice.posted` without retries or
further tracking. This module uses only the standard library and reuses
`NOTIFY_PATH`, `KEY_HEADER`, and the owner address format from `card_post`.
"""
import re
from urllib.parse import urlencode

from uhw_kernel.card_post import KEY_HEADER, NOTIFY_PATH

REPLY_FIELDS   = ( "message", "abstract", "job_id", "priority", "type", "target_user", "sender_id" )
REPLY_PRIORITY = "high"
REPLY_TYPE     = "task"
PERSONA_ID     = re.compile( r"[0-9a-f]{8}" )
SENDER         = re.compile( r"[a-z][a-z0-9.-]*@[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.deepily\.ai#([0-9a-f]{8})" )

def build_reply_query( message, abstract, persona_id, sender, owner_address, broadcast_priority=None ):
    """
    Build the query dictionary for posting a kernel reply.

    Requires:
        - `message` is a non-blank string of the reply's joined spoken lines.
        - `abstract` is a string, empty when the reply has no abstract.
        - `persona_id` is an eight-character hexadecimal string from the registry.
        - `sender` matches `{engine}@{project}.deepily.ai#{persona_id}` and ends with `persona_id`.
        - `owner_address` is a non-blank string returned by `read_owner_address`.
        - `broadcast_priority` is `kernel inbox broadcast result priority` for the reply of a turn that held only broadcasts, else None.

    Ensures:
        - returns a dict with the seven kernel reply fields in order.
        - with `broadcast_priority`, `priority` is that word and an eighth field `suppress_ding` is `true`.
        - omits title, `payload`, direction, and deduplication key to keep Lupin's defaults.
        - includes `abstract` as an empty string when the reply has none.

    Raises:
        - ValueError when `message` or `owner_address` is blank or not a string.
        - ValueError when `abstract` is not a string.
        - ValueError when `persona_id` is not eight hexadecimal characters.
        - ValueError when `sender` has an invalid format or mismatched `persona_id` suffix.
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
    query = { "message": message, "abstract": abstract, "job_id": persona_id, "priority": REPLY_PRIORITY, "type": REPLY_TYPE,
              "target_user": owner_address, "sender_id": sender }
    if broadcast_priority is not None: query.update( priority=broadcast_priority, suppress_ding="true" )
    return query

def build_reply_request( lupin_url, message, abstract, persona_id, sender, owner_address, key, broadcast_priority=None ):
    """
    Build the URL and headers for a bodyless POST request that delivers a reply.

    Requires:
        - `lupin_url` is the `kernel lupin url` returned by `lupin_connection.load_lupin_connection`.
        - `key` is the key returned by `read_lupin_key`.

    Ensures:
        - Returns `(address, headers)` for the single POST request that posts the reply.
        - The request carries all parameters in the query string and has no body.

    Raises:
        - nothing
    """
    query = build_reply_query( message, abstract, persona_id, sender, owner_address, broadcast_priority )
    return f"{lupin_url.rstrip( '/' )}{NOTIFY_PATH}?{urlencode( query )}", { KEY_HEADER: key }

def read_answer( status, reply ):
    """
    Extract voice.posted delivery fields from a Lupin response.

    Requires:
        - status is the HTTP status code, or None when no answer arrived.
        - reply is the parsed JSON body, or None when parsing failed.

    Ensures:
        - Returns a dict with keys notification_id, delivered, delivery_path, and connection_count.
        - notification_id is a non-empty str or None.
        - delivered is a bool or None.
        - delivery_path is a str or None.
        - connection_count is an int or None.
        - All values are None unless status is an int in 200..299 and reply is a dict.
        - Any field missing or of the wrong type is None.

    Raises:
        - nothing
    """
    words = { "notification_id": None, "delivered": None, "delivery_path": None, "connection_count": None }
    if not isinstance( status, int ) or isinstance( status, bool ) or not 200 <= status <= 299: return words
    if not isinstance( reply, dict ): return words
    if isinstance( reply.get( "notification_id" ), str ) and reply[ "notification_id" ] != "": words[ "notification_id" ] = reply[ "notification_id" ]
    if isinstance( reply.get( "delivered" ), bool ):    words[ "delivered" ]     = reply[ "delivered" ]
    if isinstance( reply.get( "delivery_path" ), str ): words[ "delivery_path" ] = reply[ "delivery_path" ]
    count = reply.get( "connection_count" )
    if isinstance( count, int ) and not isinstance( count, bool ): words[ "connection_count" ] = count
    return words
