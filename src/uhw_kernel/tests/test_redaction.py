"""
Tests secret redaction and fingerprinting in uhw_kernel.redaction.

Covers every secret shape, INI password formatting, and JSON-embedded secrets. Also verifies fingerprint determinism, unchanged plain text, and the fleet key length threshold.
"""
import hashlib

from uhw_kernel.redaction import SECRET_SHAPES, redact

FLEET_KEY    = "ck_live_" + "a1B2_-" * 12                       # 72 characters after the prefix
GOOGLE_OAUTH = "ya29." + "x" * 24
GOOGLE_KEY   = "AIza" + "k" * 35
ANTHROPIC    = "sk-ant-" + "q" * 24
JWT          = "eyJ" + "h" * 12 + "." + "p" * 12 + "." + "s" * 12
PRIVATE_KEY  = "-----BEGIN RSA PRIVATE KEY-----\nMIIEvQIBADANBgkq\nabc\n-----END RSA PRIVATE KEY-----"


def fingerprint( secret ):
    """
    Return the first eight hex characters of the SHA-256 digest of a secret.

    Requires:
        - secret is a string.

    Ensures:
        - Returns an 8-character lowercase hexadecimal string from the UTF-8 encoded secret.

    Raises:
        - nothing
    """
    return hashlib.sha256( secret.encode() ).hexdigest()[ :8 ]


def test_each_secret_shape_becomes_its_marker():
    """
    Verify redact replaces each secret shape with its typed fingerprint marker.

    Checks every registered secret shape except `ini_password`.

    Ensures:
        - The tested kinds plus `ini_password` match `SECRET_SHAPES` exactly.
        - Each secret inside surrounding text becomes `<redacted:{kind}:{fingerprint}>`.

    Raises:
        - AssertionError when the tested kinds differ from `SECRET_SHAPES` or redaction fails.
    """
    cases = {
        "fleet_key"    : FLEET_KEY,
        "google_oauth" : GOOGLE_OAUTH,
        "google_key"   : GOOGLE_KEY,
        "anthropic"    : ANTHROPIC,
        "jwt"          : JWT,
        "private_key"  : PRIVATE_KEY,
    }
    assert set( cases ) | { "ini_password" } == set( SECRET_SHAPES )
    for kind, secret in cases.items():
        assert redact( f"before {secret} after" ) == f"before <redacted:{kind}:{fingerprint( secret )}> after", kind


def test_ini_password_keeps_the_key_and_replaces_only_the_value():
    """
    Verify INI password redaction keeps the key and surrounding whitespace intact.

    Ensures:
        - The password value is replaced with a fingerprinted `ini_password` redaction token.
        - Leading indentation, key casing, spacing around `=`, and trailing spaces remain unchanged.
        - Adjacent INI lines and non-password entries remain unchanged.

    Raises:
        - AssertionError when the redacted output does not match the expected INI text.
    """
    text = "[login]\nuser = rick\n  Password =   hunter2  \nother = 1"
    assert redact( text ) == f"[login]\nuser = rick\n  Password =   <redacted:ini_password:{fingerprint( 'hunter2' )}>  \nother = 1"


def test_text_without_a_secret_is_unchanged():
    """
    Verify that text without a secret passes through redact unchanged.

    Includes short token-like prefixes and non-assignment password text to confirm they do not trigger false positives.

    Ensures:
        - redact returns the input string unchanged when no secret pattern matches.

    Raises:
        - AssertionError when redact alters the input text.
    """
    text = "ordinary text, ck_live_short, ya29.tooshort, password is not a setting here\nsk-ant-x"
    assert redact( text ) == text


def test_two_sightings_of_one_token_share_a_fingerprint_and_two_tokens_do_not():
    """
    Verify that identical tokens share a redacted fingerprint and distinct tokens do not.

    Ensures:
        - Two occurrences of the same token redact to identical strings.
        - A different token with the same prefix redacts to a different string.

    Raises:
        - AssertionError when identical tokens differ or distinct tokens collide.
    """
    first, second = redact( f"{ANTHROPIC} {ANTHROPIC}" ).split( " " )
    other         = redact( "sk-ant-" + "z" * 24 )
    assert first == second and other != first


def test_a_secret_inside_json_text_is_replaced_without_breaking_the_quotes():
    """
    Verify that redacting a Google key inside JSON preserves the surrounding quotes.

    Ensures:
        - `redact` replaces the embedded key with a fingerprinted placeholder while keeping the JSON string intact.

    Raises:
        - AssertionError when the redacted output does not match the expected JSON string.
    """
    line = '{"line":"key=' + GOOGLE_KEY + '"}'
    assert redact( line ) == '{"line":"key=<redacted:google_key:' + fingerprint( GOOGLE_KEY ) + '>"}'


def test_a_fleet_key_is_redacted_from_sixty_four_characters_and_not_below():
    """
    Verify that fleet keys are redacted starting at 64 payload characters.

    Ensures:
        - A 63-character ck_live_ suffix is returned unchanged.
        - A 64-character ck_live_ suffix is replaced by a fingerprinted fleet_key tag.

    Raises:
        - AssertionError when either redaction check fails.
    """
    assert redact( "ck_live_" + "a" * 63 ) == "ck_live_" + "a" * 63
    assert redact( "ck_live_" + "a" * 64 ) == f"<redacted:fleet_key:{fingerprint( 'ck_live_' + 'a' * 64 )}>"
