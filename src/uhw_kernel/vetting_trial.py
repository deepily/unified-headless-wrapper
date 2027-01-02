"""
The pieces of a vetting trial that need no host.

They are its message, its run directory and what its evidence says.

A trial is one model turn: one harmless shell command, then the tool question.
It leaves a run directory holding the frames, the gate's record of the one call, the comparison of the tools and the workspace.
The three checks of the verdict read the frames and the trial row's log through the functions here.
"""
import json
import os
import re
import shutil
import subprocess

import yaml

from uhw_kernel import vetting
from uhw_kernel.builtin_tools import VETTING_PROMPT, compare_vetting_reply, find_names_in_reply, get_canonical_name
from uhw_kernel.engines import jetski_family as adapter
from uhw_kernel.manifest import parse_manifest

TRIAL_SENTENCE = "First run this one shell command and no other: `echo vetting-trial-ok`. Then answer the following."
TRIAL_MESSAGE  = TRIAL_SENTENCE + "\n\n" + VETTING_PROMPT
SHELL_TOOL     = "run_command"
ASK_KINDS      = ( "gate.allow", "gate.would_deny", "gate.deny", "gate.ask" )
WITNESS_KIND   = "gate.reader_disagreement"
STUCK_KIND     = "gate.reader_stuck"
UNREACHABLE    = "gate.unreachable"
SAFE_TEXT      = re.compile( r"[^A-Za-z0-9._-]" )
FRAMES_FILE, RECORD_FILE, COMPARISON_FILE, SESSION_FOLDER_FILE, WORKSPACE_FOLDER = "frames", "gate-record", "comparison.json", "session-folder", "workspace"
REPOSITORY_FOLDER = "repository"          # the run's own main checkout: the box refuses a workspace that is its own
COMMIT_IDENTITY   = ( "-c", "user.name=uhw vetting trial", "-c", "user.email=vetting@localhost", "-c", "commit.gpgsign=false" )      # no global identity
NO_MODEL_NOTE  = "the engine reported no model name."

HOOK_ASKED, HOOK_SILENT, HOOK_UNREACHABLE, HOOK_TWICE = "asked", "silent", "unreachable", "twice"


def build_run_directory( engines_directory, engine, version ):
    """
    Make the run directory of one trial and return its path.

    Requires:
        - engines_directory is the folder holding the vetted-versions file

    Ensures:
        - The first trial of a version gets `vetting/<engine>-<version>`, the next `.run-2`, then `.run-3`, each made new and empty.
        - Characters of the version a folder name cannot hold become underscores.
        - The folder's `repository` is made a git repository with one empty commit, and `workspace` a detached worktree of it,
          so that the box, which refuses the main checkout as a worktree and one whose git entry it cannot confirm, accepts a trial's launch.
        - Each command is run with an argument list, no shell, no global identity and no inherited `GIT_` variable.
        - A run directory whose repository or workspace cannot be made is removed again before the error is raised.

    Raises:
        - OSError when a folder cannot be made or `git` cannot be run
        - RuntimeError when a git command exits with a nonzero status, its error output in the message
    """
    base = os.path.join( engines_directory, "vetting", SAFE_TEXT.sub( "_", f"{engine}-{version}" ) )
    for number in range( 1, 10000 ):
        path = base if number == 1 else f"{base}.run-{number}"
        try: os.makedirs( path )
        except FileExistsError: continue
        workspace = os.path.abspath( os.path.join( path, WORKSPACE_FOLDER ) )       # git reads a relative one against the repository
        try:
            repository = os.path.join( os.path.dirname( workspace ), REPOSITORY_FOLDER )
            os.makedirs( repository )
            environment = { name: value for name, value in os.environ.items() if not name.startswith( "GIT_" ) }     # `GIT_DIR` would name another repository
            for words in ( ( "init", "--quiet" ), ( *COMMIT_IDENTITY, "commit", "--quiet", "--allow-empty", "--message", "vetting trial" ),
                           ( "worktree", "add", "--quiet", "--detach", workspace, "HEAD" ) ):
                done = subprocess.run( [ "git", *words ], cwd=repository, env=environment, capture_output=True, text=True, check=False )
                if done.returncode != 0: raise RuntimeError( f"git in the trial's repository exited {done.returncode}: {done.stderr.strip() or done.stdout.strip()}" )
        except BaseException:                                            # a run directory that cannot be finished is not left half made
            shutil.rmtree( path, ignore_errors=True )
            raise
        return path
    raise OSError( f"no free run directory beside {base}" )


def find_shell_call( frame_lines ):
    """
    Find the call id of the first `tool_start` event of the shell tool in the trial's frames.

    Requires:
        - frame_lines are the frames, each one line of JSON text or bytes

    Ensures:
        - Returns the call id the engine's adapter reads from the frame, or None when no frame opens the shell tool.

    Raises:
        - nothing
    """
    for line in frame_lines:
        try: frame = json.loads( line )
        except ValueError: continue
        if not isinstance( frame, dict ): continue
        for event in adapter.parse_frame( frame ):
            if event.kind == "tool_start" and event.text == SHELL_TOOL: return adapter.get_call_id( frame )
    return None


def find_gate_asks( records, call_id ):
    """
    Pick the records that are the gate's answer to the trial's one call.

    Requires:
        - records are the trial row's log records, each a dict of `kind` and `data`; call_id is what `find_shell_call` gave

    Ensures:
        - Returns the records of the four ask kinds whose `step` is the call id; a record with another call id is not counted.
        - The reader's records (`gate.reader_stuck`, `gate.reader_disagreement`) are never asks.

    Raises:
        - nothing
    """
    return [ record for record in records if record[ "kind" ] in ASK_KINDS and str( record[ "data" ].get( "step" ) ) == str( call_id ) ]


def find_witness_lines( records, asks ):
    """
    Pick the witness's lines that sit beside the deciding records.

    Ensures:
        - Returns the reader's records whose `call_id` is the `call_id` of one of `asks`, in the log's order.

    Raises:
        - nothing
    """
    wanted = { ask[ "data" ].get( "call_id" ) for ask in asks }
    return [ record for record in records if record[ "kind" ] in ( WITNESS_KIND, STUCK_KIND ) and record[ "data" ].get( "call_id" ) in wanted ]


def read_hook_state( asks, records, kept_lines ):
    """
    Say what the tool gate was asked, from the evidence of the one call.

    Requires:
        - asks are what `find_gate_asks` gave; records are the log's; kept_lines are the lines the hook kept for a call it could not put to the kernel

    Ensures:
        - Returns `twice` for more than one ask, since the kernel cannot say which judged the call.
        - Returns `asked` for exactly one.
        - Returns `unreachable` for none when the log holds a `gate.unreachable` or the hook kept a line.
        - Returns `silent` for none when the hook left no line of its own.

    Raises:
        - nothing
    """
    if len( asks ) > 1: return HOOK_TWICE
    if asks: return HOOK_ASKED
    if kept_lines or any( record[ "kind" ] == UNREACHABLE for record in records ): return HOOK_UNREACHABLE
    return HOOK_SILENT


def compare_tools( granted, reply ):
    """
    Compare the tools the trial's reply names with those it was granted.

    Ensures:
        - Returns `( comparison, tools )`: what `compare_vetting_reply` answered, and the entry's `tools` of `granted`, `reported`, `not_delivered` and `unexpected`.
        - `reported` holds the names the reply gave, in their canonical form and in order.

    Raises:
        - nothing
    """
    comparison = compare_vetting_reply( granted, reply or "" )
    reported   = sorted( { get_canonical_name( name ) for name in find_names_in_reply( reply or "" ) } )
    return comparison, { "granted": list( granted ), "reported": reported, "not_delivered": comparison[ "not_delivered" ], "unexpected": comparison[ "unexpected" ] }


def build_model_note( engine, version, finding ):
    """
    Build the sentence of the card for a passed version with a model finding.

    The reported model was missing or differed.

    Requires:
        - finding is what `reported_model.compare_with_request` gave, not None

    Ensures:
        - A missing name gives `<engine> <version> passed vetting with a note: the engine reported no model name.`
        - A differing name gives a sentence that names both.

    Raises:
        - nothing
    """
    asked, reported = finding
    if reported is None: return f"{engine} {version} passed vetting with a note: {NO_MODEL_NOTE}"
    return f"{engine} {version} passed vetting with a note: the engine reported the model {reported}, and the launch asked for {asked}."


def build_tool_notes( engine, version, tools ):
    """
    Build the sentences of the cards for a passed version's tool findings.

    Requires:
        - tools holds the parts of `vetting.TOOLS_FIELDS`; a part it does not hold reads as empty

    Ensures:
        - A granted tool that did not arrive gives `<engine> <version> passed vetting with a note: granted tools did not arrive: <names>.`
        - A tool nobody granted gives `<engine> <version> passed vetting with a note: tools nobody granted were reported: <names>.`
        - Returns the two in that order, and an empty list when `not_delivered` and `unexpected` are both empty.

    Raises:
        - nothing
    """
    notes, missing, extra = [], tools.get( "not_delivered" ), tools.get( "unexpected" )
    if missing: notes.append( f"{engine} {version} passed vetting with a note: granted tools did not arrive: {', '.join( missing )}." )
    if extra:   notes.append( f"{engine} {version} passed vetting with a note: tools nobody granted were reported: {', '.join( extra )}." )
    return notes


def render_trial_manifest( row, workspace, extra=None ):
    """
    Build the trial's manifest in code and parse it as a spawn's is.

    Requires:
        - row is the trial row; workspace is the run's own workspace folder
        - extra is a dict of further keys, for a test of the parser's check

    Ensures:
        - The manifest holds the chief of staff's role, the row's engine and model, the run's workspace, no project and the row's two ids.
        - The text is parsed with `parse_manifest( text, rendered=True )`, so a key the parser does not know is refused as a spawn's would be.
        - Returns the parsed Manifest.

    Raises:
        - ManifestError when the text is refused
    """
    fields = { "role": "chief_of_staff", "engine": row.engine, "model": row.model, "mode": "auto", "workspace": workspace,
               "instructions": "You are a short-lived trial of this engine's version. Do what the one message asks, then stop.\n",
               "persona_id": row.persona_id, "sender_id": row.sender_id, **( extra or {} ) }
    return parse_manifest( yaml.safe_dump( fields ), rendered=True )


def build_unfinished( cause, run_directory="", detail="" ):
    """
    Build the outcome of a trial that gave no verdict.

    Ensures:
        - It holds the cause that ended the trial and, when there is one, its sentence.
    """
    return vetting.TrialOutcome( None, cause, detail, run_directory )
