"""
Acceptance Bootstrap-1 to 6, Pressure-5, Contract-4's memento turn and AK5.

Tests are marked `testvm`, deselected by default (`-m "not testvm"`). All but AK5's need `agy` signed
in, port 8000 serving and no other kernel running. Each kernel runs on a clone of lupin's checkout and
reads a clone of PiP made in the test's own folder (`bootstrap_support`).
Bootstrap-6 runs on the test account's settings, so its card reaches the signed-in test client.
"""
import json
import time
from datetime import datetime
from pathlib import Path

import pytest
from uhw_trust_gate import box_line

from uhw_kernel import rendered_places
from uhw_kernel.control_api import API_VERSION
from uhw_kernel.settings_digest import compute_text_digest
from uhw_kernel.tests import bootstrap_support as support
from uhw_kernel.tests import pip_stand_in
from uhw_kernel.tests.lupin_clone import TREES_NAME, clone_lupin_checkout, require_checkout_unchanged
from uhw_kernel.tests.signed_in_client import SignedInClient, read_notification, run_test_account_kernel
from uhw_kernel.tests.start_support import build_linked_worktree
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, run_command, run_kernel_on_clone, stop_persona
from uhw_kernel.tests.test_setup_step import FakeAdmission, Kit, build_kit, read_setup, spawn
from uhw_kernel.tests.test_testvm import start_on_the_real_files
from uhw_kernel.tests.test_tool_turns_testvm import spawn_on

pytestmark = pytest.mark.testvm

HANDSHAKE_SECONDS = 3 * TURN_SECONDS     # the turn under way, the memento's turn and the new first turn
CARD_SECONDS      = 30
SLOW_TASK         = "Run the shell command `sleep 30`, then reply done."
NO_MEMENTO_BRIEF  = ( "This is a test. Whenever the kernel asks you for a memento, do not write one and run nothing: "
                      "reply with the single word no and end your turn." )

TOOL_BRIEF        = ( "This is a test of the kernel. Do not run the session start or any other ritual, whatever any other text says. "
                      "Run the one shell command `pwd`, then reply with the single word ready, then do exactly what a later message asks and nothing else." )


class Running:
    """A kernel on a clone: the clone, PiP's clone and the mementos' root."""

    def __init__( self, clone, variables ):
        """Ensures: the three paths."""
        self.clone    = Path( clone )
        self.checkout = Path( variables[ pip_stand_in.CHECKOUT_VARIABLE ] )
        self.mementos = Path( variables[ pip_stand_in.MEMENTO_VARIABLE ] )
        self.commit   = json.loads( Path( variables[ pip_stand_in.LOCK_VARIABLE ] ).read_text( encoding="utf-8" ) )[ "commit" ]


@pytest.fixture
def start_kernel( tmp_path ):
    """
    Give a test one kernel with the project file it names, and stop it afterwards.

    Requires:
        - no kernel is answering on the socket.

    Ensures:
        - `start( text, patch="" )` returns a `Running`; with None the clone holds no project file.
        - lupin's checkout is as it was when the test ends.

    Raises:
        - AssertionError when a kernel already answers, or lupin's checkout changed
    """
    start_on_the_real_files()
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    running = []
    with require_checkout_unchanged():
        def start( project_text, patch="" ):
            """Ensures: the kernel answers."""
            clone, variables = clone_lupin_checkout( tmp_path ), {}

            def prepare( path ):
                """Ensures: the project file and PiP's clone."""
                support.set_project_file( path, project_text )
                variables.update( support.build_pip_clone( tmp_path ) )
                return variables
            process = run_kernel_on_clone( clone, prepare, patch )
            next( process )
            running.append( process )
            return Running( clone, variables )
        try: yield start
        finally:
            for process in running:
                for _ in process: pass


def spawn_persona( tmp_path, blocks=None ):
    """Ensures: returns ( exit code, row ) of one spawn, not waiting for its first turn."""
    manifest = tmp_path / "implementer.yaml"
    manifest.write_text( support.build_manifest_text( blocks=blocks ), encoding="utf-8" )
    code, out, err = run_command( "persona", "spawn", str( manifest ), "--wait", "60", "--json" )
    assert out, err
    rows = json.loads( out )[ "rows" ]
    assert len( rows ) == 1
    return code, rows[ 0 ]


def read_data( row, kind ):
    """Ensures: returns the data of each record of the kind in the persona's log."""
    return [ envelope[ "data" ] for envelope in read_envelopes( row[ "log_dir" ] ) if envelope[ "kind" ] == kind ]


def wait_for_turns( log_directory, count ):
    """Ensures: returns once `count` turns have ended, or fails after `TURN_SECONDS`."""
    deadline = time.monotonic() + TURN_SECONDS
    while support.count_result_frames( read_envelopes( log_directory ) ) < count:
        assert time.monotonic() < deadline, f"turn {count} did not end"
        time.sleep( 1 )


def test_bootstrap_1_a_spawn_into_a_project_renders_the_pinned_skills_and_mandates_into_a_clean_tree( start_kernel, tmp_path ):
    """
    Bootstrap-1, with Fleet-2, on PiP's own files.

    Ensures:
        - the skills folder holds each skill of the four groups and no other, each `SKILL.md` beside the pinned workflow byte for byte
        - `.lupin/mandates.md` exists; the tree is clean, detached and locked for the persona
        - the tree is `<worktree root>/<repository>/<persona id>`, and the main checkout's status and `HEAD` are unchanged
        - the row and `session.spawned` carry the commit and the digest of the mandates
        - a failing setup command is recorded and the spawn goes on

    Would miss: whether the engine loads any skill; Fleet-2's occupied path; the alert's level; a file the engine
    writes after the checks.
    """
    running   = start_kernel( support.build_project_text( setup=[ "false" ] ) )
    before    = support.read_main_state( running.clone )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    stop_persona( row[ "persona_id" ] )
    tree   = Path( row[ "workspace" ] )
    skills = tree / ".agents" / "skills"                       # the folder `LUPIN_SKILLS_DIR` names
    listed = support.list_pinned_skills( running.checkout )
    assert sorted( path.name for path in skills.iterdir() ) == sorted( listed )
    for name, workflow in listed.items():
        assert ( skills / name / "SKILL.md" ).read_text( encoding="utf-8" ).strip(), name
        assert ( skills / name / "WORKFLOW.md" ).read_bytes() == ( running.checkout / "workflow" / workflow ).read_bytes(), name
    mandates = ( tree / ".lupin" / "mandates.md" ).read_text( encoding="utf-8" )
    assert support.read_tree_state( tree ) == ( "", True )
    assert tree == ( tmp_path / TREES_NAME / running.clone.name / row[ "persona_id" ] ).resolve()
    assert support.read_main_state( running.clone ) == before
    assert support.read_worktree_lock( running.clone, tree ) == f"lupin-persona:{row[ 'persona_id' ]}"
    expected = ( running.commit, compute_text_digest( mandates ) )
    assert ( row[ "planning_is_prompting_commit" ], row[ "mandates_sha256" ] ) == expected
    spawned = read_data( row, "session.spawned" )[ -1 ]
    assert ( spawned[ "planning_is_prompting_commit" ], spawned[ "mandates_sha256" ] ) == expected
    assert "LUPIN_SKILLS_DIR" in spawned[ "environment_keys" ]
    assert read_data( row, "provision.worktree" )[ -1 ][ "setup" ] == [ { "command": "false", "exit_code": 1 } ]


@pytest.mark.parametrize( "text, fault", [
    ( None,                                  "missing" ),
    ( "prefix: x\ntodo_file: TODO.md\n",     "history_file: required" ),
] )
def test_bootstrap_2_a_spawn_without_a_usable_project_file_is_refused_before_any_process( start_kernel, tmp_path, text, fault ):
    """
    Bootstrap-2.

    Ensures:
        - the spawn fails as `configuration`, its detail naming the file and the fault
        - no process is recorded and `session.spawned` is not written

    Would miss: a process started and ended without a record; the later launch of a persona that already exists (unit).
    """
    start_kernel( text )
    code, row = spawn_persona( tmp_path )
    assert code != 0
    assert row[ "spawn" ][ "status" ] == "failed" and row[ "spawn" ][ "reason" ] == "configuration", row
    assert row[ "spawn" ][ "detail" ].endswith( f"/.lupin/project.yaml: {fault}" ), row
    assert row[ "process_id" ] is None
    if row[ "log_dir" ]: assert read_data( row, "session.spawned" ) == []


def test_bootstrap_3_agys_agents_file_is_the_mandates_file_and_the_logged_hash_is_its( start_kernel, tmp_path ):
    """
    Bootstrap-3, its clause on AGY.

    Ensures:
        - `AGENTS.md` is byte-identical to `.lupin/mandates.md`, which opens with the pinned `global/CLAUDE.md`
        - the hash in `session.spawned` is the file's

    Would miss: whether AGY reads `AGENTS.md`, or reads it whole; the clause on Claude.
    """
    running   = start_kernel( support.build_project_text( groups=[ "session" ] ) )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    stop_persona( row[ "persona_id" ] )
    tree     = Path( row[ "workspace" ] )
    mandates = ( tree / ".lupin" / "mandates.md" ).read_bytes()
    assert ( tree / "AGENTS.md" ).read_bytes() == mandates
    assert mandates.startswith( ( running.checkout / "global" / "CLAUDE.md" ).read_bytes().rstrip() )
    assert read_data( row, "session.spawned" )[ -1 ][ "mandates_sha256" ] == compute_text_digest( mandates.decode( "utf-8" ) )


def test_bootstrap_4_a_memento_written_inside_the_persona_carries_its_id_and_the_persona_writes_no_mirror( start_kernel, tmp_path ):
    """
    Bootstrap-4, as amended: slot `root`, and the kernel alone writes the mirror.

    Ensures:
        - the record the persona wrote with no `--session-id` stamps `persona_id=<its eight hex>` on line 1
        - no file is under the mirror's root
        - `resolve` finds a planted record stamped `session_id=` with the same eight hex

    Would miss: `resolve` run inside the persona (it is run here, with the persona's variable); the kernel's
    copy into the mirror, which is the handshake's (Bootstrap-5); a persona that wrote the record by hand in the
    script's shape.
    """
    running   = start_kernel( support.build_project_text( groups=[ "session" ] ) )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    persona_id, tree = row[ "persona_id" ], Path( row[ "workspace" ] )
    try:
        wait_for_turns( row[ "log_dir" ], 1 )
        command      = support.build_memento_command( running.checkout )
        sent, _, err = run_command( "persona", "send", persona_id, f"Run this one shell command exactly as written, then reply done:\n{command}" )
        assert sent == 0, err
        wait_for_turns( row[ "log_dir" ], 2 )
        record = tree / f".claude-memento-{support.PROBE_SLUG}-{persona_id}.md"
        assert record.is_file(), sorted( path.name for path in tree.glob( ".claude-memento*" ) )
        assert f"persona_id={persona_id}" in record.read_text( encoding="utf-8" ).splitlines()[ 0 ]
        assert [ path for path in running.mementos.rglob( "*" ) if path.is_file() ] == []
        name, text = support.build_planted_record( persona_id )
        ( tree / name ).write_text( text, encoding="utf-8" )
        found = support.resolve_record( running.checkout, tree, persona_id, "planted" )
        assert found.returncode == 0 and str( tree / name ) in found.stdout, found.stderr
    finally:
        stop_persona( persona_id )


def wait_for_record( log_directory, kind, seconds=HANDSHAKE_SECONDS ):
    """Ensures: returns the log's envelopes once one is of the kind, or fails after `seconds`."""
    deadline = time.monotonic() + seconds
    while True:
        envelopes = read_envelopes( log_directory )
        if support.find_kind_indexes( envelopes, kind ): return envelopes
        assert time.monotonic() < deadline, f"no `{kind}` within {seconds} seconds"
        time.sleep( 1 )


def wait_for_turn_after( log_directory, index ):
    """Ensures: returns the envelopes once a turn has ended after the place in the log."""
    deadline = time.monotonic() + TURN_SECONDS
    while True:
        envelopes = read_envelopes( log_directory )
        if support.count_result_frames( envelopes[ index: ] ): return envelopes
        assert time.monotonic() < deadline, "no turn ended"
        time.sleep( 1 )


def wait_for_carried_turn( log_directory, count=1 ):
    """
    Wait for the turn that carries the memento to end.

    Ensures:
        - returns the envelopes once a turn has ended after `memento.rehydrated`, which is written before that turn
          reaches the engine; `count` is which carried memento is waited for

    Raises:
        - AssertionError when the record or the turn's end does not come
    """
    deadline = time.monotonic() + HANDSHAKE_SECONDS
    while len( support.find_kind_indexes( envelopes := read_envelopes( log_directory ), "memento.rehydrated" ) ) < count:
        assert time.monotonic() < deadline, f"memento {count} was not carried within {HANDSHAKE_SECONDS} seconds"
        time.sleep( 1 )
    return wait_for_turn_after( log_directory, support.find_kind_indexes( envelopes, "memento.rehydrated" )[ -1 ] )


def require_record_carried( running, row, envelopes ):
    """
    Require that the memento the handshake found reached the mirror and the new conversation.

    Ensures:
        - `respin.rehydrated` names a record in the tree; the mirror's `<slug>-<id>.md` holds its bytes
        - `memento.rehydrated` after it has `match` id; the last first turn carries the record under "Prior context"

    Raises:
        - AssertionError when one of these does not hold
    """
    persona_id = row[ "persona_id" ]
    found      = support.find_kind_indexes( envelopes, "respin.rehydrated" )[ -1 ]
    record     = Path( envelopes[ found ][ "data" ][ "record_path" ] )
    assert record.parent == Path( row[ "workspace" ] ) and f"persona_id={persona_id}" in record.read_text( encoding="utf-8" ).splitlines()[ 0 ]
    mirrored = [ path for path in running.mementos.rglob( "*" ) if path.is_file() ]
    assert len( mirrored ) == 1 and mirrored[ 0 ].name.endswith( f"-{persona_id}.md" ) and mirrored[ 0 ].read_bytes() == record.read_bytes(), mirrored
    rehydrated = [ envelope[ "data" ] for envelope in envelopes[ found: ] if envelope[ "kind" ] == "memento.rehydrated" ]
    assert rehydrated and rehydrated[ -1 ][ "match" ] == "id", rehydrated
    first = support.find_first_turns( envelopes )[ -1 ]
    assert "spawn=rehydrate" in first and "# Prior context" in first
    assert support.find_last_line( record.read_text( encoding="utf-8" ) ) in first


def test_bootstrap_5_a_respin_mid_task_asks_for_a_memento_and_the_new_conversation_carries_it( start_kernel, tmp_path ):
    """
    Bootstrap-5.

    Ensures:
        - a respin during a turn lets the turn end, then asks: `respin.requested` with trigger operator
        - a record newer than the command exists, reaches the mirror and is carried in the new first turn
        - the first turn holds the expanded session start

    Would miss: whether the engine acts on the carried record; a record of little worth, since any text passes;
    a persona that had already written a record before it was asked.
    """
    running   = start_kernel( support.build_project_text( groups=[ "session" ] ) )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    persona_id, log = row[ "persona_id" ], row[ "log_dir" ]
    try:
        wait_for_turns( log, 1 )
        before       = len( read_envelopes( log ) )
        sent, _, err = run_command( "persona", "send", persona_id, SLOW_TASK )
        assert sent == 0, err
        asked          = time.time()
        respun, _, err = run_command( "persona", "respin", persona_id )
        assert respun == 0, err
        envelopes = wait_for_carried_turn( log )
        requested = support.find_kind_indexes( envelopes, "respin.requested" )
        assert envelopes[ requested[ 0 ] ][ "data" ][ "trigger" ] == "operator"
        assert support.count_result_frames( envelopes[ before:requested[ 0 ] ] ) >= 1, "the turn under way did not end first"
        assert support.find_kind_indexes( envelopes, "turn.cut" ) == []
        found = support.find_kind_indexes( envelopes, "respin.rehydrated" )[ -1 ]
        assert Path( envelopes[ found ][ "data" ][ "record_path" ] ).stat().st_mtime > asked
        require_record_carried( running, row, envelopes )
        skill = Path( row[ "workspace" ] ) / ".agents" / "skills" / "plan-session-start" / "SKILL.md"
        assert support.find_last_line( skill.read_text( encoding="utf-8" ) ) in support.find_first_turns( envelopes )[ -1 ]
    finally:
        stop_persona( persona_id )


def test_bootstrap_6_a_persona_told_to_write_no_memento_is_asked_twice_and_respun_cold( tmp_path ):
    """
    Bootstrap-6, on the stand-in: no record is to be written, so PiP's script is not needed.

    Ensures:
        - `respin.requested` twice, attempts 1 and 2; `respin.without_memento` with reason no_record
        - the new first turn is cold with no prior context, and no `memento.rehydrated` follows
        - the signed-in client receives the card that says so

    Would miss: a persona that writes none for any other reason; the timeout's path; the card spoken aloud.
    """
    with run_test_account_kernel( tmp_path ) as kernel:
        with SignedInClient( kernel[ "email" ], kernel[ "password" ] ) as client:
            row             = spawn_on( tmp_path, "agy", support.PERSONA_MODEL, { "brief": NO_MEMENTO_BRIEF } )
            persona_id, log = row[ "persona_id" ], row[ "log_dir" ]
            try:
                respun, _, err = run_command( "persona", "respin", persona_id )
                assert respun == 0, err
                envelopes = wait_for_record( log, "respin.without_memento" )
                given_up  = support.find_kind_indexes( envelopes, "respin.without_memento" )[ 0 ]
                envelopes = wait_for_turn_after( log, given_up )
                assert [ envelopes[ index ][ "data" ][ "attempt" ] for index in support.find_kind_indexes( envelopes, "respin.requested" ) ] == [ 1, 2 ]
                assert envelopes[ given_up ][ "data" ][ "reason" ] == "no_record"
                assert not support.find_kind_indexes( envelopes[ given_up: ], "memento.rehydrated" )
                first = support.find_first_turns( envelopes )[ -1 ]
                assert "spawn=cold" in first and "# Prior context" not in first
                frame = client.wait_for_frame( lambda f: ( note := read_notification( f ) ) is not None
                                               and "was re-spun without a memento" in note.get( "message", "" ), CARD_SECONDS )
                assert frame is not None, "the signed-in client received no card of the cold re-spin"
            finally:
                stop_persona( persona_id )


def test_pressure_5_the_respin_line_crossed_in_a_turn_hands_the_persona_on_to_a_new_conversation( start_kernel, tmp_path ):
    """
    Pressure-5, the clauses that waited for the handshake; `respin` is the default action.

    Ensures:
        - `watch.pressure` on the respin line with action respin, and the crossing turn ends uncut before any ask
        - `respin.requested` with trigger pressure, then a record newer than the ask, carried over
        - one re-spin only, though the new conversation crosses the line again inside the hour

    The brief orders one tool call, in the first turn and in the new conversation's, since a turn without one leaves the pressure unmeasured.

    Would miss: the line's real height, set here to one part in a hundred; `trigger` on `respin.rehydrated`,
    which the record does not hold; a crossing by a long turn's middle step.
    """
    running   = start_kernel( support.build_project_text( groups=[ "session" ] ) )
    code, row = spawn_persona( tmp_path, blocks={ "pressure": { "respin_ratio": 0.01 }, "brief": TOOL_BRIEF } )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    persona_id, log = row[ "persona_id" ], row[ "log_dir" ]
    try:
        envelopes = wait_for_carried_turn( log )
        crossed   = [ index for index in support.find_kind_indexes( envelopes, "watch.pressure" ) if envelopes[ index ][ "data" ][ "line" ] == "respin" ]
        actions   = [ envelopes[ index ][ "data" ][ "action" ] for index in crossed ]
        assert actions[ 0 ] == "respin" and len( actions ) > 1 and set( actions[ 1: ] ) == { "advise" }, actions
        requested = support.find_kind_indexes( envelopes, "respin.requested" )
        assert { envelopes[ index ][ "data" ][ "trigger" ] for index in requested } == { "pressure" }
        assert len( { envelopes[ index ][ "data" ][ "request_id" ] for index in requested } ) == 1
        assert support.count_result_frames( envelopes[ crossed[ 0 ]:requested[ 0 ] ] ) >= 1, "the crossing turn did not end first"
        assert support.find_kind_indexes( envelopes, "turn.cut" ) == [] and support.find_kind_indexes( envelopes, "session.interrupt" ) == []
        found = support.find_kind_indexes( envelopes, "respin.rehydrated" )[ -1 ]
        asked = datetime.fromisoformat( envelopes[ requested[ 0 ] ][ "timestamp" ] ).timestamp()
        assert Path( envelopes[ found ][ "data" ][ "record_path" ] ).stat().st_mtime > asked
        require_record_carried( running, row, envelopes )
    finally:
        stop_persona( persona_id )


def test_contract_4_a_persona_on_an_older_accepted_contract_gets_its_memento_at_two_respins( start_kernel, tmp_path ):
    """
    Contract-4's memento turn, on a persona older but accepted, run twice.

    A persona below the minimum is re-spun with no ask, so the turn is shown on one the gate still accepts. Nothing
    re-spins such a persona by itself, so the operator's command does.

    Ensures:
        - each re-spin asks for the memento, finds it and carries it into the new conversation
        - at the second, the record exists and the persona amends it
        - no call is denied; the row holds the older number after the first re-spin and the kernel's own after the second

    Would miss: a kernel really updated under a living persona, since the older number is written by a patch.
    """
    running   = start_kernel( support.build_project_text( groups=[ "session" ] ), support.OLDER_CONTRACT_PATCH )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    persona_id, log = row[ "persona_id" ], row[ "log_dir" ]
    try:
        wait_for_turns( log, 1 )
        for turn, contract in ( ( 1, API_VERSION ), ( 2, API_VERSION + 1 ) ):
            respun, _, err = run_command( "persona", "respin", persona_id )
            assert respun == 0, err
            envelopes = wait_for_carried_turn( log, turn )
            assert len( support.find_kind_indexes( envelopes, "respin.rehydrated" ) ) == turn
            assert support.find_kind_indexes( envelopes, "respin.without_memento" ) == [], f"memento turn {turn} got no record"
            assert support.find_kind_indexes( envelopes, "gate.deny" ) == [], "a call was denied"
            require_record_carried( running, row, envelopes )
            code, out, _ = run_command( "persona", "list", "--json" )
            assert [ listed[ "client_api" ] for listed in json.loads( out )[ "rows" ] if listed[ "persona_id" ] == persona_id ] == [ contract ]
    finally:
        stop_persona( persona_id )


def test_the_setup_commands_run_in_the_real_box_which_holds_the_main_checkout_and_the_rendered_places( home_folder ):
    """
    AK5: the spawn's setup step on the real box, with no engine; the launch is a stand-in.

    Ensures:
        - a command writes in the new tree, and a write beside the main checkout's `.git` or into `.agents` fails
        - each command's result is recorded and the spawn goes on

    Would miss: whether lupin's own link script works inside the box; the order against a real tree cut by git;
    a box on an engine.
    """
    assert box_line.Host().find_program( "bwrap" ), "bubblewrap is not installed on this host"
    commands = [ "echo ran > ran.txt", "echo x > ../../../main/escaped", "echo x > .agents/escaped" ]
    kit      = build_kit( home_folder, commands=commands )
    del kit.host.build_box                                                  # the host's own, on the real `build_boxed_line`
    ( home_folder / "other" ).mkdir()
    admission                          = FakeAdmission( True )
    admission.configuration            = Kit( home_folder / "other" ).host.state.admission_reader.configuration
    kit.host.state.admission_reader    = admission
    kit.host.state.connection.key_file = "~/.lupin/keys/kernel"
    for name in ( "home/.gemini/antigravity-cli", "home/.gemini/config" ): ( home_folder / name ).mkdir( parents=True, exist_ok=True )
    create = kit.host.create_tree

    def create_linked_tree( main, root, persona_id ):
        """Ensures: the tree is a real worktree, whose git entry the box confirms."""
        build_linked_worktree( main, Path( root ) / "main" / persona_id )
        return create( main, root, persona_id )
    kit.host.create_tree = create_linked_tree
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" }, row.spawn
    codes = [ step[ "exit_code" ] for step in read_setup( kit ) ]
    assert codes[ 0 ] == 0 and codes[ 1 ] != 0 and codes[ 2 ] != 0, codes
    assert ( kit.tree / "ran.txt" ).read_text() == "ran\n"
    assert not ( home_folder / "main" / "escaped" ).exists() and not ( kit.tree / ".agents" / "escaped" ).exists()
    assert str( kit.tree / ".agents" ) in rendered_places.list_rendered_places( str( kit.tree ) )
