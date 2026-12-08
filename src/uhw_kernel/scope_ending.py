"""
Ends the memory scope of an engine whose row does not name its process (row 264).

A kernel killed while it launches an engine has not yet written the engine's process on the persona's row. Where the host
makes memory scopes, the engine runs in a scope named for the persona, so the row's identifier is enough to end it. A start
ends the scope of every row it does not take back; a launch frees the scope's name before it uses it. Nothing here lists
units or reads another kernel's rows. Copied from the kernel lifecycle spec's reference module `unnamed_engine_reference.py`
with no name changed; row 287 replaced `end_scopes_at_start`. `run_scope_command` is the real runner the spec injects. Standard library only.
"""
import subprocess

SCOPE_PREFIX    = "lupin-persona-"
COMMAND_SECONDS = 5                      # each of the two commands; no setting
FOUND_AT_START  = "start"
FOUND_AT_LAUNCH = "launch"
RECORD_KIND     = "session.scope_ended"
RECORD_LEVEL    = "notice"               # the console's middle level; no card is posted


def run_scope_command( argv, seconds, run=subprocess.run ):
    """
    Run one command of the service manager and return its exit status.

    Ensures:
        - returns the exit status, or None when the command did not finish in `seconds` or could not be run
        - nothing is read from the command's output

    Raises:
        - nothing
    """
    try:
        return run( argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=seconds ).returncode
    except ( OSError, subprocess.TimeoutExpired ):
        return None


def build_scope_name( persona_id ):
    """
    Return the unit name of a persona's memory scope.

    Requires:
        - persona_id is the row's identifier, as the registry minted it

    Ensures:
        - returns the name `build_scope_command` launches under, with the `.scope` suffix the service manager adds

    Raises:
        - nothing
    """
    return f"{SCOPE_PREFIX}{persona_id}.scope"


def build_end_commands( persona_id ):
    """
    Return the two commands that end a persona's scope and free its name.

    Ensures:
        - the first sends the kill signal to every process of the scope at once: nothing is drained
        - the second returns once the scope is gone, so the name is free when it returns

    Raises:
        - nothing
    """
    name = build_scope_name( persona_id )
    return ( [ "systemctl", "--user", "kill", "--signal=KILL", name ], [ "systemctl", "--user", "stop", name ] )


def free_scope_name( persona_id, run ):
    """
    End whatever scope carries the persona's name, and say whether there was one.

    Requires:
        - run( argv, seconds ) returns the command's exit status, or None when it did not finish or could not be run

    Ensures:
        - both commands are run, in order, each once, whatever the first returned
        - returns True only when the kill command's exit status is 0: a scope of that name existed and was signalled
        - a name with no scope returns False and changes nothing

    Raises:
        - nothing
    """
    kill, stop = build_end_commands( persona_id )
    found      = run( kill, COMMAND_SECONDS ) == 0
    run( stop, COMMAND_SECONDS )
    return found


def find_rows_not_taken_back( row_ids, settled_ids, resume_pending_ids ):
    """
    Return the rows whose scope a start ends, in the registry's order.

    Requires:
        - row_ids is every row of this kernel's registry, in its order
        - settled_ids are the rows this start settled; resume_pending_ids the rows its plan marked to be resumed

    Ensures:
        - returns each row that is in either set, once, in the registry's order
        - a row the plan reattaches is in neither set and is never returned; nor is a row closed before this start

    Raises:
        - nothing
    """
    chosen = set( settled_ids ) | set( resume_pending_ids )
    return [ row_id for row_id in row_ids if row_id in chosen ]


def build_scope_ended_record( persona_id, found_at, state_found ):
    """
    Build the payload of one `session.scope_ended`.

    Requires:
        - found_at is FOUND_AT_START or FOUND_AT_LAUNCH; state_found is the row's state before anything changed it

    Ensures:
        - returns { persona_id, scope, found_at, state_found }, `persona_id` first

    Raises:
        - ValueError when found_at is neither word
    """
    if found_at not in ( FOUND_AT_START, FOUND_AT_LAUNCH ): raise ValueError( f"found_at is {found_at!r}" )
    return { "persona_id": persona_id, "scope": build_scope_name( persona_id ), "found_at": found_at, "state_found": state_found }


def end_scopes_at_start( row_ids, settled_ids, resume_pending_ids, states_found, makes_scopes, run ):
    """
    At a start, end the scope of every row the start does not take back.

    The step ends at the first command that returns no status.

    Called after the reattach plan is applied and before any engine is adopted or woken (row 287).

    Requires:
        - states_found maps each row's identifier to its state as the start found it, before the settling
        - makes_scopes says whether this host launches engines under a scope
        - run( argv, seconds ) returns the command's exit status, or None when it did not finish in `seconds` or could not be run

    Ensures:
        - on a host that makes no scopes, runs nothing and returns []
        - else runs the two commands for each row of `find_rows_not_taken_back`, in order
        - after the first command that returns None, runs no further command: the step adds COMMAND_SECONDS to a start at most
        - an exit status that is not 0 is an answer, and the step goes on
        - returns one `session.scope_ended` payload for each scope that was found and ended, and none for a name with no scope

    Raises:
        - nothing
    """
    if not makes_scopes: return []
    records = []
    for row_id in find_rows_not_taken_back( row_ids, settled_ids, resume_pending_ids ):
        kill, stop = build_end_commands( row_id )
        status     = run( kill, COMMAND_SECONDS )
        if status is None: break
        if status == 0: records.append( build_scope_ended_record( row_id, FOUND_AT_START, states_found.get( row_id ) ) )
        if run( stop, COMMAND_SECONDS ) is None: break
    return records


def free_scope_before_launch( persona_id, state, makes_scopes, run ):
    """
    Before a launch under a scope, free the scope's name.

    Requires:
        - state is the row's state as the launch finds it

    Ensures:
        - on a host that makes no scopes, runs nothing and returns None
        - returns one `session.scope_ended` payload when a scope of the name was found and ended, else None

    Raises:
        - nothing
    """
    if not makes_scopes: return None
    return build_scope_ended_record( persona_id, FOUND_AT_LAUNCH, state ) if free_scope_name( persona_id, run ) else None
