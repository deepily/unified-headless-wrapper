"""
Test VM check: a boxed shell cannot write into a place the kernel rendered.

Marked `testvm`, deselected by default (`-m "not testvm"`). It needs bubblewrap and no signed-in engine: the boxed line runs a shell in the engine's place,
and no token is spent.
"""
import os
import subprocess

import pytest

from uhw_kernel import rendered_places
from uhw_kernel.engine_account_host import CONFIG_FOLDER, TOKEN_FOLDER, make_shared_hook_file
from uhw_kernel.gate_reader import BoxFacts
from uhw_kernel.launch import render_launch_files
from uhw_kernel.tests.start_support import build_linked_worktree

pytestmark = pytest.mark.testvm

WRITTEN = "KERNEL\n"


def test_a_boxed_shell_write_into_the_rendered_hooks_file_fails_as_a_read_only_place( home_folder ):
    """
    The kernel's render and the kernel's facts, on the trust gate's real `build_boxed_line`.

    Requires:
        - bubblewrap is installed

    Ensures:
        - a write into `.agents/hooks.json` and into each kept folder fails with `Read-only file system`, and the hook file holds the kernel's text
        - a write elsewhere in the worktree succeeds, so the box itself ran

    Raises:
        - AssertionError when a check fails
    """
    box = pytest.importorskip( "uhw_trust_gate.box_line" )
    home, worktree, main, persona = ( home_folder / name for name in ( "home", "worktree", "main", "persona" ) )
    for folder in ( home / TOKEN_FOLDER, home / CONFIG_FOLDER, persona ): folder.mkdir( parents=True )
    build_linked_worktree( main, worktree )                                      # the box refuses a worktree whose git entry it cannot confirm
    assert make_shared_hook_file( str( home ) ) is None                          # the box holds it, and refuses a launch without it
    render_launch_files( str( worktree ), { str( worktree / ".agents" / "hooks.json" ): WRITTEN, str( worktree / "AGENTS.md" ): WRITTEN } )
    facts = BoxFacts( str( worktree ), str( main ), str( home / TOKEN_FOLDER ), str( home ), str( home_folder / "key" ), ( str( home / CONFIG_FOLDER ), ), str( persona ), (),
                      rendered_places.list_rendered_places( str( worktree ) ) )

    def run_boxed( script ):
        """Run a shell line in the box, from the worktree."""
        line = box.build_boxed_line( [ "sh", "-c", script ], facts )
        return subprocess.run( line, cwd=worktree, capture_output=True, text=True, timeout=60 )

    control = run_boxed( "echo x > free.txt" )
    assert control.returncode == 0 and ( worktree / "free.txt" ).read_text() == "x\n", control.stderr
    for target in ( ".agents/hooks.json", *( os.path.join( name, "hooks.json" ) for name in rendered_places.HOOK_FOLDERS ) ):
        done = run_boxed( f"echo x > {target}" )
        assert done.returncode != 0 and "Read-only file system" in done.stderr, ( target, done.stderr )
    assert ( worktree / ".agents" / "hooks.json" ).read_text() == WRITTEN
    assert [ os.listdir( worktree / name ) for name in rendered_places.HOOK_FOLDERS ] == [ [], [], [] ]
