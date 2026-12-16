"""
Deliver inbound persona socket frames and acknowledge received answers.

`deliver_frame` filters, routes, and delivers each frame as a turn. `build_message_from_frame` converts an accepted frame into `InboundMessage` keyword arguments. `build_receipt_sender` builds the callback that acknowledges answers to Lupin after the ledger write.

Frames rejected by `socket_frames.read_frame_kind` write nothing, start no turn, and skip the ledger. An `action:broadcast_received` frame becomes one `broadcast` message, never urgent. An `action:set_session_topic` frame sets the persona's topic and starts no turn. Every other `action` frame, and `dm_grade`, writes nothing and starts no turn. Each persona's socket only accepts frames matching its own `job_id`. A live answer with no asker is accepted on its arrival socket; one naming an asker must match this persona.

Nothing here imports from `lupin`. Delivery never raises. A fault before the frame becomes a message logs its class name to standard error. A fault after that leaves one durable `inbox.undelivered` with the frame kept (decision 29). The message is taken off the queue and is not tried again. The next connect's catch-up fetches an answer or a direct message again. A message a person typed is not fetched again, so one card tells the operator.
"""
import asyncio
import sys

from uhw_kernel.events import InboundMessage
from uhw_kernel.kernel_clock import get_now, read_seconds
from uhw_kernel.lupin_compat import build_ack_entry, write_broadcast_ack
from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.manager_advice import ALERT, UNDELIVERED, build_human_card, build_undelivered_fields
from uhw_kernel.persona_name import get_name_of
from uhw_kernel.socket_admission import takes_live_answer
from uhw_kernel.socket_catch_up import build_acknowledgement_request, is_acknowledged
from uhw_kernel.socket_frames import read_frame_kind

LIVE_CHANNEL         = "web"
URGENT_PRIORITY      = "urgent"
URGENT_PREFIX        = "!"
UNSENT_QUESTION      = "(Lupin did not send the question's text with this answer.)"
KINDS_WITHOUT_TURN   = ( "dm_grade", )
BROADCAST_TITLE      = "action:broadcast_received"
TOPIC_TITLE          = "action:set_session_topic"
BROADCAST_ID_LENGTH  = 8                                                    # the head of the door's UUID, shown in the header
LUPIN_AUTHOR         = "lupin"
HUMAN_AUTHOR         = "human"
POST_METHOD          = "POST"
UNDELIVERED_KIND     = "inbox.undelivered"                                  # durable; the persona's log when open, else the kernel's
TYPED_KIND           = "voice"                                              # `InboundMessage.kind` of a message a person typed
CARD_LEVEL           = ALERT                                                # `manager_advice.CARD_LEVELS`: priority high (spoken), type alert
CARD_WORD            = "undelivered"                                        # the word the card's post is given, for `advice.undelivered`
CARD_CHANNEL         = "card"


def read_frame_text( value ):
    """Ensures: the text when `value` is a string, else the empty text."""
    return value if isinstance( value, str ) else ""


def read_answer_data( event_data ):
    """
    Extract the answer fields dictionary from an answer event frame.

    Requires:
        - event_data is a dictionary representing an answer event frame.
        - Answer fields live under the `data` key or at the top level.

    Ensures:
        - Returns a shallow copy of `data` when it is a dictionary, else a copy of `event_data`.
        - Copies a string `job_id` from the top level when `data` lacks one.

    Raises:
        - nothing
    """
    inner = event_data.get( "data" ) if isinstance( event_data, dict ) else None
    data  = dict( inner ) if isinstance( inner, dict ) else dict( event_data )
    if not data.get( "job_id" ) and isinstance( event_data.get( "job_id" ), str ): data[ "job_id" ] = event_data[ "job_id" ]
    return data


def build_broadcast_from_frame( notification, persona_id, now ):
    """
    Build keyword arguments for the `broadcast` InboundMessage of one door frame.

    Requires:
        - `notification` is the frame's notification, titled `action:broadcast_received`.
        - `persona_id` identifies the persona whose socket received the frame.

    Ensures:
        - returns `None` when the payload has no non-blank `broadcast_id` and `body`.
        - returns `None` for a `recipients` value that is no list, and for a list that does not name `persona_id`.
        - an absent or empty list means all, held as `broadcast_to` `()`.
        - `notification_id` is the whole `broadcast_id`, so a replay under another notification id is the same message;
          `broadcast_id` is its first eight characters.
        - `broadcast_from` is `lupin` when the payload's `from` says so, else `human`.
        - the message is never urgent, whatever the frame's priority or first character.

    Raises:
        - nothing
    """
    payload = notification.get( "payload" )
    if not isinstance( payload, dict ): return None
    identifier, text = read_frame_text( payload.get( "broadcast_id" ) ), read_frame_text( payload.get( "body" ) )
    if identifier.strip() == "" or text.strip() == "": return None
    recipients = payload.get( "recipients" )
    if recipients is None: recipients = []
    if not isinstance( recipients, list ) or ( recipients and persona_id not in recipients ): return None
    return { "persona_id": persona_id, "notification_id": identifier, "kind": "broadcast", "channel": None, "text": text,
             "urgent": False, "received_at": now, "broadcast_id": identifier[ :BROADCAST_ID_LENGTH ],
             "broadcast_from": LUPIN_AUTHOR if payload.get( "from" ) == LUPIN_AUTHOR else HUMAN_AUTHOR,
             "broadcast_to": tuple( str( recipient ) for recipient in recipients ), "raw": dict( notification ) }


def build_message_from_frame( kind, event_data, persona_id, now, zone ):
    """
    Build keyword arguments for an InboundMessage from a live socket frame.

    Requires:
        - `kind` is `message`, `answer` or `action`, as returned by `read_frame_kind`.
        - `persona_id` identifies the persona whose socket received the frame.
        - `zone` is the application `ZoneInfo` used to interpret offset-naive timestamps from Lupin.

    Ensures:
        - returns keyword arguments for `InboundMessage`, or `None` when the frame carries nothing to write.
        - returns `None` when the id is missing, the text is blank, or `takes_live_answer` rejects the answer.
        - `takes_live_answer` rejects answers naming another asker, while accepting answers that name none.
        - `message` frames with `direction` `ai_to_ai` produce kind `dm` with sender, message, and thread fields.
        - an `action` frame titled `action:broadcast_received` is built by `build_broadcast_from_frame`; any other is `None`.
        - other `message` frames produce kind `voice` on `web`, marked urgent for urgent priority or a `!` prefix.
        - `answer` frames produce kind `answer` with `question` set to `UNSENT_QUESTION`.
        - for `answer` frames, `received_at` uses the frame timestamp when present, falling back to `now`.

    Raises:
        - nothing
    """
    if kind == "answer":
        data = read_answer_data( event_data )
        if not takes_live_answer( data, persona_id ): return None
        identifier, answer = data[ "notification_id" ], data[ "response_value" ]
        if isinstance( answer, dict ): answer = answer.get( "value", answer )
        stamp = data.get( "timestamp" )
        try:
            received = read_seconds( stamp, zone ) if isinstance( stamp, str ) and stamp else now
        except ValueError:
            received = now
        return { "persona_id": persona_id, "notification_id": identifier, "kind": "answer", "channel": None,
                 "text": answer if isinstance( answer, str ) else str( answer ), "urgent": False, "received_at": received,
                 "ticket_id": f"ask-{identifier[ :8 ]}", "answered_by": "human", "question": UNSENT_QUESTION, "raw": dict( data ) }
    notification = event_data.get( "notification" ) if isinstance( event_data, dict ) else None
    if kind == "action" and isinstance( notification, dict ) and notification.get( "title" ) == BROADCAST_TITLE:
        return build_broadcast_from_frame( notification, persona_id, now )
    if kind != "message" or not isinstance( notification, dict ): return None
    identifier, text = notification.get( "id" ), read_frame_text( notification.get( "message" ) )
    if not isinstance( identifier, str ) or not identifier or text.strip() == "": return None
    if notification.get( "direction" ) == "ai_to_ai":
        sender = read_frame_text( notification.get( "sender_id" ) )
        return { "persona_id": persona_id, "notification_id": identifier, "kind": "dm", "channel": None, "text": text, "urgent": False,
                 "received_at": now, "sender_name": notification.get( "sender_persona" ),
                 "sender_persona_id": sender.split( "#", 1 )[ 1 ].strip() if "#" in sender else None,
                 "message_id": identifier, "thread_id": read_frame_text( notification.get( "thread_id" ) ) or identifier,
                 "raw": dict( notification ) }
    urgent = notification.get( "priority" ) == URGENT_PRIORITY or text.startswith( URGENT_PREFIX )
    return { "persona_id": persona_id, "notification_id": identifier, "kind": "voice", "channel": LIVE_CHANNEL, "text": text,
             "urgent": urgent, "received_at": now, "raw": dict( notification ) }


def build_undelivered_record( notification_id, kind, channel, urgent, raw, error ):
    """
    Build the payload of `inbox.undelivered`, as the log spec's amendment names it.

    Requires:
        - the first five are the message's own fields, as `inbox.received` carries them
        - error is the exception that stopped the delivery

    Ensures:
        - returns those five and the error's class name, never its text (a frame's words may be in it)

    Raises:
        - nothing
    """
    return { "notification_id": notification_id, "kind": kind, "channel": channel, "urgent": bool( urgent ), "raw": raw,
             "error": type( error ).__name__ }


def tells_operator( kind ):
    """
    Tell whether a message not delivered is told to the operator.

    Ensures:
        - True only for a message a person typed; an answer or a direct message is fetched again by the catch-up

    Raises:
        - nothing
    """
    return kind == TYPED_KIND


def build_undelivered_card( name ):
    """
    Build the card that tells the operator a typed message was not delivered.

    Requires:
        - name is the persona's name as a person reads it

    Ensures:
        - returns ( level, body ) for `manager_advice.build_human_card`: an alert, so the card is spoken
        - the words name no cause: the record is written for every fault after the frame became a message

    Raises:
        - ValueError for a name that is missing or blank
    """
    if not isinstance( name, str ) or not name.strip(): raise ValueError( "the card names the persona" )
    name = name.strip()
    return CARD_LEVEL, f"Your message did not reach {name}. Send it again once {name} is repaired."


async def record_undelivered( host, persona_id, message, error ):
    """
    Record a message that could not be delivered, and tell a typed one (decision 29).

    Requires:
        - `host` has `get_inbox`, `write_persona_record`, `write_kernel_record`, `registry`, `read_settings` and `post_card`
        - `message` is the InboundMessage built from the frame; `error` is the fault that stopped its delivery

    Ensures:
        - takes the message off the persona's queue when it is there (open sub-question 8a), so it is not delivered later
        - writes one `inbox.undelivered` through `write_persona_record` and waits for its write; a failed write is told on
          standard error by its class name alone
        - for a typed message only, posts one alert card with the word `undelivered`; a card that cannot be built leaves one
          `advice.undelivered { channel: card }` in the kernel's log, and a post refused by Lupin is counted by the card's post
        - the message is not tried again

    Raises:
        - nothing
    """
    try:
        inbox = host.get_inbox( persona_id )
        if inbox is not None: inbox.discard( message.notification_id )
        written = host.write_persona_record( persona_id, UNDELIVERED_KIND, build_undelivered_record(
            message.notification_id, message.kind, message.channel, message.urgent, message.raw, error ) )
        if asyncio.isfuture( written ): await written
    except Exception as failure:                                                  # its class alone: a frame's text may be in it
        print( f"uhw-kernel: the record of a message not delivered to persona {persona_id} was not written: {type( failure ).__name__}", file=sys.stderr )
    if not tells_operator( message.kind ): return
    try:
        level, body = build_undelivered_card( get_name_of( host.registry.get_row( persona_id ), host.read_settings() ) )
        card        = build_human_card( level, body )
    except Exception as failure:
        try:
            host.write_kernel_record( UNDELIVERED, build_undelivered_fields( persona_id, CARD_LEVEL, CARD_WORD, CARD_CHANNEL, type( failure ).__name__ ) )
        except Exception as unwritten:
            print( f"uhw-kernel: a card for persona {persona_id} was not built or recorded: {type( unwritten ).__name__}", file=sys.stderr )
        return
    host.post_card( card, persona_id=persona_id, level=level, word=CARD_WORD )


async def deliver_frame( host, persona_id, event_type, event_data ):
    """
    Deliver one parsed socket frame to a persona if the filter accepts it.

    Requires:
        - `host` is the `PersonaHost` with `registry`, `clock`, `get_zone`, `deliver( row, message )` and `set_topic( persona_id, topic )`.
        - `persona_id` is the persona whose socket read the frame.
        - `event_type` is the frame's `type` and `event_data` is the parsed frame.

    Ensures:
        - Returns `None` without writing, starting a turn, or updating the ledger when filtered out.
        - Returns the kind word without writing for a `dm_grade` frame.
        - Hands the text of a topic frame to `host.set_topic`, when it is not blank, and returns `action`.
        - Returns `action` for any other action than a broadcast, writing nothing.
        - Hands a `message`, `answer` or broadcast frame to `host.deliver` and returns its kind word.
        - `host.deliver` writes the frame to the inbox (dropping seen IDs) and runs a turn.
        - A fault before the frame is a message logs only the exception type to standard error (a frame's text may be in the
          message) and returns `None`.
        - A fault after the frame is a message is handed to `record_undelivered` and returns `None`; nothing is begun,
          the ledger gains nothing, and the message is not tried again.

    Raises:
        - nothing
    """
    message = None
    try:
        kind = read_frame_kind( event_type, event_data, [ persona_id ] ) if isinstance( persona_id, str ) else None
        if kind is None: return None
        if kind in KINDS_WITHOUT_TURN: return kind
        if kind == "answer" and not isinstance( event_data, dict ): return None
        notification = event_data.get( "notification" ) if kind == "action" else None
        if notification is not None and notification.get( "title" ) == TOPIC_TITLE:
            topic = read_frame_text( notification.get( "message" ) )
            if topic.strip(): await host.set_topic( persona_id, topic )
            return kind
        fields = build_message_from_frame( kind, event_data, persona_id, host.clock.time(), host.get_zone() )
        if fields is None: return "action" if kind == "action" else None
        message = InboundMessage( **fields )
        await host.deliver( host.registry.get_row( persona_id ), message )
        return kind
    except Exception as error:                                                    # a frame never ends the socket's reader
        if message is None:
            print( f"uhw-kernel: a frame for persona {persona_id} was not delivered: {type( error ).__name__}", file=sys.stderr )
            return None
        await record_undelivered( host, persona_id, message, error )
        return None


def build_broadcast_acknowledger( lupin_root, persona_id, read_name, read_icon_and_color, zone, clock ):
    """
    Build the coroutine that writes one persona's acknowledgement of one broadcast.

    Requires:
        - lupin_root is lupin's checkout; read_name returns the persona's display name when called.
        - read_icon_and_color returns ( icon, color ) from Lupin's voice settings when called, each None when not held.
        - zone is the application's ZoneInfo and clock has `time()`.

    Ensures:
        - returns `acknowledge( message )`, which appends one `completed` entry for the broadcast off the event loop.
        - the entry's time is local time in `app timezone`, with its offset.

    Raises:
        - nothing
    """
    async def acknowledge( message ):
        """
        Append the `completed` entry of one broadcast message.

        Requires:
            - message is a `broadcast` InboundMessage that has been written to the engine.

        Ensures:
            - one entry is in `broadcast-acks.md` when this returns.

        Raises:
            - whatever stops the write or the reading of the name, icon or colour
        """
        icon, color = read_icon_and_color()
        entry       = build_ack_entry( message.notification_id, "completed", message.text, persona_id, read_name(), persona_icon=icon,
                                       persona_color=color )
        stamp       = get_now( zone, clock.time() ).isoformat( timespec="microseconds" )
        await asyncio.to_thread( write_broadcast_ack, lupin_root, stamp, entry )
    return acknowledge


def build_receipt_sender( lupin_url, key, timeout_seconds, send=send_request_in_thread ):
    """
    Build a coroutine that sends Lupin acknowledgements for answer messages.

    Requires:
        - lupin_url is the kernel Lupin URL, key is the fleet key, and timeout_seconds is the sender time limit.
        - send matches `lupin_sender.send_request_in_thread` and accepts `body=`.

    Ensures:
        - returns `send_receipt( messages )`, a coroutine the session awaits after the ledger write and log sync.
        - sends one acknowledgement to Lupin for each `answer` message in order, skipping all other kinds.
        - a failed acknowledgement logs to stderr, raises nothing, and is not retried because the ledger prevents duplicates.

    Raises:
        - nothing
    """
    async def send_receipt( messages ):
        """
        Send an acknowledgement request for each answer message.

        Non-answer messages are skipped. Failures are logged to stderr and do not stop remaining messages.

        Requires:
            - messages is an iterable of message objects with a kind attribute and, for answers, a notification_id attribute.

        Ensures:
            - One POST acknowledgement request is attempted per answer message.
            - Any exception during a request is caught and its type name is printed to stderr.

        Raises:
            - nothing
        """
        for message in messages:
            if message.kind != "answer": continue
            try:
                address, headers, body = build_acknowledgement_request( lupin_url, message.notification_id, key )
                status, reply = await send( address, headers, POST_METHOD, timeout_seconds, body=body )
                is_acknowledged( status, reply )
            except Exception as error:                                            # never the session's concern
                print( f"uhw-kernel: an answer's acknowledgement was not sent: {type( error ).__name__}", file=sys.stderr )
    return send_receipt
