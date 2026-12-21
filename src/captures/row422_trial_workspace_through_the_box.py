#!/usr/bin/env python3
"""
Row 422: does the trust gate's box accept a vetting trial's workspace? Zero tokens; no engine is started.

A trial's workspace is a plain folder that is also handed to the box as its main checkout (`persona_host.py`, line 730).
This builds the box's line, with the trust gate's own module, for three workspaces shaped as a trial's is (a new folder
under the home folder, the engine's two state folders as the kernel names them, a persona folder of its own):

    plain      the folder as the kernel makes it today
    git_init   the same folder after `git init` in it
    git_file   the same folder holding a `.git` that is a file, as a worktree's is

and, where a line is built, runs `true` through it to show that bubblewrap takes the line.

    PYTHONPATH=src python3 src/captures/row422_trial_workspace_through_the_box.py

It makes one folder, `~/.cache/uhw-row422-probe-<process number>`, and removes it at the end.
"""
import os
import shutil
import subprocess
import sys

from uhw_trust_gate.box_line import build_boxed_line
from uhw_trust_gate.contract import BoxFacts, BoxRefused

HOME = os.path.expanduser( "~" )


def try_workspace( name, base, prepare ):
    """Build the box's line for one workspace and print what happened; return the outcome's word."""
    workspace, persona = os.path.join( base, name, "workspace" ), os.path.join( base, name, "persona" )
    os.makedirs( workspace ), os.makedirs( persona )
    prepare( workspace )
    facts = BoxFacts( workspace, workspace, os.path.join( HOME, ".gemini", "antigravity-cli" ), HOME, "",
                      ( os.path.join( HOME, ".gemini", "config" ), ), persona, () )
    try:
        line = build_boxed_line( [ "true" ], facts )
    except BoxRefused as refusal:
        print( f"{name:9} refused   {str( refusal ).replace( base, '<probe>' )}" )
        return "refused"
    ran = subprocess.run( line, capture_output=True, text=True, timeout=30 )
    writable = sorted( word.replace( base, "<probe>" ) for word in line if word.startswith( os.path.join( workspace, ".git" ) ) )
    print( f"{name:9} built     {len( line )} words; `true` through it exits {ran.returncode}{( ' · ' + ran.stderr.strip()[ :200 ] ) if ran.returncode else ''}" )
    print( f"{'':9}           the words under its .git: {', '.join( dict.fromkeys( writable ) ) or 'none'}" )
    return "built" if ran.returncode == 0 else "built_not_run"


def main():
    base = os.path.join( HOME, ".cache", f"uhw-row422-probe-{os.getpid()}" )
    os.makedirs( base )
    try:
        outcomes = {
            "plain":    try_workspace( "plain",    base, lambda workspace: None ),
            "git_init": try_workspace( "git_init", base, lambda workspace: subprocess.run( [ "git", "init", "-q", workspace ], check=True ) ),
            "git_file": try_workspace( "git_file", base, lambda workspace: open( os.path.join( workspace, ".git" ), "w" ).write( "gitdir: /nowhere\n" ) ),
        }
    finally:
        shutil.rmtree( base )
    met = outcomes == { "plain": "refused", "git_init": "built", "git_file": "refused" }
    print( f"typed: plain refused, git_init built and run, git_file refused · {'met' if met else 'NOT met: ' + str( outcomes )}" )
    return 0 if met else 1


if __name__ == "__main__":
    sys.exit( main() )
