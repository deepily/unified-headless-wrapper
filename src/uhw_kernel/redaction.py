"""Redaction of secrets before text is written (credential exposure spec, Section 4.5).

`redact()` is the one function the session log's writer and the response pyramid's document spill both call; neither
imports the other. Each secret shape is replaced by `<redacted:kind:hash>`, the hash being the first eight hex digits
of the secret's SHA-256, so two sightings of one token stay linkable without the token. Standard library only.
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
    Requires:
        - text is a string
    Ensures:
        - returns text with every match of every shape in SECRET_SHAPES replaced by `<redacted:kind:hash>`
        - for ini_password the key and its equals sign stay and only the value is replaced
        - text holding no secret is returned unchanged
    """
    for kind, shape in SECRET_SHAPES.items():
        def build_marker( match, kind=kind ):
            secret = match.group( 2 ) if match.lastindex == 2 else match.group( 0 )
            tag    = f"<redacted:{kind}:{hashlib.sha256( secret.encode() ).hexdigest()[ :8 ]}>"
            return match.group( 1 ) + tag if match.lastindex == 2 else tag
        text = re.sub( shape, build_marker, text )
    return text
