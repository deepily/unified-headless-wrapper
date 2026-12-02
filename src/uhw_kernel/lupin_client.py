"""
lupin_client.py: the kernel's first HTTP request to Lupin (open decision 6a, ruled 2026-12-01; the Phase 1 spec's amendment of
2026-12-01, row 188; credential exposure spec, Section 4.4; exit-criteria and switch-over spec, amendment of 2026-11-23).

One request, `GET /api/tasks/approval-settings`, with the fleet key in the `X-API-Key` header, waiting no longer than
`kernel lupin start request timeout seconds` (read by `lupin_connection.read_start_request_timeout`). Lupin answers `{ "approver_accounts": { "value": { login: persona }, "source": ... }, ... }`;
the map under `value` feeds `check_credential_invariants`. How a start fails (the unit carries `RestartPreventExitStatus=78`):

    the connection is refused or cannot be made, a broken answer      LupinUnreachable   exit code 1, the unit starts the kernel again
    no answer within the setting's seconds                            LupinUnreachable   exit code 1
    an answer but 200, or a 200 that holds no approver map            LupinRefused       exit code 78, not retried

Nothing from lupin is imported. The key is sent and never written into a sentence.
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
    """No usable answer came: refused, cut, broken or too slow. The start fails with exit code 1 and the unit retries it."""


class LupinRefused( Exception ):
    """Lupin answered, and the answer cannot be used. The start is refused with exit code 78 and is not retried."""


def read_approver_accounts( lupin_url, key, key_file, timeout_seconds, open_url=urllib.request.urlopen ):
    """
    Requires:
        - lupin_url is `LupinConnection.url`; key is what `read_lupin_key` returned; key_file is `kernel lupin key file` as written
        - timeout_seconds is `read_start_request_timeout`'s answer; open_url is a function( request, timeout ) -> response, for tests

    Ensures:
        - returns the map under the answer's `approver_accounts.value`, as a dict
        - sends one GET and no body; never retries

    Raises:
        - LupinUnreachable when the connection is refused or cannot be made, when no answer comes within timeout_seconds, or
          when the answer is broken (`http.client.HTTPException`: a cut body, a bad status line)
        - LupinRefused when the status is not 200 (for 401 and 403 the sentence adds that the key is not admitted), or when the
          200 does not hold `approver_accounts.value` as an object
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
    Ensures:
        - returns the sentence for an answer but 200: the server, the status and the route; for 401 and 403 only, followed by
          `: the key in <key file> is not admitted`; the key itself is never written
    """
    sentence = f"Lupin at {lupin_url} answered {status} to GET {APPROVAL_SETTINGS_PATH}"
    return sentence + ( f": the key in {key_file} is not admitted" if status in NOT_ADMITTED_STATUSES else "" )
