"""
The send route's `deferred_launch`, for a held persona whose launch the message will not retry (reviewed plan of build phase 8, AO7).
"""
import json
import types
from pathlib import Path

import pytest

from uhw_kernel import vetting
from uhw_kernel.control_api import decide_send_disposition
from uhw_kernel.tests.test_api import Harness as ApiHarness, run
from uhw_kernel.tests.test_control_api import Row
from uhw_kernel.tests.test_session import Harness as SessionHarness


def test_the_new_word_comes_after_the_rows_words_and_before_running():
    held = dict( process_id=None, state="idle" )
    assert decide_send_disposition( Row( **held ), "hi", True, launch_deferred=True ) == "deferred_launch"
    assert decide_send_disposition( Row( **held ), "hi", False, launch_deferred=True ) == "deferred_launch"
    assert decide_send_disposition( Row( process_id=None, crash_looping=True ), "hi", True, launch_deferred=True ) == "held_crash_looping"
    assert decide_send_disposition( Row( process_id=None, state="quota_blocked" ), "hi", True, launch_deferred=True ) == "deferred_quota"
    assert decide_send_disposition( Row( process_id=None, state="login_held" ), "hi", True, launch_deferred=True ) == "deferred_login"
    assert decide_send_disposition( Row( process_id=10 ), "hi", True, launch_deferred=True ) == "deferred_launch"
    assert decide_send_disposition( Row( **held ), "hi", True ) == "waking"


@pytest.mark.parametrize( "causes, vetting_asked_again, deferred", [
    ( set(),                                        True,  False ),
    ( { "refused" },                                True,  True  ),
    ( { "silent" },                                 True,  True  ),
    ( { vetting.ENGINE_VETTING_FAILED },            True,  False ),
    ( { vetting.ENGINE_VETTING_UNFINISHED },        False, True  ),
    ( { vetting.ENGINE_VETTING_FAILED, "refused" }, True,  True  ),
] )
def test_a_session_says_whether_a_message_will_leave_its_launch_held( tmp_path, causes, vetting_asked_again, deferred ):
    session = SessionHarness( tmp_path ).session
    session.launch_blocked = causes
    session.is_vetting = lambda: vetting_asked_again
    assert session.is_launch_deferred() is deferred


def test_the_route_answers_from_the_hold_and_still_delivers( tmp_path ):
    async def go():
        harness = ApiHarness( tmp_path )
        harness.add_row( "held0000", state="idle", process_id=None )
        queue = []

        async def deliver( message ): queue.append( message )

        harness.sessions[ "held0000" ] = types.SimpleNamespace( is_launch_deferred=lambda: True, deliver=deliver,
                                                                collaborators=types.SimpleNamespace( inbox=types.SimpleNamespace( queue=queue ) ) )
        async with harness.client() as client:
            reply = await client.post( "/personas/held0000/messages", json={ "text": "hello" } )
        return harness, reply
    harness, reply = run( go() )
    assert reply.json().get( "disposition" ) == "deferred_launch" and len( harness.delivered ) == 1, reply.text


def test_the_contract_file_names_the_word():
    contract = json.loads( ( Path( __file__ ).parent.parent / "control-api.contract-1.json" ).read_text() )
    assert "deferred_launch" in contract[ "paths" ][ "/personas/{persona_id}/messages" ][ "post" ][ "description" ]
