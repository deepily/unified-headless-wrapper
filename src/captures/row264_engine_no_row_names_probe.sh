#!/usr/bin/env bash
# Row 264 of "Outstanding actions": what finds an engine that no registry row names.
# Zero tokens: no prompt is sent to any engine; parts A to E use `sleep` as the engine.
#
# The kernel starts an engine as   systemd-run --user --scope --collect --slice=lupin-personas.slice
#                                  --unit=lupin-persona-<persona_id> -- <engine ...>      (capacity.py, build_scope_command)
# and writes the row's process only after the launch is decided. This script asks the host:
#   A. a kernel that is a systemd service is killed (SIGKILL) while its engine is in a scope: does the engine live?
#   B. can the next start find that engine by the scope's name alone, and read its process and its persona?
#   C. what does a second launch under the same unit name do while the first scope lives?
#   D. what ends the scope, and how fast?
#   E. the same kill where no scope is made (an uncapped start): inside a service, and outside one
#   F. each real engine, started as the kernel starts it with no message sent, when all three pipes close: does it end?
#
# Its own slice and unit names (row264-probe-…); the kernel's slice, unit and socket are not touched. Removed at the end.
#   src/captures/row264_engine_no_row_names_probe.sh           # prints, and writes src/captures/out/row264-...txt
#   src/captures/row264_engine_no_row_names_probe.sh --no-engines   # parts A to E only
set -u
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/out/row264-engine-no-row-names-$(hostname)-$(TZ=America/New_York date +%Y%m%d).txt"
tag="row264-probe-$$"
slice="row264-probe.slice"
work="$(mktemp -d)"
engines=yes; [ "${1:-}" = "--no-engines" ] && engines=no
mkdir -p "$here/out"

cleanup() {
  for unit in "$tag-kernel-a.service" "$tag-kernel-e.service" "$tag-persona-a.scope" "$tag-persona-c.scope"; do
    systemctl --user kill -s KILL "$unit" >/dev/null 2>&1; systemctl --user stop "$unit" >/dev/null 2>&1
    systemctl --user reset-failed "$unit" >/dev/null 2>&1
  done
  [ -f "$work/pids" ] && for pid in $(cat "$work/pids"); do kill -9 "$pid" 2>/dev/null; done
  rm -rf "$work"
}
trap cleanup EXIT

# The stand-in kernel: starts one engine with three pipes in a new session, as session.py's launch does, then waits to be killed.
cat > "$work/kernel.py" <<'EOF'
import os, subprocess, sys, time
mode, tag, slice_name, work = sys.argv[ 1:5 ]
engine      = [ "sleep", "600" ]
command     = [ "systemd-run", "--user", "--scope", "--quiet", "--collect", "-p", "MemoryAccounting=yes", "-p", "MemoryMax=268435456",
                "-p", "MemorySwapMax=0", f"--slice={slice_name}", f"--unit={tag}-persona-a", "--" ] + engine if mode == "scope" else engine
environment = { **os.environ, "LUPIN_PERSONA_ID": f"{tag}-persona-a" }
process     = subprocess.Popen( command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, env=environment )
with open( os.path.join( work, f"engine-{mode}.pid" ), "w" ) as handle: handle.write( str( process.pid ) )
time.sleep( 600 )
EOF

say()      { echo "$*" | tee -a "$out"; }
is_alive() { [ -d "/proc/$1" ] && [ "$(awk '{print $3}' "/proc/$1/stat" 2>/dev/null)" != "Z" ]; }
wait_for() { for _ in $(seq 1 50); do [ -s "$1" ] && return 0; sleep 0.1; done; return 1; }

: > "$out"
say "row 264 probe · $(hostname) · $(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z') · $(systemctl --version | head -1)"
say "kernel unit's kill settings (the build's unit names neither): KillMode default = control-group"
say ""

say "A. the kernel a service, the engine in a scope; the kernel's main process is sent SIGKILL"
systemd-run --user --quiet --unit="$tag-kernel-a" -- python3 "$work/kernel.py" scope "$tag" "$slice" "$work"
wait_for "$work/engine-scope.pid"; pid_a="$(cat "$work/engine-scope.pid")"; echo "$pid_a" >> "$work/pids"; sleep 1
say "   before the kill: engine process $pid_a is $(readlink "/proc/$pid_a/exe"); its cgroup: $(grep '^0::' "/proc/$pid_a/cgroup")"
systemctl --user kill -s KILL --kill-who=main "$tag-kernel-a.service"; sleep 3
say "   3 s after the kill: kernel unit is $(systemctl --user is-active "$tag-kernel-a.service"); scope is $(systemctl --user is-active "$tag-persona-a.scope"); engine process alive: $(is_alive "$pid_a" && echo yes || echo no)"
say ""

say "B. found by name alone, with no row"
say "   systemctl --user list-units --type=scope --state=active --no-legend --plain '$tag-persona-*.scope':"
systemctl --user list-units --type=scope --state=active --no-legend --plain "$tag-persona-*.scope" | awk '{print "      " $1, $2, $3, $4}' | tee -a "$out"
group="$(systemctl --user show -p ControlGroup --value "$tag-persona-a.scope")"
say "   its control group: $group"
say "   processes in it (cgroup.procs): $(tr '\n' ' ' < "/sys/fs/cgroup$group/cgroup.procs")"
say "   LUPIN_PERSONA_ID in that process's environment: $(tr '\0' '\n' < "/proc/$pid_a/environ" | grep '^LUPIN_PERSONA_ID=' || echo 'not readable')"
say "   the same by the file tree, no systemctl: $(ls -d /sys/fs/cgroup"$(dirname "$group")"/"$tag"-persona-*.scope 2>/dev/null | xargs -n1 basename | tr '\n' ' ')"
say ""

say "C. a second launch under the same unit name while the first scope lives"
systemd-run --user --scope --quiet --collect --slice="$slice" --unit="$tag-persona-a" -- sleep 5 > "$work/second.txt" 2>&1; code=$?
say "   exit status $code; it said: $(tr '\n' ' ' < "$work/second.txt")"
say ""

say "D. what ends the scope"
start=$(date +%s.%N); systemctl --user stop "$tag-persona-a.scope"; code=$?; end=$(date +%s.%N)
say "   systemctl --user stop: exit status $code after $(echo "$end - $start" | bc | cut -c1-5) s; engine process alive: $(is_alive "$pid_a" && echo yes || echo no); scope now: $(systemctl --user is-active "$tag-persona-a.scope")"
systemd-run --user --scope --quiet --collect --slice="$slice" --unit="$tag-persona-c" -- sh -c 'trap "" TERM; sleep 600' >/dev/null 2>&1 &
disown
sleep 1; pid_c="$(cat "/sys/fs/cgroup$(systemctl --user show -p ControlGroup --value "$tag-persona-c.scope")/cgroup.procs" | head -1)"; echo "$pid_c" >> "$work/pids"
start=$(date +%s.%N); systemctl --user kill -s KILL "$tag-persona-c.scope"; code=$?; systemctl --user stop "$tag-persona-c.scope"; code_stop=$?; end=$(date +%s.%N)
reuse="$(systemd-run --user --scope --quiet --collect --slice="$slice" --unit="$tag-persona-c" -- true >/dev/null 2>&1 && echo yes || echo no)"
say "   an engine that ignores SIGTERM, 'kill -s KILL' then 'stop': exit statuses $code and $code_stop, both done in $(echo "$end - $start" | bc | cut -c1-5) s; engine alive: $(is_alive "$pid_c" && echo yes || echo no); the name usable at once: $reuse"
say "   the same two commands on a name with no scope: exit statuses $(systemctl --user kill -s KILL "$tag-persona-none.scope" >/dev/null 2>&1; echo $?) and $(systemctl --user stop "$tag-persona-none.scope" >/dev/null 2>&1; echo $?)"
say "   a scope's stop waits this long on SIGTERM before SIGKILL (TimeoutStopUSec default): $(systemctl --user show -p DefaultTimeoutStopUSec --value)"
say "   the same unit name can be used again once the scope is gone: $(systemd-run --user --scope --quiet --collect --slice="$slice" --unit="$tag-persona-a" -- true >/dev/null 2>&1 && echo yes || echo no)"
say ""

say "E. no scope (an uncapped start)"
systemd-run --user --quiet --unit="$tag-kernel-e" -- python3 "$work/kernel.py" plain "$tag" "$slice" "$work"
wait_for "$work/engine-plain.pid"; pid_e="$(cat "$work/engine-plain.pid")"; echo "$pid_e" >> "$work/pids"; sleep 1
systemctl --user kill -s KILL --kill-who=main "$tag-kernel-e.service"; sleep 3
say "   the kernel a service: 3 s after the kill, engine process alive: $(is_alive "$pid_e" && echo yes || echo no)   (the unit's control group is ended with its main process)"
rm -f "$work/engine-plain.pid"
setsid python3 "$work/kernel.py" plain "$tag" "$slice" "$work" > /dev/null 2>&1 &
kernel_pid=$!; disown; wait_for "$work/engine-plain.pid"; pid_f="$(cat "$work/engine-plain.pid")"; echo "$pid_f" >> "$work/pids"; sleep 1
kill -9 "$kernel_pid"; sleep 3
say "   the kernel run by hand, no service: 3 s after the kill, engine process alive: $(is_alive "$pid_f" && echo yes || echo no)"
found="$(for entry in /proc/[0-9]*; do tr '\0' '\n' < "$entry/environ" 2>/dev/null | grep -q "^LUPIN_PERSONA_ID=$tag-persona-a$" && basename "$entry"; done 2>/dev/null | tr '\n' ' ')"
say "   found with no scope, by LUPIN_PERSONA_ID in /proc/*/environ: process(es) $found (the engine is $pid_f)"
kill -9 "$pid_f" 2>/dev/null
say ""

say "F. a real engine, started with the kernel's stream arguments and sent nothing, when its three pipes close"
if [ "$engines" = no ]; then say "   not run (--no-engines)"; else
cat > "$work/engine.py" <<'EOF'
import os, subprocess, sys, time
name, work = sys.argv[ 1:3 ]
commands = { "claude": [ "claude", "-p", "--verbose", "--input-format", "stream-json", "--output-format", "stream-json" ],
             "agy":    [ "agy", "--input-format", "stream-json", "--output-format", "stream-json", "--print-timeout", "0" ] }
process = subprocess.Popen( commands[ name ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, cwd=work )
time.sleep( 8 )                                     # the engine is up and waiting for its first message
if process.poll() is not None:
    print( f"ended by itself before the pipes closed, exit status {process.returncode}: {process.stderr.read().decode( errors='replace' )[ :300 ]!r}" ); sys.exit()
began = time.monotonic()
for pipe in ( process.stdin, process.stdout, process.stderr ): pipe.close()      # what a killed kernel does to them
try:
    process.wait( timeout=45 )
    print( f"ended {time.monotonic() - began:.1f} s after the pipes closed, exit status {process.returncode}" )
except subprocess.TimeoutExpired:
    print( "still alive 45 s after the pipes closed" )
    os.killpg( process.pid, 9 )
EOF
  for name in claude agy; do
    if command -v "$name" >/dev/null; then mkdir -p "$work/cwd-$name"; say "   $name: $(python3 "$work/engine.py" "$name" "$work/cwd-$name" 2>&1 | tr '\n' ' ')"
    else say "   $name: not on this host's path"; fi
  done
fi
say ""
say "written: $out"
