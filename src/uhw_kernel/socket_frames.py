"""Which frames a persona's inbound socket takes, and as what.

Rulings of 2026-12-01 (rows 176 and 182 of "Outstanding actions"), over the broadcasts ruling of 2026-11-10:
  one filter stands for the socket. It takes the answer event, and a queue update for a registered persona that is
  a titled action, a human's or a peer's message, or carries an admitted payload kind; it passes over every other
  frame. A persona's own reply returns on its socket, because the reply carries the persona's identifier, and is
  passed over here: its kind is `task` and it carries no admitted payload kind.
  The notification's kind is read from `type` and, when that is absent or empty, from `notification_type`.
  Nothing is written to the log for a frame passed over.

The standard library only. This file replaces `admit` of the broadcasts spec's reference file.
"""

ANSWER_EVENT           = "notification_responded"
QUEUE_EVENT            = "notification_queue_update"
HUMAN_MESSAGE          = "user_initiated_message"
ACTION_TITLE           = "action:"
ADMITTED_PAYLOAD_KINDS = ( "dm_grade", )


def read_frame_kind( event, data, registered_ids, admitted_payload_kinds=ADMITTED_PAYLOAD_KINDS ):
    """
    Requires: event is the frame's event name; data is the frame's data; registered_ids holds the identifiers of
              the personas the kernel runs
    Ensures : "answer" for the answer event. For a queue update whose notification carries a registered persona's
              identifier as `job_id`: "action" when its title begins `action:`; else "message" when its kind is a
              human's message, the kind read from `type` and, when that is absent or empty, from
              `notification_type`; else its `payload.kind` when that is admitted (today "dm_grade"). None for
              every other frame, a persona's own reply among them, and for a frame that cannot be read.
              Never raises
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
    Ensures : True when `read_frame_kind` names a kind for the frame, False when the frame is passed over
    """
    return read_frame_kind( event, data, registered_ids ) is not None
