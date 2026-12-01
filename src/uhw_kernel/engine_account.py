"""
engine_account.py: what the kernel knows about the vendor account a fleet of engines shares.

Pure: no process, no clock, no file. The Jetski-family adapter supplies four reads (the usage
meter's JSON, the engine's list of models, a turn's error text, the sign-in probe's exit) and this
module turns them into facts and decisions. Unknown never refuses.

Ruled 2026-11-23 (row 21 of "Outstanding actions", under D68, engine sign-in and quota):
  1   every group the meter reports is a pool, keyed by the meter's name in lower case with underscores;
      the module holds no table of group names
  2   a model's pool is found by joining the engine's list of models with the meter's list of each group's
      models; a model in no group is unknown, admits, and is noted once
  3   every clock the meter reports for a pool is checked against one floor
  4   the floor is 0.15
  5   the reserve is 0.25 of the pool's lowest clock
  6   a pool's name in words comes from configuration, and is otherwise the meter's name without a trailing "Models"
  7   the sentence that refuses a spawn always names the clock in words
  8   a refill six or more days away carries its date (`deferred_wake.format_reset_time`)

The version of 2026-11-11 held three group names and two clock names from the public record of an older
engine; given the meter of 2026-11-23 it returned nothing, and nothing is unknown, which admits.

Depends on `deferred_wake.py` for the form of a time. `read_pool_names` is not here: `engine_account_settings.load_pool_names`
replaces it (sign-in and quota spec, amendment of 2026-11-23, rows 124 and 125, ruling 10).
"""

import math
import re
from dataclasses import dataclass, field
from typing      import Optional

from uhw_kernel.deferred_wake import format_reset_time

# ---- pools -------------------------------------------------------------------------------------

def get_pool_key( group_name ):
    """
    Ensures: the pool's key in records and configuration: the meter's group name in lower case,
             every run of other characters an underscore ("Third-Party Models" -> "third_party_models")
    """
    return re.sub( r"[^a-z0-9]+", "_", str( group_name ).strip().lower() ).strip( "_" )

# ---- the meter ---------------------------------------------------------------------------------

@dataclass
class Bucket:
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
    Requires: reply is the parsed JSON of `agy -p "/usage" --output-format json`
    Ensures : returns a list of Bucket, one for every clock of every group the meter reports,
              empty when the reply is not a usage answer; a clock with no name or no number is skipped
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
    Ensures: a model's display name -> the pool key of the group whose description lists it;
             a group whose description has another form lists nothing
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
    Requires: text is what `agy models` prints: one model on a line, identifier, a tab, display name
    Ensures : identifier -> display name; a line with no tab is skipped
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
    Requires: error_text is a result's `error`, an error step's text, or a stderr line
              response is the result's `response` for the same turn
              saw_new_error_step is False when the turn's own steps held no error
    Ensures : returns ( kind, reset_seconds ); kind is one of
              login_lapsed, quota_exhausted, rate_limited, unavailable, refused_429, stale_error, other
              only quota_exhausted carries reset_seconds, and only it may block a pool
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
        """Ensures: the account holds what one read of the meter and of the engine's list of models says."""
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
        """Ensures: the fraction left on one clock of a pool, or None when the meter reports no such clock."""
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
        self.blocked_until[ pool ] = max( self.blocked_until.get( pool, 0 ), now + reset_seconds )

    def note_refused_429( self, persona_id ):
        """Ensures: returns True when this is the second in a row for the persona (raise the alert once)"""
        count = self.bare_429_count.get( persona_id, 0 ) + 1
        self.bare_429_count[ persona_id ] = count
        return count == 2

    def note_good_turn( self, persona_id ):
        self.bare_429_count.pop( persona_id, None )

# ---- decisions ---------------------------------------------------------------------------------

@dataclass
class QuotaPolicy:
    """
    Built from `QuotaSettings` (`config/quota_settings.py`), whose four fields carry these names; the four settings
    are required and the code holds no second copy (sign-in and quota spec, amendment of 2026-11-23, rows 122 and 22).
    `sample_max_age` is given `AccountTimings.meter_max_age_seconds`; its default stands.
    """
    spawn_floor    : float
    reserve        : float
    reserved_roles : tuple
    reserve_mode   : str                                   # "enforce" | "observe" | "off"
    sample_max_age : float = 900.0

def check_admission( account, policy, model_id, now, is_wake=False ):
    """
    Check 5 of admission (after skeleton crew, batch cap, fleet cap, host capacity).

    Ensures: returns None to admit, or a refusal dict { check, pool, reason, retry_after_seconds, ... }
             login lapsed refuses a spawn and a wake alike
             a model the engine's lists do not place admits (unknown never refuses)
             a blocked pool refuses a spawn and defers a wake
             a low meter refuses a spawn only, when any clock of the pool is under the one floor,
             and names the clock with the least left; a wake is never refused for a low meter
             a missing or stale meter admits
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
    Whether a persona may start a new turn now.

    Ensures: returns ( decision, reason ); decision is "start", "defer" or "would_defer"
             a blocked pool or a lapsed login defers every role
             when the pool's lowest clock is under the reserve only reserved roles start;
             in observe mode the rest start too and the kernel logs would_defer
             a model the engine's lists do not place starts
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
    Ensures: the clock in words: "20h" -> "twenty-hour", "5h" -> "five-hour" (whole hours from 1 to 24),
             "weekly" as it is, and a label this rule does not know as the meter prints it ("36h")
    """
    match = re.fullmatch( r"(\d+)h", window )
    if match and 1 <= int( match.group( 1 ) ) <= len( HOUR_WORDS ): return f"{HOUR_WORDS[ int( match.group( 1 ) ) - 1 ]}-hour"
    return window

def get_pool_name( pool, group_name, pool_names ):
    """
    Ensures: the vendor or family name a sentence says before "token buffet": the configured name,
             else the meter's name for the group without a trailing "Models", else the key with spaces
    """
    if pool_names.get( pool ): return pool_names[ pool ]
    if group_name and group_name.strip(): return re.sub( r"\s+Models$", "", group_name.strip() )
    return pool.replace( "_", " " )

def build_refusal_sentence( pool_name, window, remaining_fraction, floor, reset_time, now ):
    """
    Requires: reset_time is a datetime in `app timezone` or None; now is the present time in the same zone
    Ensures : the one sentence a refused spawn carries; the percentage left is rounded down, so it never reads as the floor
    """
    left     = math.floor( remaining_fraction * 100 + 1e-9 )
    sentence = f"the {pool_name} token buffet has {left}% of its {name_clock( window )} allowance left, under the {floor * 100:g}% floor"
    return sentence if reset_time is None else f"{sentence}; it refills at {format_reset_time( reset_time, now )}"
