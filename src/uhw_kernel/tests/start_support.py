"""
Support helpers for tests of the kernel's start.

Copies Lupin's two settings files into a test-owned folder and points the three Lupin settings at a fake. Creates a home folder holding the credential files that startup checks expect. Tests never write under Lupin's checkout; real files are only read to be copied.
"""

import dataclasses
import json
import os
import re
import types
import urllib.parse
from pathlib import Path
from uhw_kernel.tests.project_paths import get_tests_root
from uhw_kernel.worktree import run_git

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
GATE_NAME         = "kernel gate unreachable decision"
GATE_LINE         = ( f"{GATE_NAME} = What a persona's tool call does when the kernel cannot be reached after `kernel gate retry seconds`: deny refuses the call, allow lets it run. "
                      "Required. One of deny, allow. Read at the kernel's start." )
READER_NAME       = "kernel gate reader"
READER_LINE       = ( f"{READER_NAME} = " "Which reader turns a command line into the acts the tool gate's rules judge. strings: the kernel's own reader of text decides, and the trust gate is never loaded. observe: the reader of text decides, and the trust gate's act reader reads each line beside it; a verdict that differs is logged. acts: the act reader decides, and the reader of text is the one beside it. With observe or acts the kernel does not start when it cannot load the trust gate. Required. One of strings, observe, acts. Read at the kernel's start." )
BOX_NAME          = "kernel gate box enabled"
BOX_LINE          = ( f"{BOX_NAME} = " "Whether each engine is launched inside the trust gate's box, where only the persona's own worktree and a few named folders can be written. true: an engine whose box cannot be built is not launched, and the refusal says why. false: engines are launched as before. Required. true or false. Read at each launch." )
CAP_NAME          = "kernel gate command line maximum bytes"
CAP_LINE          = ( f"{CAP_NAME} = " "The longest command line, in bytes, that the kernel gives to the trust gate's act reader. A longer one is not read: where the act reader decides it is refused as a command the gate cannot read, and the refusal names this number. It bounds how long one command can stop the kernel while it is parsed, about a third of a millisecond for each kilobyte. Used only when kernel gate reader is observe or acts. Required. A whole number of bytes, 1024 or more. Read at the kernel's start." )
FOLDERS_NAME      = "kernel gate box shared writable folders"
FOLDERS_LINE      = ( f"{FOLDERS_NAME} = " "The folders, beyond its own worktree, that every engine launched inside the trust gate's box may write on this host: shared work areas such as the folder of review records. Absolute folders separated by commas. Empty: no shared folder. A folder that holds the main checkout, or lies inside it, refuses the launch. Read at each launch, with kernel gate box enabled." )
RESPIN_WAIT_NAME  = "kernel respin timeout seconds"
RESPIN_WAIT_LINE  = ( f"{RESPIN_WAIT_NAME} = " "How long, in seconds, a re-spin waits for each ask for the persona's memento. Required. A whole number, 1 or more. "
                      "Read at the kernel's start." )
MISSING_SETTINGS  = ( ( TIMEOUT_NAME, "10", TIMEOUT_LINE ), ( POST_TIMEOUT_NAME, "10", POST_TIMEOUT_LINE ), ( SIGN_IN_NAME, "lupin", SIGN_IN_LINE ), ( GATE_NAME, "deny", GATE_LINE ),
                      ( READER_NAME, "strings", READER_LINE ), ( BOX_NAME, "false", BOX_LINE ), ( CAP_NAME, "65536", CAP_LINE ), ( FOLDERS_NAME, "", FOLDERS_LINE ),
                      ( RESPIN_WAIT_NAME, "600", RESPIN_WAIT_LINE ) )
NOT_YET_IN_LUPIN  = ( RESPIN_WAIT_NAME, POST_TIMEOUT_NAME, SIGN_IN_NAME, GATE_NAME, READER_NAME, BOX_NAME, CAP_NAME, FOLDERS_NAME )      # in SETTINGS, and in lupin's two files only once rows 222's, 320's and 391's lupin changes are deployed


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
    Replace or remove a single setting line in a settings file's text.

    Requires:
        - text is a settings file's text
        - name is a setting written once on its own line

    Ensures:
        - returns the text with that line's value replaced, or the line removed when value is None

    Raises:
        - nothing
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


def read_committed_settings():
    """
    Read the committed copy of the settings and splainer files the start tests use.

    Requires:
        - Both `start_settings.ini` and `start_settings_splainer.ini` exist in `fixtures` beside this file.

    Ensures:
        - Returns a tuple of the settings file text and the splainer file text, decoded as UTF-8.
        - Leaves both files unmodified.

    Raises:
        - FileNotFoundError when either file is absent.
    """
    folder = get_tests_root() / "fixtures"
    return ( folder / "start_settings.ini" ).read_text( encoding="utf-8" ), ( folder / "start_settings_splainer.ini" ).read_text( encoding="utf-8" )


def build_start_root( work, url, edits=None, key_mode=0o640, owner_text=OWNER_ADDRESS ):
    """
    Build a test Lupin root and home directory that passes startup checks.

    Requires:
        - work is a temporary folder for the test.
        - url is the address of the fake Lupin server.
        - edits maps setting names to new values, or None to remove them.

    Ensures:
        - returns a dict with environment, home, root, settings_path, key_file, and owner_file.
        - root contains the committed copies of the settings files, which the deployed files do not move, and both documents folders.
        - home contains `.lupin` with service login, owner file, and key file at key_mode.

    Raises:
        - nothing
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
    ini, splainer = add_missing_settings( *read_committed_settings() )
    settings      = { "kernel lupin url": url, "kernel lupin key file": str( key_file ), "kernel lupin owner file": str( owner_file ),
                      **edits }
    for name, value in settings.items():
        ini = replace_setting( ini, name, value )
    settings_path = root / "src/conf/lupin-app.ini"
    settings_path.write_text( ini, encoding="utf-8" )
    ( root / "src/conf/lupin-app-splainer.ini" ).write_text( splainer, encoding="utf-8" )
    return { "environment": { "LUPIN_ROOT": str( root ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }, "home": str( home ), "root": root,
             "settings_path": settings_path, "key_file": key_file, "owner_file": owner_file }


def build_check_arguments():
    """
    Build keyword arguments that isolate `run_start_checks` from `sudo` and the singleton.

    Ensures:
        - returns a dict with a stub `run` returning code 1, `group_names` set to `["users"]`, and `reset_singleton` set to `True`
        - keeps `run_start_checks` off the real `sudo` command and the real singleton

    Raises:
        - nothing
    """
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
    Replace every spelling of the test account in text with the redaction placeholder.

    Matching ignores letter case because addresses are case-insensitive and servers may return them lowercased.

    Requires:
        - text is a str
        - environment matches what `list_account_spellings` accepts

    Ensures:
        - returns text with every test account spelling replaced by the redaction placeholder
        - returns text unchanged when neither variable is set

    Raises:
        - nothing
    """
    for spelling in list_account_spellings( environment ):
        text = re.sub( re.escape( spelling ), WITHHELD, text, flags=re.IGNORECASE )
    return text


def does_mention_account( value, environment=None ):
    """
    Check whether a value or its dataclass fields mention any test account spelling.

    Requires:
        - `value` is any object to inspect.
        - `environment` maps variable names to values, or is None to read `os.environ`.

    Ensures:
        - Returns True when `str(value)` or `repr(value)` contains any spelling from `list_account_spellings`, ignoring letter case.
        - Returns True when `value` is a dataclass instance with a field that matches, even if hidden from its repr.
        - Returns True when `str(value)` or `repr(value)` raises an exception, withholding uninspectable objects.
        - Returns False when no account spellings are configured or none appear.

    Raises:
        - nothing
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


def build_linked_worktree( main, worktree ):
    """
    Make `main` a repository with one empty commit and `worktree` a detached worktree of it.

    Requires:
        - main and worktree are paths; worktree is absent or empty

    Ensures:
        - the worktree has the git entry the box confirms before it launches a persona

    Raises:
        - AssertionError when a git command fails
    """
    os.makedirs( main, exist_ok=True )
    for words in ( ( "init", "-q" ),
                   ( "-c", "user.name=uhw test", "-c", "user.email=test@localhost", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "base" ),
                   ( "worktree", "add", "-q", "--detach", str( worktree ), "HEAD" ) ):
        done = run_git( main, *words )
        assert done.returncode == 0, done.stderr
