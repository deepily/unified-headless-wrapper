"""
Manage personas on this host, turning registry rows into running sessions and back.

`PersonaHost` implements the six `api.KernelServices` operations: `resolve_requests`,
`provision`, `deliver`, `begin_dismissal`, `begin_respin`, and `adopt`. It provisions
working trees, manifests, and engines, delivers messages (waking idle personas), and
handles dismissal, respin, and systemd engine adoption. Nothing from `lupin` is imported.
External effects (working tree, launch, clock, descriptor store) are passed as constructor
arguments so tests can inject fakes.
"""

import asyncio
import hashlib
import importlib
import json
import contextlib
import os
import select
import signal
import sys
import threading
import time
import uuid
from dataclasses import dataclass, fields, replace
from datetime import time as time_of_day_type
from functools import partial
from pathlib import Path

import yaml

from uhw_kernel.admission import CapacityContext, QuotaContext
from uhw_kernel.capacity import CgroupReader, MemoryLines, build_oom_killed_record, count_fitting, get_memory_status, has_room_to_wake, report_oom_kill
from uhw_kernel import frame_delivery
from uhw_kernel.config.configuration_reread import build_refusal_message
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.config.kernel_settings import SIGN_IN_SECTION
from uhw_kernel.control_api import API_MINIMUM, API_VERSION, Caller, KernelError, validate_patch
from uhw_kernel.credential_invariants import read_service_login
from uhw_kernel.engine_account import QuotaPolicy
from uhw_kernel.engine_account_host import CONFIG_FOLDER, TOKEN_FOLDER, SHARED_HOOK_FILE, make_shared_hook_file
from uhw_kernel.file_reading import read_text_file
from uhw_kernel.host_scope import find_host_can_scope
from uhw_kernel.events import InboundMessage, SessionState
from uhw_kernel.frame_delivery import build_broadcast_acknowledger, build_receipt_sender
from uhw_kernel.kernel_clock import get_now, get_zone
from uhw_kernel.gate_rules import match_contract
from uhw_kernel.inbox import Inbox, Ledger, find_lost_arrivals
from uhw_kernel.rendered_places import write_whole_file
from uhw_kernel.job_table import run_on_loop
from uhw_kernel.jobs import Daily
from uhw_kernel.lifecycle import ( MEMENTO_ROOT, build_crash_block, build_descriptor_names, build_first_turn_block, build_kernel_block, build_dismissed_fields, build_failed_spawn_fields, build_memento_due_block, plan_memento_verify,
                                   find_memento_mirror_path, MEMENTO_STALE_SECONDS,
                                   read_newest_memento_times )
from uhw_kernel import launch as launch_module
from uhw_kernel.gate_reader import BoxFacts
from uhw_kernel.launch import ( BOX_MODULE, BOX_REFUSED, PROTECTED_FOLDER_REFUSED, SETTINGS_UNREADABLE, LaunchContext, LaunchRefused, PinnedSource, build_launch,
                                render_launch_files )
from uhw_kernel import vetting, vetting_trial
from uhw_kernel.interrupt_exit import build_capability_notice
from uhw_kernel.memento_files import ( NAME_FORMS, ROOT, build_memento_slug, find_memento_record, find_seed_record, list_memento_files,
                                       parse_memento_record, write_mirror_record )
from uhw_kernel.manager_advice import ( ALERT, INFO, advise_manager, build_human_card, build_crash_loop_advice, build_memory_advice, build_setup_failed_advice, build_overdue_memento_advice, build_undelivered_advice, build_lost_messages_advice,
                                         build_vetting_refused_card_body, build_vetting_unfinished_card_body )
from uhw_kernel.manifest import ( ManifestError, apply_overrides, build_template_path, fill_template, find_role_mismatch, get_persona_directory, load_manifest, parse_manifest,
                                  read_persona_setting, validate_manifest, write_rendered_manifest )
from uhw_kernel.launch_outcome import REFUSED, SILENT, STARTED
from uhw_kernel.settings_digest import compute_text_digest
from uhw_kernel.planning_is_prompting import CHECKOUT_FOLDER, read_pinned_commit, read_pinned_file
from uhw_kernel.skill_files import SKILLS_PARTS, PinError, expand_skill
from uhw_kernel.project_file import ProjectFileError, read_project_file
from uhw_kernel.memory_kill_watch import ( KillCount, find_kills_at_engine_end, get_seeded_kill_count, open_kill_counter, read_counter,
                                           read_oom_kill_count, wait_for_counter_change, watch_kill_count )
from uhw_kernel.notifications import build_reply_poster
from uhw_kernel.owed_set import read_owed_set_or_none
from uhw_kernel.persona_name import get_icon_and_color, get_name_of
from uhw_kernel.persona_socket import PersonaSockets, SocketCollaborators
from uhw_kernel.rendered_places import AGENTS_FOLDER, MANDATES_FILE, RenderRefused, list_rendered_places, render_worktree
from uhw_kernel.quota_keeper import BLOCKED_STATES, LOGIN_HOLD, QuotaKeeper
from uhw_kernel.registry import build_sender_id
from uhw_kernel.scope_ending import RECORD_KIND as SCOPE_ENDED_KIND, free_scope_before_launch, run_scope_command
from uhw_kernel.session import CRASH_LOOPING, LINE_LIMIT, TURN_RUNNING_STATES, Session, SessionCollaborators, SessionIdentity
from uhw_kernel.session_log import SessionLog
from uhw_kernel.shim.jetski_family_hook import ( PROBE_ARGUMENT, SELF_TEST_ARGUMENT, SOCKET_VARIABLE, UNREACHABLE_SETTING, UNREACHED_ANSWER, is_self_test_answer,
                                                  read_unreachable_decision )
from uhw_kernel.socket_admission import holds_socket
from uhw_kernel.socket_sign_in import SignInGate
from uhw_kernel.turn_end import is_person_message
from uhw_kernel.turn_end_cycle import TurnEndJudge
from uhw_kernel.trial_runner import TrialRunner
from uhw_kernel.log.segment_reader import read_records_newest_first
from uhw_kernel.worktree import SETUP_LIMIT_SECONDS, STATUS_REFUSED, create_worktree, find_base_commit, run_setup_commands

# Not ruled: the refusal is the persona bootstrap spec's amendment of 2026-12-30, part 3; the sentence is the builder's.
SEED_REFUSED_SENTENCE = ( "the launch is refused: seed_memento must name a memento record in the persona's own worktree "
                          "or in its repository's folder of the memento mirror" )
SPAWN_OVERRIDE_KEYS         = ( "engine", "model", "project", "brief", "voice_preference", "seed_memento", "billing", "fallback_model" )
KNOWN_PROJECT               = "default"     # the one project the first MVP knows, the Lupin root; a manifest naming none gets it
KEPT_CAUSES                 = { CRASH_LOOPING, REFUSED, SILENT, vetting.ENGINE_VETTING_FAILED, vetting.ENGINE_VETTING_UNFINISHED }   # held launches whose queued messages a re-spin keeps
SESSION_START_COMMAND       = "/plan-session-start"   # the skill a first turn opens with (bootstrap spec, Section 6)
DISMISSED_SPAWN_REASON      = "dismissed"      # Not ruled: the spawn's reason for a persona dismissed before its launch
SETUP_PLACEHOLDER           = "The kernel fills this file when it launches the persona.\n"   # `AGENTS.md` while the setup commands run
UNKNOWN_EXIT_CODE           = -1          # an adopted engine is no child of this process, so its exit status is never read
POLL_SECONDS                = 0.2
SELF_TEST_SECONDS           = 10          # how long the shim's self-test may take before the launch is refused (a bound, not a setting)
VERSION_SECONDS             = 10          # how long `<engine> --version` may take before the version is left unread
CGROUP_ROOT                 = "/sys/fs/cgroup"
ARRIVALS_CHECKED            = "arrivals-checked.json"            # in the persona's folder: how far its log was read for lost messages
SAMPLED_STATES              = ( "idle", "busy", "awaiting_human" )   # a row whose engine runs: the sampler reads its scope
WATCH_WAIT_MILLISECONDS     = 500     # how long the kill watch waits on its file before it looks for a stop (row 206, point 2: the builder's)
GATE_RETRY_SETTING          = "kernel gate retry seconds"
RESPIN_TIMEOUT_SETTING      = "kernel respin timeout seconds"
AUTOMATIC_RESPIN_SECONDS    = 3600                               # one automatic re-spin of a persona in this time; the number is a guess (detail 397)
NOW, DISMISSAL, KERNEL_STOP = "now", "dismissal", "kernel_stop"   # what ends a wait for a memento early
NO_RECORD, TIMEOUT          = "no_record", "timeout"
OLD_CONTRACT                = "old_contract"                            # the gate refuses such a persona every call (detail 519)
RESPIN_KIND                 = "respin"
MEMENTO_SCRIPT              = os.path.join( "workflow", "scripts", "memento_io.py" )
RESPIN_REQUEST              = ( "The kernel is about to re-spin you (request {request_id}, attempt {attempt}). Reach a safe checkpoint, commit nothing, "
                              "write your memento with `python3 {tool} write --slot root --persona \"{persona}\"`, then end your turn. "
                              "If the write is refused because a post-game is owed, run it again with `--no-post-game \"kernel re-spin {request_id}\"`." )
RECORD_EXISTS_ADVICE      = "If the write is refused because a record already exists, run the same line with `amend` in place of `write`."   # detail 513
WITHOUT_MEMENTO           = "{name} was re-spun without a memento; it will start from the task store."
MIRROR_FAILED             = "{name}'s memento could not be copied to the kernel's folder: {reason}. The re-spin went on."
FIRST_TURN_OWED           = "first-turn-owed"        # there while a conversation has had no block written; its text is `cold` or nothing
FIRST_TURN_QUEUED         = "first-turn-queued"      # beside it once the block is queued, so that a restart queues it again
FIRST_TURN_UNFINISHED     = "first-turn-unfinished"  # the written block, kept until its turn ends or its one repeat is written (detail 491)
COLD                      = "cold"
FIRST_TURN_MARK           = "first-turn-written"     # in the persona's folder: a first first-turn has reached an engine, so the seed is spent
RESTARTED_SENTENCE        = "The kernel restarted; a tool call that failed with a connection error just before may be repeated."   # kernel lifecycle spec, Section 10


def is_hold_lifted_by( hold, message ):
    """
    Return whether a message lifts a persona's hold.

    Only a person's own words lift an operator's hold. The kernel gives every live frame not from an AI the kind `voice`.
    So a frame of the persona's socket counts only when Lupin stamped it as a person's. A posted operator message counts as it is.

    Requires:
        - `hold` is the row's hold or None; `message` is an `InboundMessage`.

    Ensures:
        - returns True when the hold is the operator's and the message is of kind `voice`, and, for a socket frame, its `direction` is `human_to_ai`
        - returns False otherwise, and so for every `dm`, `answer`, `broadcast` and `kernel` message and every hold of the persona's own

    Raises:
        - nothing
    """
    if hold is None or hold.get( "by" ) != "operator": return False
    return is_person_message( message.kind, message.channel, ( message.raw or {} ).get( "direction" ) )


@dataclass( frozen=True )
class KillCounterCalls:
    """
    The four file calls used by the kill watch.

    Tests pass stand-in callables, while the kernel passes the real ones from `memory_kill_watch`.
    """
    open_counter    : object        # ( scope_path ) -> descriptor, or None when the file cannot be opened
    wait_for_change : object        # ( descriptor, timeout_milliseconds ) -> True on a change, False at the timeout
    read_count      : object        # ( descriptor ) -> the `oom_kill` count, or None once the scope is gone
    close_counter   : object        # ( descriptor ) -> None


REAL_KILL_COUNTER_CALLS = KillCounterCalls( open_kill_counter, wait_for_counter_change, read_counter, os.close )


class LaunchKills:
    """
    Memory kill state for one launch of one persona.

    Holds the shared `KillCount` for three readers: the watch, the engine's end, and the sampler. Also stores the launch's last sample and the stop event for its watch. The watch runs on its own thread, so the count is read under a lock. Each rise is reported once, whichever thread reads it.
    """

    def __init__( self, process ):
        """Requires: process is the engine process of this launch (its identity is the launch's)."""
        self.process     = process
        self.kill_count  = KillCount()
        self.lock        = threading.Lock()
        self.stopped     = threading.Event()
        self.watched     = False         # a watch has begun for this launch: one at most
        self.last_sample = None          # ( current_bytes, peak_bytes ) of the launch's last sample, None before the first

    def find_new_kills( self, count ):
        """Ensures: `KillCount.find_new_kills` under the launch's lock."""
        with self.lock: return self.kill_count.find_new_kills( count )

    def is_kill_told( self ):
        """Ensures: whether any kill of this launch has been told."""
        with self.lock: return self.kill_count.told > 0

    def stop( self ):
        """Ensures: the watch, if one runs, ends at its next timeout."""
        self.stopped.set()


def is_process_alive( process_id ):
    """
    Check whether a process with that id exists.

    Requires:
        - process_id is an integer

    Ensures:
        - returns True if the process exists or cannot be signalled due to permissions
        - returns False if no process with process_id exists

    Raises:
        - nothing
    """
    try:
        os.kill( process_id, 0 )
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class AdoptedProcess:
    """
    An engine this kernel did not start, shaped like an asyncio subprocess.

    Exposes `pid`, three streams, `returncode`, and `wait()` for `Session.adopt`.
    """

    def __init__( self, pid, stdin, stdout, stderr, poll_seconds=POLL_SECONDS ):
        """
        Store process handle attributes and initialize returncode to None.

        Ensures:
            - `self.pid`, `self.stdin`, `self.stdout`, `self.stderr`, and `self.poll_seconds` match the given arguments.
            - `self.returncode` is set to `None`.

        Raises:
            - nothing
        """
        self.pid          = pid
        self.stdin        = stdin
        self.stdout       = stdout
        self.stderr       = stderr
        self.returncode   = None
        self.poll_seconds = poll_seconds

    def is_running( self ):
        """
        Check whether the process still exists.

        A zombie of another parent counts as gone only when it is reaped.

        Ensures:
            - returns True if the process exists or cannot be signalled due to permissions
            - returns False if no process with self.pid exists

        Raises:
            - nothing
        """
        return is_process_alive( self.pid )

    def close( self ):
        """
        Close the three pipe ends this process took over.

        A stop calls this method so garbage collection does not close a descriptor number another file now holds.

        Ensures:
            - The stdout, stderr, and stdin pipe ends are each closed once.

        Raises:
            - nothing
        """
        for stream in ( self.stdout, self.stderr ): stream._transport.close()
        self.stdin.close()

    async def wait( self ):
        """
        Wait until the process is gone and return its exit code.

        Polls `self.is_running()` every `self.poll_seconds` until `self.returncode` is set.

        Ensures:
            - Returns when the process is no longer running.
            - Sets `self.returncode` to `UNKNOWN_EXIT_CODE` when the process is gone.
            - Nothing in the session reads `UNKNOWN_EXIT_CODE` as a signal or a clean exit.

        Raises:
            - nothing
        """
        while self.returncode is None:
            if not self.is_running(): self.returncode = UNKNOWN_EXIT_CODE
            else: await asyncio.sleep( self.poll_seconds )
        return self.returncode


def read_available( descriptor, limit=65536 ):
    """
    Read all bytes currently available on descriptor without blocking.

    Ensures:
        - returns at most limit bytes held by the descriptor right now
        - stops without waiting when no more bytes are ready or EOF is reached

    Raises:
        - OSError when select or os.read fails on descriptor
    """
    held = b""
    while len( held ) < limit and select.select( [ descriptor ], [], [], 0 )[ 0 ]:
        chunk = os.read( descriptor, limit - len( held ) )
        if not chunk: break
        held += chunk
    return held


async def build_adopted_process( pid, descriptors, poll_seconds=POLL_SECONDS ):
    """
    Build an AdoptedProcess from adopted pipe descriptors and drain buffered output.

    Requires:
        - `descriptors` maps `in`, `out`, and `err` to the engine's stdin, stdout, and stderr pipe descriptors from systemd.

    Ensures:
        - Returns `(process, buffered)` with an `AdoptedProcess` attached to the three pipes and any bytes already queued on stdout.

    Raises:
        - nothing
    """
    loop     = asyncio.get_running_loop()
    buffered = read_available( descriptors[ "out" ] )
    stdout, stderr = asyncio.StreamReader( limit=LINE_LIMIT ), asyncio.StreamReader( limit=LINE_LIMIT )
    await loop.connect_read_pipe( lambda: asyncio.StreamReaderProtocol( stdout ), os.fdopen( descriptors[ "out" ], "rb", buffering=0 ) )
    await loop.connect_read_pipe( lambda: asyncio.StreamReaderProtocol( stderr ), os.fdopen( descriptors[ "err" ], "rb", buffering=0 ) )
    transport, protocol = await loop.connect_write_pipe( asyncio.streams.FlowControlMixin, os.fdopen( descriptors[ "in" ], "wb", buffering=0 ) )
    return AdoptedProcess( pid, asyncio.StreamWriter( transport, protocol, None, loop ), stdout, stderr, poll_seconds ), buffered


async def read_engine_version( engine, seconds=VERSION_SECONDS ):
    """
    Requires:
        - engine is the binary's name on the path (`agy`, `jetski`)

    Ensures:
        - returns the first line `<engine> --version` prints, stripped, when it exits 0 within `seconds`
        - returns None when the binary is missing, fails, prints nothing or does not answer in time; never raises
    """
    try:
        process = await asyncio.create_subprocess_exec( engine, "--version", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                                                        start_new_session=True )
    except OSError:
        return None
    try:
        output, _ = await asyncio.wait_for( process.communicate(), seconds )
    except asyncio.TimeoutError:
        with contextlib.suppress( ProcessLookupError ): os.killpg( process.pid, signal.SIGKILL )   # the binary and any child it left
        await process.communicate()                                     # drains and closes the pipes, so no transport outlives the call
        return None
    lines = output.decode( "utf-8", "replace" ).strip().splitlines()
    return lines[ 0 ].strip() if process.returncode == 0 and lines else None


async def find_shim_refusal( python, shim_file=None, seconds=None, box=None, socket_path=None, folder=None ):
    """
    Run the shim's self-test and name why a launch must be refused, if it must.

    Requires:
        - python is the interpreter the hook runs under; shim_file is the shim's path, or None for the launch's own `SHIM_FILE`, read when called.
        - seconds is the bound, or None for `SELF_TEST_SECONDS`, read when called.
        - box is None, or ( words ) -> the boxed words; with it socket_path is the kernel's socket and folder the worktree.

    Ensures:
        - Returns None when the file is present, readable and answers `--self-test` as `is_self_test_answer` judges within `seconds`.
        - Otherwise returns the cause as text: absent, unreadable, the exit code, a wrong answer, or timed out.
        - A process that outruns `seconds` is killed with its group.
        - With `box`, the self-test's line is boxed, run outside the memory scope, and must also reach the kernel's socket.

    Raises:
        - nothing
    """
    seconds = SELF_TEST_SECONDS if seconds is None else seconds
    path    = Path( launch_module.SHIM_FILE if shim_file is None else shim_file )
    if not path.is_file(): return f"the shim file is absent: {path}"
    if not os.access( path, os.R_OK ): return f"the shim file is unreadable: {path}"
    line, keywords = [ python, str( path ), SELF_TEST_ARGUMENT ], {}
    if box is not None:
        try: line = list( box( [ *line, PROBE_ARGUMENT ] ) )
        except Exception as error: return f"the shim's self-test cannot be put in the box: {error}"
        keywords = { "cwd": folder, "env": { **os.environ, SOCKET_VARIABLE: socket_path } }
    try:
        process = await asyncio.create_subprocess_exec( *line, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.DEVNULL, start_new_session=True, **keywords )
    except OSError as error:
        return f"the shim could not be started with {python}: {error}"
    try:
        output, _ = await asyncio.wait_for( process.communicate(), seconds )
    except asyncio.TimeoutError:
        with contextlib.suppress( ProcessLookupError ): os.killpg( process.pid, signal.SIGKILL )
        await process.communicate()
        return f"the shim's self-test timed out after {seconds} seconds"
    text = output.decode( "utf-8", "replace" )
    if is_self_test_answer( process.returncode, text ): return None
    if process.returncode != 0: return f"the shim's self-test exited with code {process.returncode}"
    if box is not None and UNREACHED_ANSWER[ "self_test" ] in text: return "the shim in the box cannot reach the kernel's socket"
    return "the shim's self-test gave a wrong answer"


def get_loop_if_running():
    """Ensures: the event loop running in this thread, or None when none is."""
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


def find_scope_path( persona_id, process_id, read=None ):
    """
    Return the cgroup scope path for a persona process.

    Requires:
        - `process_id` is the engine PID; under `systemd-run --scope` the engine keeps that PID inside the scope.
          For a boxed row it is bubblewrap's PID, not the engine's: the engine is a child of it inside the box.
        - `read(path)` returns file text or None; omitting it reads the real file and returns None on OSError.

    Ensures:
        - Returns `/sys/fs/cgroup/<path>` from the `0::` cgroup line when it ends in `/lupin-persona-<persona_id>.scope`.
        - Returns None if the process is missing, has no unified cgroup line, or runs outside the persona scope.

    Raises:
        - nothing
    """
    read = read or read_text_file
    text = read( f"/proc/{process_id}/cgroup" )
    for line in ( text or "" ).splitlines():
        if line.startswith( "0::" ) and line.rstrip().endswith( f"/lupin-persona-{persona_id}.scope" ):
            return CGROUP_ROOT + line[ 3: ].rstrip()
    return None


class PersonaHost:
    """
    Manages the personas of one kernel.

    `sessions` is the dictionary the control API reads. `registry` is the kernel's registry.
    """

    def __init__( self, state, context, home, write_kernel_record, post_card, zone=None, clock=time, create_tree=create_worktree,
                  build_persona_launch=build_launch, find_main_checkout=None, manifest_directory=None, use_scope=None,
                  session_settings=None, kernel_version="0", tick_seconds=0.5, stop_term_seconds=10, stop_kill_seconds=5,
                  read_version=None, read_cgroup_file=None, kill_counter_calls=REAL_KILL_COUNTER_CALLS, watch_wait_milliseconds=WATCH_WAIT_MILLISECONDS,
                  *, sender_timeout_seconds=None, socket_stand_ins=None, run_scope_command=run_scope_command, turn_end_settings=None,
                  read_owed_rows=None, ticket_store=None, run_trial=None, trial_limit_seconds=120, probe_limit_seconds=40,
                  read_launch_project=None, setup_limit_seconds=SETUP_LIMIT_SECONDS,
                  read_pinned_text=None ):
        """
        Initialize the persona host with runtime state, callbacks, and optional overrides.

        Requires:
            - state is the result of `run_start_checks`, context is the `ServiceContext`, and home is the kernel account home directory.
            - write_kernel_record(kind, data) logs kernel records, and post_card(card, *, persona_id, level, word) posts cards via `CardPoster.post_card`.
            - zone is the application ZoneInfo or None to load it on first use.
            - create_tree and build_persona_launch default to `worktree.create_worktree` and `launch.build_launch`, with test stand-ins allowed.
            - find_main_checkout(project) returns a Path; None defaults to `state.root`.
            - manifest_directory holds the templates `build_template_path` names and defaults to `~/.lupin/manifests` under home.
            - read_version(engine) returns awaitable text or None; None defaults to `read_engine_version`.
            - read_cgroup_file(path) returns text or None; None reads `/proc` and `/sys/fs/cgroup` directly.
            - kill_counter_calls is a `KillCounterCalls` instance supplying file calls for the kill watch.
            - sender_timeout_seconds sets the shared sender time limit, or None to disable reply posting.
            - When sender_timeout_seconds is set, state holds `connection.url`, `key`, and `owner_address` for persona sockets.
            - socket_stand_ins maps test stand-ins for socket operations: `send`, `sleep`, `clock`, and `connect`.
            - run_scope_command( argv, seconds ) runs one service manager command before a launch under a scope (row 264).
            - turn_end_settings is a TurnEndSettings, or None to leave the turn-end policy unconnected.
            - read_owed_rows( persona_key ) is awaitable; None reads Lupin's task store when sender_timeout_seconds is set, and nothing otherwise.
            - ticket_store is the gate's ticket store, or None on a host that has none.
            - read_launch_project(workspace) returns ( the `ProjectFile`, the pinned commit ) or raises `ProjectFileError` or `PinError`; None reads the worktree's
              file and this home's lock.
            - setup_limit_seconds is how long one setup command may run.
            - read_pinned_text(commit, path) returns a file of the pinned commit or raises `PinError`; None reads this home's checkout.
            - run_trial( persona_id, engine, version, program_key ) is awaitable and returns a `vetting.TrialOutcome`; None where no trial is built.
            - trial_limit_seconds is the one limit of a whole trial and probe_limit_seconds the interrupt probe's own; a test sets both.

        Ensures:
            - Session, manifest, log, task, wake-lock, and cgroup tracking collections are initialized empty.
            - use_scope defaults to whether `systemd-run` is available when None.

        Raises:
            - nothing
        """
        self.state               = state
        self.context             = context
        self.home                = home
        self.hook_file_fault_told = False                   # one record of the machine-wide hook file's fault for this host
        self.registry            = context.registry
        self.sessions            = {}
        self.manifests           = {}
        self.pending             = {}
        self.main_checkouts      = {}                       # persona id -> the main checkout its session was built with
        self.write_kernel_record = write_kernel_record
        self.post_card           = post_card
        self.clock               = clock
        self.create_tree         = create_tree
        self.build_persona_launch = build_persona_launch
        self.find_main_checkout  = find_main_checkout if find_main_checkout is not None else ( lambda project: Path( state.root ) )
        self.manifest_directory  = manifest_directory if manifest_directory is not None else os.path.join( home, ".lupin", "manifests" )
        self.use_scope           = find_host_can_scope() if use_scope is None else use_scope
        self.run_scope_command   = run_scope_command
        self.zone                = zone
        self.session_settings    = session_settings
        self.timing              = dict( tick_seconds=tick_seconds, stop_term_seconds=stop_term_seconds, stop_kill_seconds=stop_kill_seconds )
        self.kernel_directory    = os.path.dirname( context.socket_path )
        self.logs                = {}
        self.tasks               = set()
        self.handshakes          = {}                       # persona id -> the `Handshake` of a re-spin that is asking for a memento
        self.automatic_respins   = {}                       # persona id -> when the kernel last re-spun it by itself
        self.respin_waiting      = {}                       # persona id -> the trigger of a re-spin that waits for the turn's end (ruling 10)
        self.first_turn_blocks   = {}                       # persona id -> the message id of the first-turn block last queued
        self.respin_models       = {}                       # persona id -> the model a waiting re-spin was asked for
        self.wake_locks          = {}
        self.kernel_version      = kernel_version
        self.read_version        = read_engine_version if read_version is None else read_version
        self.read_cgroup_file    = read_cgroup_file
        self.readers             = {}          # persona_id -> CgroupReader of its current scope
        self.launch_kills        = {}          # persona_id -> LaunchKills of its current launch
        self.recorded_processes  = {}          # persona_id -> the engine process `record_process` last saw (a new one re-arms the memory lines)
        self.kill_counter_calls  = kill_counter_calls
        self.watch_wait_milliseconds = watch_wait_milliseconds
        self.memory_lines        = {}          # persona_id -> MemoryLines (the Section 4 lines of the host capacity spec)
        self.sample_logged_at    = {}          # persona_id -> epoch seconds of its last `memory.sample`
        self.sender_timeout_seconds = sender_timeout_seconds
        self.socket_stand_ins    = socket_stand_ins or {}
        self.sockets             = None        # the PersonaSockets, built when the first persona's socket starts
        self.loop                = get_loop_if_running()   # the kernel's loop, to which a job run off it hands its writes back
        self.crash_guard         = None        # the CrashGuard, built on the first crash (`get_crash_guard`)
        self.turn_end_settings   = turn_end_settings
        self.owed_reader         = read_owed_rows
        self.ticket_store        = ticket_store
        self.read_launch_project = read_launch_project if read_launch_project is not None else ( lambda workspace: ( read_project_file( workspace ), read_pinned_commit( self.home ) ) )
        self.setup_limit_seconds = setup_limit_seconds
        self.read_pinned_text    = read_pinned_text if read_pinned_text is not None else ( lambda commit, path: read_pinned_file( self.home, commit, path ) )
        self.setup_tasks         = {}          # persona id -> its running setup commands, which a dismissal or a kernel stop cancels
        self.setups_closed       = False       # True once the kernel is stopping: no setup command starts
        self.respins_closed      = False       # True once the kernel is stopping: no re-spin asks or launches
        self.respinning          = set()       # the personas a re-spin is running for, from its start until the new process runs
        self.kept_queues         = {}          # persona_id -> ( messages, crash block's id, carried texts ) a failed launch left
        self.run_trial           = run_trial
        self.trial_limit_seconds = trial_limit_seconds
        self.probe_limit_seconds = probe_limit_seconds
        self.engine_locks        = {}          # engine name -> the lock one trial of that engine holds
        self.trials              = TrialRunner( self )
        self.trial_tasks         = set()       # the tasks of the running trials and probes, which a kernel stop cancels
        self.trial_frames        = {}          # trial row id -> the run directory's `frames` file its session saves each frame to
        self.unfinished_runs     = {}          # engine name -> ( how many trials ended with no verdict, the cause of the last )
        self.version_memos       = {}          # persona id -> ( program key, version ) read by one spawn's first read, used by its second
        self.damaged_states      = set()       # (error kind, inode, modified time) of each damaged vetted-versions file already told to the operator
        self.judges              = {}          # persona_id -> TurnEndJudge: the episode outlives the persona's sessions
        self.quota_keeper        = None        # the QuotaKeeper, built on first use once the engine account is monitored
        self.pass_wake           = None        # the event that shortens the pass's wait when a block is declared

    # ------------------------------------------------------------------ small helpers

    def get_zone( self ):
        """
        Return the application's zone, caching it on first lookup.

        Ensures:
            - returns the application's zone from the active settings

        Raises:
            - KernelError (`internal_error`) when `app timezone` is not a setting in force; there is no code default
        """
        if self.zone is None:
            self.zone = get_zone( self.state.pairs )
        return self.zone

    def get_persona_directory( self, persona_id ):
        """Ensures: `<kernel directory>/personas/<persona_id>`."""
        return get_persona_directory( self.kernel_directory, persona_id )

    def find_main_checkout_of( self, row ):
        """
        Return the main checkout the persona's session was built with.

        Ensures:
            - A row with no session built gives what `find_main_checkout` answers for its project.

        Raises:
            - nothing
        """
        if row.persona_id in self.main_checkouts: return self.main_checkouts[ row.persona_id ]
        return str( self.find_main_checkout( row.project ) )

    def write_persona_record( self, persona_id, kind, data ):
        """
        Append a record to a persona's log or fall back to the kernel log.

        Ensures:
            - Appends the record to the persona's own log when it is open.
            - Writes the record to the kernel log with `persona_id` added otherwise.
            - Returns what the writer returns (the log's future for its write), so a caller may wait for this one write.

        Raises:
            - nothing
        """
        log = self.logs.get( persona_id )
        if log is not None and not log.closed: return log.append( kind, data )
        return self.write_kernel_record( kind, { "persona_id": persona_id, **data } )

    def build_capacity( self, configuration, requests ):
        """
        Build the admission capacity context for the batch's engine.

        All requests in a batch target the same engine, so the first request supplies it.

        Requires:
            - requests is non-empty and its first item contains an "engine" key.

        Ensures:
            - returns a CapacityContext with the batch engine, host config, and memory.

        Raises:
            - nothing
        """
        return CapacityContext( requests[ 0 ][ "engine" ], self.state.runtime.host_config, configuration.memory )

    def build_quota( self, configuration, requests ):
        """
        Build a quota context for the batch model on the monitored engine account.

        Requires:
            - `requests` is non-empty with a `"model"` key on the first element when a monitor is active.

        Ensures:
            - Returns `None` when `self.state.monitor` is `None`.
            - Otherwise returns a `QuotaContext` for the monitored account, configured policy, first request model, and current clock time.

        Raises:
            - nothing
        """
        if self.state.monitor is None: return None
        settings = configuration.quota
        policy   = QuotaPolicy( spawn_floor=settings.spawn_floor, reserve=settings.reserve, reserved_roles=settings.reserved_roles,
                                reserve_mode=settings.reserve_mode, sample_max_age=self.state.account_settings.timings.meter_max_age_seconds )
        return QuotaContext( self.state.monitor.account, policy, requests[ 0 ][ "model" ], self.clock.time() )

    def read_settings( self ):
        """
        Return lupin's current settings as held by the kernel.

        Ensures:
            - Returns the current settings pairs from which a persona's display name is computed.

        Raises:
            - nothing
        """
        return self.state.pairs

    # ------------------------------------------------------------------ spawn

    def resolve_requests( self, body ):
        """
        Requires:
            - body is the API's SpawnBody

        Ensures:
            - returns one dictionary of row fields for each of `body.count` children, from the operator's manifest when the body
              carries one and else from the role's file by `build_template_path`, the overrides applied and the whole validated; the
              manifest itself is kept for `provision`, which is handed the same dictionary
            - a manifest that names no project gets `KNOWN_PROJECT`
        Raises:
            - KernelError `invalid_value` naming the manifest's faults, or with `rule: manifest_role` when a handed-over manifest's role is
              not the body's, or with
              `field: project` when the project name is not `KNOWN_PROJECT`, before anything changes; `malformed_request` for a role with no template
        """
        try:
            if body.manifest is not None:
                template = parse_manifest( yaml.safe_dump( body.manifest ) )
                mismatch = find_role_mismatch( body.role, template.role )
                if mismatch is not None:
                    raise KernelError( "invalid_value", f"The body's role {body.role} is not the manifest's role {template.role}.", **mismatch )
            else:
                path = build_template_path( self.manifest_directory, body.role )
                if not os.path.isfile( path ): raise KernelError( "malformed_request", f"There is no manifest template for the role {body.role}.", role=body.role )
                template = load_manifest( path )
            manifest = apply_overrides( template, { key: value for key, value in body.overrides.items() if key in SPAWN_OVERRIDE_KEYS } )
            validate_manifest( manifest )
        except ManifestError as error:
            raise KernelError( "invalid_value", str( error ), field="manifest", value=body.role )
        project = manifest.project if manifest.project is not None else KNOWN_PROJECT
        if project != KNOWN_PROJECT:
            raise KernelError( "invalid_value", f"The kernel knows no project {project!r}; the one known name is {KNOWN_PROJECT!r}.", field="project", value=project )
        requests = []
        for index in range( body.count ):
            request = dict( role=manifest.role, engine=manifest.engine, model=manifest.model, project=project,
                            workspace=manifest.workspace,
                            voice_persona=body.voice_persona, billing=manifest.billing, host=os.uname().nodename )
            self.pending[ id( request ) ] = manifest
            requests.append( request )
        return requests

    async def fail_provision( self, row, reason, detail=None ):
        """
        Mark a persona row closed with a failed spawn status and reason.

        Ensures:
            - The registry row is closed with `closed_at` set to the current clock time and no process.
            - The row's `closed_reason` records the spawn failure reason.
            - The row's `spawn` field records status "failed", `reason`, and `detail` if provided.
            - The fields are `build_failed_spawn_fields`', the same a start writes for a row it finds `provisioning`.

        Raises:
            - nothing
        """
        self.registry.update_row( row.persona_id, build_failed_spawn_fields( self.clock.time(), reason, detail ) )

    async def end_failed_provision( self, row, reason, detail=None, end_socket=False ):
        """
        End a spawn that failed: stop its session, end its socket when asked, then fail the row.

        The one failure step of `provision` and of a vetting trial, so the two cannot drift.

        Ensures:
            - The session is stopped first, then the socket is ended when `end_socket` is True, then the row is failed with `reason` and `detail`.

        Raises:
            - nothing
        """
        await self.stop_session( row, "spawn_failed" )
        if end_socket: await self.end_socket( row.persona_id )
        await self.fail_provision( row, reason, detail )

    async def provision( self, row, request ):
        """
        Provision a persona by creating its worktree, manifest, and session.

        Requires:
            - `row` is the `provisioning` row created by `admit_spawn`.
            - `request` is the dictionary returned by `resolve_requests` for `row`.

        Ensures:
            - Creates the worktree and fails the child if worktree creation is refused.
            - A project file or pinned checkout at fault fails the spawn with `configuration` before any engine, setup command or trial.
            - The project's setup commands run in the box built for this spawn, and the `provision.worktree` record carries their results;
              a box that cannot be built fails the spawn with `box_refused` before any command.
            - The persona's wake lock is held from the setup step through the start; a persona dismissed meanwhile is not launched.
            - The commands are awaited, so one that hangs holds this persona alone, and no longer than `setup_limit_seconds`.
            - A persona that remains although a step failed is told of each, to its manager and the human.
            - Fills the manifest, writes it beside the persona's log, and builds the session.
            - Starts the session, updates the row state, starts the socket, and records the process.
            - A started engine leaves the row `idle` with its `process_id` and conversation.
            - A refused or silent engine records a failed spawn via the session.
            - Any other exception fails this child alone, ends the socket it started, and records the reason on its row.

        Raises:
            - nothing
        """
        manifest = self.pending.pop( id( request ) )
        try:
            tree = self.create_tree( self.find_main_checkout( row.project ), os.path.expanduser( self.state.values[ "kernel fleet worktree root" ] ), row.persona_id )
            log_directory = os.path.join( self.get_persona_directory( row.persona_id ), "log" )     # opened here: the tree's record is the persona's
            log = SessionLog( log_directory, row.persona_id, self.state.runtime.log_settings, zone=self.get_zone(),
                              identity={ "kernel_version": self.kernel_version, "engine": row.engine, "engine_version": "", "model": row.model } )
            await log.start()
            self.logs[ row.persona_id ] = log
            self.registry.update_row( row.persona_id, { "log_dir": log_directory } )
            record = lambda: self.write_persona_record( row.persona_id, "provision.worktree", { key: tree.get( key ) for key in ( "path", "status", "base_commit", "setup" ) } )
            if tree[ "status" ] == STATUS_REFUSED:
                record()
                return await self.fail_provision( row, "worktree_refused", tree.get( "reason" ) )
            self.registry.update_row( row.persona_id, { "workspace": tree[ "path" ] } )
            async with self.get_wake_lock( row.persona_id ):                    # from the setup to the start: a dismissal and a message wait for both
                if self.end_dismissed_spawn( row.persona_id ): return      # dismissed before its setup: no command runs
                if manifest.seed_memento and find_seed_record( manifest.seed_memento, tree[ "path" ],
                        self.find_repository_mirror_path( self.find_main_checkout( row.project ) ), self.home ) is None:
                    record()
                    return await self.fail_provision( row, SETTINGS_UNREADABLE, SEED_REFUSED_SENTENCE )
                tree, box, found, refusal = await self.run_setup_step( self.registry.get_row( row.persona_id ), tree )
                record()
                if self.end_dismissed_spawn( row.persona_id ): return      # dismissed while its setup ran
                manifest = fill_template( replace( manifest, workspace=tree[ "path" ] ), row.persona_id, row.project, row.sender_id )
                write_rendered_manifest( self.get_persona_directory( row.persona_id ), manifest )
                row = self.registry.get_row( row.persona_id )
                self.manifests[ row.persona_id ] = manifest
                self.owe_first_turn( row.persona_id )
                spawn_facts = [] if refusal is not None else [ ( box, found ) ]     # this spawn's one box and one read serve its launch too
                session = await self.build_session( row, manifest, is_new=True, spawn_facts=spawn_facts )
                if refusal is not None: started = await session.refuse_before_spawn( refusal, "start" )
                else: started = await session.start()
                spawn_facts.clear()                                         # a later launch builds its own
                if started == STARTED:
                    await self.write_first_turn( session )     # before the socket starts: nothing is written ahead of it
                    self.registry.update_row( row.persona_id, { "state": session.state.value } )
                    self.start_socket( row )
                if self.registry.get_row( row.persona_id ).state != "closed":
                    for number, step in enumerate( tree[ "setup" ], 1 ):
                        if step[ "exit_code" ] != 0: session.advise( build_setup_failed_advice( session.identity.name, number, len( tree[ "setup" ] ), started == STARTED ) )
                await self.record_process( row.persona_id, session )
        except Exception as error:                                      # any fault fails this child and no other, and never leaves it provisioning
            await self.end_failed_provision( row, "engine_refused", f"{type( error ).__name__}: {error}", end_socket=True )      # a socket started before the fault is ended with its row (row f598ed71)
        finally:
            if row.persona_id not in self.sessions and row.persona_id in self.logs: await self.logs.pop( row.persona_id ).close()      # a spawn that built no session

    def end_dismissed_spawn( self, persona_id ):
        """
        Write the spawn's end for a persona dismissed before it was launched.

        Requires:
            - `persona_id` has a registry row.

        Ensures:
            - Returns True for a row `dismissing` or `closed`, its `spawn` `{ status: failed, reason: dismissed }`; the dismissal writes the rest.
            - Returns False and writes nothing for any other row.

        Raises:
            - nothing
        """
        if self.registry.get_row( persona_id ).state not in ( "dismissing", "closed" ): return False
        self.registry.update_row( persona_id, { "spawn": { "status": "failed", "reason": DISMISSED_SPAWN_REASON } } )
        return True

    # ------------------------------------------------------------------ sessions

    def check_launch_project( self, row ):
        """
        Require the project file and the pinned checkout for one launch.

        Requires:
            - row is the persona's row.

        Ensures:
            - Returns what `read_launch_project` returns for the row's worktree; None for a vetting trial, which has no project.

        Raises:
            - LaunchRefused (`configuration`) with the file and the first fault, or what is wrong with the pinned checkout
        """
        if row.trial: return None
        try: return self.read_launch_project( row.workspace )
        except ( ProjectFileError, PinError ) as error: raise LaunchRefused( SETTINGS_UNREADABLE, f"the launch is refused: {error}" ) from None

    def find_repository_mirror_path( self, main_checkout ):
        """
        Return the mirror's folder for the repository of a main checkout.

        Requires:
            - main_checkout is the checkout a persona's worktree is cut from.

        Ensures:
            - `<home>/.lupin/mementos/<repository>`, the repository being the checkout's folder name.

        Raises:
            - nothing
        """
        return os.path.join( find_memento_mirror_path( self.home, MEMENTO_ROOT ), Path( main_checkout ).name )

    def build_pinned_source( self, row, project, commit ):
        """
        Gather what a launch renders from PiP, and make the memento mirror folder.

        Requires:
            - row is the persona's row; project and commit are what `check_launch_project` returned.

        Ensures:
            - returns the `PinnedSource`, its mirror `<home>/.lupin/mementos/<repository>/`, the repository being the main checkout's folder name
            - the mirror folder exists

        Raises:
            - LaunchRefused (`configuration`) when the mirror folder cannot be made
        """
        mirror = os.path.join( self.find_repository_mirror_path( self.find_main_checkout_of( row ) ), "" )
        try: os.makedirs( mirror, exist_ok=True )
        except OSError as error: raise LaunchRefused( SETTINGS_UNREADABLE, f"the launch is refused: the memento folder {mirror} cannot be made: {error.strerror}" ) from None
        return PinnedSource( project, commit, lambda path: self.read_pinned_text( commit, path ), mirror )

    def check_box( self, box ):
        """
        Require that the box can be built at all, before any setup command is run through it.

        Not ruled: a box that refuses every line fails the spawn, one that refuses one command does not.

        Requires:
            - box is None, or the function that boxes a line.

        Ensures:
            - Returns nothing when `box` is None or boxes a line that does nothing; the line is boxed and not run.

        Raises:
            - LaunchRefused (`box_refused`) when the box raises anything
        """
        if box is None: return
        try: box( [ "sh", "-c", "true" ] )
        except Exception as problem: raise LaunchRefused( BOX_REFUSED, f"the box cannot be built: {problem}" ) from None

    def render_setup_places( self, row ):
        """
        Make what the setup box binds before it is built: the places and the persona's folder.

        The launch's own files need the session's launch context, so `AGENTS.md` only says who fills it.

        Requires:
            - row carries the worktree the setup commands are about to run in.

        Ensures:
            - the places of `list_rendered_places` exist in the row's worktree; the launch renders them again and checks them
            - the persona's folder, `get_persona_directory`, exists: the box refuses a writable folder that does not
            - the machine-wide hook file is made, by `make_hook_file_before_launch`: the box refuses when it is absent

        Raises:
            - LaunchRefused (`protected_folder_refused`) as `render_worktree` refuses
        """
        os.makedirs( self.get_persona_directory( row.persona_id ), exist_ok=True )
        self.make_hook_file_before_launch()
        try: render_worktree( row.workspace, { os.path.join( row.workspace, MANDATES_FILE ): SETUP_PLACEHOLDER }, ( AGENTS_FOLDER, ) )
        except RenderRefused as refusal: raise LaunchRefused( PROTECTED_FOLDER_REFUSED, refusal ) from None

    async def run_setup_step( self, row, tree ):
        """
        Run a new worktree's setup commands, between the cutting of the tree and the first launch.

        Requires:
            - row carries the new workspace; tree is what `create_tree` returned, not refused.

        Ensures:
            - Returns ( tree, box, found, refusal ): the tree with `setup` filled and its `base_commit` read again after any
              command, the box built for this spawn (None bare), what `check_launch_project` returned, and None or the
              `LaunchRefused` that fails the spawn.
            - With a refusal no command has run.
            - The commands run as a task of `setup_tasks`, which a dismissal or `cancel_setups` ends.
            - A dismissal's cancel returns the tree as cut, with no box and no launch facts.

        Raises:
            - asyncio.CancelledError when the kernel is stopping
        """
        try:
            found      = self.check_launch_project( row )
            project, _ = found
            if project.worktree_setup: self.render_setup_places( row )
            main_checkout = self.find_main_checkout( row.project )
            box           = self.build_box( row, main_checkout )
            if not project.worktree_setup: return tree, box, found, None
            self.check_box( box )
        except LaunchRefused as refusal: return tree, None, None, refusal
        if self.setups_closed: raise asyncio.CancelledError()
        task = asyncio.ensure_future( run_setup_commands( tree[ "path" ], project.worktree_setup, box, self.setup_limit_seconds ) )
        self.setup_tasks[ row.persona_id ] = task
        task.add_done_callback( lambda done: self.setup_tasks.pop( row.persona_id, None ) )
        try: await asyncio.wait( [ task ] )                      # not `await task`: a dismissal's cancel is not this spawn's
        except asyncio.CancelledError:
            task.cancel()
            await asyncio.gather( task, return_exceptions=True )
            raise
        if task.cancelled():
            if self.setups_closed: raise asyncio.CancelledError()
            return tree, None, None, None
        steps = task.result()
        return { **tree, "setup": steps, "base_commit": find_base_commit( main_checkout, tree[ "path" ] ) }, box, found, None

    async def cancel_setups( self ):
        """
        End every running setup command, as a kernel stop must.

        Requires:
            - it runs on the event loop that runs the setup tasks.

        Ensures:
            - Each command's process group is killed and its task has ended; no further command starts.
            - The spawn that ran it is cancelled, its row left `provisioning` for the next start to fail.

        Raises:
            - nothing
        """
        self.setups_closed = True
        tasks = list( self.setup_tasks.values() )
        for task in tasks: task.cancel()
        await asyncio.gather( *tasks, return_exceptions=True )

    def owe_first_turn( self, persona_id, takes_memento=True, takes_seed=True ):
        """
        Mark that the conversation about to be started has had no first-turn block.

        Requires:
            - the persona has a folder; no conversation of it is being written to.
            - takes_memento is False for a re-spin that goes on without a new record.
            - takes_seed is False where the persona has just written a record of its own.

        Ensures:
            - the mark is kept in the persona's folder, so it outlives a hold and a kernel restart, until the block is written.
            - a block queued for an earlier conversation is forgotten.
            - with takes_seed False the spawn's seed is spent.
            - a mark that cannot be written is said on standard error.

        Raises:
            - nothing
        """
        directory = self.get_persona_directory( persona_id )
        self.first_turn_blocks.pop( persona_id, None )
        try:
            for name in ( FIRST_TURN_QUEUED, FIRST_TURN_UNFINISHED ):
                with contextlib.suppress( FileNotFoundError ): os.remove( os.path.join( directory, name ) )
            if not takes_seed:
                with open( os.path.join( directory, FIRST_TURN_MARK ), "a" ): pass
            with open( os.path.join( directory, FIRST_TURN_OWED ), "w", encoding="utf-8" ) as handle: handle.write( "" if takes_memento else COLD )
        except OSError as error:
            print( f"uhw-kernel: the first turn of persona {persona_id} was not marked as owed: {type( error ).__name__}", file=sys.stderr )

    def queue_owed_first_turn( self, persona_id ):
        """
        Queue the first-turn block the persona's conversation is still owed, if it is owed one.

        Requires:
            - the persona has a session.

        Ensures:
            - with the block already in the queue, nothing is queued; with the mark of an owed block `queue_first_turn`
              queues it as the mark says; with a cut first turn its block is queued as it was written; else nothing is queued.

        Raises:
            - nothing
        """
        session, queued = self.sessions[ persona_id ], self.first_turn_blocks.get( persona_id )
        if any( message.notification_id == queued for message in session.collaborators.inbox.queue ): return
        try:
            with open( os.path.join( self.get_persona_directory( persona_id ), FIRST_TURN_OWED ), encoding="utf-8" ) as handle: cold = handle.read() == COLD
        except OSError:
            unfinished = self.read_unfinished_turn( persona_id )
            if unfinished is not None and unfinished[ "cut" ]: self.queue_block( session, unfinished[ "text" ] )
            return
        self.queue_first_turn( session, self.registry.get_row( persona_id ), self.manifests[ persona_id ], not cold )

    def queue_block( self, session, block ):
        """
        Put a finished first-turn block at the head of a session's inbox and remember its message.

        Requires:
            - block is a whole first-turn block; session is the persona's.

        Ensures:
            - one urgent `kernel` message carrying it is at the head of the queue, and the persona's folder says a block is queued.
            - a mark that cannot be written is said on standard error.

        Raises:
            - nothing
        """
        persona_id                           = session.identity.persona_id
        message                              = replace( session.build_kernel_message( block ), urgent=True )
        self.first_turn_blocks[ persona_id ] = message.notification_id
        session.collaborators.inbox.requeue( [ message ] )                                                              # a held-back block stays first
        try:
            with open( os.path.join( self.get_persona_directory( persona_id ), FIRST_TURN_QUEUED ), "a" ): pass
        except OSError as error:
            print( f"uhw-kernel: the first turn of persona {persona_id} was not marked as queued: {type( error ).__name__}", file=sys.stderr )

    def read_unfinished_turn( self, persona_id ):
        """
        Read the block of a first turn that was written and has not ended.

        Ensures:
            - returns `{ text, cut }`, or None where there is none or it cannot be read.

        Raises:
            - nothing
        """
        try:
            with open( os.path.join( self.get_persona_directory( persona_id ), FIRST_TURN_UNFINISHED ), encoding="utf-8" ) as handle: return json.load( handle )
        except ( OSError, ValueError ):
            return None

    def write_unfinished_turn( self, persona_id, text, cut ):
        """
        Keep the block of a first turn that has not ended, and whether it was cut.

        Ensures:
            - the file in the persona's folder, readable by its owner alone, holds both; a fault is said on standard error.

        Raises:
            - nothing
        """
        path = os.path.join( self.get_persona_directory( persona_id ), FIRST_TURN_UNFINISHED )
        try:
            with open( os.open( path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600 ), "w", encoding="utf-8" ) as handle: json.dump( { "text": text, "cut": cut }, handle )
        except OSError as error:
            print( f"uhw-kernel: the unfinished first turn of persona {persona_id} was not kept: {type( error ).__name__}", file=sys.stderr )

    def note_turn_cut( self, persona_id ):
        """
        Owe a cut first turn its one repeat.

        Requires:
            - the persona's turn was cut by an urgent message or by a crash.

        Ensures:
            - a first turn that had not ended and was not yet cut is marked cut and its block queued again; otherwise nothing changes.

        Raises:
            - nothing
        """
        unfinished = self.read_unfinished_turn( persona_id )
        if unfinished is None or unfinished[ "cut" ]: return
        self.write_unfinished_turn( persona_id, unfinished[ "text" ], True )
        self.queue_owed_first_turn( persona_id )

    def note_turn_ended( self, persona_id ):
        """
        Forget a first turn that ended, so that no later cut repeats it.

        Ensures:
            - the kept block of a turn that was not cut is removed; a repeat still owed is left.

        Raises:
            - nothing
        """
        unfinished = self.read_unfinished_turn( persona_id )
        if unfinished is None or unfinished[ "cut" ]: return
        with contextlib.suppress( OSError ): os.remove( os.path.join( self.get_persona_directory( persona_id ), FIRST_TURN_UNFINISHED ) )

    async def write_first_turn( self, session ):
        """
        Write the first turn of a fresh conversation, once its launch has started.

        Requires:
            - `owe_first_turn` was called for the session's persona before its launch.

        Ensures:
            - For a started session an owed first-turn block is at the head of the inbox and one turn is written, with whatever was queued behind it.
            - A session that is held, refused or silent is left as it is: the block stays owed to the first turn it is later written.

        Raises:
            - nothing
        """
        if not session.is_started(): return
        self.queue_owed_first_turn( session.identity.persona_id )
        await session.write_next_turn()

    def queue_first_turn( self, session, row, manifest, takes_memento=True ):
        """
        Put the first-turn block at the head of the persona's inbox.

        Requires:
            - row is the persona's row with its workspace; session and manifest are that persona's.

        Ensures:
            - one `kernel` message carrying the block is at the head of the queue, urgent, so no later message is queued ahead of it.
            - the skill, the brief and the block's header are those of this launch.
            - with takes_memento, the record is looked for and `memento.rehydrated` or `memento.none` is written to the persona's log;
              without it no record is read or logged and the block is the cold one.
            - the spawn's `seed_memento` counts while the persona's folder has no mark of a written first turn.
            - the block is marked as queued; it stays owed until `note_written` sees it reach an engine.
            - a mark that cannot be changed is said on standard error.

        Raises:
            - nothing
        """
        now, found = self.clock.time(), None
        mark       = os.path.join( self.get_persona_directory( row.persona_id ), FIRST_TURN_MARK )
        if takes_memento:
            seed  = None if os.path.exists( mark ) else manifest.seed_memento
            slug  = build_memento_slug( row.voice_persona, row.role )
            named = slug if row.voice_persona else None          # not ruled (question 67): a role's name is many personas', so by id only
            found = find_memento_record( row.workspace, self.find_repository_mirror_path( self.find_main_checkout_of( row ) ), row.persona_id, named, seed, self.home )
            if found is None: self.write_persona_record( row.persona_id, "memento.none", { "slug": slug } )
            else:
                age = max( 0.0, now - found.modified_at )
                self.write_persona_record( row.persona_id, "memento.rehydrated", {
                    "record_path": found.path, "record_sha256": compute_text_digest( found.content ), "written_at": found.written_at,
                    "age_seconds": int( age ), "stale": age > MEMENTO_STALE_SECONDS, "match": found.match, "slot": found.slot } )
        block = build_first_turn_block( get_now( self.get_zone(), now ), row.persona_id, row.role, session.identity.planning_is_prompting_commit,
                                        session.identity.mandates_sha256, expand_skill( SESSION_START_COMMAND, row.workspace ), manifest.brief, found )
        self.queue_block( session, block )

    def note_written( self, persona_id, messages ):
        """
        Settle an owed first-turn block once it has reached an engine.

        Requires:
            - messages are those of a turn just written to the persona's engine.

        Ensures:
            - where the queued block is among them, the persona's folder is marked as having had a first turn and the marks of
              an owed and a queued block are removed.
            - the block is kept until its turn ends, so that a cut repeats it once; writing that repeat removes it.
            - a mark that cannot be changed is said on standard error.

        Raises:
            - nothing
        """
        block   = self.first_turn_blocks.get( persona_id )
        written = next( ( message for message in messages if message.notification_id == block ), None )
        if written is None: return
        del self.first_turn_blocks[ persona_id ]
        directory  = self.get_persona_directory( persona_id )
        unfinished = self.read_unfinished_turn( persona_id )
        if unfinished is None or not unfinished[ "cut" ]: self.write_unfinished_turn( persona_id, written.text, False )
        else:
            with contextlib.suppress( OSError ): os.remove( os.path.join( directory, FIRST_TURN_UNFINISHED ) )
        try:
            with open( os.path.join( directory, FIRST_TURN_MARK ), "a" ): pass
            for name in ( FIRST_TURN_OWED, FIRST_TURN_QUEUED ):
                with contextlib.suppress( FileNotFoundError ): os.remove( os.path.join( directory, name ) )
        except OSError as error:
            print( f"uhw-kernel: the first turn of persona {persona_id} was not marked as written: {type( error ).__name__}", file=sys.stderr )

    def queue_held_first_turns( self ):
        """
        At the start, queue again each first-turn block held back when the kernel stopped.

        Requires:
            - it runs on the event loop, once the registry is loaded and the take-overs have run.

        Ensures:
            - every persona neither closed, dismissing nor provisioning whose block was queued and not written has one task
              in `tasks` that queues it and writes what may be written.

        Raises:
            - nothing
        """
        for row in self.registry.list_rows():
            if row.state in ( "closed", "dismissing", "provisioning" ): continue
            if not os.path.exists( os.path.join( self.get_persona_directory( row.persona_id ), FIRST_TURN_QUEUED ) ): continue
            task = asyncio.ensure_future( self.queue_held_first_turn( row.persona_id ) )
            self.tasks.add( task )
            task.add_done_callback( self.tasks.discard )

    async def queue_held_first_turn( self, persona_id ):
        """
        Wake one persona for the first-turn block it is still owed.

        Requires:
            - the persona's row is neither closed, dismissing nor provisioning.

        Ensures:
            - the persona has a session, the block is at the head of its queue, and it is written unless the launch or the turn is held.
            - a fault is said on standard error and reaches no other persona.

        Raises:
            - nothing
        """
        try:
            async with self.get_wake_lock( persona_id ):
                row     = self.registry.get_row( persona_id )
                session = self.sessions.get( persona_id )
                woken   = session is None
                if woken:
                    session = await self.wake_session( row )
                    self.requeue_crash_block( session, row )
                    self.queue_restarted_block( session, row )
                self.queue_owed_first_turn( persona_id )
                await session.write_queued()
                await self.record_process( persona_id, session )
                if woken: self.resume_catch_up( persona_id )
        except Exception as error:                                      # one persona's fault never stops the start
            print( f"uhw-kernel: the held first turn of persona {persona_id} was not queued: {type( error ).__name__}: {error}", file=sys.stderr )

    async def build_session( self, row, manifest, is_new, conversation_id=None, spawn_facts=None ):
        """
        Build and register an unstarted Session for a persona.

        Requires:
            - row is the persona's registry row and `manifest` its filled manifest.

        Ensures:
            - the persona's log is open and stored in `self.logs`, the one already open there when there is one
            - the persona's inbox ledger is loaded; for a persona that is not new, a missing or unreadable `inbox.json` is rebuilt from the persona's log with one `inbox.rebuilt`
            - the unstarted `Session` is stored in `self.sessions` and returned, with any queue a failed re-spin kept for the persona
            - a row whose `crash_looping` is set gives a session whose launch is held by `CRASH_LOOPING`
            - each crash in a turn reaches `record_crash` through the session's collaborator of that name
            - each crash in a turn removes the persona's three pipe names from the store through `release_descriptors`
            - a launch takes the ( box, project read ) in `spawn_facts` while that list holds one, and makes its own otherwise

        Raises:
            - nothing
        """
        row       = self.correct_sender( row )
        directory = self.get_persona_directory( row.persona_id )
        main_checkout = row.workspace if row.trial else self.find_main_checkout( row.project )      # a trial has no project: its checkout is its own workspace, so its box opens no repository
        self.main_checkouts[ row.persona_id ] = str( main_checkout )      # read here, never for a tool call (D22)
        if row.trial: version = row.engine_version                         # the check read it once; a trial reads it again never
        else:         version = await ( self.read_launch_engine_version( row.persona_id, row.engine ) if self.is_vetting() else self.read_version( row.engine ) )   # every spawn, re-spin and adoption: both binaries update themselves (adapter rule 2)
        if version and version != row.engine_version:
            self.registry.update_row( row.persona_id, { "engine_version": version } )
            row = replace( row, engine_version=version )
        identity  = { "kernel_version": self.kernel_version, "engine": row.engine,
                      "engine_version": row.engine_version or "", "model": row.model }
        log       = self.logs.get( row.persona_id )
        if log is None or log.closed:
            log = SessionLog( os.path.join( directory, "log" ), row.persona_id, self.state.runtime.log_settings, identity=identity, zone=self.get_zone() )
            await log.start()
            self.logs[ row.persona_id ] = log
        else: log.identity = identity                               # the one `provision` opened, before the version was read
        self.registry.update_row( row.persona_id, { "log_dir": os.path.join( directory, "log" ) } )
        zone   = self.get_zone()
        ledger = Ledger( os.path.join( directory, "inbox.json" ), zone, self.clock )
        inbox  = Inbox( row.persona_id, ledger, lambda kind, data, turn_id=None: log.append( kind, data, turn_id ), zone, self.clock,
                        lambda body: expand_skill( body, self.registry.get_row( row.persona_id ).workspace ) )
        if is_new:
            ledger.read_file()                                                           # a new persona has had no ledger to lose
            self.keep_arrivals_checked( row.persona_id, 0.0 )                            # and all its arrivals are to be looked at
        else:      inbox.rebuild_ledger( lambda: read_records_newest_first( Path( directory ) / "log" ) )   # a missing or unreadable inbox.json is rebuilt from the log (Inbox-4, J2)
        memory = self.state.admission_reader.configuration.memory[ row.engine ]
        launch_context = LaunchContext( directory, self.context.socket_path, self.state.connection.url, sys.executable, memory, self.use_scope,
                                        self.state.values[ GATE_RETRY_SETTING ], read_unreachable_decision( self.state.values[ UNREACHABLE_SETTING ] ),
                                        self.kernel_version, API_VERSION, zone.key )
        def build_launch( conversation ):
            """
            Build one launch of the persona, with the spawn's box and read while they are held.

            Requires:
                - conversation is the conversation's id or None.

            Ensures:
                - returns what `build_launch_with_files` returns.

            Raises:
                - what `build_launch_with_files` and `build_box` raise
            """
            box, found = spawn_facts.pop() if spawn_facts else ( self.build_box( self.registry.get_row( row.persona_id ), main_checkout ), None )
            return self.build_launch_with_files( manifest, replace( self.registry.get_row( row.persona_id ), conversation_id=conversation ),
                                                 replace( launch_context, box=box ), found )
        check_shim    = lambda box=None: self.refuse_broken_shim( launch_context.python, box, self.registry.get_row( row.persona_id ).workspace )   # the box is handed for a boxed launch alone
        clock         = self.clock if hasattr( self.clock, "monotonic" ) else _Clock( self.clock )
        collaborators = self.build_trial_collaborators( row, log, clock, inbox, zone, build_launch, check_shim ) if row.trial else SessionCollaborators(
            log=log, clock=clock, inbox=inbox, zone=zone, build_launch=build_launch, check_shim=check_shim,
            write_block=self.write_block, post_card=self.post_card, write_record=self.write_kernel_record,
            write_row=lambda fields: self.registry.update_row( row.persona_id, fields ), post_alert=self.post_alert_of( row ),
            get_rider=lambda: self.read_rider( row.persona_id, manifest ),
            read_persona_setting=lambda key, default: self.read_setting_in_force( row.persona_id, manifest, key, default ),
            request_respin=self.request_automatic_respin,
            turn_ended=self.release_waiting_respin,
            read_engine_version=lambda: self.read_launch_engine_version( row.persona_id, row.engine ),
            read_settings_stamp=self.read_settings_stamp,
            check_vetting=lambda version: self.check_vetting( row.engine, version, row.model ),
            wake_lock=lambda: self.get_wake_lock( row.persona_id ),
            queue_owed_first_turn=lambda: self.queue_owed_first_turn( row.persona_id ),
            note_written=lambda messages: self.note_written( row.persona_id, messages ),
            note_turn_cut=lambda: self.note_turn_cut( row.persona_id ),
            note_turn_ended=lambda: self.note_turn_ended( row.persona_id ),
            read_kills_at_engine_end=lambda process: self.read_kills_at_engine_end( row.persona_id, process ),
            is_kill_told=lambda process: self.is_kill_told( row.persona_id, process ),
            post_reply=self.build_post_reply( row ), send_receipt=self.build_receipt_sender(),
            record_crash=lambda now: self.record_crash( row.persona_id, now ),
            release_descriptors=lambda: self.release_descriptors( row.persona_id ),
            free_scope=lambda: self.free_scope_before_launch_of( row.persona_id ),
            turn_end_judge=self.get_turn_end_judge( row.persona_id ),
            quota_keeper=self.get_quota_keeper(),
            send_poke=lambda message: self.send_poke( row.persona_id, message ),
            write_queued=lambda: self.write_queued_of( row.persona_id ),
            has_open_ticket=None if self.ticket_store is None else lambda: self.ticket_store.has_open_ticket( row.persona_id ),
            acknowledge_broadcast=build_broadcast_acknowledger( self.state.root, row.persona_id,
                lambda: get_name_of( self.registry.get_row( row.persona_id ), self.read_settings() ),
                lambda: get_icon_and_color( self.registry.get_row( row.persona_id ).voice_persona, self.read_settings() ), zone,
                self.clock ) )
        identity_of_session = SessionIdentity( persona_id=row.persona_id, role=row.role, voice_persona=row.voice_persona, read_settings=self.read_settings, manager_id=row.manager_id, engine=row.engine,
                                               model_requested=row.model, workspace=row.workspace, is_new=is_new, on_resume_mismatch=manifest.on_resume_mismatch,
                                               conversation_id=conversation_id, engine_version=row.engine_version, resume_reason=row.resume_reason )
        settings = self.session_settings if self.session_settings is not None else self.state.runtime.build_session_settings(
            *self.get_manifest_words( manifest ) )
        session  = Session( identity_of_session, settings, collaborators, turn_count=row.turn_count, **self.timing )
        if row.crash_looping: session.launch_blocked.add( CRASH_LOOPING )      # a session built after a kernel restart takes the hold from the row (H2)
        for cause, state in BLOCKED_STATES.items():                              # and a quota block or a sign-in hold
            if row.state != state: continue
            session.hold_cause, session.state = cause, SessionState( state )
            session.launch_blocked.add( cause )
            session.restored_text = ( row.interrupted_block or {} ).get( "text" )
        if row.persona_id in self.kept_queues:                  # a re-spin's launch failed: this session is given what it held
            queued, session.crash_block_id, texts = self.kept_queues.pop( row.persona_id )
            inbox.requeue( queued )
            session.carried_texts.update( texts )
        self.sessions[ row.persona_id ] = session
        return session

    def build_trial_collaborators( self, row, log, clock, inbox, zone, build_launch, check_shim ):
        """
        Build what a vetting trial's session is given.

        The launch's own parts are real, and stand-ins stand where a trial must not act.

        Ensures:
            - The log, clock, inbox, zone, launch, shim check and scope freeing are real: the box and the hook check apply, and the gate's record is read from the log.
            - A kernel record and the trial row's writer are real.
            - A block, a card and an alert go nowhere, since a trial has no manager and posts nothing in its place.
            - Everything else is None: no quota keeper, no turn-end judge, no re-spin, no crash guard, no reply, no receipt, no version read, no vetting check.
            - Each full frame is saved to the run directory's `frames` file as it is read.

        Raises:
            - nothing
        """
        return SessionCollaborators(
            log=log, clock=clock, inbox=inbox, zone=zone, build_launch=build_launch, check_shim=check_shim,
            write_block=lambda persona_id, block, wakes: None, post_card=lambda card, **context: None, write_record=self.write_kernel_record,
            write_row=lambda fields: self.registry.update_row( row.persona_id, fields ), post_alert=lambda text: None,
            free_scope=lambda: self.free_scope_before_launch_of( row.persona_id ), save_frame=self.build_frame_saver( row.persona_id ) )

    def build_frame_saver( self, persona_id ):
        """
        Build the function that saves each frame of a trial's engine.

        The frames go to the run directory's `frames` file.

        Ensures:
            - Returns a function of one line of bytes that appends it, whole, to the file `trial_frames` names for the persona.

        Raises:
            - nothing
        """
        def save_frame( line ):
            """Append one frame's line, with its newline, to the file."""
            with open( self.trial_frames[ persona_id ], "ab" ) as file: file.write( line if line.endswith( b"\n" ) else line + b"\n" )
        return save_frame

    def correct_sender( self, row ):
        """
        Correct a registry row's sender_id if it differs from build_sender_id.

        Every spawn, wake, re-spin, and adoption passes through here. Stale rows lacking an identifier are corrected at adoption at the latest.

        Requires:
            - `row` is a registry row with `engine`, `project`, `persona_id`, and `sender_id`.

        Ensures:
            - Returns a row whose `sender_id` equals `build_sender_id(row.engine, row.project, row.persona_id)`.
            - Rewrites the registry record first when the stored `sender_id` differs.

        Raises:
            - nothing
        """
        sender = build_sender_id( row.engine, row.project, row.persona_id )
        if row.sender_id == sender: return row
        self.registry.update_row( row.persona_id, { "sender_id": sender } )
        return replace( row, sender_id=sender )

    def build_post_reply( self, row ):
        """
        Build the session's reply poster for a row, or return None if no timeout is set.

        Ensures:
            - Returns a reply poster from `notifications.build_reply_poster` when `self.sender_timeout_seconds` is set.
            - Returns `None` when `self.sender_timeout_seconds` is `None`.

        Raises:
            - nothing
        """
        if self.sender_timeout_seconds is None: return None
        return build_reply_poster( self.state.connection.url, self.state.key, self.state.owner_address, row.persona_id, row.sender_id,
                                   self.sender_timeout_seconds, broadcast_priority=self.state.values[ "kernel inbox broadcast result priority" ] )

    def build_receipt_sender( self ):
        """
        Build the session's receipt sender, or return None if no timeout is set.

        The timeout setting is required. Only a host built without it, as in the unit tier, holds None.

        Ensures:
            - returns a `send_receipt` from `frame_delivery.build_receipt_sender` when `self.sender_timeout_seconds` is set
            - returns None when `self.sender_timeout_seconds` is None

        Raises:
            - nothing
        """
        if self.sender_timeout_seconds is None: return None
        return build_receipt_sender( self.state.connection.url, self.state.key, self.sender_timeout_seconds )

    async def refuse_broken_shim( self, python, box=None, folder=None ):
        """
        Refuse a launch whose shim file is absent, unreadable or fails its self-test.

        Requires:
            - python is the interpreter the hook runs under.
        - box is None, or the function that boxes a line; folder is then the persona's worktree.

        Ensures:
            - Returns None when the shim answers its self-test.
            - With `box`, the self-test is then run again inside it, and must reach the kernel's socket.
            - The same check runs at every launch, on every class of host.

        Raises:
            - RuntimeError naming the cause when the shim is absent, unreadable, exits non-zero, answers wrongly or times out.
        """
        cause = await find_shim_refusal( python )
        if cause is None and box is not None: cause = await find_shim_refusal( python, box=box, socket_path=self.context.socket_path, folder=folder )
        if cause is not None: raise RuntimeError( f"refusing to start the persona: {cause}" )

    def build_box( self, row, main_checkout ):
        """
        Build the function that boxes a line for one launch, or None with the box switched off.

        Requires:
            - row is the persona's row; main_checkout is the checkout its worktree was cut from, taken when the session was built

        Ensures:
            - the switch and the shared folders are read now, through the reader that reloads the settings file when it changes
            - the nine facts are filled: the engine's own state and its other state folder (`~/.gemini/config`, for both engines), the persona's folder
              (`<kernel directory>/personas/<persona_id>`) and `kernel gate box shared writable folders` as read at this launch, and the places the kernel renders into the worktree
            - the function loads the trust gate's box module when called, and nothing else of the trust gate

        Raises:
            - LaunchRefused (`configuration`) when the settings file has changed and cannot be read
        """
        try: current = self.state.admission_reader.get_current()
        except ConfigurationError as error: raise LaunchRefused( SETTINGS_UNREADABLE, build_refusal_message( error ), error.key ) from None
        if not current.box_enabled: return None
        facts = BoxFacts( row.workspace, str( main_checkout ), os.path.join( self.home, TOKEN_FOLDER ), self.home, self.state.connection.key_file,
                          ( os.path.join( self.home, CONFIG_FOLDER ), ), self.get_persona_directory( row.persona_id ), current.box_shared_folders, list_rendered_places( row.workspace ) )
        return lambda line: importlib.import_module( BOX_MODULE ).build_boxed_line( line, facts )

    def build_launch_with_files( self, manifest, row, launch_context, found=None ):
        """
        Build a persona launch and write its files before the engine starts.

        AGY refuses an agent it cannot find, so the files must exist on disk first.

        Requires:
            - row is the persona's registry row with its `workspace`; `launch_context` is a `LaunchContext`.

        Ensures:
            - The machine-wide hook file is made first, by `make_hook_file_before_launch`, with the box on or off and for either engine.
            - Writes the agent definition, layers, prompt, mandates, and hooks to disk, before the box's line is built; a file the builder adds afterwards is written then.
            - Stamps the context's `client_api` on the persona's registry row: the hook just written is the one this launch runs.
            - Returns the built persona launch.

        Raises:
            - LaunchRefused (`configuration`) from `check_launch_project`, before anything is built or written
            - LaunchRefused (`protected_folder_refused`) when the worktree is not one the kernel renders into
        """
        if found is None: found = self.check_launch_project( row )      # a spawn hands its one read on
        if found is not None: launch_context = replace( launch_context, source=self.build_pinned_source( row, *found ) )
        written = {}

        def render_files( files ):
            """
            Write the launch's files and remember what was written.

            Requires:
                - files maps full paths to text.

            Ensures:
                - the files are written by `render_launch_files` and held in `written`.

            Raises:
                - what `render_launch_files` raises
            """
            owned = ( SKILLS_PARTS, ) if launch_context.source is not None and not written else ()      # only a whole set prunes
            render_launch_files( row.workspace, files, owned )
            written.update( files )

        self.make_hook_file_before_launch()
        launched = self.build_persona_launch( manifest, row, replace( launch_context, render=render_files ) )
        late     = { path: text for path, text in launched.files.items() if written.get( path ) != text }
        if late or not written: render_files( late )
        self.registry.update_row( row.persona_id, { "client_api": launch_context.client_api } )
        return launched

    def make_hook_file_before_launch( self ):
        """
        Make the machine-wide hook file before a launch, and record once what is wrong with it.

        Ensures:
            - the file is made by `engine_account_host.make_shared_hook_file` under this host's home
            - the first fault this host meets writes one `engine.hook_file_unusable` record with its path and reason; later ones write none
            - a record that cannot be written leaves one line on standard error

        Raises:
            - nothing: the launch goes on, and the box refuses it where it must
        """
        fault = make_shared_hook_file( self.home )
        if fault is None or self.hook_file_fault_told: return
        self.hook_file_fault_told = True
        try: self.write_kernel_record( "engine.hook_file_unusable", { "path": os.path.join( self.home, SHARED_HOOK_FILE ), "reason": fault } )
        except Exception as error: print( f"uhw-kernel: the record of the machine-wide hook file's fault was not written: {type( error ).__name__}", file=sys.stderr )

    def read_setting_in_force( self, persona_id, manifest, key, default ):
        """
        Read one setting of a persona from its row as it stands now and from its manifest.

        Requires:
            - `persona_id` has a registry row; `manifest` is the persona's manifest, or None.

        Ensures:
            - returns what `read_persona_setting` gives for the row's `settings`, the manifest and `default`

        Raises:
            - KeyError when the registry holds no such row
        """
        written = None if manifest is None else vars( manifest )
        return read_persona_setting( key, self.registry.get_row( persona_id ).settings, written, default )

    def read_rider( self, persona_id, manifest ):
        """
        Return the envelope rider in force for a persona.

        `inbox.rider` set to false by the operator turns the manifest's rider off; true leaves it as the manifest has it.

        Ensures:
            - returns the manifest's rider mapping, or None when the override is false or the manifest names none

        Raises:
            - KeyError when the registry holds no such row
        """
        written = ( manifest.inbox or {} ).get( "rider" )
        value   = self.read_setting_in_force( persona_id, manifest, "inbox.rider", None )
        if value is False: return None
        return written if value is True else value

    def get_manifest_words( self, manifest ):
        """
        Extract the four session setting words from a manifest's `watch` and `pressure` blocks.

        Ensures:
            - Returns `(held_turn_action, pressure_action, respin_ratio, compaction_action)` for `RuntimeSettings.build_session_settings`.
            - Falls back to baseline defaults (`"advise"`, `"respin"`, `None`, `"none"`) when a key or its block is absent or null.
            - Reads nothing from `rules`.

        Raises:
            - nothing
        """
        watch    = manifest.watch or {}
        pressure = manifest.pressure or {}
        return ( watch.get( "held_turn_action" ) or "advise", pressure.get( "action" ) or "respin", pressure.get( "respin_ratio" ),
                 pressure.get( "compaction_action" ) or "none" )

    def post_alert_of( self, row ):
        """
        Return a callable that posts an alert card for the given persona row.

        The card contains only `message`, `priority`, and `type`. The message text names the persona because `card_post.build_card_query` rejects `persona_id` on the card. Both `row.persona_id` and the `alert` level are passed alongside the card for `advice.undelivered`.

        Ensures:
            - Returns a one-argument function that calls `self.post_card` with a high-priority `alert` card.

        Raises:
            - nothing
        """
        return lambda text: self.post_card( { "message": text, "priority": "high", "type": "alert" }, persona_id=row.persona_id, level=ALERT )

    def write_block( self, persona_id, block, wakes ):
        """
        Queue a kernel block for delivery to a persona in a background task.

        The persona is a manager told about another, or a persona told about itself.

        Ensures:
            - If the persona is missing or closed, nothing is queued.
            - If the persona has no session and `wakes` is false, nothing is queued.
            - Otherwise, a `kernel` block is delivered from a separate task, waking the session first when `wakes` is true.
            - Delivery faults are written as `advice.undelivered` and do not propagate to the caller.

        Raises:
            - nothing
        """
        recipient = self.registry.rows.get( persona_id )
        if recipient is None or recipient.trial or recipient.state == "closed": return      # a trial row is not a persona: no block is written to it
        if self.sessions.get( persona_id ) is None and not wakes: return
        message = InboundMessage( persona_id, f"kernel-{int( self.clock.time() * 1000 )}", "kernel", None, block, False, self.clock.time() )

        async def hand_over():
            """
            Deliver the block message to the persona, recording any delivery failure.

            Ensures:
                - Calls `self.deliver` with the persona's row and the message.
                - Writes an `advice.undelivered` kernel record if delivery raises an exception.

            Raises:
                - nothing
            """
            try:
                await self.deliver( recipient, message )
            except Exception as error:                                  # a block that cannot be delivered never reaches the caller
                self.write_kernel_record( "advice.undelivered", { "persona_id": persona_id, "channel": "block", "error": f"{type( error ).__name__}: {error}" } )
        task = asyncio.ensure_future( hand_over() )
        self.tasks.add( task )
        task.add_done_callback( self.tasks.discard )

    # ------------------------------------------------------------------ the memento verify (the job `memento.verify`)

    def run_memento_verify( self, now ):
        """
        Run the job `memento.verify`, as the kernel lifecycle spec's Section 9 states it.

        It is safe to run off the loop, through `asyncio.to_thread`. The mirror is read where it runs.
        The row writes, the blocks and the cards are handed back to the kernel's loop, which runs them before this returns.

        Requires:
            - `now` is the job's aware time in the application's zone (the scheduler's `now`).

        Ensures:
            - a missing memento root (`~/.lupin/mementos/`) returns `{ ok: False, detail: "no memento folder at <root>" }` and wakes nobody
            - otherwise each due persona gets `[kernel HH:MM:SS memento due]` through `write_block( persona_id, block, wakes=True )`,
              and `due_since` on its row; one still due a cadence later is told once to its manager through `advise_manager`
              (`alert overdue`; one card to Rick, manager or none) and gets `due_told_at`; one no longer due has both cleared
            - returns `{ ok: due == [], due, requested, notified }`: `requested` the personas sent the block, `notified`
              `{ persona_id: advise_manager's boolean }` for the personas told this run

        Raises:
            - nothing of its own; a registry write that fails raises to the scheduler, which records `ok: false`
        """
        root   = find_memento_mirror_path( self.home, MEMENTO_ROOT )
        newest = read_newest_memento_times( root, now.tzinfo )
        if newest is None: return { "ok": False, "detail": f"no memento folder at {root}" }
        return self.run_on_loop( lambda: self.apply_memento_verify( now, newest ) )

    def get_memento_verify_cadence( self ):
        """
        Return the job's cadence.

        Ensures:
            - returns daily at 03:30 in the application's zone, as `jobs.build_default_jobs` gives it

        Raises:
            - nothing
        """
        return Daily( time_of_day_type( 3, 30 ), self.get_zone() )

    def apply_memento_verify( self, now, newest ):
        """
        Write one run of the memento verify on the kernel's loop.

        The rows are written first, then the blocks and the cards.

        Requires:
            - runs on the kernel's loop; `newest` is `read_newest_memento_times`' map.

        Ensures:
            - as `run_memento_verify`, once the mirror is read

        Raises:
            - any error of `Registry.update_row`
        """
        rows = self.registry.list_rows()
        plan = plan_memento_verify( rows, newest, self.state.values[ "kernel memento verify max age hours" ], now, self.get_memento_verify_cadence() )
        for persona_id, changes in plan.changes.items(): self.registry.update_row( persona_id, changes )
        requested, notified, settings = [], {}, self.read_settings()
        for persona_id in plan.due:
            self.write_block( persona_id, build_memento_due_block( now, newest.get( persona_id ) ), wakes=True )
            requested.append( persona_id )
        for persona_id in plan.overdue:
            row    = self.registry.get_row( persona_id )
            advice = build_overdue_memento_advice( get_name_of( row, settings ) )
            notified[ persona_id ] = advise_manager( row, advice.level, advice.word, advice.body, hhmmss=now.strftime( "%H:%M:%S" ),
                                                     write_block=self.write_block, post_card=self.post_card, write_record=self.write_kernel_record )
        return { "ok": plan.due == [], "due": plan.due, "requested": requested, "notified": notified }

    def advise_undelivered( self, row, error ):
        """
        Tell a persona's manager and Rick that a message could not be delivered after the reply.

        Ensures:
            - One deferral line goes through `advise_manager`, as a held launch's does.

        Raises:
            - nothing
        """
        advice = build_undelivered_advice( get_name_of( row, self.read_settings() ), type( error ).__name__ )
        advise_manager( row, advice.level, advice.word, advice.body, hhmmss=get_now( self.get_zone(), self.clock.time() ).strftime( "%H:%M:%S" ), write_block=self.write_block, post_card=self.post_card, write_record=self.write_kernel_record )

    def run_on_loop( self, function ):
        """
        Run `function` on the kernel's loop and return its result.

        Ensures:
            - called on a running loop, or with no loop known, runs `function` here
            - called from another thread, hands it to `self.loop` and waits for its result

        Raises:
            - whatever `function` raises
        """
        if self.loop is None or get_loop_if_running() is not None: return function()
        return run_on_loop( self.loop, function )

    async def record_process( self, persona_id, session ):
        """
        Record the session's process and conversation on the persona row.

        Ensures:
            - returns without changes if the session has no process or is closed
            - updates the row with the engine's process and conversation
            - parks the three pipe ends with systemd on a best-effort basis; a stop in between leaves nothing parked
            - starts one kill watch per launch when the row gains a `cgroup_path`
            - re-arms memory lines and resets the sampler reader only for a new engine process
            - repeated calls for the same process keep the existing memory lines and sampler peak

        Raises:
            - nothing
        """
        process = session.process
        if process is None or session.state.value == "closed": return
        changes = { "process_id": process.pid, "conversation_id": session.conversation_id }
        scope   = None
        is_new  = self.recorded_processes.get( persona_id ) is not process
        self.recorded_processes[ persona_id ] = process
        if self.use_scope:                                      # found once at start and stored on the row (host capacity spec, Section 3)
            scope = find_scope_path( persona_id, process.pid, self.read_cgroup_file )
            changes.update( cgroup_path=scope, capped=scope is not None )
            if is_new:
                self.readers.pop( persona_id, None )            # a new engine is a new scope: its peak starts afresh
                lines = self.memory_lines.get( persona_id )
                if lines is not None: lines.rearm()             # a respawn re-arms both lines; the re-spin times stay for the window
        self.registry.update_row( persona_id, changes )
        launch = self.get_launch_kills( persona_id, process )
        if scope is not None and not launch.watched: self.begin_kill_watch( persona_id, launch, scope )
        self.park_descriptors( persona_id, process )

    # ------------------------------------------------------------------ the memory kill (row 206): three readers, one count for each launch

    def get_launch_kills( self, persona_id, process ):
        """
        Return the LaunchKills for a persona's process, replacing it on a new process.

        Ensures:
            - Returns the existing LaunchKills when persona_id already tracks process.
            - Stops the previous LaunchKills watch when persona_id tracked another process.
            - Creates and stores a new LaunchKills counting from zero for a new process.

        Raises:
            - nothing
        """
        launch = self.launch_kills.get( persona_id )
        if launch is not None and launch.process is process: return launch
        if launch is not None: launch.stop()
        launch = self.launch_kills[ persona_id ] = LaunchKills( process )
        return launch

    def begin_kill_watch( self, persona_id, launch, scope_path ):
        """
        Requires:
            - called on the event loop; scope_path is the row's `cgroup_path`

        Ensures:
            - the scope's `memory.events` is held open and watched on a thread of its own, so the loop is never held; a rise it reads
              is told on the loop through `tell_kill`
            - a file that cannot be opened is no fault and writes no record: the engine's end and the sampler still read (row 206, point 3)
        """
        launch.watched = True
        descriptor     = self.kill_counter_calls.open_counter( scope_path )
        if descriptor is None: return
        loop   = asyncio.get_running_loop()
        thread = threading.Thread( target=self.run_kill_watch, args=( persona_id, launch, descriptor, loop ), name=f"kill-watch-{persona_id}", daemon=True )
        thread.start()

    def begin_adopted_kill_watch( self, row, process ):
        """
        Begin the kill watch of an engine taken back at the kernel's start.

        The host capacity spec's amendment for row 214 rules that adoption begins the watch, counting from the file.

        Requires:
            - called on the event loop, once `Session.adopt` has taken process back; row is the persona's row, holding the `cgroup_path` the
              engine's launch stored

        Ensures:
            - returns without action when the row names no scope
            - the launch's count is made afresh for process, its told count the `oom_kill` count the scope's `memory.events` reads now, or 0
              when the file cannot be read (`get_seeded_kill_count`): a kill counted before the adoption is not told again
            - the watch begins on the row's scope as for a new launch, so a rise after the adoption is told once

        Raises:
            - nothing
        """
        if row.cgroup_path is None: return
        text   = ( self.read_cgroup_file or read_text_file )( f"{row.cgroup_path}/memory.events" )
        try: count = None if text is None else read_oom_kill_count( text )
        except ValueError: count = None
        launch = self.get_launch_kills( row.persona_id, process )
        with launch.lock: launch.kill_count = KillCount( get_seeded_kill_count( count ) )
        if not launch.watched: self.begin_kill_watch( row.persona_id, launch, row.cgroup_path )

    def run_kill_watch( self, persona_id, launch, descriptor, loop ):
        """
        The watch's thread.

        Ensures:
            - `watch_kill_count` runs until the file can no longer be read or the launch is stopped; the descriptor is then closed
            - each rise is handed to the loop, where it is told; a loop already closed ends the watch quietly
        """
        calls = self.kill_counter_calls
        def tell_kills( new_kills ):
            """Hand one rise of the kill count to the loop, which tells it on its own thread."""
            loop.call_soon_threadsafe( self.tell_kill, persona_id, launch )
        try:
            watch_kill_count( launch, lambda: calls.wait_for_change( descriptor, self.watch_wait_milliseconds ), lambda: calls.read_count( descriptor ),
                              tell_kills, launch.stopped.is_set )
        except RuntimeError:                                            # the loop closed under the watch: the kernel is going
            pass
        finally:
            with contextlib.suppress( OSError ): calls.close_counter( descriptor )

    def tell_kill( self, persona_id, launch ):
        """
        Report a cgroup OOM kill for a persona launch.

        Ensures:
            - returns without action when `persona_id` is not in the registry
            - reports one kill through `report_oom_kill` (record, manager's block, Rick's card) with `killer: cgroup`
            - records `last_current_bytes` and `peak_bytes` from `launch.last_sample`, or `None` for both when no sample exists

        Raises:
            - nothing
        """
        row = self.registry.get_row( persona_id )
        if row is None: return
        cap = self.state.admission_reader.configuration.memory[ row.engine ].cap_bytes
        current, peak = launch.last_sample if launch.last_sample is not None else ( None, None )
        report_oom_kill( row, build_oom_killed_record( current, peak, cap, slice_bound=False ),
                         hhmmss=get_now( self.get_zone(), self.clock.time() ).strftime( "%H:%M:%S" ),
                         write_block=self.write_block, post_card=self.post_card,
                         write_persona_record=self.write_persona_record, write_kernel_record=self.write_kernel_record, settings=self.read_settings() )

    def read_kills_at_engine_end( self, persona_id, process ):
        """
        The session's collaborator, called the instant its engine process has ended.

        Ensures:
            - the scope's `memory.events` is read once, by path, and a rise no other reader told is told now
            - a scope already gone tells nothing: the engine's end is recorded as the exit it was, and no kill is inferred
        """
        launch = self.launch_kills.get( persona_id )
        row    = self.registry.get_row( persona_id )
        if launch is None or launch.process is not process or row is None or row.cgroup_path is None: return
        if find_kills_at_engine_end( launch, self.read_cgroup_file or read_text_file, row.cgroup_path ): self.tell_kill( persona_id, launch )

    def is_kill_told( self, persona_id, process ):
        """
        Report whether a kill of the process's launch has been told.

        Ensures:
            - returns True when the tracked launch for `persona_id` matches `process` and its kill (`session.crashed.oom_killed`) has been told

        Raises:
            - nothing
        """
        launch = self.launch_kills.get( persona_id )
        return launch is not None and launch.process is process and launch.is_kill_told()

    # ------------------------------------------------------------------ the quota block and the sign-in hold

    def get_quota_keeper( self ):
        """
        Return the kernel's one quota keeper, built on first use.

        Ensures:
            - returns None where no engine account is monitored
            - the first build takes back the blocks the rows hold and names the held personas to the monitor

        Raises:
            - nothing
        """
        monitor = self.state.monitor
        if monitor is None: return None
        if self.quota_keeper is None:
            settings = self.state.account_settings
            self.quota_keeper = QuotaKeeper(
                monitor.account, self.registry, self.clock, self.get_zone(), self.read_quota_policy, settings.pool_names, monitor.host_name,
                settings.timings.reopen_card_min_minutes, lambda row: get_name_of( row, self.read_settings() ),
                lambda card: self.post_card( card, persona_id=None, level=None, word="quota" ), self.write_block, self.write_kernel_record,
                lambda: asyncio.to_thread( monitor.poll ) )
            self.quota_keeper.on_block  = lambda: self.pass_wake.set() if self.pass_wake is not None else None
            monitor.list_held_personas  = lambda: [ row.persona_id for row in self.registry.list_rows() if row.state == BLOCKED_STATES[ LOGIN_HOLD ] ]
            self.quota_keeper.restore_blocks()
        return self.quota_keeper

    def read_quota_policy( self ):
        """
        Read the quota policy from the last settings that passed.

        Ensures:
            - returns a `QuotaPolicy` of the four quota keys and the meter's greatest age

        Raises:
            - nothing
        """
        settings = self.state.admission_reader.configuration.quota
        return QuotaPolicy( spawn_floor=settings.spawn_floor, reserve=settings.reserve, reserved_roles=settings.reserved_roles,
                            reserve_mode=settings.reserve_mode, sample_max_age=self.state.account_settings.timings.meter_max_age_seconds )

    async def run_quota_pass( self ):
        """
        Reopen due allowances, return held personas whose hold is over, and retry deferred turns.

        Ensures:
            - each due persona gets the line that reopens its turn, with or without a session before
            - one persona's failure is one line on standard error and the pass goes on

        Raises:
            - nothing
        """
        keeper = self.get_quota_keeper()
        if keeper is None: return
        keeper.reopen_due_pools()
        for row in list( self.registry.list_rows() ):
            try:
                if keeper.is_hold_over( row ): await self.return_held_persona( row.persona_id )
                session = self.sessions.get( row.persona_id )
                if session is not None and session.deferred_reason is not None: await self.write_queued_of( row.persona_id )
            except Exception as error:
                print( f"uhw-kernel: persona {row.persona_id} was not returned from its hold: {type( error ).__name__}: {error}", file=sys.stderr )

    async def write_queued_of( self, persona_id ):
        """
        Write a persona's queued messages under its wake lock, recording the engine launched.

        Ensures:
            - the session in place when the lock is taken writes its queue, so one delivery and this one launch one engine
            - a persona with no session is left alone

        Raises:
            - nothing
        """
        async with self.get_wake_lock( persona_id ):
            session = self.sessions.get( persona_id )
            if session is None: return
            await session.write_queued()
            await self.record_process( persona_id, session )

    async def return_held_persona( self, persona_id ):
        """
        Lift a persona's hold and give it the line that reopens its turn.

        Requires:
            - the row is `quota_blocked` or `login_held` and its hold is over

        Ensures:
            - the row is idle with no blocked fields
            - the persona is woken on its conversation, the reopening line first, a `restarted` block ahead of it after a restart

        Raises:
            - whatever a wake raises
        """
        async with self.get_wake_lock( persona_id ):
            row = self.registry.get_row( persona_id )
            if not self.quota_keeper.is_hold_over( row ): return
            stopped = ( row.interrupted_block or {} ).get( "text" )
            block   = self.quota_keeper.build_restored_block( row.state, row.blocked_since, row.blocked_pool, stopped )
            session = self.sessions.get( persona_id )
            woken   = session is None
            if woken: session = await self.wake_session( row )
            session.restored_text = stopped
            session.release_hold( block )
            if woken: self.queue_restarted_block( session, row )
            self.registry.update_row( persona_id, { "state": "idle", "blocked_pool": None, "blocked_until": None, "blocked_since": None } )
            await session.write_queued()
            await self.record_process( persona_id, session )
            if woken: self.resume_catch_up( persona_id )

    # ------------------------------------------------------------------ the turn-end policy

    def find_owed_reader( self ):
        """
        Find what reads a persona's owed rows.

        Ensures:
            - returns the reader the host was given, else `read_owed_rows_from_lupin` when the shared sender has a time limit, else None

        Raises:
            - nothing
        """
        if self.owed_reader is not None: return self.owed_reader
        return None if self.sender_timeout_seconds is None else self.read_owed_rows_from_lupin

    async def read_owed_rows_from_lupin( self, persona_key ):
        """
        Read a persona's owed rows from Lupin's task store, off the event loop.

        Requires:
            - sender_timeout_seconds is set, and state holds `connection.url` and `key`

        Ensures:
            - returns the rows, or None when Lupin could not be read or the key is blank

        Raises:
            - nothing
        """
        return await asyncio.to_thread( read_owed_set_or_none, self.state.connection.url, self.state.key, persona_key, self.sender_timeout_seconds )

    def get_manifest( self, persona_id ):
        """
        Return a persona's rendered manifest, loading and keeping it on first use.

        Ensures:
            - returns the manifest, or None when its file cannot be read or is refused

        Raises:
            - nothing
        """
        if persona_id not in self.manifests:
            try:
                self.manifests[ persona_id ] = load_manifest( os.path.join( self.get_persona_directory( persona_id ), "manifest.yaml" ), rendered=True )
            except ( OSError, ManifestError ):
                return None
        return self.manifests[ persona_id ]

    def get_turn_end_judge( self, persona_id ):
        """
        Return the persona's one turn-end judge, built on first use.

        Ensures:
            - returns None where the policy is not connected: no settings, or nothing reads the owed set

        Raises:
            - nothing
        """
        reader = self.find_owed_reader()
        if self.turn_end_settings is None or reader is None: return None
        if persona_id not in self.judges:
            self.judges[ persona_id ] = TurnEndJudge(
                persona_id, self.turn_end_settings, self.clock, self.get_zone(),
                read_row=lambda: self.registry.get_row( persona_id ),
                write_row=lambda fields: self.registry.update_row( persona_id, fields ),
                read_owed_rows=reader,
                read_setting=lambda key, default: self.read_setting_in_force( persona_id, self.get_manifest( persona_id ), key, default ),
                get_name=lambda: get_name_of( self.registry.get_row( persona_id ), self.read_settings() ),
                post_card=self.post_card, write_block=self.write_block, write_record=self.write_kernel_record )
        return self.judges[ persona_id ]

    async def run_turn_end_pass( self, stop ):
        """
        Judge every persona with no session, on a fixed interval until stop is set.

        A persona with a live session is judged by the session's own watch.

        Requires:
            - `stop` is an `asyncio.Event`.

        Ensures:
            - with the policy unconnected, returns at once
            - else runs one pass at once and one every `kernel turn end recheck seconds` until `stop` is set
            - logs any pass failure to standard error and goes on

        Raises:
            - nothing
        """
        if self.turn_end_settings is None and self.state.monitor is None: return
        self.pass_wake = asyncio.Event()
        forward = asyncio.create_task( self.forward_stop( stop ) )
        while not stop.is_set():
            try:
                await self.run_quota_pass()
                if self.turn_end_settings is not None: await self.judge_sessionless_personas()
            except Exception as error:                              # the task must outlive any one pass
                print( f"turn-end pass failed: {type( error ).__name__}: {error}", file=sys.stderr )
            if stop.is_set(): break
            with contextlib.suppress( asyncio.TimeoutError ):
                await asyncio.wait_for( self.pass_wake.wait(), timeout=self.get_pass_wait() )
            self.pass_wake.clear()
        forward.cancel()

    async def forward_stop( self, stop ):
        """Ensures: the pass's wait ends when the kernel's stop is set."""
        await stop.wait()
        self.pass_wake.set()

    def get_pass_wait( self ):
        """
        Say how long the pass waits.

        Ensures:
            - returns `kernel turn end recheck seconds`, or the meter's interval where the turn-end policy is not connected
            - returns less when a block ends sooner

        Raises:
            - nothing
        """
        seconds = self.turn_end_settings.recheck_seconds if self.turn_end_settings is not None else self.state.monitor.meter_seconds
        keeper  = self.get_quota_keeper()
        ends    = None if keeper is None else keeper.get_next_reset()
        return seconds if ends is None else min( seconds, max( 0.05, ends - self.clock.time() ) )

    async def judge_sessionless_personas( self ):
        """
        Judge each idle row that has no session, once; a poke wakes the persona through `deliver`.

        Ensures:
            - a row with a session, one not idle, and one whose crash guard fired are left alone
            - one persona's failure is one line on standard error and the pass goes on

        Raises:
            - nothing
        """
        for row in list( self.registry.list_rows() ):
            persona_id = row.persona_id
            if not self.is_wakeable_for_poke( persona_id ): continue
            judge = self.get_turn_end_judge( persona_id )
            if judge is None: return
            try:
                await judge.judge_turn_end(
                    lambda kind, data, persona_id=persona_id: self.write_persona_record( persona_id, kind, data ),
                    lambda message, persona_id=persona_id: self.send_poke( persona_id, message ),
                    lambda persona_id=persona_id: self.is_wakeable_for_poke( persona_id ) )
            except Exception as error:
                print( f"uhw-kernel: the turn-end verdict of persona {persona_id} failed: {type( error ).__name__}: {error}", file=sys.stderr )

    async def send_poke( self, persona_id, message ):
        """
        Deliver a poke through `deliver`, or drop it.

        It never waits for the wake lock. A holder is delivering, stopping or replacing the engine, and a stop waits for the
        engine's output, which the turn-end's own caller may be reading.

        Requires:
            - message is the judge's `kernel` poke for this persona

        Ensures:
            - returns False, and delivers nothing, while the wake lock is held or a live session is no longer idle
            - else the poke is delivered under the lock, with the engine's process recorded, and True is returned

        Raises:
            - KernelError (`persona_closed`) when the persona is closed
        """
        if self.get_wake_lock( persona_id ).locked(): return False
        session = self.sessions.get( persona_id )
        if session is not None and not session.is_still_idle(): return False
        await self.deliver( self.registry.get_row( persona_id ), message )
        return True

    def is_wakeable_for_poke( self, persona_id ):
        """
        Say whether the host's pass may poke a persona.

        Ensures:
            - True for an idle row with no session and no fired crash guard

        Raises:
            - KeyError when there is no such row
        """
        row = self.registry.get_row( persona_id )
        return row.state == "idle" and persona_id not in self.sessions and not row.crash_looping

    # ------------------------------------------------------------------ the memory sampler

    async def run_memory_sampler( self, stop ):
        """
        Sample memory for every running row on a fixed interval until stop is set.

        Requires:
            - `stop` is an `asyncio.Event`.

        Ensures:
            - Runs one pass every `kernel host memory sample seconds` until `stop` is set.
            - Logs any pass failure to standard error with its class and message.
            - Continues running subsequent passes after a failed pass.

        Raises:
            - nothing
        """
        seconds = self.state.values[ "kernel host memory sample seconds" ]
        while not stop.is_set():
            try:
                await self.sample_memory()
            except Exception as error:                              # the task must outlive any one pass, as the meter's does
                print( f"memory sampler pass failed: {type( error ).__name__}: {error}", file=sys.stderr )
            with contextlib.suppress( asyncio.TimeoutError ):
                await asyncio.wait_for( stop.wait(), timeout=seconds )

    async def sample_memory( self ):
        """
        Sample cgroup memory for active personas in one pass.

        Ensures:
            - each sampled row with a `cgroup_path` has its `memory` field refreshed with current_bytes, anon_bytes, peak_bytes, cap_bytes, ratio, status, and measured_at
            - a scope that vanished mid-pass is skipped rather than reported at zero
            - writes at most one `memory.sample` record per persona per `kernel host memory log minutes` interval
            - evaluates each persona's memory lines via `evaluate_memory_lines`
            - updates the launch's kill count with `oom_kill` and calls `tell_kill` once per newly observed rise
            - records this pass's current and peak readings as the launch's `last_sample`
            - returns the persona IDs read in this pass

        Raises:
            - nothing
        """
        host, read_ids = self.state.runtime.host_config, []
        log_seconds    = self.state.values[ "kernel host memory log minutes" ] * 60
        for persona_id in list( self.sessions ):
            row = self.registry.get_row( persona_id )
            if row is None or row.trial or row.cgroup_path is None or row.state not in SAMPLED_STATES: continue      # a trial row is not a persona: no memory line
            reader = self.readers.get( persona_id )
            if reader is None or reader.path != row.cgroup_path:
                reader = self.readers[ persona_id ] = CgroupReader( row.cgroup_path, self.read_cgroup_file )
            sampled = reader.sample()
            if sampled is None: continue
            current, anon, peak, kill_count = sampled
            cap    = self.state.admission_reader.configuration.memory[ row.engine ].cap_bytes
            now    = self.clock.time()
            memory = { "current_bytes": current, "anon_bytes": anon, "peak_bytes": peak, "cap_bytes": cap, "ratio": round( current / cap, 4 ),
                       "status": get_memory_status( current, cap, True, host ), "measured_at": now }
            self.registry.update_row( persona_id, { "memory": memory } )
            read_ids.append( persona_id )
            self.evaluate_memory_lines( row, current, cap, now )
            if now - self.sample_logged_at.get( persona_id, float( "-inf" ) ) >= log_seconds:
                self.sample_logged_at[ persona_id ] = now
                self.write_persona_record( persona_id, "memory.sample", { key: memory[ key ] for key in ( "current_bytes", "anon_bytes", "peak_bytes", "cap_bytes", "ratio" ) }
                                           | { "capped": True, "source": "cgroup" } )
            process = self.sessions[ persona_id ].process
            launch  = self.launch_kills.get( persona_id ) if process is None else self.get_launch_kills( persona_id, process )
            if launch is None: continue
            launch.last_sample = ( current, peak )
            if launch.find_new_kills( kill_count ): self.tell_kill( persona_id, launch )
        return read_ids

    def evaluate_memory_lines( self, row, current, cap, now ):
        """
        Record each memory line a persona crosses, and tell its manager of the re-spin line.

        The kernel re-spins no persona by itself until the memento handshake is built.
        So a crossing is evaluated as `advise`, whatever `memory.action` says; only the manager's wording follows the setting.

        Requires:
            - `cap` is positive and `now` is epoch seconds; the persona has a session.

        Ensures:
            - Writes one `watch.memory` record with `current_bytes`, `cap_bytes`, `ratio`, `line`, and `action` per upward line crossing, the notice first.
            - The re-spin line's record carries `action: advise` and `level: alert`; the notice's carries no level.
            - Each crossing of the re-spin line goes through `advise_manager` once; the notice line tells nobody.
            - Never calls `begin_respin` and never writes `respin.requested`; the re-spin count of the host's window is not advanced.

        Raises:
            - nothing
        """
        lines      = self.memory_lines.setdefault( row.persona_id, MemoryLines() )
        manifest   = self.manifests.get( row.persona_id )
        preference = self.read_setting_in_force( row.persona_id, manifest, "memory.action", "respin" )
        ratio      = current / cap
        for line, action in lines.find_crossings( current, cap, self.state.runtime.host_config, now, "advise" ):
            data = { "current_bytes": current, "cap_bytes": cap, "ratio": round( ratio, 4 ), "line": line, "action": action }
            if line == "respin": data[ "level" ] = "alert"
            self.write_persona_record( row.persona_id, "watch.memory", data )
            if line != "respin": continue
            session = self.sessions[ row.persona_id ]
            session.advise( build_memory_advice( session.identity.name, ratio, cap, preference ) )

    def park_descriptors( self, persona_id, process ):
        """
        Push the process's three pipe descriptors to the context store.

        Ensures:
            - `FDSTORE=1` goes out for each of the persona's three names when the process has real pipes.

        Raises:
            - nothing
        """
        try:
            ends = [ process.stdin.get_extra_info( "pipe" ), process.stdout._transport.get_extra_info( "pipe" ), process.stderr._transport.get_extra_info( "pipe" ) ]
            for name, end in zip( build_descriptor_names( persona_id ), ends ): self.context.store.push( name, [ end.fileno() ] )
        except ( AttributeError, OSError, ValueError ):
            return

    def release_descriptors( self, persona_id ):
        """Ensures: `FDSTOREREMOVE=1` goes out for each of the persona's three names."""
        for name in build_descriptor_names( persona_id ): self.context.store.remove( name )

    # ------------------------------------------------------------------ deliver, wake

    async def wake_session( self, row ):
        """
        Resume a session for a persona from its rendered manifest and stored conversation.

        Requires:
            - row identifies a persona with no active session.

        Ensures:
            - Loads and caches the rendered manifest if it is not already cached.
            - Returns a resumed session built from the manifest and stored conversation.
            - The `session.resumed` event follows at launch.

        Raises:
            - nothing
        """
        manifest = self.manifests.get( row.persona_id )
        if manifest is None:
            manifest = load_manifest( os.path.join( self.get_persona_directory( row.persona_id ), "manifest.yaml" ), rendered=True )
            self.manifests[ row.persona_id ] = manifest
        return await self.build_session( row, manifest, is_new=False, conversation_id=row.conversation_id )

    async def set_topic( self, persona_id, topic ):
        """
        Set a persona's topic from a frame, as the persona's own `PATCH` of it would.

        Requires:
            - persona_id has a registry row and topic is a text that is not blank.

        Ensures:
            - the row's `topic` is the text cut to 64 characters, by the control API's own check.
            - one `persona.setting { key: topic, from, to, actor: lupin }` is in the persona's log.
            - a closed persona is left as it is.

        Raises:
            - KeyError when there is no such row.
        """
        [ ( key, value ) ] = validate_patch( { "topic": topic }, Caller( "persona", persona_id, "declared" ), persona_id )
        async with self.registry.lock:
            row = self.registry.get_row( persona_id )
            if row.state == "closed": return
            before = row.topic
            self.registry.update_row( persona_id, { key: value } )
            self.write_persona_record( persona_id, "persona.setting", { "key": key, "from": before, "to": value, "actor": "lupin" } )

    async def deliver( self, row, message, via="live" ):
        """
        Deliver a message to a persona's session, waking it first if needed.

        Requires:
            - `via` is `"live"`, or `"pull"` for a message fetched by socket catch-up.

        Ensures:
            - The message is handed to the persona's session, which is woken first when absent.
            - An operator's hold is lifted before the hand-over by a message `is_hold_lifted_by` accepts, by either door.
            - A session woken for a row whose `resume_reason` is `crash` opens with the crash block rebuilt from the row (H1).
            - A session woken for a row whose `resume_reason` is `kernel_restart` opens with the `restarted` block.
            - Waking a session also resumes any catch-up the persona's socket skipped at connect; a wake that raises resumes none.
            - Returns the inbox queue length after hand-over, giving the message's queued position when waiting.
            - The message is delivered once `session.deliver` has returned: a fault of `record_process` after that is one line on
              standard error naming the fault's class, and is never recorded as undelivered, taken off the queue or told by a card.

        Raises:
            - KernelError (`persona_closed`) when the persona is closed.
        """
        if row.state == "closed": raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
        async with self.get_wake_lock( row.persona_id ):                                   # one wake, one launch, for each persona at a time
            row = self.registry.get_row( row.persona_id )                                  # read again under the lock: a dismissal may have closed it meanwhile
            if row.state == "closed": raise KernelError( "persona_closed", f"Persona {row.persona_id} is closed.", closed_at=row.closed_at )
            session = self.sessions.get( row.persona_id )
            woken   = session is None
            try:
                if woken:
                    session = await self.wake_session( row )
                    self.requeue_crash_block( session, row )
                    self.queue_restarted_block( session, row )
                if is_hold_lifted_by( self.registry.get_row( row.persona_id ).hold, message ): self.registry.update_row( row.persona_id, { "hold": None } )
                await session.deliver( message, via )
            finally:
                if woken and session is not None: self.resume_catch_up( row.persona_id )   # a catch-up skipped at connect, for want of a session; a wake that raised leaves none to run it (row 250, finding a)
            try:
                await self.record_process( row.persona_id, session )
            except Exception as error:                                                     # the session has the message: a fault now is no failed delivery (row 284, item 3a)
                print( f"uhw-kernel: the engine process of persona {row.persona_id} was not recorded after a delivery: {type( error ).__name__}", file=sys.stderr )
            return len( session.collaborators.inbox.queue )

    def get_crash_guard( self ):
        """
        Return the kernel's one crash guard, built on first use.

        The guard lives in memory only: a kernel restart starts its window afresh, and only the row's flag survives (open
        sub-question 5, ruled a).

        Requires:
            - `state.runtime` holds `crash_loop_count` and `crash_loop_minutes`, the settings in force.

        Ensures:
            - returns the same `CrashGuard` on every call of this host.

        Raises:
            - nothing
        """
        if self.crash_guard is None: self.crash_guard = self.state.runtime.build_crash_guard()
        return self.crash_guard

    def record_crash( self, persona_id, now ):
        """
        Hand one crash in a turn to the crash guard and write what it decides (Kernel-7 plan, H2).

        Requires:
            - now is an aware datetime; the session calls this after writing `session.crashed`.

        Ensures:
            - the crash is recorded for the persona; the row's `crash_count` is the number of its crashes inside the window.
            - when the guard fires: the row's `crash_looping` is True; the `alert looping` line (`build_crash_loop_advice`, on the
              two settings in force) goes through `advise_manager`, a block to the manager when there is one and one card to Rick;
              `session.crash_looping { crashes, window_minutes, notified }` is written to the persona's log, `notified` being
              whether the manager's block was written.
            - returns True when the guard fired.

        Raises:
            - nothing
        """
        guard   = self.get_crash_guard()
        fired   = guard.record( persona_id, now )
        crashes = len( guard.sightings[ persona_id ] )
        self.registry.update_row( persona_id, { "crash_count": crashes, "crash_looping": True } if fired else { "crash_count": crashes } )
        if fired:
            minutes  = self.state.runtime.crash_loop_minutes
            advice   = build_crash_loop_advice( self.sessions[ persona_id ].identity.name, self.state.runtime.crash_loop_count, minutes )
            notified = self.sessions[ persona_id ].advise( advice )             # the manager's block when there is one, and one card to Rick (H3)
            self.write_persona_record( persona_id, "session.crash_looping", { "crashes": crashes, "window_minutes": minutes, "notified": notified } )
        return fired

    def clear_crash_loop( self, persona_id ):
        """
        Forget a persona's crashes and clear its flag, as a re-spin or a dismissal does.

        Ensures:
            - the guard holds no crash for the persona; the row's `crash_looping` is False and its `crash_count` 0.

        Raises:
            - nothing
        """
        self.get_crash_guard().clear( persona_id )
        self.registry.update_row( persona_id, { "crash_looping": False, "crash_count": 0 } )

    def queue_restarted_block( self, session, row ):
        """
        Put the `restarted` block at the head of a woken session's inbox after a kernel restart.

        The kernel lifecycle spec, Section 10: a resumed persona's next turn opens with the block and its one sentence.

        Requires:
            - session was just woken for `row` and has delivered nothing yet.

        Ensures:
            - When `row.resume_reason` is `kernel_restart`, one `kernel` message `[kernel HH:MM:SS restarted]` with
              `RESTARTED_SENTENCE` is at the head of the queue, its time the present in the application's zone.
            - Otherwise nothing is queued; a reattached or a crashed persona gets no `restarted` block.
            - Returns True when a block was queued.

        Raises:
            - nothing
        """
        if row.resume_reason != "kernel_restart": return False
        block = build_kernel_block( get_now( self.get_zone(), self.clock.time() ), "restarted", RESTARTED_SENTENCE )
        session.collaborators.inbox.requeue( [ session.build_kernel_message( block ) ] )
        return True

    def requeue_crash_block( self, session, row ):
        """
        Put the crash block back at the head of a woken session's inbox after a kernel restart.

        A crash with the session still in place requeues the block itself (`Session.handle_exit`). A kernel restart loses
        that queue, so the block is rebuilt from what the crash wrote on the row.

        Requires:
            - session was just woken for `row` and has delivered nothing yet.

        Ensures:
            - When `row.resume_reason` is `crash` and `row.interrupted_block` is a dict, one `kernel` message is requeued at the
              head of the inbox: `build_crash_block` at the crash's own time (`crashed_at`, in the application's zone), its
              reason, and the interrupted text.
            - Otherwise nothing is queued.
            - Returns True when a block was requeued.

        Raises:
            - nothing
        """
        stored = row.interrupted_block
        if row.resume_reason != "crash" or not isinstance( stored, dict ): return False
        crashed_at = row.crashed_at if row.crashed_at is not None else self.clock.time()
        reason     = stored.get( "reason" ) or "unknown"                    # a row written before the reason was stored
        block      = build_crash_block( get_now( self.get_zone(), crashed_at ), reason, stored.get( "text" ) )
        session.requeue_crash_block( block, stored.get( "text" ) )
        return True

    def get_wake_lock( self, persona_id ):
        """
        Return the lock that serializes a persona's wake, stop, and replace operations.

        This single lock guards session transitions during deliver, respin, and dismissal.

        Ensures:
            - returns the existing asyncio.Lock for persona_id, or creates and stores one first

        Raises:
            - nothing
        """
        return self.wake_locks.setdefault( persona_id, asyncio.Lock() )

    def resume_catch_up( self, persona_id ):
        """
        Run a persona socket's skipped connect-time catch-up if one is pending.

        Ensures:
            - Runs the catch-up skipped at connect when no session existed.
            - Returns True when a skipped catch-up starts, and False otherwise.

        Raises:
            - nothing
        """
        return self.sockets is not None and self.sockets.resume_catch_up( persona_id )

    async def free_scope_before_launch_of( self, persona_id ):
        """
        Free the persona's scope name immediately before its engine is launched (row 264).

        Called by the session's launch on every path: a new persona, a wake, a re-spin, a crash's relaunch.

        Ensures:
            - on a host that makes no scopes, runs nothing
            - else runs the two commands off the loop; when a scope of the name was found and ended, writes one
              `session.scope_ended { found_at: launch }` to the kernel's log, `state_found` the row's state as the launch finds it

        Raises:
            - nothing
        """
        if not self.use_scope: return
        row    = self.registry.get_row( persona_id )
        record = await asyncio.to_thread( free_scope_before_launch, persona_id, row.state, True, self.run_scope_command )
        if record is not None: self.write_kernel_record( SCOPE_ENDED_KIND, record )

    def count_sockets( self ):
        """
        Count the persona sockets for `/status`'s `sockets`, through the host.

        Ensures:
            - returns `PersonaSockets.count_sockets()`, or `{ connected: 0, total: 0, frame_kinds: {} }` while the host has no sockets

        Raises:
            - nothing
        """
        return { "connected": 0, "total": 0, "frame_kinds": {} } if self.sockets is None else self.sockets.count_sockets()

    def has_room_to_wake( self, row ):
        """
        Whether the host has room to wake the persona; the method was `can_fit_wake`.

        The send route words its reply by it (decision 30).

        Ensures:
            - True when the persona has a process, and for every persona that is not hibernated: its reservation is already counted
            - for a hibernated persona, True when at least one more engine of its kind fits the memory budget
            - the budget is read only for a hibernated persona with no process

        Raises:
            - nothing
        """
        count = lambda: count_fitting( row.engine, self.registry.list_rows( include_trials=True ), self.state.runtime.host_config, self.state.admission_reader.get_current().memory )
        return has_room_to_wake( row.process_id, row.state, count )

    # ------------------------------------------------------------------ the sockets (E1, E4)

    def get_sockets( self ):
        """
        Return this host's PersonaSockets, creating it with a SignInGate on first use.

        Requires:
            - `self.sender_timeout_seconds` is set.
            - `self.state` holds `connection.url`, `key`, and `values` with the sign-in section.

        Ensures:
            - Returns the single `PersonaSockets` instance for this host.
            - Builds the instance with a single `SignInGate` on first use.

        Raises:
            - nothing
        """
        if self.sockets is None:
            section = self.state.values[ SIGN_IN_SECTION ]
            self.sockets = PersonaSockets( SocketCollaborators(
                url=self.state.connection.url, key=self.state.key, timeout_seconds=self.sender_timeout_seconds, section=section,
                read_credentials=lambda: read_service_login( self.home, section ), gate=SignInGate(),
                write_record=self.write_persona_record, post_card=self.post_card, get_inbox=self.get_inbox, deliver=self.deliver_frame,
                deliver_pulled=self.deliver_pulled,
                **self.socket_stand_ins ) )
        return self.sockets

    def get_inbox( self, persona_id ):
        """Ensures: the persona's Inbox as its session holds it now, or None when it has no session."""
        session = self.sessions.get( persona_id )
        return None if session is None else session.collaborators.inbox

    async def deliver_pulled( self, persona_id, message ):
        """
        Deliver a catch-up message to a persona via the pull path.

        Requires:
            - `persona_id` identifies an open persona in the registry.

        Ensures:
            - The message is delivered through `deliver` with mode `"pull"`, matching live delivery.

        Raises:
            - Exception when the persona is unknown or closed.
        """
        await self.deliver( self.registry.get_row( persona_id ), message, "pull" )

    async def deliver_frame( self, persona_id, event_type, event_data ):
        """
        Deliver a frame by delegating to `frame_delivery.deliver_frame`.

        Ensures:
            - Hands the frame to `frame_delivery.deliver_frame` and returns its word or None.

        Raises:
            - nothing
        """
        return await frame_delivery.deliver_frame( self, persona_id, event_type, event_data )

    def start_socket( self, row ):
        """
        Start the persona's socket for the given row.

        Requires:
            - Called on the kernel's event loop for a row that is not closed.

        Ensures:
            - The persona holds its socket once.
            - Returns False without starting a socket when no sender time limit is set or the row is closed.

        Raises:
            - nothing
        """
        if self.sender_timeout_seconds is None or row.trial or not holds_socket( row.state ): return False      # a trial row is not a persona: no socket
        return self.get_sockets().start( row.persona_id, row.voice_persona )

    def find_lost_messages( self ):
        """
        Read from each persona's log what the last kernel lost.

        Requires:
            - Called at a start, before the take-overs and the sockets.

        Ensures:
            - returns ( row, lost arrivals, time of this look ) for every row that is a persona and not closed
            - a persona with no mark, or a spoilt one, has nothing lost: what came before was not recorded durably
            - a persona whose log cannot be read or parsed is left out, so its mark stays, and `inbox.lost_check_failed` names the file

        Raises:
            - nothing for a fault of one persona's files
        """
        found = []
        for row in self.registry.list_rows():
            if row.state == "closed" or row.trial: continue
            directory = self.get_persona_directory( row.persona_id )
            mark      = Path( directory, ARRIVALS_CHECKED )
            try:    checked_at = float( json.loads( mark.read_text() )[ "checked_at" ] )
            except FileNotFoundError: checked_at = None
            except ( OSError, ValueError, KeyError, TypeError ) as error:
                self.record_lost_check_fault( row.persona_id, mark, error )
                checked_at = None
            if checked_at is None:
                found.append( ( row, [], self.clock.time() ) )
                continue
            reading = [ Path( directory ) / "log" ]                          # the last is the file being read
            try:
                ledger = Ledger( os.path.join( directory, "inbox.json" ), self.get_zone(), self.clock )
                if not ledger.read_file(): ledger = None                      # read before a wake rebuilds it from the log
                if reading[ 0 ].exists(): os.listdir( reading[ 0 ] )             # a folder that cannot be listed would read as an empty log
                records = read_records_newest_first( reading[ 0 ], opened=reading.append )
                found.append( ( row, find_lost_arrivals( records, checked_at, self.get_zone(), ledger ), self.clock.time() ) )
            except Exception as error:                                        # one persona's file never stops the kernel's start
                self.record_lost_check_fault( row.persona_id, reading[ -1 ], error )
        return found

    def record_lost_check_fault( self, persona_id, path, error ):
        """
        Write to the kernel's log that one persona's lost messages could not be looked for.

        Ensures:
            - one `inbox.lost_check_failed` names the persona, the file and the error

        Raises:
            - nothing
        """
        self.write_kernel_record( "inbox.lost_check_failed", { "persona_id": persona_id, "file": str( path ), "error": f"{type( error ).__name__}: {error}" } )

    def report_lost_messages( self, found ):
        """
        Say what each persona lost, and remember how far its log was read once that is said.

        Requires:
            - found is what `find_lost_messages` returned.

        Ensures:
            - a persona with lost messages gets one line to its manager and one card; a persona with none gets nothing
            - the time of the look is kept in the persona's folder when nothing was lost, or when the card was accepted; until then
              the next start says the same messages again
            - a fault for one persona is recorded and the next persona follows

        Raises:
            - nothing for a fault of one persona
        """
        for row, arrivals, checked_at in found:
            keep = partial( self.keep_arrivals_checked, row.persona_id, checked_at )
            try:
                if not arrivals:
                    keep()
                    continue
                advice = build_lost_messages_advice( get_name_of( row, self.read_settings() ), arrivals )
                advise_manager( row, advice.level, advice.word, advice.body, hhmmss=get_now( self.get_zone(), self.clock.time() ).strftime( "%H:%M:%S" ),
                                write_block=self.write_block, post_card=partial( self.post_card, on_posted=keep ), write_record=self.write_kernel_record )
            except Exception as error:                                        # one persona's file never stops the kernel's start
                self.record_lost_check_fault( row.persona_id, Path( self.get_persona_directory( row.persona_id ), ARRIVALS_CHECKED ), error )

    def keep_arrivals_checked( self, persona_id, checked_at ):
        """
        Keep in the persona's folder how far its log has been read for lost messages.

        Ensures:
            - the time is written when the folder exists, and nothing otherwise

        Raises:
            - OSError when the file cannot be written
        """
        directory = self.get_persona_directory( persona_id )
        if os.path.isdir( directory ): write_whole_file( os.path.join( directory, ARRIVALS_CHECKED ), json.dumps( { "checked_at": checked_at } ) )

    def start_open_sockets( self ):
        """
        Start sockets for all non-closed persona rows and return their IDs.

        Requires:
            - Called on the kernel's event loop when the kernel begins to serve, after take-overs.

        Ensures:
            - Every non-closed row holds its socket, regardless of take-over outcome or engine state, including hibernated rows.
            - A message arriving for a row without an engine wakes it through `deliver`.
            - Returns the persona IDs whose sockets were started here.
            - Excludes rows that already held a socket or have no named sender time limit.

        Raises:
            - nothing
        """
        return [ row.persona_id for row in self.registry.list_rows() if self.start_socket( row ) ]

    async def end_socket( self, persona_id ):
        """
        Close the persona's socket as a dismissal if it holds one.

        Ensures:
            - The persona's socket is closed if it held one.
            - Returns True when the persona held a socket, and False otherwise.

        Raises:
            - nothing
        """
        return self.sockets is not None and await self.sockets.end( persona_id )

    async def close_sockets( self ):
        """Ensures: every socket is closed (the kernel's stop)."""
        if self.sockets is not None: await self.sockets.close()

    # ------------------------------------------------------------------ dismiss, respin, adopt

    async def stop_session( self, row, by, drain_seconds=0, grace_seconds=None ):
        """
        Stop a persona's engine session and release its descriptors.

        Requires:
            - grace_seconds is None (`persona stop`'s fixed waits) or `kernel stop grace seconds` (the kernel's stop)

        Ensures:
            - The persona's descriptors are released.
            - A busy engine gets `drain_seconds`, then SIGTERM, then SIGKILL; with `grace_seconds`, each signal waits that long.
            - Returns the stop outcome, or None when no session exists.

        Raises:
            - nothing
        """
        session = self.sessions.get( row.persona_id )
        self.release_descriptors( row.persona_id )
        if session is None: return None
        outcome = await session.stop( by=by, drain_seconds=drain_seconds, term_seconds=grace_seconds, kill_seconds=grace_seconds )
        launch  = self.launch_kills.get( row.persona_id )               # kept, not dropped: the engine's end may still read it
        if launch is not None: launch.stop()                            # the watch ends when the persona is stopped (row 206, point 1)
        if isinstance( session.process, AdoptedProcess ): session.process.close()
        self.sessions.pop( row.persona_id, None )
        log = self.logs.pop( row.persona_id, None )
        if log is not None: await log.close()
        return outcome

    async def stop_for_kernel( self, row, drain_seconds, grace_seconds ):
        """
        Stop the persona's session for a kernel stop and preserve its registry row.

        Requires:
            - drain_seconds is what is left of `kernel stop drain seconds` since the stop began; grace_seconds is `kernel stop grace seconds`

        Ensures:
            - Stops the persona's engine (stdin closed, SIGTERM after one grace, SIGKILL after another) and keeps its conversation so the next start plans it `resume_pending`.
            - Sets `state` to `idle` when the row was `busy`, leaving `awaiting_human` and other states unchanged, except `dismissing`.
            - A row found `dismissing`, or with `dismiss.status` still `requested`, ends `closed` with the dismissal's fields
              (`build_dismissed_fields`), as the session's log ends; a turn's end writes over `state`, never over that mark.
            - A row whose dismissal finished during the stop is left as the dismissal wrote it.
            - Sets `process_id` to `None`, records `stopped_at`, and sets `stopped_in_turn` from the session's own stop: True exactly
              when the turn was cut, killed after or not; False for a drained engine and for an idle engine that had to be killed (row 291).
            - Sets `resume_reason` to `kernel_restart`, so the next start's wake queues the `restarted` block; a row whose crash
              return is still owed keeps `crash`.
            - Returns the stop outcome (`drained`, `cut`, or `killed`), or `None` when the persona had no session.

        Raises:
            - nothing
        """
        persona_id = row.persona_id
        kept       = "idle" if row.state == "busy" else row.state                    # read before the stop: the session's own stop closes the row
        session    = self.sessions.get( persona_id )                                 # read before the stop: `stop_session` drops it
        outcome    = await self.stop_session( row, "kernel_stop", drain_seconds, grace_seconds )
        in_turn    = session is not None and session.stopped_in_turn                 # the outcome alone does not say it: a killed engine may have been idle
        reason     = "crash" if row.resume_reason == "crash" else "kernel_restart"   # a crash's return still owed keeps its own block (G3)
        dismissal  = ( row.dismiss or {} ).get( "status" )                           # read after the stop: `begin_dismissal` may have run during it
        if dismissal == "done": return outcome
        if kept == "dismissing" or dismissal == "requested":                         # a dismissal is under way: the stop finishes it, as the session's log says (`closed`)
            self.registry.update_row( persona_id, build_dismissed_fields( self.clock.time(), outcome ) )
            return outcome
        self.registry.update_row( persona_id, { "state": kept, "process_id": None, "stopped_at": self.clock.time(), "stopped_in_turn": in_turn,
                                                "resume_reason": reason } )
        return outcome

    async def begin_dismissal( self, row ):
        """
        Stop the persona session, close its registry row, and end its socket.

        Holds the wake lock while stopping the session and updating the row.

        Ensures:
            - a re-spin that waited for the persona's turn to end is dropped
            - a setup command still running for the persona is ended, before the wake lock is asked for
            - the engine is stopped and the socket is ended on success
            - the row is closed with `closed_at`, `closed_reason: dismissed`, no process, and `dismiss.status: done`
            - the crash guard forgets the persona; the row's `crash_looping` is False and its `crash_count` 0
            - on error, the row returns to `idle` with `dismiss.status: failed` and the error message

        Raises:
            - nothing
        """
        self.respin_waiting.pop( row.persona_id, None )                                 # a dismissed persona is not re-spun afterwards
        self.respin_models.pop( row.persona_id, None )
        self.end_handshake( row.persona_id, DISMISSAL )
        if row.persona_id in self.setup_tasks: self.setup_tasks[ row.persona_id ].cancel()
        try:
            async with self.get_wake_lock( row.persona_id ):                            # no message wakes the engine again while it is stopped and closed
                outcome = await self.stop_session( row, "dismissal" )
                self.registry.update_row( row.persona_id, build_dismissed_fields( self.clock.time(), outcome ) )   # the same fields a start writes for a row it finds `dismissing`
                self.clear_crash_loop( row.persona_id )                                 # a dismissal resets the guard and clears the flag (detail 6)
            await self.end_socket( row.persona_id )
        except Exception as error:                                      # a row never stays `dismissing`: the persona is alive and says why it is not gone
            self.registry.update_row( row.persona_id, { "state": "idle", "dismiss": { "status": "failed", "error": f"{type( error ).__name__}: {error}" } } )

    async def read_launch_engine_version( self, persona_id, engine ):
        """
        Read the engine binary's version for one launch and keep the registry row current.

        Requires:
            - `persona_id` names a row of the registry and `engine` is the binary's name.

        Ensures:
            - returns the version the binary reports, or None when it reports none.
            - the row's `engine_version` is set to a version that differs from the stored one.

        Raises:
            - nothing
        """
        version = await ( self.read_vetted_version( persona_id, engine ) if self.is_vetting() else self.read_version( engine ) )
        if version and version != self.registry.get_row( persona_id ).engine_version: self.registry.update_row( persona_id, { "engine_version": version } )
        return version

    def is_vetting( self ):
        """
        Say whether the engine update policy is `vet`.

        Ensures:
            - True when `kernel engine update policy` is `vet`, as the session settings carry it.

        Raises:
            - nothing
        """
        settings = self.session_settings if self.session_settings is not None else self.state.runtime
        return settings.engine_update_policy == "vet"

    async def read_vetted_version( self, persona_id, engine ):
        """
        Read the engine's version under `vet`: a judged entry with this key, else `--version`.

        Ensures:
            - A matching judged entry answers with no process, and a spawn runs `--version` once at most: its second read takes the first's answer while the key is unchanged.
            - A changed program file that reports a version already judged keeps that verdict and has its key rewritten, and no trial follows.
            - A vetted-versions file that cannot be read gives no answer from it; `check_vetting` reports it.

        Raises:
            - ValueError or OSError when the key of a judged version cannot be rewritten in the file
        """
        key  = vetting.read_program_key( engine )
        memo = self.version_memos.pop( persona_id, None )
        if memo is not None and key is not None and memo[ 0 ] == key: version = memo[ 1 ]
        else:
            data    = self.read_vetted_data( tell=False )
            version = None if data is None else vetting.find_version_by_program_key( data, engine, key )
            if version is None:
                version = await self.read_version( engine )
                if version and data is not None and key is not None and vetting.is_judged( data.get( engine, {} ).get( version, {} ) ):
                    vetting.rewrite_program_key( self.get_vetted_path(), engine, version, key )
        if version and key is not None: self.version_memos[ persona_id ] = ( key, version )
        return version

    def get_vetted_path( self ):
        """Ensures: the path of this kernel's vetted-versions file, under its own home."""
        return vetting.find_vetted_engines_path( self.home )

    def read_vetted_data( self, tell=True ):
        """
        Read the vetted-versions file.

        Ensures:
            - Returns the file's dict, or None when it is damaged or its path cannot be examined; nothing is written.
            - With `tell`, one high-priority card names the path for each damaged state, an error kind with the file's inode and modified time, in one run.

        Raises:
            - nothing
        """
        path = self.get_vetted_path()
        try: return vetting.read_vetted_engines( path )
        except ( ValueError, OSError ) as error:
            try:    status = os.stat( path ); state = ( type( error ).__name__, status.st_ino, status.st_mtime )
            except OSError: state = ( type( error ).__name__, None, None )
            if tell and state not in self.damaged_states:
                self.damaged_states.add( state )
                text = f"The record of vetted engine versions cannot be read: {path}. No engine starts until it is repaired or moved aside; a held persona tries again at its next message."
                self.post_card( build_human_card( ALERT, text ), persona_id=None, level=ALERT, word="vetting" )
            return None

    async def check_vetting( self, engine, version, model=None ):
        """
        Judge one launch of an engine's version, running a trial when the version has no verdict.

        Requires:
            - the policy is `vet` and `version` is what `--version` printed

        Ensures:
            - A stored pass answers launch, and a stored refusal refuse with its cause, with no trial.
            - A vetted-versions file that cannot be read answers unfinished (`record_unreadable`) and writes nothing.
            - A version with no verdict runs one trial under the engine's lock; a waiter reads the entry before the lock and again under it.
            - A launch that waited behind a trial that gave no verdict takes its answer; only a launch arriving afterwards runs a new trial.
            - A trial that ends with no verdict, or past `trial_limit_seconds`, stores nothing and answers unfinished with its cause.
            - A verdict is stored through `vetting.record_verdict`, which reads the file again.

        Raises:
            - RuntimeError when a version needs a trial and no `run_trial` was given
        """
        answer = self.read_answer( engine, version )
        if answer.answer != vetting.TRIAL: return answer
        arrived = self.unfinished_runs.get( engine, ( 0, "" ) )[ 0 ]
        async with self.engine_locks.setdefault( engine, asyncio.Lock() ):
            answer = self.read_answer( engine, version )
            if answer.answer != vetting.TRIAL: return answer
            count, cause = self.unfinished_runs.get( engine, ( 0, "" ) )
            if count != arrived: return vetting.VettingAnswer( vetting.UNFINISHED, cause, version )
            return await self.run_one_trial( engine, version, model )

    def read_answer( self, engine, version ):
        """
        Read the file and answer from the version's entry.

        Ensures:
            - Returns a `VettingAnswer` of launch, refuse, unfinished (the file cannot be read) or `trial` (the version has no verdict).

        Raises:
            - nothing
        """
        data = self.read_vetted_data()
        if data is None: return vetting.VettingAnswer( vetting.UNFINISHED, "record_unreadable", version )
        decision, cause = vetting.decide_at_launch( "vet", data.get( engine, {} ).get( version, {} ) )
        return vetting.VettingAnswer( decision, cause, version )

    async def run_one_trial( self, engine, version, model=None, forced=False ):
        """
        Run one trial of an unseen version and store its verdict.

        Requires:
            - the engine's lock is held; model is the launching row's, or None for a forced run that names none
            - forced is True for a run an operator asked for: its probe runs inside the lock it holds, and a trial with no verdict earns a card

        Ensures:
            - Returns launch for a pass, refuse for a refusal and unfinished when the trial gave no verdict or passed its limit.
            - Stores nothing when it gave none, and counts it for the launches that waited.
            - The trial is a task of its own, so a kernel stop cancels it: the launch that asked is then cancelled too, with nothing stored and the lock freed.
            - A passed version whose reported model was missing or differed earns one low-priority card.
            - After a verdict the interrupt probe runs as a task of its own under the same lock, and the trial's row stays open until it ends.
            - A pass starts the lift of every vetting hold on the engine as a task of its own; a refusal lifts none.
            - A stored verdict writes `vetting.verdict` and `vetting.tools` to the kernel's log once; a trial with no verdict writes `vetting.unfinished`.
            - A refused version earns one high-priority card, and a passed version one low-priority card for each finding, at the trial and never at a start.

        Raises:
            - RuntimeError when no `run_trial` was given
            - ValueError or OSError when the file cannot be written; it is left as it is
            - asyncio.CancelledError when a kernel stop cancels the trial
        """
        if self.run_trial is None: raise RuntimeError( "a version needs a vetting trial and this host was given none" )
        key  = vetting.read_program_key( engine )
        task = asyncio.ensure_future( self.run_trial( engine, version, key, model ) )
        self.trial_tasks.add( task )
        task.add_done_callback( self.trial_tasks.discard )
        try:
            done, _ = await asyncio.wait( { task }, timeout=self.trial_limit_seconds )
        except asyncio.CancelledError:
            task.cancel()
            raise
        if not done:
            task.cancel()
            await asyncio.gather( task, return_exceptions=True )          # the trial closes its row as it ends
            outcome = vetting.TrialOutcome( None, "time_limit" )
        elif task.cancelled(): raise asyncio.CancelledError()
        else: outcome = task.result()
        if outcome.verdict is None:
            self.unfinished_runs[ engine ] = ( self.unfinished_runs.get( engine, ( 0, "" ) )[ 0 ] + 1, outcome.cause )
            self.tell_unfinished( engine, version, outcome.cause, forced, outcome.detail )
            return vetting.VettingAnswer( vetting.UNFINISHED, outcome.cause, version )
        pending  = self.trials.take_probe( engine )
        stored   = self.read_vetted_data( tell=False )
        previous = None if stored is None else vetting.find_previous_interrupt( stored, engine, self.get_zone() )     # before this verdict replaces the entry
        try:
            vetting.record_verdict( self.get_vetted_path(), engine, version, outcome.verdict, outcome.cause, outcome.detail, self.clock.time(), self.get_zone(),
                                    outcome.run_directory, vetting.read_program_key( engine ) or {}, outcome.tools, outcome.asked_model, outcome.reported_model, outcome.protocol_interrupt )
        except BaseException:
            await self.trials.discard( pending )
            raise
        self.tell_verdict( engine, version, outcome )
        if pending is not None and forced: await self.run_probe( engine, version, pending, previous, held=True )
        elif pending is not None: self.start_probe( engine, version, pending, previous )
        if outcome.verdict == vetting.PASSED: self.start_lift( engine )
        return vetting.VettingAnswer( vetting.LAUNCH if outcome.verdict == vetting.PASSED else vetting.REFUSE, outcome.cause, version )

    def describe_engines( self ):
        """
        List the vetted-versions file entry by entry, for `GET /engines`.

        Ensures:
            - Returns one dict for each version of each engine, in the order of the file's sorted engines then versions.
            - Each holds `engine`, `version`, every stored field of the entry, `verdict` (the word `none` for an entry with no verdict) and `running`.
            - `running` is True while the engine's lock is held or the last trial's probe has not run, so one signal says the whole run is finished.

        Raises:
            - KernelError `state_conflict` when the file cannot be read
        """
        data = self.read_vetted_data( tell=False )
        if data is None: raise KernelError( "state_conflict", f"The record of vetted engine versions cannot be read: {self.get_vetted_path()}." )
        entries = []
        for engine in sorted( data ):
            lock    = self.engine_locks.get( engine )
            running = ( lock is not None and lock.locked() ) or engine in self.trials.waiting
            for version in sorted( data[ engine ] ):
                entry = data[ engine ][ version ]
                entries.append( { **entry, "engine": engine, "version": version, "verdict": entry.get( "verdict" ) if vetting.is_judged( entry ) else "none", "running": running } )
        return entries

    def start_forced_vetting( self, engine, model=None ):
        """
        Claim a forced trial of an engine's installed version and start it as a task.

        Requires:
            - engine is an engine the host knows; the policy may be either word

        Ensures:
            - Returns at once; the run is a task a kernel stop cancels.
            - A run asked for while another of the engine runs waits on the engine's lock and then runs.
            - A model that names none takes the operator's manifest model, checked here, before anything starts.

        Raises:
            - KernelError `invalid_value` when no model is given and the operator's manifest is missing
            - RuntimeError when no `run_trial` was given
        """
        if self.run_trial is None: raise RuntimeError( "a forced run needs a vetting trial and this host was given none" )
        model = self.trials.read_model( model )
        task  = asyncio.ensure_future( self.run_forced_vetting( engine, model ) )
        self.trial_tasks.add( task )
        task.add_done_callback( self.trial_tasks.discard )

    async def run_forced_vetting( self, engine, model ):
        """
        Run one forced trial of the installed version, bypassing the cache, and store its verdict.

        Ensures:
            - Holds the engine's lock for the trial and the probe, so a second forced run waits for both.
            - An engine not installed, or whose `--version` prints nothing, ends as `vetting.unfinished` with its card and stores nothing.
            - The verdict replaces the stored one, a refusal a pass as well as a pass a refusal, and a running engine is never stopped.
            - A fault of the run is one line on standard error.

        Raises:
            - asyncio.CancelledError when a kernel stop cancels the run
        """
        try:
            async with self.engine_locks.setdefault( engine, asyncio.Lock() ):
                version = await self.read_version( engine )
                if not version: self.tell_unfinished( engine, None, vetting.NO_VERSION, True )
                else:           await self.run_one_trial( engine, version, model, forced=True )
        except asyncio.CancelledError:
            raise
        except Exception as error:
            print( f"uhw-kernel: the forced vetting of {engine} failed: {type( error ).__name__}: {error}", file=sys.stderr )

    def tell_unfinished( self, engine, version, cause, forced, detail="" ):
        """
        Write `vetting.unfinished` for a trial with no verdict.

        A forced run is also told to the operator.

        Ensures:
            - One record of the engine, the version (None when there is none) and the cause.
            - The card carries the sentence that ended the trial, `detail`, after the cause's word when there is one.
            - A forced run earns one high-priority card; a launch's trial is told through its persona's line, not here.

        Raises:
            - nothing
        """
        self.write_kernel_record( "vetting.unfinished", { "engine": engine, "version": version, "cause": cause } )
        if forced: self.post_card( build_human_card( ALERT, build_vetting_unfinished_card_body( engine, version, cause, detail ) ), persona_id=None, level=ALERT, word="vetting" )

    def tell_verdict( self, engine, version, outcome ):
        """
        Write the records of a stored verdict and post its cards.

        Ensures:
            - One `vetting.verdict` and one `vetting.tools` record, each with the engine and the version.
            - A refusal posts one high-priority card with the cause's own wording; a pass posts one low-priority card for each finding (the model, the tools that did not arrive, the tools nobody granted).

        Raises:
            - nothing
        """
        self.write_kernel_record( "vetting.verdict", { "engine": engine, "version": version, "verdict": outcome.verdict, "cause": outcome.cause, "run_directory": outcome.run_directory } )
        self.write_kernel_record( "vetting.tools", { "engine": engine, "engine_version": version, "verdict": outcome.verdict, **{ name: outcome.tools.get( name, [] ) for name in vetting.TOOLS_FIELDS } } )
        if outcome.verdict == vetting.REFUSED:
            self.post_card( build_human_card( ALERT, build_vetting_refused_card_body( engine, version, outcome.detail ) ), persona_id=None, level=ALERT, word="vetting" )
            return
        notes = [ outcome.model_note ] if outcome.model_note else []
        for note in notes + vetting_trial.build_tool_notes( engine, version, outcome.tools ):
            self.post_card( build_human_card( INFO, note ), persona_id=None, level=INFO, word="vetting" )

    def start_lift( self, engine ):
        """
        Start the lift of the engine's vetting holds as a task of its own.

        Ensures:
            - The lift is a task, not a call: it takes other personas' wake locks, which the launch that ran the trial must not wait for while it holds the engine's lock.
            - A kernel stop cancels it with the trials.

        Raises:
            - nothing
        """
        task = asyncio.ensure_future( self.lift_vetting_holds( engine ) )
        self.trial_tasks.add( task )
        task.add_done_callback( self.trial_tasks.discard )

    async def lift_vetting_holds( self, engine ):
        """
        Lift both vetting words from every live persona of an engine whose version passed.

        Each persona is lifted under its own wake lock, one at a time, as `return_held_persona` lifts one.
        The session in place when the lock is taken is the one lifted.
        Its launch runs the ordinary check again, and a stored pass starts no second trial.

        Requires:
            - a version of `engine` has just passed, by a launch or a forced run

        Ensures:
            - A persona held for `engine_vetting_failed` or `engine_vetting_unfinished` loses the word, and starts its engine for the message it kept unless another cause holds it.
            - A persona with no session, a closed or stopping one, or one of another engine is left alone, so a dismissal or a stop that came first lifts nothing.
            - A refusal stored since the verdict is found by the launch's check, which holds the persona again and starts no engine.
            - Returns how many personas were lifted.

        Raises:
            - nothing; one persona's fault is one line on standard error and the pass goes on
        """
        lifted = 0
        for persona_id, found in list( self.sessions.items() ):
            if found.identity.engine != engine or not found.launch_blocked & vetting.VETTING_CAUSES: continue
            try:
                async with self.get_wake_lock( persona_id ):
                    session = self.sessions.get( persona_id )
                    if session is None or session.stopping or session.state == SessionState.closed: continue
                    words = [ word for word in sorted( vetting.VETTING_CAUSES ) if await session.allow_launch( word ) ]
                    if not words: continue
                    lifted += 1
                    await self.record_process( persona_id, session )
            except Exception as error:
                print( f"uhw-kernel: persona {persona_id} was not lifted from its vetting hold: {type( error ).__name__}: {error}", file=sys.stderr )
        return lifted

    def start_probe( self, engine, version, pending, previous=None ):
        """
        Start the interrupt probe of a version that has its verdict, as a task of its own.

        Ensures:
            - The task waits for the engine's lock, which the launch that ran the trial still holds, so the probe runs under the same lock.
            - A second forced run of the engine waits behind the probe.

        Raises:
            - nothing
        """
        task = asyncio.ensure_future( self.run_probe( engine, version, pending, previous ) )
        self.trial_tasks.add( task )
        task.add_done_callback( self.trial_tasks.discard )

    async def run_probe( self, engine, version, pending, previous=None, held=False ):
        """
        Run the probe under the engine's lock, store its answer, and close the trial's row.

        Requires:
            - previous is the answer of the engine's latest judged entry, read before the trial's verdict replaced the entry (`vetting.find_previous_interrupt`)
            - held is True when the caller already holds the engine's lock, as a forced run does

        Ensures:
            - The answer is stored on the version's entry as `protocol_interrupt` and never changes the verdict.
            - An answer writes one `vetting.capability` record, and a notice card (low priority) when `build_capability_notice` gives one.
            - A probe past `probe_limit_seconds` stores and writes nothing.
            - The lock is released and the row closed whatever happens, a cancellation included.

        Raises:
            - asyncio.CancelledError when a kernel stop cancels the probe
        """
        try:
            if held: await self.probe_and_store( engine, version, pending, previous )
            else:
                async with self.engine_locks.setdefault( engine, asyncio.Lock() ):
                    await self.probe_and_store( engine, version, pending, previous )
        finally:
            await self.trials.close_finished( pending.persona_id )

    async def probe_and_store( self, engine, version, pending, previous ):
        """
        Run the probe, store its answer on the entry and tell it.

        Requires:
            - the engine's lock is held

        Ensures:
            - Nothing is stored or written when the probe gave no answer.

        Raises:
            - ValueError or OSError when the file cannot be written
        """
        answer = await self.trials.probe( pending, self.probe_limit_seconds )
        if answer is None: return
        vetting.change_entry( self.get_vetted_path(), engine, version, lambda entry: vetting.is_judged( entry ) and not entry.update( protocol_interrupt=answer ) )
        self.write_kernel_record( "vetting.capability", { "engine": engine, "engine_version": version, "capability": "protocol_interrupt", "answer": answer, "previous": previous } )
        notice = build_capability_notice( engine, version, previous, answer )
        if notice is not None: self.post_card( build_human_card( INFO, notice ), persona_id=None, level=INFO, word="vetting" )

    async def cancel_trials( self ):
        """
        Cancel every running trial and probe and wait until each has closed its row.

        Ensures:
            - Nothing is stored for a trial that was cancelled, and its engine lock is free.
            - A probe still waiting for its trial's launch to end is discarded and its row closed.

        Raises:
            - nothing
        """
        tasks = list( self.trial_tasks )
        for task in tasks: task.cancel()
        if tasks: await asyncio.gather( *tasks, return_exceptions=True )
        for engine in list( self.trials.waiting ): await self.trials.discard( self.trials.take_probe( engine ) )

    def release_waiting_respin( self, persona_id ):
        """
        Start the re-spin that waited for the persona's turn to end.

        Requires:
            - the persona's session has just gone idle

        Ensures:
            - when a re-spin waits, it is removed from the waiting list and `begin_respin` is scheduled on a background task with the persona's queued messages carried over; returns True
            - otherwise returns False and changes nothing

        Raises:
            - nothing
        """
        trigger = self.respin_waiting.pop( persona_id, None )
        if trigger is None: return False
        model = self.respin_models.pop( persona_id, None )
        task  = asyncio.ensure_future( self.begin_respin( self.registry.get_row( persona_id ), trigger, carry_queue=True, model=model ) )
        self.tasks.add( task )
        task.add_done_callback( self.tasks.discard )
        return True

    def request_automatic_respin( self, persona_id, trigger ):
        """
        Take a re-spin the kernel wants by itself, at most once an hour for a persona.

        Requires:
            - the persona has a registry row

        Ensures:
            - returns True and schedules `begin_respin`, which waits for the turn's end, unless one ran by itself within
              `AUTOMATIC_RESPIN_SECONDS`, one is asking, one waits for the turn's end, or the persona is a vetting trial;
              then returns False

        Raises:
            - nothing
        """
        now = self.clock.time()
        if persona_id in self.respinning or persona_id in self.respin_waiting or self.registry.get_row( persona_id ).trial: return False
        if now - self.automatic_respins.get( persona_id, float( "-inf" ) ) < AUTOMATIC_RESPIN_SECONDS: return False
        self.automatic_respins[ persona_id ] = now
        task = asyncio.ensure_future( self.begin_respin( self.registry.get_row( persona_id ), trigger, wait_for_turn_end=True ) )
        self.tasks.add( task )
        task.add_done_callback( self.tasks.discard )
        return True

    def end_handshake( self, persona_id, cause ):
        """
        End a persona's wait for its memento.

        Requires:
            - cause is `NOW`, `DISMISSAL` or `KERNEL_STOP`

        Ensures:
            - returns True when a handshake was waiting, which now goes on as `cause` says; else False

        Raises:
            - nothing
        """
        handshake = self.handshakes.get( persona_id )
        if handshake is None: return False
        handshake.ended_by = handshake.ended_by or cause
        handshake.session.end_ask()
        return True

    def cancel_handshakes( self ):
        """
        End every wait for a memento, as a kernel stop must.

        Ensures:
            - no re-spin that was asking goes on; its row stays `respinning` for the next start to settle
            - no re-spin starts afterwards: `begin_respin` returns at once

        Raises:
            - nothing
        """
        self.respins_closed = True
        for persona_id in list( self.handshakes ): self.end_handshake( persona_id, KERNEL_STOP )

    def build_memento_request( self, row, request_id, attempt ):
        """
        Build the block that asks a persona for its memento before a re-spin.

        Requires:
            - row is the persona's row; attempt is 1 or 2

        Ensures:
            - returns a `[kernel HH:MM:SS respin]` block naming the request, the attempt and the full command

        Raises:
            - nothing
        """
        tool     = os.path.join( self.home, CHECKOUT_FOLDER, MEMENTO_SCRIPT )
        sentence = RESPIN_REQUEST.format( request_id=request_id, attempt=attempt, tool=tool, persona=get_name_of( row, self.read_settings() ) )
        return build_kernel_block( get_now( self.get_zone(), self.clock.time() ), RESPIN_KIND, sentence + " " + RECORD_EXISTS_ADVICE )

    async def wait_for_turn( self, session, seconds=None ):
        """
        Wait for the session to say its turn is over.

        Requires:
            - `session.ask_ended` is an event

        Ensures:
            - returns True when it was set, False when `seconds` passed first

        Raises:
            - nothing
        """
        try: await asyncio.wait_for( session.ask_ended.wait(), seconds )
        except asyncio.TimeoutError: return False
        return True

    def keep_queue( self, persona_id, held, kept, handed ):
        """
        Keep what a persona had queued when a re-spin's launch failed, for its next launch.

        Requires:
            - held is the old session or None; kept is what was taken from it; handed is True once the new session has it

        Ensures:
            - `kept_queues` holds the messages no engine has been given, for `build_session` to queue

        Raises:
            - nothing
        """
        current = self.sessions.get( persona_id )
        queued  = [] if current is None or current is held else list( current.collaborators.inbox.queue )
        if not handed: queued = kept + queued
        source = held if current is None or not handed else current
        if queued: self.kept_queues[ persona_id ] = ( queued, source and source.crash_block_id, dict( source.carried_texts ) if source else {} )

    def is_asked_for_memento( self, row, session, now ):
        """
        Say whether a re-spin asks for the memento first: the one place that decides it.

        Requires:
            - row is the persona's row; session is its session or None; now is True for an operator's `--now`

        Ensures:
            - True for a running engine that is not held, unless `now`, the persona is a vetting trial, or its contract
              number is below the minimum

        Raises:
            - nothing
        """
        if now or row.trial or session is None or is_below_contract( row ): return False
        return session.process is not None and not session.exited and session.hold_cause is None

    async def ask_for_memento( self, row, session, trigger ):
        """
        Ask a running persona for its memento, twice at most.

        Requires:
            - `session` has a running engine and the persona no other handshake

        Ensures:
            - the row reads `respinning` and every message queues until the caller ends the session's `handshake`
            - once no turn runs, each ask writes the request alone, then `respin.requested` with `request_id`, `attempt` and `trigger`
            - each ask waits `kernel respin timeout seconds`; an ask that runs to it gets no second one, after one last look
            - `--now` ends the wait after one look for a record newer than the request
            - returns the `Handshake`: `record` is the new record and its bytes, or None, `reason` why there is none, `ended_by` what cut it short

        Raises:
            - nothing beyond what writing a record raises
        """
        handshake                     = self.handshakes[ row.persona_id ] = Handshake( session )
        session.is_asking_for_memento = True
        self.registry.update_row( row.persona_id, { "state": "respinning" } )
        request_id, began = uuid.uuid4().hex[ :8 ], None
        try:
            if session.state in TURN_RUNNING_STATES:                # a message got a turn in before this re-spin ran
                session.ask_ended = asyncio.Event()
                await self.wait_for_turn( session )
            for attempt in ( 1, 2 ):
                if session.is_waiting_after_error(): await asyncio.wait( [ session.error_wait_task ] )      # nothing is written in that wait
                if handshake.ended_by or session.process is None or session.exited: break
                session.ask_ended = asyncio.Event()
                if began is None: began, handshake.began = self.clock.time(), time.monotonic()
                if not await session.write_request( self.build_memento_request( row, request_id, attempt ) ): break
                self.write_persona_record( row.persona_id, "respin.requested", { "trigger": trigger, "request_id": request_id, "attempt": attempt } )
                ended = await self.wait_for_turn( session, self.state.values[ RESPIN_TIMEOUT_SETTING ] )
                if handshake.ended_by: break
                handshake.record = self.find_new_record( row, began )
                if handshake.record is not None: break
                if not ended:
                    handshake.reason = TIMEOUT
                    break
            if handshake.ended_by == NOW:                           # one look for what was written since the request
                handshake.record = None if began is None else self.find_new_record( row, began )
                handshake.reason = NOW
        finally:
            self.handshakes.pop( row.persona_id, None )
        return handshake

    def find_new_record( self, row, began ):
        """
        Return ( record, its bytes ) of the record a persona wrote since it was asked, or None.

        Requires:
            - row carries the persona's worktree; began is epoch seconds of the first ask

        Ensures:
            - looks in the worktree's root slot alone, for a record stamped with this persona's id and modified strictly after `began`
            - no seed and no slug; no link is followed; of several, the newest

        Raises:
            - nothing
        """
        records = [ ( parse_memento_record( path, data, modified_at, ROOT ), data )
                    for path, data, modified_at in list_memento_files( row.workspace, NAME_FORMS[ ROOT ] ) if modified_at > began ]
        records = [ found for found in records if found[ 0 ] is not None and found[ 0 ].persona_id == row.persona_id ]
        return max( records, key=lambda found: found[ 0 ].modified_at, default=None )

    def keep_new_record( self, row, handshake ):
        """
        Record the memento a re-spin got and copy it into the kernel's mirror.

        Requires:
            - `handshake.record` is the record found

        Ensures:
            - writes `respin.rehydrated` with `record_path`, `record_sha256` and `wait_seconds`
            - the mirror holds the record as `<slug>-<persona id>.md` with its time; a copy that fails is written as
              `respin.mirror_failed` and told by a card, and the re-spin goes on
            - a pipe or a hard link the copy replaced is written as `respin.mirror_replaced`, with no card

        Raises:
            - nothing beyond what writing a record raises
        """
        record, data = handshake.record
        self.write_persona_record( row.persona_id, "respin.rehydrated", {
            "record_path": record.path, "record_sha256": hashlib.sha256( data ).hexdigest(), "wait_seconds": handshake.get_wait_seconds() } )
        folder = self.find_repository_mirror_path( self.find_main_checkout_of( row ) )
        name   = f"{build_memento_slug( row.voice_persona, row.role )}-{row.persona_id}.md"
        try:
            planted = write_mirror_record( folder, name, data, record.modified_at )
            if planted is not None:
                self.write_persona_record( row.persona_id, "respin.mirror_replaced", { "path": os.path.join( folder, name ), "found": planted } )
        except OSError as error:
            reason = error.strerror or type( error ).__name__
            self.write_persona_record( row.persona_id, "respin.mirror_failed", { "path": os.path.join( folder, name ), "reason": reason } )
            text = MIRROR_FAILED.format( name=get_name_of( row, self.read_settings() ), reason=reason )
            self.post_card( build_human_card( ALERT, text ), persona_id=row.persona_id, level=ALERT, word="respin" )

    def tell_cold_respin( self, row, reason, wait_seconds ):
        """
        Record and tell a re-spin that goes on without a new memento.

        Ensures:
            - writes `respin.without_memento` with `reason` and `wait_seconds` and posts the card

        Raises:
            - nothing beyond what writing a record raises
        """
        self.write_persona_record( row.persona_id, "respin.without_memento", { "reason": reason, "wait_seconds": wait_seconds } )
        text = WITHOUT_MEMENTO.format( name=get_name_of( row, self.read_settings() ) )
        self.post_card( build_human_card( ALERT, text ), persona_id=row.persona_id, level=ALERT, word="respin" )

    async def begin_respin( self, row, trigger, wait_for_turn_end=False, carry_queue=False, now=False, model=None ):
        """
        Stop the current persona session, clear its conversation, and start a fresh session.

        This is the one shared re-spin function: the operator's command, a waiting re-spin at its turn's end, and the tool gate's re-spin call it.

        Requires:
            - `row` is a registry row; `trigger` names the cause; `now` is True for an operator's `--now`, which asks for nothing and ends a wait.
            - `model` is None to keep the persona's model, or a non-blank name an operator asked for.
            - `wait_for_turn_end` is True for a re-spin that must not cut a running turn; `carry_queue` is True only when a waiting re-spin fires at the turn's end.

        Ensures:
            - With `wait_for_turn_end` and a busy session, nothing is written or stopped: the re-spin waits, with no limit, and `release_waiting_respin` starts it when the turn ends.
            - A busy session met without `wait_for_turn_end` is cut: one `turn.cut` record by `operator_respin` holds the turn's messages, then the session stops.
            - A persona with a running engine is first asked for its memento (`ask_for_memento`), unless `now`, held, or a vetting trial.
            - Otherwise `respin.requested` is written with `trigger` once.
            - If the row is `closed` or `dismissing` under the wake lock, respin defers and returns.
            - A persona held on its allowance or its sign-in is not re-spun: `session.resume_deferred` says `respin_while_held`,
              and the re-spin waits, with its model, for the end of a later turn.
            - Otherwise the session stops, conversation state clears, and a new session starts.
            - `model` is written to the manifest, the row and the cache just before that stop, and by no deferred re-spin; a re-spin that
              waits for the turn's end keeps it, and a later operator's request replaces it.
            - The crash guard forgets the persona and the row's `crash_looping` and `crash_count` are cleared; the messages a crash
              loop or a refused or silent launch held, and with `carry_queue` the messages queued when the turn ended, are handed to the new session and written as its first turn.
            - On failure, `session.resume_deferred` is written. Before the old engine was stopped, that engine goes on and is
              given what queued; after it, the session is removed, the row returns to `idle`, and what was queued is kept for
              the next launch.
            - A re-spin asked for while one runs for the persona is dropped, and `session.resume_deferred` says `respin_running`.

        Raises:
            - nothing
        """
        if self.respins_closed: return                          # a turn that ends during a stop's drain starts no re-spin
        if row.persona_id in self.respinning:                   # one at a time, whatever the trigger
            if not ( now and self.end_handshake( row.persona_id, NOW ) ):
                self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "respin_running", "error": None } )
            return
        waiting_session = self.sessions.get( row.persona_id )
        if wait_for_turn_end and waiting_session is not None and waiting_session.state == SessionState.busy:
            self.respin_waiting[ row.persona_id ] = trigger
            if model is not None:       self.respin_models[ row.persona_id ] = model
            elif trigger == "operator": self.respin_models.pop( row.persona_id, None )
            return
        self.respin_waiting.pop( row.persona_id, None )
        self.respin_models.pop( row.persona_id, None )
        asking, handshake  = waiting_session, None
        held, kept, handed = None, [], False
        self.respinning.add( row.persona_id )
        try:
            if self.is_asked_for_memento( row, asking, now ):
                handshake = await self.ask_for_memento( row, asking, trigger )
                if handshake.ended_by in ( DISMISSAL, KERNEL_STOP ): return
                carry_queue = True
            else:
                self.write_persona_record( row.persona_id, "respin.requested", { "trigger": trigger } )
            outdated    = is_below_contract( self.registry.get_row( row.persona_id ) )
            cold        = outdated or ( handshake is not None and handshake.record is None )
            carry_queue = carry_queue or outdated
            if handshake is not None and handshake.record is not None: self.keep_new_record( row, handshake )
            async with self.get_wake_lock( row.persona_id ):                            # no message builds a second session while this one is replaced
                row = self.registry.get_row( row.persona_id )                           # read again under the lock: a dismissal queued ahead of it wins
                if row.state in ( "closed", "dismissing" ):
                    self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "respin_after_dismissal", "error": None } )
                    return
                held = self.sessions.get( row.persona_id )
                if row.state in BLOCKED_STATES.values() or ( held is not None and held.hold_cause is not None ):   # no engine is launched into a hold
                    self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "respin_while_held", "error": None } )
                    self.keep_respin_waiting( row.persona_id, trigger, model )
                    if handshake is not None:                           # the row stops reading `respinning`
                        asking.is_asking_for_memento = False
                        self.registry.update_row( row.persona_id, { "state": BLOCKED_STATES.get( asking.hold_cause, asking.state.value ) } )
                    return
                if cold:                                                                # told only once nothing can defer it
                    asked = handshake is not None
                    self.tell_cold_respin( row, handshake.reason if asked else OLD_CONTRACT, handshake.get_wait_seconds() if asked else 0.0 )
                if model is not None: self.write_persona_model( row.persona_id, model )   # a failed write leaves the old engine to go on
                if held is not None: await held.record_turn_cut( "operator_respin" )   # writes only when the session is busy: the one record of a cut turn
                kept = list( held.collaborators.inbox.queue ) if held is not None and ( carry_queue or held.launch_blocked & KEPT_CAUSES ) else []   # a crash loop (row 167, ruling 1) and a refused or silent launch keep them
                kept = [ message for message in kept if message.notification_id != self.first_turn_blocks.get( row.persona_id ) ]   # the old conversation's block is not carried
                await self.stop_session( row, "respin" )
                self.clear_crash_loop( row.persona_id )                                 # a re-spin resets the guard and clears the flag (detail 6)
                self.registry.update_row( row.persona_id, { "conversation_id": None, "process_id": None, "pressure": None, "state": "respinning", "resume_reason": None } )
                row      = self.registry.get_row( row.persona_id )
                answered = handshake is not None and handshake.record is not None
                self.owe_first_turn( row.persona_id, takes_memento=not cold, takes_seed=not answered )
                session = await self.wake_session( row )
                self.resume_catch_up( row.persona_id )                                  # a sessionless persona respun: its skipped catch-up runs now
                await session.start()
                if kept:
                    session.collaborators.inbox.requeue( kept )
                    session.crash_block_id = held.crash_block_id
                    session.carried_texts.update( held.carried_texts )
                handed = True
                await self.write_first_turn( session )   # with what is carried behind it, unless refused again
                await self.record_process( row.persona_id, session )
                self.registry.update_row( row.persona_id, { "state": session.state.value } )
        except Exception as error:                                      # a row never stays `respinning`: it waits idle for its next message, which wakes it
            if asking is not None: asking.is_asking_for_memento = False
            kept_engine = asking is not None and self.sessions.get( row.persona_id ) is asking and not asking.stopping and not asking.exited
            if kept_engine:                                             # it failed before the old engine was stopped: that one goes on
                self.registry.update_row( row.persona_id, { "state": asking.state.value } )
            else:
                self.keep_queue( row.persona_id, held, kept, handed )
                self.sessions.pop( row.persona_id, None )
                self.registry.update_row( row.persona_id, { "state": "idle", "process_id": None } )
            self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "respin_failed", "error": f"{type( error ).__name__}: {error}" } )
            if kept_engine: await asking.write_next_turn()              # what queued during the ask
        finally:
            self.respinning.discard( row.persona_id )

    def keep_respin_waiting( self, persona_id, trigger, model ):
        """
        Keep a re-spin that met a hold, so that a later turn's end runs it.

        Requires:
            - trigger and model are the deferred request's; model may be None.

        Ensures:
            - the re-spin waits with its trigger and model; a request that arrived since keeps its own trigger,
              and an operator's request since then keeps its own model or none.

        Raises:
            - nothing
        """
        later = self.respin_waiting.setdefault( persona_id, trigger )
        if model is not None and ( later == trigger or later != "operator" ): self.respin_models.setdefault( persona_id, model )

    def write_persona_model( self, persona_id, model ):
        """
        Change a persona's model everywhere the next launch reads it.

        Requires:
            - persona_id has a rendered manifest; model is a non-blank string

        Ensures:
            - the manifest file is written first, then the row and the cached manifest

        Raises:
            - OSError or ManifestError when the manifest cannot be read or written; the row and the cache are then unchanged
        """
        directory = self.get_persona_directory( persona_id )
        manifest  = self.manifests.get( persona_id )
        if manifest is None: manifest = load_manifest( os.path.join( directory, "manifest.yaml" ), rendered=True )
        manifest = apply_overrides( manifest, { "model": model } )
        write_rendered_manifest( directory, manifest )
        self.registry.update_row( persona_id, { "model": model } )
        self.manifests[ persona_id ] = manifest

    def read_settings_stamp( self ):
        """
        Give a value that changes when the kernel's settings file does.

        Ensures:
            - returns the configuration in force, or the broken key when the file is refused

        Raises:
            - nothing
        """
        try:    return self.state.admission_reader.get_current()
        except ConfigurationError as error: return error.key

    async def adopt( self, row, descriptors ):
        """
        Adopt a running persona engine into a new session using systemd descriptors.

        Requires:
            - descriptors maps `persona-<id>-in`, `-out`, and `-err` to the pipe ends systemd handed back

        Ensures:
            - on success, a new session takes over the engine (`session.reattached` follows) and True is returned
            - on fault, the row is left to resume lazily (`process_id: None`, `resume_reason: kernel_restart`) and False is returned

        Raises:
            - nothing
        """
        names = build_descriptor_names( row.persona_id )
        try:
            if any( name not in descriptors for name in names ): raise KeyError( "a descriptor name is missing" )
            session = await self.wake_session( row )                                  # before the descriptors are wrapped: a fault here must not close them
            process, buffered = await build_adopted_process( row.process_id, dict( zip( ( "in", "out", "err" ), ( descriptors[ name ] for name in names ) ) ) )
            await session.adopt( process, row.state if row.state in ( "idle", "busy" ) else "idle", buffered, row.boxed )
            self.begin_adopted_kill_watch( row, process )
            self.start_socket( row )
            return True
        except ( KeyError, OSError, ValueError, ManifestError ) as error:
            self.write_kernel_record( "session.resume_deferred", { "persona_id": row.persona_id, "reason": "adopt_failed", "error": str( error ) } )
            self.registry.update_row( row.persona_id, { "process_id": None, "resume_reason": "kernel_restart" } )
            self.sessions.pop( row.persona_id, None )
            return False


def is_below_contract( row ):
    """
    Say whether a persona's contract number is too low for the gate to let it do anything.

    Requires:
        - row is the persona's row

    Ensures:
        - True for no number or one below `API_MINIMUM`, except a vetting trial's

    Raises:
        - nothing
    """
    return not row.trial and match_contract( None, row, API_MINIMUM ) is not None      # the gate's own test; it reads no call


class Handshake:
    """What one re-spin's wait for a memento came to."""

    def __init__( self, session ):
        """
        Requires:
            - session is the session being asked

        Ensures:
            - no record yet, the reason `no_record`, nothing having ended the wait

        Raises:
            - nothing
        """
        self.session  = session
        self.record   = None
        self.reason   = NO_RECORD
        self.ended_by = None
        self.began    = None        # monotonic seconds of the first ask

    def get_wait_seconds( self ):
        """
        Ensures:
            - the seconds since the first ask, 0 when none was made

        Raises:
            - nothing
        """
        return 0 if self.began is None else round( time.monotonic() - self.began, 2 )


class _Clock:
    """
    Wall clock adapter that also provides monotonic time for a session.

    The time module provides both time() and monotonic(). A bare clock object with only time() uses this wrapper to supply monotonic().
    """

    def __init__( self, clock ):
        """
        Wrap a clock object that provides only time().

        Requires:
            - clock has a time() method

        Ensures:
            - self.clock is the given clock

        Raises:
            - nothing
        """
        self.clock = clock

    def time( self ):
        """
        Return the wrapped clock's wall-clock time.

        Requires:
            - nothing

        Ensures:
            - returns self.clock.time()

        Raises:
            - nothing
        """
        return self.clock.time()

    def monotonic( self ):
        """
        Return the time module's monotonic time, which the wrapped clock lacks.

        Requires:
            - nothing

        Ensures:
            - returns time.monotonic()

        Raises:
            - nothing
        """
        return time.monotonic()
