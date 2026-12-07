"""
Pure helpers for the memory-kill test on a real engine.

No engine and no control group is touched here. The VM test uses these helpers to build the allocator command and check the kernel's kill records. They also decide whether the negative control applies on the host. Another helper checks that a cap leaves the engine room to start and leaves the allocation no room to fit.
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
    Build the systemd-run command that launches the memory allocator in a user scope.

    Requires:
        - `scope_path` is the persona's scope under `/sys/fs/cgroup`, matching the registry `cgroup_path`.
        - `allocation_bytes` is positive.

    Ensures:
        - Returns the command that starts the allocator through the user's service manager to join the scope.
        - The command sets no memory property of its own and names no slice.

    Raises:
        - ValueError when `scope_path` is not under `/sys/fs/cgroup/`.
        - ValueError when `allocation_bytes` is not positive.
    """
    if not scope_path.startswith( "/sys/fs/cgroup/" ): raise ValueError( f"not a control group path: {scope_path!r}" )
    if allocation_bytes <= 0: raise ValueError( f"the allocation must be positive, not {allocation_bytes}" )
    return [ "systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit={unit}", "--",
             "python3", "-c", ALLOCATOR_SOURCE, scope_path, str( allocation_bytes ) ]


def is_kill_proved( allocator_exit_code, kill_records ):
    """
    Check whether the allocator exit code and kill records prove a cgroup memory kill.

    The test does not read the scope count because the scope disappears with its last process. The kernel writes a cgroup kill record only after observing that count rise.

    Requires:
        - kill_records holds the data of session.oom_killed records written for the persona after the allocator started.

    Ensures:
        - Returns True when allocator_exit_code is 137 and a kill record has killer equal to "cgroup".

    Raises:
        - nothing
    """
    return allocator_exit_code == 137 and any( record.get( "killer" ) == "cgroup" for record in kill_records )


def is_control_applicable( swap_total_bytes ):
    """
    Return whether the control case applies on this host.

    Without swap, a process over its cap is killed with or without the swap bound.

    Ensures:
        - Returns True when swap_total_bytes is greater than zero.

    Raises:
        - nothing
    """
    return swap_total_bytes > 0


def describe_control_not_applicable( swap_total_bytes ):
    """Ensures: the sentence the test reports where the negative control does not apply."""
    assert not is_control_applicable( swap_total_bytes )
    return "the negative control is not applicable on this host: SwapTotal is 0, so a process over its cap is killed with or without the swap bound"


def find_cap_fault( cap_bytes, engine_start_peak_bytes=ENGINE_START_PEAK_BYTES, allocation_bytes=ALLOCATION_BYTES ):
    """
    Return a fault message if a memory cap is outside the valid test range.

    Ensures:
        - returns None when cap_bytes is above engine_start_peak_bytes and below allocation_bytes
        - otherwise returns a message explaining which bound failed

    Raises:
        - nothing
    """
    if cap_bytes <= engine_start_peak_bytes:
        return f"a cap of {cap_bytes // MEBIBYTE} MiB leaves the engine no room to start: its start alone peaks at {engine_start_peak_bytes // MEBIBYTE} MiB"
    if cap_bytes >= allocation_bytes:
        return f"a cap of {cap_bytes // MEBIBYTE} MiB lets the allocation of {allocation_bytes // MEBIBYTE} MiB fit"
    return None
