"""
The rulings of 2026-12-04 on what the kernel records of a persona's socket and how it catches up (row 212 of "Outstanding
actions"), as code.

Standard library only. Nothing here opens a connection: each `build_` function returns what the kernel's shared sender
(`lupin_sender.py`) is given, and each `read_` function takes the ( status, reply ) the sender gives back. The catch-up's own
logic (the first-run rules, the duplicate check) is `Inbox.catch_up`, built in the second phase, and is not repeated here.

  get_socket_level                 the console level of the five record kinds of a socket's life
  build_socket_record              one record's payload, its fields checked: counts, seconds and a status, never content
  build_answers_request            GET the answers Lupin owes a persona's voice name
  read_answers                     the items of an answer, or None for a request that failed
  takes_answer                     only an answer to a question this persona asked
  build_answer_message             one owed answer as the keyword arguments of `InboundMessage`
  build_acknowledgement_request    POST, after the ledger write, that an answer was handed over
  is_acknowledged                  True when Lupin holds the answer as handed over (a 404 is not that)
  build_direct_messages_request    GET the direct messages addressed to the persona's identifier
  read_direct_messages             the items oldest first and whether the list was cut, or None for a request that failed
  build_direct_message             one direct message as the keyword arguments of `InboundMessage`
  get_next_cursor                  the cursor of the next page of answers, or None when the page was the last
  get_retry_wait                   the wait before a failed request is asked again: the reconnect schedule's own
"""
from datetime import datetime
from urllib.parse import urlencode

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
    Requires:
        - kind is one of SOCKET_FIELDS and fields are exactly that kind's

    Ensures:
        - returns the payload, its keys in the kind's order
        - every value is a number, a boolean, None, or one short word (`reason`, `pull`): no content, address or credential

    Raises:
        - ValueError for an unknown kind, a missing or extra field, a `pull` that is not one of PULLS, or a value of another type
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

def read_seconds( text ):
    """Ensures: seconds since the epoch for an ISO 8601 time; a time with no offset is read as UTC, as Lupin writes it; a `Z` is UTC."""
    moment = datetime.fromisoformat( text.replace( "Z", "+00:00" ) )
    if moment.tzinfo is None: moment = datetime.fromisoformat( text + "+00:00" )
    return moment.timestamp()


def build_answers_request( lupin_url, voice_name, persona_id, since, key ):
    """
    Requires:
        - voice_name is the persona's voice name, not empty: a persona with no voice asks nothing by voice, and the caller makes
          no request for it
        - persona_id is its eight hex characters; since is the ledger's answers cursor or the last page's, or None

    Ensures:
        - returns ( address, headers ) of one GET: the persona's voice name, its own identifier, the limit, and the cursor when there is one
    """
    if not voice_name: raise ValueError( "a persona with no voice name makes no request for owed answers" )
    query = { "persona": voice_name, "session_hash8": persona_id, "limit": ANSWERS_LIMIT }
    if since: query[ "since" ] = since
    return f"{lupin_url.rstrip( '/' )}{ANSWERS_PATH}?{urlencode( query )}", { KEY_HEADER: key }


def read_list( status, reply, name ):
    """Ensures: the list under `name` of an answer from 200 to 299 whose body is an object holding it; None for anything else."""
    if not isinstance( status, int ) or isinstance( status, bool ) or not 200 <= status <= 299: return None
    items = reply.get( name ) if isinstance( reply, dict ) else None
    return items if isinstance( items, list ) else None


def read_answers( status, reply ):
    """
    Ensures:
        - returns the list of owed answers, oldest answer first as Lupin orders them; an empty list is an answer
        - returns None for a request that failed: no answer, a status outside 200 to 299, or a body without the list
    """
    return read_list( status, reply, "answers" )


def takes_answer( item, persona_id ):
    """
    Ensures:
        - True only when the asker's identifier is this persona's own and the item holds an id, a question, an answer and its time
        - an answer asked by another holder of the voice name, or by no identified asker, is left in Lupin: not taken, not acknowledged
    """
    if not isinstance( item, dict ) or item.get( "session_hash8" ) != persona_id: return False
    return all( isinstance( item.get( name ), str ) and item[ name ] for name in ( "id", "question", "responded_at" ) ) and item.get( "response_value" ) is not None


def build_answer_message( item, persona_id ):
    """
    Requires:
        - takes_answer( item, persona_id )

    Ensures:
        - returns the keyword arguments of `InboundMessage`: kind `answer`, the notification's id (the id the ledger keeps and the
          acknowledgement names), the question and the answer, `received_at` the time it was answered, so that the ledger's cursor
          advances on Lupin's own clock
        - `raw` is the item as Lupin sent it
    """
    answer = item[ "response_value" ]
    return { "persona_id": persona_id, "notification_id": item[ "id" ], "kind": "answer", "channel": None,
             "text": answer if isinstance( answer, str ) else str( answer ), "urgent": False,
             "received_at": read_seconds( item[ "responded_at" ] ), "ticket_id": f"ask-{item[ 'id' ][ :8 ]}",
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
    Requires:
        - the answer has been written to the engine and recorded in the ledger (the order: engine, ledger, acknowledgement)

    Ensures:
        - returns ( address, headers, body ) of one POST; body is the JSON object Lupin's route reads, the one post of the kernel's
          that carries a body
    """
    return f"{lupin_url.rstrip( '/' )}{ACKNOWLEDGEMENT_PATH}", { KEY_HEADER: key, "Content-Type": "application/json" }, { "notification_id": notification_id }


def is_acknowledged( status, reply ):
    """
    Ensures:
        - True for an answer from 200 to 299
        - False otherwise, a 404 included; a failed acknowledgement is not retried: the ledger stops the duplicate, and the next
          catch-up that is served the answer again acknowledges it again
    """
    return isinstance( status, int ) and not isinstance( status, bool ) and 200 <= status <= 299


# ---------------------------------------------------------------- direct messages

def build_direct_messages_request( lupin_url, persona_id, since, key ):
    """
    Requires:
        - since is the ledger's cursor for direct messages, not None: with no cursor the catch-up seeds one and asks nothing

    Ensures:
        - returns ( address, headers ) of one GET: the messages addressed to the persona's identifier, newer than the cursor,
          Lupin's most at once
    """
    if not since: raise ValueError( "direct messages are not asked for before the ledger holds a cursor" )
    query = { "session_id": persona_id, "scope": "session", "since": since, "limit": DIRECT_MESSAGES_LIMIT }
    return f"{lupin_url.rstrip( '/' )}{DIRECT_MESSAGES_PATH}?{urlencode( query )}", { KEY_HEADER: key }


def read_direct_messages( status, reply, persona_id ):
    """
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
    return sorted( kept, key=lambda item: read_seconds( item[ "created_at" ] ) ), len( items ) >= DIRECT_MESSAGES_LIMIT


def build_direct_message( item, persona_id ):
    """
    Requires:
        - item is one of read_direct_messages's

    Ensures:
        - returns the keyword arguments of `InboundMessage`: kind `dm`, the message's id as the notification's, the sender's name
          and identifier, the thread, `received_at` the time Lupin stored it
    """
    sender = item.get( "sender_id" ) or ""
    return { "persona_id": persona_id, "notification_id": item[ "message_id" ], "kind": "dm", "channel": None, "text": item[ "body" ],
             "urgent": False, "received_at": read_seconds( item[ "created_at" ] ), "sender_name": item.get( "sender_persona" ),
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
