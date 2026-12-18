"""
Tests of section AB1 and AB2: how a verdict is told, and the records it writes.

One card for each verdict and never one for each start.
The ruled sentences of a new persona refused or unfinished.
The log's four vetting kinds, each at the level of the log's table.
The run is the stand-in trial of `test_vetting_host.py` or the scripted engine of `test_vetting_trial.py`.
"""
import asyncio
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import vetting, vetting_trial
from uhw_kernel.launch import LaunchRefused
from uhw_kernel.log import mapper
from uhw_kernel.manager_advice import build_refused_launch_advice, build_vetting_refused_advice, build_vetting_refused_card_body, build_vetting_unfinished_advice
from uhw_kernel.tests.test_vetting_host import PASS, VERSION, Vetted
from uhw_kernel.tests.test_vetting_session import build_vetted
from uhw_kernel.tests.test_vetting_trial import EXPECTED, Trialled

ZONE  = ZoneInfo( "America/New_York" )
TOOLS = { "granted": [], "reported": [], "not_delivered": [], "unexpected": [] }


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


def find_vetting_cards( kit ):
    """Return the cards that tell a verdict: those that name the version."""
    return [ card for card in kit.cards if VERSION in card[ "message" ] and "did not start" not in card[ "message" ] ]


def refuse( cause, detail ):
    """Return a refused outcome of a trial."""
    return vetting.TrialOutcome( vetting.REFUSED, cause, detail, tools=TOOLS )


# ---------------------------------------------------------------- AB1: the sentences of a new persona


def test_a_new_persona_refused_gets_the_ruled_sentence_in_its_managers_block_and_the_card( tmp_path ):
    """The manager's block and the card to Rick are the one ruled sentence.

    No word of the engine's wording is in it.
    """
    async def go():
        """Run the test's steps."""
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.REFUSE, "hook_silent", "9.9" ) )
        await harness.session.start()
        name    = harness.session.identity.name
        sentence = f"{name} did not start: its engine did not pass vetting."
        assert build_vetting_refused_advice( name ).body == sentence
        assert len( harness.blocks ) == 1 and harness.blocks[ 0 ][ 1 ].endswith( sentence ), harness.blocks
        assert harness.cards == [ { "message": sentence, "priority": "high", "type": "alert" } ]
    run( go() )


@pytest.mark.parametrize( "word", [ "box_refused", "hook_check_failed", "configuration", "engine_silent", "engine_refused" ] )
def test_every_other_refusal_word_still_takes_the_engines_wording( tmp_path, word ):
    """A new persona refused with any other word is told in the engine's wording.

    That is the wording of `build_refused_launch_advice`.
    """
    async def go():
        """Run the test's steps."""
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.LAUNCH, "", "9.9" ) )
        await harness.session.refuse_before_spawn( LaunchRefused( word, "the box would not open" ), "start" )
        expected = build_refused_launch_advice( harness.session.identity.name, "the box would not open" ).body
        assert harness.cards == [ { "message": expected, "priority": "high", "type": "alert" } ] and "did not pass vetting" not in expected
    run( go() )


def test_a_new_persona_whose_trial_could_not_finish_gets_the_ruled_sentence_with_the_version( tmp_path ):
    """P16: the sentence names the engine and the version, and says a second start tries again."""
    async def go():
        """Run the test's steps."""
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.UNFINISHED, "time_limit", "9.9" ) )
        await harness.session.start()
        name = harness.session.identity.name
        assert harness.cards == [ { "message": f"{name} did not start: the vetting of agy 9.9 could not finish. Starting it again tries the vetting again.",
                                    "priority": "high", "type": "alert" } ]
    run( go() )


def test_a_new_persona_whose_engine_gave_no_version_gets_the_sentence_without_one( tmp_path ):
    """The version is left out when the engine gave none."""
    async def go():
        """Run the test's steps."""
        harness = build_vetted( tmp_path, vetting.VettingAnswer( vetting.UNFINISHED, vetting.NO_VERSION, "" ) )
        await harness.session.start()
        name = harness.session.identity.name
        assert [ card[ "message" ] for card in harness.cards ] == [ f"{name} did not start: the vetting of agy could not finish. Starting it again tries the vetting again." ]
    run( go() )


def test_the_two_advice_builders_give_the_ruled_sentences_at_level_alert():
    """Both builders: alert, the engine's word `refused`, and the exact body."""
    assert build_vetting_unfinished_advice( "Ada", "agy", "1.5.20" ) == ( "alert", "refused", "Ada did not start: the vetting of agy 1.5.20 could not finish. Starting it again tries the vetting again." )
    assert build_vetting_unfinished_advice( "Ada", "agy" ).body == "Ada did not start: the vetting of agy could not finish. Starting it again tries the vetting again."
    assert build_vetting_refused_advice( "Ada" ) == ( "alert", "refused", "Ada did not start: its engine did not pass vetting." )


# ---------------------------------------------------------------- AB1: one card for each verdict


def test_two_launches_on_one_stored_refusal_post_exactly_one_high_priority_card( tmp_path, monkeypatch ):
    """The card is told at the trial.

    The second launch is refused from the entry with no card.
    """
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, refuse( "hook_silent", "the tool gate was not asked about the trial's tool call" ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        cards = find_vetting_cards( vetted.kit )
        assert len( vetted.trials ) == 1 and len( cards ) == 1, cards
        assert cards[ 0 ] == { "message": build_vetting_refused_card_body( "agy", VERSION, "the tool gate was not asked about the trial's tool call" ), "priority": "high", "type": "alert" }
    run( go() )


@pytest.mark.parametrize( "cause, detail", [ ( "hook_silent", "the tool gate was not asked about the trial's tool call" ),
                                             ( "no_tool_named", "the reply names no tool" ),
                                             ( "core_tool_missing", "core tool not delivered: edit_file" ) ] )
def test_the_card_of_each_cause_holds_that_causes_detail_in_the_ruled_sentence( tmp_path, monkeypatch, cause, detail ):
    """The ruled sentence of the vetting spec holds the cause's own wording."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, refuse( cause, detail ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        message = find_vetting_cards( vetted.kit )[ 0 ][ "message" ]
        assert message == ( f"agy {VERSION} did not pass vetting: {detail}. Nothing starts on it. A new version is tried by itself; "
                            f"\"lupin kernel vet agy\" tries this one again. Messages held for it are lost by a restart." )
        return message
    messages = { cause: run( go() ) }
    assert len( messages ) == 1


def test_the_three_causes_give_three_different_cards():
    """The builder gives a card for each cause's detail, and no two are alike."""
    details = ( "the tool gate was not asked about the trial's tool call", "the reply names no tool", "core tool not delivered: edit_file" )
    assert len( { build_vetting_refused_card_body( "agy", VERSION, detail ) for detail in details } ) == 3


@pytest.mark.parametrize( "name, tools, note", [
    ( "a granted tool that did not arrive", { **TOOLS, "not_delivered": [ "search_web" ] }, f"agy {VERSION} passed vetting with a note: granted tools did not arrive: search_web." ),
    ( "a tool nobody granted", { **TOOLS, "unexpected": [ "mystery" ] }, f"agy {VERSION} passed vetting with a note: tools nobody granted were reported: mystery." ),
] )
def test_a_stored_pass_with_a_tool_finding_posts_it_once_at_the_trial_and_none_at_the_next_start( tmp_path, monkeypatch, name, tools, note ):
    """A finding is one low-priority card, told at the trial; a second start posts nothing."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( vetting.PASSED, tools=tools ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        assert vetted.kit.cards == [ { "message": note, "priority": "low", "type": "info" } ], name
        assert len( vetted.trials ) == 1
    run( go() )


def test_a_stored_pass_with_a_differing_model_posts_its_finding_once( tmp_path, monkeypatch ):
    """The model's name is the third finding; it is posted once, at the trial."""
    async def go():
        """Run the test's steps."""
        note   = f"agy {VERSION} passed vetting with a note: the engine reported no model name."
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( vetting.PASSED, tools=TOOLS, model_note=note ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        assert vetted.kit.cards == [ { "message": note, "priority": "low", "type": "info" } ]
    run( go() )


def test_a_pass_with_every_finding_posts_one_card_for_each_and_a_clean_pass_posts_none( tmp_path, monkeypatch ):
    """Three findings, three cards in the order model, tools not delivered, tools nobody granted."""
    async def go():
        """Run the test's steps."""
        tools  = { **TOOLS, "not_delivered": [ "a" ], "unexpected": [ "b" ] }
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( vetting.PASSED, tools=tools, model_note="note-one" ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        assert [ card[ "priority" ] for card in vetted.kit.cards ] == [ "low", "low", "low" ]
        assert [ card[ "message" ] for card in vetted.kit.cards ][ 0 ] == "note-one"
        clean = Vetted( tmp_path / "clean", monkeypatch ) if ( tmp_path / "clean" ).mkdir() is None else None
        async with clean.kit.client() as client:
            await clean.kit.spawn( client )
            await clean.kit.finish()
        assert clean.kit.cards == []
    run( go() )


def test_the_notes_of_a_clean_set_of_tools_are_none():
    """`build_tool_notes` gives nothing when no tool is missing or extra."""
    assert vetting_trial.build_tool_notes( "agy", "1", TOOLS ) == []


# ---------------------------------------------------------------- AB2: the records


def test_a_stored_verdict_writes_one_verdict_and_one_tools_record_with_the_engine_and_the_version( tmp_path, monkeypatch ):
    """Tools-2's record and the verdict's, each once, in the kernel's log."""
    async def go():
        """Run the test's steps."""
        tools  = { "granted": [ "run_command" ], "reported": [ "run_command" ], "not_delivered": [], "unexpected": [] }
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( vetting.PASSED, tools=tools, run_directory="/run/one" ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        records = [ record for record in vetted.kit.records if record[ 0 ] in ( "vetting.verdict", "vetting.tools", "vetting.unfinished" ) ]
        assert records == [ ( "vetting.verdict", { "engine": "agy", "version": VERSION, "verdict": "passed", "cause": "", "run_directory": "/run/one" } ),
                            ( "vetting.tools", { "engine": "agy", "engine_version": VERSION, "verdict": "passed", **tools } ) ]
    run( go() )


def test_a_trial_with_no_verdict_writes_one_unfinished_record_and_no_verdict_record( tmp_path, monkeypatch ):
    """The cause is the word the trial ended under; nothing else of vetting is written."""
    async def go():
        """Run the test's steps."""
        vetted = Vetted( tmp_path, monkeypatch, vetting.TrialOutcome( None, "no_shell_call" ) )
        async with vetted.kit.client() as client:
            await vetted.kit.spawn( client )
            await vetted.kit.finish()
        records = [ record for record in vetted.kit.records if record[ 0 ].startswith( "vetting." ) ]
        assert records == [ ( "vetting.unfinished", { "engine": "agy", "version": VERSION, "cause": "no_shell_call" } ) ]
        assert find_vetting_cards( vetted.kit ) == []
    run( go() )


def test_the_log_holds_the_two_new_kinds_and_the_mapper_gives_them_notice():
    """`vetting.verdict` and `vetting.unfinished` are notices; the two that stood stay info."""
    from uhw_kernel.session_log import CATALOGUE as LOG_CATALOGUE
    for kind in ( "vetting.verdict", "vetting.unfinished", "vetting.tools", "vetting.capability" ): assert kind in LOG_CATALOGUE, kind
    assert mapper.LEVELS[ "vetting.verdict" ] == mapper.NOTICE and mapper.LEVELS[ "vetting.unfinished" ] == mapper.NOTICE
    assert mapper.LEVELS[ "vetting.tools" ] == mapper.INFO and mapper.LEVELS[ "vetting.capability" ] == mapper.INFO


def test_the_trial_on_the_scripted_engine_writes_tools_2_and_the_verdict_once( tmp_path, monkeypatch ):
    """Tools-2: `vetting.tools` holds the four parts and the verdict.

    The entry and the record agree.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        await trialled.check()
        entry    = trialled.read_entry()
        tools    = [ data for kind, data in trialled.kit.records if kind == "vetting.tools" ]
        verdicts = [ data for kind, data in trialled.kit.records if kind == "vetting.verdict" ]
        assert len( tools ) == 1 and len( verdicts ) == 1
        assert tools[ 0 ] == { "engine": "agy", "engine_version": vetting_version(), "verdict": "passed", **entry[ "tools" ] }
        assert verdicts[ 0 ][ "run_directory" ] == entry[ "run_directory" ] and sorted( entry[ "tools" ][ "reported" ] ) == EXPECTED
    run( go() )


def vetting_version():
    """Return the version the scripted program reports."""
    from uhw_kernel.tests.test_vetting_trial import VERSION as SCRIPTED
    return SCRIPTED


# ---------------------------------------------------------------- AB2: the capability record and its notice


def test_the_previous_answer_is_that_of_the_latest_judged_entry_of_the_binary():
    """H7: the latest `vetted_at` wins, this version's own earlier entry included.

    None when nothing fits.
    """
    entry  = lambda moment, answer, verdict="passed": { "verdict": verdict, "vetted_at": moment, "protocol_interrupt": answer }
    data   = { "agy": { "1": entry( "2026-12-01T10:00:00-05:00", "refused" ), "2": entry( "2026-12-03T10:00:00-05:00", "ignored" ), "3": entry( "2026-12-02T10:00:00-05:00", "accepted" ) },
               "other": { "1": entry( "2026-12-01T10:00:00-05:00", "accepted" ) } }
    assert vetting.find_previous_interrupt( data, "agy", ZONE ) == "ignored"
    assert vetting.find_previous_interrupt( data, "none", ZONE ) is None
    data[ "agy" ][ "2" ][ "protocol_interrupt" ] = "mystery"
    assert vetting.find_previous_interrupt( data, "agy", ZONE ) is None, "a value that is not one of the four words reads as none"
    data[ "agy" ][ "2" ] = { "vetted_at": "2026-12-05T10:00:00-05:00" }
    assert vetting.find_previous_interrupt( data, "agy", ZONE ) == "accepted", "an entry with no verdict is skipped"
    data[ "agy" ][ "2" ] = entry( "2026-12-05T10:00:00-05:00", None )
    assert vetting.find_previous_interrupt( data, "agy", ZONE ) is None, "the latest entry with no answer gives none"


def test_interrupt_4_a_first_reading_of_refused_writes_the_record_and_no_notice( tmp_path, monkeypatch ):
    """The record is written once per run; the expected refusal on a first reading earns no card."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "REFUSED" } )
        await trialled.check()
        capability = [ data for kind, data in trialled.kit.records if kind == "vetting.capability" ]
        assert capability == [ { "engine": "agy", "engine_version": vetting_version(), "capability": "protocol_interrupt", "answer": "refused", "previous": None } ]
        assert trialled.kit.cards == [] and trialled.read_entry()[ "verdict" ] == "passed"
    run( go() )


def test_interrupt_4_a_first_reading_that_is_not_refused_writes_the_record_and_one_low_notice( tmp_path, monkeypatch ):
    """A first reading that is not the expected refusal is told to the operator.

    The card is type info and priority low.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "ACCEPTED" } )
        await trialled.check()
        assert len( trialled.kit.cards ) == 1
        card = trialled.kit.cards[ 0 ]
        assert card[ "priority" ] == "low" and card[ "type" ] == "info" and f"agy {vetting_version()} answers the protocol interrupt as 'accepted' (was 'never read')" in card[ "message" ]
    run( go() )


def seed_entry( trialled, version, moment, answer ):
    """Write a judged entry of `agy` for a version, holding an interrupt answer."""
    Path( trialled.path ).parent.mkdir( parents=True, exist_ok=True )
    entry = { "verdict": "passed", "cause": "", "detail": "", "vetted_at": moment, "protocol_interrupt": answer }
    Path( trialled.path ).write_text( json.dumps( { "agy": { version: entry } } ), encoding="utf-8" )


def test_interrupt_4_a_changed_answer_against_the_last_vetted_version_is_told_with_both_words( tmp_path, monkeypatch ):
    """The previous answer is the other version's.

    The notice names both and goes to the operator at low priority.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "IGNORED" } )
        seed_entry( trialled, "1.5.21-older", "2026-12-01T10:00:00-05:00", "refused" )
        await trialled.check()
        capability = [ data for kind, data in trialled.kit.records if kind == "vetting.capability" ]
        assert [ data[ "previous" ] for data in capability ] == [ "refused" ] and capability[ 0 ][ "answer" ] == "ignored"
        assert [ card[ "message" ] for card in trialled.kit.cards ] == [ f"agy {vetting_version()} answers the protocol interrupt as 'ignored' (was 'refused'). "
                                                                       "The adapter still interrupts by signal; changing that is a decision, not an automatic switch." ]
    run( go() )


def test_interrupt_4_a_forced_second_run_reads_its_own_earlier_answer_before_it_is_replaced( tmp_path, monkeypatch ):
    """The same version's earlier entry counts, so a changed answer of a forced rerun is told."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "IGNORED" } )
        seed_entry( trialled, vetting_version(), "2026-12-01T10:00:00-05:00", "refused" )
        gate = asyncio.ensure_future( trialled.watch_gate() )
        try:
            trialled.kit.host.start_forced_vetting( "agy", "fable-5.2-high" )
            await trialled.finish()
        finally: gate.cancel()
        capability = [ data for kind, data in trialled.kit.records if kind == "vetting.capability" ]
        assert [ data[ "previous" ] for data in capability ] == [ "refused" ] and len( trialled.kit.cards ) == 1
        assert trialled.read_entry()[ "protocol_interrupt" ] == "ignored"
    run( go() )
