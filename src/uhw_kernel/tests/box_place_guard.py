"""
Fail the test that hands the trust gate's real line builder a worktree under `/tmp`.

The box puts an empty `/tmp` of its own over the host's, so the trust gate refuses a worktree there.
A test whose worktree is boxed takes its folder from the `home_folder` fixture.
The test VM script moves every `tmp_path` under the home for the same reason.
"""
import functools
import os

HOME_TEMP_NAME = ".uhw-test-tmp"


def does_lie_under_tmp( path ):
    """
    Say whether a path is `/tmp` or lies under it, links followed.

    Requires:
        - path is text

    Ensures:
        - returns a boolean; nothing is read but the links on the way

    Raises:
        - nothing
    """
    real, top = os.path.realpath( path ), os.path.realpath( "/tmp" )
    return real == top or real.startswith( top + os.sep )


def watch_line_builder( build, found ):
    """
    Return the line builder, recording each worktree under `/tmp` that it is handed.

    Requires:
        - build is `uhw_trust_gate.box_line.build_boxed_line`
        - found is a list

    Ensures:
        - the returned function adds such a worktree to found, then gives what build gives
        - it records and never raises itself: the kernel's host would take a raise for a refused box

    Raises:
        - nothing
    """
    @functools.wraps( build )
    def build_watched( engine_line, facts, host=None ):
        """Record a worktree under `/tmp`, then build."""
        if does_lie_under_tmp( facts.worktree ): found.append( facts.worktree )
        return build( engine_line, facts, host )
    return build_watched
