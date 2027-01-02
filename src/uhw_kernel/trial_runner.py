"""
The runner of a vetting trial and of the interrupt probe that follows it.

A trial is a short launch of its own.
It makes the row, builds the session, starts it, sends the one message and reads the turn.
It stops the engine and gives a verdict or the cause that ended it with none.
The row stays open after a verdict until the probe has run, because the probe is one more launch of the trial's row.
The host owns the limits, the engine's lock and the file; this runner knows only how one run goes.
"""
import asyncio
import json
import os
from pathlib import Path

from uhw_kernel import vetting, vetting_trial
from uhw_kernel.control_api import KernelError
from uhw_kernel.engine_account import classify_error
from uhw_kernel.events import SessionState
from uhw_kernel.interrupt_exit import classify_protocol_interrupt
from uhw_kernel.launch_outcome import STARTED
from uhw_kernel.log.segment_reader import read_records_newest_first
from uhw_kernel.manifest import build_role_tools, build_template_path, load_manifest, write_rendered_manifest
from uhw_kernel.reported_model import compare_with_request
from uhw_kernel.shim import jetski_family_hook as shim

START_CAUSES  = { "engine_refused": "engine_refused", "engine_silent": "time_limit", "box_refused": "box_refused",
                  "hook_check_failed": "hook_check_failed", "configuration": "configuration",
                  "protected_folder_refused": "protected_folder_refused" }      # a failed launch's reason word, to the cause a trial gives
PROBE_REQUEST = { "event": "control_request", "request_id": "vetting-probe", "request": { "subtype": "interrupt" } }
FORCED_ROLE   = "chief_of_staff"


class PendingProbe:
    """
    What the probe needs from the trial that ran before it.

    That is the open row, the run directory and the manifest.
    """

    def __init__( self, persona_id, run_directory, manifest ):
        """Hold the trial row's id, the run directory and the manifest the trial was built from."""
        self.persona_id    = persona_id
        self.run_directory = run_directory
        self.manifest      = manifest


class TrialRunner:
    """
    Runs one trial, and one probe, for a host.

    The runner reaches the host's registry, its sessions and its launch path, and no other state of its own but the probes that wait.
    """

    def __init__( self, host, poll_seconds=0.05 ):
        """Keep the host, how often a turn is looked at, and the probes waiting for their verdict."""
        self.host         = host
        self.poll_seconds = poll_seconds
        self.waiting      = {}          # engine -> the PendingProbe of a trial that reached a verdict and whose row stays open

    def read_model( self, model ):
        """
        Give the model a trial asks for.

        Requires:
            - model is the name of the launch that caused the trial, or None for a forced run that names none

        Ensures:
            - Returns the name given, else the model of the operator's chief of staff manifest.

        Raises:
            - KernelError `invalid_value` naming the manifest's path when none is given and the file is missing, before anything is made or launched
        """
        if model: return model
        path = build_template_path( self.host.manifest_directory, FORCED_ROLE )
        if not os.path.isfile( path ):
            raise KernelError( "invalid_value", f"A forced run that names no model takes the model of the manifest {path}, and that file does not exist.", field="model", path=path )
        return load_manifest( path ).model

    def take_probe( self, engine ):
        """Ensures: the probe the last trial of `engine` left, taken out of the list, or None."""
        return self.waiting.pop( engine, None )

    async def run( self, engine, version, key, model=None ):
        """
        Run one trial of an engine's version and say how it ended.

        Requires:
            - key is the program file's key, or None; model is the launch's model name, or None for a forced run that names none

        Ensures:
            - Returns a `vetting.TrialOutcome`: a verdict with its evidence, or None and the cause that ended the run.
            - The run directory holds the frames, the gate's record of the one call, the comparison and the workspace.
            - A run whose run directory cannot be made (a git command that failed in its repository) gives the unfinished outcome `configuration`, with the cause as its detail, and has no row to close.
            - A run with no verdict closes its row as a failed spawn; one with a verdict leaves the row open for the probe and waits for it in `waiting`.
            - A cancelled run closes its row and raises again.

        Raises:
            - KernelError when a forced run names no model and the operator's manifest is missing
            - asyncio.CancelledError when the run is cancelled
        """
        model         = self.read_model( model )
        host          = self.host
        try: run_directory = vetting_trial.build_run_directory( os.path.dirname( host.get_vetted_path() ), engine, version )
        except ( OSError, RuntimeError ) as error: return vetting_trial.build_unfinished( "configuration", detail=f"the trial's run directory could not be made: {error}" )      # no row was made, so none is closed; the word is the closed set's `configuration`
        workspace     = os.path.join( run_directory, vetting_trial.WORKSPACE_FOLDER )
        row           = host.registry.add_trial_row( engine, model, workspace )
        row           = host.registry.update_row( row.persona_id, { "engine_version": version } )
        folder        = host.get_persona_directory( row.persona_id )
        Path( run_directory, vetting_trial.SESSION_FOLDER_FILE ).write_text( folder + "\n", encoding="utf-8" )
        outcome       = vetting.TrialOutcome( None, "engine_refused", run_directory=run_directory )
        try:
            outcome = await self.play( row, run_directory )
        except asyncio.CancelledError:
            await self.close_unfinished( row, "engine_refused", "the trial was cancelled" )
            raise
        except Exception as error:                                       # a fault of this trial fails it and no other launch
            outcome = vetting.TrialOutcome( None, "engine_refused", f"{type( error ).__name__}: {error}", run_directory )
        if outcome.verdict is None:
            await self.close_unfinished( row, outcome.cause, outcome.detail )
        else:
            host.registry.update_row( row.persona_id, { "state": "idle", "process_id": None } )      # the session's stop wrote `closed`: the row stays open until the probe ends
            self.waiting[ engine ] = PendingProbe( row.persona_id, run_directory, host.manifests[ row.persona_id ] )
        return outcome

    async def play( self, row, run_directory ):
        """
        Launch the trial's session, send its one message and read the turn.

        Ensures:
            - Returns the outcome of `read_evidence` once the turn has ended, or the unfinished outcome of what ended the run.
            - A launch that failed gives the cause of the reason word its row records, and the sentence of the refusal as its detail.
            - The engine is stopped before the log is read, so every record the gate wrote is on disk.

        Raises:
            - ManifestError when the manifest built in code is refused
        """
        host     = self.host
        manifest = vetting_trial.render_trial_manifest( row, row.workspace )
        write_rendered_manifest( host.get_persona_directory( row.persona_id ), manifest )
        host.manifests[ row.persona_id ]     = manifest
        host.trial_frames[ row.persona_id ] = os.path.join( run_directory, vetting_trial.FRAMES_FILE )
        session = await host.build_session( row, manifest, is_new=True )
        if await session.start() != STARTED:
            reason = host.registry.get_row( row.persona_id ).spawn.get( "reason", "engine_refused" )
            return vetting_trial.build_unfinished( START_CAUSES.get( reason, "engine_refused" ), run_directory, session.refusal_sentence or "" )
        await host.record_process( row.persona_id, session )
        await session.deliver( session.build_kernel_message( vetting_trial.TRIAL_MESSAGE ) )
        cause = await self.wait_for_result( session )
        if cause is not None:
            return vetting_trial.build_unfinished( cause, run_directory )
        finished = session.result_error is None
        await host.stop_session( row, "trial_ended" )
        return self.read_evidence( row, run_directory, session, finished )

    async def wait_for_result( self, session ):
        """
        Wait until the turn's result arrives or the run can no longer finish.

        Ensures:
            - Returns None when a result frame arrived.
            - Returns `engine_refused` when the process exited before a result or the session waits on a person.
            - The limit of the whole trial is the host's, which cancels this wait.

        Raises:
            - nothing
        """
        while True:
            if session.last_result_frame: return None
            if session.exited: return "engine_refused"
            if session.state == SessionState.awaiting_human: return "engine_refused"
            await asyncio.sleep( self.poll_seconds )

    def read_evidence( self, row, run_directory, session, finished ):
        """
        Make the three checks of the verdict from what the run left.

        The run directory's record is written here too.

        Requires:
            - the session's engine has stopped and its log is closed

        Ensures:
            - A result with an error is classed by `classify_error`, written to `error.json`, and gives no verdict.
            - A call with no frame, or a hook that could not reach the kernel, or two gate records for the one call, give no verdict.
            - The gate's records of the call are copied unchanged to `gate-record`, the witness's lines beside them, and never read for the verdict.
            - Otherwise `decide_verdict` gives a pass or one of the three refusals, and the model's name never enters.

        Raises:
            - nothing
        """
        host    = self.host
        frames  = Path( run_directory, vetting_trial.FRAMES_FILE ).read_bytes().splitlines() if os.path.exists( os.path.join( run_directory, vetting_trial.FRAMES_FILE ) ) else []
        records = list( reversed( list( read_records_newest_first( Path( host.get_persona_directory( row.persona_id ) ) / "log" ) ) ) )
        if not finished:
            kind, reset = classify_error( session.result_error or "", session.result_text or "" )
            Path( run_directory, "error.json" ).write_text( json.dumps( { "text": session.result_error, "kind": kind, "reset_seconds": reset } ) + "\n", encoding="utf-8" )
            return vetting.TrialOutcome( None, "engine_refused", f"{kind}: {session.result_error}", run_directory )
        call_id = vetting_trial.find_shell_call( frames )
        asks    = vetting_trial.find_gate_asks( records, call_id ) if call_id is not None else []
        kept    = shim.read_kept_lines( shim.build_state_folder( host.home, row.persona_id ) )
        state   = vetting_trial.read_hook_state( asks, records, kept )
        witness = vetting_trial.find_witness_lines( records, asks )
        copied  = "".join( json.dumps( { "kind": record[ "kind" ], "data": record[ "data" ] } ) + "\n" for record in asks + witness )
        Path( run_directory, vetting_trial.RECORD_FILE ).write_text( copied, encoding="utf-8" )
        granted = build_role_tools( FORCED_ROLE, row.engine )
        comparison, tools = vetting_trial.compare_tools( granted, session.result_text )
        Path( run_directory, vetting_trial.COMPARISON_FILE ).write_text( json.dumps( { "call_id": call_id, "hook": state, "comparison": comparison, "tools": tools }, indent=2 ) + "\n", encoding="utf-8" )
        if call_id is None: return vetting.TrialOutcome( None, "no_shell_call", "the trial's frames hold no shell call", run_directory )
        if state == vetting_trial.HOOK_UNREACHABLE: return vetting.TrialOutcome( None, "hook_unreachable", "the hook could not reach the kernel", run_directory )
        if state == vetting_trial.HOOK_TWICE: return vetting.TrialOutcome( None, "two_gate_records", "two gate records name the trial's one call", run_directory )
        decided = vetting.decide_verdict( True, True, state == vetting_trial.HOOK_ASKED, comparison )
        verdict, cause, detail = decided
        finding  = compare_with_request( row.model, session.reading.model )
        asked    = finding[ 0 ] if finding is not None else row.model
        reported = ( finding[ 1 ] or "" ) if finding is not None else ( session.reading.model or "" )
        note     = vetting_trial.build_model_note( row.engine, row.engine_version, finding ) if finding is not None and verdict == vetting.PASSED else ""
        return vetting.TrialOutcome( verdict, cause, detail, run_directory, tools, asked, reported, None, note )

    async def close_unfinished( self, row, cause, detail ):
        """
        Close the row of a run that gave no verdict, as `provision` closes a failed spawn.

        Ensures:
            - The session is stopped, then the row is failed with the spawn reason word of `cause`; `crash_looping` stays unset.
            - When there is a detail, the row's `closed_reason` reads `spawn failed: <reason> (<detail>)`; the detail is also the spawn's `detail`.

        Raises:
            - nothing
        """
        reason = vetting.find_spawn_reason( cause )
        await self.host.end_failed_provision( self.host.registry.get_row( row.persona_id ), reason, detail )
        if detail: self.host.registry.update_row( row.persona_id, { "closed_reason": f"spawn failed: {reason} ({detail})" } )

    async def close_finished( self, persona_id ):
        """
        Close the row of a run that reached a verdict, once its probe is over or never ran.

        Ensures:
            - The session is stopped and the row is closed with `trial ended`; a row already closed is left as it is.

        Raises:
            - nothing
        """
        host = self.host
        row  = host.registry.get_row( persona_id )
        await host.stop_session( row, "trial_ended" )
        if row.state != "closed":
            host.registry.update_row( persona_id, { "state": "closed", "closed_at": host.clock.time(), "closed_reason": "trial ended", "process_id": None } )

    async def probe( self, pending, limit_seconds ):
        """
        Launch the trial's row once more and put one `control_request` line to it.

        No model call is made.

        Requires:
            - pending is what `take_probe` gave; limit_seconds bounds the launch and the wait for the answer together

        Ensures:
            - The launch is built as the trial's was, by `build_session`, so the box and the launch's refusals apply.
            - Returns what `classify_protocol_interrupt` says of the engine's answer, or None when the launch did not start in the limit.
            - A wait that ends with no answer classes what the engine had said by then; the engine is stopped either way.

        Raises:
            - nothing
        """
        host     = self.host
        deadline = asyncio.get_running_loop().time() + limit_seconds
        row      = host.registry.get_row( pending.persona_id )
        session  = await host.build_session( row, pending.manifest, is_new=True )
        try:
            try:    started = await asyncio.wait_for( session.start(), timeout=max( 0.0, deadline - asyncio.get_running_loop().time() ) )
            except asyncio.TimeoutError: return None
            if started != STARTED: return None
            await host.record_process( pending.persona_id, session )
            session.process.stdin.write( ( json.dumps( PROBE_REQUEST ) + "\n" ).encode() )
            await session.process.stdin.drain()
            while asyncio.get_running_loop().time() < deadline and not session.last_result_frame and not session.exited: await asyncio.sleep( self.poll_seconds )
            return classify_protocol_interrupt( session.result_error, session.last_result_frame, "\n".join( str( line ) for line in session.standard_error ) )
        finally:
            await host.stop_session( row, "probe_ended" )

    async def discard( self, pending ):
        """Ensures: the row of a probe that will not run is closed and its session stopped."""
        if pending is not None: await self.close_finished( pending.persona_id )
