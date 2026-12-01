import hashlib

from uhw_kernel.redaction import SECRET_SHAPES, redact

FLEET_KEY    = "ck_live_" + "a1B2_-" * 12                       # 72 characters after the prefix
GOOGLE_OAUTH = "ya29." + "x" * 24
GOOGLE_KEY   = "AIza" + "k" * 35
ANTHROPIC    = "sk-ant-" + "q" * 24
JWT          = "eyJ" + "h" * 12 + "." + "p" * 12 + "." + "s" * 12
PRIVATE_KEY  = "-----BEGIN RSA PRIVATE KEY-----\nMIIEvQIBADANBgkq\nabc\n-----END RSA PRIVATE KEY-----"


def fingerprint( secret ):
    return hashlib.sha256( secret.encode() ).hexdigest()[ :8 ]


def test_each_secret_shape_becomes_its_marker():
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
    text = "[login]\nuser = rick\n  Password =   hunter2  \nother = 1"
    assert redact( text ) == f"[login]\nuser = rick\n  Password =   <redacted:ini_password:{fingerprint( 'hunter2' )}>  \nother = 1"


def test_text_without_a_secret_is_unchanged():
    text = "ordinary text, ck_live_short, ya29.tooshort, password is not a setting here\nsk-ant-x"
    assert redact( text ) == text


def test_two_sightings_of_one_token_share_a_fingerprint_and_two_tokens_do_not():
    first, second = redact( f"{ANTHROPIC} {ANTHROPIC}" ).split( " " )
    other         = redact( "sk-ant-" + "z" * 24 )
    assert first == second and other != first


def test_a_secret_inside_json_text_is_replaced_without_breaking_the_quotes():
    line = '{"line":"key=' + GOOGLE_KEY + '"}'
    assert redact( line ) == '{"line":"key=<redacted:google_key:' + fingerprint( GOOGLE_KEY ) + '>"}'


def test_a_fleet_key_is_redacted_from_sixty_four_characters_and_not_below():
    assert redact( "ck_live_" + "a" * 63 ) == "ck_live_" + "a" * 63
    assert redact( "ck_live_" + "a" * 64 ) == f"<redacted:fleet_key:{fingerprint( 'ck_live_' + 'a' * 64 )}>"
