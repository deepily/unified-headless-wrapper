"""
No test boxes a worktree under `/tmp`: the guard and the script line are checked.
"""
import os
from pathlib import Path

import pytest

from uhw_kernel import gate_reader
from uhw_kernel.tests import box_place_guard

SCRIPT = Path( __file__ ).resolve().parents[ 1 ] / "run-testvm-regression.sh"


def test_the_guard_records_a_tmp_worktree_given_to_the_real_line_builder( guard_boxed_worktrees ):
    """With no bubblewrap the builder refuses at once and reads nothing for a line."""
    box_line = pytest.importorskip( "uhw_trust_gate.box_line" )

    class HostWithoutBwrap( box_line.Host ):
        """A host with no program."""
        def find_program( self, name ):
            """Find nothing."""
            return None

    facts = gate_reader.BoxFacts( "/tmp/a-worktree", "/tmp/main", "/tmp/state", "/tmp/home", "~/k.key" )
    with pytest.raises( box_line.BoxRefused ): box_line.build_boxed_line( [ "engine" ], facts, HostWithoutBwrap() )
    assert guard_boxed_worktrees == [ "/tmp/a-worktree" ]
    guard_boxed_worktrees.clear()


def test_a_link_into_tmp_counts_and_a_folder_under_the_home_does_not( home_folder ):
    """The guard follows links, and the fixture's folder passes it."""
    os.symlink( "/tmp", home_folder / "link" )
    assert box_place_guard.does_lie_under_tmp( str( home_folder / "link" / "tree" ) )
    assert not box_place_guard.does_lie_under_tmp( str( home_folder / "tree" ) )


def test_the_testvm_script_puts_every_tmp_path_under_the_home_before_pytest_starts():
    """Without these two lines the box's next rule refuses the test VM tier's trees."""
    lines  = [ line.strip() for line in SCRIPT.read_text( encoding="utf-8" ).splitlines() ]
    folder = f'"$HOME/{box_place_guard.HOME_TEMP_NAME}"'
    start  = next( number for number, line in enumerate( lines ) if "-m pytest" in line )
    assert lines.index( f"mkdir -p -m 700 {folder}" ) < lines.index( f"export PYTEST_DEBUG_TEMPROOT={folder}" ) < start
