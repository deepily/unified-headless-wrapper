"""
lupin_sender.py: the shared sender (D7 of the plan of stage 2, phase 4, Section D; the plan's Stages 1 and 2 of that section).

One function sends one HTTP request to Lupin: a POST with no body (the reply's post, D1, and the card's post, D4) or a GET (the
inbound catch-up's two fetchers, E4), with the fleet key in the `X-API-Key` header and a time limit. It never raises. What it
gives back is the pair that `reply_post.read_answer` and `card_post.is_posted` read:

    any HTTP answer, from 200 to 299 or not       ( status, reply )   the status of a non-2xx and its body read from `HTTPError`
    an answer whose body is not JSON              ( status, None )
    no answer: refused, too slow, cut mid-read    ( None, None )

`reply` is the answer's body read as JSON. The model is `lupin_client.read_approver_accounts` (an injected `open_url`, a time
limit, each failure mapped), except that this sender keeps the status and the body of a non-2xx answer, so that Card-2's 404 and
`voice.posted`'s `http_status` survive. `send_request_in_thread` awaits the same function off the event loop
(`asyncio.to_thread`), so that a post waiting on its time limit does not freeze every persona's session in the kernel's one process.

The time limit's setting is for planning to name (the plan's "Lupin's side", row 5); until it is named, each caller passes
`timeout_seconds`. Nothing from lupin is imported. The key is sent and never written into a sentence.
"""

import asyncio
import http.client
import json
import urllib.error
import urllib.request

from uhw_kernel.card_post import KEY_HEADER

SENDER_METHODS = ( "GET", "POST" )
NO_ANSWER      = ( None, None )


def send_request( address, headers, method, timeout_seconds, open_url=urllib.request.urlopen, body=None ):
    """
    Send one request to Lupin and give back its status and its reply, never raising.

    Requires:
        - address is the full address with its query string, as `card_post.build_card_request` or
          `reply_post.build_reply_request` returned it (or a fetcher's GET address)
        - headers is the dict those functions returned beside the address; it holds `X-API-Key`
        - method is `GET` or `POST`; timeout_seconds is a positive number
        - open_url is a function( request, timeout ) -> response, for tests
        - body is None, or a JSON-serializable object sent as the request's JSON body with a POST: only the acknowledgement of an
          answer carries one (row 212, ruling 5), and its headers say `Content-Type: application/json`

    Ensures:
        - sends one request, with the body when one is given, and never sends it again
        - returns ( status, reply ) for any HTTP answer, from 200 to 299 or not: for a non-2xx, the status and the body are those
          of the `urllib.error.HTTPError`; reply is the body read as JSON, or None when it cannot be read or is not JSON
        - returns ( None, None ) when no answer came: the connection refused or not made, no answer within timeout_seconds, the
          connection reset or cut while the answer was read, or a broken answer (a bad status line)
        - raises nothing

    Raises:
        - ValueError, before anything is sent, for a method that is neither GET nor POST, headers without `X-API-Key`, or a body
          with a GET
          (a caller's mistake, not a failure of the post)
    """
    if method not in SENDER_METHODS:
        raise ValueError( f"the shared sender sends {' or '.join( SENDER_METHODS )}, not {method!r}" )
    if not isinstance( headers, dict ) or KEY_HEADER not in headers:
        raise ValueError( f"the shared sender's headers hold {KEY_HEADER}" )
    if body is not None and method != "POST": raise ValueError( "only a POST carries a body" )
    data    = json.dumps( body ).encode( "utf-8" ) if body is not None else None
    request = urllib.request.Request( address, data=data, headers=headers, method=method )
    try:
        with open_url( request, timeout=timeout_seconds ) as response:
            status = response.status
            body   = response.read()
    except urllib.error.HTTPError as error:
        return error.code, read_error_reply( error )
    except ( OSError, http.client.HTTPException, ValueError ):            # URLError, timeouts and resets are OSError
        return NO_ANSWER
    return status, read_json_reply( body )


async def send_request_in_thread( address, headers, method, timeout_seconds, open_url=urllib.request.urlopen, body=None ):
    """
    Await `send_request` off the event loop.

    Requires:
        - the arguments are those of `send_request`

    Ensures:
        - returns what `send_request` returns, having run it in a worker thread (`asyncio.to_thread`), so that the event loop
          serves every other session while this request waits on its time limit
    """
    return await asyncio.to_thread( send_request, address, headers, method, timeout_seconds, open_url, body )


def read_error_reply( error ):
    """
    Requires:
        - error is a `urllib.error.HTTPError`, the answer of a non-2xx status

    Ensures:
        - returns its body read as JSON, or None when the body cannot be read (cut, reset, absent) or is not JSON
    """
    try:
        body = error.read()
    except ( OSError, http.client.HTTPException, ValueError, AttributeError ):
        return None
    return read_json_reply( body )


def read_json_reply( body ):
    """
    Requires:
        - body is the bytes of an answer, or None

    Ensures:
        - returns the body read as JSON, or None when it is None, empty, not UTF-8 or not JSON
    """
    if not body: return None
    try:
        return json.loads( body )
    except ( ValueError, TypeError ):
        return None
