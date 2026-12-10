"""
Send single HTTP GET or POST requests to Lupin and return status-reply pairs.

`send_request` sends one request with `X-API-Key` and a caller-supplied timeout.
It returns `(status, reply)` for any HTTP response, including non-2xx
`HTTPError` bodies parsed as JSON. Non-JSON bodies yield `(status, None)`, and
network or timeout errors yield `(None, None)`. `send_request_in_thread` runs
`send_request` via `asyncio.to_thread` to keep the event loop responsive. This
module imports nothing from Lupin and never logs the API key.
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
    Send one HTTP request to Lupin and return its status and parsed JSON reply.

    Requires:
        - address is the full URL with its query string.
        - headers is a dict containing `X-API-Key`.
        - method is `GET` or `POST`, and timeout_seconds is a positive number.
        - open_url is a callable taking (request, timeout) and returning a response.
        - body is None or a JSON-serializable object for POST requests. When set, headers include `Content-Type: application/json`.

    Ensures:
        - sends the request once without retrying.
        - returns (status, reply) for any HTTP response, including non-2xx errors from `urllib.error.HTTPError`.
        - reply is the decoded JSON body, or None if unreadable or not valid JSON.
        - returns (None, None) on network errors, timeouts, connection resets, or malformed responses.

    Raises:
        - ValueError before sending if method is not `GET` or `POST`, headers lacks `X-API-Key`, or body is given with `GET`.
        - TypeError before sending if body cannot be written as JSON.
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
