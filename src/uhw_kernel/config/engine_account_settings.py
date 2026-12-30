"""
Parse and validate engine sign-in and quota account settings from kernel configuration.

Reads required timing keys, the overage switch, optional pool names, and optional model
prices from a flat string-to-string `pairs` mapping. Timing keys, pool names, and prices
are loaded at kernel start, while the overage switch is read with admission keys. Unknown
keys in `pairs` are ignored. Also provides the unconditional file-storage environment
setting and builds sign-in lapse records. Depends only on `configuration_tables`.
"""
import re
from dataclasses import dataclass

from uhw_kernel.config.configuration_tables import ConfigurationError, check_word, get_required_value, normalize_model_name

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
# Sent to the usage read and to every engine; no key switches it. `AGY_CLI_FORCE_FILE_TOKEN_STORAGE` is AGY's own, undocumented by Google:
# the sign-in and quota spec's second amendment of 2026-12-30 (row 441). After an AGY upgrade run
# `src/captures/row441_agy_sign_in_file_by_session.sh`; see `docs/operating-the-kernel.md`, "If it comes back to bite".
FILE_STORAGE_ENVIRONMENT = { "GEMINI_FORCE_FILE_STORAGE": "true", "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "1" }

@dataclass( frozen=True )
class AccountTimings:
    """
    Account timing settings read at the kernel's start only.

    `meter_max_age_seconds` is what `QuotaPolicy.sample_max_age` is given.
    """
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
    """
    Immutable settings for an account, holding timings, pool names, and model prices.

    Maps pool keys to names in words in pool_names. Maps normalized model names to ModelPrice instances in prices.
    """
    timings    : AccountTimings
    pool_names : dict          # pool key to its name in words
    prices     : dict          # normalized model name to ModelPrice

def parse_whole_number_at_least( pairs, key, minimum ):
    """
    Parse a required whole number of at least `minimum` for `key`.

    Ensures:
        - Returns an integer greater than or equal to `minimum`.

    Raises:
        - ConfigurationError naming `key` when it is missing or is not a whole number of at least `minimum`.
    """
    value = get_required_value( pairs, key )
    if not re.fullmatch( r"[0-9]+", value.strip() ) or int( value ) < minimum:
        raise ConfigurationError( key, f"not a whole number of at least {minimum}: {value!r}" )
    return int( value )

def load_account_timings( pairs ):
    """
    Parse account timing settings into a frozen AccountTimings.

    Ensures:
        - Returns a frozen AccountTimings.

    Raises:
        - ConfigurationError, naming the key, when a key is missing or a value is not a whole number.
        - ConfigurationError when the meter interval is under the read time limit.
        - ConfigurationError when the oldest usable reading is not greater than the meter interval. Otherwise every reading would be stale before the next, and a stale meter admits.
        - ConfigurationError when the login reminder is under one hour.
    """
    meter   = parse_whole_number_at_least( pairs, METER_SECONDS, METER_READ_LIMIT_SECONDS )
    max_age = parse_whole_number_at_least( pairs, METER_MAX_AGE_SECONDS, 1 )
    if max_age <= meter:
        raise ConfigurationError( METER_MAX_AGE_SECONDS, f"not greater than `{METER_SECONDS}` ({meter}): {pairs[ METER_MAX_AGE_SECONDS ]!r}" )
    return AccountTimings( meter, max_age, parse_whole_number_at_least( pairs, LOGIN_REMIND_HOURS, 1 ),
                           parse_whole_number_at_least( pairs, REOPEN_CARD_MIN_MINUTES, 0 ) )

def parse_overage( pairs ):
    """
    Parse and validate the overage setting from key-value pairs.

    Read with the admission's keys.

    Ensures:
        - returns the stripped, lowercased overage word

    Raises:
        - ConfigurationError when the overage key is missing or not an allowed word
    """
    return check_word( OVERAGE, get_required_value( pairs, OVERAGE ), OVERAGE_WORDS )

def load_pool_names( pairs ):
    """
    Load pool display names from configuration key-value pairs.

    Keys starting with `kernel engine pool name ` map to pool keys by replacing spaces with underscores. Keys for pools the meter never reports are accepted, as pools are learned from the meter.

    Ensures:
        - Returns a dict mapping each normalized pool key to its stripped display name.

    Raises:
        - ConfigurationError naming the key when a pool-name key has a blank value.
        - ConfigurationError naming the key when two keys normalize to the same pool, such as `third party models` and `third_party models`.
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
    Load model prices from configuration key-value pairs.

    Ensures:
        - Returns a mapping from normalized model name to `ModelPrice`.
        - Reads keys matching `kernel engine prices <model> input | output | cache read`.
        - Omits models that have no price keys.

    Raises:
        - ConfigurationError naming the key when a key is not one model word and a quantity.
        - ConfigurationError naming the key when a value is not digits with at most one decimal point.
        - ConfigurationError naming the missing key when a model lacks one of the three quantities.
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
    """
    Look up the ModelPrice for a model using its normalized name.

    Ensures:
        - Returns the model's ModelPrice, or None when it is unpriced.
        - Unpriced models show a blank cost instead of a guess.

    Raises:
        - nothing
    """
    return prices.get( normalize_model_name( model ) )

def load_account_settings( pairs ):
    """
    Load account timings, pool names, and prices for kernel startup.

    Ensures:
        - Returns the account timings, pool names, and prices read at kernel startup beside the admission keys.

    Raises:
        - ConfigurationError naming the key, preventing the kernel from starting.
    """
    return AccountSettings( load_account_timings( pairs ), load_pool_names( pairs ), load_prices( pairs ) )

def build_lapse_record( restored_at, now ):
    """
    Build the `engine.login` fields for a lapsed session.

    The registry persists `restored_at` across kernel restarts. Two lapses provide two figures for reading a renewal interval.

    Requires:
        - `restored_at` is the last restored sign-in time in seconds, or `None` if none was seen.
        - `now` is the current time in seconds.

    Ensures:
        - Returns a dict with `state` set to `"lapsed"` and `seconds_since_sign_in`.
        - `seconds_since_sign_in` is whole seconds since `restored_at`, rounded down.
        - `seconds_since_sign_in` is `None` when `restored_at` is `None` or `now < restored_at`.
        - Setting the clock back produces `None` so clock corrections are never read as intervals.

    Raises:
        - nothing
    """
    if restored_at is None or now < restored_at:
        return { "state": "lapsed", "seconds_since_sign_in": None }
    return { "state": "lapsed", "seconds_since_sign_in": int( now - restored_at ) }
