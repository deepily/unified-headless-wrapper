"""
The kernel's start (kernel lifecycle spec, Section 5, steps 1 and 2 and the record of step 8; Phase 1 spec, amendments of
2026-11-23 to 2026-11-30).

`run_start_checks` is every refusal the start can make, in order, and nothing on disk changes when one is made:

    1  both variables read (`LUPIN_ROOT`, `LUPIN_CONFIG_MGR_CLI_ARGS`); lupin's settings reader built from them
    2  every kernel setting read, each required and bounded; the key read from its file; the documents folders checked
       under `kernel voice out documents` (Phase 1 spec, amendment of 2026-12-02, row 216, ruling 14)
    3  one request to Lupin through `lupin_client.py` (the effective approver map)
    4  the credential checks, the owner file, the account's privilege, the settings' digest

A refusal ends the start with exit code 78, one sentence on standard error (a refused setting is followed by its splainer
line), and is not retried: systemd restarts the service and the unit never retries a 78. `map_runtime_settings` turns the
settings into what each module is handed. The later steps of Section 5 (the registry, the socket, the descriptor store, the
sockets to Lupin) are other rows; `serve` is the seam where they plug in, and `main` stops there until they do.

Nothing from lupin is imported. The standard library and this package only.
"""

import asyncio
import configparser
import grp
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from uhw_kernel.capacity import HostConfig, build_slice_command
from uhw_kernel.card_post import LUPIN_OWNER_FILE, read_owner_address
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
from uhw_kernel.kernel_service import ServiceRefused, build_entry_points
from uhw_kernel.lifecycle import EXIT_CONFIGURATION_REFUSED, CrashGuard, StopSequence
from uhw_kernel.lupin_client import EXIT_START_FAILED, LupinRefused, LupinUnreachable, read_approver_accounts
from uhw_kernel.lupin_connection import LUPIN_KEY_FILE, load_lupin_connection, read_lupin_key, read_start_request_timeout
from uhw_kernel.lupin_root import ( LAUNCH_VARIABLE, LAUNCH_WORDS, build_launch_refusal_text, get_settings_block, read_launch_words,
                                    read_lupin_root )
from uhw_kernel.outbound_rules import resolve_documents
from uhw_kernel.pyramid import DOCUMENT_FOLDERS
from uhw_kernel.session import PressureSettings, SessionSettings, VoiceOutSettings
from uhw_kernel.session_log import LogSettings, SessionLog
from uhw_kernel.settings_digest import compute_settings_digest

KERNEL_VERSION = "0.0.1"
KNOWN_ENGINES  = ( "agy", "jetski", "claude" )
KNOWN_ROLES    = ( "chief_of_staff", "manager", "steward", "author", "implementer", "reviewer", "tester" )     # Phase 1 spec, Section 8
INVARIANTS     = ( "credential.owner_section", "credential.approver_map", "credential.modes", "credential.sign_in" )

DOCUMENTS_SETTING  = "kernel voice out documents"
SPILL_SETTING      = "kernel voice out abstract spill characters"
DOCUMENTS_OFF_KIND = "voice.documents_off"


class StartEnded( Exception ):
    """The start ends here; `exit_code` is the code and the text is what the operator reads on standard error."""
    exit_code = EXIT_CONFIGURATION_REFUSED


class StartRefused( StartEnded ):
    """A refusal: exit code 78, which the unit never retries."""
    exit_code = EXIT_CONFIGURATION_REFUSED


class StartFailed( StartEnded ):
    """No usable answer from Lupin: exit code 1, which the unit retries (five starts, five seconds apart)."""
    exit_code = EXIT_START_FAILED


@dataclass
class RuntimeSettings:
    """
    What each module is handed, from the 51 kernel settings and the tables (integration review, section C). No value here has
    a default: every one is a setting that passed its bounds.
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

    def build_session_settings( self, held_turn_action, pressure_action, respin_ratio_override, compaction_action ):
        """
        Requires:
            - the four arguments are the persona's manifest values: `watch.held_turn_action`, `pressure.action`,
              `pressure.respin_ratio` (or None) and `pressure.compaction_action`

        Ensures:
            - returns the SessionSettings of one persona: the kernel's four numbers and context pressure, the manifest's four words,
              and the documents settings the start resolved (`voice_out`)
        """
        pressure = PressureSettings( self.context_windows, self.context_pressure.class_boundary_tokens,
                                     self.context_pressure.notice_ratio, self.context_pressure.respin_ratio,
                                     self.context_pressure.compaction_drop_fraction, pressure_action, respin_ratio_override,
                                     compaction_action )
        return SessionSettings( self.held_turn_seconds, held_turn_action, self.interrupt_exit_seconds, self.launch_opening_seconds,
                                self.stderr_lines_per_minute, pressure, self.voice_out )

    def build_stop_sequence( self ):
        """Ensures: a StopSequence on `kernel stop drain seconds` and `kernel stop grace seconds`."""
        return StopSequence( self.stop_drain_seconds, self.stop_grace_seconds )

    def build_crash_guard( self ):
        """Ensures: a CrashGuard on `kernel crash loop count` and `kernel crash loop minutes`."""
        return CrashGuard( self.crash_loop_count, self.crash_loop_minutes )


@dataclass( frozen=True )
class DocumentsSettings:
    """
    How a persona's documents are handled for this run, settled once at the start (row 216, rulings 13 and 14).

    mode             : "write" (documents are written under the Lupin root) or "off" (the block stays on the card)
    spill_characters : `kernel voice out abstract spill characters`
    record           : the data of the one `voice.documents_off` record to write at the start, or None
    """
    mode             : str
    spill_characters : int
    record           : object = None

    def are_written( self ):
        """Ensures: True when documents are written to files this run: `finalize_pyramid`'s `documents_enabled`."""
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
    Requires:
        - root is the Lupin root, as `read_lupin_root` returned it; can_write is os.access or a stand-in (tests)

    Ensures:
        - returns True when `io/tmp` and `io/write-ups` under root both exist as folders this account can create files in
        - looks at nothing else and changes nothing
    """
    for folder in DOCUMENT_FOLDERS.values():
        path = os.path.join( root, folder )
        if not ( os.path.isdir( path ) and can_write( path, os.W_OK | os.X_OK ) ): return False
    return True


def resolve_documents_at_start( values, root, lines, check_folders=check_documents_folders ):
    """
    The documents start check (row 216, ruling 14): the folders are checked once, and what follows depends on the word.

    Requires:
        - values is what `read_kernel_settings` returned; root the Lupin root; lines the splainer's lines
        - check_folders( root ) -> bool is `check_documents_folders` or a stand-in (tests)

    Ensures:
        - `off`: nothing is checked, mode off, no record
        - `upload`: nothing is checked, mode off, one record with reason `upload_unavailable`
        - `write` or `auto` on writable folders: mode write, no record
        - `auto` on folders missing or not writable: mode off, one record with reason `folders_unwritable`
        - returns the DocumentsSettings; the record's data is { "configured": <the word>, "reason": <the reason> }

    Raises:
        - StartRefused (exit code 78), with the setting's splainer line, for `write` on folders missing or not writable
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


@dataclass
class StartState:
    """What the start knows when every refusal has been passed. The key is held for the notification client and is never printed."""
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

    def build_started_fields( self, home ):
        """
        Ensures:
            - returns the fields of `kernel.started` this part of the start knows: version, host, settings_sha256,
              settings_block, persona_account_privileged and the invariants checked; the later steps add their own
              (`slice_bound`, `previous_run`, `reattached`, `resume_pending`, `crash_looping`, `schema_migrated_from`)
        """
        return { "version": KERNEL_VERSION, "host": socket.gethostname(), "settings_sha256": self.settings_sha256,
                 "settings_block": self.settings_block, "persona_account_privileged": self.account_privileged,
                 "invariants": list( INVARIANTS ) }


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
    Requires:
        - run is subprocess.run or a stand-in; group_names is the account's group names, or None for the process's own

    Ensures:
        - returns True when the account has passwordless `sudo` or is in the `docker` group (credential exposure spec, D50)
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
    Requires:
        - values is what `read_kernel_settings` returned; admission an AdmissionConfiguration (reserve ratio and floor,
          the three memory settings); context_windows and context_pressure what the tables' loaders returned
        - total_memory_bytes is the host's, from `read_total_memory_bytes`
        - voice_out is the VoiceOutSettings the documents start check resolved

    Ensures:
        - returns the RuntimeSettings; `HostConfig` takes four sources: the admission's reserve ratio and floor, the memory
          settings' notice, respin and window, `kernel host class`, the two pressure settings and the idle clocks
    """
    host = HostConfig( total_memory_bytes, values[ "kernel host class" ], admission.settings.host_reserve_ratio,
                       admission.settings.host_reserve_floor_bytes, values[ "kernel host pressure ratio" ],
                       values[ "kernel host pressure rearm" ], admission.memory_settings.notice_ratio,
                       admission.memory_settings.respin_ratio, admission.memory_settings.respin_window_hours,
                       values[ "kernel fleet idle hibernate minutes" ], values[ "kernel host idle hibernate minutes under pressure" ] )
    return RuntimeSettings( LogSettings( values[ "kernel log segment max megabytes" ], values[ "kernel log frame max kilobytes" ] ), host,
                            values[ "kernel stop drain seconds" ], values[ "kernel stop grace seconds" ],
                            values[ "kernel crash loop count" ], values[ "kernel crash loop minutes" ],
                            values[ "kernel memento verify max age hours" ], values[ "kernel watch held turn seconds" ],
                            values[ "kernel interrupt exit seconds" ], values[ "kernel launch opening seconds" ],
                            values[ "kernel log stderr lines per minute" ], context_windows, context_pressure, voice_out )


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
          for `write` on documents folders that are missing or not writable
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
        values            = read_kernel_settings( pairs )
        context_windows   = load_context_windows( pairs, KNOWN_ENGINES )
        context_pressure  = load_context_pressure( pairs )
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
                       approver_accounts, compute_settings_digest( pairs ), runtime, lines, privileged, documents, key )


def bind_slice( budget_bytes, run=subprocess.run ):
    """
    Ensures:
        - runs the command that bounds `lupin-personas.slice` at the budget (host capacity spec, Section 3)
        - returns True when it succeeded: `kernel.started`'s `slice_bound`
    """
    try:
        return run( build_slice_command( budget_bytes ), capture_output=True, stdin=subprocess.DEVNULL, timeout=30 ).returncode == 0
    except ( OSError, subprocess.TimeoutExpired ):
        return False


def prepare_engine_account( state, home, run=run_process, clock=time.time, sleep=time.sleep ):
    """
    The engine account at the start (sign-in and quota spec, Sections 3, 5 and 9): the token file's mode tightened, the
    credit switches written to match `kernel engine overage`, and the first meter read, which is also the sign-in check.
    A lapsed sign-in is a condition the kernel manages and never a refusal of the start.

    Requires:
        - state is what `run_start_checks` returned; run, clock and sleep are the meter's process, clock and sleep

    Ensures:
        - sets `state.card_poster`, the kernel's one card writer, and `state.monitor` (the AccountMonitor the meter task polls),
          whose cards go to that writer: before the serve step they wait on `state.pending_cards`, which the serve step posts
          (row 216, ruling 12)
        - returns the records to write, in order, to the kernel's log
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


async def write_started( state, home, later_fields, preceding_records=() ):
    """
    Requires:
        - state is what `run_start_checks` returned; later_fields are the fields of the later steps

    Ensures:
        - opens the kernel's log under `<home>/.lupin/kernel/log/`, writes the preceding records (the engine account's), then
          `kernel.started` (durable), and closes it
        - returns the fields written
    """
    log    = SessionLog( Path( home ) / ".lupin" / "kernel" / "log", None, state.runtime.log_settings )
    fields = { **state.build_started_fields( home ), **later_fields }
    await log.start()
    for kind, data in preceding_records: log.append( kind, data )
    await log.append( "kernel.started", fields, durable=True )
    await log.close()
    return fields


def main( environment=None, home=None, stderr=None, serve=None, bind=bind_slice, account_run=run_process, account_sleep=time.sleep,
          prepare=None, **checks ):
    """
    The kernel's start.

    Requires:
        - environment and home default to the process's own; bind( budget_bytes ) -> bool binds the slice (a test passes a
          stand-in, since the default runs `systemctl`); account_run and account_sleep are the meter's process and sleep
          (a test passes a fake `agy`, since the default runs the real one); prepare( state, home ) -> dict, when given, runs the registry, socket
          and reattach steps and returns the later fields of `kernel.started` (it raises ServiceRefused); serve( state, fields ) is called
          with the state and the fields written, when given, and is the serving loop; `checks` go to `run_start_checks` (tests)

    Ensures:
        - returns 78 after one sentence on standard error for a refusal and 1 for a Lupin that gave no usable answer; nothing
          on disk has changed
        - otherwise writes the engine account's records, one `voice.documents_off` when the documents start check gave a
          reason, then `kernel.started`, calls `serve` when given, and returns 0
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
    try:
        later = {} if prepare is None else prepare( state, home )
    except ServiceRefused as refused:
        print( str( refused ), file=stderr )
        return EXIT_CONFIGURATION_REFUSED
    fields  = asyncio.run( write_started( state, home, { "slice_bound": bind( state.runtime.host_config.budget_bytes ), **later }, records ) )
    if serve is not None: serve( state, fields )
    return 0


def run_service( start=None, entry_points=None ):
    """
    Requires:
        - start and entry_points are None (the real `main` and `kernel_service.build_entry_points`) or injected (testing)

    Ensures:
        - the kernel starts in the account's own home and, once `kernel.started` is written, serves until it is stopped:
          `main` with the registry, socket and reattach step and the service loop wired, never the bare start
        - returns `main`'s exit code
    """
    start        = main if start is None else start
    entry_points = build_entry_points if entry_points is None else entry_points
    home         = os.path.expanduser( "~" )
    prepare, serve = entry_points( home )
    return start( home=home, prepare=prepare, serve=serve )


if __name__ == "__main__":
    sys.exit( run_service() )
