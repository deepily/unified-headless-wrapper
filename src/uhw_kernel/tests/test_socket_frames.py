"""
Unit tests for read_frame_kind and takes_frame in uhw_kernel.socket_frames.

Covers accepted frames such as messages, answers, titled actions, and dm_grade payloads. Also verifies that unregistered personas, unsupported events, own replies, and malformed frames are ignored.
"""
import unittest

from uhw_kernel.socket_frames import read_frame_kind, takes_frame

PERSONA = "3f9a1c2e"
IDS     = [ PERSONA ]
UPDATE  = "notification_queue_update"


def update( **notification ):
    """
    Wrap keyword arguments in a notification dictionary.

    Ensures:
        - Returns a dictionary mapping the "notification" key to the passed keyword arguments.

    Raises:
        - nothing
    """
    return { "notification": notification }


def kind_of( **notification ):
    """
    Return the frame kind for a notification built from keyword arguments.

    Ensures:
        - Returns the result of `read_frame_kind` for the constructed update notification.

    Raises:
        - nothing
    """
    return read_frame_kind( UPDATE, update( **notification ), IDS )


class WhatTheSocketTakes( unittest.TestCase ):

    """
    Verify which incoming socket frames are accepted and how their kind is classified.

    Covers messages, answer events, titled actions, and direct-message grades across read_frame_kind and takes_frame.
    """
    def test_a_human_message_is_taken_as_a_message( self ):
        """
        Verify that a user_initiated_message frame classifies as a message.

        Ensures:
            - kind_of returns "message" for a user_initiated_message frame

        Raises:
            - AssertionError when kind_of returns a different value
        """
        self.assertEqual( kind_of( type="user_initiated_message", job_id=PERSONA, message="hello" ), "message" )

    def test_a_peer_message_is_taken_as_a_message( self ):
        """
        Verify that kind_of classifies a peer message frame as a message.

        Ensures:
            - kind_of returns "message" for an ai_to_ai user_initiated_message frame.

        Raises:
            - AssertionError when kind_of returns any other value.
        """
        self.assertEqual( kind_of( type="user_initiated_message", job_id=PERSONA, message="hi", direction="ai_to_ai" ), "message" )

    def test_the_kind_is_read_from_notification_type_when_type_is_absent_or_empty( self ):
        """
        Verify kind_of falls back to notification_type when type is missing or empty.

        Ensures:
            - kind_of returns "message" for "user_initiated_message" when type is omitted or empty.

        Raises:
            - AssertionError when kind_of does not return "message".
        """
        self.assertEqual( kind_of( notification_type="user_initiated_message", job_id=PERSONA ), "message" )
        self.assertEqual( kind_of( type="", notification_type="user_initiated_message", job_id=PERSONA ), "message" )

    def test_the_answer_event_is_taken_as_an_answer( self ):
        """
        Verify that a notification_responded event maps to the answer frame kind.

        Ensures:
            - read_frame_kind returns "answer" for a notification_responded event payload.

        Raises:
            - AssertionError when the returned frame kind is not "answer".
        """
        self.assertEqual( read_frame_kind( "notification_responded", { "notification_id": "n1", "response": "yes" }, IDS ), "answer" )

    def test_a_titled_action_is_taken_as_an_action_whatever_its_type( self ):
        """
        Verify `kind_of` classifies frames with `action:` titles as actions regardless of type.

        Covers `user_initiated_message` and `custom` frame types with different `action:` titles.

        Ensures:
            - `kind_of` returns `"action"` for `user_initiated_message` and `custom` frames with `action:` titles.

        Raises:
            - AssertionError when `kind_of` does not return `"action"` for a tested frame.
        """
        # as lupin builds them: commons.py and speakerphone.py type theirs a human's message, the web client `custom`
        self.assertEqual( kind_of( type="user_initiated_message", title="action:broadcast_received", job_id=PERSONA, message="", payload={ "broadcast_id": "b", "body": "restart at five" } ), "action" )
        self.assertEqual( kind_of( type="user_initiated_message", title="action:disable_speakerphone", job_id=PERSONA, message="" ), "action" )
        self.assertEqual( kind_of( type="custom", title="action:set_session_topic", job_id=PERSONA, message="row 182" ), "action" )

    def test_a_grade_of_a_direct_message_is_taken_by_its_payload_kind( self ):
        """
        Verify kind_of returns the payload kind for a direct-message grade task.

        Ensures:
            - `kind_of` returns `"dm_grade"` for a persona task carrying that payload kind.

        Raises:
            - AssertionError when `kind_of` does not return `"dm_grade"`.
        """
        self.assertEqual( kind_of( type="task", job_id=PERSONA, payload={ "kind": "dm_grade" } ), "dm_grade" )

    def test_takes_frame_says_yes_for_each_kind_taken( self ):
        """
        Verify takes_frame accepts each supported socket frame kind.

        Ensures:
            - takes_frame returns true for notification responses, user messages, and session topic updates.

        Raises:
            - AssertionError when takes_frame returns false for a supported frame.
        """
        self.assertTrue( takes_frame( "notification_responded", {}, IDS ) )
        self.assertTrue( takes_frame( UPDATE, update( type="user_initiated_message", job_id=PERSONA ), IDS ) )
        self.assertTrue( takes_frame( UPDATE, update( type="custom", title="action:set_session_topic", job_id=PERSONA ), IDS ) )


class WhatTheSocketPassesOver( unittest.TestCase ):

    """
    Verify that socket frame classification ignores non-admitted and malformed frames.

    Covers the persona's own replies, unrecognised notification or payload kinds, unregistered persona IDs, non-update events, and unreadable frame payloads.
    """
    def test_the_persona_own_reply_is_passed_over( self ):
        """
        Verify that the persona's own outbound reply is ignored.

        Ensures:
            - `kind_of` returns `None` for an outbound reply sent by the persona.
            - `takes_frame` returns `False` for an update frame carrying that reply.

        Raises:
            - nothing
        """
        own = dict( type="task", notification_type="task", job_id=PERSONA, sender_id="agy@lupin.deepily.ai#3f9a1c2e", direction="ai_to_human", message="The build is green." )
        self.assertIsNone( kind_of( **own ) )
        self.assertFalse( takes_frame( UPDATE, update( **own ), IDS ) )

    def test_every_other_kind_is_passed_over( self ):
        """
        Verify kind_of returns None for unhandled frame types.

        Ensures:
            - kind_of returns None for each listed frame type with a persona job ID.

        Raises:
            - AssertionError when kind_of returns a non-None value for any tested type.
        """
        for kind in ( "task", "progress", "alert", "custom", "info", "session_topic", "voice_persona_assigned", "commons_activity", "session_reaped" ):
            self.assertIsNone( kind_of( type=kind, job_id=PERSONA ), kind )

    def test_a_payload_kind_that_is_not_admitted_is_passed_over( self ):
        """
        Verify kind_of returns None for payloads without an admitted kind.

        Checks unrecognized kind values, None, non-string kind values, and non-dict payloads.

        Ensures:
            - kind_of returns None for each unadmitted payload shape.

        Raises:
            - AssertionError when kind_of returns a non-None value.
        """
        for payload in ( { "kind": "other" }, { "kind": None }, { "kind": [ "dm_grade" ] }, "dm_grade", None ):
            self.assertIsNone( kind_of( type="task", job_id=PERSONA, payload=payload ) )

    def test_a_frame_for_a_persona_that_is_not_registered_is_passed_over( self ):
        """
        Verify kind_of returns None when job_id is missing or not a registered persona.

        Checks unknown strings, empty strings, None, integers, and lists against both message and topic frames. Also checks an omitted job_id against a message frame.

        Ensures:
            - kind_of returns None for unregistered or invalid job_id values.
            - kind_of returns None when job_id is omitted on a message frame.

        Raises:
            - AssertionError when kind_of returns a non-None value.
        """
        for persona in ( "ffffffff", "", None, 7, [ PERSONA ] ):
            self.assertIsNone( kind_of( type="user_initiated_message", job_id=persona ), persona )
            self.assertIsNone( kind_of( type="custom", title="action:set_session_topic", job_id=persona ), persona )
        self.assertIsNone( kind_of( type="user_initiated_message" ) )

    def test_every_other_event_is_passed_over( self ):
        """
        Verify that read_frame_kind returns None for unhandled event names.

        Ensures:
            - Asserts read_frame_kind returns None for unhandled, empty, and None event values.

        Raises:
            - AssertionError when read_frame_kind returns a non-None value for any tested event.
        """
        for event in ( "notification_expired", "prediction_hint_update", "auth_success", "", None ):
            self.assertIsNone( read_frame_kind( event, update( type="user_initiated_message", job_id=PERSONA ), IDS ), event )

    def test_a_frame_that_cannot_be_read_is_passed_over_and_nothing_is_raised( self ):
        """
        Verify that unreadable frames return None without raising an error.

        Ensures:
            - `read_frame_kind` returns None for malformed or incomplete payloads.
            - `kind_of` returns None when a field has an invalid type.

        Raises:
            - nothing
        """
        for data in ( None, "text", [], {}, { "notification": None }, { "notification": "text" }, { "notification": {} } ):
            self.assertIsNone( read_frame_kind( UPDATE, data, IDS ) )
        self.assertIsNone( kind_of( type="task", job_id=PERSONA, title=7 ) )


if __name__ == "__main__":
    unittest.main()


def test_a_frame_is_counted_under_its_taken_kind_or_else_its_own_type_word():
    """
    Verify `name_frame_kind` names a taken frame as `read_frame_kind` does, else by its word.

    Ensures:
        - an answer event is `answer`
        - a persona's own reply (type `task`) is `task`; with no `type` the `notification_type` word is used
        - a frame with no notification names its event; one with neither names `unknown`

    Raises:
        - AssertionError when a name differs
    """
    from uhw_kernel.socket_frames import name_frame_kind
    assert name_frame_kind( "notification_responded", {}, [ "p1" ] ) == "answer"
    assert name_frame_kind( "notification_queue_update", { "notification": { "job_id": "p1", "type": "task" } }, [ "p1" ] ) == "task"
    assert name_frame_kind( "notification_queue_update", { "notification": { "job_id": "p1", "notification_type": "alert" } }, [ "p1" ] ) == "alert"
    assert name_frame_kind( "ping", None, [ "p1" ] ) == "ping"
    assert name_frame_kind( None, None, [ "p1" ] ) == "unknown"
