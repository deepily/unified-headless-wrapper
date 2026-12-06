"""
Decides how the kernel signs in to Lupin to hold a persona's socket.

Uses only the standard library and performs no file or network I/O.
The kernel signs in with a service account from `~/.lupin/config`, named by `kernel lupin sign in section`.
Callers read files and open connections themselves.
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
    Read the email and password for a section of `~/.lupin/config`.

    Requires:
        - config_text is the text of `~/.lupin/config`.
        - section is the value of `kernel lupin sign in section`.

    Ensures:
        - Returns ((address, password), None) when the section exists and holds both values.
        - The returned address is in lower case.
        - Otherwise returns (None, sentence) describing the refused start without leaking the password.

    Raises:
        - nothing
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
    Return a refusal message if the sign-in address matches the owner or an approver.

    Requires:
        - address is the sign-in address.
        - owner_address is the address named by the owner file.
        - approver_accounts is the server's effective approver map.

    Ensures:
        - Returns None when address is neither the owner nor an approver.
        - Returns a single-sentence refusal message otherwise.

    Raises:
        - nothing
    """
    address = address.strip().lower()
    if address == ( owner_address or "" ).strip().lower():
        return "The kernel's sign-in is the owner's own account: the socket's account must never be the owner's."
    if address in { str( account ).strip().lower() for account in approver_accounts }:
        return f"The kernel's sign-in ({address}) is on Lupin's approver map: remove it from the map or name another section."
    return None


def classify_sign_in_answer( http_status, has_token ):
    """
    Classify a sign-in HTTP response as accepted, refused, or away.

    Requires:
        - http_status is the response status code, or None when Lupin gave no answer (refused connection, timeout, reset).
        - has_token is a boolean indicating whether the response holds a token.

    Ensures:
        - Returns the accepted outcome for a 2xx status with a token.
        - Returns the refused outcome for 401, 403, and 429; sign-in is not retried.
        - Returns the away outcome for all other cases, including a 2xx status without a token; retried on the reconnect schedule forever.

    Raises:
        - nothing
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
        """
        Initialize the instance with no recorded refusal status.

        Ensures:
            - self.refused_status is set to None.

        Raises:
            - nothing
        """
        self.refused_status = None

    def may_try( self ):
        """
        Report whether this instance has no refusal status.

        Ensures:
            - Returns True when self.refused_status is None, and False otherwise.

        Raises:
            - nothing
        """
        return self.refused_status is None

    def note_answer( self, outcome, http_status=None ):
        """
        Record the first refused HTTP status and report whether it was newly stored.

        Ensures:
            - Returns True and stores http_status when outcome is refused and no status is recorded yet.
            - Returns False and leaves refused_status unchanged otherwise.

        Raises:
            - nothing
        """
        if outcome != REFUSED or self.refused_status is not None: return False
        self.refused_status = http_status
        return True

    def reset( self ):
        """
        Clear the stored refusal status.

        Ensures:
            - `self.refused_status` is `None`.

        Raises:
            - nothing
        """
        self.refused_status = None


def build_refusal_card( section, http_status ):
    """Ensures: the one sentence of Rick's card; it holds neither the address nor the password."""
    return ( f"Lupin refused the kernel's sign-in (HTTP {http_status}), so no persona can hear Lupin. "
             f"Correct section [{section}] of ~/.lupin/config, then restart the kernel." )


def build_auth_message( token, session_id ):
    """Ensures: the socket's first message, the four fields lupin's listener sends."""
    return { "type": "auth_request", "token": token, "session_id": session_id, "subscribed_events": list( SUBSCRIBED_EVENTS ) }
