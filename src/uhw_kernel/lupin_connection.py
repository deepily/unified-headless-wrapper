"""
Load Lupin connection settings and read the kernel's key from its file.

Reads `LUPIN_URL`, `LUPIN_KEY_FILE`, and `START_REQUEST_TIMEOUT` once at kernel start.
Validates `http` or `https` addresses with optional ports, never echoing addresses containing `@` in errors.
Expands `~` to an absolute key-file path and strips any byte-order mark and surrounding whitespace from the key.
Depends only on the standard library and `configuration_tables.py`.
"""
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from uhw_kernel.config.configuration_tables import ConfigurationError, get_required_value

LUPIN_URL      = "kernel lupin url"
LUPIN_KEY_FILE = "kernel lupin key file"
URL_SCHEMES    = ( "http", "https" )


@dataclass( frozen=True )
class LupinConnection:
    """The Lupin server the kernel speaks to, and the file that holds the key it sends."""
    url      : str
    key_file : str


def read_key_file_path( pairs ):
    """
    Read `kernel lupin key file` as a full path.

    Requires:
        - `pairs` maps each kernel key to its text value, with `$NAME` already expanded.

    Ensures:
        - Returns the path, stripped, with `~` and `~account` expanded.
        - Reads nothing but `pairs` and the account's home; no file is opened.

    Raises:
        - ConfigurationError naming the key when it is missing, blank, or not absolute after `~` expansion.
    """
    key_file = get_required_value( pairs, LUPIN_KEY_FILE ).strip()
    if not key_file:
        raise ConfigurationError( LUPIN_KEY_FILE, "blank: the key file's path is required" )
    key_file = os.path.expanduser( key_file )
    if not os.path.isabs( key_file ):
        raise ConfigurationError( LUPIN_KEY_FILE, f"not a full path once `~` is expanded: {key_file!r}" )
    return key_file


def load_lupin_connection( pairs ):
    """
    Load and validate the Lupin server address and key file path.

    Requires:
        - `pairs` maps each kernel key to its text value, with `$NAME` already expanded.

    Ensures:
        - Returns a `LupinConnection` with the normalized server address and expanded key file path.
        - The address has the scheme, lowercase host, and optional port, with nothing after it.
        - The key file path is absolute with `~` expanded.

    Raises:
        - ConfigurationError naming the key when either key is missing; neither has a default.
        - ConfigurationError when the address contains `@` or is not `http` or `https` with a host.
        - ConfigurationError when the port is not an integer from 1 to 65535.
        - ConfigurationError when the address carries anything after the port.
        - ConfigurationError when the key file path is blank or not absolute after `~` expansion.
    """
    url = get_required_value( pairs, LUPIN_URL ).strip()
    if "@" in url:
        raise ConfigurationError( LUPIN_URL, "the address carries a credential; the key goes in the key file" )
    try:
        parts = urlsplit( url )
    except ValueError:
        parts = None
    plain = all( character.isprintable() and not character.isspace() for character in url )
    found = parts and plain and re.fullmatch( r"(\[[0-9a-f:.]+\]|[a-z0-9][a-z0-9._-]*)(:.*)?", parts.netloc.lower() )
    if not found or parts.scheme not in URL_SCHEMES:
        raise ConfigurationError( LUPIN_URL, f"not an http or https address with a host: {url!r}" )
    host, port = found.group( 1 ), found.group( 2 )
    if port is not None and not ( re.fullmatch( r":[0-9]+", port ) and 1 <= int( port[ 1: ] ) <= 65535 ):
        raise ConfigurationError( LUPIN_URL, f"the port is not a whole number from 1 to 65535: {url!r}" )
    if parts.path not in ( "", "/" ) or "?" in url or "#" in url:
        raise ConfigurationError( LUPIN_URL, f"the address carries more than scheme, host and port: {url!r}" )
    key_file = read_key_file_path( pairs )
    return LupinConnection( f"{parts.scheme}://{host}" + ( "" if port is None else f":{int( port[ 1: ] )}" ), key_file )


def read_lupin_key( connection ):
    """
    Read and validate the Lupin key from the connection's key file.

    The key is returned and never logged. Error messages name the key-file setting and path, never the file content.

    Ensures:
        - Returns the key with any leading byte-order mark and surrounding whitespace removed.

    Raises:
        - ConfigurationError when the file cannot be read or decoded.
        - ConfigurationError when the file is empty.
        - ConfigurationError when the key contains internal whitespace or control characters, which the request header cannot carry.
    """
    try:
        with open( connection.key_file, encoding="utf-8-sig" ) as handle:
            key = handle.read().strip()
    except ( OSError, UnicodeDecodeError ) as error:
        raise ConfigurationError( LUPIN_KEY_FILE, f"cannot read {connection.key_file}: {type( error ).__name__}" ) from None
    if not key:
        raise ConfigurationError( LUPIN_KEY_FILE, f"{connection.key_file} is empty" )
    if not all( character.isprintable() and not character.isspace() for character in key ):
        raise ConfigurationError( LUPIN_KEY_FILE, f"{connection.key_file} holds white space or a control character inside the key" )
    return key


# ---- added by the Phase 1 spec's amendment of 2026-12-01 (row 188): the third setting of this module's family ----

START_REQUEST_TIMEOUT = "kernel lupin start request timeout seconds"
START_REQUEST_LEAST   = 1
START_REQUEST_MOST    = 60


def read_start_request_timeout( pairs ):
    """
    Requires:
        - pairs maps every kernel setting to its text

    Ensures:
        - returns `kernel lupin start request timeout seconds` as a whole number from 1 to 60

    Raises:
        - ConfigurationError, naming the setting, when it is absent, blank, not a whole number, or outside 1 to 60
    """
    value = get_required_value( pairs, START_REQUEST_TIMEOUT ).strip()
    if value == "":
        raise ConfigurationError( START_REQUEST_TIMEOUT, "blank: the key is required" )
    if not value.isascii() or not value.isdigit():
        raise ConfigurationError( START_REQUEST_TIMEOUT, f"not a whole number: {value!r}" )
    number = int( value )
    if number < START_REQUEST_LEAST: raise ConfigurationError( START_REQUEST_TIMEOUT, f"below {START_REQUEST_LEAST}: {value!r}" )
    if number > START_REQUEST_MOST:  raise ConfigurationError( START_REQUEST_TIMEOUT, f"above {START_REQUEST_MOST}: {value!r}" )
    return number
