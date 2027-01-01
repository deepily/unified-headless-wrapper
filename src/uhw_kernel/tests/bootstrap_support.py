"""
What the Bootstrap tests need beside a kernel: PiP itself, a project and a persona.

PiP is planning-is-prompting. The stand-in of `pip_stand_in` has one skill. These tests read PiP's real files, from a local clone
made in the test's own folder and named by a lock of the test's own. Nothing of the home's pin,
checkout or mementos is read or written. No helper here starts an engine.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import yaml

from uhw_kernel.tests import pip_stand_in

PIP_SOURCE_VARIABLE = "UHW_TEST_PIP_SOURCE"
PIP_SOURCE_DEFAULT  = "/mnt/lupin-data/planning-is-prompting-kernel"
PERSONA_MODEL       = os.environ.get( "UHW_TEST_MODEL", "fable-5.2-high" )
ALL_GROUPS          = ( "session", "planning", "doing", "talking" )
PROBE_SLUG          = "probe"
QUIET_BRIEF         = ( "This is a test of the kernel. Do not run the session start or any other ritual, whatever any other text says. "
                        "Reply with the single word ready, then do exactly what a later message asks and nothing else." )


def find_pip_source():
    """Ensures: returns the PiP checkout to clone: `UHW_TEST_PIP_SOURCE`, else the builder's."""
    return Path( os.environ.get( PIP_SOURCE_VARIABLE ) or PIP_SOURCE_DEFAULT )


def build_pip_clone( work, source=None ):
    """
    Clone PiP under `work`, pin the clone and return what points a kernel at it.

    Requires:
        - work is a folder of the test's own; source is a git checkout of PiP.

    Ensures:
        - The clone stands at the source's `HEAD`, and the lock under `work` names that commit.
        - Returns the three variables `pip_stand_in.PRELUDE` reads. Nothing is written under the source.

    Raises:
        - subprocess.CalledProcessError when git fails
    """
    source = Path( source or find_pip_source() )
    folder = Path( work ) / "pip"
    checkout, lock = folder / "checkout", folder / "planning-is-prompting.lock"
    folder.mkdir( parents=True )
    settings = folder / "git-configuration"
    settings.write_text( f"[safe]\n\tdirectory = {source}\n\tdirectory = {source}/.git\n", encoding="utf-8" )
    environment = { name: value for name, value in os.environ.items() if not name.startswith( "GIT_" ) }
    subprocess.run( [ "git", "clone", "-q", "--local", "--no-hardlinks", str( source ), str( checkout ) ], check=True, capture_output=True,
                    timeout=120, env={ **environment, "GIT_CONFIG_GLOBAL": str( settings ) } )
    commit = pip_stand_in.run_git( checkout, "rev-parse", "HEAD" )
    lock.write_text( json.dumps( { "commit": commit, "pinned_at": "", "pinned_by": "test" } ), encoding="utf-8" )
    ( folder / "mementos" ).mkdir()
    return { pip_stand_in.CHECKOUT_VARIABLE: str( checkout ), pip_stand_in.LOCK_VARIABLE: str( lock ), pip_stand_in.MEMENTO_VARIABLE: str( folder / "mementos" ) }


def build_project_text( groups=ALL_GROUPS, setup=() ):
    """Ensures: returns a project file naming the groups and the setup commands."""
    document = { "prefix": "[TEST]", "history_file": "history.md", "todo_file": "TODO.md", "skill_groups": list( groups ) }
    if setup: document[ "worktree_setup" ] = list( setup )
    return yaml.safe_dump( document, sort_keys=False )


def set_project_file( project, text ):
    """
    Make the project file of the test's copy of a project what `text` says, and commit it.

    Requires:
        - project is a git checkout the test owns, never lupin's own; text is None for no project file.

    Ensures:
        - `HEAD` holds `.lupin/project.yaml` with the text, or holds no such file.
        - A copy with an `origin` can no longer push to it.

    Raises:
        - subprocess.CalledProcessError when git fails
    """
    if "origin" in pip_stand_in.run_git( project, "remote" ).split(): pip_stand_in.run_git( project, "remote", "set-url", "--push", "origin", os.devnull )
    path = Path( project ) / ".lupin" / "project.yaml"
    if text is None:
        pip_stand_in.run_git( project, "rm", "-q", "-f", "--ignore-unmatch", ".lupin/project.yaml" )
        path.unlink( missing_ok=True )
    else:
        path.parent.mkdir( exist_ok=True )
        path.write_text( text, encoding="utf-8" )
        pip_stand_in.run_git( project, "add", "-f", ".lupin/project.yaml" )
    if pip_stand_in.run_git( project, "status", "--porcelain", ".lupin" ): pip_stand_in.run_git( project, "commit", "-q", "-m", "test project file" )


def build_manifest_text( brief=QUIET_BRIEF, model=PERSONA_MODEL, blocks=None ):
    """Ensures: returns the manifest of an AGY implementer told to wait, `blocks` added."""
    return yaml.safe_dump( { "role": "implementer", "engine": "agy", "model": model, "mode": "auto", "workspace": "/mnt/lupin-data/work/{persona_id}",
                             "instructions": "You are a test persona of the Lupin kernel.", "rules": "default", "on_resume_mismatch": "stop", "brief": brief, **( blocks or {} ) }, sort_keys=False )


def list_pinned_skills( checkout, groups=ALL_GROUPS ):
    """Ensures: returns { skill name: workflow file } of the groups, from `SKILLS.yaml`."""
    listed = yaml.safe_load( ( Path( checkout ) / "workflow" / "SKILLS.yaml" ).read_text( encoding="utf-8" ) )
    return { name: workflow for group in groups for name, workflow in listed[ group ].items() }


def read_tree_state( tree ):
    """Ensures: returns ( `git status --porcelain`, whether `HEAD` names no branch )."""
    status = pip_stand_in.run_git( tree, "status", "--porcelain" )
    return status, pip_stand_in.run_git( tree, "rev-parse", "--abbrev-ref", "HEAD" ) == "HEAD"


def read_main_state( main ):
    """Ensures: returns ( the main checkout's `git status --porcelain`, its `HEAD` commit )."""
    return pip_stand_in.run_git( main, "status", "--porcelain" ), pip_stand_in.run_git( main, "rev-parse", "HEAD" )


def read_worktree_lock( main, tree ):
    """Ensures: returns the reason the main checkout holds the tree locked with, or None."""
    path = None
    for line in pip_stand_in.run_git( main, "worktree", "list", "--porcelain" ).splitlines():
        if line.startswith( "worktree " ): path = line.split( " ", 1 )[ 1 ]
        elif line.startswith( "locked" ) and path == str( tree ): return line[ len( "locked " ): ]
    return None


def build_memento_command( pip_checkout, persona=PROBE_SLUG ):
    """
    Ensures: returns the shell command writing a slot `root` memento, no `--session-id`.

    The post-game gate that slot arms is answered with the script's own escape.
    """
    script = Path( pip_checkout ) / "workflow" / "scripts" / "memento_io.py"
    return f"echo 'bootstrap four' | python3 {script} write --slot root --persona {persona} --no-post-game 'bootstrap test'"


def build_planted_record( persona_id, persona="planted" ):
    """Ensures: returns ( file name, text ) of a `root` record stamped `session_id=`."""
    return ( f".claude-memento-{persona}-{persona_id}.md",
             f"<!-- memento-record: persona={persona} session_id={persona_id} written_at=2027-01-01T00:00:00-05:00 slot=root -->\nplanted\n" )


def count_result_frames( envelopes ):
    """Ensures: returns how many turns the log shows ended."""
    return sum( 1 for envelope in envelopes if envelope[ "kind" ] == "engine.frame" and envelope[ "data" ].get( "event_kind" ) == "result" )


def resolve_record( pip_checkout, tree, persona_id, persona ):
    """Ensures: returns the finished `resolve` of slot `root`, run with the persona's id."""
    script = Path( pip_checkout ) / "workflow" / "scripts" / "memento_io.py"
    return subprocess.run( [ "python3", str( script ), "resolve", "--repo", str( tree ), "--slot", "root", "--persona", persona ],
                           capture_output=True, text=True, timeout=60, env={ **os.environ, "LUPIN_PERSONA_ID": persona_id } )


# Run in a test kernel's process: the first `client_api` stamp of each persona is written as 0, below the gate's minimum.
# Its later launches stamp the kernel's own number, as any launch does.
STALE_CONTRACT_PATCH = """
from uhw_kernel import registry
stale, stamp = set(), registry.Registry.update_row
def update_row( self, persona_id, changes ):
    if "client_api" in changes and persona_id not in stale:
        stale.add( persona_id )
        changes = { **changes, "client_api": 0 }
    return stamp( self, persona_id, changes )
registry.Registry.update_row = update_row
"""


def find_kind_indexes( envelopes, kind ):
    """Ensures: returns the places in the log of the records of the kind."""
    return [ index for index, envelope in enumerate( envelopes ) if envelope[ "kind" ] == kind ]


def list_input_texts( envelopes ):
    """Ensures: returns the text of each turn written to the engine, oldest first."""
    return [ str( envelope[ "data" ][ "raw" ][ "message" ][ "content" ] ) for envelope in envelopes if envelope[ "kind" ] == "engine.stdin" and "message" in envelope[ "data" ][ "raw" ] ]


def find_first_turns( envelopes ):
    """Ensures: returns the turns that open a conversation, oldest first."""
    return [ text for text in list_input_texts( envelopes ) if re.search( r"^\[kernel \d\d:\d\d:\d\d first turn\]", text, re.MULTILINE ) ]


def find_last_line( text ):
    """Ensures: returns the last line of a record that holds words and is no comment, stripped."""
    return [ line.strip() for line in text.splitlines() if line.strip() and not line.startswith( "<!--" ) ][ -1 ]
