"""
capacity.py: host capacity (D60): the fourth admission check, the per-persona memory lines, host pressure, and the cgroup
reader. Pure except `CgroupReader`, whose file reads are injectable. Standard library only.

Reference code of the host capacity spec, Section 10, brought under the amendments that follow it:
  - `EngineMemory` is the tables module's (`heap_mib` is `heap_mebibytes`), and `build_launch_environment` of
    `launch_environment.py` replaces `engine_environment` (2026-11-23, row 61)
  - `HostConfig` holds no default for any setting: each is required and bounded (2026-11-24, row 142), and `host_class`
    is one of development, test, production
  - `decide_uncapped_disposition` asks `requires_every_safeguard` and never compares the class word itself (2026-11-28,
    row 145; the host-capacity spec's `uncapped_disposition` is brought under it as it is copied, row 109)
The names are brought under the naming rule; every old name beside its new one is in `BUILD.md`.
"""

from dataclasses import dataclass, field

from uhw_kernel.config.kernel_settings import requires_every_safeguard
from uhw_kernel.manager_advice import advise_manager, build_kill_advice
from uhw_kernel.memory_kill_watch import read_oom_kill_count
from uhw_kernel.persona_name import get_name_of

GIBIBYTE = 1024 ** 3
PRESSURE_STALL_LIMIT = 25      # `some avg60` of the pressure-stall file, in percent: the spec's fixed number, not a setting


def format_gibibytes( byte_count ):
    """
    Requires:
        - byte_count is a number of bytes

    Ensures:
        - returns the count in gibibytes with one decimal, as "8.0"
    """
    return f"{byte_count / GIBIBYTE:.1f}"


# ---------------------------------------------------------------- configuration

@dataclass( frozen=True )
class HostConfig:
    """Every field but `total_bytes` is a required kernel setting; the code holds no default for any of them."""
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
        """Ensures: the memory budget, the total less the larger of the floor and the reserve ratio of the total."""
        reserve = max( self.host_reserve_floor_bytes, int( self.total_bytes * self.host_reserve_ratio ) )
        return max( 0, self.total_bytes - reserve )


# ---------------------------------------------------------------- admission (check 4)

def get_running_rows( rows ):
    """
    Requires:
        - each row has a `state`

    Ensures:
        - returns the rows whose state is neither closed nor hibernated (provisioning rows count)
    """
    return [ row for row in rows if row.state not in ( "closed", "hibernated" ) ]


def sum_committed_bytes( rows, table ):
    """
    Requires:
        - table maps each row's engine to an EngineMemory

    Ensures:
        - returns the reserve bytes of every running row, summed
    """
    return sum( table[ row.engine ].reserve_bytes for row in get_running_rows( rows ) )


def count_fitting( engine, rows, host, table ):
    """
    Requires:
        - table has a row for the engine

    Ensures:
        - returns how many more of the engine fit in the budget at its reserve
    """
    reserve = table[ engine ].reserve_bytes
    return max( 0, ( host.budget_bytes - sum_committed_bytes( rows, table ) ) // reserve )


def check_capacity( requested, engine, rows, host, table ):
    """
    The fourth admission check: None admits, a string refuses (verbatim to the caller). A wake is the same check with
    requested 1.

    Requires:
        - requested is a positive whole number, table has a row for the engine

    Ensures:
        - returns None when the batch fits, else the sentence naming budget, committed, running, fit and requested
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
    """One per persona. Mirrors D57's lines: once per upward crossing, re-armed below notice."""
    notice_seen : bool = False
    respin_seen : bool = False
    respins_at  : list = field( default_factory=list )   # epoch seconds of memory re-spins

    def rearm( self ):
        """Ensures: both lines may be crossed again (a respawn, or a ratio below the notice line)."""
        self.notice_seen = self.respin_seen = False

    def evaluate( self, current_bytes, cap_bytes, host, now, action_preference="respin" ):
        """
        Requires:
            - cap_bytes is positive, host has the two ratios and the window

        Ensures:
            - returns ( line, action ) for a crossing, or ( None, None )
            - the third memory re-spin inside the window is `advise`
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
    Ensures:
        - returns the roster's memory status: uncapped, unknown, respin, notice or ok
    """
    if not capped:        return "uncapped"
    if cap_bytes is None: return "unknown"
    ratio = current_bytes / cap_bytes
    return "respin" if ratio >= host.respin_ratio else "notice" if ratio >= host.notice_ratio else "ok"


# ---------------------------------------------------------------- host pressure

@dataclass
class HostPressure:
    under_pressure : bool = False

    def evaluate( self, slice_current_bytes, pressure_stall_average_60, host ):
        """
        Requires:
            - pressure_stall_average_60 is the slice's `some avg60`, in percent

        Ensures:
            - returns True on an upward crossing (write host.pressure), False otherwise; hysteresis at the rearm ratio
        """
        ratio = slice_current_bytes / host.budget_bytes if host.budget_bytes else 1.0
        if not self.under_pressure and ( ratio >= host.host_pressure_ratio or pressure_stall_average_60 >= PRESSURE_STALL_LIMIT ):
            self.under_pressure = True
            return True
        if self.under_pressure and ratio < host.host_pressure_rearm and pressure_stall_average_60 < PRESSURE_STALL_LIMIT:
            self.under_pressure = False
        return False

    def get_idle_hibernate_minutes( self, host ):
        """Ensures: returns the idle limit in force: the shorter one while under pressure."""
        return host.idle_hibernate_minutes_under_pressure if self.under_pressure else host.idle_hibernate_minutes


# ---------------------------------------------------------------- the cgroup reader

class CgroupReader:
    """Reads one persona scope. `read` is injectable: path -> text or None (any OSError -> None)."""

    def __init__( self, scope_path, read=None ):
        """
        Requires:
            - scope_path is the persona's scope folder; read is None or a function path -> text or None
        """
        self.path = scope_path
        self.read = read or self._read_file
        self.peak = 0

    @staticmethod
    def _read_file( path ):
        """Ensures: returns the file's text, or None for any OSError."""
        try:
            with open( path ) as handle: return handle.read()
        except OSError:
            return None

    @staticmethod
    def _find_stat_value( text, key ):
        """Ensures: returns the whole number after the key in a stat file's text, or None."""
        for line in ( text or "" ).splitlines():
            name, _, value = line.partition( " " )
            if name == key: return int( value )
        return None

    def sample( self ):
        """
        One sample: ( current, anon, peak, oom_kill_count ); the peak is kept here where the kernel lacks memory.peak.

        Ensures:
            - returns None when the scope has vanished mid-pass: skipped, never reported at zero
            - the kill count is the scope's `oom_kill` as read, or None when `memory.events` could not be read; the kills already
              told are counted by the launch's `memory_kill_watch.KillCount`, not here (row 206)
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
    The per-persona scope (D60 part 7). No MemoryHigh: deliberate.

    Ensures:
        - returns the systemd-run command that wraps the engine's own arguments
    """
    return [ "systemd-run", "--user", "--scope", "--quiet", "--collect",
             "-p", "MemoryAccounting=yes", "-p", f"MemoryMax={cap_bytes}", "-p", "MemorySwapMax=0",
             "--slice=lupin-personas.slice", f"--unit=lupin-persona-{persona_id}", "--" ] + list( engine_arguments )


def build_slice_command( budget_bytes ):
    """Ensures: returns the command that bounds the fleet's slice at the budget; it names no unit the kernel does not own."""
    return [ "systemctl", "--user", "set-property", "lupin-personas.slice", f"MemoryMax={budget_bytes}", "MemorySwapMax=0" ]


def decide_uncapped_disposition( host_class, reason ):
    """
    A host where no scope can be made (D60 part 8).

    Ensures:
        - returns "refuse" where the host class requires every safeguard (production), else "start_uncapped"

    Raises:
        - ConfigurationError for a word that is no host class
    """
    return "refuse" if requires_every_safeguard( host_class ) else "start_uncapped"


# ---------------------------------------------------------------- the kill (phase 3's sampler calls this)

def build_oom_killed_record( last_current_bytes, peak_bytes, cap_bytes, slice_bound, killer="cgroup" ):
    """
    The fields of `session.oom_killed` (log spec catalogue; host capacity spec, Section 8). The persona host calls this
    when any of the three readers of row 206 (the watch, the engine's end, the sampler) is the first to read a rise.

    Requires:
        - the three byte counts are those of the persona's last sample; slice_bound is True when the slice, not the
          scope, was the constraint; killer is "cgroup" or "oomd"

    Ensures:
        - returns { last_current_bytes, peak_bytes, cap_bytes, slice_bound, killer }
    """
    return { "last_current_bytes": last_current_bytes, "peak_bytes": peak_bytes, "cap_bytes": cap_bytes,
             "slice_bound": slice_bound, "killer": killer }


def report_oom_kill( persona, record_fields, *, hhmmss, write_block, post_card, write_persona_record, write_kernel_record, settings=None ):
    """
    One kill, told once: the durable `session.oom_killed` record, then the manager's alert block and Rick's card (host
    capacity spec, amendment of 2026-11-21, row 107). Phase 3's sampler calls this.

    Requires:
        - persona has `persona_id`, `manager_id`, `voice_persona` and `role`; record_fields is `build_oom_killed_record`'s answer
        - settings are lupin's settings in force, from which the persona's name is computed (`persona_name.get_name_of`), or None
        - write_persona_record( persona_id, kind, data ) writes to the persona's own log, where `session.oom_killed` belongs;
          write_kernel_record( kind, data ) writes to the kernel's log, where `advice.undelivered` belongs (seam A4)
        - write_block and post_card are those `manager_advice.advise_manager` takes

    Ensures:
        - one record, then one block to the manager when there is one (asking for its wake: it is an alert) and one card
        - returns whether a manager was told
    """
    write_persona_record( persona.persona_id, "session.oom_killed", record_fields )
    advice = build_kill_advice( get_name_of( persona, settings ) )
    return advise_manager( persona, advice.level, advice.word, advice.body, hhmmss=hhmmss,
                           write_block=write_block, post_card=post_card, write_record=write_kernel_record )
