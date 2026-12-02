"""Where Lupin is and which key file the kernel sends: two required settings, and the key read from its file.

Rulings of 2026-11-23 (rows 129, 9 and 16 of "Outstanding actions"), decisions 1 and 2, and of 2026-11-24 (rows 133
and 136), decisions 8 to 13:
  8   the two constants that hold the settings' names are the settings' own words: LUPIN_URL, LUPIN_KEY_FILE
  9   the address is `http` or `https` and a host; a port is optional and, when written, a whole number from 1 to
      65535; the host is lowered in case; nothing follows the port; every malformed address is refused by the setting's
      name, and an address that holds an `@` is never repeated in a refusal
  10  `~` is expanded in the key file's path, which must then be a full path
  11  the file holds one key with no white space inside it; a byte-order mark and the white space around it are removed
  12  the words of each refusal
  13  both settings are read once, at the kernel's start
The standard library and `configuration_tables.py` only.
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


def load_lupin_connection( pairs ):
    """
    Requires: pairs maps each kernel key to its value as text (lupin's reader has already expanded `$NAME` in it)
    Ensures : the server's address as scheme, host in lower case and the port when one was written, with nothing
              after it; and the key file's full path, `~` expanded
    Raises  : ConfigurationError, naming the key, when either is missing (neither has a default, so no kernel reaches
              a server by omission); when the address holds an `@`, is not `http` or `https` with a host, has a port
              that is not a whole number from 1 to 65535, or carries anything after the port; when the path is blank
              or is not a full path once `~` is expanded. The kernel does not start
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
    key_file = get_required_value( pairs, LUPIN_KEY_FILE ).strip()
    if not key_file:
        raise ConfigurationError( LUPIN_KEY_FILE, "blank: the key file's path is required" )
    key_file = os.path.expanduser( key_file )
    if not os.path.isabs( key_file ):
        raise ConfigurationError( LUPIN_KEY_FILE, f"not a full path once `~` is expanded: {key_file!r}" )
    return LupinConnection( f"{parts.scheme}://{host}" + ( "" if port is None else f":{int( port[ 1: ] )}" ), key_file )


def read_lupin_key( connection ):
    """
    Ensures: the key, with a byte-order mark and the white space around it removed; it is returned and never logged
    Raises : ConfigurationError, naming the key-file key and the path (never the file's content), when the file
             cannot be read, holds nothing, or holds white space or a control character inside the key (two lines,
             a space): the request header that carries the key cannot. The kernel does not start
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
