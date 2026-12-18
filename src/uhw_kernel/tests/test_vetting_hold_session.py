"""
Tests of a persona held for vetting: its messages, its lift and its words.

Section AA of the vetting plan (AA1, AA2's session half, AA5), through `Session.deliver` and `Session.allow_launch`.
The session is built with the harness of `test_vetting_session.py` and a stand-in for `check_vetting`.
"""
import asyncio

import pytest

from uhw_kernel import deferred_wake, launch_outcome, manager_advice, vetting
from uhw_kernel.events import SessionState
from uhw_kernel.persona_host import KEPT_CAUSES
from uhw_kernel.tests.test_vetting_session import build_vetted

FAILED, UNFINISHED = vetting.ENGINE_VETTING_FAILED, vetting.ENGINE_VETTING_UNFINISHED
REFUSAL            = vetting.VettingAnswer( vetting.REFUSE, "hook_silent", "9.9" )
NO_VERDICT         = vetting.VettingAnswer( vetting.UNFINISHED, "time_limit", "9.9" )
PASSED             = vetting.VettingAnswer( vetting.LAUNCH, "", "9.9" )


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


async def build_held( tmp_path, answer, versions=( "9.9", ) * 8 ):
    """Build a session whose first launch ended held on `answer`, with one message kept."""
    harness = build_vetted( tmp_path, answer, is_new=False, versions=versions )
    await harness.session.start()
    assert await harness.session.deliver( harness.message( "kept" ) ) == "deferred"
    return harness


def tell( harness ):
    """Return the texts of the blocks the manager was given."""
    return [ block for _, block, _ in harness.blocks ]


# ---- AA1: the two words, and the words in every place ----

def test_both_vetting_words_join_the_causes_a_respin_keeps():
    """A re-spin keeps the held message for each of the two words, beside the three that stood."""
    assert { FAILED, UNFINISHED } <= KEPT_CAUSES and { "crash_looping", "refused", "silent" } <= KEPT_CAUSES


@pytest.mark.parametrize( "word", [ FAILED, UNFINISHED ] )
def test_the_launch_outcome_maps_each_vetting_word_to_itself( word ):
    """`get_reason` gives each of the two words back, and still refuses a word that is no reason."""
    assert launch_outcome.get_reason( word ) == word
    with pytest.raises( ValueError ): launch_outcome.get_reason( "engine_refused" )


@pytest.mark.parametrize( "word", [ FAILED, UNFINISHED ] )
def test_a_hold_carries_its_word_in_the_set_the_record_and_the_wake( tmp_path, word ):
    """
    The word stands in the held set, on `session.resume_deferred`, and in the manager's line.

    Which is a deferral line of the engine and its version.
    """
    async def go():
        """Run the test's steps."""
        harness = build_vetted( tmp_path, REFUSAL if word == FAILED else NO_VERDICT, is_new=False )
        await harness.session.start()
        assert harness.session.launch_blocked == { word } and harness.log.of( "session.resume_deferred" )[ 0 ][ "reason" ] == word
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ].endswith( deferred_wake.build_deferral_advice( "Alpha", word, engine=harness.session.identity.engine, version="9.9" ).body )
    run( go() )


def test_the_vetting_words_have_a_level_a_cause_and_a_remedy_each():
    """`check_reason` accepts both, the failed one at alert and the unfinished one at info."""
    for word in ( FAILED, UNFINISHED ): deferred_wake.check_reason( word )
    assert deferred_wake.LEVELS[ FAILED ] == manager_advice.ALERT and deferred_wake.LEVELS[ UNFINISHED ] == manager_advice.INFO


def test_a_vetting_hold_and_a_quota_hold_coexist_and_each_lifts_alone( tmp_path ):
    """
    A persona held for vetting and for quota starts only when both are lifted.

    Either order.
    """
    async def go( first ):
        """Lift `first` and then the other cause."""
        harness = await build_held( tmp_path / first, NO_VERDICT )
        harness.session.launch_blocked.add( "quota" )
        harness.answer_launch()
        other = "quota" if first == UNFINISHED else UNFINISHED
        assert await harness.session.allow_launch( first ) is True
        assert harness.session.launch_blocked == { other } and harness.session.process is None
        assert await harness.session.allow_launch( other ) is True
        assert not harness.session.launch_blocked and harness.session.process is not None
        await harness.session.stop()
    for first in ( UNFINISHED, "quota" ):
        ( tmp_path / first ).mkdir()
        run( go( first ) )


# ---- AA5: what a message does to a persona held under either word ----

def test_a_message_to_a_persona_held_as_unfinished_goes_on_when_the_version_passes( tmp_path ):
    """The `launch` answer removes the unfinished word, and the same delivery writes the message."""
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, NO_VERDICT )
        harness.answer_launch()
        assert await harness.session.deliver( harness.message( "again" ) ) == "written"
        assert not harness.session.launch_blocked and harness.session.process is not None and harness.session.state == SessionState.busy
        await harness.session.stop()
    run( go() )


def test_a_message_to_a_persona_held_as_unfinished_finds_a_refusal_and_replaces_the_word( tmp_path ):
    """
    The `refuse` answer replaces the unfinished word with the failed one.

    The delivery then defers, the set never holds both, and the manager is told the refusal.
    """
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, NO_VERDICT )
        harness.answer = REFUSAL
        assert await harness.session.deliver( harness.message( "again" ) ) == "deferred"
        assert harness.session.launch_blocked == { FAILED } and len( tell( harness ) ) == 2 and "did not pass vetting" in tell( harness )[ 1 ]
        assert [ message.text for message in harness.inbox.queue ] == [ "kept", "again" ]
    run( go() )


def test_a_message_to_a_persona_held_as_unfinished_that_finds_no_verdict_keeps_the_hold( tmp_path ):
    """An `unfinished` answer leaves the hold as it was, and the delivery defers.

    No second line goes to the manager.
    The check ran at the start and at each of the two messages.
    """
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, NO_VERDICT )
        assert await harness.session.deliver( harness.message( "again" ) ) == "deferred"
        assert harness.session.launch_blocked == { UNFINISHED } and len( tell( harness ) ) == 1 and harness.calls.count( "check" ) == 3
    run( go() )


def test_a_refusal_while_held_as_unfinished_lifts_nothing_and_the_next_message_finds_it_stored( tmp_path ):
    """
    A refusal stored while held as unfinished lifts nothing, and no engine starts.

    The next message finds the stored refusal and the persona is held as failed.
    """
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, NO_VERDICT )
        harness.answer = REFUSAL
        assert harness.session.launch_blocked == { UNFINISHED } and harness.session.process is None
        await harness.session.deliver( harness.message( "next" ) )
        assert harness.session.launch_blocked == { FAILED } and harness.session.process is None
    run( go() )


def test_a_message_to_a_persona_held_as_failed_asks_the_check_and_an_unchanged_refusal_waits( tmp_path ):
    """
    An unchanged program file with a stored refusal: the message waits.

    The check answers from the entry (no trial), the hold stays and no second line is sent.
    """
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, REFUSAL )
        assert await harness.session.deliver( harness.message( "again" ) ) == "deferred"
        assert harness.session.launch_blocked == { FAILED } and len( tell( harness ) ) == 1 and harness.calls.count( "check" ) == 3
        assert harness.session.process is None
    run( go() )


def test_a_message_to_a_persona_held_as_failed_starts_it_when_a_version_has_passed_since( tmp_path ):
    """A version that passed since starts the persona held as failed, as for the other word."""
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, REFUSAL )
        harness.answer_launch()
        assert await harness.session.deliver( harness.message( "again" ) ) == "written"
        assert not harness.session.launch_blocked and harness.session.process is not None
        await harness.session.stop()
    run( go() )


def test_a_message_to_a_persona_held_as_failed_on_a_changed_file_runs_the_trial_and_its_answer_applies( tmp_path ):
    """A changed file with no verdict is asked again, and no verdict leaves the failed hold."""
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, REFUSAL )
        harness.answer = NO_VERDICT
        assert await harness.session.deliver( harness.message( "again" ) ) == "deferred"
        assert harness.session.launch_blocked == { FAILED }
    run( go() )


def test_a_message_while_another_cause_holds_the_launch_lifts_the_vetting_word_and_still_defers( tmp_path ):
    """A pass removes the vetting word, but a quota hold still defers the delivery."""
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, NO_VERDICT )
        harness.session.launch_blocked.add( "quota" )
        harness.answer_launch()
        assert await harness.session.deliver( harness.message( "again" ) ) == "deferred"
        assert harness.session.launch_blocked == { "quota" } and harness.session.process is None
    run( go() )


def test_under_trust_a_message_to_a_held_persona_asks_nothing( tmp_path ):
    """A held persona under `trust` is not asked: `check_vetting` is not called."""
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, NO_VERDICT )
        harness.session.settings = harness.session.settings.__class__( **{ **harness.session.settings.__dict__, "engine_update_policy": "trust" } )
        await harness.session.deliver( harness.message( "again" ) )
        assert harness.calls.count( "check" ) == 2 and harness.session.launch_blocked == { UNFINISHED }
    run( go() )


@pytest.mark.parametrize( "cause", [ "box_refused", "hook_check_failed", "configuration" ] )
def test_a_launch_refused_before_its_process_holds_the_persona_as_unfinished_and_the_next_message_tries_again( tmp_path, cause ):
    """
    Each of the three refusals before the process holds an existing persona as unfinished.

    The next message asks the check again, and a pass starts the engine.
    """
    async def go():
        """Run the test's steps."""
        harness = await build_held( tmp_path, vetting.VettingAnswer( vetting.UNFINISHED, cause, "9.9" ) )
        assert harness.session.launch_blocked == { UNFINISHED } and cause in harness.log.of( "session.launch_refused" )[ 0 ][ "error" ]
        harness.answer_launch()
        assert await harness.session.deliver( harness.message( "again" ) ) == "written" and harness.session.process is not None
        await harness.session.stop()
    run( go() )


# ---- the line for a persona held as unfinished ----

@pytest.mark.parametrize( "version, text", [
    ( "9.9", "Alpha's wake is deferred: the vetting of agy 9.9 could not finish. Its message is kept, and it wakes when a version of agy passes, which its next message tries again." ),
    ( None,  "Alpha's wake is deferred: the vetting of agy could not finish. Its message is kept, and it wakes when a version of agy passes, which its next message tries again." ) ] )
def test_the_line_for_a_persona_held_as_unfinished_is_exactly_the_ruled_sentence_at_info( version, text ):
    """The ruled sentence is copied, with a version and without, at level `info`."""
    advice = deferred_wake.build_deferral_advice( "Alpha", UNFINISHED, engine="agy", version=version )
    assert advice.body == text and advice.level == manager_advice.INFO and advice.word == manager_advice.DEFERRED


def test_the_line_for_a_persona_held_as_failed_is_the_specs_sentence():
    """The refused version's hold line is the third sentence of the spec's Section 9, at alert."""
    advice = deferred_wake.build_deferral_advice( "Alpha", FAILED, engine="agy", version="9.9" )
    assert advice.body == "Alpha's wake is deferred: agy 9.9 did not pass vetting. Its message is kept, and it wakes when a version of agy passes."
    assert advice.level == manager_advice.ALERT


def test_a_vetting_line_needs_an_engine_and_no_other_line_takes_one():
    """The engine is required for the two words and refused for every other reason."""
    with pytest.raises( ValueError ): deferred_wake.build_deferral_advice( "Alpha", UNFINISHED )
    with pytest.raises( ValueError ): deferred_wake.build_deferral_advice( "Alpha", deferred_wake.HOST_CAPACITY, engine="agy" )
    assert deferred_wake.build_deferral_advice( "Alpha", deferred_wake.HOST_CAPACITY ).level == manager_advice.INFO


# ---- AA6: the cards' sentences ----

def test_a_new_persona_refused_for_vetting_is_told_in_the_ruled_sentence():
    """A refused new persona gets the ruled sentence; every other refusal keeps the engine's."""
    assert manager_advice.build_vetting_refused_advice( "Alpha" ).body == "Alpha did not start: its engine did not pass vetting."
    assert manager_advice.build_vetting_refused_advice( "Alpha" ).level == manager_advice.ALERT
    assert "refused the launch" in manager_advice.build_refused_launch_advice( "Alpha", "no" ).body


def test_the_refused_versions_card_says_a_restart_loses_the_held_messages():
    """The refused version's card says a restart loses the held messages."""
    body = manager_advice.build_vetting_refused_card_body( "agy", "9.9", "the tool gate was not asked about the trial's tool call" )
    assert body == ( "agy 9.9 did not pass vetting: the tool gate was not asked about the trial's tool call. Nothing starts on it. "
                     "A new version is tried by itself; \"lupin kernel vet agy\" tries this one again. Messages held for it are lost by a restart." )
    assert manager_advice.build_human_card( manager_advice.ALERT, body ) == { "message": body, "priority": "high", "type": "alert" }
