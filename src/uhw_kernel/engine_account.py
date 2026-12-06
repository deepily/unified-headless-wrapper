"""
Pure model of vendor account quota state and admission decisions for an engine fleet.

This module has no process, clock, or file I/O. It turns four Jetski-family adapter reads
into account facts and decisions: meter JSON, model list, error text, and sign-in probe
exit. Unknown state never refuses admission.

Every reported meter group becomes a pool keyed by its lower-case underscored name, with no
hardcoded group table. A model's pool joins the engine model list with each group's model
list. Unplaced models admit and are noted once. Every clock for a pool is checked against a
0.15 floor, with a reserve of 0.25 of the lowest clock. Pool display names come from
configuration or default to the meter name without a trailing "Models". Refusal messages
name the clock in words, and refills six or more days away include a date via
`deferred_wake.format_reset_time`. Pool name loading lives in
`engine_account_settings.load_pool_names`.
"""

import math
import re
from dataclasses import dataclass, field
from typing      import Optional

from uhw_kernel.deferred_wake import format_reset_time

# ---- pools -------------------------------------------------------------------------------------

def get_pool_key( group_name ):
    """
    Return the normalized pool key for a meter group name.

    Ensures:
        - returns the pool key used in records and configuration
        - lowercases group_name, replaces non-alphanumeric runs with underscores, and strips outer underscores (for example, "Third-Party Models" becomes "third_party_models")

    Raises:
        - nothing
    """
    return re.sub( r"[^a-z0-9]+", "_", str( group_name ).strip().lower() ).strip( "_" )

# ---- the meter ---------------------------------------------------------------------------------

@dataclass
class Bucket:
    """
    Quota snapshot for one pool and meter window.

    The window field holds the clock string as printed by the meter, such as "20h", "5h", or "weekly". The reset_time field holds the raw string printed by the engine; the kernel parses it at the edge.
    """
    pool               : str
    window             : str              # the clock, as the meter prints it: "20h", "5h", "weekly"
    remaining_fraction : float
    reset_time         : Optional[ str ]  # as the engine printed it; the kernel parses it at the edge

def get_groups( reply ):
    """Ensures: the groups of a usage answer, empty when the reply is not one."""
    command = ( reply or {} ).get( "command" ) or {}
    if command.get( "name", "usage" ) not in ( "usage", "quota" ): return []
    return [ group for group in ( command.get( "data" ) or {} ).get( "groups" ) or [] if get_pool_key( group.get( "name", "" ) ) ]

def is_fraction( value ):
    """Ensures: whether the meter gave a number (a boolean is not one)."""
    return isinstance( value, ( int, float ) ) and not isinstance( value, bool )

def parse_usage( reply ):
    """
    Extract usage buckets from a parsed meter reply.

    Requires:
        - reply is the parsed JSON of `agy -p "/usage" --output-format json`.

    Ensures:
        - Returns a list of Bucket, one per clock across all reported groups.
        - Returns an empty list when reply is not a usage answer.
        - Skips any clock without a non-empty name or a valid fraction.

    Raises:
        - nothing
    """
    buckets = []
    for group in get_groups( reply ):
        for bucket in group.get( "buckets" ) or []:
            window, fraction = bucket.get( "window" ), bucket.get( "remaining_fraction" )
            if not isinstance( window, str ) or not window.strip() or not is_fraction( fraction ): continue
            buckets.append( Bucket( get_pool_key( group[ "name" ] ), window.strip(), float( fraction ), bucket.get( "reset_time" ) ) )
    return buckets

def parse_group_names( reply ):
    """Ensures: pool key -> the group's name as the meter prints it."""
    return { get_pool_key( group[ "name" ] ): str( group[ "name" ] ).strip() for group in get_groups( reply ) }

GROUP_MODELS_PATTERN = re.compile( r"^\s*Models within this group:\s*(.+?)\s*$" )

def parse_group_models( reply ):
    """
    Map model display names to pool keys from group descriptions in the reply.

    Ensures:
        - Each listed model display name maps to the pool key of its group.
        - Groups whose descriptions do not match the expected pattern contribute no entries.

    Raises:
        - nothing
    """
    placed = {}
    for group in get_groups( reply ):
        match = GROUP_MODELS_PATTERN.match( str( group.get( "description", "" ) ) )
        if not match: continue
        for name in match.group( 1 ).split( "," ):
            if name.strip(): placed[ name.strip() ] = get_pool_key( group[ "name" ] )
    return placed

def parse_model_list( text ):
    """
    Parse tab-separated `agy models` output into an identifier-to-name dictionary.

    Requires:
        - `text` is `agy models` output with one model per line: identifier, tab, display name.

    Ensures:
        - Returns a dict mapping each stripped identifier to its stripped display name.
        - Skips lines without a tab or with an empty identifier or display name.

    Raises:
        - nothing
    """
    models = {}
    for line in ( text or "" ).splitlines():
        identifier, tab, name = line.partition( "\t" )
        if tab and identifier.strip() and name.strip(): models[ identifier.strip() ] = name.strip()
    return models

def place_models( model_list, group_models ):
    """Ensures: identifier -> pool key, for every model both lists hold; the others are left out."""
    return { identifier: group_models[ name ] for identifier, name in model_list.items() if name in group_models }

# ---- errors ------------------------------------------------------------------------------------

RESET_PATTERN = re.compile( r"Resets in\s+((?:\d+h)?(?:\d+m)?(?:\d+(?:\.\d+)?s)?)" )
PART_PATTERN  = re.compile( r"(\d+(?:\.\d+)?)([hms])" )

def parse_reset_seconds( error_text ):
    """
    Ensures: returns the seconds in "Resets in 148h49m28s", or None when no reset is stated
    """
    match = RESET_PATTERN.search( error_text or "" )
    if not match or not match.group( 1 ): return None
    scale = { "h": 3600, "m": 60, "s": 1 }
    return int( sum( float( amount ) * scale[ unit ] for amount, unit in PART_PATTERN.findall( match.group( 1 ) ) ) )

def classify_error( error_text, response="", saw_new_error_step=True ):
    """
    Classify an error message into a kind and optional reset delay.

    Requires:
        - error_text is a result error, an error step's text, or a stderr line.
        - response is the result response for the same turn.
        - saw_new_error_step is False when the turn's own steps held no error.

    Ensures:
        - Returns a (kind, reset_seconds) tuple.
        - kind is one of login_lapsed, quota_exhausted, rate_limited, unavailable, refused_429, stale_error, or other.
        - Only quota_exhausted carries a non-None reset_seconds, and only it may block a pool.

    Raises:
        - nothing
    """
    text = error_text or ""
    if not text.strip(): return ( "other", None )
    if re.search( r"authentication required", text, re.I ): return ( "login_lapsed", None )
    if response.strip() and not saw_new_error_step       : return ( "stale_error", None )
    is_429 = bool( re.search( r"RESOURCE_EXHAUSTED|\bcode 429\b|quota reached", text, re.I ) )
    reset  = parse_reset_seconds( text )
    if is_429 and reset is not None                        : return ( "quota_exhausted", reset )
    if is_429 and re.search( r"per.minute|rate limit", text, re.I ): return ( "rate_limited", None )
    if is_429                                              : return ( "refused_429", None )
    if re.search( r"\bcode 50[234]\b|UNAVAILABLE", text )  : return ( "unavailable", None )
    return ( "other", None )

# ---- the account -------------------------------------------------------------------------------

@dataclass
class EngineAccount:
    """What the kernel holds for one engine's account on one host."""
    login           : str   = "unknown"                     # "ok" | "lapsed" | "unknown"
    buckets         : list  = field( default_factory=list ) # the last meter read
    sampled_at      : Optional[ float ] = None
    blocked_until   : dict  = field( default_factory=dict ) # pool -> epoch seconds, from an observed exhaustion
    bare_429_count  : dict  = field( default_factory=dict ) # persona_id -> consecutive refused_429
    pool_by_model   : dict  = field( default_factory=dict ) # model identifier -> pool, from `place_models`
    group_names     : dict  = field( default_factory=dict ) # pool -> the meter's name for it, from `parse_group_names`
    unplaced_models : set   = field( default_factory=set )  # models found in no group, each noted once

    def read_meter( self, reply, model_list_text, now ):
        """
        Populate the account from one meter reply and the engine's model list.

        Ensures:
            - `self.buckets` and `self.sampled_at` hold the parsed usage and `now`.
            - `self.group_names` holds the parsed group names from `reply`.
            - `self.pool_by_model` maps each listed model to its pool.

        Raises:
            - nothing
        """
        self.buckets, self.sampled_at = parse_usage( reply ), now
        self.group_names   = parse_group_names( reply )
        self.pool_by_model = place_models( parse_model_list( model_list_text ), parse_group_models( reply ) )

    def find_pool( self, model_id ):
        """Ensures: the pool a model draws on, or None when the engine's two lists do not place it."""
        return self.pool_by_model.get( model_id )

    def note_unplaced_model( self, model_id ):
        """Ensures: returns True the first time a model is found in no group (log the warning once)"""
        if model_id in self.unplaced_models: return False
        self.unplaced_models.add( model_id )
        return True

    def get_remaining_fraction( self, pool, window ):
        """
        Return the remaining fraction for a pool and window.

        Ensures:
            - returns the fraction left on the matching clock of the pool, or None when the meter reports no such clock

        Raises:
            - nothing
        """
        for bucket in self.buckets:
            if bucket.pool == pool and bucket.window == window: return bucket.remaining_fraction
        return None

    def get_lowest_bucket( self, pool ):
        """Ensures: the clock of the pool with the least left, or None when the meter reports none."""
        clocks = [ bucket for bucket in self.buckets if bucket.pool == pool ]
        return min( clocks, key=lambda bucket: bucket.remaining_fraction ) if clocks else None

    def get_pool_blocked_until( self, pool, now ):
        """An observed exhaustion outranks the meter until its stated reset has passed."""
        until = self.blocked_until.get( pool )
        return until if until is not None and until > now else None

    def note_exhaustion( self, pool, reset_seconds, now ):
        """
        Record a pool exhaustion cooldown without shortening an existing block.

        Requires:
            - pool is hashable
            - reset_seconds and now are numeric values in compatible time units

        Ensures:
            - self.blocked_until[pool] is set to at least now + reset_seconds
            - an existing later deadline for pool is preserved

        Raises:
            - nothing
        """
        self.blocked_until[ pool ] = max( self.blocked_until.get( pool, 0 ), now + reset_seconds )

    def note_refused_429( self, persona_id ):
        """
        Record a refused 429 for a persona and report whether to raise an alert.

        Ensures:
            - Increments bare_429_count for persona_id by one.
            - Returns True only on the second consecutive refused 429 so the alert fires once.

        Raises:
            - nothing
        """
        count = self.bare_429_count.get( persona_id, 0 ) + 1
        self.bare_429_count[ persona_id ] = count
        return count == 2

    def note_good_turn( self, persona_id ):
        """
        Clear the bare 429 count for a persona.

        Ensures:
            - persona_id is absent from self.bare_429_count.
            - Missing entries are ignored without error.

        Raises:
            - nothing
        """
        self.bare_429_count.pop( persona_id, None )

# ---- decisions ---------------------------------------------------------------------------------

@dataclass
class QuotaPolicy:
    """
    Quota thresholds and reserve rules built from `QuotaSettings`.

    The four required fields match `QuotaSettings` in `config/quota_settings.py`, with no second copy in code. `sample_max_age` is populated from `AccountTimings.meter_max_age_seconds`, and its default stands.
    """
    spawn_floor    : float
    reserve        : float
    reserved_roles : tuple
    reserve_mode   : str                                   # "enforce" | "observe" | "off"
    sample_max_age : float = 900.0

def check_admission( account, policy, model_id, now, is_wake=False ):
    """
    Check engine account login and quota admission for a spawn or wake.

    Runs after skeleton crew, batch cap, fleet cap, and host capacity checks.

    Ensures:
        - Returns None to admit, or a refusal dict with check, reason, and retry_after_seconds.
        - A lapsed login refuses both spawns and wakes.
        - A model not placed in any pool is admitted.
        - A blocked pool refuses spawns and defers wakes with retry_after_seconds set.
        - A missing or stale meter sample is admitted.
        - A low meter refuses spawns when any pool bucket is below spawn_floor, naming the lowest bucket.
        - A wake is never refused for a low meter.

    Raises:
        - nothing
    """
    if account.login == "lapsed":
        return { "check": "engine_login", "reason": "login_lapsed", "retry_after_seconds": None }
    pool = account.find_pool( model_id )
    if pool is None: return None
    until = account.get_pool_blocked_until( pool, now )
    if until is not None:
        return { "check": "engine_quota", "pool": pool, "reason": "exhausted", "retry_after_seconds": int( until - now ) }
    if is_wake: return None
    if account.sampled_at is None or now - account.sampled_at > policy.sample_max_age: return None
    lowest = account.get_lowest_bucket( pool )
    if lowest is not None and lowest.remaining_fraction < policy.spawn_floor:
        return { "check": "engine_quota", "pool": pool, "reason": "low", "window": lowest.window,
                 "remaining_fraction": lowest.remaining_fraction, "floor": policy.spawn_floor,
                 "reset_time": lowest.reset_time, "retry_after_seconds": None }
    return None

def gate_turn( account, policy, role, model_id, now ):
    """
    Decide whether a persona may start a new turn now.

    Ensures:
        - Returns (decision, reason), where decision is "start", "defer", or "would_defer".
        - A lapsed login or blocked pool defers every role.
        - A model outside the engine's lists starts immediately.
        - When the pool's lowest clock is under the reserve, only reserved roles start.
        - In observe mode, non-reserved roles return "would_defer" so they still start.

    Raises:
        - nothing
    """
    if account.login == "lapsed": return ( "defer", "login_lapsed" )
    pool = account.find_pool( model_id )
    if pool is None: return ( "start", None )
    if account.get_pool_blocked_until( pool, now ) is not None: return ( "defer", "exhausted" )
    lowest = account.get_lowest_bucket( pool )
    if policy.reserve_mode == "off" or lowest is None or lowest.remaining_fraction >= policy.reserve: return ( "start", None )
    if role in policy.reserved_roles: return ( "start", "reserved_role" )
    return ( "defer", "reserve" ) if policy.reserve_mode == "enforce" else ( "would_defer", "reserve" )

# ---- words a person reads ----------------------------------------------------------------------

HOUR_WORDS = ( "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
               "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
               "twenty-one", "twenty-two", "twenty-three", "twenty-four" )

def name_clock( window ):
    """
    Format a clock window label as words when it is a whole-hour count from 1 to 24.

    Ensures:
        - Converts whole hours from 1 to 24 (such as "5h" or "20h") to hyphenated words ("five-hour", "twenty-hour").
        - Returns any other label unchanged, such as "weekly" or "36h".

    Raises:
        - nothing
    """
    match = re.fullmatch( r"(\d+)h", window )
    if match and 1 <= int( match.group( 1 ) ) <= len( HOUR_WORDS ): return f"{HOUR_WORDS[ int( match.group( 1 ) ) - 1 ]}-hour"
    return window

def get_pool_name( pool, group_name, pool_names ):
    """
    Return the vendor or family name used before "token buffet".

    Ensures:
        - returns the configured name from `pool_names` when present
        - otherwise returns `group_name` stripped of any trailing "Models" when non-empty
        - otherwise returns `pool` with underscores replaced by spaces

    Raises:
        - nothing
    """
    if pool_names.get( pool ): return pool_names[ pool ]
    if group_name and group_name.strip(): return re.sub( r"\s+Models$", "", group_name.strip() )
    return pool.replace( "_", " " )

def build_refusal_sentence( pool_name, window, remaining_fraction, floor, reset_time, now ):
    """
    Build the refusal sentence carried by a refused spawn.

    Requires:
        - `reset_time` is a datetime in `app timezone` or None.
        - `now` is the present time in the same timezone.

    Ensures:
        - Returns the one sentence a refused spawn carries.
        - Rounds the remaining percentage down so it never reads as the floor.
        - Appends the refill time when `reset_time` is not None.

    Raises:
        - nothing
    """
    left     = math.floor( remaining_fraction * 100 + 1e-9 )
    sentence = f"the {pool_name} token buffet has {left}% of its {name_clock( window )} allowance left, under the {floor * 100:g}% floor"
    return sentence if reset_time is None else f"{sentence}; it refills at {format_reset_time( reset_time, now )}"
