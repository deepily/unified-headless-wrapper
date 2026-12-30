"""
Tests host-side engine account monitoring and credit switches using a fake agy.

Covers meter polling at the kernel's interval, recording and alerting on sign-in lapses, and setting credit switches. The same checks run on the test VM behind the `testvm` marker in `tests/test_testvm.py`.
"""
import json
import os
import stat
import subprocess

import pytest

from uhw_kernel import engine_account_host
from uhw_kernel.engine_account import EngineAccount, check_admission
from uhw_kernel.engine_account_host import ( METER_COMMAND, MODELS_COMMAND, RETRY_AFTER_SECONDS, TOKEN_FILE, TOKEN_FOLDER,
                                              AccountMonitor, apply_overage_setting, fix_token_modes, is_usage_answer,
                                              read_usage_meter )
from uhw_kernel.tests.test_engine_account import MODELS_TODAY, build_policy, usage_today


class FakeAgy:
    """
    Scripted `agy` stub that returns queued outcomes for meter calls.

    Each meter call returns the next outcome as a reply, or fails when the outcome is None.
    """

    def __init__( self, outcomes ):
        """
        Store the queued outcomes and initialize an empty call log.

        Requires:
            - `outcomes` is an iterable.

        Ensures:
            - `self.outcomes` is a list copied from `outcomes`.
            - `self.calls` is an empty list.

        Raises:
            - nothing
        """
        self.outcomes, self.calls = list( outcomes ), []

    def __call__( self, command, timeout_seconds ):
        """
        Record a command invocation and return the next scripted response.

        Requires:
            - `self.outcomes` is non-empty when `command` matches `METER_COMMAND`.

        Ensures:
            - Appends `(tuple(command), timeout_seconds)` to `self.calls`.
            - Pops the next outcome from `self.outcomes` for `METER_COMMAND`, keeping the last one for later calls.
            - Returns `(0, json.dumps(outcome))` when the outcome is not None, or `(1, "")` when it is None.
            - Returns `(0, MODELS_TODAY)` when `command` matches `MODELS_COMMAND`.

        Raises:
            - `AssertionError` when `command` matches neither `METER_COMMAND` nor `MODELS_COMMAND`.
        """
        self.calls.append( ( tuple( command ), timeout_seconds ) )
        if tuple( command ) == METER_COMMAND:
            outcome = self.outcomes.pop( 0 ) if len( self.outcomes ) > 1 else self.outcomes[ 0 ]
            return ( 0, json.dumps( outcome ) ) if outcome is not None else ( 1, "" )
        if tuple( command ) == MODELS_COMMAND: return 0, MODELS_TODAY
        raise AssertionError( f"unexpected command {command}" )


class Sink:
    """
    Test double that records written records, posted cards, and sleep durations in memory.

    Stores calls as `(kind, data)` tuples in `records`, cards in `cards`, and durations in `sleeps`.
    """
    def __init__( self ):
        """
        Initialize empty lists for records, cards, and sleeps.

        Ensures:
            - `self.records`, `self.cards`, and `self.sleeps` are initialized as empty lists.

        Raises:
            - nothing
        """
        self.records, self.cards, self.sleeps = [], [], []

    def write_record( self, kind, data ):
        """
        Append a record tuple to self.records.

        Ensures:
            - A (kind, data) tuple is appended to self.records.

        Raises:
            - nothing
        """
        self.records.append( ( kind, data ) )
    def post_card( self, card ):
        """
        Append a posted card to the recorded cards list.

        Ensures:
            - `card` is appended to `self.cards`.

        Raises:
            - nothing
        """
        self.cards.append( card )
    def sleep( self, seconds ):
        """
        Record a requested sleep duration without blocking.

        Ensures:
            - Appends `seconds` to `self.sleeps`.

        Raises:
            - nothing
        """
        self.sleeps.append( seconds )


def build_monitor( outcomes, sink, clock, remind_hours=6 ):
    """
    Build an AccountMonitor wired to FakeAgy and a test-controlled clock.

    Ensures:
        - returns an AccountMonitor with scripted FakeAgy outcomes, sink callbacks, and a clock read from clock[0].

    Raises:
        - nothing
    """
    return AccountMonitor( EngineAccount(), 300, remind_hours, "lupin-host-test", "tester", sink.write_record, sink.post_card,
                           run=FakeAgy( outcomes ), clock=lambda: clock[ 0 ], sleep=sink.sleep )


def test_quota_3_each_meter_read_is_one_record_for_each_bucket_and_the_account_matches_the_meter():
    """
    Verify that a meter poll emits six bucket records and matches account status.

    Polls a monitor with one usage snapshot and inspects the emitted meter and login records. Checks that the account maps models to pools and reports six buckets in status.

    Ensures:
        - Six `engine.meter` records are emitted with all required fields.
        - The `third_party_models` pool reports the expected remaining fraction and model mapping.
        - Status reports `ok` login, `never` overage, and six buckets alongside one `engine.login` record.

    Raises:
        - AssertionError when any meter record, pool mapping, login record, or status check fails.
    """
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
    """
    Verify that polling twice emits the engine.login record only once.

    Ensures:
        - Two polls after a good read record one ok file-store engine.login event with no held personas.

    Raises:
        - AssertionError when the recorded engine.login events differ from the single expected payload.
    """
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ usage_today() ], sink, clock )
    monitor.poll(); monitor.poll()
    assert [ data for kind, data in sink.records if kind == "engine.login" ] == [ { "state": "ok", "store": "file", "held_personas": [] } ]


def test_quota_2_a_failed_read_is_retried_once_after_five_seconds_and_then_the_lapse_is_recorded_and_carried():
    """
    Verify that a failed read retries once, records a login lapse, and blocks admission.

    Ensures:
        - The poll returns False after one retry delay.
        - The account login state becomes "lapsed" and an "engine.login" record is emitted.
        - An urgent alert card is recorded in the sink.
        - Spawn admission is refused with "engine_login" and "login_lapsed", and wake admission fails the "engine_login" check.

    Raises:
        - AssertionError when any assertion fails.
    """
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ None ], sink, clock )
    assert monitor.poll() is False
    assert sink.sleeps == [ RETRY_AFTER_SECONDS ]
    assert monitor.account.login == "lapsed"
    assert [ data for kind, data in sink.records if kind == "engine.login" ] == [ { "state": "lapsed", "store": "file", "held_personas": [] } ]
    assert sink.cards == [ { "message": "AGY's sign-in on lupin-host-test has lapsed; run GEMINI_FORCE_FILE_STORAGE=true AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1 agy as tester and sign in.",
                             "priority": "urgent", "type": "alert" } ]
    refusal = check_admission( monitor.account, build_policy(), "opus-5.5-high", now=1000.0 )
    assert ( refusal[ "check" ], refusal[ "reason" ] ) == ( "engine_login", "login_lapsed" )                 # a spawn and a wake alike
    assert check_admission( monitor.account, build_policy(), "opus-5.5-high", now=1000.0, is_wake=True )[ "check" ] == "engine_login"


def test_quota_2_a_read_that_fails_once_and_then_answers_is_no_lapse():
    """
    Verify that a failed read followed by valid usage does not trigger a login lapse.

    Ensures:
        - Polling returns True when the second read returns usage data.
        - Account login stays ok and no cards are emitted to the sink.

    Raises:
        - AssertionError when polling fails, login changes, or a card is emitted.
    """
    sink, clock = Sink(), [ 1000.0 ]
    monitor     = build_monitor( [ None, usage_today() ], sink, clock )
    assert monitor.poll() is True and monitor.account.login == "ok" and sink.cards == []


def test_quota_2_the_card_is_repeated_at_most_once_for_each_remind_interval_and_a_good_read_lifts_the_hold():
    """
    Verify reminder cards repeat once per interval and a good poll clears the hold.

    Ensures:
        - Repeated failed polls emit one card at 0s and one at six hours.
        - The `engine.login` event records `lapsed` once across the failed polls.
        - A subsequent successful poll returns True, records `ok`, and resets `last_card_at` to None.

    Raises:
        - AssertionError when card counts, login state records, poll result, or `last_card_at` differ.
    """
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
    """
    Verify that non-usage replies fail validation and cause monitor polling to return False.

    Ensures:
        - is_usage_answer accepts a valid usage reply and rejects help replies, None, lists, and malformed commands.
        - Polling a monitor that receives a non-usage reply returns False.

    Raises:
        - AssertionError when any assertion fails.
    """
    assert is_usage_answer( usage_today() ) and not is_usage_answer( { "command": { "name": "help" } } ) and not is_usage_answer( None )
    assert not is_usage_answer( [ ] ) and not is_usage_answer( { "command": "usage" } )
    sink, clock = Sink(), [ 1.0 ]
    assert build_monitor( [ { "command": { "name": "help" } } ], sink, clock ).poll() is False


def test_the_meter_is_read_inside_its_own_time_limit_and_the_models_only_after_a_usage_answer():
    """
    Verify usage meter timing, 60-second command limits, and conditional model listing.

    Ensures:
        - A successful meter read records elapsed clock seconds and runs both commands with 60-second limits.
        - A failed meter read returns empty model text and skips the models command.

    Raises:
        - AssertionError when read_usage_meter violates timing, timeout, or command ordering expectations.
    """
    agy = FakeAgy( [ usage_today() ] )
    read = read_usage_meter( agy, clock=iter( [ 10.0, 12.5 ] ).__next__ )
    assert read.exit_code == 0 and read.read_seconds == 2.5 and read.model_list_text == MODELS_TODAY
    assert [ call for call in agy.calls ] == [ ( METER_COMMAND, 60 ), ( MODELS_COMMAND, 60 ) ]
    failed = FakeAgy( [ None ] )
    assert read_usage_meter( failed ).model_list_text == "" and [ call[ 0 ] for call in failed.calls ] == [ METER_COMMAND ]


def make_home( tmp_path, token_mode=0o644, folder_mode=0o755, settings=None, shared=None ):
    """
    Create a temporary home directory populated with the engine token and settings.

    Ensures:
        - Returns a home directory containing the token file and settings JSON with the requested permissions.
        - Writes the shared config file when `shared` is provided.

    Raises:
        - nothing
    """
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
    """
    Verify fix_token_modes tightens token permissions and records each mode change.

    Requires:
        - tmp_path is a writable temporary directory provided by pytest.

    Ensures:
        - The token file mode is tightened to 0o600 and its folder mode to 0o700.
        - Each mode change emits an engine.login.mode_fixed record with old and new modes.
        - A second call to fix_token_modes emits no records when modes are already tight.

    Raises:
        - AssertionError when any permission or recorded event check fails.
    """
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
    """
    Verify that tighter file modes stay unchanged and missing paths are skipped.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - fix_token_modes leaves a 0o400 token file unchanged and emits no records.
        - fix_token_modes completes without error when given a missing directory.

    Raises:
        - AssertionError when the token file mode changes or any record is written.
    """
    home, sink = make_home( tmp_path, token_mode=0o400, folder_mode=0o500 ), Sink()
    fix_token_modes( str( home ), sink.write_record )
    assert sink.records == [] and stat.S_IMODE( os.stat( home / TOKEN_FILE ).st_mode ) == 0o400
    fix_token_modes( str( tmp_path / "nowhere" ), sink.write_record )


@pytest.mark.parametrize( "overage, start, wanted", [ ( "never", True, False ), ( "never", None, False ), ( "allow", False, True ) ] )
def test_quota_7_the_credit_switches_match_the_overage_setting_and_the_record_says_what_was_found( tmp_path, overage, start, wanted ):
    """
    Verify apply_overage_setting updates credit switches and logs found and set values.

    Requires:
        - `tmp_path` is a writable temporary directory.
        - `overage`, `start`, and `wanted` form a valid parametrized case.

    Ensures:
        - `useG1Credits` and `useAiCredits` in `settings.json` match `wanted`.
        - Existing unrelated keys such as `model` remain unchanged in `settings.json`.
        - One `engine.overage` record reports the initial `found` and updated `set` switch values.

    Raises:
        - `AssertionError` when the written settings or emitted record do not match expectations.
    """
    settings = { "model": "x", **( {} if start is None else { "useG1Credits": start, "useAiCredits": start } ) }
    home, sink = make_home( tmp_path, settings=settings ), Sink()
    apply_overage_setting( str( home ), overage, sink.write_record )
    written = json.loads( ( home / TOKEN_FOLDER / "settings.json" ).read_text() )
    assert ( written[ "useG1Credits" ], written[ "useAiCredits" ], written[ "model" ] ) == ( wanted, wanted, "x" )
    assert sink.records == [ ( "engine.overage", { "found": { "useG1Credits": start, "useAiCredits": start }, "set": { "useG1Credits": wanted, "useAiCredits": wanted } } ) ]


def test_quota_7_a_file_that_already_matches_is_not_rewritten_and_writes_no_record(tmp_path):
    """
    Verify apply_overage_setting leaves matching settings untouched and emits no record.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - settings.json modification time is unchanged when its flags already match "never".
        - No record is written to the sink.

    Raises:
        - AssertionError when settings.json is rewritten or a record is emitted.
    """
    home, sink = make_home( tmp_path, settings={ "useG1Credits": False, "useAiCredits": False } ), Sink()
    before = os.stat( home / TOKEN_FOLDER / "settings.json" ).st_mtime_ns
    apply_overage_setting( str( home ), "never", sink.write_record )
    assert sink.records == [] and os.stat( home / TOKEN_FOLDER / "settings.json" ).st_mtime_ns == before


def test_quota_7_the_shared_config_is_written_only_when_it_holds_a_switch(tmp_path):
    """
    Verify apply_overage_setting updates the shared config only when it holds a switch.

    Requires:
        - tmp_path is a writable temporary directory.

    Ensures:
        - Shared config with useAiCredits has useG1Credits and useAiCredits set to False while other keys stay intact.
        - Two records are written to the sink when the shared config is updated.
        - Shared config without credit switches remains unchanged.

    Raises:
        - AssertionError when any overage setting or record count check fails.
    """
    home, sink = make_home( tmp_path, shared={ "useAiCredits": True, "other": 1 } ), Sink()
    apply_overage_setting( str( home ), "never", sink.write_record )
    shared = json.loads( ( home / ".gemini/config/config.json" ).read_text() )
    assert ( shared[ "useG1Credits" ], shared[ "useAiCredits" ], shared[ "other" ] ) == ( False, False, 1 )
    assert len( sink.records ) == 2
    quiet_home = make_home( tmp_path / "second", shared={ "other": 1 } )
    apply_overage_setting( str( quiet_home ), "never", Sink().write_record )
    assert json.loads( ( quiet_home / ".gemini/config/config.json" ).read_text() ) == { "other": 1 }


def test_an_overage_word_that_is_neither_is_refused(tmp_path):
    """
    Verify apply_overage_setting rejects an invalid overage setting word.

    Requires:
        - tmp_path is a writable pytest temporary directory.

    Ensures:
        - apply_overage_setting raises ValueError for the word "sometimes".

    Raises:
        - nothing
    """
    with pytest.raises( ValueError ):
        apply_overage_setting( str( make_home( tmp_path ) ), "sometimes", Sink().write_record )


def test_the_meter_task_polls_at_its_interval_keeps_the_switches_and_outlives_a_failed_read( tmp_path ):
    """
    Verify `run_meter_loop` keeps polling after a failed read and re-enforces settings.

    Injects a runtime error on the second poll and re-enables `useG1Credits` on the third.

    Requires:
        - `tmp_path` is a writable temporary directory.

    Ensures:
        - The loop completes at least five polls before stopping.
        - Both credit switches in `settings.json` are restored to false.
        - Exactly one `engine.overage` record is written to the sink.

    Raises:
        - nothing
    """
    import asyncio
    from uhw_kernel.engine_account_host import run_meter_loop

    home, sink, polls = make_home( tmp_path, settings={ "useG1Credits": False, "useAiCredits": False } ), Sink(), []
    monitor           = build_monitor( [ usage_today() ], sink, [ 1.0 ] )
    monitor.meter_seconds = 0.01
    original          = monitor.poll

    def poll():
        """
        Simulate a transient read failure and a settings flip before calling original.

        Ensures:
            - Appends a marker to polls on every call.
            - Rewrites settings.json with useG1Credits enabled on the third call.
            - Returns the result of original().

        Raises:
            - RuntimeError on the second call to simulate a failed read.
        """
        polls.append( 1 )
        if len( polls ) == 2: raise RuntimeError( "one bad read" )
        if len( polls ) == 3:                                                            # the switch turns itself back on between reads
            ( home / TOKEN_FOLDER / "settings.json" ).write_text( json.dumps( { "useG1Credits": True, "useAiCredits": False } ) )
        return original()

    monitor.poll = poll

    async def drive():
        """
        Run the meter loop until five polls complete, then stop it.

        Ensures:
            - `polls` contains at least five entries when this coroutine returns.
            - The background `run_meter_loop` task has exited after `stop` is set.

        Raises:
            - nothing
        """
        stop = asyncio.Event()
        task = asyncio.create_task( run_meter_loop( monitor, lambda: "never", str( home ), sink.write_record, stop ) )
        while len( polls ) < 5: await asyncio.sleep( 0.01 )
        stop.set()
        await task

    asyncio.run( asyncio.wait_for( drive(), timeout=10 ) )
    assert len( polls ) >= 5
    assert json.loads( ( home / TOKEN_FOLDER / "settings.json" ).read_text() ) == { "useG1Credits": False, "useAiCredits": False }
    assert [ kind for kind, _ in sink.records if kind == "engine.overage" ] == [ "engine.overage" ]     # written again, once, with its record


def test_the_usage_reads_environment_holds_both_file_storage_variables( monkeypatch ):
    """
    Verify `run_process` gives its process both file-storage variables over the kernel's.

    Ensures:
        - the environment passed to the process holds both, though the kernel's own environment says otherwise or nothing

    Raises:
        - AssertionError when either is absent or differs
    """
    seen = {}

    def record_run_environment( command, **keywords ):
        """
        Stand in for `subprocess.run`: keep the environment given and report success.

        Requires:
            - keywords holds `env`, the mapping the process would be given

        Ensures:
            - `seen` holds that environment, and a completed process with exit code 0 and no output is returned

        Raises:
            - KeyError when no `env` is given
        """
        seen.update( keywords[ "env" ] )
        return subprocess.CompletedProcess( command, 0, "" )

    monkeypatch.setattr( subprocess, "run", record_run_environment )
    monkeypatch.setenv( "GEMINI_FORCE_FILE_STORAGE", "false" )
    monkeypatch.delenv( "AGY_CLI_FORCE_FILE_TOKEN_STORAGE", raising=False )
    engine_account_host.run_process( METER_COMMAND, 1 )
    assert seen.get( "GEMINI_FORCE_FILE_STORAGE" ) == "true"
    assert seen.get( "AGY_CLI_FORCE_FILE_TOKEN_STORAGE" ) == "1"


def test_the_lapse_cards_command_follows_the_file_storage_environment( monkeypatch ):
    """
    Verify the lapse card's command is built from `FILE_STORAGE_ENVIRONMENT`.

    Ensures:
        - a changed dictionary changes the command, each variable as `NAME=value` in order, so the two cannot drift

    Raises:
        - AssertionError when the command does not follow the dictionary
    """
    monkeypatch.setattr( engine_account_host, "FILE_STORAGE_ENVIRONMENT", { "FIRST_MADE_UP": "a", "SECOND_MADE_UP": "b" } )
    monitor = build_monitor( [ None ], Sink(), [ 1000.0 ] )
    assert "run FIRST_MADE_UP=a SECOND_MADE_UP=b agy as tester" in monitor.build_lapse_card()[ "message" ]
