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

from uhw_kernel import kernel_clock
from uhw_kernel.file_reading import read_json_object
from uhw_kernel.launch import write_launch_files

VETTED_ENGINES_PATH = os.path.join( ".lupin", "kernel", "engines", "vetted-engines.json" )

PASSED, REFUSED = "passed", "refused"
HOOK_SILENT, NO_TOOL_NAMED, CORE_TOOL_MISSING = "hook_silent", "no_tool_named", "core_tool_missing"
UNKNOWN_TOOLS_SEEN = "unknown_tools_seen"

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
