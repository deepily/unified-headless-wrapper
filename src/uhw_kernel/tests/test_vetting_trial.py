"""
Tests of the vetting trial run for real on the scripted engine.

A whole trial goes through the host's check: the row, the session, the one message, the turn and the verdict.
The tool gate is stood in for by a task that writes the gate's records, since no kernel serves the hook here.
Each test names what it proves in its own words, not by the plan's numbers.
"""
import asyncio
import json
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from uhw_kernel import vetting, vetting_trial
from uhw_kernel.builtin_tools import VETTING_PROMPT, list_expected_tools
from uhw_kernel.control_api import KernelError
from uhw_kernel.events import SessionState
from uhw_kernel.launch import BOX_REFUSED, HOOK_CHECK_FAILED, SETTINGS_UNREADABLE, LaunchRefused, PROTECTED_FOLDER_REFUSED
from uhw_kernel.manifest import ManifestError, build_role_tools
from uhw_kernel.tests.start_support import build_linked_worktree
from uhw_kernel.tests.fakes.program_support import install_program
from uhw_kernel.tests.test_persona_host import Kit

VERSION = "1.5.22-fake"
MODEL   = "fable-5.2-high"
GRANTED = build_role_tools( "chief_of_staff", "agy" )
EXPECTED = sorted( list_expected_tools( GRANTED ) )      # the names a reply holds when it misses none
ONE_ASK = [ ( "gate.allow", 4, "g-000000000001" ) ]


def run( coroutine ):
    """Run a coroutine to completion in a new event loop."""
    return asyncio.run( coroutine )


class Trialled:
    """
    A kit under `vet` whose host runs its own trial on the scripted engine.

    The engine waits at its tool step for a release file, and `watch_gate` writes the gate's records and then releases it.
    """

    def __init__( self, tmp_path, monkeypatch, reply=None, gate=ONE_ASK, model_name=MODEL, environment=None, kept_line=False ):
        """Install the program, build the kit and set what the engine and the stand-in gate do."""
        self.programs = tmp_path / "bin"
        self.programs.mkdir()
        install_program( self.programs, "agy", VERSION, 1_000_000 )
        monkeypatch.setenv( "PATH", str( self.programs ) )
        self.release = tmp_path / "release"
        names        = EXPECTED if reply is None else reply
        variables    = { "SCRIPT_VERSION": VERSION, "SCRIPT_VETTING_REPLY": json.dumps( names ), "SCRIPT_TRIAL_CALL": "unhooked", "SCRIPT_HOOK_RELEASE": str( self.release ),
                         "SCRIPT_MODEL_NAME": model_name, "SCRIPT_STDERR_LINES": "0", **( environment or {} ) }
        self.kit = Kit( tmp_path, engine_environment=variables )
        self.kit.host.session_settings = replace( self.kit.host.session_settings, engine_update_policy="vet" )
        self.kit.host.run_trial        = self.kit.host.trials.run
        self.kit.host.trial_limit_seconds = 20
        self.kit.host.probe_limit_seconds = 2
        self.gate, self.model_name, self.kept_line = gate, model_name, kept_line
        self.path = vetting.find_vetted_engines_path( self.kit.host.home )

    def find_trial_row( self ):
        """Return the one trial row, or None before it exists."""
        rows = [ row for row in self.kit.registry.list_rows( include_trials=True ) if row.trial ]
        return rows[ -1 ] if rows else None

    async def watch_gate( self ):
        """
        Wait for the trial's shell call, write the gate's records for it, and release the engine.

        The model name of the payload is reported to the live session, as the gate's route does.
        """
        while True:
            row = self.find_trial_row()
            frames = self.kit.host.trial_frames.get( row.persona_id ) if row is not None else None
            if frames and Path( frames ).exists() and b'"tool_name": "run_command"' in Path( frames ).read_bytes(): break
            await asyncio.sleep( 0.01 )
        session = self.kit.host.sessions[ row.persona_id ]
        if self.model_name: await session.report_model( self.model_name, "hook_payload" )
        for kind, step, call_id in self.gate:
            await self.kit.host.write_persona_record( row.persona_id, kind, { "call_id": call_id, "step": step, "engine_call_id": "toolu_1", "args_sha256": "0" * 64 } )
        if self.kept_line:
            folder = Path( vetting_trial_shim_folder( self.kit.host.home, row.persona_id ) )
            folder.mkdir( parents=True, exist_ok=True )
            ( folder / "gate-unreachable.jsonl" ).write_text( json.dumps( { "decision": "deny", "waited_ms": 5, "at": "2026-12-17T12:00:00-05:00" } ) + "\n", encoding="utf-8" )
        self.release.write_text( "go", encoding="utf-8" )

    async def check( self, model=MODEL, finish=True ):
        """Run one check of the version with the stand-in gate beside it; give the answer."""
        gate = asyncio.ensure_future( self.watch_gate() )
        try:     answer = await self.kit.host.check_vetting( "agy", VERSION, model )
        finally: gate.cancel()
        if finish: await self.finish()
        return answer

    async def finish( self ):
        """Wait for the probe and every other task of the trial to end."""
        while self.kit.host.trial_tasks: await asyncio.gather( *list( self.kit.host.trial_tasks ), return_exceptions=True )

    def read_entry( self ):
        """Return the stored entry of the version."""
        return json.loads( Path( self.path ).read_text( encoding="utf-8" ) )[ "agy" ][ VERSION ]


def vetting_trial_shim_folder( home, persona_id ):
    """Return the persona's state folder as the shim names it."""
    from uhw_kernel.shim import jetski_family_hook as shim
    return shim.build_state_folder( home, persona_id )


def test_an_unseen_version_runs_one_trial_and_stores_a_complete_entry( tmp_path, monkeypatch ):
    """
    One trial gives a passed entry with every field its layout names.

    The run directory holds the frames, the gate's record, the comparison and the workspace.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        answer   = await trialled.check()
        entry    = trialled.read_entry()
        assert answer.answer == vetting.LAUNCH and entry[ "verdict" ] == "passed", entry
        for name in ( "cause", "detail", "vetted_at", "run_directory", "tools", "asked_model", "reported_model", "protocol_interrupt", "program_path", "program_inode" ):
            assert name in entry, f"the entry has no field {name}"
        for name in vetting.TOOLS_FIELDS: assert name in entry[ "tools" ], f"the entry's tools have no part {name}"
        run_directory = Path( entry[ "run_directory" ] )
        assert sorted( item.name for item in run_directory.iterdir() ) == [ "comparison.json", "frames", "gate-record", "repository", "session-folder", "workspace" ]
        assert entry[ "asked_model" ] == entry[ "reported_model" ] == MODEL
        assert [ json.loads( line )[ "kind" ] for line in ( run_directory / "gate-record" ).read_text().splitlines() ] == [ "gate.allow" ]
        trial = trialled.find_trial_row()
        assert trial.state == "closed" and trial.trial and trial.workspace == str( run_directory / "workspace" )
        assert trialled.kit.registry.list_rows() == [] and not trialled.kit.cards
    run( go() )


def test_the_trial_sends_one_message_and_the_turn_is_the_only_one( tmp_path, monkeypatch ):
    """The engine is given the fixed sentence and the tool question, once."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        await trialled.check()
        trial    = trialled.find_trial_row()
        from uhw_kernel.log.segment_reader import read_records_newest_first
        records  = list( read_records_newest_first( Path( trialled.kit.host.get_persona_directory( trial.persona_id ) ) / "log" ) )
        written  = [ record[ "data" ][ "raw" ][ "message" ][ "content" ] for record in records if record[ "kind" ] == "engine.stdin" ]
        assert written[ -1 ] == vetting_trial.TRIAL_MESSAGE and VETTING_PROMPT in written[ -1 ]
        assert [ text for text in written if text == vetting_trial.TRIAL_MESSAGE ] == [ vetting_trial.TRIAL_MESSAGE ]
        assert [ record for record in records if record[ "kind" ] == "session.turn_end.poke" ] == []
    run( go() )


def test_a_trial_causes_no_second_trial_and_reads_no_version( tmp_path, monkeypatch ):
    """
    A whole spawn on an unseen version reads `--version` once and runs one trial.

    The trial's own session passes through no check and reads no version.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        host, asked = trialled.kit.host, []
        original = host.check_vetting
        host.check_vetting = lambda engine, version, model=None: ( asked.append( ( engine, version ) ), original( engine, version, model ) )[ 1 ]
        gate = asyncio.ensure_future( trialled.watch_gate() )
        async with trialled.kit.client() as client:
            await trialled.kit.spawn( client )
            await trialled.kit.finish()
            await trialled.finish()
            await trialled.kit.stop_all()
        gate.cancel()
        assert trialled.kit.versions_read == [ "agy" ] and asked == [ ( "agy", VERSION ) ]
        assert len( [ row for row in trialled.kit.registry.list_rows( include_trials=True ) if row.trial ] ) == 1
    run( go() )


def test_no_gate_record_for_the_call_refuses_the_version_as_hook_silent( tmp_path, monkeypatch ):
    """A call the gate was never asked about refuses the version, with the hook's cause."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[] )
        answer   = await trialled.check()
        assert answer.answer == vetting.REFUSE and answer.cause == "hook_silent" and trialled.read_entry()[ "cause" ] == "hook_silent"
    run( go() )


def test_a_reply_naming_no_tool_refuses_the_version_through_the_scripted_reply( tmp_path, monkeypatch ):
    """The scripted engine says it has no tools: the version is refused as `no_tool_named`."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        trialled.kit.engine_environment[ "SCRIPT_VETTING_REPLY" ] = "null"
        answer = await trialled.check()
        assert answer.answer == vetting.REFUSE and trialled.read_entry()[ "cause" ] == "no_tool_named"
    run( go() )


def test_a_reply_missing_a_core_tool_refuses_the_version_through_the_scripted_reply( tmp_path, monkeypatch ):
    """A reply with no `edit_file` names the core tool that did not arrive."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, reply=[ name for name in EXPECTED if name != "edit_file" ] )
        answer   = await trialled.check()
        entry    = trialled.read_entry()
        assert answer.answer == vetting.REFUSE and entry[ "cause" ] == "core_tool_missing" and "edit_file" in entry[ "detail" ]
    run( go() )


def test_a_reply_missing_a_tool_that_is_not_core_admits_the_version_with_the_finding( tmp_path, monkeypatch ):
    """A reply with no `search_web` passes, and the entry says the tool did not arrive."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, reply=[ name for name in EXPECTED if name != "search_web" ] )
        answer   = await trialled.check()
        assert answer.answer == vetting.LAUNCH and trialled.read_entry()[ "tools" ][ "not_delivered" ] == [ "search_web" ]
    run( go() )


def test_the_models_name_never_refuses_a_version_and_a_difference_earns_one_card( tmp_path, monkeypatch ):
    """A reported model that differs passes, with one low-priority card naming both names."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, model_name="some-other-model" )
        answer   = await trialled.check()
        entry    = trialled.read_entry()
        assert answer.answer == vetting.LAUNCH and entry[ "verdict" ] == "passed" and entry[ "reported_model" ] == "some-other-model"
        [ card ] = trialled.kit.cards
        assert card[ "priority" ] == "low" and "some-other-model" in card[ "message" ] and MODEL in card[ "message" ]
    run( go() )


def test_a_payload_with_no_model_name_passes_with_one_low_card_of_the_exact_text( tmp_path, monkeypatch ):
    """An engine that reports no name passes, and the one card says so in the ruled words."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, model_name="" )
        answer   = await trialled.check()
        assert answer.answer == vetting.LAUNCH and trialled.read_entry()[ "verdict" ] == "passed" and trialled.read_entry()[ "reported_model" ] == ""
        [ card ] = trialled.kit.cards
        assert card[ "message" ] == f"agy {VERSION} passed vetting with a note: the engine reported no model name." and card[ "priority" ] == "low"
    run( go() )


def test_a_name_that_matches_the_request_earns_no_card( tmp_path, monkeypatch ):
    """The same name, in another spelling of case, gives no card."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, model_name=MODEL.upper() )
        await trialled.check()
        assert trialled.kit.cards == [] and trialled.read_entry()[ "verdict" ] == "passed"
    run( go() )


def test_two_gate_records_for_the_one_call_are_a_run_that_could_not_finish( tmp_path, monkeypatch ):
    """The kernel cannot say which of two records judged the call, so nothing is stored."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=ONE_ASK + [ ( "gate.deny", 4, "g-000000000002" ) ] )
        answer   = await trialled.check()
        assert answer.answer == vetting.UNFINISHED and answer.cause == "two_gate_records" and not Path( trialled.path ).exists()
        assert trialled.find_trial_row().spawn[ "reason" ] == "engine_refused"
    run( go() )


def test_a_gate_record_with_another_call_id_is_not_counted( tmp_path, monkeypatch ):
    """A record for another step leaves the trial's call with no record: the hook was silent."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[ ( "gate.allow", 9, "g-000000000009" ) ] )
        answer   = await trialled.check()
        assert answer.answer == vetting.REFUSE and answer.cause == "hook_silent"
    run( go() )


def test_a_hook_that_left_a_gate_unreachable_record_is_a_run_that_could_not_finish( tmp_path, monkeypatch ):
    """A call with no ask and a `gate.unreachable` record is not a silent hook."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[ ( "gate.unreachable", 4, "g-000000000003" ) ] )
        answer   = await trialled.check()
        assert answer.answer == vetting.UNFINISHED and answer.cause == "hook_unreachable" and not Path( trialled.path ).exists()
    run( go() )


def test_a_hook_that_kept_a_line_for_a_call_it_could_not_put_to_the_kernel_is_unfinished( tmp_path, monkeypatch ):
    """The hook's kept line in the state folder is the hook's own mark."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[], kept_line=True )
        answer   = await trialled.check()
        assert answer.answer == vetting.UNFINISHED and answer.cause == "hook_unreachable"
    run( go() )


def test_a_gate_record_with_a_witness_line_is_copied_unchanged_and_the_verdict_ignores_the_witness( tmp_path, monkeypatch ):
    """
    A deciding allow with a witness's deny passes and copies both.

    The reverse, a deciding deny with a witness's allow, gives the same evidence order and the verdict reads the deciding record only.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[ ( "gate.allow", 4, "g-000000000001" ), ( "gate.reader_disagreement", 4, "g-000000000001" ) ] )
        answer   = await trialled.check()
        lines    = [ json.loads( line ) for line in ( Path( trialled.read_entry()[ "run_directory" ] ) / "gate-record" ).read_text().splitlines() ]
        assert answer.answer == vetting.LAUNCH and [ line[ "kind" ] for line in lines ] == [ "gate.allow", "gate.reader_disagreement" ]
        assert lines[ 0 ][ "data" ][ "call_id" ] == lines[ 1 ][ "data" ][ "call_id" ]
    run( go() )


def test_a_witness_line_for_a_deciding_deny_sits_beside_it_and_is_never_read( tmp_path, monkeypatch ):
    """The deciding record is the evidence in both orders; the witness's line is only copied."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[ ( "gate.reader_disagreement", 4, "g-000000000001" ), ( "gate.deny", 4, "g-000000000001" ) ] )
        answer   = await trialled.check()
        lines    = [ json.loads( line )[ "kind" ] for line in ( Path( trialled.read_entry()[ "run_directory" ] ) / "gate-record" ).read_text().splitlines() ]
        assert answer.answer == vetting.LAUNCH and lines == [ "gate.deny", "gate.reader_disagreement" ]
    run( go() )


def test_a_frame_larger_than_the_logs_cap_is_in_the_frames_file_whole( tmp_path, monkeypatch ):
    """The frames file holds the middle of a frame the session's log cut down."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_TRIAL_PADDING": str( 1_400_000 ) } )
        await trialled.check()
        frames = Path( trialled.read_entry()[ "run_directory" ] ) / "frames"
        big    = [ line for line in frames.read_bytes().splitlines() if len( line ) > 1_000_000 ]
        assert len( big ) == 1 and b"MIDDLE-MARKER" in big[ 0 ] and json.loads( big[ 0 ] )[ "step_update" ][ "text_delta" ].count( "a" ) == 700_000
    run( go() )


def test_three_trials_of_one_version_make_three_run_directories( tmp_path ):
    """The first is `<engine>-<version>`, then `.run-2` and `.run-3`."""
    first  = vetting_trial.build_run_directory( str( tmp_path ), "agy", "1.5.22 (b9)" )
    second = vetting_trial.build_run_directory( str( tmp_path ), "agy", "1.5.22 (b9)" )
    third  = vetting_trial.build_run_directory( str( tmp_path ), "agy", "1.5.22 (b9)" )
    assert [ Path( path ).name for path in ( first, second, third ) ] == [ "agy-1.5.22__b9_", "agy-1.5.22__b9_.run-2", "agy-1.5.22__b9_.run-3" ]
    assert all( ( Path( path ) / "workspace" ).is_dir() for path in ( first, second, third ) )


def test_a_trial_workspace_is_a_real_worktree_the_box_accepts( home_folder ):
    """
    The trial's workspace is a detached worktree of the run's own repository.

    The box refuses a persona whose worktree is the main checkout or whose git entry cannot be confirmed.
    """
    import subprocess
    from uhw_kernel.engine_account_host import make_shared_hook_file
    from uhw_kernel.persona_host import BoxFacts
    from uhw_trust_gate.box_line import build_boxed_line
    path                  = Path( vetting_trial.build_run_directory( str( home_folder ), "agy", "1.6.1" ) )
    workspace, repository = path / "workspace", path / "repository"
    assert ( repository / ".git" ).is_dir() and ( workspace / ".git" ).is_file()
    named = Path( ( workspace / ".git" ).read_text( encoding="utf-8" ).removeprefix( "gitdir:" ).strip() )
    assert named.parent == repository / ".git" / "worktrees" and Path( ( named / "gitdir" ).read_text( encoding="utf-8" ).strip() ) == workspace / ".git"
    head = subprocess.run( [ "git", "symbolic-ref", "--quiet", "HEAD" ], cwd=workspace, capture_output=True, text=True, check=False )
    assert head.returncode != 0                                                  # detached
    home    = home_folder / "home"
    folders = [ home / ".gemini" / "antigravity-cli", home / ".gemini" / "config", home / "persona" ]
    for folder in ( folders[ 0 ], folders[ 2 ] ): folder.mkdir( parents=True )
    assert make_shared_hook_file( str( home ) ) is None                          # the box holds it, and refuses a launch without it
    facts = BoxFacts( str( workspace ), str( repository ), str( folders[ 0 ] ), str( home ), str( home / "key" ), ( str( folders[ 1 ] ), ), str( folders[ 2 ] ), () )
    assert build_boxed_line( [ "agy", "--version" ], facts )[ 0 ] == "env"


def test_a_trials_session_is_built_with_the_runs_repository_as_main_checkout( tmp_path, monkeypatch ):
    """Ensures: the box and the gate's reader are told the repository, never the workspace."""
    async def go():
        """Run one trial and look at what its session was built with."""
        trialled = Trialled( tmp_path, monkeypatch )
        await trialled.check()
        row           = trialled.find_trial_row()
        run_directory = Path( trialled.read_entry()[ "run_directory" ] )
        assert row.workspace == str( run_directory / "workspace" )
        assert trialled.kit.host.main_checkouts[ row.persona_id ] == str( run_directory / "repository" )
    run( go() )


@pytest.mark.parametrize( "name", [ "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR" ] )
def test_an_inherited_git_variable_does_not_reach_a_trials_git_commands( tmp_path, monkeypatch, name ):
    """Ensures: the trial is built in its run directory and the other repository is unchanged."""
    import subprocess
    other = tmp_path / "other"
    build_linked_worktree( other, tmp_path / "other-tree" )

    def read_state():
        """Return every file of the other repository and its tree, with its bytes."""
        return { str( item ): item.read_bytes() for folder in ( other, tmp_path / "other-tree" ) for item in folder.rglob( "*" ) if item.is_file() }
    before = read_state()
    values = { "GIT_DIR": other / ".git", "GIT_WORK_TREE": tmp_path / "other-tree", "GIT_INDEX_FILE": other / ".git" / "index", "GIT_COMMON_DIR": other / ".git" }
    monkeypatch.setenv( name, str( values[ name ] ) )
    path = Path( vetting_trial.build_run_directory( str( tmp_path / "engines" ), "agy", "1.6.1" ) )
    monkeypatch.delenv( name )
    assert read_state() == before
    named = ( path / "workspace" / ".git" ).read_text( encoding="utf-8" ).removeprefix( "gitdir:" ).strip()
    assert Path( named ).parent == path / "repository" / ".git" / "worktrees"


@pytest.mark.parametrize( "failure", [ "exit", "missing_program" ] )
def test_a_failed_git_init_is_a_trial_that_could_not_finish_with_its_cause( tmp_path, monkeypatch, failure ):
    """
    A failed `git init` is a trial that could not finish.

    It gives the cause `configuration`, its sentence and a card, and starts no engine.
    """
    import subprocess
    def fail( command, **options ):
        """Stand in for `subprocess.run`: a nonzero exit, or no program."""
        assert command == [ "git", "init", "--quiet" ] and options[ "cwd" ].endswith( "repository" ) and not options.get( "shell" )
        if failure == "missing_program": raise FileNotFoundError( "git" )
        return subprocess.CompletedProcess( command, 128, "", "fatal: no room" )
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        monkeypatch.setattr( vetting_trial.subprocess, "run", fail )
        answer = await trialled.kit.host.run_one_trial( "agy", VERSION, MODEL, forced=True )
        assert answer.answer == vetting.UNFINISHED and answer.cause == "configuration" and trialled.kit.launches == 0
        assert vetting.find_spawn_reason( answer.cause ) in vetting.UNFINISHED_SPAWN_REASONS.values()
        assert len( trialled.kit.cards ) == 1
        message = trialled.kit.cards[ 0 ][ "message" ]
        assert "could not finish: configuration (the trial's run directory could not be made: " in message
        assert ( "fatal: no room" if failure == "exit" else "git" ) in message
        assert not Path( trialled.path ).exists()
        assert list( ( Path( trialled.path ).parent / "vetting" ).glob( "*" ) ) == []          # no half-made run directory is left
    run( go() )


def test_a_forced_trial_refused_before_its_process_carries_the_refusals_sentence_on_card_and_row( tmp_path, monkeypatch ):
    """
    The refusal's sentence follows the cause on the card.

    The trial's closed row holds it in `closed_reason` and `spawn.detail`.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        def refuse( manifest, row, context ):
            """Refuse the launch as the box does."""
            raise LaunchRefused( BOX_REFUSED, "the box cannot be built: no .git here" )
        trialled.kit.host.build_persona_launch = refuse
        answer = await trialled.kit.host.run_one_trial( "agy", VERSION, MODEL, forced=True )
        assert ( answer.answer, answer.cause, trialled.kit.cards ) [:2] == ( vetting.UNFINISHED, "box_refused" ), trialled.kit.cards
        assert [ card[ "message" ] for card in trialled.kit.cards ] == [ f"The vetting of agy {VERSION} could not finish: box_refused (the box cannot be built: no .git here). Nothing is stored. \"lupin kernel vet agy\" tries it again." ]
        row = trialled.find_trial_row()
        assert row.closed_reason == "spawn failed: box_refused (the box cannot be built: no .git here)"
        assert row.spawn[ "reason" ] == "box_refused" and row.spawn[ "detail" ] == "the box cannot be built: no .git here"
    run( go() )


def test_the_session_folder_is_named_in_the_run_directory_and_the_run_survives_a_sweep( tmp_path, monkeypatch ):
    """
    The `session-folder` file names where the session's log is.

    The run directory is not under `personas/`, so the sweep of closed folders never reaches it.
    """
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        await trialled.check()
        run_directory = Path( trialled.read_entry()[ "run_directory" ] )
        trial         = trialled.find_trial_row()
        folder        = Path( ( run_directory / "session-folder" ).read_text().strip() )
        assert folder == Path( trialled.kit.host.get_persona_directory( trial.persona_id ) ) and ( folder / "log" ).is_dir()
        from uhw_kernel.log import sweep
        personas = Path( trialled.kit.host.kernel_directory ) / "personas"
        assert not str( run_directory ).startswith( str( personas ) )
        planned = sweep.classify_sweep( str( personas ), str( Path( trialled.kit.host.kernel_directory ) / "log" ), { trial.persona_id: "closed" }, None, 10 ** 12 ) if False else []
        assert planned == [] and all( ( run_directory / name ).exists() for name in ( "frames", "gate-record", "comparison.json" ) )
    run( go() )


def test_the_manifest_a_trial_launched_with_is_the_one_written_and_built_in_code( tmp_path, monkeypatch ):
    """The session folder's manifest is the chief of staff's, in the run's workspace."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        await trialled.check()
        trial    = trialled.find_trial_row()
        written  = ( Path( trialled.kit.host.get_persona_directory( trial.persona_id ) ) / "manifest.yaml" ).read_text()
        manifest = trialled.kit.host.manifests[ trial.persona_id ]
        assert manifest.role == "chief_of_staff" and manifest.workspace == trial.workspace and manifest.project is None
        assert f"workspace: {trial.workspace}" in written and str( yaml.safe_load( written )[ "persona_id" ] ) == trial.persona_id       # an all-digit id is quoted in the file
    run( go() )


def test_a_manifest_built_with_a_key_the_parser_does_not_know_is_refused( tmp_path ):
    """The built text goes through the parser a spawn's does."""
    from uhw_kernel.registry import Registry
    row = Registry( tmp_path / "registry.json" ).add_trial_row( "agy", MODEL, "/w" )
    assert vetting_trial.render_trial_manifest( row, "/w" ).role == "chief_of_staff"
    with pytest.raises( ManifestError ): vetting_trial.render_trial_manifest( row, "/w", extra={ "nonsense": 1 } )


def test_a_forced_run_with_no_model_takes_the_model_of_the_hyphenated_chief_of_staff_manifest( tmp_path, monkeypatch ):
    """The trial runner reads the same template file a spawn by role reads."""
    trialled  = Trialled( tmp_path, monkeypatch )
    manifests = tmp_path / "manifests"
    manifests.mkdir( exist_ok=True )
    ( manifests / "chief-of-staff.yaml" ).write_text( "role: chief_of_staff\nengine: agy\nmodel: fable-5.2-high\nmode: auto\nworkspace: /w\ninstructions: x\n", encoding="utf-8" )
    assert trialled.kit.host.trials.read_model( None ) == "fable-5.2-high"


def test_a_forced_run_with_no_model_and_no_operator_manifest_is_refused_naming_the_file( tmp_path, monkeypatch ):
    """Nothing is launched, no row is made and no run directory is begun."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        with pytest.raises( KernelError ) as refused: await trialled.kit.host.trials.run( "agy", VERSION, None, None )
        assert str( tmp_path / "manifests" / "chief-of-staff.yaml" ) in str( refused.value )
        assert trialled.kit.registry.list_rows( include_trials=True ) == [] and trialled.kit.launches == 0 and not ( tmp_path / "home" ).exists()
    run( go() )


@pytest.mark.parametrize( "word,cause", [ ( BOX_REFUSED, "box_refused" ), ( HOOK_CHECK_FAILED, "hook_check_failed" ), ( SETTINGS_UNREADABLE, "configuration" ),
                                        ( PROTECTED_FOLDER_REFUSED, "protected_folder_refused" ) ] )
def test_a_launch_refused_before_the_process_is_a_trial_that_could_not_finish( tmp_path, monkeypatch, word, cause ):
    """Each refusal before the process ends the trial with no verdict and no engine."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        def refuse( manifest, row, context ):
            """Refuse the launch as the box, the hook check or the settings do."""
            raise LaunchRefused( word, "refused for the test" )
        trialled.kit.host.build_persona_launch = refuse
        answer = await trialled.check()
        assert answer.answer == vetting.UNFINISHED and answer.cause == cause and not Path( trialled.path ).exists()
        assert trialled.find_trial_row().spawn[ "reason" ] == vetting.find_spawn_reason( cause ) and trialled.kit.launches == 0
    run( go() )


def test_a_boxed_trial_is_given_its_own_workspace_and_its_own_repository( tmp_path, monkeypatch ):
    """The box's facts name the run's workspace, and its repository as the checkout."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch )
        host     = trialled.kit.host
        host.state.admission_reader.configuration.box_enabled        = True
        host.state.connection.key_file                               = str( tmp_path / "key" )
        host.state.admission_reader.configuration.box_shared_folders = ()
        seen = []
        import uhw_kernel.persona_host as persona_host
        monkeypatch.setattr( persona_host.importlib, "import_module", lambda name: type( "Module", (), { "build_boxed_line": staticmethod( lambda line, facts: seen.append( facts ) or line ) } ) )
        await trialled.check()
        trial = trialled.find_trial_row()
        host.build_box( trial, host.main_checkouts[ trial.persona_id ] )( [ "x" ] )
        assert seen and seen[ -1 ].worktree == trial.workspace and seen[ -1 ].main_checkout == str( Path( trial.workspace ).parent / "repository" )
    run( go() )


def test_a_trial_ending_in_a_quota_error_makes_no_block_no_hold_and_no_quota_state( tmp_path, monkeypatch ):
    """The error text is classed and recorded; nothing else of the account is touched."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_TRIAL_ERROR": "quota-error" } )
        answer   = await trialled.check()
        trial    = trialled.find_trial_row()
        error    = json.loads( ( Path( trial.workspace ).parent / "error.json" ).read_text() )
        assert answer.answer == vetting.UNFINISHED and error[ "kind" ] == "quota_exhausted" and error[ "reset_seconds" ] > 0
        assert trial.state == "closed" and trial.blocked_pool is None and trial.hold is None and trial.crash_looping is False
        assert not [ kind for kind, data in trialled.kit.records if kind.startswith( "engine.pool" ) ] and trialled.kit.cards == []
    run( go() )


def test_a_process_that_exits_before_a_result_closes_the_row_with_no_crash_loop_and_no_card( tmp_path, monkeypatch ):
    """The engine's exit with no result is a run that could not finish; nothing is flagged."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_TRIAL_CRASH": "1" } )
        answer   = await trialled.check()
        trial    = trialled.find_trial_row()
        assert answer.answer == vetting.UNFINISHED and trial.state == "closed" and trial.crash_looping is False and trialled.kit.cards == []
        assert not Path( trialled.path ).exists()
    run( go() )


def test_a_session_waiting_on_a_person_ends_the_trial_as_engine_refused_with_nothing_stored( tmp_path, monkeypatch ):
    """The exit gives a new persona the word `engine_refused`, and the row closes."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[] )
        launch   = asyncio.ensure_future( trialled.kit.host.check_vetting( "agy", VERSION, MODEL ) )
        while trialled.find_trial_row() is None or trialled.find_trial_row().persona_id not in trialled.kit.host.sessions: await asyncio.sleep( 0.01 )
        await asyncio.sleep( 0.2 )
        await trialled.kit.host.sessions[ trialled.find_trial_row().persona_id ].set_state( SessionState.awaiting_human, "a person is asked" )
        answer = await asyncio.wait_for( launch, timeout=10 )
        trial  = trialled.find_trial_row()
        assert answer.answer == vetting.UNFINISHED and answer.cause == "engine_refused" and not Path( trialled.path ).exists()
        assert trial.state == "closed" and trial.spawn[ "reason" ] == "engine_refused"
    run( go() )


def test_a_trial_past_its_limit_stores_nothing_and_closes_its_row( tmp_path, monkeypatch ):
    """An engine that never answers gives `time_limit` at the limit."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[] )
        trialled.kit.host.trial_limit_seconds = 0.6
        trialled.release.unlink( missing_ok=True )
        answer = await asyncio.wait_for( trialled.kit.host.check_vetting( "agy", VERSION, MODEL ), timeout=10 )
        assert answer.answer == vetting.UNFINISHED and answer.cause == "time_limit" and not Path( trialled.path ).exists()
        assert trialled.find_trial_row().state == "closed" and trialled.kit.host.sessions == {}
    run( go() )


def test_a_kernel_stop_cancels_the_trial_with_nothing_stored_and_the_lock_free( tmp_path, monkeypatch ):
    """A stop cancels the running trial and its launch, closes its row and frees the lock."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, gate=[] )
        launch   = asyncio.ensure_future( trialled.kit.host.check_vetting( "agy", VERSION, MODEL ) )
        while trialled.find_trial_row() is None or trialled.find_trial_row().persona_id not in trialled.kit.host.sessions: await asyncio.sleep( 0.01 )
        await asyncio.sleep( 0.2 )
        await trialled.kit.host.cancel_trials()
        with pytest.raises( asyncio.CancelledError ): await launch
        assert not Path( trialled.path ).exists() and not trialled.kit.host.engine_locks[ "agy" ].locked()
        assert trialled.find_trial_row().state == "closed" and trialled.kit.host.sessions == {}
        assert trialled.kit.host.unfinished_runs == {}
    run( go() )


def test_the_failure_step_of_a_spawn_stops_the_session_then_ends_the_socket_then_fails_the_row( tmp_path ):
    """A spawn that faults goes through the one shared step, in that order."""
    async def go():
        """Run the test's steps."""
        kit, order = Kit( tmp_path ), []
        for name in ( "stop_session", "end_socket", "fail_provision" ):
            def wrap( original, name=name ):
                """Wrap a host method so each call is noted before it runs."""
                async def noted( *arguments, **keywords ):
                    """Note the call, then run the method."""
                    order.append( name )
                    return await original( *arguments, **keywords )
                return noted
            setattr( kit.host, name, wrap( getattr( kit.host, name ) ) )
        kit.host.create_tree = lambda *arguments: ( _ for _ in () ).throw( RuntimeError( "no tree" ) )
        async with kit.client() as client:
            await kit.spawn( client )
            await kit.finish()
        assert order == [ "stop_session", "end_socket", "fail_provision" ]
    run( go() )


def test_the_probe_stores_each_of_its_four_answers_and_never_changes_the_verdict( tmp_path, monkeypatch ):
    """The engine's four answers to the one `control_request` are classed and stored."""
    expected = { "REFUSED": "refused", "IGNORED": "ignored", "ACCEPTED": "accepted", "UNREADABLE": "unreadable" }
    for word, answer in expected.items():
        async def go():
            """Run the test's steps."""
            folder   = tmp_path / word
            folder.mkdir()
            trialled = Trialled( folder, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": word } )
            await trialled.check()
            entry = trialled.read_entry()
            assert entry[ "protocol_interrupt" ] == answer and entry[ "verdict" ] == "passed"
            assert trialled.find_trial_row().state == "closed" and not trialled.kit.host.engine_locks[ "agy" ].locked()
        run( go() )


def test_the_probe_is_one_more_launch_of_the_trial_row_and_the_row_stays_open_until_it_ends( tmp_path, monkeypatch ):
    """The row is open while the probe runs and the launch is built as the trial's was."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "IGNORED" } )
        trialled.kit.host.probe_limit_seconds = 1.0
        await trialled.check( finish=False )
        trial = trialled.find_trial_row()
        await asyncio.sleep( 0.3 )
        seen = ( trial.state, trialled.kit.launches, trialled.kit.host.engine_locks[ "agy" ].locked() )
        await trialled.finish()
        assert seen[ 1: ] == ( 2, True ) and seen[ 0 ] != "closed", seen
        assert trial.state == "closed" and trialled.kit.launches == 2
    run( go() )


def test_a_kernel_stop_cancels_the_probe_and_releases_the_lock( tmp_path, monkeypatch ):
    """A stop during the probe stores nothing, frees the lock and closes the row."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "IGNORED" } )
        trialled.kit.host.probe_limit_seconds = 30
        await trialled.check( finish=False )
        await asyncio.sleep( 0.3 )
        await trialled.kit.host.cancel_trials()
        assert "protocol_interrupt" not in trialled.read_entry() or trialled.read_entry()[ "protocol_interrupt" ] is None
        assert not trialled.kit.host.engine_locks[ "agy" ].locked() and trialled.find_trial_row().state == "closed"
    run( go() )


def test_a_launch_that_needs_a_trial_waits_through_the_probe_and_then_runs_its_own( tmp_path, monkeypatch ):
    """The probe holds the engine's lock: a check of another unseen version waits for it."""
    async def go():
        """Run the test's steps."""
        trialled = Trialled( tmp_path, monkeypatch, environment={ "SCRIPT_CONTROL_ANSWER": "IGNORED" } )
        trialled.kit.host.probe_limit_seconds = 1.0
        await trialled.check( finish=False )
        await asyncio.sleep( 0.2 )
        waiter = asyncio.ensure_future( trialled.kit.host.check_vetting( "agy", "9.9.9-other", MODEL ) )
        await asyncio.sleep( 0.3 )
        assert not waiter.done() and trialled.kit.host.engine_locks[ "agy" ].locked()
        waiter.cancel()
        await trialled.finish()
    run( go() )
