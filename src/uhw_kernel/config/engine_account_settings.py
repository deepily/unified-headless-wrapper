"""
engine_account_settings.py: the rest of the sign-in and quota family's settings, read from the kernel's settings file.

Rulings of 2026-11-23 (rows 124 and 125 of "Outstanding actions", decisions 1 to 10; recorded under D68, engine
sign-in and quota):
  1   every meter read is the sign-in check; `kernel engine login check seconds` leaves
  2   the four timing keys are required; a missing one is refused by its name
  3   whole numbers: the meter's interval at least 60; the oldest usable reading greater than that interval;
      the reminder at least 1 hour; the reopening card's threshold 0 or more
  4   the warning ahead of a lapse is withdrawn; a lapse's record carries `seconds_since_sign_in`
  5   `kernel engine overage` is required: `never` or `allow`, case and surrounding spaces forgiven
  6   `kernel engine force file storage` leaves; the variable is sent to every engine, unconditionally
  7   prices are one key for each number; no row is required; a partial row is refused
  8   `kernel usage rollup at` leaves; the job table holds the time
  9   the overage switch is read with the admission's keys; the timing keys at the start only
  10  a pool-name key with a blank value is refused by its name
and one finding while recording: a file that still carries a withdrawn key (`kernel engine login check seconds`,
`login warn hours`, `force file storage`, `kernel usage rollup at`, or `kernel engine prices` as one key) is
accepted and the key ignored; no list of withdrawn names is kept (Rick, against the recommendation).

Rulings of 2026-11-24 (rows 133 and 136, decisions 1 to 7; the names and every other detail of this module confirmed):
  1   the overage refusal repeats the value as typed, as every other refusal does
  3   a price is digits with at most one decimal point: `3`, `3.00`, `0.30`; nothing else
  5   `seconds_since_sign_in` is whole seconds, rounded down; a figure below zero (the clock set back) is recorded as none
  7   two settings that name one pool: the second is refused by its name

    kernel engine meter seconds                    = 300
    kernel engine meter max age seconds            = 900
    kernel engine login remind hours               = 6
    kernel engine quota reopen card min minutes    = 15
    kernel engine overage                          = never      ; never | allow
    kernel engine pool name third party models     = Claude     ; optional, one for each pool given a name
    kernel engine prices <model> input             = 3.00       ; optional; dollars for a million tokens; all three or none
    kernel engine prices <model> output            = 15.00
    kernel engine prices <model> cache read        = 0.30

Dependency-free but for the tables module of the turn-end policy spec. `pairs` is every key in force with its value,
as strings.
"""
import re
from dataclasses import dataclass

from uhw_kernel.config.configuration_tables import ConfigurationError, get_required_value, normalize_model_name

METER_SECONDS            = "kernel engine meter seconds"
METER_MAX_AGE_SECONDS    = "kernel engine meter max age seconds"
LOGIN_REMIND_HOURS       = "kernel engine login remind hours"
REOPEN_CARD_MIN_MINUTES  = "kernel engine quota reopen card min minutes"
TIMING_KEYS              = ( METER_SECONDS, METER_MAX_AGE_SECONDS, LOGIN_REMIND_HOURS, REOPEN_CARD_MIN_MINUTES )
METER_READ_LIMIT_SECONDS = 60                     # the meter read's own time limit: a read is never due while the last one runs
OVERAGE                  = "kernel engine overage"
OVERAGE_WORDS            = ( "never", "allow" )
POOL_NAME_PREFIX         = "kernel engine pool name"
PRICES_PREFIX            = "kernel engine prices"
PRICE_QUANTITIES         = ( "input", "output", "cache read" )
FILE_STORAGE_ENVIRONMENT = { "GEMINI_FORCE_FILE_STORAGE": "true" }      # sent to every engine; no key switches it

@dataclass( frozen=True )
class AccountTimings:
    """Read at the kernel's start only. `meter_max_age_seconds` is what `QuotaPolicy.sample_max_age` is given."""
    meter_seconds           : int
    meter_max_age_seconds   : int
    login_remind_hours      : int
    reopen_card_min_minutes : int

@dataclass( frozen=True )
class ModelPrice:
    """List prices in dollars for a million tokens."""
    input_dollars      : float
    output_dollars     : float
    cache_read_dollars : float

@dataclass( frozen=True )
class AccountSettings:
    timings    : AccountTimings
    pool_names : dict          # pool key to its name in words
    prices     : dict          # normalized model name to ModelPrice

def parse_whole_number_at_least( pairs, key, minimum ):
    """Raises: ConfigurationError, naming the key, when it is missing or is not a whole number of at least `minimum`."""
    value = get_required_value( pairs, key )
    if not re.fullmatch( r"[0-9]+", value.strip() ) or int( value ) < minimum:
        raise ConfigurationError( key, f"not a whole number of at least {minimum}: {value!r}" )
    return int( value )

def load_account_timings( pairs ):
    """
    Ensures: a frozen AccountTimings
    Raises : ConfigurationError, naming the key, for a missing key, a meter interval under the read's own time limit,
             an oldest usable reading not greater than the meter's interval (every reading would be stale before the
             next, and a stale meter admits), a reminder under one hour, or a threshold that is not a whole number
    """
    meter   = parse_whole_number_at_least( pairs, METER_SECONDS, METER_READ_LIMIT_SECONDS )
    max_age = parse_whole_number_at_least( pairs, METER_MAX_AGE_SECONDS, 1 )
    if max_age <= meter:
        raise ConfigurationError( METER_MAX_AGE_SECONDS, f"not greater than `{METER_SECONDS}` ({meter}): {pairs[ METER_MAX_AGE_SECONDS ]!r}" )
    return AccountTimings( meter, max_age, parse_whole_number_at_least( pairs, LOGIN_REMIND_HOURS, 1 ),
                           parse_whole_number_at_least( pairs, REOPEN_CARD_MIN_MINUTES, 0 ) )

def parse_overage( pairs ):
    """Raises: ConfigurationError when the key is missing or its word is not one of the two. Read with the admission's keys."""
    value = get_required_value( pairs, OVERAGE )
    word  = value.strip().lower()
    if word not in OVERAGE_WORDS:
        raise ConfigurationError( OVERAGE, f"not one of the following values [{', '.join( OVERAGE_WORDS )}]: {value!r}" )
    return word

def load_pool_names( pairs ):
    """
    Ensures: pool key -> its name in words, from every key `kernel engine pool name <the pool's key, spaces for underscores>`.
             It replaces `read_pool_names`, which passed over a blank value. A key for a pool the meter never reports
             is accepted: pools are learned from the meter.
    Raises : ConfigurationError, naming the key, when a name key's value is blank, or when the pool it names already
             has a name from another key (`third party models` and `third_party models` are one pool)
    """
    names, named_by = {}, {}
    for key, value in sorted( pairs.items() ):
        if not key.startswith( POOL_NAME_PREFIX + " " ): continue
        if not value.strip():
            raise ConfigurationError( key, "blank: a pool-name key carries a name" )
        pool = key[ len( POOL_NAME_PREFIX ): ].strip().replace( " ", "_" )
        if pool in names:
            raise ConfigurationError( key, f"a second name for the pool {pool!r}: `{named_by[ pool ]}` already names it" )
        names[ pool ], named_by[ pool ] = value.strip(), key
    return names

def build_price_key( model, quantity ):
    """
    Requires:
        - model is a model's name, quantity one of PRICE_QUANTITIES

    Ensures:
        - returns the flat key of one price, the model's name normalized
    """
    return f"{PRICES_PREFIX} {normalize_model_name( model )} {quantity}"

def load_prices( pairs ):
    """
    Ensures: normalized model name -> ModelPrice, from the keys `kernel engine prices <model> input | output | cache read`.
             No row is required: a model with no keys is unpriced.
    Raises : ConfigurationError, naming the key, for a key that is not one model word and a quantity, a value that is
             not digits with at most one decimal point, or a model that lacks one of the three (the missing key is named)
    """
    rows = {}
    for key, value in sorted( pairs.items() ):
        if not key.startswith( PRICES_PREFIX + " " ): continue
        words    = key[ len( PRICES_PREFIX ): ].split()
        quantity = next( ( name for name in PRICE_QUANTITIES if words[ -len( name.split() ): ] == name.split() ), None )
        if quantity is None or len( words ) != 1 + len( quantity.split() ):
            raise ConfigurationError( key, f"not a model's normalized name and one of the quantities {list( PRICE_QUANTITIES )}" )
        if not re.fullmatch( r"[0-9]+(\.[0-9]+)?", value.strip() ):
            raise ConfigurationError( key, f"not a price in digits with at most one decimal point: {value!r}" )
        rows.setdefault( words[ 0 ], {} )[ quantity ] = float( value )
    for model, row in rows.items():
        for quantity in PRICE_QUANTITIES:
            if quantity not in row:
                raise ConfigurationError( build_price_key( model, quantity ), "missing: a priced model carries input, output and cache read" )
    return { model: ModelPrice( row[ "input" ], row[ "output" ], row[ "cache read" ] ) for model, row in rows.items() }

def get_model_price( prices, model ):
    """Ensures: the model's ModelPrice, or None when it is unpriced (its cost shows blank, never a guess)."""
    return prices.get( normalize_model_name( model ) )

def load_account_settings( pairs ):
    """
    Ensures: what the kernel's start reads of this family beside the admission's keys: the timings, the pool names, the prices
    Raises : ConfigurationError, naming the key; the kernel does not start
    """
    return AccountSettings( load_account_timings( pairs ), load_pool_names( pairs ), load_prices( pairs ) )

def build_lapse_record( restored_at, now ):
    """
    Requires: restored_at is the time of the last restored sign-in the kernel saw (kept in the registry, so a kernel
              restart keeps it), or None when it has seen none; both in seconds
    Ensures : the fields of `engine.login` for a lapse. Two lapses give two figures, from which a renewal interval,
              if there is one, can be read (ruling 4: the warning ahead of a lapse is withdrawn until then). The figure
              is whole seconds, rounded down; none when the clock reads earlier than the sign-in (it was set back),
              so that a clock's correction is never read as an interval
    """
    if restored_at is None or now < restored_at:
        return { "state": "lapsed", "seconds_since_sign_in": None }
    return { "state": "lapsed", "seconds_since_sign_in": int( now - restored_at ) }
