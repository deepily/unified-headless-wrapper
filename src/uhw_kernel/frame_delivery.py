"""What the kernel does with a frame that arrives on a persona's socket, and the receipt of an answer (Phase 1 spec, Section 9
"Inbound"; the amendments for rows 182, 212 and 217; stage 2 plan, Section E).

  deliver_frame                  the one function the socket hands every frame to: filter, route, write once, run as a turn
  build_message_from_frame       a frame taken, as the keyword arguments of `InboundMessage`
  build_receipt_sender           the session's `send_receipt`: acknowledges each answer to Lupin after the ledger write

A frame passed over (`socket_frames.read_frame_kind` says None) writes nothing, begins no turn and adds nothing to the ledger. An
`action` or a `dm_grade` is taken by the filter and has no use yet (broadcasts and grades are phase 5 and 6's): it too writes nothing
and begins no turn. A persona's socket takes only frames whose `job_id` is that persona's own, so a frame for another persona is
passed over here, where the listener's `accepted_ids` check stood. A live answer names no asker (Lupin writes none into it) and
is taken on the socket it arrived on; one that does name an asker must name this persona (row 239, ruling 2).

Nothing here imports from lupin. Never raises: a failure is told on standard error and the frame is lost to the live path only; the
next connect's catch-up pulls what the ledger does not hold.
"""
import sys

from uhw_kernel.events import InboundMessage
from uhw_kernel.kernel_clock import read_seconds
from uhw_kernel.lupin_sender import send_request_in_thread
from uhw_kernel.socket_admission import takes_live_answer
from uhw_kernel.socket_catch_up import build_acknowledgement_request, is_acknowledged
from uhw_kernel.socket_frames import read_frame_kind

LIVE_CHANNEL         = "web"
URGENT_PRIORITY      = "urgent"
URGENT_PREFIX        = "!"
UNSENT_QUESTION      = "(Lupin did not send the question's text with this answer.)"
KINDS_WITHOUT_TURN   = ( "action", "dm_grade" )
POST_METHOD          = "POST"


def read_frame_text( value ):
    """Ensures: the text when `value` is a string, else the empty text."""
    return value if isinstance( value, str ) else ""


def read_answer_data( event_data ):
    """
    Requires:
        - event_data is the frame of the answer event: `{ "type": "notification_responded", "data": {…}, "job_id"?: … }`, with the
          fields in `data` or, as the running listener also reads them, at the top

    Ensures:
        - returns the dictionary of the answer's fields: `data` when it is a dictionary, else the frame itself; the asker's
          `job_id` is read from `data` and then from the top, as lupin's listener does
    """
    inner = event_data.get( "data" ) if isinstance( event_data, dict ) else None
    data  = dict( inner ) if isinstance( inner, dict ) else dict( event_data )
    if not data.get( "job_id" ) and isinstance( event_data.get( "job_id" ), str ): data[ "job_id" ] = event_data[ "job_id" ]
    return data


def build_message_from_frame( kind, event_data, persona_id, now, zone ):
    """
    Requires:
        - kind is what `read_frame_kind` returned for the frame: `message` or `answer` (the others have no message)
        - persona_id is the persona whose socket the frame arrived on
        - zone is the application's ZoneInfo: a time of Lupin's with no offset is local time there

    Ensures:
        - returns the keyword arguments of `InboundMessage`, or None when the frame has nothing to write: no id, or a blank text,
          or an answer `socket_admission.takes_live_answer` passes over (one that names another asker; one that names none is
          taken, the socket it arrived on being the evidence: row 239, ruling 2)
        - `message` of a peer (`direction` `ai_to_ai`): kind `dm`, the sender's name and identifier, message and thread; any other
          `message`: kind `voice` on channel `web`, urgent for priority `urgent` or a text that begins `!`, the text verbatim
        - `answer`: kind `answer`, the notification's id and the answer; the question's text is not in the live frame and is
          written as `UNSENT_QUESTION`; `received_at` is Lupin's own time for the answer when the frame carries one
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


async def deliver_frame( host, persona_id, event_type, event_data ):
    """
    Requires:
        - host is the `PersonaHost`: its `registry`, `clock` and `deliver( row, message )`
        - persona_id is the persona whose socket read the frame; event_type is the frame's `type`; event_data the frame, parsed

    Ensures:
        - a frame the filter passes over writes nothing, begins no turn and adds nothing to the ledger; returns None
        - an `action` or a `dm_grade` is taken and has no use yet: nothing is written; returns its word
        - a message or an answer for the persona is handed to `host.deliver` once (the inbox drops an id the ledger has seen), where
          it is written to the inbox and runs as a turn, the reply posted as any reply is; returns its word (`message`, `answer`)
        - never raises: a failure is told on standard error by its type alone (a frame's text may be in the message) and None is returned
    """
    try:
        kind = read_frame_kind( event_type, event_data, [ persona_id ] ) if isinstance( persona_id, str ) else None
        if kind is None: return None
        if kind in KINDS_WITHOUT_TURN: return kind
        if kind == "answer" and not isinstance( event_data, dict ): return None
        fields = build_message_from_frame( kind, event_data, persona_id, host.clock.time(), host.get_zone() )
        if fields is None: return None
        await host.deliver( host.registry.get_row( persona_id ), InboundMessage( **fields ) )
        return kind
    except Exception as error:                                                    # a frame never ends the socket's reader
        print( f"uhw-kernel: a frame for persona {persona_id} was not delivered: {type( error ).__name__}", file=sys.stderr )
        return None


def build_receipt_sender( lupin_url, key, timeout_seconds, send=send_request_in_thread ):
    """
    Requires:
        - lupin_url is `kernel lupin url`; key the fleet key; timeout_seconds the shared sender's time limit
        - send is `lupin_sender.send_request_in_thread` or a stand-in of its shape, taking `body=`

    Ensures:
        - returns `send_receipt( messages )`, a coroutine function the session awaits after the ledger write and the log's sync
          (row 212, ruling 5): one acknowledgement to Lupin for each message of kind `answer`, in order, and nothing for any other kind
        - a failed acknowledgement writes nothing, raises nothing and is not tried again: the ledger stops the duplicate
    """
    async def send_receipt( messages ):
        for message in messages:
            if message.kind != "answer": continue
            try:
                address, headers, body = build_acknowledgement_request( lupin_url, message.notification_id, key )
                status, reply = await send( address, headers, POST_METHOD, timeout_seconds, body=body )
                is_acknowledged( status, reply )
            except Exception as error:                                            # never the session's concern
                print( f"uhw-kernel: an answer's acknowledgement was not sent: {type( error ).__name__}", file=sys.stderr )
    return send_receipt
