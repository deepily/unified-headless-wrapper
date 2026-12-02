"""
quota_settings.py: the four settings of the allowance rules, read from the kernel's settings file.

Rulings of 2026-11-23 (rows 122, 22 and 61 of "Outstanding actions", decisions 1 to 4; recorded under D68, engine
sign-in and quota):
  1   the floor and the reserve are required; a missing one is refused by its name
  2   each is above 0 and below 1; no order is required between them
  3   they are read with the admission keys: at the start, and again at an admission when the file has changed;
      a bad one stops the start, refuses a spawn and defers a wake; a turn uses the last values that passed
  4   the reserve's mode and roles travel with it: required, bounded, read with it

    kernel engine quota spawn floor     = 0.15
    kernel engine quota reserve         = 0.25
    kernel engine quota reserve mode    = observe                    ; observe | enforce | off
    kernel engine quota reserve roles   = chief_of_staff, manager

Dependency-free but for the tables module of the turn-end policy spec. `pairs` is every key in force with its value,
as strings; `roles` is the kernel's own list of role names.
"""
from dataclasses import dataclass

from uhw_kernel.config.configuration_tables import ConfigurationError, get_required_value

SPAWN_FLOOR   = "kernel engine quota spawn floor"
RESERVE       = "kernel engine quota reserve"
RESERVE_MODE  = "kernel engine quota reserve mode"
RESERVE_ROLES = "kernel engine quota reserve roles"
RESERVE_MODES = ( "observe", "enforce", "off" )
QUOTA_KEYS    = ( SPAWN_FLOOR, RESERVE, RESERVE_MODE, RESERVE_ROLES )

@dataclass( frozen=True )
class QuotaSettings:
    """The fields carry the names of `QuotaPolicy`'s in `engine_account.py`, which is built from this record."""
    spawn_floor    : float
    reserve        : float
    reserve_mode   : str
    reserved_roles : tuple

def parse_open_fraction( pairs, key ):
    """
    Ensures: the key's value as a number above 0 and below 1
    Raises : ConfigurationError, naming the key, when it is missing, not a number, or outside that range
    """
    value = get_required_value( pairs, key )
    try:
        number = float( value )
    except ValueError:
        raise ConfigurationError( key, f"not a number: {value!r}" ) from None
    if not 0 < number < 1:
        raise ConfigurationError( key, f"outside the range above 0 and below 1: {value!r}" )
    return number

def parse_reserve_mode( pairs ):
    """Raises: ConfigurationError when the key is missing or its word is not one of the three."""
    word = get_required_value( pairs, RESERVE_MODE ).strip().lower()
    if word not in RESERVE_MODES:
        raise ConfigurationError( RESERVE_MODE, f"not one of the following values [{', '.join( RESERVE_MODES )}]: {word!r}" )
    return word

def parse_reserved_roles( pairs, roles ):
    """Raises: ConfigurationError when the key is missing, names no role, or names a role the kernel does not know."""
    value = get_required_value( pairs, RESERVE_ROLES )
    names = tuple( name.strip() for name in value.split( "," ) )
    if not value.strip() or "" in names:
        raise ConfigurationError( RESERVE_ROLES, f"not a list of at least one role: {value!r}" )
    for name in names:
        if name not in roles:
            raise ConfigurationError( RESERVE_ROLES, f"not a role the kernel knows: {name!r}" )
    return names

def load_quota_settings( pairs, roles ):
    """
    Requires: pairs maps every key in force to its value; roles holds the kernel's role names
    Ensures : a frozen QuotaSettings
    Raises  : ConfigurationError, naming the key, for a missing key, a floor or reserve not above 0 and below 1,
              a mode that is not one of the three words, or a roles list that is empty or names an unknown role
    """
    return QuotaSettings( parse_open_fraction( pairs, SPAWN_FLOOR ), parse_open_fraction( pairs, RESERVE ),
                          parse_reserve_mode( pairs ), parse_reserved_roles( pairs, roles ) )
