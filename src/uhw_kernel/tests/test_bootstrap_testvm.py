"""
Acceptance Bootstrap-1 to Bootstrap-4, and the setup step in a real box (AK5).

Tests are marked `testvm`, deselected by default (`-m "not testvm"`). All but the last need `agy` signed
in, port 8000 serving and no other kernel running. Each kernel runs on a clone of lupin's checkout and
reads a clone of PiP made in the test's own folder (`bootstrap_support`).
Bootstrap-5 and Bootstrap-6 are not here: they need the re-spin handshake.
"""
import json
import time
from pathlib import Path

import pytest

from uhw_kernel import rendered_places
from uhw_kernel.settings_digest import compute_text_digest
from uhw_kernel.tests import bootstrap_support as support
from uhw_kernel.tests import pip_stand_in
from uhw_kernel.tests.lupin_clone import clone_lupin_checkout, require_checkout_unchanged
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, run_command, run_kernel_on_clone, stop_persona
from uhw_kernel.tests.test_setup_step import FakeAdmission, Kit, build_kit, read_setup, spawn
from uhw_kernel.tests.test_testvm import start_on_the_real_files

pytestmark = pytest.mark.testvm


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
        - `start( text )` returns a `Running`; with None the clone holds no project file.
        - lupin's checkout is as it was when the test ends.

    Raises:
        - AssertionError when a kernel already answers, or lupin's checkout changed
    """
    start_on_the_real_files()
    assert run_command( "kernel", "status" )[ 0 ] != 0, "a kernel already answers on the socket: stop it before this test"
    running = []
    with require_checkout_unchanged():
        def start( project_text ):
            """Ensures: the kernel answers."""
            clone, variables = clone_lupin_checkout( tmp_path ), {}

            def prepare( path ):
                """Ensures: the project file and PiP's clone."""
                support.set_project_file( path, project_text )
                variables.update( support.build_pip_clone( tmp_path ) )
                return variables
            process = run_kernel_on_clone( clone, prepare )
            next( process )
            running.append( process )
            return Running( clone, variables )
        try: yield start
        finally:
            for process in running:
                for _ in process: pass


def spawn_persona( tmp_path ):
    """Ensures: returns ( exit code, row ) of one spawn, not waiting for its first turn."""
    manifest = tmp_path / "implementer.yaml"
    manifest.write_text( support.build_manifest_text(), encoding="utf-8" )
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
        - the row and `session.spawned` carry the commit and the digest of the mandates
        - a failing setup command is recorded and the spawn goes on

    Would miss: whether the engine loads any skill; Fleet-2's occupied path; the alert's level; a file the engine
    writes after the checks.
    """
    running = start_kernel( support.build_project_text( setup=[ "false" ] ) )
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
    running = start_kernel( support.build_project_text( groups=[ "session" ] ) )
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
    running = start_kernel( support.build_project_text( groups=[ "session" ] ) )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    persona_id, tree = row[ "persona_id" ], Path( row[ "workspace" ] )
    try:
        wait_for_turns( row[ "log_dir" ], 1 )
        command = support.build_memento_command( running.checkout )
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


def test_the_setup_commands_run_in_the_real_box_which_holds_the_main_checkout_and_the_rendered_places( home_folder ):
    """
    AK5: the spawn's setup step on the real box, with no engine; the launch is a stand-in.

    Ensures:
        - a command writes in the new tree, and a write beside the main checkout's `.git` or into `.agents` fails
        - each command's result is recorded and the spawn goes on

    Would miss: whether lupin's own link script works inside the box; the order against a real tree cut by git;
    a box on an engine.
    """
    box_line = pytest.importorskip( "uhw_trust_gate.box_line" )
    assert box_line.Host().find_program( "bwrap" ), "bubblewrap is not installed on this host"
    commands = [ "echo ran > ran.txt", "echo x > ../../../main/escaped", "echo x > .agents/escaped" ]
    kit = build_kit( home_folder, commands=commands )
    del kit.host.build_box                                                  # the host's own, on the real `build_boxed_line`
    ( home_folder / "other" ).mkdir()
    admission = FakeAdmission( True )
    admission.configuration = Kit( home_folder / "other" ).host.state.admission_reader.configuration
    kit.host.state.admission_reader = admission
    kit.host.state.connection.key_file = "~/.lupin/keys/kernel"
    for name in ( "main/.git", "home/.gemini/antigravity-cli", "home/.gemini/config" ): ( home_folder / name ).mkdir( parents=True, exist_ok=True )
    row, _ = spawn( kit )
    assert row.spawn == { "status": "spawned" }, row.spawn
    codes = [ step[ "exit_code" ] for step in read_setup( kit ) ]
    assert codes[ 0 ] == 0 and codes[ 1 ] != 0 and codes[ 2 ] != 0, codes
    assert ( kit.tree / "ran.txt" ).read_text() == "ran\n"
    assert not ( home_folder / "main" / "escaped" ).exists() and not ( kit.tree / ".agents" / "escaped" ).exists()
    assert str( kit.tree / ".agents" ) in rendered_places.list_rendered_places( str( kit.tree ) )
