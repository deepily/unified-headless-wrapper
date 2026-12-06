"""
Redact secrets from text before it is written.

Both the session log writer and the response pyramid document spill call `redact()` without importing each other. Each matched secret becomes `<redacted:kind:hash>`, where the hash is the first eight hex digits of its SHA-256 digest. Two sightings of the same token remain linkable without exposing the token. Uses the standard library only.
"""
import hashlib
import re

SECRET_SHAPES = {
    "fleet_key"    : r"ck_live_[A-Za-z0-9_-]{64,}",
    "google_oauth" : r"ya29\.[A-Za-z0-9_-]{20,}",
    "google_key"   : r"AIza[0-9A-Za-z_-]{35}",
    "anthropic"    : r"sk-ant-[A-Za-z0-9_-]{20,}",
    "jwt"          : r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "private_key"  : r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----",
    "ini_password" : r"(?im)^(\s*password\s*=\s*)(\S+)",
}


def redact( text ):
    """
    Replace secret patterns in text with deterministic redaction markers.

    Requires:
        - text is a string

    Ensures:
        - every match in SECRET_SHAPES is replaced by `<redacted:kind:hash>` using an 8-character SHA-256 prefix
        - for ini_password, the key and equals sign remain and only the value is replaced
        - text without secrets is returned unchanged

    Raises:
        - nothing
    """
    for kind, shape in SECRET_SHAPES.items():
        def build_marker( match, kind=kind ):
            """
            Build a deterministic redaction marker for a matched secret.

            When the match has two capture groups, group 1 is preserved as a prefix and group 2 is hashed. Otherwise, the entire match is hashed.

            Requires:
                - match is a regex match object.
                - kind is a string label for the redacted secret type.

            Ensures:
                - returns a string containing a `<redacted:{kind}:{hash}>` tag using the first 8 hex characters of the secret's SHA-256 digest.
                - preserves group 1 before the tag when `match.lastindex == 2`.

            Raises:
                - nothing
            """
            secret = match.group( 2 ) if match.lastindex == 2 else match.group( 0 )
            tag    = f"<redacted:{kind}:{hashlib.sha256( secret.encode() ).hexdigest()[ :8 ]}>"
            return match.group( 1 ) + tag if match.lastindex == 2 else tag
        text = re.sub( shape, build_marker, text )
    return text
