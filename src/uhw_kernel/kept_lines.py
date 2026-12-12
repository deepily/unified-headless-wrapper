"""
Read, at every start, the unreachable lines a persona's shim kept and no call carried.

A shim keeps one line in the persona's state folder each time it decided a call while the kernel could not be reached. The next answered call carries the lines to the gate. Lines that no call carried are read here, once, in the kernel's start, before the control API serves. Each becomes one `gate.unreachable` in the kernel's log, with the persona's id, and its file is deleted.
"""
import os

from uhw_kernel.kernel_service import REGISTRY_NAME, get_kernel_directory
from uhw_kernel.registry import Registry
from uhw_kernel.shim import jetski_family_hook as shim

RECORD_KIND  = "gate.unreachable"
START_CLAIM  = "kernel"                # the suffix under which the start sets the kept file aside, in the pattern the shims' claims use


def find_state_folder( home, persona_id ):
    """
    Find a persona's state folder, where its shim keeps lines.

    Requires:
        - home is the kernel account's home directory
        - persona_id is a persona's id

    Ensures:
        - returns the folder's path, which may not exist
    """
    return os.path.join( home, shim.STATE_FOLDER, persona_id )


def build_record( persona_id, line ):
    """
    Build the record of one kept line.

    Requires:
        - line is a kept line, a dict with `decision`, `waited_ms` and `at`

    Ensures:
        - returns ( `gate.unreachable`, { persona_id, decision, waited_ms, decided_at } ), where `decided_at` is the line's `at` when that is a non-blank string, else None
        - an `at` that is blank or not a string gives None, as the gate's own builder does (decision 86)
        - a line without a field gives None for it, so one unreadable field never loses the record
    """
    at = line.get( "at" )
    return RECORD_KIND, { "persona_id": persona_id, "decision": line.get( "decision" ), "waited_ms": line.get( "waited_ms" ),
                          "decided_at": at if isinstance( at, str ) and at.strip() else None }


def settle_file( folder, name, persona_id, write_record, read_lines ):
    """
    Write one record for each line of one file, then delete the file.

    Requires:
        - write_record( kind, data ) writes to the kernel's log
        - read_lines( folder, name ) gives the file's lines, none for a missing file or an unreadable line

    Ensures:
        - returns the number of records written
        - the file is deleted after its records are written, so a crash between the two gives a duplicate at the next start, never a loss

    Raises:
        - nothing
    """
    lines = read_lines( folder, name )
    for line in lines: write_record( *build_record( persona_id, line ) )
    try: os.remove( os.path.join( folder, name ) )
    except OSError: pass
    return len( lines )


def read_kept_lines_at_start( rows, home, write_record, read_lines=None, find_claimed_files=None ):
    """
    Write a record for each unreachable line the folders of open rows still hold.

    Requires:
        - rows are the registry's rows, each with `persona_id` and `state`
        - write_record( kind, data ) writes to the kernel's log
        - read_lines and find_claimed_files default to the shim's `read_kept_lines( folder, name )` and `find_claimed_files( folder )`

    Ensures:
        - returns the number of records written
        - for each row, each claimed file `gate-unreachable.jsonl.*` found is read first, whatever process left it, then the kept file
          is renamed to a claimed file of the start's own and read: a line the shim keeps meanwhile goes into a fresh kept file
        - a closed row's folder is not read
        - a duplicate after a crash, or after a shim that was still running, is accepted; a lost line is not

    Raises:
        - nothing
    """
    read_lines         = shim.read_kept_lines if read_lines is None else read_lines
    find_claimed_files = shim.find_claimed_files if find_claimed_files is None else find_claimed_files
    written            = 0
    for row in rows:
        if row.state == "closed": continue
        folder = find_state_folder( home, row.persona_id )
        for name in find_claimed_files( folder ): written += settle_file( folder, name, row.persona_id, write_record, read_lines )
        claimed = f"{shim.KEPT_LINES_FILE}.{START_CLAIM}"
        try: os.rename( os.path.join( folder, shim.KEPT_LINES_FILE ), os.path.join( folder, claimed ) )
        except OSError: continue
        written += settle_file( folder, claimed, row.persona_id, write_record, read_lines )
    return written


def read_records_at_start( home ):
    """
    Read the kept lines of every open row and give the records the start writes.

    Requires:
        - home is the kernel account's home directory
        - the start's preparation has loaded, settled and flushed the registry

    Ensures:
        - returns a list of ( kind, data ) pairs, one `gate.unreachable` for each line, in the order read
        - the files read are deleted, as `read_kept_lines_at_start` does

    Raises:
        - RegistryError when the registry cannot be read
    """
    registry = Registry( os.path.join( get_kernel_directory( home ), REGISTRY_NAME ) )
    registry.load()
    records  = []
    read_kept_lines_at_start( registry.list_rows(), home, lambda kind, data: records.append( ( kind, data ) ) )
    return records
