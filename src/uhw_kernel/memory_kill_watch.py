"""
Track and watch a scope's memory kills from its `memory.events` file.

A persona's scope counts kills in the `oom_kill` line of `memory.events`. When a kill ends the
last process, the scope and file vanish soon after. Three readers report rises to the kernel:
the watch, the engine's end, and the sampler. They share one `KillCount` per launch so each
kill is reported once. `KillCount` and `watch_kill_count` touch no files or processes; the
bottom three functions handle file calls. This module has no external dependencies.
"""
import os
import select

GONE, STOPPED = "gone", "stopped"       # how a watch ends: the scope's file can no longer be read; the kernel stopped it


def read_oom_kill_count( memory_events_text ):
    """
    Return the `oom_kill` count from a scope's `memory.events` text.

    Ensures:
        - Returns the integer count from the `oom_kill` line, or 0 when absent.

    Raises:
        - ValueError when the `oom_kill` line value is not an integer.
    """
    for line in memory_events_text.splitlines():
        words = line.split()
        if len( words ) == 2 and words[ 0 ] == "oom_kill": return int( words[ 1 ] )
    return 0


def get_seeded_kill_count( count_at_adoption ):
    """
    Return the told count an engine taken back at the kernel's start begins from.

    The host capacity spec's amendment for row 214 rules it: the file's reading, so an old kill is not told again.

    Requires:
        - count_at_adoption is the `oom_kill` count read from the scope's `memory.events` when the engine is taken back, or None when unreadable.

    Ensures:
        - returns the reading, or 0 when there is none, so a kill counted before the adoption is not told again.

    Raises:
        - nothing
    """
    return 0 if count_at_adoption is None else count_at_adoption


class KillCount:
    """
    The kills of one scope already told, one count for each launch.

    A new scope counts from zero; an engine taken back at the start counts from its file's reading.
    """

    def __init__( self, told=0 ):
        """
        Initialize the instance with its told counter.

        Requires:
            - told is a non-negative integer: 0 for a new launch, `get_seeded_kill_count`'s answer for an adopted engine.

        Ensures:
            - self.told is set to told.

        Raises:
            - nothing
        """
        self.told = told

    def find_new_kills( self, count ):
        """
        Return new kills since the last reading and record them as told.

        Requires:
            - count is the scope's `oom_kill` count from one reading, or None when the file could not be read.

        Ensures:
            - returns how many kills exceed those already told and updates the told count.
            - returns 0 for None or a count no higher than the last told count.
            - a missing file reports nothing and never resets the told count.

        Raises:
            - nothing
        """
        if count is None or count <= self.told: return 0
        new_kills, self.told = count - self.told, count
        return new_kills


def watch_kill_count( kill_count, wait_for_change, read_count, tell_kills, is_stopped ):
    """
    Watch a kill-count file and report each new kill until it disappears or stops.

    Requires:
        - `wait_for_change()` returns True when the file changed and False on timeout.
        - `read_count()` returns the count, or None when the file can no longer be read.
        - `tell_kills(new_kills)` reports new kills to the record, manager block, and card.

    Ensures:
        - Reads once before waiting, so a kill before the watch began is reported.
        - After each change, reads at once and reports any rise once.
        - Returns the gone sentinel when reading fails, or the stopped sentinel when `is_stopped()` returns True.
        - Never reports a kill it did not read.

    Raises:
        - nothing
    """
    while True:
        count = read_count()
        if count is None: return GONE
        new_kills = kill_count.find_new_kills( count )
        if new_kills: tell_kills( new_kills )
        while not wait_for_change():
            if is_stopped(): return STOPPED


def find_kills_at_engine_end( kill_count, read_text, scope_path ):
    """
    Return new OOM kills recorded in the scope's memory.events at engine end.

    Requires:
        - read_text( path ) returns a file's text, or None for any OSError.

    Ensures:
        - returns the new kills shown in scope_path/memory.events at engine end, beyond those already reported.
        - returns 0 when the scope is gone, so no kill is inferred for the engine's exit.

    Raises:
        - nothing
    """
    text = read_text( f"{scope_path}/memory.events" )
    return kill_count.find_new_kills( None if text is None else read_oom_kill_count( text ) )


# ---------------------------------------------------------------- the watch's file calls

def open_kill_counter( scope_path ):
    """
    Open the scope's `memory.events` file read-only for the watch.

    Ensures:
        - Returns an open file descriptor on `{scope_path}/memory.events`.
        - Returns None when the file cannot be opened.

    Raises:
        - nothing
    """
    try: return os.open( f"{scope_path}/memory.events", os.O_RDONLY )
    except OSError: return None


def wait_for_counter_change( descriptor, timeout_milliseconds ):
    """
    Wait for a priority event on a control group file descriptor.

    Ensures:
        - Returns True when the operating system reports a priority or error event.
        - Returns False when the timeout expires without an event.

    Raises:
        - nothing
    """
    poller = select.poll()
    poller.register( descriptor, select.POLLPRI | select.POLLERR )
    return bool( poller.poll( timeout_milliseconds ) )


def read_counter( descriptor ):
    """
    Read the kill count from the start of an open file descriptor.

    Ensures:
        - Returns the count read from the start of the open file, or None when the scope is gone.

    Raises:
        - nothing
    """
    try: return read_oom_kill_count( os.pread( descriptor, 4096, 0 ).decode() )
    except OSError: return None
