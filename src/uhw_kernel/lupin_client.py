"""
lupin_client.py: the kernel's first HTTP request to Lupin (open decision 6a, ruled 2026-12-01; credential exposure spec,
Section 4.4 and its amendment of 2026-11-30; exit-criteria and switch-over spec, amendment of 2026-11-23).

One request, `GET /api/tasks/approval-settings`, with the fleet key in the `X-API-Key` header and a time limit. Its answer,
the effective approver map (`approver_accounts`: login email to approver persona), feeds `check_credential_invariants`.
A Lupin that is unreachable, does not answer in time, or answers anything but 200 with that map is a refusal of the
start: exit code 78, not retried (open decision 6a-ii; systemd restarts the service). Nothing from lupin is imported.

The time limit is a constant of this module, not a setting: no spec rules a setting for it, and the rulings say a refusal
needs no retry setting. The key is sent and never written into a sentence.
"""

import json
import socket
import urllib.error
import urllib.request

from uhw_kernel.card_post import KEY_HEADER

APPROVAL_SETTINGS_PATH  = "/api/tasks/approval-settings"
REQUEST_TIMEOUT_SECONDS = 10


class LupinRefused( Exception ):
    """Lupin cannot be used at the start; the text is the sentence the operator reads. The kernel does not start."""


def read_approver_accounts( lupin_url, key, timeout_seconds=REQUEST_TIMEOUT_SECONDS, open_url=urllib.request.urlopen ):
    """
    Requires:
        - lupin_url is `LupinConnection.url`; key is what `read_lupin_key` returned
        - timeout_seconds is a positive number; open_url is a function( request, timeout ) answering a response, for tests

    Ensures:
        - returns the answer's `approver_accounts` map, as a dict
        - sends one GET and no body; never retries

    Raises:
        - LupinRefused when Lupin is unreachable, times out, answers a status other than 200, or answers 200 with a reply
          that is not JSON holding an `approver_accounts` object
    """
    address = lupin_url.rstrip( "/" ) + APPROVAL_SETTINGS_PATH
    request = urllib.request.Request( address, headers={ KEY_HEADER: key }, method="GET" )
    try:
        with open_url( request, timeout=timeout_seconds ) as response:
            status = response.status
            body   = response.read()
    except urllib.error.HTTPError as error:
        raise LupinRefused( f"Lupin at {lupin_url} answered {error.code} to GET {APPROVAL_SETTINGS_PATH}" ) from None
    except ( socket.timeout, TimeoutError ):
        raise LupinRefused( f"Lupin at {lupin_url} did not answer within {timeout_seconds} seconds" ) from None
    except urllib.error.URLError as error:
        if isinstance( error.reason, ( socket.timeout, TimeoutError ) ):
            raise LupinRefused( f"Lupin at {lupin_url} did not answer within {timeout_seconds} seconds" ) from None
        raise LupinRefused( f"Lupin at {lupin_url} is unreachable: {type( error.reason ).__name__}" ) from None
    except OSError as error:
        raise LupinRefused( f"Lupin at {lupin_url} is unreachable: {type( error ).__name__}" ) from None
    if status != 200:
        raise LupinRefused( f"Lupin at {lupin_url} answered {status} to GET {APPROVAL_SETTINGS_PATH}" )
    try:
        accounts = json.loads( body )[ "approver_accounts" ]
    except ( ValueError, KeyError, TypeError ):
        raise LupinRefused( f"Lupin at {lupin_url} answered 200 but its reply holds no approver_accounts" ) from None
    if not isinstance( accounts, dict ):
        raise LupinRefused( f"Lupin at {lupin_url} answered 200 but its approver_accounts is not an object" )
    return accounts
