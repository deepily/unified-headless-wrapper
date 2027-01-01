"""
The contract of `memento_io.py` with the resolver: the root slot's name and first line.

The script is run from a PiP checkout. Where this host holds none, the test skips and says so.
"""
import os
import re
import shlex
import subprocess
import sys
import time
import types
from pathlib import Path

import pytest

from uhw_kernel.memento_files import NAME_FORMS, RECORD_LINE, ROOT, build_memento_slug, find_memento_record
from uhw_kernel.persona_host import RECORD_EXISTS_ADVICE, RESPIN_REQUEST, PersonaHost
from uhw_kernel.planning_is_prompting import CHECKOUT_FOLDER

ME        = "a1b2c3d4"
SCRIPT    = os.path.join( "workflow", "scripts", "memento_io.py" )
CHECKOUTS = ( os.environ.get( "UHW_TEST_PIP_CHECKOUT" ), os.path.join( os.path.expanduser( "~" ), CHECKOUT_FOLDER ),
              "/mnt/lupin-data/planning-is-prompting-kernel" )       # the builder's clone on the test VM


def find_script():
    """Ensures: the first checkout's `memento_io.py` that takes `LUPIN_PERSONA_ID`, or None."""
    for checkout in filter( None, CHECKOUTS ):
        path = Path( checkout, SCRIPT )
        if path.is_file() and "LUPIN_PERSONA_ID" in path.read_text( encoding="utf-8" ): return path
    return None


def test_the_record_pip_writes_in_slot_root_is_the_one_the_resolver_reads( tmp_path ):
    """Ensures: the name and the first line the script writes are the resolver's."""
    script = find_script()
    if script is None: pytest.skip( f"no PiP checkout with a kernel `memento_io.py` on this host; looked in {CHECKOUTS}" )
    main, tree, home, mirror = tmp_path / "main", tmp_path / "tree", tmp_path / "home", tmp_path / "mirror"
    for folder in ( main, home, mirror ): folder.mkdir()
    environment = { "PATH": os.environ[ "PATH" ], "HOME": str( home ), "LUPIN_PERSONA_ID": ME, "LUPIN_MEMENTO_MIRROR": str( mirror ),
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t" }
    for command in ( [ "init", "-q" ], [ "commit", "-q", "--allow-empty", "-m", "first" ], [ "worktree", "add", "-q", "--detach", str( tree ) ] ):
        subprocess.run( [ "git", "-C", str( main ), *command ], env=environment, check=True, timeout=30 )
    written = subprocess.run( [ sys.executable, str( script ), "write", "--repo", str( tree ), "--slot", "root", "--persona", "Mr. Radio" ],
                              input="Carry this.\n", env=environment, capture_output=True, text=True, timeout=60 )
    assert written.returncode == 0, written.stderr
    records = [ path for path in tree.iterdir() if NAME_FORMS[ ROOT ].fullmatch( path.name ) ]
    assert len( records ) == 1, sorted( path.name for path in tree.iterdir() )
    stamp = RECORD_LINE.fullmatch( records[ 0 ].read_text( encoding="utf-8" ).split( "\n" )[ 0 ] )
    slug  = build_memento_slug( "mr radio", "author" )
    assert ( stamp[ "key" ], stamp[ "id" ], NAME_FORMS[ ROOT ].fullmatch( records[ 0 ].name )[ "slug" ] ) == ( "persona_id", ME, slug )
    found = find_memento_record( str( tree ), str( mirror ), ME, slug, None, str( home ) )
    assert ( found.path, found.match, found.persona ) == ( str( records[ 0 ] ), "id", slug )


@pytest.mark.parametrize( "post_game", [ False, True ] )
def test_the_requests_own_command_writes_a_record_the_re_spin_finds( tmp_path, post_game ):
    """
    Ensures: the command the request names, run in a linked worktree, is found by the search.

    With `post_game` the flag the request gives for a refused write is added, as a persona would add it.
    """
    script = find_script()
    if script is None: pytest.skip( f"no PiP checkout with a kernel `memento_io.py` on this host; looked in {CHECKOUTS}" )
    main, tree, home = tmp_path / "main", tmp_path / "tree", tmp_path / "home"
    for folder in ( main, home ): folder.mkdir()
    environment = { "PATH": os.environ[ "PATH" ], "HOME": str( home ), "LUPIN_PERSONA_ID": ME,
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t" }
    for command in ( [ "init", "-q" ], [ "commit", "-q", "--allow-empty", "-m", "first" ], [ "worktree", "add", "-q", "--detach", str( tree ) ] ):
        subprocess.run( [ "git", "-C", str( main ), *command ], env=environment, check=True, timeout=30 )
    text             = RESPIN_REQUEST.format( request_id="0a1b2c3d", attempt=1, tool=script, persona="Mr. Radio" )
    command, escape  = re.findall( r"`([^`]+)`", text )
    argv             = shlex.split( command )[ 1: ] + ( shlex.split( escape ) if post_game else [] )
    began            = time.time() - 1.0
    written          = subprocess.run( [ sys.executable, *argv ], cwd=tree, input="Carry this.\n", env=environment, capture_output=True, text=True, timeout=60 )
    assert written.returncode == 0, written.stderr
    found = PersonaHost.find_new_record( None, types.SimpleNamespace( workspace=str( tree ), persona_id=ME ), began )
    assert found is not None and found[ 0 ].persona_id == ME and found[ 1 ].endswith( b"Carry this.\n" )


def test_two_re_spins_of_one_persona_each_leave_a_record_the_search_takes( tmp_path ):
    """
    Ensures: the second write is refused, and the same line with `amend` is found.

    The record is named by the persona's id, which a re-spin keeps.
    """
    script = find_script()
    if script is None: pytest.skip( f"no PiP checkout with a kernel `memento_io.py` on this host; looked in {CHECKOUTS}" )
    main, tree, home = tmp_path / "main", tmp_path / "tree", tmp_path / "home"
    for folder in ( main, home ): folder.mkdir()
    environment = { "PATH"           : os.environ[ "PATH" ], "HOME": str( home ), "LUPIN_PERSONA_ID": ME,
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t" }
    for command in ( [ "init", "-q" ], [ "commit", "-q", "--allow-empty", "-m", "first" ], [ "worktree", "add", "-q", "--detach", str( tree ) ] ):
        subprocess.run( [ "git", "-C", str( main ), *command ], env=environment, check=True, timeout=30 )
    text    = RESPIN_REQUEST.format( request_id="0a1b2c3d", attempt=1, tool=script, persona="Mr. Radio" )
    command = shlex.split( re.findall( r"`([^`]+)`", text )[ 0 ] )[ 1: ]
    amend   = re.findall( r"`([^`]+)`", RECORD_EXISTS_ADVICE )[ 0 ]
    run_it  = lambda argv, body: subprocess.run( [ sys.executable, *argv ], cwd=tree, input=body, env=environment, capture_output=True, text=True, timeout=60 )
    search  = lambda began: PersonaHost.find_new_record( None, types.SimpleNamespace( workspace=str( tree ), persona_id=ME ), began )

    assert run_it( command, "First.\n" ).returncode == 0
    assert search( time.time() - 1.0 ) is not None
    time.sleep( 0.05 )
    began = time.time()
    time.sleep( 0.05 )
    assert run_it( command, "Second.\n" ).returncode != 0 and search( began ) is None
    again = run_it( [ amend if word == "write" else word for word in command ], "Second.\n" )
    assert again.returncode == 0, again.stderr
    assert b"Second." in search( began )[ 1 ]
