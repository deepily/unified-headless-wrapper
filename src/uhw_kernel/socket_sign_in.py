"""
The rulings of 2026-12-04 on what the kernel signs in with to hold a persona's socket (row 210 of "Outstanding actions"), as code.

Standard library only. The kernel signs in to Lupin with the service sign-in the host already holds: one section of
`~/.lupin/config`, named by the setting `kernel lupin sign in section`. Nothing here opens a file or a connection; the caller does.

  read_sign_in             the section's address and password, or the sentence of a refused start
  find_sign_in_fault       the checks of the start: not the owner's account, not an approver's
  classify_sign_in_answer  accepted, refused (stop) or away (retry)
  SignInGate               one for the kernel: closed by the first refusal, opened only by a new read of the settings
  build_auth_message       the socket's first message, four fields
"""
import configparser
import re

SETTING       = "kernel lupin sign in section"
SECTION_FORM  = re.compile( r"^[a-z0-9]+(-[a-z0-9]+)*$" )
ACCEPTED, REFUSED, AWAY = "accepted", "refused", "away"
REFUSED_STATUSES        = ( 401, 403, 429 )            # a wrong address or password, a forbidden account, a locked account
SUBSCRIBED_EVENTS       = [ "notification_queue_update" ]


def read_sign_in( config_text, section ):
    """
    Requires:
        - config_text is the text of `~/.lupin/config`; section is the value of `kernel lupin sign in section`

    Ensures:
        - returns ( ( address, password ), None ) when the section exists and holds both, the address in lower case
        - else ( None, sentence ): one sentence for the refused start, which never holds the password
    """
    if not section or not SECTION_FORM.match( section ):
        return None, f"The setting '{SETTING}' must name a section of ~/.lupin/config in lowercase letters, digits and single hyphens."
    parser = configparser.ConfigParser()
    try:
        parser.read_string( config_text )
    except configparser.Error:
        return None, "~/.lupin/config cannot be read as a settings file."
    if section not in parser:
        return None, f"~/.lupin/config has no section [{section}], which '{SETTING}' names."
    address, password = parser[ section ].get( "email", "" ).strip(), parser[ section ].get( "password", "" ).strip()
    if not address or not password:
        return None, f"Section [{section}] of ~/.lupin/config must hold both an email and a password."
    return ( address.lower(), password ), None


def find_sign_in_fault( address, owner_address, approver_accounts ):
    """
    Requires:
        - address is the sign-in's; owner_address is the address the owner file names; approver_accounts is the server's effective map

    Ensures:
        - None when the account is neither the owner's nor an approver's; else one sentence for the refused start
    """
    address = address.strip().lower()
    if address == ( owner_address or "" ).strip().lower():
        return "The kernel's sign-in is the owner's own account: the socket's account must never be the owner's."
    if address in { str( account ).strip().lower() for account in approver_accounts }:
        return f"The kernel's sign-in ({address}) is on Lupin's approver map: remove it from the map or name another section."
    return None


def classify_sign_in_answer( http_status, has_token ):
    """
    Requires:
        - http_status is the answer's status, or None when Lupin gave none (refused connection, timeout, reset)

    Ensures:
        - ACCEPTED for a 2xx answer that holds a token
        - REFUSED for 401, 403 and 429: the sign-in is not tried again
        - AWAY for everything else, a 2xx answer with no token among them: retried on the reconnect schedule, for ever
    """
    if http_status is not None and 200 <= http_status <= 299 and has_token: return ACCEPTED
    if http_status in REFUSED_STATUSES: return REFUSED
    return AWAY


class SignInGate:
    """
    One for the kernel, shared by every persona's socket, since they share one account.

    Ensures:
        - `may_try()` is True until a refusal is noted, and False from then on
        - `note_answer` returns True exactly once for a run of refusals: the caller posts one card and writes one record
        - `reset()` opens the gate again; the caller calls it when the kernel reads its settings anew
    """

    def __init__( self ):
        self.refused_status = None

    def may_try( self ):
        return self.refused_status is None

    def note_answer( self, outcome, http_status=None ):
        if outcome != REFUSED or self.refused_status is not None: return False
        self.refused_status = http_status
        return True

    def reset( self ):
        self.refused_status = None


def build_refusal_card( section, http_status ):
    """Ensures: the one sentence of Rick's card; it holds neither the address nor the password."""
    return ( f"Lupin refused the kernel's sign-in (HTTP {http_status}), so no persona can hear Lupin. "
             f"Correct section [{section}] of ~/.lupin/config, then restart the kernel." )


def build_auth_message( token, session_id ):
    """Ensures: the socket's first message, the four fields lupin's listener sends."""
    return { "type": "auth_request", "token": token, "session_id": session_id, "subscribed_events": list( SUBSCRIBED_EVENTS ) }
