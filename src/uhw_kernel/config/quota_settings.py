"""
Load the four quota allowance settings from the kernel's settings file.

All four keys are required: spawn floor, reserve, reserve mode, and reserve roles. Spawn floor and reserve must each be above 0 and below 1, with no ordering required between them. Reserve mode accepts `observe`, `enforce`, or `off`, and reserve roles lists known kernel roles. These keys are read at startup and again at admission when the file changes. A bad value stops startup, refuses a spawn, and defers a wake, while turns use the last valid values. `pairs` maps active keys to string values, and `roles` holds the kernel's known role names.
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
    """
    Configuration record used to build `QuotaPolicy` in `engine_account.py`.

    Field names match those of `QuotaPolicy`.
    """
    spawn_floor    : float
    reserve        : float
    reserve_mode   : str
    reserved_roles : tuple

def parse_open_fraction( pairs, key ):
    """
    Parse a configuration value as a number above 0 and below 1.

    Ensures:
        - returns the key's value as a float above 0 and below 1

    Raises:
        - ConfigurationError naming the key when it is missing, not a number, or outside that range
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
    """
    Parse and validate reserved role names from configuration pairs.

    Ensures:
        - Returns a non-empty tuple of stripped role names present in roles.

    Raises:
        - ConfigurationError when the key is missing, names no role, or names a role not in roles.
    """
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
    Build a frozen QuotaSettings from configuration pairs and known roles.

    Requires:
        - pairs maps every key in force to its value.
        - roles holds the kernel's role names.

    Ensures:
        - Returns a frozen QuotaSettings.

    Raises:
        - ConfigurationError naming the key when a key is missing.
        - ConfigurationError naming the key when a floor or reserve is not above 0 and below 1.
        - ConfigurationError naming the key when the mode is not one of the three words.
        - ConfigurationError naming the key when the roles list is empty or names an unknown role.
    """
    return QuotaSettings( parse_open_fraction( pairs, SPAWN_FLOOR ), parse_open_fraction( pairs, RESERVE ),
                          parse_reserve_mode( pairs ), parse_reserved_roles( pairs, roles ) )
