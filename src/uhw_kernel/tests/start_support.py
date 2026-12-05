"""
Support for the tests of the kernel's start: a copy of lupin's two settings files under a folder of the test's own, with the
three Lupin settings pointed at a fake, and a home folder holding the credential files the start checks (decision 7: no test
writes under lupin's checkout; lupin's real files are only read, to be copied).
"""

import dataclasses
import json
import os
import re
import types
import urllib.parse
from pathlib import Path

LUPIN_CHECKOUT    = "/mnt/lupin-data/lupin"
ACCOUNT_VARIABLES = ( "LUPIN_TEST_EMAIL", "LUPIN_TEST_PASSWORD" )   # the test account (row 216, ruling 1; probe 6)
WITHHELD          = "<withheld>"
BLOCK_WORD     = "Lupin:+Testing"
LAUNCH_VALUE   = f"config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id={BLOCK_WORD}"
OWNER_ADDRESS  = "owner@example.org"
TIMEOUT_NAME   = "kernel lupin start request timeout seconds"
TIMEOUT_LINE   = ( f"{TIMEOUT_NAME} = How long, in seconds, the kernel waits at its start for Lupin's answer to its first request, GET /api/tasks/approval-settings. "
                   "With no answer in that time the start fails with exit code 1 and the service manager starts the kernel again. Required. "
                   "A whole number from 1 to 60. Read at the kernel's start." )
POST_TIMEOUT_NAME = "kernel lupin post timeout seconds"
POST_TIMEOUT_LINE = ( f"{POST_TIMEOUT_NAME} = How long, in seconds, the kernel waits for Lupin's answer each time it posts a persona's reply or one of its own "
                      "cards (POST /api/notify). One figure covers connecting and waiting. With no answer in that time the post has failed: a reply is "
                      "recorded with no answer and is not sent again, and a card is recorded as undelivered. Required. A whole number from 1 to 60. "
                      "Read at the kernel's start." )
SIGN_IN_NAME      = "kernel lupin sign in section"
SIGN_IN_LINE      = "kernel lupin sign in section                      = Which section of ~/.lupin/config holds the address and password the kernel signs in to Lupin with, to hold each persona's socket. One account serves every persona. The account must not be the owner's and must not be on Lupin's approver map, or the kernel does not start. Required. A section's name: lowercase letters, digits and single hyphens. Read at the kernel's start."
SIGN_IN_PASSWORD  = "not-a-real-password"                   # the fake home's service sign-in: a made-up word, never a real one
MISSING_SETTINGS  = ( ( TIMEOUT_NAME, "10", TIMEOUT_LINE ), ( POST_TIMEOUT_NAME, "10", POST_TIMEOUT_LINE ), ( SIGN_IN_NAME, "lupin", SIGN_IN_LINE ) )
NOT_YET_IN_LUPIN  = ( POST_TIMEOUT_NAME, SIGN_IN_NAME )      # in SETTINGS, and in lupin's two files only once row 222's lupin change is deployed


def find_settings_not_yet_in_lupin( pairs ):
    """
    Requires:
        - pairs maps the settings lupin's real file holds to their texts

    Ensures:
        - returns the names of NOT_YET_IN_LUPIN that the real file does not carry yet: the tests that read lupin's real files
          leave exactly these out, and once the deploy lands the list is empty and the tests check them like any other
    """
    return [ name for name in NOT_YET_IN_LUPIN if name not in pairs ]


def replace_setting( text, name, value ):
    """
    Requires:
        - text is a settings file's text; name a setting written once on a line of its own

    Ensures:
        - returns the text with that line's value replaced, or the line removed when value is None
    """
    pattern = re.compile( rf"^{re.escape( name )}[ \t]*=.*\n?", re.MULTILINE )
    if value is None: return pattern.sub( "", text )
    return pattern.sub( lambda match: f"{name} = {value}\n", text )


def add_missing_settings( ini, splainer ):
    """
    Requires:
        - ini and splainer are the texts of lupin's two settings files

    Ensures:
        - returns both texts; for each setting lupin's files do not yet carry, `kernel lupin start request timeout seconds`
          (planning's row 190) and `kernel lupin post timeout seconds` (row 222), each added by lupin's implementer and then a
          deploy, the copy gets it with its starting value, 10, in the baseline block, and the splainer its line of the
          amendment; a setting the texts carry is left as it is
    """
    for name, value, line in MISSING_SETTINGS:
        if not re.search( rf"^{re.escape( name )}[ \t]*=", ini, re.MULTILINE ):
            ini = re.sub( r"^(\[Lupin: Baseline\]\n)", lambda match: match.group( 1 ) + f"{name} = {value}\n", ini, count=1, flags=re.MULTILINE )
        if not re.search( rf"^{re.escape( name )}[ \t]*=", splainer, re.MULTILINE ):
            splainer = splainer.replace( "[default]\n", "[default]\n" + line + "\n", 1 )
    return ini, splainer


def read_real_settings():
    """Ensures: returns ( the text of lupin's settings file, of its splainer file ), read only; fails when either is absent."""
    folder = Path( LUPIN_CHECKOUT ) / "src/conf"
    return ( folder / "lupin-app.ini" ).read_text( encoding="utf-8" ), ( folder / "lupin-app-splainer.ini" ).read_text( encoding="utf-8" )


def build_start_root( work, url, edits=None, key_mode=0o640, owner_text=OWNER_ADDRESS ):
    """
    Requires:
        - work is a temporary folder of the test; url is the fake Lupin's address
        - edits maps a setting's name to its new value, or to None to remove it from every block of the copy

    Ensures:
        - returns { "environment", "home", "root", "settings_path", "key_file", "owner_file" } for a start that passes every
          check against the fake: both variables, the copied files, a home with `.lupin`, its service-login file and the key
          file at the modes the credential check wants, and the owner file; the root holds both documents folders
    """
    work, edits = Path( work ), edits or {}
    root, home  = work / "lupin", work / "home"
    ( root / "src/conf" ).mkdir( parents=True )
    ( root / "io/tmp" ).mkdir( parents=True ); ( root / "io/write-ups" ).mkdir()        # the documents folders (row 216, ruling 14)
    ( home / ".lupin" ).mkdir( parents=True )
    key_file, owner_file = home / ".lupin/notification-api.key", home / ".lupin/kernel-owner-address"
    key_file.write_text( "k" * 72 + "\n" )
    owner_file.write_text( owner_text + "\n" )
    ( home / ".lupin/config" ).write_text( f"[lupin]\nemail = service@example.org\npassword = {SIGN_IN_PASSWORD}\n" )
    os.chmod( home / ".lupin", 0o750 ); os.chmod( home / ".lupin/config", 0o640 ); os.chmod( key_file, key_mode )
    ini, splainer = add_missing_settings( *read_real_settings() )
    settings      = { "kernel lupin url": url, "kernel lupin key file": str( key_file ), "kernel lupin owner file": str( owner_file ), **edits }
    for name, value in settings.items():
        ini = replace_setting( ini, name, value )
    settings_path = root / "src/conf/lupin-app.ini"
    settings_path.write_text( ini, encoding="utf-8" )
    ( root / "src/conf/lupin-app-splainer.ini" ).write_text( splainer, encoding="utf-8" )
    return { "environment": { "LUPIN_ROOT": str( root ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }, "home": str( home ), "root": root,
             "settings_path": settings_path, "key_file": key_file, "owner_file": owner_file }


def build_check_arguments():
    """Ensures: the keyword arguments that keep `run_start_checks` off the real `sudo` and the real singleton."""
    return { "run": lambda *arguments, **keywords: types.SimpleNamespace( returncode=1 ), "group_names": [ "users" ], "reset_singleton": True }


def list_account_spellings( environment=None ):
    """
    Requires:
        - environment maps variable names to values; None reads `os.environ`

    Ensures:
        - returns every spelling under which the test account's address or password can reach a test's output: as written, as a
          repr escapes it, as JSON escapes it, and URL-encoded both ways (review of c78675f, finding 2); longest first, no blanks,
          no repeats; an empty list when neither variable is set
    """
    environment = os.environ if environment is None else environment
    spellings   = set()
    for name in ACCOUNT_VARIABLES:
        text = environment.get( name, "" ).strip()
        if not text: continue
        spellings.update( ( text, repr( text )[ 1:-1 ], json.dumps( text )[ 1:-1 ], urllib.parse.quote( text, safe="" ), urllib.parse.quote_plus( text ) ) )
    return sorted( ( spelling for spelling in spellings if spelling ), key=len, reverse=True )


def redact_account( text, environment=None ):
    """
    Requires:
        - text is a str; environment as `list_account_spellings` takes it

    Ensures:
        - returns text with every spelling of the test account replaced by WITHHELD, whatever its letter case (an address is
          compared without case, and a server may answer it lowercased)
        - returns text unchanged when neither variable is set
    """
    for spelling in list_account_spellings( environment ):
        text = re.sub( re.escape( spelling ), WITHHELD, text, flags=re.IGNORECASE )
    return text


def does_mention_account( value, environment=None ):
    """
    Requires:
        - value is any object a failed comparison holds on one side; environment maps variable names to values, None reads `os.environ`

    Ensures:
        - True when the text or the repr of value holds any spelling of the test account (`list_account_spellings`), whatever its
          letter case, so that a plain string derived from either (`.strip()`, a slice, a value read back, a dict holding it) is
          caught by its content and not by its type (review of 0ba20f3, finding 1)
        - True when value is a dataclass any of whose fields does, so a field hidden from its repr is caught too, as pytest's
          field-by-field comparison would print it (review of c78675f, finding 3)
        - True when value's repr cannot be made, so an object that cannot be inspected is withheld rather than printed
        - False when neither variable is set, or when no spelling appears
    """
    spellings = [ spelling.casefold() for spelling in list_account_spellings( environment ) ]
    if not spellings: return False
    if dataclasses.is_dataclass( value ) and not isinstance( value, type ):
        if any( does_mention_account( getattr( value, field.name ), environment ) for field in dataclasses.fields( value ) ): return True
    try:
        texts = ( str( value ).casefold(), repr( value ).casefold() )
    except Exception:
        return True
    return any( spelling in shown for spelling in spellings for shown in texts )
