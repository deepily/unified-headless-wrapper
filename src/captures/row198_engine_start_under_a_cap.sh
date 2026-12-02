#!/usr/bin/env bash
# row198_engine_start_under_a_cap.sh: how much memory the real `agy` needs to start, and what a
# 512 MB allocation beside it does, inside a scope capped as the kernel caps a persona.
# Row 198 of "Outstanding actions" (Capacity-6 on the test VM).
#
# Zero tokens: no message is sent to the engine, so it makes no model call. For each cap it starts
# `agy` in a transient scope of its own (`systemd-run --user --scope`, MemoryMax=<cap>,
# MemorySwapMax=0, the host capacity spec's Section 3, but outside `lupin-personas.slice`, which
# belongs to the kernel), waits, reads the scope's `memory.peak` and `memory.events`, then runs a
# 512 MB allocator inside the same scope, as a tool call's child would run, and reads them again.
# A last leg asks whether a test can put an allocator into a scope it did not start, as a test of the
# kernel would have to: a second process writes its own pid into the scope's `cgroup.procs`, once from
# this login session and once started through `systemd-run --user --scope`, then allocates.
# It kills only what it started. It writes one file under src/captures/out/ and nothing else.
#
# Not the kernel's launch line in two words: `--agent <role>` and `--model <model>` are left out
# (no agent file is written and the engine's default model is never called).
#
# Usage: src/captures/row198_engine_start_under_a_cap.sh [caps in MiB, default "64 128 192 256 384 512"]

set -u
HERE="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
CAPS="${1:-64 128 192 256 384 512}"
STAMP="$( TZ=America/New_York date +%Y%m%d )"
OUT="$HERE/out/row198-engine-start-under-a-cap-$( hostname -s )-$STAMP.txt"
WORK="$( mktemp -d )"
START_SECONDS=12
ALLOCATION_MIB=512

read_event() { awk -v key="$2" '$1 == key { print $2 }' "$1/memory.events" 2>/dev/null; }
mebibytes()  { awk '{ printf "%.0f", $1 / 1048576 }' "$1" 2>/dev/null; }

probe() {
  local cap="$1" unit="uhw-row198-probe-$1-$$" folder="$WORK/$1" group engine alive frames
  mkdir -p "$folder"
  # Inside the scope: the engine with its input held open and nothing written to it; then, once the
  # outer script has read the start, the allocator; then a pause so the scope outlives the reading.
  ( cd "$folder" && systemd-run --user --scope --quiet --collect -p MemoryAccounting=yes \
      -p "MemoryMax=$(( cap * 1048576 ))" -p MemorySwapMax=0 "--unit=$unit" -- sh -c '
        ( sleep 60 | agy --input-format stream-json --output-format stream-json --dangerously-skip-permissions \
                         --mode accept-edits --print-timeout 0 > engine.out 2> engine.err ) &
        sleep '"$START_SECONDS"'
        python3 -c "
block = bytearray( '"$ALLOCATION_MIB"' * 1048576 )
for offset in range( 0, len( block ), 4096 ): block[ offset ] = 1
print( \"allocated\" )" > allocator.out 2>&1
        echo $? > allocator.exit
        sleep 6' ) > "$folder/scope.err" 2>&1 &
  sleep "$(( START_SECONDS - 2 ))"
  group="/sys/fs/cgroup$( systemctl --user show "$unit.scope" -p ControlGroup --value 2>/dev/null )"
  engine="$( for pid in $( cat "$group/cgroup.procs" 2>/dev/null ); do [ "$( cat /proc/$pid/comm 2>/dev/null )" = agy ] && echo "$pid"; done | head -1 )"
  alive=no; [ -n "$engine" ] && kill -0 "$engine" 2>/dev/null && alive=yes
  frames="$( wc -l < "$folder/engine.out" 2>/dev/null || echo 0 )"
  printf '%-4s %-7s %-7s %-9s %-9s %-8s' "$cap" "$alive" "$frames" \
         "$( mebibytes "$group/memory.peak" )" "$( mebibytes "$group/memory.current" )" "$( read_event "$group" oom_kill )"
  sleep 9
  alive=no; [ -n "$engine" ] && kill -0 "$engine" 2>/dev/null && alive=yes
  printf ' | %-9s %-8s %-7s %s\n' "$( cat "$folder/allocator.exit" 2>/dev/null || echo none )" \
         "$( read_event "$group" oom_kill )" "$alive" "$( mebibytes "$group/memory.peak" )"
  systemctl --user stop "$unit.scope" > /dev/null 2>&1
  wait
}

ALLOCATOR='
import os, sys
try:
    with open( sys.argv[ 1 ] + "/cgroup.procs", "w" ) as procs: procs.write( str( os.getpid() ) )
    joined = "yes"
except OSError as refusal: joined = "no (" + refusal.strerror + ")"
sys.stderr.write( joined + "\n" )
block = bytearray( 512 * 1048576 )
for offset in range( 0, len( block ), 4096 ): block[ offset ] = 1
'

join_probe() {
  local way="$1" unit="uhw-row198-join-$1-$$" group code
  systemd-run --user --scope --quiet --collect -p MemoryAccounting=yes -p "MemoryMax=$(( 64 * 1048576 ))" -p MemorySwapMax=0 "--unit=$unit" -- sleep 15 &
  sleep 2
  group="/sys/fs/cgroup$( systemctl --user show "$unit.scope" -p ControlGroup --value 2>/dev/null )"
  if [ "$way" = login-session ]; then python3 -c "$ALLOCATOR" "$group" 2> "$WORK/joined.$way"
  else systemd-run --user --scope --quiet --collect "--unit=$unit-allocator" -- python3 -c "$ALLOCATOR" "$group" 2> "$WORK/joined.$way"; fi
  code=$?
  printf '%-22s %-26s %-10s %s\n' "$way" "$( head -1 "$WORK/joined.$way" )" "$code" "$( read_event "$group" oom_kill )"
  systemctl --user stop "$unit.scope" > /dev/null 2>&1
  wait
}

{
  echo "row198_engine_start_under_a_cap.sh on $( hostname -s ), $( TZ=America/New_York date '+%Y-%m-%d %H:%M' ) US Eastern"
  echo "agy $( agy --version 2>/dev/null | head -1 ); MemTotal $( awk '/MemTotal/ { printf "%.1f GiB", $2 / 1048576 }' /proc/meminfo ); SwapTotal $( awk '/SwapTotal/ { printf "%.1f GiB", $2 / 1048576 }' /proc/meminfo )"
  echo "each scope: MemoryMax=<cap>, MemorySwapMax=0; read $(( START_SECONDS - 2 )) s after the start, then after a ${ALLOCATION_MIB} MiB allocation inside the scope"
  echo
  echo "            after the start                      | after the allocation"
  echo "cap  engine  frames  peak      current   oom_kill | allocator oom_kill engine  peak"
  echo "MiB  alive   on out  MiB       MiB       count    | exit code count    alive   MiB"
  for cap in $CAPS; do probe "$cap"; done
  echo
  echo "allocator exit code: 0 = it got its ${ALLOCATION_MIB} MiB; 137 = killed (SIGKILL); none = it never ran"
  echo
  echo "a second process joining a 64 MiB scope it did not start, then allocating 512 MiB"
  echo "started from            joined                     exit code  oom_kill count"
  join_probe login-session 2> /dev/null
  join_probe user-manager-scope 2> /dev/null
  echo
  for cap in $CAPS; do
    [ -s "$WORK/$cap/engine.err" ] && { echo "--- $cap MiB: the engine's standard error, first lines"; head -3 "$WORK/$cap/engine.err" | cut -c1-200; }
  done
} | tee "$OUT"
rm -rf "$WORK"
echo "written: $OUT"
