"""
Socket lifecycle record builders and HTTP catch-up helpers for a persona.

Uses the standard library only and opens no connections. Request builders return inputs
for `lupin_sender.py`, and `build_socket_record` returns a validated socket-record
payload dict. Each `read_` function parses the `(status, reply)` tuple that the sender
returns. Catch-up orchestration, including first-run rules and duplicate checks, lives in
`Inbox.catch_up`.
"""
from urllib.parse import urlencode

from uhw_kernel.kernel_clock import read_seconds

KEY_HEADER            = "X-API-Key"
ANSWERS_PATH          = "/api/notifications/answers-owed"
ACKNOWLEDGEMENT_PATH  = "/api/notifications/answers-owed/ack"
DIRECT_MESSAGES_PATH  = "/api/dm/list"
ANSWERS_LIMIT         = 100                # Lupin's own default
DIRECT_MESSAGES_LIMIT = 200                # the most Lupin's route returns
RETRY_FIRST_SECONDS, RETRY_FACTOR, RETRY_MAXIMUM_SECONDS = 1.0, 2.0, 10.0      # the copied listener class's schedule, without its jitter
PULLS                 = ( "answers", "direct_messages" )
INFO, NOTICE, ALERT   = "info", "notice", "alert"

SOCKET_FIELDS = {
    "socket.connected"       : ( "attempt", "down_seconds" ),
    "socket.dropped"         : ( "reason", "held_seconds" ),
    "socket.sign_in_refused" : ( "http_status", ),
    "socket.caught_up"       : ( "answers", "direct_messages", "queued", "cut" ),
    "socket.catch_up_failed" : ( "pull", "http_status", "attempt" ),
}


# ---------------------------------------------------------------- the records of a socket's life

def get_socket_level( kind, payload ):
    """
    Requires:
        - kind is one of SOCKET_FIELDS; payload is the record's payload

    Ensures:
        - `socket.connected` is info on the first connect of the kernel's run (`down_seconds` is None) and a notice after a drop
        - `socket.caught_up` is info, and a notice when the list of direct messages was cut
        - `socket.dropped` and `socket.catch_up_failed` are notices; `socket.sign_in_refused` is an alert

    Raises:
        - KeyError for a kind that is not a socket's
    """
    if kind == "socket.connected": return INFO if payload.get( "down_seconds" ) is None else NOTICE
    if kind == "socket.caught_up": return NOTICE if payload.get( "cut" ) else INFO
    return { "socket.dropped": NOTICE, "socket.catch_up_failed": NOTICE, "socket.sign_in_refused": ALERT }[ kind ]


def build_socket_record( kind, **fields ):
    """
    Build and validate a socket-life record payload in canonical field order.

    Requires:
        - kind is a known socket record kind
        - fields match that kind's required field names exactly

    Ensures:
        - returns a dict with keys in the kind's defined order
        - values are restricted to primitives and short words: no content, address or credential
        - reason and pull values are non-empty words of at most 40 characters without spaces
        - for socket.catch_up_failed, pull is one of the allowed pull values
        - all other values are numbers, booleans, or None

    Raises:
        - ValueError when kind is unknown, fields do not match, or any value fails validation
        - ValueError when kind is socket.catch_up_failed and pull is not an allowed pull value
    """
    if kind not in SOCKET_FIELDS: raise ValueError( f"{kind!r} is not a record kind of a socket's life" )
    names = SOCKET_FIELDS[ kind ]
    if set( fields ) != set( names ): raise ValueError( f"{kind} holds {', '.join( names )}; given {', '.join( sorted( fields ) )}" )
    for name, value in fields.items():
        is_word = name in ( "reason", "pull" )
        if is_word and not ( isinstance( value, str ) and value and len( value ) <= 40 and " " not in value ):
            raise ValueError( f"{kind}'s {name} is one short word" )
        if not is_word and not ( value is None or isinstance( value, ( bool, int, float ) ) ):
            raise ValueError( f"{kind}'s {name} is a number, a boolean or null" )
    if kind == "socket.catch_up_failed" and fields[ "pull" ] not in PULLS: raise ValueError( f"pull is one of {', '.join( PULLS )}" )
    return { name: fields[ name ] for name in names }


# ---------------------------------------------------------------- answers owed

def build_answers_request( lupin_url, voice_name, persona_id, since, key ):
    """
    Build the URL and headers for one owed-answers GET request.

    Requires:
        - voice_name is a non-empty persona voice name.
        - persona_id is an eight-character hex session identifier.
        - since is the answers cursor or None.

    Ensures:
        - Returns (url, headers) for one GET request to the answers endpoint.
        - Query parameters include the voice name, persona ID, limit, and cursor when provided.

    Raises:
        - ValueError when voice_name is empty.
    """
    if not voice_name: raise ValueError( "a persona with no voice name makes no request for owed answers" )
    query = { "persona": voice_name, "session_hash8": persona_id, "limit": ANSWERS_LIMIT }
    if since: query[ "since" ] = since
    return f"{lupin_url.rstrip( '/' )}{ANSWERS_PATH}?{urlencode( query )}", { KEY_HEADER: key }


def read_list( status, reply, name ):
    """
    Return the list under `name` from a 200-299 reply dict, or None.

    Ensures:
        - Returns `reply[name]` when `status` is an int from 200 to 299, `reply` is a dict, and `reply[name]` is a list.
        - Returns `None` otherwise, including when `status` is a bool.

    Raises:
        - nothing
    """
    if not isinstance( status, int ) or isinstance( status, bool ) or not 200 <= status <= 299: return None
    items = reply.get( name ) if isinstance( reply, dict ) else None
    return items if isinstance( items, list ) else None


def read_answers( status, reply ):
    """
    Read the list of owed answers from a catch-up reply.

    Ensures:
        - returns the list of owed answers, oldest answer first as Lupin orders them; an empty list is an answer
        - returns None for a request that failed: no answer, a status outside 200 to 299, or a body without the list

    Raises:
        - nothing
    """
    return read_list( status, reply, "answers" )


def takes_answer( item, persona_id ):
    """
    Return whether an answer item belongs to this persona and is complete.

    Ensures:
        - Returns True only when the asker matches persona_id and the item holds an ID, question, answer, and timestamp.
        - Answers from another holder of the voice name, or with no identified asker, are left in Lupin unacknowledged.

    Raises:
        - nothing
    """
    if not isinstance( item, dict ) or item.get( "session_hash8" ) != persona_id: return False
    return all( isinstance( item.get( name ), str ) and item[ name ] for name in ( "id", "question", "responded_at" ) ) and item.get( "response_value" ) is not None


def build_answer_message( item, persona_id, zone ):
    """
    Build the InboundMessage keyword arguments for an answered notification.

    Requires:
        - `takes_answer( item, persona_id )` holds.
        - `zone` is the application's `ZoneInfo`; a naive timestamp is local time there.

    Ensures:
        - returns `InboundMessage` keyword arguments with kind `answer`, the question, and the stringified answer.
        - sets `notification_id` to the notification's id used by the ledger and acknowledgement.
        - sets `received_at` to the answer time so the ledger's cursor advances on Lupin's clock.
        - sets `raw` to a copy of `item` as Lupin sent it.

    Raises:
        - nothing
    """
    answer = item[ "response_value" ]
    return { "persona_id": persona_id, "notification_id": item[ "id" ], "kind": "answer", "channel": None,
             "text": answer if isinstance( answer, str ) else str( answer ), "urgent": False,
             "received_at": read_seconds( item[ "responded_at" ], zone ), "ticket_id": f"ask-{item[ 'id' ][ :8 ]}",
             "answered_by": "human", "question": item[ "question" ], "raw": dict( item ) }


def get_next_cursor( items ):
    """
    Requires:
        - items is what read_answers returned, not None

    Ensures:
        - None when fewer than ANSWERS_LIMIT returned (the page was the last), or when the last item has no time to page from
        - otherwise the last item's `responded_at`, the `since` of the next request: answers left in Lupin for other askers are passed
    """
    if len( items ) < ANSWERS_LIMIT: return None
    last = items[ -1 ].get( "responded_at" ) if isinstance( items[ -1 ], dict ) else None
    return last if isinstance( last, str ) and last else None


def build_acknowledgement_request( lupin_url, notification_id, key ):
    """
    Build the HTTP POST request tuple for a Lupin notification acknowledgement.

    Requires:
        - The answer has been written to the engine and recorded in the ledger.
        - Operations follow the order: engine, ledger, acknowledgement.

    Ensures:
        - Returns (address, headers, body) for one HTTP POST request.
        - The body is the JSON object read by Lupin's acknowledgement route.
        - This is the only kernel POST request that carries a body.

    Raises:
        - nothing
    """
    return f"{lupin_url.rstrip( '/' )}{ACKNOWLEDGEMENT_PATH}", { KEY_HEADER: key, "Content-Type": "application/json" }, { "notification_id": notification_id }


def is_acknowledged( status, reply ):
    """
    Return whether an acknowledgement status code is in the 200 to 299 range.

    A failed acknowledgement is not retried. The ledger stops duplicates, and the next catch-up that receives the answer acknowledges it again.

    Ensures:
        - True when status is an int (excluding bool) from 200 to 299.
        - False otherwise, including 404.

    Raises:
        - nothing
    """
    return isinstance( status, int ) and not isinstance( status, bool ) and 200 <= status <= 299


# ---------------------------------------------------------------- direct messages

def build_direct_messages_request( lupin_url, persona_id, since, key ):
    """
    Build the URL and headers to fetch direct messages newer than a cursor.

    Requires:
        - since is a non-empty ledger cursor for direct messages.

    Ensures:
        - Returns (url, headers) for a single GET request to Lupin.
        - Fetches messages for persona_id newer than since, up to Lupin's per-request limit.

    Raises:
        - ValueError when since is empty or None.
    """
    if not since: raise ValueError( "direct messages are not asked for before the ledger holds a cursor" )
    query = { "session_id": persona_id, "scope": "session", "since": since, "limit": DIRECT_MESSAGES_LIMIT }
    return f"{lupin_url.rstrip( '/' )}{DIRECT_MESSAGES_PATH}?{urlencode( query )}", { KEY_HEADER: key }


def read_direct_messages( status, reply, persona_id, zone ):
    """
    Requires:
        - zone is the application's ZoneInfo

    Ensures:
        - returns ( items, cut ): the messages addressed to this persona that hold an id, a body and a time, oldest first (Lupin
          sends the newest first); cut is True when Lupin returned DIRECT_MESSAGES_LIMIT, so that older ones may be left behind:
          the route has no parameter that reaches them
        - returns None for a request that failed: no answer, a status outside 200 to 299, or a body without the list
    """
    items = read_list( status, reply, "messages" )
    if items is None: return None
    kept = [ item for item in items if isinstance( item, dict ) and item.get( "recipient_session_hash8" ) == persona_id
             and all( isinstance( item.get( name ), str ) and item[ name ] for name in ( "message_id", "body", "created_at" ) ) ]
    return sorted( kept, key=lambda item: read_seconds( item[ "created_at" ], zone ) ), len( items ) >= DIRECT_MESSAGES_LIMIT


def build_direct_message( item, persona_id, zone ):
    """
    Requires:
        - item is one of read_direct_messages's; zone is the application's ZoneInfo

    Ensures:
        - returns the keyword arguments of `InboundMessage`: kind `dm`, the message's id as the notification's, the sender's name
          and identifier, the thread, `received_at` the time Lupin stored it
    """
    sender = item.get( "sender_id" ) or ""
    return { "persona_id": persona_id, "notification_id": item[ "message_id" ], "kind": "dm", "channel": None, "text": item[ "body" ],
             "urgent": False, "received_at": read_seconds( item[ "created_at" ], zone ), "sender_name": item.get( "sender_persona" ),
             "sender_persona_id": sender.split( "#", 1 )[ 1 ].strip() if "#" in sender else None,
             "message_id": item[ "message_id" ], "thread_id": item.get( "thread_id" ), "raw": dict( item ) }


# ---------------------------------------------------------------- a request that fails

def get_retry_wait( attempt ):
    """
    Requires:
        - attempt counts the failures of one request, from 1

    Ensures:
        - one second, doubling, never more than ten: 1, 2, 4, 8, 10, 10, …; the socket stays open and the other pull is not held
    """
    if not isinstance( attempt, int ) or isinstance( attempt, bool ) or attempt < 1: raise ValueError( "attempts count from 1" )
    return min( RETRY_FIRST_SECONDS * RETRY_FACTOR ** ( attempt - 1 ), RETRY_MAXIMUM_SECONDS )
