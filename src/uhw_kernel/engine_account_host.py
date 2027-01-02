"""
Manage the host engine account, usage meter reads, sign-in lapses, and engine files.

While `engine_account.py` holds the pure state logic, this module runs `agy`, updates token permissions and credit switches, and logs events. Every meter read also checks sign-in state and posts an alert card on a lapse. Processes, clocks, sleep, and writers are injected so tests run without a network. This module uses the standard library and the kernel's own modules, and excludes live-turn exhaustion, pool block cards, and reserve handling.
"""

import asyncio
import contextlib
import json
import os
import stat
import subprocess
import sys
import time
from dataclasses import dataclass

from uhw_kernel.config.engine_account_settings import FILE_STORAGE_ENVIRONMENT, METER_READ_LIMIT_SECONDS
from uhw_kernel.rendered_places import write_whole_file

METER_COMMAND         = ( "agy", "-p", "/usage", "--output-format", "json" )
MODELS_COMMAND        = ( "agy", "models" )
RETRY_AFTER_SECONDS   = 5                     # a failed read is retried once after this long before `lapsed` is declared
TOKEN_FOLDER          = os.path.join( ".gemini", "antigravity-cli" )
TOKEN_FILE            = os.path.join( TOKEN_FOLDER, "antigravity-oauth-token" )
UNIFIED_TOKEN_FILE    = os.path.join( TOKEN_FOLDER, "antigravity-oauth-token-unified" )     # the one AGY reads with the file-storage variable set
CONFIG_FOLDER         = os.path.join( ".gemini", "config" )          # the engine's other state folder, beside `TOKEN_FOLDER`; both engines
SHARED_HOOK_FILE      = os.path.join( CONFIG_FOLDER, "hooks.json" )       # the hook file every engine of the family reads on the host; the box holds it read-only
PROJECTS_FOLDER       = os.path.join( CONFIG_FOLDER, "projects" )         # the one folder of `CONFIG_FOLDER` the box leaves writable
TMUX_FOLDER           = "/tmp/tmux-{number}"                                # tmux's sockets, by user number; the box sees the folder empty where it exists
NO_HOOKS              = "{}"                                             # an empty set of hooks changes nothing for any other session
ENGINE_SETTINGS_FILES = ( os.path.join( TOKEN_FOLDER, "settings.json" ), os.path.join( CONFIG_FOLDER, "config.json" ) )
CREDIT_SWITCHES       = ( "useG1Credits", "useAiCredits" )
TOKEN_FILE_MODE       = 0o600
TOKEN_FOLDER_MODE     = 0o700


@dataclass
class MeterRead:
    """
    Result of one run of the meter.

    Holds the parsed reply, the engine's model list, the read duration, and how the run ended. `reply` is None when the output was not JSON.
    """
    reply           : object
    model_list_text : str
    read_seconds    : float
    exit_code       : object      # None when the process could not be run or ran out of time


def make_shared_hook_file( home ):
    """
    Make the hook file, holding `{}`, and the projects and tmux folders, where absent (Rick).

    Requires:
        - home is the kernel account's home folder

    Ensures:
        - `<home>/.gemini/config/hooks.json` is linked into place whole, its folders made; of two calls at once both go on
        - whatever has the name already stays as it is: nothing is replaced, no link at the name is followed and nothing is read
        - returns None when a plain file that is not empty stands there, else the words for what is wrong
        - `<home>/.gemini/config/projects` is made when nothing has its name and `config` is no link; a folder there stays as it is
        - a `config` or `projects` made here is `0700`; one that stands keeps its mode
        - whatever has the projects folder's name already stays, and one that cannot be made is not said: the box judges both
        - `/tmp/tmux-<user number>` is made `0700` when nothing has its name, so the box has it to hide; whatever has the name stays
        - a tmux folder that cannot be made is not said

    Raises:
        - nothing: a hook file's failure is returned in words, and refuses no launch (not ruled, question 60)
    """
    path             = os.path.join( home, SHARED_HOOK_FILE )
    config, projects = os.path.join( home, CONFIG_FOLDER ), os.path.join( home, PROJECTS_FOLDER )
    with contextlib.suppress( OSError ):
        os.makedirs( config, TOKEN_FOLDER_MODE, exist_ok=True )
        if not os.path.islink( config ): os.mkdir( projects, TOKEN_FOLDER_MODE )       # never made through a link
    with contextlib.suppress( OSError ):
        os.mkdir( TMUX_FOLDER.format( number=os.getuid() ), TOKEN_FOLDER_MODE )         # tmux itself refuses a folder others can open
    try:
        os.makedirs( os.path.dirname( path ), exist_ok=True )
        write_whole_file( path, NO_HOOKS, keep_existing=True )
        return None
    except OSError as error: failure = error.strerror or type( error ).__name__
    try: entry = os.lstat( path )
    except OSError: return f"it could not be made: {failure}"
    if not stat.S_ISREG( entry.st_mode ): return "something other than a plain file stands at its name"
    return "it is empty" if entry.st_size == 0 else None


def run_process( command, timeout_seconds, environment=None ):
    """
    Requires:
        - command is a list of words; timeout_seconds is a positive number

    Ensures:
        - returns ( exit code, standard output ) with the file-storage variables set, never a terminal
        - returns ( None, "" ) when the program is absent or does not end in time
    """
    try:
        done = subprocess.run( list( command ), capture_output=True, text=True, timeout=timeout_seconds,
                               env={ **os.environ, **FILE_STORAGE_ENVIRONMENT, **( environment or {} ) }, stdin=subprocess.DEVNULL )
    except ( OSError, subprocess.TimeoutExpired ):
        return None, ""
    return done.returncode, done.stdout


def is_usage_answer( reply ):
    """Ensures: True for the parsed JSON of a usage answer, whatever its groups hold."""
    return isinstance( reply, dict ) and isinstance( reply.get( "command" ), dict ) and reply[ "command" ].get( "name", "usage" ) in ( "usage", "quota" )


def read_usage_meter( run=run_process, clock=time.monotonic ):
    """
    Read the usage meter and, on a usage answer, the engine's model list.

    Requires:
        - run accepts (command, timeout_seconds) and returns (exit code or None, standard output).

    Ensures:
        - Runs the meter command, then the model list command if the reply is a usage answer.
        - Each command runs within the read's own time limit (zero tokens).
        - Returns a MeterRead with parsed JSON in reply, or None if the output was not valid JSON.

    Raises:
        - nothing
    """
    started = clock()
    code, text = run( METER_COMMAND, METER_READ_LIMIT_SECONDS )
    try:
        reply = json.loads( text ) if code == 0 else None
    except ValueError:
        reply = None
    models_code, models_text = run( MODELS_COMMAND, METER_READ_LIMIT_SECONDS ) if is_usage_answer( reply ) else ( None, "" )
    return MeterRead( reply, models_text if models_code == 0 else "", round( clock() - started, 3 ), code )


class AccountMonitor:
    """
    Monitors one engine account on this host.

    Reads the usage meter, updates the `EngineAccount`, and writes `engine.meter` and `engine.login` records. Posts a lapse card once per lapse, then at most once per remind interval.
    """

    def __init__( self, account, meter_seconds, remind_hours, host_name, account_name, write_record, post_card,
                  list_held_personas=lambda: [], run=run_process, clock=time.time, sleep=time.sleep ):
        """
        Initialize the host with account settings, callbacks, and injectable helpers.

        Requires:
            - account is an `engine_account.EngineAccount`.
            - meter_seconds and remind_hours are positive whole numbers.
            - write_record( kind, data ) writes to the kernel's log.
            - post_card( card ) posts one card to the human.
            - list_held_personas() returns the IDs held in `login_held`.
            - run, clock, and sleep are injectable callables.

        Ensures:
            - remind_seconds is set to remind_hours * 3600 and last_card_at is None.

        Raises:
            - nothing
        """
        self.account            = account
        self.meter_seconds      = meter_seconds
        self.remind_seconds     = remind_hours * 3600
        self.host_name          = host_name
        self.account_name       = account_name
        self.write_record       = write_record
        self.post_card          = post_card
        self.list_held_personas = list_held_personas
        self.run                = run
        self.clock              = clock
        self.sleep              = sleep
        self.last_card_at       = None

    def poll( self ):
        """
        Read the usage meter, retrying once after five seconds before declaring `lapsed`.

        Ensures:
            - on a usage answer, updates account buckets and model placement
            - on a usage answer, writes one `engine.meter` record per bucket
            - on a usage answer, writes `engine.login { state: ok }` once when state changes
            - on failure, marks login `lapsed` and writes `engine.login { state: lapsed }` once
            - on failure, posts a sign-in card at most once per remind interval while lapsed
            - returns True when sign-in is good, False otherwise

        Raises:
            - nothing
        """
        read = read_usage_meter( self.run )
        if not is_usage_answer( read.reply ):
            self.sleep( RETRY_AFTER_SECONDS )
            read = read_usage_meter( self.run )
        now = self.clock()
        if is_usage_answer( read.reply ):
            self.account.read_meter( read.reply, read.model_list_text, now )
            for bucket in self.account.buckets:
                self.write_record( "engine.meter", { "pool": bucket.pool, "window": bucket.window, "remaining_fraction": bucket.remaining_fraction,
                                                      "reset_time": bucket.reset_time, "read_seconds": read.read_seconds } )
            if self.account.login != "ok":
                self.account.login, self.last_card_at = "ok", None
                self.write_record( "engine.login", { "state": "ok", "store": "file", "held_personas": self.list_held_personas() } )
            return True
        if self.account.login != "lapsed":
            self.account.login = "lapsed"
            self.write_record( "engine.login", { "state": "lapsed", "store": "file", "held_personas": self.list_held_personas() } )
        if self.last_card_at is None or now - self.last_card_at >= self.remind_seconds:
            self.last_card_at = now
            self.post_card( self.build_lapse_card() )
        return False

    def build_lapse_card( self ):
        """
        Build the urgent alert card for a lapsed sign-in.

        Ensures:
            - Returns a dict with keys `message`, `priority`, and `type`.
            - `message` names the host, account, and command to re-authenticate; the command sets every variable of `FILE_STORAGE_ENVIRONMENT`.
            - `priority` is `urgent` and `type` is `alert`.

        Raises:
            - nothing
        """
        variables = " ".join( f"{name}={value}" for name, value in FILE_STORAGE_ENVIRONMENT.items() )
        return { "message": ( f"AGY's sign-in on {self.host_name} has lapsed; run {variables} agy "
                              f"as {self.account_name} and sign in." ), "priority": "urgent", "type": "alert" }

    def build_status( self, overage ):
        """
        Build the `engine_account` payload for `GET /status`.

        Ensures:
            - Returns a dict with keys `login`, `buckets`, `blocked_until`, and `overage`.

        Raises:
            - nothing
        """
        return { "login": self.account.login,
                 "buckets": [ { "pool": bucket.pool, "window": bucket.window, "remaining_fraction": bucket.remaining_fraction,
                                "reset_time": bucket.reset_time } for bucket in self.account.buckets ],
                 "blocked_until": dict( self.account.blocked_until ), "overage": overage }


def fix_token_modes( home, write_record ):
    """
    Set both token files to 600 and their folder to 700 when they are looser (Section 3).

    Ensures:
        - one `engine.login.mode_fixed { path, from, to }` for each path changed, modes written as octal text; a path that
          does not exist is left alone; a path already as tight or tighter than asked is not touched
    """
    for relative, wanted in ( ( TOKEN_FOLDER, TOKEN_FOLDER_MODE ), ( TOKEN_FILE, TOKEN_FILE_MODE ), ( UNIFIED_TOKEN_FILE, TOKEN_FILE_MODE ) ):
        path = os.path.join( home, relative )
        if not os.path.exists( path ): continue
        found = os.stat( path ).st_mode & 0o777
        if found & ~wanted:
            os.chmod( path, wanted )
            write_record( "engine.login.mode_fixed", { "path": path, "from": f"{found:o}", "to": f"{wanted:o}" } )


def apply_overage_setting( home, overage, write_record ):
    """
    Write both credit switches to true for `allow` or false for `never`.

    Requires:
        - `overage` is `never` or `allow`, as `engine_account_settings.parse_overage` returns it

    Ensures:
        - each existing engine settings file ends with both switches matching `overage`
        - the folder's own `settings.json` is updated even when it holds neither key
        - the shared `~/.gemini/config/config.json` is written only when it exists and holds either key
        - a file already matching is not rewritten and writes no record
        - each written file emits one `engine.overage` record with `found` (prior values, None when absent) and `set`

    Raises:
        - ValueError when `overage` is neither `never` nor `allow`
        - OSError when a settings file cannot be read or written
    """
    if overage not in ( "never", "allow" ): raise ValueError( f"overage is never or allow, not {overage!r}" )
    wanted = overage == "allow"
    for index, relative in enumerate( ENGINE_SETTINGS_FILES ):
        path = os.path.join( home, relative )
        if not os.path.exists( path ): continue
        with open( path, encoding="utf-8" ) as handle: settings = json.load( handle )
        found = { name: settings.get( name ) for name in CREDIT_SWITCHES }
        if index == 1 and all( value is None for value in found.values() ): continue
        if all( value is wanted for value in found.values() ): continue
        settings.update( { name: wanted for name in CREDIT_SWITCHES } )
        write_whole_file( path, json.dumps( settings, indent=2 ) )
        write_record( "engine.overage", { "found": found, "set": { name: wanted for name in CREDIT_SWITCHES } } )


async def run_meter_loop( monitor, get_overage, home, write_record, stop, sleep=asyncio.sleep ):
    """
    Poll the meter on the kernel interval and enforce the overage credit setting.

    Requires:
        - monitor is the AccountMonitor, and get_overage() returns `never` or `allow`.
        - write_record(kind, data) writes to the kernel log, and stop is an asyncio.Event.
        - sleep is injectable.

    Ensures:
        - Polls the meter and reapplies the credit switches when changed, logging an alert-level `engine.overage` record.
        - Waits for `monitor.meter_seconds` or until stop is set.
        - Logs any read exception's class and text to standard error and continues the loop.

    Raises:
        - nothing
    """
    while not stop.is_set():
        try:
            await asyncio.to_thread( monitor.poll )
            apply_overage_setting( home, get_overage(), write_record )
        except Exception as error:                                       # the task must outlive any one read
            print( f"engine account read failed: {type( error ).__name__}: {error}", file=sys.stderr )
        try:
            await asyncio.wait_for( stop.wait(), timeout=monitor.meter_seconds )
        except asyncio.TimeoutError:
            pass
