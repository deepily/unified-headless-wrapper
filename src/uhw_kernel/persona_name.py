"""
Validate canonical persona names in key form and format their display names.

The registry accepts `voice_persona` only as lowercase letters and digits
separated by single spaces. This module checks key form with a regular
expression and never normalizes or imports `unicodedata`. Callers in lupin
handle normalization before writing. Display names are computed on demand
by `get_display_name` and never stored. Uses the standard library only.
"""
import re

KEY_FORM     = re.compile( r"^[a-z0-9]+( [a-z0-9]+)*$" )
HONORIFICS   = ( "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st" )           # the persona-name ruling, Section 4
DISPLAY_KEY  = "cc session voice persona {key} display name"
ICON_KEY     = "cc session voice persona {key} icon"
COLOR_KEY    = "cc session voice persona {key} color"


def get_display_name( voice_persona, role, settings=None ):
    """
    Return the display name for a voice persona, falling back to the role.

    Requires:
        - voice_persona is a key string (such as `mr radio`) or None.
        - role is the row's role.
        - settings maps setting names to values, or is None.

    Ensures:
        - Returns role as given when voice_persona is empty or None.
        - Returns the stripped value of `cc session voice persona <key> display name` when set and non-blank.
        - Otherwise capitalizes each word of voice_persona and appends a period to honorifics (`mr radio` becomes `Mr. Radio`).
        - Computes the result each call without storing state.

    Raises:
        - nothing
    """
    if not voice_persona: return role
    configured = ( settings or {} ).get( DISPLAY_KEY.format( key=voice_persona ) )
    if configured and configured.strip(): return configured.strip()
    return " ".join( word.capitalize() + ( "." if word in HONORIFICS else "" ) for word in voice_persona.split( " " ) )


def get_name_of( persona, settings=None ):
    """
    Return the display name for a persona under the settings in force.

    Requires:
        - `persona` has `voice_persona` and `role` attributes (a registry row).

    Ensures:
        - returns `get_display_name` of `persona` under the settings in force.

    Raises:
        - nothing
    """
    return get_display_name( persona.voice_persona, persona.role, settings )


def get_icon_and_color( voice_persona, settings=None ):
    """
    Return the icon and the colour Lupin's voice settings hold for a voice persona.

    Requires:
        - voice_persona is a key string or None.
        - settings maps setting names to values, or is None.

    Ensures:
        - returns ( icon, color ), the stripped values of `cc session voice persona <key> icon` and `… color`.
        - each is None when voice_persona is empty, or its setting is absent or blank.

    Raises:
        - nothing
    """
    if not voice_persona: return None, None
    values = ( ( settings or {} ).get( key.format( key=voice_persona ) ) for key in ( ICON_KEY, COLOR_KEY ) )
    return tuple( ( value or "" ).strip() or None for value in values )


class NameRefused( Exception ):
    """A name refused, with a cause word and a detail a caller can print."""

    def __init__( self, cause, message, **detail ):
        """
        Initialize the instance with a cause, message, and optional detail fields.

        Ensures:
            - super().__init__ is called with message.
            - self.cause, self.message, and self.detail store the given arguments.

        Raises:
            - nothing
        """
        super().__init__( message )
        self.cause   = cause
        self.message = message
        self.detail  = detail


def is_key_form( name ):
    """
    Return True when name is already in the stored key form.

    Stored forms look like 'maria' or 'mr radio'.
    Names with a trailing newline do not match.

    Ensures:
        - returns True only when name is a string matching the stored key form
        - returns False for non-strings or strings with a trailing newline

    Raises:
        - nothing
    """
    return isinstance( name, str ) and KEY_FORM.fullmatch( name ) is not None      # fullmatch: a bare `$` also lets a trailing newline through


def kernel_accepts( name, field="voice_persona" ):
    """
    The kernel's whole part: accept a name already in key form, refuse anything else.

    Returns the name. On refusal returns nothing and raises NameRefused whose
    build_error_body() is the control interface's body (422 invalid_value).
    """
    if is_key_form( name ):
        return name
    raise NameRefused(
        "invalid_value",
        f"The {field} '{name}' is not in key form (lowercase letters and digits, single spaces).",
        field=field, rule="key_form", value=name
    )


def build_error_body( refusal ):
    """A NameRefused as the control interface's error body."""
    return { "error": {
        "code"      : refusal.cause,
        "message"   : refusal.message,
        "retryable" : False,
        "detail"    : refusal.detail,
    } }
