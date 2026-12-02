"""
engine_account_host.py: the engine account on the host: the usage meter read at the kernel's interval, a sign-in lapse
recorded and carried to the human, the token file's mode, and the credit switches turned off at the start (sign-in and quota
spec, Sections 3, 4, 5 and 9, and its amendments of 2026-11-23: every meter read is the sign-in check).

`engine_account.py` is the pure half (what a meter reply means, what admission and a turn decide); this module is the half
that runs `agy`, reads and writes the two small files the engine keeps, and says what it did. Every process, clock, sleep and
writer is handed in, so a test drives it on a fake `agy` with no network. Standard library only.

Not here: the quota exhaustion seen on a live turn, the pool block cards and the reserve (Kernel-5), and the engines whose
`read_meter()` returns None (Jetski and Claude Code, until their adapters implement it).
"""

import asyncio
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass

from uhw_kernel.config.engine_account_settings import FILE_STORAGE_ENVIRONMENT, METER_READ_LIMIT_SECONDS

METER_COMMAND         = ( "agy", "-p", "/usage", "--output-format", "json" )
MODELS_COMMAND        = ( "agy", "models" )
RETRY_AFTER_SECONDS   = 5                     # a failed read is retried once after this long before `lapsed` is declared
TOKEN_FOLDER          = os.path.join( ".gemini", "antigravity-cli" )
TOKEN_FILE            = os.path.join( TOKEN_FOLDER, "antigravity-oauth-token" )
ENGINE_SETTINGS_FILES = ( os.path.join( TOKEN_FOLDER, "settings.json" ), os.path.join( ".gemini", "config", "config.json" ) )
CREDIT_SWITCHES       = ( "useG1Credits", "useAiCredits" )
TOKEN_FILE_MODE       = 0o600
TOKEN_FOLDER_MODE     = 0o700


@dataclass
class MeterRead:
    """One run of the meter: the parsed reply (None when it was not JSON), the engine's model list, how it ended."""
    reply           : object
    model_list_text : str
    read_seconds    : float
    exit_code       : object      # None when the process could not be run or ran out of time


def run_process( command, timeout_seconds, environment=None ):
    """
    Requires:
        - command is a list of words; timeout_seconds is a positive number

    Ensures:
        - returns ( exit code, standard output ) with the file-storage variable set, never a terminal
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
    Requires:
        - run is a function( command, timeout_seconds ) -> ( exit code or None, standard output )

    Ensures:
        - runs the meter, then the engine's model list, each inside the read's own time limit (zero tokens)
        - returns a MeterRead whose `reply` is the parsed JSON, or None when the output was not JSON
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
    One engine's account on this host: reads the meter, keeps the `EngineAccount`, writes `engine.meter` and `engine.login`,
    and posts the lapse's card, at most once for each lapse and once for each `kernel engine login remind hours` after it.
    """

    def __init__( self, account, meter_seconds, remind_hours, host_name, account_name, write_record, post_card,
                  list_held_personas=lambda: [], run=run_process, clock=time.time, sleep=time.sleep ):
        """
        Requires:
            - account is an `engine_account.EngineAccount`; the two numbers are the settings, whole and positive
            - write_record( kind, data ) writes to the kernel's log; post_card( card ) posts one card to the human
            - list_held_personas() answers the ids held in `login_held`; run, clock and sleep are injectable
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
        One meter read; a failed read is retried once after five seconds before `lapsed` is declared.

        Ensures:
            - on a usage answer: the account holds the buckets and the model placement, one `engine.meter` record for each
              bucket, and `engine.login { state: ok }` once, when the state changes
            - otherwise: the account's login is `lapsed`, `engine.login { state: lapsed }` once, and one card carrying the
              command to sign in, repeated at most once for each remind interval while the lapse lasts
            - returns True when the sign-in is good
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
        """Ensures: the one card of a lapse: the sentence of the spec, with the command to run, at urgent alert level (row 106)."""
        return { "message": ( f"AGY's sign-in on {self.host_name} has lapsed; run GEMINI_FORCE_FILE_STORAGE=true agy "
                              f"as {self.account_name} and sign in." ), "priority": "urgent", "type": "alert" }

    def build_status( self, overage ):
        """Ensures: the `engine_account` object of `GET /status`: { login, buckets, blocked_until, overage }."""
        return { "login": self.account.login,
                 "buckets": [ { "pool": bucket.pool, "window": bucket.window, "remaining_fraction": bucket.remaining_fraction,
                                "reset_time": bucket.reset_time } for bucket in self.account.buckets ],
                 "blocked_until": dict( self.account.blocked_until ), "overage": overage }


def fix_token_modes( home, write_record ):
    """
    Set the token file to 600 and its folder to 700 when they are looser (Section 3).

    Ensures:
        - one `engine.login.mode_fixed { path, from, to }` for each path changed, modes written as octal text; a path that
          does not exist is left alone; a path already as tight or tighter than asked is not touched
    """
    for relative, wanted in ( ( TOKEN_FOLDER, TOKEN_FOLDER_MODE ), ( TOKEN_FILE, TOKEN_FILE_MODE ) ):
        path = os.path.join( home, relative )
        if not os.path.exists( path ): continue
        found = os.stat( path ).st_mode & 0o777
        if found & ~wanted:
            os.chmod( path, wanted )
            write_record( "engine.login.mode_fixed", { "path": path, "from": f"{found:o}", "to": f"{wanted:o}" } )


def apply_overage_setting( home, overage, write_record ):
    """
    Write the two credit switches to match `kernel engine overage` (Section 9): both true for `allow`, both false for `never`.

    Requires:
        - overage is `never` or `allow`, as `engine_account_settings.parse_overage` returned it

    Ensures:
        - each engine settings file that exists, and the folder's own `settings.json` even when it holds neither key, ends
          with both switches matching; one `engine.overage { found, set }` for each file written, `found` holding the value
          each switch had (None when absent); a file already matching is not rewritten and writes no record
        - the shared `~/.gemini/config/config.json` is written only when it exists and holds either key

    Raises:
        - ValueError for a word that is neither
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
        temporary = path + ".tmp"
        with open( temporary, "w", encoding="utf-8" ) as handle: json.dump( settings, handle, indent=2 )
        os.replace( temporary, path )
        write_record( "engine.overage", { "found": found, "set": { name: wanted for name in CREDIT_SWITCHES } } )


async def run_meter_loop( monitor, get_overage, home, write_record, stop, sleep=asyncio.sleep ):
    """
    The task that reads the meter at the kernel's interval and keeps the credit switches as the setting says.

    Requires:
        - monitor is the AccountMonitor; get_overage() answers the word in force (`never` or `allow`)
        - write_record( kind, data ) writes to the kernel's log; stop is an asyncio.Event; sleep is injectable

    Ensures:
        - polls the meter, then writes the credit switches again if a later read found them changed (an `engine.overage`
          record, alert level), then waits `kernel engine meter seconds` or until stop is set
        - a read that raises does not end the task: its class and text go to standard error and the loop goes on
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
