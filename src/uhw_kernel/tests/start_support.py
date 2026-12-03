"""
Support for the tests of the kernel's start: a copy of lupin's two settings files under a folder of the test's own, with the
three Lupin settings pointed at a fake, and a home folder holding the credential files the start checks (decision 7: no test
writes under lupin's checkout; lupin's real files are only read, to be copied).
"""

import os
import re
import types
from pathlib import Path

LUPIN_CHECKOUT = "/mnt/lupin-data/lupin"
BLOCK_WORD     = "Lupin:+Testing"
LAUNCH_VALUE   = f"config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id={BLOCK_WORD}"
OWNER_ADDRESS  = "owner@example.org"
TIMEOUT_NAME   = "kernel lupin start request timeout seconds"
TIMEOUT_LINE   = ( f"{TIMEOUT_NAME} = How long, in seconds, the kernel waits at its start for Lupin's answer to its first request, GET /api/tasks/approval-settings. "
                   "With no answer in that time the start fails with exit code 1 and the service manager starts the kernel again. Required. "
                   "A whole number from 1 to 60. Read at the kernel's start." )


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


def add_missing_timeout_setting( ini, splainer ):
    """
    Requires:
        - ini and splainer are the texts of lupin's two settings files

    Ensures:
        - returns both texts; where lupin's files do not yet carry `kernel lupin start request timeout seconds` (planning's row 190:
          lupin's implementer adds it, then a deploy), the copy gets it with its starting value, 10, in the baseline block, and
          the splainer its line of the amendment; texts that carry it are returned as they are
    """
    if not re.search( rf"^{re.escape( TIMEOUT_NAME )}[ \t]*=", ini, re.MULTILINE ):
        ini = re.sub( r"^(\[Lupin: Baseline\]\n)", lambda match: match.group( 1 ) + f"{TIMEOUT_NAME} = 10\n", ini, count=1, flags=re.MULTILINE )
    if not re.search( rf"^{re.escape( TIMEOUT_NAME )}[ \t]*=", splainer, re.MULTILINE ):
        splainer = splainer.replace( "[default]\n", "[default]\n" + TIMEOUT_LINE + "\n", 1 )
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
    ( home / ".lupin/config" ).write_text( "[lupin]\nemail = service@example.org\n" )
    os.chmod( home / ".lupin", 0o750 ); os.chmod( home / ".lupin/config", 0o640 ); os.chmod( key_file, key_mode )
    ini, splainer = add_missing_timeout_setting( *read_real_settings() )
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
