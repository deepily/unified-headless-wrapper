"""
Classify and filter frames arriving on a persona's inbound socket.

One filter stands for the socket. It accepts the answer event and qualifying
queue updates for a registered persona. A qualifying update is a titled action,
a human or peer message, or carries an admitted payload kind. Every other frame
is ignored without logging. A persona's own reply returns on its socket with
kind `task` and no admitted payload, so it is ignored. The notification kind is
read from `type`, falling back to `notification_type` when absent or empty. Uses
the standard library only.
"""

ANSWER_EVENT           = "notification_responded"
QUEUE_EVENT            = "notification_queue_update"
HUMAN_MESSAGE          = "user_initiated_message"
ACTION_TITLE           = "action:"
ADMITTED_PAYLOAD_KINDS = ( "dm_grade", )
UNKNOWN_KIND           = "unknown"


def read_frame_kind( event, data, registered_ids, admitted_payload_kinds=ADMITTED_PAYLOAD_KINDS ):
    """
    Classify a socket frame into a kernel-handled kind or return None.

    Requires:
        - `event` is the frame's event name and `data` is its payload.
        - `registered_ids` holds the identifiers of the personas the kernel runs.

    Ensures:
        - Returns `"answer"` for the answer event.
        - For a queue update with a registered persona's `job_id`, returns `"action"` when `title` starts with `action:`.
        - Otherwise returns `"message"` when `type`, or `notification_type` if absent or empty, indicates a human message.
        - Otherwise returns `payload.kind` when it is in `admitted_payload_kinds`.
        - Returns `None` for all other frames, including a persona's own reply and unreadable frames.

    Raises:
        - nothing
    """
    if event == ANSWER_EVENT: return "answer"
    if event != QUEUE_EVENT or not isinstance( data, dict ): return None
    notification = data.get( "notification" )
    if not isinstance( notification, dict ): return None
    persona_id = notification.get( "job_id" )
    if not isinstance( persona_id, str ) or persona_id not in set( registered_ids ): return None
    title = notification.get( "title" )
    if isinstance( title, str ) and title.startswith( ACTION_TITLE ): return "action"
    if ( notification.get( "type" ) or notification.get( "notification_type" ) ) == HUMAN_MESSAGE: return "message"
    payload = notification.get( "payload" )
    kind    = payload.get( "kind" ) if isinstance( payload, dict ) else None
    return kind if isinstance( kind, str ) and kind in admitted_payload_kinds else None


def takes_frame( event, data, registered_ids ):
    """
    Return whether `read_frame_kind` names a kind for the frame.

    Ensures:
        - Returns True when `read_frame_kind` names a kind for the frame.
        - Returns False when the frame is passed over.

    Raises:
        - nothing
    """
    return read_frame_kind( event, data, registered_ids ) is not None


def name_frame_kind( event, data, registered_ids ):
    """
    Name the kind a frame is counted under by the reader.

    Requires:
        - the arguments are those of `read_frame_kind`.

    Ensures:
        - returns the kind `read_frame_kind` names when it names one.
        - for a frame passed over, returns the notification's own `type` (or `notification_type`) word when it is a non-empty
          string, else the event name when that is a non-empty string, else `UNKNOWN_KIND`.

    Raises:
        - nothing
    """
    kind = read_frame_kind( event, data, registered_ids )
    if kind is not None: return kind
    notification = data.get( "notification" ) if isinstance( data, dict ) else None
    word         = ( notification.get( "type" ) or notification.get( "notification_type" ) ) if isinstance( notification, dict ) else None
    if isinstance( word, str ) and word: return word
    return event if isinstance( event, str ) and event else UNKNOWN_KIND
