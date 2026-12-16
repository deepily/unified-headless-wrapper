"""
The reader of the owed set: a persona's owed task rows, read from Lupin's task store.

One GET, no retry, in the shape of `lupin_client.read_approver_accounts`, beside which it sits. Standard library only.
The caller maps either exception to `None`, which `turn_end.evaluate_owed` reads as `unknown`: no poke, no idle card, a retry at the next tick.
"""
import http.client
import json
import socket
import urllib.error
import urllib.parse
import urllib.request

from uhw_kernel.card_post import KEY_HEADER
from uhw_kernel.lupin_client import LupinRefused, LupinUnreachable

OWED_PATH  = "/api/tasks"                 # Lupin's task list; `owed_only=true` selects the owed set, computed by Lupin
ROW_LIMIT  = 500                          # the route's greatest page
ROW_FIELDS = ( "id", "status", "title" )  # what `evaluate_owed` reads of a row


def build_owed_address( lupin_url, persona_key ):
    """
    Build the address of the one GET for a persona's owed rows.

    Requires:
        - persona_key is the canonical key of the persona's voice persona, as the task store keeps an owner

    Ensures:
        - returns the address of one GET for that persona's owed rows, at most 500 of them, in the short form of a row

    Raises:
        - ValueError for a blank key: Lupin reads a blank owner as no filter and would answer with every persona's owed rows
    """
    if not isinstance( persona_key, str ) or not persona_key.strip():
        raise ValueError( "the owed set is read for one persona: the owner's key is blank" )
    query = urllib.parse.urlencode( { "owner_persona": persona_key.strip(), "owed_only": "true", "terse": "true", "limit": ROW_LIMIT } )
    return lupin_url.rstrip( "/" ) + OWED_PATH + "?" + query


def read_owed_rows( body ):
    """
    Read the owed rows from the body of a 200 response.

    Requires:
        - body is the bytes of a 200 response

    Ensures:
        - returns `( rows, has_more )`: each row `{ id, status, title }`, in Lupin's order; has_more is True when Lupin holds more than it sent

    Raises:
        - LupinRefused when the body is not JSON, holds no list `tasks`, or a row has no `id`
    """
    try:
        document = json.loads( body )
    except ( ValueError, TypeError ):
        raise LupinRefused( "Lupin's answer for the owed set is not JSON" ) from None
    tasks = document.get( "tasks" ) if isinstance( document, dict ) else None
    if not isinstance( tasks, list ):
        raise LupinRefused( "Lupin's answer for the owed set holds no list of tasks" )
    rows = []
    for task in tasks:
        if not isinstance( task, dict ) or not task.get( "id" ):
            raise LupinRefused( "Lupin's answer for the owed set holds a row with no id" )
        rows.append( { field: task.get( field, "" ) for field in ROW_FIELDS } )
    return rows, bool( document.get( "has_more" ) )


def read_owed_set( lupin_url, key, persona_key, timeout_seconds, open_url=urllib.request.urlopen ):
    """
    Fetch one persona's owed task rows from Lupin with a single GET.

    Requires:
        - key is the kernel's one Lupin key, as `read_lupin_key` returns it
        - open_url is a callable `( request, timeout ) -> response`, for tests

    Ensures:
        - returns `( rows, has_more )` as `read_owed_rows` does; an empty list is a persona that owes nothing
        - sends one GET with no body and never retries

    Raises:
        - ValueError for a blank persona key; nothing is sent
        - LupinUnreachable when the connection fails, times out, or returns a broken HTTP response
        - LupinRefused when the status is not 200, or the body is not the owed set
    """
    request = urllib.request.Request( build_owed_address( lupin_url, persona_key ), headers={ KEY_HEADER: key }, method="GET" )
    try:
        with open_url( request, timeout=timeout_seconds ) as response:
            status, body = response.status, response.read()
    except urllib.error.HTTPError as error:
        raise LupinRefused( f"Lupin at {lupin_url} answered {error.code} for the owed set" ) from None
    except ( socket.timeout, TimeoutError ):
        raise LupinUnreachable( f"Lupin at {lupin_url} did not answer within {timeout_seconds} seconds" ) from None
    except ( urllib.error.URLError, OSError, http.client.HTTPException ) as error:
        raise LupinUnreachable( f"Lupin at {lupin_url} could not be reached: {type( error ).__name__}" ) from None
    if status != 200:
        raise LupinRefused( f"Lupin at {lupin_url} answered {status} for the owed set" )
    return read_owed_rows( body )


def read_owed_set_or_none( lupin_url, key, persona_key, timeout_seconds, open_url=urllib.request.urlopen ):
    """
    Read what the turn-end verdict is given.

    Ensures:
        - returns the rows, or None when Lupin could not be reached, refused, or the persona's key is blank: the verdict is then `unknown`
        - a set Lupin cut short is returned as it came: the persona owes work either way

    Raises:
        - nothing
    """
    try:
        return read_owed_set( lupin_url, key, persona_key, timeout_seconds, open_url )[ 0 ]
    except ( LupinUnreachable, LupinRefused, ValueError ):
        return None
