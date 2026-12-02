"""The memory-kill test on a real engine (Capacity-6), as restated on 2026-12-02 (row 198) and again that day (row 206): the
pure parts of its shape.

No engine and no control group is touched here. The test on the test VM calls these to build the allocator's command,
to read the kernel's record of the kill, to decide whether the negative control applies on the host, and to check that a cap
leaves the engine room to start and the allocation no room to fit.
"""

MEBIBYTE = 1024 ** 2
CAP_BYTES = 384 * MEBIBYTE             # the test's cap on the persona's scope; the kernel's own settings are untouched
ALLOCATION_BYTES = 512 * MEBIBYTE      # what the allocator asks for, touching every page
ENGINE_START_PEAK_BYTES = 151 * MEBIBYTE   # the highest peak read at the start of `agy` 1.5.22 (test VM, 2026-12-02)
RECORD_WAIT_PASSES = 2                 # sampler passes the test waits for `session.oom_killed`

ALLOCATOR_SOURCE = """
import os, sys
with open( sys.argv[ 1 ] + "/cgroup.procs", "w" ) as procs: procs.write( str( os.getpid() ) )
block = bytearray( int( sys.argv[ 2 ] ) )
for offset in range( 0, len( block ), 4096 ): block[ offset ] = 1
"""


def build_allocator_command( unit, scope_path, allocation_bytes=ALLOCATION_BYTES ):
    """
    Requires:
        - scope_path is the persona's scope under /sys/fs/cgroup, as the registry row's `cgroup_path` gives it
    Ensures:
        - returns the command that starts the allocator through the user's service manager, so that it may join the scope;
          it sets no memory property of its own and names no slice
    Raises:
        - ValueError for a scope path that is not under /sys/fs/cgroup, or an allocation that is not positive
    """
    if not scope_path.startswith( "/sys/fs/cgroup/" ): raise ValueError( f"not a control group path: {scope_path!r}" )
    if allocation_bytes <= 0: raise ValueError( f"the allocation must be positive, not {allocation_bytes}" )
    return [ "systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={unit}", "--",
             "python3", "-c", ALLOCATOR_SOURCE, scope_path, str( allocation_bytes ) ]


def is_kill_proved( allocator_exit_code, kill_records ):
    """
    Requires:
        - kill_records are the data of the `session.oom_killed` records the kernel wrote for the persona after the allocator began
    Ensures:
        - True when the allocator was killed (137) and the kernel recorded a kill whose killer is the scope's own cap
        - the scope's count is not read by the test: the scope is gone with its last process, and the kernel writes that
          record only when it has itself read the count rise
    """
    return allocator_exit_code == 137 and any( record.get( "killer" ) == "cgroup" for record in kill_records )


def is_control_applicable( swap_total_bytes ):
    """Ensures: True on a host with swap. Without swap a process over its cap is killed with or without the swap bound."""
    return swap_total_bytes > 0


def describe_control_not_applicable( swap_total_bytes ):
    """Ensures: the sentence the test reports where the negative control does not apply."""
    assert not is_control_applicable( swap_total_bytes )
    return "the negative control is not applicable on this host: SwapTotal is 0, so a process over its cap is killed with or without the swap bound"


def find_cap_fault( cap_bytes, engine_start_peak_bytes=ENGINE_START_PEAK_BYTES, allocation_bytes=ALLOCATION_BYTES ):
    """
    Ensures:
        - returns None for a cap above the engine's start and below the allocation
        - otherwise the sentence that says which side fails
    """
    if cap_bytes <= engine_start_peak_bytes:
        return f"a cap of {cap_bytes // MEBIBYTE} MiB leaves the engine no room to start: its start alone peaks at {engine_start_peak_bytes // MEBIBYTE} MiB"
    if cap_bytes >= allocation_bytes:
        return f"a cap of {cap_bytes // MEBIBYTE} MiB lets the allocation of {allocation_bytes // MEBIBYTE} MiB fit"
    return None
