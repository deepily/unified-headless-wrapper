"""
Start the kernel, run startup checks, and map runtime settings.

`run_start_checks` runs every startup refusal check in order without modifying disk on refusal. It reads `LUPIN_ROOT` and `LUPIN_CONFIG_MGR_CLI_ARGS` to build Lupin's settings reader. Next, it reads all bounded kernel settings, loads the key file, and checks the documents folders. It then requests the effective approver map from Lupin through `lupin_client.py`. Finally, it checks credentials, the owner file, account privileges, and the settings digest.

A refusal exits with code 78 and writes one sentence to standard error. A refused setting also prints its splainer line. Systemd restarts the service on other failures, and the unit never retries exit code 78. `map_runtime_settings` converts the settings into what each module receives. `serve` is the seam for runtime services, and `main` stops there.

This module imports only the standard library and this package, never Lupin.
"""

import asyncio
import configparser
import grp
import importlib
import os
import socket
import subprocess
import sys
import time
import types
from dataclasses import dataclass, field
from pathlib import Path

from uhw_kernel.capacity import OOMD_ACTIVE_COMMAND, OOMD_PRESSURE_COMMAND, HostConfig, build_oomd_reading, build_slice_command
from uhw_kernel.card_post import LUPIN_OWNER_FILE, read_owner_address
from uhw_kernel.caller_word import UNREACHABLE_SETTING, build_start_lines, build_start_record
from uhw_kernel.card_poster import CardPoster
from uhw_kernel.config.configuration_manager import ConfigurationManager
from uhw_kernel.config.configuration_reread import AdmissionConfigurationReader
from uhw_kernel.config.configuration_splainer import build_refusal_text
from uhw_kernel.config.configuration_tables import ( ConfigurationError, get_required_value, load_context_pressure,
                                                     load_context_windows )
from uhw_kernel.config.engine_account_settings import load_account_settings
from uhw_kernel.config.kernel_settings import SIGN_IN_SECTION, read_kernel_settings, requires_every_safeguard
from uhw_kernel.credential_invariants import KernelRefused, check_credential_invariants, check_sign_in
from uhw_kernel.engine_account import EngineAccount
from uhw_kernel.engine_account_host import AccountMonitor, apply_overage_setting, fix_token_modes, run_process
from uhw_kernel.gate_reader import MATCH_ACTS, MATCH_FILE_CALL, READ_ACTS, READER_SETTING, STRINGS
from uhw_kernel.host_scope import find_host_can_scope
from uhw_kernel.kept_lines import collect_records_at_start, delete_files
from uhw_kernel.kernel_clock import get_zone
from uhw_kernel.kernel_service import ServiceRefused, build_entry_points
from uhw_kernel.lifecycle import EXIT_CONFIGURATION_REFUSED, CrashGuard, check_stop_budget
from uhw_kernel.log.sweep import SweepSettings, build_sweep_settings
from uhw_kernel.lupin_client import EXIT_START_FAILED, LupinRefused, LupinUnreachable, read_approver_accounts
from uhw_kernel.lupin_connection import LUPIN_KEY_FILE, load_lupin_connection, read_lupin_key, read_start_request_timeout
from uhw_kernel.lupin_root import ( LAUNCH_VARIABLE, LAUNCH_WORDS, build_launch_refusal_text, get_settings_block, read_launch_words,
                                    read_lupin_root )
from uhw_kernel.outbound_rules import resolve_documents
from uhw_kernel.pyramid import DOCUMENT_FOLDERS
from uhw_kernel.session import PressureSettings, SessionSettings, VoiceOutSettings
from uhw_kernel.turn_end_cycle import build_turn_end_settings
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.shim.jetski_family_hook import must_record_at_start
from uhw_kernel.settings_digest import compute_settings_digest

KERNEL_VERSION = "0.0.1"
KNOWN_ENGINES  = ( "agy", "jetski", "claude" )
KNOWN_ROLES    = ( "chief_of_staff", "manager", "steward", "author", "implementer", "reviewer", "tester" )     # Phase 1 spec, Section 8
INVARIANTS     = ( "credential.owner_section", "credential.approver_map", "credential.modes", "credential.sign_in" )

DOCUMENTS_SETTING  = "kernel voice out documents"
SPILL_SETTING      = "kernel voice out abstract spill characters"
STOP_DRAIN         = "kernel stop drain seconds"
STOP_GRACE         = "kernel stop grace seconds"
DOCUMENTS_OFF_KIND = "voice.documents_off"
GATE_ALLOWS_KIND   = "kernel.gate_unreachable_allows"
# The module of the trust gate's package that holds each function the reader's setting needs.
TRUST_GATE_MODULES = { READ_ACTS: "uhw_trust_gate.plain_reader", MATCH_ACTS: "uhw_trust_gate.act_rules",
                       MATCH_FILE_CALL: "uhw_trust_gate.act_rules" }


class StartEnded( Exception ):
    """
    Signal that startup ends here.

    The `exit_code` attribute holds the exit code. The exception text is what the operator reads on standard error.
    """
    exit_code = EXIT_CONFIGURATION_REFUSED


class StartRefused( StartEnded ):
    """A refusal: exit code 78, which the unit never retries."""
    exit_code = EXIT_CONFIGURATION_REFUSED


class StartFailed( StartEnded ):
    """
    Signals that Lupin returned no usable answer.

    Exits with code 1, which the unit retries (five starts, five seconds apart).
    """
    exit_code = EXIT_START_FAILED


@dataclass
class RuntimeSettings:
    """
    Validated runtime settings handed to each module.

    Derived from the kernel settings and tables. No field has a default; every value is a setting that passed its bounds.
    """
    log_settings               : LogSettings
    host_config                : HostConfig
    stop_drain_seconds         : int
    stop_grace_seconds         : int
    crash_loop_count           : int
    crash_loop_minutes         : int
    memento_verify_max_age_hours : int
    held_turn_seconds          : int
    interrupt_exit_seconds     : int
    launch_opening_seconds     : int
    stderr_lines_per_minute    : int
    context_windows            : dict
    context_pressure           : object
    voice_out                  : VoiceOutSettings
    sweep_settings             : SweepSettings      # the log sweep's two settings, read here once (Kernel-7 plan, F3)
    turn_end                   : object = None     # turn_end_cycle.TurnEndSettings
    engine_update_policy       : str = "trust"      # `kernel engine update policy`, read once at the start: trust or vet

    def build_session_settings( self, held_turn_action, pressure_action, respin_ratio_override, compaction_action ):
        """
        Build the SessionSettings for one persona from kernel and manifest values.

        Requires:
            - the four arguments are the persona's manifest values: `watch.held_turn_action`, `pressure.action`, `pressure.respin_ratio` (or None), and `pressure.compaction_action`

        Ensures:
            - returns a SessionSettings combining the kernel's four numbers, context pressure, manifest values, resolved `voice_out` and the turn-end settings

        Raises:
            - nothing
        """
        pressure = PressureSettings( self.context_windows, self.context_pressure.class_boundary_tokens,
                                     self.context_pressure.notice_ratio, self.context_pressure.respin_ratio,
                                     self.context_pressure.compaction_drop_fraction, pressure_action, respin_ratio_override,
                                     compaction_action )
        return SessionSettings( self.held_turn_seconds, held_turn_action, self.interrupt_exit_seconds, self.launch_opening_seconds,
                                self.stderr_lines_per_minute, pressure, self.voice_out, self.turn_end, self.engine_update_policy )

    def build_crash_guard( self ):
        """Ensures: a CrashGuard on `kernel crash loop count` and `kernel crash loop minutes`."""
        return CrashGuard( self.crash_loop_count, self.crash_loop_minutes )


@dataclass( frozen=True )
class DocumentsSettings:
    """
    Document handling settings for a persona's run, settled once at the start.

    `mode` is `"write"` to write documents under the Lupin root, or `"off"` to keep the block on the card. `spill_characters` holds the `kernel voice out abstract spill characters` threshold. `record` holds the `voice.documents_off` record data to write at the start, or None.
    """
    mode             : str
    spill_characters : int
    record           : object = None

    def are_written( self ):
        """
        Return whether documents are written to files this run.

        Ensures:
            - True when `self.mode` is `"write"`, matching `finalize_pyramid`'s `documents_enabled`.

        Raises:
            - nothing
        """
        return self.mode == "write"

    def build_voice_out( self, root ):
        """
        Requires:
            - root is the Lupin root, as `read_lupin_root` returned it

        Ensures:
            - returns the session's VoiceOutSettings: the root, whether documents are written this run, the spill threshold
        """
        return VoiceOutSettings( root, self.are_written(), self.spill_characters )


def check_documents_folders( root, can_write=os.access ):
    """
    Return True when the required document folders under root exist and are writable.

    Requires:
        - root is the Lupin root path returned by `read_lupin_root`.
        - can_write is `os.access` or a test stand-in with the same signature.

    Ensures:
        - returns True when `io/tmp` and `io/write-ups` under root exist as writable directories.
        - inspects nothing else and makes no changes.

    Raises:
        - nothing
    """
    for folder in DOCUMENT_FOLDERS.values():
        path = os.path.join( root, folder )
        if not ( os.path.isdir( path ) and can_write( path, os.W_OK | os.X_OK ) ): return False
    return True


def resolve_documents_at_start( values, root, lines, check_folders=check_documents_folders ):
    """
    Resolve document settings at startup, checking folders once when required.

    Requires:
        - values is the dict returned by `read_kernel_settings`; root is the Lupin root; lines are the splainer's lines
        - check_folders( root ) -> bool is `check_documents_folders` or a test stand-in

    Ensures:
        - `off`: nothing is checked, mode off, no record
        - `upload`: nothing is checked, mode off, one record with reason `upload_unavailable`
        - `write` or `auto` on writable folders: mode write, no record
        - `auto` on folders missing or not writable: mode off, one record with reason `folders_unwritable`
        - returns DocumentsSettings with record `{ "configured": <word>, "reason": <reason> }` when a record is present

    Raises:
        - StartRefused (exit code 78), with the setting's splainer line, when `write` finds folders missing or not writable
    """
    word       = values[ DOCUMENTS_SETTING ]
    resolution = resolve_documents( word, lambda: check_folders( root ) )
    if resolution[ "refused" ]:
        folders = " and ".join( os.path.join( root, folder ) for folder in DOCUMENT_FOLDERS.values() )
        error   = ConfigurationError( DOCUMENTS_SETTING, f"is write, and {folders} must both exist and be writable by this account" )
        raise StartRefused( build_refusal_text( error, lines ) )
    record = None
    if resolution[ "reason" ] is not None:
        record = { "configured": word, "reason": resolution[ "reason" ] }
    return DocumentsSettings( resolution[ "mode" ], values[ SPILL_SETTING ], record )


def load_trust_gate( values, lines ):
    """
    Load the trust gate's functions the reader's setting needs.

    Requires:
        - values is what `read_kernel_settings` returned; lines are the splainer's lines

    Ensures:
        - with `strings` returns None and imports nothing of the trust gate
        - with `observe` or `acts` returns an object holding `read_acts`, `match_acts` and `match_file_call`

    Raises:
        - StartRefused (exit code 78), naming the setting and printing its splainer line, when a module cannot be imported or
          offers no such function
    """
    word = values[ READER_SETTING ]
    if word == STRINGS: return None
    functions = {}
    for name, module in TRUST_GATE_MODULES.items():
        try:
            functions[ name ] = getattr( importlib.import_module( module ), name )
        except Exception as problem:                             # an import may fail in any way; each one refuses the start
            why = f"is {word}, and the trust gate's {name} cannot be loaded from {module}: {type( problem ).__name__}: {problem}"
            raise StartRefused( build_refusal_text( ConfigurationError( READER_SETTING, why ), lines ) ) from None
    return types.SimpleNamespace( **functions )


@dataclass
class StartState:
    """
    What the start knows when every refusal has been passed.

    The key is held for the notification client and is never printed.
    """
    root                : str
    settings_block      : str
    manager             : object
    pairs               : dict
    values              : object
    admission_reader    : object
    account_settings    : object
    connection          : object
    owner_address       : str
    approver_accounts   : dict
    settings_sha256     : str
    runtime             : RuntimeSettings
    splainer_lines      : dict
    account_privileged  : bool
    documents           : DocumentsSettings
    key                 : str = field( repr=False, default="" )
    monitor             : object = None
    pending_cards       : list = field( default_factory=list )
    card_poster         : object = None
    trust_gate          : object = None                           # the trust gate's `read_acts` and `match_acts`; None with `strings`

    def build_started_fields( self, home ):
        """
        Build the initial fields for the `kernel.started` event.

        Later startup steps add `slice_bound`, `previous_run`, `reattached`, `resume_pending`, `crash_looping`, `schema_migrated_from`, `boot_id`, and `start_reason`.

        Ensures:
            - returns a dict with `version`, `host`, `settings_sha256`, `settings_block`, `persona_account_privileged`, `invariants`
              and `gate_reader`, the reader's value in force for this run

        Raises:
            - nothing
        """
        return { "version": KERNEL_VERSION, "host": socket.gethostname(), "settings_sha256": self.settings_sha256,
                 "settings_block": self.settings_block, "persona_account_privileged": self.account_privileged,
                 "invariants": list( INVARIANTS ), "gate_reader": self.values[ READER_SETTING ] }


def read_launch_overrides( environment ):
    """
    Requires:
        - environment holds a launch variable `read_launch_words` has already passed

    Ensures:
        - returns lupin's overrides, the words of the variable beyond its three, as a dict; None when there are none
    """
    held      = dict( word.split( "=", 1 ) for word in environment[ LAUNCH_VARIABLE ].split( " " ) if "=" in word )
    overrides = { name: value for name, value in held.items() if name not in LAUNCH_WORDS }
    return overrides or None


def read_total_memory_bytes( path="/proc/meminfo" ):
    """
    Ensures:
        - returns the host's MemTotal in bytes

    Raises:
        - StartRefused when the file cannot be read or holds no MemTotal line
    """
    try:
        with open( path ) as handle:
            for line in handle:
                if line.startswith( "MemTotal:" ): return int( line.split()[ 1 ] ) * 1024
    except OSError as error:
        raise StartRefused( f"cannot read the host's memory total from {path}: {type( error ).__name__}" ) from None
    raise StartRefused( f"{path} holds no MemTotal line" )


def detect_privileged_account( run=subprocess.run, group_names=None ):
    """
    Report whether the account has passwordless sudo or docker group membership.

    Requires:
        - run is subprocess.run or a compatible callable.
        - group_names is an iterable of group names, or None to use the current process groups.

    Ensures:
        - returns True when the account is in the docker group or has passwordless sudo.
        - returns False when run raises OSError or subprocess.TimeoutExpired.

    Raises:
        - nothing
    """
    if group_names is None:
        group_names = [ grp.getgrgid( identifier ).gr_name for identifier in os.getgroups() ]
    if "docker" in group_names: return True
    try:
        return run( [ "sudo", "-n", "true" ], capture_output=True, stdin=subprocess.DEVNULL, timeout=10 ).returncode == 0
    except ( OSError, subprocess.TimeoutExpired ):
        return False


def map_runtime_settings( values, admission, context_windows, context_pressure, total_memory_bytes, voice_out ):
    """
    Build RuntimeSettings from kernel values, admission config, and host memory.

    Requires:
        - `values` is what `read_kernel_settings` returned.
        - `admission` is an `AdmissionConfiguration` with reserve and memory settings.
        - `context_windows` and `context_pressure` come from their table loaders.
        - `total_memory_bytes` is the host memory from `read_total_memory_bytes`.
        - `voice_out` is the `VoiceOutSettings` resolved by the documents start check.

    Ensures:
        - Returns a `RuntimeSettings` with log, host, lifecycle, context, voice, and sweep settings.
        - `HostConfig` combines admission reserve and memory settings with host class, pressure, and idle clocks.

    Raises:
        - nothing
    """
    host = HostConfig( total_memory_bytes, values[ "kernel host class" ], admission.settings.host_reserve_ratio,
                       admission.settings.host_reserve_floor_bytes, values[ "kernel host pressure ratio" ],
                       values[ "kernel host pressure rearm" ], admission.memory_settings.notice_ratio,
                       admission.memory_settings.respin_ratio, admission.memory_settings.respin_window_hours,
                       values[ "kernel fleet idle hibernate minutes" ], values[ "kernel host idle hibernate minutes under pressure" ] )
    return RuntimeSettings( LogSettings( values[ "kernel log segment max megabytes" ], values[ "kernel log frame max kilobytes" ] ), host,
                            values[ STOP_DRAIN ], values[ STOP_GRACE ],
                            values[ "kernel crash loop count" ], values[ "kernel crash loop minutes" ],
                            values[ "kernel memento verify max age hours" ], values[ "kernel watch held turn seconds" ],
                            values[ "kernel interrupt exit seconds" ], values[ "kernel launch opening seconds" ],
                            values[ "kernel log stderr lines per minute" ], context_windows, context_pressure, voice_out,
                            build_sweep_settings( values ), build_turn_end_settings( values ), values[ "kernel engine update policy" ] )


def build_settings_reader( environment, root, words, reset_singleton=False ):
    """
    Requires:
        - root and words are what `read_lupin_root` and `read_launch_words` returned

    Ensures:
        - returns lupin's ConfigurationManager (the copied reader) built from the launch variable's three words; its
          output is swallowed, and the overrides beyond the three are handed to it

    Raises:
        - StartRefused, in lupin's own sentence, when no settings file or no such block exists
    """
    arguments = { "config_path": root + words[ "config_path" ], "splainer_path": root + words[ "splainer_path" ],
                  "config_block_id": get_settings_block( words ), "silent": True, "cli_args": read_launch_overrides( environment ) }
    if reset_singleton: arguments[ "_reset_singleton" ] = True
    try:
        return ConfigurationManager( **arguments )
    except ( AssertionError, OSError, ValueError, KeyError, configparser.Error ) as error:
        raise StartRefused( f"the settings reader cannot be built: {error}" ) from None


def run_start_checks( environment, home, open_url=None, run=subprocess.run, group_names=None, memory_path="/proc/meminfo",
                      reset_singleton=False, check_folders=check_documents_folders ):
    """
    Every refusal of the start, in order. Nothing on disk changes.

    Requires:
        - environment maps variable names to values; home is the kernel's account's home folder
        - open_url, run, group_names, memory_path, reset_singleton and check_folders are for tests

    Ensures:
        - returns a StartState when no check refuses

    Raises:
        - StartFailed (exit code 1) with the client's sentence when Lupin is unreachable or does not answer in time
        - StartRefused (exit code 78) with the sentence to print: the variables' sentence for the root and the launch variable; lupin's for
          a reader that cannot be built; the kernel's sentence and the setting's splainer line for a refused setting;
          the client's for a Lupin that does not answer; the credential check's; the account's; the documents setting's,
          for `write` on documents folders that are missing or not writable; the reader's setting's, for a trust gate that
          cannot be loaded with `observe` or `acts`
    """
    try:
        root  = read_lupin_root( environment )
        words = read_launch_words( environment )
    except ConfigurationError as error:
        raise StartRefused( build_launch_refusal_text( error ) ) from None
    manager = build_settings_reader( environment, root, words, reset_singleton )
    try:
        lines = dict( manager.splainer.items( "default" ) )
    except configparser.Error:
        raise StartRefused( "the settings reader holds no splainer lines: lupin-app-splainer.ini has no [default] section" ) from None
    pairs = { key: manager.get( key, silent=True ) for key in manager.get_keys() }
    try:
        context_windows   = load_context_windows( pairs, KNOWN_ENGINES )
        context_pressure  = load_context_pressure( pairs )
        values            = read_kernel_settings( pairs )                       # after the tables' loaders, so a bad table row is named first (row 142)
        try:
            check_stop_budget( values[ STOP_DRAIN ], values[ STOP_GRACE ] )    # a stop that could outlast the unit's limit is refused here (row 277, ruling 2)
        except ValueError as problem:
            raise ConfigurationError( STOP_DRAIN, str( problem ) ) from None
        reader            = AdmissionConfigurationReader( manager, KNOWN_ENGINES, KNOWN_ROLES, read_launch_overrides( environment ) )
        account_settings  = load_account_settings( pairs )
        connection        = load_lupin_connection( pairs )
        key               = read_lupin_key( connection )
        start_timeout     = read_start_request_timeout( pairs )
        owner_path        = get_required_value( pairs, LUPIN_OWNER_FILE )
        try:
            owner_address = read_owner_address( owner_path )
        except ValueError as problem:
            raise ConfigurationError( LUPIN_OWNER_FILE, str( problem ).split( ": ", 1 )[ 1 ] ) from None
    except ConfigurationError as error:
        raise StartRefused( build_refusal_text( error, lines ) ) from None
    documents = resolve_documents_at_start( values, root, lines, check_folders )
    trust_gate = load_trust_gate( values, lines )
    try:
        kwargs = {} if open_url is None else { "open_url": open_url }
        approver_accounts = read_approver_accounts( connection.url, key, pairs[ LUPIN_KEY_FILE ].strip(), start_timeout, **kwargs )
    except LupinUnreachable as failure:
        raise StartFailed( str( failure ) ) from None
    except LupinRefused as refusal:
        raise StartRefused( str( refusal ) ) from None
    try:
        check_credential_invariants( home, connection.key_file, approver_accounts )
        check_sign_in( home, values[ SIGN_IN_SECTION ], owner_address, approver_accounts )
    except KernelRefused as refusal:
        raise StartRefused( str( refusal ) ) from None
    privileged = detect_privileged_account( run, group_names )
    if privileged and requires_every_safeguard( values[ "kernel host class" ] ):
        raise StartRefused( "the kernel's account has passwordless sudo or is in the docker group, and a production host starts "
                            "only on an unprivileged account" )
    runtime = map_runtime_settings( values, reader.configuration, context_windows, context_pressure, read_total_memory_bytes( memory_path ),
                                    documents.build_voice_out( root ) )
    return StartState( root, get_settings_block( words ), manager, pairs, values, reader, account_settings, connection, owner_address,
                       approver_accounts, compute_settings_digest( pairs ), runtime, lines, privileged, documents, key, trust_gate=trust_gate )


def bind_slice( budget_bytes, run=subprocess.run ):
    """
    Bound `lupin-personas.slice` at the given byte budget.

    Ensures:
        - runs the command from `build_slice_command(budget_bytes)` with a 30-second timeout
        - returns True when the command exits with status 0 (`kernel.started`'s `slice_bound`)
        - returns False on a non-zero exit, `OSError`, or `subprocess.TimeoutExpired`

    Raises:
        - nothing
    """
    try:
        return run( build_slice_command( budget_bytes ), capture_output=True, stdin=subprocess.DEVNULL, timeout=30 ).returncode == 0
    except ( OSError, subprocess.TimeoutExpired ):
        return False


def read_host_oomd( run=subprocess.run ):
    """
    Read systemd-oomd's state once at the start, beside `slice_bound`.

    Ensures:
        - runs `systemctl is-active systemd-oomd` and `systemctl --user show lupin-kernel -p ManagedOOMMemoryPressure --value`,
          each with a 10-second timeout
        - returns `build_oomd_reading` of their answers (`kernel.started`'s and `/status`'s `host.oomd`); a command that cannot
          be run is an answer that cannot be read

    Raises:
        - nothing
    """
    def ask( command ):
        """Ensures: ( exit code, standard output ), or None when the command could not be run."""
        try:
            done = run( command, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=10 )
        except ( OSError, subprocess.TimeoutExpired ):
            return None
        return done.returncode, done.stdout or ""
    return build_oomd_reading( ask( OOMD_ACTIVE_COMMAND ), ask( OOMD_PRESSURE_COMMAND ) )


def prepare_engine_account( state, home, run=run_process, clock=time.time, sleep=time.sleep ):
    """
    Prepare the engine account and run the initial meter poll at startup.

    Tightens token file permissions, applies the overage setting, and checks sign-in via the first poll. A lapsed sign-in is handled by the kernel and does not block startup.

    Requires:
        - `state` is the value returned by `run_start_checks`.
        - `run`, `clock`, and `sleep` are the meter's process runner, clock, and sleep callables.

    Ensures:
        - sets `state.card_poster` as the kernel's single card writer.
        - sets `state.monitor` to the `AccountMonitor` polled by the meter task, routing its cards to `state.card_poster`.
        - queues pre-serve cards in `state.pending_cards` for the serve step to post.
        - returns the records to write in order to the kernel's log.

    Raises:
        - nothing
    """
    records = []
    write   = lambda kind, data: records.append( ( kind, data ) )
    timings = state.account_settings.timings
    state.card_poster = CardPoster( state.connection.url, state.owner_address, state.key, state.pending_cards )
    state.monitor = AccountMonitor( EngineAccount(), timings.meter_seconds, timings.login_remind_hours, socket.gethostname(), os.path.basename( home.rstrip( "/" ) ) or "kernel",
                                    write, state.card_poster.post_card, run=run, clock=clock, sleep=sleep )
    fix_token_modes( home, write )
    apply_overage_setting( home, state.admission_reader.configuration.overage, write )
    state.monitor.poll()
    return records


def build_gate_allows_record( values ):
    """
    Build the record of an allowing gate, written at a start whose setting says allow.

    Requires:
        - values is what `read_kernel_settings` returned

    Ensures:
        - returns ( `kernel.gate_unreachable_allows`, { setting, value } ) when `kernel gate unreachable decision` is `allow`
        - returns None otherwise

    Raises:
        - nothing
    """
    value = values[ UNREACHABLE_SETTING ]
    if not must_record_at_start( value ): return None
    return GATE_ALLOWS_KIND, { "setting": UNREACHABLE_SETTING, "value": value }


async def write_started( state, home, later_fields, preceding_records=() ):
    """
    Write preceding records and a durable kernel.started event to the kernel log.

    Requires:
        - `state` is the result of `run_start_checks`
        - `later_fields` holds the fields from later startup steps

    Ensures:
        - opens the kernel log under `<home>/.lupin/kernel/log/` and closes it after writing
        - appends each entry in `preceding_records` (such as engine account records) first
        - appends `kernel.started` durably with the merged startup fields and returns those fields

    Raises:
        - nothing
    """
    log    = SessionLog( Path( home ) / ".lupin" / "kernel" / "log", None, state.runtime.log_settings, zone=get_zone( state.pairs ) )
    fields = { **state.build_started_fields( home ), **later_fields }
    await log.start()
    for kind, data in preceding_records: log.append( kind, data )
    await log.append( "kernel.started", fields, durable=True )
    await log.close()
    return fields


def main( environment=None, home=None, stderr=None, serve=None, bind=bind_slice, account_run=run_process, account_sleep=time.sleep,
          prepare=None, read_oomd=read_host_oomd, read_can_scope=find_host_can_scope, **checks ):
    """
    The kernel's start.

    Requires:
        - environment and home default to the process's own; bind( budget_bytes ) -> bool binds the slice (a test passes a
          stand-in, since the default runs `systemctl`); account_run and account_sleep are the meter's process and sleep
          (a test passes a fake `agy`, since the default runs the real one); prepare( state, home ) -> dict, when given, runs the registry, socket
          and reattach steps and returns the later fields of `kernel.started` (it raises ServiceRefused); serve( state, fields ) is called
          with the state and the fields written, when given, and is the serving loop; read_oomd() -> dict reads `host.oomd`
          once (a test passes a stand-in, since the default runs `systemctl`); read_can_scope() -> bool says whether the host makes
          scopes (a test passes a stand-in; the default is the one `PersonaHost.use_scope` takes); `checks` go to `run_start_checks` (tests)

    Ensures:
        - `kernel.started` carries `slice_bound` and `oomd`, read once here, beside the later fields
        - returns 78 after one sentence on standard error for a refusal and 1 for a Lupin that gave no usable answer; nothing
          on disk has changed
        - otherwise writes the engine account's records, one `voice.documents_off` when the documents start check gave a
          reason, one `kernel.gate_unreachable_allows` when the gate setting says `allow`, one
          `kernel.callers_asserted` on a host that cannot make scopes, one `gate.unreachable` for each kept line `prepare` left in an open row's folder, then `kernel.started`; the kept files are deleted only after those records are written, calls `serve` when given, and returns 0
    """
    environment = os.environ if environment is None else environment
    home        = os.path.expanduser( "~" ) if home is None else home
    stderr      = sys.stderr if stderr is None else stderr
    try:
        state = run_start_checks( environment, home, **checks )
    except StartEnded as ended:
        print( str( ended ), file=stderr )
        return ended.exit_code
    records = prepare_engine_account( state, home, account_run, sleep=account_sleep )
    if state.documents.record is not None: records.append( ( DOCUMENTS_OFF_KIND, state.documents.record ) )
    allows = build_gate_allows_record( state.values )
    if allows is not None: records.append( allows )
    can_scope = read_can_scope()
    for line in build_start_lines( can_scope ): print( line, file=stderr )
    asserted = build_start_record( can_scope )
    if asserted is not None: records.append( asserted )
    try:
        later = {} if prepare is None else prepare( state, home )
    except ServiceRefused as refused:
        print( str( refused ), file=stderr )
        return EXIT_CONFIGURATION_REFUSED
    kept_entries = []
    if prepare is not None:
        kept_records, kept_entries = collect_records_at_start( home )      # the lines the shims kept for a kernel that was not there; their files stay until the records are in the log
        records.extend( kept_records )
    host    = { "slice_bound": bind( state.runtime.host_config.budget_bytes ), "oomd": read_oomd() }
    fields  = asyncio.run( write_started( state, home, { **host, **later }, records ) )
    delete_files( kept_entries )                                    # only now: a failure before this point loses no line
    if serve is not None: serve( state, fields )
    return 0


def run_service( start=None, entry_points=None ):
    """
    Start the kernel service in the current user's home directory.

    Requires:
        - start is None (uses `main`) or a callable matching `main`.
        - entry_points is None (uses `build_entry_points`) or a callable returning `(prepare, serve)`.

    Ensures:
        - Resolves the account's home directory and builds the `prepare` and `serve` entry points.
        - Calls `start` with `home`, `prepare`, and `serve` wired to run until stopped.
        - Returns the exit code from `start`.

    Raises:
        - nothing
    """
    start        = main if start is None else start
    entry_points = build_entry_points if entry_points is None else entry_points
    home         = os.path.expanduser( "~" )
    prepare, serve = entry_points( home )
    return start( home=home, prepare=prepare, serve=serve )


if __name__ == "__main__":
    sys.exit( run_service() )
