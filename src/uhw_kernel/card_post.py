"""
Build Lupin card notification requests and read the target owner address.

The setting `kernel lupin owner file` names a file containing the recipient address sent
as `target_user`. Cards are sent to `/api/notify` under `kernel@lupin.deepily.ai` with no
title or `kernel_event` marker. All other fields use Lupin's defaults. The start's and the stop's cards
ask Lupin not to ring: their query sends `suppress_ding` as a sixth field (planning's row 302). Query parameters
carry the card fields, and `X-API-Key` carries the API key. A card is considered posted
only when the status is 200 to 299 and `delivered` is true. Cards match the dict returned
by `manager_advice.build_human_card`. This module uses the standard library only.
"""
import os
from urllib.parse import urlencode

LUPIN_OWNER_FILE = "kernel lupin owner file"
KERNEL_SENDER    = "kernel@lupin.deepily.ai"
CARD_FIELDS      = ( "message", "priority", "type" )
SUPPRESS_DING    = "suppress_ding"                    # the notification door's flag (lupin, `cosa/rest/routers/notifications.py`)
NOTIFY_PATH      = "/api/notify"
KEY_HEADER       = "X-API-Key"

def read_owner_address( path ):
    """
    Read the single owner address from the configured owner file.

    Requires:
        - `path` is the `kernel lupin owner file` setting value from lupin's reader.

    Ensures:
        - Returns the single address in the file without surrounding whitespace or a byte-order mark.

    Raises:
        - ValueError when `path` is blank or not absolute after expanding `~`. The message names the setting.
        - ValueError when the file cannot be read or lacks a single valid address. A valid address has one `@`, text on both sides, and no whitespace. The message names the setting and file, never the file's content.
    """
    if not isinstance( path, str ) or path.strip() == "":
        raise ValueError( f"{LUPIN_OWNER_FILE}: blank: the owner file's path is required" )
    full = os.path.expanduser( path.strip() )
    if not os.path.isabs( full ):
        raise ValueError( f"{LUPIN_OWNER_FILE}: not a full path once `~` is expanded: {path.strip()!r}" )
    try:
        with open( full, encoding="utf-8-sig" ) as handle: address = handle.read().strip()
    except OSError as error:
        raise ValueError( f"{LUPIN_OWNER_FILE}: cannot read {full}: {type( error ).__name__}" ) from None
    name, at, host = address.partition( "@" )
    if address == "" or any( character.isspace() for character in address ) or not at or "@" in host or name == "" or host == "":
        raise ValueError( f"{LUPIN_OWNER_FILE}: {full} does not hold one address" )
    return address

def silence_card( card ):
    """
    Return a copy of a card that asks Lupin not to ring.

    Requires:
        - `card` is a dict of the card's fields.

    Ensures:
        - Returns a new dict holding `card`'s fields and `suppress_ding` set to True.
        - Leaves `card` itself unchanged.

    Raises:
        - nothing
    """
    return { **card, SUPPRESS_DING: True }

def build_card_query( card, owner_address ):
    """
    Build the query dict the kernel sends for a notification card.

    Requires:
        - `card` contains `message`, `priority`, and `type`, each a non-blank string, and nothing else but, at most, `suppress_ding` set to True.
        - `owner_address` is a non-blank string, such as the value returned by `read_owner_address`.

    Ensures:
        - Returns a dict with `message`, `priority`, `type`, `target_user`, and `sender_id` in that order.
        - A silenced card's query ends with a sixth field, `suppress_ding`, the text `true`; any other card's query has no such field.
        - Omits `title`, `payload`, and all other fields so Lupin uses its defaults.

    Raises:
        - ValueError when `card` has missing, extra, blank, or non-string fields.
        - ValueError when `card` holds `suppress_ding` with any value but True.
        - ValueError when `owner_address` is blank or not a string.
    """
    if set( card ) - { SUPPRESS_DING } != set( CARD_FIELDS ):
        raise ValueError( f"a card holds {', '.join( CARD_FIELDS )}, not {', '.join( sorted( map( str, card ) ) )}" )
    if SUPPRESS_DING in card and card[ SUPPRESS_DING ] is not True:
        raise ValueError( f"a card's {SUPPRESS_DING}, when present, is True" )
    for field in CARD_FIELDS:
        if not isinstance( card[ field ], str ) or card[ field ].strip() == "":
            raise ValueError( f"a card's {field} is a text that is not blank" )
    if not isinstance( owner_address, str ) or owner_address.strip() == "":
        raise ValueError( "a card's target_user is a text that is not blank" )
    query = { field: card[ field ] for field in CARD_FIELDS }
    query[ "target_user" ] = owner_address
    query[ "sender_id" ]   = KERNEL_SENDER
    if SUPPRESS_DING in card: query[ SUPPRESS_DING ] = "true"
    return query

def build_card_request( lupin_url, card, owner_address, key ):
    """
    Build the URL and headers for the POST request that posts a card.

    Requires:
        - lupin_url is the kernel Lupin URL returned by lupin_connection.load_lupin_connection.
        - key is the key returned by read_lupin_key.

    Ensures:
        - returns an (address, headers) tuple for the POST request.
        - the request has no body.

    Raises:
        - nothing
    """
    return f"{lupin_url.rstrip( '/' )}{NOTIFY_PATH}?{urlencode( build_card_query( card, owner_address ) )}", { KEY_HEADER: key }

def is_posted( status, reply ):
    """
    Return True when a card post succeeded and was delivered.

    Lupin answers 200 with `delivered` false for a disconnected human. That card is not posted.

    Requires:
        - `status` is the answer's status code, or None when there was no answer.
        - `reply` is the answer's JSON body, or None when it could not be read.

    Ensures:
        - Returns True only for an integer `status` from 200 to 299 whose `reply` dict has `delivered` set to True.

    Raises:
        - nothing
    """
    if not isinstance( status, int ) or isinstance( status, bool ) or not 200 <= status <= 299: return False
    return isinstance( reply, dict ) and reply.get( "delivered" ) is True
