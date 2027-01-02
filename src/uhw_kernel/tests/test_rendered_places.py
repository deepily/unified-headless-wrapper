"""
The kernel's rendered places, a link where it writes, and the file rule's call.

The plan is the persona bootstrap spec's amendment for row 442.
"""
import asyncio
import errno
import os
import shutil
import stat
import subprocess
import threading
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from uhw_kernel import gate_reader, gate_reading, gate_rules, launch, rendered_places, worktree
from uhw_kernel.engine_account_host import TOKEN_FOLDER, UNIFIED_TOKEN_FILE, fix_token_modes
from uhw_kernel.gate_reader import RuleMatch
from uhw_kernel.launch import LaunchRefused, render_launch_files
from uhw_kernel.session import Session
from uhw_kernel.tests.gate_route_support import PERSONA_ID, GateHarness, build_hook_payload
from uhw_kernel.tests.start_support import build_linked_worktree
from uhw_kernel.tests.test_launch import make_context, make_manifest, make_row
from uhw_kernel.tests.test_launch_box import FakeAdmission, make_host
from uhw_kernel.tests.test_persona_host import Kit, read_persona_records, run as run_steps
from uhw_kernel.tests.test_persona_host_shim_launch import install_real_launch, set_settings

HOOK_NAMES = rendered_places.HOOK_FOLDERS
LINK_TAIL  = ( " is a link, and the kernel writes the tool gate's files only into a real folder of the persona's worktree; "
               "remove the link, then launch again" )
FILL_TAIL  = ( " holds files, and the kernel keeps that folder empty because the engine reads its hooks from it; "
               "remove what it holds, then launch again" )


@pytest.fixture( autouse=True )
def no_snap( monkeypatch ):
    """Ensures: the engine binary is never judged a snap."""
    monkeypatch.setattr( launch.jetski_family, "refuse_snap_binary", lambda path: None )


@pytest.fixture
def places( tmp_path ):
    """Ensures: ( worktree, the persona's folder in it, a folder outside ); one own file."""
    tree, own, outside = tmp_path / "tree", tmp_path / "tree" / "own", tmp_path / "kernel"
    own.mkdir( parents=True )
    ( own / "mine.json" ).write_text( "{}" )
    return tree, own, outside


def build_files( tree, outside ):
    """Ensures: the files a launch writes, as `build_launch` names them."""
    return { str( tree / ".agents" / "hooks.json" ): "KERNEL\n", str( tree / ".agents" / "agents" / "implementer.md" ): "KERNEL\n",
             str( tree / "AGENTS.md" ): "KERNEL\n", str( outside / "system-prompt.md" ): "KERNEL\n" }


def render( tree, outside ):
    """Render the fixture's files into the tree."""
    render_launch_files( str( tree ), build_files( tree, outside ) )


def read_refusal( tree, outside ):
    """Ensures: the sentence of the refused render, its reason word checked."""
    with pytest.raises( LaunchRefused ) as caught: render( tree, outside )
    assert caught.value.reason_word == "protected_folder_refused"
    return caught.value.sentence


def list_tree( tree ):
    """Ensures: every name under the tree with a link's target or a file's text."""
    found = {}
    for folder, folders, files in os.walk( tree ):
        for name in [ *folders, *files ]:
            path = os.path.join( folder, name )
            if os.path.islink( path ):   found[ os.path.relpath( path, tree ) ] = ( "link", os.readlink( path ) )
            elif os.path.isfile( path ): found[ os.path.relpath( path, tree ) ] = open( path, encoding="utf-8" ).read()
            else:                        found[ os.path.relpath( path, tree ) ] = None
    return found


# ---------------------------------------------------------------- the render

def test_a_new_worktree_holds_the_three_folders_empty_after_a_render( places ):
    """Ensures: three empty folders, the files written, no temporary file left."""
    tree, _, outside = places
    render( tree, outside )
    assert [ os.listdir( tree / name ) for name in HOOK_NAMES ] == [ [], [], [] ]
    assert sorted( os.listdir( tree / ".agents" ) ) == [ "agents", "hooks.json" ] and os.listdir( tree / ".agents" / "agents" ) == [ "implementer.md" ]
    assert ( outside / "system-prompt.md" ).read_text() == "KERNEL\n" and not [ name for name in list_tree( tree ) if name.endswith( ".tmp" ) ]
    render( tree, outside )                                                    # a second launch renders over the first


@pytest.mark.parametrize( "temporary", [ None, "mine.json", "absent.json" ] )
def test_a_link_at_a_rendered_file_or_the_old_temporary_name_is_not_written_through( places, temporary ):
    """Ensures: the hook file is a real file, and nothing lands behind the link."""
    tree, own, outside = places
    ( tree / ".agents" ).mkdir()
    name = "hooks.json" if temporary is None else "hooks.json.tmp"
    os.symlink( own / ( temporary or "mine.json" ), tree / ".agents" / name )
    render( tree, outside )
    hook = tree / ".agents" / "hooks.json"
    assert not hook.is_symlink() and hook.read_text() == "KERNEL\n"
    assert { entry: ( own / entry ).read_text() for entry in os.listdir( own ) } == { "mine.json": "{}" }


@pytest.mark.parametrize( "relative", [ ".agents", ".agents/agents", *HOOK_NAMES ] )
@pytest.mark.parametrize( "target", [ "own", "absent" ] )
def test_a_link_at_a_folder_refuses_before_anything_is_written( places, relative, target ):
    """Ensures: the ruled sentence with the path, and the tree as it was."""
    tree, own, outside = places
    ( tree / relative ).parent.mkdir( exist_ok=True )
    os.symlink( own if target == "own" else tree / "absent", tree / relative )
    before = list_tree( tree )
    assert read_refusal( tree, outside ) == f"the launch is refused: {tree / relative}{LINK_TAIL}"
    assert list_tree( tree ) == before and not outside.exists()


@pytest.mark.parametrize( "name", HOOK_NAMES )
@pytest.mark.parametrize( "content", [ "file", "folder", "link" ] )
def test_a_kept_folder_that_is_not_empty_refuses_and_nothing_is_deleted( places, name, content ):
    """Ensures: the ruled sentence with the path, nothing made, written or removed."""
    tree, own, outside = places
    ( tree / name ).mkdir()
    if content == "file":     ( tree / name / "hooks.json" ).write_text( '{"uhw-kernel":{"enabled":false}}' )
    elif content == "folder": ( tree / name / "inner" ).mkdir()
    else:                     os.symlink( own, tree / name / "hooks.json" )
    before = list_tree( tree )
    assert read_refusal( tree, outside ) == f"the launch is refused: {tree / name}{FILL_TAIL}"
    assert list_tree( tree ) == before and not outside.exists()


def test_a_folder_filled_between_two_launches_refuses_the_second( places ):
    """Ensures: the second launch refuses."""
    tree, _, outside = places
    render( tree, outside )
    ( tree / "_agent" / "hooks.json" ).write_text( "{}" )
    assert read_refusal( tree, outside ).endswith( FILL_TAIL )


@pytest.mark.parametrize( "relative", [ ".agents", ".agents/agents", *HOOK_NAMES ] )
@pytest.mark.parametrize( "kind", [ "file", "pipe" ] )
def test_something_that_is_no_folder_where_one_is_expected_refuses( places, relative, kind ):
    """Ensures: the accepted sentence, at once, for a file and for a pipe."""
    tree, _, outside = places
    ( tree / relative ).parent.mkdir( exist_ok=True )
    if kind == "file": ( tree / relative ).write_text( "x" )
    else:              os.mkfifo( tree / relative )
    assert read_refusal( tree, outside ) == rendered_places.NOT_FOLDER_SENTENCE.format( path=tree / relative )
    assert not outside.exists()


@pytest.mark.skipif( os.geteuid() == 0, reason="root opens any folder" )
def test_a_kept_folder_that_cannot_be_opened_refuses( places ):
    """Ensures: the accepted sentence."""
    tree, _, outside = places
    ( tree / "_agents" ).mkdir( mode=0o000 )
    try:     assert read_refusal( tree, outside ) == rendered_places.UNOPENED_SENTENCE.format( path=tree / "_agents" )
    finally: os.chmod( tree / "_agents", 0o755 )


@pytest.mark.parametrize( "relative", [ "AGENTS.md", ".agents/hooks.json", ".agents/agents/implementer.md" ] )
def test_a_folder_where_a_file_is_written_refuses_before_any_write( places, relative ):
    """Ensures: the accepted sentence and the tree as it was."""
    tree, _, outside = places
    ( tree / relative ).mkdir( parents=True )
    before = list_tree( tree )
    assert read_refusal( tree, outside ) == rendered_places.FOLDER_SENTENCE.format( path=tree / relative )
    assert list_tree( tree ) == before


@pytest.mark.parametrize( "relative", [ ".agents", ".agents/agents" ] )
def test_a_folder_swapped_for_a_link_during_the_render_is_not_written_through( places, monkeypatch, relative ):
    """
    A folder moved aside and replaced by a link after it was opened.

    Ensures:
        - nothing is written through the link, and the launch is refused with the link's sentence
    """
    tree, own, outside = places
    real = rendered_places.write_whole_file

    def swap_then_write( path, text, folder=None ):
        """Swap the folder before the first write, then write."""
        if folder is not None and not ( tree / "moved" ).exists():
            os.rename( tree / relative, tree / "moved" )
            os.symlink( own, tree / relative )
        real( path, text, folder )

    monkeypatch.setattr( rendered_places, "write_whole_file", swap_then_write )
    assert read_refusal( tree, outside ) == f"the launch is refused: {tree / relative}{LINK_TAIL}"
    assert os.listdir( own ) == [ "mine.json" ] and not outside.exists()


def test_a_folder_swapped_for_another_folder_during_the_render_refuses( places, monkeypatch ):
    """Ensures: the accepted sentence: what stands at the path is not what was written into."""
    tree, _, outside = places
    real = rendered_places.write_whole_file

    def swap_then_write( path, text, folder=None ):
        """Swap `.agents` for a new folder before the first write."""
        if folder is not None and not ( tree / "moved" ).exists():
            os.rename( tree / ".agents", tree / "moved" )
            ( tree / ".agents" ).mkdir()
        real( path, text, folder )

    monkeypatch.setattr( rendered_places, "write_whole_file", swap_then_write )
    assert read_refusal( tree, outside ) == rendered_places.MOVED_SENTENCE.format( path=tree / ".agents" )


def test_a_kept_folder_filled_during_the_render_refuses( places, monkeypatch ):
    """Ensures: the ruled sentence of a filled folder."""
    tree, _, outside = places
    real = rendered_places.write_whole_file

    def fill_then_write( path, text, folder=None ):
        """Fill `.agent` before a write."""
        if folder is not None: ( tree / ".agent" / "hooks.json" ).write_text( "{}" )
        real( path, text, folder )

    monkeypatch.setattr( rendered_places, "write_whole_file", fill_then_write )
    assert read_refusal( tree, outside ) == f"the launch is refused: {tree / '.agent'}{FILL_TAIL}"


@pytest.mark.parametrize( "target", [ "mine.json", "absent.json" ] )
def test_a_temporary_name_already_present_fails_the_write_and_is_not_followed( places, monkeypatch, target ):
    """Ensures: the write fails, and the link and its target stay."""
    tree, own, _ = places
    monkeypatch.setattr( rendered_places.secrets, "token_hex", lambda size: "fixed" )
    os.symlink( own / target, tree / ".hooks.json.fixed.tmp" )
    with pytest.raises( FileExistsError ): rendered_places.write_whole_file( str( tree / "hooks.json" ), "KERNEL\n" )
    assert ( tree / ".hooks.json.fixed.tmp" ).is_symlink() and os.listdir( own ) == [ "mine.json" ] and ( own / "mine.json" ).read_text() == "{}"
    assert not ( tree / "hooks.json" ).exists()


def test_a_write_that_fails_removes_its_temporary_file( places, monkeypatch ):
    """Ensures: no temporary file is left."""
    tree, _, _ = places

    def fail( *arguments, **keywords ):
        """Fail the rename."""
        raise OSError( "no" )

    monkeypatch.setattr( rendered_places.os, "replace", fail )
    with pytest.raises( OSError ): rendered_places.write_whole_file( str( tree / "hooks.json" ), "KERNEL\n" )
    assert os.listdir( tree ) == [ "own" ]


def write_kept( tree, by_folder, text="KERNEL\n" ):
    """Write `hooks.json` with `keep_existing`, by its path or into the open folder."""
    if not by_folder: return rendered_places.write_whole_file( str( tree / "hooks.json" ), text, keep_existing=True )
    folder = os.open( tree, rendered_places.FOLDER_FLAGS )
    try: rendered_places.write_whole_file( "hooks.json", text, folder, keep_existing=True )
    finally: os.close( folder )


@pytest.mark.parametrize( "by_folder", [ False, True ] )
def test_a_kept_file_has_one_name_from_the_moment_it_has_one( places, monkeypatch, by_folder ):
    """Ensures: the link count is 1 when the name is made, so a crash there leaves no second."""
    tree, _, _ = places
    real, seen = os.link, []

    def link_and_count( source, target, **keywords ):
        """Link, then note the count of names and the names."""
        real( source, target, **keywords )
        seen.append( ( os.lstat( tree / "hooks.json" ).st_nlink, sorted( os.listdir( tree ) ) ) )

    monkeypatch.setattr( rendered_places.os, "link", link_and_count )
    write_kept( tree, by_folder )
    assert seen == [ ( 1, [ "hooks.json", "own" ] ) ] and ( tree / "hooks.json" ).read_text() == "KERNEL\n"


@pytest.mark.parametrize( "by_folder", [ False, True ] )
def test_a_kept_file_has_no_name_while_it_is_written( places, monkeypatch, by_folder ):
    """Ensures: a write that fails, or a crash during it, leaves no name at all."""
    tree, _, _ = places
    seen = []

    def fail( descriptor ):
        """Note the names, then refuse the flush to disk."""
        seen.append( os.listdir( tree ) )
        raise OSError( errno.ENOSPC, "No space left on device" )

    monkeypatch.setattr( rendered_places.os, "fsync", fail )
    with pytest.raises( OSError, match="No space left" ): write_kept( tree, by_folder )
    assert seen == [ [ "own" ] ] and os.listdir( tree ) == [ "own" ]


def test_two_kept_writes_at_once_leave_one_file_with_one_name( places, monkeypatch ):
    """Ensures: one takes the name, the other is told it is taken, and neither adds a second."""
    tree, _, _ = places
    real, both, counts, outcomes = os.link, threading.Barrier( 2, timeout=10 ), [], []

    def link_together( source, target, **keywords ):
        """Wait until both have written, link, then note the count of names."""
        both.wait()
        real( source, target, **keywords )
        counts.append( os.lstat( target ).st_nlink )

    def run( text ):
        """Write and note the outcome."""
        try: write_kept( tree, False, text )
        except FileExistsError: outcomes.append( "taken" )
        else: outcomes.append( "made" )

    monkeypatch.setattr( rendered_places.os, "link", link_together )
    threads = [ threading.Thread( target=run, args=( text, ) ) for text in ( "one", "two" ) ]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert sorted( outcomes ) == [ "made", "taken" ] and counts == [ 1 ] and sorted( os.listdir( tree ) ) == [ "hooks.json", "own" ]


def test_a_kept_file_has_the_mode_of_any_other_file( places ):
    """Ensures: the mode is the one a plain write gives, under the same umask."""
    tree, _, _ = places
    before = os.umask( 0o002 )
    try: write_kept( tree, False )
    finally: os.umask( before )
    assert stat.S_IMODE( os.lstat( tree / "hooks.json" ).st_mode ) == 0o664


def test_a_filesystem_without_unnamed_files_raises_and_makes_no_name( places, monkeypatch ):
    """Ensures: the system's error is raised, with no fall back to a temporary name."""
    tree, _, _ = places
    real = os.open

    def refuse_unnamed( path, flags, *arguments, **keywords ):
        """Refuse a file with no name, as such a filesystem does."""
        if flags & os.O_TMPFILE == os.O_TMPFILE: raise OSError( errno.EOPNOTSUPP, "Operation not supported" )
        return real( path, flags, *arguments, **keywords )

    monkeypatch.setattr( rendered_places.os, "open", refuse_unnamed )
    with pytest.raises( OSError, match="not supported" ): write_kept( tree, False )
    assert os.listdir( tree ) == [ "own" ]


# ---------------------------------------------------------------- the list, and the launch

def test_the_bounds_and_the_six_places( tmp_path ):
    """Ensures: the bounds hold the five paths, and building them reads no file."""
    row = SimpleNamespace( persona_id="p1", role="implementer", workspace="/w/tree", cgroup_path=None )

    def read( path ):
        """No file is read."""
        raise AssertionError( path )

    bounds = gate_reader.build_persona_bounds( row, "/home/p", "~/k.key", "/main", read_text=read )
    assert bounds.rendered_places == ( "/w/tree/.agents", "/w/tree/AGENTS.md", "/w/tree/.agent", "/w/tree/_agents", "/w/tree/_agent", "/w/tree/.lupin" )


def test_a_first_launch_in_a_new_worktree_with_the_box_on_names_the_six_places( home_folder, monkeypatch ):
    """
    The host's own box and render, on the trust gate's real `build_boxed_line`.

    Ensures:
        - the render comes first, so the line is built; it holds each of the six places read-only
        - a launch the box then refuses leaves the rendered files in place
    """
    box_line = pytest.importorskip( "uhw_trust_gate.box_line" )
    monkeypatch.setattr( box_line.Host, "find_program", lambda self, name: f"/usr/bin/{name}" )
    host = make_host( home_folder, FakeAdmission( True ) )
    for name in ( "home/.gemini/antigravity-cli", "home/.gemini/config" ): ( home_folder / name ).mkdir( parents=True, exist_ok=True )
    row = make_row( home_folder )
    build_linked_worktree( home_folder / "main", Path( row.workspace ) )          # the box refuses a worktree whose git entry it cannot confirm
    row = SimpleNamespace( persona_id=row.persona_id, sender_id=row.sender_id, workspace=row.workspace, conversation_id=None, project="default", trial=False )
    host.registry.update_row, host.build_persona_launch = lambda persona_id, fields: None, launch.build_launch     # the real launch, not the kit's stand-in
    os.makedirs( host.get_persona_directory( row.persona_id ) )
    context  = replace( make_context( home_folder ), box=host.build_box( row, str( home_folder / "main" ) ) )
    launched = host.build_launch_with_files( make_manifest(), row, context )
    assert os.path.isdir( os.path.join( host.home, ".gemini", "config", "projects" ) )      # the kernel made it; no list here does
    for place in rendered_places.list_rendered_places( row.workspace ):
        assert [ "--ro-bind", place, place ] == launched.command[ launched.command.index( place ) - 1 : launched.command.index( place ) + 2 ], place

    def refuse( line ):
        """Refuse the line."""
        raise RuntimeError( "no box" )

    again = make_row( home_folder / "second" )
    again = SimpleNamespace( persona_id=again.persona_id, sender_id=again.sender_id, workspace=again.workspace, conversation_id=None, project="default", trial=False )
    with pytest.raises( LaunchRefused ): host.build_launch_with_files( make_manifest(), again, replace( make_context( home_folder ), box=refuse ) )
    assert os.path.isfile( os.path.join( again.workspace, ".agents", "hooks.json" ) ) and os.path.isdir( os.path.join( again.workspace, "_agent" ) )


def test_git_does_not_see_the_places( tmp_path ):
    """Ensures: a filled kept folder at the root is not in git's status; a deeper one is."""
    main = tmp_path / "main"
    main.mkdir()
    subprocess.run( [ "git", "init", "--quiet" ], cwd=main, check=True )
    worktree.append_exclude_patterns( main )
    for name in HOOK_NAMES:
        ( main / name ).mkdir()
        ( main / name / "hooks.json" ).write_text( "{}" )
    def read_status():
        """Return git's status of every untracked file."""
        return subprocess.run( [ "git", "status", "--porcelain", "-uall" ], cwd=main, capture_output=True, text=True, check=True ).stdout

    assert read_status() == ""
    ( main / "src" / "_agents" ).mkdir( parents=True )
    ( main / "src" / "_agents" / "a.py" ).write_text( "x" )
    assert read_status() == "?? src/_agents/a.py\n"                        # only the root's folders are excluded


def test_both_sign_in_files_are_tightened( tmp_path ):
    """Ensures: the unified file goes to 600."""
    ( tmp_path / TOKEN_FOLDER ).mkdir( parents=True, mode=0o700 )
    path = tmp_path / UNIFIED_TOKEN_FILE
    path.write_text( "x" )
    os.chmod( path, 0o644 )
    records = []
    fix_token_modes( str( tmp_path ), lambda kind, data: records.append( ( kind, data ) ) )
    assert os.stat( path ).st_mode & 0o777 == 0o600 and UNIFIED_TOKEN_FILE.endswith( "antigravity-oauth-token-unified" )
    assert [ data[ "path" ] for _, data in records ] == [ str( path ) ]


# ---------------------------------------------------------------- a worktree that cannot be written

def read_refused_respin( tmp_path, monkeypatch, box, break_tree ):
    """
    Spawn, break the worktree, re-spin, and give what was recorded and told.

    Requires:
        - break_tree( tree ) changes the persona's worktree; box says whether the box is on.

    Ensures:
        - with the box on, a stand-in box is in place for the re-spin; the refusal comes before it
    """
    async def go():
        """Run the test's steps."""
        kit, captured, advised = Kit( tmp_path ), [], []
        set_settings( kit )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            tree = kit.registry.get_row( persona_id ).workspace
            if box: kit.host.build_box = lambda row, main: lambda line: [ *line ]
            break_tree( tree )
            real_advise = Session.advise
            monkeypatch.setattr( Session, "advise", lambda self, advice: advised.append( advice ) or real_advise( self, advice ) )
            await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await kit.finish()
        refused = read_persona_records( kit, persona_id, "session.launch_refused" )
        reasons = [ data[ "reason" ] for data in read_persona_records( kit, persona_id, "session.resume_deferred" ) ]
        state = kit.registry.get_row( persona_id ).state
        await kit.stop_all()
        return tree, [ data[ "error" ] for data in refused ], reasons, advised, state, len( captured )
    return run_steps( go() )


@pytest.mark.parametrize( "box", [ False, True ] )
def test_a_respin_into_a_missing_worktree_is_refused_and_told( tmp_path, monkeypatch, box ):
    """Ensures: the record, the word, the manager's line and an idle row; no engine is started."""
    tree, errors, reasons, advised, state, launches = read_refused_respin( tmp_path, monkeypatch, box, shutil.rmtree )
    assert errors == [ rendered_places.GONE_SENTENCE.format( path=tree ) ] and reasons == [ "protected_folder_refused" ]
    assert len( advised ) == 1 and "cannot be opened" in str( advised[ 0 ] ) and state == "idle" and launches == 1
    assert not os.path.exists( tree )


@pytest.mark.skipif( os.geteuid() == 0, reason="root writes any folder" )
@pytest.mark.parametrize( "relative, named", [ ( ".agents", ".agents/agents/chief_of_staff.md" ), ( "", ".agent" ) ] )
def test_a_folder_that_cannot_be_written_refuses_and_is_told( tmp_path, monkeypatch, relative, named ):
    """Ensures: the accepted sentence with the system's words, and the manager told."""
    def lock( tree ):
        """Take the write bit from the folder, so that a place in it cannot be made or written."""
        if not relative: os.rmdir( os.path.join( tree, ".agent" ) )
        else:
            for name in os.listdir( os.path.join( tree, relative, "agents" ) ): os.unlink( os.path.join( tree, relative, "agents", name ) )
            os.chmod( os.path.join( tree, relative, "agents" ), 0o500 )
        os.chmod( os.path.join( tree, relative ), 0o500 )

    try:
        tree, errors, reasons, advised, state, launches = read_refused_respin( tmp_path, monkeypatch, False, lock )
        assert errors == [ rendered_places.UNWRITTEN_SENTENCE.format( path=os.path.join( tree, named ), error="Permission denied" ) ]
        assert reasons == [ "protected_folder_refused" ] and len( advised ) == 1 and state == "idle" and launches == 1
    finally:
        for folder, _, _ in os.walk( tmp_path ): os.chmod( folder, 0o755 )


def test_a_failure_in_the_kernels_own_folder_is_no_refusal( places ):
    """Ensures: outside the worktree the error stays as it is."""
    tree, _, outside = places
    outside.write_text( "a file where a folder is wanted" )
    with pytest.raises( OSError ): render( tree, outside )


# ---------------------------------------------------------------- the launches the host makes

def test_a_spawn_into_a_worktree_with_a_filled_folder_fails_with_the_word( tmp_path ):
    """Ensures: the spawn says failed with `protected_folder_refused`, and no engine ran."""
    async def go():
        """Run the test's steps."""
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        create = kit.host.create_tree

        def create_filled( main, root, persona_id ):
            """Make the tree with a hooks file already in `_agents`."""
            tree = create( main, root, persona_id )
            os.makedirs( os.path.join( tree[ "path" ], "_agents" ) )
            with open( os.path.join( tree[ "path" ], "_agents", "hooks.json" ), "w" ) as handle: handle.write( "{}" )
            return tree

        kit.host.create_tree = create_filled
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        row = kit.registry.get_row( persona_id )
        assert row.spawn[ "status" ] == "failed" and row.spawn[ "reason" ] == "protected_folder_refused" and row.state == "closed"
        assert captured == [] and not os.path.exists( os.path.join( row.workspace, ".agents" ) )
        await kit.stop_all()
    run_steps( go() )


def test_a_respin_that_meets_a_link_is_refused_and_a_resume_renders_again( tmp_path ):
    """
    A spawn, a re-spin with a link at `.agents`, and a re-spin without it.

    Ensures:
        - the spawn's launch made the three folders
        - the refused re-spin records the ruled sentence and the word, and writes nothing through the link
        - the next launch renders and starts
    """
    async def go():
        """Run the test's steps."""
        kit, captured = Kit( tmp_path ), []
        set_settings( kit )
        install_real_launch( kit, captured )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            tree = kit.registry.get_row( persona_id ).workspace
            assert [ os.listdir( os.path.join( tree, name ) ) for name in HOOK_NAMES ] == [ [], [], [] ]
            own = os.path.join( tree, "own" )
            os.makedirs( own )
            os.rename( os.path.join( tree, ".agents" ), os.path.join( tree, "old" ) )
            os.symlink( own, os.path.join( tree, ".agents" ) )
            await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await kit.finish()
            assert os.listdir( own ) == [] and len( captured ) == 1
            refused = read_persona_records( kit, persona_id, "session.launch_refused" )
            assert [ data[ "error" ] for data in refused ] == [ f"the launch is refused: {os.path.join( tree, '.agents' )}{LINK_TAIL}" ]
            assert [ data[ "reason" ] for data in read_persona_records( kit, persona_id, "session.resume_deferred" ) ] == [ "protected_folder_refused" ]
            os.unlink( os.path.join( tree, ".agents" ) )
            await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
            await kit.finish()
        assert len( captured ) == 2 and os.path.isfile( os.path.join( tree, ".agents", "hooks.json" ) )
        await kit.stop_all()
    run_steps( go() )


# ---------------------------------------------------------------- the file rule's call

WRITE_CALLS = ( ( "write_to_file", { "TargetFile": "{}", "CodeContent": "x" } ),
                ( "replace_file_content", { "TargetFile": "{}", "TargetContent": "a", "ReplacementContent": "b" } ) )


def post_file_call( tmp_path, monkeypatch, setting, tool, arguments, match_file_call=None, target=".agents/hooks.json" ):
    """Post one file call to a gate reading by `setting`, on the real file rule by default."""
    rules  = pytest.importorskip( "uhw_trust_gate.act_rules" )
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    workspace = str( tmp_path / "tree" )
    harness   = GateHarness( tmp_path )
    harness.registry.update_row( PERSONA_ID, { "workspace": workspace } )
    trust     = SimpleNamespace( read_acts=gate_reader.read_acts, match_acts=lambda acts, bounds: [], match_file_call=match_file_call or rules.match_file_call )
    other     = gate_rules.build_rules( str( tmp_path ), "~/k.key", "http://localhost:8000", "/s.sock", 1, decides="acts" if setting == "observe" else "strings" )
    reading   = gate_reading.GateReading( setting, trust, 65536, str( tmp_path ), "~/k.key", lambda row: str( tmp_path / "main" ), harness.write_kernel, harness.cards.append,
                                          other, harness.write_persona )
    harness.services.gate_reading = reading
    payload = build_hook_payload( tool, { key: value.format( os.path.join( workspace, target ) ) for key, value in arguments.items() } )

    async def run():
        """Post and let the witness end."""
        reply = ( await harness.post_gate( payload ) ).json()
        await asyncio.gather( *reading.witness_tasks )
        return reply

    return asyncio.run( run() ), harness


@pytest.mark.parametrize( "setting", [ "observe", "acts" ] )
@pytest.mark.parametrize( "tool, arguments", WRITE_CALLS )
@pytest.mark.parametrize( "target", [ ".agents/hooks.json", "own/../.agents/hooks.json", "_agent/hooks.json", ".agents/", "AGENTS.md" ] )
def test_a_write_or_an_edit_of_a_rendered_place_is_refused_by_the_rules_name( tmp_path, monkeypatch, setting, tool, arguments, target ):
    """Ensures: refused as `kernel_owned_file`; under `observe` the witness agrees."""
    reply, harness = post_file_call( tmp_path, monkeypatch, setting, tool, arguments, target=target )
    assert ( reply[ "allow" ], reply[ "rule" ] ) == ( False, "kernel_owned_file" ), reply
    if setting == "observe": assert harness.of_kind( "gate.reader_disagreement" ) == []


@pytest.mark.parametrize( "setting", [ "observe", "acts" ] )
def test_a_write_elsewhere_in_the_worktree_is_allowed( tmp_path, monkeypatch, setting ):
    """Ensures: no match outside the places."""
    reply, _ = post_file_call( tmp_path, monkeypatch, setting, *WRITE_CALLS[ 0 ], target="src/a.py" )
    assert reply[ "allow" ], reply


def raise_error( name, path, bounds ):
    """Fail."""
    raise ValueError( "broken" )


@pytest.mark.parametrize( "setting", [ "observe", "acts" ] )
@pytest.mark.parametrize( "broken", [ raise_error, lambda name, path, bounds: None, lambda name, path, bounds: [ RuleMatch( "r", "maybe", "t", None ) ],
                                      lambda name, path, bounds: __import__( "time" ).sleep( 1 ) or [] ] )
def test_a_file_rule_that_fails_refuses_the_call( tmp_path, monkeypatch, setting, broken ):
    """Ensures: raising, a wrong answer, a bad mode and lateness each refuse the call."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.2 )
    reply, _ = post_file_call( tmp_path, monkeypatch, setting, *WRITE_CALLS[ 0 ], match_file_call=broken, target="src/a.py" )
    assert ( reply[ "allow" ], reply[ "rule" ] ) == ( False, "gate_rules_failed" ), reply


def test_under_strings_the_file_rule_is_not_called( tmp_path, monkeypatch ):
    """Ensures: with no reading the route allows the write."""
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    harness = GateHarness( tmp_path )
    harness.registry.update_row( PERSONA_ID, { "workspace": str( tmp_path / "tree" ) } )
    reply = asyncio.run( harness.post_gate( build_hook_payload( "write_to_file", { "TargetFile": str( tmp_path / "tree" / ".agents" / "x" ), "CodeContent": "x" } ) ) ).json()
    assert reply[ "allow" ], reply


def test_the_lupin_folder_is_made_with_no_file_in_it( tmp_path ):
    """Ensures: the box finds a place to hold."""
    rendered_places.render_worktree( str( tmp_path ), {} )
    assert ( tmp_path / ".lupin" ).is_dir()
