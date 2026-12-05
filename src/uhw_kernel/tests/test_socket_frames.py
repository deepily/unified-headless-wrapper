import unittest

from uhw_kernel.socket_frames import read_frame_kind, takes_frame

PERSONA = "3f9a1c2e"
IDS     = [ PERSONA ]
UPDATE  = "notification_queue_update"


def update( **notification ):
    return { "notification": notification }


def kind_of( **notification ):
    return read_frame_kind( UPDATE, update( **notification ), IDS )


class WhatTheSocketTakes( unittest.TestCase ):

    def test_a_human_message_is_taken_as_a_message( self ):
        self.assertEqual( kind_of( type="user_initiated_message", job_id=PERSONA, message="hello" ), "message" )

    def test_a_peer_message_is_taken_as_a_message( self ):
        self.assertEqual( kind_of( type="user_initiated_message", job_id=PERSONA, message="hi", direction="ai_to_ai" ), "message" )

    def test_the_kind_is_read_from_notification_type_when_type_is_absent_or_empty( self ):
        self.assertEqual( kind_of( notification_type="user_initiated_message", job_id=PERSONA ), "message" )
        self.assertEqual( kind_of( type="", notification_type="user_initiated_message", job_id=PERSONA ), "message" )

    def test_the_answer_event_is_taken_as_an_answer( self ):
        self.assertEqual( read_frame_kind( "notification_responded", { "notification_id": "n1", "response": "yes" }, IDS ), "answer" )

    def test_a_titled_action_is_taken_as_an_action_whatever_its_type( self ):
        # as lupin builds them: commons.py and speakerphone.py type theirs a human's message, the web client `custom`
        self.assertEqual( kind_of( type="user_initiated_message", title="action:broadcast_received", job_id=PERSONA, message="", payload={ "broadcast_id": "b", "body": "restart at five" } ), "action" )
        self.assertEqual( kind_of( type="user_initiated_message", title="action:disable_speakerphone", job_id=PERSONA, message="" ), "action" )
        self.assertEqual( kind_of( type="custom", title="action:set_session_topic", job_id=PERSONA, message="row 182" ), "action" )

    def test_a_grade_of_a_direct_message_is_taken_by_its_payload_kind( self ):
        self.assertEqual( kind_of( type="task", job_id=PERSONA, payload={ "kind": "dm_grade" } ), "dm_grade" )

    def test_takes_frame_says_yes_for_each_kind_taken( self ):
        self.assertTrue( takes_frame( "notification_responded", {}, IDS ) )
        self.assertTrue( takes_frame( UPDATE, update( type="user_initiated_message", job_id=PERSONA ), IDS ) )
        self.assertTrue( takes_frame( UPDATE, update( type="custom", title="action:set_session_topic", job_id=PERSONA ), IDS ) )


class WhatTheSocketPassesOver( unittest.TestCase ):

    def test_the_persona_own_reply_is_passed_over( self ):
        own = dict( type="task", notification_type="task", job_id=PERSONA, sender_id="agy@lupin.deepily.ai#3f9a1c2e", direction="ai_to_human", message="The build is green." )
        self.assertIsNone( kind_of( **own ) )
        self.assertFalse( takes_frame( UPDATE, update( **own ), IDS ) )

    def test_every_other_kind_is_passed_over( self ):
        for kind in ( "task", "progress", "alert", "custom", "info", "session_topic", "voice_persona_assigned", "commons_activity", "session_reaped" ):
            self.assertIsNone( kind_of( type=kind, job_id=PERSONA ), kind )

    def test_a_payload_kind_that_is_not_admitted_is_passed_over( self ):
        for payload in ( { "kind": "other" }, { "kind": None }, { "kind": [ "dm_grade" ] }, "dm_grade", None ):
            self.assertIsNone( kind_of( type="task", job_id=PERSONA, payload=payload ) )

    def test_a_frame_for_a_persona_that_is_not_registered_is_passed_over( self ):
        for persona in ( "ffffffff", "", None, 7, [ PERSONA ] ):
            self.assertIsNone( kind_of( type="user_initiated_message", job_id=persona ), persona )
            self.assertIsNone( kind_of( type="custom", title="action:set_session_topic", job_id=persona ), persona )
        self.assertIsNone( kind_of( type="user_initiated_message" ) )

    def test_every_other_event_is_passed_over( self ):
        for event in ( "notification_expired", "prediction_hint_update", "auth_success", "", None ):
            self.assertIsNone( read_frame_kind( event, update( type="user_initiated_message", job_id=PERSONA ), IDS ), event )

    def test_a_frame_that_cannot_be_read_is_passed_over_and_nothing_is_raised( self ):
        for data in ( None, "text", [], {}, { "notification": None }, { "notification": "text" }, { "notification": {} } ):
            self.assertIsNone( read_frame_kind( UPDATE, data, IDS ) )
        self.assertIsNone( kind_of( type="task", job_id=PERSONA, title=7 ) )


if __name__ == "__main__":
    unittest.main()
