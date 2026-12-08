#!/usr/bin/env bash
# Rows 282 and 291 of "Outstanding actions": the builder's last seven questions of the Kernel-7 stage.
# Zero tokens: no engine is started, no prompt is sent, no kernel is started or stopped.
#
# This script asks the host what the answers on the test's clone of lupin's checkout rest on (row 282, questions 1 to 3):
#   A. who owns the deployed tree's objects, and what the three ways of cloning it cost here:
#      `git clone --local` (the ruling's words), `--local --shared` (as built), `--no-hardlinks`    (question 1)
#   B. what a shared clone holds of its own, and whether anything on this host prunes the deployed tree's objects (question 1)
#   C. what the unchanged-checkout assertion reads today: lupin's status lines and worktrees, and when its settings
#      file was last written                                                                     (question 3)
#   D. the account's kernel home, which the plain-process `kernel` fixture still uses: its rows by state, and where
#      the rows not closed keep their trees                                                      (question 3)
#
# Everything is written under one temporary folder, removed at the end. Lupin's checkout is read, never written:
# `git status` runs with `--no-optional-locks`, so its index is not refreshed.
#   src/captures/row282_test_clone_facts.sh           # prints, and writes src/captures/out/row282-...txt; about 5 s
#   src/captures/row282_test_clone_facts.sh --full    # also the clone that copies every object: about 3.5 GB and half a minute
set -u
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/out/row282-test-clone-facts-$(hostname)-$(TZ=America/New_York date +%Y%m%d).txt"
lupin="${LUPIN_CHECKOUT:-/mnt/lupin-data/lupin}"
work="$(mktemp -d /tmp/row282-probe-XXXXXX)"
mkdir -p "$here/out"
trap 'rm -rf "$work"' EXIT
# `git clone` opens the source's `.git`, which this account does not own, and git 2.34 reads `safe.directory` only from a
# global or system file: so a global file of the probe's own, as the build's `write_clone_git_configuration` writes one.
export GIT_CONFIG_GLOBAL="$work/gitconfig"
git config --global --add safe.directory "$lupin"
git config --global --add safe.directory "$lupin/.git"

clone_once() {   # clone_once <label> <flags...>: exit status, seconds, size on disk, first line of the error
  local label="$1"; shift
  local target="$work/$label" began ended status
  began="$(date +%s.%N)"
  git clone -q "$@" "$lupin" "$target" > "$work/$label.log" 2>&1; status=$?
  ended="$(date +%s.%N)"
  printf '%-16s exit %s   %6.1f s   %s   %s\n' "$label" "$status" "$(echo "$ended - $began" | bc)" \
    "$( [ -d "$target" ] && du -sh "$target" 2>/dev/null | cut -f1 || echo 'no folder')" "$(grep -m1 -i 'fatal\|error' "$work/$label.log" | cut -c1-150)"
}

{
  echo "row 282, the test's clone of lupin's checkout: facts of $(hostname), $(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "git $(git --version | cut -d' ' -f3); lupin's checkout $lupin at $(git -C "$lupin" rev-parse --short=11 HEAD)"
  echo
  echo "== A. the three ways of cloning =="
  echo "this account: $(id -un); owner of $lupin/.git/objects: $(stat -c "%U, uid %u" "$lupin/.git/objects"); of its newest pack: $(stat -c %U "$(ls -t "$lupin"/.git/objects/pack/*.pack | head -1)")"
  echo "same filesystem as /tmp: $( [ "$(stat -c %d "$lupin")" = "$(stat -c %d /tmp)" ] && echo yes || echo no ); fs.protected_hardlinks = $(cat /proc/sys/fs/protected_hardlinks)"
  echo "the deployed tree's objects on disk: $(du -sh "$lupin/.git/objects" | cut -f1); its working files: $(du -sh --exclude=.git --exclude='.venv*' "$lupin" | cut -f1) (without .git and the virtual environments)"
  clone_once local --local
  clone_once shared --local --shared
  if [ "${1:-}" = "--full" ]; then clone_once no-hardlinks --no-hardlinks
  else echo "no-hardlinks     not run (it copies the objects above; give --full to run it, away from a test run)"; fi
  echo
  echo "== B. a shared clone's own objects, and what could prune the deployed tree's =="
  if [ -d "$work/shared" ]; then
    echo "alternates: $(cat "$work/shared/.git/objects/info/alternates")"
    echo "objects of its own: $(git -C "$work/shared" count-objects -v | tr '\n' ' ')"
    echo "its .git: $(du -sh "$work/shared/.git" | cut -f1)"
  fi
  echo "lupin's gc.auto: '$(git -C "$lupin" config --get gc.auto)'; gc.pruneExpire: '$(git -C "$lupin" config --get gc.pruneExpire)' (empty is git's default: 6700 loose objects, two weeks)"
  echo "lupin's loose objects: $(git -C "$lupin" count-objects | cut -d' ' -f1); packs: $(ls "$lupin"/.git/objects/pack/*.pack | wc -l)"
  echo "a scheduled git maintenance for this account: $(systemctl --user list-timers --all 2>/dev/null | grep -c 'git-maintenance') timer(s); crontab lines naming git: $(crontab -l 2>/dev/null | grep -c git)"
  echo
  echo "== C. what the unchanged-checkout assertion reads today =="
  echo "status lines:"; git --no-optional-locks -C "$lupin" status --porcelain | sed 's/^/    /'
  echo "worktrees: $(git --no-optional-locks -C "$lupin" worktree list --porcelain | grep -c '^worktree ')"
  git --no-optional-locks -C "$lupin" worktree list --porcelain | grep '^worktree ' | sed 's/^/    /' | head -20
  echo "src/conf/lupin-app.ini last written: $(TZ=America/New_York stat -c %y "$lupin/src/conf/lupin-app.ini" | cut -c1-19) by $(stat -c %U "$lupin/src/conf/lupin-app.ini")"
  echo ".deployed-ref: $(cat "$lupin/.deployed-ref" 2>/dev/null | head -1 | cut -c1-80), written $(TZ=America/New_York stat -c %y "$lupin/.deployed-ref" 2>/dev/null | cut -c1-19)"
  echo
  echo "== D. the account's kernel home =="
  python3 - "$lupin" <<'PYTHON'
import collections, json, os, sys
lupin = sys.argv[ 1 ]
path  = os.path.expanduser( "~/.lupin/kernel/registry.json" )
if not os.path.exists( path ):
    print( "no registry.json" ); sys.exit( 0 )
data = json.load( open( path ) )
rows = data[ "rows" ] if isinstance( data, dict ) else data
rows = list( rows.values() ) if isinstance( rows, dict ) else rows
print( f"rows: {len( rows )}; by state: {dict( collections.Counter( row.get( 'state' ) for row in rows ) )}" )
for row in rows:
    if row.get( "state" ) == "closed": continue
    workspace = row.get( "workspace" )
    tree      = workspace if isinstance( workspace, str ) else json.dumps( workspace )
    print( f"    {row.get( 'persona_id' )} {row.get( 'state' )} created {row.get( 'created_at' )} process {row.get( 'process_id' )} workspace {tree[ :200 ]}" )
closed = [ row for row in rows if row.get( "state" ) == "closed" ]
def find_tree( row ):
    workspace = row.get( "workspace" )
    if isinstance( workspace, dict ): workspace = workspace.get( "path" ) or workspace.get( "worktree" ) or ""
    return workspace or ""
trees = [ find_tree( row ) for row in closed ]
print( f"closed rows whose tree still exists on disk: {sum( 1 for tree in trees if tree and os.path.isdir( tree ) )} of {len( closed )}" )
PYTHON
  echo "a kernel answering on the account's socket now: $( [ -S "$HOME/.lupin/kernel/kernel.sock" ] && echo 'socket file present' || echo 'no socket file' ); the unit: $(systemctl --user is-active lupin-kernel.service 2>/dev/null)"
} 2>&1 | tee "$out"
echo
echo "written: $out"
