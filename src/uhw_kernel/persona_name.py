"""The kernel's whole part of the canonical persona name (canonical persona name spec, rulings 1 and 7; Section 9's `persona_name.py`).

The registry's one name field, `voice_persona`, is accepted only in key form: lowercase letters and digits, single spaces. The kernel
checks and never normalizes: no `unicodedata`, no copy of lupin's `canonical_persona_key` or `normalize_for_match` (Section 7: "the kernel
holds one regular expression and no normalization"; Name-1 checks that this package imports no `unicodedata`). Every caller that sets the
field is lupin code, which holds the normalizing module. The functions of the spec's reference file that the kernel never calls
(`check_pool`, `resolve_address`, `at_store_door`, `plan_migration`, and the two lupin restatements) are not copied.
Standard library only.

`get_display_name` is the control API contract's amendment of 2026-12-04 (row 199, ruling 2): what a persona is called in the kernel's
own lines, computed each time a line is written and never stored.
"""
import re

KEY_FORM     = re.compile( r"^[a-z0-9]+( [a-z0-9]+)*$" )
HONORIFICS   = ( "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st" )           # the persona-name ruling, Section 4
DISPLAY_KEY  = "cc session voice persona {key} display name"


def get_display_name( voice_persona, role, settings=None ):
    """
    Requires:
        - voice_persona is a name in key form (`mr radio`) or None; role is the row's role
        - settings maps a setting's name to its value, or is None

    Ensures:
        - with a voice: the configured spelling when `cc session voice persona <key> display name` is set and not blank,
          else each word capitalized, a period after an honorific (`mr radio` gives `Mr. Radio`)
        - with no voice: the role, as written
        - nothing is stored; the caller computes it each time a line is written
    """
    if not voice_persona: return role
    configured = ( settings or {} ).get( DISPLAY_KEY.format( key=voice_persona ) )
    if configured and configured.strip(): return configured.strip()
    return " ".join( word.capitalize() + ( "." if word in HONORIFICS else "" ) for word in voice_persona.split( " " ) )


def get_name_of( persona, settings=None ):
    """
    Requires: persona has `voice_persona` and `role` (a registry row)
    Ensures: `get_display_name` of the persona, under the settings in force now
    """
    return get_display_name( persona.voice_persona, persona.role, settings )


class NameRefused( Exception ):
    """A name refused, with a cause word and a detail a caller can print."""

    def __init__( self, cause, message, **detail ):
        super().__init__( message )
        self.cause   = cause
        self.message = message
        self.detail  = detail


def is_key_form( name ):
    """True when name is already the stored form: 'maria', 'mr radio'; a name with a trailing newline is not."""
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
