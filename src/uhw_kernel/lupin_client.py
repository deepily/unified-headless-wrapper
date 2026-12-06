"""
Send the kernel's startup HTTP request to Lupin for approver accounts.

Sends one `GET /api/tasks/approval-settings` request with the fleet key in the
`X-API-Key` header. The timeout comes from `lupin_connection.read_start_request_timeout`.
The returned `approver_accounts.value` map feeds `check_credential_invariants`.

Connection errors, timeouts, and broken responses raise `LupinUnreachable`, causing
exit code 1 so the unit retries. Non-200 responses or missing approver maps raise
`LupinRefused`, causing exit code 78 so the unit stops retrying.

Nothing from `lupin` is imported. The key is never written into error messages.
"""

import http.client
import json
import socket
import urllib.error
import urllib.request

from uhw_kernel.card_post import KEY_HEADER

APPROVAL_SETTINGS_PATH  = "/api/tasks/approval-settings"
EXIT_START_FAILED       = 1                      # the unit retries it; 78 (a refusal) it never retries
NOT_ADMITTED_STATUSES   = ( 401, 403 )


class LupinUnreachable( Exception ):
    """
    Raised when no usable answer arrives: refused, cut, broken, or too slow.

    The start fails with exit code 1 and the unit retries it.
    """


class LupinRefused( Exception ):
    """
    Lupin answered, and the answer cannot be used.

    The start is refused with exit code 78 and is not retried.
    """


def read_approver_accounts( lupin_url, key, key_file, timeout_seconds, open_url=urllib.request.urlopen ):
    """
    Fetch the approver accounts map from Lupin via a single GET request.

    Requires:
        - lupin_url is `LupinConnection.url` and key is returned by `read_lupin_key`.
        - key_file is `kernel lupin key file` as written.
        - timeout_seconds is returned by `read_start_request_timeout`.
        - open_url is a callable `(request, timeout) -> response`, for tests.

    Ensures:
        - returns the `approver_accounts.value` map from the response as a dict.
        - sends one GET request with no body and never retries.

    Raises:
        - LupinUnreachable when the connection fails, times out within timeout_seconds, or returns a broken HTTP response.
        - LupinRefused when the status is not 200 (for 401 and 403, the message notes the key is not admitted).
        - LupinRefused when a 200 response does not hold `approver_accounts.value` as an object.
    """
    address = lupin_url.rstrip( "/" ) + APPROVAL_SETTINGS_PATH
    request = urllib.request.Request( address, headers={ KEY_HEADER: key }, method="GET" )
    try:
        with open_url( request, timeout=timeout_seconds ) as response:
            status = response.status
            body   = response.read()
    except urllib.error.HTTPError as error:
        raise LupinRefused( build_status_sentence( lupin_url, error.code, key_file ) ) from None
    except ( socket.timeout, TimeoutError ):
        raise LupinUnreachable( f"Lupin at {lupin_url} did not answer within {timeout_seconds} seconds" ) from None
    except urllib.error.URLError as error:
        if isinstance( error.reason, ( socket.timeout, TimeoutError ) ):
            raise LupinUnreachable( f"Lupin at {lupin_url} did not answer within {timeout_seconds} seconds" ) from None
        raise LupinUnreachable( f"Lupin at {lupin_url} is unreachable: {type( error.reason ).__name__}" ) from None
    except ( OSError, http.client.HTTPException ) as error:
        raise LupinUnreachable( f"Lupin at {lupin_url} is unreachable: {type( error ).__name__}" ) from None
    if status != 200:
        raise LupinRefused( build_status_sentence( lupin_url, status, key_file ) )
    try:
        accounts = json.loads( body )[ "approver_accounts" ][ "value" ]
    except ( ValueError, KeyError, TypeError ):
        raise LupinRefused( f"Lupin at {lupin_url} answered 200 but its reply holds no approver_accounts value" ) from None
    if not isinstance( accounts, dict ):
        raise LupinRefused( f"Lupin at {lupin_url} answered 200 but its approver_accounts value is not an object" )
    return accounts


def build_status_sentence( lupin_url, status, key_file ):
    """
    Build the status sentence for a non-200 Lupin response.

    Ensures:
        - returns a sentence with the Lupin URL, HTTP status, and approval settings route
        - appends `: the key in <key_file> is not admitted` for 401 and 403 statuses
        - never includes the key contents

    Raises:
        - nothing
    """
    sentence = f"Lupin at {lupin_url} answered {status} to GET {APPROVAL_SETTINGS_PATH}"
    return sentence + ( f": the key in {key_file} is not admitted" if status in NOT_ADMITTED_STATUSES else "" )
