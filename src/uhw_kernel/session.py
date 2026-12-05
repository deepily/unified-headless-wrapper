"""Session: one engine process of one persona, its frame pump, its queue and its state table (Phase 1 spec, Section 6).

One `Session` owns one persona's process. It spawns the engine, decides the launch once (started, refused, silent or
waiting), pumps the frames and the standard error through the session log, queues what arrives while a turn runs and
writes it as one envelope at the result, interrupts by signal and respawns on the same conversation, watches for a held
or quiet turn, and measures context pressure from the usage of each model call.

At each result the reply is shaped by the pyramid (`parse_pyramid`, then `finalize_pyramid`), written down as `voice.result`,
posted to Lupin through `post_reply` and its answer written down as `voice.posted` (phase 4, Section D). What is not built
here: the idle row's turn-end decision (a later stage). Settings arrive in `SessionSettings`; every collaborator (the log, the writers, the envelope builder) is
handed in through `SessionCollaborators`, so this module imports nothing from lupin and reads no file of settings.
Standard library only.
"""
import asyncio
import json
import os
import signal
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime

from uhw_kernel import deferred_wake, interrupt_exit, launch_mode, launch_outcome, manager_advice, notifications, pyramid, reported_model, turn_end
from uhw_kernel.context_window_lookup import find_context_window, should_narrate_unknown_window
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.events import InboundMessage, SessionState
from uhw_kernel.inbox import build_block
from uhw_kernel.launch import build_format_rules_version
from uhw_kernel.persona_name import get_display_name
from uhw_kernel.lifecycle import build_crash_block, build_kernel_block, discard_partial_line
from uhw_kernel.redaction import redact

LINE_LIMIT          = 2 ** 24      # tool-output frames blow past asyncio's 64 KiB default line limit; spec: 16 MiB
STOP_TERM_SECONDS   = 10           # `persona stop`: close stdin, SIGTERM after this long, SIGKILL after STOP_KILL_SECONDS more
STOP_KILL_SECONDS   = 5
TICK_SECONDS        = 0.5          # how often the watch looks at a busy turn
STDERR_KEPT_LINES   = 200
MEMENTO_REQUEST     = "Your engine compacted its context. At your next safe checkpoint, write your memento (memento_io.py write --slot io)."

DISPOSITION_WRITTEN  = "written"      # the message went to the engine as a turn
DISPOSITION_QUEUED   = "queued"       # it waits for the result, the respawn or the launch
DISPOSITION_DEFERRED = "deferred"     # the launch is refused or silent: the message is kept until `allow_launch()`
DISPOSITION_DUPLICATE = "duplicate"   # the inbox has seen this notification: it is dropped and `inbox.duplicate` written
POSTED_RESULTS        = ( "success", "error" )   # an `interrupted` result is the kernel's own signal and is not posted


@dataclass
class SessionIdentity:
    """
    Who this session is for. `persona_id` and `manager_id` are what `manager_advice.advise_manager` reads. The persona's name is
    not held: `name` computes it from `voice_persona` and `role` under the settings `read_settings()` gives at that moment
    (control API contract spec, amendment of 2026-12-04, row 199, ruling 2).
    """
    persona_id         : str
    role               : str
    manager_id         : str | None          # None for a persona with no manager
    engine             : str                 # agy | jetski
    model_requested    : str                 # the manifest's `model:` line as spelled
    workspace          : str | None  = None
    is_new             : bool        = False # a new persona whose first launch this is (a refusal then closes it)
    on_resume_mismatch : str         = "close"       # close | continue (the manifest's word)
    conversation_id    : str | None  = None  # the conversation to resume, None for a fresh one
    environment        : dict | None = None  # added to the engine's environment
    engine_version     : str | None  = None
    kit_commit         : str | None  = None
    mandates_sha256    : str | None  = None
    voice_persona      : str | None  = None  # the registry row's name field, in key form; None gives the role
    read_settings      : object      = None  # () -> the settings in force (lupin's pairs), or None for none

    @property
    def name( self ):
        """Ensures: the persona's display name for a line written now (`persona_name.get_display_name`)."""
        return get_display_name( self.voice_persona, self.role, self.read_settings() if self.read_settings is not None else None )


@dataclass( frozen=True )
class PressureSettings:
    """Context exhaustion spec, Sections 4 and 5. Every value comes from the kernel's settings and the persona's manifest."""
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
    """The three arguments of `pyramid.finalize_pyramid` the kernel's start resolves (voice-out spec, Sections 4 and 5; row 216, ruling 14)."""
    lupin_root                 : str | None    # `LUPIN_ROOT`, under which `io/tmp` and `io/write-ups` hold the documents
    documents_enabled          : bool          # what `kernel voice out documents` resolved to at the start
    spill_threshold_characters : int           # `kernel voice out abstract spill characters`


VOICE_OUT_DOCUMENTS_OFF = VoiceOutSettings( None, False, 1 )      # no document is written and nothing spills


@dataclass( frozen=True )
class SessionSettings:
    """What the session reads from the kernel's settings and the manifest; no value has a default here but `voice_out`, whose None is documents off."""
    held_turn_seconds       : int           # `kernel watch held turn seconds`
    held_turn_action        : str           # the manifest's `watch.held_turn_action`: advise | interrupt
    interrupt_exit_seconds  : int           # `kernel interrupt exit seconds`
    launch_opening_seconds  : int           # `kernel launch opening seconds`
    stderr_lines_per_minute : int           # `kernel log stderr lines per minute`
    pressure                : PressureSettings
    voice_out               : VoiceOutSettings | None = None


@dataclass
class SessionCollaborators:
    """
    What the session is handed.

    log:                object with `append( kind, data, turn_id=None, durable=False )` returning an awaitable (a SessionLog)
    clock:              object with `time()` and `monotonic()`
    inbox:              the persona's `inbox.Inbox`: the one queue, the ledger and the envelope's grammar
    build_launch:       `( conversation_id ) -> launch.Launch`: `engine_argv` (the engine's own line, whose first word the snap check reads),
                        `command` (that line inside the persona's scope when a memory cap is set) and `environment`
    zone:               the application's `ZoneInfo` (`app timezone`): every clock the session writes or hands a builder is on it
    write_block:        `( manager_id, block, wakes )`, queues a block that is not urgent in a manager's inbox
    post_card:          `( card, *, persona_id, level, word )`, posts one card to the human; the keywords are what the source
                        knows of the card, written into its `advice.undelivered` if it is not delivered (`card_poster.CardPoster`)
    write_record:       `( name, fields )`, writes one record to the kernel's log (`advice.undelivered`)
    write_row:          `( fields )`, updates the persona's registry row
    post_alert:         `( text )`, posts an alert naming the persona (a resume mismatch, a crash)
    get_rider:          optional `() -> dict | None`, the rider (`prepend`, `append`, `rider_version`) of the next envelope
    send_receipt:       optional `( messages )` (may be a coroutine), the receipt that follows the ledger and the log's sync
    request_respin:     optional `( persona_id, trigger )`, the re-spin handshake's door
    read_kills_at_engine_end: optional `( process )`, called the instant that engine process has ended: reads its scope's
                        `memory.events` once, by path, and tells a rise no other reader told (host capacity spec, row 206)
    is_kill_told:       optional `( process ) -> bool`, whether a memory kill of that process's launch has been told
    post_reply:         optional `async ( message, abstract ) -> ( status, reply )`, the reply's post to Lupin with the URL, the key,
                        the owner's address, the persona's sender and the time limit bound in (`notifications.build_reply_poster`);
                        None posts nothing and writes no `voice.posted`
    is_idle_card_on:    optional `() -> bool`, the switch `kernel turn end idle card`; None is off (TurnEnd-7, the idle card)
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
    send_receipt             : object = None
    request_respin           : object = None
    read_kills_at_engine_end : object = None
    is_kill_told             : object = None
    post_reply               : object = None
    is_idle_card_on          : object = None


def compute_occupancy( usage ):
    """
    Requires: usage is the `usage` dictionary of an `agent_response` DONE step (Jetski family)
    Ensures: the prompt size of that model call, `input_tokens + cache_read_tokens`, never a cumulative figure; a missing
             `cache_read_tokens` is zero cached tokens
    """
    return usage[ "input_tokens" ] + usage.get( "cache_read_tokens", 0 )


def select_pressure_lines( ceiling_tokens, settings ):
    """Ensures: ( notice ratio, respin ratio ) for a window of that ceiling: the class by the boundary, the manifest's respin ratio first."""
    size_class = "1m" if ceiling_tokens >= settings.class_boundary_tokens else "200k"
    respin     = settings.respin_ratio_override if settings.respin_ratio_override else settings.respin_ratio[ size_class ]
    return settings.notice_ratio[ size_class ], respin


class Session:
    """One persona's engine process; see the module's docstring."""

    def __init__( self, identity, settings, collaborators, turn_count=0, tick_seconds=TICK_SECONDS,
                  stop_term_seconds=STOP_TERM_SECONDS, stop_kill_seconds=STOP_KILL_SECONDS ):
        """
        Requires: identity is a SessionIdentity, settings a SessionSettings, collaborators a SessionCollaborators;
                  turn_count is the persona's turn counter as the registry row holds it; tick_seconds, stop_term_seconds and
                  stop_kill_seconds are the spec's fixed numbers (0.5, 10, 5), given here so a test can shorten them
        """
        self.identity          = identity
        self.settings          = settings
        self.collab            = collaborators
        self.tick_seconds      = tick_seconds
        self.stop_term_seconds = stop_term_seconds
        self.stop_kill_seconds = stop_kill_seconds
        self.state             = SessionState.idle
        self.turn_id           = turn_count
        self.in_flight         = []                # the messages of the turn written and not yet answered
        self.process           = None
        self.conversation_id   = identity.conversation_id
        self.launch_blocked    = None              # None, or the outcome (REFUSED | SILENT) whose deferral `allow_launch()` lifts
        self.stopping          = False
        self.respawn_attempts  = 0
        self.launched_at       = None
        self.signal_at         = None
        self.interrupted_tool  = None
        self.tasks             = []
        self.monitor_task      = None
        self.interrupt_task    = None
        self.reading           = reported_model.begin_launch()
        self.unmeasured_noted  = False
        self.episode           = None              # the idle episode: { began_with_voice, idle, carded }; see `begin_episode`
        self.reset_launch_state()

    # ------------------------------------------------------------------ small helpers

    def reset_launch_state( self ):
        """Ensures: everything that belongs to one launch is cleared."""
        self.saw_opening_frame   = False
        self.launch_outcome      = launch_outcome.WAITING
        self.permission_sentence = None
        self.exited              = False
        self.exit_code           = None
        self.exit_event          = asyncio.Event()
        self.launch_signal       = asyncio.Event()
        self.standard_error      = []
        self.result_error        = None
        self.open_calls          = {}
        self.last_frame_at       = None
        self.turn_started_at     = None
        self.quiet_advised       = False
        self.held_advised        = set()
        self.usage_arrived       = False
        self.last_result_frame   = False
        self.crossed             = set()
        self.last_occupancy      = None
        self.respawned_recently  = True
        self.window_noted        = False
        self.mismatch_close      = False
        self.stderr_window_start = None
        self.stderr_in_window    = 0
        self.stderr_dropped      = 0
        self.reading             = reported_model.begin_launch()
        self.pumps               = []

    async def record( self, kind, data, durable=False ):
        """Ensures: one record is handed to the session log and awaited."""
        await self.collab.log.append( kind, data, turn_id=self.turn_id if self.turn_id else None, durable=durable )

    async def set_state( self, new_state, reason ):
        """Ensures: `session.state { from, to, reason }` is written and the state changed."""
        if new_state == self.state: return
        old, self.state = self.state, new_state
        await self.record( "session.state", { "from": old.value, "to": new_state.value, "reason": reason } )
        await self.write_row( { "state": new_state.value } )

    def get_now( self ):
        """Ensures: the present time as an aware datetime in the application's zone."""
        return datetime.fromtimestamp( self.collab.clock.time(), self.collab.zone )

    def get_clock_words( self ):
        """Ensures: the `HH:MM:SS` of a manager's block head."""
        return self.get_now().strftime( "%H:%M:%S" )

    def advise( self, advice ):
        """Ensures: the manager gets a block (not urgent) and the human a card, through the writers the session was handed."""
        return manager_advice.advise_manager( self.identity, advice.level, advice.word, advice.body, hhmmss=self.get_clock_words(),
                                              write_block=self.collab.write_block, post_card=self.collab.post_card,
                                              write_record=self.collab.write_record )

    def build_kernel_message( self, text ):
        """Requires: text is a finished block (`lifecycle.build_kernel_block`), which the inbox returns as it stands.
        Ensures: a `kernel` inbound message for this persona, not urgent."""
        return InboundMessage( self.identity.persona_id, f"kernel-{uuid.uuid4().hex[ :8 ]}", "kernel", None, text, False, self.collab.clock.time() )

    def describe_open_call( self ):
        """Ensures: the oldest open tool call as `{ call_id, tool, age_seconds }`, or None when no call is open (computed at read time; the registry is not written per tool event)."""
        if not self.open_calls: return None
        call_id, ( tool, opened ) = next( iter( self.open_calls.items() ) )
        return { "call_id": call_id, "tool": tool, "age_seconds": int( self.collab.clock.monotonic() - opened ) }

    def has_open_call( self ):
        """Ensures: True while a tool call is open."""
        return len( self.open_calls ) > 0

    # ------------------------------------------------------------------ launch

    async def start( self ):
        """
        Ensures: the engine is launched and the launch decided; the watch is running.
        Returns: the launch outcome (STARTED, REFUSED or SILENT)
        Raises: RuntimeError for a snap binary (D34)
        """
        self.monitor_task = asyncio.create_task( self.watch_turn() )
        return await self.launch( "start" )

    async def launch( self, reason ):
        """
        Requires: no process is running and the launch is not blocked
        Ensures:
            - the process is spawned in its own process group and `session.spawned` is written
            - the launch is decided once, by `launch_outcome.decide_launch_outcome` (the first answer that is not waiting
              stands): started leaves the state idle (then busy if a message waits); refused or silent ends the process,
              writes `session.launch_refused` or `session.launch_silent` (never both), tells the manager and blocks the launch
        Returns: the outcome
        """
        launch  = self.collab.build_launch( self.conversation_id )
        command = launch.command
        adapter.refuse_snap_binary( launch.engine_argv[ 0 ] )                      # the engine, not `systemd-run` when the scope wraps it
        self.reset_launch_state()
        environment = { **os.environ, "NO_COLOR": "1", **launch.environment, **( self.identity.environment or {} ) }
        self.process = await asyncio.create_subprocess_exec( *command, cwd=self.identity.workspace, stdin=asyncio.subprocess.PIPE,
                                                             stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                                                             start_new_session=True, limit=LINE_LIMIT, env=environment )
        self.launched_at = self.collab.clock.monotonic()
        await self.record( "session.spawned", { "argv": command, "environment_keys": sorted( environment ), "workspace": self.identity.workspace,
                                                 "conversation_id_requested": self.conversation_id, "kit_commit": self.identity.kit_commit,
                                                 "mandates_sha256": self.identity.mandates_sha256, "engine_version": self.identity.engine_version,
                                                 "model_requested": self.identity.model_requested }, durable=True )
        self.pumps = [ asyncio.create_task( self.pump_standard_output( self.process ) ),
                       asyncio.create_task( self.pump_standard_error( self.process ) ) ]
        self.tasks.append( asyncio.create_task( self.watch_process( self.process, self.pumps ) ) )
        outcome = await self.await_launch_outcome()
        self.launch_outcome = outcome
        if outcome == launch_outcome.STARTED:
            await self.set_state( SessionState.idle, "launch started" )
            if self.mismatch_close:
                await self.end_process_group( signal.SIGKILL )
                await self.set_state( SessionState.closed, "resume mismatch" )
                return outcome
            await self.write_row( { "spawn": { "status": "spawned" } } )
            return outcome
        await self.decide_failed_launch( outcome )
        return outcome

    async def await_launch_outcome( self ):
        """Ensures: the first outcome that is not WAITING: started, refused (the process ended without an opening frame, or the
        frame's permission word is refused) or silent (the launch clock ran out)."""
        limit = self.settings.launch_opening_seconds
        while True:
            elapsed = self.collab.clock.monotonic() - self.launched_at
            outcome = launch_outcome.decide_launch_outcome( self.saw_opening_frame, self.exited, elapsed, limit )
            if self.permission_sentence is not None and not self.saw_opening_frame: outcome = launch_outcome.REFUSED
            if launch_outcome.is_decided( outcome ): return outcome
            try:    await asyncio.wait_for( self.launch_signal.wait(), timeout=max( 0.0, limit - elapsed ) )
            except asyncio.TimeoutError: pass
            self.launch_signal.clear()

    async def decide_failed_launch( self, outcome ):
        """Ensures: one record, one line to the manager, the process ended, no crash counted, the launch blocked until `allow_launch()`."""
        name   = self.identity.name
        reason = launch_outcome.get_reason( outcome )
        if outcome == launch_outcome.REFUSED:
            exit_code = None if self.permission_sentence is not None else self.exit_code
            sentence  = self.permission_sentence if self.permission_sentence is not None else launch_outcome.read_engine_sentence( self.result_error, self.standard_error )
            await self.end_process_group( signal.SIGKILL )
            await self.record( launch_outcome.LAUNCH_REFUSED, { "exit_code": exit_code, "error": sentence, "model_requested": self.identity.model_requested }, durable=True )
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
            return
        self.process        = None
        self.launch_blocked = outcome
        await self.record( "session.resume_deferred", { "reason": reason }, durable=True )
        self.advise( deferral_advice )
        await self.set_state( SessionState.idle, f"launch {outcome}" )

    async def write_row( self, fields ):
        """Ensures: the registry row is updated through the writer the session was handed."""
        result = self.collab.write_row( fields )
        if asyncio.iscoroutine( result ): await result

    async def allow_launch( self ):
        """
        Ensures: a session whose launch was refused or silent no longer holds that fact, and the next pass starts its engine for the
                 kept message; called on a session that holds no such deferral it starts no engine and writes no record
        Returns: True when a deferral was lifted
        """
        if self.launch_blocked is None: return False
        self.launch_blocked = None
        if self.collab.inbox.queue and self.process is None:
            await self.start_for_queue()
        return True

    async def start_for_queue( self ):
        """Ensures: the engine is launched for the messages that wait and, once started, they are written as one turn."""
        outcome = await self.launch( "message" )
        if outcome == launch_outcome.STARTED and self.state == SessionState.idle and self.collab.inbox.queue:
            await self.write_next_turn()

    # ------------------------------------------------------------------ inbound messages

    async def deliver( self, message, via="live" ):
        """
        Requires: message is an InboundMessage; via is `live` or `pull`
        Ensures (the state table, Phase 1 spec Section 6; the one queue is the inbox's):
            - a notification the inbox has seen is dropped and `inbox.duplicate` written
            - idle: write a turn and go busy (the engine is launched first when none runs)
            - busy or awaiting_human, not urgent: queue (this family takes no input mid-turn)
            - busy, urgent: SIGINT to the process group, go interrupting; the inbox puts it ahead of every other message that is
              not urgent and behind earlier urgent ones
            - interrupting, respawning: queued
            - closed: nothing is written; the message is queued
            - a refused or silent launch not yet allowed: the message is kept at the head of the queue
        Returns: DISPOSITION_WRITTEN, DISPOSITION_QUEUED, DISPOSITION_DEFERRED or DISPOSITION_DUPLICATE
        """
        if not self.collab.inbox.receive( message, via ): return DISPOSITION_DUPLICATE
        self.begin_episode( message )
        if self.state == SessionState.closed: return DISPOSITION_QUEUED
        if self.launch_blocked is not None: return DISPOSITION_DEFERRED
        if self.state == SessionState.idle:
            if self.process is None:
                await self.start_for_queue()
                if self.launch_blocked is not None: return DISPOSITION_DEFERRED
                return DISPOSITION_WRITTEN if self.state == SessionState.busy else DISPOSITION_QUEUED
            return DISPOSITION_WRITTEN if await self.write_next_turn() else DISPOSITION_QUEUED
        if message.urgent and self.state == SessionState.busy:
            await self.interrupt( "urgent" )
        return DISPOSITION_QUEUED

    async def write_next_turn( self, interrupted_tool=None ):
        """
        Ensures:
            - everything the inbox holds is written to the engine as one envelope (one turn) and the state is busy
            - order: stdin write, then the ledger append (`Inbox.acknowledge`), then the wait for the log's sync of every
              `inbox.written`, then the receipt; the messages are kept in `in_flight` until the result
            - a write that fails (a broken pipe) puts the messages back at the head of the inbox's queue, acknowledges nothing, and
              does not go busy
        Returns: True when a turn was written
        """
        inbox = self.collab.inbox
        rider = self.collab.get_rider() if self.collab.get_rider is not None else None
        taken = inbox.take_envelope( interrupted_tool, rider )
        if taken is None: return False
        text, messages = taken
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
        self.in_flight = messages
        now = self.collab.clock.monotonic()
        self.turn_started_at = self.last_frame_at = now
        self.quiet_advised   = False
        self.usage_arrived   = False
        self.last_result_frame = False
        await self.set_state( SessionState.busy, "turn written" )
        await self.write_row( { "last_turn_at": self.collab.clock.time(), "turn_count": self.turn_id } )
        written = inbox.acknowledge( messages, self.turn_id, rider )
        pending = [ future for future in ( written or [] ) if future is not None ]
        if pending: await asyncio.gather( *pending )
        if self.collab.send_receipt is not None:
            result = self.collab.send_receipt( messages )
            if asyncio.iscoroutine( result ): await result
        return True

    # ------------------------------------------------------------------ the pumps

    async def pump_standard_output( self, process ):
        """Reads the engine's stdout, one frame to a line, until the stream ends."""
        while True:
            try:    line = await process.stdout.readline()
            except ValueError: continue                               # a line past LINE_LIMIT is dropped
            if not line: return
            try:    frame = json.loads( line )
            except json.JSONDecodeError: continue
            if isinstance( frame, dict ): await self.handle_frame( frame, len( line ) )

    async def pump_standard_error( self, process ):
        """Reads the engine's stderr line by line into `engine.stderr` records, capped per minute (log spec, Section 5.4)."""
        while True:
            try:    raw = await process.stderr.readline()
            except ValueError: continue
            if not raw: break
            line = raw.decode( errors="replace" ).rstrip( "\n" )
            self.standard_error.append( line )
            del self.standard_error[ :-STDERR_KEPT_LINES ]
            now = self.collab.clock.monotonic()
            if self.stderr_window_start is None or now - self.stderr_window_start >= 60:
                await self.flush_stderr_window()
                self.stderr_window_start, self.stderr_in_window = now, 0
            self.stderr_in_window += 1
            if self.stderr_in_window <= self.settings.stderr_lines_per_minute: await self.record( "engine.stderr", { "line": line } )
            else:                                                              self.stderr_dropped += 1
        await self.flush_stderr_window()

    async def flush_stderr_window( self ):
        """Ensures: one `log.truncated` for the dropped lines of the window that just ended, if any."""
        if self.stderr_dropped:
            await self.record( "log.truncated", { "stream": "stderr", "dropped": self.stderr_dropped, "window_started_at": self.stderr_window_start } )
            self.stderr_dropped = 0

    async def watch_process( self, process, pumps ):
        """Waits for the process and both pumps; then marks the launch's exit and handles an exit nobody asked for. The scope's
        kill count is read the instant the process has ended, before the pumps drain: the scope may be gone a second later."""
        await process.wait()
        if self.collab.read_kills_at_engine_end is not None: self.collab.read_kills_at_engine_end( process )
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
        """Ensures: `session.exited { code, signal, expected }`, a negative exit code being the signal that ended the process."""
        code = self.exit_code
        await self.record( "session.exited", { "code": code if code is not None and code >= 0 else None,
                                               "signal": -code if code is not None and code < 0 else None, "expected": expected }, durable=True )

    async def handle_exit( self ):
        """A process that ended on its own after its launch started: `session.exited`, and, when a turn was open with no result,
        `session.crashed`, the row's crash fields, and a crash block at the head of the inbox's queue, which opens the next turn
        with the message the crash cut (the kernel repeats the text and never re-runs the turn)."""
        in_turn = self.state in ( SessionState.busy, SessionState.awaiting_human )
        crashed = in_turn and not self.last_result_frame
        await self.record_exit( False )
        if crashed:
            oom_killed = self.collab.is_kill_told is not None and self.collab.is_kill_told( self.process )     # told by the time the crash is recorded
            await self.record( "session.crashed", { "exit_code": self.exit_code, "signal": None, "oom_killed": oom_killed, "in_turn": True,
                                                     "turn_id": self.turn_id, "uptime_seconds": round( self.collab.clock.monotonic() - self.launched_at, 2 ) }, durable=True )
            self.collab.post_alert( f"{self.identity.name}'s engine process ended during a turn." )
            now         = self.collab.clock.time()
            interrupted = "\n\n".join( build_block( message, now, self.collab.zone ) for message in self.in_flight if message.kind != "kernel" ) or None
            reason      = f"exit {self.exit_code}" if self.exit_code is not None and self.exit_code >= 0 else f"signal {-self.exit_code}"
            self.collab.inbox.requeue( [ self.build_kernel_message( build_crash_block( self.get_now(), reason, interrupted ) ) ] )
            await self.write_row( { "crashed_at": now, "resume_reason": "crash", "interrupted_block": { "text": interrupted }, "process_id": None } )
        self.in_flight = []
        self.process = None
        self.open_calls.clear()
        await self.set_state( SessionState.idle, "process exit" )

    async def adopt( self, process, state, buffered=b"" ):
        """
        Reattach to an engine that outlived a kernel restart (kernel lifecycle spec, Section 3).

        Requires:
            - process answers like an asyncio subprocess: `pid`, `stdin`, `stdout` and `stderr` streams, `returncode` and `wait()`
              (the start builds it from the descriptors systemd handed back)
            - state is the row's state (`idle` or `busy`); buffered is what was read from the pipe before the pumps started
        Ensures:
            - the buffered bytes are cut through their first newline (`lifecycle.discard_partial_line`), the whole lines after it are
              handled as frames, and `session.reattached { discarded_bytes, state }` is written
            - the launch counts as started: the opening frame is not asked for again, the state is the row's, the pumps run
        """
        self.reset_launch_state()
        self.process = process
        self.launched_at = self.collab.clock.monotonic()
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

    async def handle_frame( self, frame, byte_count ):
        """Ensures: the frame is logged as `engine.frame`, then each event it carries is acted on."""
        self.last_frame_at = self.collab.clock.monotonic()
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
        """Ensures: the session's state and records follow the event."""
        if event.kind == "init":
            await self.handle_opening_frame( event, frame )
        elif event.kind == "tool_start":
            self.open_calls[ adapter.get_call_id( frame ) or event.text ] = ( event.text, self.collab.clock.monotonic() )
        elif event.kind == "tool_end":
            self.open_calls.pop( adapter.get_call_id( frame ) or event.text, None )
        elif event.kind == "usage":
            self.usage_arrived = True
            await self.assess_pressure( event.raw )
        elif event.kind == "compacted":
            await self.handle_compaction( self.last_occupancy, None, True, event.raw.get( "duration_seconds" ) )
        elif event.kind == "result":
            await self.handle_result( event )

    async def handle_opening_frame( self, event, frame ):
        """The `init` frame: a refused permission word is no opening frame; a resumed conversation is checked; else the persona is ready."""
        if launch_outcome.is_decided( self.launch_outcome ) or self.saw_opening_frame: return
        if launch_mode.is_refused_for_permission( frame ):
            self.permission_sentence = launch_mode.build_permission_sentence( frame )
            self.launch_signal.set()
            return
        requested = self.conversation_id
        if requested and event.conversation_id != requested:
            action = "continue" if self.identity.on_resume_mismatch == "continue" else "close"
            await self.record( "session.resume_mismatch", { "requested": requested, "got": event.conversation_id, "action": action }, durable=True )
            self.collab.post_alert( f"{self.identity.name} asked for conversation {requested} and the engine started {event.conversation_id}." )
            if action == "close": self.mismatch_close = True
        if not self.mismatch_close and event.conversation_id: self.conversation_id = event.conversation_id
        self.saw_opening_frame = True
        self.launch_signal.set()

    async def handle_result( self, event ):
        """The result frame: the reply shaped, written down and posted (`voice_out`), then idle, and the queue written as the next turn."""
        self.last_result_frame = True
        self.in_flight = []
        self.open_calls.clear()
        if event.conversation_id and not self.mismatch_close: self.conversation_id = event.conversation_id
        if event.status != "success": self.result_error = event.text
        if launch_outcome.is_unmeasured( True, self.usage_arrived, self.reading.model, self.unmeasured_noted ):
            self.unmeasured_noted = True
            await self.record( launch_outcome.PRESSURE_UNMEASURED, { "turn_id": self.turn_id } )
        if not launch_outcome.is_decided( self.launch_outcome ): return           # a result before any opening frame is a refused launch's
        if event.status in POSTED_RESULTS: await self.voice_out( event.text or "" )
        if self.state == SessionState.interrupting: return                       # the process is about to exit
        await self.set_state( SessionState.idle, "result" )
        if self.collab.inbox.queue:                                               # TurnEnd-1: the next turn starts, and no verdict is taken
            await self.write_next_turn()
            return
        await self.post_idle_card()

    def begin_episode( self, message ):
        """
        Requires: message was received by the inbox (not a duplicate)
        Ensures : a message that is not the kernel's and arrives when no idle episode is open, or after the last one reached idle,
                  begins a new episode, which `began_with_voice` records for the message's kind; a message that arrives while the
                  episode is still running does not change where it began (the policy's Section 7)
        """
        if message.kind == "kernel": return
        if self.episode is None or self.episode[ "idle" ]:
            self.episode = { "began_with_voice": message.kind == "voice", "idle": False, "carded": False }

    async def post_idle_card( self ):
        """
        Requires: the result has been handled, the state is idle and the inbox's queue is empty
        Ensures : the episode is marked idle; when the switch is on, the episode began with a `voice` block, no card has been posted
                  in it and the verdict is `not_owed` or `honored`, one card at priority low is posted and `turn_end.idle_card`
                  written; a repeat idle in the same episode posts nothing. There is no task store yet: nothing is owed, and the
                  verdict is the policy's own rule on an empty one (the store's reading is phase 6's)
        """
        episode = self.episode
        if episode is None: return
        episode[ "idle" ] = True
        if episode[ "carded" ] or not episode[ "began_with_voice" ]: return
        if self.collab.is_idle_card_on is None or not self.collab.is_idle_card_on(): return
        decision = turn_end.decide_turn_end( turn_end.TurnEndState( queue_length=0, verdict=turn_end.OwedVerdict(), hold=None,
                                                                    pokes_this_tick=0, now=self.collab.clock.time() ) )
        if decision.outcome not in ( turn_end.NOT_OWED, turn_end.HONORED ): return
        episode[ "carded" ] = True
        card = manager_advice.build_human_card( manager_advice.INFO, f"{self.identity.name} is idle: nothing is owed." )
        self.collab.post_card( card, persona_id=self.identity.persona_id, level=manager_advice.INFO, word="idle_card" )
        await self.record( "turn_end.idle_card", { "outcome": decision.outcome } )

    # ------------------------------------------------------------------ voice out

    def finalize_reply( self, reply ):
        """
        Requires: reply is a ResponsePyramid from `parse_pyramid`
        Ensures : ( the pyramid after `finalize_pyramid` under the session's `voice_out`, the abstract's length after `redact()`
                  and before the spill ); a document that cannot be written leaves the reply as documents off would, its cause
                  on standard error
        """
        voice          = self.settings.voice_out if self.settings.voice_out is not None else VOICE_OUT_DOCUMENTS_OFF
        abstract_chars = len( redact( reply.abstract ) ) if reply.abstract is not None else 0
        today          = datetime.fromtimestamp( self.collab.clock.time(), self.collab.zone ).date()
        kept           = ( reply.abstract, reply.document, reply.document_mode )
        try:
            return pyramid.finalize_pyramid( reply, self.identity.persona_id, voice.lupin_root, voice.documents_enabled,
                                             voice.spill_threshold_characters, today ), abstract_chars
        except OSError as error:                                                  # the start checked the folders; one vanished since
            print( f"{self.identity.name}: the reply's document was not written: {type( error ).__name__}: {error}", file=sys.stderr )
            reply.abstract, reply.document, reply.document_mode = kept
            return pyramid.finalize_pyramid( reply, self.identity.persona_id, None, False, 1, today ), abstract_chars

    async def voice_out( self, text ):
        """
        Requires: text is the result's final response, or an empty text
        Ensures : the reply repaired and finalized; one `voice.result`; then, when `post_reply` is set, one post to Lupin and one
                  `voice.posted` holding its answer as given. A failed post (no answer, an answer outside 200 to 299, or a
                  refusal of its fields) raises nothing and is not sent again
        """
        reply, abstract_chars = self.finalize_reply( pyramid.parse_pyramid( text ) )
        rider = self.collab.get_rider is not None and self.collab.get_rider() is not None
        await self.record( "voice.result", notifications.build_voice_result( reply, self.identity.engine, self.identity.model_requested,
                                                                             self.identity.persona_id, build_format_rules_version(), rider, abstract_chars ) )
        if self.collab.post_reply is None: return
        message, abstract = notifications.build_spoken_message( reply ), notifications.build_posted_abstract( reply )
        try:
            status, answer = await self.collab.post_reply( message, abstract )
        except Exception as error:                                                # a post never ends the session
            print( f"{self.identity.name}: the reply was not posted: {type( error ).__name__}: {error}", file=sys.stderr )
            status, answer = None, None
        await self.record( "voice.posted", notifications.build_voice_posted( status, answer, message, abstract, reply.document_mode ) )

    # ------------------------------------------------------------------ the model's name and pressure

    async def report_model( self, name, source ):
        """
        Requires: name is a model name read from `source`, one of reported_model.SOURCES (a hook payload's `modelName`, say)
        Ensures: only the engine's own report counts (`is_report`); the first one is held for the launch and written as
                 `session.model_reported`, a later other name as `session.model_changed`; a first name with no row writes
                 `pressure.window_unknown` once
        Raises: ValueError for an engine or a source outside reported_model's tables (a fault in the caller's code)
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
        Requires: usage is the `usage` of an `agent_response` DONE step
        Ensures (context exhaustion spec, Section 5):
            - the persona's `pressure` row is { ratio, status, measured_at }; `unknown` with a null ratio before the engine has
              reported its model and for a model with no row
            - one `watch.pressure` per upward crossing of each line; at the respin line the manager gets its line and, under
              action `respin`, `respin.requested { trigger: pressure }` is written and the door is told
            - a drop of more than the configured fraction with no respawn between two model calls is an implicit compaction
        """
        settings = self.settings.pressure
        row      = find_context_window( settings.context_windows, self.identity.engine, self.reading.model )
        if row is None:
            await self.write_row( { "pressure": { "ratio": None, "status": "unknown", "measured_at": self.collab.clock.time() } } )
            return
        occupancy = compute_occupancy( usage )
        ratio     = occupancy / row.ceiling_tokens
        notice, respin = select_pressure_lines( row.ceiling_tokens, settings )
        status = "over_budget" if ratio >= respin else "notice" if ratio >= notice else "ok"
        await self.write_row( { "pressure": { "ratio": ratio, "status": status, "measured_at": self.collab.clock.time() } } )
        previous = self.last_occupancy
        if previous and not self.respawned_recently and occupancy < previous * ( 1 - settings.compaction_drop_fraction ):
            await self.handle_compaction( previous, occupancy, False, None )
        self.last_occupancy, self.respawned_recently = occupancy, False
        for line, threshold in ( ( "notice", notice ), ( "respin", respin ) ):
            if ratio < threshold or line in self.crossed: continue
            self.crossed.add( line )
            action = settings.action if line == "respin" else "none"
            await self.record( "watch.pressure", { "occupancy_tokens": occupancy, "window_tokens": row.window_tokens, "ceiling_tokens": row.ceiling_tokens,
                                                    "ratio": round( ratio, 4 ), "line": line, "action": action, "model": self.reading.model,
                                                    "source": "step_update" } )
            if line != "respin": continue
            if action == "respin":
                await self.record( "respin.requested", { "request_id": uuid.uuid4().hex[ :8 ], "attempt": 1, "trigger": "pressure" }, durable=True )
                if self.collab.request_respin is not None: self.collab.request_respin( self.identity.persona_id, "pressure" )
            self.advise( manager_advice.build_pressure_advice( self.identity.name, ratio, row.ceiling_tokens, action ) )

    async def handle_compaction( self, before, after, explicit, stall_seconds ):
        """Ensures: `watch.compacted`, the lines re-armed, a `kernel` memento request queued for the next envelope, the manager told,
        and an interrupt only where the manifest says `compaction_action: interrupt`."""
        await self.record( "watch.compacted", { "before_tokens": before, "after_tokens": after, "explicit": explicit, "stall_seconds": stall_seconds } )
        self.crossed.clear()
        self.collab.inbox.receive( self.build_kernel_message( build_kernel_block( self.get_now(), "memento", MEMENTO_REQUEST ) ), "live" )
        self.advise( manager_advice.build_compaction_advice( self.identity.name ) )
        if self.settings.pressure.compaction_action == "interrupt" and self.state == SessionState.busy:
            await self.interrupt( "pressure_compaction" )

    # ------------------------------------------------------------------ the watch of a held or quiet turn

    async def watch_turn( self ):
        """Looks at a busy turn every tick: a call open with nothing from the engine for the threshold, or a quiet turn with no call."""
        while not self.stopping and self.state != SessionState.closed:
            await asyncio.sleep( self.tick_seconds )
            if self.state != SessionState.busy or self.last_frame_at is None: continue
            now   = self.collab.clock.monotonic()
            quiet = now - self.last_frame_at
            threshold, action = self.settings.held_turn_seconds, self.settings.held_turn_action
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
        """Ensures: the signal goes to the engine's process group; a group that is gone is not an error."""
        if self.process is None: return
        try:    os.killpg( self.process.pid, signal_number )          # start_new_session=True: the group id is the process id
        except ( ProcessLookupError, PermissionError ): pass

    async def end_process_group( self, signal_number ):
        """Ensures: the process group is signalled and the process is gone."""
        self.end_process_group_now( signal_number )
        if self.process is not None:
            try:    await asyncio.wait_for( self.process.wait(), timeout=self.stop_kill_seconds )
            except asyncio.TimeoutError: pass

    async def interrupt( self, cause, actor=None, hold_seconds=None, reason="" ):
        """
        Requires: the state is busy
        Ensures: `session.interrupt { cause, open_call_id }` is written (with `actor` and `hold_seconds` when the operator asked), SIGINT goes to
                 the process group, the state is interrupting, and the exit of the process is watched (`interrupt_exit.decide_interrupting_step`)
                 until the engine has exited or been killed at `kernel interrupt exit seconds`; then one `session.interrupt_exit` and the respawn
                 on the same conversation
                 an operator's interrupt queues its own `kernel` block, which opens the next turn: `[kernel HH:MM:SS] Your previous turn was
                 interrupted by the operator during the tool call <tool>.` and the reason when one was given
        """
        if self.state != SessionState.busy or self.process is None: return
        open_call = next( iter( self.open_calls ), None )
        tool      = self.open_calls[ open_call ][ 0 ] if open_call is not None else None
        self.interrupted_tool = tool
        data = { "cause": cause, "open_call_id": open_call }
        if actor is not None: data[ "actor" ] = actor
        if hold_seconds is not None: data[ "hold_seconds" ] = hold_seconds
        await self.record( "session.interrupt", data, durable=True )
        if cause == "operator":
            where = f" during the tool call `{tool}`" if tool else ""
            text  = f"[kernel {self.get_clock_words()}] Your previous turn was interrupted by the operator{where}." + ( f" {reason}" if reason else "" )
            self.collab.inbox.requeue( [ self.build_kernel_message( text ) ] )
            self.interrupted_tool = None
        await self.set_state( SessionState.interrupting, f"interrupt {cause}" )
        self.signal_at = self.collab.clock.monotonic()
        self.end_process_group_now( adapter.INTERRUPT_SIGNAL )
        self.interrupt_task = asyncio.create_task( self.finish_interrupt( open_call ) )

    async def finish_interrupt( self, open_call_id ):
        """Waits for the exit, kills at the limit, writes `session.interrupt_exit`, and respawns."""
        limit = self.settings.interrupt_exit_seconds
        while True:
            try:    await asyncio.wait_for( self.exit_event.wait(), timeout=self.tick_seconds )
            except asyncio.TimeoutError: pass
            step = interrupt_exit.decide_interrupting_step( self.collab.clock.monotonic() - self.signal_at, self.exited, limit )
            if step == interrupt_exit.WAIT: continue
            forced = step == interrupt_exit.KILL_THEN_RESPAWN
            exit_at = self.collab.clock.monotonic()
            if forced:
                self.end_process_group_now( signal.SIGKILL )
                await self.exit_event.wait()
                exit_at = self.collab.clock.monotonic()
            await self.record( "session.interrupt_exit", interrupt_exit.build_interrupt_exit_record( self.signal_at, exit_at, forced, open_call_id ), durable=True )
            await self.respawn()
            return

    async def respawn( self ):
        """Ensures: the engine is launched again with `--conversation <id>`, the resume checked, and the queue written as one turn whose
        envelope names the tool call that was cut."""
        self.respawn_attempts += 1
        await self.set_state( SessionState.respawning, "process exit" )
        await self.record( "session.respawn", { "conversation_id": self.conversation_id, "attempt": self.respawn_attempts }, durable=True )
        self.process = None
        interrupted_tool = self.interrupted_tool
        outcome = await self.launch( "respawn" )
        self.respawned_recently = True
        if outcome != launch_outcome.STARTED or self.state == SessionState.closed: return
        if any( message.kind != "kernel" for message in self.collab.inbox.queue ): await self.write_next_turn( interrupted_tool=interrupted_tool )

    # ------------------------------------------------------------------ stop

    async def stop( self, by="cli", drain_seconds=0 ):
        """
        Ensures (kernel lifecycle spec, Section 4):
            - a busy engine is given `drain_seconds` to write its result frame; an idle one is closed at once
            - stdin is closed, SIGTERM follows after STOP_TERM_SECONDS and SIGKILL after STOP_KILL_SECONDS more
            - `session.exited { expected: true }` and `session.stopped { by, grace_seconds_used }` are written and the state is closed
        Returns: how the stop ended, `drained` (the engine ended on its own, a busy one after its result), `cut` (a busy engine did not
                 finish in `drain_seconds`) or `killed` (SIGKILL was needed): the word `StopSequence` counts for `kernel.stopped`
        """
        started, outcome = self.collab.clock.monotonic(), "drained"
        self.stopping = True
        if self.interrupt_task is not None and not self.interrupt_task.done(): self.interrupt_task.cancel()
        if self.process is not None and not self.exited and self.state == SessionState.busy and drain_seconds > 0:
            deadline = started + drain_seconds
            while self.state == SessionState.busy and not self.exited and self.collab.clock.monotonic() < deadline: await asyncio.sleep( self.tick_seconds )
            if self.state == SessionState.busy and not self.exited: outcome = "cut"
        if self.process is not None:
            if not self.exited:
                try:    self.process.stdin.close()
                except Exception: pass
                for number, wait in ( ( signal.SIGTERM, self.stop_term_seconds ), ( signal.SIGKILL, self.stop_kill_seconds ) ):
                    try:
                        await asyncio.wait_for( self.exit_event.wait(), timeout=wait )
                        break
                    except asyncio.TimeoutError:
                        self.end_process_group_now( number )
                        if number == signal.SIGKILL: outcome = "killed"
            await self.exit_event.wait()
            await self.record_exit( True )
        await self.record( "session.stopped", { "by": by, "grace_seconds_used": round( self.collab.clock.monotonic() - started, 2 ) }, durable=True )
        await self.set_state( SessionState.closed, "persona stop" )
        if self.monitor_task is not None: self.monitor_task.cancel()
        return outcome
