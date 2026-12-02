"""
Quota-2, Quota-3 and Quota-7 on a fake `agy` (sign-in and quota spec, Sections 3 to 5 and 9, and its amendments of
2026-11-23): the meter read at the kernel's interval, a sign-in lapse recorded and carried to the human, the credit switches
turned off at the start. The same three on the test VM run behind the `testvm` marker (tests/test_testvm.py).
"""
import json
import os
import stat

import pytest

from uhw_kernel.engine_account import EngineAccount, check_admission
from uhw_kernel.engine_account_host import ( METER_COMMAND, MODELS_COMMAND, RETRY_AFTER_SECONDS, TOKEN_FILE, TOKEN_FOLDER,
                                              AccountMonitor, apply_overage_setting, fix_token_modes, is_usage_answer,
                                              read_usage_meter )
from uhw_kernel.tests.test_engine_account import MODELS_TODAY, build_policy, usage_today


class FakeAgy:
    """A scripted `agy`: each call of the meter answers the next outcome ( reply or None for a failed run )."""

    def __init__( self, outcomes ):
        self.outcomes, self.calls = list( outcomes ), []

    def __call__( self, command, timeout_seconds ):
        self.calls.append( ( tuple( command ), timeout_seconds ) )
        if tuple( command ) == METER_COMMAND:
            outcome = self.outcomes.pop( 0 ) if len( self.outcomes ) > 1 else self.outcomes[ 0 ]
            return ( 0, json.dumps( outcome ) ) if outcome is not None else ( 1, "" )
        if tuple( command ) == MODELS_COMMAND: return 0, MODELS_TODAY
        raise AssertionError( f"unexpected command {command}" )


class Sink:
    def __init__( self ):
        self.records, self.cards, self.sleeps = [], [], []

    def write_record( self, kind, data ): self.records.append( ( kind, data ) )
    def post_card( self, card ):          self.cards.append( card )
    def sleep( self, seconds ):           self.sleeps.append( seconds )


def build_monitor( outcomes, sink, clock, remind_hours=6 ):
    """Ensures: a monitor on a fake agy with the given scripted outcomes and a clock the test moves."""
    return AccountMonitor( EngineAccount(), 300, remind_hours, "lupin-host-test", "tester", sink.write_record, sink.post_card,
                           run=FakeAgy( outcomes ), clock=lambda: clock[ 0 ], sleep=sink.sleep )


def test_quota_3_each_meter_read_is_one_record_for_each_bucket_and_the_account_matches_the_meter():
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ usage_today( third_party_models=0.40 ) ], sink, clock )
    assert monitor.poll() is True
    meters = [ data for kind, data in sink.records if kind == "engine.meter" ]
    assert len( meters ) == 6 and all( set( data ) == { "pool", "window", "remaining_fraction", "reset_time", "read_seconds" } for data in meters )
    assert { data[ "pool" ]: data[ "remaining_fraction" ] for data in meters }[ "third_party_models" ] == 0.40
    assert monitor.account.find_pool( "opus-5.5-high" ) == "third_party_models"            # every manifest model is placed in a pool
    status = monitor.build_status( "never" )
    assert status[ "login" ] == "ok" and status[ "overage" ] == "never" and len( status[ "buckets" ] ) == 6
    assert [ kind for kind, _ in sink.records if kind == "engine.login" ] == [ "engine.login" ]


def test_the_first_good_read_reports_the_login_once_and_a_second_read_reports_it_no_more():
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ usage_today() ], sink, clock )
    monitor.poll(); monitor.poll()
    assert [ data for kind, data in sink.records if kind == "engine.login" ] == [ { "state": "ok", "store": "file", "held_personas": [] } ]


def test_quota_2_a_failed_read_is_retried_once_after_five_seconds_and_then_the_lapse_is_recorded_and_carried():
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ None ], sink, clock )
    assert monitor.poll() is False
    assert sink.sleeps == [ RETRY_AFTER_SECONDS ]
    assert monitor.account.login == "lapsed"
    assert [ data for kind, data in sink.records if kind == "engine.login" ] == [ { "state": "lapsed", "store": "file", "held_personas": [] } ]
    assert sink.cards == [ { "message": "AGY's sign-in on lupin-host-test has lapsed; run GEMINI_FORCE_FILE_STORAGE=true agy as tester and sign in.",
                             "priority": "urgent", "type": "alert" } ]
    refusal = check_admission( monitor.account, build_policy(), "opus-5.5-high", now=1000.0 )
    assert ( refusal[ "check" ], refusal[ "reason" ] ) == ( "engine_login", "login_lapsed" )                 # a spawn and a wake alike
    assert check_admission( monitor.account, build_policy(), "opus-5.5-high", now=1000.0, is_wake=True )[ "check" ] == "engine_login"


def test_quota_2_a_read_that_fails_once_and_then_answers_is_no_lapse():
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ None, usage_today() ], sink, clock )
    assert monitor.poll() is True and monitor.account.login == "ok" and sink.cards == []


def test_quota_2_the_card_is_repeated_at_most_once_for_each_remind_interval_and_a_good_read_lifts_the_hold():
    sink, clock = Sink(), [ 0.0 ]
    outcomes    = [ None, None, None, None, None, None, usage_today() ]
    monitor     = build_monitor( [ None ], sink, clock, remind_hours=6 )
    for moment in ( 0.0, 300.0, 3600.0, 6 * 3600 - 1, 6 * 3600, 6 * 3600 + 300 ):
        clock[ 0 ] = moment
        monitor.poll()
    assert len( sink.cards ) == 2                                                          # at 0 and at six hours
    assert len( [ 1 for kind, _ in sink.records if kind == "engine.login" ] ) == 1          # the state changed once
    monitor.run = FakeAgy( [ usage_today() ] )
    clock[ 0 ] += 300
    assert monitor.poll() is True
    assert [ data[ "state" ] for kind, data in sink.records if kind == "engine.login" ] == [ "lapsed", "ok" ]
    assert monitor.last_card_at is None


def test_a_reply_that_is_not_a_usage_answer_counts_as_a_failed_read():
    assert is_usage_answer( usage_today() ) and not is_usage_answer( { "command": { "name": "help" } } ) and not is_usage_answer( None )
    assert not is_usage_answer( [ ] ) and not is_usage_answer( { "command": "usage" } )
    sink, clock = Sink(), [ 1.0 ]
    assert build_monitor( [ { "command": { "name": "help" } } ], sink, clock ).poll() is False


def test_the_meter_is_read_inside_its_own_time_limit_and_the_models_only_after_a_usage_answer():
    agy = FakeAgy( [ usage_today() ] )
    read = read_usage_meter( agy, clock=iter( [ 10.0, 12.5 ] ).__next__ )
    assert read.exit_code == 0 and read.read_seconds == 2.5 and read.model_list_text == MODELS_TODAY
    assert [ call for call in agy.calls ] == [ ( METER_COMMAND, 60 ), ( MODELS_COMMAND, 60 ) ]
    failed = FakeAgy( [ None ] )
    assert read_usage_meter( failed ).model_list_text == "" and [ call[ 0 ] for call in failed.calls ] == [ METER_COMMAND ]


def make_home( tmp_path, token_mode=0o644, folder_mode=0o755, settings=None, shared=None ):
    """Ensures: a home folder holding the engine's token file and settings (and the shared config when given)."""
    home   = tmp_path / "home"
    folder = home / TOKEN_FOLDER
    folder.mkdir( parents=True )
    ( home / TOKEN_FILE ).write_text( "token" )
    os.chmod( home / TOKEN_FILE, token_mode )
    ( folder / "settings.json" ).write_text( json.dumps( settings if settings is not None else { "model": "x" } ) )
    if shared is not None:
        ( home / ".gemini/config" ).mkdir( parents=True )
        ( home / ".gemini/config/config.json" ).write_text( json.dumps( shared ) )
    os.chmod( folder, folder_mode )
    return home


def test_the_token_file_and_its_folder_are_tightened_and_each_change_is_recorded(tmp_path):
    home, sink = make_home( tmp_path ), Sink()
    fix_token_modes( str( home ), sink.write_record )
    assert stat.S_IMODE( os.stat( home / TOKEN_FILE ).st_mode ) == 0o600
    assert stat.S_IMODE( os.stat( home / TOKEN_FOLDER ).st_mode ) == 0o700
    assert sink.records == [ ( "engine.login.mode_fixed", { "path": str( home / TOKEN_FOLDER ), "from": "755", "to": "700" } ),
                             ( "engine.login.mode_fixed", { "path": str( home / TOKEN_FILE ), "from": "644", "to": "600" } ) ]
    sink.records.clear()
    fix_token_modes( str( home ), sink.write_record )
    assert sink.records == []                                                              # already tight: nothing touched


def test_a_tighter_mode_than_asked_is_left_alone_and_a_missing_file_is_skipped(tmp_path):
    home, sink = make_home( tmp_path, token_mode=0o400, folder_mode=0o500 ), Sink()
    fix_token_modes( str( home ), sink.write_record )
    assert sink.records == [] and stat.S_IMODE( os.stat( home / TOKEN_FILE ).st_mode ) == 0o400
    fix_token_modes( str( tmp_path / "nowhere" ), sink.write_record )


@pytest.mark.parametrize( "overage, start, wanted", [ ( "never", True, False ), ( "never", None, False ), ( "allow", False, True ) ] )
def test_quota_7_the_credit_switches_match_the_overage_setting_and_the_record_says_what_was_found( tmp_path, overage, start, wanted ):
    settings = { "model": "x", **( {} if start is None else { "useG1Credits": start, "useAiCredits": start } ) }
    home, sink = make_home( tmp_path, settings=settings ), Sink()
    apply_overage_setting( str( home ), overage, sink.write_record )
    written = json.loads( ( home / TOKEN_FOLDER / "settings.json" ).read_text() )
    assert ( written[ "useG1Credits" ], written[ "useAiCredits" ], written[ "model" ] ) == ( wanted, wanted, "x" )
    assert sink.records == [ ( "engine.overage", { "found": { "useG1Credits": start, "useAiCredits": start }, "set": { "useG1Credits": wanted, "useAiCredits": wanted } } ) ]


def test_quota_7_a_file_that_already_matches_is_not_rewritten_and_writes_no_record(tmp_path):
    home, sink = make_home( tmp_path, settings={ "useG1Credits": False, "useAiCredits": False } ), Sink()
    before = os.stat( home / TOKEN_FOLDER / "settings.json" ).st_mtime_ns
    apply_overage_setting( str( home ), "never", sink.write_record )
    assert sink.records == [] and os.stat( home / TOKEN_FOLDER / "settings.json" ).st_mtime_ns == before


def test_quota_7_the_shared_config_is_written_only_when_it_holds_a_switch(tmp_path):
    home, sink = make_home( tmp_path, shared={ "useAiCredits": True, "other": 1 } ), Sink()
    apply_overage_setting( str( home ), "never", sink.write_record )
    shared = json.loads( ( home / ".gemini/config/config.json" ).read_text() )
    assert ( shared[ "useG1Credits" ], shared[ "useAiCredits" ], shared[ "other" ] ) == ( False, False, 1 )
    assert len( sink.records ) == 2
    quiet_home = make_home( tmp_path / "second", shared={ "other": 1 } )
    apply_overage_setting( str( quiet_home ), "never", Sink().write_record )
    assert json.loads( ( quiet_home / ".gemini/config/config.json" ).read_text() ) == { "other": 1 }


def test_an_overage_word_that_is_neither_is_refused(tmp_path):
    with pytest.raises( ValueError ):
        apply_overage_setting( str( make_home( tmp_path ) ), "sometimes", Sink().write_record )


def test_the_meter_task_polls_at_its_interval_keeps_the_switches_and_outlives_a_failed_read( tmp_path ):
    import asyncio
    from uhw_kernel.engine_account_host import run_meter_loop

    home, sink, polls = make_home( tmp_path, settings={ "useG1Credits": False, "useAiCredits": False } ), Sink(), []
    monitor           = build_monitor( [ usage_today() ], sink, [ 1.0 ] )
    monitor.meter_seconds = 0.01
    original          = monitor.poll

    def poll():
        polls.append( 1 )
        if len( polls ) == 2: raise RuntimeError( "one bad read" )
        if len( polls ) == 3:                                                            # the switch turns itself back on between reads
            ( home / TOKEN_FOLDER / "settings.json" ).write_text( json.dumps( { "useG1Credits": True, "useAiCredits": False } ) )
        return original()

    monitor.poll = poll

    async def drive():
        stop = asyncio.Event()
        task = asyncio.create_task( run_meter_loop( monitor, lambda: "never", str( home ), sink.write_record, stop ) )
        while len( polls ) < 5: await asyncio.sleep( 0.01 )
        stop.set()
        await task

    asyncio.run( asyncio.wait_for( drive(), timeout=10 ) )
    assert len( polls ) >= 5
    assert json.loads( ( home / TOKEN_FOLDER / "settings.json" ).read_text() ) == { "useG1Credits": False, "useAiCredits": False }
    assert [ kind for kind, _ in sink.records if kind == "engine.overage" ] == [ "engine.overage" ]     # written again, once, with its record
