#!/usr/bin/env bash
# Row 287 of "Outstanding actions": the seven details the amendment on an engine whose row does not name its process
# set without a click (the kernel lifecycle spec's amendment of 2026-12-07, row 264).
# Zero tokens: no engine is started and no prompt is sent; `sleep` and a small Python process stand in for the engine.
#
# The two commands of the amendment, for a persona's memory scope:
#     systemctl --user kill --signal=KILL lupin-persona-<persona_id>.scope
#     systemctl --user stop lupin-persona-<persona_id>.scope
# This script asks the host what the details rest on:
#   A. the first command's exit status: a living scope; no scope; the account's service manager out of reach;
#      and run from inside a service of that manager, as the kernel under its unit runs it        (details 1 and 2)
#   B. a scope whose process the memory cap killed, launched as the kernel launches it (`--collect`): does it keep
#      the name, and what do the two commands return on it; the same without `--collect`           (details 1 and 2)
#   C. what the two commands cost on a name with no scope, which is what every launch pays          (details 3 and 6)
#   D. the numbers a start is bounded by: the service manager's start limit, the unit's own lines, the fleet's size
#      cap, the rows of this host's kernel registry                                                 (detail 3)
#   E. the build as it stands: how an identifier is minted, every caller of the session's launch, the wake locks,
#      the records the host writes to the kernel's log, and whether the amendment is built yet     (details 4, 6, 7)
#
# Its own slice and unit names (row287-probe-…); the kernel's slice, unit and socket are not touched. Removed at the end.
#   src/captures/row287_scope_details_facts.sh      # prints, and writes src/captures/out/row287-...txt; about 20 s
set -u
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
out="$here/out/row287-scope-details-facts-$(hostname)-$(TZ=America/New_York date +%Y%m%d).txt"
tag="row287-probe-$$"
slice="row287-probe.slice"
build="$repo/src/uhw_kernel"
mkdir -p "$here/out"

cleanup() {
  for unit in "$tag-a.scope" "$tag-a2.scope" "$tag-b.scope" "$tag-b2.scope" "$tag-svc.service"; do
    systemctl --user kill -s KILL "$unit" >/dev/null 2>&1; systemctl --user stop "$unit" >/dev/null 2>&1
    systemctl --user reset-failed "$unit" >/dev/null 2>&1
  done
  systemctl --user stop "$slice" >/dev/null 2>&1
}
trap cleanup EXIT

scope() { systemd-run --user --scope --quiet --collect --slice="$slice" --unit="$1" -- "${@:2}"; }
state() { systemctl --user show "$1" -p LoadState -p ActiveState -p Result 2>/dev/null | tr '\n' ' '; }

{
echo "Row 287: what the seven details rest on. $(hostname), $(TZ=America/New_York date '+%Y-%m-%d %H:%M %Z'), $(systemctl --version | head -1)"
echo "this repository at $(git -C "$repo" rev-parse --short HEAD); zero tokens"
echo

echo "A. the first command's exit status"
( scope "$tag-a" sleep 300 ) 2>/dev/null & disown; sleep 0.5
systemctl --user kill --signal=KILL "$tag-a.scope" >/dev/null 2>&1;            echo "   a living scope:                                   $?"
systemctl --user stop "$tag-a.scope" >/dev/null 2>&1;                          echo "   then the second command:                          $?"
systemctl --user kill --signal=KILL "$tag-none.scope" >/dev/null 2>&1;         echo "   a name with no scope:                             $?"
systemctl --user stop "$tag-none.scope" >/dev/null 2>&1;                       echo "   then the second command:                          $?"
said="$(env -u XDG_RUNTIME_DIR -u DBUS_SESSION_BUS_ADDRESS systemctl --user kill --signal=KILL "$tag-none.scope" 2>&1)"
echo "   the service manager out of reach (no runtime folder in the environment): $?; it said: $said"
( scope "$tag-a2" sleep 300 ) 2>/dev/null & disown; sleep 0.5
echo "   from inside a service of the same manager (as the kernel under its unit):"
systemd-run --user --wait --collect --quiet --pipe --unit="$tag-svc" -- sh -c "
  echo \"      XDG_RUNTIME_DIR set: \$( [ -n \"\${XDG_RUNTIME_DIR:-}\" ] && echo yes || echo no )\"
  systemctl --user kill --signal=KILL $tag-a2.scope >/dev/null 2>&1;   echo \"      a living scope:        \$?\"
  systemctl --user stop $tag-a2.scope >/dev/null 2>&1;                 echo \"      then the second:       \$?\"
  systemctl --user kill --signal=KILL $tag-none.scope >/dev/null 2>&1; echo \"      a name with no scope:  \$?\"" 2>&1
echo

echo "B. a scope whose process the memory cap killed"
hog='x = bytearray( b"\1" ) * ( 300 << 20 )
import time; time.sleep( 30 )'
status="$( ( systemd-run --user --scope --quiet --collect -p MemoryAccounting=yes -p MemoryMax=30M -p MemorySwapMax=0 --slice="$slice" --unit="$tag-b" -- python3 -c "$hog" >/dev/null 2>&1; echo $? ) 2>/dev/null )"
echo "   launched as the kernel launches (--collect), cap 30M, the process fills 300M: the launch's exit status $status (137 is the kill signal)"
sleep 0.5
echo "   the scope afterwards: $(state "$tag-b.scope")"
systemctl --user kill --signal=KILL "$tag-b.scope" >/dev/null 2>&1;            echo "   the first command on it:  $?"
systemctl --user stop "$tag-b.scope" >/dev/null 2>&1;                          echo "   the second command on it: $?"
scope "$tag-b" true >/dev/null 2>&1;                                           echo "   a launch under the same name: exit status $?"
status="$( ( systemd-run --user --scope --quiet -p MemoryAccounting=yes -p MemoryMax=30M -p MemorySwapMax=0 --slice="$slice" --unit="$tag-b2" -- python3 -c "$hog" >/dev/null 2>&1; echo $? ) 2>/dev/null )"
sleep 0.5
echo "   the same without --collect; the scope afterwards: $(state "$tag-b2.scope")"
systemctl --user kill --signal=KILL "$tag-b2.scope" >/dev/null 2>&1;           echo "   the first command on it:  $?"
systemctl --user stop "$tag-b2.scope" >/dev/null 2>&1;                         echo "   the second command on it: $?"
said="$(systemd-run --user --scope --quiet --slice="$slice" --unit="$tag-b2" -- true 2>&1)"
echo "   a launch under the same name: exit status $?; it said: $said"
echo

echo "C. the cost of the two commands on a name with no scope, 20 times"
python3 - "$tag" <<'EOF'
import subprocess, sys, time
name, spans = f"{sys.argv[ 1 ]}-none.scope", []
for _ in range( 20 ):
    begun = time.monotonic()
    subprocess.run( [ "systemctl", "--user", "kill", "--signal=KILL", name ], capture_output=True )
    subprocess.run( [ "systemctl", "--user", "stop", name ], capture_output=True )
    spans.append( time.monotonic() - begun )
print( f"   both commands: mean {sum( spans ) / len( spans ):.3f} s, slowest {max( spans ):.3f} s" )
EOF
echo

echo "D. the numbers a start is bounded by"
echo "   the account's service manager: $(systemctl --user show -p DefaultTimeoutStartUSec)"
echo "   the unit's template, its lines on time and restarts:"
grep -n '^Type=\|^Timeout\|^Restart\|^StartLimit' "$build/lupin-kernel.service" | sed 's/^/      /'
echo "   lupin's settings:"
grep -n '^kernel fleet size cap' /mnt/lupin-data/lupin/src/conf/lupin-app.ini | sed 's/^/      /'
python3 - <<'EOF'
import collections, json, pathlib
path = pathlib.Path.home() / ".lupin" / "kernel" / "registry.json"
if not path.is_file(): print( f"   {path}: none on this host" )
else:
    document = json.loads( path.read_text() )
    rows     = document.get( "rows", document.get( "personas", document ) )
    rows     = list( rows.values() ) if isinstance( rows, dict ) else rows
    states   = collections.Counter( row.get( "state" ) for row in rows if isinstance( row, dict ) )
    print( f"   {path}: {sum( states.values() )} rows, by state {dict( sorted( states.items(), key=lambda item: str( item[ 0 ] ) ) )}" )
EOF
echo "   worst case added to a start, every command running its 5 seconds: 14 rows x 2 x 5 s = 140 s; 18 rows = 180 s"
echo

echo "E. the build as it stands (src/uhw_kernel at this repository's commit)"
echo "   an identifier is minted:"
grep -n 'secrets.token_hex\|candidate not in self.rows' "$build/registry.py" | sed 's/^/      registry.py:/'
python3 -c 'print( f"      two given rows of two kernels collide with chance 1 in {16 ** 8:,}" )'
echo "   every caller of the session's launch, and where the engine's command is run:"
grep -n 'await self\.launch(\|create_subprocess_exec( \*command' "$build/session.py" | cut -c1-110 | sed 's/^/      session.py:/'
echo "   who calls those callers:"
grep -n 'await self\.start_for_queue()\|await self\.respawn()\|await session\.start()' "$build/session.py" "$build/persona_host.py" | sed "s|$build/||" | cut -c1-110 | sed 's/^/      /'
echo "   the wake locks taken in the persona host:"
grep -n 'async with self.get_wake_lock\|    async def provision\|    async def deliver(\|    async def begin_respin' "$build/persona_host.py" | cut -c1-120 | sed 's/^/      persona_host.py:/'
echo "   the kinds the persona host writes to the kernel's log, with their count of places:"
grep -o 'write_kernel_record( "[a-z_.]*"' "$build"/*.py | awk -F'"' '{ print $2 }' | sort | uniq -c | sed 's/^/      /'
echo "   kinds of the writer's closed list, by first word:"
python3 - "$build/session_log.py" <<'EOF'
import collections, re, sys
kinds = set( re.findall( r'"([a-z_]+\.[a-z_.]+)"', open( sys.argv[ 1 ] ).read() ) )
words = collections.Counter( kind.split( "." )[ 0 ] for kind in kinds )
print( "      " + ", ".join( f"{word} {count}" for word, count in sorted( words.items() ) ) )
EOF
echo "   the amendment in the build (files naming scope_ended or free_scope): $(grep -rl 'scope_ended\|free_scope' "$build" --include='*.py' | wc -l)"
trees="$(git -C /mnt/lupin-data/unified-headless-wrapper-builder worktree list 2>/dev/null | awk '/row288/ { print $1 }')"
[ -n "$trees" ] || echo "   the builder's clone lists no tree named for row 288"
for tree in $trees; do
  echo "   the builder's tree for it, $tree, at $(git -C "$tree" rev-parse --short HEAD 2>/dev/null):"
  grep -rn 'free_scope_before_launch(\|end_scopes_at_start(\|COMMAND_SECONDS *=' "$tree/src/uhw_kernel" --include='*.py' | grep -v 'def \|^\s*#' | sed "s|$tree/src/uhw_kernel/||" | cut -c1-150 | sed 's/^/      /'
done
} 2>&1 | tee "$out"
echo
echo "written: $out"
