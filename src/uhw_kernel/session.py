"""
Manage one persona's engine process, frame pump, message queue, and state table.

One `Session` spawns the engine and decides the launch outcome once (started, refused, silent, or waiting). It pumps frames and stderr through the session log and queues messages arriving during a turn. Queued messages are written as one envelope when the turn finishes. The session handles signal interrupts, conversation respawns, held or quiet turn watches, and context pressure measurement. At each result, it shapes the reply with `parse_pyramid` and `finalize_pyramid`, logs `voice.result`, posts via `post_reply`, and logs `voice.posted`. Configuration arrives in `SessionSettings` and dependencies in `SessionCollaborators`. This module imports nothing from Lupin and reads no settings files.
"""
import asyncio
import json
import os
import signal
import sys
import uuid
from dataclasses import dataclass

from uhw_kernel import vetting
from uhw_kernel import deferred_wake, interrupt_exit, kernel_clock, launch_mode, launch_outcome, manager_advice, notifications, pyramid, quota_turn, reported_model
from uhw_kernel.config.configuration_tables import get_context_window
from uhw_kernel.context_window_lookup import ( MODEL_UNREPORTED, WINDOW_UNKNOWN, build_unknown_pressure,
                                              should_narrate_unknown_window )
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.events import InboundMessage, SessionState
from uhw_kernel.inbox import NO_TOOL, build_block, format_clock, get_sender_of
from uhw_kernel.launch import HOOK_CHECK_FAILED, SETTINGS_UNREADABLE, LaunchRefused, build_format_rules_version, compute_launch_digest
from uhw_kernel.persona_name import get_display_name
from uhw_kernel.quota_keeper import BLOCKED_STATES, LOGIN_HOLD
from uhw_kernel.turn_end import mark_idle_card_due
from uhw_kernel.lifecycle import build_crash_block, build_kernel_block, decide_stop_outcome, discard_partial_line
from uhw_kernel.redaction import redact

LINE_LIMIT          = 2 ** 24      # tool-output frames blow past asyncio's 64 KiB default line limit; spec: 16 MiB
STOP_TERM_SECONDS   = 10           # `persona stop`: close stdin, SIGTERM after this long, SIGKILL after STOP_KILL_SECONDS more
STOP_KILL_SECONDS   = 5
TICK_SECONDS        = 0.5          # how often the watch looks at a busy turn
STDERR_KEPT_LINES   = 200
MEMENTO_REQUEST     = "Your engine compacted its context. At your next safe checkpoint, write your memento (memento_io.py write --slot io)."

TURN_RUNNING_STATES   = ( SessionState.busy, SessionState.awaiting_human, SessionState.interrupting, SessionState.respawning )
DISPOSITION_WRITTEN   = "written"      # the message went to the engine as a turn
DISPOSITION_QUEUED    = "queued"       # it waits for the result, the respawn or the launch
DISPOSITION_DEFERRED  = "deferred"     # the launch is held (refused, silent or crash-looping): the message is kept until every cause is lifted
CRASH_LOOPING         = "crash_looping"   # the held launch's cause while the row's `crash_looping` flag is set (Kernel-7 plan, H2)
DISPOSITION_DUPLICATE = "duplicate"   # the inbox has seen this notification: it is dropped and `inbox.duplicate` written

COMPARE_KEPT_SECONDS  = 900     # how long a held launch found unchanged is not built again (detail 402)
RETRIED_BY_COMPARE    = { launch_outcome.REFUSED, launch_outcome.SILENT }
VERSION_UNREAD        = "no engine version was read"
POSTED_RESULTS        = ( "success", "error" )   # an `interrupted` result is the kernel's own signal and is not posted


def find_exit_signal( exit_code, boxed ):
    """
    Find the signal that ended an engine process, from its exit status.

    A boxed process is bubblewrap, which exits 128 plus the number when a signal ends the engine inside it.

    Requires:
        - exit_code is a process's exit status or None; boxed says whether its launch was boxed

    Ensures:
        - a negative exit_code gives its positive number
        - for a boxed launch, 128 plus the number of a signal in `signal.Signals` gives that number
        - anything else gives None

    Raises:
        - nothing
    """
    if exit_code is None:  return None
    if exit_code < 0:      return -exit_code
    if boxed and exit_code - 128 in { int( number ) for number in signal.Signals }: return exit_code - 128
    return None


@dataclass
class SessionIdentity:
    """
    Identity of the persona this session serves.

    `manager_advice.advise_manager` reads `persona_id` and `manager_id`. The `name` property computes the persona's display name on demand from `voice_persona`, `role`, and the settings returned by `read_settings()`.
    """
    persona_id         : str
    role               : str
    manager_id         : str | None          # None for a persona with no manager
    engine             : str                 # agy | jetski
    model_requested    : str                 # the manifest's `model:` line as spelled
    workspace          : str | None            = None
    is_new             : bool                  = False # a new persona whose first launch this is (a refusal then closes it)
    on_resume_mismatch : str                   = "close"       # close | continue (the manifest's word)
    conversation_id    : str | None            = None  # the conversation to resume, None for a fresh one
    environment        : dict | None           = None  # added to the engine's environment
    engine_version     : str | None            = None
    planning_is_prompting_commit : str | None  = None
    mandates_sha256    : str | None            = None
    voice_persona      : str | None            = None  # the registry row's name field, in key form; None gives the role
    read_settings      : object                = None  # () -> the settings in force (lupin's pairs), or None for none
    resume_reason      : str | None            = None  # the row's `resume_reason` when the session is built: kernel_restart | crash | hibernation | None

    @property
    def name( self ):
        """
        Return the persona's display name for a line written now.

        Ensures:
            - Returns the display name resolved via `persona_name.get_display_name`.

        Raises:
            - nothing
        """
        return get_display_name( self.voice_persona, self.role, self.read_settings() if self.read_settings is not None else None )


@dataclass( frozen=True )
class PressureSettings:
    """
    Context-exhaustion pressure settings for a session.

    Every value comes from the kernel's settings and the persona's manifest.
    """
    context_windows         : dict          # context_window_lookup.build_table()
    class_boundary_tokens   : int           # `kernel context pressure class boundary tokens`
    notice_ratio            : dict          # { "1m": float, "200k": float }
    respin_ratio            : dict          # { "1m": float, "200k": float }
    compaction_drop_fraction: float         # `kernel context pressure compaction drop fraction`
    action                  : str           # the manifest's `pressure.action`: respin | advise
    respin_ratio_override   : float | None  # the manifest's `pressure.respin_ratio`, or None
    compaction_action       : str           # the manifest's `pressure.compaction_action`: none | interrupt


@dataclass( frozen=True )
class VoiceOutSettings:
    """
    The three `pyramid.finalize_pyramid` arguments resolved at kernel start.
    """
    lupin_root                 : str | None    # `LUPIN_ROOT`, under which `io/tmp` and `io/write-ups` hold the documents
    documents_enabled          : bool          # what `kernel voice out documents` resolved to at the start
    spill_threshold_characters : int           # `kernel voice out abstract spill characters`


VOICE_OUT_DOCUMENTS_OFF = VoiceOutSettings( None, False, 1 )      # no document is written and nothing spills


@dataclass( frozen=True )
class SessionSettings:
    """
    Configuration values the session reads from kernel settings and the manifest.

    `voice_out` and `turn_end` have defaults: `None` means voice output, or the turn-end policy, is off.
    """
    held_turn_seconds       : int           # `kernel watch held turn seconds`
    held_turn_action        : str           # the manifest's `watch.held_turn_action`: advise | interrupt
    interrupt_exit_seconds  : int           # `kernel interrupt exit seconds`
    launch_opening_seconds  : int           # `kernel launch opening seconds`
    stderr_lines_per_minute : int           # `kernel log stderr lines per minute`
    pressure                : PressureSettings
    voice_out               : VoiceOutSettings | None = None
    turn_end                : object = None           # turn_end_cycle.TurnEndSettings, or None where the policy is not connected
    engine_update_policy    : str = "trust"            # `kernel engine update policy`: `vet` judges each launch's program file, `trust` runs no check


@dataclass
class SessionCollaborators:
    """
    External dependencies and callbacks injected into a session.

    - log: SessionLog-like object with append(kind, data, turn_id=None, durable=False) returning an awaitable.
    - clock: object providing time() and monotonic().
    - inbox: persona inbox.Inbox providing the queue, ledger, and envelope grammar.
    - build_launch: (conversation_id) -> launch.Launch with engine_argv, scoped command when memory-capped, and environment.
    - zone: application ZoneInfo used for every clock the session writes or passes to builders.
    - write_block: (manager_id, block, wakes) queuing a non-urgent block in a manager's inbox.
    - post_card: (card, *, persona_id, level, word) posting a card via card_poster.CardPoster. Keywords populate advice.undelivered if delivery fails.
    - write_record: (name, fields) writing one record to the kernel log (advice.undelivered).
    - write_row: (fields) updating the persona's registry row. post_alert: (text) alerting on a resume mismatch.
    - get_rider: optional () -> dict | None returning the next envelope rider (prepend, append, rider_version).
    - read_persona_setting: optional ( key, default ) -> value, the persona's setting in force now: the operator's override,
      else the manifest's value, else `default`. Without it the value the session was built with stands.
    - send_receipt: optional (messages) callable or coroutine sending a receipt after ledger and log sync.
    - acknowledge_broadcast: optional async (message) from frame_delivery.build_broadcast_acknowledger, awaited for each broadcast after ledger and log sync. None writes none.
    - request_respin: optional (persona_id, trigger) -> bool initiating the re-spin; False when the kernel declines.
    - read_engine_version: optional async () -> str | None reading the engine binary's version at each launch; None or a failed read keeps the identity's version.
    - turn_ended: optional (persona_id) -> bool called when a turn has ended and the session is idle; True when a re-spin that waited for the turn's end takes the persona now, so no queued turn is written.
    - queue_owed_first_turn: optional () from the host, putting a first-turn block still owed to this conversation at the head of the queue.
    - note_written: optional (messages) called once a turn's messages have reached the engine.
    - note_turn_cut, note_turn_ended: optional (); a cut is an urgent message or a crash, an end is a result or another interrupt.
    - read_kills_at_engine_end: optional (process) called at engine exit to read its scope memory.events once and report new kills.
    - is_kill_told: optional (process) -> bool reporting whether a launch's memory kill was already reported.
    - post_reply: optional async (message, abstract, broadcast_only=False) -> (status, reply) from notifications.build_reply_poster. None posts nothing and writes no voice.posted.
    - record_crash: optional (now) -> bool handing one crash in a turn to the crash guard; True when it fired. None counts nothing.
    - release_descriptors: optional () sending `FDSTOREREMOVE=1` for the engine's three pipe names at a crash, before any relaunch pushes new ones (row 284, question 4). None removes nothing.
    - check_shim: optional async () raising RuntimeError, with the cause named, when the shim file is absent, unreadable or fails its self-test; awaited at each launch after the launch is built. None checks nothing.
    - check_vetting: optional async ( version ) -> vetting.VettingAnswer, awaited at the top of each launch under `vet`, before the box or the hook is looked at. None checks nothing.
    - wake_lock: optional () -> asyncio.Lock, the host's wake lock for this persona; a respawn under `vet` holds it around its launch. None takes none.
    - free_scope: optional async () freeing the persona's scope name immediately before each launch (row 264). None frees nothing.
    - turn_end_judge: optional turn_end_cycle.TurnEndJudge, asked when a turn ends with an empty queue and at each recheck while idle. None judges nothing.
    - has_open_ticket: optional () -> bool, True while the persona has an open ticket, and the held-turn watch then stays silent. None answers no.
    - quota_keeper: optional quota_keeper.QuotaKeeper. None classes no error and gates no turn.
    - send_poke: optional async (message) -> bool from the host, delivering a poke as any message is delivered, False when it was dropped.
      None hands it to the session's own `deliver`.
    - write_queued: optional async () from the host, writing what is queued under the persona's wake lock and recording the
      engine it launched. None writes through the session's own `write_queued`.
    - save_frame: optional ( line ) taking each full frame as the engine wrote it, bytes with the newline, before the log cuts it down. None saves none.
    """
    log                      : object
    clock                    : object
    inbox                    : object
    build_launch             : object
    zone                     : object
    write_block              : object
    post_card                : object
    write_record             : object
    write_row                : object
    post_alert               : object
    get_rider                : object = None
    read_persona_setting     : object = None
    send_receipt             : object = None
    request_respin           : object = None
    read_engine_version      : object = None
    turn_ended               : object = None
    read_kills_at_engine_end : object = None
    queue_owed_first_turn    : object = None
    note_written             : object = None
    note_turn_cut            : object = None
    note_turn_ended          : object = None
    is_kill_told             : object = None
    post_reply               : object = None
    record_crash             : object = None
    release_descriptors      : object = None
    free_scope               : object = None
    check_shim               : object = None
    read_settings_stamp      : object = None     # a value that changes when the kernel's settings do
    acknowledge_broadcast    : object = None
    check_vetting            : object = None
    wake_lock                : object = None
    turn_end_judge           : object = None
    has_open_ticket          : object = None
    quota_keeper             : object = None
    send_poke                : object = None
    write_queued             : object = None
    save_frame               : object = None


def compute_occupancy( usage ):
    """
    Return the prompt token count for a single model call.

    Requires:
        - `usage` is the usage dictionary from a completed `agent_response` step (Jetski family).
        - `usage` contains an `input_tokens` key.

    Ensures:
        - Returns `input_tokens + cache_read_tokens` for that call, never a cumulative total.
        - Treats a missing `cache_read_tokens` key as zero.

    Raises:
        - KeyError when `input_tokens` is missing from `usage`.
    """
    return usage[ "input_tokens" ] + usage.get( "cache_read_tokens", 0 )


def select_pressure_lines( ceiling_tokens, settings ):
    """
    Return the notice and respin ratios for a window ceiling.

    Requires:
        - ceiling_tokens is a positive integer; settings is the PressureSettings

    Ensures:
        - Returns a `(notice_ratio, respin_ratio)` tuple for the window size class.
        - Uses size class `"1m"` when `ceiling_tokens` meets or exceeds `settings.class_boundary_tokens`, otherwise `"200k"`.
        - Prefers `settings.respin_ratio_override` when set, otherwise `settings.respin_ratio` for that class.

    Raises:
        - nothing
    """
    size_class = "1m" if ceiling_tokens >= settings.class_boundary_tokens else "200k"
    respin     = settings.respin_ratio_override if settings.respin_ratio_override else settings.respin_ratio[ size_class ]
    return settings.notice_ratio[ size_class ], respin


class Session:
    """One persona's engine process; see the module's docstring."""

    def __init__( self, identity, settings, collaborators, turn_count=0, tick_seconds=TICK_SECONDS,
                  stop_term_seconds=STOP_TERM_SECONDS, stop_kill_seconds=STOP_KILL_SECONDS ):
        """
        Initialise an idle session with its identity, settings and collaborators.

        The timing parameters default to the fixed values (0.5, 10, 5) and are exposed so tests can shorten them.

        Requires:
            - identity is a SessionIdentity.
            - settings is a SessionSettings.
            - collaborators is a SessionCollaborators.
            - turn_count is the persona's turn counter from the registry row.

        Ensures:
            - The session starts in SessionState.idle with no running process.
            - Launch state is reset and reading begins a new launch.

        Raises:
            - nothing
        """
        self.identity              = identity
        self.settings              = settings
        self.collaborators         = collaborators
        self.tick_seconds          = tick_seconds
        self.stop_term_seconds     = stop_term_seconds
        self.stop_kill_seconds     = stop_kill_seconds
        self.state                 = SessionState.idle
        self.turn_id               = turn_count
        self.in_flight             = []                # the messages of the turn written and not yet answered
        self.interrupt_noticed     = False             # the turn written opens with the interrupt notice
        self.process               = None
        self.conversation_id       = identity.conversation_id
        self.is_asking_for_memento = False             # a re-spin's memento is being asked for: everything else queues
        self.ask_ended             = None              # the event the host waits on while `handshake` is True
        self.launch_blocked        = set()             # the held launch's causes (REFUSED, SILENT, CRASH_LOOPING, quota, login, engine_vetting_failed, engine_vetting_unfinished); the engine starts only when empty
        self.crash_block_id        = None              # the queued crash block's identifier until a turn delivers it (H1)
        self.held_engine_version   = None            # with a refused or silent hold: the engine's version at that launch (AO1)
        self.held_launch_digest    = None            # and the digest of that launch as it was built; both in memory only
        self.held_conversation     = None            # and the conversation it was built for, so a compare builds like for like
        self.unchanged_at          = None            # ( time, settings stamp ) of the last compare that found nothing changed (AO2)
        self.compare_fault         = None            # the cause last written for a compare that could not be made
        self.resume_reason         = identity.resume_reason   # written as `session.resumed` at the next resumed opening frame, then None (G3)
        self.stopping              = False
        self.stopped_in_turn       = False                                     # the last stop cut a turn: row 291, the mark of a cut turn
        self.respawn_attempts      = 0
        self.launched_at           = None
        self.signal_at             = None
        self.interrupted_tool      = None
        self.tasks                 = []
        self.monitor_task          = None
        self.interrupt_task        = None
        self.hold_cause            = None              # `quota` or `login` while the persona is held
        self.saw_error_step        = False             # the turn's own steps held an error
        self.ended_in_error        = False             # the newest turn's result was an error
        self.carried_texts         = {}                # a kernel block's id -> the stopped messages' text it repeats
        self.restored_text         = None              # the stopped message's text the row holds after a restart
        self.deferred_reason       = None              # why the newest turn was not written: `reserve`, `exhausted` or `login_lapsed`
        self.error_wait_task       = None              # nothing is written to the engine while it runs
        self.held_end_task         = None
        self.ending_held           = False             # the kernel is ending the engine of a held persona
        self.reading               = reported_model.begin_launch()
        self.unmeasured_noted      = False
        self.reset_launch_state()

    # ------------------------------------------------------------------ small helpers

    def reset_launch_state( self ):
        """
        Ensures:
            - everything that belongs to one launch is cleared.

        Raises:
            - nothing
        """
        self.saw_opening_frame   = False
        self.launch_outcome      = launch_outcome.WAITING
        self.permission_sentence = None
        self.refusal_sentence    = None          # the sentence of the last refused launch, for a vetting trial's card and row
        self.exited              = False
        self.exit_code           = None
        self.boxed               = False              # whether this launch's process is the box's (bubblewrap)
        self.exit_event          = asyncio.Event()
        self.launch_signal       = asyncio.Event()
        self.standard_error      = []
        self.result_error        = None
        self.result_text         = None
        self.open_calls          = {}
        self.last_frame_at       = None
        self.turn_started_at     = None
        self.quiet_advised       = False
        self.held_advised        = set()
        self.usage_arrived       = False
        self.last_result_frame   = False
        self.crossed             = set()
        self.turn_ridden         = None                # whether the newest turn written here carried a rider
        self.last_occupancy      = None
        self.window_noted        = False
        self.mismatch_close      = False
        self.stderr_window_start = None
        self.stderr_in_window    = 0
        self.stderr_dropped      = 0
        self.reading             = reported_model.begin_launch()
        self.pumps               = []

    async def record( self, kind, data, durable=False ):
        """
        Hand one record to the session log and await it.

        Requires:
            - kind is a record kind; data is a dictionary; durable says whether to wait for the disk

        Ensures:
            - one record is handed to the session log and awaited.

        Raises:
            - nothing
        """
        await self.collaborators.log.append( kind, data, turn_id=self.turn_id if self.turn_id else None, durable=durable )

    async def set_state( self, new_state, reason ):
        """
        Requires:
            - new_state is a SessionState; reason is a short string

        Ensures:
            - `session.state { from, to, reason }` is written and the state changed.
            - During a re-spin's handshake the row's state is left as it is: it reads `respinning`.
            - During it, a state in which no turn runs wakes the wait: every end of a turn passes here.

        Raises:
            - nothing
        """
        if new_state == self.state: return
        old, self.state = self.state, new_state
        await self.record( "session.state", { "from": old.value, "to": new_state.value, "reason": reason } )
        if not self.is_asking_for_memento: await self.write_row( { "state": new_state.value } )
        elif new_state not in TURN_RUNNING_STATES: self.end_ask()

    def get_now( self ):
        """
        Ensures:
            - the present time as an aware datetime in the application's zone.

        Raises:
            - nothing
        """
        return kernel_clock.get_now( self.collaborators.zone, self.collaborators.clock.time() )

    def get_clock_words( self ):
        """
        Ensures:
            - the `HH:MM:SS` of a manager's block head.

        Raises:
            - nothing
        """
        return format_clock( self.collaborators.clock.time(), self.collaborators.zone, False )

    def get_setting_in_force( self, key, default ):
        """
        Return one of the persona's settings as it stands at this use.

        Ensures:
            - returns what `read_persona_setting` answers, or `default` when the session has no such collaborator

        Raises:
            - nothing
        """
        if self.collaborators.read_persona_setting is None: return default
        return self.collaborators.read_persona_setting( key, default )

    def advise( self, advice ):
        """
        Send advice to the manager and human through the session's writers.

        Requires:
            - advice is the manager advice built by `manager_advice`

        Ensures:
            - The manager receives a non-urgent block through the session's block writer.
            - The human receives a card through the session's card writer.

        Raises:
            - nothing
        """
        return manager_advice.advise_manager( self.identity, advice.level, advice.word, advice.body, hhmmss=self.get_clock_words(),
                                              write_block=self.collaborators.write_block, post_card=self.collaborators.post_card,
                                              write_record=self.collaborators.write_record )

    def build_kernel_message( self, text ):
        """
        Build a non-urgent kernel inbound message for this persona.

        Requires:
            - `text` is a finished block from `lifecycle.build_kernel_block`, returned as it stands by the inbox.

        Ensures:
            - returns a non-urgent `kernel` `InboundMessage` for this persona.

        Raises:
            - nothing
        """
        return InboundMessage( self.identity.persona_id, f"kernel-{uuid.uuid4().hex[ :8 ]}", "kernel", None, text, False, self.collaborators.clock.time() )

    def requeue_crash_block( self, block, carried=None ):
        """
        Put a crash block at the head of the inbox and remember its identifier.

        Requires:
            - block is a finished crash block from `lifecycle.build_crash_block`.
            - carried is the text of the messages the block repeats, or None

        Ensures:
            - one `kernel` message carrying the block is at the head of the queue.
            - `crash_block_id` names that message, so the turn that delivers it clears the row's `interrupted_block`.

        Raises:
            - nothing
        """
        message             = self.build_kernel_message( block )
        self.crash_block_id = message.notification_id
        self.carried_texts[ message.notification_id ] = carried
        self.collaborators.inbox.requeue( [ message ] )

    def describe_open_call( self ):
        """
        Return a summary of the oldest open tool call, or None if none is open.

        Age is computed at read time from the monotonic clock. The registry is not written per tool event.

        Ensures:
            - returns a dict with call_id, tool, and age_seconds when a call is open
            - returns None when no tool call is open

        Raises:
            - nothing
        """
        if not self.open_calls: return None
        call_id, ( tool, opened ) = next( iter( self.open_calls.items() ) )
        return { "call_id": call_id, "tool": tool, "age_seconds": int( self.collaborators.clock.monotonic() - opened ) }

    def has_open_call( self ):
        """
        Ensures:
            - True while a tool call is open.

        Raises:
            - nothing
        """
        return len( self.open_calls ) > 0

    # ------------------------------------------------------------------ launch

    async def start( self ):
        """
        Start the turn watch and launch the engine.

        Ensures:
            - the turn watch task is running
            - the engine is launched and returns a started, refused, or silent outcome

        Raises:
            - RuntimeError when the binary is a snap binary
        """
        self.monitor_task = asyncio.create_task( self.watch_turn() )
        return await self.launch( "start" )

    async def launch( self, reason ):
        """
        Spawn the session process and return its launch outcome.

        Requires:
            - No process is running and launch is not blocked.

        Ensures:
            - A shim that is absent, unreadable or fails its self-test refuses the launch, through `collaborators.check_shim`, before any process starts.
            - A box that cannot be built, a boxed hook check that fails, or settings that cannot be read give `refuse_before_spawn`'s outcome.
            - `session.spawned.argv` and the row's `boxed` are this launch's.
            - The persona's scope name is freed first, through `collaborators.free_scope`, when one is given.
            - The process runs in its own process group and `session.spawned` is recorded with the engine version read for this launch.
            - A launch whose version read returns nothing records the version the session was built with.
            - Launch outcome is decided once by `launch_outcome.decide_launch_outcome`.
            - A started launch leaves the state idle, or closed on a resume mismatch.
            - A refused or silent launch ends the process and blocks further launches.
            - A failed launch writes either `session.launch_refused` or `session.launch_silent` and notifies the manager.
            - Returns the launch outcome.

        Raises:
            - nothing
        """
        engine_version = self.identity.engine_version
        if self.is_vetting():
            engine_version, answer = await self.ask_vetting( engine_version )
            if answer.answer != vetting.LAUNCH: return await self.settle_vetting( answer, reason )
        self.built_conversation = self.conversation_id             # a refused engine may leave another id behind
        try:
            launch = self.collaborators.build_launch( self.conversation_id )
            if self.collaborators.check_shim is not None: await self.check_hook( launch )     # absent, unreadable or failing: the launch is refused with the cause named
        except LaunchRefused as refusal:
            return await self.refuse_before_spawn( refusal, reason )
        command = launch.command
        adapter.refuse_snap_binary( launch.engine_argv[ 0 ] )                      # the engine, not `systemd-run` when the scope wraps it
        self.reset_launch_state()
        self.built_launch = launch
        environment = { **os.environ, "NO_COLOR": "1", **launch.environment, **( self.identity.environment or {} ) }
        if self.collaborators.free_scope is not None: await self.collaborators.free_scope()       # immediately before `systemd-run` (row 264, ruling 4)
        if not self.is_vetting() and self.collaborators.read_engine_version is not None: engine_version = await self.collaborators.read_engine_version() or engine_version   # each launch reads again: the binary updates itself
        self.process = await asyncio.create_subprocess_exec( *command, cwd=self.identity.workspace, stdin=asyncio.subprocess.PIPE,
                                                             stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                                                             start_new_session=True, limit=LINE_LIMIT, env=environment )
        self.launched_at = self.collaborators.clock.monotonic()
        self.boxed       = launch.boxed
        await self.write_row( { "boxed": launch.boxed } )
        self.identity.planning_is_prompting_commit, self.identity.mandates_sha256 = launch.planning_is_prompting_commit, launch.mandates_sha256
        if launch.planning_is_prompting_commit is not None:
            await self.write_row( { "planning_is_prompting_commit": launch.planning_is_prompting_commit, "mandates_sha256": launch.mandates_sha256 } )
        await self.record( "session.spawned", { "argv"                      : command, "environment_keys": sorted( environment ), "workspace": self.identity.workspace,
                                                 "conversation_id_requested": self.conversation_id, "planning_is_prompting_commit": self.identity.planning_is_prompting_commit,
                                                 "mandates_sha256"          : self.identity.mandates_sha256, "engine_version": engine_version,
                                                 "model_requested"          : self.identity.model_requested }, durable=True )
        self.pumps = [ asyncio.create_task( self.pump_standard_output( self.process ) ),
                       asyncio.create_task( self.pump_standard_error( self.process ) ) ]
        self.tasks.append( asyncio.create_task( self.watch_process( self.process, self.pumps ) ) )
        outcome = await self.await_launch_outcome()
        self.launch_outcome = outcome
        self.built_engine_version = engine_version
        if outcome == launch_outcome.STARTED:
            await self.set_state( SessionState.idle, "launch started" )
            if self.mismatch_close:
                await self.end_process_group( signal.SIGKILL )
                await self.set_state( SessionState.closed, "resume mismatch" )
                return outcome
            await self.write_row( { "spawn": { "status": "spawned" } } )
            return outcome
        return await self.decide_failed_launch( outcome )

    def is_vetting( self ):
        """
        Say whether this launch is judged by vetting.

        Ensures:
            - True when the policy is `vet` and the session was given a `check_vetting`; the trial's own session is given none.

        Raises:
            - nothing
        """
        return self.settings.engine_update_policy == "vet" and self.collaborators.check_vetting is not None

    async def ask_vetting( self, engine_version ):
        """
        Read the launch's version and ask `check_vetting`, ahead of the box and the hook.

        Ensures:
            - Returns ( the version read, a `VettingAnswer` ), the version the session was built with when no reader is given.
            - A reader that returns nothing is a trial that could not finish for want of a version, and `check_vetting` is not asked.

        Raises:
            - nothing
        """
        reader = self.collaborators.read_engine_version
        if reader is not None:
            engine_version = await reader()
            if not engine_version: return ( self.identity.engine_version, vetting.VettingAnswer( vetting.UNFINISHED, vetting.NO_VERSION ) )
        return ( engine_version, await self.collaborators.check_vetting( engine_version ) )

    async def settle_vetting( self, answer, reason ):
        """
        Close a new persona or hold an existing one on a refusal or an unfinished trial.

        Requires:
            - answer is a `VettingAnswer` that is not `launch`; reason is the launch's (`start`, `message`, `respawn`)

        Ensures:
            - A new persona is closed through `refuse_before_spawn`, with `engine_vetting_failed` for a refusal and the word of `vetting.find_spawn_reason` for an unfinished trial.
            - Any other persona is held through `hold_for_vetting`.
            - Returns the refused outcome.

        Raises:
            - nothing
        """
        refused  = answer.answer == vetting.REFUSE
        engine   = self.identity.engine
        subject  = f"{engine} {answer.version}" if answer.version else engine
        sentence = f"{subject} did not pass vetting: {answer.cause}" if refused else f"the vetting of {subject} could not finish: {answer.cause}"
        if self.identity.is_new and reason == "start":
            word = vetting.ENGINE_VETTING_FAILED if refused else vetting.find_spawn_reason( answer.cause )
            advice = None if refused else manager_advice.build_vetting_unfinished_advice( self.identity.name, engine, answer.version )
            return await self.refuse_before_spawn( LaunchRefused( word, sentence ), reason, advice )
        return await self.hold_for_vetting( answer, sentence )

    async def hold_for_vetting( self, answer, sentence ):
        """
        Hold an existing persona's launch on its engine's vetting, its message kept.

        Ensures:
            - The cause `engine_vetting_failed` or `engine_vetting_unfinished` joins `launch_blocked`, beside any other.
            - `session.launch_refused` and `session.resume_deferred` carry the word, and the manager gets one deferral line.
            - Returns the refused outcome.

        Raises:
            - nothing
        """
        refused = answer.answer == vetting.REFUSE
        word    = vetting.ENGINE_VETTING_FAILED if refused else vetting.ENGINE_VETTING_UNFINISHED
        await self.record( launch_outcome.LAUNCH_REFUSED, { "exit_code": None, "error": sentence, "model_requested": self.identity.model_requested }, durable=True )
        advice = deferred_wake.build_deferral_advice( self.identity.name, word, engine=self.identity.engine, version=answer.version )
        await self.hold_launch( word, word, advice )
        return launch_outcome.REFUSED

    async def try_vetting_again( self ):
        """
        Ask the vetting check again at a message to a persona held for vetting, under either word.

        Requires:
            - the persona holds `engine_vetting_failed` or `engine_vetting_unfinished`, has no process, and the policy is `vet`

        Ensures:
            - A version that passes (a changed file, or a pass since) removes both vetting words; any other cause still holds the launch.
            - A stored refusal replaces the unfinished word with `engine_vetting_failed` and the manager is told once; a refusal already held is told again to no one, and no second trial runs.
            - A trial that could not finish leaves the hold as it is, and tells no one again.
            - A changed file with no verdict for its version runs one trial through the check.

        Raises:
            - nothing
        """
        _, answer = await self.ask_vetting( self.identity.engine_version )
        if answer.answer == vetting.LAUNCH:
            self.launch_blocked -= vetting.VETTING_CAUSES
        elif answer.answer == vetting.REFUSE and vetting.ENGINE_VETTING_FAILED not in self.launch_blocked:
            self.launch_blocked.discard( vetting.ENGINE_VETTING_UNFINISHED )
            await self.hold_for_vetting( answer, f"{self.identity.engine} {answer.version} did not pass vetting: {answer.cause}" )

    def is_launch_deferred( self ):
        """
        Say whether the next message will leave this persona's launch held.

        Ensures:
            - True for a refused or silent hold whose kept compare found nothing changed, since the message builds no launch.
            - False for such a hold with no kept compare: the next message compares, and may launch.
            - True for a vetting hold only when no vetting check is asked again at a message.
            - False otherwise; quota, sign-in and a crash loop are on the row and answered from it.

        Raises:
            - nothing
        """
        if self.launch_blocked & vetting.VETTING_CAUSES and not self.is_vetting(): return True
        return bool( self.launch_blocked & RETRIED_BY_COMPARE ) and self.is_compare_kept()

    def read_stamp( self ):
        """
        Ensures:
            - returns the settings stamp, or None when no reader is given
        """
        reader = self.collaborators.read_settings_stamp
        return None if reader is None else reader()

    def is_compare_kept( self ):
        """
        Say whether the last unchanged compare still stands.

        Ensures:
            - True inside `COMPARE_KEPT_SECONDS` of it and while the settings stamp is the same.
        """
        if self.unchanged_at is None: return False
        when, stamp = self.unchanged_at
        return self.collaborators.clock.monotonic() - when < COMPARE_KEPT_SECONDS and stamp == self.read_stamp()

    async def try_launch_again( self ):
        """
        Build a refused or silent persona's launch again, and lift the hold when it differs.

        Requires:
            - the persona is held for `refused` or `silent` and nothing else, and has no process

        Ensures:
            - A kept unchanged result does nothing.
            - The launch is built as a launch is, files written, and the engine's version read; no engine is started here.
            - A different version or digest removes the hold, so the delivery that asked launches once.
            - No difference keeps the hold and the result; so does a compare that cannot be made, where the launch cannot be built
              or the version reads nothing, with a record naming the cause only when it differs from the last one written.

        Raises:
            - nothing
        """
        if self.is_compare_kept(): return
        self.unchanged_at      = ( self.collaborators.clock.monotonic(), self.read_stamp() )
        fault, version, digest = None, self.identity.engine_version, None
        try:
            if self.collaborators.read_engine_version is not None: version = await self.collaborators.read_engine_version()
            if self.collaborators.read_engine_version is not None and not version: fault = VERSION_UNREAD
            else: digest = compute_launch_digest( self.collaborators.build_launch( self.held_conversation ) )
        except Exception as error:                                     # a message is never lost to a compare
            fault = f"{type( error ).__name__}: {error}"
        if fault is not None:
            if fault != self.compare_fault:
                self.compare_fault = fault
                await self.record( "session.resume_deferred", { "reason": "compare_failed", "error": fault }, durable=True )
            return
        self.compare_fault = None
        if ( version, digest ) == ( self.held_engine_version, self.held_launch_digest ): return
        self.launch_blocked -= RETRIED_BY_COMPARE
        self.held_engine_version, self.held_launch_digest, self.unchanged_at = None, None, None

    async def hold_launch( self, cause, reason_word, deferral_advice ):
        """
        End a launch with no process and hold it: the tail every held launch shares.

        Requires:
            - cause is the word added to `launch_blocked`; reason_word is what `session.resume_deferred` carries.

        Ensures:
            - The session has no process, `cause` is held, one deferral line goes to the manager and the state is idle.

        Raises:
            - nothing
        """
        self.process = None
        self.launch_blocked.add( cause )
        self.unchanged_at = None                                  # the next message compares
        await self.record( "session.resume_deferred", { "reason": reason_word }, durable=True )
        self.advise( deferral_advice )
        await self.set_state( SessionState.idle, f"launch {cause}" )

    async def check_hook( self, launch ):
        """
        Run the hook's check for one launch, through the box when the launch is boxed.

        Ensures:
            - a bare launch calls `check_shim()` and lets its refusal pass as it is
            - a boxed launch calls `check_shim( launch.box )`

        Raises:
            - LaunchRefused (`hook_check_failed`) when a boxed launch's check refuses
            - whatever `check_shim` raises for a bare launch
        """
        if not launch.boxed: return await self.collaborators.check_shim()
        try: await self.collaborators.check_shim( launch.box )
        except RuntimeError as error: raise LaunchRefused( HOOK_CHECK_FAILED, error ) from None

    async def refuse_before_spawn( self, refusal, reason, advice=None ):
        """
        Record a launch refused before any process started; the persona may try again.

        Requires:
            - refusal is the LaunchRefused; reason is the launch's (`start`, `message`, `respawn`)
            - advice, when given, is the line a new persona's manager is told in place of the engine's wording

        Ensures:
            - `session.launch_refused` carries the refusal's sentence, and the manager is told once
            - a new persona refused with `engine_vetting_failed` is told `build_vetting_refused_advice`; every other word is told the engine's wording
            - the spawn of a new persona fails: its row's spawn says failed with the word, and the session is closed
            - any other session is left idle with no process and no launch held, and `session.resume_deferred` carries the word
            - returns the refused outcome

        Raises:
            - nothing
        """
        name = self.identity.name
        self.refusal_sentence = refusal.sentence
        await self.record( launch_outcome.LAUNCH_REFUSED, { "exit_code": None, "error": refusal.sentence, "model_requested": self.identity.model_requested }, durable=True )
        self.process = None
        if self.identity.is_new and reason == "start":
            if advice is None: advice = manager_advice.build_vetting_refused_advice( name ) if refusal.reason_word == vetting.ENGINE_VETTING_FAILED else manager_advice.build_refused_launch_advice( name, refusal.sentence )
            self.advise( advice )
            worded   = refusal.reason_word == SETTINGS_UNREADABLE            # `configuration`, a word of the closed set; the sentence is its detail
            spawn    = { "status": "failed", "reason": refusal.reason_word, **( { "detail": refusal.sentence } if worded else {} ) }
            await self.write_row( { "spawn": spawn } )
            await self.set_state( SessionState.closed, f"launch {refusal.reason_word}" )
            return launch_outcome.REFUSED
        if refusal.reason_word == SETTINGS_UNREADABLE and refusal.key:
            self.advise( deferred_wake.build_deferral_advice( name, refusal.reason_word, key=refusal.key ) )
        elif refusal.reason_word == SETTINGS_UNREADABLE:                 # the project file or the pinned checkout: no settings key is at fault
            self.advise( deferred_wake.build_project_deferral_advice( name, refusal.sentence ) )
        else:
            self.advise( manager_advice.build_refused_launch_advice( name, refusal.sentence ) )
        await self.record( "session.resume_deferred", { "reason": refusal.reason_word, **( { "key": refusal.key } if refusal.key else {} ) }, durable=True )
        await self.set_state( SessionState.idle, f"launch {refusal.reason_word}" )
        return launch_outcome.REFUSED

    async def await_launch_outcome( self ):
        """
        Wait for and return the first decided launch outcome.

        Ensures:
            - returns started, refused, or silent once the outcome is no longer waiting
            - returns refused when the process exits without an opening frame or permission is refused
            - returns silent when the launch opening clock expires

        Raises:
            - nothing
        """
        limit = self.settings.launch_opening_seconds
        while True:
            elapsed = self.collaborators.clock.monotonic() - self.launched_at
            outcome = launch_outcome.decide_launch_outcome( self.saw_opening_frame, self.exited, elapsed, limit )
            if self.permission_sentence is not None and not self.saw_opening_frame: outcome = launch_outcome.REFUSED
            if launch_outcome.is_decided( outcome ): return outcome
            try:    await asyncio.wait_for( self.launch_signal.wait(), timeout=max( 0.0, limit - elapsed ) )
            except asyncio.TimeoutError: pass
            self.launch_signal.clear()

    async def decide_failed_launch( self, outcome ):
        """
        Record a failed launch, end the process, and update session state.

        Requires:
            - outcome is a launch outcome other than started

        Ensures:
            - Kills the process group and clears `self.process`.
            - Writes one durable launch-failure record and sends one advice line to the manager.
            - A launch refused because the engine does not have the stored conversation is a resume mismatch instead: after
              `session.launch_refused` it is reported (`report_resume_mismatch`, `got` None), with no advice line, no deferral and no
              held launch. Under `close` the session is closed; under `continue` one launch with no conversation named follows.
            - Returns the launch outcome: `outcome`, or that of the `continue` launch.
            - Does not count the failure as a crash.
            - Closes a new session after writing a failed spawn row.
            - Sets an existing session to idle, records deferral, and blocks launch until `allow_launch()`.

        Raises:
            - nothing
        """
        name   = self.identity.name
        reason = launch_outcome.get_reason( outcome )
        if outcome == launch_outcome.REFUSED:
            exit_code = None if self.permission_sentence is not None else self.exit_code
            sentence  = self.permission_sentence if self.permission_sentence is not None else launch_outcome.read_engine_sentence( self.result_error, self.standard_error )
            self.refusal_sentence = sentence
            await self.end_process_group( signal.SIGKILL )
            await self.record( launch_outcome.LAUNCH_REFUSED, { "exit_code": exit_code, "error": sentence, "model_requested": self.identity.model_requested }, durable=True )
            requested = self.conversation_id
            if self.permission_sentence is None and adapter.is_conversation_not_found( requested, self.result_error, self.standard_error ):
                await self.report_resume_mismatch( requested, None )
                self.process = None
                if self.mismatch_close:
                    await self.set_state( SessionState.closed, "resume mismatch" )
                    return outcome
                self.conversation_id = None
                await self.write_row( { "conversation_id": None } )                    # never asked for again, were the next launch to end early
                return await self.launch( "start" )
            new_advice      = manager_advice.build_refused_launch_advice( name, sentence )
            deferral_advice = deferred_wake.build_deferral_advice( name, reason, engine_sentence=sentence )
        else:
            await self.end_process_group( signal.SIGKILL )
            seconds = self.settings.launch_opening_seconds
            await self.record( launch_outcome.LAUNCH_SILENT, { "waited_seconds": seconds, "model_requested": self.identity.model_requested }, durable=True )
            new_advice      = manager_advice.build_silent_launch_advice( name, seconds )
            deferral_advice = deferred_wake.build_deferral_advice( name, reason, opening_seconds=seconds )
        if self.identity.is_new:
            self.process = None
            self.advise( new_advice )
            await self.write_row( { "spawn": { "status": "failed", "reason": reason } } )
            await self.set_state( SessionState.closed, f"launch {outcome}" )
            return outcome
        self.held_engine_version, self.held_launch_digest = self.built_engine_version, compute_launch_digest( self.built_launch )
        self.compare_fault                                = None                                  # a new hold: its first fault is new
        self.held_conversation                            = self.built_conversation
        await self.hold_launch( outcome, reason, deferral_advice )
        return outcome

    async def write_row( self, fields ):
        """
        Requires:
            - fields is a dictionary of row fields

        Ensures:
            - the registry row is updated through the writer the session was handed.

        Raises:
            - nothing
        """
        result = self.collaborators.write_row( fields )
        if asyncio.iscoroutine( result ): await result

    async def allow_launch( self, cause ):
        """
        Lift one cause of the held launch; start the engine when none is left and a message waits.

        Requires:
            - cause is one of the seven: `launch_outcome.REFUSED`, `launch_outcome.SILENT`, `CRASH_LOOPING`, `quota`, `login`, `engine_vetting_failed` or `engine_vetting_unfinished`.

        Ensures:
            - Removes `cause` from the held causes when it is held.
            - Starts the engine for the queued message when no cause is left and no process is running.
            - Starts no engine and writes no record when `cause` is not held, or when another cause is still held.
            - Returns True when `cause` was lifted and False otherwise.

        Raises:
            - nothing
        """
        if cause not in self.launch_blocked: return False
        self.launch_blocked.discard( cause )
        if cause in ( launch_outcome.REFUSED, launch_outcome.SILENT ): self.held_engine_version, self.held_launch_digest = None, None
        if self.launch_blocked: return True                                     # another cause still holds the launch
        if self.collaborators.inbox.queue and self.process is None:
            await self.start_for_queue()
        return True

    async def start_for_queue( self ):
        """
        Launch the engine for queued messages and write them as one turn.

        Ensures:
            - The engine is launched for waiting messages.
            - If launch succeeds while the session is idle with queued messages, they are written as one turn.

        Raises:
            - nothing
        """
        if self.monitor_task is None: self.monitor_task = asyncio.create_task( self.watch_turn() )   # a woken session is watched as a started one is
        outcome = await self.launch( "message" )
        if outcome == launch_outcome.STARTED and self.state == SessionState.idle and self.collaborators.inbox.queue:
            await self.write_next_turn()

    # ------------------------------------------------------------------ inbound messages

    async def deliver( self, message, via="live" ):
        """
        Deliver an inbound message to the session and return its disposition.

        Requires:
            - `message` is an `InboundMessage`.
            - `via` is `"live"` or `"pull"`.

        Ensures:
            - Duplicate notifications are dropped, `inbox.duplicate` is written, and `DISPOSITION_DUPLICATE` is returned.
            - When idle, launches the engine if needed, writes a turn, and enters busy.
            - When busy or awaiting_human and not urgent, queues the message.
            - When busy and urgent, sends SIGINT to the process group and enters interrupting.
            - Urgent messages are placed ahead of non-urgent messages and behind earlier urgent ones.
            - When interrupting, respawning, or closed, queues the message without writing a turn.
            - When a launch is blocked, keeps the message at the queue head and returns `DISPOSITION_DEFERRED`.
            - During a re-spin's handshake every message queues and none interrupts, urgent ones included (persona bootstrap spec, the amendment for row 448, part 7).
            - A message to a persona held under either vetting word first asks the check again (`try_vetting_again`), which may lift the hold and let this delivery go on.
            - A message to a persona held for nothing but a refused or silent launch first compares the launch (`try_launch_again`), which may lift it.
            - Returns `DISPOSITION_WRITTEN`, `DISPOSITION_QUEUED`, `DISPOSITION_DEFERRED`, or `DISPOSITION_DUPLICATE`.

        Raises:
            - nothing
        """
        if not self.collaborators.inbox.receive( message, via ): return DISPOSITION_DUPLICATE
        if self.state == SessionState.closed or self.is_asking_for_memento: return DISPOSITION_QUEUED
        if self.launch_blocked & vetting.VETTING_CAUSES and self.is_vetting() and self.process is None: await self.try_vetting_again()
        if self.launch_blocked and self.launch_blocked <= RETRIED_BY_COMPARE and self.process is None and not self.stopping: await self.try_launch_again()
        if self.launch_blocked: return DISPOSITION_DEFERRED
        if self.state == SessionState.idle:
            if self.process is None:
                await self.start_for_queue()
                if self.launch_blocked: return DISPOSITION_DEFERRED
                return DISPOSITION_WRITTEN if self.state == SessionState.busy else DISPOSITION_QUEUED
            return DISPOSITION_WRITTEN if await self.write_next_turn() else DISPOSITION_QUEUED
        if message.urgent and self.state == SessionState.busy:
            await self.interrupt( "urgent" )
        return DISPOSITION_QUEUED

    async def write_next_turn( self, interrupted_tool=None, only=None ):
        """
        Write the queued inbox messages to the engine as a single turn.

        Requires:
            - interrupted_tool is None or the name of the cut tool call
            - only is None, or the queued message to write alone

        Ensures:
            - returns True when a turn was written and False otherwise
            - during a re-spin's handshake writes nothing but the message named by `only`
            - a first-turn block still owed goes into the envelope of the first queued messages written, ahead of them
            - writes all inbox messages as one envelope and sets the state to busy
            - keeps the sent messages in `in_flight` until the result arrives
            - when the envelope carries the crash block (`crash_block_id`), the row's `interrupted_block` is set to None once it is acknowledged
            - runs in order: stdin write, `Inbox.acknowledge`, log sync for `inbox.written`, broadcast acknowledgements, then receipt
            - on `BrokenPipeError` or `ConnectionResetError`, requeues messages at the head, acknowledges nothing, and does not go busy

        Raises:
            - nothing
        """
        inbox = self.collaborators.inbox
        if self.is_asking_for_memento and only is None: return False
        if self.is_waiting_after_error(): return False
        if only is None and inbox.queue and self.collaborators.queue_owed_first_turn is not None: self.collaborators.queue_owed_first_turn()
        if inbox.queue and not await self.admit_turn(): return False
        rider = self.collaborators.get_rider() if self.collaborators.get_rider is not None else None
        taken = inbox.take_envelope( interrupted_tool, rider, only=only )
        if taken is None: return False
        text, messages = taken
        self.turn_ridden = rider is not None                # the reply's record says what this turn carried, though the override may change mid-turn
        self.turn_id += 1
        frame = adapter.build_user_frame( text )
        line  = ( json.dumps( frame ) + "\n" ).encode()
        await self.record( "engine.stdin", { "raw": frame, "bytes": len( line ), "text_at": [ "message", "content" ] } )
        try:
            self.process.stdin.write( line )
            await self.process.stdin.drain()
        except ( BrokenPipeError, ConnectionResetError ):
            inbox.requeue( messages )
            self.turn_id -= 1
            return False                                              # the process's exit follows
        if self.collaborators.note_written is not None: self.collaborators.note_written( messages )
        self.in_flight         = messages
        self.interrupt_noticed = interrupted_tool is not None
        self.saw_error_step    = False
        self.ended_in_error    = False
        now = self.collaborators.clock.monotonic()
        self.turn_started_at = self.last_frame_at = now
        self.quiet_advised   = False
        self.usage_arrived   = False
        self.last_result_frame = False
        await self.set_state( SessionState.busy, "turn written" )
        fields = { "last_turn_at": self.collaborators.clock.time(), "turn_count": self.turn_id }
        if mark_idle_card_due( False, [ ( message.kind, message.channel, ( message.raw or {} ).get( "direction" ) ) for message in messages ] ):
            fields[ "idle_card_due" ] = True                          # a person's words reached the engine (row 221)
        judge = self.collaborators.turn_end_judge
        if judge is not None and any( message.kind != "kernel" for message in messages ):
            judge.reset_episode()                                     # a real message starts the pokes afresh (T15, decision 4)
            fields.update( pokes_this_episode=0, stalled=False )
        await self.write_row( fields )
        written = inbox.acknowledge( messages, self.turn_id, rider )
        pending = [ future for future in ( written or [] ) if future is not None ]
        if pending: await asyncio.gather( *pending )
        if self.crash_block_id is not None and any( message.notification_id == self.crash_block_id for message in messages ):
            self.crash_block_id = None
            await self.write_row( { "interrupted_block": None } )                # the crash block is delivered: no later wake rebuilds it (H1)
        await self.acknowledge_broadcasts( messages )
        if self.collaborators.send_receipt is not None:
            result = self.collaborators.send_receipt( messages )
            if asyncio.iscoroutine( result ): await result
        return True

    async def write_request( self, block ):
        """
        Write one kernel block as a turn of its own, leaving the queue as it is.

        Requires:
            - block is a finished kernel block; the session is idle

        Ensures:
            - returns True when the block was written; on False it is no longer queued

        Raises:
            - nothing
        """
        message = self.build_kernel_message( block )
        self.collaborators.inbox.receive( message, "live" )
        if await self.write_next_turn( only=message ): return True
        self.collaborators.inbox.queue = [ queued for queued in self.collaborators.inbox.queue if queued is not message ]
        return False

    def end_ask( self ):
        """
        Wake whoever waits for the turn's end during a re-spin's handshake.

        Ensures:
            - sets `ask_ended` when there is one

        Raises:
            - nothing
        """
        if self.ask_ended is not None: self.ask_ended.set()

    async def admit_turn( self ):
        """
        Ask the reserve and the blocks whether a turn may be written now.

        Ensures:
            - returns True without a keeper; the message stays queued when False
            - a deferral writes `session.turn_deferred` once for each reason; under `observe` the turn is written and says `would_defer`
            - a lapsed sign-in holds the persona

        Raises:
            - nothing
        """
        keeper = self.collaborators.quota_keeper
        if keeper is None: return True
        decision, reason = keeper.gate( self.identity.role, self.identity.model_requested )
        if decision == "would_defer": await self.record( "session.turn_deferred", { "reason": reason, "would_defer": True } )
        if decision != "defer":
            self.deferred_reason = None
            return True
        if reason != self.deferred_reason:
            self.deferred_reason = reason
            await self.record( "session.turn_deferred", { "reason": reason, "would_defer": False } )
        if reason == "login_lapsed" and self.hold_cause is None:
            await self.hold( LOGIN_HOLD, { "blocked_pool": None, "blocked_until": None, "blocked_since": self.collaborators.clock.time() } )
            await self.finish_held_turn()
        return False

    async def acknowledge_broadcasts( self, messages ):
        """
        Write the acknowledgement of each broadcast among the messages just written.

        Requires:
            - messages have been written to the engine and their `inbox.written` records synced

        Ensures:
            - each broadcast gets one `completed` entry and one `inbox.broadcast_acked` record
            - a failed write leaves one durable `inbox.broadcast_ack_failed` with the error's class name, and no entry

        Raises:
            - nothing
        """
        acknowledge = self.collaborators.acknowledge_broadcast
        if acknowledge is None: return
        for message in messages:
            if message.kind != "broadcast": continue
            try:
                await acknowledge( message )
            except Exception as error:                                            # the turn goes on
                await self.record( "inbox.broadcast_ack_failed", { "broadcast_id": message.notification_id, "error": type( error ).__name__ } )
                continue
            await self.record( "inbox.broadcast_acked", { "broadcast_id": message.notification_id, "status": "completed" } )

    # ------------------------------------------------------------------ the pumps

    async def pump_standard_output( self, process ):
        """
        Reads the engine's stdout, one frame to a line, until the stream ends.

        Requires:
            - process has an async `stdout` stream with `readline()`

        Ensures:
            - each line that holds a JSON object is handled as one frame; a line too long or not JSON is dropped
            - returns when the stream ends

        Raises:
            - nothing
        """
        while True:
            try:    line = await process.stdout.readline()
            except ValueError: continue                               # a line past LINE_LIMIT is dropped
            if not line: return
            try:    frame = json.loads( line )
            except json.JSONDecodeError: continue
            if isinstance( frame, dict ): await self.handle_frame( frame, len( line ), line )

    async def pump_standard_error( self, process ):
        """
        Read the engine's stderr line by line into `engine.stderr` records.

        Lines beyond the per-minute limit are counted as dropped.

        Requires:
            - `process.stderr` is an async stream with `readline()`.

        Ensures:
            - Records up to `self.settings.stderr_lines_per_minute` lines per 60-second window.
            - Keeps recent decoded lines in `self.standard_error`.
            - Flushes the stderr window when the stream ends.

        Raises:
            - nothing
        """
        while True:
            try:    raw = await process.stderr.readline()
            except ValueError: continue
            if not raw: break
            line = raw.decode( errors="replace" ).rstrip( "\n" )
            self.standard_error.append( line )
            del self.standard_error[ :-STDERR_KEPT_LINES ]
            if self.state == SessionState.busy: await self.read_engine_error( line )
            now = self.collaborators.clock.monotonic()
            if self.stderr_window_start is None or now - self.stderr_window_start >= 60:
                await self.flush_stderr_window()
                self.stderr_window_start, self.stderr_in_window = now, 0
            self.stderr_in_window += 1
            if self.stderr_in_window <= self.settings.stderr_lines_per_minute: await self.record( "engine.stderr", { "line": line } )
            else:                                                              self.stderr_dropped += 1
        await self.flush_stderr_window()

    async def flush_stderr_window( self ):
        """
        Write the `log.truncated` record for the window that just ended.

        Ensures:
            - one `log.truncated` for the dropped lines of the window that just ended, if any.

        Raises:
            - nothing
        """
        if self.stderr_dropped:
            await self.record( "log.truncated", { "stream": "stderr", "dropped": self.stderr_dropped, "window_started_at": self.stderr_window_start } )
            self.stderr_dropped = 0

    async def watch_process( self, process, pumps ):
        """
        Wait for the process and pumps, record the exit, and handle unexpected exits.

        Reads the scope's kill count as soon as the process ends, before the pumps drain. The scope may be gone a second later.

        Requires:
            - process is the engine process; pumps are the tasks reading its streams

        Ensures:
            - Sets `exited`, `exit_code`, `exit_event`, and `launch_signal` when `process` is still the active process.
            - Calls `handle_exit()` when the exit is unexpected and the session is neither interrupting nor stopping.

        Raises:
            - nothing
        """
        await process.wait()
        if self.collaborators.read_kills_at_engine_end is not None: self.collaborators.read_kills_at_engine_end( process )
        await asyncio.gather( *pumps, return_exceptions=True )
        if process is not self.process: return
        self.exited, self.exit_code = True, process.returncode
        self.exit_event.set()
        self.launch_signal.set()
        if not launch_outcome.is_decided( self.launch_outcome ) and not self.saw_opening_frame: return      # the launch's own question
        if self.launch_outcome in ( launch_outcome.REFUSED, launch_outcome.SILENT ): return        # the failed launch's own process
        if self.state == SessionState.interrupting or self.stopping: return
        await self.handle_exit()

    async def record_exit( self, expected ):
        """
        Record a durable `session.exited` event with the process exit status.

        Requires:
            - expected says whether the exit was asked for

        Ensures:
            - Records `session.exited` durably with `code`, `signal`, and `expected` fields.
            - Maps a negative `self.exit_code` to a positive `signal` and sets `code` to `None`.
            - For a boxed launch, a `self.exit_code` of 128 plus a known signal's number also fills `signal`; `code` is kept.

        Raises:
            - nothing
        """
        code = self.exit_code
        await self.record( "session.exited", { "code": code if code is not None and code >= 0 else None,
                                               "signal": find_exit_signal( code, self.boxed ), "expected": expected }, durable=True )

    async def handle_exit( self ):
        """
        Record an unrequested process exit and recover if a turn was open.

        When a turn was open with no result, requeues a crash block at the head of the inbox. The kernel repeats the interrupted text on the next turn and never re-runs the turn.

        Ensures:
            - Records `session.exited` for the process.
            - When crashed, records `session.crashed` (its `signal` as `find_exit_signal` gives it, its `exit_code` as it came), sends the `alert crashed` line to the manager and the human unless the crash's
              memory kill was already told (one event, one line), requeues a crash block, and writes crash fields.
            - Each crash sends the engine's three pipe names out of the descriptor store (`release_descriptors`) after `session.crashed`,
              before any relaunch pushes new ones.
            - Each crash is handed to `record_crash( now )` after `session.crashed`; when it returns True the guard fired: the cause
              `CRASH_LOOPING` holds the launch and no `crashed` line is sent (the host sends `looping`).
            - Clears `in_flight`, `process`, and `open_calls`, then sets state to `SessionState.idle`.

        Raises:
            - nothing
        """
        in_turn = self.state in ( SessionState.busy, SessionState.awaiting_human )
        crashed = in_turn and not self.last_result_frame and self.hold_cause is None
        exit_code, signal_number = self.exit_code, find_exit_signal( self.exit_code, self.boxed )     # this launch's, read before any await
        await self.record_exit( self.ending_held )
        if crashed:
            oom_killed = self.collaborators.is_kill_told is not None and self.collaborators.is_kill_told( self.process )     # told by the time the crash is recorded
            await self.record( "session.crashed", { "exit_code": exit_code, "signal": signal_number, "oom_killed": oom_killed, "in_turn": True,
                                                     "turn_id": self.turn_id, "uptime_seconds": round( self.collaborators.clock.monotonic() - self.launched_at, 2 ) }, durable=True )
            if self.collaborators.release_descriptors is not None: self.collaborators.release_descriptors()    # the dead engine's names leave the store before a relaunch pushes new ones (row 284, question 4)
            guard_fired = self.collaborators.record_crash is not None and self.collaborators.record_crash( self.get_now() ) is True
            if guard_fired: self.launch_blocked.add( CRASH_LOOPING )             # no process is started until the flag is cleared (H2)
            if manager_advice.choose_crash_word( guard_fired=guard_fired, kill_told=oom_killed ) == manager_advice.CRASHED:   # `looping` is the host's, with the flag
                self.advise( manager_advice.build_crash_advice( self.identity.name ) )
            now         = self.collaborators.clock.time()
            interrupted = self.read_stopped_text()
            reason      = f"signal {signal_number}" if signal_number is not None else f"exit {exit_code}"
            self.requeue_crash_block( build_crash_block( self.get_now(), reason, interrupted ), interrupted )
            if self.collaborators.note_turn_cut is not None: self.collaborators.note_turn_cut()   # after the crash block, so that a repeated first turn is read first
            self.resume_reason = "crash"                                         # the next launch's opening frame writes `session.resumed { reason: crash }`
            await self.write_row( { "crashed_at": now, "resume_reason": "crash", "interrupted_block": { "text": interrupted, "reason": reason }, "process_id": None } )   # the block is rebuilt from it after a kernel restart (H1)
        if self.hold_cause is not None:
            await self.settle_held()
            return
        if not crashed and self.ended_in_error: await self.write_row( { "process_id": None } )      # the error's exit leaves no process
        self.in_flight = []
        self.process = None
        self.open_calls.clear()
        await self.set_state( SessionState.idle, "process exit" )

    async def adopt( self, process, state, buffered=b"", boxed=False ):
        """
        Reattach to an engine that outlived a kernel restart (kernel lifecycle spec, Section 3).

        Requires:
            - process answers like an asyncio subprocess: `pid`, `stdin`, `stdout` and `stderr` streams, `returncode` and `wait()`
              (the start builds it from the descriptors systemd handed back)
            - boxed is the row's `boxed`, as its launch wrote it
            - state is the row's state (`idle` or `busy`); buffered is what was read from the pipe before the pumps started

        Ensures:
            - the buffered bytes are cut through their first newline (`lifecycle.discard_partial_line`), the whole lines after it are
              handled as frames, and `session.reattached { discarded_bytes, state }` is written
            - the launch counts as started: the opening frame is not asked for again, the state is the row's, the pumps run

        Raises:
            - nothing
        """
        self.reset_launch_state()
        self.boxed   = boxed
        self.process = process
        self.launched_at = self.collaborators.clock.monotonic()
        self.saw_opening_frame = True
        self.launch_outcome = launch_outcome.STARTED
        self.last_frame_at = self.launched_at
        discarded, remainder = discard_partial_line( buffered )
        await self.record( "session.reattached", { "discarded_bytes": discarded, "state": state }, durable=True )
        self.state = SessionState( state )
        for raw in remainder.splitlines( keepends=True ):
            if not raw.endswith( b"\n" ): break
            try:    frame = json.loads( raw )
            except json.JSONDecodeError: continue
            if isinstance( frame, dict ): await self.handle_frame( frame, len( raw ) )
        self.pumps = [ asyncio.create_task( self.pump_standard_output( process ) ), asyncio.create_task( self.pump_standard_error( process ) ) ]
        self.tasks.append( asyncio.create_task( self.watch_process( process, self.pumps ) ) )
        if self.monitor_task is None: self.monitor_task = asyncio.create_task( self.watch_turn() )

    # ------------------------------------------------------------------ one frame

    async def handle_frame( self, frame, byte_count, line=None ):
        """
        Handle one frame of the engine's output.

        Requires:
            - frame is a dictionary; byte_count is its length in bytes; line is the bytes it was read from, or None

        Ensures:
            - a session given `save_frame` hands it the whole line first, uncut, as the engine wrote it
            - the frame is logged as `engine.frame`, then each event it carries is acted on.

        Raises:
            - nothing
        """
        if self.collaborators.save_frame is not None: self.collaborators.save_frame( line if line is not None else ( json.dumps( frame ) + "\n" ).encode() )
        self.last_frame_at = self.collaborators.clock.monotonic()
        events = list( adapter.parse_frame( frame ) )
        kind   = events[ 0 ].kind if events else None
        data   = { "event_kind": kind, "raw": frame, "bytes": byte_count }
        if kind in ( "tool_start", "tool_end" ):
            data[ "call_id" ] = adapter.get_call_id( frame )
            data[ "tool" ]    = events[ 0 ].text
        if adapter.find_text_path( kind ) is not None: data[ "text_at" ] = adapter.find_text_path( kind )
        await self.record( "engine.frame", data )
        for event in events: await self.handle_event( event, frame )

    async def handle_event( self, event, frame ):
        """
        Requires:
            - event is a parsed engine event; frame is the dictionary it came from

        Ensures:
            - the session's state and records follow the event.

        Raises:
            - nothing
        """
        if event.kind == "init":
            await self.handle_opening_frame( event, frame )
        elif event.kind == "tool_start":
            self.open_calls[ adapter.get_call_id( frame ) or event.text ] = ( event.text, self.collaborators.clock.monotonic() )
        elif event.kind == "tool_end":
            self.open_calls.pop( adapter.get_call_id( frame ) or event.text, None )
        elif event.kind == "usage":
            self.usage_arrived = True
            await self.assess_pressure( event.raw )
        elif event.kind == "compacted":
            await self.handle_compaction( self.last_occupancy, None, True, event.raw.get( "duration_seconds" ) )
        elif event.kind == "error":
            self.saw_error_step = True
            await self.read_engine_error( event.text )
        elif event.kind == "result":
            await self.handle_result( event )

    async def handle_opening_frame( self, event, frame ):
        """
        Handle the `init` frame for permissions, resume checks, and launch readiness.

        Returns immediately if `launch_outcome` is already decided or `saw_opening_frame` is set.
        A permission-refused frame records `permission_sentence` and signals launch without marking `saw_opening_frame`.
        A resume mismatch records `session.resume_mismatch`, posts an alert, and flags `mismatch_close` unless `on_resume_mismatch` is `"continue"`.

        Requires:
            - event is the parsed opening event; frame is its dictionary

        Ensures:
            - Sets `launch_signal` after processing an unhandled `init` frame.
            - Updates `conversation_id` when `event.conversation_id` is present and `mismatch_close` is false.
            - Sets `saw_opening_frame` when the frame is not refused for permission.
            - When the stored conversation is resumed as asked and a resume reason is owed (`kernel_restart` or `crash`),
              writes `session.resumed { reason, conversation_id }` and sets the row's `resume_reason` to None.

        Raises:
            - nothing
        """
        if launch_outcome.is_decided( self.launch_outcome ) or self.saw_opening_frame: return
        if launch_mode.is_refused_for_permission( frame ):
            self.permission_sentence = launch_mode.build_permission_sentence( frame )
            self.launch_signal.set()
            return
        requested = self.conversation_id
        if requested and event.conversation_id != requested: await self.report_resume_mismatch( requested, event.conversation_id )
        if not self.mismatch_close and event.conversation_id: self.conversation_id = event.conversation_id
        if requested and event.conversation_id == requested and self.resume_reason is not None:
            await self.record( "session.resumed", { "reason": self.resume_reason, "conversation_id": requested }, durable=True )
            self.resume_reason = None
            await self.write_row( { "resume_reason": None } )                     # cleared with the record: the next wake owes no block (G3)
        self.saw_opening_frame = True
        self.launch_signal.set()

    async def report_resume_mismatch( self, requested, got ):
        """
        Record that the engine did not honour the stored conversation, and tell of it.

        Both ways an engine can fail to honour it end here, so their records and alerts cannot drift apart.

        Requires:
            - `requested` is the stored conversation's id; `got` is the id the engine started, or None when it refused the launch.

        Ensures:
            - writes one durable `session.resume_mismatch { requested, got, action }` and posts one alert naming the persona
            - sets `mismatch_close` unless the manifest's `on_resume_mismatch` is `continue`

        Raises:
            - nothing
        """
        action = "continue" if self.identity.on_resume_mismatch == "continue" else "close"
        await self.record( "session.resume_mismatch", { "requested": requested, "got": got, "action": action }, durable=True )
        answer = "does not have it" if got is None else f"started {got}"
        self.collaborators.post_alert( f"{self.identity.name} asked for conversation {requested} and the engine {answer}." )
        if action == "close": self.mismatch_close = True

    async def handle_result( self, event ):
        """
        Handle a result frame, post the reply, return to idle, and start any queued turn.

        Requires:
            - event is the parsed result event

        Ensures:
            - Clears `in_flight` and `open_calls`, and sets `last_result_frame` to `True`.
            - Records `conversation_id`, `result_error`, and unmeasured pressure when applicable.
            - Returns early if the launch outcome is undecided or the session is interrupting.
            - Posts the reply via `voice_out` when `event.status` is in `POSTED_RESULTS`.
            - Transitions the session to `SessionState.idle` and writes the next queued turn if present.

        Raises:
            - nothing
        """
        if self.state != SessionState.interrupting and self.collaborators.note_turn_ended is not None: self.collaborators.note_turn_ended()
        broadcasts             = notifications.is_broadcast_only( message.kind for message in self.in_flight )
        broadcast_only         = broadcasts and not self.interrupt_noticed     # the notice is a block of the envelope too
        self.last_result_frame = True
        self.ended_in_error    = event.status == "error"
        kind                   = await self.judge_result( event )              # before `in_flight` is cleared: a hold keeps its messages
        self.in_flight         = []
        self.open_calls.clear()
        if event.conversation_id and not self.mismatch_close: self.conversation_id = event.conversation_id
        self.result_text       = event.text
        if event.status != "success": self.result_error = event.text
        if launch_outcome.is_unmeasured( True, self.usage_arrived, self.reading.model, self.unmeasured_noted ):
            self.unmeasured_noted = True
            await self.record( launch_outcome.PRESSURE_UNMEASURED, { "turn_id": self.turn_id } )
        if not launch_outcome.is_decided( self.launch_outcome ): return           # a result before any opening frame is a refused launch's
        if quota_turn.is_result_posted( event.status, kind ): await self.voice_out( event.text or "", broadcast_only )
        if self.state == SessionState.interrupting: return                       # the process is about to exit
        if self.hold_cause is not None:
            self.held_end_task = asyncio.create_task( self.finish_held_turn() )  # no engine through the block
            return
        if event.status == "error" and self.process is not None and not self.exited:
            self.error_wait_task = asyncio.create_task( self.wait_after_error( self.process ) )
        await self.set_state( SessionState.idle, "result" )
        if self.is_asking_for_memento: return                                           # the re-spin takes the persona: nothing queued is written
        if self.collaborators.turn_ended is not None and self.collaborators.turn_ended( self.identity.persona_id ): return   # a re-spin waited for this turn's end and takes the persona now
        if self.is_waiting_after_error(): return                                        # the wait writes or judges when it ends
        if self.collaborators.inbox.queue: await self.write_next_turn()                 # TurnEnd-1: the next turn starts, and no verdict is taken
        else: await self.judge_turn_end()

    # ------------------------------------------------------------------ errors, the quota block and the sign-in hold

    async def judge_result( self, event ):
        """
        Class a result's error, count a bare 429, and hold the persona when the error says so.

        Ensures:
            - returns the error's class, or None without a keeper and for a success
            - `engine.refused_repeat` is written at the second bare 429 in a row; a success clears the count
            - an exhausted quota and a confirmed lapse of the sign-in hold the persona

        Raises:
            - nothing
        """
        keeper = self.collaborators.quota_keeper
        if keeper is None or event.status == "interrupted": return None
        kind, reset_seconds = ( None, None ) if event.status == "success" else keeper.classify( event.error or "", event.response or "", self.saw_error_step )
        repeat = keeper.note_result( self.identity.persona_id, self.identity.model_requested, kind )
        if repeat is not None: await self.record( "engine.refused_repeat", repeat, durable=True )
        if kind == quota_turn.QUOTA_EXHAUSTED: await self.hold_for_quota( reset_seconds )
        elif kind == quota_turn.LOGIN_LAPSED:  await self.hold_for_login()
        return kind

    async def read_engine_error( self, text ):
        """
        Act on the text of an error step or of a line of standard error.

        Ensures:
            - an exhausted quota and a confirmed lapse of the sign-in hold the persona; every other class waits for the result

        Raises:
            - nothing
        """
        keeper = self.collaborators.quota_keeper
        if keeper is None or self.hold_cause is not None: return
        kind, reset_seconds = keeper.classify( text )
        if kind == quota_turn.QUOTA_EXHAUSTED: await self.hold_for_quota( reset_seconds )
        elif kind == quota_turn.LOGIN_LAPSED:  await self.hold_for_login()

    def read_stopped_text( self ):
        """
        Give the text of the messages the turn in flight was answering.

        Ensures:
            - returns their headers and texts, or None when the turn answered no message of anyone's
            - a crash block or a line that reopened a held turn carries the messages it repeats on

        Raises:
            - nothing
        """
        now    = self.collaborators.clock.time()
        blocks = [ self.carried_texts.get( message.notification_id ) if message.kind == "kernel" else build_block( message, now, self.collaborators.zone )
                   for message in self.in_flight ]
        return "\n\n".join( block for block in blocks if block ) or None

    async def hold_for_quota( self, reset_seconds ):
        """
        Block the persona on an exhausted allowance.

        Ensures:
            - the keeper records and tells the block; the row keeps the allowance, the reset and the stopped message
            - an engine still in its turn is interrupted with the cause `quota_exhausted`, and not relaunched
            - a second error of the same turn does nothing

        Raises:
            - nothing
        """
        if self.hold_cause is not None: return
        acts   = quota_turn.decide_quota_acts( self.state == SessionState.busy and not self.last_result_frame and not self.exited )
        fields = self.collaborators.quota_keeper.declare_exhaustion( self.identity.persona_id, reset_seconds )
        await self.hold( quota_turn.QUOTA_HOLD, fields )
        if acts.interrupt: await self.interrupt( quota_turn.QUOTA_EXHAUSTED )

    async def hold_for_login( self ):
        """
        Hold the persona while the engine's sign-in is lapsed.

        Ensures:
            - the meter is read once; with a good read nothing is held
            - else the row keeps when the hold began and the stopped message, and no engine is interrupted

        Raises:
            - nothing
        """
        if self.hold_cause is not None or not await self.collaborators.quota_keeper.confirm_lapse(): return
        await self.hold( LOGIN_HOLD, { "blocked_pool": None, "blocked_until": None, "blocked_since": self.collaborators.clock.time() } )

    async def hold( self, cause, fields ):
        """
        Keep the stopped message and hold the launch for one cause.

        Ensures:
            - the launch is held for `cause`; the row holds `fields` and `interrupted_block`

        Raises:
            - nothing
        """
        self.hold_cause = cause
        self.launch_blocked.add( cause )
        await self.write_row( { **fields, "interrupted_block": { "text": self.read_stopped_text(), "reason": cause } } )

    async def finish_held_turn( self ):
        """
        End the engine of a persona whose turn ended held, and settle it in its held state.

        Ensures:
            - an engine that leaves by itself within 2 seconds is waited for; one still there is ended
            - the persona ends with no process, in the state of its hold, through `handle_exit`

        Raises:
            - nothing
        """
        process = self.process
        if process is None or self.exited:
            await self.settle_held()
            return
        try:    await asyncio.wait_for( self.exit_event.wait(), timeout=quota_turn.ERROR_EXIT_WAIT_SECONDS )
        except asyncio.TimeoutError:
            self.ending_held = True
            await self.end_process_group( signal.SIGKILL )

    async def settle_held( self ):
        """
        Put a held persona in its held state with no process.

        Ensures:
            - the session and row are `quota_blocked` or `login_held`, `process_id` None

        Raises:
            - nothing
        """
        self.process = None
        self.open_calls.clear()
        self.in_flight = []
        await self.write_row( { "process_id": None } )
        await self.set_state( SessionState( BLOCKED_STATES[ self.hold_cause ] ), self.hold_cause )

    def is_waiting_after_error( self ):
        """Ensures: True while the wait after an error result runs."""
        return self.error_wait_task is not None and not self.error_wait_task.done()

    async def wait_after_error( self, process ):
        """
        Write nothing to the engine for 2 seconds after an error result.

        Ensures:
            - an engine that left in the wait is not a crash, and a queued message starts it again
            - one still there is carried on with: the next queued message is written, else the turn's end is judged

        Raises:
            - nothing
        """
        began = self.collaborators.clock.monotonic()
        while quota_turn.decide_after_error_result( self.collaborators.clock.monotonic() - began, self.exited or process is not self.process ) == quota_turn.WAIT:
            await asyncio.sleep( 0.05 )
        self.error_wait_task = None
        if self.stopping or self.state != SessionState.idle: return
        if not self.collaborators.inbox.queue: await self.judge_turn_end()
        elif self.collaborators.write_queued is not None: await self.collaborators.write_queued()
        else: await self.write_queued()

    def release_hold( self, block ):
        """
        Lift the held state and put the line that reopens the turn at the head of the queue.

        Requires:
            - block is the finished restored line

        Ensures:
            - the launch is no longer held for the hold's cause; the session is idle; the line is first in the queue

        Raises:
            - nothing
        """
        self.launch_blocked.discard( self.hold_cause )
        self.hold_cause, self.ending_held = None, False
        self.requeue_crash_block( block, self.restored_text )                 # delivered, it clears the row's `interrupted_block`
        self.state       = SessionState.idle

    async def write_queued( self ):
        """
        Write what is queued, launching the engine when none runs.

        Ensures:
            - with a queued message and no launch held, the engine gets a turn

        Raises:
            - nothing
        """
        if not self.collaborators.inbox.queue or self.launch_blocked or self.state != SessionState.idle: return
        if self.process is None: await self.start_for_queue()
        else: await self.write_next_turn()

    # ------------------------------------------------------------------ the turn-end policy

    def is_started( self ):
        """
        Say whether the launch has started and can be written to.

        Ensures:
            - True while the session is idle with an engine process and its launch is not held

        Raises:
            - nothing
        """
        return self.state == SessionState.idle and self.process is not None and not self.launch_blocked

    def is_still_idle( self ):
        """
        Say whether the turn-end policy may still act on this session.

        Ensures:
            - True while the session is idle with an empty queue, is not stopping and its launch is not held

        Raises:
            - nothing
        """
        if self.is_waiting_after_error(): return False
        return self.state == SessionState.idle and not self.stopping and not self.collaborators.inbox.queue and not self.launch_blocked

    async def judge_turn_end( self ):
        """
        Ask the persona's judge for one verdict.

        Ensures:
            - nothing happens without a judge, or when the session is not idle with an empty queue
            - a poke goes to the persona through `send_poke`, the host's delivery, else through `deliver`
            - a fault is one line on standard error and the session goes on

        Raises:
            - nothing
        """
        judge = self.collaborators.turn_end_judge
        if judge is None or not self.is_still_idle(): return
        try:
            await judge.judge_turn_end( self.record, self.collaborators.send_poke or self.deliver, self.is_still_idle )
        except Exception as error:                                                # a verdict never ends the session
            print( f"{self.identity.name}: the turn-end verdict failed: {type( error ).__name__}: {error}", file=sys.stderr )

    # ------------------------------------------------------------------ voice out

    def finalize_reply( self, reply ):
        """
        Finalize a reply pyramid under the session's voice_out settings.

        Requires:
            - `reply` is a `ResponsePyramid` produced by `parse_pyramid`.

        Ensures:
            - Returns `(pyramid, abstract_chars)` after `finalize_pyramid`.
            - `abstract_chars` is the length of `redact(reply.abstract)` before spill, or 0.
            - On `OSError` writing a document, logs to stderr and falls back to documents off.

        Raises:
            - nothing
        """
        voice          = self.settings.voice_out if self.settings.voice_out is not None else VOICE_OUT_DOCUMENTS_OFF
        abstract_chars = len( redact( reply.abstract ) ) if reply.abstract is not None else 0
        today          = kernel_clock.get_now( self.collaborators.zone, self.collaborators.clock.time() ).date()
        kept           = ( reply.abstract, reply.document, reply.document_mode )
        try:
            return pyramid.finalize_pyramid( reply, self.identity.persona_id, voice.lupin_root, voice.documents_enabled,
                                             voice.spill_threshold_characters, today ), abstract_chars
        except OSError as error:                                                  # the start checked the folders; one vanished since
            print( f"{self.identity.name}: the reply's document was not written: {type( error ).__name__}: {error}", file=sys.stderr )
            reply.abstract, reply.document, reply.document_mode = kept
            return pyramid.finalize_pyramid( reply, self.identity.persona_id, None, False, 1, today ), abstract_chars

    async def voice_out( self, text, broadcast_only=False ):
        """
        Finalize the reply, record `voice.result`, and post to Lupin when configured.

        Requires:
            - `text` is the result's final response, or an empty string.
            - `broadcast_only` is true when every message of the turn was a broadcast.

        Ensures:
            - The reply is repaired and finalized, and one `voice.result` event is recorded.
            - When `post_reply` is set, one post is sent to Lupin and one `voice.posted` event is recorded with the answer as given.
            - A failed post (no answer, status outside 200 to 299, or refused fields) raises nothing and is not sent again.

        Raises:
            - Exceptions from `post_reply` are caught; exceptions from other calls propagate.
        """
        reply, abstract_chars = self.finalize_reply( pyramid.parse_pyramid( text ) )
        rider = self.turn_ridden
        if rider is None: rider = self.collaborators.get_rider is not None and self.collaborators.get_rider() is not None   # a turn this session did not write
        await self.record( "voice.result", notifications.build_voice_result( reply, self.identity.engine, self.identity.model_requested,
                                                                             self.identity.persona_id, build_format_rules_version(), rider, abstract_chars, broadcast_only ) )
        if self.collaborators.post_reply is None: return
        message, abstract = notifications.build_spoken_message( reply ), notifications.build_posted_abstract( reply )
        try:
            quiet          = { "broadcast_only": True } if broadcast_only else {}
            status, answer = await self.collaborators.post_reply( message, abstract, **quiet )
        except Exception as error:                                                # a post never ends the session
            print( f"{self.identity.name}: the reply was not posted: {type( error ).__name__}: {error}", file=sys.stderr )
            status, answer = None, None
        await self.record( "voice.posted", notifications.build_voice_posted( status, answer, message, abstract, reply.document_mode ) )

    # ------------------------------------------------------------------ the model's name and pressure

    async def report_model( self, name, source ):
        """
        Record a model name reported by the session's engine.

        Requires:
            - `name` is a model name read from `source`, one of `reported_model.SOURCES`.

        Ensures:
            - Only reports from the session's own engine count via `reported_model.is_report`.
            - The first reported name is held for the launch and recorded as `session.model_reported`.
            - A later different name is recorded as `session.model_changed`.
            - A first name with no context-window row records `pressure.window_unknown` once.

        Raises:
            - ValueError when the engine or `source` is outside `reported_model`'s tables.
        """
        if not reported_model.is_report( self.identity.engine, source ): return
        self.reading, found = reported_model.read_report( self.reading, name )
        if found is None: return
        kind, data = found
        await self.record( kind, data, durable=True )
        if kind == reported_model.MODEL_REPORTED:
            await self.write_row( { "reported_model": data[ "model" ] } )
            if should_narrate_unknown_window( self.settings.pressure.context_windows, self.identity.engine, self.reading.model ) and not self.window_noted:
                self.window_noted = True
                await self.record( "pressure.window_unknown", { "engine": self.identity.engine, "model": self.reading.model } )

    async def assess_pressure( self, usage ):
        """
        Assess context pressure from step usage and trigger alerts or respin.

        Requires:
            - `usage` is the usage payload from a completed `agent_response` step.

        Ensures:
            - Writes the persona `pressure` row with `ratio`, `status`, `reason`, and `measured_at`.
            - Sets `status` to `unknown` and `ratio` to null when no context window row exists, `reason` saying why.
            - Records one `watch.pressure` event per upward crossing of the notice and respin lines.
            - At the respin line, tells the manager at `alert`; with `pressure.action` `respin` it also calls `request_respin`, which may decline.
            - The line's `watch.pressure` record carries the kernel's act: `respin` when the request was taken, else `advise`.
            - Treats a drop beyond `compaction_drop_fraction` as implicit compaction.

        Raises:
            - nothing
        """
        settings = self.settings.pressure
        row      = get_context_window( settings.context_windows, self.identity.engine, self.reading.model )
        if row is None:
            reason = MODEL_UNREPORTED if self.reading.model is None else WINDOW_UNKNOWN
            await self.write_row( { "pressure": build_unknown_pressure( reason, self.collaborators.clock.time() ) } )
            return
        occupancy = compute_occupancy( usage )
        ratio     = occupancy / row.ceiling_tokens
        notice, respin = select_pressure_lines( row.ceiling_tokens, settings )
        status = "over_budget" if ratio >= respin else "notice" if ratio >= notice else "ok"
        await self.write_row( { "pressure": { "ratio": ratio, "status": status, "reason": None, "measured_at": self.collaborators.clock.time() } } )
        previous = self.last_occupancy
        if previous and occupancy < previous * ( 1 - settings.compaction_drop_fraction ):
            await self.handle_compaction( previous, occupancy, False, None )
        self.last_occupancy = occupancy
        for line, threshold in ( ( "notice", notice ), ( "respin", respin ) ):
            if ratio < threshold or line in self.crossed: continue
            self.crossed.add( line )
            action, wanted = "none", None
            if line == "respin":
                wanted = self.get_setting_in_force( "pressure.action", settings.action )
                ask    = self.collaborators.request_respin
                action = "respin" if wanted == "respin" and ask is not None and ask( self.identity.persona_id, "pressure" ) else "advise"
            await self.record( "watch.pressure", { "occupancy_tokens": occupancy, "window_tokens": row.window_tokens, "ceiling_tokens": row.ceiling_tokens,
                                                    "ratio": round( ratio, 4 ), "line": line, "action": action, "model": self.reading.model,
                                                    "source": "step_update" } )
            if line != "respin": continue
            self.advise( manager_advice.build_pressure_advice( self.identity.name, ratio, row.ceiling_tokens, wanted, action == "respin" ) )

    async def record_turn_cut( self, by ):
        """
        Write `turn.cut`, the record of a cut turn and its messages.

        Requires:
            - `by` names who cuts the turn (`operator_respin`).
            - The caller calls this once, immediately before it stops a busy session.

        Ensures:
            - Writes one `turn.cut` record at `alert` with `by` and `messages`: one `{ notification_id, kind, sender, text }` for each message of `in_flight`.
            - Writes nothing when the session is not busy, so a turn that is not cut leaves no record.

        Raises:
            - nothing
        """
        if self.state != SessionState.busy: return
        messages = [ { "notification_id": message.notification_id, "kind": message.kind, "sender": get_sender_of( message ), "text": message.text } for message in self.in_flight ]
        await self.record( "turn.cut", { "by": by, "level": "alert", "messages": messages }, durable=True )

    async def handle_compaction( self, before, after, explicit, stall_seconds ):
        """
        Record a compaction event, re-arm thresholds, and notify the session and manager.

        Requires:
            - before and after are occupancy token counts; explicit says whether the engine announced the compaction; stall_seconds is None or the stall's length

        Ensures:
            - Records a `watch.compacted` event with token counts, explicit flag, and stall duration.
            - Clears crossed threshold markers to re-arm them.
            - Queues a `kernel` memento request for the next envelope, but not while a re-spin's handshake asks for one.
            - Advises the manager of the compaction.
            - Interrupts a busy session when `compaction_action` is `interrupt`.

        Raises:
            - nothing
        """
        await self.record( "watch.compacted", { "before_tokens": before, "after_tokens": after, "explicit": explicit, "stall_seconds": stall_seconds } )
        self.crossed.clear()
        if not self.is_asking_for_memento:
            self.collaborators.inbox.receive( self.build_kernel_message( build_kernel_block( self.get_now(), "memento", MEMENTO_REQUEST ) ), "live" )
        self.advise( manager_advice.build_compaction_advice( self.identity.name ) )
        if self.settings.pressure.compaction_action == "interrupt" and self.state == SessionState.busy:
            await self.interrupt( "pressure_compaction" )

    # ------------------------------------------------------------------ the watch of a held or quiet turn

    async def watch_turn( self ):
        """
        Watch a busy turn for held or quiet stalls, and an idle persona for owed work.

        While idle with an empty queue, asks the turn-end judge once `kernel turn end recheck seconds` have passed since the last
        decision. While busy, stays silent as long as the persona has an open ticket. Checks for an open call or a quiet turn with no engine frames past the held-turn threshold. Advises once per stall and interrupts if configured.

        Ensures:
            - Each held open call is recorded and advised at most once.
            - A quiet turn with no open call is recorded and advised at most once.
            - Interrupts the turn when the configured action is interrupt.

        Raises:
            - nothing
        """
        while not self.stopping and self.state != SessionState.closed:
            await asyncio.sleep( self.tick_seconds )
            judge = self.collaborators.turn_end_judge
            if judge is not None and self.is_still_idle():
                if judge.is_recheck_due(): await self.judge_turn_end()
                continue
            if self.state != SessionState.busy or self.last_frame_at is None: continue
            if self.collaborators.has_open_ticket is not None and self.collaborators.has_open_ticket(): continue   # a turn held on a ticket is not stuck (Log-5)
            now   = self.collaborators.clock.monotonic()
            quiet = now - self.last_frame_at
            threshold = self.settings.held_turn_seconds
            action    = self.get_setting_in_force( "watch.held_turn_action", self.settings.held_turn_action )
            if self.has_open_call() and quiet >= threshold:
                for call_id, ( tool, opened ) in list( self.open_calls.items() ):
                    if call_id in self.held_advised: continue
                    self.held_advised.add( call_id )
                    age = int( now - opened )
                    await self.record( "watch.held_turn", { "call_id": call_id, "tool": tool, "age_seconds": age, "action": action } )
                    self.advise( manager_advice.build_held_call_advice( self.identity.name, tool, age, action ) )
                    if action == manager_advice.INTERRUPT: await self.interrupt( "held_turn" )
            elif launch_outcome.is_quiet_turn( self.state == SessionState.busy, self.has_open_call(), quiet, threshold, self.quiet_advised ):
                self.quiet_advised = True
                await self.record( "watch.held_turn", { "call_id": None, "tool": None, "age_seconds": int( quiet ), "action": action } )
                self.advise( manager_advice.build_quiet_turn_advice( self.identity.name, quiet, action ) )
                if action == manager_advice.INTERRUPT: await self.interrupt( "held_turn" )

    # ------------------------------------------------------------------ interrupt, then respawn

    def end_process_group_now( self, signal_number ):
        """
        Send a signal to the engine's process group.

        Requires:
            - signal_number is a signal number

        Ensures:
            - The signal is sent to the process group when a process is running.
            - A missing or inaccessible process group is ignored.

        Raises:
            - nothing
        """
        if self.process is None: return
        try:    os.killpg( self.process.pid, signal_number )          # start_new_session=True: the group id is the process id
        except ( ProcessLookupError, PermissionError ): pass

    async def end_process_group( self, signal_number ):
        """
        Requires:
            - signal_number is a signal number

        Ensures:
            - the process group is signalled and the process is gone.

        Raises:
            - nothing
        """
        self.end_process_group_now( signal_number )
        if self.process is not None:
            try:    await asyncio.wait_for( self.process.wait(), timeout=self.stop_kill_seconds )
            except asyncio.TimeoutError: pass

    async def interrupt( self, cause, actor=None, hold_seconds=None, reason="" ):
        """
        Interrupt the busy session, signal its process group, and watch for exit.

        Requires:
            - The session state is `busy` and a process is running; otherwise this is a no-op.

        Ensures:
            - Records `session.interrupt` with `cause`, `open_call_id`, and optional `actor` and `hold_seconds`.
            - An `urgent` interrupt with no tool call open keeps `NO_TOOL`, so the next envelope opens with the notice and no tool clause.
            - For an operator interrupt, requeues a `kernel` message naming the interrupted tool and `reason`.
            - Moves the state to `interrupting` and sends SIGINT to the process group.
            - Starts a task to watch process exit via `interrupt_exit.decide_interrupting_step` until exit or timeout kill.
            - Records one `session.interrupt_exit` and respawns on the same conversation once the engine exits.

        Raises:
            - nothing
        """
        if self.state != SessionState.busy or self.process is None: return
        open_call = next( iter( self.open_calls ), None )
        tool      = self.open_calls[ open_call ][ 0 ] if open_call is not None else None
        self.interrupted_tool = tool if tool is not None or cause != "urgent" else NO_TOOL      # an urgent interrupt with no tool open still opens the next turn with the notice
        data = { "cause": cause, "open_call_id": open_call }
        if actor is not None: data[ "actor" ] = actor
        if hold_seconds is not None: data[ "hold_seconds" ] = hold_seconds
        await self.record( "session.interrupt", data, durable=True )
        if cause == "operator":
            where = f" during the tool call `{tool}`" if tool else ""
            text  = f"[kernel {self.get_clock_words()}] Your previous turn was interrupted by the operator{where}." + ( f" {reason}" if reason else "" )
            self.collaborators.inbox.requeue( [ self.build_kernel_message( text ) ] )
            self.interrupted_tool = None
        if cause == quota_turn.QUOTA_EXHAUSTED: self.interrupted_tool = None      # the reopening line speaks for the cut turn
        note = self.collaborators.note_turn_cut if cause == "urgent" else self.collaborators.note_turn_ended
        if note is not None: note()
        await self.set_state( SessionState.interrupting, f"interrupt {cause}" )
        self.signal_at = self.collaborators.clock.monotonic()
        self.end_process_group_now( adapter.INTERRUPT_SIGNAL )
        self.interrupt_task = asyncio.create_task( self.finish_interrupt( open_call ) )

    async def finish_interrupt( self, open_call_id ):
        """
        Waits for the exit, kills at the limit, writes `session.interrupt_exit`, and respawns.

        Requires:
            - open_call_id is None or the id of the tool call the interrupt cut

        Ensures:
            - the process has exited, forced with SIGKILL at the limit
            - `session.interrupt_exit` is written and the session respawned

        Raises:
            - nothing
        """
        limit = self.settings.interrupt_exit_seconds
        while True:
            try:    await asyncio.wait_for( self.exit_event.wait(), timeout=self.tick_seconds )
            except asyncio.TimeoutError: pass
            step = interrupt_exit.decide_interrupting_step( self.collaborators.clock.monotonic() - self.signal_at, self.exited, limit )
            if step == interrupt_exit.WAIT: continue
            forced = step == interrupt_exit.KILL_THEN_RESPAWN
            exit_at = self.collaborators.clock.monotonic()
            if forced:
                self.end_process_group_now( signal.SIGKILL )
                await self.exit_event.wait()
                exit_at = self.collaborators.clock.monotonic()
            await self.record( "session.interrupt_exit", interrupt_exit.build_interrupt_exit_record( self.signal_at, exit_at, forced, open_call_id ), durable=True )
            if self.hold_cause is not None: await self.settle_held()                  # no relaunch into the same refusal
            else: await self.respawn()
            return

    async def respawn( self ):
        """
        Relaunch the engine after process exit and flush queued messages.

        Ensures:
            - The engine is launched again with `--conversation <id>` and the resume is checked.
            - Under `vet` the host's wake lock is held around the launch, and a session closed while the respawn waited for it is not launched.
            - Queued non-kernel messages are written as one turn whose envelope names the cut tool call.

        Raises:
            - nothing
        """
        self.respawn_attempts += 1
        await self.set_state( SessionState.respawning, "process exit" )
        await self.record( "session.respawn", { "conversation_id": self.conversation_id, "attempt": self.respawn_attempts }, durable=True )
        self.process = None
        interrupted_tool, self.interrupted_tool = self.interrupted_tool, None                   # read once: a later respawn names no old interrupt
        if self.is_vetting() and self.collaborators.wake_lock is not None:
            async with self.collaborators.wake_lock():                                  # a dismissal takes this lock too, and a message holds it for its launch
                if self.stopping or self.state == SessionState.closed: return          # a dismissal ended the session while this respawn waited
                outcome = await self.launch( "respawn" )
        else: outcome = await self.launch( "respawn" )
        if outcome != launch_outcome.STARTED or self.state == SessionState.closed: return
        if any( message.kind != "kernel" for message in self.collaborators.inbox.queue ): await self.write_next_turn( interrupted_tool=interrupted_tool )

    # ------------------------------------------------------------------ stop

    async def stop( self, by="cli", drain_seconds=0, term_seconds=None, kill_seconds=None ):
        """
        Stop the session process, record its shutdown, and close the session.

        The kernel's plain stop runs this method for every session at once.
        It passes the drain that is left and its two waits.

        Requires:
            - term_seconds and kill_seconds are both None (`persona stop`'s fixed waits, `stop_term_seconds` and `stop_kill_seconds`)
              or both numbers (the kernel's stop: `kernel stop grace seconds` twice)

        Ensures:
            - A busy engine gets `drain_seconds` to finish; an idle one closes at once.
            - Stdin is closed, then SIGTERM follows after `term_seconds` and SIGKILL after `kill_seconds` more.
            - Writes `session.exited` with `expected: true` and `session.stopped` with `by`, `grace_seconds_used` and `stopped_in_turn`.
            - Sets the session state to closed and cancels any running interrupt or monitor task.
            - Returns `"drained"`, `"cut"`, or `"killed"` for the kernel's stop to count in `kernel.stopped`.
            - `"drained"` means the engine exited on its own, or after finishing its result.
            - `"cut"` means a busy engine did not finish within `drain_seconds`.
            - `"killed"` means SIGKILL was required to end the process group.
            - Sets `stopped_in_turn` True exactly when a busy engine was still in its turn when the drain ran out, whether or not it
              then had to be killed; an idle engine that had to be killed leaves it False (row 291).
            - A drain of 0 has run out at once, so a busy engine is cut and marked (row 385).

        Raises:
            - nothing
        """
        started, busy_at_the_end, needed_the_kill = self.collaborators.clock.monotonic(), False, False
        if term_seconds is None: term_seconds, kill_seconds = self.stop_term_seconds, self.stop_kill_seconds
        self.stopping, self.stopped_in_turn = True, False
        if self.interrupt_task is not None and not self.interrupt_task.done(): self.interrupt_task.cancel()
        if self.process is not None and not self.exited and self.state == SessionState.busy:             # a drain of 0 still cuts (row 385)
            deadline = started + drain_seconds
            while self.state == SessionState.busy and not self.exited and self.collaborators.clock.monotonic() < deadline: await asyncio.sleep( self.tick_seconds )
            busy_at_the_end = self.state == SessionState.busy and not self.exited
        if self.process is not None:
            if not self.exited:
                try:    self.process.stdin.close()
                except Exception: pass
                for number, wait in ( ( signal.SIGTERM, term_seconds ), ( signal.SIGKILL, kill_seconds ) ):
                    try:
                        await asyncio.wait_for( self.exit_event.wait(), timeout=wait )
                        break
                    except asyncio.TimeoutError:
                        self.end_process_group_now( number )
                        if number == signal.SIGKILL: needed_the_kill = True
            await self.exit_event.wait()
            await self.record_exit( True )
        outcome, self.stopped_in_turn = decide_stop_outcome( busy_at_the_end, needed_the_kill )   # the reference's one decision (row 291)
        await self.record( "session.stopped", { "by": by, "grace_seconds_used": round( self.collaborators.clock.monotonic() - started, 2 ),
                                                "stopped_in_turn": self.stopped_in_turn }, durable=True )   # the row's own word, so the log alone tells a cut turn
        await self.set_state( SessionState.closed, "persona stop" )
        if self.monitor_task is not None: self.monitor_task.cancel()
        return outcome
