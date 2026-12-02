"""How the kernel learns of a memory kill at once (row 206, 2026-12-02): the count of one scope, and the watch on it.

A persona's scope counts its kills in the `oom_kill` line of `memory.events`. When a kill takes the last process the
scope holds, the scope and that file are gone about a second later, long before the sampler's next pass. So the count is
brought to the kernel by three readers, and whichever reads a rise first tells it:

    the watch         holds the file open, is woken by the operating system when it changes, and reads at once
    the engine's end  the session reads the file once, by path, at the instant its engine process ends
    the sampler       reads it at every pass, as before

`KillCount` is what the three share for one launch, so that one kill is told once. No file and no process is touched
by `KillCount` or `watch_kill_count`; the three functions at the foot are the watch's real file calls. Dependency-free.
"""
import os
import select

GONE, STOPPED = "gone", "stopped"       # how a watch ends: the scope's file can no longer be read; the kernel stopped it


def read_oom_kill_count( memory_events_text ):
    """Ensures: returns the `oom_kill` count of a scope's `memory.events`, 0 when the line is absent."""
    for line in memory_events_text.splitlines():
        words = line.split()
        if len( words ) == 2 and words[ 0 ] == "oom_kill": return int( words[ 1 ] )
    return 0


class KillCount:
    """The kills of one scope already told. One for each launch: a new scope counts from zero."""

    def __init__( self ):
        self.told = 0

    def find_new_kills( self, count ):
        """
        Requires:
            - count is the scope's `oom_kill` count as one reader just read it, or None when the file could not be read
        Ensures:
            - returns how many kills that reading shows beyond those already told, and holds them as told
            - returns 0 for None and for a count no higher than the last: a file that is gone tells nothing, and never zero
        """
        if count is None or count <= self.told: return 0
        new_kills, self.told = count - self.told, count
        return new_kills


def watch_kill_count( kill_count, wait_for_change, read_count, tell_kills, is_stopped ):
    """
    Requires:
        - wait_for_change() returns True when the file changed and False when its wait ran out
        - read_count() returns the count, or None once the file can no longer be read
        - tell_kills( new_kills ) reports them (the record, the manager's block, the card)
    Ensures:
        - reads once before it first waits, so a kill that came before the watch began is told
        - after each change reads at once and tells any rise, once
        - returns GONE when a reading fails, STOPPED when is_stopped() answers True; it never tells a kill it did not read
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
    Requires:
        - read_text( path ) returns a file's text, or None for any OSError
    Ensures:
        - returns the kills the scope's file shows, at the instant the engine has ended, beyond those already told
        - returns 0 when the scope is already gone: the engine's end is then recorded as the exit it was, and no kill is inferred
    """
    text = read_text( f"{scope_path}/memory.events" )
    return kill_count.find_new_kills( None if text is None else read_oom_kill_count( text ) )


# ---------------------------------------------------------------- the watch's file calls

def open_kill_counter( scope_path ):
    """Ensures: returns a descriptor on the scope's `memory.events`, held open for the watch, or None when it cannot be opened."""
    try: return os.open( f"{scope_path}/memory.events", os.O_RDONLY )
    except OSError: return None


def wait_for_counter_change( descriptor, timeout_milliseconds ):
    """Ensures: True when the operating system reports the file changed (a priority event on a control group file), False at the timeout."""
    poller = select.poll()
    poller.register( descriptor, select.POLLPRI | select.POLLERR )
    return bool( poller.poll( timeout_milliseconds ) )


def read_counter( descriptor ):
    """Ensures: returns the count read from the start of the open file, or None when the scope is gone."""
    try: return read_oom_kill_count( os.pread( descriptor, 4096, 0 ).decode() )
    except OSError: return None
