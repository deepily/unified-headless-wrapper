"""
Host capacity admission, per-persona memory lines, host pressure, and cgroup reading.

Every component is pure except CgroupReader, whose file reads are injectable. The module uses only the standard library and internal kernel modules. HostConfig holds no defaults; every setting is required and bounded, with host_class set to development, test, or production. Uncapped disposition checks requires_every_safeguard to avoid comparing host class names directly.
"""

from dataclasses import dataclass, field

from uhw_kernel.config.kernel_settings import requires_every_safeguard
from uhw_kernel.manager_advice import advise_manager, build_kill_advice
from uhw_kernel.memory_kill_watch import read_oom_kill_count
from uhw_kernel.persona_name import get_name_of

GIBIBYTE             = 1024 ** 3
HIBERNATED_STATE     = "hibernated"   # the one state whose persona has given up its room (decision 30)
PRESSURE_STALL_LIMIT = 25      # `some avg60` of the pressure-stall file, in percent: the spec's fixed number, not a setting


def format_gibibytes( byte_count ):
    """
    Requires:
        - byte_count is a number of bytes

    Ensures:
        - returns the count in gibibytes with one decimal, as "8.0"

    Raises:
        - nothing
    """
    return f"{byte_count / GIBIBYTE:.1f}"


# ---------------------------------------------------------------- configuration

@dataclass( frozen=True )
class HostConfig:
    """
    Host capacity configuration for kernel memory and hibernation settings.

    Every field except `total_bytes` is a required kernel setting. No field has a default.
    """
    total_bytes                          : int
    host_class                           : str
    host_reserve_ratio                   : float
    host_reserve_floor_bytes             : int
    host_pressure_ratio                  : float
    host_pressure_rearm                  : float
    notice_ratio                         : float
    respin_ratio                         : float
    respin_window_hours                  : int
    idle_hibernate_minutes               : int
    idle_hibernate_minutes_under_pressure: int

    @property
    def budget_bytes( self ):
        """
        Return the available memory budget in bytes.

        Ensures:
            - Returns total bytes minus the larger of the reserve floor and the reserve ratio share.
            - Clamps the result to at least zero.

        Raises:
            - nothing
        """
        reserve = max( self.host_reserve_floor_bytes, int( self.total_bytes * self.host_reserve_ratio ) )
        return max( 0, self.total_bytes - reserve )


# ---------------------------------------------------------------- admission (check 4)

def get_running_rows( rows ):
    """
    Requires:
        - each row has a `state`

    Ensures:
        - returns the rows whose state is neither closed nor hibernated (provisioning rows count)

    Raises:
        - nothing
    """
    return [ row for row in rows if row.state not in ( "closed", "hibernated" ) ]


def sum_committed_bytes( rows, table ):
    """
    Requires:
        - table maps each row's engine to an EngineMemory

    Ensures:
        - returns the reserve bytes of every running row, summed

    Raises:
        - KeyError when a running row's engine has no row in `table`
    """
    return sum( table[ row.engine ].reserve_bytes for row in get_running_rows( rows ) )


def has_room_to_wake( process_id, state, count_fitting_engines ):
    """
    Whether the host has room to wake one persona; the method was `can_fit_wake`.

    The host capacity spec's fourth admission check, as decision 30 leaves it until hibernation is connected.

    Requires:
        - count_fitting_engines is a call with no arguments that returns how many more engines of the persona's kind fit the budget

    Ensures:
        - True for a persona with a process: nothing is started
        - True for a persona that is not hibernated: its reservation is already counted, and the budget is not asked
        - for a hibernated persona, True when at least one more fits

    Raises:
        - nothing
    """
    if process_id is not None or state != HIBERNATED_STATE: return True
    return count_fitting_engines() >= 1


def count_fitting( engine, rows, host, table ):
    """
    Requires:
        - table has a row for the engine

    Ensures:
        - returns how many more of the engine fit in the budget at its reserve

    Raises:
        - KeyError when `table` has no row for `engine`
    """
    reserve = table[ engine ].reserve_bytes
    return max( 0, ( host.budget_bytes - sum_committed_bytes( rows, table ) ) // reserve )


def check_capacity( requested, engine, rows, host, table ):
    """
    Check host capacity for a batch, returning None to admit or a refusal string.

    This is the fourth admission check; the refusal string goes verbatim to the caller. A wake uses the same check with requested set to 1.

    Requires:
        - requested is a positive whole number
        - table has a row for the engine

    Ensures:
        - returns None when the batch fits
        - otherwise returns a message naming budget, committed, running, fit, and requested

    Raises:
        - nothing
    """
    running   = get_running_rows( rows )
    committed = sum_committed_bytes( rows, table )
    budget    = host.budget_bytes
    reserve   = table[ engine ].reserve_bytes
    fit       = count_fitting( engine, rows, host, table )
    if requested > fit:
        return ( f"host capacity: budget {format_gibibytes( budget )} GiB, committed {format_gibibytes( committed )} GiB by "
                 f"{len( running )} running, {fit} more {engine} fit at {format_gibibytes( reserve )} GiB each, {requested} requested" )
    return None


# ---------------------------------------------------------------- per-persona lines

@dataclass
class MemoryLines:
    """
    Tracks memory threshold crossings for a single persona.

    Each threshold fires once per upward crossing. Both thresholds re-arm when usage drops below the notice ratio.
    """
    notice_seen : bool = False
    respin_seen : bool = False
    respins_at  : list = field( default_factory=list )   # epoch seconds of memory re-spins

    def rearm( self ):
        """
        Ensures:
            - both lines may be crossed again (a respawn, or a ratio below the notice line).

        Raises:
            - nothing
        """
        self.notice_seen = self.respin_seen = False

    def evaluate( self, current_bytes, cap_bytes, host, now, action_preference="respin" ):
        """
        Requires:
            - cap_bytes is positive, host has the two ratios and the window

        Ensures:
            - returns ( line, action ) for a crossing, or ( None, None )
            - the third memory re-spin inside the window is `advise`

        Raises:
            - nothing
        """
        ratio = current_bytes / cap_bytes
        if ratio < host.notice_ratio:
            self.rearm()
            return None, None
        if ratio >= host.respin_ratio and not self.respin_seen:
            self.respin_seen = True
            window = host.respin_window_hours * 3600
            recent = [ moment for moment in self.respins_at if now - moment < window ]
            action = "advise" if ( action_preference == "advise" or len( recent ) >= 2 ) else "respin"
            if action == "respin":
                self.respins_at = recent + [ now ]
            return "respin", action
        if ratio >= host.notice_ratio and not self.notice_seen:
            self.notice_seen = True
            return "notice", "none"
        return None, None


def get_memory_status( current_bytes, cap_bytes, capped, host ):
    """
    Return the roster's memory status for one persona.

    Requires:
        - current_bytes is the persona's memory in bytes or None; cap_bytes is its cap; capped says whether a cap applies; host has the two ratios

    Ensures:
        - returns the roster's memory status: uncapped, unknown, respin, notice or ok

    Raises:
        - nothing
    """
    if not capped:        return "uncapped"
    if cap_bytes is None: return "unknown"
    ratio = current_bytes / cap_bytes
    return "respin" if ratio >= host.respin_ratio else "notice" if ratio >= host.notice_ratio else "ok"


# ---------------------------------------------------------------- host pressure

@dataclass
class HostPressure:
    """
    Tracks host memory and stall pressure state with hysteresis.

    Enters pressure when memory ratio or pressure stall reaches its threshold. Clears once memory ratio drops below its rearm limit and pressure stall drops below its threshold. Selects the shorter idle hibernation timeout while under pressure.
    """
    under_pressure : bool = False

    def evaluate( self, slice_current_bytes, pressure_stall_average_60, host ):
        """
        Requires:
            - pressure_stall_average_60 is the slice's `some avg60`, in percent

        Ensures:
            - returns True on an upward crossing (write host.pressure), False otherwise; hysteresis at the rearm ratio

        Raises:
            - nothing
        """
        ratio = slice_current_bytes / host.budget_bytes if host.budget_bytes else 1.0
        if not self.under_pressure and ( ratio >= host.host_pressure_ratio or pressure_stall_average_60 >= PRESSURE_STALL_LIMIT ):
            self.under_pressure = True
            return True
        if self.under_pressure and ratio < host.host_pressure_rearm and pressure_stall_average_60 < PRESSURE_STALL_LIMIT:
            self.under_pressure = False
        return False

    def get_idle_hibernate_minutes( self, host ):
        """
        Requires:
            - host has the idle limits and the pressure state

        Ensures:
            - returns the idle limit in force: the shorter one while under pressure.

        Raises:
            - nothing
        """
        return host.idle_hibernate_minutes_under_pressure if self.under_pressure else host.idle_hibernate_minutes


# ---------------------------------------------------------------- the cgroup reader

class CgroupReader:
    """Reads one persona scope. `read` is injectable: path -> text or None (any OSError -> None)."""

    def __init__( self, scope_path, read=None ):
        """
        Initialize the scope path, file reader, and peak counter.

        Requires:
            - scope_path is the persona's scope folder
            - read is None or a callable mapping a path to text or None

        Ensures:
            - self.path is set to scope_path
            - self.read uses read if given, otherwise self._read_file
            - self.peak is initialized to 0

        Raises:
            - nothing
        """
        self.path = scope_path
        self.read = read or self._read_file
        self.peak = 0

    @staticmethod
    def _read_file( path ):
        """
        Requires:
            - path is a file path

        Ensures:
            - returns the file's text, or None for any OSError.

        Raises:
            - nothing
        """
        try:
            with open( path ) as handle: return handle.read()
        except OSError:
            return None

    @staticmethod
    def _find_stat_value( text, key ):
        """
        Requires:
            - text is a stat file's text; key is the field name

        Ensures:
            - returns the whole number after the key in a stat file's text, or None.

        Raises:
            - nothing
        """
        for line in ( text or "" ).splitlines():
            name, _, value = line.partition( " " )
            if name == key: return int( value )
        return None

    def sample( self ):
        """
        Read one memory sample as (current, anon, peak, oom_kill_count).

        Tracks peak locally when the kernel lacks `memory.peak`.

        Ensures:
            - returns None when the scope has vanished mid-pass, so it is skipped instead of reported as zero
            - returns the raw `oom_kill` count from `memory.events`, or None when that file cannot be read
            - leaves tracking of already-reported kills to the launch's `memory_kill_watch.KillCount`

        Raises:
            - nothing
        """
        current_text = self.read( f"{self.path}/memory.current" )
        if current_text is None: return None
        current   = int( current_text )
        anon      = self._find_stat_value( self.read( f"{self.path}/memory.stat" ), "anon" )
        peak_text = self.read( f"{self.path}/memory.peak" )
        self.peak = int( peak_text ) if peak_text is not None else max( self.peak, current )
        events    = self.read( f"{self.path}/memory.events" )
        kills     = None if events is None else read_oom_kill_count( events )
        return current, anon, self.peak, kills


# ---------------------------------------------------------------- launch composition

def build_scope_command( persona_id, cap_bytes, engine_arguments ):
    """
    Build the systemd-run scope command for a persona engine process.

    Sets MemoryMax and disables swap without setting MemoryHigh.

    Requires:
        - persona_id is a string; cap_bytes is a positive number of bytes; engine_arguments is the engine's argument list

    Ensures:
        - returns the systemd-run argument list wrapping engine_arguments

    Raises:
        - nothing
    """
    return [ "systemd-run", "--user", "--scope", "--quiet", "--collect",
             "-p", "MemoryAccounting=yes", "-p", f"MemoryMax={cap_bytes}", "-p", "MemorySwapMax=0",
             "--slice=lupin-personas.slice", f"--unit=lupin-persona-{persona_id}", "--" ] + list( engine_arguments )


def build_slice_command( budget_bytes ):
    """
    Build the systemctl command that bounds the fleet slice at the given memory budget.

    Requires:
        - budget_bytes is a positive number of bytes

    Ensures:
        - returns the argv list for systemctl --user set-property on lupin-personas.slice
        - sets MemoryMax to budget_bytes and MemorySwapMax to zero
        - names only units owned by the kernel

    Raises:
        - nothing
    """
    return [ "systemctl", "--user", "set-property", "lupin-personas.slice", f"MemoryMax={budget_bytes}", "MemorySwapMax=0" ]


OOMD_ACTIVE_COMMAND   = [ "systemctl", "is-active", "systemd-oomd" ]
OOMD_PRESSURE_COMMAND = [ "systemctl", "--user", "show", "lupin-kernel", "-p", "ManagedOOMMemoryPressure", "--value" ]
OOMD_STOPPED_WORDS    = ( "inactive", "failed", "activating", "deactivating", "reloading", "maintenance", "refreshing" )


def build_oomd_reading( active_answer, pressure_answer ):
    """
    Build `host.oomd` from the two answers of `systemctl` read at the start.

    Requires:
        - each answer is None when the command could not be run, else ( exit code, standard output )

    Ensures:
        - returns `{ active, user_service_pressure }`
        - `active` is True when `systemctl is-active systemd-oomd` printed `active`, False when it printed another of its
          state words, and None when it could not be read
        - `user_service_pressure` is the kernel unit's `ManagedOOMMemoryPressure` as printed (`kill`, `auto`), None when the
          command failed or printed nothing; an answer that cannot be read is null, never a guess

    Raises:
        - nothing
    """
    active = None
    if active_answer is not None:
        word = active_answer[ 1 ].strip()
        if word == "active":             active = True
        elif word in OOMD_STOPPED_WORDS: active = False
    pressure = None
    if pressure_answer is not None and pressure_answer[ 0 ] == 0 and pressure_answer[ 1 ].strip():
        pressure = pressure_answer[ 1 ].strip()
    return { "active": active, "user_service_pressure": pressure }


def decide_uncapped_disposition( host_class, reason ):
    """
    Decide whether to refuse or start uncapped when no scope can be made.

    Requires:
        - host_class is a host class name; reason says why no scope could be made

    Ensures:
        - returns "refuse" when the host class requires every safeguard (production), else "start_uncapped"

    Raises:
        - ConfigurationError when host_class is not a valid host class
    """
    return "refuse" if requires_every_safeguard( host_class ) else "start_uncapped"


# ---------------------------------------------------------------- the kill (phase 3's sampler calls this)

def build_oom_killed_record( last_current_bytes, peak_bytes, cap_bytes, slice_bound, killer="cgroup" ):
    """
    Build the payload dict for a `session.oom_killed` event.

    Called by the persona host when the watch, the engine's end, or the sampler first reads a rise.

    Requires:
        - the three byte counts come from the persona's last sample
        - slice_bound is True when the slice was the constraint
        - killer is "cgroup" or "oomd"

    Ensures:
        - returns a dict with keys last_current_bytes, peak_bytes, cap_bytes, slice_bound, and killer

    Raises:
        - nothing
    """
    return { "last_current_bytes": last_current_bytes, "peak_bytes": peak_bytes, "cap_bytes": cap_bytes,
             "slice_bound": slice_bound, "killer": killer }


def report_oom_kill( persona, record_fields, *, hhmmss, write_block, post_card, write_persona_record, write_kernel_record, settings=None ):
    """
    Record an OOM kill, alert the manager, and post a card.

    Writes a durable `session.oom_killed` record, then alerts the manager and posts a card for Rick.

    Requires:
        - `persona` has `persona_id`, `manager_id`, `voice_persona`, and `role`.
        - `record_fields` is the output of `build_oom_killed_record`.
        - `settings` is the active lupin settings for `persona_name.get_name_of`, or None.
        - `write_persona_record(persona_id, kind, data)` writes to the persona's log for `session.oom_killed`.
        - `write_kernel_record(kind, data)` writes to the kernel's log for `advice.undelivered`.
        - `write_block` and `post_card` match the callables expected by `manager_advice.advise_manager`.

    Ensures:
        - Writes one `session.oom_killed` record, then sends one alert block to the manager when present and posts one card.
        - Returns whether a manager was notified.

    Raises:
        - nothing
    """
    write_persona_record( persona.persona_id, "session.oom_killed", record_fields )
    advice = build_kill_advice( get_name_of( persona, settings ) )
    return advise_manager( persona, advice.level, advice.word, advice.body, hhmmss=hhmmss,
                           write_block=write_block, post_card=post_card, write_record=write_kernel_record )
