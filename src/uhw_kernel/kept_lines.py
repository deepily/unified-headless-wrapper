"""
Read, at every start, the unreachable lines a persona's shim kept and no call carried.

A shim keeps one line in the persona's state folder each time it decided a call while the kernel could not be reached. The next answered call carries the lines to the gate. Lines that no call carried are read here, once, in the kernel's start, before the control API serves. Each becomes one `gate.unreachable` in the kernel's log, with the persona's id, and its file is deleted.
"""
import os
import uuid

from uhw_kernel.kernel_service import REGISTRY_NAME, get_kernel_directory
from uhw_kernel.registry import Registry
from uhw_kernel.shim import jetski_family_hook as shim

RECORD_KIND  = "gate.unreachable"
START_CLAIM  = "kernel"                # the suffix under which the start sets the kept file aside, in the pattern the shims' claims use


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


def collect_kept_lines( rows, home, read_lines=None, find_claimed_files=None ):
    """
    Read the unreachable lines the folders of open rows hold, and delete nothing.

    Requires:
        - rows are the registry's rows, each with `persona_id` and `state`
        - read_lines and find_claimed_files default to the shim's `read_kept_lines( folder, name )` and `find_claimed_files( folder )`

    Ensures:
        - returns a list of ( persona_id, folder, name, lines ), one for each file read
        - each claimed file `gate-unreachable.jsonl.*` found is read first, whatever process left it
        - the kept file is renamed to a claimed file of the start's own, under a name no file holds, and read: a line the shim keeps meanwhile goes into a fresh kept file
        - a closed row's folder is not read
        - every file read is still on disk, so a failure after this call loses no line

    Raises:
        - nothing
    """
    read_lines         = shim.read_kept_lines if read_lines is None else read_lines
    find_claimed_files = shim.find_claimed_files if find_claimed_files is None else find_claimed_files
    entries            = []
    for row in rows:
        if row.state == "closed": continue
        folder = shim.build_state_folder( home, row.persona_id )
        for name in find_claimed_files( folder ): entries.append( ( row.persona_id, folder, name, read_lines( folder, name ) ) )
        claimed = f"{shim.KEPT_LINES_FILE}.{START_CLAIM}-{uuid.uuid4().hex}"
        try: os.rename( os.path.join( folder, shim.KEPT_LINES_FILE ), os.path.join( folder, claimed ) )
        except OSError: continue
        entries.append( ( row.persona_id, folder, claimed, read_lines( folder, claimed ) ) )
    return entries


def build_records( entries ):
    """
    Build the records for the entries `collect_kept_lines` gave.

    Requires:
        - entries are as `collect_kept_lines` returns them

    Ensures:
        - returns a list of ( kind, data ), one `gate.unreachable` for each line, in the order read

    Raises:
        - nothing
    """
    return [ build_record( persona_id, line ) for persona_id, _, _, lines in entries for line in lines ]


def delete_files( entries ):
    """
    Delete the files of the entries, once their records are written.

    Requires:
        - entries are as `collect_kept_lines` returns them
        - the records of every entry are in the log

    Ensures:
        - each file is deleted; a file already gone is no error

    Raises:
        - nothing
    """
    for _, folder, name, _ in entries:
        try: os.remove( os.path.join( folder, name ) )
        except OSError: pass


def collect_records_at_start( home ):
    """
    Read the kept lines of every open row for the kernel's start, deleting nothing.

    Requires:
        - home is the kernel account's home directory
        - the start's preparation has loaded, settled and flushed the registry

    Ensures:
        - returns ( records, entries ): the ( kind, data ) records the start writes, and the entries whose files the start deletes
          with `delete_files` once those records are in the log

    Raises:
        - RegistryError when the registry cannot be read
    """
    registry = Registry( os.path.join( get_kernel_directory( home ), REGISTRY_NAME ) )
    registry.load()
    entries  = collect_kept_lines( registry.list_rows(), home )
    return build_records( entries ), entries
