"""
The vetted-versions file and its one writer.

The file, `~/.lupin/kernel/engines/vetted-engines.json`, holds an engine, then a version, then an entry. This module owns its
path, its reader and the one function that changes it, `change_entry`: read, alter one entry, write whole, nothing awaited between.
The bound is one kernel on the account.
A second kernel writing the same file could lose an entry written between its read and its rename.
The key of an entry is the first line `--version` prints, so the tool gate and vetting meet on one string.
"""
import json
import os
import shutil
from dataclasses import dataclass, field

from uhw_kernel import kernel_clock
from uhw_kernel.deferred_wake import ENGINE_VETTING_FAILED, ENGINE_VETTING_UNFINISHED     # a refusal's word, and the hold's cause for an unfinished trial
from uhw_kernel.file_reading import read_json_object
from uhw_kernel.interrupt_exit import ACCEPTED, IGNORED, REFUSED as INTERRUPT_REFUSED, UNREADABLE as INTERRUPT_UNREADABLE
from uhw_kernel.launch import write_launch_files

VETTED_ENGINES_PATH = os.path.join( ".lupin", "kernel", "engines", "vetted-engines.json" )

PASSED, REFUSED = "passed", "refused"
HOOK_SILENT, NO_TOOL_NAMED, CORE_TOOL_MISSING = "hook_silent", "no_tool_named", "core_tool_missing"
UNKNOWN_TOOLS_SEEN = "unknown_tools_seen"
INTERRUPT_ANSWERS  = frozenset( ( INTERRUPT_REFUSED, IGNORED, ACCEPTED, INTERRUPT_UNREADABLE ) )     # the four words of `classify_protocol_interrupt`

POLICIES               = ( "trust", "vet" )
LAUNCH, REFUSE, TRIAL  = "launch", "refuse", "trial"
UNFINISHED             = "unfinished"
NO_VERSION             = "no_version"
VETTING_CAUSES         = frozenset( ( ENGINE_VETTING_FAILED, ENGINE_VETTING_UNFINISHED ) )     # the two words a launch held for vetting carries

# What ended a trial with no verdict, and the reason word a new persona's failed spawn carries (one of `registry.SPAWN_REASONS`, no word of the trial's own).
UNFINISHED_SPAWN_REASONS = { "time_limit": "engine_silent", "engine_refused": "engine_refused", "no_shell_call": "engine_refused",
                             "no_version": "engine_refused", "hook_unreachable": "engine_refused", "two_gate_records": "engine_refused",
                             "box_refused": "box_refused", "hook_check_failed": "hook_check_failed", "configuration": "configuration",
                             "rendered_place_refused": "rendered_place_refused",
                             "record_unreadable": "configuration" }

KEY_FIELDS         = ( "program_path", "program_inode", "program_modified_time" )
TOOLS_FIELDS       = ( "granted", "reported", "not_delivered", "unexpected" )
VERDICT_FIELDS     = ( "verdict", "cause", "detail", "vetted_at", "run_directory", "tools", "asked_model", "reported_model", "protocol_interrupt" )
ENTRY_FIELDS       = VERDICT_FIELDS + KEY_FIELDS + ( UNKNOWN_TOOLS_SEEN, )


def find_vetted_engines_path( home ):
    """
    Return the path of the vetted-versions file under a home folder.

    Ensures:
        - The path is `<home>/.lupin/kernel/engines/vetted-engines.json`, the kernel's folder (`kernel_service.get_kernel_directory`) plus `engines/vetted-engines.json`.

    Raises:
        - nothing
    """
    return os.path.join( home, VETTED_ENGINES_PATH )


def read_vetted_engines( path ):
    """
    Read the vetted-versions file as a dict of engine to version to entry.

    Requires:
        - path is a file path; the file may be absent.

    Ensures:
        - Returns an empty dict for an absent file.

    Raises:
        - ValueError when the file holds something that is not a JSON object, so a damaged file is never overwritten.
        - OSError when the path cannot be examined or the file cannot be read, so nothing is written over it.
    """
    return read_json_object( path )


def change_entry( path, engine, engine_version, change ):
    """
    Change one entry of the vetted-versions file; this is the one function that writes it.

    Requires:
        - change takes the entry, a dict created empty when absent, and returns True when it altered it.
        - The caller awaits nothing between reading what it will decide on and this call, and reads again after any wait.

    Ensures:
        - Reads the file, alters the one entry and writes the whole file through `write_launch_files`, with nothing awaited between.
        - Writes nothing when `change` returns False.
        - Every other engine, version and field is kept; a missing engine or version is created.
        - Returns what `change` returned.

    Raises:
        - ValueError when the existing file is not a JSON object; OSError when its path cannot be examined; the file is left as it is.
    """
    data  = read_vetted_engines( path )
    entry = data.setdefault( engine, {} ).setdefault( engine_version, {} )
    if not change( entry ): return False
    write_launch_files( { path: json.dumps( data, indent=2, sort_keys=True ) + "\n" } )
    return True


def build_program_key( resolved_path, inode, modified_time ):
    """
    Build the cache's key for a program file.

    Ensures:
        - Returns a dict of `program_path`, `program_inode` and `program_modified_time`.

    Raises:
        - nothing
    """
    return dict( zip( KEY_FIELDS, ( resolved_path, inode, modified_time ) ) )


def is_judged( entry ):
    """
    Say whether an entry holds a verdict.

    Ensures:
        - Returns True for `passed` or `refused`; an entry only the tool gate wrote reads as an unseen version.

    Raises:
        - nothing
    """
    return entry.get( "verdict" ) in ( PASSED, REFUSED )


def record_verdict( path, engine, engine_version, verdict, cause, detail, vetted_seconds, zone, run_directory, program_key,
                    tools, asked_model, reported_model, protocol_interrupt ):
    """
    Store a verdict on a version's entry, keeping the tool gate's `unknown_tools_seen`.

    Requires:
        - verdict is `passed` or `refused`; cause is empty on a pass; tools holds the four parts of `TOOLS_FIELDS`.
        - vetted_seconds is seconds since the epoch and zone is the application's ZoneInfo (`app timezone`).

    Ensures:
        - Writes every field of the entry's layout but `unknown_tools_seen`; `vetted_at` is the local time in the application's zone.
        - Returns True.

    Raises:
        - ValueError or OSError as `change_entry` does.
    """
    def store( entry ):
        """Write the verdict's fields onto the entry."""
        entry.update( program_key )
        entry.update( { "verdict": verdict, "cause": cause, "detail": detail, "vetted_at": kernel_clock.format_time( vetted_seconds, zone ),
                        "run_directory": run_directory, "tools": tools, "asked_model": asked_model, "reported_model": reported_model,
                        "protocol_interrupt": protocol_interrupt } )
        return True
    return change_entry( path, engine, engine_version, store )


def rewrite_program_key( path, engine, engine_version, program_key ):
    """
    Rewrite the program key of a judged version, keeping its verdict.

    Requires:
        - A program file changed and reported a version already judged.

    Ensures:
        - Only the three key fields change; the verdict and every other field are kept.
        - Returns False and writes nothing when the entry holds no verdict or the key is already as given.

    Raises:
        - ValueError or OSError as `change_entry` does.
    """
    def rewrite( entry ):
        """Replace the key of a judged entry."""
        if not is_judged( entry ) or all( entry.get( name ) == value for name, value in program_key.items() ): return False
        entry.update( program_key )
        return True
    return change_entry( path, engine, engine_version, rewrite )


def read_program_key( engine ):
    """
    Stat the program file a launch of `engine` runs and build its cache key.

    Ensures:
        - The file is the one `shutil.which` gives for the engine's name, resolved once with `os.path.realpath`.
        - Returns the `build_program_key` of its resolved path, inode and modified time, or None when nothing is found or it cannot be examined.

    Raises:
        - nothing
    """
    found = shutil.which( engine )
    if found is None: return None
    try:    resolved = os.path.realpath( found ); status = os.stat( resolved )
    except OSError: return None
    return build_program_key( resolved, status.st_ino, status.st_mtime )


def find_version_by_program_key( data, engine, program_key ):
    """
    Find the version whose entry was made from this very program file.

    Ensures:
        - Returns the version, or None; a hit means `--version` need not run.
        - An entry with no verdict, one only the tool gate wrote, never matches.

    Raises:
        - nothing
    """
    if program_key is None: return None
    for version, entry in sorted( data.get( engine, {} ).items() ):
        if is_judged( entry ) and all( entry.get( name ) == value for name, value in program_key.items() ): return version
    return None


def find_previous_interrupt( data, engine, zone ):
    """
    Find the protocol-interrupt answer the engine's latest judged entry holds.

    The latest is the one with the latest `vetted_at`, an earlier entry of the very version included.

    Requires:
        - data is what `read_vetted_engines` gave; call it before a new verdict or answer is stored; zone is the application's ZoneInfo

    Ensures:
        - Returns the answer word of that entry, or None when the engine has no judged entry with a `vetted_at`, or its value is not one of the four words.

    Raises:
        - nothing
    """
    latest, found = None, None
    for entry in data.get( engine, {} ).values():
        if not is_judged( entry ): continue
        try: moment = kernel_clock.read_seconds( entry[ "vetted_at" ], zone )
        except ( KeyError, ValueError ): continue
        if latest is None or moment > latest: latest, found = moment, entry.get( "protocol_interrupt" )
    return found if found in INTERRUPT_ANSWERS else None


def decide_at_launch( policy, entry ):
    """
    Say what a launch does from its version's entry: start, be refused or wait for a trial.

    Requires:
        - policy is one of the two policy words; entry is the version's entry, or an empty dict for a version never seen.

    Ensures:
        - Under `trust` returns ( launch, "" ).
        - A passed entry returns ( launch, "" ), a refused one ( refuse, its cause ), and a version with no verdict ( trial, "" ).

    Raises:
        - ValueError for a policy that is not one of the two words.
    """
    if policy not in POLICIES: raise ValueError( f"kernel engine update policy must be one of {POLICIES}, not {policy!r}" )
    if policy == "trust": return ( LAUNCH, "" )
    if entry.get( "verdict" ) == PASSED:  return ( LAUNCH, "" )
    if entry.get( "verdict" ) == REFUSED: return ( REFUSE, entry.get( "cause", "" ) )
    return ( TRIAL, "" )


def decide_verdict( run_finished, tool_call_seen, hook_asked, comparison ):
    """
    Decide the verdict of one trial from its three checks.

    Requires:
        - run_finished: the trial ended in good order inside its limit.
        - tool_call_seen: a shell call of the trial's one command is in its frames.
        - hook_asked: exactly one gate record matches that call's id.
        - comparison: what `compare_vetting_reply` returned, or None.

    Ensures:
        - Returns None when the run could not finish or made no tool call, so nothing is stored.
        - Returns ( refused, cause, detail ) for a silent hook, a reply naming no tool, or a missing core tool.
        - Returns ( passed, "", "" ) otherwise; the model's name never enters.

    Raises:
        - nothing
    """
    if not run_finished or not tool_call_seen or comparison is None: return None
    if not hook_asked: return ( REFUSED, HOOK_SILENT, "the tool gate was not asked about the trial's tool call" )
    if comparison[ "verdict" ] == "refuse": return ( REFUSED, comparison[ "cause" ], comparison[ "reason" ] )
    return ( PASSED, "", "" )


def find_spawn_reason( cause ):
    """
    Give the reason word of a new persona whose trial could not finish.

    Ensures:
        - Returns one of the eight words of `registry.SPAWN_REASONS`.

    Raises:
        - KeyError for a cause not listed, so a cause with no word is never given one by guess.
    """
    return UNFINISHED_SPAWN_REASONS[ cause ]


@dataclass( frozen=True )
class VettingAnswer:
    """
    What `check_vetting` answers a launch.

    `answer` is `launch`, `refuse` or `unfinished`; `cause` is the stored refusal's cause, or what ended the trial; `version` is the version judged.
    """
    answer  : str
    cause   : str = ""
    version : str = ""


@dataclass( frozen=True )
class TrialOutcome:
    """
    What a trial gives back: a verdict to store, or the cause that ended it with none.

    `verdict` is `passed`, `refused` or None; with None, `cause` is a key of `UNFINISHED_SPAWN_REASONS` and nothing is stored.
    `model_note` is the sentence of the low-priority card a passed version earns when the model reported was missing or differed, else empty.
    """
    verdict            : object
    cause              : str  = ""
    detail             : str  = ""
    run_directory      : str  = ""
    tools              : dict = field( default_factory=dict )
    asked_model        : str  = ""
    reported_model     : str  = ""
    protocol_interrupt : object = None
    model_note         : str  = ""
