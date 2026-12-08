"""
Tests for engine_account.py covering engine sign-in and quota.
"""
import copy
import datetime
import unittest

from uhw_kernel import engine_account
from uhw_kernel.engine_account import *
from uhw_kernel.config.engine_account_settings import load_pool_names

def build_policy( **changes ):
    """
    Build a test QuotaPolicy with default values and optional overrides.

    Ensures:
        - returns a QuotaPolicy with the default test values updated by changes

    Raises:
        - nothing
    """
    values = { "spawn_floor": 0.15, "reserve": 0.25, "reserved_roles": ( "chief_of_staff", "manager" ), "reserve_mode": "observe",
               "sample_max_age": 900.0 }                    # the value of `kernel engine meter max age seconds`; no default in code (row 201 item 4)
    return QuotaPolicy( **{ **values, **changes } )

# The meter on the test VM, AGY 1.5.15, read 2026-11-23: the reply as printed, less each bucket's `description`,
# with every `remaining_fraction` set to 1.0 and every `reset_time` to one moment so that a test states what it changes.
USAGE_TODAY = {'status': 'SUCCESS',
 'num_turns': 0,
 'command': {'name': 'usage',
             'data': {'groups': [{'name': 'Gemini Pro Next',
                                  'description': 'Models within this group: Gemini Pro Next, Gemini Pro Orchestrator',
                                  'buckets': [{'id': 'gemini-next-v2',
                                               'name': 'Twenty Hour Limit Remaining',
                                               'window': '20h',
                                               'remaining_fraction': 1.0,
                                               'reset_time': '2026-11-24T14:08:09Z'}]},
                                 {'name': 'Gemini Flash Next',
                                  'description': 'Models within this group: Gemini Flash Next',
                                  'buckets': [{'id': 'gemini-flash-next',
                                               'name': 'Twenty Hour Limit Remaining',
                                               'window': '20h',
                                               'remaining_fraction': 1.0,
                                               'reset_time': '2026-11-24T14:08:09Z'}]},
                                 {'name': 'Gemini Teamfood Models',
                                  'description': 'Models within this group: Gemini 4 Neon (XHigh), Gemini 4 Neon (High), Gemini 4 Neon (Medium), Gemini 4 Neon (Low), Gemini 4 '
                                                 'Carbon (High), Gemini 4 Carbon (Medium), Gemini 4 Carbon (Low)',
                                  'buckets': [{'id': 'gemini-google-teamfood-wtu-v2',
                                               'name': 'Twenty Hour Limit Remaining',
                                               'window': '20h',
                                               'remaining_fraction': 1.0,
                                               'reset_time': '2026-11-24T14:08:09Z'}]},
                                 {'name': 'Gemini Flash',
                                  'description': 'Models within this group: Gemini 4 Hydrogen (XHigh), Gemini 4 Hydrogen (High), Gemini 4 Hydrogen (Medium)',
                                  'buckets': [{'id': 'gemini-2.5-flash',
                                               'name': 'Twenty Hour Limit Remaining',
                                               'window': '20h',
                                               'remaining_fraction': 1.0,
                                               'reset_time': '2026-11-24T14:08:09Z'}]},
                                 {'name': 'Gemini Flash Lite',
                                  'description': 'Models within this group: Gemini 3.5 Flash Lite',
                                  'buckets': [{'id': 'gemini-2.5-flash-lite',
                                               'name': 'Twenty Hour Limit Remaining',
                                               'window': '20h',
                                               'remaining_fraction': 1.0,
                                               'reset_time': '2026-11-24T14:08:09Z'}]},
                                 {'name': 'Third-Party Models',
                                  'description': 'Models within this group: Claude Fable 5.2 (Max), Claude Fable 5.2 (XHigh), Claude Fable 5.2 (High), Claude Fable 5.2 (Medium), '
                                                 'Claude Fable 5.2 (Low), Claude Fable 5.1 (Max), Claude Fable 5.1 (High), Claude Fable 5.1 (Medium), Claude Fable 5.1 (Low), '
                                                 'Claude Opus 5.5 (Max), Claude Opus 5.5 (High), Claude Opus 5.5 (Medium), Claude Opus 5.5 (Low)',
                                  'buckets': [{'id': '3p-wtu-daily',
                                               'name': 'Twenty Hour Limit Remaining',
                                               'window': '20h',
                                               'remaining_fraction': 1.0,
                                               'reset_time': '2026-11-24T14:08:09Z'}]}]}}}

# `agy models` on the same host, the same day.
MODELS_TODAY = """auto	Gemini Pro Next
gemini-flash-next	Gemini Flash Next
gemini-pro-coordinator	Gemini Pro Orchestrator
gemini-4-neon-xhigh	Gemini 4 Neon (XHigh)
gemini-4-neon-high	Gemini 4 Neon (High)
gemini-4-neon-medium	Gemini 4 Neon (Medium)
gemini-4-neon-low	Gemini 4 Neon (Low)
gemini-4-carbon-high	Gemini 4 Carbon (High)
gemini-4-carbon-medium	Gemini 4 Carbon (Medium)
gemini-4-carbon-low	Gemini 4 Carbon (Low)
hydrogen-l-tf-xhigh	Gemini 4 Hydrogen (XHigh)
hydrogen-l-tf-high	Gemini 4 Hydrogen (High)
hydrogen-l-tf-medium	Gemini 4 Hydrogen (Medium)
gemini-3.5-flash-lite	Gemini 3.5 Flash Lite
fable-5.2-max	Claude Fable 5.2 (Max)
fable-5.2-xhigh	Claude Fable 5.2 (XHigh)
fable-5.2-high	Claude Fable 5.2 (High)
fable-5.2-medium	Claude Fable 5.2 (Medium)
fable-5.2-low	Claude Fable 5.2 (Low)
fable-5.1-max	Claude Fable 5.1 (Max)
fable-5.1-high	Claude Fable 5.1 (High)
fable-5.1-medium	Claude Fable 5.1 (Medium)
fable-5.1-low	Claude Fable 5.1 (Low)
opus-5.5-max	Claude Opus 5.5 (Max)
opus-5.5-high	Claude Opus 5.5 (High)
opus-5.5-medium	Claude Opus 5.5 (Medium)
opus-5.5-low	Claude Opus 5.5 (Low)"""

# The shape the version of 2026-11-11 was written to (the public record of AGY 1.4.7): two clocks, other names, no list of models.
USAGE_OLDER = { "num_turns": 0, "command": { "name": "usage", "data": { "groups": [
    { "name": "Gemini Models", "buckets": [
        { "id": "gemini-weekly", "window": "weekly", "remaining_fraction": 0.917, "reset_time": "2026-10-31T15:04:28Z" },
        { "id": "gemini-5h",     "window": "5h",     "remaining_fraction": 0.714, "reset_time": "2026-10-26T00:56:59Z" } ] },
    { "name": "Claude and GPT models", "buckets": [
        { "id": "3p-weekly", "window": "weekly", "remaining_fraction": 0.40, "reset_time": None },
        { "id": "3p-5h",     "window": "5h",     "remaining_fraction": 0.10, "reset_time": None } ] },
    { "name": "Something New", "buckets": [ { "id": "x", "window": "monthly", "remaining_fraction": 1.0 } ] } ] } } }

QUOTA = "API error (attempt 3): RESOURCE_EXHAUSTED (code 429): Individual quota reached. Contact your administrator to enable overages. Resets in 148h49m28s."
BARE  = "RESOURCE_EXHAUSTED (code 429): Resource has been exhausted (e.g. check quota)."

MONDAY_AFTERNOON = datetime.datetime( 2026, 11, 23, 14, 0 )
TUESDAY_MORNING  = datetime.datetime( 2026, 11, 24, 9, 8 )

def usage_today( **fractions ):
    """
    Build today's usage reply with overridden remaining fractions for named pools.

    Ensures:
        - returns a deep copy of today's reply with each named pool's remaining fraction updated, for example `third_party_models=0.10`

    Raises:
        - nothing
    """
    reply = copy.deepcopy( USAGE_TODAY )
    for group in reply[ "command" ][ "data" ][ "groups" ]:
        if get_pool_key( group[ "name" ] ) in fractions: group[ "buckets" ][ 0 ][ "remaining_fraction" ] = fractions[ get_pool_key( group[ "name" ] ) ]
    return reply

def account( now=1000.0, **fractions ):
    """
    Build an EngineAccount primed with a meter reading for the given usage fractions.

    Ensures:
        - Returns an EngineAccount with login set to "ok" and one recorded meter reading.

    Raises:
        - nothing
    """
    state = EngineAccount( login="ok" )
    state.read_meter( usage_today( **fractions ), MODELS_TODAY, now )
    return state

def older_account( now=1000.0 ):
    """
    Build a test EngineAccount populated with older usage data.

    Ensures:
        - Returns an EngineAccount with login set to ok, parsed older usage buckets, and group names.
        - Sets sampled_at to now and maps two test models to their respective pools.

    Raises:
        - nothing
    """
    state = EngineAccount( login="ok", buckets=parse_usage( USAGE_OLDER ), sampled_at=now, group_names=parse_group_names( USAGE_OLDER ) )
    state.pool_by_model = { "opus-5.5-high": "claude_and_gpt_models", "gemini-3.8-flash-high": "gemini_models" }
    return state

class TheMeterIsReadAsItComes( unittest.TestCase ):

    """
    Verify that usage replies are parsed into pool buckets directly from the meter output.

    Covers current and older usage payload shapes, non-usage replies, malformed buckets, and pool key normalization. Also confirms that retired lookup tables and helpers are absent from `engine_account`.
    """
    def test_every_group_the_meter_reports_today_is_a_pool( self ):
        """
        Verify parse_usage and parse_group_names map every reported group to a pool.

        Ensures:
            - parse_usage returns six buckets with the expected pool names and a 20h window.
            - parse_group_names maps the third_party_models pool to its display name.

        Raises:
            - AssertionError when any parsed count, pool name, window, or display name differs from expectations.
        """
        buckets = parse_usage( USAGE_TODAY )
        self.assertEqual( len( buckets ), 6 )
        self.assertEqual( [ bucket.pool for bucket in buckets ],
            [ "gemini_pro_next", "gemini_flash_next", "gemini_teamfood_models", "gemini_flash", "gemini_flash_lite", "third_party_models" ] )
        self.assertEqual( { bucket.window for bucket in buckets }, { "20h" } )
        self.assertEqual( parse_group_names( USAGE_TODAY )[ "third_party_models" ], "Third-Party Models" )

    def test_the_older_shape_is_read_by_the_same_code( self ):
        """
        Verify that the older usage payload parses and reports expected remaining fractions.

        Ensures:
            - Five buckets are parsed across the 5h, weekly, and monthly windows.
            - The older account returns 0.10 for claude_and_gpt_models in the 5h window.
            - The older account returns 1.0 for an unknown key in the monthly window.

        Raises:
            - AssertionError when any assertion fails.
        """
        buckets = parse_usage( USAGE_OLDER )
        self.assertEqual( len( buckets ), 5 )
        self.assertEqual( { bucket.window for bucket in buckets }, { "5h", "weekly", "monthly" } )
        self.assertEqual( older_account().get_remaining_fraction( "claude_and_gpt_models", "5h" ), 0.10 )
        self.assertEqual( older_account().get_remaining_fraction( "something_new", "monthly" ), 1.0 )

    def test_a_reply_that_is_not_a_usage_answer_holds_nothing( self ):
        """
        Verify that non-usage replies and None inputs produce empty parsed results.

        Ensures:
            - parse_usage returns an empty list for a non-usage command dict or None.
            - parse_group_models returns an empty dict for None.

        Raises:
            - nothing
        """
        self.assertEqual( parse_usage( { "command": { "name": "help" } } ), [] )
        self.assertEqual( parse_usage( None ), [] )
        self.assertEqual( parse_group_models( None ), {} )

    def test_a_clock_with_no_name_or_no_number_is_skipped( self ):
        """
        Verify parse_usage skips buckets with missing or invalid fields and unnamed groups.

        Ensures:
            - Buckets missing a window or numeric remaining_fraction are omitted.
            - Buckets with a blank window or boolean remaining_fraction are omitted.
            - Groups with an empty name are omitted, leaving only the valid bucket.

        Raises:
            - AssertionError when parse_usage does not return only the single valid bucket.
        """
        reply = { "command": { "name": "usage", "data": { "groups": [ { "name": "A", "buckets": [
            { "window": "20h" }, { "remaining_fraction": 0.5 }, { "window": "20h", "remaining_fraction": True }, { "window": " ", "remaining_fraction": 0.5 },
            { "window": "20h", "remaining_fraction": 0.5 } ] }, { "name": "", "buckets": [ { "window": "20h", "remaining_fraction": 0.5 } ] } ] } } }
        self.assertEqual( [ ( bucket.pool, bucket.window ) for bucket in parse_usage( reply ) ], [ ( "a", "20h" ) ] )

    def test_a_pool_key_is_the_meters_name_in_lower_case_with_underscores( self ):
        """
        Verify `get_pool_key` normalizes meter names to lowercase snake case.

        Ensures:
            - Surrounding whitespace is stripped, and internal hyphens and spaces become underscores in lowercase.

        Raises:
            - AssertionError when any normalized key does not match the expected value.
        """
        self.assertEqual( get_pool_key( "Third-Party Models" ), "third_party_models" )
        self.assertEqual( get_pool_key( "  Gemini Pro Next " ), "gemini_pro_next" )
        self.assertEqual( get_pool_key( "Claude and GPT models" ), "claude_and_gpt_models" )

    def test_the_tables_that_failed_are_gone( self ):
        """
        Verify that retired pool and window symbols are absent from engine_account.

        Ensures:
            - engine_account has none of the retired pool or window attributes.

        Raises:
            - AssertionError when any retired attribute is still present on engine_account.
        """
        for retired in ( "POOL_BY_GROUP_NAME", "WINDOW_NAMES", "pool_for_model" ):
            self.assertFalse( hasattr( engine_account, retired ), retired )

class AModelIsPlacedByTheEnginesTwoLists( unittest.TestCase ):

    """
    Verify how engine model and usage lists place models into quota pools.

    Covers list parsing, pool lookup, unplaced model admission, and unrecognized group descriptions.
    """
    def test_every_model_the_engine_lists_today_is_placed( self ):
        """
        Verify that all 27 models from the fixture are parsed and placed.

        Ensures:
            - Both the parsed model list and the placed models contain 27 entries.

        Raises:
            - AssertionError when either count differs from 27.
        """
        models = parse_model_list( MODELS_TODAY )
        placed = place_models( models, parse_group_models( USAGE_TODAY ) )
        self.assertEqual( ( len( models ), len( placed ) ), ( 27, 27 ) )

    def test_both_default_role_models_draw_on_the_third_party_pool( self ):
        """
        Verify that both default role models resolve to the third-party pool.

        Ensures:
            - `fable-5.1-high` and `opus-5.5-high` both map to `third_party_models`.

        Raises:
            - AssertionError when either model resolves to a different pool.
        """
        state = account()
        self.assertEqual( state.find_pool( "fable-5.1-high" ), "third_party_models" )
        self.assertEqual( state.find_pool( "opus-5.5-high" ),  "third_party_models" )

    def test_an_identifier_that_does_not_begin_with_gemini_can_be_a_gemini_model( self ):
        """
        Verify that model identifiers without a gemini prefix still resolve to Gemini pools.

        Ensures:
            - account().find_pool("hydrogen-l-tf-high") returns "gemini_flash".
            - account().find_pool("auto") returns "gemini_pro_next".

        Raises:
            - AssertionError when either identifier resolves to an unexpected pool.
        """
        self.assertEqual( account().find_pool( "hydrogen-l-tf-high" ), "gemini_flash" )
        self.assertEqual( account().find_pool( "auto" ), "gemini_pro_next" )

    def test_a_line_with_no_tab_is_skipped( self ):
        """
        Verify that parse_model_list ignores lines without tabs and handles None input.

        Ensures:
            - Lines lacking a tab separator are omitted from the parsed model mapping.
            - Passing None yields an empty dictionary.

        Raises:
            - AssertionError when parse_model_list returns an unexpected mapping.
        """
        self.assertEqual( parse_model_list( "Fetching available models...\nfable-5.1-high\tClaude Fable 5.1 (High)\n\n" ), { "fable-5.1-high": "Claude Fable 5.1 (High)" } )
        self.assertEqual( parse_model_list( None ), {} )

    def test_a_model_in_no_group_admits_starts_and_is_noted_once( self ):
        """
        Verify an ungrouped model is admitted, starts under enforce mode, and is noted once.

        Ensures:
            - `find_pool` returns None for the ungrouped model.
            - `check_admission` admits the model and `gate_turn` starts it under enforce mode.
            - `note_unplaced_model` returns True on the first call and False on the second.

        Raises:
            - nothing
        """
        state = account( third_party_models=0.01 )
        self.assertIsNone( state.find_pool( "sonnet-9-high" ) )
        self.assertIsNone( check_admission( state, build_policy(), "sonnet-9-high", now=1000.0 ) )
        self.assertEqual( gate_turn( state, build_policy( reserve_mode="enforce" ), "implementer", "sonnet-9-high", 1000.0 ), ( "start", None ) )
        self.assertTrue(  state.note_unplaced_model( "sonnet-9-high" ) )
        self.assertFalse( state.note_unplaced_model( "sonnet-9-high" ) )

    def test_a_description_in_another_form_places_nothing( self ):
        """
        Verify parse_group_models returns an empty dict when descriptions use another form.

        Ensures:
            - parse_group_models returns {} when each group description starts with "Includes: ".

        Raises:
            - nothing
        """
        reply = copy.deepcopy( USAGE_TODAY )
        for group in reply[ "command" ][ "data" ][ "groups" ]: group[ "description" ] = "Includes: " + group[ "description" ]
        self.assertEqual( parse_group_models( reply ), {} )

class TheErrorTableStands( unittest.TestCase ):

    """
    Verify engine account error parsing, classification, and consecutive 429 tracking.

    Covers reset duration parsing, error category mapping, stale error filtering, and refusal counting on account state.
    """
    def test_reset_durations( self ):
        """
        Verify parse_reset_seconds parses duration strings and returns None when absent.

        Ensures:
            - Multi-unit and seconds-only duration strings convert to exact second counts.
            - Input without a reset duration returns None.

        Raises:
            - AssertionError when any assertion fails.
        """
        self.assertEqual( parse_reset_seconds( QUOTA ), 148 * 3600 + 49 * 60 + 28 )
        self.assertEqual( parse_reset_seconds( "Resets in 2h38m3s" ), 9483 )
        self.assertEqual( parse_reset_seconds( "Resets in 45s." ), 45 )
        self.assertIsNone( parse_reset_seconds( BARE ) )

    def test_only_a_stated_reset_is_exhaustion( self ):
        """
        Verify that classify_error distinguishes quota exhaustion from other error messages.

        Ensures:
            - Quota exhaustion, bare 429, rate limit, unavailable, login lapsed, and unknown errors map to their expected categories.
            - Bare 429 errors return a None reset value alongside the refused_429 category.

        Raises:
            - AssertionError when classify_error returns an unexpected category or reset value.
        """
        self.assertEqual( classify_error( QUOTA )[ 0 ], "quota_exhausted" )
        self.assertEqual( classify_error( BARE ), ( "refused_429", None ) )
        self.assertEqual( classify_error( "RESOURCE_EXHAUSTED (code 429): per-minute rate limit" )[ 0 ], "rate_limited" )
        self.assertEqual( classify_error( "UNAVAILABLE (code 503): try later" )[ 0 ], "unavailable" )
        self.assertEqual( classify_error( "Error: authentication required. Run 'agy' to log in, then retry." )[ 0 ], "login_lapsed" )
        self.assertEqual( classify_error( "something else" )[ 0 ], "other" )

    def test_a_stale_error_on_a_good_turn_is_ignored( self ):
        """
        Verify that classify_error ignores a stale quota error when a turn succeeds.

        Ensures:
            - A quota message with a non-empty response and no new error step classifies as stale_error with no detail.
            - A quota message with an empty response and no new error step classifies as quota_exhausted.

        Raises:
            - AssertionError when either classification result does not match the expected value.
        """
        self.assertEqual( classify_error( "Individual quota reached. Resets in 3h.", response="RESUME_OK\n", saw_new_error_step=False ), ( "stale_error", None ) )
        self.assertEqual( classify_error( QUOTA, response="", saw_new_error_step=False )[ 0 ], "quota_exhausted" )

    def test_second_bare_429_in_a_row_raises_once( self ):
        """
        Verify note_refused_429 returns True only on the second consecutive 429.

        Ensures:
            - the second consecutive call to note_refused_429 returns True
            - the first, third, and post-good-turn calls return False

        Raises:
            - AssertionError when any assertion fails
        """
        state = account()
        self.assertFalse( state.note_refused_429( "a1b2c3d4" ) )
        self.assertTrue(  state.note_refused_429( "a1b2c3d4" ) )
        self.assertFalse( state.note_refused_429( "a1b2c3d4" ) )
        state.note_good_turn( "a1b2c3d4" )
        self.assertFalse( state.note_refused_429( "a1b2c3d4" ) )

class AdmissionReadsEveryClockAgainstOneFloor( unittest.TestCase ):

    """
    Verify admission checks and turn gating against a single quota floor and reserve.

    Covers check_admission, gate_turn, and QuotaPolicy behavior across single-clock and multi-clock pools. Tests cover low meters, exhaustion, unknown or stale state, lapsed logins, and reserve enforcement.
    """
    def test_a_low_meter_refuses_a_spawn_not_a_wake( self ):
        """
        Verify a low meter refuses a spawn on its pool and allows wakes or other models.

        Ensures:
            - A spawn on the low `third_party_models` pool returns a refusal with expected quota metadata.
            - A spawn on an unaffected model returns `None`.
            - A wake on the low pool returns `None`.

        Raises:
            - AssertionError when any admission result or refusal field differs from expected.
        """
        state   = account( third_party_models=0.10 )
        refusal = check_admission( state, build_policy(), "opus-5.5-high", now=1000.0 )
        self.assertEqual( ( refusal[ "check" ], refusal[ "reason" ], refusal[ "pool" ], refusal[ "window" ] ), ( "engine_quota", "low", "third_party_models", "20h" ) )
        self.assertEqual( ( refusal[ "remaining_fraction" ], refusal[ "floor" ], refusal[ "reset_time" ] ), ( 0.10, 0.15, "2026-11-24T14:08:09Z" ) )
        self.assertIsNone( check_admission( state, build_policy(), "hydrogen-l-tf-high", now=1000.0 ) )
        self.assertIsNone( check_admission( state, build_policy(), "opus-5.5-high", now=1000.0, is_wake=True ) )

    def test_at_the_floor_a_spawn_is_admitted( self ):
        """
        Verify that check_admission admits a spawn when third_party_models is at 0.15.

        Ensures:
            - check_admission returns None for an account with third_party_models set to 0.15.

        Raises:
            - AssertionError when check_admission does not return None.
        """
        self.assertIsNone( check_admission( account( third_party_models=0.15 ), build_policy(), "opus-5.5-high", now=1000.0 ) )

    def test_where_a_pool_has_two_clocks_either_one_under_the_floor_refuses( self ):
        """
        Verify a two-clock pool refuses admission when either clock is under its floor.

        Ensures:
            - Refusal reports the 5h window when the five-hour clock is below its floor.
            - Refusal reports the weekly window when only the weekly clock is below its floor.
            - Models in another pool remain admitted.

        Raises:
            - nothing
        """
        state = older_account()                                     # five-hour 0.10, weekly 0.40
        self.assertEqual( check_admission( state, build_policy(), "opus-5.5-high", now=1000.0 )[ "window" ], "5h" )
        for bucket in state.buckets:
            if bucket.pool == "claude_and_gpt_models": bucket.remaining_fraction = { "5h": 0.90, "weekly": 0.14 }[ bucket.window ]
        self.assertEqual( check_admission( state, build_policy(), "opus-5.5-high", now=1000.0 )[ "window" ], "weekly" )
        self.assertIsNone( check_admission( state, build_policy(), "gemini-3.8-flash-high", now=1000.0 ) )

    def test_exhaustion_outranks_the_meter_until_its_reset( self ):
        """
        Verify that model exhaustion blocks admission until its reset window expires.

        Ensures:
            - Admission returns an exhausted refusal with remaining retry seconds before reset.
            - Admission succeeds once the reset window has elapsed.

        Raises:
            - AssertionError when an assertion fails.
        """
        state = account()
        state.note_exhaustion( "gemini_flash", 9483, now=1000.0 )
        refusal = check_admission( state, build_policy(), "hydrogen-l-tf-high", now=1100.0, is_wake=True )
        self.assertEqual( ( refusal[ "reason" ], refusal[ "retry_after_seconds" ] ), ( "exhausted", 9383 ) )
        self.assertIsNone( check_admission( state, build_policy(), "hydrogen-l-tf-high", now=1000.0 + 9484 ) )

    def test_unknown_never_refuses_and_lapsed_always_does( self ):
        """
        Verify that unknown or stale accounts pass admission and lapsed logins are refused.

        Ensures:
            - Fresh and stale accounts return None from check_admission.
            - An account with a lapsed login fails check_admission with the engine_login check even on wake.

        Raises:
            - AssertionError when any admission check assertion fails.
        """
        self.assertIsNone( check_admission( EngineAccount(), build_policy(), "opus-5.5-high", now=5.0 ) )
        stale = account( now=0.0, third_party_models=0.01 )
        self.assertIsNone( check_admission( stale, build_policy(), "opus-5.5-high", now=2000.0 ) )
        lapsed = account(); lapsed.login = "lapsed"
        self.assertEqual( check_admission( lapsed, build_policy(), "hydrogen-l-tf-high", now=1000.0, is_wake=True )[ "check" ], "engine_login" )

    def test_the_reserve_reads_the_pools_lowest_clock( self ):
        """
        Verify reserve gating across modes, roles, exhaustion, and multi-clock pools.

        Ensures:
            - Default mode returns would_defer, enforce mode defers, and off mode starts.
            - Reserved roles start under enforce mode unless the pool is exhausted.
            - Models outside the reserved pool start under enforce mode.
            - Multi-clock pools defer when the lowest clock falls under the reserve.

        Raises:
            - AssertionError when any gate_turn decision differs from expected.
        """
        state = account( third_party_models=0.20 )
        self.assertEqual( gate_turn( state, build_policy(), "implementer", "opus-5.5-high", 1000.0 ), ( "would_defer", "reserve" ) )
        self.assertEqual( gate_turn( state, build_policy( reserve_mode="enforce" ), "implementer", "opus-5.5-high", 1000.0 ), ( "defer", "reserve" ) )
        self.assertEqual( gate_turn( state, build_policy( reserve_mode="enforce" ), "manager", "opus-5.5-high", 1000.0 ), ( "start", "reserved_role" ) )
        self.assertEqual( gate_turn( state, build_policy( reserve_mode="enforce" ), "implementer", "hydrogen-l-tf-high", 1000.0 ), ( "start", None ) )
        self.assertEqual( gate_turn( state, build_policy( reserve_mode="off" ), "implementer", "opus-5.5-high", 1000.0 ), ( "start", None ) )
        state.note_exhaustion( "third_party_models", 60, now=1000.0 )
        self.assertEqual( gate_turn( state, build_policy(), "manager", "opus-5.5-high", 1001.0 ), ( "defer", "exhausted" ) )
        older = older_account()                                     # weekly 0.40 is over the reserve; five-hour 0.10 is under it
        self.assertEqual( gate_turn( older, build_policy( reserve_mode="enforce" ), "implementer", "opus-5.5-high", 1000.0 ), ( "defer", "reserve" ) )

    def test_the_policy_has_one_floor_and_one_reserve_and_the_code_holds_no_second_copy( self ):
        """
        Verify that the policy uses single floor and reserve fields with no defaults.

        Ensures:
            - build_policy() sets spawn_floor to 0.15, reserve to 0.25, and sample_max_age to 900.0.
            - Retired five-hour and weekly attribute names are absent from the policy.
            - Calling QuotaPolicy() without arguments, or without `sample_max_age`, raises TypeError.

        Raises:
            - AssertionError when any policy field or constructor check fails.
        """
        policy = build_policy()
        self.assertEqual( ( policy.spawn_floor, policy.reserve, policy.sample_max_age ), ( 0.15, 0.25, 900.0 ) )
        for retired in ( "spawn_floor_five_hour", "spawn_floor_weekly", "reserve_five_hour" ):
            self.assertFalse( hasattr( policy, retired ), retired )
        with self.assertRaises( TypeError ):
            QuotaPolicy()                                           # the five settings are required: no default in code
        with self.assertRaises( TypeError ):                        # the meter's age is a setting too (row 201 item 4)
            QuotaPolicy( spawn_floor=0.15, reserve=0.25, reserved_roles=(), reserve_mode="observe" )

class TheWordsAPersonReads( unittest.TestCase ):

    """
    Tests human-readable wording for quota clocks, pool names, and spawn refusals.

    Covers clock window phrasing, pool name resolution from configuration or usage groups, and refusal sentence formatting. Verifies percentage truncation and exclusion of internal terminology.
    """
    def test_a_clock_is_named_in_words( self ):
        """
        Verify that `name_clock` maps each window label to its word form.

        Ensures:
            - Each supported window string maps to its expected English word form.

        Raises:
            - AssertionError when any mapped clock name does not match the expected word form.
        """
        self.assertEqual( [ name_clock( window ) for window in ( "20h", "5h", "1h", "24h", "weekly" ) ], [ "twenty-hour", "five-hour", "one-hour", "twenty-four-hour", "weekly" ] )

    def test_a_label_the_rule_does_not_know_is_said_as_printed( self ):
        """
        Verify name_clock returns unrecognized window labels unchanged.

        Ensures:
            - Each of "36h", "0h", "monthly", and "7d" is returned verbatim by name_clock.

        Raises:
            - AssertionError when name_clock alters any of the tested labels.
        """
        self.assertEqual( [ name_clock( window ) for window in ( "36h", "0h", "monthly", "7d" ) ], [ "36h", "0h", "monthly", "7d" ] )

    def test_a_pools_name_comes_from_configuration_and_falls_back_to_the_meters_name( self ):
        """
        Verify pool name resolution from configuration, meter group names, and pool keys.

        Ensures:
            - Configured pool names are loaded and non-name settings are ignored.
            - Pool names prefer configured values, then stripped meter group names, then formatted keys.

        Raises:
            - nothing
        """
        names = load_pool_names( { "kernel engine pool name third party models": "Claude", "kernel engine quota reserve": "0.25" } )
        self.assertEqual( names, { "third_party_models": "Claude" } )
        said = { pool: get_pool_name( pool, group_name, names ) for pool, group_name in parse_group_names( USAGE_TODAY ).items() }
        self.assertEqual( said, { "third_party_models": "Claude", "gemini_pro_next": "Gemini Pro Next", "gemini_flash_next": "Gemini Flash Next",
                                  "gemini_teamfood_models": "Gemini Teamfood", "gemini_flash": "Gemini Flash", "gemini_flash_lite": "Gemini Flash Lite" } )
        self.assertEqual( get_pool_name( "third_party_models", "Third-Party Models", {} ), "Third-Party" )
        self.assertEqual( get_pool_name( "something_new", None, {} ), "something new" )

    def test_the_sentence_that_refuses_a_spawn( self ):
        """
        Verify refusal sentence formatting for window labels, percentages, and refill times.

        Ensures:
            - `build_refusal_sentence` formats 20h, weekly, and 36h windows with their expected phrasing.
            - Refill times appear with a weekday, a full date, or are omitted when `None`.

        Raises:
            - AssertionError when any formatted refusal sentence differs from the expected string.
        """
        self.assertEqual( build_refusal_sentence( "Claude", "20h", 0.10, 0.15, TUESDAY_MORNING, MONDAY_AFTERNOON ),
            "the Claude token buffet has 10% of its twenty-hour allowance left, under the 15% floor; it refills at 9:08 AM Tuesday" )
        self.assertEqual( build_refusal_sentence( "Claude", "weekly", 0.049, 0.15, datetime.datetime( 2026, 11, 30, 3, 0 ), MONDAY_AFTERNOON ),
            "the Claude token buffet has 4% of its weekly allowance left, under the 15% floor; it refills at 3:00 AM Monday, November 30" )
        self.assertEqual( build_refusal_sentence( "Gemini Flash", "36h", 0.0, 0.125, None, MONDAY_AFTERNOON ),
            "the Gemini Flash token buffet has 0% of its 36h allowance left, under the 12.5% floor" )

    def test_the_percentage_left_never_reads_as_the_floor( self ):
        """
        Verify refusal sentences truncate the remaining percentage below the floor.

        Ensures:
            - build_refusal_sentence formats 0.1499 as 14% and 0.10 as 10%.

        Raises:
            - AssertionError when either expected percentage string is missing.
        """
        self.assertIn( "has 14% of", build_refusal_sentence( "Claude", "20h", 0.1499, 0.15, None, MONDAY_AFTERNOON ) )
        self.assertIn( "has 10% of", build_refusal_sentence( "Claude", "20h", 0.10, 0.15, None, MONDAY_AFTERNOON ) )

    def test_a_person_never_reads_the_word_pool( self ):
        """
        Verify that build_refusal_sentence omits the word "pool" from its output.

        Ensures:
            - Asserts that "pool" does not appear in the refusal sentence returned by build_refusal_sentence.

        Raises:
            - AssertionError when "pool" appears in the generated refusal sentence.
        """
        self.assertNotIn( "pool", build_refusal_sentence( "Claude", "20h", 0.10, 0.15, TUESDAY_MORNING, MONDAY_AFTERNOON ) )

    def test_a_refusal_becomes_its_sentence( self ):
        """
        Verify an admission refusal formats into the expected user-facing refusal sentence.

        Ensures:
            - `build_refusal_sentence` renders the pool name, remaining percentage, floor, and refill time from an admission refusal.

        Raises:
            - AssertionError when the formatted sentence differs from the expected text.
        """
        state   = account( third_party_models=0.10 )
        refusal = check_admission( state, build_policy(), "fable-5.1-high", now=1000.0 )
        name    = get_pool_name( refusal[ "pool" ], state.group_names[ refusal[ "pool" ] ], { "third_party_models": "Claude" } )
        self.assertEqual( build_refusal_sentence( name, refusal[ "window" ], refusal[ "remaining_fraction" ], refusal[ "floor" ], TUESDAY_MORNING, MONDAY_AFTERNOON ),
            "the Claude token buffet has 10% of its twenty-hour allowance left, under the 15% floor; it refills at 9:08 AM Tuesday" )

if __name__ == "__main__":
    unittest.main()


import pytest


@pytest.mark.parametrize( "fraction, refused", [ ( 0.149, True ), ( 0.15, False ), ( 0.16, False ) ] )
def test_a_clock_exactly_on_the_floor_admits_and_below_it_refuses( fraction, refused ):
    """
    Verify admission allows a clock at the 0.15 floor and refuses below it.

    Requires:
        - `fraction` is a float representing the third-party models clock fraction.
        - `refused` is a bool indicating whether admission is expected to be refused.

    Ensures:
        - `check_admission` returns `None` at or above 0.15 and a non-`None` result below 0.15.

    Raises:
        - AssertionError when the admission result does not match `refused`.
    """
    result = check_admission( account( third_party_models=fraction ), build_policy(), "opus-5.5-high", now=1000.0 )
    assert ( result is not None ) is refused


@pytest.mark.parametrize( "now, admits", [ ( 1900.0, False ), ( 1900.5, True ) ] )
def test_a_meter_exactly_as_old_as_the_limit_is_still_read_and_an_older_one_admits( now, admits ):
    """
    Verify that admission uses a meter at the age limit and ignores an older one.

    Uses a sample taken at 1000.0 with a 900-second maximum age.

    Ensures:
        - `check_admission` rejects at 1900.0 and admits at 1900.5.

    Raises:
        - AssertionError when the admission result does not match `admits`.
    """
    state = account( now=1000.0, third_party_models=0.10 )                       # sample_max_age is 900
    assert ( check_admission( state, build_policy(), "opus-5.5-high", now=now ) is None ) is admits


def test_a_block_that_ends_exactly_now_has_ended():
    """
    Verify that a pool block expires at its exact end timestamp.

    Ensures:
        - get_pool_blocked_until returns the end timestamp just before expiry.
        - get_pool_blocked_until returns None at the exact end timestamp.

    Raises:
        - AssertionError when a pool block boundary check fails.
    """
    state = account( third_party_models=0.90 )
    state.note_exhaustion( "third_party_models", 60, now=1000.0 )
    assert state.get_pool_blocked_until( "third_party_models", 1059.9 ) == 1060.0
    assert state.get_pool_blocked_until( "third_party_models", 1060.0 ) is None


@pytest.mark.parametrize( "fraction, decision", [ ( 0.24, ( "defer", "reserve" ) ), ( 0.25, ( "start", None ) ) ] )
def test_a_remaining_fraction_exactly_on_the_reserve_starts( fraction, decision ):
    """
    Verify gate_turn starts at the 0.25 reserve boundary and defers below it.

    Requires:
        - fraction is a remaining third-party model fraction and decision is the expected gate outcome.

    Ensures:
        - gate_turn returns decision under an enforced reserve policy for the given fraction.

    Raises:
        - AssertionError when gate_turn does not return decision.
    """
    state = account( third_party_models=fraction )
    assert gate_turn( state, build_policy( reserve_mode="enforce" ), "implementer", "opus-5.5-high", 1000.0 ) == decision
