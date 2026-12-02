"""What the kernel adds to a card before it posts it to Lupin, and where it learns whom the card is for.

Rulings of 2026-11-30 (row 114 of "Outstanding actions"):
  1  a required setting, `kernel lupin owner file`, names a file that holds the address of the human the kernel's
     posts are for; every post the kernel makes to `/api/notify` carries it as `target_user`
  2  the kernel posts its cards under a name of its own, `kernel@lupin.deepily.ai`
  3  a card has no title
  4  a card is not marked `kernel_event`
  5  every other field is left at Lupin's default; the fields travel in the query string, the key in `X-API-Key`
and of the same day (row 175), on the details of the first writing:
  1  a card is posted only when the answer is from 200 to 299 and its reply says `delivered` is true
  3  each of the owner file's four refusals is a refusal of the setting; a file that cannot be read is refused in the
     key file's words
  4  a card built with no owner address is refused before anything is sent
  5  what the owner file may hold is checked loosely: one text, no white space, one `@`, something on each side
The standard library only. `card` is what `manager_advice.build_human_card` returns.
"""
import os
from urllib.parse import urlencode

LUPIN_OWNER_FILE = "kernel lupin owner file"
KERNEL_SENDER    = "kernel@lupin.deepily.ai"
CARD_FIELDS      = ( "message", "priority", "type" )
NOTIFY_PATH      = "/api/notify"
KEY_HEADER       = "X-API-Key"

def read_owner_address( path ):
    """
    Requires: path is the value of `kernel lupin owner file` as lupin's reader returned it
    Ensures : the one address the file holds, without the white space or the byte-order mark around it
    Raises  : ValueError naming the setting for a path that is blank or not a full path once `~` is expanded;
              ValueError naming the setting and the file, and never the file's content, for a file that cannot be
              read or holds anything but one address (no white space inside it, one `@`, something on each side)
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

def build_card_query( card, owner_address ):
    """
    Requires: card holds `message`, `priority` and `type`, each a text that is not blank, and nothing else;
              owner_address is what `read_owner_address` returned
    Ensures : the five fields the kernel sends, in order: the card's three, `target_user` and `sender_id`; no title,
              no `payload`, and no other field, so that each is Lupin's default
    Raises  : ValueError for a card with a field missing, blank or not text, or with a field that is not one of the
              three; ValueError for an owner address that is blank or not text
    """
    if set( card ) != set( CARD_FIELDS ):
        raise ValueError( f"a card holds {', '.join( CARD_FIELDS )}, not {', '.join( sorted( map( str, card ) ) )}" )
    for field in CARD_FIELDS:
        if not isinstance( card[ field ], str ) or card[ field ].strip() == "":
            raise ValueError( f"a card's {field} is a text that is not blank" )
    if not isinstance( owner_address, str ) or owner_address.strip() == "":
        raise ValueError( "a card's target_user is a text that is not blank" )
    query = { field: card[ field ] for field in CARD_FIELDS }
    query[ "target_user" ] = owner_address
    query[ "sender_id" ]   = KERNEL_SENDER
    return query

def build_card_request( lupin_url, card, owner_address, key ):
    """
    Requires: lupin_url is `kernel lupin url` as `lupin_connection.load_lupin_connection` returned it; key is the
              key `read_lupin_key` returned
    Ensures : ( address, headers ) of the one POST request that posts the card; the request has no body
    """
    return f"{lupin_url.rstrip( '/' )}{NOTIFY_PATH}?{urlencode( build_card_query( card, owner_address ) )}", { KEY_HEADER: key }

def is_posted( status, reply ):
    """
    Requires: status is the answer's status code, or None when there was no answer; reply is the answer's body read
              as JSON, or None when it could not be
    Ensures : True only for an answer from 200 to 299 whose reply says `delivered` is true. Lupin answers 200 with
              `delivered` false for a human who is not connected, and that card is not posted
    """
    if not isinstance( status, int ) or isinstance( status, bool ) or not 200 <= status <= 299: return False
    return isinstance( reply, dict ) and reply.get( "delivered" ) is True
