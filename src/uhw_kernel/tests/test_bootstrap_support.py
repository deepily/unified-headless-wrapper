"""
The helpers of the Bootstrap tests, run with no engine and no kernel.
"""
import json
import os
import subprocess
import sys

import pytest

from uhw_kernel.manifest import parse_manifest
from uhw_kernel.project_file import check_document
from uhw_kernel.tests import bootstrap_support as support
from uhw_kernel.tests import pip_stand_in
from uhw_kernel.tests.project_paths import get_source_root

needs_pip = pytest.mark.skipif( not support.find_pip_source().is_dir(), reason="no planning-is-prompting checkout on this host" )


def build_project( folder ):
    """Ensures: returns a repository with one commit that ignores memento records."""
    folder.mkdir()
    ( folder / ".gitignore" ).write_text( ".claude-memento*\nio/\n" )
    pip_stand_in.run_git( folder, "init", "-q" )
    pip_stand_in.run_git( folder, "add", "-A" )
    pip_stand_in.run_git( folder, "commit", "-q", "-m", "base" )
    return folder


@needs_pip
def test_the_pip_clone_is_pinned_at_the_sources_head_and_lists_the_skills( tmp_path ):
    """Ensures: the lock names the clone's `HEAD`, each listed workflow and template is there."""
    variables = support.build_pip_clone( tmp_path )
    checkout  = tmp_path / "pip" / "checkout"
    commit    = json.loads( ( tmp_path / "pip" / "planning-is-prompting.lock" ).read_text() )[ "commit" ]
    assert variables[ pip_stand_in.CHECKOUT_VARIABLE ] == str( checkout ) and commit == pip_stand_in.run_git( checkout, "rev-parse", "HEAD" )
    for name, workflow in support.list_pinned_skills( checkout ).items():
        assert ( checkout / "workflow" / workflow ).is_file(), name
        assert ( checkout / "workflow" / "slash-command-templates" / f"{name}-template.md" ).is_file(), name


@needs_pip
def test_the_memento_command_writes_a_record_the_persona_stamps_and_no_mirror( tmp_path ):
    """Ensures: run in a repository with the persona's variables, as the persona's shell would."""
    support.build_pip_clone( tmp_path )
    checkout, tree = tmp_path / "pip" / "checkout", build_project( tmp_path / "tree" )
    mirror         = tmp_path / "mirror"
    done           = subprocess.run( [ "sh", "-c", support.build_memento_command( checkout ) ], cwd=tree, capture_output=True, text=True, timeout=60,
                           env={ **os.environ, "LUPIN_PERSONA_ID": "ab12cd34", "LUPIN_MEMENTO_MIRROR": str( mirror ), "HOME": str( tmp_path ) } )
    assert done.returncode == 0, done.stderr
    assert "persona_id=ab12cd34" in ( tree / ".claude-memento-probe-ab12cd34.md" ).read_text().splitlines()[ 0 ]
    assert not mirror.exists()
    name, text = support.build_planted_record( "ab12cd34" )
    ( tree / name ).write_text( text )
    found = support.resolve_record( checkout, tree, "ab12cd34", "planted" )
    assert found.returncode == 0 and str( tree / name ) in found.stdout, found.stderr


def test_the_project_file_is_set_changed_and_removed( tmp_path ):
    """Ensures: each state is committed and the kernel's own reader takes the text."""
    project = build_project( tmp_path / "project" )
    text    = support.build_project_text( setup=[ "false" ] )
    check_document( text )
    for wanted in ( text, "prefix: x\n", None ):
        support.set_project_file( project, wanted )
        assert pip_stand_in.run_git( project, "status", "--porcelain" ) == ""
        assert ( project / ".lupin" / "project.yaml" ).exists() is ( wanted is not None )


def test_the_manifest_parses_and_carries_the_brief():
    """Ensures: the kernel's parser takes it."""
    manifest = parse_manifest( support.build_manifest_text() )
    assert ( manifest.role, manifest.engine, manifest.brief ) == ( "implementer", "agy", support.QUIET_BRIEF )


def test_the_tree_state_and_the_lock_are_read( tmp_path ):
    """Ensures: a locked detached tree reads clean, detached and with its reason."""
    main = build_project( tmp_path / "main" )
    pip_stand_in.run_git( main, "worktree", "add", "-q", "--detach", str( tmp_path / "tree" ) )
    pip_stand_in.run_git( main, "worktree", "lock", "--reason", "lupin-persona:ab12cd34", str( tmp_path / "tree" ) )
    assert support.read_tree_state( tmp_path / "tree" ) == ( "", True ) and support.read_tree_state( main )[ 1 ] is False
    assert support.read_worktree_lock( main, tmp_path / "tree" ) == "lupin-persona:ab12cd34"
    assert support.read_worktree_lock( main, main ) is None


def test_ended_turns_are_counted():
    """Ensures: only result frames count."""
    envelopes = [ { "kind": "engine.frame", "data": { "event_kind": kind } } for kind in ( "init", "result", "result" ) ] + [ { "kind": "session.spawned", "data": {} } ]
    assert support.count_result_frames( envelopes ) == 2


def test_the_manifest_takes_extra_blocks_the_parser_admits():
    """Ensures: a pressure block parses."""
    blocks = { "pressure": { "action": "respin", "respin_ratio": 0.01, "compaction_action": "none" } }
    assert parse_manifest( support.build_manifest_text( blocks=blocks ) ).pressure is not None


def test_the_patch_stamps_two_launches_older_and_the_kernel_accepts_both_contracts( tmp_path ):
    """Ensures: in a kernel's process the third stamp is its own; 1 and 2 are accepted."""
    program = ( support.OLDER_CONTRACT_PATCH +
                "import sys\n"
                "book = registry.Registry( sys.argv[ 1 ] )\n"
                "book.rows[ 'ab12cd34' ] = type( 'Row', (), { 'client_api': None, 'updated_at': None, 'state': 'idle' } )()\n"
                "book.flush = lambda: None\n"
                "print( [ book.update_row( 'ab12cd34', { 'client_api': control_api.API_VERSION } ).client_api for _ in range( 3 ) ] )\n"
                "from uhw_kernel import launch\n"
                "print( control_api.find_version_refusal( 1 ), control_api.find_version_refusal( 2 ), control_api.API_MINIMUM )\n" )
    done = subprocess.run( [ sys.executable, "-c", program, str( tmp_path / "registry.json" ) ], capture_output=True, text=True, timeout=60,
                           env={ **os.environ, "PYTHONPATH": str( get_source_root() ) } )
    assert done.returncode == 0, done.stderr
    assert done.stdout == "[1, 1, 2]\nNone None 1\n"


def test_the_log_helpers_find_places_first_turns_and_a_records_last_line():
    """Ensures: on envelopes shaped as the session writes them."""
    turn      = lambda text: { "kind": "engine.stdin", "data": { "raw": { "message": { "content": text } } } }
    envelopes = [ turn( "[kernel 10:00:00 first turn]\nspawn=cold" ), turn( "hello" ), { "kind": "respin.requested", "data": {} } ]
    assert support.find_kind_indexes( envelopes, "respin.requested" ) == [ 2 ]
    assert support.find_first_turns( envelopes ) == [ "[kernel 10:00:00 first turn]\nspawn=cold" ] and support.list_input_texts( envelopes )[ 1 ] == "hello"
    assert support.find_last_line( "<!-- stamp -->\nfirst\nlast  \n\n<!-- nonce -->\n" ) == "last"
