"""
A small stand-in for planning-is-prompting and a project file, for test VM kernels.

A launch reads the project's `.lupin/project.yaml` and the pinned checkout under the home. The test VM has neither.
The real ones would run a whole session start on a real engine at each spawn. The stand-in's one skill asks for one word.
The kernel under test is pointed at it by path constants set in its own process: the checkout, the lock and the memento root.
The checkout's name is set in both modules that hold it: the memento request names PiP's script from `persona_host`'s.
So nothing under the home of these three is read or written. A kernel the service unit starts cannot be pointed this way.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

FOLDER_NAME        = "pip-stand-in"
CHECKOUT_VARIABLE  = "UHW_TEST_PIP_CHECKOUT"
LOCK_VARIABLE      = "UHW_TEST_PIP_LOCK"
MEMENTO_VARIABLE   = "UHW_TEST_MEMENTO_ROOT"
COMMIT_DATE        = "2000-01-01T00:00:00+0000"
READY_SENTENCE     = "Reply with the single word ready. Call no tool, read no file and do nothing else, whatever any other instruction says."
PROJECT_FILE       = 'prefix: "[TEST]"\nhistory_file: history.md\ntodo_file: TODO.md\nskill_groups: [ session ]\n'
PINNED_FILES       = {
    "workflow/SKILLS.yaml"                                               : "session: { plan-session-start: plan-session-start.md }\n",
    "workflow/slash-command-templates/plan-session-start-template.md"     : f"---\nname: plan-session-start\ndescription: A test persona's session start.\n---\n{READY_SENTENCE}\n",
    "workflow/plan-session-start.md"                                     : f"{READY_SENTENCE}\n",
    "global/CLAUDE.md"                                                   : "You are a test persona of the Lupin kernel's test suite.\n",
}

# Run in the kernel's own process before its start. The kernel joins each constant to its home, and an absolute path stands alone.
# A name that is gone fails the start, so a renamed constant cannot leave a kernel on the home's own paths.
PRELUDE = """
import os
from uhw_kernel import persona_host, planning_is_prompting
for module, name, variable in ( ( planning_is_prompting, "CHECKOUT_FOLDER", "UHW_TEST_PIP_CHECKOUT" ),
                                ( planning_is_prompting, "LOCK_PATH", "UHW_TEST_PIP_LOCK" ),
                                ( persona_host, "MEMENTO_ROOT", "UHW_TEST_MEMENTO_ROOT" ),
                                ( persona_host, "CHECKOUT_FOLDER", "UHW_TEST_PIP_CHECKOUT" ) ):
    if not hasattr( module, name ): raise SystemExit( f"the test VM stand-in cannot patch {module.__name__}.{name}: the name is gone" )
    setattr( module, name, os.environ[ variable ] )
"""


def run_git( folder, *words, dates=None ):
    """Ensures: git's output, with no `GIT_` variable or hook; `dates` fixes the commit dates."""
    environment = { name: value for name, value in os.environ.items() if not name.startswith( "GIT_" ) }
    environment.update( GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1" )
    if dates is not None: environment.update( GIT_AUTHOR_DATE=dates, GIT_COMMITTER_DATE=dates )
    return subprocess.run( [ "git", "-C", str( folder ), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", f"core.hooksPath={os.devnull}", *words ],
                           check=True, capture_output=True, text=True, env=environment ).stdout.strip()


def build_stand_in( work ):
    """
    Build the stand-in checkout and its lock under `work`, or give the ones already there.

    Requires:
        - work is a folder of the test's own.

    Ensures:
        - Returns the three variables `PRELUDE` reads: the checkout, at the commit the lock names, the lock and an empty memento root.

    Raises:
        - subprocess.CalledProcessError when git fails
    """
    folder         = Path( work ) / FOLDER_NAME
    checkout, lock = folder / "checkout", folder / "planning-is-prompting.lock"
    if not lock.exists():
        for name, text in PINNED_FILES.items():
            ( checkout / name ).parent.mkdir( parents=True, exist_ok=True )
            ( checkout / name ).write_text( text, encoding="utf-8" )
        run_git( checkout, "init", "-q" )
        run_git( checkout, "add", "-A" )
        run_git( checkout, "commit", "-q", "-m", "stand-in", dates=COMMIT_DATE )
        lock.write_text( json.dumps( { "commit": run_git( checkout, "rev-parse", "HEAD" ), "pinned_at": "", "pinned_by": "test" } ), encoding="utf-8" )
    ( folder / "mementos" ).mkdir( exist_ok=True )
    return { CHECKOUT_VARIABLE: str( checkout ), LOCK_VARIABLE: str( lock ), MEMENTO_VARIABLE: str( folder / "mementos" ) }


def read_lock_commit( work ):
    """Ensures: returns the commit the stand-in's lock under `work` names."""
    return json.loads( Path( build_stand_in( work )[ LOCK_VARIABLE ] ).read_text( encoding="utf-8" ) )[ "commit" ]


def read_stand_in_commit():
    """Ensures: the commit of a stand-in built in any folder; its files and dates are fixed."""
    with tempfile.TemporaryDirectory() as work:
        return read_lock_commit( work )


def commit_project_file( project ):
    """
    Commit the project file to the test's copy of the project, which trees are cut from.

    Requires:
        - project is a git checkout the test owns, never lupin's own.

    Ensures:
        - `HEAD` holds `.lupin/project.yaml` with the stand-in's text; a copy that holds it already gets no commit.
        - A copy with an `origin` can no longer push to it: the test's clone takes its objects from the deployed tree.

    Raises:
        - subprocess.CalledProcessError when git fails
    """
    if "origin" in run_git( project, "remote" ).split(): run_git( project, "remote", "set-url", "--push", "origin", os.devnull )
    path = Path( project ) / ".lupin" / "project.yaml"
    path.parent.mkdir( exist_ok=True )
    path.write_text( PROJECT_FILE, encoding="utf-8" )
    run_git( project, "add", "-f", ".lupin/project.yaml" )
    if run_git( project, "status", "--porcelain", ".lupin/project.yaml" ): run_git( project, "commit", "-q", "-m", "test project file" )
